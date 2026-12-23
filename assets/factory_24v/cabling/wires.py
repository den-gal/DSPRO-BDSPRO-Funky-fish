"""Single wires: alone, in bundles, hanging between a fixed and a moving point; their plugs, terminal strips, clips and clamps."""

import math
import random
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise

import bmesh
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
STRAY, STRAY_LENGTH = 0.5, 26.0
# Plug of fischertechnik: size from photos 1 and 3; the marks from close views of the web (picture_research/web, umweltsensor_03
# and txt_mit_adapterplatine) and from photo 3. Nose at -X, wire at +X.
PLUG_LENGTH, PLUG_WIDTH, PLUG_HEIGHT = 12.0, 4.4, 6.0
PLUG_EDGE = 0.18
# On one narrow side the cross hole, into which a second plug fits, 4.3 mm from the nose, and two pin holes behind it.
CROSS_HOLE, CROSS_RADIUS, PIN_HOLES, PIN_HOLE = -1.7, 1.3, (0.4, 1.4), 0.7
WIRE_HOLE = 1.15
# On both broad sides, (from x, from z, to x, to z): the seam of the lid beside the other narrow side with its notch, and two windows.
PLUG_MARKS = ((-3.9, -2.08, 5.9, -1.92), (-1.1, -2.1, 1.3, -1.5), (-3.2, -1.0, -2.4, -0.4), (3.7, -1.0, 4.6, -0.4))
# The seam goes on to the nose on a slant.
PLUG_SLANT = ((-3.98, -2.0), (-3.8, -2.0), (-5.4, 1.6), (-5.58, 1.6))
# Dark marks lie this high over the plastic, so that they do not flicker.
MARK_ABOVE = 0.03
# Clip 35969: outline of its foot as in the CAD (parts/pneumatics.py); over the wires it is a bent band, narrower than the foot
# (photo 3: 12 mm across the wires, 4 to 5 along them).
CLIP_FOOT, CLIP_ALONG, CLIP_FOOT_HIGH = 14.4, 7.5, 3.0
BAND_ALONG, BAND_THICK, BAND_TURN = 4.6, 1.6, 1.8
# Lamp block 38216, two of which are the terminal strip of a motor: outline of half its cross section (aside, down from its face), its
# window with two silver bars in it, and where the bars stand (official picture of the crane, photo 1). mm.
BLOCK_LONG, BLOCK_HALF = 14.8, ((5.3, 0.0), (5.9, 0.25), (7.4, 1.8), (7.4, 5.5))
WINDOW, WINDOW_DEEP = (4.9, 3.0), 4.0
BAR_AT, BAR_LONG, BAR_RADIUS, BAR_DOWN = 3.9, 4.6, 0.6, 0.9
# Strut over the flat cables: oblong holes along its middle (photos 1 and 3).
STRUT_WIDE, STRUT_THICK, STRUT_HOLES, STRUT_HOLE = 5.6, 1.8, (0.16, 0.33, 0.5, 0.67, 0.84), (4.2, 2.0)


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


def bundle(name: str, parent: bpy.types.Object, points: Sequence[Point], colours: Sequence[str], turns: float = 0.5, radius: float = RADIUS, stray: float = STRAY, row: Point | None = None) -> None:
    """Wires that lie together on one course and wind round each other this many times from end to end. stray: how far each
    leaves the others on the way; at the ends all are together. row: the wires are a piece of flat cable and lie side by side this way."""
    line = thinned(curves.centripetal_spline([Vector(point) for point in points], STEP), every=6)
    lengths = [0.0]
    for before, after in pairwise(line):
        lengths.append(lengths[-1] + (after - before).length)
    along = curves.tangents(line)
    across = Vector(row) if row else along[0].orthogonal().normalized()
    places = [(2.0 * radius * (index - (len(colours) - 1) / 2), 0.0) for index in range(len(colours))] if row else _places(len(colours), radius)
    if row:
        turns = stray = 0.0
    frames = []
    for way in along:
        across = (across - across.dot(way) * way).normalized()
        frames.append((across.copy(), way.cross(across)))
    for index, (colour, (a, b)) in enumerate(zip(colours, places)):
        chance = random.Random(f"{name}{index}")
        waves = [(chance.uniform(0.0, 2 * math.pi), chance.uniform(0.8, 1.5) * STRAY_LENGTH) for _ in range(2)]
        course = []
        for middle, (right, up), length in zip(line, frames, lengths):
            angle = 2 * math.pi * turns * length / lengths[-1]
            free = stray * min(1.0, length / 15.0, (lengths[-1] - length) / 15.0)
            aside, above = (free * math.sin(length / reach + phase) for phase, reach in waves)
            course.append(middle + (a * math.cos(angle) - b * math.sin(angle) + aside) * right + (a * math.sin(angle) + b * math.cos(angle) + above) * up)
        kit.tube(f"{name}_{index + 1}", parent, course, radius, f"coded_{colour}", sides=SIDES, step=1000.0)


