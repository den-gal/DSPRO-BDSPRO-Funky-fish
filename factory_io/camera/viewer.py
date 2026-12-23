"""Show the 3D model of the camera station at the position on i/ptu/pos, and the picture on i/cam.

Subscribes to both topics on FACTORY_BROKER_URI and serves a page that
turns the model to match and shows the latest frame beside it. It only
reads: it never publishes, so it is safe on the real factory broker. On the
local broker it follows the virtual camera and the frames of a replay, on the
real one the real camera.

The virtual camera can also serve this page itself (virtual_camera --viewer). The
model then shows where the virtual camera really points, also in the middle of
a move, which i/ptu/pos never tells.

    uv run python -m factory_io.camera.viewer

The page needs three.js, which the dev shell provides as THREE_JS_DIR.
docs/camera/model.md describes the model and the two joints the page moves.

The model is the camera station of the factory model: the part SSC in
factory_models/factory_24v/. /factory shows the whole factory instead: the
parts that assets/factory_24v/assembly.json lists, with the same camera
station turned the same way.
"""

import argparse
import gzip
import json
import os
import shutil
import sys
import threading
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, BinaryIO
from urllib.parse import unquote, urlsplit

import paho.mqtt.client as mqtt

from factory_io.camera.cam_frame import CAM_TOPIC
from factory_io.camera.model_view import (
    LARGEST_PICTURE_BYTES,
    PAGE_HEADER,
    PICTURE_PATH,
    ModelView,
)
from factory_io.camera.ptu_client import PTU_POSITION_TOPIC
from factory_io.camera.ptu_position import PtuPosition
from settings import REPO_ROOT, factory_broker, setting

PAGE_FILE = Path(__file__).with_name("viewer.html")
FACTORY_PAGE_FILE = Path(__file__).with_name("factory.html")
# The pose and frame code both pages use.
SHARED_SCRIPT = Path(__file__).with_name("station_pose.js")
# The joint rule and the timeline player of the factory page.
PLAYER_SCRIPT = Path(__file__).with_name("joint_player.js")
# The modules of the factory page.
PAGE_SCRIPTS_DIR = Path(__file__).with_name("page")
# The manifest of the factory's parts; its file entries are relative to FACTORY_MODEL_DIR.
# The two places of the factory model: how it is made, and the files it is made into.
FACTORY_ASSETS_DIR = REPO_ROOT / "assets" / "factory_24v"
FACTORY_MODEL_DIR = REPO_ROOT / "factory_models" / "factory_24v"
ASSEMBLY_FILE = FACTORY_ASSETS_DIR / "assembly.json"
# What each joint of the factory is; build.py writes it beside assembly.json.
JOINTS_FILE_NAME = "joints.json"
# What moves when, one file per timeline (docs/factory_model/animation.md).
TIMELINES_DIR = FACTORY_ASSETS_DIR / "timelines"
# optimise.sh writes the parts again under the same names, with the light of the room in
# them (docs/factory_model/light.md); the page gets those where they exist.
FULL_PARTS_PREFIX = "parts/"
WEB_PARTS_PREFIX = "parts_web/"
# The part of the factory that is the camera station, with the nodes pan, tilt and optical_centre.
CAMERA_STATION_PART = "ssc.glb"
DEFAULT_PORT = 8137

# An idle event stream is only noticed as dead when something is written to it.
KEEPALIVE_INTERVAL_S = 15.0
# How long a page that draws the camera picture is kept waiting for the next one.
PICTURE_REQUEST_S = 10.0
# What somebody clicked on the page of a virtual factory, as JSON.
REQUEST_PATH = "/request"
# Does it; why not, or ''.
PageHandler = Callable[[dict[str, Any]], str]

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".glb": "model/gltf-binary",
    ".json": "application/json",
}

# Large enough that a part of 20 MB goes out in a few hundred writes.
SEND_CHUNK_BYTES = 1 << 20
# Worth compressing: the meshopt parts shrink to about 60 %, JSON and scripts far more.
GZIP_SUFFIXES = {".glb", ".json", ".js"}
GZIP_LEVEL = 6


def model_file(factory_dir: Path = FACTORY_MODEL_DIR) -> Path:
    """The camera station to show: the part of the factory, its light copy if optimise.sh made one."""
    web = factory_dir / WEB_PARTS_PREFIX / CAMERA_STATION_PART
    return web if web.is_file() else factory_dir / FULL_PARTS_PREFIX / CAMERA_STATION_PART


