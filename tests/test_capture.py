from harness.capture import files_for_topic
from harness.replay import COMMAND_FILES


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
