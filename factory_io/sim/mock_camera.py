"""The pan-tilt camera of the simulation: DummyCamera behind the real topics.

Listens for commands on o/ptu and publishes its virtual position on
i/ptu/pos, so ptu_client and the experiments drive it exactly like the real
unit. It runs on the mock broker (MOCK_FACTORY_BROKER_URI), never on the
factory's.

Like the real feed, the position is published on a timer (about every two
seconds on site), not as an answer to a command, and it never shows a
position on the way: it keeps the old pose until the move is over.

How long a move takes is a MoveDelay: a latency drawn from a range plus the
travel time at a constant speed per axis. The values used by default are
placeholders read off recorded runs, not a calibration.

    uv run python -m factory_io.sim.mock_camera
    uv run python -m factory_io.sim.mock_camera --latency 0.1,1.0 --pan-speed 45
    uv run python -m factory_io.sim.mock_camera --instant

To go through a recorded run, start where the run started and let the
replay send the commands of the run (replay --drive-mock-camera):

    uv run python -m factory_io.sim.mock_camera --start-from datasets/recorded/order_white_20261130

Frames on i/cam are off by default. With --frames it publishes, at the
rate of the real camera, the recorded frame whose pose is nearest to the
pose it points at. This is a lookup, not a rendering: the picture jumps
between the recorded poses and shows the factory as it stood when the
frames were taken, whatever the simulated factory does. A data generator
passes its own frame source to MockCamera instead (see FrameSource).

With --room-view the frames are drawn instead: an empty room with a marker
where each station is seen (factory_io.sim.room_view).

The frames show where the camera points, also in the middle of a move, as
the picture of the real camera does. So during a move i/cam is ahead of
i/ptu/pos, which still shows the old pose.

    uv run python -m factory_io.sim.mock_camera --frames datasets/camera/poses/poses.jsonl

With --model-view the frames are the 3D model of the factory, seen by its own
camera. The page of the model draws them, so it has to be open in a browser;
its address is printed. What moves on the page moves in the frames.

    uv run python -m factory_io.sim.mock_camera --model-view

With --viewer the mock camera serves the 3D model itself. The model is its
hardware: it is turned straight from the state of the mock camera, not from
i/ptu/pos, so it also shows the camera on its way, at the speed of the move.
The topics on the broker stay as they are.

    uv run python -m factory_io.sim.mock_camera --room-view --viewer
"""

import argparse
import json
import math
import random
import signal
import sys
import threading
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path

import paho.mqtt.client as mqtt

from factory_io.camera.cam_frame import CAM_TOPIC
from factory_io.camera.dummy_camera import DummyCamera
from factory_io.camera.model_view import ModelView
from factory_io.camera.ptu_client import (
    PTU_COMMAND_TOPIC,
    PTU_POSITION_TOPIC,
    generate_ts,
)
from factory_io.camera.ptu_position import PtuPosition
from factory_io.camera.viewer import (
    DEFAULT_PORT,
    LatestFeed,
    frame_event,
    page_server,
    position_event,
)
from factory_io.sim.replay import CAMERA_POSITIONS, load_dataset
from factory_io.sim.room_view import room_view_frame
from settings import mock_factory_broker, real_factory_broker_host

POSITION_INTERVAL_S = 2.0
# The real camera sends about 3.5 frames per second.
FRAME_INTERVAL_S = 0.3
# How often the 3D model of --viewer gets the true pose: often enough that a move looks smooth.
VIEW_INTERVAL_S = 0.05
TRUE_POSE_SOURCE = "the mock camera (true pose)"

# What the camera sees at a pose, as the data URI of an i/cam message; None for no picture.
# It is called on the publishing thread, once per frame.
FrameSource = Callable[[PtuPosition], str | None]

# name: draw one latency in seconds from [low, high]. Add a shape here to make it selectable.
LATENCY_DISTRIBUTIONS: dict[str, Callable[[random.Random, float, float], float]] = {
    "uniform": lambda rng, low, high: rng.uniform(low, high),
}


