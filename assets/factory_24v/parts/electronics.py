"""What is electronic and not a station: TXT controller, IoT gateway, router, adapter boards.

The green LED row of photo 2 is the fuse edge of the PLC connection board
inside the PLC carrier (occupancy plans p20); plc.py draws it.
"""

import math
import random
from typing import Sequence

import bmesh
import bpy
from mathutils import Vector

import kit
from kit import FROM_DATA_SHEET, FROM_PHOTOS, STATION_PLATE_TOP, TRAY_TOP, Point
from parts import plc

# --- Adapter boards -------------------------------------------------------
# One "adapter board 24V" per station with PLC I/O (HBW, SSC, MPO, VGR, SLD):
# the PLC connection board has exactly these five ribbon headers (occupancy
# plans p20). Size and layout scaled from the drawing on occupancy plans p2
# at 0.200 mm/px (header length, header width and terminal pitch agree):
# about 128 x 87 mm. Board frame: X along the long edge, origin at the centre;
# +Y is the edge with the valve clamps and the model headers.
BOARD_SIZE = (128.0, 87.0)
# Standoffs lift the boards above the 8 mm station plates they overhang.
STANDOFF = 9.0
PCB = 1.6
# ST1: 34-pin (17 x 2) box header, 2.54 mm pitch: 50.8 x 8.9 mm with the shroud.
PLC_HEADER = (50.8, 8.9, 9.0)
# Centre of ST1 in the board frame, from the drawing (px 230..485, 330..375).
PLC_HEADER_AT = (3.0, -17.8)
# Model-side headers (ST1 + ST2 of the table on p3 of the extended Studica
# manual), pins per header. SSC is not in that table; 20 + 10 is a guess from
# its I/O (2 motors with encoders, 4 lamps, 4 inputs).
MODEL_HEADER_PINS = {
    "adapter_board_HBW": (20, 14),
    "adapter_board_SSC": (20, 10),
    "adapter_board_MPO": (20, 20),
    "adapter_board_VGR": (16, 10),
    "adapter_board_SLD": (20, 14),
}
# Centre, height of the surface below and turn about Z. The PLC terminals (-Y edge of the board frame) and
# ST1 beside them lie at the back on the four boards along X: photos 2 and 5 and both official pictures of
# 560840 (from above, from the PLC side) show the long black strip at the back edge and the plug of the
# grey ribbon just in front of it.
ADAPTER_BOARDS = {
    # Positions from photo measurements (photogrammetry tools, see electronics.md).
    # HBW: photo 2, -X end at x -245 (+-4), black terminal strip along y 300 from x -211
    # to -129; hidden in photo 1 by the router standing over its front edge.
    "adapter_board_HBW": ((-181.0, 270.0, TRAY_TOP), 180.0),
    # SSC: photo 2, -X edge at x -90 (y 280..354), terminal strip along y 340 from
    # x -71 to +42; its corner is seen in photo 1 at (-86, 329). Nearest to the camera station.
    "adapter_board_SSC": ((-26.0, 311.0, TRAY_TOP), 180.0),
    # VGR: photo 1, visible part x -38..16, y -16..38, its back strip with ST1
    # (photos 1, 4); the rest is hidden under the gripper robot.
    "adapter_board_VGR": ((25.0, 12.0, TRAY_TOP), 180.0),
    # SLD: photos 1 and 3 (orthophotos at Z 85), x 190..280, y -100..32; ST1 near
    # its -X edge, rainbow cables leave to +X.
    "adapter_board_SLD": ((235.0, -34.0, TRAY_TOP), -90.0),
    # MPO: long side along X, in one row with SSC (photo 5: strip along the back edge of the tray). Official
    # photo from above: back right corner at (249, 349), read with the camera of tools/topview/cam_plc.py.
    # The strip x 204..234, y 252..326 of photo 1 lies on it.
    "adapter_board_MPO": ((185.0, 310.0, TRAY_TOP), 180.0),
}
# Photo 1 looks straight onto the SLD board: bare pads where the drawing has the eight relays.
BOARDS_WITHOUT_RELAYS = ("adapter_board_SLD",)
BOARD_SIZES = {name: BOARD_SIZE for name in ADAPTER_BOARDS}


