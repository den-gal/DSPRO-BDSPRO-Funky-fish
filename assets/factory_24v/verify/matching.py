"""Finds corners of the model in a picture of the factory.

The model is drawn from the camera of the picture. Around each clear corner of the render, the pattern of edges is
searched for in the picture nearby. Edges and not colours, because light and material differ. Two users: solve.py
moves the camera until fixed parts fit, score.py says how far each part is off.
"""

import json
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
import overlay

# Half size of the pattern around a corner, and distance between corners, pixels of the render.
PATTERN = 24
APART = 12
# A match must look alike (correlation of the edges), and no other place nearby may look nearly as much alike.
ALIKE = 0.62
SECOND_BEST = 0.92


@dataclass
class Corners:
    part: np.ndarray  # name of the part each corner lies on
    point: np.ndarray  # the point of the model, mm
    model_px: np.ndarray  # where the model shows it, pixels of the picture
    photo_px: np.ndarray  # where the picture shows it; NaN: not found
    alike: np.ndarray


def _edges(grey: np.ndarray) -> np.ndarray:
    soft = cv2.GaussianBlur(grey, (0, 0), 1.6).astype(np.float32)
    return np.dstack([cv2.Sobel(soft, cv2.CV_32F, 1, 0), cv2.Sobel(soft, cv2.CV_32F, 0, 1)])


def _even_light(picture: np.ndarray) -> np.ndarray:
    return cv2.createCLAHE(3.0, (12, 9)).apply(cv2.cvtColor(picture, cv2.COLOR_BGR2GRAY))


def find(picture: np.ndarray, camera: dict, prefix: str, scale: float, search_px: float, parts: set[str] | None = None, limit: int = 4000) -> Corners:
    """prefix: what render.py wrote for this camera, with "places". search_px: how far to look, pixels of the picture."""
    look = overlay.bend(cv2.imread(prefix + "_look.png", cv2.IMREAD_UNCHANGED), camera, scale)
    ids = overlay.bend(cv2.imread(prefix + "_ids.png"), camera, scale, cv2.INTER_NEAREST)[..., ::-1].astype(int)
    places = overlay.bend(overlay.places(prefix), camera, scale, cv2.INTER_NEAREST)
    legend = json.loads(Path(prefix + "_ids.json").read_text())
    names = sorted(legend)
    owner = np.full(ids.shape[:2], -1)
    for index, name in enumerate(names):
        if parts is None or name in parts:
            owner[np.abs(ids - legend[name]).max(2) <= 2] = index

    height, width = look.shape[:2]
    photo = cv2.resize(picture, (width, height), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC)
    alpha = look[..., 3:] / 255.0
    model = _even_light((look[..., :3] * alpha + 128 * (1 - alpha)).astype(np.uint8))
    model_edges, photo_edges = _edges(model), _edges(_even_light(photo))
    reach = max(3, round(search_px * scale))
    rim = PATTERN + reach + 1
    # Away from the silhouette of a part, so that the pattern is not mostly background.
    mask = cv2.erode((owner >= 0).astype(np.uint8), np.ones((5, 5))) * 255
    mask[:rim], mask[-rim:], mask[:, :rim], mask[:, -rim:] = 0, 0, 0, 0
    spots = cv2.goodFeaturesToTrack(model, limit, 0.01, APART, mask=mask, blockSize=7)
    rows = []
    for u, v in ([] if spots is None else spots.reshape(-1, 2).astype(int)):
        pattern = model_edges[v - PATTERN : v + PATTERN + 1, u - PATTERN : u + PATTERN + 1]
        around = photo_edges[v - PATTERN - reach : v + PATTERN + reach + 1, u - PATTERN - reach : u + PATTERN + reach + 1]
        likeness = cv2.matchTemplate(around, pattern, cv2.TM_CCORR_NORMED)
        _, best, _, (x, y) = cv2.minMaxLoc(likeness)
        elsewhere = likeness.copy()
        elsewhere[max(0, y - 9) : y + 10, max(0, x - 9) : x + 10] = -1
        found = best >= ALIKE and elsewhere.max() <= SECOND_BEST * best
        here = np.array([(u + 0.5) / scale - 0.5, (v + 0.5) / scale - 0.5])
        there = here + np.array([x - reach, y - reach]) / scale if found else np.full(2, np.nan)
        rows.append((names[owner[v, u]], places[v, u], here, there, best))
    if not rows:
        return Corners(*(np.empty((0, *shape)) for shape in ((), (3,), (2,), (2,), ())))
    return Corners(*(np.array(column) for column in zip(*rows)))
