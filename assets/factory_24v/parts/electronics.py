"""What is electronic and not a station: TXT controller, IoT gateway, router, power board, adapter boards."""

import math
import random
from typing import Sequence

import bmesh
import bpy
from mathutils import Vector

import kit
from kit import FROM_DATA_SHEET, FROM_PHOTOS, TRAY_TOP, Point
from parts.base import PLC_LOWER_TOP, UNDERSIDE_Z

# --- Adapter boards -------------------------------------------------------
# Layout of the "adapter board 24V" from the occupancy plans (p2): model pin
# headers along one long edge, the 17x2 PLC header (ST1) parallel to it in
# the lower middle, terminals along the other long edge. The size is read
# off photos 1 and 3 (the big board right of the gripper robot).
BOARD_SIZE = (125.0, 85.0)
# The board in the narrow gap between the two plates of the MPO is narrower
# in photos 1 and 5; its real size is a guess.
NARROW_BOARD_SIZE = (110.0, 40.0)
# Standoffs lift the boards above the 8 mm station plates they overhang.
STANDOFF = 9.0
PCB = 1.6
# 34-pin box header, 2.54 mm pitch: 17 x 2.54 plus the shroud.
PLC_HEADER = (50.8, 8.9, 9.0)
# Centre, height of the surface below and turn about Z. Board frame: X along
# the long edge, the PLC header lies at -Y of the centre, the model headers
# at +Y. Which board belongs to which module is our guess from where it lies.
ADAPTER_BOARDS = {
    # Photo 2: two boards on the strip behind the warehouse, headers along X.
    "adapter_board_HBW_1": ((-310.0, 328.0, TRAY_TOP), 0.0),
    "adapter_board_HBW_2": ((-180.0, 328.0, TRAY_TOP), 0.0),
    # Photos 1 and 4: between the gripper robot and the MPO, behind the aisle strut.
    "adapter_board_VGR": ((5.0, 80.0, TRAY_TOP), 0.0),
    # Photos 1, 3, 5: the large board between gripper robot and sorting line; its
    # PLC header runs front to back near its left edge.
    "adapter_board_SLD": ((250.0, -15.0, TRAY_TOP), 90.0),
    # Photos 1 and 5: in the gap between oven plate and feeder plate of the MPO.
    "adapter_board_MPO": ((174.0, 285.0, TRAY_TOP), 90.0),
}
BOARD_SIZES = {name: NARROW_BOARD_SIZE if name == "adapter_board_MPO" else BOARD_SIZE for name in ADAPTER_BOARDS}


def _plc_header_local(size: tuple[float, float]) -> tuple[float, float, float]:
    """Top centre of the PLC header in the frame of its board."""
    _, depth = size
    return (0.0, -depth / 2 + min(22.0, depth / 2 - 6.0), STANDOFF + PCB + PLC_HEADER[2])


def _to_factory(name: str, local: Point) -> tuple[float, float, float]:
    (x, y, surface), turn_deg = ADAPTER_BOARDS[name]
    turn = math.radians(turn_deg)
    return (
        x + local[0] * math.cos(turn) - local[1] * math.sin(turn),
        y + local[0] * math.sin(turn) + local[1] * math.cos(turn),
        surface + local[2],
    )


# Where the grey PLC ribbon plugs in: top centre of the 34-pin header, factory frame, mm.
RIBBON_HEADERS = {name: _to_factory(name, _plc_header_local(BOARD_SIZES[name])) for name in ADAPTER_BOARDS}

# --- TXT 4.0 ----------------------------------------------------------------
# Where the 9 V CAD has its TXT controller: centre of the footprint and the height it stands on.
TXT_AT = (-44.0, -298.0, 70.0)
# Data sheet: 90 x 90 x 17.5 mm. It sits on a fischertechnik mounting frame (photo 3).
TXT_SIZE = (90.0, 90.0, 17.5)
TXT_MOUNT = 6.0
# 2.4 inch display, portrait; the rest of the face from the connection drawing of the manual (p3).
TXT_SCREEN = (36.0, 48.5)
TXT_ROW_PITCH = 7.4

