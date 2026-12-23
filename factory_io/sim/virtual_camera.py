"""The pan-tilt camera of the simulation: the camera of factory_state behind the real topics.

Listens for commands on o/ptu and publishes its virtual position on
i/ptu/pos, so ptu_client and the experiments drive it exactly like the real
unit. It runs on the local broker (LOCAL_BROKER_URI), never on the
factory's.

Like the real feed, the position is published on a timer (about every two
seconds on site), not as an answer to a command, and it never shows a
position on the way: it keeps the old pose until the move is over.

How long a move takes is a MoveDelay: a latency drawn from a range plus the
travel time at a constant speed per axis. The values used by default are
placeholders read off recorded runs, not a calibration.

    uv run python -m factory_io.sim.virtual_camera
    uv run python -m factory_io.sim.virtual_camera --latency 0.1,1.0 --pan-speed 45
    uv run python -m factory_io.sim.virtual_camera --instant

To go through a recorded run, start where the run started and let the
replay send the commands of the run (replay --drive-virtual-camera):

    uv run python -m factory_io.sim.virtual_camera --start-from datasets/recorded/order_white_20261130

Frames on i/cam are off by default. With --frames it publishes, at the
rate of the real camera, the recorded frame whose pose is nearest to the
pose it points at. This is a lookup, not a rendering: the picture jumps
between the recorded poses and shows the factory as it stood when the
frames were taken, whatever the simulated factory does. A data generator
passes its own frame source to VirtualCamera instead (see FrameSource).

With --room-view the frames are drawn instead: an empty room with a marker
where each station is seen (factory_io.sim.room_view).

The frames show where the camera points, also in the middle of a move, as
the picture of the real camera does. So during a move i/cam is ahead of
i/ptu/pos, which still shows the old pose.

    uv run python -m factory_io.sim.virtual_camera --frames datasets/camera/poses/poses.jsonl

With --model-view the frames are the 3D model of the factory, seen by its own
camera. The page of the model draws them, so it has to be open in a browser;
its address is printed. What moves on the page moves in the frames.

    uv run python -m factory_io.sim.virtual_camera --model-view

With --viewer the virtual camera serves the 3D model itself. The model is its
hardware: it is turned straight from the state of the virtual camera, not from
i/ptu/pos, so it also shows the camera on its way, at the speed of the move.
The topics on the broker stay as they are.

    uv run python -m factory_io.sim.virtual_camera --room-view --viewer
"""

import argparse
import json
import signal
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any, Protocol

from factory_io.camera.cam_frame import CAM_TOPIC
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
from factory_io.sim.broker_loop import Message, Timer, serve
from factory_io.sim.replay import CAMERA_POSITIONS, load_dataset
from factory_io.sim.room_view import room_view_frame
from factory_state.camera import (
    NO_DELAY,
    PLACEHOLDER_DELAY,
    MoveDelay,
    PanTiltCamera,
)
from settings import local_broker

POSITION_INTERVAL_S = 2.0
# The real camera sends about 3.5 frames per second.
FRAME_INTERVAL_S = 0.3
# How often the 3D model of --viewer gets the true pose: often enough that a move looks smooth.
VIEW_INTERVAL_S = 0.05
TRUE_POSE_SOURCE = "the virtual camera (true pose)"

# What the camera sees at a pose, as the data URI of an i/cam message; None for no picture.
# It is called on the publishing thread, once per frame.
FrameSource = Callable[[PtuPosition], str | None]


class VirtualCamera(PanTiltCamera):
    """The camera of factory_state on MQTT: takes its commands from there and reports there."""

    def __init__(
        self,
        position_interval_s: float = POSITION_INTERVAL_S,
        delay: MoveDelay = NO_DELAY,
        clock: Callable[[], float] = time.monotonic,
        seed: int | None = None,
        start: PtuPosition | None = None,
        frames: FrameSource | None = None,
        frame_interval_s: float = FRAME_INTERVAL_S,
        on_frame: Callable[[str], None] | None = None,
    ) -> None:
        super().__init__(delay, clock, seed, start)
        self.position_interval_s = position_interval_s
        self.frames = frames
        self.frame_interval_s = frame_interval_s
        # Gets every i/cam payload that is published, for a view that does not go over the broker.
        self.on_frame = on_frame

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
            self.command(cmd, degree)
        except ValueError, KeyError, TypeError, AttributeError:
            return False
        return True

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

    def timers(self) -> list[Timer]:
        """What the camera publishes, and how often."""

        def frame() -> list[Message]:
            payload = self.frame_payload()
            if payload is None:
                return []
            if self.on_frame is not None:
                self.on_frame(payload)
            return [(CAM_TOPIC, payload)]

        timers = [
            Timer(
                self.position_interval_s,
                lambda: [(PTU_POSITION_TOPIC, self.position_payload())],
            )
        ]
        if self.frames is not None:
            timers.append(Timer(self.frame_interval_s, frame))
        return timers

    def run(self, host: str, port: int, stop: threading.Event) -> None:
        """Serve the camera topics on the broker until stop is set."""
        serve(host, port, stop, {PTU_COMMAND_TOPIC: self.handle_command}, self.timers())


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


