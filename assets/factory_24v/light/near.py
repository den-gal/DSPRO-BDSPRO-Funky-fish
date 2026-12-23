"""What is near each place in the factory, for the mirror pictures of the page.

Glossy bricks and rails show their neighbours, and where a neighbour stands in the way they do not show the lamps. The page
cannot follow a mirror ray through a million triangles, but it can walk along it through a coarse grid that knows at each
place how far the next surface is and how bright that is. This makes the grid.
"""

import numpy as np
from scipy.spatial import cKDTree

# Edge of a cell and the room around the model, in metres.
CELL, MARGIN = 0.005, 0.03
# Distances are kept up to here; a ray may then take a step of this length at once.
FARTHEST = 0.064


def spread(points: np.ndarray, faces: np.ndarray, spacing: float) -> tuple[np.ndarray, np.ndarray]:
    """Places all over the triangles, as many as fit the area at this spacing: the triangle and the weights of its corners for each."""
    a, b, c = (points[faces[:, i]] for i in range(3))
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    owner = np.repeat(np.arange(len(faces), dtype=np.int32), 1 + (2 * area / spacing**2).astype(int))
    u, v = np.random.default_rng(11).random((2, len(owner)), np.float32)
    over = u + v > 1
    u[over], v[over] = 1 - u[over], 1 - v[over]
    return owner, np.stack([1 - u - v, u, v], 1)


def distance(at: np.ndarray, corners: np.ndarray) -> np.ndarray:
    """From places to triangles, one row each. corners: (rows, 3 corners, x y z)."""
    sides = np.roll(corners, -1, axis=1) - corners
    from_corner = at[:, None] - corners
    along = np.clip((from_corner * sides).sum(2) / np.maximum((sides**2).sum(2), 1e-18), 0, 1)
    to_side = np.linalg.norm(from_corner - along[..., None] * sides, axis=2).min(1)
    normal = np.cross(sides[:, 0], sides[:, 1])
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-18)
    over = (np.einsum("nkd,nd->nk", np.cross(sides, from_corner), normal) >= 0).all(1)
    return np.where(over, np.abs((from_corner[:, 0] * normal).sum(1)), to_side)


def grid(points: np.ndarray, faces: np.ndarray, glow: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """glow: light that each vertex sends out, RGB. Returns the corner of the grid (m), its size in cells (x, y, z) and one
    row per cell, x fastest: the light of the nearest surface and the distance to it in metres."""
    owner, weights = spread(points, faces, CELL / 2)
    places, light = (sum(weights[:, k, None] * values.astype(np.float32)[faces[owner, k]] for k in range(3)) for values in (points, glow))
    # Around the triangles, not the points: some of these belong to the floor, which goes on for metres.
    low = places.min(0) - MARGIN
    low[1] = -CELL / 2  # Under the case there is nothing to see.
    size = np.ceil((places.max(0) + MARGIN - low) / CELL).astype(int)
    tree = cKDTree(places)
    rows = []
    # Slice by slice: all cells at once would take gigabytes.
    for z in range(size[2]):
        y, x = np.meshgrid(np.arange(size[1]), np.arange(size[0]), indexing="ij")
        cells = low + (np.stack([x.ravel(), y.ravel(), np.full(x.size, z)], 1) + 0.5) * CELL
        # The mean of a few neighbours, so that the colour of a cell does not hang on one place.
        far, which = tree.query(cells, k=4, distance_upper_bound=FARTHEST, workers=4)
        hit = np.isfinite(far)
        pull = np.where(hit, 1 / (far + CELL / 4) ** 2, 0)
        mean = np.einsum("nk,nkd->nd", pull, light[np.where(hit, which, 0)]) / np.maximum(pull.sum(1), 1e-12)[:, None]
        # To the triangles, not to the places on them: these lie anywhere, and a glossy plate would show how uneven that is.
        # From afar it makes no difference.
        far = np.minimum(far, FARTHEST)
        cell, k = np.nonzero(far < 4 * CELL)
        far[cell, k] = distance(cells[cell], points[faces[owner[which[cell, k]]]])
        rows.append(np.column_stack([mean, far.min(1)]).astype(np.float32))
    return low, size, np.concatenate(rows)
