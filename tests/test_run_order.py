from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from types import TracebackType
from typing import Any, Self

import pytest

from camera_control.ptu_client import COMMAND_GAP_S
from camera_control.ptu_position import PtuPosition, named_position
from harness.experiments.order_run import run_order
from harness.experiments.order_run.camera_sweep import SWEEP_DWELL_S
from harness.experiments.order_run.run_order import OrderRun

STOCK_WITH_RAW_WHITE = {
    "stockItems": [
        {"location": "A1", "workpiece": {"id": "1", "type": "WHITE", "state": "RAW"}},
        {"location": "A2", "workpiece": None},
    ]
}


HBW_ACTIVE = ("f/i/state/hbw", {"station": "hbw", "active": True})
HBW_IDLE = ("f/i/state/hbw", {"station": "hbw", "active": False})


@dataclass
class Calls:
    # home / order / move, in the order they were asked of the factory.
    events: list[str] = field(default_factory=list)
    orders: list[str] = field(default_factory=list)
    ptu: list[tuple[str, int | None]] = field(default_factory=list)
    camera_moves: list[tuple[PtuPosition, PtuPosition]] = field(default_factory=list)
    mqtt_out_dirs: list[Path | None] = field(default_factory=list)
    nes_run_dirs: list[Path] = field(default_factory=list)
    nes_exited: bool = False


class FakeNesCapture:
    def __init__(self, calls: Calls, errors_by_call: list[list[str]]) -> None:
        self.calls = calls
        self.errors_by_call = errors_by_call
        self.error_calls = 0

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.calls.nes_exited = True

    def errors(self) -> list[str]:
        position = min(self.error_calls, len(self.errors_by_call) - 1)
        self.error_calls += 1
        return self.errors_by_call[position]

    def line_counts(self) -> dict[str, int]:
        # Like the real sinks: nothing is on disk until NES has stopped.
        return {"factory_cam.jsonl": 3} if self.calls.nes_exited else {}


class FakeMqttCapture:
    def __init__(self) -> None:
        self.message_counts: Counter[str] = Counter()

    def start(self) -> None:
        pass

    def stop(self) -> None:
        pass


OrderRunFactory = Callable[..., tuple[OrderRun, Calls]]


@pytest.fixture
def order_run_with_fakes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> OrderRunFactory:
    monkeypatch.setattr(run_order, "IDLE_AFTER_ACTIVITY_S", 0.0)
    monkeypatch.setattr(run_order, "POSITION_FEED_LAG_S", 0.0)
    monkeypatch.setattr(run_order, "NES_REJECTION_WAIT_S", 0.0)
    monkeypatch.setattr(run_order, "DRY_RUN_SECONDS", 0.0)

    def build(
        scenario: str,
        camera: str,
        recorder: str = "nes",
        dry_run: bool = False,
        nes_errors_by_call: list[list[str]] | None = None,
        interrupt_on_order: bool = False,
        station_activity: str = "after_start",
        camera_is_unreachable: bool = False,
        home_fails: bool = False,
    ) -> tuple[OrderRun, Calls]:
        calls = Calls()

        def place_order(colour: str) -> str:
            if interrupt_on_order:
                raise KeyboardInterrupt
            calls.events.append("order")
            calls.orders.append(colour)
            return colour

        def send_ptu(cmd: str, degree: int | None) -> str:
            if home_fails:
                raise OSError("network is unreachable")
            calls.events.append(cmd)
            calls.ptu.append((cmd, degree))
            return cmd

        def move_camera(target: PtuPosition, current: PtuPosition) -> list[str]:
            # The first sweep move happens inside the wait for the end, so
            # this is station activity that follows the start of the run.
            if station_activity == "after_start" and not calls.camera_moves:
                run.inbox.put(HBW_ACTIVE)
                run.inbox.put(HBW_IDLE)
            calls.events.append("move")
            calls.camera_moves.append((target, current))
            if camera_is_unreachable:
                raise OSError("network is unreachable")
            return []

        def nes_capture(run_dir: Path) -> FakeNesCapture:
            calls.nes_run_dirs.append(run_dir)
            return FakeNesCapture(calls, nes_errors_by_call or [[]])

        def mqtt_capture(out_dir: Path | None, listener: Any) -> FakeMqttCapture:
            calls.mqtt_out_dirs.append(out_dir)
            return FakeMqttCapture()

        run = OrderRun(
            scenario=scenario,
            camera_mode=camera,
            recorder=recorder,
            out_dir=tmp_path,
            dry_run=dry_run,
            place_order_fn=place_order,
            send_ptu_fn=send_ptu,
            move_camera_fn=move_camera,
            nes_capture_factory=nes_capture,
            mqtt_capture_factory=mqtt_capture,
        )
        run.inbox.put(("f/i/stock", STOCK_WITH_RAW_WHITE))
        run.inbox.put(("i/ptu/pos", {"pan": 0.1, "tilt": -0.07}))
        if station_activity == "before_start":
            run.inbox.put(HBW_ACTIVE)
            run.inbox.put(HBW_IDLE)
        return run, calls

    return build


