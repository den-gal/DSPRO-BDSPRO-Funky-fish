"""The state of the factory during orders: the same steps as in the recordings of the real one."""

import csv
import itertools
import json
from pathlib import Path

import pytest

from factory_state.factory import Factory, NoWorkpieceError
from factory_state.order_plan import OrderPlan, load_plans
from factory_state.station import STATIONS, StationState
from settings import REPO_ROOT

PLANS = load_plans()
RECORDED = REPO_ROOT / "datasets" / "recorded"
GIVEN = REPO_ROOT / "datasets" / "given"
State = tuple[int, bool, str]


def without_repeats(states: list[State]) -> list[State]:
    return [state for i, state in enumerate(states) if i == 0 or state != states[i - 1]]


def recorded_states(dataset: Path) -> dict[str, list[tuple[float, State]]]:
    """Station -> what it reported and when, seconds."""
    found: dict[str, list[tuple[float, State]]] = {name: [] for name in STATIONS}
    with (dataset / "factory_station_state.csv").open() as file:
        for ts, station, code, _, active, target in list(csv.reader(file))[1:]:
            state = (int(code), active == "true", target)
            found[station].append((int(ts) / 1000, state))
    return found


def modelled(plan: OrderPlan) -> dict[str, list[tuple[float, State]]]:
    """The same of one order in the factory of factory_state, seen every 0.1 s."""
    factory = Factory({plan.slot: {plan.colour: plan}}, {plan.slot: plan.colour})
    factory.place_order(plan.colour, 0.0)
    found: dict[str, list[tuple[float, State]]] = {name: [] for name in STATIONS}
    for tenth in range(int(10 * plan.duration_s) + 1):
        factory.advance(tenth / 10)
        for name, state in factory.stations.items():
            found[name].append((tenth / 10, (state.code, state.active, state.target)))
    return found


@pytest.mark.parametrize("station", ["hbw", "vgr", "mpo", "sld"])
def test_each_station_goes_through_the_recorded_states(station: str) -> None:
    ours = without_repeats([s for _, s in modelled(PLANS["C1"]["blue"])[station]])
    recorded = recorded_states(RECORDED / "order_blue_20261130")[station]
    assert ours == without_repeats([s for _, s in recorded])
    # Two orders one after the other: the same steps twice, from the same rest.
    two = without_repeats(
        [s for _, s in recorded_states(GIVEN / "TwoOrdersComplete")[station]]
    )
    first, second = PLANS["B2"]["red"], PLANS["A1"]["white"]
    states = [s for plan in (first, second) for _, s in modelled(plan)[station]]
    assert without_repeats(states) == two


def test_the_states_change_when_the_real_ones_do() -> None:
    """The model needs 145 s where the factory needed 159, so they drift apart, but by no more than this."""
    recording = json.loads(
        (
            REPO_ROOT / "assets/factory_24v/timelines/order_white_20261130.json"
        ).read_text()
    )
    changes: dict[str, list[tuple[float, State]]] = {name: [] for name in STATIONS}
    for time, name, *state in recording["recorded"]["states"]:
        if name in changes:
            code, active, target = state
            # A message is about 1.3 s old, and the state it tells up to 2 s older.
            changes[name].append((time - 2.3, (code, active, target)))
    ours = modelled(PLANS["A1"]["white"])
    for station in ("hbw", "vgr", "mpo", "sld"):
        begun = [
            (time, state)
            for (time, state), (_, before) in zip(ours[station][1:], ours[station])
            if state != before
        ]
        # The first recorded state is the rest before the order. The file ends before the last message of the gripper.
        recorded = changes[station][1:]
        assert len(recorded) >= len(begun) - 1
        for (time, state), (then, real) in zip(begun, recorded):
            assert state == real
            assert abs(time - then) < 21, f"{station} {state}: {time} and {then}"


@pytest.mark.parametrize("slot", PLANS)
def test_no_state_is_too_short_to_be_seen(slot: str) -> None:
    """The factory is asked every 2 s. A shorter state would be told in one order and not in the next."""
    for colour, plan in PLANS[slot].items():
        for station, seen in modelled(plan).items():
            changes = [
                time
                for (time, state), (_, before) in zip(seen[1:], seen)
                if state != before
            ]
            for begin, end in itertools.pairwise(changes):
                assert end - begin > 2.1, f"{slot} {colour} {station} from {begin}"


