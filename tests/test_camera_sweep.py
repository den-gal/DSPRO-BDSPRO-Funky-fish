import pytest

from camera_control.ptu_position import named_position
from harness.experiments.order_run.camera_sweep import (
    SWEEP_DWELL_S,
    SWEEP_WAYPOINTS,
    CameraSweep,
)
from harness.experiments.order_run.run_order import POSITION_FEED_LAG_S


def test_first_call_is_first_waypoint_then_waits() -> None:
    sweep = CameraSweep(("a", "b", "c"), dwell_s=8.0)
    assert sweep.due(100.0) == "a"
    assert sweep.due(107.9) is None
    assert sweep.due(108.0) == "b"


def test_order_is_back_and_forth() -> None:
    sweep = CameraSweep(("a", "b", "c"), dwell_s=1.0)
    assert [sweep.due(float(t)) for t in range(7)] == ["a", "b", "c", "b", "a", "b", "c"]


def test_single_waypoint_repeats_nothing() -> None:
    sweep = CameraSweep(("a",), dwell_s=1.0)
    assert sweep.due(0.0) == "a"
    assert sweep.due(5.0) is None


def test_empty_waypoints_are_rejected() -> None:
    with pytest.raises(ValueError):
        CameraSweep(())


def test_waypoints_are_reachable() -> None:
    assert all(named_position(name).is_reachable() for name in SWEEP_WAYPOINTS)


def test_dwell_outlasts_position_feed_lag() -> None:
    # Each move starts from the reported position; that is only current
    # once the feed has caught up with the previous move.
    assert SWEEP_DWELL_S > POSITION_FEED_LAG_S