def band(name: str, parent: bpy.types.Object, rows: Sequence[tuple[Point, Point, Point]], colours: Sequence[str]) -> None:
    """A flat cable that does not stay flat: a clip folds it along its middle, and its two halves lie on each other from there on. rows: along
    the cable, its middle, and the step from each wire to the next in the first and in the second half."""
    for index, colour in enumerate(colours):
        aside = index - (len(colours) - 1) / 2
        wire(f"{name}_{index + 1}", parent, [Vector(middle) + aside * Vector(second if aside > 0 else first) for middle, first, second in rows], colour)


@dataclass(frozen=True)
class Hanging:
    """A flat cable between a fixed and a moving point. A point is (node it rides with, place of the wire pivot in the exported
    pose, step from each wire to the next), and one step more where the wires behind the pivot go another way: there the cable is
    folded along that wire. pivot counts from 0; without it the place is that of the middle of the row. lanes: where each wire
    lies in the row; of two wires in one lane the first one is hidden behind the other."""

    colours: Sequence[str]
    points: Sequence[tuple]
    pivot: float | None = None
    lanes: Sequence[int] | None = None


def hanging(name: str, factory: bpy.types.Object, parent: bpy.types.Object, cable: Hanging) -> None:
    """The cable wire by wire: a viewer draws each one again as the axes move (extras flex_points and flex_radius_mm,
    docs/factory_model/parts/pneumatics.md)."""
    nodes = [bpy.data.objects.get(node) for node, *_ in cable.points]
    lanes = cable.lanes or range(len(cable.colours))
    pivot = max(lanes) / 2 if cable.pivot is None else cable.pivot
    for index, (colour, lane) in enumerate(zip(cable.colours, lanes)):
        hidden = Vector((0.0, 0.9, -0.9)) if lane in lanes[index + 1 :] else Vector()
        course = [Vector(at) + (lane - pivot) * Vector(steps[-1] if lane > pivot else steps[0]) + hidden for _, at, *steps in cable.points]
        # A build without the stations has no joints; the cable then hangs as in the exported pose.
        riding = [] if None in nodes else [(node.name, node.matrix_world.inverted() @ factory.matrix_world @ (at * MM) / MM) for node, at in zip(nodes, course)]
        line = thinned(curves.centripetal_spline(course, STEP))
        kit.flex_tube(f"{name}_{index + 1}", parent, line, riding, RADIUS, colour, sides=SIDES, step=1000.0)


def turned(name: str, parent: bpy.types.Object, at: Point, along: Point, up: Point) -> bpy.types.Object:
    """An empty whose X points along and whose Z points up as far as X lets it."""
    x = Vector(along).normalized()
    z = Vector(up) - Vector(up).dot(x) * x
    if z.length < 1e-3:
        raise ValueError(f"{name}: up runs along the part itself, so its turn is open")
    z.normalize()
    node = kit.group(name, parent, kit.FROM_PHOTOS)
    node.matrix_basis = Matrix.Translation(Vector(at) * MM) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()
    bpy.context.view_layer.update()
    return node


def _marks(built: bmesh.types.BMesh) -> None:
    """The dark places of a plug as flat faces (material 1): at arm's length depth in them does not show."""

    def mark(corners: Sequence[Point], out: Point) -> None:
        face = built.faces.new([built.verts.new(corner) for corner in corners])
        face.material_index = 1
        face.normal_update()
        if face.normal.dot(Vector(out)) < 0.0:
            face.normal_flip()

    def circle(radius: float, corners: int) -> list[tuple[float, float]]:
        return [(radius * math.cos(2 * math.pi * k / corners), radius * math.sin(2 * math.pi * k / corners)) for k in range(corners)]

    end, side, face = PLUG_LENGTH / 2 + MARK_ABOVE, PLUG_WIDTH / 2 + MARK_ABOVE, PLUG_HEIGHT / 2 + MARK_ABOVE
    mark([(CROSS_HOLE + a, b, face) for a, b in circle(CROSS_RADIUS, 12)], (0.0, 0.0, 1.0))
    mark([(end, a, b) for a, b in circle(WIRE_HOLE, 8)], (1.0, 0.0, 0.0))
    x, y = PIN_HOLES
    for middle in (-y, y):
        low, high = middle - PIN_HOLE / 2, middle + PIN_HOLE / 2
        mark([(x, low, face), (x + PIN_HOLE, low, face), (x + PIN_HOLE, high, face), (x, high, face)], (0.0, 0.0, 1.0))
    for sign in (-1.0, 1.0):
        for x0, z0, x1, z1 in PLUG_MARKS:
            mark([(x0, sign * side, z0), (x1, sign * side, z0), (x1, sign * side, z1), (x0, sign * side, z1)], (0.0, sign, 0.0))
        mark([(x, sign * side, z) for x, z in PLUG_SLANT], (0.0, sign, 0.0))


