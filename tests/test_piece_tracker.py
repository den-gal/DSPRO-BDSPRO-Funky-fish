from camera_control.ptu_position import named_position
from harness.experiments.order_run.piece_tracker import (
    HANDOVER_TO_OUTPUT_S,
    TRACKED_POSES,
    PieceTracker,
)


def test_starts_at_the_rack_the_piece_comes_from() -> None:
    assert PieceTracker().start() == "hbw"


def test_follows_the_piece_through_the_stations() -> None:
    tracker = PieceTracker()
    tracker.start()
    poses = [
        tracker.station_active("hbw", "", 16.0),
        tracker.station_active("vgr", "mpo", 35.0),
        tracker.station_active("mpo", "", 53.0),
        tracker.station_active("sld", "", 93.0),
    ]
    assert poses == [None, "vgr", "mpo", "sld"]


def test_repeated_state_messages_cause_no_repeated_moves() -> None:
    tracker = PieceTracker()
    tracker.start()
    assert tracker.station_active("mpo", "", 53.0) == "mpo"
    assert tracker.station_active("mpo", "", 54.0) is None


def test_gripper_is_watched_at_pickup_then_met_at_the_output() -> None:
    tracker = PieceTracker()
    tracker.start()
    assert tracker.station_active("vgr", "dso", 118.0) == "vgr"
    assert tracker.due(118.0 + HANDOVER_TO_OUTPUT_S - 0.1) is None
    assert tracker.due(118.0 + HANDOVER_TO_OUTPUT_S) == "dso"
    assert tracker.due(200.0) is None
    assert tracker.station_active("dso", "", 154.0) is None


def test_a_second_trip_of_the_gripper_is_followed_again() -> None:
    tracker = PieceTracker()
    tracker.start()
    assert tracker.station_active("vgr", "mpo", 35.0) == "vgr"
    assert tracker.station_active("mpo", "", 53.0) == "mpo"
    assert tracker.station_active("vgr", "dso", 118.0) == "vgr"


def test_input_station_counts_as_the_shared_input_output_pose() -> None:
    tracker = PieceTracker()
    tracker.start()
    assert tracker.station_active("dsi", "", 1.0) == "dso"


def test_unknown_station_is_ignored() -> None:
    tracker = PieceTracker()
    tracker.start()
    assert tracker.station_active("xyz", "", 1.0) is None


def test_tracked_poses_are_reachable() -> None:
    assert all(named_position(name).is_reachable() for name in TRACKED_POSES)


def test_oven_pose_looks_at_oven_saw_and_conveyor() -> None:
    # From the pose frames: pan -29, tilt -29 holds all three; the earlier
    # pan -50 showed mostly the room.
    assert named_position("mpo") == named_position("mpo").__class__(pan_deg=-30.0, tilt_deg=-30.0)


def test_two_stations_active_at_once_do_not_make_the_camera_flap() -> None:
    tracker = PieceTracker()
    tracker.start()
    assert tracker.station_active("vgr", "mpo", 35.0) == "vgr"
    assert tracker.station_active("mpo", "", 53.0) == "mpo"
    assert tracker.station_active("vgr", "mpo", 53.1) is None
    assert tracker.station_active("mpo", "", 54.0) is None
    assert tracker.station_active("vgr", "mpo", 54.1) is None


def test_station_that_went_idle_is_followed_when_it_turns_active_again() -> None:
    tracker = PieceTracker()
    tracker.start()
    assert tracker.station_active("mpo", "", 53.0) == "mpo"
    assert tracker.station_active("sld", "", 93.0) == "sld"
    tracker.station_idle("mpo")
    assert tracker.station_active("mpo", "", 120.0) == "mpo"


def test_a_delivery_starts_at_the_input_where_the_piece_is_inserted() -> None:
    assert PieceTracker(start_pose="dso").start() == "dso"


def test_nothing_moves_before_the_start() -> None:
    tracker = PieceTracker()
    assert tracker.station_active("vgr", "hbw", 1.0) is None
    assert tracker.due(100.0) is None


def test_start_goes_to_a_station_that_is_already_busy() -> None:
    # A delivery that began before the recording did: the piece is at the
    # gripper, not at the input any more.
    tracker = PieceTracker(start_pose="dso")
    tracker.station_active("vgr", "hbw", 1.0)
    assert tracker.start() == "vgr"
    assert tracker.station_active("vgr", "hbw", 2.0) is None
    assert tracker.station_active("hbw", "", 60.0) == "hbw"


def test_start_ignores_a_station_that_went_idle_again() -> None:
    tracker = PieceTracker(start_pose="dso")
    tracker.station_active("vgr", "hbw", 1.0)
    tracker.station_idle("vgr")
    assert tracker.start() == "dso"
