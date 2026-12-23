import json
import shutil
import socket
import threading
import time
from pathlib import Path

import paho.mqtt.client as mqtt
import pytest

from factory_io.camera.cam_frame import decode_cam_frame
from factory_io.camera.ptu_position import PtuPosition, named_position
from factory_io.sim.local_broker import LocalBroker
from factory_io.sim.virtual_camera import (
    FRAME_INTERVAL_S,
    PLACEHOLDER_DELAY,
    MoveDelay,
    VirtualCamera,
    delay_from_arguments,
    frames_from_arguments,
    nearest_recorded_frame,
    start_from_arguments,
    viewer_port_from_arguments,
)
from settings import REPO_ROOT

POSE_FRAMES = REPO_ROOT / "datasets" / "camera" / "poses" / "poses.jsonl"


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def reported_position(camera: VirtualCamera) -> PtuPosition:
    reading = json.loads(camera.position_payload())
    return PtuPosition.from_units(reading["pan"], reading["tilt"])


def test_starts_at_home_and_reports_units_with_a_timestamp() -> None:
    camera = VirtualCamera()
    reading = json.loads(camera.position_payload())
    assert list(reading) == ["pan", "tilt", "ts"]
    assert reported_position(camera).pan_deg == pytest.approx(
        named_position("home").pan_deg
    )
    assert reading["ts"].endswith("Z")


def test_a_relative_move_changes_the_reported_position() -> None:
    camera = VirtualCamera()
    home = named_position("home")
    assert camera.handle_command(
        b'{"cmd": "relmove_left", "degree": 10, "ts": "2026-12-05T10:00:00.000Z"}'
    )
    assert reported_position(camera).pan_deg == pytest.approx(home.pan_deg - 10)
    assert reported_position(camera).tilt_deg == pytest.approx(home.tilt_deg)


@pytest.mark.parametrize(
    "payload",
    [
        b"not json",
        b"[1, 2]",
        b'{"degree": 10}',
        b'{"cmd": "fly"}',
        b'{"cmd": "relmove_left"}',
        b'{"cmd": "relmove_left", "degree": 2.5}',
        b'{"cmd": "home", "degree": 10}',
    ],
)
def test_a_command_the_unit_would_not_accept_is_ignored(payload: bytes) -> None:
    camera = VirtualCamera()
    before = reported_position(camera)
    assert not camera.handle_command(payload)
    assert reported_position(camera) == before