def plug(name: str, parent: bpy.types.Object, at: Point, out: Point, face: Point, colour: str) -> None:
    """A plug with its middle at a point. out: the way its wire leaves; face: the way the narrow side with the cross hole looks."""
    node = turned(name, parent, at, out, face)
    built = bmesh.new()
    bmesh.ops.create_cube(built, size=1.0)
    bmesh.ops.scale(built, vec=(PLUG_LENGTH, PLUG_WIDTH, PLUG_HEIGHT), verts=built.verts)
    bmesh.ops.bevel(built, geom=built.edges[:], offset=PLUG_EDGE, segments=1, affect="EDGES", profile=0.5)
    _marks(built)
    kit.add("body", node, kit.from_bmesh("body", built, smooth=True, sharp_above_deg=kit.SMOOTH_BEVEL_DEG), (colour, "hole_black"))


def clip(name: str, parent: bpy.types.Object, at: Point, along: Point, up: Point = UP, wide: float = 8.4, high: float = 5.0) -> None:
    """A red clip round wires that pass through a point: a band bent over them, on a foot below. wide, high: the room in it."""
    node = turned(name, parent, at, along, up)
    low, half = -high / 2, CLIP_ALONG / 2
    kit.box("foot", node, (-half, -CLIP_FOOT / 2, low - CLIP_FOOT_HIGH), (half, CLIP_FOOT / 2, low), "ft_red", bevel=0.3)
    quarter = [math.radians(22.5 * step) for step in range(5)]

    def arch(turn: float, side: float) -> list[tuple[float, float]]:
        """Up one side, over the wires with round corners and down the other side."""
        right = [(wide / 2 - BAND_TURN + turn * math.sin(angle), high / 2 - BAND_TURN + turn * math.cos(angle)) for angle in quarter]
        return [(-side, low), *[(-y, z) for y, z in right[::-1]], *right, (side, low)]

    inside, outside = arch(BAND_TURN, wide / 2), arch(BAND_TURN + BAND_THICK, wide / 2 + BAND_THICK)
    built = bmesh.new()
    near_in, near_out, far_in, far_out = ([built.verts.new((x, y, z)) for y, z in line] for x in (-BAND_ALONG / 2, BAND_ALONG / 2) for line in (inside, outside))
    for one, two in ((near_out, far_out), (far_in, near_in), (near_in, near_out), (far_out, far_in)):
        for k in range(len(inside) - 1):
            built.faces.new((one[k], two[k], two[k + 1], one[k + 1]))
    bmesh.ops.recalc_face_normals(built, faces=built.faces)
    kit.add("ring", node, kit.from_bmesh("ring", built, smooth=True), "ft_red")


def strap(name: str, parent: bpy.types.Object, low: Point, high: Point) -> None:
    """A black strut with holes over flat cables, held by a red block at each end. low, high: the middles of the blocks."""
    a, b = Vector(low), Vector(high)
    # It ends on the blocks, whose outer halves and back edges stay free (photo 1).
    ends = [spot + Vector((0.0, -0.9, 2.4)) for spot in (a, b)]
    points = [ends[0], *(ends[0].lerp(ends[1], share) + lift * UP for share, lift in ((0.2, 0.5), (0.5, 0.9), (0.8, 0.5))), ends[1]]
    # In photo 1 it is much darker than the plate below it, which only the most matt black gives.
    kit.ribbon(name, parent, points, STRUT_WIDE, "rubber", thickness=STRUT_THICK, step=4.0)
    long, wide = (value / 2 for value in STRUT_HOLE)
    outline = [(side * (long - wide) + wide * math.sin(angle), wide * math.cos(angle)) for side, first in ((1.0, 0.0), (-1.0, math.pi)) for angle in (first + math.pi * k / 4 for k in range(5))]
    middle, _ = curves.uniform(points, 1.0)
    built = bmesh.new()
    for share in STRUT_HOLES:
        spot = middle[round(share * (len(middle) - 1))] + (STRUT_THICK / 2 + 2 * MARK_ABOVE) * UP
        built.faces.new([built.verts.new(spot + Vector((x, y, 0.0))) for x, y in outline[::-1]])
    kit.add(f"{name}_holes", parent, kit.from_bmesh(f"{name}_holes", built), "hole_black")
    for spot in (a, b):
        kit.box(f"{name}_block", parent, spot - Vector((3.4, 3.6, 5.5)), spot + Vector((3.4, 3.6, 1.6)), "ft_red", bevel=0.6)