def pose_event(payload: bytes) -> str | None:
    """Turn one i/ptu/pos payload into the JSON the page reads; None if it is not a position."""
    try:
        reading = json.loads(payload)
        pan, tilt = reading["pan"], reading["tilt"]
    except ValueError, KeyError, TypeError:
        return None
    # bool is an int to Python, but true is not a position.
    if any(
        isinstance(value, bool) or not isinstance(value, int | float)
        for value in (pan, tilt)
    ):
        return None
    return position_event(
        PtuPosition.from_units(pan, tilt), reading.get("ts"), units=(pan, tilt)
    )


def position_event(
    position: PtuPosition,
    ts: object,
    source: str = PTU_POSITION_TOPIC,
    units: tuple[float, float] | None = None,
    factory: dict[str, Any] | None = None,
) -> str:
    """The JSON the page reads for one pose. source is what the page says it follows.

    factory is what the factory does, for a page that shows a virtual factory. It comes with the pose because a
    browser opens only six connections to one server, over all pages, and each stream takes one for good.
    """
    pan, tilt = units if units is not None else position.to_units()
    return json.dumps(
        {
            "pan_deg": position.pan_deg,
            "tilt_deg": position.tilt_deg,
            "pan": pan,
            "tilt": tilt,
            "ts": ts,
            "source": source,
        }
        | ({"factory": factory} if factory is not None else {})
    )


JPEG_DATA_URI = "data:image/jpeg;base64,"


def frame_event(payload: bytes) -> str | None:
    """Turn one i/cam payload into the JSON the page reads; None if it is not a frame.

    The frame stays the base64 JPEG it arrived as: a browser shows that
    directly, so nothing is decoded here.
    """
    try:
        reading = json.loads(payload)
        data = reading["data"]
    except ValueError, KeyError, TypeError:
        return None
    if not isinstance(data, str) or not data:
        return None
    if data.startswith("data:"):
        # The page puts this into an <img>; anything but an image has no business there.
        if not data.startswith("data:image/"):
            return None
    else:
        data = JPEG_DATA_URI + data
    return json.dumps({"image": data, "ts": reading.get("ts")})


class LatestFeed:
    """The latest event of one kind, handed from the MQTT thread to every open page."""

    def __init__(self) -> None:
        self._changed = threading.Condition()
        self._version = 0
        self._event: str | None = None

    def update(self, event: str) -> None:
        with self._changed:
            self._version += 1
            self._event = event
            self._changed.notify_all()

    def newer_than(self, seen_version: int, timeout_s: float) -> tuple[int, str | None]:
        """Wait for an event newer than seen_version; (seen_version, None) if none came in time.

        Only the latest pose or frame matters to a viewer, so events that
        arrive faster than a page reads them are skipped, not queued.
        """
        with self._changed:
            self._changed.wait_for(lambda: self._version > seen_version, timeout_s)
            if self._version > seen_version:
                return self._version, self._event
            return seen_version, None


def inside(root: Path, relative: str) -> Path | None:
    """root / relative, or None if that leaves root."""
    target = (root / relative).resolve()
    # resolve() has followed every "..", so this keeps the request inside the directory.
    return target if target.is_relative_to(root) else None


