"""CABLES: the electrical cabling of the factory (pneumatic hoses are drawn by pneumatics.py).

Every cable is a named Route: a kind, a size, control points and, for flat
cables, which way the flat side faces at each point. A control point with
two numbers lies on whatever is below it (SURFACES, the adapter boards and
the cables drawn before it); one with three numbers is held at that height
(a plug, a motor, a cable hanging in the air). Moving a cable means editing
its points, not code.

Positions are read off the photos of our factory and checked against the
footprints of the 9 V CAD; the cables do not follow a wiring plan.
"""

import math
import random
from dataclasses import dataclass
from typing import Sequence

import bpy
from mathutils import Vector

import kit
from kit import FROM_PHOTOS, STATION_PLATE_TOP, TRAY_TOP
from parts import base, electronics

Point = Sequence[float]
UP = (0.0, 0.0, 1.0)
DOWN = (0.0, 0.0, -1.0)

# 34-wire flat cable on a 1.27 mm pitch (the PLC header of the adapter board is 17 x 2), about 1.2 mm thick.
GREY_WIDTH = 43.0
RIBBON_THICKNESS = 1.2
# Colour-coded flat cable to the models: ten wires, photo 2.
RAINBOW_WIDTH = 13.0
# fischertechnik single wire is about 2 mm over the insulation (photos); drawn thinner so the loops read as wire.
WIRE_RADIUS = 0.75
USB_RADIUS = 2.0
LAN_RADIUS = 2.6

# (x_low, x_high, y_low, y_high, top) of what a cable may rest on: plates and rails
# are footprints of the 9 V CAD, the PLC plates come from base.py, the VGR valve
# block is the low part the cable to the sorting line crosses in photo 5.
SURFACES: tuple[tuple[float, float, float, float, float], ...] = (
    (base.TRAY_X[0], base.TRAY_X[1], base.TRAY_Y[0], base.TRAY_Y[1], TRAY_TOP),
    (*(base.PLC_LOWER[0][0], base.PLC_LOWER[1][0]), *(base.PLC_LOWER[0][1], base.PLC_LOWER[1][1]), base.PLC_LOWER_TOP),
    (*(base.PLC_UPPER[0][0], base.PLC_UPPER[1][0]), *(base.PLC_UPPER[0][1], base.PLC_UPPER[1][1]), base.PLC_PLATE_TOP),
    (-391.0, -132.0, -264.0, 313.0, STATION_PLATE_TOP),
    (-32.0, 155.0, -203.0, 56.0, STATION_PLATE_TOP),
    (-59.0, 181.0, -343.0, -223.0, STATION_PLATE_TOP),
    (-32.0, 155.0, 97.0, 356.0, STATION_PLATE_TOP),
    (193.0, 380.0, 97.0, 356.0, STATION_PLATE_TOP),
    (194.0, 453.0, -309.0, 73.0, STATION_PLATE_TOP),
    # Black link rails between the stations.
    (-150.0, -30.0, 100.0, 118.0, 87.0),
    (-150.0, -30.0, -94.0, -80.0, 84.0),
    (-30.0, 300.0, 70.0, 116.0, 91.0),
    (92.0, 155.0, -201.0, 54.0, 97.0),
)

HBW_1, HBW_2, VGR, SLD, MPO = (
    "adapter_board_HBW_1",
    "adapter_board_HBW_2",
    "adapter_board_VGR",
    "adapter_board_SLD",
    "adapter_board_MPO",
)


def _board_frame(board: str) -> tuple[float, float, float, float, float]:
    """Centre x, y, top of the board, half size along factory X and Y."""
    (x, y, surface), turn_deg = electronics.ADAPTER_BOARDS[board]
    length, depth = electronics.BOARD_SIZES[board]
    quarter = round(turn_deg) % 180 == 90
    half_x, half_y = (depth / 2, length / 2) if quarter else (length / 2, depth / 2)
    return x, y, surface + electronics.STANDOFF + electronics.PCB, half_x, half_y


