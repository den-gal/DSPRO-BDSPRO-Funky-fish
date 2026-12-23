"""Where the pictures of the factory were taken from, and the way between a pixel and a point of the factory.

A camera is a JSON file in cameras/: W, H, fx (= fy), cx, cy in pixels, k1, k2 (radial distortion, OpenCV) and
rvec, tvec, which take millimetres in the frame of the factory (X to the sorting line, Y to the back, Z up, tray
top at 63) to the frame of the camera (x right, y down, z forward). "about" says how it was solved, and "joints"
how the axes of the factory stood in the picture. "picture" is its path from the root of the repository; the pictures
themselves are not in git (datasets/README.md). "held_back" is true for a picture that no part may be fitted to,
because score.py judges with it (docs/factory_model/verify.md). These files are the only list of the pictures.

The pan-tilt camera of the factory has one file, pan_tilt.json, for all its frames: at() gives the camera of a
frame from the pan and tilt that the unit reported, and "held_back" and "solved_on" are numbers of frames.
"""

import json
import math
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent / "cameras"

REPO_ROOT = Path(__file__).resolve().parents[3]
# The rig of the pan-tilt camera, one file for many pictures.
RIG = "pan_tilt"

Camera = dict


def pictures() -> dict[str, Path]:
    """The pictures with a camera of their own: name -> file."""
    return {path.stem: REPO_ROOT / load(path.stem)["picture"] for path in sorted(HERE.glob("*.json")) if path.stem != RIG}


def held_back() -> list[str]:
    """The pictures and frames that no part was fitted to."""
    return [*(name for name in pictures() if load(name)["held_back"]), *(f"frame_{index}" for index in load(RIG)["held_back"])]


def load(name: str) -> Camera:
    return json.loads((HERE / f"{name}.json").read_text())


def matrix(camera: Camera) -> np.ndarray:
    return np.array([[camera["fx"], 0, camera["cx"]], [0, camera["fx"], camera["cy"]], [0, 0, 1]], float)


def distortion(camera: Camera) -> np.ndarray:
    return np.array([camera.get("k1", 0.0), camera.get("k2", 0.0), 0.0, 0.0], float)


def rotation(camera: Camera) -> np.ndarray:
    return cv2.Rodrigues(np.array(camera["rvec"], float))[0]


def eye(camera: Camera) -> np.ndarray:
    """The place of the camera, factory mm."""
    return -rotation(camera).T @ np.array(camera["tvec"], float)


def project(camera: Camera, points) -> np.ndarray:
    # OpenCV takes no slices of a larger array.
    points = np.ascontiguousarray(np.asarray(points, float).reshape(-1, 3))
    pixels, _ = cv2.projectPoints(
        points, np.array(camera["rvec"], float), np.array(camera["tvec"], float), matrix(camera), distortion(camera)
    )
    return pixels.reshape(-1, 2)


def directions(camera: Camera, pixels) -> np.ndarray:
    """Unit vectors from the camera through the pixels, in the frame of the factory."""
    pixels = np.ascontiguousarray(np.asarray(pixels, float).reshape(-1, 1, 2))
    flat = cv2.undistortPoints(pixels, matrix(camera), distortion(camera)).reshape(-1, 2)
    rays = np.c_[flat, np.ones(len(flat))] @ rotation(camera)
    return rays / np.linalg.norm(rays, axis=1, keepdims=True)


def on_plane(camera: Camera, pixel, z: float) -> np.ndarray:
    """Where the ray of a pixel meets the height z."""
    ray, start = directions(camera, [pixel])[0], eye(camera)
    return start + (z - start[2]) / ray[2] * ray


def triangulate(seen: list[tuple[Camera, tuple[float, float]]]) -> tuple[np.ndarray, float]:
    """The point nearest to the rays of two or more cameras, and how far the worst ray misses it, mm."""
    normal, right = np.zeros((3, 3)), np.zeros(3)
    rays = [(eye(camera), directions(camera, [pixel])[0]) for camera, pixel in seen]
    for start, ray in rays:
        across = np.eye(3) - np.outer(ray, ray)
        normal += across
        right += across @ start
    point = np.linalg.solve(normal, right)
    return point, max(float(np.linalg.norm((np.eye(3) - np.outer(ray, ray)) @ (point - start))) for start, ray in rays)


def look_at(eye_mm, target_mm, focal_px: float, size: tuple[int, int]) -> Camera:
    """A level camera that looks from one point to another: a first guess for solve.py."""
    forward = np.asarray(target_mm, float) - np.asarray(eye_mm, float)
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, [0.0, 0.0, 1.0])
    right /= np.linalg.norm(right)
    turn = np.array([right, np.cross(forward, right), forward])
    width, height = size
    return {
        "W": width, "H": height, "fx": focal_px, "cx": width / 2, "cy": height / 2, "k1": 0.0, "k2": 0.0,
        "rvec": cv2.Rodrigues(turn)[0].ravel().tolist(), "tvec": (-turn @ np.asarray(eye_mm, float)).tolist(),
    }


def _turn(axis: str, degrees: float) -> np.ndarray:
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return np.array(
        {
            "x": [[1, 0, 0], [0, c, -s], [0, s, c]],
            "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]],
            "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]],
        }[axis]
    )


def real_angles(rig: dict, pan: float, tilt: float) -> tuple[float, float]:
    """What the joints pan and tilt of the model must be when the unit reports pan and tilt."""
    return rig["pan_scale"] * pan + rig["pan_zero"], rig["tilt_scale"] * tilt + rig["tilt_zero"]


def at(rig: dict, pan: float, tilt: float) -> Camera:
    """The camera of a frame of the pan-tilt unit. pan, tilt: the degrees that the unit reports (i/ptu/pos)."""
    # The frame of the base: x right, y down, z forward at pan 0 and tilt 0, on the pan axis.
    real_pan, real_tilt = real_angles(rig, pan, tilt)
    pan_turn, tilt_turn = _turn("y", real_pan), _turn("x", real_tilt)
    looks = pan_turn @ tilt_turn @ _turn("y", rig["lens_yaw"]) @ _turn("z", rig["lens_roll"])
    place = pan_turn @ (np.array(rig["tilt_axis"]) + tilt_turn @ np.array(rig["lens"]))
    base = cv2.Rodrigues(np.array(rig["base_rvec"], float))[0]
    turn = looks.T @ base
    shift = looks.T @ (np.array(rig["base_tvec"], float) - place)
    return {
        **{name: rig[name] for name in ("W", "H", "fx", "cx", "cy", "k1", "k2")},
        "rvec": cv2.Rodrigues(turn)[0].ravel().tolist(),
        "tvec": shift.tolist(),
        "pucks": rig.get("pucks"),
        "online": rig.get("online", True),
    }
