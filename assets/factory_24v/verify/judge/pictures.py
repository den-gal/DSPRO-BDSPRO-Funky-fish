"""Pictures of factory pages through the cameras of the reference photos: what the judges of rounds.py compare.

    uv run --group model python assets/factory_24v/verify/judge/pictures.py WORK \
        --page old=http://localhost:8201 --page new=http://localhost:8137 --refs photo_01,photo_02,photo_03

Each page is a running factory_io.camera.viewer, of this version or of another one. WORK must lie outside the repository:
it gets the photos too, and those show a room and people. Written are WORK/NAME/REF.png, the model with the lens of the
photo; REF_mask.png, white where the model is; and WORK/real/REF.png. A small frame of the pan-tilt camera stays small.

Needs Chrome (CHROME, default /usr/bin/google-chrome) with a graphics card, node, and npm for the first run.
"""

import argparse
import base64
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1])]
import cameras
import layout
import overlay

# No picture is wider than this, px.
WIDEST = 2212


def through(name: str) -> tuple[np.ndarray, dict, dict]:
    """The photo, its camera, and the same camera as pictures.mjs wants it: metres, glTF axes."""
    picture, camera, joints = overlay.reference(name)
    width = min(camera["W"], WIDEST)
    size = width, round(camera["H"] * width / camera["W"])

    def page(vector: np.ndarray) -> list[float]:
        return [float(vector[0]), float(vector[2]), float(-vector[1])]

    right, down, ahead = cameras.rotation(camera)
    eye = (cameras.eye(camera) - np.array([0, 0, layout.CASE_UNDERSIDE])) / 1000
    # A frame of the pan-tilt camera is compared with the look of that camera, a photo with that of the phone.
    view = {"eye": page(eye), "right": page(right), "up": page(-down), "back": page(-ahead), "joints": joints, "pucks": camera.get("pucks"),
            "online": camera.get("online", True), "station": name.startswith("frame_"),
            **{key: camera[key] for key in ("W", "H", "fx", "cx", "cy")}, "margin": overlay.MARGIN, "drawn": [round(side * overlay.MARGIN) for side in size]}
    return cv2.resize(picture, size, interpolation=cv2.INTER_AREA), camera, view


def packages() -> Path:
    """The folder with the node packages. They are pinned and kept outside the repository."""
    folder = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "factory_24v_judge"
    folder.mkdir(parents=True, exist_ok=True)
    wanted = (HERE / "package.json").read_text()
    if not (folder / "node_modules").is_dir() or (folder / "package.json").read_text() != wanted:
        (folder / "package.json").write_text(wanted)
        subprocess.run(["npm", "install", "--no-audit", "--no-fund", "--loglevel=error"], cwd=folder, check=True)
    # Node looks for packages beside the script.
    shutil.copyfile(HERE / "pictures.mjs", folder / "pictures.mjs")
    return folder


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("work", type=Path)
    parser.add_argument("--page", action="append", required=True, metavar="NAME=URL")
    parser.add_argument("--refs", default="photo_01,photo_02,photo_03")
    args = parser.parse_args()
    work = args.work.resolve()
    if work.is_relative_to(cameras.REPO_ROOT):
        sys.exit("pictures: WORK is inside the repository, and the photos must not get into it")
    views = {}
    for name in args.refs.split(","):
        photo, camera, views[name] = through(name)
        views[name]["camera"] = camera
        (work / "real").mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(work / "real" / f"{name}.png"), photo)
        if views[name]["station"]:
            # The page makes its view as bright as the frame beside it, so it has to see the frame.
            views[name]["frame"] = "data:image/png;base64," + base64.b64encode(cv2.imencode(".png", photo)[1]).decode()
    listed = work / "views.json"
    listed.write_text(json.dumps(views))
    script = packages() / "pictures.mjs"
    for name, url in (item.split("=", 1) for item in args.page):
        out = work / name
        subprocess.run(["node", str(script), url.rstrip("/"), str(out), str(listed)], check=True)
        for ref, view in views.items():
            scale = view["drawn"][0] / overlay.MARGIN / view["W"]
            for drawn, bent in (("straight", ref), ("outline", f"{ref}_mask")):
                straight = out / f"{ref}_{drawn}.png"
                cv2.imwrite(str(out / f"{bent}.png"), overlay.bend(cv2.imread(str(straight)), view["camera"], scale, cv2.INTER_CUBIC))
                straight.unlink()
        print(f"{name}: {', '.join(views)}", flush=True)


if __name__ == "__main__":
    main()