def _board_rectangles() -> list[tuple[float, float, float, float, float]]:
    found = []
    for board in electronics.ADAPTER_BOARDS:
        x, y, top, half_x, half_y = _board_frame(board)
        found.append((x - half_x, x + half_x, y - half_y, y + half_y, top))
    return found


def header(board: str) -> tuple[float, float, float]:
    """Top centre of the PLC header of a board, where the grey cable plugs in."""
    headers = getattr(electronics, "RIBBON_HEADERS", None)
    if isinstance(headers, dict) and board in headers:
        return tuple(float(value) for value in headers[board][:3])
    x, y, top, _, _ = _board_frame(board)
    return (x, y, top + 9.0)


def board_edge(board: str, side: str, along: float = 0.0) -> tuple[float, float, float]:
    """A point on top of a board, just inside the middle of one side (sides in the frame of the factory)."""
    x, y, top, half_x, half_y = _board_frame(board)
    inset = 5.0
    top += 4.0
    return {
        "west": (x - half_x + inset, y + along, top),
        "east": (x + half_x - inset, y + along, top),
        "south": (x + along, y - half_y + inset, top),
        "north": (x + along, y + half_y - inset, top),
    }[side]


# Cables lie on the cables drawn before them: a coarse grid of the top of every flat cable so far.
BED_CELL = 4.0
_bed: dict[tuple[int, int], float] = {}
_surface_cache: list = []


def _cell(x: float, y: float) -> tuple[int, int]:
    return (math.floor(x / BED_CELL), math.floor(y / BED_CELL))


def support(x: float, y: float) -> float:
    if not _surface_cache:
        _surface_cache.extend(SURFACES)
        _surface_cache.extend(_board_rectangles())
    under = max((top for x0, x1, y0, y1, top in _surface_cache if x0 <= x <= x1 and y0 <= y <= y1), default=TRAY_TOP)
    return max(under, _bed.get(_cell(x, y), under))


def _lay_in_bed(path: list[Vector], normals: list[Vector], width: float, thickness: float) -> None:
    tangents = kit._tangents(path)
    for centre, normal, tangent in zip(path, normals, tangents):
        if abs(normal.z) < 0.7:
            continue
        side = Vector((-tangent.y, tangent.x, 0.0))
        if side.length < 1e-6:
            continue
        side.normalize()
        steps = max(1, math.ceil(width / (BED_CELL * 0.75)))
        for step in range(steps + 1):
            spot = centre + side * (-width / 2 + width * step / steps)
            key = _cell(spot.x, spot.y)
            _bed[key] = max(_bed.get(key, 0.0), centre.z + thickness / 2)


# ---------------------------------------------------------------- route data


@dataclass
class Route:
    name: str
    kind: str  # "ribbon", "wire", "pair", "usb", "lan"
    size: float  # width of a flat cable, radius of a round one
    colours: str | tuple[str, ...]
    points: list[Point]
    normals: list[Point] | None = None
    # Plug at the start and the end: a colour name for a fischertechnik plug, "idc" for a flat-cable connector.
    plugs: tuple[str | None, str | None] = (None, None)


def sag(start: Point, end: Point, drop: float, bow: float = 0.0, pieces: int = 4) -> list[tuple[float, float, float]]:
    """Inner points of a cable hung between two held points: it drops by drop at the middle and bows sideways by bow."""
    a, b = Vector(start), Vector(end)
    run = b - a
    sideways = Vector((-run.y, run.x, 0.0))
    sideways = sideways.normalized() if sideways.length > 1e-6 else Vector((1.0, 0.0, 0.0))
    found = []
    for piece in range(1, pieces):
        t = piece / pieces
        bend = 4.0 * t * (1.0 - t)
        found.append(tuple(a + run * t - Vector((0.0, 0.0, drop * bend)) + sideways * bow * bend))
    return found