def make_server(
    feed: LatestFeed,
    port: int,
    three_dir: Path,
    model: Path | None = None,
    frames: LatestFeed | None = None,
    assembly: Path = ASSEMBLY_FILE,
    factory_dir: Path = FACTORY_MODEL_DIR,
    timelines_dir: Path = TIMELINES_DIR,
    model_view: ModelView | None = None,
    handle_page: PageHandler | None = None,
) -> ThreadingHTTPServer:
    """The HTTP server for the pages, the models, three.js and the streams of poses and frames, on loopback.

    With model_view the factory page also draws the picture of the camera. With handle_page it can ask for
    something, for example an order; without, it only shows.
    """
    three_root = three_dir.resolve()
    factory_root = factory_dir.resolve()
    timelines_root = timelines_dir.resolve()
    served_model = model if model is not None else model_file(factory_dir)
    frame_feed = frames if frames is not None else LatestFeed()
    # Compressed bodies by ETag: a part is compressed once, not on every reload.
    compressed: dict[str, bytes] = {}
    compressed_lock = threading.Lock()

    def gzipped(tag: str, source: BinaryIO) -> bytes:
        with compressed_lock:
            body = compressed.get(tag)
        if body is None:
            body = gzip.compress(source.read(), GZIP_LEVEL, mtime=0)
            with compressed_lock:
                compressed[tag] = body
        return body

    def file_for(path: str) -> Path | None:
        if path == "/":
            return PAGE_FILE
        if path in ("/factory", "/factory/"):
            return FACTORY_PAGE_FILE
        if path == "/station_pose.js":
            return SHARED_SCRIPT
        if path == "/joint_player.js":
            return PLAYER_SCRIPT
        if path.startswith("/page/") and path.endswith(".js"):
            return inside(PAGE_SCRIPTS_DIR.resolve(), path.removeprefix("/page/"))
        if path == "/camera_station.glb":
            return served_model
        if path == "/factory/assembly.json":
            return assembly
        if path == "/factory/" + JOINTS_FILE_NAME:
            return assembly.with_name(JOINTS_FILE_NAME)
        if path.startswith("/timelines/") and path.endswith(".json"):
            return inside(timelines_root, path.removeprefix("/timelines/"))
        if path.startswith("/factory/" + FULL_PARTS_PREFIX):
            name = path.removeprefix("/factory/" + FULL_PARTS_PREFIX)
            web = inside(factory_root, WEB_PARTS_PREFIX + name)
            if web is not None and web.is_file():
                return web
        if path.startswith("/factory/"):
            return inside(factory_root, path.removeprefix("/factory/"))
        if path.startswith("/three/"):
            return inside(three_root, path.removeprefix("/three/"))
        return None

    def answer_request(body: bytes) -> str:
        """Why something the page asked for is not possible; '' if it is done."""
        if handle_page is None:
            return "this page only shows the factory"
        try:
            request = json.loads(body)
        except ValueError:
            request = None
        return handle_page(request) if isinstance(request, dict) else "no request"

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            path = unquote(urlsplit(self.path).path)
            if path == "/events":
                self.stream(feed)
            elif path == "/frames":
                self.stream(frame_feed)
            else:
                self.send_file(file_for(path), with_body=True)

        def do_HEAD(self) -> None:
            # The factory page asks for the sizes of the parts first, to load the light ones first.
            self.send_file(file_for(unquote(urlsplit(self.path).path)), with_body=False)

        def do_POST(self) -> None:
            page = self.headers.get(PAGE_HEADER)
            length = self.headers.get("Content-Length", "")
            if self.path not in (PICTURE_PATH, REQUEST_PATH):
                self.send_error(404)
            elif not page or not length.isdecimal():
                self.send_error(400)
            elif int(length) > LARGEST_PICTURE_BYTES:
                self.send_error(413)
            else:
                body = self.rfile.read(int(length))
                # An answer and not an error status, which every browser would log as a fault of the page.
                if self.path == REQUEST_PATH:
                    answer = answer_request(body)
                elif model_view is None:
                    answer = "none"
                else:
                    picture = body.decode("ascii", "replace")
                    answer = model_view.exchange(page, picture, PICTURE_REQUEST_S)
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Length", str(len(answer.encode())))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                try:
                    self.wfile.write(answer.encode())
                except BrokenPipeError, ConnectionResetError:
                    # A page that was closed while it waited.
                    pass

        def send_file(self, file: Path | None, with_body: bool) -> None:
            if file is None or not file.is_file():
                self.send_error(404)
                return
            with file.open("rb") as source:
                # Size and tag of the file that is sent, even if a build replaces it meanwhile.
                status = os.fstat(source.fileno())
                # The models are rebuilt in place, so the browser has to ask every
                # time; the tag spares it the 80 MB of the factory when nothing changed.
                # HEAD gives the size of the file itself: the page weighs its progress with it,
                # and the browser counts progress in decoded bytes.
                zipped = (
                    with_body
                    and file.suffix in GZIP_SUFFIXES
                    and "gzip" in self.headers.get("Accept-Encoding", "")
                )
                # The compressed body is another entity, so it has a tag of its own.
                tag = f'"{status.st_mtime_ns:x}-{status.st_size:x}{"-gz" if zipped else ""}"'
                if self.headers.get("If-None-Match") == tag:
                    self.send_response(304)
                    self.send_header("ETag", tag)
                    self.send_header("Vary", "Accept-Encoding")
                    self.send_header("Cache-Control", "no-cache")
                    self.end_headers()
                    return
                body = gzipped(tag, source) if zipped else None
                self.send_response(200)
                self.send_header(
                    "Content-Type",
                    CONTENT_TYPES.get(file.suffix, "application/octet-stream"),
                )
                length = len(body) if body is not None else status.st_size
                self.send_header("Content-Length", str(length))
                if body is not None:
                    self.send_header("Content-Encoding", "gzip")
                self.send_header("Vary", "Accept-Encoding")
                self.send_header("ETag", tag)
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                if not with_body:
                    return
                try:
                    if body is not None:
                        self.wfile.write(body)
                    else:
                        shutil.copyfileobj(source, self.wfile, SEND_CHUNK_BYTES)
                except BrokenPipeError, ConnectionResetError:
                    # A page that was closed in the middle of a large part.
                    pass

        def stream(self, events: LatestFeed) -> None:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            seen_version = 0
            try:
                while True:
                    seen_version, event = events.newer_than(
                        seen_version, KEEPALIVE_INTERVAL_S
                    )
                    self.wfile.write(
                        f"data: {event}\n\n".encode()
                        if event is not None
                        else b": keepalive\n\n"
                    )
                    self.wfile.flush()
            except BrokenPipeError, ConnectionResetError:
                pass

        def log_message(self, format: str, *args: object) -> None:
            # One line per request would bury the few messages that matter.
            pass

    class Server(ThreadingHTTPServer):
        # A page that is still open must not keep the process from exiting.
        daemon_threads = True

    return Server(("127.0.0.1", port), Handler)


