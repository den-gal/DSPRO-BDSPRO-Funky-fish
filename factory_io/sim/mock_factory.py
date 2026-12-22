"""The factory of the simulation: every station and the camera behind the real topics, on the mock broker.

Takes an order from f/o/order, as the dashboard sends it, and sends what the real factory
sends while it makes that order: f/i/state/NAME for six stations, f/i/stock, f/i/order and the tag on
f/i/nfc/ds. The camera takes o/ptu and reports as in factory_io.sim.mock_camera, of which this
command has all options.

    uv run python -m factory_io.sim.mock_factory
    mosquitto_pub -t f/o/order -m '{"type": "WHITE", "ts": "2026-12-22T10:00:00.000Z"}'

It also serves the 3D model (http://localhost:8137/factory). The page only shows this factory: it plays the
order that runs here, and a click on a slot sends an order. The frames on i/cam are the model
seen by its camera, so they need the open page; --room-view and --frames do without.

What each station reports, and when, is in factory_state/. This module adds how it is told:

- A station is asked every 2 s, and the answer arrives more than a second later. So a change shows
  up to 4 s late, as on site. ts is the time of the question.
- f/i/order is sent at once, and every second while the order is IN_PROCESS.
- One order at a time. A second one waits; what the real factory does with it is not known.

It is a normal order each time: nothing fails, and every order of a slot and colour takes the same time, that of
the 3D model. It is too fast: until the delivery the four recorded orders needed 152 to 182 s, the model
133 to 153 s, 19 to 33 s less for the same slot. So do not learn step durations from it. i/bme680 and i/ldr are not sent.
"""

import heapq
import itertools
import json
import random
import sys
import threading
import time
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

from factory_io.camera.ptu_client import PTU_COMMAND_TOPIC
from factory_io.sim.broker_loop import Message, Timer, serve
from factory_io.sim.mock_camera import MockCamera, argument_parser, run_mock
from factory_state.factory import Factory, NoWorkpieceError, Slot, Tag
from factory_state.order_plan import Plans, load_plans

ORDER_COMMAND_TOPIC = "f/o/order"
ORDER_TOPIC = "f/i/order"
STATE_TOPIC = "f/i/state/"
STOCK_TOPIC = "f/i/stock"
# The real factory sends the tag on both, in this order.
TAG_TOPICS = ("fl/i/nfc/ds", "f/i/nfc/ds")

# All measured on datasets/recorded/order_white_20261130.
STATE_INTERVAL_S = 2.0
STATE_LATENCY_S = (1.0, 1.7)
# The answers of one round come one after the other.
BETWEEN_ANSWERS_S = 0.02
IN_PROCESS_INTERVAL_S = 1.0
# How often the state is looked at: well below the interval of anything that is sent.
STEP_S = 0.1
# The tag also says when the piece came, was checked and went into the rack.
ARRIVAL_CODES = (100, 200, 300)