def test_order_is_placed_after_home(order_run_with_fakes: OrderRunFactory) -> None:
    run, calls = order_run_with_fakes(scenario="WHITE", camera="sweep")
    assert run.run(max_minutes=1, assume_yes=True).startswith("all stations idle")
    assert calls.events[:3] == ["home", "order", "move"]
    assert calls.orders == ["WHITE"]


def test_camera_goes_home_after_a_finished_run(order_run_with_fakes: OrderRunFactory) -> None:
    run, calls = order_run_with_fakes(scenario="WHITE", camera="sweep")
    run.run(max_minutes=1, assume_yes=True)
    assert calls.ptu == [("home", None), ("home", None)]


def test_delivery_places_no_order(order_run_with_fakes: OrderRunFactory) -> None:
    run, calls = order_run_with_fakes(scenario="delivery", camera="sweep")
    run.run(max_minutes=1, assume_yes=True)
    assert calls.orders == []


def test_nes_errors_abort_before_order(order_run_with_fakes: OrderRunFactory) -> None:
    run, calls = order_run_with_fakes(
        scenario="WHITE", camera="sweep", nes_errors_by_call=[["Error encountered: x"]]
    )
    reason = run.run(max_minutes=1, assume_yes=True)
    assert reason.startswith("aborted: NES rejected a query")
    assert calls.orders == []
    assert calls.ptu == []
    assert run.nes_errors == ["Error encountered: x"]


def test_no_raw_workpiece_aborts(order_run_with_fakes: OrderRunFactory) -> None:
    run, calls = order_run_with_fakes(scenario="RED", camera="sweep")
    assert run.run(max_minutes=1, assume_yes=True) == "aborted: no RAW RED workpiece in stock"
    assert calls.orders == []
    assert calls.ptu == []


def test_sweep_moves_are_logged_with_origin(order_run_with_fakes: OrderRunFactory) -> None:
    run, calls = order_run_with_fakes(scenario="WHITE", camera="sweep")
    run.run(max_minutes=1, assume_yes=True)
    assert run.camera_moves[0]["to"] == "mpo"
    assert {"ts", "to", "from_pan_deg", "from_tilt_deg"} <= run.camera_moves[0].keys()
    target, origin = calls.camera_moves[0]
    assert target == named_position("mpo")
    assert origin == named_position("home")
    assert run.camera_moves[0]["from_pan_deg"] == named_position("home").pan_deg


def test_interrupt_closes_nes_and_sends_no_home(order_run_with_fakes: OrderRunFactory) -> None:
    run, calls = order_run_with_fakes(scenario="WHITE", camera="sweep", interrupt_on_order=True)
    assert run.run(max_minutes=1, assume_yes=True) == "stopped by Ctrl-C"
    assert calls.nes_exited
    assert calls.ptu == [("home", None)]  # the one before the order, none after


def test_nes_line_counts_are_read_after_nes_has_closed(
    order_run_with_fakes: OrderRunFactory,
) -> None:
    run, calls = order_run_with_fakes(scenario="WHITE", camera="sweep")
    run.run(max_minutes=1, assume_yes=True)
    assert calls.nes_exited
    assert run.nes_line_counts == {"factory_cam.jsonl": 3}


