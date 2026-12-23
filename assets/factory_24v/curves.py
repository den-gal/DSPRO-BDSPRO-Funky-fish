"""Smooth curves through given points, for cables and hoses.

Two kinds. uniform() is the plain one behind kit.tube and kit.ribbon. centripetal_spline() is the curve of three.js,
CatmullRomCurve3(points, false, "centripetal"): a hose that moves is drawn with it here, in the renderers (posing.py)
and in the page (factory_io/camera/joint_player.js), so all three must agree. Unlike the plain curve it does not
overshoot or loop where one span is much longer than the next, which happens when a joint pulls two points apart.

Needs mathutils and nothing else of Blender. Lengths are in the unit of the points.
"""

import itertools
import math
from collections.abc import Callable, Sequence

from mathutils import Vector


def uniform(points: Sequence[Sequence[float]], step: float) -> tuple[list[Vector], list[float]]:
    """Points on a smooth curve through the given points, about step apart, and where each lies (0 at the first given point, 1 at the second, ...)."""
    given = [Vector(point) for point in points]
    if len(given) < 2:
        raise ValueError("a path needs two points or more")
    # A Catmull-Rom curve needs a neighbour on both sides of every span; the ends mirror theirs.
    padded = [2 * given[0] - given[1], *given, 2 * given[-1] - given[-2]]
    path, where = [], []
    for span in range(len(given) - 1):
        p0, p1, p2, p3 = padded[span : span + 4]
        pieces = max(1, math.ceil((p2 - p1).length / step))
        for piece in range(pieces):
            t = piece / pieces
            path.append(
                0.5
                * (
                    2 * p1
                    + (p2 - p0) * t
                    + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                    + (3 * p1 - p0 - 3 * p2 + p3) * t * t * t
                )
            )
            where.append(span + t)
    path.append(given[-1])
    where.append(float(len(given) - 1))
    return path, where


def _centripetal_span(x0: Vector, x1: Vector, x2: Vector, x3: Vector) -> Callable[[float], Vector]:
    """The curve from x1 (at 0) to x2 (at 1); its knots are spaced by the square root of the chord."""
    dt0, dt1, dt2 = ((b - a).length ** 0.5 for a, b in ((x0, x1), (x1, x2), (x2, x3)))
    # three.js guards the knots the same way when two points coincide.
    dt1 = 1.0 if dt1 < 1e-4 else dt1
    dt0 = dt1 if dt0 < 1e-4 else dt0
    dt2 = dt1 if dt2 < 1e-4 else dt2
    t1 = ((x1 - x0) / dt0 - (x2 - x0) / (dt0 + dt1) + (x2 - x1) / dt1) * dt1
    t2 = ((x2 - x1) / dt1 - (x3 - x1) / (dt1 + dt2) + (x3 - x2) / dt2) * dt1
    c2 = -3 * x1 + 3 * x2 - 2 * t1 - t2
    c3 = 2 * x1 - 2 * x2 + t1 + t2
    return lambda u: x1 + t1 * u + c2 * u * u + c3 * u * u * u


def _centripetal(points: list[Vector], pieces_of: Callable[[Vector, Vector], int]) -> list[Vector]:
    padded = [2 * points[0] - points[1], *points, 2 * points[-1] - points[-2]]
    out = []
    for x0, x1, x2, x3 in zip(padded, padded[1:], padded[2:], padded[3:]):
        at, pieces = _centripetal_span(x0, x1, x2, x3), pieces_of(x1, x2)
        out += [at(piece / pieces) for piece in range(pieces)]
    out.append(points[-1])
    return out


def centripetal_spline(points: list[Vector], step: float) -> list[Vector]:
    """Points about step apart on the centripetal curve through points."""
    return _centripetal(points, lambda a, b: max(1, math.ceil((b - a).length / step)))


def centripetal_evenly(points: list[Vector], count: int) -> list[Vector]:
    """count points at equal distances on the centripetal curve through points, as three.js getSpacedPoints gives them."""
    return along(_centripetal(points, lambda a, b: 40), count)


def along(line: list[Vector], count: int) -> list[Vector]:
    """count points at equal distances along a polyline."""
    lengths = [0.0]
    for before, after in itertools.pairwise(line):
        lengths.append(lengths[-1] + (after - before).length)
    out, span = [], 0
    for index in range(count):
        at = lengths[-1] * index / (count - 1)
        while span < len(line) - 2 and lengths[span + 1] < at:
            span += 1
        piece = lengths[span + 1] - lengths[span]
        out.append(line[span].lerp(line[span + 1], 0.0 if piece == 0.0 else (at - lengths[span]) / piece))
    return out


def length(line: list[Vector]) -> float:
    return sum((after - before).length for before, after in itertools.pairwise(line))


def tangents(path: list[Vector]) -> list[Vector]:
    last = len(path) - 1
    return [(path[min(index + 1, last)] - path[max(index - 1, 0)]).normalized() for index in range(len(path))]
