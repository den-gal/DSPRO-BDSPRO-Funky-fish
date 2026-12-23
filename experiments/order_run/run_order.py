"""Record one factory scenario end to end: an order, or a raw material delivery.

Needs the factory network. An order STARTS A PRODUCTION RUN (robots,
conveyor, oven) and consumes one stocked workpiece. Run from the repo root:

    uv run python -m experiments.order_run.run_order WHITE
    uv run python -m experiments.order_run.run_order delivery

Sequence: start the recorders, check that NES accepted its queries and that
a raw workpiece is in stock, ask for Enter, send the camera home, place the
order, then keep the camera on the station that has the workpiece (or, with
--camera sweep, step through a fixed set of poses) until no station has
been active for a while. For "delivery" nothing is ordered: a
person inserts the raw material after pressing Enter.

Output goes to runs/order_run/<time>_<scenario>_live/: the NES sink files
(factory_*.jsonl) and logs, the Python capture under raw/, and run.json.

One scenario per invocation, on purpose. Use --dry-run to exercise
everything except the order and the camera commands.
"""

import argparse
import json
import queue
import time
from collections import Counter
from collections.abc import Callable
from contextlib import AbstractContextManager, ExitStack
from pathlib import Path
from typing import Any, Protocol

import paho.mqtt.publish as mqtt_publish

from experiments.order_run.camera_sweep import CameraSweep
from experiments.order_run.piece_tracker import (
    DELIVERY_START_POSE,
    ORDER_START_POSE,
    PieceTracker,
)
from factory_io.camera.ptu_client import (
    PTU_POSITION_TOPIC,
    generate_ts,
    move_camera_to,
    send_ptu,
)
from factory_io.camera.ptu_position import NAMED_POSITIONS, PtuPosition, named_position
from factory_io.record.capture import MessageListener, MqttCapture
from factory_io.record.nes_capture import NesCapture
from factory_io.record.runs import new_run_dir, write_manifest
from settings import factory_broker

ORDER_COMMAND_TOPIC = "f/o/order"
ORDER_STATE_TOPIC = "f/i/order"
STOCK_TOPIC = "f/i/stock"
STATION_STATE_PREFIX = "f/i/state/"

COLOURS = ("WHITE", "RED", "BLUE")
DELIVERY = "delivery"
SCENARIOS = (*COLOURS, DELIVERY)
RECORDERS = ("both", "nes", "python")
RAW_CAPTURE_DIR_NAME = "raw"

STARTUP_TIMEOUT_S = 10.0
# nes-repl reports a rejected query in its log, not by exiting; this is how
# long it gets to do so before anything is asked of the factory.
NES_REJECTION_WAIT_S = 3.0
# The scenario is treated as finished once no station has been active this long.
IDLE_AFTER_ACTIVITY_S = 20.0
# i/ptu/pos lags a few seconds, so right after a move our own bookkeeping is
# more accurate than the feed.
POSITION_FEED_LAG_S = 6.0
# Longest gap seen between two i/ptu/pos messages.
POSITION_FEED_PERIOD_S = 2.0
# How far from the home pose the feed may be after a home command and still
# count as following the camera.
HOME_TOLERANCE_DEG = 5.0
DRY_RUN_SECONDS = 15.0

END_INTERRUPTED = "stopped by Ctrl-C"


class NesRecorder(Protocol):
    def errors(self) -> list[str]: ...
    def line_counts(self) -> dict[str, int]: ...


class MqttRecorder(Protocol):
    message_counts: Counter[str]

    def start(self) -> None: ...
    def stop(self) -> None: ...


class _EnterableNesRecorder(NesRecorder, AbstractContextManager[Any], Protocol):
    pass


NesCaptureFactory = Callable[[Path], _EnterableNesRecorder]
MqttCaptureFactory = Callable[[Path | None, MessageListener], MqttRecorder]


def place_order(colour: str) -> str:
    """Publish what the dashboard's order buttons publish; return the payload."""
    payload = json.dumps({"type": colour, "ts": generate_ts()})
    host, port = factory_broker()
    mqtt_publish.single(ORDER_COMMAND_TOPIC, payload, hostname=host, port=port)
    return payload


def raw_stock_slot(stock: dict[str, Any], colour: str) -> str | None:
    """Location of a raw workpiece of colour in an f/i/stock message, if any."""
    for item in stock.get("stockItems", []):
        workpiece = item.get("workpiece") or {}
        if workpiece.get("type") == colour and workpiece.get("state") == "RAW":
            return str(item.get("location"))
    return None


def mqtt_capture(out_dir: Path | None, listener: MessageListener) -> MqttCapture:
    return MqttCapture(out_dir, listener=listener)


