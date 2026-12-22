"""The model over a picture of the real factory, seen by the same camera.

    BLENDER=/path/to/blender uv run --group model python assets/factory_24v/verify/overlay.py OUT_DIR \
        --refs photo_01,frame_16 [--parts DIR] [--joints FILE] [--crop X0,Y0,X1,Y1] [--set vgr_lift=40]

A reference is photo_01 .. photo_05, top (official picture from above), video (frame 43 of our video), or frame_N:
frame N of the 49 frames of the pan-tilt camera with a known position. For each it writes OUT_DIR/REF.jpg: the
picture, the model, both mixed, and the picture with the outlines of the parts of the model.

The pictures are not in the repository: `uv run python -m datasets.fetch` gets them (datasets/README.md).
"""

import argparse
import base64
import json
import os
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cameras  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[3]
EXTERNAL = REPO_ROOT / "datasets" / "external"
PICTURES = {
    **{f"photo_0{n}": EXTERNAL / "factory_photos" / f"photo_0{n}.jpg" for n in range(1, 6)},
    "top": EXTERNAL / "official_images" / "high_quality" / "official_560840_plc_1302x968.jpg",
    "video": EXTERNAL / "factory_video" / "video" / "frames" / "f_0043.jpg",
}
POSE_FRAMES = REPO_ROOT / "datasets" / "camera" / "poses" / "poses.jsonl"
# build.py puts the underside of the case at 0 (parts/base.py).
UNDERSIDE_Z = 37.0
# Wider than the picture, so that bending to the lens finds model outside the straight picture.
MARGIN = 1.35


def pose_frames() -> dict[int, dict]:
    return {row["index"]: row for row in map(json.loads, POSE_FRAMES.read_text().splitlines())}


def decode(row: dict) -> np.ndarray:
    return cv2.imdecode(np.frombuffer(base64.b64decode(row["data"].split(",")[1]), np.uint8), cv2.IMREAD_COLOR)


def reference(name: str, rig: dict | None = None) -> tuple[np.ndarray, dict, dict]:
    """The picture, its camera, and the joint values that belong to it."""
    if name.startswith("frame_"):
        row = pose_frames()[int(name.removeprefix("frame_"))]
        rig = rig or cameras.load("pan_tilt")
        pan, tilt = row["pan_deg"], row["tilt_deg"]
        real = cameras.real_angles(rig, pan, tilt)
        return decode(row), cameras.at(rig, pan, tilt), dict(zip(("pan", "tilt"), real))
    picture = cv2.imread(str(PICTURES[name]))
    if picture is None:
        sys.exit(f"overlay: {PICTURES[name]} is missing; uv run python -m datasets.fetch gets it")
    camera = cameras.load(name)
    return picture, camera, camera.get("joints", {})


def at_rest(joints: Path) -> dict[str, float]:
    """The axes as the factory stands when nothing runs: the pose "idle" of each station."""
    poses = json.loads(joints.read_text())["poses"]
    return {joint: value for station in poses.values() for joint, value in (station.get("idle") or station.get("park") or {}).items()}


def render(shots: list[dict], parts: Path, joints: Path, work: Path, samples: int = 16, places: bool = False) -> None:
    jobs = work / "jobs.json"
    jobs.write_text(json.dumps({"parts": str(parts), "joints": str(joints), "samples": samples, "shots": shots, "places": places}))
    command = [os.environ.get("BLENDER", "blender"), "-b", "-P", str(Path(__file__).with_name("render.py")), "--", str(jobs)]
    done = subprocess.run(command, capture_output=True, text=True)
    if done.returncode or "Traceback" in done.stdout + done.stderr:
        sys.exit("overlay: Blender failed\n" + (done.stdout + done.stderr)[-3000:])


def bend(drawn: np.ndarray, camera: dict, scale: float, nearest: bool = False) -> np.ndarray:
    """A straight, wider render as the lens of the picture would show it, in the size of the picture times scale."""
    height, width = round(camera["H"] * scale), round(camera["W"] * scale)
    u, v = np.meshgrid((np.arange(width) + 0.5) / scale - 0.5, (np.arange(height) + 0.5) / scale - 0.5)
    pixels = np.stack([u.ravel(), v.ravel()], 1).reshape(-1, 1, 2)
    k = cameras.matrix(camera)
    flat = cv2.undistortPoints(pixels, k, cameras.distortion(camera), P=k).reshape(height, width, 2)
    zoom = drawn.shape[1] / (camera["W"] * MARGIN)
    across = (flat[..., 0] + 0.5 + camera["W"] * (MARGIN - 1) / 2) * zoom - 0.5
    down = (flat[..., 1] + 0.5 + camera["H"] * (MARGIN - 1) / 2) * zoom - 0.5
    return cv2.remap(drawn, across.astype(np.float32), down.astype(np.float32), cv2.INTER_NEAREST if nearest else cv2.INTER_LINEAR)


