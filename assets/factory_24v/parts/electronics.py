"""What is electronic and not a station: TXT controller, IoT gateway, router, adapter boards."""

import math
import random
from typing import Sequence

import bmesh
import bpy
from mathutils import Vector

import kit
import layout
from kit import FROM_DATA_SHEET, FROM_PHOTOS, Point

# --- Adapter boards ----------------------------------------------------------------------------------------------
# One "adapter board 24V" per station with PLC I/O. Everything on it is placed from the drawing on occupancy plans p2:
# 675 x 460 px for the board, 0.19 mm per pixel (the 34-pin header is 270 px, 50.8 mm). Frame of a board: X along the
# long edge from terminal 1, +Y to the model headers, Z = 0 at the surface below.
PCB = layout.ADAPTER_PCB
DRAWING_SCALE, DRAWING_MIDDLE = 0.19, (621.5, 750.0)
# What a board stands on: the tray, or the plate of its station (photo 3 for SLD, photo 1 for MPO).
STANDS_ON = {"HBW": layout.BOARD_TOP, "SSC": layout.BOARD_TOP, "MPO": layout.STATION_PLATE_TOP, "VGR": layout.BOARD_TOP, "SLD": layout.STATION_PLATE_TOP}
# Relay places that are filled (table on occupancy plans p3); the others are bare pads.
RELAYS = {"HBW": range(8), "SSC": range(2, 6), "MPO": (0, 1, 4, 5, 6, 7), "VGR": range(6), "SLD": ()}
RELAY_PX = (450.0, 507.0, 601.0, 658.0, 715.0, 773.0, 867.0, 923.0)
# Miniature power relays, 10 x 15 on the drawing; the height is that of the header beside them in photo 2 (+-1).
RELAY_SIZE = (10.0, 15.2, 10.5)
# 4-pole blocks for the valves (table on p3; one block for the single valve of VGR is an estimate).
VALVE_BLOCKS = {"HBW": 0, "SSC": 0, "MPO": 2, "VGR": 1, "SLD": 2}
# PLC terminals: seven 4-pole blocks from terminal 1 on. Photo 2: 108 mm on SSC and 105 mm on HBW, 9 mm high; the
# frame of VGR shows the same bare end. The drawing has eight.
TERMINAL_BLOCKS, TERMINAL_PITCH = 7, 3.81
TERMINAL_DEPTH, TERMINAL_HEIGHT = 14.0, 9.0

# --- Controllers -------------------------------------------------------------------------------------------------
# TXT 4.0: 90 x 90 x 17.5 mm (operating manual p30); face from the connection drawing of the manual (p3).
TXT_SIZE = (90.0, 90.0, 17.5)
TXT_SCREEN = (36.0, 48.5)
TXT_ROW_PITCH = 7.4
# USB1 lies a quarter of the width from the left side (photo 1; the manual draws it 6 mm nearer to the middle).
USB1_X = -22.3
# TP-Link TL-WR902AC: 67 wide, 74 high, 22 deep (tp-link.com). LEDs from the front view of its 2022 guide.
ROUTER_SIZE = (67.0, 22.0, 74.0)
ROUTER_LED_X, ROUTER_LED_DOWN = 58.4, (18.9, 25.2, 31.5, 37.8)
# HighPi Pro case for the Raspberry Pi 4 (HiPi Industries, "HighPi Pro 3/4 Case Dimensions", sheet 1): outside at the
# lid, 41.45 with the feet; the walls lean in by 1 mm down to the foot. Openings read off the same drawing.
PI_SIZE = (106.5, 67.0, 41.45)
PI_FEET, PI_LID, PI_CORNER = 1.45, 2.4, 3.6


def boxes(name: str, parent: bpy.types.Object, corners: Sequence[tuple[Point, Point]], colour: str) -> bpy.types.Object:
    """Many small boxes as one mesh; a node per solder pad would bloat the glTF."""
    built = bmesh.new()
    for low, high in corners:
        made = bmesh.ops.create_cube(built, size=1.0)["verts"]
        bmesh.ops.scale(built, vec=Vector(high) - Vector(low), verts=made)
        bmesh.ops.translate(built, vec=(Vector(low) + Vector(high)) / 2, verts=made)
    return kit.add(name, parent, kit.from_bmesh(name, built), colour)


