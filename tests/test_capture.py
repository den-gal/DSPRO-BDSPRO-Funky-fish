from pathlib import Path

from factory_io.record.capture import MqttCapture, files_for_topic
from factory_io.sim.replay import COMMAND_FILES


def test_station_state_wildcard() -> None:
    assert files_for_topic("f/i/state/hbw") == ["factory_station_state.jsonl"]


def test_new_command_topics_have_files() -> None:
    assert files_for_topic("f/o/state/ack") == ["factory_state_ack.jsonl"]
    assert files_for_topic("fl/o/nfc/ds") == ["factory_nfc_ds_cmd.jsonl"]


def test_unknown_topic_goes_to_all_topics_only() -> None:
    assert files_for_topic("wp4/active_station") == []


def test_commands_are_never_replayed() -> None:
    assert {
        "factory_ptu_cmd",
        "factory_order_cmd",
        "factory_state_ack",
        "factory_nfc_ds_cmd",
    } <= COMMAND_FILES


def test_listen_only_capture_opens_no_files() -> None:
    capture = MqttCapture(None)
    capture.open_files()
    assert capture.files == {}
    assert capture.all_topics is None


def test_capture_opens_one_file_per_known_topic(tmp_path: Path) -> None:
    capture = MqttCapture(tmp_path / "raw", include_cam=False)
    capture.open_files()
    capture.close_files()
    names = {path.name for path in (tmp_path / "raw").iterdir()}
    assert "all_topics.jsonl" in names
    assert "factory_ptu_cmd.jsonl" in names
    assert "factory_cam.jsonl" not in names
