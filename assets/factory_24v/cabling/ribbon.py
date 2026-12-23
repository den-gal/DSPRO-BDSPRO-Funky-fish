"""Flat cables: grey ones with a red conductor 1, colour-coded ones, and the black plugs pressed on their ends."""

import bisect
import math
from collections.abc import Sequence
from itertools import pairwise

import bmesh
import bpy
import kit
from mathutils import Vector

from cabling.route import Course, Row, rows

# AWG 28 flat cable: 1.27 mm from conductor to conductor, 0.9 mm thick.
PITCH = 1.27
THICKNESS = 0.9
# The web between two conductors of a grey cable reads as a thin darker line (photos 1 to 3); share of the pitch.
GROOVE = 0.3
# So high these lines and the print lie over the cable: where it twists, a face of it bulges a little between two rows.
GROOVE_ABOVE, PRINT_ABOVE = 0.08, 0.12
# The strands of a colour cable are round wires side by side, with a web between two of them that lies this high over the
# middle, and a line of light on every strand (photo 3). The bottom of the valley between two strands reads as a dark line (photo 1
# at the warehouse, photo 3 at the sorting line); share of the pitch, estimate.
WEB, GAP = 0.12, 0.22
# How far the middle of a loose colour cable stands out against its edges (estimate from the light on it, photos 1 to 3).
BOW = 0.9
COLOUR_CODE = ("brown", "red", "orange", "yellow", "green", "blue", "violet", "grey", "white", "black")

# Print beside conductor 1, its letters standing towards it: words 20 to 25 mm apart on the wide cables and closer on the narrow one, 2.2 mm
# high. "300V" can be read in photo 2 at (398, 1244); the other words are too small there, so they are those of a common cable of this
# kind. Only on the side that looks up at the start of the cable: photo 1 shows it on the last span before the sorting line and not in the
# aisle.
PRINT, PRINT_EVERY, PRINT_EVERY_NARROW, PRINT_FROM_EDGE, PRINT_HEIGHT = ("AWM", "2651", "105C", "300V", "VW-1"), 23.0, 13.0, 2.2, 2.2
# A side of a cable that looks down more than this shows to nobody and is drawn with few faces.
LOOKS_DOWN = -0.35

# Socket pressed on a cable, as on the drawing of a standard IDC connector: it stands in its header and rises over it.
PLUG_DEPTH, PLUG_IN_HEADER, PLUG_OVER_HEADER = 6.2, 5.0, 5.6
# The cable goes through the plug this high over the header.
CABLE_IN_PLUG = 3.6
# Behind the plug it turns back into the socket in a loop that stands out this far from the middle of the plug: 6 to 7 mm
# at the grey cables (frames 17 and 19), less at the colour cables (photo 3).
GREY_LOOP, CODED_LOOP = 7.2, 5.0


def loop_behind_plug(header_top: Sequence[float], way: Sequence[float], out: float) -> list[tuple[float, float, float]]:
    """The end of a cable that comes over a plug: under the bar on top of it and round behind it into the socket. way: the
    way of the cable over the plug, level. Reversed, it is the start of a cable."""
    middle = Vector(header_top)
    along = Vector((way[0], way[1], 0.0)).normalized()
    places = ((0.0, CABLE_IN_PLUG), (0.55, CABLE_IN_PLUG + 0.5), (0.9, CABLE_IN_PLUG - 0.4), (1.0, 2.2), (0.85, 1.0), (0.4, 0.8))
    return [tuple(middle + share * out * along + Vector((0.0, 0.0, up))) for share, up in places]


def width_of(wires: int) -> float:
    return wires * PITCH


def colours(first: int, wires: int) -> tuple[str, ...]:
    """Names of the colours of a coded cable; first counts from 0 at brown."""
    return tuple(f"strand_{COLOUR_CODE[(first + index) % len(COLOUR_CODE)]}" for index in range(wires))


class _Skin:
    """Builds one side of a cable, row after row. A material that is None leaves a gap: there the shading breaks. sign: 1 for the
    side that the rows face, -1 for the other. plain: (first corner, last corner, material) of the few faces where it looks down."""

    def __init__(self, built: bmesh.types.BMesh, sign: float, edges: Sequence[float], heights: Sequence[float], materials: Sequence[int | None], plain: Sequence[tuple[int, int, int]], flip: bool) -> None:
        self.built, self.sign, self.edges, self.heights, self.flip = built, sign, edges, heights, flip
        self.fine = [(index, index + 1, material) for index, material in enumerate(materials) if material is not None]
        self.plain = plain

    def row(self, row: Row) -> list[bmesh.types.BMVert]:
        return [self.built.verts.new(row.at(share, height)) for share, height in zip(self.edges, self.heights)]

    def hidden(self, row: Row) -> bool:
        return self.sign * row.facing.z < LOOKS_DOWN

    def between(self, one: list[bmesh.types.BMVert], two: list[bmesh.types.BMVert], hidden: bool) -> None:
        for left, right, material in self.plain if hidden else self.fine:
            corners = [one[left], one[right], two[right], two[left]]
            self.built.faces.new(corners[::-1] if self.flip else corners).material_index = material


