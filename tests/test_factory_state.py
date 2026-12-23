"""The state of the factory during orders: the same steps as in the recordings of the real one."""

import csv
import itertools
import json
import random
from pathlib import Path

import pytest

from factory_state.factory import Factory, NoWorkpieceError
from factory_state.order_plan import OrderPlan, load_plans
from factory_state.pace import Pace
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
    for tenth in range(int(10 * factory.orders[0].end_s) + 1):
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


def begun(states: list[tuple[float, State]]) -> list[tuple[float, State]]:
    """When each state began. The first one is the rest before the order."""
    return [
        (time, state)
        for (time, state), (_, before) in zip(states[1:], states)
        if state != before
    ]


# Two orders with the slot they took. Where the sorting took another time than the usual one, all that follows
# is as much later; that is how far apart they may be.
@pytest.mark.parametrize(
    ("dataset", "first", "last", "slot", "colour", "apart_s"),
    [
        (RECORDED / "order_blue_20261130", 0, 1e9, "C1", "blue", 4.0),
        (GIVEN / "TwoOrdersComplete", 0, 205, "B2", "red", 4.0),
        (GIVEN / "TwoOrdersComplete", 205, 1e9, "A3", "white", 4.0),
    ],
)
def test_the_states_change_when_the_real_ones_do(
    dataset: Path, first: float, last: float, slot: str, colour: str, apart_s: float
) -> None:
    recorded = recorded_states(dataset)
    zero = min(states[0][0] for states in recorded.values())
    real = {
        name: begun([(t - zero, s) for t, s in states if first <= t - zero <= last])
        for name, states in recorded.items()
    }
    ours = {
        name: begun(states) for name, states in modelled(PLANS[slot][colour]).items()
    }
    # Both from the moment the warehouse begins.
    real_zero, our_zero = real["hbw"][0][0], ours["hbw"][0][0]
    # From the bin to the delivery these three took up to 14 s longer than the five orders since.
    until = {"hbw": 9, "vgr": 6, "mpo": 9, "sld": 9}
    for name, count in until.items():
        for (time, state), (then, was) in zip(ours[name][:count], real[name][:count]):
            assert state == was
            assert abs((time - our_zero) - (then - real_zero)) < apart_s, (
                f"{name} {state}: {time - our_zero:.1f} and {then - real_zero:.1f}"
            )


def test_the_whole_order_takes_as_long_as_the_real_one() -> None:
    """The recorded white order: 152 s from the start of the warehouse to the delivery."""
    ours = begun(modelled(PLANS["A1"]["white"])["dso"])
    start = begun(modelled(PLANS["A1"]["white"])["hbw"])[0][0]
    assert ours[0][0] - start == pytest.approx(152, abs=3)


def test_orders_differ_in_time_as_the_real_ones_do() -> None:
    plan = PLANS["B1"]["red"]
    paces = [Pace.of(plan, random.Random(seed)) for seed in range(200)]

    def spread(moment: str, after: str) -> tuple[float, float]:
        times = [
            pace.real(plan.at(moment)) - pace.real(plan.at(after)) for pace in paces
        ]
        return min(times), max(times)

    # The sorting varies much, the oven hardly. Both within what was recorded.
    low, high = spread("vgr_to_bin", "on_sld_belt")
    assert 6.8 <= low < 8 and 12 < high <= 13.8
    low, high = spread("on_sld_belt", "puck_in_oven")
    assert high - low < 1.5
    typical = Pace.of(plan)
    assert Pace.of(plan) == typical


def test_the_pace_maps_the_movement_to_real_time_and_back() -> None:
    plan = PLANS["A3"]["white"]
    pace = Pace.of(plan, random.Random(1))
    times = [pace.real(second) for second in range(int(plan.duration_s) + 1)]
    assert all(b > a for a, b in itertools.pairwise(times))
    for second, time in enumerate(times):
        assert pace.plan(time) == pytest.approx(second)
    # After the order the movement stands still.
    assert pace.plan(pace.duration_s + 100) == plan.duration_s
    assert pace.rate(pace.duration_s + 100) == 0
    middle = pace.duration_s / 2
    step = pace.plan(middle + 0.01) - pace.plan(middle)
    assert pace.rate(middle) == pytest.approx(step / 0.01)


def test_a_view_gets_the_time_in_the_movement() -> None:
    factory = Factory(PLANS)
    assert factory.movement(50.0) == (0.0, 0.0)
    first, second = (
        factory.place_order("white", 10.0),
        factory.place_order("red", 11.0),
    )
    at, rate = factory.movement(10.0 + first.pace.real(60.0))
    assert at == pytest.approx(60.0) and 0.5 < rate < 1.2
    # The second one follows the first without a gap in the movement, whatever the clock says.
    at, _ = factory.movement(second.start_s + second.pace.real(5.0))
    assert at == pytest.approx(first.plan.duration_s + 5.0)
    end = first.plan.duration_s + second.plan.duration_s
    assert factory.movement(second.end_s + 1000) == (pytest.approx(end), 0.0)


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
    factory.advance(factory.orders[0].end_s)
    assert factory.stations["dso"] == StationState(code=0)
    # Every order sets its piece down at the same place, so somebody took the last one.
    factory.place_order("red", 500.0)
    factory.advance(500.0)
    assert factory.stations["dso"] == StationState(code=1)


def test_the_first_slot_of_the_colour_is_taken_unless_one_is_named() -> None:
    factory = Factory(PLANS)
    assert factory.place_order("white", 0.0).plan.slot == "A1"
    assert factory.place_order("white", 1.0).plan.slot == "A2"
    assert factory.place_order("blue", 1.0, slot="C3").plan.slot == "C3"


def test_orders_wait_for_the_one_before_them() -> None:
    factory = Factory(PLANS)
    first, second = factory.place_order("white", 10.0), factory.place_order("red", 11.0)
    assert first.start_s == 10.0
    assert second.start_s == first.end_s == 10.0 + first.pace.duration_s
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
    for tenth in range(1800):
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
    real = factory.orders[0].pace.real
    assert seen[3][0] == pytest.approx(real(moments["puck_in_oven"]), abs=0.6)
    # 14.2 and 15.0 s in the two recordings of this slot.
    assert seen[1][0] == pytest.approx(15, abs=1)
    assert seen[4][0] == pytest.approx(real(moments["puck_delivered"]), abs=1)
    assert factory.stock["A2"].place == "full"


def test_the_tag_tells_when_the_piece_was_where() -> None:
    factory = Factory(PLANS)
    factory.place_order("white", 100.0)
    read = [tag for tenth in range(1800) for tag in factory.advance(100 + tenth / 10)]
    assert len(read) == 1
    tag = read[0]
    assert (tag.colour, tag.slot) == ("white", "A1")
    assert [code for code, _ in tag.history] == [400, 500, 600, 700, 800]
    times = [time for _, time in tag.history]
    # As on the four recorded tags, from the first time on.
    since = [time - times[0] for time in times]
    assert since[1:3] == pytest.approx([46.8, 73.1], abs=1)
    assert times[0] > 100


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
