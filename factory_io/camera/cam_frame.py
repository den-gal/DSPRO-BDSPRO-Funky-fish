import base64
import io
import json
import sys
from pathlib import Path

from PIL import Image

from factory_io.camera.ptu_client import read_topic_json

CAM_TOPIC = "i/cam"

# Width and height of a frame, and the focal length of the lens in the same pixels, which makes the picture 49.5
# degrees wide. Solved like the angles of ptu_position.real_angles(). The lens also bends straight lines a little
# (k1 -0.17 in pan_tilt.json); nothing here corrects that.
FRAME_SIZE = (320, 240)
FOCAL_LENGTH_PX = 347.3


def decode_cam_frame(data_uri: str) -> Image.Image:
    """Decode the "data" field of an i/cam message into an image.

    The field is a data URI ("data:image/jpeg;base64,..."); a bare base64
    string is accepted too.
    """
    encoded = data_uri.split(",", 1)[-1]
    return Image.open(io.BytesIO(base64.b64decode(encoded)))


def encode_cam_frame(image: Image.Image) -> str:
    """Encode an image as the "data" field of an i/cam message: a JPEG data URI."""
    jpeg = io.BytesIO()
    image.save(jpeg, format="JPEG")
    return "data:image/jpeg;base64," + base64.b64encode(jpeg.getvalue()).decode("ascii")


def read_cam_frame() -> Image.Image:
    """Block until the next frame arrives on i/cam and return it."""
    return decode_cam_frame(str(read_topic_json(CAM_TOPIC)["data"]))


def export_frames(jsonl_path: Path, out_dir: Path) -> int:
    """Write every frame of a recorded i/cam JSONL file as a numbered JPEG."""
    out_dir.mkdir(parents=True, exist_ok=True)
    count = 0
    with jsonl_path.open() as lines:
        for count, line in enumerate(lines, start=1):
            frame = decode_cam_frame(json.loads(line)["data"])
            frame.save(out_dir / f"{count:04d}.jpg")
    return count


if __name__ == "__main__":
    # No arguments: show one live frame. Two arguments: recorded JSONL file
    # and the directory to export its frames into.
    if len(sys.argv) == 3:
        print(export_frames(Path(sys.argv[1]), Path(sys.argv[2])), "frames written")
    else:
        live_frame = read_cam_frame()
        print(live_frame.format, live_frame.size, live_frame.mode)
        live_frame.show()