class MockFactory:
    """The factory of factory_state on MQTT. Orders, timers and the page call it from different threads."""

    def __init__(
        self,
        plans: Plans,
        camera: MockCamera | None = None,
        clock: Callable[[], float] = time.monotonic,
        seed: int | None = None,
    ) -> None:
        self.state = Factory(plans)
        self.camera = camera
        self._clock = clock
        self._rng = random.Random(seed)
        self._lock = threading.Lock()
        # (when, number, message); the number keeps messages of one moment in order.
        self._outbox: list[tuple[float, int, Message]] = []
        self._numbers = itertools.count()
        # ts of an order from the page -> the slot that was clicked, which the message does not name.
        self._clicked: dict[str, str] = {}
        self._runs = 0
        self._begin()

    def _begin(self) -> None:
        self._zero = self._clock()
        self._zero_date = datetime.now(UTC)
        self._runs += 1
        self._states_due = 0.0
        self._order_due = 0.0
        self._order_sent = self.state.order

    def _now(self) -> float:
        """Seconds since this run began, the time of self.state."""
        return self._clock() - self._zero

    def _date(self, now_s: float) -> str:
        date = self._zero_date + timedelta(seconds=now_s)
        return date.isoformat(timespec="milliseconds").replace("+00:00", "Z")

    def _send(self, at_s: float, topic: str, payload: dict[str, Any]) -> None:
        message = (topic, json.dumps(payload))
        heapq.heappush(self._outbox, (at_s, next(self._numbers), message))

    # --- What comes in ---

    def handle_order(self, payload: bytes) -> bool:
        """Start the order of one f/o/order payload; False if it names no piece that is there."""
        try:
            command = json.loads(payload)
            colour = command["type"].lower()
            ts = command.get("ts")
        except ValueError, KeyError, TypeError, AttributeError:
            return False
        with self._lock:
            slot = self._clicked.pop(ts, None) if isinstance(ts, str) else None
            try:
                self.state.place_order(colour, self._now(), slot)
            except NoWorkpieceError as error:
                print(f"mock factory: {error}", file=sys.stderr, flush=True)
                return False
        return True

    def handle_page(self, request: dict[str, Any]) -> str:
        """Do what somebody clicked on the page; why not, or '' if it is done."""
        with self._lock:
            match request:
                case {"do": "order", "slot": str(slot), "colour": str(colour)}:
                    ordered = {order.plan.slot for order in self.state.orders}
                    if self.state.rack.get(slot) != colour or slot in ordered:
                        return f"no {colour} piece in {slot}"
                    # Over the broker and back, so that everybody who listens hears of the order.
                    ts = self._date(self._now())
                    self._clicked[ts] = slot
                    command = {"type": colour.upper(), "ts": ts}
                    self._send(self._now(), ORDER_COMMAND_TOPIC, command)
                    return ""
                case {"do": "reset"}:
                    self.state.reset()
                    self._outbox.clear()
                    self._clicked.clear()
                    self._begin()
                    return ""
                case _:
                    return f"the mock factory cannot do {request.get('do')!r}"

    # --- What goes out ---

    def messages(self) -> list[Message]:
        """Everything that is due by now."""
        with self._lock:
            now = self._now()
            for tag in self.state.advance(now):
                self._send_tag(now, tag)
            self._send_order(now)
            if now >= self._states_due:
                self._states_due = now + STATE_INTERVAL_S
                self._send_states(now)
            due = []
            while self._outbox and self._outbox[0][0] <= now:
                due.append(heapq.heappop(self._outbox)[2])
            return due

    def _send_order(self, now: float) -> None:
        order = self.state.order
        repeats = order.state == "IN_PROCESS" and now >= self._order_due
        if order == self._order_sent and not repeats:
            return
        self._order_sent = order
        self._order_due = now + IN_PROCESS_INTERVAL_S
        payload = {"ts": self._date(now), "state": order.state}
        self._send(now, ORDER_TOPIC, payload | {"type": order.colour.upper()})

    def _send_states(self, now: float) -> None:
        """Ask every station once. The answers say what is true now and arrive later."""
        arrives = now + self._rng.uniform(*STATE_LATENCY_S)
        ts = self._date(now)
        for name, state in self.state.stations.items():
            payload = {
                "ts": ts,
                "station": name,
                "code": state.code,
                "description": "",
                "active": state.active,
                "target": state.target,
            }
            self._send(arrives, STATE_TOPIC + name, payload)
            arrives += BETWEEN_ANSWERS_S
        items = [self._stock_item(name, slot) for name, slot in self._slots()]
        self._send(arrives, STOCK_TOPIC, {"ts": ts, "stockItems": items})

    def _slots(self) -> list[tuple[str, Slot]]:
        return sorted(self.state.stock.items())

    def _piece_id(self, name: str) -> str:
        """An id in the form of the real tags, the same for a slot in every run."""
        number = [slot for slot, _ in self._slots()].index(name)
        return f"04{0xC34892186580 + number:012x}"

    def _stock_item(self, name: str, slot: Slot) -> dict[str, Any]:
        if slot.place == "out":
            return {"workpiece": {}, "location": ""}
        if slot.place == "empty":
            return {"workpiece": {"id": "0", "state": "", "type": ""}, "location": name}
        piece = {"state": "RAW", "type": slot.colour.upper()}
        return {"workpiece": {"id": self._piece_id(name)} | piece, "location": name}

    def _send_tag(self, now: float, tag: Tag) -> None:
        # The pieces were in the rack before this run.
        arrived = [{"ts": self._date(0.0), "code": code} for code in ARRIVAL_CODES]
        made = [{"ts": self._date(at_s), "code": code} for code, at_s in tag.history]
        piece = {"type": tag.colour.upper(), "id": self._piece_id(tag.slot)}
        payload = {
            "ts": self._date(now),
            "history": arrived + made,
            "workpiece": piece | {"state": "PROCESSED"},
        }
        for topic in TAG_TOPICS:
            self._send(now, topic, payload)

    def view(self) -> dict[str, Any]:
        """What a view needs to show this factory. It decides nothing itself: it plays these orders at this time."""
        with self._lock:
            now = self._now()
            stations = [
                [name, state.code, state.active, state.target]
                for name, state in self.state.stations.items()
            ]
            order = self.state.order
            return {
                # Another one means: forget everything, this is a new factory.
                "run": f"{self._zero_date.isoformat()} {self._runs}",
                "now": round(now, 3),
                "orders": [
                    {
                        "slot": order.plan.slot,
                        "colour": order.plan.colour,
                        "start": round(order.start_s, 3),
                    }
                    for order in self.state.orders
                ],
                "rack": self.state.rack,
                "states": [*stations, ["order", order.state, order.colour.upper()]],
            }

    def run(self, host: str, port: int, stop: threading.Event) -> None:
        """Serve all topics on the broker until stop is set."""
        handlers = {ORDER_COMMAND_TOPIC: self.handle_order}
        timers = [Timer(STEP_S, self.messages)]
        if self.camera is not None:
            handlers[PTU_COMMAND_TOPIC] = self.camera.handle_command
            timers += self.camera.timers()
        serve(host, port, stop, handlers, timers)


def with_page(arguments: list[str]) -> list[str]:
    """The options of the mock camera, with the page and the picture of the model unless others are asked for."""
    args = argument_parser(__doc__).parse_args(arguments)
    if not (args.frames or args.room_view or args.model_view):
        arguments = [*arguments, "--model-view"]
    return arguments if args.viewer is not None else [*arguments, "--viewer"]


def main() -> int:
    arguments = with_page(sys.argv[1:])
    plans = load_plans()
    return run_mock(arguments, lambda camera: MockFactory(plans, camera))


if __name__ == "__main__":
    sys.exit(main())
