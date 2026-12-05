"""Place one factory order and record everything until it is finished.

Needs the factory network. STARTS A PRODUCTION RUN (robots, conveyor, oven)
and consumes one stocked workpiece. Run from the repo root:

    uv run python -m harness.experiments.order_run.run_order WHITE --camera follow

Output goes to runs/order_run/<time>_<colour>_live/.

One order per invocation, on purpose. Use --dry-run to exercise everything
except the order and the camera commands.
"""

import argparse
import json
import queue
import time
from pathlib import Path
from typing import Any

import paho.mqtt.publish as mqtt_publish

from camera_control.ptu_client import (
    PTU_POSITION_TOPIC,
    generate_ts,
    move_camera_to,
    send_ptu,
)
from camera_control.ptu_position import NAMED_POSITIONS, PtuPosition, named_position
from harness.capture import MqttCapture
from harness.runs import new_run_dir, write_manifest
from settings import factory_broker

ORDER_COMMAND_TOPIC = "f/o/order"
ORDER_STATE_TOPIC = "f/i/order"
STOCK_TOPIC = "f/i/stock"
STATION_STATE_PREFIX = "f/i/state/"

COLOURS = ("WHITE", "RED", "BLUE")

STARTUP_TIMEOUT_S = 10.0
# The order is treated as finished once no station has been active this long.
IDLE_AFTER_ACTIVITY_S = 20.0
# i/ptu/pos lags a few seconds, so right after a move our own bookkeeping is
# more accurate than the feed.
POSITION_FEED_LAG_S = 6.0
DRY_RUN_SECONDS = 15.0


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


