"""The picture of the virtual camera that an open factory page draws: who asks whom, and for how long it counts."""

import http.client
import json
import threading
import time
from collections.abc import Iterator
from pathlib import Path

import pytest
from PIL import Image, ImageStat

from factory_io.camera.cam_frame import FRAME_SIZE, decode_cam_frame, encode_cam_frame
from factory_io.camera.model_view import (
    LARGEST_PICTURE_BYTES,
    PAGE_HEADER,
    PICTURE_PATH,
    ModelView,
)
from factory_io.camera.ptu_position import PtuPosition
from factory_io.camera.viewer import LatestFeed, make_server
from factory_io.sim.virtual_camera import (
    VirtualCamera,
    frames_from_arguments,
    viewer_port_from_arguments,
)

SOMEWHERE = PtuPosition(10, -30)


def jpeg(colour: str = "red") -> str:
    return encode_cam_frame(Image.new("RGB", FRAME_SIZE, colour))


def in_background(view: ModelView, page: str) -> tuple[threading.Thread, list[str]]:
    """A page that waits until a picture is wanted; its answer comes into the list."""
    answers: list[str] = []
    thread = threading.Thread(target=lambda: answers.append(view.exchange(page, "", 5)))
    thread.start()
    # The page has to be the one that waits before the test goes on.
    deadline = time.monotonic() + 5
    while view.page != page and time.monotonic() < deadline:
        time.sleep(0.005)
    return thread, answers


def test_without_a_page_there_is_no_picture_and_no_long_wait() -> None:
    begin = time.monotonic()
    assert ModelView()(SOMEWHERE) is None
    assert time.monotonic() - begin < 0.5


def test_a_picture_is_drawn_when_it_is_wanted_and_published_once() -> None:
    view = ModelView()
    page, answers = in_background(view, "a")
    assert view(SOMEWHERE) is None
    page.join(5)
    assert answers == ["draw"]
    # The picture comes with the question for the next one; none is wanted yet.
    assert view.exchange("a", jpeg(), 0) == "wait"
    data = view(SOMEWHERE)
    assert data is not None and data.startswith("data:image/jpeg;base64,")
    assert decode_cam_frame(data).size == FRAME_SIZE
    # Else a page that stopped would look like a camera that sees a factory at rest.
    assert view(SOMEWHERE) is None


def test_a_fast_page_answers_the_same_request() -> None:
    view = ModelView()

    def draw() -> None:
        picture = ""
        while view.exchange("a", picture, 1) == "draw":
            picture = jpeg()

    page = threading.Thread(target=draw)
    page.start()
    while view.page != "a":
        time.sleep(0.005)
    assert view(SOMEWHERE) is not None
    page.join(5)


def test_the_page_opened_last_draws_and_the_one_before_it_stops() -> None:
    view = ModelView()
    old, answers = in_background(view, "old")
    assert view.exchange("new", "", 0) == "wait"
    old.join(5)
    assert answers == ["replaced"]
    # Two pages can show two factories; their pictures must not alternate.
    assert view.exchange("old", jpeg(), 0) == "replaced"
    assert view(SOMEWHERE) is None


def test_what_is_no_jpeg_is_not_published() -> None:
    view = ModelView()
    for text in (
        "<html>",
        "data:text/html;base64,/9j/A",
        "data:image/jpeg;base64,/9j/<b>",
    ):
        view.exchange("a", text, 0)
        assert view(SOMEWHERE) is None


@pytest.fixture
def served(tmp_path: Path) -> Iterator[tuple[ModelView, int]]:
    view = ModelView()
    yield from ((view, port) for port in serve(tmp_path, view))


def serve(three_dir: Path, view: ModelView | None) -> Iterator[int]:
    server = make_server(LatestFeed(), port=0, three_dir=three_dir, model_view=view)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield server.server_address[1]
    finally:
        server.shutdown()
        server.server_close()


def post(port: int, body: bytes, headers: dict[str, str]) -> tuple[int, str]:
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        connection.request("POST", PICTURE_PATH, body, headers)
        response = connection.getresponse()
        return response.status, response.read().decode()
    finally:
        connection.close()


def test_a_page_hands_its_picture_over(served: tuple[ModelView, int]) -> None:
    view, port = served
    # Wanted before the page asks, so it is told to draw at once.
    view(SOMEWHERE)
    assert post(port, jpeg().encode(), {PAGE_HEADER: "a"}) == (200, "draw")
    assert view(SOMEWHERE) is not None


def test_a_request_that_no_page_of_ours_sends_is_refused(
    served: tuple[ModelView, int],
) -> None:
    view, port = served
    # A browser lets a foreign site send a plain POST here, but not one with a header of ours.
    assert post(port, jpeg().encode(), {})[0] == 400
    too_much = {PAGE_HEADER: "a", "Content-Length": str(LARGEST_PICTURE_BYTES + 1)}
    assert post(port, b"", too_much)[0] == 413
    assert view(SOMEWHERE) is None


def test_the_viewer_of_the_real_factory_takes_no_pictures(tmp_path: Path) -> None:
    for port in serve(tmp_path, None):
        assert post(port, b"", {PAGE_HEADER: "a"}) == (200, "none")


def test_the_virtual_camera_publishes_what_the_page_drew() -> None:
    view = ModelView()
    camera = VirtualCamera(frames=view)
    assert camera.frame_payload() is None
    view.exchange("a", jpeg("blue"), 0)
    payload = camera.frame_payload()
    assert payload is not None
    red, _, blue = ImageStat.Stat(decode_cam_frame(json.loads(payload)["data"])).mean
    assert blue > 200 > red


def test_the_model_view_option_needs_the_page_so_it_serves_it() -> None:
    frames, _ = frames_from_arguments(["--model-view"])
    assert isinstance(frames, ModelView)
    assert viewer_port_from_arguments(["--model-view"]) == 8137
    assert viewer_port_from_arguments(["--model-view", "--viewer", "9000"]) == 9000
    with pytest.raises(SystemExit):
        frames_from_arguments(["--model-view", "--room-view"])
