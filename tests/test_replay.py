from itertools import pairwise
from pathlib import Path

import pytest

from factory_io.sim.replay import (
    Message,
    iso_to_epoch_ms,
    load_dataset,
    resolve_broker,
    restamped,
)

DATASET = (
    Path(__file__).resolve().parent.parent / "datasets" / "given" / "TwoOrdersComplete"
)


def test_replays_onto_the_mock_broker_not_the_factory_one(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("REAL_FACTORY_BROKER_URI", "tcp://192.168.0.10:1883")
    monkeypatch.setenv("FACTORY_BROKER_URI", "tcp://192.168.0.10:1883")
    monkeypatch.setenv("MOCK_FACTORY_BROKER_URI", "tcp://localhost:1884")
    assert resolve_broker(None, None) == ("localhost", 1884)


def test_refuses_the_real_factory_broker_even_as_mock_address(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("REAL_FACTORY_BROKER_URI", "tcp://192.168.0.10:1883")
    monkeypatch.setenv("MOCK_FACTORY_BROKER_URI", "tcp://192.168.0.10:1883")
    with pytest.raises(ValueError, match="real factory"):
        resolve_broker(None, None)


def test_exclude_leaves_out_the_named_files() -> None:
    everything = load_dataset(DATASET, only=None)
    without_camera = load_dataset(
        DATASET, only=None, exclude=frozenset({"factory_ptu_pos"})
    )
    assert {message.topic for message in everything} - {
        message.topic for message in without_camera
    } == {"i/ptu/pos"}


RECORDED = DATASET.parent.parent / "recorded"


def test_replays_the_plc_nfc_reads_of_a_recording_that_has_their_timestamp() -> None:
    messages = load_dataset(
        RECORDED / "order_white_20261130", only=frozenset({"factory_nfc_ds"})
    )
    assert messages
    assert {message.topic for message in messages} == {"f/i/nfc/ds"}
    assert "workpiece" in messages[0].payload
    assert "ts" in messages[0].payload


@pytest.mark.parametrize(
    "dataset",
    [DATASET, RECORDED / "order_blue_20261130", RECORDED / "idle_long_20261026"],
    ids=["given_csv", "recorded_csv", "nes_jsonl"],
)
def test_skips_a_file_that_was_recorded_without_the_timestamp(
    dataset: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert load_dataset(dataset, only=frozenset({"factory_nfc_ds"})) == []
    assert "recorded without a timestamp" in capsys.readouterr().err


ORDER_WHITE = RECORDED / "order_white_20261130"


def test_recorded_camera_commands_are_not_replayed_unless_asked() -> None:
    assert "o/ptu" not in {
        message.topic for message in load_dataset(ORDER_WHITE, only=None)
    }


def test_can_drive_the_mock_camera_with_the_recorded_commands() -> None:
    messages = load_dataset(ORDER_WHITE, only=None, drive_mock_camera=True)
    topics = {message.topic for message in messages}
    # The mock camera answers the commands with positions of its own; the recorded ones would contradict them.
    assert "i/ptu/pos" not in topics
    commands = [message.payload for message in messages if message.topic == "o/ptu"]
    assert len(commands) == 9
    assert commands[0] == {
        "cmd": "relmove_right",
        "degree": 71,
        "ts": "2026-11-30T13:03:47.402Z",
    }


def test_a_recorded_command_without_degree_is_sent_without_one(tmp_path: Path) -> None:
    # NES writes the missing degree of "home" as null; the unit accepts "home" only without a degree.
    header = '"ts":VARSIZED:NOT_NULLABLE,"cmd":VARSIZED:NOT_NULLABLE,"degree":INT64:IS_NULLABLE\n'
    (tmp_path / "factory_ptu_cmd.jsonl").write_text(
        header + '{"ts":"2026-12-04T17:09:10.968Z","cmd":"home","degree":null}\n'
    )
    messages = load_dataset(tmp_path, only=None, drive_mock_camera=True)
    assert [message.payload for message in messages] == [
        {"cmd": "home", "ts": "2026-12-04T17:09:10.968Z"}
    ]


def test_restamping_moves_a_recording_to_a_new_start_and_keeps_its_pauses() -> None:
    recorded = load_dataset(DATASET, only=None)
    start_ms = 1_800_000_000_000

    shifted = restamped(recorded, start_ms)

    assert shifted[0].ts == start_ms
    assert [later.ts - earlier.ts for earlier, later in pairwise(shifted)] == [
        later.ts - earlier.ts for earlier, later in pairwise(recorded)
    ]
    assert [message.topic for message in shifted] == [
        message.topic for message in recorded
    ]


def test_restamping_rewrites_the_time_inside_the_payload() -> None:
    message = Message(
        ts=iso_to_epoch_ms("2026-12-04T17:25:42.224Z"),
        topic="f/i/state/hbw",
        payload={"ts": "2026-12-04T17:25:42.224Z", "station": "hbw", "active": True},
        order=0,
    )

    (shifted,) = restamped([message], iso_to_epoch_ms("2027-01-01T00:00:00.000Z"))

    assert shifted.payload == {
        "ts": "2027-01-01T00:00:00.000Z",
        "station": "hbw",
        "active": True,
    }
    assert message.payload["ts"] == "2026-12-04T17:25:42.224Z"


def test_restamping_leaves_a_placeholder_date_alone() -> None:
    placeholder = "1601-01-01T00:00:00.000Z"
    message = Message(
        ts=iso_to_epoch_ms("2026-12-04T17:25:42.224Z"),
        topic="f/i/order",
        payload={"ts": placeholder, "state": "WAITING_FOR_ORDER"},
        order=0,
    )

    (shifted,) = restamped([message], iso_to_epoch_ms("2027-01-01T00:00:00.000Z"))

    assert shifted.payload["ts"] == placeholder
    assert shifted.ts == iso_to_epoch_ms("2027-01-01T00:00:00.000Z")