def test_recorder_both_puts_python_capture_in_raw(
    order_run_with_fakes: OrderRunFactory, tmp_path: Path
) -> None:
    run, calls = order_run_with_fakes(scenario="WHITE", camera="sweep", recorder="both")
    run.run(max_minutes=1, assume_yes=True)
    assert calls.mqtt_out_dirs == [tmp_path / "raw"]
    assert calls.nes_run_dirs == [tmp_path]


def test_recorder_nes_only_listens_on_mqtt(order_run_with_fakes: OrderRunFactory) -> None:
    run, calls = order_run_with_fakes(scenario="WHITE", camera="sweep", recorder="nes")
    run.run(max_minutes=1, assume_yes=True)
    assert calls.mqtt_out_dirs == [None]


def test_recorder_python_starts_no_nes(
    order_run_with_fakes: OrderRunFactory, tmp_path: Path
) -> None:
    run, calls = order_run_with_fakes(scenario="WHITE", camera="sweep", recorder="python")
    run.run(max_minutes=1, assume_yes=True)
    assert calls.mqtt_out_dirs == [tmp_path]
    assert calls.nes_run_dirs == []


def test_dry_run_orders_nothing_and_moves_nothing(order_run_with_fakes: OrderRunFactory) -> None:
    run, calls = order_run_with_fakes(scenario="WHITE", camera="sweep", dry_run=True)
    assert run.run(max_minutes=1, assume_yes=True) == "dry run finished"
    assert calls.events == []
    assert run.camera_moves[0]["to"] == "mpo"


