"""What is electronic and not a station: TXT controller, IoT gateway, router, adapter boards."""

import itertools
import math
import random
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass

import bmesh
import bpy
import kit
import layout
from kit import FROM_DATA_SHEET, FROM_PHOTOS, Point
from mathutils import Matrix, Vector

# Two opposite corners of a box, and a flat rectangle as (x, y, half width, half depth), mm.
Corners = tuple[Point, Point]
Tile = tuple[float, float, float, float]

# --- Adapter boards ----------------------------------------------------------------------------------------------
# One "adapter board 24V" per station with PLC I/O: five times the same printed board, each with other parts on it.
# Places are pixels of its drawing (occupancy plans p2, a picture of 693 x 493), whose outline of 638 x 435 px is the
# board of 128 x 87 mm. Photo 3, cut with the plane of the SLD board, has its bare pads where the drawing has the parts.
# Frame of a board: X along the long edge from terminal 1, +Y to the model headers, Z = 0 at the surface below.
PCB = layout.ADAPTER_PCB
DRAWING_SCALE, DRAWING_MIDDLE = 128.0 / 638.0, (341.0, 263.5)
# What a board stands on: the tray, or the plate of its station (photo 3 for SLD, photo 1 for MPO).
STANDS_ON = {"HBW": layout.BOARD_TOP, "SSC": layout.BOARD_TOP, "MPO": layout.STATION_PLATE_TOP, "VGR": layout.BOARD_TOP, "SLD": layout.STATION_PLATE_TOP}
SCREWS = ((80.3, 134.0), (605.5, 134.0), (80.3, 358.5), (605.5, 358.5))
# Relay places that are filled (table on occupancy plans p3); the others are bare pads.
RELAYS = {"HBW": range(8), "SSC": range(2, 6), "MPO": (0, 1, 4, 5, 6, 7), "VGR": range(6), "SLD": ()}
RELAY_X, RELAY_Y = (178.7, 234.0, 323.0, 376.7, 430.5, 485.0, 573.7, 627.7), 236.5
# Miniature power relays, 10 x 15 on the drawing; the height is that of the header beside them in photo 2 (+-1).
RELAY_SIZE = (9.8, 15.0, 10.5)
RELAY_PINS = tuple((side, y) for side in (-19.0, 19.0) for y in (205.0, 256.0, 267.0))
# 4-pole blocks, 15.3 mm long. PLC side, photo 3: SLD has no fourth and none after the sixth; photos 1 and 2: the others
# have the first seven. Valve side: table on p3; one block for the single valve of VGR is an estimate.
BLOCK_START, BLOCK_PITCH, POLES = 37.0, 76.2, (10.0, 27.6, 45.2, 62.8)
# Pale levers in photos 1 and 3; from behind, photo 2 shows black ones on the other boards. Not visible on VGR.
PALE_LEVERS = ("MPO", "SLD")
PLC_BLOCKS = {"HBW": range(7), "SSC": range(7), "MPO": range(7), "VGR": range(7), "SLD": (0, 1, 2, 4, 5)}
VALVE_BLOCKS = {"HBW": 0, "SSC": 0, "MPO": 2, "VGR": 1, "SLD": 2}
# Rows of tinned holes under a block, from its inner edge to the edge of the board (photo 3).
PLC_HOLE_ROWS, VALVE_HOLE_ROWS = (412.0, 433.5, 448.0, 460.5), (103.5, 82.0, 67.5, 55.0)
# A block from its inner side to the edge of the board: ribs, the smooth lid (9 mm above the board in photo 2, +-0.5) and
# a lower lip with the pale levers. Photos 1 and 3 on MPO and SLD, +-0.4.
RIBS, LID, LIP = (-27.9, -29.0), (-28.7, -38.0), (-38.0, -40.3)
TERMINAL_HEIGHT, LIP_HEIGHT = 9.0, 7.4
# The two plugs for PWM outputs beside ST1, seen on VGR in photo 1 and in the press picture; the SLD board has none.
PWM_PLUGS = ((184.7, 343.0), (559.7, 369.0))
# The 9 V supply of the TXT, which only the SSC board has: choke, capacitor, and two posts with a red and a green plug
# (photo 2: the plugs stand 12 mm above the board, are 15 long and 4 wide, +-1; the choke is 10 wide, the regulator has a silver tab).
CHOKE, CAN, POSTS = (620.7, 227.0), (563.5, 165.0), ((638.5, 160.0, "ft_red"), (638.5, 122.0, "plug_green"))


@dataclass(frozen=True)
class Footprint:
    """A part soldered at its two ends, mm along and across it. The body is left out where a bare pad looks the same."""

    reach: float  # from the middle of the part to the middle of a pad
    pad: tuple[float, float]
    body: tuple[float, float, float]
    colour: str
    lying: tuple[tuple[float, float], ...]  # middles of those that lie along the board
    standing: tuple[tuple[float, float], ...]


RESISTOR = Footprint(
    1.0, (0.95, 1.25), (1.7, 0.85, 0.5), "chip",
    ((116.5, 129.0), (134.0, 129.0), (152.7, 128.5), (88.0, 166.5), (96.5, 176.0), (114.7, 179.7), (114.7, 189.5), (137.2, 184.5), (137.2, 195.0), (94.0, 201.7), (113.5, 201.7), (40.2, 207.0), (59.2, 207.0), (40.2, 257.7), (59.2, 257.7), (41.0, 267.5), (61.0, 267.5), (93.7, 252.7), (112.7, 252.7), (97.5, 265.5), (116.7, 263.0), (91.7, 316.5), (110.2, 316.5), (97.2, 329.0), (114.7, 329.0), (42.0, 321.0), (59.2, 321.0), (42.0, 331.2), (47.0, 349.7), (38.0, 372.5), (38.0, 382.7), (150.2, 322.7), (150.2, 336.7), (242.7, 316.2), (191.7, 160.0), (234.0, 162.0), (450.2, 162.0), (359.0, 284.7), (407.0, 301.5), (331.0, 318.5), (596.0, 113.7), (614.2, 156.0), (499.2, 330.5), (499.2, 338.5), (499.2, 348.0), (499.2, 357.5), (499.2, 367.5), (499.2, 377.5), (272.0, 297.2), (273.0, 309.7), (402.0, 309.7), (440.0, 309.7), (478.0, 309.7), (516.0, 309.7), (494.0, 387.5), (601.7, 385.7)),
    ((103.7, 137.7), (112.5, 153.0), (149.7, 150.5), (149.7, 167.0), (72.7, 155.7), (72.7, 173.7), (51.0, 188.0), (67.5, 280.0), (143.2, 300.0), (575.7, 118.5), (224.2, 341.2), (170.5, 374.0), (210.7, 374.0), (299.5, 301.0), (213.0, 346.7), (524.7, 370.7)),
)
SMALL = Footprint(0.6, (0.6, 0.7), (0.9, 0.5, 0.35), "chip", ((154.5, 136.2), (60.0, 331.5)), ((150.0, 183.7), (72.0, 221.0), (123.0, 214.7), (123.0, 236.0), (74.7, 254.0), (75.5, 282.2), (122.5, 278.5), (132.0, 278.5), (122.5, 304.0)))
CAPACITOR = Footprint(
    1.2, (1.0, 1.7), (2.0, 1.3, 0.9), "wire_brown",
    ((93.0, 155.0), (92.7, 191.7), (38.2, 186.2), (65.2, 186.2), (639.0, 141.5), (574.5, 265.0), (575.0, 279.0), (575.7, 215.0)),
    ((67.7, 241.7), (83.5, 227.2), (83.5, 279.5), (67.7, 304.2), (554.0, 234.5)),
)
DIODE = Footprint(
    2.0, (1.5, 1.9), (4.3, 2.7, 2.2), "chip",
    ((186.2, 284.2), (186.2, 303.2), (234.0, 284.2), (234.0, 303.2), (322.7, 284.2), (322.7, 303.2), (387.0, 284.2), (430.7, 284.2), (473.0, 284.2), (511.2, 284.2), (364.7, 303.2), (581.7, 333.2), (636.7, 377.0), (86.0, 386.7)),
    ((143.2, 220.5), (143.2, 269.2), (277.7, 178.7), (278.5, 269.2), (558.0, 139.7), (520.5, 178.7), (537.2, 260.5), (563.5, 306.5), (579.3, 306.5), (595.1, 306.5), (610.9, 306.5), (626.7, 306.5), (642.2, 306.5), (642.2, 343.0), (56.0, 373.2)),
)
SUPPRESSOR = Footprint(2.1, (1.5, 2.2), (4.4, 3.6, 2.2), "chip", ((278.0, 209.5), (278.0, 233.2), (529.0, 209.5), (529.0, 232.0)), ())
FUSE = Footprint(3.3, (2.0, 2.4), (7.6, 5.0, 2.6), "fuse_case", ((180.7, 182.5), (234.0, 182.5), (321.2, 182.5), (378.2, 182.5), (429.2, 182.5), (486.2, 182.5), (575.7, 182.5), (626.5, 182.5), (486.2, 153.2)), ((122.5, 364.5),))
# Diodes that the SLD board has too (photo 3), and the fuses: two on SLD, four on VGR (press picture).
DIODES_ON_ALL = {(642.2, 306.5), (581.7, 333.2), (642.2, 343.0), (636.7, 377.0), (56.0, 373.2), (364.7, 303.2)}
CAPACITORS_ON_ALL = {(83.5, 279.5), (67.7, 304.2)}
FUSES = {"HBW": 4, "SSC": 2, "MPO": 4, "VGR": 4, "SLD": 2}
DRIVERS = ((130.7, 152.7), (48.2, 232.2), (103.7, 227.2), (48.2, 294.0), (103.7, 290.7))
REGULATOR = (573.0, 239.5)
# Two rows of pads in front of the model headers, with a small dark part between every third pair (photo 3).
TRIPLES_X = (171.0, 184.5, 205.0, 216.5, 227.5, 238.5, 249.5, 260.5, 270.0, 286.5, 299.0, 311.5, 328.0, 339.0, 348.5, 360.0, 370.0, 381.0, 390.5, 401.5, 413.0, 423.5, 433.5, 442.5, 453.5, 464.5, 485.5, 502.0, 514.5, 527.0)
TRIPLES_Y = (128.0, 149.0)
# Pads of the box headers, mm: middle from the middle of the header, half width and half length. Photo 3 shows them where the
# SLD board has no third header.
HEADER_PAD = (3.0, 0.55, 2.2)
THIRD_HEADER_ALONG = 52.2
STICKER = (525.0, 330.0)
PAD_SPILL = 0.15

