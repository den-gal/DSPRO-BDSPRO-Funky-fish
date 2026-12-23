"""Where the points of a triangle are, and the pixels that Cycles takes for them (bake.py).

A triangle of size n has n (n + 1) / 2 points in rows, one row more on each side than the row before:

    n = 3:  .          Each is the middle of a pixel in a square of n x n pixels. Cycles moves its rays about inside
            . .        the pixel and folds back what leaves the triangle, so together the points cover all of it.
            . . .

A triangle of size 0 throws shadows and has no points.
"""

import math

import numpy as np

# How far the triangle reaches past its outermost points, in pixels: less than the next row of points would need.
REACH = 0.5


def sizes(size: np.ndarray) -> np.ndarray:
    """The sizes that have points, large ones first: that is the order of the points."""
    found = np.unique(size)[::-1]
    return found[found > 0]


def side(size: np.ndarray) -> int:
    """Width of the square picture that has room for all triangles."""
    guess = math.ceil(math.sqrt(float((size.astype(np.int64) ** 2).sum())))
    while _origins(size, guess) is None:
        guess += 16
    return guess


def _origins(size: np.ndarray, width: int) -> np.ndarray | None:
    """Lower left pixel of each triangle: equal sizes stand in rows. None if the picture is too small."""
    found, row = np.zeros((len(size), 2), np.int64), 0
    for n in sizes(size):
        of = np.flatnonzero(size == n)
        across = width // int(n)
        found[of, 0], found[of, 1] = np.arange(len(of)) % across * n, row + np.arange(len(of)) // across * n
        row += math.ceil(len(of) / across) * int(n)
    return found if row <= width else None


def corners(size: np.ndarray) -> np.ndarray:
    """The corners of each triangle in the picture, as shares of its width."""
    width = side(size)
    origin = _origins(size, width)
    leg = np.where(size > 0, size + REACH, 0.0)[:, None] * np.array([[0, 0, 1, 0, 0, 1]])
    return (np.repeat(origin[:, None], 3, 1) + leg.reshape(-1, 3, 2)) / width


def points(size: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The triangle of each point and its three weights, in the order of values()."""
    owner, weights = [], []
    for n in sizes(size):
        of = np.flatnonzero(size == n)
        down, across = np.nonzero(np.add.outer(np.arange(n), np.arange(n)) < n)
        b, c = (across + 0.5) / (n + REACH), (down + 0.5) / (n + REACH)
        owner.append(np.repeat(of, len(b)))
        weights.append(np.tile(np.stack([1 - b - c, b, c], 1), (len(of), 1)))
    return np.concatenate(owner), np.concatenate(weights)


def values(size: np.ndarray, picture: np.ndarray) -> np.ndarray:
    """What the picture says at each point."""
    origin = _origins(size, picture.shape[0])
    found = []
    for n in sizes(size):
        of = np.flatnonzero(size == n)
        down, across = np.nonzero(np.add.outer(np.arange(n), np.arange(n)) < n)
        found.append(picture[(origin[of, 1][:, None] + down).ravel(), (origin[of, 0][:, None] + across).ravel()])
    return np.concatenate(found)