def _draw(name: str, parent: bpy.types.Object, course: list[Row], profile: tuple, materials: Sequence[str], edge_materials: tuple[int, int]) -> bpy.types.Object:
    """profile: (edges, heights, materials, plain) as _Skin takes them, the same on both sides of the cable."""
    built = bmesh.new()
    # Blender cannot tell the outside of strips that hang together with nothing, so the order of the corners must say it.
    start, on = course[0], course[1]
    faces_up = (start.last - start.first).cross(on.at(0.5) - start.at(0.5)).dot(start.facing) > 0.0
    edges, heights, strips, plain = profile
    skins = [_Skin(built, sign, edges, [sign * height for height in heights], strips, plain, flip) for sign, flip in ((1.0, not faces_up), (-1.0, faces_up))]

    def face(corners: Sequence[bmesh.types.BMVert], flip: bool, material: int) -> None:
        built.faces.new(corners[::-1] if flip else corners).material_index = material

    before = above = None
    for row in course:
        now = [skin.row(row) for skin in skins]
        if before:
            for skin, one, two in zip(skins, before, now):
                skin.between(one, two, skin.hidden(above) and skin.hidden(row))
            for edge, flip, material in zip((0, -1), (faces_up, not faces_up), edge_materials):
                face((before[0][edge], before[1][edge], now[1][edge], now[0][edge]), flip, material)
        else:
            _close(built, now, faces_up)
        before, above = now, row
    _close(built, before, not faces_up)
    bmesh.ops.delete(built, geom=[vert for vert in built.verts if not vert.link_faces], context="VERTS")
    return kit.add(name, parent, kit.from_bmesh(name, built, smooth=True), materials)


def _grooves(name: str, parent: bpy.types.Object, course: list[Row], wires: int, above: float) -> None:
    """The darker line between each two conductors, as strips that lie on a plain cable: half the faces of ribs side by side.
    Where this side of the cable looks down, nobody sees them."""
    built = bmesh.new()
    before, looked_down = None, False
    for row in course:
        now = [built.verts.new(row.at((wire + side * GROOVE / 2) / wires, above)) for wire in range(1, wires) for side in (-1.0, 1.0)]
        looks_down = math.copysign(1.0, above) * row.facing.z < LOOKS_DOWN
        if before and not (looks_down and looked_down):
            for left in range(0, len(now), 2):
                corners = (before[left], before[left + 1], now[left + 1], now[left])
                built.faces.new(corners if above < 0 else corners[::-1])
        before, looked_down = now, looks_down
    bmesh.ops.delete(built, geom=[vert for vert in built.verts if not vert.link_faces], context="VERTS")
    kit.add(name, parent, kit.from_bmesh(name, built, smooth=True), "ribbon_groove")


def _close(built: bmesh.types.BMesh, ends: list[list[bmesh.types.BMVert]], flip: bool) -> None:
    corners = (ends[0][0], ends[0][-1], ends[1][-1], ends[1][0])
    built.faces.new(corners[::-1] if flip else corners)


def grey(name: str, parent: bpy.types.Object, course: Course, wires: int, conductor_1: str, uneven: float = 0.0, seed: int = 0, covered_to_x: float | None = None, print_every: float = PRINT_EVERY) -> list[Row]:
    """A grey cable. covered_to_x: from its start to this x it lies below other cables and shows nothing but its edges; ribs
    that nobody can see cost triangles."""
    width = width_of(wires)
    laid = rows(course, width, conductor_1, uneven, seed)
    seen = laid if covered_to_x is None else laid[next(index for index, row in enumerate(laid) if row.at(0.5).x > covered_to_x) :]
    half = THICKNESS / 2
    # Eight strips and not one: where the cable twists, one wide face would leave the grooves that lie on it.
    shares = [0.0, 1.0 / wires, 0.15, 0.3, 0.45, 0.6, 0.75, 0.88, 1.0]
    last = len(shares) - 1
    _draw(name, parent, laid, (shares, [half] * len(shares), [1, *[0] * (last - 1)], [(0, 1, 1), (1, last, 0)]), ("ribbon_flat", "ribbon_mark"), (1, 0))
    for side, sign in (("front", 1.0), ("back", -1.0)):
        _grooves(f"{name}_grooves_{side}", parent, seen, wires, sign * (half + GROOVE_ABOVE))
    _print(f"{name}_print_front", parent, seen, width, half + PRINT_ABOVE, print_every)
    return laid


