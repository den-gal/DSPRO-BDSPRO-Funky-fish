import http.client
import json
import threading
from collections.abc import Iterator
from pathlib import Path
from typing import NamedTuple

import pytest

from factory_io.camera.ptu_position import PTU_UNITS_PER_DEGREE, PtuPosition
from factory_io.camera.viewer import (
    BUILT_MODEL,
    LatestFeed,
    frame_event,
    make_server,
    model_file,
    page_server,
    pose_event,
    position_event,
)


@pytest.fixture
def three_dir(tmp_path: Path) -> Path:
    directory = tmp_path / "three"
    (directory / "build").mkdir(parents=True)
    (directory / "build" / "three.module.js").write_text(
        "export const REVISION = 'test';"
    )
    (tmp_path / "outside.js").write_text("export const SECRET = 1;")
    return directory


class Served(NamedTuple):
    poses: LatestFeed
    frames: LatestFeed
    port: int


@pytest.fixture
def served(three_dir: Path) -> Iterator[Served]:
    feed, frames = LatestFeed(), LatestFeed()
    server = make_server(
        feed, port=0, three_dir=three_dir, model=BUILT_MODEL, frames=frames
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield Served(feed, frames, server.server_address[1])
    finally:
        server.shutdown()
        server.server_close()


def get(port: int, path: str) -> tuple[int, str, bytes]:
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        connection.request("GET", path)
        response = connection.getresponse()
        return response.status, response.getheader("Content-Type", ""), response.read()
    finally:
        connection.close()


def first_event(port: int, path: str = "/events") -> dict[str, object]:
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        connection.request("GET", path)
        response = connection.getresponse()
        assert response.getheader("Content-Type") == "text/event-stream"
        while True:
            line = response.readline().decode()
            if line.startswith("data: "):
                event: dict[str, object] = json.loads(line.removeprefix("data: "))
                return event
    finally:
        connection.close()


def test_reports_the_position_in_degrees_next_to_the_raw_units() -> None:
    payload = json.dumps(
        {
            "pan": 30 * PTU_UNITS_PER_DEGREE,
            "tilt": -20 * PTU_UNITS_PER_DEGREE,
            "ts": "2026-12-06T10:00:00.000Z",
        }
    )
    event = pose_event(payload.encode())
    assert event is not None
    pose = json.loads(event)
    assert pose["pan_deg"] == pytest.approx(30.0)
    assert pose["tilt_deg"] == pytest.approx(-20.0)
    assert pose["pan"] == pytest.approx(30 * PTU_UNITS_PER_DEGREE)
    assert pose["tilt"] == pytest.approx(-20 * PTU_UNITS_PER_DEGREE)
    assert pose["ts"] == "2026-12-06T10:00:00.000Z"
    assert pose["source"] == "i/ptu/pos"


def test_a_pose_that_is_not_from_the_topic_says_where_it_is_from() -> None:
    pose = json.loads(
        position_event(PtuPosition(30.0, -20.0), "2026-12-06T10:00:00.000Z", "a test")
    )
    assert pose["source"] == "a test"
    assert pose["pan_deg"] == pytest.approx(30.0)
    assert pose["pan"] == pytest.approx(30 * PTU_UNITS_PER_DEGREE)


def test_the_page_server_of_this_checkout_says_what_is_missing(
    monkeypatch: pytest.MonkeyPatch, three_dir: Path, tmp_path: Path
) -> None:
    monkeypatch.setenv("THREE_JS_DIR", str(three_dir))
    monkeypatch.setattr(
        "factory_io.camera.viewer.model_file", lambda: tmp_path / "no_model.glb"
    )
    with pytest.raises(FileNotFoundError, match="build it with"):
        page_server(0, LatestFeed(), LatestFeed())
    monkeypatch.delenv("THREE_JS_DIR")
    with pytest.raises(RuntimeError, match="THREE_JS_DIR"):
        page_server(0, LatestFeed(), LatestFeed())


@pytest.mark.parametrize(
    "payload",
    [
        b"not json",
        b"[]",
        b'{"pan": 0.1}',
        b'{"pan": "left", "tilt": 0.0}',
        b'{"pan": true, "tilt": 0.0}',
    ],
)
def test_ignores_a_payload_that_is_not_a_position(payload: bytes) -> None:
    assert pose_event(payload) is None


def test_prefers_the_model_from_the_cad_over_the_one_in_the_repository(
    tmp_path: Path,
) -> None:
    built, cad = tmp_path / "built.glb", tmp_path / "cad.glb"
    built.write_bytes(b"glTF built")
    assert model_file(cad, built) == built
    cad.write_bytes(b"glTF cad")
    assert model_file(cad, built) == cad


def test_serves_the_page_and_the_model(served: Served) -> None:
    port = served.port
    status, content_type, page = get(port, "/")
    assert status == 200
    assert content_type.startswith("text/html")
    assert b"camera_station.glb" in page
    status, content_type, model = get(port, "/camera_station.glb")
    assert status == 200
    assert content_type == "model/gltf-binary"
    assert model[:4] == b"glTF"


def test_serves_three_js_and_nothing_outside_its_directory(served: Served) -> None:
    port = served.port
    status, content_type, body = get(port, "/three/build/three.module.js")
    assert status == 200
    assert content_type.startswith("text/javascript")
    assert b"REVISION" in body
    for path in (
        "/three/../outside.js",
        "/three/%2e%2e/outside.js",
        "/three/build/missing.js",
        "/settings.py",
    ):
        assert get(port, path)[0] == 404, path


def test_a_browser_that_connects_later_gets_the_latest_pose_at_once(
    served: Served,
) -> None:
    feed, port = served.poses, served.port
    feed.update('{"pan_deg": 1.0}')
    feed.update('{"pan_deg": 2.0}')
    assert first_event(port) == {"pan_deg": 2.0}


def test_streams_a_pose_that_arrives_after_the_browser_connected(
    served: Served,
) -> None:
    feed, port = served.poses, served.port
    received: list[dict[str, object]] = []
    reader = threading.Thread(
        target=lambda: received.append(first_event(port)), daemon=True
    )
    reader.start()
    # The reader has nothing to return until the first pose exists.
    reader.join(timeout=0.3)
    assert reader.is_alive()
    feed.update('{"pan_deg": 7.0}')
    reader.join(timeout=5)
    assert received == [{"pan_deg": 7.0}]


JPEG = "data:image/jpeg;base64,/9j/4AAQSkZJRg=="


def test_passes_a_camera_frame_on_as_an_image_the_page_can_show() -> None:
    event = frame_event(
        json.dumps({"ts": "2026-12-06T10:00:00.000Z", "data": JPEG}).encode()
    )
    assert event is not None
    assert json.loads(event) == {"image": JPEG, "ts": "2026-12-06T10:00:00.000Z"}


def test_a_frame_without_the_data_uri_prefix_gets_one() -> None:
    event = frame_event(json.dumps({"ts": "t", "data": "/9j/4AAQSkZJRg=="}).encode())
    assert event is not None
    assert json.loads(event)["image"] == JPEG


@pytest.mark.parametrize(
    "payload",
    [
        b"not json",
        b"[]",
        b'{"ts": "t"}',
        b'{"data": 5}',
        b'{"data": ""}',
        b'{"data": "data:text/html;base64,PGI+"}',
    ],
)
def test_ignores_a_payload_that_is_not_a_frame(payload: bytes) -> None:
    assert frame_event(payload) is None


def test_streams_frames_apart_from_poses(served: Served) -> None:
    feed, port = served.poses, served.port
    feed.update('{"pan_deg": 1.0}')
    served.frames.update('{"image": "x"}')
    assert first_event(port, "/frames") == {"image": "x"}
    assert first_event(port) == {"pan_deg": 1.0}