def lamp_block(name: str, parent: bpy.types.Object, at: Point, along: Point, face: Point) -> None:
    """One of the two blocks of a terminal strip. at: the middle of its face; along: the way of the strip; face: the way it looks."""
    x = Vector(along).normalized()
    z = Vector(face).normalized()
    y = z.cross(x)
    built = bmesh.new()

    def corner(a: float, b: float, c: float) -> bmesh.types.BMVert:
        return built.verts.new(Vector(at) + a * x + b * y + c * z)

    section = [(-aside, -down) for aside, down in BLOCK_HALF[::-1]] + [(aside, -down) for aside, down in BLOCK_HALF]
    ends = [[corner(end * BLOCK_LONG / 2, b, c) for b, c in section] for end in (-1.0, 1.0)]
    front = len(BLOCK_HALF) - 1
    for k in range(len(section)):
        if k != front:
            after = (k + 1) % len(section)
            built.faces.new((ends[0][k], ends[0][after], ends[1][after], ends[1][k]))
    for line in ends:
        built.faces.new(line)
    # The front with its window, whose walls and ground are dark.
    frame = [ends[0][front], ends[0][front + 1], ends[1][front + 1], ends[1][front]]
    sides = [(a * WINDOW[0], b * WINDOW[1]) for a, b in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
    rim, ground = ([corner(a, b, c) for a, b in sides] for c in (0.0, -WINDOW_DEEP))
    for k in range(4):
        built.faces.new((frame[k], frame[(k + 1) % 4], rim[(k + 1) % 4], rim[k]))
        built.faces.new((rim[k], rim[(k + 1) % 4], ground[(k + 1) % 4], ground[k])).material_index = 1
    built.faces.new(ground).material_index = 1
    bmesh.ops.recalc_face_normals(built, faces=built.faces[:])
    for side in (-BAR_AT, BAR_AT):
        rings = [[corner(side + BAR_RADIUS * math.sin(turn), b, BAR_RADIUS * math.cos(turn) - BAR_DOWN) for turn in (math.pi * k / 3 for k in range(6))] for b in (-BAR_LONG / 2, BAR_LONG / 2)]
        for k in range(6):
            built.faces.new((rings[0][k], rings[0][(k + 1) % 6], rings[1][(k + 1) % 6], rings[1][k])).material_index = 2
    kit.add(name, parent, kit.from_bmesh(name, built, smooth=True), ("ft_black", "hole_black", "steel"))


def core(name: str, parent: bpy.types.Object, low: Point, high: Point, radius: float, hole: float) -> None:
    """A hollow ferrite core between the middles of its two ends."""
    a, b = Vector(low), Vector(high)
    axis = (b - a).normalized()
    across = axis.orthogonal().normalized()
    other, sides, edge, deep = axis.cross(across), 20, 0.5, 5.0 * axis
    # Out of the hole over the lower end, up the outside, and over the upper end into the hole again; it ends in the dark.
    profile = ((a + deep, 0.05), (a + deep, hole), (a, hole), (a, radius - edge), (a + edge * axis, radius), (b - edge * axis, radius), (b, radius - edge), (b, hole), (b - deep, hole), (b - deep, 0.05))
    # The cut ends are rough and lighter than the body (photo 1).
    parts = (2, 2, 1, 0, 0, 0, 1, 2, 2)
    built = bmesh.new()
    rings = [[built.verts.new(middle + out * (math.cos(2 * math.pi * k / sides) * across + math.sin(2 * math.pi * k / sides) * other)) for k in range(sides)] for middle, out in profile]
    for material, (one, two) in zip(parts, pairwise(rings)):
        for k in range(sides):
            built.faces.new((one[k], one[(k + 1) % sides], two[(k + 1) % sides], two[k])).material_index = material
    kit.add(name, parent, kit.from_bmesh(name, built, smooth=True), ("ferrite_dark", "ferrite_end", "hole_black"))


def sheet(name: str, parent: bpy.types.Object, corners: Sequence[Point], colour: str, thickness: float = 0.4) -> None:
    """A thin flat piece between its corners, seen from both sides."""
    points = [Vector(corner) for corner in corners]
    half = thickness / 2 * (points[1] - points[0]).cross(points[-1] - points[0]).normalized()
    built = bmesh.new()
    front, back = ([built.verts.new(point + side * half) for point in points] for side in (1.0, -1.0))
    built.faces.new(front)
    built.faces.new(back[::-1])
    for k in range(len(points)):
        after = (k + 1) % len(points)
        built.faces.new((front[k], back[k], back[after], front[after]))
    kit.add(name, parent, kit.from_bmesh(name, built), colour)


def blocks(name: str, parent: bpy.types.Object, corners: Sequence[tuple[Point, Point, str]]) -> None:
    for index, (low, high, colour) in enumerate(corners):
        kit.box(f"{name}_{index + 1}", parent, low, high, colour, bevel=0.6)
