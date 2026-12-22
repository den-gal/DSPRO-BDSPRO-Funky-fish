"""Single wires: alone, in bundles, hanging between a fixed and a moving point; their plugs, clips, straps and clamps."""

import math
import random
from collections.abc import Sequence
from itertools import pairwise

import bpy
import curves
import kit
from kit import MM, Point
from mathutils import Matrix, Vector

from cabling.route import UP, thinned

# Stranded wire of 0.14 mm2, 1.1 to 1.3 mm over the insulation.
RADIUS = 0.6
SIDES = 6
STEP = 2.5
# Single wires that run together part and meet again (photos 1 to 3): how far each strays from the pack, and over what length.
STRAY, STRAY_LENGTH = 1.1, 26.0
# Plug of fischertechnik: measured on photo 3 (parts/detail_vgr.py); the wire leaves at the far end.
PLUG_LENGTH, PLUG_WIDTH, PLUG_HEIGHT = 12.0, 4.4, 5.6
# Clip 35969: outline as in the CAD (parts/pneumatics.py), with the ring round the wires.
CLIP_FOOT, CLIP_ALONG, CLIP_HEIGHT = 14.4, 7.5, 9.0


def wire(name: str, parent: bpy.types.Object, points: Sequence[Point], colour: str, radius: float = RADIUS) -> bpy.types.Object:
    line = thinned(curves.centripetal_spline([Vector(point) for point in points], STEP))
    # The points are on the curve already; a step this long keeps kit.tube from adding more.
    return kit.tube(name, parent, line, radius, colour, sides=SIDES, step=1000.0)


def _places(count: int, radius: float) -> list[tuple[float, float]]:
    """Where the wires of a round bundle lie across it: one in the middle, six round it, then twelve."""
    found = [(0.0, 0.0)] if count > 3 else []
    ring = 1 if found else 0
    while len(found) < count:
        room = 6 * ring if ring else count
        out = 2.05 * radius * ring if ring else radius * (1.05 if count == 2 else 1.2)
        found += [(out * math.cos(2 * math.pi * k / room), out * math.sin(2 * math.pi * k / room)) for k in range(min(room, count - len(found)))]
        ring += 1
    return found


def bundle(name: str, parent: bpy.types.Object, points: Sequence[Point], colours: Sequence[str], turns: float = 0.5, radius: float = RADIUS, stray: float = STRAY) -> None:
    """Wires that lie together on one course and wind round each other this many times from end to end. stray: how far each
    leaves the others on the way; at the ends all are together."""
    line = thinned(curves.centripetal_spline([Vector(point) for point in points], STEP), every=6)
    lengths = [0.0]
    for before, after in pairwise(line):
        lengths.append(lengths[-1] + (after - before).length)
    along = curves.tangents(line)
    across = along[0].orthogonal().normalized()
    frames = []
    for way in along:
        across = (across - across.dot(way) * way).normalized()
        frames.append((across.copy(), way.cross(across)))
    for index, (colour, (a, b)) in enumerate(zip(colours, _places(len(colours), radius))):
        chance = random.Random(f"{name}{index}")
        waves = [(chance.uniform(0.0, 2 * math.pi), chance.uniform(0.8, 1.5) * STRAY_LENGTH) for _ in range(2)]
        course = []
        for middle, (right, up), length in zip(line, frames, lengths):
            angle = 2 * math.pi * turns * length / lengths[-1]
            free = stray * min(1.0, length / 15.0, (lengths[-1] - length) / 15.0)
            aside, above = (free * math.sin(length / reach + phase) for phase, reach in waves)
            course.append(middle + (a * math.cos(angle) - b * math.sin(angle) + aside) * right + (a * math.sin(angle) + b * math.cos(angle) + above) * up)
        kit.tube(f"{name}_{index + 1}", parent, course, radius, f"coded_{colour}", sides=SIDES, step=1000.0)