# --- Others -------------------------------------------------------------------
# TP-Link TL-WR902AC, 74 x 67 x 22 mm, standing on edge where the 9 V CAD had its router
# (x[-208,-151] y[185,203], photos 1, 2, 4). It stands on the CAD's router holder
# (HBWRouteurStructure, top Z = 88), which is still in the model; photo 4 shows a black holder under it.
ROUTER_HOLDER_TOP = 88.0
ROUTER_AT = (-179.5, 194.0, ROUTER_HOLDER_TOP)
ROUTER_SIZE = (67.0, 22.0, 74.0)
# Raspberry Pi 4B (board 85 x 56) in a black case, ports to -X (photo 2), on the lower PLC plate behind the PLC.
GATEWAY_AT = (-458.0, 326.0, PLC_LOWER_TOP)
GATEWAY_SIZE = (94.0, 64.0, 30.0)
# Power board under a cover with windows at the back corner of the lower PLC plate (photo 2; LEDs at x -580..-515 in photo 1).
POWER_AT = (-586.0, 330.0, PLC_LOWER_TOP)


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


def rounded_slab(
    name: str,
    parent: bpy.types.Object,
    size: tuple[float, float],
    z_low: float,
    z_high: float,
    radius: float,
    colour: str,
) -> bpy.types.Object:
    """A plate with rounded corners in XY, centred on the origin of parent."""
    half_x, half_y = size[0] / 2 - radius, size[1] / 2 - radius
    outline = []
    for centre_x, centre_y, start in ((half_x, half_y, 0), (-half_x, half_y, 90), (-half_x, -half_y, 180), (half_x, -half_y, 270)):
        for step in range(5):
            angle = math.radians(start + 22.5 * step)
            outline.append((centre_x + radius * math.cos(angle), centre_y + radius * math.sin(angle)))
    return kit.prism(name, parent, outline, z_low, z_high, colour)


def label(parent: bpy.types.Object, body: str, at: Point, size: float, turn_deg: float = 0.0, colour: str = "print_white") -> None:
    kit.text(f"label_{body}", parent, body, at, size, colour, (0.0, 0.0, turn_deg))