def test_refuses_the_real_factory_broker(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REAL_FACTORY_BROKER_URI", "tcp://192.168.0.10:1883")
    with pytest.raises(ValueError, match="real factory"):
        VirtualCamera().run("192.168.0.10", 1883, threading.Event())


@pytest.mark.skipif(
    shutil.which("mosquitto") is None,
    reason="mosquitto is not on PATH (enter the dev shell)",
)
def test_a_command_on_the_broker_moves_the_published_position(tmp_path: Path) -> None:
    port = free_port()
    home = named_position("home")
    positions: list[PtuPosition] = []
    moved = threading.Event()

    def on_message(
        client: mqtt.Client, userdata: object, message: mqtt.MQTTMessage
    ) -> None:
        reading = json.loads(message.payload)
        position = PtuPosition.from_units(reading["pan"], reading["tilt"])
        positions.append(position)
        if position.pan_deg == pytest.approx(home.pan_deg - 10):
            moved.set()

    stop = threading.Event()
    with LocalBroker("localhost", port, tmp_path / "broker.log"):
        camera = threading.Thread(
            target=VirtualCamera(position_interval_s=0.1).run,
            args=("localhost", port, stop),
        )
        camera.start()
        watcher = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        watcher.on_message = on_message
        watcher.connect("127.0.0.1", port)
        watcher.subscribe("i/ptu/pos")
        watcher.loop_start()
        try:
            deadline = time.monotonic() + 5
            while not positions and time.monotonic() < deadline:
                time.sleep(0.05)
            assert positions, "the virtual camera published no position"
            assert positions[0].pan_deg == pytest.approx(home.pan_deg)
            watcher.publish(
                "o/ptu",
                '{"cmd": "relmove_left", "degree": 10, "ts": "2026-12-05T10:00:00.000Z"}',
            )
            assert moved.wait(5)
        finally:
            stop.set()
            camera.join(timeout=5)
            watcher.loop_stop()
            watcher.disconnect()
    assert not camera.is_alive()


class FakeClock:
    def __init__(self) -> None:
        self.now = 100.0

    def __call__(self) -> float:
        return self.now


def command(cmd: str, degree: int | None = None) -> bytes:
    body: dict[str, object] = {"cmd": cmd, "ts": "2026-12-06T10:00:00.000Z"}
    if degree is not None:
        body["degree"] = degree
    return json.dumps(body).encode()


def delayed_camera(delay: MoveDelay, seed: int = 0) -> tuple[VirtualCamera, FakeClock]:
    clock = FakeClock()
    return VirtualCamera(delay=delay, clock=clock, seed=seed), clock


def assert_reports(camera: VirtualCamera, pan_deg: float, tilt_deg: float) -> None:
    position = reported_position(camera)
    assert (position.pan_deg, position.tilt_deg) == pytest.approx((pan_deg, tilt_deg))


def test_a_move_shows_only_after_the_latency_and_the_travel_time() -> None:
    camera, clock = delayed_camera(
        MoveDelay(latency_s=(0.5, 0.5), pan_speed_deg_per_s=20.0)
    )
    home = named_position("home")
    assert camera.handle_command(command("relmove_right", 40))
    # 0.5 s latency plus 40 degrees at 20 degrees per second.
    for elapsed in (0.0, 1.5, 2.49):
        clock.now = 100.0 + elapsed
        assert reported_position(camera).pan_deg == pytest.approx(home.pan_deg), elapsed
    clock.now = 102.5
    assert reported_position(camera).pan_deg == pytest.approx(home.pan_deg + 40)


def test_the_true_position_is_on_the_way_while_the_reported_one_waits() -> None:
    camera, clock = delayed_camera(
        MoveDelay(latency_s=(1.0, 1.0), pan_speed_deg_per_s=20.0)
    )
    start = camera.true_position()
    camera.handle_command(command("relmove_right", 40))
    # Still in the latency: nothing turns yet.
    clock.now = 100.5
    assert camera.true_position() == start
    clock.now = 102.0
    assert camera.true_position().pan_deg == pytest.approx(start.pan_deg + 20.0)
    assert_reports(camera, start.pan_deg, start.tilt_deg)
    clock.now = 103.0
    assert camera.true_position().pan_deg == pytest.approx(start.pan_deg + 40.0)
    assert_reports(camera, start.pan_deg + 40.0, start.tilt_deg)


def test_the_faster_axis_is_there_first_on_the_way() -> None:
    clock = FakeClock()
    home = named_position("home")
    camera = VirtualCamera(
        delay=MoveDelay(pan_speed_deg_per_s=10.0, tilt_speed_deg_per_s=30.0),
        clock=clock,
        start=PtuPosition(home.pan_deg + 30.0, home.tilt_deg - 30.0),
    )
    camera.handle_command(command("home"))
    clock.now += 1.0
    on_the_way = camera.true_position()
    assert on_the_way.tilt_deg == pytest.approx(home.tilt_deg)
    assert on_the_way.pan_deg == pytest.approx(home.pan_deg + 20.0)


def test_a_second_move_starts_from_the_end_of_the_first() -> None:
    camera, clock = delayed_camera(MoveDelay(pan_speed_deg_per_s=10.0))
    start = camera.true_position()
    camera.handle_command(command("relmove_right", 10))
    camera.handle_command(command("relmove_left", 20))
    clock.now = 101.5
    assert camera.true_position().pan_deg == pytest.approx(start.pan_deg + 5.0)


def test_pan_and_tilt_have_their_own_speed() -> None:
    camera, clock = delayed_camera(
        MoveDelay(pan_speed_deg_per_s=20.0, tilt_speed_deg_per_s=5.0)
    )
    home = named_position("home")
    camera.handle_command(command("relmove_down", 10))
    clock.now = 101.9
    assert reported_position(camera).tilt_deg == pytest.approx(home.tilt_deg)
    clock.now = 102.0
    assert reported_position(camera).tilt_deg == pytest.approx(home.tilt_deg - 10)


def test_an_axis_without_a_speed_moves_at_once() -> None:
    camera, _ = delayed_camera(MoveDelay(pan_speed_deg_per_s=20.0))
    camera.handle_command(command("relmove_down", 10))
    assert reported_position(camera).tilt_deg == pytest.approx(
        named_position("home").tilt_deg - 10
    )


def test_a_command_waits_for_the_move_before_it() -> None:
    camera, clock = delayed_camera(
        MoveDelay(pan_speed_deg_per_s=10.0, tilt_speed_deg_per_s=10.0)
    )
    home = named_position("home")
    camera.handle_command(command("relmove_right", 20))
    camera.handle_command(command("relmove_down", 10))
    clock.now = 102.0
    assert_reports(camera, home.pan_deg + 20, home.tilt_deg)
    clock.now = 102.99
    assert reported_position(camera).tilt_deg == pytest.approx(home.tilt_deg)
    clock.now = 103.0
    assert reported_position(camera).tilt_deg == pytest.approx(home.tilt_deg - 10)


def test_a_move_to_a_fixed_pose_takes_as_long_as_its_slower_axis() -> None:
    camera, clock = delayed_camera(
        MoveDelay(pan_speed_deg_per_s=10.0, tilt_speed_deg_per_s=10.0)
    )
    camera.handle_command(command("relmove_right", 30))
    camera.handle_command(command("relmove_down", 10))
    clock.now = 110.0
    camera.handle_command(command("home"))
    # Back by 30 degrees of pan and 10 of tilt at once: the pan decides.
    clock.now = 112.99
    assert reported_position(camera).pan_deg == pytest.approx(
        named_position("home").pan_deg + 30
    )
    clock.now = 113.0
    assert_reports(
        camera, named_position("home").pan_deg, named_position("home").tilt_deg
    )


def test_a_refused_move_delays_nothing() -> None:
    camera, clock = delayed_camera(
        MoveDelay(latency_s=(1.0, 1.0), pan_speed_deg_per_s=10.0)
    )
    home = named_position("home")
    camera.handle_command(command("end_pan"))
    clock.now = 150.0
    at_the_limit = reported_position(camera)
    camera.handle_command(command("relmove_right", 20))
    camera.handle_command(command("relmove_left", 10))
    clock.now = 152.0
    assert reported_position(camera).pan_deg == pytest.approx(at_the_limit.pan_deg - 10)
    assert at_the_limit.pan_deg > home.pan_deg


def settle_time(delay: MoveDelay, seed: int) -> float:
    camera, clock = delayed_camera(delay, seed)
    start = reported_position(camera)
    camera.handle_command(command("relmove_right", 10))
    for step in range(1001):
        clock.now = 100.0 + step / 100
        if reported_position(camera) != start:
            return step / 100
    raise AssertionError("the move never showed")


def test_the_latency_is_drawn_from_the_range_and_repeats_with_the_seed() -> None:
    delay = MoveDelay(latency_s=(1.0, 3.0))
    times = [settle_time(delay, seed) for seed in range(20)]
    assert all(1.0 <= value <= 3.01 for value in times)
    # A draw, not a constant.
    assert max(times) - min(times) > 0.5
    assert settle_time(delay, seed=7) == settle_time(delay, seed=7)


@pytest.mark.parametrize(
    "arguments",
    [
        {"latency_s": (0.5, 0.2)},
        {"latency_s": (-0.1, 0.2)},
        {"pan_speed_deg_per_s": 0.0},
        {"tilt_speed_deg_per_s": -5.0},
        {"latency_distribution": "gaussian"},
    ],
)
def test_rejects_a_delay_that_makes_no_sense(arguments: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        MoveDelay(**arguments)  # type: ignore[arg-type]


def test_reads_the_delay_from_the_command_line() -> None:
    assert delay_from_arguments([]) == PLACEHOLDER_DELAY
    assert delay_from_arguments(["--instant"]) == MoveDelay()
    assert delay_from_arguments(
        ["--latency", "0.1,0.9", "--pan-speed", "45", "--tilt-speed", "12.5"]
    ) == MoveDelay(
        latency_s=(0.1, 0.9), pan_speed_deg_per_s=45.0, tilt_speed_deg_per_s=12.5
    )
    with pytest.raises(SystemExit):
        delay_from_arguments(["--latency", "fast"])


RECORDED_RUN = (
    Path(__file__).resolve().parent.parent
    / "datasets"
    / "recorded"
    / "order_white_20261130"
)


def test_starts_at_a_given_pose_and_moves_from_there() -> None:
    camera = VirtualCamera(start=PtuPosition(88.0, -32.0))
    assert_reports(camera, 88.0, -32.0)
    assert camera.handle_command(command("relmove_left", 10))
    assert_reports(camera, 78.0, -32.0)


def test_home_takes_the_camera_to_the_home_pose_from_anywhere() -> None:
    camera = VirtualCamera(start=PtuPosition(88.0, -32.0))
    assert camera.handle_command(command("home"))
    home = named_position("home")
    assert_reports(camera, home.pan_deg, home.tilt_deg)


def test_reads_the_start_pose_from_the_command_line() -> None:
    assert start_from_arguments([]) is None
    assert start_from_arguments(["--start", "88,-32.5"]) == PtuPosition(88.0, -32.5)
    with pytest.raises(SystemExit):
        start_from_arguments(["--start", "left"])
    with pytest.raises(SystemExit):
        start_from_arguments(["--start", "120,0"])


def test_starts_where_a_recording_starts() -> None:
    start = start_from_arguments(["--start-from", str(RECORDED_RUN)])
    assert start is not None
    # The first i/ptu/pos of the run: pan 0.10385, tilt -0.068 in raw units.
    assert (start.pan_deg, start.tilt_deg) == pytest.approx((9.27, -6.07), abs=0.01)


def test_a_recording_without_positions_gives_no_start_pose(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        start_from_arguments(["--start-from", str(tmp_path)])


def write_pose_frames(path: Path, frames: list[tuple[float, float, str]]) -> Path:
    path.write_text(
        "".join(
            json.dumps({"pan_deg": pan_deg, "tilt_deg": tilt_deg, "data": data}) + "\n"
            for pan_deg, tilt_deg, data in frames
        )
    )
    return path


def test_without_a_frame_source_there_is_no_frame() -> None:
    assert VirtualCamera().frame_payload() is None


def test_a_frame_shows_where_the_camera_points_also_on_the_way() -> None:
    clock = FakeClock()
    asked: list[PtuPosition] = []

    def frames(position: PtuPosition) -> str:
        asked.append(position)
        return f"data:image/jpeg;base64,{len(asked)}"

    camera = VirtualCamera(
        delay=MoveDelay(latency_s=(1.0, 1.0), pan_speed_deg_per_s=10.0),
        clock=clock,
        frames=frames,
    )
    home = named_position("home")
    camera.handle_command(command("relmove_left", 10))

    waiting = camera.frame_payload()
    clock.now += 1.5
    under_way = camera.frame_payload()
    # The position feed still shows the old pose here.
    assert_reports(camera, home.pan_deg, home.tilt_deg)
    clock.now += 0.5
    arrived = camera.frame_payload()

    assert [position.pan_deg for position in asked] == pytest.approx(
        [home.pan_deg, home.pan_deg - 5, home.pan_deg - 10]
    )
    assert waiting is not None and under_way is not None and arrived is not None
    message = json.loads(arrived)
    assert message["data"] == "data:image/jpeg;base64,3"
    assert message["ts"].endswith("Z")


def test_a_source_without_a_frame_for_the_pose_publishes_nothing() -> None:
    assert VirtualCamera(frames=lambda position: None).frame_payload() is None


def test_the_recorded_frame_nearest_to_the_pose_is_served(tmp_path: Path) -> None:
    frames = nearest_recorded_frame(
        write_pose_frames(
            tmp_path / "poses.jsonl",
            [(-40.0, 0.0, "left"), (0.0, 0.0, "middle"), (0.0, -60.0, "down")],
        )
    )

    assert frames(PtuPosition(-30.0, 5.0)) == "left"
    assert frames(PtuPosition(8.0, -10.0)) == "middle"
    assert frames(PtuPosition(8.0, -45.0)) == "down"


def test_the_pose_frames_of_the_repository_serve_a_decodable_image() -> None:
    frame = nearest_recorded_frame(POSE_FRAMES)(named_position("home"))

    assert frame is not None
    assert decode_cam_frame(frame).size == (320, 240)


def test_the_viewer_is_off_unless_asked_for() -> None:
    assert viewer_port_from_arguments([]) is None
    assert viewer_port_from_arguments(["--viewer"]) == 8137
    assert viewer_port_from_arguments(["--viewer", "9000"]) == 9000


def test_frames_are_off_unless_asked_for() -> None:
    assert frames_from_arguments([]) == (None, FRAME_INTERVAL_S)


def test_frames_option_reads_the_pose_frames(tmp_path: Path) -> None:
    path = write_pose_frames(tmp_path / "poses.jsonl", [(0.0, 0.0, "only")])

    frames, interval_s = frames_from_arguments(
        ["--frames", str(path), "--frame-interval", "0.5"]
    )

    assert frames is not None
    assert frames(named_position("home")) == "only"
    assert interval_s == 0.5


def test_room_view_option_serves_the_drawn_room() -> None:
    frames, interval_s = frames_from_arguments(["--room-view"])
    assert interval_s == FRAME_INTERVAL_S
    assert frames is not None
    frame = frames(named_position("home"))
    assert frame is not None
    assert decode_cam_frame(frame).size == (320, 240)


def test_room_view_and_recorded_frames_exclude_each_other() -> None:
    with pytest.raises(SystemExit):
        frames_from_arguments(["--room-view", "--frames", str(POSE_FRAMES)])


@pytest.mark.parametrize("content", ["", "not json\n", '{"pan_deg": 1}\n'])
def test_unusable_pose_frames_are_refused(tmp_path: Path, content: str) -> None:
    path = tmp_path / "poses.jsonl"
    path.write_text(content)

    with pytest.raises(SystemExit):
        frames_from_arguments(["--frames", str(path)])


def test_a_frame_interval_must_be_positive(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        frames_from_arguments(["--frame-interval", "0"])


@pytest.mark.skipif(
    shutil.which("mosquitto") is None,
    reason="mosquitto is not on PATH (enter the dev shell)",
)
def test_frames_are_published_on_the_broker_faster_than_positions(
    tmp_path: Path,
) -> None:
    port = free_port()
    topics: list[str] = []
    frames: list[dict[str, str]] = []
    handed_on: list[str] = []
    enough = threading.Event()

    def on_message(
        client: mqtt.Client, userdata: object, message: mqtt.MQTTMessage
    ) -> None:
        topics.append(message.topic)
        if message.topic == "i/cam":
            frames.append(json.loads(message.payload))
            if len(frames) >= 3:
                enough.set()

    stop = threading.Event()
    with LocalBroker("localhost", port, tmp_path / "broker.log"):
        camera = threading.Thread(
            target=VirtualCamera(
                position_interval_s=30,
                frames=lambda position: "data:image/jpeg;base64,AAAA",
                frame_interval_s=0.05,
                on_frame=handed_on.append,
            ).run,
            args=("localhost", port, stop),
        )
        watcher = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        watcher.on_message = on_message
        watcher.connect("127.0.0.1", port)
        watcher.subscribe([("i/cam", 0), ("i/ptu/pos", 0)])
        watcher.loop_start()
        camera.start()
        try:
            assert enough.wait(5), "the virtual camera published no frames"
        finally:
            stop.set()
            camera.join(timeout=5)
            watcher.loop_stop()
            watcher.disconnect()
    assert not camera.is_alive()
    assert frames[0]["data"] == "data:image/jpeg;base64,AAAA"
    assert json.loads(handed_on[0]) == frames[0]
    assert topics.count("i/ptu/pos") <= 1
