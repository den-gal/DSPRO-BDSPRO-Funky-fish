"""The middle line of a flat cable, in rows across it.

A flat cable bends easily up and down, a little when twisted, and not at all sideways: it turns by a fold. So its course is
a list of legs, and two legs meet in a fold. A row is the pair of points at the two edges of the cable, conductor 1 first;
between two rows the cable is a ruled strip. A row is square to the cable, but for the rows of a fold, which lie along the
crease. All lengths are millimetres.
"""

import math
import random
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise

import curves
from mathutils import Vector

UP = Vector((0.0, 0.0, 1.0))
# Distance of the points on a curve before those that a straight run does not need are dropped, and what is dropped.
STEP = 2.5
STRAIGHT_WITHIN, STRAIGHT_TURN, STRAIGHT_TWIST = 0.15, math.radians(10.0), math.radians(3.5)


@dataclass(frozen=True)
class Via:
    """A point of the middle line; across points from the middle to conductor 1 where the cable lies on a slant."""

    at: Sequence[float]
    across: Sequence[float] | None = None


@dataclass(frozen=True)
class Fold:
    """The cable turns over at the last point of a leg, which is where the middle lines of both legs cross. Both legs lie in
    one plane there, that of the first leg. The crease of a cable that is not pressed flat is a half round; spacing is the
    distance between the middles of its two layers."""

    spacing: float = 1.0
    # The next leg lies on this one, or below it.
    over: bool = True


@dataclass(frozen=True)
class Row:
    first: Vector  # edge of conductor 1
    last: Vector
    facing: Vector  # square to the cable; stays on the same side of the material
    bow: float = 0.0  # how far the middle stands out towards facing: a loose cable is not flat across

    def at(self, share: float, above: float = 0.0) -> Vector:
        return self.first.lerp(self.last, share) + (above + 4.0 * share * (1.0 - share) * self.bow) * self.facing


Course = Sequence[Sequence[Sequence[float] | Via] | Fold]


@dataclass
class _Sample:
    middle: Vector
    across: Vector  # to conductor 1, length 1
    along: Vector
    bow: float = 0.0


def _plan(vector: Vector) -> Vector:
    return Vector((vector.x, vector.y, 0.0)).normalized()


def _sampled(points: list[Vector], hints: list[Vector]) -> list[_Sample]:
    across = []
    for index, (before, after) in enumerate(pairwise(points)):
        # As many pieces as the curve makes of this span.
        pieces = max(1, math.ceil((after - before).length / STEP))
        across += [hints[index].lerp(hints[index + 1], piece / pieces) for piece in range(pieces)]
    across.append(hints[-1])
    middles = curves.centripetal_spline(points, STEP)
    found = []
    for index, (middle, along) in enumerate(zip(middles, curves.tangents(middles))):
        square = across[index] - across[index].dot(along) * along
        found.append(_Sample(middle, square.normalized(), along))
    return found


def _needed(samples: list[_Sample], turn: float = STRAIGHT_TURN, twist: float = STRAIGHT_TWIST) -> list[_Sample]:
    if len(samples) < 3:
        return samples
    keep, anchor = [samples[0]], 0
    for index in range(2, len(samples)):
        run = samples[index].middle - samples[anchor].middle
        straight = all(
            (offset := between.middle - samples[anchor].middle).length < 1e-6
            or (offset - run * (offset.dot(run) / run.length_squared)).length < STRAIGHT_WITHIN
            for between in samples[anchor + 1 : index]
        )
        bent = samples[index].along.angle(samples[anchor].along) > turn
        twisted = samples[index].across.angle(samples[anchor].across) > twist
        if not straight or bent or twisted:
            anchor = index - 1
            keep.append(samples[anchor])
    keep.append(samples[-1])
    return keep


class _Crease:
    """The half round of a fold. Its axis is the crease; the cable runs round it on a slant, so each line of it lies a little
    further along the crease than the one before."""

    def __init__(self, corner: Vector, into: Vector, up: Vector, towards: Vector, half: float, fold: Fold) -> None:
        self.up = up
        self.out = (towards - towards.dot(up) * up).normalized()
        self.axis = (into + self.out).normalized()
        slanted = into.dot(self.axis)
        self.outward = into - slanted * self.axis
        sine = self.outward.length
        self.outward.normalize()
        self.slant = slanted / sine
        self.radius, self.lift = fold.spacing / 2, 1.0 if fold.over else -1.0
        # In the plan of the fold the two middle lines cross at the corner; the half round begins short of it.
        self.begins = corner - math.pi * self.radius / 2 * (self.outward + self.slant * self.axis)
        self.leaves = corner + self.lift * fold.spacing * up
        self.half_line = half / self.axis.dot(up.cross(into)) * self.axis
        # How far before its corner a leg must run straight and square.
        self.reach = half * abs(self.slant) + math.pi * self.radius / 2 / sine + 1.0

    def rows(self, side: float, faces: float) -> list[Row]:
        # A pressed crease shows no round.
        turns = 2 if self.radius < 1.0 else 6
        found = []
        for turn in range(turns + 1):
            angle = math.pi * turn / turns
            round_ = self.radius * (math.sin(angle) * self.outward + self.lift * (1.0 - math.cos(angle)) * self.up)
            middle = self.begins + self.slant * self.radius * angle * self.axis + round_
            facing = faces * (math.cos(angle) * self.up - self.lift * math.sin(angle) * self.outward)
            found.append(Row(middle + side * self.half_line, middle - side * self.half_line, facing))
        return found