@dataclass(frozen=True)
class MoveDelay:
    """How long the mock takes to show a move: a drawn latency, then the travel time.

    The latency stands for the way of a command through the broker,
    Node-RED and the PLC. A speed of None moves that axis at once. The
    default is no delay at all.
    """

    latency_s: tuple[float, float] = (0.0, 0.0)
    pan_speed_deg_per_s: float | None = None
    tilt_speed_deg_per_s: float | None = None
    latency_distribution: str = "uniform"

    def __post_init__(self) -> None:
        low, high = self.latency_s
        if not 0 <= low <= high:
            raise ValueError(
                f"latency range must be 0 <= low <= high, got {self.latency_s}"
            )
        for name, speed in (
            ("pan", self.pan_speed_deg_per_s),
            ("tilt", self.tilt_speed_deg_per_s),
        ):
            if speed is not None and speed <= 0:
                raise ValueError(f"{name} speed must be positive, got {speed}")
        if self.latency_distribution not in LATENCY_DISTRIBUTIONS:
            raise ValueError(
                f"unknown latency distribution: {self.latency_distribution!r}, expected one of {sorted(LATENCY_DISTRIBUTIONS)}"
            )

    def draw_latency_s(self, rng: random.Random) -> float:
        return LATENCY_DISTRIBUTIONS[self.latency_distribution](rng, *self.latency_s)

    def travel_s(self, start: PtuPosition, end: PtuPosition) -> float:
        """Both axes turn at the same time, so the slower one decides."""
        pan_s = (
            abs(end.pan_deg - start.pan_deg) / self.pan_speed_deg_per_s
            if self.pan_speed_deg_per_s
            else 0.0
        )
        tilt_s = (
            abs(end.tilt_deg - start.tilt_deg) / self.tilt_speed_deg_per_s
            if self.tilt_speed_deg_per_s
            else 0.0
        )
        return max(pan_s, tilt_s)

    def position_after(
        self, start: PtuPosition, end: PtuPosition, elapsed_s: float
    ) -> PtuPosition:
        """Where a move from start to end is after elapsed_s: each axis turns at its speed until it is there."""

        def axis(begin: float, goal: float, speed: float | None) -> float:
            if speed is None:
                return goal
            return begin + math.copysign(
                min(abs(goal - begin), speed * elapsed_s), goal - begin
            )

        return PtuPosition(
            axis(start.pan_deg, end.pan_deg, self.pan_speed_deg_per_s),
            axis(start.tilt_deg, end.tilt_deg, self.tilt_speed_deg_per_s),
        )


# Placeholder until a controlled experiment. Read off eight recorded runs
# (2026-11-30 and 2026-12-04): the time from a command to the feed showing
# the target grows by about 0.03 s per degree on both axes, which is about
# 30 degrees per second. The latency range is a guess at what is left once
# the wait for the next position message is taken out.
# The pan speed is the one value that was seen and not inferred: in the frames
# of the runs of 2026-12-04 the picture moves for 25 and 65 degrees of pan at
# about 26 degrees per second (docs/camera/pan_tilt_unit.md).
PLACEHOLDER_DELAY = MoveDelay(
    latency_s=(0.2, 0.6), pan_speed_deg_per_s=26.0, tilt_speed_deg_per_s=30.0
)


@dataclass(frozen=True)
class Move:
    """One move the camera has accepted and not yet finished."""

    # The camera starts to turn: the latency is over and so is the move before this one.
    start_s: float
    end_s: float
    end: PtuPosition


