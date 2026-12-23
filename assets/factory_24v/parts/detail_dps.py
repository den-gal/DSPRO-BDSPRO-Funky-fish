"""DPS_DETAIL: small things on the delivery and pickup station that the 9 V CAD lacks.

The NFC sticker on the red cover of the NFC reader (photos 1 and 3), the "24V" print on the lamp of the input bay and the light
of that lamp on the red bricks (photos 1 and 3), the gold mirrors over the colour sensor, and the marks on the ends of the
bricks that stand upright. Coordinates are in the frame of the factory, measured on the CAD nodes named next to them.
Bricks that stand elsewhere than in the CAD are in stations/dps.py.
"""

import math
from collections.abc import Sequence
from itertools import pairwise

import bmesh
import bpy
import kit

# Top face of the red NFC cover, CAD node DPSBTSmartController: x[136.2,196.2] y[-343.4,-283.4], Z 115.6.
NFC_COVER_TOP = 115.6
# Corners of the sticker in photo 3, cut with that height: x 151.8 .. 181.0, y -330.1 .. -321.2, +-0.5.
STICKER_LOW, STICKER_HIGH = (151.8, -330.1), (181.0, -321.2)
STICKER_CORNER = 1.8
STICKER_THICKNESS = 0.15
# Photo 3, 41 px of a 14-fold enlargement per mm: a pale rim round a silver field. The print looks like chrome, white in its
# upper half and dark in its lower half, with a thin dark outline.
STICKER_RIM = 0.45
NFC_LETTER_HEIGHT, NFC_WIDTH = 5.0, 14.6
NFC_BOLD, OUTLINE = 0.12, 0.1
# Three arcs on either side, inner to outer: radius, width, half angle. Their hub lies this far beside the centre.
ARCS = ((2.7, 0.8, 50.0), (4.3, 1.15, 38.0), (6.1, 1.4, 30.0))
ARC_HUB_FROM_CENTRE = 6.1

# The input bay leans back by 15 degrees in the CAD, with its lamp (node DPSLightBarriersLED). In the frame of the bay, whose
# origin is the middle of the lamp, the front of the lamp is at y -7.5 and its top at z 7.5.
BAY_AT, BAY_TILT_DEG, BAY_FRONT, BAY_TOP = (0.0, -327.96, 107.41), -15.0, -7.5, 7.5
# "24V" on that front, read from top to bottom: x 21.7 to 26.4 and 10.1 long in photo 3, +-0.4.
LAMP_PRINT_X, LAMP_PRINT_LENGTH, LAMP_PRINT_HEIGHT = 24.05, 10.1, 4.6
# Light comes out between lamp and cap, bright in the upper half (photo 3): x, half width, from z to z, colour.
LAMP_LEAK = ((28.2, 0.18, 0.8, 6.2, "lamp_white_hot"), (28.3, 0.07, -5.2, 0.8, "plc_print"))
# Its sockets go through it: silver rings on the top (photos 1 and 3, +-0.2). Middles, outer and inner radius.
LAMP_SOCKETS, SOCKET_RADII = ((25.2, -5.0), (25.2, 5.0)), (1.45, 0.65)
# A green plug hangs in the lower end of a socket of the sensor, and its two leads go down and round (photo 3, plug +-0.5; the lowest point
# of the leads in photos 1 and 3, gap 0.1). Plug in the frame of the bay, leads in that of the factory.
SENSOR_PLUG = ((80.7, -7.4, -18.7), (85.3, 0.4, -7.5))
# On top of that sensor a square hole between the two sockets (photos 1 and 3); the CAD has a slot at the edge there, which is closed.
SENSOR_HOLE, SENSOR_SLOT = ((80.4, -1.3, 7.45), (82.8, 1.5, 7.53)), ((78.72, -1.9, 6.5), (80.2, 1.9, 7.51))
SENSOR_LEAD = ((83.0, -337.0, 91.0), (85.6, -335.4, 86.0), (84.4, -333.4, 80.6), (80.3, -335.4, 77.2), (77.9, -336.8, 75.3), (77.6, -335.4, 76.6), (78.4, -332.0, 84.0), (79.0, -327.0, 92.0))
# The cap opposite the lamp mirrors it in a bright ring round its hole (photo 1): front of the cap, inner and outer radius.
CAP_RING = (69.2, 3.1, 4.5)