class OrderRun:
    """One recorded scenario.

    The *_fn and *_factory arguments exist so tests can run the sequence
    without a broker, a camera or NES.
    """

    def __init__(
        self,
        scenario: str,
        camera_mode: str,
        recorder: str,
        out_dir: Path,
        dry_run: bool,
        place_order_fn: Callable[[str], str] = place_order,
        send_ptu_fn: Callable[[str, int | None], str] = send_ptu,
        move_camera_fn: Callable[[PtuPosition, PtuPosition], list[str]] = move_camera_to,
        nes_capture_factory: NesCaptureFactory = NesCapture,
        mqtt_capture_factory: MqttCaptureFactory = mqtt_capture,
    ) -> None:
        self.scenario = scenario
        self.colour = None if scenario == DELIVERY else scenario
        self.camera_mode = camera_mode
        self.recorder = recorder
        self.out_dir = out_dir
        self.dry_run = dry_run
        self.place_order_fn = place_order_fn
        self.send_ptu_fn = send_ptu_fn
        self.move_camera_fn = move_camera_fn
        self.nes_capture_factory = nes_capture_factory
        self.sweep = CameraSweep() if camera_mode == "sweep" else None
        start_pose = DELIVERY_START_POSE if scenario == DELIVERY else ORDER_START_POSE
        self.tracker = PieceTracker(start_pose) if camera_mode == "track" else None

        # Messages are handed from the MQTT thread to the main thread, so that
        # camera commands are never published from inside an MQTT callback.
        self.inbox: queue.Queue[tuple[str, Any]] = queue.Queue()
        # The MQTT connection is needed in every mode, since the stock check,
        # the camera position and the end rule come from it; with the NES
        # recorder alone it writes nothing.
        raw_dir = {"both": out_dir / RAW_CAPTURE_DIR_NAME, "nes": None, "python": out_dir}[recorder]
        self.capture = mqtt_capture_factory(raw_dir, lambda topic, payload: self.inbox.put((topic, payload)))
        self.nes: NesRecorder | None = None
        self.nes_errors: list[str] = []
        self.nes_line_counts: dict[str, int] = {}

        self.stock: dict[str, Any] | None = None
        self.camera_position: PtuPosition | None = None
        self.reported_position: PtuPosition | None = None
        # Seen on 2026-12-04: the feed kept one value through a home command
        # and four moves. Moves computed from such a feed all go one way.
        self.position_feed_is_trusted = True
        self.last_camera_command_at = float("-inf")
        self.camera_target_name: str | None = None
        self.active_stations: set[str] = set()
        self.seen_activity = False
        self.last_activity_at = time.monotonic()
        self.order_states: list[str] = []
        self.camera_moves: list[dict[str, object]] = []
        self.camera_errors: list[str] = []

    def handle(self, topic: str, payload: Any) -> None:
        if not isinstance(payload, dict):
            return
        if topic == STOCK_TOPIC:
            self.stock = payload
        elif topic == PTU_POSITION_TOPIC:
            try:
                self.reported_position = PtuPosition.from_units(float(payload["pan"]), float(payload["tilt"]))
            except (KeyError, TypeError, ValueError):
                # Keep the last known position; a bad message must not end a run.
                return
            feed_has_caught_up = time.monotonic() - self.last_camera_command_at >= POSITION_FEED_LAG_S
            if self.position_feed_is_trusted and feed_has_caught_up:
                self.camera_position = self.reported_position
        elif topic == ORDER_STATE_TOPIC:
            state = str(payload.get("state"))
            if not self.order_states or self.order_states[-1] != state:
                self.order_states.append(state)
                print(f"order state: {state}", flush=True)
        elif topic.startswith(STATION_STATE_PREFIX):
            self.handle_station_state(
                topic.removeprefix(STATION_STATE_PREFIX),
                bool(payload.get("active")),
                str(payload.get("target") or ""),
            )

    def handle_station_state(self, station: str, active: bool, target: str) -> None:
        if active:
            if self.tracker is not None:
                pose = self.tracker.station_active(station, target, time.monotonic())
                if pose is not None:
                    self.point_camera_at(pose)
            self.seen_activity = True
            self.last_activity_at = time.monotonic()
            if station not in self.active_stations:
                self.active_stations.add(station)
                print(f"active: {station}", flush=True)
                if self.camera_mode == "follow":
                    self.point_camera_at(station)
        else:
            self.active_stations.discard(station)
            if self.tracker is not None:
                self.tracker.station_idle(station)

    def point_camera_at(self, position_name: str) -> None:
        if position_name not in NAMED_POSITIONS or self.camera_position is None:
            return
        # A sweep re-sends a pose it believes it is at: the move is computed
        # from the reported position, so this is what corrects a lost command.
        if self.sweep is None and position_name == self.camera_target_name:
            return
        target = named_position(position_name)
        origin = self.camera_position
        self.camera_target_name = position_name
        move: dict[str, object] = {
            "ts": generate_ts(),
            "to": position_name,
            "from_pan_deg": round(origin.pan_deg, 1),
            "from_tilt_deg": round(origin.tilt_deg, 1),
        }
        self.camera_moves.append(move)
        if self.dry_run:
            print(f"[dry run] camera -> {position_name}", flush=True)
            return
        print(f"camera -> {position_name}", flush=True)
        # Bookkeeping is updated either way: a command may have gone out
        # before the failure, and the feed corrects the position after the lag.
        self.last_camera_command_at = time.monotonic()
        try:
            self.move_camera_fn(target, origin)
        except OSError as error:
            # The order is running and being recorded; losing a camera move
            # costs a pose, stopping here would cost the recording.
            move["error"] = str(error)
            self.camera_errors.append(f"{position_name}: {error}")
            print(f"camera move to {position_name} failed: {error}", flush=True)
            return
        self.camera_position = target
        self.last_camera_command_at = time.monotonic()

    def send_camera_home(self) -> None:
        """Raises OSError if the command could not be published."""
        self.send_ptu_fn("home", None)
        self.camera_position = named_position("home")
        self.camera_target_name = "home"
        self.last_camera_command_at = time.monotonic()

    def check_feed_shows_home(self) -> None:
        """After a home command: does the feed follow the camera at all?"""
        home = named_position("home")
        reported = self.reported_position
        self.position_feed_is_trusted = (
            reported is not None
            and abs(reported.pan_deg - home.pan_deg) <= HOME_TOLERANCE_DEG
            and abs(reported.tilt_deg - home.tilt_deg) <= HOME_TOLERANCE_DEG
        )
        if not self.position_feed_is_trusted:
            print(
                f"position feed shows {reported} after home; ignoring it, moves are counted from home",
                flush=True,
            )

    def drain_inbox(self, timeout: float) -> None:
        try:
            topic, payload = self.inbox.get(timeout=timeout)
        except queue.Empty:
            return
        self.handle(topic, payload)
        while True:
            try:
                topic, payload = self.inbox.get_nowait()
            except queue.Empty:
                return
            self.handle(topic, payload)

    def drain_inbox_for(self, seconds: float) -> None:
        deadline = time.monotonic() + seconds
        while (remaining := deadline - time.monotonic()) > 0:
            self.drain_inbox(min(0.5, remaining))

    def wait_for_startup_state(self) -> None:
        deadline = time.monotonic() + STARTUP_TIMEOUT_S
        while (self.stock is None or self.camera_position is None) and time.monotonic() < deadline:
            self.drain_inbox(0.5)
        if self.stock is None or self.camera_position is None:
            raise RuntimeError("no f/i/stock or i/ptu/pos message within the startup timeout")

    def run(self, max_minutes: float, assume_yes: bool) -> str:
        """Record the scenario; returns why recording ended."""
        try:
            with ExitStack() as recorders:
                return self.record(recorders, max_minutes, assume_yes)
        except KeyboardInterrupt:
            return END_INTERRUPTED
        except (RuntimeError, OSError) as error:
            return f"aborted: {error}"
        finally:
            # Read after NES has stopped: its sinks only flush then.
            if self.nes is not None:
                self.nes_errors = self.nes.errors()
                self.nes_line_counts = self.nes.line_counts()

    def record(self, recorders: ExitStack, max_minutes: float, assume_yes: bool) -> str:
        if self.recorder != "python":
            nes = recorders.enter_context(self.nes_capture_factory(self.out_dir))
            self.nes = nes
        self.capture.start()
        recorders.callback(self.capture.stop)

        if self.nes is not None:
            self.drain_inbox_for(NES_REJECTION_WAIT_S)
            if errors := self.nes.errors():
                return f"aborted: NES rejected a query: {errors[0]}"

        self.wait_for_startup_state()
        assert self.stock is not None
        if self.colour is not None:
            slot = raw_stock_slot(self.stock, self.colour)
            if slot is None:
                return f"aborted: no RAW {self.colour} workpiece in stock"
            print(f"order {self.colour} (stock slot {slot}), camera {self.camera_mode}, output {self.out_dir}")
            prompt = "Press Enter to place the order, Ctrl-C to cancel: "
        else:
            print(f"raw material delivery, camera {self.camera_mode}, output {self.out_dir}")
            prompt = "Press Enter, then insert the raw material: "

        if self.dry_run:
            print("[dry run] no order is placed and the camera is not moved")
        elif not assume_yes:
            input(prompt)

        if self.camera_mode.startswith("fixed:"):
            self.point_camera_at(self.camera_mode.removeprefix("fixed:"))
        # Again, since the prompt can take any length of time and a recorder
        # that died meanwhile would leave the order unrecorded.
        if self.nes is not None and (errors := self.nes.errors()):
            return f"aborted: NES failed before the start: {errors[0]}"

        if (self.sweep is not None or self.tracker is not None) and not self.dry_run:
            # Every run starts from the same pose, so recordings line up.
            try:
                self.send_camera_home()
            except OSError as error:
                return f"aborted: camera did not take the home command: {error}"
            self.drain_inbox_for(POSITION_FEED_LAG_S)
            self.drain_inbox(0.0)
            self.check_feed_shows_home()

        # Only what the stations do from here on decides when the run is
        # over; whatever ran before the start belongs to something else.
        started_at = time.monotonic()
        self.seen_activity = bool(self.active_stations)
        self.last_activity_at = started_at
        if self.colour is not None and not self.dry_run:
            print("placed:", self.place_order_fn(self.colour), flush=True)
        if self.tracker is not None:
            self.point_camera_at(self.tracker.start())

        end_reason = self.wait_for_end(started_at, max_minutes)
        if not self.dry_run:
            try:
                self.send_camera_home()
            except OSError as error:
                self.camera_errors.append(f"home: {error}")
        return end_reason

    def wait_for_end(self, started_at: float, max_minutes: float) -> str:
        hard_cap = started_at + max_minutes * 60
        while True:
            self.drain_inbox(0.5)
            now = time.monotonic()
            if self.sweep is not None and (waypoint := self.sweep.due(now)) is not None:
                self.point_camera_at(waypoint)
            if self.tracker is not None and (pose := self.tracker.due(now)) is not None:
                self.point_camera_at(pose)
            if self.dry_run and now - started_at > DRY_RUN_SECONDS:
                return "dry run finished"
            idle_for = now - self.last_activity_at
            if self.seen_activity and not self.active_stations and idle_for >= IDLE_AFTER_ACTIVITY_S:
                return f"all stations idle for {IDLE_AFTER_ACTIVITY_S:.0f} s"
            if now > hard_cap:
                return f"hard cap of {max_minutes} min reached"