# --- Controllers -------------------------------------------------------------------------------------------------
# TXT 4.0: 90 x 90 x 17.5 mm (operating manual p30). Places on its face are read off photos 1 and 3, cut with the leaning face
# (+-0.4): the drawing of the manual has its sockets 8 mm apart instead of 7.5.
TXT_SIZE = (90.0, 90.0, 17.5)
# Two bricks hold it at its right side only, so its left side hangs 3.6 mm lower: the four corners of its face in photos 1 and 3,
# gaps up to 0.4.
TXT_LEAN_DEG = -2.3
TXT_SCREEN, TXT_SCREEN_AT = (37.4, 48.8), (0.2, 2.8)
TXT_SOCKETS_X = (-36.3, -28.85, 28.85, 36.3)
TXT_ROWS = tuple(16.6 - 7.5 * index for index in range(8))
TXT_PRINT = 1.9
TXT_SERVOS = (39.1, 34.95, 30.9)
# Height of the step between the two halves of its case: photo 3, +-1.
TXT_STEP = 8.8
USB1_X, SD_X, USB2_X = -18.9, -1.9, 12.4
# TP-Link TL-WR902AC: 67 wide, 74 high, 22 deep (tp-link.com). LEDs from the front view of its 2022 guide.
ROUTER_SIZE = (67.0, 22.0, 74.0)
ROUTER_LED_X, ROUTER_LED_DOWN = 58.4, (18.9, 25.2, 31.5, 37.8)
# HighPi Pro case for the Raspberry Pi 4 (HiPi Industries, "HighPi Pro 3/4 Case Dimensions", sheet 1): outside at the
# lid, 41.45 with the feet; the walls lean in by 1 mm down to the foot. Openings read off the same drawing.
PI_SIZE = (106.5, 67.0, 41.45)
PI_FEET, PI_LID, PI_CORNER = 1.45, 2.4, 3.6


def discs(
    name: str,
    parent: bpy.types.Object,
    centres: Sequence[Point],
    radius: float,
    height: float,
    colour: str,
    segments: int = 12,
    top: float | None = None,
) -> bpy.types.Object:
    """Upright cylinders standing on the given points, as one mesh; cones with another radius at the top."""
    built = bmesh.new()
    for x, y, z in centres:
        made = bmesh.ops.create_cone(built, cap_ends=True, segments=segments, radius1=radius, radius2=radius if top is None else top, depth=height)["verts"]
        bmesh.ops.translate(built, vec=(x, y, z + height / 2), verts=made)
    return kit.add(name, parent, kit.from_bmesh(name, built, smooth=True), colour)


def rings(name: str, parent: bpy.types.Object, centres: Sequence[Point], outer: float, hole: float, rise: float, colour: str, segments: int = 10) -> bpy.types.Object:
    """Metal rings round holes: a slope from the outer edge up to the lip of the hole, and the wall of the hole down again."""
    built = bmesh.new()
    turn = [2 * math.pi * step / segments for step in range(segments)]
    for x, y, z in centres:
        loops = [[built.verts.new((x + radius * math.cos(angle), y + radius * math.sin(angle), z + up)) for angle in turn] for radius, up in ((outer, 0.0), (hole, rise), (hole * 0.96, 0.0))]
        for below, above in itertools.pairwise(loops):
            for index in range(segments):
                following = (index + 1) % segments
                built.faces.new((below[index], below[following], above[following], above[index]))
    return kit.add(name, parent, kit.from_bmesh(name, built, smooth=True), colour)


def housing(name: str, parent: bpy.types.Object, levels: Sequence[tuple[float, tuple[float, float], float]], colour: str) -> bpy.types.Object:
    """A case with rounded corners, given as (height, size, corner radius) from the bottom up."""
    built = bmesh.new()
    loops = [
        [built.verts.new((x, y, z)) for x, y in kit.rounded_rectangle((-width / 2, -depth / 2), (width / 2, depth / 2), radius)]
        for z, (width, depth), radius in levels
    ]
    built.faces.new(reversed(loops[0]))
    built.faces.new(loops[-1])
    for below, above in itertools.pairwise(loops):
        for index in range(len(below)):
            following = (index + 1) % len(below)
            built.faces.new((below[index], below[following], above[following], above[index]))
    return kit.add(name, parent, kit.from_bmesh(name, built, smooth=True), colour)


def strip(name: str, parent: bpy.types.Object, outer: Sequence[Point], inner: Sequence[Point], z: float, colour: str) -> bpy.types.Object:
    """The flat face between two outlines that have equally many points."""
    built = bmesh.new()
    outside, inside = ([built.verts.new((x, y, z)) for x, y in outline] for outline in (outer, inner))
    for index in range(len(outside)):
        following = (index + 1) % len(outside)
        built.faces.new((outside[index], outside[following], inside[following], inside[index]))
    return kit.add(name, parent, kit.from_bmesh(name, built), colour)


