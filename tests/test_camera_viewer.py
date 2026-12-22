import gzip
import http.client
import json
import posixpath
import re
import threading
from collections.abc import Iterator
from pathlib import Path
from typing import NamedTuple

import pytest

from factory_io.camera.ptu_position import PTU_UNITS_PER_DEGREE, PtuPosition
from factory_io.camera.viewer import (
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


PART = b"glTF part of the factory"
STATION = b"glTF camera station"


@pytest.fixture
def factory_dir(tmp_path: Path) -> Path:
    directory = tmp_path / "factory_24v"
    (directory / "parts").mkdir(parents=True)
    (directory / "parts" / "dps.glb").write_bytes(PART)
    (directory / "parts" / "ssc.glb").write_bytes(STATION)
    return directory


@pytest.fixture
def assembly(tmp_path: Path) -> Path:
    manifest = tmp_path / "assembly.json"
    manifest.write_text(
        json.dumps({"parts": [{"name": "DPS", "file": "parts/dps.glb"}]})
    )
    return manifest


@pytest.fixture
def timelines_dir(tmp_path: Path) -> Path:
    directory = tmp_path / "timelines"
    directory.mkdir()
    (directory / "demo.json").write_text(json.dumps({"duration": 1.0, "tracks": {}}))
    (directory / "make_orders.py").write_text("print('not for the browser')")
    return directory


class Served(NamedTuple):
    poses: LatestFeed
    frames: LatestFeed
    port: int


@pytest.fixture
def served(
    three_dir: Path, factory_dir: Path, assembly: Path, timelines_dir: Path
) -> Iterator[Served]:
    feed, frames = LatestFeed(), LatestFeed()
    server = make_server(
        feed,
        port=0,
        three_dir=three_dir,
        frames=frames,
        assembly=assembly,
        factory_dir=factory_dir,
        timelines_dir=timelines_dir,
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


def request(
    port: int, method: str, path: str, headers: dict[str, str] | None = None
) -> http.client.HTTPResponse:
    """The whole response, read, so its headers can be checked after the connection closed."""
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        connection.request(method, path, headers=headers or {})
        response = connection.getresponse()
        response.read()
        return response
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


def test_the_camera_station_is_a_part_of_the_factory_and_its_light_copy_wins(
    factory_dir: Path,
) -> None:
    assert model_file(factory_dir) == factory_dir / "parts" / "ssc.glb"
    (factory_dir / "parts_web").mkdir()
    (factory_dir / "parts_web" / "ssc.glb").write_bytes(b"glTF light")
    assert model_file(factory_dir) == factory_dir / "parts_web" / "ssc.glb"


def test_serves_the_page_and_the_model(served: Served) -> None:
    port = served.port
    status, content_type, page = get(port, "/")
    assert status == 200
    assert content_type.startswith("text/html")
    assert b"camera_station.glb" in page
    status, content_type, model = get(port, "/camera_station.glb")
    assert status == 200
    assert content_type == "model/gltf-binary"
    assert model == STATION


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


def test_serves_the_factory_page_its_manifest_and_its_parts(served: Served) -> None:
    port = served.port
    status, content_type, page = get(port, "/factory")
    assert status == 200
    assert content_type.startswith("text/html")
    assert b"/page/main.js" in page
    status, content_type, manifest = get(port, "/factory/assembly.json")
    assert status == 200
    assert content_type == "application/json"
    part = json.loads(manifest)["parts"][0]
    status, content_type, body = get(port, "/factory/" + part["file"])
    assert (status, content_type, body) == (200, "model/gltf-binary", PART)


def test_both_pages_get_the_shared_pose_code(served: Served) -> None:
    port = served.port
    status, content_type, script = get(port, "/station_pose.js")
    assert status == 200
    assert content_type.startswith("text/javascript")
    assert b"export function followPose" in script
    assert b"/station_pose.js" in get(port, "/")[2]
    assert b"../station_pose.js" in get(port, "/page/main.js")[2]


def test_tells_the_size_of_a_part_without_sending_it(served: Served) -> None:
    response = request(served.port, "HEAD", "/factory/parts/dps.glb")
    assert response.status == 200
    assert response.getheader("Content-Length") == str(len(PART))
    assert request(served.port, "HEAD", "/factory/parts/missing.glb").status == 404


def test_a_part_that_did_not_change_is_not_sent_again(
    served: Served, factory_dir: Path
) -> None:
    port = served.port
    first = request(port, "GET", "/factory/parts/dps.glb")
    tag = first.getheader("ETag")
    assert tag
    again = request(port, "GET", "/factory/parts/dps.glb", {"If-None-Match": tag})
    assert again.status == 304
    (factory_dir / "parts" / "dps.glb").write_bytes(PART + b" rebuilt")
    rebuilt = request(port, "GET", "/factory/parts/dps.glb", {"If-None-Match": tag})
    assert rebuilt.status == 200


def test_serves_nothing_outside_the_factory_models(served: Served) -> None:
    port = served.port
    for path in (
        "/factory/../assembly.json",
        "/factory/%2e%2e/assembly.json",
        "/factory/parts/../../three/build/three.module.js",
        "/factory/parts/missing.glb",
    ):
        assert get(port, path)[0] == 404, path


def test_the_factory_page_hears_of_a_missing_manifest(
    three_dir: Path, factory_dir: Path, tmp_path: Path
) -> None:
    server = make_server(
        LatestFeed(),
        port=0,
        three_dir=three_dir,
        assembly=tmp_path / "no_assembly.json",
        factory_dir=factory_dir,
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        assert get(server.server_address[1], "/factory/assembly.json")[0] == 404
    finally:
        server.shutdown()
        server.server_close()


def test_serves_the_joints_beside_the_manifest(served: Served, assembly: Path) -> None:
    assert get(served.port, "/factory/joints.json")[0] == 404
    assembly.with_name("joints.json").write_text(json.dumps({"joints": []}))
    status, content_type, body = get(served.port, "/factory/joints.json")
    assert (status, content_type) == (200, "application/json")
    assert json.loads(body) == {"joints": []}


def test_serves_timelines_and_nothing_else_of_their_directory(served: Served) -> None:
    port = served.port
    status, content_type, body = get(port, "/timelines/demo.json")
    assert (status, content_type) == (200, "application/json")
    assert json.loads(body)["duration"] == 1.0
    for path in (
        "/timelines/make_orders.py",
        "/timelines/missing.json",
        "/timelines/../assembly.json",
        "/timelines/%2e%2e/assembly.json",
    ):
        assert get(port, path)[0] == 404, path


def test_the_factory_page_gets_the_player(served: Served) -> None:
    status, content_type, script = get(served.port, "/joint_player.js")
    assert status == 200
    assert content_type.startswith("text/javascript")
    assert b"export class Player" in script
    assert b"../joint_player.js" in get(served.port, "/page/main.js")[2]


def test_serves_every_module_the_page_imports(served: Served) -> None:
    waiting, seen = ["/page/main.js"], set[str]()
    while waiting:
        path = waiting.pop()
        if path in seen:
            continue
        seen.add(path)
        status, content_type, script = get(served.port, path)
        assert (status, content_type.split(";")[0]) == (200, "text/javascript"), path
        for name in re.findall(r"^import .* from '(\..*)';$", script.decode(), re.MULTILINE):
            waiting.append(posixpath.normpath(posixpath.join(posixpath.dirname(path), name)))
    assert {"/joint_player.js", "/station_pose.js", "/page/drive.js"} <= seen


def test_serves_only_scripts_of_the_page_directory(served: Served) -> None:
    for path in ("/page/check.sh", "/page/../viewer.py", "/page/%2e%2e/viewer.js", "/page/missing.js"):
        assert get(served.port, path)[0] == 404, path


def test_compresses_parts_for_a_browser_that_takes_gzip(served: Served) -> None:
    response = request(
        served.port, "GET", "/factory/parts/dps.glb", {"Accept-Encoding": "gzip"}
    )
    assert response.getheader("Content-Encoding") == "gzip"
    plain = request(served.port, "GET", "/factory/parts/dps.glb")
    assert plain.getheader("Content-Encoding") is None
    assert response.getheader("ETag") != plain.getheader("ETag")
    # The size the page weighs its progress with is that of the file itself.
    head = request(
        served.port, "HEAD", "/factory/parts/dps.glb", {"Accept-Encoding": "gzip"}
    )
    assert head.getheader("Content-Length") == str(len(PART))


def test_the_body_of_a_compressed_part_is_the_part(served: Served) -> None:
    connection = http.client.HTTPConnection("127.0.0.1", served.port, timeout=5)
    try:
        connection.request(
            "GET", "/factory/parts/dps.glb", headers={"Accept-Encoding": "gzip"}
        )
        assert gzip.decompress(connection.getresponse().read()) == PART
    finally:
        connection.close()


def test_prefers_the_web_weight_part_where_there_is_one(
    served: Served, factory_dir: Path
) -> None:
    assert get(served.port, "/factory/parts/dps.glb")[2] == PART
    (factory_dir / "parts_web").mkdir()
    (factory_dir / "parts_web" / "dps.glb").write_bytes(b"glTF web part")
    assert get(served.port, "/factory/parts/dps.glb")[2] == b"glTF web part"