def fold(at: Point, heading_in_deg: float, heading_out_deg: float, width: float, lead: float = 25.0, upside_down: bool = False):
    """Control points and normals of a flat cable folded over itself to change direction.

    A ribbon on a table cannot bend sideways; it turns by folding and at the
    crease rolls over its edge. Returns (points, normals) for: before the
    crease, the crease (on edge, so lifted by about half its width), after the
    crease (now the other face up).
    """
    into = Vector((math.cos(math.radians(heading_in_deg)), math.sin(math.radians(heading_in_deg)), 0.0))
    out = Vector((math.cos(math.radians(heading_out_deg)), math.sin(math.radians(heading_out_deg)), 0.0))
    crease_facing = into - out
    crease_facing = crease_facing.normalized() if crease_facing.length > 1e-6 else Vector((-into.y, into.x, 0.0))
    x, y = at[0], at[1]
    points = [
        (x - into.x * lead, y - into.y * lead),
        (x, y, support(x, y) + 0.4 * width),
        (x + out.x * lead, y + out.y * lead),
    ]
    before, after = (DOWN, UP) if upside_down else (UP, DOWN)
    return points, [before, tuple(crease_facing), after]


def twist(at: Point, heading_deg: float, width: float, turn: float = 1.0):
    """(point, normal) where a ribbon in a loose half twist stands on its edge."""
    side = Vector((-math.sin(math.radians(heading_deg)), math.cos(math.radians(heading_deg)), 0.0)) * turn
    return (at[0], at[1], support(at[0], at[1]) + 0.45 * width), tuple(side)


# ---------------------------------------------------------------- drawing


def _lowest_reach(normal: Vector, tangent: Vector, width: float, thickness: float) -> float:
    side = tangent.cross(normal)
    side = side.normalized() if side.length > 1e-6 else Vector((1.0, 0.0, 0.0))
    return 0.5 * width * abs(side.z) + 0.5 * thickness * abs(normal.z)


def _support_under(centre: Vector, side: Vector, width: float) -> float:
    return max(support(*(centre + side * offset).xy) for offset in (-0.5 * width, -0.25 * width, 0.0, 0.25 * width, 0.5 * width))


def _drape(route: Route, width: float, thickness: float, step: float) -> tuple[list[Vector], list[Vector]]:
    """Dense points and normals of a route that rests on what is below wherever it is not held."""
    control = [
        Vector(point) if len(point) >= 3 else Vector((point[0], point[1], support(point[0], point[1]) + 0.5 * thickness))
        for point in route.points
    ]
    hints = [Vector(normal).normalized() for normal in (route.normals or [UP] * len(control))]
    if len(hints) != len(control):
        raise ValueError(f"{route.name}: one normal for every point")
    held = [len(point) >= 3 for point in route.points]
    path, where = kit._spline(control, step)
    tangents = kit._tangents(path)
    normals, needed = [], []
    for centre, tangent, at in zip(path, tangents, where):
        span = min(int(at), len(hints) - 2)
        facing = hints[span].lerp(hints[span + 1], at - span)
        facing = facing.normalized() if facing.length > 1e-6 else Vector(UP)
        normals.append(facing)
        side = Vector((-tangent.y, tangent.x, 0.0))
        side = side.normalized() if side.length > 1e-6 else Vector((1.0, 0.0, 0.0))
        needed.append(_support_under(centre, side, width) + _lowest_reach(facing, tangent, width, thickness))
    # A cable over an edge does not follow the step: it bridges it. Take the
    # highest support within reach, then average over the same reach; every
    # point stays at least as high as its own support.
    reach = max(1, round(10.0 / step))
    widest = [max(needed[max(0, i - reach) : i + reach + 1]) for i in range(len(needed))]
    smooth = [sum(widest[max(0, i - reach) : i + reach + 1]) / len(widest[max(0, i - reach) : i + reach + 1]) for i in range(len(widest))]
    for index, centre in enumerate(path):
        near_held = any(held[k] and abs(where[index] - k) < 0.5 for k in range(len(held)))
        centre.z = max(centre.z, needed[index] if near_held else smooth[index])
    return path, normals