def build_txt(factory: bpy.types.Object) -> None:
    txt = kit.group("TXT", factory, FROM_DATA_SHEET + "; TXT 4.0 Controller, face from the connection drawing of its manual", TXT_AT)
    width, length, height = TXT_SIZE
    top = TXT_MOUNT + height
    rounded_slab("mounting_frame", txt, (width - 4.0, length - 4.0), 0.0, TXT_MOUNT, 3.0, "connector")
    rounded_slab("housing", txt, (width, length), TXT_MOUNT, top - 1.2, 4.0, "ft_black")
    # The lid is a little smaller than the body; the step catches the light as in photo 3.
    rounded_slab("lid", txt, (width - 1.4, length - 1.4), top - 1.2, top, 3.4, "print_black")

    screen_w, screen_h = TXT_SCREEN
    screen_y = 2.85
    kit.box("bezel", txt, (-screen_w / 2 - 2.0, screen_y - screen_h / 2 - 2.0, top), (screen_w / 2 + 2.0, 34.0, top + 0.15), "glass_black")
    screen_low, screen_high = (-screen_w / 2, screen_y - screen_h / 2), (screen_w / 2, screen_y + screen_h / 2)
    kit.box("screen", txt, (*screen_low, top + 0.15), (*screen_high, top + 0.2), "screen_light_blue")
    # Status bar and a few lines of text of the start screen (photo 1: "Cloud connected").
    boxes(
        "screen_content",
        txt,
        [((screen_low[0], screen_high[1] - 3.0, top + 0.2), (screen_high[0], screen_high[1], top + 0.23))]
        + [((-14.0, screen_y + 12.0 - 5.0 * row, top + 0.2), (14.0 - 6.0 * (row % 3), screen_y + 13.2 - 5.0 * row, top + 0.23)) for row in range(6)],
        "screen_ink",
    )
    kit.text("title", txt, "TXT 4.0 Controller", (0.0, 30.2, top + 0.15), 2.6, "print_white")
    kit.text("brand", txt, "fischertechnik", (-2.5, -25.2, top), 2.9, "print_white")
    kit.box("brand_flag", txt, (11.5, -26.4, top), (16.5, -24.0, top + 0.1), "print_white")

    # ON/OFF: a button with a ring that is lit blue when the controller runs (photo 3).
    discs("power_ring", txt, [(0.0, -33.9, top)], 3.6, 0.4, "led_blue", segments=24)
    discs("power_button", txt, [(0.0, -33.9, top)], 2.7, 0.9, "connector", segments=24)
    label(txt, "ON/OFF", (0.0, -39.8, top), 1.2)

    rows = [16.9 - TXT_ROW_PITCH * index for index in range(8)]
    sockets = [(x, y, top) for y in rows for x in (-35.9, -28.1, 27.9, 36.2)]
    sockets += [(-21.4, -34.8, top), (21.6, -34.8, top), (28.1, 36.2, top), (36.2, 36.2, top)]
    discs("socket_contacts", txt, sockets, 1.7, 0.3, "brass")
    discs("socket_holes", txt, sockets, 0.9, 0.4, "rubber", segments=8)
    for index, y in enumerate(rows):
        label(txt, f"I{index + 1}", (-40.4, y, top), 1.2)
        label(txt, f"M{index + 1}" if index < 4 else f"C{index - 3}", (40.8, y, top), 1.2)
        if index < 4:
            label(txt, f"O{2 * index + 1}", (27.9, y - 3.4, top), 0.8)
            label(txt, f"O{2 * index + 2}", (36.2, y - 3.4, top), 0.8)
    for body, x in (("USB1", -15.7), ("SD", 0.0), ("USB2", 15.7)):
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
            ((-half - 0.4, 19.0, TXT_MOUNT + 6.0), (-half + 0.2, 31.0, TXT_MOUNT + 12.0)),
            ((half - 0.2, 19.0, TXT_MOUNT + 6.0), (half + 0.4, 31.0, TXT_MOUNT + 12.0)),
            ((-6.0, half - 0.2, top - 4.0), (6.0, half + 0.3, top - 2.8)),
            ((-21.6, half - 0.2, TXT_MOUNT + 4.0), (-9.8, half + 0.3, TXT_MOUNT + 10.0)),
        ]
        + [((-9.0 + 4.0 * slot, -half - 0.3, TXT_MOUNT + 5.0), (-7.6 + 4.0 * slot, -half + 0.2, TXT_MOUNT + 10.0)) for slot in range(5)]
        + [((x - 4.0, -half - 0.3, TXT_MOUNT + 2.0), (x + 4.0, -half + 0.2, TXT_MOUNT + 7.0)) for x in (-30.0, 30.0)],
        "rubber",
    )
    kit.box("usb1_port", txt, (-21.0, half - 0.1, TXT_MOUNT + 4.6), (-10.4, half + 0.2, TXT_MOUNT + 9.4), "steel")
    kit.cylinder("dc_jack", txt, (30.0, half - 1.0, TXT_MOUNT + 8.0), (30.0, half + 2.0, TXT_MOUNT + 8.0), 3.2, "connector", segments=16)

    # White USB cable from USB2 at the back, into the aisle between warehouse and gripper robot (photos 1, 3, 4).
    plug_x, plug_z = 15.7, TXT_MOUNT + 8.0
    kit.box("usb_plug", txt, (plug_x - 4.0, half, plug_z - 3.5), (plug_x + 4.0, half + 14.0, plug_z + 3.5), "wire_white", bevel=1.0)
    origin = Vector(TXT_AT)
    path = [(plug_x, half + 12.0, plug_z)]
    path += [tuple(Vector(point) - origin) for point in ((-28.0, -222.0, 74.0), (-32.0, -211.0, 65.0), (-55.0, -200.0, 65.0), (-70.0, -170.0, 65.0), (-72.0, -60.0, 65.0), (-76.0, 60.0, 65.0))]
    kit.tube("usb_cable", txt, path, 1.9, "wire_white")


