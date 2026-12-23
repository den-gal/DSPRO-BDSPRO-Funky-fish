"""The strip lamp above the factory, from light.json, and the light it gives where nothing hides it.

It is cut into sections: each corner of the model remembers how much of each section it sees (light.py), and with that the
page knows where the lamp may shine in a mirror and what a moving crane hides of it (surface.js has the same formula)."""

import itertools
import json
from pathlib import Path

import numpy as np

FILE = Path(__file__).resolve().parents[1] / "light.json"


def read() -> dict:
    return json.loads(FILE.read_text())


def ends(room: dict) -> list[tuple[np.ndarray, np.ndarray]]:
    """Both ends of the middle line of each section; metres, Z up."""
    lamp = room["lamp"]
    first, last = (np.array([*end, room["high"]]) for end in lamp["ends"])
    places = [first + (last - first) * share for share in (0.0, *lamp["cuts"], 1.0)]
    return list(itertools.pairwise(places))


def corners(room: dict, section: int) -> np.ndarray:
    """The four corners of a section, a hair below the ceiling."""
    one, other = ends(room)[section]
    along = (other - one) / np.linalg.norm(other - one)
    side = np.array([-along[1], along[0], 0.0]) * room["lamp"]["wide"] / 2
    return np.array([one - side, one + side, other + side, other - side]) - [0.0, 0.0, 0.002]


def light(room: dict, section: int, points: np.ndarray, normals: np.ndarray) -> np.ndarray:
    """Light on places that see the whole section, in units of the radiance that a white matt surface then has.
    A thin lamp that shines down: the integral of cosine x cosine / (pi r2) over its length."""
    one, other = ends(room)[section]
    length = np.linalg.norm(other - one)
    along = (other - one) / length
    start = (one - points) @ along
    nearest = one - points - start[:, None] * along
    d2 = np.maximum((nearest**2).sum(1), 1e-9)
    # n.l = (a + s b) / r, for s along the lamp; only where that is above 0.
    a, b = (nearest * normals).sum(1), normals @ along
    turn = -a / np.where(np.abs(b) < 1e-9, 1e-9, b)
    low = np.where(b > 1e-9, np.maximum(start, turn), start)
    high = np.where(b < -1e-9, np.minimum(start + length, turn), start + length)
    high = np.maximum(high, low)

    def until(s: np.ndarray) -> np.ndarray:
        r2 = d2 + s * s
        return a * (s / (2 * d2 * r2) + np.arctan(s / np.sqrt(d2)) / (2 * d2**1.5)) - b / (2 * r2)

    lamp = room["lamp"]
    return np.maximum(lamp["radiance"] * lamp["wide"] / np.pi * nearest[:, 2] * (until(high) - until(low)), 0)