def validated_camera_mode(camera: str) -> str:
    if camera in ("track", "sweep", "follow"):
        return camera
    if not camera.startswith("fixed:"):
        raise ValueError('--camera must be "track", "sweep", "follow" or "fixed:<named position>"')
    named_position(camera.removeprefix("fixed:"))
    return camera


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("scenario", choices=SCENARIOS)
    parser.add_argument(
        "--camera",
        default="track",
        help='"track" (keep the workpiece in view, default), "sweep" (step through the station '
        'poses regardless of the factory), "follow" (point at each station as it turns '
        'active) or "fixed:<named position>"',
    )
    parser.add_argument(
        "--recorder",
        choices=RECORDERS,
        default="both",
        help="nes: NES sink files; python: raw payloads; both (default): NES files plus raw/",
    )
    parser.add_argument("--max-minutes", type=float, default=10.0)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--yes", action="store_true", help="do not wait for Enter")
    args = parser.parse_args()

    try:
        camera_mode = validated_camera_mode(args.camera)
    except (ValueError, KeyError) as error:
        parser.error(str(error))

    label = args.scenario.lower() + ("-dryrun" if args.dry_run else "")
    out_dir = new_run_dir("order_run", label, "live")
    order_run = OrderRun(args.scenario, camera_mode, args.recorder, out_dir, args.dry_run)

    started = generate_ts()
    end_reason = "crashed"
    try:
        end_reason = order_run.run(args.max_minutes, args.yes)
    except Exception as error:
        end_reason = f"crashed: {error!r}"
        raise
    finally:
        # Also after a crash: an order may be running, and the manifest is
        # what says which recording this is and how far it got.
        details: dict[str, object] = {
            "scenario": args.scenario,
            "camera": camera_mode,
            "recorder": args.recorder,
            "dry_run": args.dry_run,
            "started": started,
            "ended": generate_ts(),
            "end_reason": end_reason,
            "order_states": order_run.order_states,
            "sweep_waypoints": list(order_run.sweep.waypoints) if order_run.sweep else [],
            "sweep_dwell_s": order_run.sweep.dwell_s if order_run.sweep else None,
            "camera_moves": order_run.camera_moves,
            "camera_errors": order_run.camera_errors,
            "position_feed_is_trusted": order_run.position_feed_is_trusted,
            "nes_errors": order_run.nes_errors,
            "nes_line_counts": order_run.nes_line_counts,
            "raw_message_counts": dict(order_run.capture.message_counts),
        }
        write_manifest(out_dir, "order_run", "live", details)
    print("ended:", end_reason)
    for name, count in order_run.nes_line_counts.items():
        print(f"{count:7d} lines  {name}")
    for nes_error in order_run.nes_errors:
        print(f"nes-repl: {nes_error}")


if __name__ == "__main__":
    main()
