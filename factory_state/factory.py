"""The factory as a whole: its stations, its rack, and the orders that change them."""

import heapq
import itertools
import random
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace

from factory_state.order_plan import (
    ORDER_STEPS,
    SLOT_STEPS,
    STATION_STEPS,
    TAG_READ,
    TAG_STEPS,
    OrderPlan,
    Plans,
)
from factory_state.pace import Pace
from factory_state.station import IDLE, STATIONS, StationState

# Slot -> colour, as the 3D model has it: three of each, and as recorded except for C1, which was empty then.
FULL_RACK = {
    "A1": "white",
    "A2": "white",
    "A3": "white",
    "B1": "blue",
    "B2": "red",
    "B3": "red",
    "C1": "red",
    "C2": "blue",
    "C3": "blue",
}


class NoWorkpieceError(ValueError):
    """There is no piece in the rack for this order."""


@dataclass(frozen=True)
class Slot:
    colour: str
    # full; out: its container is on the way; empty: only the container is there.
    place: str = "full"


@dataclass(frozen=True)
class OrderState:
    state: str = "WAITING_FOR_ORDER"
    colour: str = ""


@dataclass(frozen=True)
class Tag:
    """What the NFC reader at the delivery reads: when the piece was where, as (code, time)."""

    slot: str
    colour: str
    history: tuple[tuple[int, float], ...]


@dataclass(frozen=True)
class PlacedOrder:
    plan: OrderPlan
    start_s: float
    pace: Pace

    @property
    def end_s(self) -> float:
        return self.start_s + self.pace.duration_s


class Factory:
    """The state at the time of the last advance(). The time is that of the caller, in seconds, and only rises."""

    def __init__(
        self,
        plans: Plans,
        rack: Mapping[str, str] | None = None,
        rng: random.Random | None = None,
    ) -> None:
        self.plans = plans
        # With it the orders take different times, as the real ones do; without it each is a usual one.
        self.rng = rng
        self.rack = dict(FULL_RACK if rack is None else rack)
        self.reset()

    def reset(self) -> None:
        """No orders, a full rack, every station at rest."""
        self.stations: dict[str, StationState] = dict.fromkeys(STATIONS, IDLE)
        self.stock = {slot: Slot(colour) for slot, colour in self.rack.items()}
        self.order = OrderState()
        # In the order in which they were placed, also those that are over.
        self.orders: list[PlacedOrder] = []
        # (when, number, change). The number keeps changes of one moment in the order they were planned in.
        self._to_come: list[tuple[float, int, Callable[[], Tag | None]]] = []
        self._numbers = itertools.count()

    def place_order(
        self, colour: str, now_s: float, slot: str | None = None
    ) -> PlacedOrder:
        """Take the first piece of this colour, or the one in slot. The order starts when the one before it is over."""
        taken = {order.plan.slot for order in self.orders}
        # The real factory does not get a slot either. In six of seven recorded orders it took the first one of the
        # colour; once (TwoOrdersComplete, white) it took A3 with another in A1. Its rule is not known.
        wanted = [
            name
            for name, colour_there in sorted(self.rack.items())
            if colour_there == colour and name not in taken and slot in (None, name)
        ]
        if not wanted:
            raise NoWorkpieceError(f"no {colour} piece in {slot or 'the rack'}")
        plan = self.plans[wanted[0]][colour]
        start_s = max(now_s, self.orders[-1].end_s) if self.orders else now_s
        order = PlacedOrder(plan, start_s, Pace.of(plan, self.rng))
        self.orders.append(order)
        self._plan(order)
        return order

    def advance(self, now_s: float) -> list[Tag]:
        """Everything that happens until now_s; the tags that were read meanwhile."""
        read = []
        while self._to_come and self._to_come[0][0] <= now_s:
            _, _, change = heapq.heappop(self._to_come)
            tag = change()
            if tag is not None:
                read.append(tag)
        return read

    def movement(self, now_s: float) -> tuple[float, float]:
        """Where a view of all orders, one after the other, is at now_s, and how fast it goes on: seconds of the
        movement, without the time between the orders, in which nothing moves."""
        before_s = 0.0
        for order in self.orders:
            if now_s < order.end_s:
                since_s = max(0.0, now_s - order.start_s)
                return before_s + order.pace.plan(since_s), order.pace.rate(since_s)
            before_s += order.plan.duration_s
        return before_s, 0.0

    def _plan(self, order: PlacedOrder) -> None:
        plan = order.plan

        def at(moment: str, after_s: float) -> float:
            return order.start_s + order.pace.real(plan.at(moment)) + after_s

        def later(when_s: float, change: Callable[[], Tag | None]) -> None:
            heapq.heappush(self._to_come, (when_s, next(self._numbers), change))

        def station(name: str, state: StationState) -> Callable[[], None]:
            return lambda: self.stations.update({name: state})

        def stage(state: str) -> Callable[[], None]:
            # Between two orders no colour is named.
            colour = "" if state == "WAITING_FOR_ORDER" else plan.colour
            return lambda: setattr(self, "order", OrderState(state, colour))

        def place(where: str) -> Callable[[], None]:
            return lambda: self.stock.update(
                {plan.slot: replace(self.stock[plan.slot], place=where)}
            )

        later(order.start_s, stage("ORDERED"))
        # All pieces are set down at one place, so somebody has taken the last one by now.
        later(order.start_s, station("dso", IDLE))
        for moment, after_s, name, state in STATION_STEPS:
            later(at(moment, after_s), station(name, state))
        for moment, after_s, name in ORDER_STEPS:
            later(at(moment, after_s), stage(name))
        for moment, after_s, where in SLOT_STEPS:
            later(at(moment, after_s), place(where))
        history = tuple(
            (code, at(moment, after_s)) for moment, after_s, code in TAG_STEPS
        )
        later(at(TAG_READ, 0.0), lambda: Tag(plan.slot, plan.colour, history))
