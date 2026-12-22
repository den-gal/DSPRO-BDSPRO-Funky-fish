"""From pixels of the pictures to millimetres of the factory, and back.

    uv run --group model python assets/factory_24v/verify/locate.py photo_01:647,631 photo_02:629,987
        the point that two or more pictures show; "gap" is how far the rays miss each other, a check of the picks
    ... locate.py photo_02:489,1435 --z 122
        where the ray of one picture meets a height
    ... locate.py --around -484,158,197 --out look.jpg [--refs photo_01,photo_02,frame_17] [--half 60]
        the same place in each picture that shows it, with pixel numbers, to pick the pixels for the first form

References are those of overlay.py. Pixels count from the top left corner of the original picture.
"""

import argparse
import itertools
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cameras  # noqa: E402
import overlay  # noqa: E402

# How well a point can be picked, pixels: in a phone photo or frame. The printed spread uses it.
PICK_ERROR = 2.0
ALL = ("photo_01", "photo_02", "photo_03", "photo_05", "top", "video")
TILE = 460


def spread(seen: list, solve) -> np.ndarray:
    """The largest move of the result when any one pick is off by PICK_ERROR."""
    centre, worst = solve(seen), np.zeros(3)
    for index, (du, dv) in itertools.product(range(len(seen)), ((PICK_ERROR, 0), (0, PICK_ERROR))):
        moved = list(seen)
        camera, (u, v) = moved[index]
        moved[index] = (camera, (u + du, v + dv))
        worst = np.maximum(worst, np.abs(solve(moved) - centre))
    return worst


def tile(name: str, point: np.ndarray, half: int) -> np.ndarray | None:
    picture, camera, _ = overlay.reference(name)
    depth = (cameras.rotation(camera) @ point + np.array(camera["tvec"]))[2]
    if depth <= 0:
        return None
    u, v = cameras.project(camera, [point])[0]
    if name.startswith("frame_"):
        half = max(20, half // 3)
    if not (0 <= u < camera["W"] and 0 <= v < camera["H"]):
        return None
    x0, y0 = int(u) - half, int(v) - half
    padded = cv2.copyMakeBorder(picture, half, half, half, half, cv2.BORDER_CONSTANT)
    drawn = cv2.resize(padded[y0 + half : y0 + 3 * half, x0 + half : x0 + 3 * half], (TILE, TILE), interpolation=cv2.INTER_CUBIC)
    zoom = TILE / (2 * half)
    step = 10 if half <= 60 else 20
    for start, horizontal in ((x0, True), (y0, False)):
        for value in range((start // step + 1) * step, start + 2 * half, step):
            at = int((value - start) * zoom)
            line = ((at, 0), (at, 8)) if horizontal else ((0, at), (8, at))
            cv2.line(drawn, *line, (0, 255, 255), 1)
            where = (at + 2, 18) if horizontal else (10, at + 4)
            cv2.putText(drawn, str(value), where, cv2.FONT_HERSHEY_SIMPLEX, 0.36, (0, 255, 255), 1, cv2.LINE_AA)
    cv2.drawMarker(drawn, (int((u - x0) * zoom), int((v - y0) * zoom)), (255, 0, 255), cv2.MARKER_CROSS, 22, 1)
    cv2.putText(drawn, name, (12, TILE - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 255), 2, cv2.LINE_AA)
    return drawn


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("picks", nargs="*", metavar="REF:U,V")
    parser.add_argument("--z", type=float, help="height in mm of the factory")
    parser.add_argument("--around", help="X,Y,Z in mm of the factory (write --around=-484,158,197)")
    parser.add_argument("--refs", default=",".join(ALL))
    parser.add_argument("--half", type=int, default=60, help="half size of a crop, pixels of a photo")
    parser.add_argument("--out", type=Path, default=Path("look.jpg"))
    args = parser.parse_args()
    if args.around:
        point = np.array([float(value) for value in args.around.split(",")])
        tiles = [drawn for name in args.refs.split(",") if (drawn := tile(name, point, args.half)) is not None]
        rows = [tiles[start : start + 4] for start in range(0, len(tiles), 4)]
        blank = np.zeros((TILE, TILE, 3), np.uint8)
        cv2.imwrite(str(args.out), np.vstack([np.hstack(row + [blank] * (min(4, len(tiles)) - len(row))) for row in rows]))
        print(args.out)
        return
    seen = []
    for pick in args.picks:
        name, _, pixel = pick.partition(":")
        seen.append((overlay.reference(name)[1], tuple(float(value) for value in pixel.split(","))))
    if args.z is not None:
        for (camera, pixel), pick in zip(seen, args.picks):
            solve = lambda items: cameras.on_plane(*items[0], args.z)  # noqa: E731
            print(pick, solve([(camera, pixel)]).round(1), "+-", spread([(camera, pixel)], solve).round(1))
    else:
        point, gap = cameras.triangulate(seen)
        print(point.round(1), "gap", round(gap, 1), "+-", spread(seen, lambda items: cameras.triangulate(items)[0]).round(1))


if __name__ == "__main__":
    main()