def discs(
    name: str,
    parent: bpy.types.Object,
    centres: Sequence[Point],
    radius: float,
    height: float,
    colour: str,
    segments: int = 12,
) -> bpy.types.Object:
    """Upright cylinders standing on the given points, as one mesh."""
    built = bmesh.new()
    for x, y, z in centres:
        made = bmesh.ops.create_cone(built, cap_ends=True, segments=segments, radius1=radius, radius2=radius, depth=height)["verts"]
        bmesh.ops.translate(built, vec=(x, y, z + height / 2), verts=made)
    return kit.add(name, parent, kit.from_bmesh(name, built, smooth=True), colour)


def _loop(size: tuple[float, float], radius: float) -> list[tuple[float, float]]:
    """Rounded rectangle about the origin, counter-clockwise; loops of any size pair up corner by corner."""
    half_x, half_y = size[0] / 2 - radius, size[1] / 2 - radius
    places = ((half_x, half_y, 0), (-half_x, half_y, 90), (-half_x, -half_y, 180), (half_x, -half_y, 270))
    return [
        (x + radius * math.cos(math.radians(start + 22.5 * step)), y + radius * math.sin(math.radians(start + 22.5 * step)))
        for x, y, start in places
        for step in range(5)
    ]


def housing(name: str, parent: bpy.types.Object, levels: Sequence[tuple[float, tuple[float, float], float]], colour: str) -> bpy.types.Object:
    """A case with rounded corners, given as (height, size, corner radius) from the bottom up."""
    built = bmesh.new()
    loops = [[built.verts.new((x, y, z)) for x, y in _loop(size, radius)] for z, size, radius in levels]
    built.faces.new(reversed(loops[0]))
    built.faces.new(loops[-1])
    for below, above in zip(loops, loops[1:]):
        for index in range(len(below)):
            following = (index + 1) % len(below)
            built.faces.new((below[index], below[following], above[following], above[index]))
    return kit.add(name, parent, kit.from_bmesh(name, built, smooth=True), colour)


