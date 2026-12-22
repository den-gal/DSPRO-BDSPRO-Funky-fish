"""Finds where a picture was taken from, or how the pan-tilt camera is mounted, from the model itself.

    BLENDER=... uv run --group model python assets/factory_24v/verify/solve.py photo_01 --work DIR
    BLENDER=... uv run --group model python assets/factory_24v/verify/solve.py pan_tilt --work DIR

It starts from the camera that cameras/ holds now, draws the model from there, finds its corners in the picture
(matching.py), moves the camera until they fit, and starts again with a smaller search. For a new picture, put a
rough camera into cameras/ first (cameras.look_at) and add the picture to overlay.PICTURES. Only parts that nobody
drew by eye are used: the plates and mechanics of the CAD, and the board and case of the data sheet. The result
goes to DIR/NAME.json; copy it to cameras/ after a look at it with overlay.py.
"""

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cameras  # noqa: E402
import matching  # noqa: E402
import overlay  # noqa: E402

FIXED_PARTS = {"BASE", "HBW", "MPO", "SLD", "DPS", "PLATE_LINKS"}
# Frames of the pan-tilt camera that show enough fixed parts. The others are kept to check the result (score.py).
FRAMES = (11, 12, 14, 15, 16, 17, 19, 21, 22, 23, 25, 26, 28, 29, 32, 34, 35, 37, 38)
# How the real factory stands when it is idle.
IDLE = {"vgr_rotate": 0.0, "vgr_extend": 0.0, "vgr_lift": 5.0, "mpo_crane_travel": 193.7}
# One unit of the reported angle, degrees, may be off by about this much from frame to frame.
ANGLE_ERROR = 0.33

# What the solver may change, with the size of a sensible step.
PHOTO_STEPS = {"fx": 50.0, "k1": 0.05}
RIG_STEPS = {"fx": 50.0, "k1": 0.1, "pan_scale": 0.05, "tilt_scale": 0.05, "pan_zero": 5.0, "tilt_zero": 5.0, "lens_roll": 1.0}


def moved(rig: dict, change: np.ndarray, turned: tuple[int, ...]) -> tuple[np.ndarray, np.ndarray]:
    """rvec and tvec after a small turn about the axes turned and a shift."""
    turn = np.zeros(3)
    turn[list(turned)] = change[: len(turned)]
    small = cv2.Rodrigues(turn)[0]
    prefix = "base_" if "base_rvec" in rig else ""
    old = cv2.Rodrigues(np.array(rig[prefix + "rvec"], float))[0]
    return cv2.Rodrigues(small @ old)[0].ravel(), small @ np.array(rig[prefix + "tvec"], float) + change[len(turned) :]


def fit(state: dict, seen: dict[str, matching.Corners], camera_of, steps: dict, turned: tuple[int, ...], per_picture: int) -> tuple[dict, dict[str, np.ndarray]]:
    """The state with the least distance between corners, and what is left per picture, pixels."""
    names, free, pose = sorted(seen), list(steps), len(turned) + 3
    prefix = "base_" if "base_rvec" in state else ""

    def unpack(x: np.ndarray) -> dict:
        rvec, tvec = moved(state, x[:pose], turned)
        return {**state, prefix + "rvec": rvec.tolist(), prefix + "tvec": tvec.tolist(), **{key: float(value) for key, value in zip(free, x[pose:])}}

    def left(x: np.ndarray) -> dict[str, np.ndarray]:
        now, own = unpack(x), x[pose + len(free) :].reshape(len(names), per_picture)
        return {name: cameras.project(camera_of(now, name, own[index]), seen[name].point) - seen[name].photo_px for index, name in enumerate(names)}

    start = np.concatenate([np.zeros(pose), [state[key] for key in free], np.zeros(per_picture * len(names))])
    scale = np.concatenate([np.full(len(turned), 0.02), np.full(3, 10.0), list(steps.values()), np.ones(per_picture * len(names))])
    solved = least_squares(
        lambda x: np.concatenate([*(miss.ravel() for miss in left(x).values()), x[pose + len(free) :] / ANGLE_ERROR]),
        start, loss="soft_l1", f_scale=1.5, x_scale=scale,
    )
    return unpack(solved.x), left(solved.x)


def keep(corners: matching.Corners, which: np.ndarray) -> matching.Corners:
    return matching.Corners(*(getattr(corners, field)[which] for field in ("part", "point", "model_px", "photo_px", "alike")))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("name", help="a picture of overlay.PICTURES, or pan_tilt")
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--model", type=Path, help="DIR with parts/ and joints.json (default: the model of the repository)")
    parser.add_argument("--search", type=float, default=30.0, help="how far off the first camera may be, pixels")
    parser.add_argument("--rounds", type=int, default=3)
    args = parser.parse_args()
    args.work.mkdir(parents=True, exist_ok=True)
    parts = args.model / "parts" if args.model else overlay.REPO_ROOT / "factory_models" / "factory_24v" / "parts"
    joints = args.model / "joints.json" if args.model else overlay.REPO_ROOT / "assets" / "factory_24v" / "joints.json"
    state = cameras.load(args.name)
    if args.name == "pan_tilt":
        rows = overlay.pose_frames()
        pictures = {f"frame_{index}": overlay.decode(rows[index]) for index in FRAMES}
        angles = {f"frame_{index}": np.array([rows[index]["pan_deg"], rows[index]["tilt_deg"]]) for index in FRAMES}
        # A turn of the mounting about the upright axis is the same as pan_zero.
        steps, turned, per_picture = RIG_STEPS, (0, 2), 2
        camera_of = lambda rig, name, error: cameras.at(rig, *(angles[name] + error))  # noqa: E731
        values_of = lambda rig, name: dict(zip(("pan", "tilt"), cameras.real_angles(rig, *angles[name])))  # noqa: E731
    else:
        pictures, steps, turned, per_picture = {args.name: overlay.reference(args.name)[0]}, PHOTO_STEPS, (0, 1, 2), 0
        camera_of, values_of = (lambda camera, name, error: camera), (lambda camera, name: {})
    for turn in range(args.rounds):
        search, shots = max(4.0, args.search * 0.5**turn), []
        for name in pictures:
            camera = camera_of(state, name, np.zeros(2))
            scale = min(1600 / camera["W"], 2.6)
            shots.append({"camera": camera, "scale": scale, "margin": overlay.MARGIN, "out": str(args.work / name), "values": {**IDLE, **values_of(state, name)}})
        overlay.render(shots, parts, joints, args.work, samples=8, places=True)
        seen = {}
        for name, shot in zip(pictures, shots):
            corners = matching.find(pictures[name], shot["camera"], shot["out"], shot["scale"], search, FIXED_PARTS)
            corners = keep(corners, ~np.isnan(corners.photo_px[:, 0]))
            if len(corners.part) >= 4:
                seen[name] = corners
        for _ in range(4):
            state, left = fit(state, seen, camera_of, steps, turned, per_picture)
            miss = {name: np.linalg.norm(rest, axis=1) for name, rest in left.items()}
            limit = max(2.5, 2.5 * float(np.median(np.concatenate(list(miss.values())))))
            seen = {name: keep(corners, miss[name] < limit) for name, corners in seen.items() if (miss[name] < limit).sum() >= 4}
        rest = np.concatenate([values[values < limit] for values in miss.values()])
        print(f"round {turn + 1}: {len(rest)} corners in {len(seen)} pictures, median error {np.median(rest):.2f} px", flush=True)
    (args.work / f"{args.name}.json").write_text(json.dumps(state, indent=1) + "\n")
    print(args.work / f"{args.name}.json")


if __name__ == "__main__":
    main()