# Over the colour sensor two bent mirrors of old gold face each other: gutters round an axis along Y, below their red plates. Lowest
# point of the back one in photos 1 and 3 (113.4, -310.8, 108.7), its corners (106, -308.9, 113): +-0.5.
MIRROR_X, MIRROR_AXIS, MIRROR_RADIUS, MIRROR_Y = (106.3, 121.1), (113.7, 117.4), 8.7, ((-307.6, -310.8), (-316.4, -319.4))

# Upper ends of the bricks that stand upright: middle, height, and whether the groove across them runs along X. The mould left them
# rougher than the sides: light grey in photos 1 and 3, with a round mark in each corner (radius 1.9, +-0.2).
BRICK_ENDS = ((98.7, -336.0, 115.6, True), (98.7, -291.0, 115.6, True), (3.6, -336.0, 85.6, False), (3.6, -291.0, 85.6, False))
MARK_AT, MARK_RADIUS, MARK_LINE = 5.0, 1.85, 0.5
# Red pins in the grooves of the last two, which hold the TXT: middle and radius (photo 3, +-0.4). Only the two prongs of their split end
# catch the light: from .. to along X and Y, from the middle.
PINS, PIN_RADIUS, PRONG = ((-1.8, -336.0), (-1.8, -291.0)), 1.95, ((-1.9, 0.3), (0.45, 1.45))
# One of the two strips of such an end, as the CAD has the brick: the groove across it and the one in its side, whose round bottom has a
# radius of 2 and its middle 2.1 inside the edge.
STRIP_FROM, STRIP_TO, SIDE_MOUTH, SIDE_IN, SIDE_RADIUS = 2.0, 7.45, 1.5, 2.1, 2.0


def _arc(hub: tuple[float, float], side: float, radius: float, width: float, angles_deg: tuple[float, float]) -> list[tuple[float, float]]:
    """Outline of a piece of a ring that opens to the side of the hub; angle 0 points away from the lettering."""
    turn = [math.radians(angles_deg[0] + (angles_deg[1] - angles_deg[0]) * step / 8) for step in range(9)]
    if side < 0:
        turn.reverse()

    def ring(reach: float) -> list[tuple[float, float]]:
        return [(hub[0] + side * reach * math.cos(angle), hub[1] + reach * math.sin(angle)) for angle in turn]

    return ring(radius + width / 2) + ring(radius - width / 2)[::-1]


def _upper_part(letters: bpy.types.Object, share: float) -> None:
    """Keep the upper part of the letters, given as its share of their height."""
    cut = bmesh.new()
    cut.from_mesh(letters.data)
    low, high = (pick(vertex.co.y for vertex in cut.verts) for pick in (min, max))
    bmesh.ops.bisect_plane(cut, geom=cut.verts[:] + cut.edges[:] + cut.faces[:], plane_co=(0.0, high - share * (high - low), 0.0), plane_no=(0.0, 1.0, 0.0), clear_inner=True)
    cut.to_mesh(letters.data)
    cut.free()