def draw_ribbon(route: Route, parent: bpy.types.Object) -> None:
    # Ten strands cost ten times the faces; the narrow colour cables bend gently and take a longer step.
    step = 4.0 if isinstance(route.colours, str) else 6.0
    path, normals = _drape(route, route.size, RIBBON_THICKNESS, step)
    kit.ribbon(route.name, parent, path, route.size, route.colours, normals=normals, thickness=RIBBON_THICKNESS, step=step)
    _lay_in_bed(path, normals, route.size, RIBBON_THICKNESS)
    for end, plug in ((0, route.plugs[0]), (-1, route.plugs[1])):
        if plug == "idc":
            inward = path[1] - path[0] if end == 0 else path[-2] - path[-1]
            _idc_plug(f"{route.name}_plug_{'start' if end == 0 else 'end'}", parent, path[end], inward, route.size)


def _idc_plug(name: str, parent: bpy.types.Object, at: Vector, inward: Vector, width: float) -> None:
    """Press-on connector at the end of a flat cable: a black block a little wider than the cable, sitting on the header."""
    across = math.degrees(math.atan2(inward.y, inward.x)) if Vector((inward.x, inward.y)).length > 1e-6 else 0.0
    holder = kit.group(name, parent, FROM_PHOTOS, (at.x, at.y, at.z - 2.0), across)
    kit.box("body", holder, (-5.0, -width / 2 - 3.0, -4.0), (3.0, width / 2 + 3.0, 6.0), "connector", bevel=0.6)


def _round_path(route: Route) -> list[Vector]:
    path, _ = _drape(route, 2.0 * route.size, 2.0 * route.size, max(2.5, 2.0 * route.size))
    return path


def draw_round(route: Route, parent: bpy.types.Object) -> None:
    if route.kind == "pair":
        _draw_pair(route, parent)
    else:
        kit.tube(route.name, parent, _round_path(route), route.size, route.colours, sides=8, step=max(3.0, 2.5 * route.size))
    # Only the end at the part carries a plug; the other end disappears into the flat cable or a socket.
    if route.plugs[0] is not None and len(route.points[0]) >= 3:
        _ft_plug(f"{route.name}_plug", parent, Vector(route.points[0]), route.plugs[0])


def _draw_pair(route: Route, parent: bpy.types.Object) -> None:
    """Two wires twisted about each other, as fischertechnik cables are twisted by hand in the photos."""
    centre_line = _drape(route, 4.0 * route.size, 4.0 * route.size, 1.5)[0]
    tangents = kit._tangents(centre_line)
    across = tangents[0].orthogonal().normalized()
    pitch = 9.0
    strands: list[list[Vector]] = [[], []]
    travelled = 0.0
    for index, (centre, tangent) in enumerate(zip(centre_line, tangents)):
        if index:
            travelled += (centre - centre_line[index - 1]).length
        across = (across - across.dot(tangent) * tangent).normalized()
        other = tangent.cross(across)
        angle = 2.0 * math.pi * travelled / pitch
        offset = route.size * (math.cos(angle) * across + math.sin(angle) * other)
        strands[0].append(centre + offset)
        strands[1].append(centre - offset)
    colours = route.colours if isinstance(route.colours, tuple) else (route.colours, route.colours)
    for strand, colour in zip(strands, colours):
        kit.tube(f"{route.name}_{colour}", parent, strand[::2], route.size, colour, sides=6, step=2.0)


def _ft_plug(name: str, parent: bpy.types.Object, at: Vector, colour: str) -> None:
    """fischertechnik plug: a small box where the wire meets the part (green or red in the photos)."""
    kit.box(name, parent, (at.x - 2.5, at.y - 2.5, at.z - 3.5), (at.x + 2.5, at.y + 2.5, at.z + 3.5), colour, bevel=0.4)