def _plc_header_local(size: tuple[float, float]) -> tuple[float, float, float]:
    """Top centre of the PLC header in the frame of its board."""
    return (*PLC_HEADER_AT, STANDOFF + PCB + PLC_HEADER[2])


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
# y from the top-down video (2026-12-19): the housing spans y -265 to -355, 12 mm nearer the edge than
# photo 1 gave. The TXT stands under the camera of the video, so its height does not shift it there.
TXT_AT = (-44.0, -310.0, 70.0)
# Data sheet: 90 x 90 x 17.5 mm. It sits on a fischertechnik mounting frame (photo 3).
TXT_SIZE = (90.0, 90.0, 17.5)
TXT_MOUNT = 6.0
# 2.4 inch display, portrait; the rest of the face from the connection drawing of the manual (p3).
TXT_SCREEN = (36.0, 48.5)
TXT_ROW_PITCH = 7.4

# --- Others -------------------------------------------------------------------
# TP-Link TL-WR902AC, 74 x 67 x 22 mm, standing on edge behind the rack. Read against the rack in renders
# from the solved cameras: photo 2 puts it 16 mm nearer to the front than the y 209 measured first, photo 1
# agrees and puts its right side at x -172. Top at Z = 176 +- 8.
# So it stands raised, over the front edge of the HBW adapter board (photo 4 shows a black holder under it).
ROUTER_SIZE = (67.0, 22.0, 74.0)
ROUTER_AT = (-172.0 - ROUTER_SIZE[0] / 2, 192.0 + ROUTER_SIZE[1] / 2, 176.0 - ROUTER_SIZE[2])
# The colour cables of cables.py pass between the two blocks of the holder; their middles, factory X.
ROUTER_HOLDER_X = (-222.0, -173.0)
# Raspberry Pi 4B (board 85 x 56) in a black case, ports to -X (photo 2).
# Photo measurement: centre (-355, 315), about 85 x 62 mm, top at Z = 115 +- 10.
# It stands on the HBW plate; 40 mm case height brings the top to Z 111 (estimate).
GATEWAY_FEET = 0.0
GATEWAY_SIZE = (85.0, 62.0, 40.0)
GATEWAY_AT = (-355.0, 315.0, STATION_PLATE_TOP)
# Where a patch cable leaves the RJ45 plug of each device, factory frame, mm.
# plc.py ends its Pi cable here; the router cable is drawn here from plc.ROUTER_HANDOVER.
LAN_PORTS = {
    "gateway": (GATEWAY_AT[0] - GATEWAY_SIZE[0] / 2 - 14.0, GATEWAY_AT[1] - 18.0, GATEWAY_AT[2] + GATEWAY_FEET + 9.0),
    "router": (ROUTER_AT[0] - ROUTER_SIZE[0] / 2 - 15.0, ROUTER_AT[1], ROUTER_AT[2] + 12.0),
}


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


