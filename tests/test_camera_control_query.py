import re

import pytest

from experiments.camera_control.replay_run import (
    QUERY,
    STATION_PRIORITY,
    Stretch,
    stretches,
    wanted_station,
)
from factory_io.camera.ptu_position import NAMED_POSITIONS
from nes.render import render

LOCAL = "tcp://localhost:1884"
STATION_CODE = re.compile(r'"station" = \'(\w+)\', (\d+)\.0')


def station_codes() -> tuple[dict[str, int], dict[str, int]]:
    """The station numbers of the pan query and of the tilt query."""
    pan_query, tilt_query = QUERY.read_text().split("-- Tilt:")
    return (
        {station: int(code) for station, code in STATION_CODE.findall(pan_query)},
        {station: int(code) for station, code in STATION_CODE.findall(tilt_query)},
    )


def test_the_query_knows_every_station_at_the_pose_the_camera_code_uses() -> None:
    pan_codes, tilt_codes = station_codes()
    assert set(pan_codes) == set(tilt_codes) == set(STATION_PRIORITY)
    for station, priority in STATION_PRIORITY.items():
        pose = NAMED_POSITIONS[station]
        assert pan_codes[station] == priority * 1000 + pose.pan_deg + 100, station
        assert tilt_codes[station] == priority * 1000 + pose.tilt_deg + 100, station


def test_the_commands_go_to_the_camera_control_broker_only() -> None:
    statements = render(
        QUERY.read_text(),
        {
            "FACTORY_BROKER_URI": "tcp://factory:1883",
            "CAMERA_CONTROL_BROKER_URI": LOCAL,
            "NES_WORKER_GRPC": "localhost:8080",
            "NES_WORKER_DATA": "localhost:19090",
        },
    )
    sinks = re.findall(r"'([^']+)' AS \"MQTT_SINK\".\"SERVER_URI\"", statements)
    assert sinks == [LOCAL, LOCAL]


def test_the_query_is_not_rendered_without_a_camera_control_broker(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("CAMERA_CONTROL_BROKER_URI", raising=False)
    with pytest.raises(RuntimeError, match="CAMERA_CONTROL_BROKER_URI"):
        render(QUERY.read_text())


def test_a_station_wins_over_the_gripper_that_serves_it() -> None:
    assert wanted_station({"vgr", "mpo"}) == "mpo"
    assert wanted_station({"vgr"}) == "vgr"
    assert wanted_station(set()) is None


def state(
    at_s: float, station: str, active: bool
) -> tuple[float, str, dict[str, object]]:
    return at_s, f"f/i/state/{station}", {"station": station, "active": active}


def pose(
    at_s: float, pan_deg: float, tilt_deg: float
) -> tuple[float, str, dict[str, object]]:
    return at_s, "i/ptu/pos", {"pan": pan_deg * 0.0112, "tilt": tilt_deg * 0.0112}


def test_a_stretch_notes_when_the_camera_got_to_the_station() -> None:
    found = stretches(
        [
            pose(0.0, 9.0, -6.0),
            state(10.0, "hbw", True),
            pose(12.0, 9.0, -6.0),
            pose(16.0, 80.0, -20.0),
            state(24.0, "hbw", False),
        ]
    )
    assert found == [Stretch("hbw", 10.0, 24.0, 16.0, True)]
    assert found[0].reaction_s == 6.0


def test_a_station_the_camera_never_reached_has_no_reaction_time() -> None:
    found = stretches(
        [pose(0.0, 9.0, -6.0), state(1.0, "sld", True), state(5.0, "sld", False)]
    )
    assert found == [Stretch("sld", 1.0, 5.0, None, False)]


def test_a_new_stretch_starts_when_a_station_with_more_priority_turns_active() -> None:
    found = stretches(
        [
            pose(0.0, 15.0, -20.0),
            state(1.0, "vgr", True),
            state(8.0, "mpo", True),
            pose(14.0, -30.0, -30.0),
            state(20.0, "vgr", False),
            state(30.0, "mpo", False),
        ]
    )
    assert [(stretch.station, stretch.start_s, stretch.end_s) for stretch in found] == [
        ("vgr", 1.0, 8.0),
        ("mpo", 8.0, 30.0),
    ]
    assert found[0].reaction_s == 0.0
    assert found[1].reaction_s == 6.0