# ---------------------------------------------------------------- the routes

# Photo 2: the grey cables come off the back of the leaned PLC, low on the side towards the
# warehouse, drop onto its lower plate and cross the warehouse plate in front of its two boards.
PLC_BACK_X = -478.0
# Stacked a few millimetres apart so that every cable shows an edge, as in photo 2.
BUNDLE_Y = (250.0, 256.0, 262.0, 268.0, 274.0)


def _from_plc(index: int, east_x: float) -> list[Point]:
    y = BUNDLE_Y[index]
    return [
        (PLC_BACK_X, y - 70.0, TRAY_TOP + 46.0),
        (PLC_BACK_X + 14.0, y - 52.0),
        (-446.0, y - 22.0),
        (-410.0, y - 4.0),
        (-372.0, y + 1.0),
        (-330.0, y - 2.0 + index),
        (east_x, y + 2.0 - index),
    ]


def _into_header(board: str, heading_deg: float, lift: float = 6.0) -> list[Point]:
    """Last points of a grey cable: over the board and down into its header from heading_deg."""
    x, y, z = header(board)
    back = Vector((math.cos(math.radians(heading_deg)), math.sin(math.radians(heading_deg)), 0.0))
    return [
        (x - back.x * 34.0, y - back.y * 34.0, z + lift),
        (x - back.x * 6.0, y - back.y * 6.0, z + 2.0),
    ]


def grey_routes() -> list[Route]:
    grey = "ribbon_grey"
    routes = []
    hbw_1 = header(HBW_1)
    routes.append(
        Route(
            "ribbon_grey_PLC_HBW_1",
            "ribbon",
            GREY_WIDTH,
            grey,
            _from_plc(0, -350.0) + [(hbw_1[0] - 6.0, hbw_1[1] - 46.0)] + _into_header(HBW_1, 90.0),
            plugs=("idc", "idc"),
        )
    )
    hbw_2 = header(HBW_2)
    routes.append(
        Route(
            "ribbon_grey_PLC_HBW_2",
            "ribbon",
            GREY_WIDTH,
            grey,
            _from_plc(1, -270.0) + [(-226.0, 262.0), (hbw_2[0] + 8.0, hbw_2[1] - 44.0)] + _into_header(HBW_2, 85.0),
            plugs=("idc", "idc"),
        )
    )

    # Photo 1: the cables to the middle come out past the warehouse and lie in loose folds in the aisle behind it.
    fold_points, fold_normals = fold((-104.0, 262.0), 0.0, -95.0, GREY_WIDTH)
    twist_point, twist_normal = twist((-96.0, 170.0), -85.0, GREY_WIDTH)
    points = _from_plc(2, -230.0) + [(-170.0, 266.0)] + fold_points + [
        (-100.0, 210.0),
        twist_point,
        (-84.0, 136.0),
        (-62.0, 108.0),
        (-26.0, 112.0),
        *_into_header(VGR, -90.0, 10.0),
    ]
    normals = [UP] * 8 + fold_normals + [DOWN, twist_normal, UP, UP, UP, UP, UP]
    routes.append(Route("ribbon_grey_PLC_VGR", "ribbon", GREY_WIDTH, grey, points, normals, plugs=("idc", "idc")))

    # Photos 3 and 5: one runs across the middle, over the gripper robot's board and the rail behind it, to the sorting line.
    fold_points, fold_normals = fold((-118.0, 150.0), -90.0, -10.0, GREY_WIDTH, lead=22.0)
    points = _from_plc(3, -200.0) + [(-150.0, 262.0), (-124.0, 230.0)] + fold_points + [
        (-50.0, 134.0),
        (10.0, 128.0, 95.0),
        (70.0, 122.0, 95.0),
        (120.0, 100.0),
        (160.0, 62.0),
        (196.0, 22.0),
        (222.0, -4.0),
        *_into_header(SLD, 0.0, 8.0),
    ]
    normals = [UP] * 9 + fold_normals + [DOWN] * (len(points) - 12)
    routes.append(Route("ribbon_grey_PLC_SLD", "ribbon", GREY_WIDTH, grey, points, normals, plugs=("idc", "idc")))

    # Along the back edge behind the oven to the narrow board in the gap of the multi-processing station.
    points = _from_plc(4, -180.0) + [
        (-130.0, 290.0),
        (-96.0, 340.0),
        (-40.0, 356.0),
        (60.0, 352.0),
        (124.0, 344.0),
        (140.0, 312.0),
        *_into_header(MPO, 0.0, 8.0),
    ]
    routes.append(Route("ribbon_grey_PLC_MPO", "ribbon", GREY_WIDTH, grey, points, plugs=("idc", "idc")))
    return routes