def tiles(name: str, parent: bpy.types.Object, spots: Sequence[tuple[float, float, float, float]], z: float, colour: str) -> bpy.types.Object:
    """Flat rectangles (x, y, half width, half depth) facing up, as one mesh: two triangles for a solder pad."""
    built = bmesh.new()
    for x, y, half_w, half_d in spots:
        built.faces.new([built.verts.new((x + sx * half_w, y + sy * half_d, z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    return kit.add(name, parent, kit.from_bmesh(name, built), colour)


def label(parent: bpy.types.Object, body: str, at: Point, size: float, turn_deg: float = 0.0, colour: str = "print_white") -> None:
    kit.text(f"label_{body}", parent, body, at, size, colour, (0.0, 0.0, turn_deg))


def build_txt(factory: bpy.types.Object) -> None:
    txt = kit.group("TXT", factory, FROM_DATA_SHEET + "; TXT 4.0 Controller, face from the connection drawing of its manual", layout.TXT_AT)
    width, length, height = TXT_SIZE
    top = height
    # The lid is a little smaller than the body; the step catches the light in photo 3.
    lid = (width - 1.4, length - 1.4)
    housing("housing", txt, ((0.0, (width - 1.0, length - 1.0), 1.4), (0.6, (width, length), 1.8), (top - 1.2, (width, length), 1.8), (top - 1.2, lid, 1.4), (top, lid, 1.4)), "ft_black")

    screen_w, screen_h = TXT_SCREEN
    screen_y = 2.85
    kit.box("bezel", txt, (-screen_w / 2 - 2.0, screen_y - screen_h / 2 - 2.0, top), (screen_w / 2 + 2.0, 34.0, top + 0.15), "glass_black")
    screen_low, screen_high = (-screen_w / 2, screen_y - screen_h / 2), (screen_w / 2, screen_y + screen_h / 2)
    kit.box("screen", txt, (*screen_low, top + 0.15), (*screen_high, top + 0.2), "screen_light_blue")
    # Status bar and a few lines of text of the start screen (photo 1: "Cloud connected").
    boxes(
        "screen_content",
        txt,
        [((-15.0, screen_high[1] - 2.4, top + 0.2), (15.0, screen_high[1] - 1.6, top + 0.23))]
        + [((-14.0, screen_y + 8.0 - 4.4 * row, top + 0.2), (14.0 - 6.0 * (row % 3), screen_y + 8.7 - 4.4 * row, top + 0.23)) for row in range(6)],
        "screen_ink",
    )
    kit.text("title", txt, "TXT 4.0 Controller", (0.0, 30.2, top + 0.15), 2.6, "print_white")
    kit.text("brand", txt, "fischertechnik", (-2.5, -25.2, top), 2.9, "print_white")
    # Photo 1: the message line of the start screen and the bar of its button.
    kit.text("screen_message", txt, "Cloud connected", (0.0, screen_y + 15.5, top + 0.2), 2.6, "screen_ink", depth=0.05)
    kit.text("screen_button", txt, "Stop program", (0.0, screen_low[1] + 3.0, top + 0.2), 1.8, "screen_ink", depth=0.05)
    kit.box("brand_flag", txt, (11.5, -26.4, top), (16.5, -24.0, top + 0.1), "print_white")

    # ON/OFF: the whole button is lit blue when the controller runs (photos 1 and 5).
    discs("power_ring", txt, [(0.0, -33.9, top)], 3.6, 0.4, "connector", segments=24)
    discs("power_button", txt, [(0.0, -33.9, top)], 2.7, 0.9, "screen_light_blue", segments=24)
    label(txt, "ON/OFF", (0.0, -39.8, top), 1.2)

    rows = [16.9 - TXT_ROW_PITCH * index for index in range(8)]
    sockets = [(x, y, top) for y in rows for x in (-35.9, -28.1, 27.9, 36.2)]
    sockets += [(-21.4, -34.8, top), (21.6, -34.8, top), (28.1, 36.2, top), (36.2, 36.2, top)]
    # Photo 1: dark holes with a thin gold rim.
    discs("socket_contacts", txt, sockets, 1.75, 0.3, "brass", segments=16)
    discs("socket_holes", txt, sockets, 1.35, 0.4, "rubber", segments=16)
    for index, y in enumerate(rows):
        label(txt, f"I{index + 1}", (-40.4, y, top), 1.2)
        label(txt, f"M{index + 1}" if index < 4 else f"C{index - 3}", (40.8, y, top), 1.2)
        if index < 4:
            label(txt, f"O{2 * index + 1}", (27.9, y - 3.4, top), 0.8)
            label(txt, f"O{2 * index + 2}", (36.2, y - 3.4, top), 0.8)
    for body, x in (("USB1", USB1_X), ("SD", -3.0), ("USB2", 12.0)):
        label(txt, body, (x, 41.9, top), 1.0)
    label(txt, "9V IN", (23.0, 38.6, top), 1.0)
    label(txt, "9V OUT", (-15.8, -34.8, top), 1.0)
    label(txt, "9V OUT", (15.8, -34.8, top), 1.0)
    label(txt, "EXT1", (-41.0, 25.5, top), 1.1, 90.0)
    label(txt, "EXT2", (41.0, 25.5, top), 1.1, 90.0)
    # Ground brackets printed between the socket pairs.
    line = 0.35
    prints = [((-32.2, rows[-1], top), (-32.2 + line, rows[0], top + 0.05)), ((32.0, rows[-1], top), (32.0 + line, rows[4], top + 0.05))]
    prints += [((-32.2, y - line / 2, top), (-29.8, y + line / 2, top + 0.05)) for y in rows]
    prints += [((29.6, y - line / 2, top), (34.5, y + line / 2, top + 0.05)) for y in rows[:4]]
    prints += [((30.0, y - line / 2, top), (32.0, y + line / 2, top + 0.05)) for y in rows[4:]]
    # Frames of the servo outputs S1-S3.
    prints += [((-38.5, y - 1.6, top), (-30.1, y + 1.6, top + 0.05)) for y in (39.4, 35.0, 30.8)]
    boxes("prints", txt, prints, "print_white")
    boxes("servo_headers", txt, [((-38.1, y - 1.2, top), (-30.5, y + 1.2, top + 0.4)) for y in (39.4, 35.0, 30.8)], "connector")
    for index, y in enumerate((39.4, 35.0, 30.8)):
        label(txt, f"S{index + 1}", (-27.6, y, top), 1.0)

    half = width / 2
    # Ports on the edges: EXT1/EXT2 on the sides, USB1, SD, USB2 and 9 V IN at the back, speaker slots at the front.
    boxes(
        "ports",
        txt,
        [
            ((-half - 0.4, 19.0, 6.0), (-half + 0.2, 31.0, 12.0)),
            ((half - 0.2, 19.0, 6.0), (half + 0.4, 31.0, 12.0)),
            ((-6.0, half - 0.2, top - 4.0), (6.0, half + 0.3, top - 2.8)),
            ((USB1_X - 5.9, half - 0.2, 4.0), (USB1_X + 5.9, half + 0.3, 10.0)),
        ]
        + [((-9.0 + 4.0 * slot, -half - 0.3, 5.0), (-7.6 + 4.0 * slot, -half + 0.2, 10.0)) for slot in range(5)]
        + [((x - 4.0, -half - 0.3, 2.0), (x + 4.0, -half + 0.2, 7.0)) for x in (-30.0, 30.0)],
        "rubber",
    )
    kit.box("usb1_port", txt, (USB1_X - 5.3, half - 0.1, 4.6), (USB1_X + 5.3, half + 0.2, 9.4), "steel")
    kit.cylinder("dc_jack", txt, (30.0, half - 1.0, 8.0), (30.0, half + 2.0, 8.0), 3.2, "connector", segments=16)

    _camera_cable(txt, (USB1_X, half, 7.0))


def _camera_cable(txt: bpy.types.Object, socket: Point) -> None:
    """The white USB cable of the TXT and the black extension it plugs into: under the cross strut, up beside the long
    strut, back to the warehouse, and in a ring on the tray to the back. Points: photos 1 and 3 and the frame at pan 20,
    tilt -59, cut with the tray; +-4. The black end runs on along the strut towards the camera station."""
    x, y, z = socket
    origin = Vector(layout.TXT_AT)

    def here(points: Sequence[Point]) -> list[Point]:
        return [tuple(Vector(point) - origin) for point in points]

    lying = layout.BOARD_TOP + 2.0
    kit.box("usb_plug", txt, (x - 6.5, y, z - 3.5), (x + 6.5, y + 18.0, z + 3.5), "ft_dark_grey", bevel=1.0)
    kit.box("usb_sleeve", txt, (x - 5.0, y + 18.0, z - 3.2), (x + 5.0, y + 36.0, z + 3.2), "wire_white", bevel=1.0)
    white = here([(-71.0, -218.0, 77.0), (-71.4, -196.0, 70.0), (-85.0, -160.0, lying), (-95.0, -140.0, lying), (-88.0, -127.0, lying), (-75.0, -120.0, lying), (-63.0, -102.0, lying), (-61.0, -80.0, lying), (-60.5, -58.0, 68.0)])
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


def _header(along: float, across: float, pins: int, surface: float) -> dict[str, list[tuple[Point, Point]]]:
    """An open box header: four walls, the notch for the key of the plug, and the pins."""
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
    return {"connector": walls, "brass": contacts}


def _terminal_block(x: float, y_open: float, inwards: float, surface: float) -> dict[str, list[tuple[Point, Point]]]:
    """Four poles of a push-in terminal block from x on; its openings look out over the edge of the board at y_open, and
    pale levers lie behind them."""
    y0, y1 = sorted((y_open, y_open + inwards * TERMINAL_DEPTH))
    top, width = surface + TERMINAL_HEIGHT, 4 * TERMINAL_PITCH
    parts: dict[str, list[tuple[Point, Point]]] = {"connector": [((x + 0.1, y0, surface), (x + width - 0.1, y1, top))], "terminal": [], "rubber": []}
    for pole in range(4):
        middle = x + (pole + 0.5) * TERMINAL_PITCH
        for colour, near, far, height in (("terminal", 1.0, 4.6, 0.15), ("rubber", -0.1, 0.9, -3.0)):
            ys = sorted((y_open + inwards * near, y_open + inwards * far))
            parts[colour].append(((middle - 1.25, ys[0], surface + 3.0 if height < 0 else top - 0.5), (middle + 1.25, ys[1], top + height)))
    return parts


def build_board(board: bpy.types.Object, station: str, seed: int) -> None:
    """One adapter board in its own frame."""
    length, depth = layout.ADAPTER_BOARD_SIZE
    half_l, half_d = length / 2, depth / 2
    high = layout.BOARD_PCB_TOP[station] - STANDS_ON[station]
    low = high - PCB
    kit.box("pcb", board, (-half_l, -half_d, low), (half_l, half_d, high), "adapter_pcb")
    holes = [_on_drawing(px, py) for px in (345.0, 901.0) for py in (612.0, 851.0)]
    discs("standoffs", board, [(x, y, 0.0) for x, y in holes], 2.6, low, "brass", segments=6)
    discs("screws", board, [(x, y, high) for x, y in holes], 2.7, 1.4, "steel", segments=12)

    solids: dict[str, list[tuple[Point, Point]]] = {}
    # Places where nothing small may lie: (x0, y0, x1, y1).
    taken: list[tuple[float, float, float, float]] = []

    def put(parts: dict[str, list[tuple[Point, Point]]], colour: str) -> None:
        for name, corners in parts.items():
            solids.setdefault(name, []).extend(corners)
        lows, highs = zip(*parts[colour])
        taken.append((min(p[0] for p in lows) - 0.8, min(p[1] for p in lows) - 0.8, max(p[0] for p in highs) + 0.8, max(p[1] for p in highs) + 0.8))

    put(_header(layout.ST1_ALONG, layout.ST1_ACROSS, 34, high), "connector")
    for pins, along in zip(layout.MODEL_HEADER_PINS[station], layout.model_header_along(station)):
        put(_header(along, layout.MODEL_HEADER_ACROSS, pins, high), "connector")
    first_terminal = _on_drawing(299.0, 0.0)[0]
    for block in range(TERMINAL_BLOCKS):
        put(_terminal_block(first_terminal + 4 * TERMINAL_PITCH * block, -half_d + 0.6, 1.0, high), "connector")
    for block in range(VALVE_BLOCKS[station]):
        put(_terminal_block(first_terminal + 4 * TERMINAL_PITCH * block, half_d - 0.6, -1.0, high), "connector")
    relay_y = _on_drawing(0.0, 722.0)[1]
    for place, px in enumerate(RELAY_PX):
        x = _on_drawing(px, 0.0)[0]
        if place in RELAYS[station]:
            put({"chip": [((x - RELAY_SIZE[0] / 2, relay_y - RELAY_SIZE[1] / 2, high), (x + RELAY_SIZE[0] / 2, relay_y + RELAY_SIZE[1] / 2, high + RELAY_SIZE[2]))]}, "chip")
    # Drivers, diodes and the regulators, as drawn.
    chips = [(384.0, 612.0, 414.0, 653.0), (355.0, 691.0, 385.0, 733.0), (355.0, 758.0, 385.0, 799.0), (297.0, 696.0, 325.0, 737.0), (297.0, 762.0, 325.0, 803.0), (375.0, 833.0, 405.0, 881.0), (292.0, 600.0, 330.0, 663.0)]
    chips += [(px, 780.0, px + 17.0, 811.0) for px in (847.0, 866.0, 885.0, 904.0, 922.0)]
    chips += [(px, 764.0, px + 30.0, 779.0) for px in (442.0, 492.0, 587.0, 655.0, 701.0, 746.0, 785.0)]
    for px0, py0, px1, py1 in chips:
        (x0, y1), (x1, y0) = _on_drawing(px0, py0), _on_drawing(px1, py1)
        put({"chip": [((x0, y0, high), (x1, y1, high + 2.0))]}, "chip")
    for colour, corners in solids.items():
        boxes(f"parts_{colour}", board, corners, colour)

    # Solder pads and vias make the boards glitter in photos 1 and 2. They sit on the 2.54 mm grid of the terminals;
    # which places are taken is a scatter, not the layout.
    rng = random.Random(seed)
    pads, small = [], {"terminal": [], "chip": [], "wire_brown": []}
    for column in range(int(length / 2.54) - 1):
        for row in range(int(depth / 2.54) - 1):
            x, y = -half_l + 2.54 * (column + 1), -half_d + 2.54 * (row + 1)
            chance, half = rng.random(), rng.choice(((0.45, 0.45), (0.6, 0.6), (0.9, 0.55), (0.55, 0.9)))
            if any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in taken):
                continue
            if chance < 0.45:
                pads.append((x, y, *half))
            elif chance < 0.53:
                small[rng.choice(tuple(small))].append(((x - half[0], y - half[1], high), (x + half[0], y + half[1], high + 0.7)))
    # Bare places of missing relays and terminals: two rows of round pads each (photos 1 and 3).
    if TERMINAL_BLOCKS < 8:
        pads += [(first_terminal + (28.5 + pole) * TERMINAL_PITCH, -half_d + y, 0.9, 0.9) for pole in range(4) for y in (4.0, 9.0)]
    for place, px in enumerate(RELAY_PX):
        if place not in RELAYS[station]:
            pads += [(_on_drawing(px, 0.0)[0] + side, relay_y + up, 0.8, 0.8) for side in (-2.5, 2.5) for up in (-7.0, -4.5, 4.5, 7.0)]
    tiles("solder_pads", board, pads, high + 0.04, "solder_pad")
    for colour, corners in small.items():
        boxes(f"smd_{colour}", board, corners, colour)
    label(board, "ST1", (layout.ST1_ALONG - layout.header_length(34) / 2 - 3.5, layout.ST1_ACROSS - 2.0, high), 1.6)


def build_adapter_boards(factory: bpy.types.Object) -> None:
    boards = kit.group("ADAPTER_BOARDS", factory, FROM_PHOTOS + "; layout from the adapter board drawing of the occupancy plans")
    for index, station in enumerate(layout.BOARD_AT):
        board = kit.group(f"adapter_board_{station}", boards, FROM_PHOTOS, (*layout.BOARD_AT[station], STANDS_ON[station]), layout.BOARD_TURN[station])
        board["plc_header"] = layout.ST1_HEADER[station]
        build_board(board, station, seed=index + 1)


def _patch_plug(name: str, parent: bpy.types.Object, end: Point) -> None:
    """RJ45 plug with a ribbed boot in a port that looks to -X; end is where the cable leaves the boot, 32 mm in front
    of the port (layout: PI_LAN_CABLE, ROUTER_LAN_CABLE)."""
    x, y, z = end
    kit.cylinder(f"{name}_boot", parent, (x, y, z), (x + 16.0, y, z), 3.2, "router_white", segments=12, end_radius=4.8)
    boxes(f"{name}_ribs", parent, [((x + 2.6 + 3.4 * rib, y - 3.9 - 0.5 * rib, z - 3.6 - 0.3 * rib), (x + 4.6 + 3.4 * rib, y + 3.9 + 0.5 * rib, z + 3.6 + 0.3 * rib)) for rib in range(4)], "router_white")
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
    half, middle = width / 2 - radius, height / 2 - radius
    outline = []
    for centre_x, centre_z, start in ((half, middle, 0), (-half, middle, 90), (-half, -middle, 180), (half, -middle, 270)):
        for step in range(7):
            angle = math.radians(start + 15.0 * step)
            outline.append((centre_x + radius * math.cos(angle), foot + height / 2 + centre_z + radius * math.sin(angle)))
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


def build_router(factory: bpy.types.Object) -> None:
    router = kit.group("ROUTER", factory, FROM_DATA_SHEET + "; TP-Link TL-WR902AC, 74 x 67 x 22 mm; position measured in photos 1, 2, 3", layout.ROUTER_AT)
    width, depth, height = ROUTER_SIZE
    _upright_slab("housing", router, width, height, -depth / 2, depth / 2, 9.0, 2.0, "router_white")
    # The glossy dark front fills the face up to a thin white rim (photos 1 and 3).
    _upright_slab("front", router, width - 2.4, height - 2.4, -depth / 2 - 0.25, -depth / 2 + 1.0, 8.0, 0.0, "router_front", foot=1.2)
    face = -depth / 2 - 0.4
    led_x = ROUTER_LED_X - width / 2
    # Three of the four LEDs are lit (photos 1 and 3); below them a dark line with the WPS button.
    boxes("leds", router, [((led_x - 0.8, face, height - down - 2.4), (led_x + 0.8, face + 0.4, height - down + 2.4)) for down in ROUTER_LED_DOWN[:3]], "led_green")
    boxes("wps_button", router, [((led_x - 0.35, face, height - 56.0), (led_x + 0.35, face + 0.4, height - 36.0))], "rubber")
    # On the -X side the mode switch in its recess, the print beside it, and the port at the lower end (photo 2).
    side = -width / 2
    boxes("mode_switch", router, [((side - 0.15, -1.0, height - 24.6), (side + 0.5, 5.0, height - 19.2))], "terminal_grey")
    boxes("mode_switch_knob", router, [((side - 0.7, 0.2, height - 23.1), (side + 0.5, 3.8, height - 20.7))], "router_white")
    boxes("print", router, [((side - 0.05, -8.0, height - down), (side + 0.1, -2.5, height - down + 0.4)) for down in (20.5, 22.0, 23.5)] + [((-14.0, y, height), (14.0, y + 0.7, height + 0.05)) for y in (-2.0, 0.0, 2.0)], "terminal_grey")
    port_y, port_z = layout.ROUTER_LAN_CABLE[1] - layout.ROUTER_AT[1], layout.ROUTER_LAN_CABLE[2] - layout.ROUTER_AT[2]
    boxes("lan_port", router, [((side - 0.15, port_y - 7.0, port_z - 6.0), (side + 0.5, port_y + 7.0, port_z + 8.0))], "terminal")
    boxes("lan_port_hole", router, [((side - 0.25, port_y - 6.0, port_z - 5.0), (side + 0.5, port_y + 6.0, port_z + 6.0))], "rubber")
    boxes("lan_led", router, [((side - 0.3, port_y - 5.5, port_z + 6.2), (side + 0.4, port_y - 3.0, port_z + 7.6))], "led_green")
    _patch_plug("lan_plug", router, tuple(Vector(layout.ROUTER_LAN_CABLE) - Vector(layout.ROUTER_AT)))
    power = Vector(ROUTER_POWER) - Vector(layout.ROUTER_AT)
    kit.box("usb_plug", router, power + Vector((-4.5, -3.2, -15.0)), power + Vector((4.5, 3.2, 0.3)), "wire_white", bevel=1.0)
    # The router leans on a red plate on a flat black girder at its right side (x -164 to -149, front y 202, top at
    # z 170 in photos 1 and 3, gaps 0.4; its top face is 4 px deep in photo 1, 5 mm).
    foot = layout.STATION_PLATE_TOP - layout.ROUTER_AT[2]
    boxes("holder_plate", router, [((width / 2, -depth / 2 - 1.0, 4.0), (width / 2 + 1.6, depth / 2 + 7.0, 58.0))], "ft_red")
    boxes("holder_girder", router, [((width / 2 + 1.6, depth / 2 + 2.0, foot), (width / 2 + 16.6, depth / 2 + 7.0, 54.0))], "ft_black")


def build_gateway(factory: bpy.types.Object) -> None:
    gateway = kit.group("IOT_GATEWAY", factory, FROM_DATA_SHEET + "; Raspberry Pi 4B in a HighPi Pro case; position measured in photos 1, 2", layout.PI_AT)
    length, depth, height = PI_SIZE
    lid = height - PI_LID
    waist = (length - 0.4, depth - 0.4)
    levels = (
        (0.0, (length - 14.0, depth - 14.0), 1.0),
        (PI_FEET, (length - 14.0, depth - 14.0), 1.0),
        (PI_FEET, (length - 2.0, depth - 2.0), PI_CORNER),
        (lid - 0.4, waist, PI_CORNER),
        (lid, waist, PI_CORNER),
        (lid, (length, depth), PI_CORNER),
        (height - 0.8, (length, depth), PI_CORNER),
        (height, (length - 1.4, depth - 1.4), PI_CORNER - 0.7),
    )
    housing("pi_case", gateway, levels, "black_plate")
    # The end with the ports looks to -X. Places on the drawing: from the left edge seen from there, and up from the
    # underside of the case.
    face = -length / 2 + 0.75

    def opening(left: float, right: float, bottom: float, top: float, out: float, back: float = 0.6) -> tuple[Point, Point]:
        return (face - out, depth / 2 - right, PI_FEET + bottom), (face + back, depth / 2 - left, PI_FEET + top)

    # Two arches of hexagons above the ports.
    vents = [(16.9 + 4.15 * step, 27.7 + 2.35 * rise) for step, rise in ((0, 0), (1, 1), (2, 0), (2, 2), (3, 1), (4, 0), (5, 1), (6, 0), (6, 2), (7, 1), (8, 0))]
    for index, (across, up) in enumerate(vents):
        y, z = depth / 2 - across, PI_FEET + up
        kit.cylinder(f"vent_{index + 1}", gateway, (face - 0.15, y, z), (face + 0.4, y, z), 2.35, "rubber", segments=6)
    stacks = ((5.5, 20.8, "chip"), (23.5, 38.8, "ft_blue"))
    boxes("usb_frames", gateway, [opening(left, right, 7.1, 23.3, 0.1) for left, right, _ in stacks] + [opening(41.6, 58.2, 6.5, 20.5, 0.1)], "steel")
    levels_ = (8.2, 16.0)
    boxes("usb_sockets", gateway, [opening(left + 1.0, right - 1.0, level, level + 6.0, 0.2) for left, right, _ in stacks for level in levels_] + [opening(43.4, 56.4, 7.5, 18.0, 0.2)], "rubber")
    for left, right, colour in stacks:
        boxes(f"usb_tongues_{colour}", gateway, [opening(left + 2.0, right - 2.0, level + 3.4, level + 5.0, 0.3) for level in levels_], colour)
    boxes("ethernet_led", gateway, [opening(56.6, 58.0, 8.0, 10.0, 0.3)], "led_yellow")
    at = Vector(layout.PI_AT)
    _patch_plug("lan_plug", gateway, tuple(Vector(layout.PI_LAN_CABLE) - at))
    # The Pi powers the router: a near-white plug in the lower USB 3 socket (photo 2). The start of the cable is matched
    # between photos 1 and 2; from the plate of the warehouse on it is hidden, up to the router.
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


# cables.py still reads these names.
STANDOFF = 10.4
BOARD_SIZE = layout.ADAPTER_BOARD_SIZE
ADAPTER_BOARDS = {
    f"adapter_board_{station}": ((*layout.BOARD_AT[station], layout.BOARD_PCB_TOP[station] - PCB - STANDOFF), layout.BOARD_TURN[station])
    for station in layout.BOARD_AT
}
MODEL_HEADER_PINS = {f"adapter_board_{station}": pins for station, pins in layout.MODEL_HEADER_PINS.items()}
RIBBON_HEADERS = {f"adapter_board_{station}": place for station, place in layout.ST1_HEADER.items()}
ROUTER_AT = layout.ROUTER_AT
