"""How well each part of a model fits the pictures, in numbers: the same rule for every model.

    BLENDER=... uv run --group model python assets/factory_24v/verify/score.py OUT_DIR [--refs photo_05,frame_18] \
        --model old=DIR1 --model new=DIR2 [--set vgr_rotate=0 ...]

DIR holds parts/ and joints.json. For every part: corners of the model that the pictures show at all (n), the
share that is found again within REACH_MM of where the model has it (more is better: shape and wiring are right),
and the middle distance of those, mm (less is better: the place is right). A distance is across the view; a picture
does not see an error along its own ray, so use pictures from more than one side.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cameras  # noqa: E402
import matching  # noqa: E402
import overlay  # noqa: E402

REACH_MM = 15.0
# The pictures that no part was fitted to (docs/factory_model/verify.md).
HELD_BACK = "photo_05,frame_13,frame_18,frame_20,frame_24,frame_27,frame_30,frame_33,frame_36,frame_39"


def score(model: Path, names: list[str], values: dict, out: Path) -> dict[str, dict[str, list]]:
    poses = json.loads((model / "joints.json").read_text())["poses"]
    shots, views = [], {}
    for name in names:
        picture, camera, turned = overlay.reference(name)
        scale = min(1600 / camera["W"], 3.0)
        prefix = str(out / name)
        views[name] = (picture, camera, scale, prefix)
        shots.append({"camera": camera, "scale": scale, "margin": overlay.MARGIN, "out": prefix, "values": {**poses["HBW"]["park"], **turned, **values}})
    overlay.render(shots, model / "parts", model / "joints.json", out, samples=12, places=True)
    found: dict[str, dict[str, list]] = {}
    for name, (picture, camera, scale, prefix) in views.items():
        # The search reaches REACH_MM at the distance of the middle of the factory.
        reach = REACH_MM * camera["fx"] / np.linalg.norm(cameras.eye(camera) - np.array([0.0, 0.0, 100.0]))
        corners = matching.find(picture, camera, prefix, scale, reach)
        depth = (corners.point @ cameras.rotation(camera).T + np.array(camera["tvec"]))[:, 2] if len(corners.part) else np.empty(0)
        off = np.linalg.norm(corners.photo_px - corners.model_px, axis=1) * depth / camera["fx"]
        for part in np.unique(corners.part):
            found.setdefault(str(part), {})[name] = off[corners.part == part].tolist()
    return found


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out", type=Path)
    parser.add_argument("--refs", default=HELD_BACK)
    parser.add_argument("--model", action="append", required=True, metavar="NAME=DIR")
    parser.add_argument("--set", action="append", default=[], metavar="JOINT=VALUE")
    args = parser.parse_args()
    values = {name: float(value) for name, value in (item.split("=") for item in args.set)}
    results = {}
    for item in args.model:
        name, _, folder = item.partition("=")
        out = args.out / name
        out.mkdir(parents=True, exist_ok=True)
        results[name] = score(Path(folder), args.refs.split(","), values, out)
    (args.out / "score.json").write_text(json.dumps(results))
    print(f"{'part':16}" + "".join(f"| {name:>10}: n  found  middle mm " for name in results))
    for part in sorted({part for result in results.values() for part in result}):
        line = f"{part:16}"
        for result in results.values():
            off = np.array([value for values_ in result.get(part, {}).values() for value in values_])
            seen = off[~np.isnan(off)]
            line += f"| {len(off):12} {len(seen) / max(len(off), 1):6.0%} {np.median(seen) if len(seen) else np.nan:10.1f} "
        print(line)


if __name__ == "__main__":
    main()