def rainbow_routes() -> list[Route]:
    rb = tuple(kit.RAINBOW)
    routes = [
        # Photo 2: flat along the warehouse plate, under the rack to the conveyor at the front.
        Route(
            "ribbon_rainbow_HBW_rack",
            "ribbon",
            RAINBOW_WIDTH,
            rb,
            [board_edge(HBW_2, "south", -50.0), (-232.0, 270.0), (-210.0, 236.0), (-196.0, 170.0), (-198.0, 90.0), (-194.0, 10.0), (-212.0, -60.0), (-200.0, -96.0), (-196.0, -108.0, 80.0)],
        ),
        # Photo 1: beside the rack, along the edge of the warehouse plate.
        Route(
            "ribbon_rainbow_HBW_edge",
            "ribbon",
            RAINBOW_WIDTH,
            rb,
            [board_edge(HBW_2, "south", 48.0), (-138.0, 270.0), (-140.0, 220.0), (-140.0, 150.0), (-166.0, 90.0), (-170.0, 0.0), (-162.0, -60.0), (-146.0, -96.0), (-140.0, -108.0, 82.0)],
        ),
        # Photo 2: the crane of the warehouse is fed along the back of its plate.
        Route(
            "ribbon_rainbow_HBW_crane",
            "ribbon",
            RAINBOW_WIDTH,
            rb,
            [board_edge(HBW_1, "south", -40.0), (-366.0, 270.0), (-382.0, 240.0), (-380.0, 200.0), (-366.0, 176.0, 96.0)],
        ),
        Route(
            "ribbon_rainbow_VGR",
            "ribbon",
            RAINBOW_WIDTH,
            rb,
            [board_edge(VGR, "south", 30.0), (40.0, 30.0), (-8.0, 22.0), (-16.0, -10.0), (-10.0, -40.0), (2.0, -60.0, 80.0)],
        ),
        Route(
            "ribbon_rainbow_DPS",
            "ribbon",
            RAINBOW_WIDTH,
            rb,
            [board_edge(VGR, "west", -20.0), (-74.0, 60.0), (-80.0, 0.0), (-70.0, -60.0), (-52.0, -130.0), (-46.0, -196.0), (-30.0, -230.0), (6.0, -236.0, 80.0)],
        ),
        Route(
            "ribbon_rainbow_SLD_ramp",
            "ribbon",
            RAINBOW_WIDTH,
            rb,
            [board_edge(SLD, "south", -20.0), (224.0, -96.0), (222.0, -160.0), (218.0, -230.0), (226.0, -292.0), (240.0, -300.0, 80.0)],
        ),
        Route(
            "ribbon_rainbow_SLD_entry",
            "ribbon",
            RAINBOW_WIDTH,
            rb,
            [board_edge(SLD, "north", 20.0), (276.0, 56.0), (300.0, 62.0, 78.0)],
        ),
        Route(
            "ribbon_rainbow_MPO_oven",
            "ribbon",
            RAINBOW_WIDTH,
            rb,
            [board_edge(MPO, "west", 30.0), (140.0, 320.0), (126.0, 304.0), (128.0, 290.0, 80.0)],
        ),
        Route(
            "ribbon_rainbow_MPO_conveyor",
            "ribbon",
            RAINBOW_WIDTH,
            rb,
            [board_edge(MPO, "north"), (190.0, 348.0), (250.0, 344.0), (330.0, 330.0), (356.0, 312.0, 78.0)],
        ),
    ]
    for route in routes:
        route.plugs = ("idc", None)
    return routes