def rows(course: Course, width: float, conductor_1: str, uneven: float = 0.0, seed: int = 0, twist: float = STRAIGHT_TWIST, bow: float = 0.0) -> list[Row]:
    """The rows of a cable. conductor_1: "left" or "right" of the way of the first leg; every fold swaps it.

    uneven: a real cable is nowhere quite flat; the middle of each leg lies up to this much higher or lower, and tilts by
    as much, while its ends stay where they are. bow: the same for its middle against its edges. twist: how far it may
    turn about itself from one row to the next.
    """
    legs = [[point if isinstance(point, Via) else Via(point) for point in item] for item in course if not isinstance(item, Fold)]
    folds = [item for item in course if isinstance(item, Fold)]
    chance = random.Random(seed)
    side = 1.0 if conductor_1 == "left" else -1.0
    # The rows keep to one side of the material, so that they face down after a fold.
    faces = 1.0
    found: list[Row] = []
    crease: _Crease | None = None
    for number, leg in enumerate(legs):
        path = [Vector(via.at) for via in leg]
        if crease:
            path.insert(0, crease.leaves)
        default = side * UP.cross(_plan(path[-1] - path[0]))
        hints = [Vector(via.across).normalized() if via.across else default for via in leg]
        starts = ends = 0.0
        if crease:
            hints.insert(0, side * crease.up.cross(crease.out))
            starts, crease = crease.reach, None
        if number < len(folds):
            into = (path[-1] - path[-2]).normalized()
            left = side * (hints[-1] - hints[-1].dot(into) * into).normalized()
            crease = _Crease(path[-1], into, into.cross(left), Vector(legs[number + 1][0].at) - path[-1], width / 2, folds[number])
            ends = crease.reach
        path, hints = _straight_ends(path, hints, starts, ends)
        samples = [
            sample
            for sample in _sampled(path, hints)
            if (sample.middle - path[0]).length >= starts - 0.01 and (sample.middle - path[-1]).length >= ends - 0.01
        ]
        for sample in _needed(_waved(samples, uneven, bow, chance), twist=twist):
            edge = width / 2 * sample.across
            found.append(Row(sample.middle + edge, sample.middle - edge, side * faces * sample.along.cross(sample.across), faces * sample.bow))
        if crease:
            found += crease.rows(side, faces)
            side, faces = -side, -faces
    return found


def _straight_ends(points: list[Vector], hints: list[Vector], starts: float, ends: float) -> tuple[list[Vector], list[Vector]]:
    """The points with one more where a straight end begins, so that the curve through them does not bow there."""
    points, hints = list(points), list(hints)
    if starts and (points[1] - points[0]).length > starts + 1.0:
        points.insert(1, points[0] + (points[1] - points[0]).normalized() * starts)
        hints.insert(1, hints[0])
    if ends and (points[-1] - points[-2]).length > ends + 1.0:
        points.insert(-1, points[-1] + (points[-2] - points[-1]).normalized() * ends)
        hints.insert(-1, hints[-1])
    return points, hints


def _waved(samples: list[_Sample], uneven: float, bow: float, chance: random.Random) -> list[_Sample]:
    phases = [chance.uniform(0.0, 2.0 * math.pi) for _ in range(5)]
    if uneven == bow == 0.0 or len(samples) < 3:
        return samples
    length = sum((b.middle - a.middle).length for a, b in pairwise(samples))
    done, found = 0.0, []
    for index, sample in enumerate(samples):
        if index:
            done += (sample.middle - samples[index - 1].middle).length
        # Nothing at the ends, all of it from 30 mm on; a short leg has its wave in the middle.
        ramp = min(30.0, length / 2.5)
        hold = min(1.0, done / ramp, (length - done) / ramp)
        lift = uneven * hold * (0.6 * math.sin(done / 23.0 + phases[0]) + 0.4 * math.sin(done / 9.5 + phases[1]))
        tilt = uneven * hold * (0.6 * math.sin(done / 31.0 + phases[2]) + 0.4 * math.sin(done / 12.0 + phases[3])) / 20.0
        normal = sample.along.cross(sample.across)
        found.append(_Sample(sample.middle + lift * normal, (sample.across + tilt * normal).normalized(), sample.along, bow * hold * math.sin(done / 17.0 + phases[4])))
    return found


def layer(points: Sequence[Sequence[float]], down: float) -> list[Sequence[float]]:
    """The same course, seen from the side (level across), for a cable that lies this much lower in a stack."""
    given = [Vector(point) for point in points]
    found = []
    for point, along in zip(given, curves.tangents(given)):
        level = UP.cross(along).normalized()
        found.append(tuple(point - down * along.cross(level)))
    return found


def thinned(line: list[Vector], every: int | None = None) -> list[Vector]:
    """A round cable needs no points where it runs straight. every: keep each so many-th point even so."""
    level = Vector((0.0, 0.0, 1.0))
    samples = [_Sample(point, level, along) for point, along in zip(line, curves.tangents(line))]
    size = every or len(samples)
    kept = [samples[0].middle]
    for start in range(0, len(samples) - 1, size):
        kept += [sample.middle for sample in _needed(samples[start : start + size + 1], math.radians(14.0))][1:]
    return kept