def nfc_sticker(parent: bpy.types.Object) -> None:
    (x_low, y_low), (x_high, y_high) = STICKER_LOW, STICKER_HIGH
    top = NFC_COVER_TOP + STICKER_THICKNESS
    kit.prism("nfc_sticker", parent, kit.rounded_rectangle(STICKER_LOW, STICKER_HIGH, STICKER_CORNER), NFC_COVER_TOP, top, "print_white")
    field = kit.rounded_rectangle((x_low + STICKER_RIM, y_low + STICKER_RIM), (x_high - STICKER_RIM, y_high - STICKER_RIM), STICKER_CORNER - STICKER_RIM)
    kit.prism("nfc_field", parent, field, NFC_COVER_TOP, top + 0.02, "print_silver")
    centre_x, centre_y = (x_low + x_high) / 2, (y_low + y_high) / 2
    # From the outline to the white upper half, each a little above the one before: colour, weight of the strokes, and how much
    # of the letters it covers from above.
    layers = (("print_mid", NFC_BOLD + OUTLINE, 1.0), ("print_shade", NFC_BOLD, 1.0), ("print_mid", NFC_BOLD, 0.6), ("print_bright", NFC_BOLD, 0.5))
    for index, (colour, bold, share) in enumerate(layers):
        letters = kit.text(f"nfc_lettering_{index}", parent, "NFC", (centre_x, centre_y, top + 0.04 + 0.03 * index), NFC_LETTER_HEIGHT, colour, depth=0.0, bold=bold, resolution=6)
        along = [vertex.co.x / kit.MM for vertex in letters.data.vertices]
        letters.scale.x = (NFC_WIDTH + 2 * (bold - NFC_BOLD)) / (max(along) - min(along))
        if share < 1.0:
            _upper_part(letters, share)
    for side, word in ((-1.0, "left"), (1.0, "right")):
        hub = (centre_x + side * ARC_HUB_FROM_CENTRE, centre_y)
        for index, (radius, width, reach) in enumerate(ARCS):
            kit.prism(f"nfc_wave_{word}_{index}", parent, _arc(hub, side, radius, width, (0.0, reach)), top, top + 0.08, "print_bright")
            kit.prism(f"nfc_wave_{word}_{index}_shade", parent, _arc(hub, side, radius, width, (-reach, 0.0)), top, top + 0.06, "print_shade")


def _sheet(built: bmesh.types.BMesh, rows: Sequence[Sequence[tuple[float, float, float]]]) -> None:
    """Faces between rows of equally many points."""
    corners = [[built.verts.new(point) for point in row] for row in rows]
    for row, above in pairwise(corners):
        for index in range(len(row) - 1):
            built.faces.new((row[index], row[index + 1], above[index + 1], above[index]))


def input_lamp(parent: bpy.types.Object) -> None:
    """The print on the lamp of the input bay and its light."""
    bay = kit.group("input_bay", parent, kit.FROM_PHOTOS, BAY_AT)
    bay.rotation_euler.x = math.radians(BAY_TILT_DEG)
    # Standing on the front, turned a quarter so it reads downwards as on the real lamp.
    letters = kit.text("input_lamp_24v", bay, "24V", (LAMP_PRINT_X, BAY_FRONT - 0.05, 0.0), LAMP_PRINT_HEIGHT, "plc_print", turn_deg=(90.0, 90.0, 0.0), depth=0.1)
    along = [vertex.co.x / kit.MM for vertex in letters.data.vertices]
    letters.scale.x = LAMP_PRINT_LENGTH / (max(along) - min(along))
    for index, (x, half, low, high, colour) in enumerate(LAMP_LEAK):
        kit.box(f"input_lamp_leak_{index + 1}", bay, (x - half, BAY_FRONT - 0.05, low), (x + half, BAY_FRONT + 0.3, high), colour)
    # The real light stands in a gap: photo 3 looks straight into it, photo 1 from the side sees none. Two thin black edges hide it there.
    x, half, low, high, _ = LAMP_LEAK[0]
    kit.boxes("input_lamp_leak_edges", bay, [((edge - 0.05, BAY_FRONT - 0.8, low), (edge + 0.05, BAY_FRONT + 0.3, high)) for edge in (x - half - 0.05, x + half + 0.05)], "ft_black")
    for index, (x, y) in enumerate(LAMP_SOCKETS):
        for part, radius, up, colour in (("", SOCKET_RADII[0], 0.05, "plc_label"), ("_hole", SOCKET_RADII[1], 0.08, "hole_black")):
            kit.cylinder(f"input_lamp_socket_{index + 1}{part}", bay, (x, y, BAY_TOP - 0.3), (x, y, BAY_TOP + up), radius, colour, segments=16)
    kit.box("input_sensor_plug", bay, *SENSOR_PLUG, "plug_green", bevel=0.4)
    kit.box("input_sensor_slot", bay, *SENSOR_SLOT, "ft_yellow")
    kit.box("input_sensor_hole", bay, *SENSOR_HOLE, "belt_cord")
    built, (x, *radii) = bmesh.new(), CAP_RING
    _sheet(built, [[(x - 0.08, radius * math.cos(turn), radius * math.sin(turn)) for turn in (2 * math.pi * step / 24 for step in range(25))] for radius in radii])
    kit.add("input_sensor_ring", bay, kit.from_bmesh("input_sensor_ring", built), "solder_pad")
    kit.tube("input_sensor_lead", parent, SENSOR_LEAD, 0.75, "coded_grey")