def network_routes() -> list[Route]:
    """USB of the TXT controller and the white patch cable from gateway to router (photos 1, 2, 4).

    The patch cables into the PLC CPU are drawn by plc.py.
    """
    txt_x, txt_y, txt_floor = electronics.TXT_AT
    txt_back = txt_y + electronics.TXT_SIZE[1] / 2
    txt_top = txt_floor + getattr(electronics, "TXT_MOUNT", 0.0) + electronics.TXT_SIZE[2]
    gx, gy, gz = electronics.GATEWAY_AT
    g_half_x, g_half_y = electronics.GATEWAY_SIZE[0] / 2, electronics.GATEWAY_SIZE[1] / 2
    port_z = gz + 12.0
    rx, ry, rz = electronics.ROUTER_AT
    r_half_x = electronics.ROUTER_SIZE[0] / 2
    return [
        Route(
            "usb_TXT",
            "usb",
            USB_RADIUS,
            "wire_white",
            [
                (txt_x - 6.0, txt_back - 4.0, txt_top + 2.0),
                (txt_x - 10.0, txt_back + 12.0, txt_top),
                (-56.0, -196.0),
                (-46.0, -140.0),
                (-44.0, -60.0),
                (-50.0, 10.0),
                (-70.0, 60.0),
                (-90.0, 120.0),
                (-118.0, 200.0),
                (-150.0, 236.0),
                (-210.0, 228.0),
                (-290.0, 240.0),
                (-340.0, 256.0),
                (-392.0, 276.0),
                (gx + g_half_x + 12.0, gy - 18.0),
                (gx + g_half_x - 2.0, gy - 12.0, port_z),
            ],
        ),
        Route(
            "lan_gateway_router",
            "lan",
            LAN_RADIUS,
            "wire_white",
            [
                (gx + g_half_x - 2.0, gy + 10.0, port_z),
                (gx + g_half_x + 16.0, gy + 6.0),
                (-392.0, 290.0),
                (-360.0, 280.0),
                (-300.0, 282.0),
                (-246.0, 276.0),
                (rx - r_half_x - 14.0, ry + 14.0),
                (rx - r_half_x + 2.0, ry, rz + 14.0),
            ],
        ),
    ]