def hanging(name: str, factory: bpy.types.Object, parent: bpy.types.Object, points: Sequence[tuple[str, Point, Point]], colours: Sequence[str]) -> None:
    """A flat cable between a fixed and a moving point, wire by wire: a viewer draws each one again as the axes move (extras
    flex_points and flex_radius_mm, docs/factory_model/parts/pneumatics.md). A point is (node it rides with, place in the
    exported pose, step from each wire to the next)."""
    nodes = [bpy.data.objects.get(node) for node, _, _ in points]
    for index, colour in enumerate(colours):
        course = [Vector(at) + (index - (len(colours) - 1) / 2) * Vector(across) for _, at, across in points]
        # A build without the stations has no joints; the cable then hangs as in the exported pose.
        riding = [] if None in nodes else [(node.name, node.matrix_world.inverted() @ factory.matrix_world @ (at * MM) / MM) for node, at in zip(nodes, course)]
        line = thinned(curves.centripetal_spline(course, STEP))
        kit.flex_tube(f"{name}_{index + 1}", parent, line, riding, RADIUS, f"strand_{colour}", sides=SIDES, step=1000.0)


def _turned(name: str, parent: bpy.types.Object, at: Point, along: Point, up: Point) -> bpy.types.Object:
    """An empty whose X points along and whose Z points up as far as X lets it."""
    x = Vector(along).normalized()
    z = Vector(up) - Vector(up).dot(x) * x
    if z.length < 1e-3:
        z = x.orthogonal()
    z.normalize()
    node = kit.group(name, parent, kit.FROM_PHOTOS)
    node.matrix_basis = Matrix.Translation(Vector(at) * MM) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()
    bpy.context.view_layer.update()
    return node


def plug(name: str, parent: bpy.types.Object, at: Point, out: Point, colour: str, up: Point = UP) -> Point:
    """A plug with its middle at a point; out is the way its wire leaves. Returns where the wire starts."""
    node = _turned(name, parent, at, out, up)
    half = PLUG_LENGTH / 2
    kit.box("body", node, (-half, -PLUG_WIDTH / 2, -PLUG_HEIGHT / 2), (half, PLUG_WIDTH / 2, PLUG_HEIGHT / 2), colour, bevel=0.4)
    return tuple(Vector(at) + (half - 1.0) * Vector(out).normalized())


def clip(name: str, parent: bpy.types.Object, at: Point, along: Point, up: Point = UP) -> None:
    """A red clip round a bundle that passes through a point; its foot stands below."""
    node = _turned(name, parent, at, along, up)
    half = CLIP_ALONG / 2
    kit.box("foot", node, (-half, -CLIP_FOOT / 2, -CLIP_HEIGHT / 2 - 1.0), (half, CLIP_FOOT / 2, -CLIP_HEIGHT / 2 + 2.4), "ft_red", bevel=0.5)
    kit.box("ring", node, (-half, -4.6, -CLIP_HEIGHT / 2 + 2.0), (half, 4.6, CLIP_HEIGHT / 2), "ft_red", bevel=1.6)


def strap(name: str, parent: bpy.types.Object, low: Point, high: Point, along: float) -> None:
    """A black rubber strap over flat cables, held by a red block at each end. low, high: its ends; along: its width."""
    a, b = Vector(low), Vector(high)
    middle, half = (a + b) / 2, along / 2
    way = (b - a).normalized()
    points = [a, a.lerp(b, 0.12) + 1.4 * UP, middle + 2.0 * UP, a.lerp(b, 0.88) + 1.4 * UP, b]
    kit.ribbon(name, parent, points, along, "rubber", thickness=1.6, step=6.0)
    for end, side in ((a, -1.0), (b, 1.0)):
        spot = end + side * 3.0 * way
        kit.box(f"{name}_block", parent, (spot.x - 3.8, spot.y - half - 1.0, spot.z - 5.5), (spot.x + 3.8, spot.y + half + 1.0, spot.z + 2.6), "ft_red", bevel=0.6)


def blocks(name: str, parent: bpy.types.Object, corners: Sequence[tuple[Point, Point, str]]) -> None:
    for index, (low, high, colour) in enumerate(corners):
        kit.box(f"{name}_{index + 1}", parent, low, high, colour, bevel=0.6)