def _word(parent: bpy.types.Object, body: str) -> tuple[list[Vector], list[tuple[int, ...]]]:
    """A word as flat faces: corners in mm, the way of reading along X, the middle of the letters on y 0."""
    drawn = kit.text("print", parent, body, (0.0, 0.0, 0.0), PRINT_HEIGHT, "ribbon_print", align="LEFT", depth=0.0, bold=0.03, resolution=1)
    corners, faces = [vertex.co / kit.MM for vertex in drawn.data.vertices], [tuple(face.vertices) for face in drawn.data.polygons]
    bpy.data.meshes.remove(drawn.data)
    return corners, faces


def _print(name: str, parent: bpy.types.Object, laid: list[Row], width: float, above: float, every: float) -> None:
    middle = PRINT_FROM_EDGE + PRINT_HEIGHT / 2
    lengths = [0.0]
    for one, two in pairwise(laid):
        lengths.append(lengths[-1] + (two.at(middle / width) - one.at(middle / width)).length)
    # Seen from outside with conductor 1 on top, the words run to the right.
    start = laid[0]
    forward = (start.first - start.last).cross(start.facing).dot(laid[1].at(0.5) - start.at(0.5)) > 0.0

    def on_cable(along: float, share: float) -> Vector:
        index = max(0, min(len(laid) - 2, bisect.bisect_right(lengths, along) - 1))
        run = lengths[index + 1] - lengths[index]
        return laid[index].at(share, above).lerp(laid[index + 1].at(share, above), (along - lengths[index]) / run if run > 1e-6 else 0.0)

    words = [_word(parent, body) for body in PRINT]
    built = bmesh.new()
    for count in range(int(lengths[-1] / every)):
        corners, faces = words[(count if forward else -count) % len(words)]
        # The way of reading, from the middle of the word on.
        half = max(corner.x for corner in corners) / 2
        letters = [built.verts.new(on_cable((count + 0.5) * every + (1.0 if forward else -1.0) * (corner.x - half), (middle - corner.y) / width)) for corner in corners]
        for face in faces:
            built.faces.new([letters[index] for index in face])
    kit.add(name, parent, kit.from_bmesh(name, built), "ribbon_print")


def coded(name: str, parent: bpy.types.Object, course: Course, names: Sequence[str], conductor_1: str, uneven: float = 0.0, seed: int = 0, bow: float = BOW) -> list[Row]:
    """A colour-coded cable; names from conductor 1 on."""
    wires = len(names)
    # Its faces are as narrow as its strands, so a coarse twist does not show.
    laid = rows(course, width_of(wires), conductor_1, uneven, seed, twist=math.radians(8.0), bow=bow)
    crest = PITCH / 2
    valley = WEB + GAP * (crest - WEB)
    shares, heights, strips, plain = [], [], [], []
    for wire in range(wires):
        # The strand from valley to valley, then the dark bottom of the valley behind it, with corners of its own.
        left, right = wire + GAP / 2, wire + 1 - GAP / 2
        plain.append((len(shares), len(shares) + 5, wire))
        shares += [left / wires, (wire + 0.5) / wires, right / wires, right / wires, (right + GAP) / wires]
        heights += [valley, crest, *[valley] * 3]
        strips += [wire, wire, None, wires, None]
    # Behind the last strand there is no valley.
    del shares[-2:], heights[-2:], strips[-3:]
    plain[-1] = (plain[-1][0], len(shares) - 1, wires - 1)
    _draw(name, parent, laid, (shares, heights, strips, plain), (*names, "ribbon_gap"), (0, wires - 1))
    return laid


def plug(name: str, parent: bpy.types.Object, header_top: Sequence[float], wires: int, turn_deg: float) -> None:
    """The socket of a cable in a box header; header_top is the middle of the top of the header, its long side turned by
    turn_deg from X."""
    holder = kit.group(name, parent, kit.FROM_PHOTOS, header_top, turn_deg)
    half = wires / 2 * 2.54 / 2 + 1.3
    kit.box("socket", holder, (-half, -PLUG_DEPTH / 2, -PLUG_IN_HEADER), (half, PLUG_DEPTH / 2, PLUG_OVER_HEADER - 2.0), "connector", bevel=0.4)
    # The strain relief: a bar over the cable, clipped to both ends of the socket.
    kit.box("relief", holder, (-half - 0.8, -2.4, PLUG_OVER_HEADER - 1.5), (half + 0.8, 2.4, PLUG_OVER_HEADER), "connector", bevel=0.4)
    for end in (-1.0, 1.0):
        low, high = sorted((end * (half - 0.4), end * (half + 0.8)))
        kit.box("latch", holder, (low, -2.4, -1.0), (high, 2.4, PLUG_OVER_HEADER - 1.0), "connector")