def sensor_mirrors(parent: bpy.types.Object) -> None:
    built = bmesh.new()
    (low, high), (axis_x, axis_z) = MIRROR_X, MIRROR_AXIS
    along = [low + (high - low) * step / 14 for step in range(15)]
    for ends in MIRROR_Y:
        _sheet(built, [[(x, y, axis_z - math.sqrt(MIRROR_RADIUS**2 - (x - axis_x) ** 2)) for x in along] for y in sorted(ends)])
    kit.add("sensor_mirrors", parent, kit.from_bmesh("sensor_mirrors", built, smooth=True), "sensor_mirror")


def brick_ends(parent: bpy.types.Object) -> None:
    ends, marks = bmesh.new(), bmesh.new()
    turn = [2 * math.pi * step / 16 for step in range(17)]
    # Round the bottom of the groove in the side, from one edge of its mouth to the other.
    half = math.asin(SIDE_MOUTH / SIDE_RADIUS)
    bottom = [(SIDE_RADIUS * math.sin(angle), STRIP_TO - SIDE_IN + SIDE_RADIUS * math.cos(angle)) for angle in (half + (2 * math.pi - 2 * half) * step / 12 for step in range(13))]
    strip = [(-STRIP_TO, STRIP_FROM), (STRIP_TO, STRIP_FROM), (STRIP_TO, STRIP_TO), (SIDE_MOUTH, STRIP_TO), *bottom, (-SIDE_MOUTH, STRIP_TO), (-STRIP_TO, STRIP_TO)]
    for x, y, z, along_x in BRICK_ENDS:
        for side in (1.0, -1.0):
            points = [(side * u, side * v) if along_x else (side * v, -side * u) for u, v in strip]
            ends.faces.new([ends.verts.new((x + u, y + v, z + 0.03)) for u, v in points])
        for mark_x, mark_y in ((x + side * MARK_AT, y + way * MARK_AT) for side in (-1, 1) for way in (-1, 1)):
            _sheet(marks, [[(mark_x + radius * math.cos(angle), mark_y + radius * math.sin(angle), z + 0.06) for angle in turn] for radius in (MARK_RADIUS, MARK_RADIUS - MARK_LINE)])
    kit.add("brick_ends", parent, kit.from_bmesh("brick_ends", ends), "brick_end")
    kit.add("brick_marks", parent, kit.from_bmesh("brick_marks", marks), "rubber")
    top, low = BRICK_ENDS[-1][2] + 0.05, 71.0
    for index, (x, y) in enumerate(PINS):
        kit.cylinder(f"txt_pin_{index + 1}", parent, (x, y, low), (x, y, top), PIN_RADIUS, "belt_cord", segments=20)
        (start, stop), (inner, outer) = PRONG
        kit.boxes(f"txt_pin_prongs_{index + 1}", parent, [((x + start, y + min(side * inner, side * outer), top - 0.3), (x + stop, y + max(side * inner, side * outer), top + 0.05)) for side in (-1, 1)], "ft_red")


def build(factory: bpy.types.Object) -> None:
    detail = kit.group(
        "DPS_DETAIL",
        factory,
        "what the 9 V CAD lacks: NFC sticker, '24V' print, light of the input lamp, mirrors of the colour sensor; "
        "seated on the CAD nodes DPSBTSmartController and DPSLightBarriersLED; sizes from photos 01 and 03",
    )
    nfc_sticker(detail)
    input_lamp(detail)
    sensor_mirrors(detail)
    brick_ends(detail)
