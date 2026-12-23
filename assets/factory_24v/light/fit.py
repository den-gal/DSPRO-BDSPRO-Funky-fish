"""From light at points of the triangles (bake.py) to light at their corners, which is what a browser draws.

The corners get the values whose straight blend over each triangle comes closest to all points on it. Taking the light at
the corner itself would be wrong where it matters most: a corner of a plate often lies under the brick that stands on it.
"""

import charts
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import cg

# A point that sees less than this share of the half space lies in a joint between two bricks. Nobody sees its darkness,
# but it would pull down the corners of the part of the triangle that is seen.
HIDDEN = 0.004
# How much the light changes on a smooth surface, as a share of itself per metre: a quarter over a centimetre.
SLOPE = 25.0
# The least that two neighbours are drawn to each other: it decides where no point is seen.
LOOSE = 0.02


def corners_from_points(points: np.ndarray, faces: np.ndarray, owner: np.ndarray, weights: np.ndarray, open_share: np.ndarray, values: np.ndarray, noise: float) -> np.ndarray:
    """values: one row per point, noise: how much of itself such a value may be off. Returns one row per vertex."""
    count = len(points)
    corners = points[faces]
    area = np.linalg.norm(np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1) / 2
    per_point = area / np.maximum(np.bincount(owner, minlength=len(faces)), 1)
    trust = per_point[owner] * np.where(open_share > HIDDEN, 1.0, 1e-4)
    rows = np.repeat(np.arange(len(owner)), 3)
    blend = sparse.csr_matrix((weights.ravel(), (rows, faces[owner].ravel())), (len(owner), count))
    pull = blend.multiply(trust[:, None]).T.tocsr()
    system = pull @ blend
    ends = faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    # A step between two corners costs as much as noise that makes it would: over 2 mm any step is more likely noise, over
    # 2 cm it is more likely a shadow.
    length = np.linalg.norm(points[ends[:, 0]] - points[ends[:, 1]], axis=1)
    spring = np.repeat(per_point, 3) * np.clip((noise / (SLOPE * length)) ** 2, LOOSE, 25.0)
    bonds = sparse.csr_matrix((spring, (ends[:, 0], ends[:, 1])), (count, count))
    bonds = bonds + bonds.T
    size = np.asarray(bonds.sum(1)).ravel()
    system = system + sparse.diags(size + 1e-15) - bonds
    scale = sparse.diags(1.0 / system.diagonal())
    # The sums over the points around a vertex are a good first guess.
    around = np.asarray(pull.sum(1)).ravel() + 1e-30
    found = np.empty((count, values.shape[1]))
    for column in range(values.shape[1]):
        wanted = pull @ values[:, column]
        found[:, column], _ = cg(system, wanted, x0=wanted / around, rtol=1e-4, maxiter=60, M=scale)
    return found


def bend(size: np.ndarray, values: np.ndarray, weights: np.ndarray, seen: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """For each edge (0-1, 1-2, 2-0) of a triangle: how far its middle is from the straight blend of its ends, and how
    much of that may be noise. Needs four rows of points; triangles with fewer get 0."""
    off, noise = np.zeros((len(size), 3)), np.zeros((len(size), 3))
    start = 0
    for n in charts.sizes(size):
        of = np.flatnonzero(size == n)
        per = n * (n + 1) // 2
        run = slice(start, start + per * len(of))
        start += per * len(of)
        if n < 4:
            continue
        w = weights[run][:per]
        terms = np.concatenate([w * w, w * np.roll(w, -1, 1)], 1)  # b0^2 b1^2 b2^2 b0b1 b1b2 b2b0
        solve = np.linalg.pinv(terms)
        y, ok = values[run].reshape(len(of), per), seen[run].reshape(len(of), per)
        # Where a part of the triangle is covered, the covered points take the mean of the others.
        mean = (y * ok).sum(1, keepdims=True) / np.maximum(ok.sum(1, keepdims=True), 1)
        y = np.where(ok, y, mean)
        c = y @ solve.T
        rest = y - c @ terms.T
        sigma = np.sqrt((rest**2).sum(1) / max(1, per - 6))
        for edge, (i, j) in enumerate(((0, 1), (1, 2), (2, 0))):
            row = (solve[3 + edge] - solve[i] - solve[j]) / 4
            off[of, edge] = np.abs(c[:, 3 + edge] - c[:, i] - c[:, j]) / 4
            noise[of, edge] = sigma * np.linalg.norm(row)
    return off, noise