def places(prefix: str) -> np.ndarray:
    """The point of the factory, mm, that each pixel of a render shows (render.py with "places")."""
    drawn = cv2.imread(f"{prefix}_places.png", cv2.IMREAD_UNCHANGED)[..., 2::-1].astype(np.float32) / 65535.0
    return (drawn - 0.5) * 4000.0 + np.array([0.0, 0.0, UNDERSIDE_Z], np.float32)


def outlines(ids: np.ndarray) -> np.ndarray:
    ids, edge = ids.astype(int), np.zeros(ids.shape[:2], bool)
    edge[:, 1:] |= np.abs(ids[:, 1:] - ids[:, :-1]).max(2) > 3
    edge[1:] |= np.abs(ids[1:] - ids[:-1]).max(2) > 3
    return edge


def compose(picture: np.ndarray, look: np.ndarray, ids: np.ndarray, scale: float) -> np.ndarray:
    height, width = look.shape[:2]
    photo = cv2.resize(picture, (width, height), interpolation=cv2.INTER_CUBIC)
    alpha = look[..., 3:] / 255.0
    model = (look[..., :3] * alpha + 90 * (1 - alpha)).astype(np.uint8)
    mixed = np.where(alpha > 0.5, cv2.addWeighted(photo, 0.5, model, 0.5, 0), photo)
    drawn = photo.copy()
    drawn[outlines(ids)] = (0, 255, 255)
    return np.vstack([np.hstack([photo, model]), np.hstack([mixed, drawn])])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out", type=Path)
    parser.add_argument("--refs", default="photo_01,photo_02,photo_05,top,frame_17,frame_28")
    parser.add_argument("--parts", type=Path, default=REPO_ROOT / "factory_models" / "factory_24v" / "parts")
    parser.add_argument("--joints", type=Path, default=REPO_ROOT / "assets" / "factory_24v" / "joints.json")
    parser.add_argument("--rig", type=Path, help="another pan_tilt.json")
    parser.add_argument("--set", action="append", default=[], metavar="JOINT=VALUE", help="joint values, on top of the factory at rest")
    parser.add_argument("--crop", help="X0,Y0,X1,Y1 in pixels of the picture")
    parser.add_argument("--width", type=int, default=1100, help="width of one of the four pictures")
    parser.add_argument("--samples", type=int, default=16)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rig = json.loads(args.rig.read_text()) if args.rig else None
    rest = at_rest(args.joints)
    asked = {name: float(value) for name, value in (item.split("=") for item in args.set)}
    found, shots = {}, []
    for name in args.refs.split(","):
        picture, camera, values = reference(name, rig)
        if args.crop:
            x0, y0, x1, y1 = map(int, args.crop.split(","))
            picture = picture[y0:y1, x0:x1]
            camera = {**camera, "W": x1 - x0, "H": y1 - y0, "cx": camera["cx"] - x0, "cy": camera["cy"] - y0}
        scale = args.width / camera["W"]
        found[name] = (picture, camera, scale)
        shots.append({"camera": camera, "scale": scale, "margin": MARGIN, "out": str(args.out / name), "values": {**rest, **values, **asked}})
    render(shots, args.parts, args.joints, args.out, args.samples)
    for name, (picture, camera, scale) in found.items():
        look = bend(cv2.imread(str(args.out / f"{name}_look.png"), cv2.IMREAD_UNCHANGED), camera, scale)
        ids = bend(cv2.imread(str(args.out / f"{name}_ids.png")), camera, scale, nearest=True)
        cv2.imwrite(str(args.out / f"{name}.jpg"), compose(picture, look, ids, scale), [cv2.IMWRITE_JPEG_QUALITY, 88])
        print(args.out / f"{name}.jpg")


if __name__ == "__main__":
    main()