class OrderRun:
    def __init__(self, colour: str, camera_mode: str, out_dir: Path, dry_run: bool) -> None:
        self.colour = colour
        self.camera_mode = camera_mode
        self.out_dir = out_dir
        self.dry_run = dry_run
        # Messages are handed from the MQTT thread to the main thread, so that
        # camera commands are never published from inside an MQTT callback.
        self.inbox: queue.Queue[tuple[str, Any]] = queue.Queue()
        self.capture = MqttCapture(out_dir, listener=lambda topic, payload: self.inbox.put((topic, payload)))

        self.stock: dict[str, Any] | None = None
        self.camera_position: PtuPosition | None = None
        self.last_camera_command_at = float("-inf")
        self.camera_target_name: str | None = None
        self.active_stations: set[str] = set()
        self.seen_activity = False
        self.last_activity_at = time.monotonic()
        self.order_states: list[str] = []
        self.camera_moves: list[dict[str, object]] = []

    def handle(self, topic: str, payload: Any) -> None:
        if not isinstance(payload, dict):
            return
        if topic == STOCK_TOPIC:
            self.stock = payload
        elif topic == PTU_POSITION_TOPIC:
            if time.monotonic() - self.last_camera_command_at > POSITION_FEED_LAG_S:
                self.camera_position = PtuPosition.from_units(payload["pan"], payload["tilt"])
        elif topic == ORDER_STATE_TOPIC:
            state = str(payload.get("state"))
            if not self.order_states or self.order_states[-1] != state:
                self.order_states.append(state)
                print(f"order state: {state}", flush=True)
        elif topic.startswith(STATION_STATE_PREFIX):
            self.handle_station_state(topic.removeprefix(STATION_STATE_PREFIX), bool(payload.get("active")))

    def handle_station_state(self, station: str, active: bool) -> None:
        if active:
            self.seen_activity = True
            self.last_activity_at = time.monotonic()
            if station not in self.active_stations:
                self.active_stations.add(station)
                print(f"active: {station}", flush=True)
                if self.camera_mode == "follow":
                    self.point_camera_at(station)
        else:
            self.active_stations.discard(station)

    def point_camera_at(self, position_name: str) -> None:
        if position_name not in NAMED_POSITIONS or position_name == self.camera_target_name:
            return
        if self.camera_position is None:
            return
        target = named_position(position_name)
        self.camera_target_name = position_name
        self.camera_moves.append({"ts": generate_ts(), "to": position_name})
        if self.dry_run:
            print(f"[dry run] camera -> {position_name}", flush=True)
            return
        move_camera_to(target, self.camera_position)
        self.camera_position = target
        self.last_camera_command_at = time.monotonic()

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

    def wait_for_startup_state(self) -> None:
        deadline = time.monotonic() + STARTUP_TIMEOUT_S
        while (self.stock is None or self.camera_position is None) and time.monotonic() < deadline:
            self.drain_inbox(0.5)
        if self.stock is None or self.camera_position is None:
            raise RuntimeError("no f/i/stock or i/ptu/pos message within the startup timeout")

    def run(self, max_minutes: float, assume_yes: bool) -> str:
        """Record one order; returns why recording ended."""
        self.capture.start()
        try:
            self.wait_for_startup_state()
            assert self.stock is not None
            slot = raw_stock_slot(self.stock, self.colour)
            if slot is None:
                return f"aborted: no RAW {self.colour} workpiece in stock"

            print(f"order {self.colour} (stock slot {slot}), camera {self.camera_mode}, output {self.out_dir}")
            if self.dry_run:
                print("[dry run] no order is placed and the camera is not moved")
            elif not assume_yes:
                input("Press Enter to place the order, Ctrl-C to cancel: ")

            if self.camera_mode.startswith("fixed:"):
                self.point_camera_at(self.camera_mode.removeprefix("fixed:"))

            started_at = time.monotonic()
            if not self.dry_run:
                print("placed:", place_order(self.colour), flush=True)

            hard_cap = started_at + max_minutes * 60
            while True:
                self.drain_inbox(0.5)
                now = time.monotonic()
                if self.dry_run and now - started_at > DRY_RUN_SECONDS:
                    return "dry run finished"
                idle_for = now - self.last_activity_at
                if self.seen_activity and not self.active_stations and idle_for > IDLE_AFTER_ACTIVITY_S:
                    return f"all stations idle for {IDLE_AFTER_ACTIVITY_S:.0f} s"
                if now > hard_cap:
                    return f"hard cap of {max_minutes} min reached"
        except KeyboardInterrupt:
            return "stopped by Ctrl-C"
        finally:
            self.capture.stop()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("colour", choices=COLOURS)
    parser.add_argument(
        "--camera",
        default="follow",
        help='"follow" (point at each station as it turns active) or "fixed:<named position>"',
    )
    parser.add_argument("--max-minutes", type=float, default=10.0)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--yes", action="store_true", help="do not wait for Enter")
    args = parser.parse_args()

    if args.camera != "follow":
        if not args.camera.startswith("fixed:"):
            parser.error('--camera must be "follow" or "fixed:<named position>"')
        named_position(args.camera.removeprefix("fixed:"))

    label = args.colour.lower() + ("-dryrun" if args.dry_run else "")
    out_dir = new_run_dir("order_run", label, "live")
    order_run = OrderRun(args.colour, args.camera, out_dir, args.dry_run)

    started = generate_ts()
    end_reason = order_run.run(args.max_minutes, args.yes)
    print("ended:", end_reason)

    # Ctrl-C means stop: do not send anything further to the camera.
    if not args.dry_run and end_reason != "stopped by Ctrl-C" and not end_reason.startswith("aborted"):
        send_ptu("home", None)

    details: dict[str, object] = {
        "colour": args.colour,
        "camera": args.camera,
        "dry_run": args.dry_run,
        "started": started,
        "ended": generate_ts(),
        "end_reason": end_reason,
        "order_states": order_run.order_states,
        "camera_moves": order_run.camera_moves,
        "message_counts": dict(order_run.capture.message_counts),
    }
    write_manifest(out_dir, "order_run", "live", details)


if __name__ == "__main__":
    main()