def tiles(name: str, parent: bpy.types.Object, spots: Sequence[Tile], z: float, colour: str) -> bpy.types.Object:
    """Flat rectangles (x, y, half width, half depth) facing up, as one mesh: two triangles for a via."""
    built = bmesh.new()
    for x, y, half_w, half_d in spots:
        built.faces.new([built.verts.new((x + sx * half_w, y + sy * half_d, z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    return kit.add(name, parent, kit.from_bmesh(name, built), colour)


def solder(name: str, parent: bpy.types.Object, spots: Sequence[Tile], z: float, colour: str) -> bpy.types.Object:
    """Tinned pads (x, y, half width, half depth) as low heaps. Flat ones would all mirror the same piece of the ceiling,
    bright or dark; the slopes are what makes a board glitter from every side."""
    built = bmesh.new()
    for x, y, half_w, half_d in spots:
        inset = 0.4 * min(half_w, half_d)
        loops = []
        for w, d, cut, up in ((half_w, half_d, 1.1 * inset, 0.0), (half_w - inset, half_d - inset, 0.7 * inset, 0.45 * inset)):
            corners = ((w, cut - d), (w, d - cut), (w - cut, d), (cut - w, d), (-w, d - cut), (-w, cut - d), (cut - w, -d), (w - cut, -d))
            loops.append([built.verts.new((x + dx, y + dy, z + up)) for dx, dy in corners])
        low, high = loops
        built.faces.new(high)
        for index in range(8):
            following = (index + 1) % 8
            built.faces.new((low[index], low[following], high[following], high[index]))
    return kit.add(name, parent, kit.from_bmesh(name, built), colour)


def blocks(name: str, parent: bpy.types.Object, corners: Sequence[Corners], colour: str, bevel: float) -> bpy.types.Object:
    """Boxes with chamfered edges as one mesh. Neighbours of one colour are told apart by the light on these edges."""
    built = bmesh.new()
    for low, high in corners:
        made = bmesh.ops.create_cube(built, size=1.0)["verts"]
        bmesh.ops.scale(built, vec=Vector(high) - Vector(low), verts=made)
        bmesh.ops.translate(built, vec=(Vector(low) + Vector(high)) / 2, verts=made)
    bmesh.ops.bevel(built, geom=built.edges[:], offset=bevel, segments=1, affect="EDGES")
    return kit.add(name, parent, kit.from_bmesh(name, built), colour)


def label(parent: bpy.types.Object, body: str, at: Point, size: float, turn_deg: float = 0.0, colour: str = "print_white", bold: float = 0.0, name: str = "", align: str = "CENTER", shear: float = 0.0) -> bpy.types.Object:
    """A flat print, lifted off its ground by as much as keeps the two apart in a renderer."""
    x, y, z = at
    return kit.text(name or f"label_{body}", parent, body, (x, y, z + 0.06), size, colour, (0.0, 0.0, turn_deg), align, depth=0.0, shear=shear, bold=bold)


def widen(word: bpy.types.Object, width: float) -> None:
    """Stretch a text to the width that it has on the real thing, whose type is another one."""
    along = [vertex.co.x for vertex in word.data.vertices]
    word.data.transform(Matrix.Diagonal((width * kit.MM / (max(along) - min(along)), 1.0, 1.0, 1.0)))


def lettering(name: str, parent: bpy.types.Object, words: Iterable[tuple[str, Point, float, float]], colour: str, bold: float = 0.0) -> bpy.types.Object:
    """Many short prints, each (text, middle, height of a capital, width or 0 for that of the font), as one mesh; a node for each
    number would bloat the glTF."""
    built = bmesh.new()
    for body, at, size, width in words:
        word = label(parent, body, at, size, bold=bold)
        if width:
            widen(word, width)
        word.data.transform(word.matrix_basis)
        built.from_mesh(word.data)
        bpy.data.objects.remove(word)
    mesh = bpy.data.meshes.new(name)
    built.to_mesh(mesh)
    built.free()
    return kit.add(name, parent, mesh, colour)


def _screen(txt: bpy.types.Object, face: float) -> None:
    """The page of the program that runs on our TXT, as far as photo 1 lets it be read: two bars, small rows, one large."""
    (half_w, half_h), (mid_x, mid_y) = (side / 2 for side in TXT_SCREEN), TXT_SCREEN_AT
    left, right, low, high = mid_x - half_w, mid_x + half_w, mid_y - half_h, mid_y + half_h
    kit.box("bezel", txt, (left - 1.0, low - 1.5, face), (right + 1.0, high + 1.1, face + 0.03), "screen_rim")
    kit.box("screen", txt, (left, low, face), (right, high, face + 0.08), "screen_light_blue")
    top = face + 0.08
    kit.boxes("screen_bars", txt, [((left, 19.1, top), (right, high, top + 0.02)), ((left, low, top), (right, -15.8, top + 0.02))], "screen_band")

    def row(name: str, words: Sequence[tuple[str, float, float, float, float]], bold: float) -> None:
        """Prints as (text, left end, right end, middle, height of a capital). Photo 1 shows how long they are, not always the words."""
        lettering(name, txt, [(body, ((start + stop) / 2, y, top), size, stop - start) for body, start, stop, y, size in words], "screen_ink", bold)

    row("screen_lines", [
        ("15:46", -16.8, -11.5, 24.7, 1.9), ("96%", 12.6, 16.7, 24.7, 1.9), ("TXT 4.0 Base network ready", -17.0, 11.2, 21.5, 1.9),
        ("fischertechnik factory", -17.6, 8.0, 17.7, 1.5), ("version 1.0.12", -17.6, -3.3, 15.2, 1.5), ("on", 14.5, 18.0, 12.2, 2.5),
        ("2", -11.6, -10.4, 8.1, 1.8), ("1", -0.1, 0.7, 8.1, 1.8), ("0", 11.5, 12.7, 8.1, 1.8),
        ("Read", -14.4, -9.7, 4.2, 1.8), ("Check", -3.7, 2.0, 4.2, 1.8), ("Write", 8.3, 13.2, 4.2, 1.8),
        ("HBW ready", -15.7, -7.1, 0.7, 1.7), ("VGR ready", 2.1, 11.2, 0.7, 1.7), ("Sorting line ready", -15.9, 0.7, -2.2, 1.7),
        ("Processing station ready", -16.0, 7.3, -5.2, 1.7), ("state 2010", -16.5, -5.0, -14.0, 1.6), ("Stop program", -3.5, 9.7, -18.8, 2.1),
    ], 0.0)
    row("screen_message", [("Cloud camera", -8.7, 13.3, 12.2, 2.9)], 0.05)
    row("screen_bold", [("Start NFC write", -16.7, -2.6, -8.3, 2.1), ("HBW, MPO, VGR, SLD", -16.3, 9.7, -11.2, 2.3)], 0.05)
    # Icons of the status bar and the knob of the switch beside "Cloud camera"; the lit buttons of the NFC row.
    icons = [(x, 24.7, half, 1.0) for x, half in ((-7.4, 0.7), (-4.2, 0.6), (-0.9, 1.2), (2.3, 0.9), (5.2, 0.8), (7.6, 0.6))]
    tiles("screen_content", txt, [*icons, (-13.4, 13.75, 2.6, 0.12), (-13.4, 10.75, 2.6, 0.12)], top + 0.05, "screen_ink")
    tiles("screen_button", txt, [(x, 4.2, 4.0, 1.5) for x in (-12.0, -0.9, 10.7)], top + 0.03, "screen_band")
    discs("screen_dots", txt, [(-15.1, 12.4, top), (-14.2, 8.1, top), *((x, y, top) for x, y in ((8.9, 8.1), (-2.2, 0.7), (15.5, 0.7), (15.4, -2.2), (15.3, -5.2)))], 0.75, 0.06, "screen_ink", segments=10)
    # One dark ring among the pale dots (photos 1 and 3), and the sign beside "Stop program".
    rings("screen_choice", txt, [(-2.8, 8.0, top)], 1.25, 0.75, 0.03, "screen_rim", segments=14)
    rings("screen_power", txt, [(-7.0, -18.7, top)], 2.3, 1.75, 0.03, "screen_ink", segments=20)
    tiles("screen_power_bar", txt, [(-7.0, -18.0, 0.25, 0.9)], top + 0.05, "screen_ink")


def _txt_prints(txt: bpy.types.Object, face: float) -> None:
    """The white print on the face of the TXT."""
    widen(label(txt, "TXT 4.0 Controller", (0.1, 30.8, face), 2.7, bold=0.03, name="title", shear=0.2), 36.0)
    widen(label(txt, "fischertechnik", (-3.05, -27.2, face), 2.9, bold=0.1, name="brand"), 28.3)
    # Behind the name a white field with the fish of the brand, which no photo resolves.
    kit.prism("brand_flag", txt, [(11.4, -28.4), (17.0, -28.4), (17.4, -26.1), (11.8, -26.1)], face, face + 0.05, "print_white")
    kit.prism("brand_fish", txt, [(14.5 + 2.2 * math.cos(angle), -27.25 + 0.6 * math.sin(angle)) for angle in (2 * math.pi * step / 16 for step in range(16))], face, face + 0.09, "terminal_grey")
    widen(label(txt, "ON/OFF", (0.25, -39.9, face), 1.6, bold=0.04, shear=0.2), 11.0)

    def mark(body: str, x: float, y: float, turn_deg: float = 0.0, size: float = TXT_PRINT, width: float = 0.0, name: str = "") -> None:
        """The small prints have a narrow, slanted type with thin strokes: 1 mm for a letter 2 mm high (photo 3)."""
        widen(label(txt, body, (x, y, face), size, turn_deg, name=name, shear=0.15), width or 1.05 * len(body))

    for index, y in enumerate(TXT_ROWS):
        mark(f"I{index + 1}", -40.4, y)
        mark(f"M{index + 1}" if index < 4 else f"C{index - 3}", 40.4, y)
        if index < 4:
            for step, x in enumerate(TXT_SOCKETS_X[2:]):
                mark(f"O{2 * index + 1 + step}", x + 0.3, y - 3.6)
    for body, x, width in (("USB1", USB1_X, 3.6), ("SD", SD_X, 2.1), ("USB2", USB2_X, 3.6)):
        mark(body, x, 41.0, size=1.6, width=width)
    mark("EXT 1", -40.5, 25.3, -90.0, width=6.6, name="label_EXT1")
    mark("EXT 2", 40.9, 25.3, 90.0, width=6.6, name="label_EXT2")
    for index, y in enumerate(TXT_SERVOS):
        mark(f"S{index + 1}", -28.7, y + 0.5, size=1.8)
    mark("9V       IN", 22.3, 38.1, width=8.2, name="label_9V IN")
    # Socket of each 9 V output, and where its print stands.
    outputs = ((-21.5, -17.1, -14.3), (21.55, 15.05, 17.85))
    for _, x, _ in outputs:
        mark("9V", x, -35.35, name="label_9V OUT")
        mark("OUT", x, -38.05, width=2.9, name="label_OUT")

    def line(x0: float, y0: float, x1: float, y1: float, bar: float = 0.25) -> Corners:
        """A printed line between two points on one axis."""
        return (min(x0, x1) - bar / 2, min(y0, y1) - bar / 2, face), (max(x0, x1) + bar / 2, max(y0, y1) + bar / 2, face + 0.05)

    left, right = -32.6, 32.6
    prints = [line(left, TXT_ROWS[-1], left, TXT_ROWS[0]), line(right, TXT_ROWS[-1], right, TXT_ROWS[4])]
    prints += [line(left, y, -30.9, y) for y in TXT_ROWS] + [line(30.9, y, right, y) for y in TXT_ROWS[4:]] + [line(31.2, y, 34.0, y) for y in TXT_ROWS[:4]]
    # Earth signs on the two common lines, plus signs at the outputs, direct current signs, and the arrows at the input.
    prints += [line(x - half, y + up, x + half, y + up, 0.5) for x, y in ((left, -9.6), (right, -25.0)) for half, up in ((0.8, 0.0), (0.35, 0.6))]
    for x, y in (*((x, -38.95) for x, _, _ in outputs), (28.85, 32.2)):
        prints += [line(x - 0.5, y, x + 0.5, y, 0.5), line(x, y - 0.5, x, y + 0.5, 0.5)]
    for x, y in (*((x, -35.0) for _, _, x in outputs), (22.5, 38.4)):
        prints += [line(x - 1.4, y + 0.45, x + 1.4, y + 0.45)] + [line(x + step - 0.2, y - 0.45, x + step + 0.2, y - 0.45) for step in (-1.2, 0.0, 1.2)]
    prints += [line(23.5, 40.0, 23.5, 41.9), line(21.6, 35.2, 21.6, 36.7), line(21.6, 35.2, 26.0, 35.2)]
    # Of the frames round the servo outputs photo 3 shows the lower line.
    prints += [line(-38.8, y - 1.6, -30.4, y - 1.6, 0.18) for y in TXT_SERVOS]
    kit.boxes("prints", txt, prints, "print_white")
    # Dust on the glossy face: photo 3 is full of it. Only how much there is was looked at, not where.
    rng = random.Random(4)
    tiles("dust", txt, [(rng.uniform(-43.0, 43.0), rng.uniform(-43.0, 43.0), *rng.choice(((0.07, 0.07), (0.1, 0.08), (0.06, 0.14)))) for _ in range(420)], face + 0.02, "terminal_grey")


def build_txt(factory: bpy.types.Object) -> None:
    txt = kit.group("TXT", factory, FROM_DATA_SHEET + "; TXT 4.0 Controller, face and lean from photos 1 and 3", layout.TXT_AT)
    txt.rotation_euler.y = math.radians(TXT_LEAN_DEG)
    bpy.context.view_layer.update()
    width, length, top = TXT_SIZE
    # The lower half of the case stands back by a millimetre behind its feet (photo 3).
    levels = ((0.0, (width - 2.4, length - 2.4), 1.0), (TXT_STEP, (width - 2.0, length - 2.0), 1.2), (TXT_STEP, (width, length), 1.8), (top - 0.5, (width, length), 1.8), (top, (width - 0.8, length - 0.8), 1.5))
    housing("housing", txt, levels, "txt_black")
    # The face is a sheet of its own. Its edge, a millimetre inside the case, is a thin light line all round in photos 1 and 3. The
    # strip ends at the sheet: under it, it would shine through where a renderer cannot tell the two heights apart.
    outlines = [kit.rounded_rectangle((inset - width / 2, inset - length / 2), (width / 2 - inset, length / 2 - inset), 1.2) for inset in (0.95, 1.35)]
    face = top + 0.06
    kit.prism("face", txt, outlines[1], top - 0.5, face, "txt_black")
    strip("face_edge", txt, *outlines, face, "face_edge")
    _screen(txt, face)
    _txt_prints(txt, face)

    # ON/OFF: a button that glows blue, nearly white in the middle, with its light on the face round it (photos 1 and 3).
    power = (0.4, -34.5, face)
    for name, radius, height, colour in (("power_glow", 4.0, 0.03, "power_glow_far"), ("power_ring", 3.0, 0.05, "power_glow_near"), ("power_button", 2.3, 0.5, "power_blue"), ("power_core", 1.4, 0.55, "power_core")):
        discs(name, txt, [power], radius, height, colour, segments=28)

    sockets = [(x, y, face) for y in TXT_ROWS for x in TXT_SOCKETS_X]
    sockets += [(-21.5, -35.6, face), (21.55, -35.6, face), *((x, 36.2, face) for x in TXT_SOCKETS_X[2:])]
    rings("socket_contacts", txt, sockets, 1.7, 1.15, 0.3, "socket_gold", segments=18)
    # From the front one looks on the far wall of the gilt tube, lit, and past it into the dark (photo 3; photo 1 from steeper above).
    discs("socket_holes", txt, sockets, 1.15, 0.03, "socket_hole", segments=18)
    discs("socket_depths", txt, [(x, y - 0.2, z) for x, y, z in sockets], 0.92, 0.05, "hole_black", segments=14)
    kit.boxes("servo_headers", txt, [((-38.7, y - 1.4, face), (-30.6, y + 1.4, face + 0.04)) for y in TXT_SERVOS], "hole_black")
    kit.boxes("servo_pins", txt, [((x - 0.3, y - 0.3, face), (x + 0.3, y + 0.3, face + 0.4)) for y in TXT_SERVOS for x in (-37.2, -34.65, -32.1)], "solder_pad")

    half = width / 2
    # Ports on the edges: EXT1/EXT2 on the sides, USB1 and SD at the back. At the front the slots of the speaker right below the
    # step, and a notch in each foot (photo 3).
    kit.boxes(
        "ports",
        txt,
        [
            ((-half - 0.4, 19.0, 6.0), (-half + 1.2, 31.0, 12.0)),
            ((half - 1.2, 19.0, 6.0), (half + 0.4, 31.0, 12.0)),
            ((-6.0, half - 0.2, top - 4.0), (6.0, half + 0.3, top - 2.8)),
            ((USB1_X - 5.9, half - 1.2, 4.0), (USB1_X + 5.9, half + 0.3, 10.0)),
        ]
        + [((-10.0 + 3.6 * slot, -half + 0.9, TXT_STEP - 3.6), (-8.2 + 3.6 * slot, -half + 1.4, TXT_STEP - 0.2)) for slot in range(6)]
        + [((x - 5.0, -half - 0.12, 1.4), (x + 5.0, -half + 1.0, 4.6)) for x in (-30.0, 30.0)],
        "hole_black",
    )
    blocks("feet", txt, [((x - 9.0, min(y, y - side), 0.2), (x + 9.0, max(y, y - side), TXT_STEP - 1.6)) for x in (-30.0, 30.0) for side, y in ((-1.4, -half), (1.4, half))], "ft_black", 0.3)
    kit.box("usb1_port", txt, (USB1_X - 5.3, half - 1.1, 4.6), (USB1_X + 5.3, half + 0.4, 9.4), "steel")
    kit.cylinder("dc_jack", txt, (30.0, half - 1.0, 8.0), (30.0, half + 2.0, 8.0), 3.2, "connector", segments=16)

    _camera_cable(txt, (USB1_X, half, 7.0))


def _camera_cable(txt: bpy.types.Object, socket: Point) -> None:
    """The white USB cable of the TXT and the black extension it plugs into: under the cross strut, up beside the long
    strut, back to the warehouse, and in a ring on the tray to the back. Points: photos 1 and 3 and the frame at pan 20,
    tilt -59, cut with the tray; +-4. The black end runs on along the strut towards the camera station."""
    x, y, z = socket
    into = Matrix.Scale(1.0 / kit.MM, 4) @ txt.matrix_world.inverted() @ Matrix.Scale(kit.MM, 4)

    def here(points: Sequence[Point]) -> list[Point]:
        return [tuple(into @ Vector(point)) for point in points]

    lying = layout.BOARD_TOP + 2.0
    kit.box("usb_plug", txt, (x - 6.5, y, z - 3.5), (x + 6.5, y + 18.0, z + 3.5), "ft_dark_grey", bevel=1.0)
    kit.box("usb_sleeve", txt, (x - 5.0, y + 18.0, z - 3.2), (x + 5.0, y + 36.0, z + 3.2), "wire_white", bevel=1.0)
    white = [(x, y + 35.0, z), *here([(-69.0, -196.0, 70.0), (-85.0, -160.0, lying), (-95.0, -140.0, lying), (-88.0, -127.0, lying), (-75.0, -120.0, lying), (-63.0, -102.0, lying), (-61.0, -80.0, lying), (-60.5, -58.0, 68.0)])]
    kit.tube("usb_cable", txt, white, 1.9, "wire_white")
    corners = {
        "white_plug": ((-66.0, -56.0, 66.5), (-55.0, -33.0, 73.5), "wire_white"),
        "black_socket": ((-90.0, -44.5, 66.0), (-66.0, -32.5, 74.0), "connector"),
        "paper_flag": ((-104.0, -47.0, 70.0), (-92.0, -46.6, 81.0), "print_white"),
    }
    for name, (low, high, colour) in corners.items():
        kit.box(name, txt, *here([low, high]), colour, bevel=0.0 if name == "paper_flag" else 1.0)
    black = here([(-89.0, -38.5, 70.0), (-103.0, -44.0, 69.0), (-120.0, -57.0, lying), (-128.0, -76.0, lying), (-122.0, -95.0, lying), (-106.0, -109.0, lying), (-84.0, -114.0, lying), (-63.0, -109.0, lying), (-49.0, -94.0, lying), (-42.0, -70.0, lying), (-42.0, -30.0, lying), (-44.0, 60.0, lying), (-46.0, 120.0, lying)])
    kit.tube("camera_cable", txt, black, 1.8, "wire_black")


def _on_drawing(px: float, py: float) -> tuple[float, float]:
    """A pixel of the board drawing (occupancy plans p2) in the frame of a board."""
    return (px - DRAWING_MIDDLE[0]) * DRAWING_SCALE, (DRAWING_MIDDLE[1] - py) * DRAWING_SCALE


def _header(along: float, across: float, pins: int, surface: float) -> dict[str, list[Corners]]:
    """An open box header: four walls, the notch for the key of the plug, the window in each short end, and the pins."""
    half, top, floor = layout.header_length(pins) / 2, surface + layout.HEADER_HEIGHT, surface + 1.5
    low, high = across - 4.45, across + 4.45
    walls = [
        ((along - half, low, surface), (along + half, high, floor)),
        ((along - half, high - 1.2, surface), (along + half, high, top)),
        ((along - half, low, surface), (along - 2.2, low + 1.2, top)),
        ((along + 2.2, low, surface), (along + half, low + 1.2, top)),
        ((along - half, low, surface), (along - half + 1.5, high, top)),
        ((along + half - 1.5, low, surface), (along + half, high, top)),
    ]
    first = along - (pins / 2 - 1) * 1.27
    contacts = [
        ((first + 2.54 * pin - 0.32, across + side * 1.27 - 0.32, floor), (first + 2.54 * pin + 0.32, across + side * 1.27 + 0.32, top - 1.5))
        for pin in range(pins // 2)
        for side in (-1, 1)
    ]
    windows = [((along + side * half - 0.05, across - 1.5, surface + 2.6), (along + side * half + 0.05, across + 1.5, surface + 6.0)) for side in (-1, 1)]
    return {"connector": walls, "brass": contacts, "hole_black": windows}


def _opposite(y: float) -> float:
    """From the row of the PLC blocks to that of the valve blocks, which stand the other way round (photo 3)."""
    return 2.35 - y


def _terminal_block(first: float, valves: bool, levers: str, surface: float) -> dict[str, list[Corners]]:
    """Four poles of a push-in block from the drawing column `first` on: the smooth lid, a rib at the back of each pole, the
    lower lip with levers of the given colour, and the wire entries, which look out over the edge of the board."""
    (x0, _), (x1, _) = _on_drawing(first, 0.0), _on_drawing(first + 73.5, 0.0)
    middles = [_on_drawing(first + pole, 0.0)[0] for pole in POLES]

    def part(x: float, half: float, depths: tuple[float, float], z: tuple[float, float]) -> Corners:
        y_low, y_high = sorted(_opposite(y) if valves else y for y in depths)
        return (x - half, y_low, surface + z[0]), (x + half, y_high, surface + z[1])

    middle, half = (x0 + x1) / 2, (x1 - x0) / 2
    parts = {
        "terminal_black": [part(middle, half, LID, (0.0, TERMINAL_HEIGHT)), part(middle, half, (LIP[0] + 0.4, LIP[1]), (0.0, LIP_HEIGHT))]
        + [part(x, 1.15, RIBS, (0.0, TERMINAL_HEIGHT - 0.4)) for x in middles],
        "rubber": [part(x, 1.2, (LIP[1] + 0.5, LIP[1] - 0.05), (1.6, 4.8)) for x in middles],
    }
    # A fine seam between two poles runs over the lid (photo 2).
    parts["rubber"] += [part((left + right) / 2, 0.17, LID, (TERMINAL_HEIGHT - 0.5, TERMINAL_HEIGHT + 0.02)) for left, right in itertools.pairwise(middles)]
    parts[levers] = parts.get(levers, []) + [part(x, 1.5, (LIP[0] - 0.3, LIP[1] - 0.3), (LIP_HEIGHT - 0.4, LIP_HEIGHT + 1.1)) for x in middles]
    return parts


def _solder_joints(part: Footprint) -> list[Tile]:
    """The two pads of every place of a part."""
    reach, (along, across) = part.reach, (part.pad[0] / 2, part.pad[1] / 2)
    lying = [(x + side * reach, y, along, across) for x, y in itertools.starmap(_on_drawing, part.lying) for side in (-1, 1)]
    return lying + [(x, y + side * reach, across, along) for x, y in itertools.starmap(_on_drawing, part.standing) for side in (-1, 1)]


def _bodies(part: Footprint, fitted: Callable[[tuple[float, float]], bool], surface: float) -> list[Corners]:
    """The parts that are soldered in, at the places for which fitted says so."""
    long, wide, height = part.body[0] / 2, part.body[1] / 2, part.body[2]
    found = []
    for places, (half_w, half_d) in ((part.lying, (long, wide)), (part.standing, (wide, long))):
        for place in filter(fitted, places):
            x, y = _on_drawing(*place)
            found.append(((x - half_w, y - half_d, surface), (x + half_w, y + half_d, surface + height)))
    return found


def _bare_board(board: bpy.types.Object, low: float, high: float) -> None:
    """What all five have in common: the board with its screws, pads, vias and prints."""
    half_l, half_d = (side / 2 for side in layout.ADAPTER_BOARD_SIZE)
    kit.prism("pcb", board, kit.rounded_rectangle((-half_l, -half_d), (half_l, half_d), 2.0), low, high, "adapter_pcb")
    # The cut edge is bare glass fibre: a pale line in photos 1 and 2.
    kit.prism("pcb_edge", board, kit.rounded_rectangle((-half_l - 0.04, -half_d - 0.04), (half_l + 0.04, half_d + 0.04), 2.0), low + 0.1, high - 0.15, "pcb_edge")
    holes = [_on_drawing(*place) for place in SCREWS]
    discs("standoffs", board, [(x, y, 0.0) for x, y in holes], 2.9, low, "connector", segments=6)
    # No photo shows more of a screw than a glint, so they are bare metal and low.
    discs("screws", board, [(x, y, high) for x, y in holes], 1.4, 0.5, "steel", segments=12, top=1.1)

    pads = [pad for part in (RESISTOR, SMALL, CAPACITOR, DIODE, SUPPRESSOR, FUSE) for pad in _solder_joints(part)]
    pads += [(*_on_drawing(px, py), 0.5, 0.5) for px in TRIPLES_X for py in TRIPLES_Y]
    for px, py in DRIVERS:
        x, y = _on_drawing(px, py)
        pads += [(x + side * 2.7, y + 1.27 * (pin - 1.5), 0.75, 0.3) for side in (-1, 1) for pin in range(4)]
    for (px, py), half_w, half_d in (((48.0, 158.0), 2.0, 0.35), ((48.0, 166.0), 2.0, 0.35), ((48.0, 174.0), 2.0, 0.35), ((42.0, 125.0), 0.6, 1.1), ((54.0, 125.0), 0.6, 1.1), ((599.0, 226.0), 1.05, 2.7), ((645.0, 226.0), 1.05, 2.7), ((541.0, 165.0), 1.75, 1.0), ((586.0, 165.0), 1.75, 1.0)):
        pads.append((*_on_drawing(px, py), half_w, half_d))
    # A pad is larger here than on the drawing, by as much as its light spills over in the photos.
    solder("solder_pads", board, [(x, y, half_w + PAD_SPILL, half_d + PAD_SPILL) for x, y, half_w, half_d in pads], high, "solder_pad")

    # Hundreds of vias fill the green between the pads. They are flat and mirror the lamps: a glitter in photo 1, hardly there in
    # photo 3. Where they lie is a scatter, except for the two rows along the model headers.
    rng = random.Random(1)
    vias = [(px, py) for px in range(165, 546, 14) for py in (113.0, 158.0)]
    vias += [(rng.uniform(26.0, 656.0), rng.uniform(50.0, 478.0)) for _ in range(900)]
    tiles("vias", board, [(*_on_drawing(px, py), 0.33, 0.33) for px, py in vias], high + 0.03, "via_tin")

    words = [("PWM1", 184.7, 372.0), ("PWM2", 559.7, 397.0), ("BSO", 86.0, 402.0), ("SSC", 620.0, 262.0), ("FBS", 140.0, 402.0), ("VSG", 250.0, 402.0), ("HRL", 640.0, 402.0), ("+9V", 611.0, 160.0)]
    words += [(str(pole + 1), BLOCK_START + BLOCK_PITCH * (pole // 4) + POLES[pole % 4], 473.0) for pole in range(32)]
    lettering("board_prints", board, [(body, (*_on_drawing(px, py), high), 1.3 if body.isdigit() else 1.5, 0.0) for body, px, py in words], "print_white")
    label(board, "ST1", (*_on_drawing(305.0, 392.0), high), 1.6)
    outlines = [(*_on_drawing(px, py), 4.1, 2.9) for px, py in PWM_PLUGS]
    lines = [(x + side * half_w, y, 0.1, half_d) for x, y, half_w, half_d in outlines for side in (-1, 1)] + [(x, y + side * half_d, half_w, 0.1) for x, y, half_w, half_d in outlines for side in (-1, 1)]
    tiles("board_outlines", board, lines, high + 0.04, "terminal_grey")
    # The sticker with the square code (photos 1 and 3).
    x, y = _on_drawing(*STICKER)
    kit.box("smd_terminal", board, (x - 3.35, y - 3.25, high), (x + 3.35, y + 3.25, high + 0.1), "print_white")
    code = [(x + 0.3 * (column - 5.5), y + 0.3 * (row - 5.5), 0.15, 0.15) for column in range(12) for row in range(12) if column == 0 or row == 0 or rng.random() < 0.5]
    tiles("sticker_code", board, code, high + 0.13, "ribbon_print")


def build_board(board: bpy.types.Object, station: str) -> None:
    """One adapter board in its own frame."""
    high = layout.BOARD_PCB_TOP[station] - STANDS_ON[station]
    _bare_board(board, high - PCB, high)

    solids: dict[str, list[Corners]] = {}
    holes: list[Point] = []

    def put(parts: dict[str, list[Corners]]) -> None:
        for colour, corners in parts.items():
            solids.setdefault(colour, []).extend(corners)

    headers = [(layout.ST1_ALONG, layout.ST1_ACROSS, 34)]
    headers += [(along, layout.MODEL_HEADER_ACROSS, pins) for pins, along in zip(layout.MODEL_HEADER_PINS[station], layout.model_header_along(station))]
    for along, across, pins in headers:
        put(_header(along, across, pins, high))
    if len(headers) == 3:
        headers.append((THIRD_HEADER_ALONG, layout.MODEL_HEADER_ACROSS, 10))
    pads = [
        (along + 2.54 * (pin - (pins / 2 - 1) / 2), across + side * HEADER_PAD[0], HEADER_PAD[1], HEADER_PAD[2])
        for along, across, pins in headers
        for pin in range(pins // 2)
        for side in (-1, 1)
    ]

    for valves, fitted, places, rows in ((False, PLC_BLOCKS[station], 8, PLC_HOLE_ROWS), (True, range(VALVE_BLOCKS[station]), 2, VALVE_HOLE_ROWS)):
        for place in range(places):
            first = BLOCK_START + BLOCK_PITCH * place
            if place in fitted:
                put(_terminal_block(first, valves, "silicone" if station in PALE_LEVERS else "terminal_black", high))
            else:
                holes += [(*_on_drawing(first + pole, row), high) for pole in POLES for row in rows]
    bare = [(*_on_drawing(px + side, y), high) for place, px in enumerate(RELAY_X) if place not in RELAYS[station] for side, y in RELAY_PINS]
    if station == "SLD":
        bare += [(*_on_drawing(px + 12.7 * (pin - 1.5), py + side * 6.35), high) for px, py in PWM_PLUGS for pin in range(4) for side in (-1, 1)]
    else:
        put({"connector": [((x - 3.85, y - 2.6, high), (x + 3.85, y + 2.6, high + 9.5)) for x, y in itertools.starmap(_on_drawing, PWM_PLUGS)]})

    relays = [((x - RELAY_SIZE[0] / 2, y - RELAY_SIZE[1] / 2, high), (x + RELAY_SIZE[0] / 2, y + RELAY_SIZE[1] / 2, high + RELAY_SIZE[2])) for x, y in (_on_drawing(RELAY_X[place], RELAY_Y) for place in RELAYS[station])]

    def at_relay(place: tuple[float, float]) -> bool:
        """The small parts of a relay place are there where its relay is (press picture of the gripper board)."""
        return any(abs(place[0] - RELAY_X[relay]) < 30.0 and place[1] > 140.0 for relay in RELAYS[station])

    x, y = _on_drawing(48.0, 140.0)
    small = {"chip": [((x - 3.25, y - 3.0, high), (x + 3.25, y + 3.0, high + 2.3))], "wire_brown": _bodies(CAPACITOR, lambda place: bool(RELAYS[station]) or place in CAPACITORS_ON_ALL, high)}
    small["chip"] += _bodies(DIODE, lambda place: place in DIODES_ON_ALL or at_relay(place), high) + _bodies(RESISTOR, at_relay, high)
    small["chip"] += _bodies(SUPPRESSOR, lambda _: bool(RELAYS[station]), high)
    small["chip"] += [((x - 0.45, y - 0.8, high), (x + 0.45, y + 0.8, high + 0.7)) for x, y in (_on_drawing(px, sum(TRIPLES_Y) / 2) for px in TRIPLES_X[1::3])]
    fuses = _bodies(FUSE, lambda place: place in FUSE.lying[: FUSES[station]], high)
    small["chip"] += fuses
    # Photo 3: the top is a pale plate with a rim, the sides are black.
    small["fuse_case"] = [((x0 + 0.3, y0 + 0.3, z1), (x1 - 0.3, y1 - 0.3, z1 + 0.25)) for (x0, y0, _), (x1, y1, z1) in fuses]
    small["chip"] += [((x - 1.95, y - 2.45, high), (x + 1.95, y + 2.45, high + 1.6)) for x, y in itertools.starmap(_on_drawing, DRIVERS)]
    if station == "SSC":
        _txt_supply(board, high, relays)

    if relays:
        blocks("parts_chip", board, relays, "chip", 0.4)
    blocks("parts_terminal_black", board, solids.pop("terminal_black"), "terminal_black", 0.35)
    for colour, corners in solids.items():
        if corners:
            kit.boxes(f"parts_{colour}", board, corners, colour)
    for colour, corners in small.items():
        kit.boxes(f"smd_{colour}", board, corners, colour)
    solder("header_pads", board, pads, high, "solder_pad")
    rings("bare_holes", board, holes, 1.05, 0.5, 0.15, "solder_pad", segments=8)
    discs("bare_hole_grounds", board, holes, 0.5, 0.03, "led_off", segments=8)
    if bare:
        rings("bare_pins", board, bare, 1.1, 0.5, 0.12, "pad_gold", segments=8)
    if station != "SSC":
        # The places of the two posts of the supply are bare: square pads with a hole (photo 1, SLD).
        posts = [_on_drawing(px, py) for px, py, _ in POSTS]
        solder("post_pads", board, [(x, y, 2.4, 2.4) for x, y in posts], high, "solder_pad")
        discs("post_holes", board, [(x, y, high) for x, y in posts], 0.95, 0.5, "hole_black", segments=12)


def _txt_supply(board: bpy.types.Object, high: float, boxy: list[Corners]) -> None:
    """The 9 V supply of the TXT on the board of the sensor station: photo 2."""
    x, y = _on_drawing(*CHOKE)
    boxy += [((x - 5.0, y - 5.0, high), (x + 5.0, y + 5.0, high + 7.0))]
    x, y = _on_drawing(*REGULATOR)
    kit.box("regulator", board, (x - 4.0, y - 4.5, high), (x + 4.0, y + 4.5, high + 3.0), "terminal_grey", bevel=0.3)
    discs("can", board, [(*_on_drawing(*CAN), high)], 5.0, 10.0, "chip", segments=24)
    for index, (px, py, colour) in enumerate(POSTS):
        x, y = _on_drawing(px, py)
        kit.cylinder(f"supply_post_{index + 1}", board, (x, y, high), (x, y, high + 12.5), 0.8, "brass", segments=8)
        kit.box(f"supply_plug_{index + 1}", board, (x - 2.0, y - 2.1, high + 12.0), (x + 2.0, y + 2.1, high + 27.0), colour, bevel=0.6)


def build_adapter_boards(factory: bpy.types.Object) -> None:
    boards = kit.group("ADAPTER_BOARDS", factory, FROM_PHOTOS + "; layout from the adapter board drawing of the occupancy plans")
    for station in layout.BOARD_AT:
        board = kit.group(f"adapter_board_{station}", boards, FROM_PHOTOS, (*layout.BOARD_AT[station], STANDS_ON[station]), layout.BOARD_TURN[station])
        board["plc_header"] = layout.ST1_HEADER[station]
        build_board(board, station)


def _patch_plug(name: str, parent: bpy.types.Object, end: Point) -> None:
    """RJ45 plug with a ribbed boot in a port that looks to -X; end is where the cable leaves the boot, 32 mm in front
    of the port (layout: PI_LAN_CABLE, ROUTER_LAN_CABLE)."""
    x, y, z = end
    kit.cylinder(f"{name}_boot", parent, (x, y, z), (x + 16.0, y, z), 3.2, "router_white", segments=12, end_radius=4.8)
    kit.boxes(f"{name}_ribs", parent, [((x + 2.6 + 3.4 * rib, y - 3.9 - 0.5 * rib, z - 3.6 - 0.3 * rib), (x + 4.6 + 3.4 * rib, y + 3.9 + 0.5 * rib, z + 3.6 + 0.3 * rib)) for rib in range(4)], "router_white")
    kit.box(name, parent, (x + 15.0, y - 5.9, z - 4.2), (x + 32.5, y + 5.9, z + 4.2), "router_white", bevel=0.8)


def _upright_slab(
    name: str,
    parent: bpy.types.Object,
    width: float,
    height: float,
    y_low: float,
    y_high: float,
    radius: float,
    bevel: float,
    colour: str,
    foot: float = 0.0,
) -> bpy.types.Object:
    """A plate that stands on edge: rounded corners in XZ, its rims to front and back rounded by bevel."""
    outline = kit.rounded_rectangle((-width / 2, foot), (width / 2, foot + height), radius, steps=8)
    built = bmesh.new()
    front = built.faces.new([built.verts.new((x, y_low, z)) for x, z in outline])
    pulled = bmesh.ops.extrude_face_region(built, geom=[front])
    bmesh.ops.translate(built, vec=(0.0, y_high - y_low, 0.0), verts=[item for item in pulled["geom"] if isinstance(item, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(built, faces=built.faces[:])
    if bevel > 0.0:
        rims = [edge for edge in built.edges if abs(edge.verts[0].co.y - edge.verts[1].co.y) < 1e-6]
        bmesh.ops.bevel(built, geom=rims, offset=bevel, segments=3, affect="EDGES", profile=0.5)
    return kit.add(name, parent, kit.from_bmesh(name, built, smooth=True), colour)


# Where the power cable leaves the router: at the lower edge near the -X side (photos 1 and 3 show it come out below the
# front). +-5.
ROUTER_POWER = (layout.ROUTER_AT[0] - 21.0, layout.ROUTER_AT[1], layout.ROUTER_AT[2])


def _router_holder(router: bpy.types.Object) -> None:
    """The router leans with its right side on a red plate, 15 x 60 mm, on a column of black building blocks (upper corners
    in photos 1 and 3: x -162.7, y 187.4 to 202.4, z 173.6, gaps up to 1.0). The stack of grey cables passes behind it."""
    side, front, top, foot = ROUTER_SIZE[0] / 2, -1.6, 57.6, layout.STATION_PLATE_TOP - layout.ROUTER_AT[2]
    left = side + 2.8
    kit.boxes("holder_plate", router, [((side, front, top - 60.0), (left - 0.1, front + 15.0, top))], "ft_red")
    # A block of the fischertechnik system: 15 mm square, 30 long, on each side a groove, 4 wide at its mouth and 6 inside,
    # and one more across its end.
    face = [(0.0, 0.0), (5.5, 0.0), (5.5, 1.2), (4.5, 1.8), (4.5, 3.6), (10.5, 3.6), (10.5, 1.8), (9.5, 1.2), (9.5, 0.0)]
    cheek = [*face, (15.0, 0.0), (15.0, 5.5), (0.0, 5.5)]
    block = [*face, *((15.0 - y, x) for x, y in face), *((15.0 - x, 15.0 - y) for x, y in face), *((y, 15.0 - x) for x, y in face)]
    levels = [top - 3.6, top - 30.0, top - 60.0, top - 90.0, foot]
    for index, (high, low) in enumerate(itertools.pairwise(levels)):
        kit.prism("holder_girder" if index == 0 else f"holder_girder_{index + 1}", router, [(left + x, front + y) for x, y in block], low + 0.15, high - (0.15 if index else 0.0), "ft_black_girder")
    for index, outline in enumerate((cheek, [(15.0 - x, 15.0 - y) for x, y in cheek])):
        kit.prism(f"holder_girder_end_{index + 1}", router, [(left + x, front + y) for x, y in outline], top - 3.6, top, "ft_black_girder")


def build_router(factory: bpy.types.Object) -> None:
    router = kit.group("ROUTER", factory, FROM_DATA_SHEET + "; TP-Link TL-WR902AC, 74 x 67 x 22 mm; position measured in photos 1, 2, 3", layout.ROUTER_AT)
    width, depth, height = ROUTER_SIZE
    _upright_slab("housing", router, width, height, -depth / 2, depth / 2, 9.0, 0.9, "router_white")
    # The front is a dark mirror up to a white rim that shows as a light line at the right and below (photos 1 and 3, 1.5 to 2 mm).
    _upright_slab("front", router, width - 3.4, height - 3.4, -depth / 2 - 0.12, -depth / 2 + 1.0, 7.4, 0.0, "router_front", foot=1.7)
    face = -depth / 2 - 0.17
    led_x = ROUTER_LED_X - width / 2
    # Three of the four LEDs are lit (photos 1 and 3): dark green drops, whitish in the middle. Below them two dark lines, the
    # lower one the WPS button.
    _flames("leds", router, [(led_x, face, height - down) for down in ROUTER_LED_DOWN[:3]], (1.4, 2.5), 0.0, "led_lime")
    _flames("led_cores", router, [(led_x, face, height - down) for down in ROUTER_LED_DOWN[:3]], (0.6, 1.4), 0.05, "led_lime_core")
    kit.boxes("wps_button", router, [((led_x - half, face, height - low), (led_x + half, face + 0.4, height - high)) for half, high, low in ((0.22, 34.5, 39.5), (0.5, 41.0, 53.0))], "rubber")
    # On the -X side the mode switch in its recess, the print beside it, and the port at the lower end (photo 2).
    side = -width / 2
    kit.boxes("mode_switch", router, [((side - 0.15, -1.0, height - 24.6), (side + 0.5, 5.0, height - 19.2))], "terminal_grey")
    kit.boxes("mode_switch_knob", router, [((side - 0.7, 0.2, height - 23.1), (side + 0.5, 3.8, height - 20.7))], "router_white")
    kit.boxes("print", router, [((side - 0.05, y0, height - down), (side + 0.1, y1, height - down + 0.35)) for down, y0, y1 in ((20.1, -8.2, -2.0), (21.6, -8.6, -2.0), (23.1, -7.4, -2.0), (17.4, -0.4, 4.6), (16.4, 0.6, 4.6))], "terminal_grey")
    # The type plate on top, cut with that face in photos 1 and 2 (+-2): two long lines of small print and a short one behind them.
    # What they say is made up.
    for index, (body, y, long) in enumerate((("AC750 Wireless Travel Router  TL-WR902AC", -0.6, 32.0), ("Power 5V 2A   SSID and key on the lower side", 1.5, 31.0), ("Default access  tplinkwifi.net", 4.2, 22.0))):
        widen(label(router, body, (20.0, y, height), 1.4, colour="print_black", bold=0.05, name=f"type_plate_{index + 1}", align="RIGHT"), long)
    port_y, port_z = layout.ROUTER_LAN_CABLE[1] - layout.ROUTER_AT[1], layout.ROUTER_LAN_CABLE[2] - layout.ROUTER_AT[2]
    kit.boxes("lan_port", router, [((side - 0.15, port_y - 7.0, port_z - 6.0), (side + 0.5, port_y + 7.0, port_z + 8.0))], "terminal")
    kit.boxes("lan_port_hole", router, [((side - 0.25, port_y - 6.0, port_z - 5.0), (side + 0.5, port_y + 6.0, port_z + 6.0))], "rubber")
    kit.boxes("lan_led", router, [((side - 0.3, port_y - 5.5, port_z + 6.2), (side + 0.4, port_y - 3.0, port_z + 7.6))], "led_lime")
    _patch_plug("lan_plug", router, tuple(Vector(layout.ROUTER_LAN_CABLE) - Vector(layout.ROUTER_AT)))
    power = Vector(ROUTER_POWER) - Vector(layout.ROUTER_AT)
    kit.box("usb_plug", router, power + Vector((-4.5, -3.2, -15.0)), power + Vector((4.5, 3.2, 0.3)), "wire_white", bevel=1.0)
    _router_holder(router)


def _flames(name: str, parent: bpy.types.Object, middles: Sequence[Point], half: tuple[float, float], out: float, colour: str) -> bpy.types.Object:
    """Flat ellipses that look to -Y: the windows of small lamps."""
    built = bmesh.new()
    for x, y, z in middles:
        built.faces.new([built.verts.new((x + half[0] * math.cos(angle), y - out, z + half[1] * math.sin(angle))) for angle in (2 * math.pi * step / 16 for step in range(16))])
    return kit.add(name, parent, kit.from_bmesh(name, built), colour)


def build_gateway(factory: bpy.types.Object) -> None:
    gateway = kit.group("IOT_GATEWAY", factory, FROM_DATA_SHEET + "; Raspberry Pi 4B in a HighPi Pro case; position measured in photos 1, 2", layout.PI_AT)
    length, depth, height = PI_SIZE
    lid = height - PI_LID
    foot, waist = (length - 2.0, depth - 2.0), (length - 0.4, depth - 0.4)
    neck = (length - 1.0, depth - 1.0)
    case = (
        (0.0, (length - 14.0, depth - 14.0), 1.0),
        (PI_FEET, (length - 14.0, depth - 14.0), 1.0),
        (PI_FEET, foot, PI_CORNER),
        (lid - 0.35, waist, PI_CORNER),
        (lid - 0.35, neck, PI_CORNER),
        (lid, neck, PI_CORNER),
    )
    cover = (
        (lid, (length, depth), PI_CORNER),
        (height - 0.9, (length, depth), PI_CORNER),
        (height - 0.3, (length - 0.5, depth - 0.5), PI_CORNER - 0.25),
        (height, (length - 1.8, depth - 1.8), PI_CORNER - 0.9),
        # A second ring in the plane of the lid keeps the shading of the round edge out of it.
        (height, (length - 3.0, depth - 3.0), PI_CORNER - 1.5),
    )
    # Photo 2: the walls are smooth and mirror the room, the lid is grained and satin.
    walls = housing("pi_case", gateway, case, "ft_dark_grey")
    housing("pi_lid", walls, cover, "pi_plastic")

    def wall(up: float) -> float:
        """How far the end wall stands out at a height above the underside of the case: it leans."""
        return (foot[0] + (waist[0] - foot[0]) * up / (lid - PI_FEET)) / 2

    # The end with the ports looks to -X. Places on the drawing: from the left edge seen from there, and up from the
    # underside of the case.
    def opening(left: float, right: float, bottom: float, top: float, out: float) -> Corners:
        return (-wall(top) - out, depth / 2 - right, PI_FEET + bottom), (-wall(top) + 1.5, depth / 2 - left, PI_FEET + top)

    # Two arches of hexagons above the ports.
    vents = [(16.9 + 4.15 * step, 27.7 + 2.35 * rise) for step, rise in ((0, 0), (1, 1), (2, 0), (2, 2), (3, 1), (4, 0), (5, 1), (6, 0), (6, 2), (7, 1), (8, 0))]
    for index, (across, up) in enumerate(vents):
        y, z = depth / 2 - across, PI_FEET + up
        kit.cylinder(f"vent_{index + 1}", gateway, (-wall(up) - 0.08, y, z), (-wall(up) + 0.8, y, z), 1.95, "hole_black", segments=6)
    stacks = ((5.5, 20.8, "chip"), (23.5, 38.8, "ft_blue"))
    rises = (8.2, 16.0)
    kit.boxes("usb_frames", gateway, [opening(left, right, 7.1, 23.3, 0.1) for left, right, _ in stacks] + [opening(41.6, 58.2, 6.5, 20.5, 0.1)], "steel")
    kit.boxes("usb_sockets", gateway, [opening(left + 0.5, right - 0.3, level - 0.7, level + 6.6, 0.2) for left, right, _ in stacks for level in rises] + [opening(42.0, 57.8, 7.0, 20.0, 0.2)], "hole_black")
    # Photo 2: a socket is a coloured tongue with bright contacts above a pale sill.
    kit.boxes("usb_sills", gateway, [opening(left + 1.6, right - 1.2, level, level + 1.7, 0.4) for left, right, _ in stacks for level in rises], "fuse_case")
    for left, right, colour in stacks:
        kit.boxes(f"usb_tongues_{colour}", gateway, [opening(left + 2.0, right - 2.0, level + 3.6, level + 5.4, 0.4) for level in rises], colour)
        kit.boxes(f"usb_contacts_{colour}", gateway, [opening(left + at, left + at + 1.5, level + 3.0, level + 3.8, 0.5) for level in rises for at in (4.6, 9.2)], "solder_pad")
    kit.boxes("ethernet_led", gateway, [opening(56.6, 58.0, 8.0, 10.0, 0.3)], "led_yellow")

    # The long side to the front: a slot under the lid and the two halves of the clip below it (photo 2). The other long
    # side has the wide opening of the drawing, the far end a grid for the fan.
    kit.boxes("side_slot", gateway, [((-26.0, -depth / 2 + 0.05, lid - 3.4), (25.0, -depth / 2 + 1.5, lid - 0.9))], "hole_black")
    kit.boxes("side_grooves", gateway, [((x - 0.25, -depth / 2 + 0.45, 6.0), (x + 0.25, -depth / 2 + 1.5, 25.0)) for x in (-17.0, -3.0)], "hole_black")
    kit.boxes("side_window", gateway, [((-25.5, depth / 2 - 1.5, height - 21.5), (25.5, depth / 2 - 0.25, height - 5.1))], "hole_black")

    at = Vector(layout.PI_AT)
    lan = Vector(layout.PI_LAN_CABLE) - at
    _patch_plug("lan_plug", gateway, tuple(lan))
    # Photo 2: a red latch looks out round the root of this plug.
    kit.box("lan_plug_latch", gateway, lan + Vector((29.2, -6.1, -4.0)), lan + Vector((32.4, 6.1, 4.9)), "ft_red", bevel=0.3)
    # The Pi powers the router: a near-white plug in the lower USB 3 socket (photo 2). The start of the cable is matched
    # between photos 1 and 2; from the plate of the warehouse on it is hidden, up to the router.
    face = -wall(10.0)
    plug_y, plug_z = depth / 2 - 31.2, PI_FEET + 11.2
    kit.box("usb_plug", gateway, (face - 25.0, plug_y - 6.0, plug_z - 3.4), (face + 0.5, plug_y + 6.0, plug_z + 3.4), "router_white", bevel=1.0)
    lying = layout.STATION_PLATE_TOP + 1.9
    end = Vector(ROUTER_POWER)
    route = [(-414.0, 302.0, 80.0), (-406.0, 290.0, 77.0), (-394.0, 284.0, 74.0), (-376.0, 272.0, lying), (-340.0, 252.0, lying), (-290.0, 226.0, lying), (-246.0, 194.0, 77.0), end + Vector((-4.0, -2.0, -27.0)), end + Vector((0.0, 0.0, -14.0))]
    kit.tube("usb_cable", gateway, [(face - 24.0, plug_y, plug_z)] + [tuple(Vector(point) - at) for point in route], 1.9, "wire_white")


def build(factory: bpy.types.Object) -> None:
    build_txt(factory)
    build_gateway(factory)
    build_router(factory)
    build_adapter_boards(factory)
