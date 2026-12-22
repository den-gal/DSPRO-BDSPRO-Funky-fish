"""Flat cables: grey ones with a red conductor 1, colour-coded ones, and the black plugs pressed on their ends."""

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
# A strand of a colour cable is round on top; height of its crest over the web (estimate).
CREST = 0.25
COLOUR_CODE = ("brown", "red", "orange", "yellow", "green", "blue", "violet", "grey", "white", "black")

# Print beside conductor 1: one group of marks about every 30 mm (photo 3); marks of 1 x 1.6 mm (estimate).
PRINT_EVERY, PRINT_FROM_EDGE, PRINT_HEIGHT, PRINT_MARK, PRINT_MARKS = 30.0, 3.2, 1.6, 1.0, 6

# Socket pressed on a cable, as on the drawing of a standard IDC connector: it stands in its header and rises over it.
PLUG_DEPTH, PLUG_IN_HEADER, PLUG_OVER_HEADER = 6.2, 5.0, 5.6
# The cable goes through the plug this high over the header.
CABLE_IN_PLUG = 3.6


def width_of(wires: int) -> float:
    return wires * PITCH


def colours(first: int, wires: int) -> tuple[str, ...]:
    """Names of the colours of a coded cable; first counts from 0 at brown."""
    return tuple(f"coded_{COLOUR_CODE[(first + index) % len(COLOUR_CODE)]}" for index in range(wires))


class _Skin:
    """Builds one side of a cable, row after row."""

    def __init__(self, built: bmesh.types.BMesh, edges: Sequence[float], heights: Sequence[float], materials: Sequence[int], flip: bool) -> None:
        self.built, self.edges, self.heights, self.materials, self.flip = built, edges, heights, materials, flip

    def row(self, row: Row) -> list[bmesh.types.BMVert]:
        return [self.built.verts.new(row.at(share, height)) for share, height in zip(self.edges, self.heights)]

    def between(self, one: list[bmesh.types.BMVert], two: list[bmesh.types.BMVert]) -> None:
        for index, material in enumerate(self.materials):
            corners = [one[index], one[index + 1], two[index + 1], two[index]]
            self.built.faces.new(corners[::-1] if self.flip else corners).material_index = material


def _draw(name: str, parent: bpy.types.Object, course: list[Row], sides: tuple, materials: Sequence[str]) -> bpy.types.Object:
    """sides: for the side that the rows face and the other one, (edges, heights, materials)."""
    built = bmesh.new()
    skins = [_Skin(built, *side, flip=flip) for side, flip in zip(sides, (True, False))]
    before = None
    for row in course:
        now = [skin.row(row) for skin in skins]
        if before:
            for skin, one, two in zip(skins, before, now):
                skin.between(one, two)
            for edge, material in ((0, skins[0].materials[0]), (-1, skins[0].materials[-1])):
                built.faces.new((before[0][edge], before[1][edge], now[1][edge], now[0][edge])).material_index = material
        else:
            _close(built, now)
        before = now
    _close(built, before)
    bmesh.ops.recalc_face_normals(built, faces=built.faces)
    return kit.add(name, parent, kit.from_bmesh(name, built, smooth=True), materials)


def _grooves(name: str, parent: bpy.types.Object, course: list[Row], wires: int, above: float) -> None:
    """The darker line between each two conductors, as strips that lie on a plain cable: half the faces of ribs side by side.
    Where this side of the cable looks down, nobody sees them."""
    built = bmesh.new()
    before, looked_down = None, False
    for row in course:
        now = [built.verts.new(row.at((wire + side * GROOVE / 2) / wires, above)) for wire in range(1, wires) for side in (-1.0, 1.0)]
        looks_down = math.copysign(row.facing.z, row.facing.z * above) < -0.35
        if before and not (looks_down and looked_down):
            for left in range(0, len(now), 2):
                corners = (before[left], before[left + 1], now[left + 1], now[left])
                built.faces.new(corners if above < 0 else corners[::-1])
        before, looked_down = now, looks_down
    bmesh.ops.delete(built, geom=[vert for vert in built.verts if not vert.link_faces], context="VERTS")
    kit.add(name, parent, kit.from_bmesh(name, built, smooth=True), "ribbon_groove")