class MockCamera:
    """A DummyCamera that takes its commands from MQTT and reports over MQTT."""

    def __init__(
        self,
        position_interval_s: float = POSITION_INTERVAL_S,
        delay: MoveDelay = MoveDelay(),
        clock: Callable[[], float] = time.monotonic,
        seed: int | None = None,
        start: PtuPosition | None = None,
        frames: FrameSource | None = None,
        frame_interval_s: float = FRAME_INTERVAL_S,
        on_frame: Callable[[str], None] | None = None,
    ) -> None:
        # The pose the commands add up to; a relative move counts from here even while an earlier one still travels.
        self.camera = DummyCamera()
        if start is not None:
            # Moves are relative, so a run only comes out right from the pose it began at.
            self.camera.position = start
        self.position_interval_s = position_interval_s
        self.frames = frames
        self.frame_interval_s = frame_interval_s
        # Gets every i/cam payload that is published, for a view that does not go over the broker.
        self.on_frame = on_frame
        self.delay = delay
        self.clock = clock
        # Its own generator, so a seed repeats a run whatever else draws random numbers.
        self.rng = random.Random(seed)
        self.reported = self.camera.position
        # Oldest first.
        self.moves_under_way: deque[Move] = deque()
        # Commands arrive on the MQTT network thread while the timer reads the position.
        self.lock = threading.Lock()

    def handle_command(self, payload: bytes) -> bool:
        """Apply one o/ptu payload; False if the unit would not accept it.

        A rejected command changes nothing and raises nothing: the real unit
        also stays silent about what it ignores.
        """
        try:
            command = json.loads(payload)
            cmd = command["cmd"]
            degree = command.get("degree")
            if degree is not None and not isinstance(degree, int):
                raise ValueError(f"degree must be a whole number, got {degree!r}")
            with self.lock:
                before = self.camera.position
                after = self.camera.send_ptu(cmd, degree)
                # A refused move goes nowhere, so there is nothing to wait for.
                if after != before:
                    start = self.clock() + self.delay.draw_latency_s(self.rng)
                    if self.moves_under_way:
                        # One move at a time: this one starts when the one before it is over.
                        start = max(start, self.moves_under_way[-1].end_s)
                    self.moves_under_way.append(
                        Move(start, start + self.delay.travel_s(before, after), after)
                    )
        except ValueError, KeyError, TypeError, AttributeError:
            return False
        return True

    def reported_position(self) -> PtuPosition:
        """The pose the unit shows now: the end of the last move that is over."""
        with self.lock:
            return self._reported_at(self.clock())

    def _reported_at(self, now: float) -> PtuPosition:
        while self.moves_under_way and self.moves_under_way[0].end_s <= now:
            self.reported = self.moves_under_way.popleft().end
        return self.reported

    def true_position(self) -> PtuPosition:
        """Where the camera points now, also in the middle of a move.

        i/ptu/pos never shows this. The picture and the 3D model do: both
        are what the hardware does, not what the factory says about it.
        """
        with self.lock:
            now = self.clock()
            # One clock reading and one lock for both, so the move and the pose it starts from belong together.
            origin = self._reported_at(now)
            if not self.moves_under_way:
                return origin
            move = self.moves_under_way[0]
            return self.delay.position_after(
                origin, move.end, max(0.0, now - move.start_s)
            )

    def position_payload(self) -> str:
        """The current position as the factory publishes it on i/ptu/pos."""
        pan, tilt = self.reported_position().to_units()
        return json.dumps({"pan": pan, "tilt": tilt, "ts": generate_ts()})

    def frame_payload(self) -> str | None:
        """The current picture as the factory publishes it on i/cam, if there is one."""
        if self.frames is None:
            return None
        # A lens sees where it points, not where the position feed says it is.
        data = self.frames(self.true_position())
        if data is None:
            return None
        return json.dumps({"ts": generate_ts(), "data": data})

    def run(self, host: str, port: int, stop: threading.Event) -> None:
        """Serve the camera topics on the broker until stop is set."""
        # A fabricated position on the real broker would mislead every subscriber there.
        if host == real_factory_broker_host():
            raise ValueError(
                f"refusing to run the mock camera on the real factory broker {host}"
            )

        def on_connect(
            client: mqtt.Client,
            userdata: object,
            flags: mqtt.ConnectFlags,
            reason_code: mqtt.ReasonCode,
            properties: mqtt.Properties | None,
        ) -> None:
            # Subscribing here, not once after connect(), restores the subscription after a reconnect.
            client.subscribe(PTU_COMMAND_TOPIC)

        def on_message(
            client: mqtt.Client, userdata: object, message: mqtt.MQTTMessage
        ) -> None:
            if not self.handle_command(bytes(message.payload)):
                print(f"ignored {message.payload!r}", file=sys.stderr, flush=True)

        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        client.on_connect = on_connect
        client.on_message = on_message
        client.connect(host, port)
        client.loop_start()
        try:
            # Two timers on one thread; time.monotonic, not self.clock, which a test may hold still.
            position_due = frame_due = time.monotonic()
            while not stop.is_set():
                now = time.monotonic()
                if now >= position_due:
                    client.publish(PTU_POSITION_TOPIC, self.position_payload())
                    position_due = now + self.position_interval_s
                if self.frames is None:
                    stop.wait(position_due - now)
                    continue
                if now >= frame_due:
                    frame = self.frame_payload()
                    if frame is not None:
                        client.publish(CAM_TOPIC, frame)
                        if self.on_frame is not None:
                            self.on_frame(frame)
                    frame_due = now + self.frame_interval_s
                stop.wait(min(position_due, frame_due) - now)
        finally:
            client.loop_stop()
            client.disconnect()


def latency_range(text: str) -> tuple[float, float]:
    try:
        low, high = (float(part) for part in text.split(","))
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"expected LOW,HIGH in seconds, got {text!r}"
        ) from None
    return low, high