def test_interrupt_at_the_prompt_asks_nothing_of_the_factory(
    order_run_with_fakes: OrderRunFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    def interrupted_prompt(prompt: str) -> str:
        raise KeyboardInterrupt

    monkeypatch.setattr("builtins.input", interrupted_prompt)
    run, calls = order_run_with_fakes(scenario="WHITE", camera="sweep")
    assert run.run(max_minutes=1, assume_yes=False) == "stopped by Ctrl-C"
    assert calls.events == []
    assert calls.nes_exited


def test_activity_before_the_start_does_not_end_the_run(
    order_run_with_fakes: OrderRunFactory,
) -> None:
    run, _calls = order_run_with_fakes(
        scenario="WHITE", camera="sweep", station_activity="before_start"
    )
    assert run.run(max_minutes=0.0005, assume_yes=True).startswith("hard cap")


def test_delivery_waits_for_activity_after_the_prompt(
    order_run_with_fakes: OrderRunFactory,
) -> None:
    run, _calls = order_run_with_fakes(
        scenario="delivery", camera="sweep", station_activity="before_start"
    )
    assert run.run(max_minutes=0.0005, assume_yes=True).startswith("hard cap")


def test_nes_failure_during_the_prompt_aborts_before_order(
    order_run_with_fakes: OrderRunFactory,
) -> None:
    run, calls = order_run_with_fakes(
        scenario="WHITE", camera="sweep", nes_errors_by_call=[[], ["NES worker exited"]]
    )
    reason = run.run(max_minutes=1, assume_yes=True)
    assert reason == "aborted: NES failed before the start: NES worker exited"
    assert calls.events == []


def test_unreachable_camera_does_not_stop_the_recording(
    order_run_with_fakes: OrderRunFactory,
) -> None:
    run, calls = order_run_with_fakes(
        scenario="WHITE", camera="sweep", camera_is_unreachable=True
    )
    assert run.run(max_minutes=1, assume_yes=True).startswith("all stations idle")
    assert calls.orders == ["WHITE"]
    assert "network is unreachable" in str(run.camera_moves[0]["error"])
    assert run.camera_errors


def test_unreachable_camera_before_the_order_aborts(
    order_run_with_fakes: OrderRunFactory,
) -> None:
    run, calls = order_run_with_fakes(scenario="WHITE", camera="sweep", home_fails=True)
    reason = run.run(max_minutes=1, assume_yes=True)
    assert reason.startswith("aborted: camera did not take the home command")
    assert calls.orders == []


def test_malformed_position_message_is_ignored(order_run_with_fakes: OrderRunFactory) -> None:
    run, _calls = order_run_with_fakes(scenario="WHITE", camera="sweep")
    run.handle("i/ptu/pos", {"pan": 0.5, "tilt": 0.0})
    before = run.camera_position
    run.handle("i/ptu/pos", {"unexpected": 1})
    run.handle("i/ptu/pos", {"pan": "x", "tilt": None})
    assert run.camera_position == before


def test_position_feed_is_ignored_right_after_a_command(
    order_run_with_fakes: OrderRunFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(run_order, "POSITION_FEED_LAG_S", 6.0)
    run, _calls = order_run_with_fakes(scenario="WHITE", camera="sweep")
    run.send_camera_home()
    run.handle("i/ptu/pos", {"pan": 0.5, "tilt": 0.0})
    assert run.camera_position == named_position("home")
    run.last_camera_command_at -= 6.0
    run.handle("i/ptu/pos", {"pan": 0.5, "tilt": 0.0})
    assert run.camera_position == PtuPosition.from_units(0.5, 0.0)


def test_each_dwell_leaves_time_to_read_the_position_back() -> None:
    # A move blocks for the command gap, then the feed is distrusted for its
    # lag; what is left of the dwell must cover two feed messages, or a lost
    # move is never noticed.
    window = SWEEP_DWELL_S - COMMAND_GAP_S - run_order.POSITION_FEED_LAG_S
    assert window >= 2 * run_order.POSITION_FEED_PERIOD_S


def test_feed_that_does_not_show_home_is_not_used_for_moves(
    order_run_with_fakes: OrderRunFactory,
) -> None:
    run, calls = order_run_with_fakes(scenario="WHITE", camera="sweep")
    stuck_at_the_right_limit = ("i/ptu/pos", {"pan": 0.985, "tilt": -0.366})
    run.inbox.queue.clear()
    run.inbox.put(("f/i/stock", STOCK_WITH_RAW_WHITE))
    run.inbox.put(stuck_at_the_right_limit)
    run.run(max_minutes=1, assume_yes=True)
    run.handle(*stuck_at_the_right_limit)
    assert not run.position_feed_is_trusted
    _target, origin = calls.camera_moves[0]
    assert origin == named_position("home")
    assert run.camera_position == named_position("home")


def test_feed_that_shows_home_stays_in_use(order_run_with_fakes: OrderRunFactory) -> None:
    run, _calls = order_run_with_fakes(scenario="WHITE", camera="sweep")
    run.run(max_minutes=1, assume_yes=True)
    assert run.position_feed_is_trusted


def test_track_mode_goes_to_the_rack_once_the_order_is_placed(
    order_run_with_fakes: OrderRunFactory,
) -> None:
    run, calls = order_run_with_fakes(scenario="WHITE", camera="track")
    assert run.run(max_minutes=1, assume_yes=True).startswith("all stations idle")
    assert calls.events[:3] == ["home", "order", "move"]
    assert run.camera_moves[0]["to"] == "hbw"


def test_track_mode_moves_to_the_station_that_turns_active(
    order_run_with_fakes: OrderRunFactory,
) -> None:
    run, calls = order_run_with_fakes(scenario="WHITE", camera="track")
    run.camera_position = named_position("home")
    assert run.tracker is not None
    run.tracker.start()
    run.handle("f/i/state/mpo", {"station": "mpo", "active": True, "target": ""})
    run.handle("f/i/state/mpo", {"station": "mpo", "active": True, "target": ""})
    assert [move["to"] for move in run.camera_moves] == ["mpo"]
    assert calls.camera_moves[0][0] == named_position("mpo")


def test_delivery_in_track_mode_starts_at_the_input(order_run_with_fakes: OrderRunFactory) -> None:
    run, calls = order_run_with_fakes(scenario="delivery", camera="track")
    run.run(max_minutes=1, assume_yes=True)
    assert run.camera_moves[0]["to"] == "dso"
    assert calls.orders == []