def test_the_delivery_is_occupied_until_the_piece_is_taken_away() -> None:
    factory = Factory(PLANS)
    factory.place_order("white", 0.0)
    factory.advance(PLANS["A1"]["white"].duration_s)
    assert factory.stations["dso"] == StationState(code=0)
    # Every order sets its piece down at the same place, so somebody took the last one.
    factory.place_order("red", 500.0)
    factory.advance(500.0)
    assert factory.stations["dso"] == StationState(code=1)


def test_the_first_slot_of_the_colour_is_taken_as_the_real_factory_does() -> None:
    factory = Factory(PLANS)
    assert factory.place_order("white", 0.0).plan.slot == "A1"
    assert factory.place_order("white", 1.0).plan.slot == "A2"
    assert factory.place_order("blue", 1.0, slot="C3").plan.slot == "C3"


def test_orders_wait_for_the_one_before_them() -> None:
    factory = Factory(PLANS)
    first, second = factory.place_order("white", 10.0), factory.place_order("red", 11.0)
    assert first.start_s == 10.0
    assert second.start_s == 10.0 + first.plan.duration_s
    factory.advance(second.start_s - 0.1)
    assert factory.order.colour != "red"
    factory.advance(second.start_s)
    assert (factory.order.state, factory.order.colour) == ("ORDERED", "red")


def test_a_colour_that_is_not_there_changes_nothing() -> None:
    factory = Factory(PLANS)
    for _ in range(3):
        factory.place_order("blue", 0.0)
    with pytest.raises(NoWorkpieceError, match="blue"):
        factory.place_order("blue", 0.0)
    with pytest.raises(NoWorkpieceError, match="A1"):
        factory.place_order("blue", 0.0, slot="A1")
    assert len(factory.orders) == 3


def test_the_order_and_the_stock_follow_the_piece() -> None:
    factory = Factory(PLANS)
    moments = PLANS["A1"]["white"].moments
    factory.place_order("white", 0.0)
    seen: list[tuple[float, str, str]] = []
    for tenth in range(1500):
        factory.advance(tenth / 10)
        now = (factory.order.state, factory.stock["A1"].place)
        if not seen or seen[-1][1:] != now:
            seen.append((tenth / 10, *now))
    assert [entry[1:] for entry in seen] == [
        ("ORDERED", "full"),
        ("ORDERED", "out"),
        ("ORDERED", "empty"),
        ("IN_PROCESS", "empty"),
        ("SHIPPED", "empty"),
        ("WAITING_FOR_ORDER", "empty"),
    ]
    assert seen[1][0] == pytest.approx(moments["container_out"], abs=0.1)
    assert seen[4][0] == pytest.approx(moments["puck_delivered"], abs=0.1)
    assert factory.stock["A2"].place == "full"


def test_the_tag_tells_when_the_piece_was_where() -> None:
    factory = Factory(PLANS)
    factory.place_order("white", 100.0)
    read = [tag for tenth in range(1500) for tag in factory.advance(100 + tenth / 10)]
    assert len(read) == 1
    tag = read[0]
    assert (tag.colour, tag.slot) == ("white", "A1")
    assert [code for code, _ in tag.history] == [400, 500, 600, 700, 800]
    times = [time for _, time in tag.history]
    assert times == sorted(times) and times[0] > 100


def test_the_state_does_not_depend_on_how_often_one_looks() -> None:
    often, once = Factory(PLANS), Factory(PLANS)
    for factory in (often, once):
        factory.place_order("red", 0.0)
        factory.place_order("blue", 5.0)
    for second in range(200):
        often.advance(float(second))
    once.advance(199.0)
    assert (often.stations, often.order, often.stock) == (
        once.stations,
        once.order,
        once.stock,
    )


def test_a_reset_fills_the_rack_and_ends_all_orders() -> None:
    factory = Factory(PLANS)
    factory.place_order("white", 0.0)
    factory.advance(60.0)
    factory.reset()
    fresh = Factory(PLANS)
    assert (factory.stations, factory.order, factory.stock, factory.orders) == (
        fresh.stations,
        fresh.order,
        fresh.stock,
        fresh.orders,
    )


def test_the_rack_is_that_of_the_3d_model() -> None:
    names = json.dumps(
        json.loads(
            (REPO_ROOT / "assets/factory_24v/timelines/orders.json").read_text()
        )["orders"]
    )
    for slot, place in Factory(PLANS).stock.items():
        # A puck of the model has its slot and its colour in its name.
        assert f'"workpiece_{slot}_{place.colour}"' in names