def pose(text: str) -> PtuPosition:
    try:
        pan_deg, tilt_deg = (float(part) for part in text.split(","))
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"expected PAN,TILT in degrees, got {text!r}"
        ) from None
    position = PtuPosition(pan_deg, tilt_deg)
    if not position.is_reachable():
        raise argparse.ArgumentTypeError(f"{text} is outside the range of the unit")
    return position


def first_recorded_position(dataset_dir: str) -> PtuPosition:
    """Where the camera stood when the recording began."""
    try:
        positions = load_dataset(Path(dataset_dir), only=frozenset({CAMERA_POSITIONS}))
    except (OSError, ValueError) as error:
        raise argparse.ArgumentTypeError(str(error)) from None
    if not positions:
        raise argparse.ArgumentTypeError(
            f"{dataset_dir} has no recorded camera position"
        )
    first = positions[0].payload
    return PtuPosition.from_units(first["pan"], first["tilt"])


def nearest_recorded_frame(pose_frames: Path) -> FrameSource:
    """Serve, for a pose, the frame recorded nearest to it.

    pose_frames is a JSONL file with pan_deg, tilt_deg and data per line,
    like datasets/camera/poses/poses.jsonl.
    """
    recorded: list[tuple[float, float, str]] = []
    with pose_frames.open() as lines:
        for number, line in enumerate(lines, start=1):
            try:
                row = json.loads(line)
                recorded.append(
                    (float(row["pan_deg"]), float(row["tilt_deg"]), str(row["data"]))
                )
            except (ValueError, KeyError, TypeError) as error:
                raise ValueError(
                    f"{pose_frames}:{number}: not a frame with a pose ({error!r})"
                ) from None
    if not recorded:
        raise ValueError(f"{pose_frames} has no frames")

    def frame(position: PtuPosition) -> str:
        # A few dozen frames per file: a scan per frame costs nothing next to the publish.
        return min(
            recorded,
            key=lambda entry: (
                (entry[0] - position.pan_deg) ** 2 + (entry[1] - position.tilt_deg) ** 2
            ),
        )[2]

    return frame


def recorded_frames(pose_frames: str) -> FrameSource:
    try:
        return nearest_recorded_frame(Path(pose_frames))
    except (OSError, ValueError) as error:
        raise argparse.ArgumentTypeError(str(error)) from None


def positive_seconds(text: str) -> float:
    try:
        seconds = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"expected seconds, got {text!r}") from None
    if seconds <= 0:
        raise argparse.ArgumentTypeError(f"must be positive, got {text}")
    return seconds


def argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--instant",
        action="store_true",
        help="no delay: a move shows in the next position message",
    )
    parser.add_argument(
        "--latency",
        type=latency_range,
        metavar="LOW,HIGH",
        help=f"range the latency of a command is drawn from, in seconds (default: {PLACEHOLDER_DELAY.latency_s[0]},{PLACEHOLDER_DELAY.latency_s[1]})",
    )
    parser.add_argument(
        "--pan-speed",
        type=float,
        metavar="DEG_PER_S",
        help=f"pan speed (default: {PLACEHOLDER_DELAY.pan_speed_deg_per_s})",
    )
    parser.add_argument(
        "--tilt-speed",
        type=float,
        metavar="DEG_PER_S",
        help=f"tilt speed (default: {PLACEHOLDER_DELAY.tilt_speed_deg_per_s})",
    )
    start = parser.add_mutually_exclusive_group()
    start.add_argument(
        "--start",
        type=pose,
        metavar="PAN,TILT",
        help="pose the camera starts at, in degrees (default: home)",
    )
    start.add_argument(
        "--start-from",
        type=first_recorded_position,
        metavar="DATASET",
        dest="start",
        help="start at the first camera position of this recording",
    )
    frames = parser.add_mutually_exclusive_group()
    frames.add_argument(
        "--frames",
        type=recorded_frames,
        metavar="POSE_FRAMES",
        help="publish frames on i/cam: the frame of this JSONL file (pan_deg, tilt_deg, data per line) nearest to the pose the camera points at (default: no frames)",
    )
    frames.add_argument(
        "--room-view",
        action="store_true",
        help="publish frames on i/cam: a drawn empty room with a marker per station, turned to where the camera points",
    )
    frames.add_argument(
        "--model-view",
        action="store_true",
        help="publish frames on i/cam: the 3D model seen by its camera, drawn by the page /factory while it is open in a browser (serves it like --viewer)",
    )
    parser.add_argument(
        "--frame-interval",
        type=positive_seconds,
        metavar="SECONDS",
        default=FRAME_INTERVAL_S,
        help=f"time between two frames (default: {FRAME_INTERVAL_S})",
    )
    parser.add_argument(
        "--viewer",
        type=int,
        nargs="?",
        const=DEFAULT_PORT,
        metavar="PORT",
        help=f"serve the 3D model, turned straight from the state of the mock camera (default port: {DEFAULT_PORT})",
    )
    return parser