def page_server(
    port: int,
    feed: LatestFeed,
    frames: LatestFeed,
    model_view: ModelView | None = None,
    handle_page: PageHandler | None = None,
) -> ThreadingHTTPServer:
    """make_server with the three.js and the model of this checkout; the error says what is missing."""
    three_dir = Path(setting("THREE_JS_DIR"))
    model = model_file()
    if not model.is_file():
        raise FileNotFoundError(
            f"{model} is missing; build it with assets/factory_24v/build.py"
        )
    return make_server(
        feed,
        port,
        three_dir,
        model,
        frames,
        model_view=model_view,
        handle_page=handle_page,
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_PORT,
        help="local port of the page (default: %(default)s)",
    )
    args = parser.parse_args()

    feed, frames = LatestFeed(), LatestFeed()
    try:
        host, port = factory_broker()
        server = page_server(args.port, feed, frames)
    except (RuntimeError, ValueError, OSError) as error:
        print(f"camera viewer: {error}", file=sys.stderr)
        return 1

    def on_connect(
        client: mqtt.Client,
        userdata: object,
        flags: mqtt.ConnectFlags,
        reason_code: mqtt.ReasonCode,
        properties: mqtt.Properties | None,
    ) -> None:
        # Subscribing here, not once after connect(), restores the subscription after a reconnect.
        client.subscribe([(PTU_POSITION_TOPIC, 0), (CAM_TOPIC, 0)])

    def on_message(
        client: mqtt.Client, userdata: object, message: mqtt.MQTTMessage
    ) -> None:
        is_frame = message.topic == CAM_TOPIC
        event = (
            frame_event(bytes(message.payload))
            if is_frame
            else pose_event(bytes(message.payload))
        )
        if event is None:
            # A frame is tens of kilobytes; its start is enough to see what came.
            print(
                f"ignored on {message.topic}: {bytes(message.payload)[:80]!r}",
                file=sys.stderr,
                flush=True,
            )
        else:
            (frames if is_frame else feed).update(event)

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message
    try:
        client.connect(host, port)
    except OSError as error:
        server.server_close()
        print(f"camera viewer: {error}", file=sys.stderr)
        return 1
    client.loop_start()
    print(
        f"camera viewer: http://localhost:{args.port} (whole factory: /factory) follows {PTU_POSITION_TOPIC} and {CAM_TOPIC} on {host}:{port}",
        flush=True,
    )
    print(f"model: {model_file().relative_to(REPO_ROOT)}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        client.loop_stop()
        client.disconnect()
    return 0


if __name__ == "__main__":
    sys.exit(main())