def tiles(name: str, parent: bpy.types.Object, spots: Sequence[tuple[float, float, float, float]], z: float, colour: str) -> bpy.types.Object:
    """Flat rectangles (x, y, half width, half depth) facing up, as one mesh: two triangles for a solder pad."""
    built = bmesh.new()
    for x, y, half_w, half_d in spots:
        built.faces.new([built.verts.new((x + sx * half_w, y + sy * half_d, z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    return kit.add(name, parent, kit.from_bmesh(name, built), colour)


def label(parent: bpy.types.Object, body: str, at: Point, size: float, turn_deg: float = 0.0, colour: str = "print_white") -> None:
    kit.text(f"label_{body}", parent, body, at, size, colour, (0.0, 0.0, turn_deg))


def build_txt(factory: bpy.types.Object) -> None:
    txt = kit.group("TXT", factory, FROM_DATA_SHEET + "; TXT 4.0 Controller, face from the connection drawing of its manual", TXT_AT)
    width, length, height = TXT_SIZE
    top = TXT_MOUNT + height
    rounded_slab("mounting_frame", txt, (width - 4.0, length - 4.0), 0.0, TXT_MOUNT, 3.0, "connector")
    rounded_slab("housing", txt, (width, length), TXT_MOUNT, top - 1.2, 1.8, "ft_black")
    # The lid is a little smaller than the body; the step catches the light as in photo 3.
    rounded_slab("lid", txt, (width - 1.4, length - 1.4), top - 1.2, top, 1.4, "print_black")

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

    # White USB cable from USB1 at the back, into the aisle between warehouse and gripper robot. Photo 1 shows
    # its dark grey plug at a quarter of the width of the housing.
    plug_x, plug_z = -15.7, TXT_MOUNT + 7.0
    kit.box("usb_plug", txt, (plug_x - 6.0, half, plug_z - 3.5), (plug_x + 6.0, half + 16.0, plug_z + 3.5), "ft_dark_grey", bevel=1.0)
    kit.box("usb_plug_neck", txt, (plug_x - 3.5, half + 15.5, plug_z - 3.0), (plug_x + 3.5, half + 21.0, plug_z + 3.0), "wire_white", bevel=1.0)
    origin = Vector(TXT_AT)
    path = [(plug_x, half + 19.0, plug_z)]
    path += [tuple(Vector(point) - origin) for point in ((-60.5, -228.0, 76.0), (-64.0, -205.0, 65.0), (-70.0, -170.0, 65.0), (-72.0, -60.0, 65.0), (-76.0, 60.0, 65.0))]
    kit.tube("usb_cable", txt, path, 1.9, "wire_white")


def _drawing(px: float, py: float) -> tuple[float, float]:
    """A pixel of the board drawing (occupancy plans p2, 693 x 493 px) in the board frame, mm."""
    return ((px - 22.5) * 0.2 - BOARD_SIZE[0] / 2, BOARD_SIZE[1] / 2 - (py - 46.0) * 0.2)


def _header_length(pins: int) -> float:
    """Box header with two rows at 2.54 mm and a shroud of 3.8 mm at each end."""
    return pins / 2 * 2.54 + 7.6


def build_board(board: bpy.types.Object, size: tuple[float, float], model_pins: tuple[int, ...], seed: int, relays: bool = True) -> None:
    """One adapter board 24V in its own frame, resting on standoffs on Z = 0. Positions from the board drawing."""
    length, depth = size
    half_l, half_d = length / 2, depth / 2
    low, high = STANDOFF, STANDOFF + PCB
    holes = [(sx * (half_l - 5.0), sy * (half_d - 5.0), 0.0) for sx in (-1, 1) for sy in (-1, 1)]
    discs("standoffs", board, holes, 2.6, STANDOFF, "brass", segments=6)
    discs("screws", board, [(x, y, high) for x, y, _ in holes], 2.4, 1.2, "steel", segments=10)
    kit.box("pcb", board, (-half_l, -half_d, low), (half_l, half_d, high), "adapter_pcb")

    header_x, header_y, header_top = _plc_header_local(size)
    header_l, header_w, _ = PLC_HEADER
    kit.box("plc_header", board, (header_x - header_l / 2, header_y - header_w / 2, high), (header_x + header_l / 2, header_y + header_w / 2, header_top), "connector")
    boxes("plc_header_cavity", board, [((header_x - 22.6, header_y - 2.6, header_top - 2.0), (header_x + 22.6, header_y + 2.6, header_top + 0.05))], "rubber")
    pins = [((header_x - 21.6 + 2.54 * pin, header_y + side * 1.27 - 0.32, high), (header_x - 21.0 + 2.54 * pin, header_y + side * 1.27 + 0.32, header_top - 1.5)) for pin in range(17) for side in (-1, 1)]
    boxes("plc_header_pins", board, pins, "brass")
    label(board, "ST1", (header_x - 6.0, header_y - 7.5, high), 1.6)

    # Model headers ST1/ST2 of the station side along the +Y edge, from the left end of the drawing's header row.
    left, _ = _drawing(195.0, 0.0)
    header_y_model = _drawing(0.0, 77.5)[1]
    spans = []
    for pins in model_pins:
        spans.append((left, left + _header_length(pins)))
        left += _header_length(pins) + 2.0
    boxes("model_headers", board, [((x0, header_y_model - 4.45, high), (x1, header_y_model + 4.45, high + 9.0)) for x0, x1 in spans], "connector")
    boxes("model_header_cavities", board, [((x0 + 1.5, header_y_model - 2.4, high + 7.0), (x1 - 1.5, header_y_model + 2.4, high + 9.05)) for x0, x1 in spans], "rubber")

    # Valve clamps V1-V4: two 4-pole blocks at the top left (drawing px 35..188, 46..110).
    clamp_low, clamp_high = _drawing(35.0, 110.0), _drawing(188.0, 46.0)
    boxes("valve_clamps", board, [((clamp_low[0] + 15.6 * block, clamp_low[1], high), (clamp_low[0] + 15.6 * block + 15.0, clamp_high[1], high + 9.0)) for block in range(2)], "terminal_grey")
    # 8 relays (R1-R8, 4 motor channels) in a row across the middle (px 160..545, 195..275).
    relay_low, relay_high = _drawing(160.0, 275.0), _drawing(545.0, 195.0)
    relay_pitch = (relay_high[0] - relay_low[0]) / 8
    if relays:
        boxes("relays", board, [((relay_low[0] + relay_pitch * index + 0.4, relay_low[1], high), (relay_low[0] + relay_pitch * (index + 1) - 0.4, relay_high[1], high + 5.0)) for index in range(8)], "chip")
    # PLC terminals along the -Y edge: seven black blocks with pale openings on the outer side. The official
    # photo from above gives a pitch of 15.6 mm, 14 mm depth and 18 mm of bare board at the +X end; the
    # height is that of the headers beside them (photo 2, estimate).
    strip_x, strip_pitch, strip_y = -half_l + 0.3, 15.6, -half_d + 14.0
    strip_end = strip_x + 7 * strip_pitch
    boxes("terminal_strip", board, [((strip_x + strip_pitch * block + 0.15, -half_d + 0.5, high), (strip_x + strip_pitch * (block + 1) - 0.15, strip_y, high + 9.0)) for block in range(7)], "connector")
    boxes("terminal_openings", board, [((strip_x + 1.95 + 3.9 * pole - 1.3, -half_d + 0.2, high + 3.0), (strip_x + 1.95 + 3.9 * pole + 1.3, -half_d + 2.2, high + 9.1)) for pole in range(28)], "terminal")
    # Voltage regulator and electrolytic capacitors at the right (px 600..660, 110..170).
    discs("capacitors", board, [(*_drawing(630.0, 120.0), high), (*_drawing(645.0, 152.0), high)], 2.6, 7.0, "chip", segments=12)
    chips = [(_drawing(30.0, 300.0), (6.5, 6.0)), (_drawing(560.0, 280.0), (6.0, 6.0)), (_drawing(90.0, 280.0), (6.0, 5.0)), (_drawing(560.0, 200.0), (9.0, 7.0))]
    boxes("chips", board, [((x, y, high), (x + w, y + d, high + 1.8)) for (x, y), (w, d) in chips], "chip")

    # Small SMD parts: a deterministic scatter outside the large parts.
    keep_out = [
        (header_x - 28.0, header_y - 7.0, header_x + 28.0, header_y + 7.0),
        (-half_l, header_y_model - 6.0, half_l, half_d),
        (clamp_low[0] - 1.0, clamp_low[1] - 1.0, clamp_high[0] + 1.0, half_d),
        (-half_l, -half_d, strip_end + 1.0, strip_y + 1.0),
    ] + ([(relay_low[0] - 1.0, relay_low[1] - 1.0, relay_high[0] + 1.0, relay_high[1] + 1.0)] if relays else []) + [(x - 1.0, y - 1.0, x + w + 1.0, y + d + 1.0) for (x, y), (w, d) in chips]
    rng = random.Random(seed)
    parts: dict[str, list] = {"terminal": [], "chip": [], "solder": [], "wire_brown": []}
    for _ in range(int(length * depth / 40.0)):
        x, y = rng.uniform(-half_l + 6.0, half_l - 6.0), rng.uniform(-half_d + 6.0, half_d - 6.0)
        if any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in keep_out):
            continue
        kind = rng.choice(("terminal", "terminal", "chip", "solder", "wire_brown"))
        w, d = (2.0, 1.25) if rng.random() < 0.5 else (1.25, 2.0)
        parts[kind].append(((x, y, high), (x + w, y + d, high + 0.7)))
    for colour, placed in parts.items():
        boxes(f"smd_{colour}", board, placed, colour)
    # Solder pads and vias cover the free area and are what makes the boards glitter in photos 1 and 2.
    # They sit on the 2.54 mm grid of the terminals; which places are taken is a scatter, not the layout.
    pads = []
    for column in range(int(length / 2.54) - 1):
        for row in range(int(depth / 2.54) - 1):
            x, y = -half_l + 2.54 * (column + 1), -half_d + 2.54 * (row + 1)
            taken = rng.random() < 0.42
            half_w, half_h = rng.choice(((0.45, 0.45), (0.6, 0.6), (0.9, 0.55), (0.55, 0.9)))
            if taken and not any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in keep_out):
                pads.append((x, y, half_w, half_h))
    tiles("solder_pads", board, pads, high + 0.04, "solder_pad")
    line = 0.4
    silk = [((-half_l + 2.0, -half_d + 2.0, high), (half_l - 2.0, -half_d + 2.0 + line, high + 0.03))]
    silk += [((x0, header_y_model - 6.0, high), (x1, header_y_model - 6.0 + line, high + 0.03)) for x0, x1 in spans]
    for _ in range(14):
        x, y = rng.uniform(-half_l + 4.0, half_l - 20.0), rng.uniform(-half_d + 4.0, half_d - 4.0)
        silk.append(((x, y, high), (x + rng.uniform(4.0, 16.0), y + line, high + 0.03)))
    boxes("silkscreen", board, silk, "print_white")
    label(board, "POWER", (header_x - header_l / 2 + 6.0, header_y + 6.5, high), 1.6)


def build_adapter_boards(factory: bpy.types.Object) -> None:
    boards = kit.group("ADAPTER_BOARDS", factory, FROM_PHOTOS + "; layout from the adapter board drawing of the occupancy plans")
    for index, (name, ((x, y, surface), turn_deg)) in enumerate(ADAPTER_BOARDS.items()):
        board = kit.group(name, boards, FROM_PHOTOS, (x, y, surface), turn_deg)
        board["plc_header"] = RIBBON_HEADERS[name]
        build_board(board, BOARD_SIZES[name], MODEL_HEADER_PINS[name], seed=index + 1, relays=name not in BOARDS_WITHOUT_RELAYS)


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


def build_router(factory: bpy.types.Object) -> None:
    router = kit.group("ROUTER", factory, FROM_DATA_SHEET + "; TP-Link TL-WR902AC, 74 x 67 x 22 mm; position measured in photos 1, 2, 4", ROUTER_AT)
    width, depth, height = ROUTER_SIZE
    _upright_slab("housing", router, width, height, -depth / 2, depth / 2, 9.0, 2.0, "router_white")
    # Glossy front inside a white rim, with the small LED column near its right edge (photo 1).
    _upright_slab("front", router, width - 4.0, height - 4.0, -depth / 2 - 0.2, -depth / 2 + 1.0, 7.5, 0.0, "router_face", foot=2.0)
    boxes("leds", router, [((width / 2 - 11.0, -depth / 2 - 0.4, z), (width / 2 - 10.0, -depth / 2 + 0.5, z + 1.3)) for z in (47.0, 43.5, 40.0)], "led_green")
    # Print on the top and the mode switch on the side to the PLC (photo 2).
    boxes("print", router, [((-14.0, y, height), (14.0, y + 0.7, height + 0.05)) for y in (-2.0, 0.0, 2.0)], "terminal_grey")
    kit.box("mode_switch", router, (-width / 2 - 0.2, -3.0, 41.0), (-width / 2 + 0.5, 3.0, 47.0), "terminal_grey")
    # Holder: two black 15 mm blocks from the HBW plate up to the router (estimate).
    lift = ROUTER_AT[2] - STATION_PLATE_TOP
    boxes("holder", router, [((x - ROUTER_AT[0] - 7.5, -depth / 2 + 2.0, -lift), (x - ROUTER_AT[0] + 7.5, depth / 2 - 2.0, 0.5)) for x in ROUTER_HOLDER_X], "ft_black")
    # Side to the PLC: micro-USB power from the Pi above, RJ45 below (photo 2).
    kit.box("lan_port", router, (-width / 2 - 0.4, -6.0, 6.0), (-width / 2 + 0.5, 6.0, 18.0), "rubber")
    kit.box("lan_plug", router, (-width / 2 - 16.0, -5.5, 7.0), (-width / 2 + 0.2, 5.5, 17.0), "wire_white", bevel=1.0)
    kit.box("usb_plug", router, (-width / 2 - 12.0, -4.0, 26.0), (-width / 2 + 0.2, 4.0, 32.0), "wire_grey", bevel=0.8)
    # LAN cable from the hand-over point of the PLC patch cable (plc.py) to the plug.
    origin = Vector(ROUTER_AT)
    start = Vector(plc.ROUTER_HANDOVER)
    port = Vector(LAN_PORTS["router"])
    route = [
        start,
        (start.x + 25.0, start.y + 2.0, STATION_PLATE_TOP + 4.0),
        (-330.0, start.y + 2.0, STATION_PLATE_TOP + 4.0),
        (port.x - 25.0, port.y + 15.0, STATION_PLATE_TOP + 8.0),
        (port.x - 8.0, port.y, port.z - 12.0),
        port + Vector((1.0, 0.0, 0.0)),
    ]
    kit.tube("lan_cable", router, [tuple(Vector(point) - origin) for point in route], 2.6, "wire_white")


def build_gateway(factory: bpy.types.Object) -> None:
    gateway = kit.group("IOT_GATEWAY", factory, FROM_PHOTOS + "; a Raspberry Pi 4B (board 85 x 56 mm) in a black case; position measured in photos 1, 2", GATEWAY_AT)
    length, depth, _ = GATEWAY_SIZE
    half_l, half_d = length / 2, depth / 2
    floor, height = GATEWAY_FEET, GATEWAY_SIZE[2]
    kit.box("case", gateway, (-half_l, -half_d, floor), (half_l, half_d, height), "black_plate", bevel=2.5)
    # Honeycomb vents above the ports; the lid is plain (photo 2).
    for index in range(13):
        y, z = -6.0 + 2.0 * index, 27.0 + 4.0 * (index % 2)
        kit.cylinder(f"vent_front_{index}", gateway, (-half_l - 0.15, y, z), (-half_l + 0.2, y, z), 2.0, "rubber", segments=6)
    # Port end of the Pi 4B: USB 2 (black) and USB 3 (blue) stacks, Gigabit Ethernet.
    x_face = -half_l - 0.3
    for name, y, colour in (("usb2", 18.0, "chip"), ("usb3", 0.0, "ft_blue")):
        kit.box(f"{name}_port", gateway, (x_face, y - 7.0, floor + 4.0), (x_face + 0.6, y + 7.0, floor + 20.0), "steel")
        # Two sockets, one over the other, each with its tongue at the top.
        for level, z in enumerate((floor + 5.5, floor + 13.0)):
            kit.box(f"{name}_socket_{level + 1}", gateway, (x_face - 0.05, y - 6.0, z), (x_face + 0.6, y + 6.0, z + 5.5), "rubber")
            kit.box(f"{name}_tongue_{level + 1}", gateway, (x_face - 0.15, y - 5.0, z + 3.0), (x_face + 0.6, y + 5.0, z + 4.8), colour)
    kit.box("ethernet_port", gateway, (x_face, -26.0, floor + 4.0), (x_face + 0.6, -10.0, floor + 18.0), "steel")
    kit.box("ethernet_led", gateway, (x_face - 0.2, -12.5, floor + 15.0), (x_face + 0.6, -10.5, floor + 16.5), "led_yellow")
    # RJ45 plug; plc.py draws its cable from LAN_PORTS["gateway"].
    kit.box("lan_plug", gateway, (x_face - 14.0, -24.0, floor + 5.0), (x_face, -12.0, floor + 13.0), "wire_white", bevel=1.0)
    # USB cable to the router, which the Pi powers (commissioning p3).
    # Photo 2: a near-white plug in the lower USB 3 socket, right beside the network plug.
    kit.box("usb_plug", gateway, (x_face - 14.0, -6.0, floor + 5.0), (x_face, 6.0, floor + 12.0), "wire_white", bevel=1.0)
    origin = Vector(GATEWAY_AT)
    router_x = ROUTER_AT[0] - ROUTER_SIZE[0] / 2 - 11.0
    route = [
        (GATEWAY_AT[0] - half_l - 26.0, GATEWAY_AT[1] - 4.0, STATION_PLATE_TOP + 6.0),
        (GATEWAY_AT[0] - half_l - 20.0, GATEWAY_AT[1] - 50.0, STATION_PLATE_TOP + 3.0),
        (-300.0, ROUTER_AT[1] + 10.0, STATION_PLATE_TOP + 3.0),
        (router_x - 25.0, ROUTER_AT[1], ROUTER_AT[2] + 10.0),
        (router_x, ROUTER_AT[1], ROUTER_AT[2] + 29.0),
    ]
    path = [(x_face - 13.0, 0.0, floor + 9.0)] + [tuple(Vector(point) - origin) for point in route]
    kit.tube("usb_cable", gateway, path, 2.0, "wire_white")


def build(factory: bpy.types.Object) -> None:
    build_txt(factory)
    build_gateway(factory)
    build_router(factory)
    build_adapter_boards(factory)