def _close(built: bmesh.types.BMesh, ends: list[list[bmesh.types.BMVert]]) -> None:
    built.faces.new((ends[0][0], ends[0][-1], ends[1][-1], ends[1][0]))


def grey(name: str, parent: bpy.types.Object, course: Course, wires: int, conductor_1: str, uneven: float = 0.0, seed: int = 0, covered_to_x: float | None = None) -> list[Row]:
    """A grey cable. covered_to_x: from its start to this x it lies below other cables and shows nothing but its edges; ribs
    that nobody can see cost triangles."""
    width = width_of(wires)
    laid = rows(course, width, conductor_1, uneven, seed)
    seen = laid if covered_to_x is None else laid[next(index for index, row in enumerate(laid) if row.at(0.5).x > covered_to_x) :]
    half = THICKNESS / 2
    # Eight strips and not one: where the cable twists, one wide face would leave the grooves that lie on it.
    shares = [0.0, 1.0 / wires, 0.15, 0.3, 0.45, 0.6, 0.75, 0.88, 1.0]
    sides = tuple((shares, [sign * half] * len(shares), [1, *[0] * 7]) for sign in (1.0, -1.0))
    _draw(name, parent, laid, sides, ("ribbon_flat", "ribbon_mark"))
    for side, sign in (("front", 1.0), ("back", -1.0)):
        _grooves(f"{name}_grooves_{side}", parent, seen, wires, sign * (half + 0.05))
        _print(f"{name}_print_{side}", parent, seen, width, sign * (half + 0.07))
    return laid


def _print(name: str, parent: bpy.types.Object, laid: list[Row], width: float, above: float) -> None:
    built = bmesh.new()
    low, high = PRINT_FROM_EDGE / width, (PRINT_FROM_EDGE + PRINT_HEIGHT) / width
    lengths = [0.0]
    for one, two in pairwise(laid):
        lengths.append(lengths[-1] + (two.at(low) - one.at(low)).length)

    def on_cable(along: float, share: float) -> Vector:
        index = max(0, min(len(laid) - 2, next((i for i, length in enumerate(lengths) if length > along), len(laid)) - 1))
        run = lengths[index + 1] - lengths[index]
        part = (along - lengths[index]) / run if run > 1e-6 else 0.0
        return laid[index].at(share, above).lerp(laid[index + 1].at(share, above), part)

    start = 0.4 * PRINT_EVERY
    while start + PRINT_MARKS * PRINT_MARK * 1.5 < lengths[-1]:
        for mark in range(PRINT_MARKS):
            begin = start + mark * PRINT_MARK * 1.5
            # Letters of different height, not a row of bars.
            top = high if mark % 3 else low + 0.7 * (high - low)
            corners = [on_cable(begin, low), on_cable(begin + PRINT_MARK, low), on_cable(begin + PRINT_MARK, top), on_cable(begin, top)]
            built.faces.new([built.verts.new(corner) for corner in corners])
        start += PRINT_EVERY
    if built.faces:
        kit.add(name, parent, kit.from_bmesh(name, built), "ribbon_print")
    else:
        built.free()


def coded(name: str, parent: bpy.types.Object, course: Course, names: Sequence[str], conductor_1: str, uneven: float = 0.0, seed: int = 0) -> list[Row]:
    """A colour-coded cable; names from conductor 1 on."""
    wires = len(names)
    # Its faces are as narrow as its strands, so a coarse twist does not show.
    laid = rows(course, width_of(wires), conductor_1, uneven, seed, twist=math.radians(8.0))
    half = THICKNESS / 2
    shares = [index / (2 * wires) for index in range(2 * wires + 1)]
    heights = [half - (0.0 if index % 2 else CREST) for index in range(2 * wires + 1)]
    strips = [index // 2 for index in range(2 * wires)]
    _draw(name, parent, laid, ((shares, heights, strips), (shares, [-height for height in heights], strips)), names)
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