def build_board(board: bpy.types.Object, size: tuple[float, float], seed: int) -> None:
    """One adapter board 24V in its own frame, the board resting on standoffs on Z = 0."""
    length, depth = size
    half_l, half_d = length / 2, depth / 2
    low, high = STANDOFF, STANDOFF + PCB
    corners = [(sx * (half_l - 4.0), sy * (half_d - 4.0), 0.0) for sx in (-1, 1) for sy in (-1, 1)]
    discs("standoffs", board, corners, 2.6, STANDOFF, "brass", segments=6)
    discs("screws", board, [(x, y, high) for x, y, _ in corners], 2.4, 1.2, "steel", segments=10)
    kit.box("pcb", board, (-half_l, -half_d, low), (half_l, half_d, high), "circuit_board")

    header_x, header_y, header_top = _plc_header_local(size)
    header_l, header_w, _ = PLC_HEADER
    kit.box("plc_header", board, (header_x - header_l / 2, header_y - header_w / 2, high), (header_x + header_l / 2, header_y + header_w / 2, header_top), "connector")
    pins = [((header_x - 21.6 + 2.54 * pin, header_y + side * 1.27 - 0.32, high), (header_x - 21.0 + 2.54 * pin, header_y + side * 1.27 + 0.32, header_top - 1.5)) for pin in range(17) for side in (-1, 1)]
    boxes("plc_header_cavity", board, [((header_x - 22.6, header_y - 2.6, header_top - 2.0), (header_x + 22.6, header_y + 2.6, header_top + 0.05))], "rubber")
    boxes("plc_header_pins", board, pins, "brass")
    label(board, "ST1", (header_x - header_l / 2 - 4.0, header_y, high), 1.6)

    # Model headers (2x10, rainbow ribbons to sensors and motors) along the +Y edge.
    model_count = max(1, int((length - 20.0) // 34.0))
    model_headers = [(-(model_count - 1) * 17.0 + 34.0 * index, half_d - 7.0) for index in range(model_count)]
    boxes("model_headers", board, [((x - 15.0, y - 4.4, high), (x + 15.0, y + 4.4, high + 9.0)) for x, y in model_headers], "connector")
    boxes("model_header_cavities", board, [((x - 12.5, y - 2.4, high + 7.0), (x + 12.5, y + 2.4, high + 9.05)) for x, y in model_headers], "rubber")

    rng = random.Random(seed)
    if depth > 60.0:
        # Valve clamps (green, top left) and the terminals for the PLC along the -Y edge.
        boxes("valve_clamps", board, [((-half_l + 4.0 + 7.6 * index, half_d - 26.0, high), (-half_l + 11.0 + 7.6 * index, half_d - 17.0, high + 8.0)) for index in range(4)], "wire_green")
        terminals = int((length - 10.0) // 10.0)
        # Unpopulated in our boards (photo 3): pads and a low black pin strip.
        boxes("terminals", board, [((-half_l + 5.0 + 10.0 * index, -half_d + 2.0, high), (-half_l + 14.5 + 10.0 * index, -half_d + 7.0, high + 2.5)) for index in range(terminals)], "connector")
        boxes("relays", board, [((-30.0 + 16.0 * index, -2.0, high), (-17.0 + 16.0 * index, 14.0, high + 5.0)) for index in range(4)], "chip")
        chips = [((-half_l + 8.0, -8.0), (12.0, 7.5)), ((half_l - 26.0, -4.0), (10.0, 10.0)), ((half_l - 14.0, 12.0), (6.0, 5.0))]
    else:
        chips = [((-half_l + 8.0, -6.0), (12.0, 7.5)), ((half_l - 18.0, -6.0), (9.0, 9.0))]
    boxes("chips", board, [((x, y, high), (x + w, y + d, high + 1.6)) for (x, y), (w, d) in chips], "chip")

    # Small SMD parts: a deterministic scatter outside the headers; colour by kind.
    keep_out = [(header_x - 28.0, header_y - 7.0, header_x + 28.0, header_y + 7.0), (-half_l, half_d - 13.0, half_l, half_d)]
    keep_out += [(x - 1.0, y - 1.0, x + w + 1.0, y + d + 1.0) for (x, y), (w, d) in chips]
    if depth > 60.0:
        keep_out += [(-half_l, -half_d, half_l, -half_d + 10.0), (-32.0, -4.0, 34.0, 16.0), (-half_l, half_d - 28.0, -half_l + 42.0, half_d)]
    parts: dict[str, list] = {"terminal": [], "chip": [], "solder": [], "wire_brown": []}
    for _ in range(int(length * depth / 45.0)):
        x, y = rng.uniform(-half_l + 6.0, half_l - 6.0), rng.uniform(-half_d + 6.0, half_d - 6.0)
        if any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in keep_out):
            continue
        kind = rng.choice(("terminal", "terminal", "chip", "solder", "wire_brown"))
        w, d = (2.0, 1.25) if rng.random() < 0.5 else (1.25, 2.0)
        parts[kind].append(((x, y, high), (x + w, y + d, high + 0.7)))
    for colour, placed in parts.items():
        boxes(f"smd_{colour}", board, placed, colour)
    # Silkscreen: frame lines and tracks print white at this distance.
    line = 0.4
    silk = [((-half_l + 2.0, -half_d + 2.0, high), (half_l - 2.0, -half_d + 2.0 + line, high + 0.03)), ((-half_l + 2.0, half_d - 2.0 - line, high), (half_l - 2.0, half_d - 2.0, high + 0.03))]
    silk += [((rng.uniform(-half_l + 4, half_l - 20), rng.uniform(-half_d + 4, half_d - 4), high), (0, 0, 0)) for _ in range(14)]
    silk = silk[:2] + [((x, y, z), (x + rng.uniform(4.0, 16.0), y + line, z + 0.03)) for (x, y, z), _ in silk[2:]]
    boxes("silkscreen", board, silk, "print_white")
    label(board, "POWER", (header_x - header_l / 2 + 6.0, header_y + 6.5, high), 1.6)


def build_adapter_boards(factory: bpy.types.Object) -> None:
    boards = kit.group("ADAPTER_BOARDS", factory, FROM_PHOTOS + "; layout from the adapter board drawing of the occupancy plans")
    for index, (name, ((x, y, surface), turn_deg)) in enumerate(ADAPTER_BOARDS.items()):
        board = kit.group(name, boards, FROM_PHOTOS, (x, y, surface), turn_deg)
        board["plc_header"] = RIBBON_HEADERS[name]
        build_board(board, BOARD_SIZES[name], seed=index + 1)


def build_router(factory: bpy.types.Object) -> None:
    router = kit.group("ROUTER", factory, FROM_DATA_SHEET + "; TP-Link TL-WR902AC, 74 x 67 x 22 mm", ROUTER_AT)
    width, depth, height = ROUTER_SIZE
    kit.box("housing", router, (-width / 2, -depth / 2, 0.0), (width / 2, depth / 2, height), "router_white", bevel=5.0)
    # LED column near the right edge of the face to the front (photos 3, 4).
    boxes("leds", router, [((width / 2 - 9.0, -depth / 2 - 0.4, z), (width / 2 - 7.4, -depth / 2 + 0.5, z + 2.2)) for z in (46.0, 40.0, 34.0)], "led_green")
    # LAN port on the side to the PLC, low, with a white patch cable (photo 2).
    kit.box("lan_port", router, (-width / 2 - 0.4, -6.0, 6.0), (-width / 2 + 0.5, 6.0, 18.0), "rubber")
    kit.box("lan_plug", router, (-width / 2 - 16.0, -5.5, 7.0), (-width / 2 + 0.2, 5.5, 17.0), "wire_white", bevel=1.0)
    origin = Vector(ROUTER_AT)
    path = [(-width / 2 - 15.0, 0.0, 12.0)] + [tuple(Vector(point) - origin) for point in ((-240.0, 196.0, 80.0), (-265.0, 230.0, 74.0), (-285.0, 280.0, 75.0), (-340.0, 290.0, 76.0), (-460.0, 292.0, 78.0), (-500.0, 290.0, 90.0))]
    kit.tube("lan_cable", router, path, 2.6, "wire_white")


def build_gateway(factory: bpy.types.Object) -> None:
    gateway = kit.group("IOT_GATEWAY", factory, FROM_PHOTOS + "; a Raspberry Pi 4B (board 85 x 56 mm) in a black case", GATEWAY_AT)
    length, depth, height = GATEWAY_SIZE
    half_l, half_d = length / 2, depth / 2
    kit.box("case", gateway, (-half_l, -half_d, 0.0), (half_l, half_d, height), "black_plate", bevel=2.5)
    # Vents: a hex field on the lid and a row above the ports (photo 2).
    vents = [(-half_l + 10.0 + 6.0 * column + 3.0 * (row % 2), -half_d + 12.0 + 5.2 * row, height) for row in range(8) for column in range(4)]
    vents += [(-half_l + 0.0, -16.0 + 5.0 * index, height - 5.0) for index in range(7)]
    discs("vents", gateway, vents[:-7], 1.5, 0.1, "rubber", segments=6)
    for index, (x, y, z) in enumerate(vents[-7:]):
        kit.cylinder(f"vent_front_{index}", gateway, (x - 0.3, y, z), (x + 0.2, y, z), 1.4, "rubber", segments=6)
    # Port end of the Pi 4B: USB 2 (black) and USB 3 (blue) stacks, Gigabit Ethernet.
    x_face = -half_l - 0.3
    for name, y, colour in (("usb2", 18.0, "chip"), ("usb3", 0.0, "ft_blue")):
        kit.box(f"{name}_port", gateway, (x_face, y - 7.0, 4.0), (x_face + 0.6, y + 7.0, 20.0), "steel")
        kit.box(f"{name}_tongues", gateway, (x_face - 0.1, y - 5.0, 6.0), (x_face + 0.7, y + 5.0, 18.0), colour)
    kit.box("ethernet_port", gateway, (x_face, -26.0, 4.0), (x_face + 0.6, -10.0, 18.0), "steel")
    kit.box("ethernet_led", gateway, (x_face - 0.2, -12.5, 15.0), (x_face + 0.6, -10.5, 16.5), "led_yellow")
    # Plugged cables: grey into USB 2, white into Ethernet, running to the PLC CPU (photo 2).
    origin = Vector(GATEWAY_AT)
    for name, y, colour, radius in (("usb", 18.0, "wire_grey", 2.0), ("lan", -18.0, "wire_white", 2.6)):
        kit.box(f"{name}_plug", gateway, (x_face - 14.0, y - 6.0, 5.0), (x_face, y + 6.0, 13.0), colour, bevel=1.0)
        path = [(x_face - 13.0, y, 9.0)] + [tuple(Vector(point) - origin) for point in ((-525.0, 326.0 + y * 0.4, 72.0), (-540.0, 310.0 + y * 0.3, 80.0), (-535.0, 296.0, 86.0))]
        kit.tube(f"{name}_cable", gateway, path, radius, colour)


def build_power_distribution(factory: bpy.types.Object) -> None:
    board = kit.group("POWER_DISTRIBUTION", factory, FROM_PHOTOS + "; 24 V distribution board under a cover with two windows", POWER_AT)
    # Local frame: X along the plate edge; LED window to +X, LED1/LED2 window to -X, connector at the outer end.
    kit.box("pcb", board, (-75.0, -19.0, 0.0), (75.0, 19.0, 1.6), "circuit_board")
    cover_low, cover_high, z_cover = (-81.0, -22.0), (81.0, 22.0), (1.6, 4.0)
    windows = [(-53.0, -8.0, -26.0, 8.0), (2.0, -9.0, 74.0, 9.0)]
    edges = sorted({cover_low[0], cover_high[0], *[w[0] for w in windows], *[w[2] for w in windows]})
    cover = []
    for x0, x1 in zip(edges, edges[1:]):
        inside = next((w for w in windows if w[0] <= x0 and x1 <= w[2]), None)
        spans = [(cover_low[1], cover_high[1])] if inside is None else [(cover_low[1], inside[1]), (inside[3], cover_high[1])]
        cover += [((x0, y0, z_cover[0]), (x1, y1, z_cover[1])) for y0, y1 in spans]
    boxes("cover", board, cover, "black_plate")
    discs("cover_screws", board, [(x, y, z_cover[1]) for x in (-76.0, 76.0) for y in (-17.0, 17.0)], 2.2, 0.6, "steel")
    boxes("leds", board, [((8.0 + 8.5 * index, 1.5, 1.6), (10.5 + 8.5 * index, 3.5, 2.6)) for index in range(8)], "led_green")
    boxes("led_parts", board, [((7.5 + 8.5 * index, -5.0, 1.6), (11.0 + 8.5 * index, -1.5, 2.8)) for index in range(8)], "terminal")
    boxes("led_off", board, [((-38.0, y, 1.6), (-35.5, y + 2.0, 2.4)) for y in (1.0, -4.0)], "led_off")
    label(board, "LED1", (-45.0, 2.0, 1.6), 1.6)
    label(board, "LED2", (-45.0, -3.0, 1.6), 1.6)
    # 24 V input: white receptacle, black plug and the cable over the tray edge to the desk.
    kit.box("power_socket", board, (-80.0, 3.0, z_cover[1]), (-70.0, 17.0, z_cover[1] + 9.0), "wire_white", bevel=0.8)
    kit.box("power_plug", board, (-90.0, 4.5, z_cover[1] + 1.0), (-79.5, 15.5, z_cover[1] + 8.0), "connector", bevel=1.0)
    origin = Vector(POWER_AT)
    path = [(-89.0, 10.0, z_cover[1] + 4.5)] + [tuple(Vector(point) - origin) for point in ((-690.0, 340.0, 76.0), (-706.0, 342.0, 66.0), (-712.0, 346.0, UNDERSIDE_Z + 8.0), (-740.0, 356.0, UNDERSIDE_Z + 2.6), (-860.0, 395.0, UNDERSIDE_Z + 2.6))]
    kit.tube("power_cable", board, path, 2.5, "wire_black")


def build(factory: bpy.types.Object) -> None:
    build_txt(factory)
    build_gateway(factory)
    build_router(factory)
    build_power_distribution(factory)
    build_adapter_boards(factory)