def argument_parser(description: str | None = __doc__) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=description, formatter_class=argparse.RawDescriptionHelpFormatter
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
        help=f"serve the 3D model, turned straight from the state of the virtual camera (default port: {DEFAULT_PORT})",
    )
    return parser


def viewer_port_from_arguments(arguments: list[str]) -> int | None:
    args = argument_parser().parse_args(arguments)
    port: int | None = args.viewer
    # The page draws the frames, so there has to be one.
    return DEFAULT_PORT if port is None and args.model_view else port


def show_state(
    camera: VirtualCamera,
    factory: Station | None,
    poses: LatestFeed,
    stop: threading.Event,
) -> None:
    """Hand the true pose, and what the factory does, to the page until stop is set."""
    while not stop.wait(VIEW_INTERVAL_S):
        poses.update(
            position_event(
                camera.true_position(),
                generate_ts(),
                TRUE_POSE_SOURCE,
                factory=factory.view() if factory is not None else None,
            )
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
    delay = NO_DELAY if args.instant else PLACEHOLDER_DELAY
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


class Station(Protocol):
    """What run_on_broker() needs of a factory around the camera: virtual_factory.VirtualFactory."""

    def run(self, host: str, port: int, stop: threading.Event) -> None: ...
    def view(self) -> dict[str, Any]: ...
    def handle_page(self, request: dict[str, Any]) -> str: ...


def run_on_broker(
    arguments: list[str], factory_of: Callable[[VirtualCamera], Station] | None = None
) -> int:
    """Run the camera, alone or in the factory that factory_of puts it in, until it is stopped."""
    delay = delay_from_arguments(arguments)
    start = start_from_arguments(arguments)
    frames, frame_interval_s = frames_from_arguments(arguments)
    viewer_port = viewer_port_from_arguments(arguments)
    model_view = frames if isinstance(frames, ModelView) else None
    host, port = local_broker()
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda signum, frame: stop.set())
    poses, pictures = LatestFeed(), LatestFeed()

    def show_frame(payload: str) -> None:
        event = frame_event(payload.encode())
        if event is not None:
            pictures.update(event)

    camera = VirtualCamera(
        delay=delay,
        start=start,
        frames=frames,
        frame_interval_s=frame_interval_s,
        on_frame=show_frame if viewer_port is not None else None,
    )
    factory = factory_of(camera) if factory_of is not None else None
    name = "virtual camera" if factory is None else "virtual factory"

    print(f"{name} on {host}:{port}", flush=True)
    if factory is not None:
        print("orders on f/o/order; states, stock and order on f/i/#", flush=True)
    print(
        f"camera: commands on {PTU_COMMAND_TOPIC}, position on {PTU_POSITION_TOPIC}, starts at {start if start is not None else 'home'}",
        flush=True,
    )
    print(
        f"latency {delay.latency_s[0]} to {delay.latency_s[1]} s ({delay.latency_distribution}), pan {delay.pan_speed_deg_per_s} deg/s, tilt {delay.tilt_speed_deg_per_s} deg/s (None: at once)",
        flush=True,
    )
    if frames is not None:
        print(
            f"frames on {CAM_TOPIC} every {frame_interval_s} s, {frame_kind(frames)}",
            flush=True,
        )
    try:
        if viewer_port is not None:
            server = page_server(
                viewer_port,
                poses,
                pictures,
                model_view,
                factory.handle_page if factory is not None else None,
            )
            # Daemon threads: the page and its feed end with the camera.
            threading.Thread(target=server.serve_forever, daemon=True).start()
            threading.Thread(
                target=show_state, args=(camera, factory, poses, stop), daemon=True
            ).start()
            print(
                f"3D model on http://localhost:{viewer_port}/factory, moved from the state of the {name}",
                flush=True,
            )
            if model_view is not None:
                print("no frames until that page is open in a browser", flush=True)
        (camera if factory is None else factory).run(host, port, stop)
    except KeyboardInterrupt:
        return 0
    except (ValueError, OSError, RuntimeError) as error:
        print(f"{name}: {error}", file=sys.stderr)
        return 1
    return 0


def main() -> int:
    return run_on_broker(sys.argv[1:])


if __name__ == "__main__":
    sys.exit(main())