def viewer_port_from_arguments(arguments: list[str]) -> int | None:
    args = argument_parser().parse_args(arguments)
    port: int | None = args.viewer
    # The page draws the frames, so there has to be one.
    return DEFAULT_PORT if port is None and args.model_view else port


def show_true_pose(
    camera: MockCamera, poses: LatestFeed, stop: threading.Event
) -> None:
    """Hand the true pose to the page until stop is set."""
    while not stop.wait(VIEW_INTERVAL_S):
        poses.update(
            position_event(camera.true_position(), generate_ts(), TRUE_POSE_SOURCE)
        )


def frames_from_arguments(arguments: list[str]) -> tuple[FrameSource | None, float]:
    args = argument_parser().parse_args(arguments)
    if args.model_view:
        return ModelView(), args.frame_interval
    return (room_view_frame if args.room_view else args.frames), args.frame_interval


def start_from_arguments(arguments: list[str]) -> PtuPosition | None:
    start: PtuPosition | None = argument_parser().parse_args(arguments).start
    return start


def delay_from_arguments(arguments: list[str]) -> MoveDelay:
    parser = argument_parser()
    args = parser.parse_args(arguments)
    delay = MoveDelay() if args.instant else PLACEHOLDER_DELAY
    try:
        if args.latency is not None:
            delay = replace(delay, latency_s=args.latency)
        if args.pan_speed is not None:
            delay = replace(delay, pan_speed_deg_per_s=args.pan_speed)
        if args.tilt_speed is not None:
            delay = replace(delay, tilt_speed_deg_per_s=args.tilt_speed)
    except ValueError as error:
        parser.error(str(error))
    return delay


def frame_kind(frames: FrameSource) -> str:
    if isinstance(frames, ModelView):
        return "the 3D model seen by its camera"
    if frames is room_view_frame:
        return "drawn room with station markers"
    return "nearest recorded pose"


def main() -> int:
    delay = delay_from_arguments(sys.argv[1:])
    start = start_from_arguments(sys.argv[1:])
    frames, frame_interval_s = frames_from_arguments(sys.argv[1:])
    viewer_port = viewer_port_from_arguments(sys.argv[1:])
    model_view = frames if isinstance(frames, ModelView) else None
    host, port = mock_factory_broker()
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda signum, frame: stop.set())
    print(
        f"mock camera on {host}:{port}: commands on {PTU_COMMAND_TOPIC}, position on {PTU_POSITION_TOPIC}",
        flush=True,
    )
    print(f"starts at {start if start is not None else 'home'}", flush=True)
    print(
        f"latency {delay.latency_s[0]} to {delay.latency_s[1]} s ({delay.latency_distribution}), pan {delay.pan_speed_deg_per_s} deg/s, tilt {delay.tilt_speed_deg_per_s} deg/s (None: at once)",
        flush=True,
    )
    if frames is not None:
        print(
            f"frames on {CAM_TOPIC} every {frame_interval_s} s, {frame_kind(frames)}",
            flush=True,
        )
    poses, pictures = LatestFeed(), LatestFeed()

    def show_frame(payload: str) -> None:
        event = frame_event(payload.encode())
        if event is not None:
            pictures.update(event)

    camera = MockCamera(
        delay=delay,
        start=start,
        frames=frames,
        frame_interval_s=frame_interval_s,
        on_frame=show_frame if viewer_port is not None else None,
    )
    try:
        if viewer_port is not None:
            server = page_server(viewer_port, poses, pictures, model_view)
            # Daemon threads: the page and its feed end with the camera.
            threading.Thread(target=server.serve_forever, daemon=True).start()
            threading.Thread(
                target=show_true_pose, args=(camera, poses, stop), daemon=True
            ).start()
            print(
                f"3D model on http://localhost:{viewer_port}, turned from the state of the mock camera",
                flush=True,
            )
            if model_view is not None:
                print(
                    f"no frames until http://localhost:{viewer_port}/factory is open in a browser",
                    flush=True,
                )
        camera.run(host, port, stop)
    except KeyboardInterrupt:
        return 0
    except (ValueError, OSError, RuntimeError) as error:
        print(f"mock camera: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
