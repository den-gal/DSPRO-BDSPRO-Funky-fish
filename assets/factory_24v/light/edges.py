"""The edges of the bricks, which the page draws as lines a hair wide.

A moulded edge is round by a few tenths of a millimetre, so from nearly everywhere some part of it mirrors a lamp: in the
photos a thin bright line runs along every brick. Where two bricks meet, the two round edges leave a dark groove. The CAD
has sharp edges and no gaps. Rounding them would make ten times the triangles; a line for each edge does as well, because
the rounding is hardly wider than a pixel.
"""

from dataclasses import dataclass

import bricks
import numpy as np
import soup as soups

# Edges between faces that differ less than this are the facets of something round.
SHARP = np.cos(np.radians(30))
# Shorter ones belong to screws and pins, where a line would be as large as the thing.
SHORTEST = 0.0011
# Prints, films and sheets are thinner than this (m): they have no rounded edges.
THIN = 0.0007
# A triangle smaller than this (m2) may count as hidden only because no ray happened to find it.
SMALL = 3e-7


@dataclass
class Edges:
    """One row per line, its two ends as vertices of the soup: as corners of the one face and of the other. In a groove the
    other face is hidden, and both are the same."""

    one: np.ndarray
    other: np.ndarray
    groove: np.ndarray

    def moved(self, where: np.ndarray) -> Edges:
        """The same lines in another soup. where: the new vertex for each old one, or -1."""
        one, other = where[self.one], where[self.other]
        there = (one >= 0).all(1) & (other >= 0).all(1)
        return Edges(one[there], other[there], self.groove[there])


def find(soup: soups.Soup, front: np.ndarray, back: np.ndarray, skip: np.ndarray) -> Edges:
    """front, back: per triangle, whether anybody can see that side. skip: per vertex, true for glass, lamps and other things
    whose edges are not of interest."""
    at, faces, seen = soup.points, soup.faces, front | back
    number = bricks.bricks(soup)
    low, high = bricks.extent(at[faces], number)
    thick = (high - low).min(1) > THIN
    normal = np.cross(at[faces[:, 1]] - at[faces[:, 0]], at[faces[:, 2]] - at[faces[:, 0]])
    double = np.linalg.norm(normal, axis=1)
    # Outwards also for the bricks that the CAD has inside out.
    normal *= (np.where(front, 1, -1) / np.maximum(double, 1e-30))[:, None]

    # All triangles at an edge, those that are seen first. Of one brick there are two; where bricks touch there are more.
    place = soups.rows(np.round(at / soups.SAME_PLACE_M))
    ends = faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    key = soups.rows(np.sort(place[ends], axis=1).view(np.int64), np.repeat(soup.mesh[faces[:, 0]], 3))
    order = np.lexsort((~np.repeat(seen, 3), key))
    start = np.flatnonzero(np.append(True, key[order][1:] != key[order][:-1]))
    count = np.diff(np.append(start, len(order)))
    a, b = order[start], order[start + count - 1]
    groove = ~seen[b // 3]
    # One end of the edge beside the other: neighbours in a brick run along their edge in opposite ways.
    one, other = ends[a], ends[b]
    same_way = place[one[:, 0]] == place[other[:, 0]]
    other = np.where(same_way[:, None], other, other[:, ::-1])
    sharp = (np.abs((soup.normals[one] * soup.normals[other]).sum(2)) < SHARP).all(1)
    far = at[faces[b // 3, (b % 3 + 2) % 3]] - at[one[:, 0]]
    bulges = (far * normal[a // 3]).sum(1) < -1e-7
    long = np.linalg.norm(at[one[:, 0]] - at[one[:, 1]], axis=1) > SHORTEST
    fits = seen[a // 3] & sharp & long & thick[number[a // 3]] & ~skip[one[:, 0]]
    # Of two faces of one brick it matters whether they form a ridge or a corner; where bricks touch, one of them hides.
    fits &= np.where(count == 2, bulges, groove) & (~groove | (double[b // 3] / 2 > SMALL))
    one, other, groove = one[fits], other[fits], groove[fits]
    return Edges(one, np.where(groove[:, None], one, other), groove)