# Parts with a cable of their own, per station: where the station's flat cable ends (the wires go there),
# and the (x, y, z) of the plug on each part, read off the 9 V CAD footprints of motors, switches and light barriers.
COMPONENTS: dict[str, tuple[tuple[float, float, float], list[tuple[float, float, float]]]] = {
    "HBW_crane": (
        (-366.0, 176.0, 96.0),
        [(-344.0, 236.0, 112.0), (-336.0, 214.0, 120.0), (-352.0, 180.0, 104.0)],
    ),
    "HBW_conveyor": (
        (-170.0, -108.0, 80.0),
        [(-246.0, -116.0, 186.0), (-141.0, -116.0, 186.0), (-186.0, -120.0, 200.0), (-246.0, -186.0, 184.0), (-141.0, -186.0, 184.0), (-165.0, -206.0, 106.0)],
    ),
    "VGR": (
        (2.0, -60.0, 80.0),
        [(42.0, -46.0, 96.0), (22.0, -62.0, 118.0), (46.0, -50.0, 110.0), (30.0, -182.0, 326.0), (122.0, -140.0, 330.0), (60.0, -150.0, 250.0)],
    ),
    "DPS": (
        (6.0, -236.0, 80.0),
        [(28.0, -316.0, 110.0), (79.0, -316.0, 110.0), (113.0, -294.0, 96.0), (166.0, -282.0, 110.0), (208.0, -304.0, 156.0)],
    ),
    "SLD": (
        (240.0, -300.0, 80.0),
        [(256.0, -290.0, 96.0), (256.0, -240.0, 96.0), (271.0, -236.0, 96.0), (271.0, -176.0, 96.0), (256.0, -172.0, 96.0), (256.0, -118.0, 96.0)],
    ),
    "SLD_entry": (
        (300.0, 62.0, 78.0),
        [(323.0, 100.0, 125.0), (369.0, 100.0, 125.0), (311.0, 74.0, 100.0), (399.0, 40.0, 100.0)],
    ),
    "MPO": (
        (356.0, 312.0, 78.0),
        [(369.0, 296.0, 100.0), (384.0, 112.0, 126.0), (308.0, 112.0, 126.0), (327.0, 256.0, 100.0), (289.0, 156.0, 122.0), (231.0, 250.0, 104.0), (230.0, 285.0, 200.0)],
    ),
    "SSC": (
        (128.0, 290.0, 80.0),
        [(-21.0, 260.0, 244.0), (-28.0, 241.0, 270.0), (-28.0, 196.0, 270.0), (112.0, 238.0, 250.0), (53.0, 190.0, 176.0)],
    ),
}
WIRE_COLOURS = ("wire_orange", "wire_yellow", "wire_green", "wire_blue", "wire_red", "wire_white")
PLUG_COLOURS = ("ft_green", "ft_red")


def wire_routes() -> list[Route]:
    """Cables from each part to where the flat cable of its station ends, with slack (seeded: the same every build)."""
    chance = random.Random(24)
    routes = []
    for station, (collector, parts) in COMPONENTS.items():
        for index, part in enumerate(parts):
            start = Vector(part)
            end = Vector(collector) + Vector((chance.uniform(-5.0, 5.0), chance.uniform(-5.0, 5.0), 0.0))
            out = Vector((chance.uniform(-1.0, 1.0), chance.uniform(-1.0, 1.0), 0.0))
            out = out.normalized() * chance.uniform(12.0, 22.0)
            # Out of the plug first, then a loop hanging below the straight line, as loose wires do.
            middle = sag(start + out, end + Vector((0.0, 0.0, 6.0)), chance.uniform(6.0, 16.0), chance.uniform(-25.0, 25.0), 3)
            points = [tuple(start), tuple(start + out * 0.6 + Vector((0.0, 0.0, -2.0))), *middle, tuple(end)]
            pair = chance.random() < 0.6
            first, second = chance.sample(WIRE_COLOURS, 2)
            routes.append(
                Route(
                    f"wire_{station}_{index + 1}",
                    "pair" if pair else "wire",
                    WIRE_RADIUS,
                    (first, second) if pair else first,
                    points,
                    plugs=(PLUG_COLOURS[index % 2], None),
                )
            )
    return routes


def routes() -> list[Route]:
    return grey_routes() + rainbow_routes() + network_routes() + wire_routes()


def build(factory: bpy.types.Object) -> None:
    _bed.clear()
    _surface_cache.clear()
    cables = kit.group("CABLES", factory, FROM_PHOTOS + "; routes are examples, not a wiring plan")
    holders = {
        name: kit.group(f"CABLES_{name}", cables, FROM_PHOTOS)
        for name in ("RIBBONS", "NETWORK", "WIRES")
    }
    # Order matters: the flat cables lie on the tray, the round ones on top of them.
    for route in routes():
        if route.kind == "ribbon":
            draw_ribbon(route, holders["RIBBONS"])
        elif route.kind in ("usb", "lan"):
            draw_round(route, holders["NETWORK"])
        else:
            draw_round(route, holders["WIRES"])
