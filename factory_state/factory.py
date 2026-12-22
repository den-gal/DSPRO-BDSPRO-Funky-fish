"""The factory as a whole: its stations, its rack, and the orders that change them."""

import heapq
import itertools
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

    @property
    def end_s(self) -> float:
        return self.start_s + self.plan.duration_s


class Factory:
    """The state at the time of the last advance(). The time is that of the caller, in seconds, and only rises."""

    def __init__(self, plans: Plans, rack: Mapping[str, str] | None = None) -> None:
        self.plans = plans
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
        order = PlacedOrder(plan, start_s)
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

    def _plan(self, order: PlacedOrder) -> None:
        plan, start_s = order.plan, order.start_s

        def later(after_s: float, change: Callable[[], Tag | None]) -> None:
            heapq.heappush(
                self._to_come, (start_s + after_s, next(self._numbers), change)
            )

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

        later(0.0, stage("ORDERED"))
        # All pieces are set down at one place, so somebody has taken the last one by now.
        later(0.0, station("dso", IDLE))
        for moment, after_s, name, state in STATION_STEPS:
            later(plan.at(moment, after_s), station(name, state))
        for moment, after_s, name in ORDER_STEPS:
            later(plan.at(moment, after_s), stage(name))
        for moment, after_s, where in SLOT_STEPS:
            later(plan.at(moment, after_s), place(where))
        history = tuple(
            (code, start_s + plan.at(moment, after_s))
            for moment, after_s, code in TAG_STEPS
        )
        later(plan.at(TAG_READ), lambda: Tag(plan.slot, plan.colour, history))
