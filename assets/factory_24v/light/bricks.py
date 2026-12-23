"""Which triangles are one brick. The page gives each brick a hair's breadth of tilt and gloss of its own, as real ones have
that were pushed together by hand; without it a wall of red bricks mirrors the lamps like one plate."""

import numpy as np
import soup as soups
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

# What is longer than this (metres) is no brick but a plate, the board or the frame. There is only one of each kind, and the look of each was
# compared with the photos: chance would change it from one bake to the next.
LONGEST = 0.12

def joined(soup: soups.Soup) -> np.ndarray:
    """Pairs of triangles of one closed surface that have an edge in common.

    Two bricks side by side share places and edges, so neither can tell them apart. But inside one brick an edge belongs to
    two triangles, and where two bricks touch to four."""
    place = soups.rows(np.round(soup.points / soups.SAME_PLACE_M))
    ends = np.sort(place[soup.faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)], axis=1)
    _, edge, count = np.unique(soups.rows(ends.view(np.int64), np.repeat(soup.mesh[soup.faces[:, 0]], 3)), return_inverse=True, return_counts=True)
    of = np.repeat(np.arange(len(soup.faces)), 3)
    two = np.flatnonzero(count[edge] == 2)
    return of[two[np.argsort(edge[two], kind="stable")]].reshape(-1, 2)


def connected(pairs: np.ndarray, count: int) -> np.ndarray:
    links = coo_matrix((np.ones(len(pairs), bool), (pairs[:, 0], pairs[:, 1])), (count, count))
    return connected_components(links, directed=False)[1]


def bricks(soup: soups.Soup) -> np.ndarray:
    """A number for each triangle, the same within one closed surface."""
    return connected(joined(soup), len(soup.faces))


def carried(soup: soups.Soup, places: dict[str, np.ndarray]) -> np.ndarray:
    """The points in the axes of the node that carries them (places), because it may rest turned and move on from there."""
    turns = np.stack([places.get(mesh["holder"], np.eye(4))[:3, :3] for mesh in soup.meshes])
    turns = turns / np.linalg.norm(turns, axis=1, keepdims=True)
    return np.einsum("nij,ni->nj", turns[soup.mesh], soup.points)


def grain(soup: soups.Soup, number: np.ndarray, places: dict[str, np.ndarray]) -> np.ndarray:
    """The longest side of each brick, 0 to 2 for X, Y, Z of what carries it, per triangle: a drawn or rolled bar has its scratches
    along it. number: of bricks()."""
    low, high = extent(carried(soup, places)[soup.faces], number)
    return (high - low).argmax(1)[number]


def extent(corners: np.ndarray, number: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The box around each brick. corners: of each triangle, x y z."""
    low, high = np.full((number.max() + 1, 3), np.inf), np.full((number.max() + 1, 3), -np.inf)
    np.minimum.at(low, number, corners.min(1))
    np.maximum.at(high, number, corners.max(1))
    return low, high


def chances(soup: soups.Soup, number: np.ndarray) -> np.ndarray:
    """For each triangle the number, 1 to 63, by which the page gives its brick a tilt and a gloss of its own; 0 for none. number: of bricks()."""
    low, high = extent(soup.points[soup.faces], number)
    drawn = np.random.default_rng(5).integers(1, 64, len(low))
    return np.where((high - low).max(1) > LONGEST, 0, drawn)[number]
