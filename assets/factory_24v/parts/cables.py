"""CABLES: the electrical cabling of the factory, except the network and USB cables (electronics.py), the PLC
wiring and patch cables (plc.py) and the pneumatic hoses (pneumatics.py).

Every cable is a named Route: a kind, a size, control points and, for flat
cables, which way the flat side faces at each point. A control point with
two numbers lies on whatever is below it (SURFACES, the adapter boards and
the cables drawn before it); one with three numbers is held at that height
(a plug, a motor, a cable hanging in the air). Moving a cable means editing
its points, not code.

Grey flat cables: one per adapter board, from the five 34-pin headers of
the PLC connection board (occupancy plans p20). Colour-coded flat cables:
from the model headers of the boards to the stations. Single wires: from
the motors, switches and sensors to the end of their station's colour
cable; their routes (WIRES) were planned against the 9 V CAD by a script
outside the repository and are kept here as plain coordinates.
"""

import math
import random
from dataclasses import dataclass
from typing import Sequence

import bpy
from mathutils import Vector

import kit
from kit import FROM_PHOTOS, STATION_PLATE_TOP, TRAY_TOP
from parts import base, electronics, plc

Point = Sequence[float]
UP = (0.0, 0.0, 1.0)
DOWN = (0.0, 0.0, -1.0)

# 34-wire flat cable on a 1.27 mm pitch (occupancy plans p3: ST1 is 34-pin on every board), about 1.2 mm thick.
GREY_WIDTH = 43.0
RIBBON_THICKNESS = 1.2
# The delivery station cable is narrower in photo 1: 26 wires.
DPS_GREY_WIDTH = 33.0
# Colour-coded flat cable to the models: ten wires at 1.27 mm (photo 2).
RAINBOW_WIDTH = 13.0
# fischertechnik single wire is about 2 mm over the insulation (photos); drawn thinner so the loops read as wire.
WIRE_RADIUS = 0.75

STATIONS = ("HBW", "SSC", "MPO", "VGR", "SLD")

# (x_low, x_high, y_low, y_high, top) of what a cable may rest on: plates and rails
# are footprints of the 9 V CAD (HBWBasePlates, VGRBasePlate, DPSBasePlate,
# MPOBasePlateOven, MPOBasePlateFSC, SLDBasePlate, ModulePhysicalLinks, MPOCraneRail,
# VGRCompressorCircuit); the PLC plates come from base.py.
SURFACES: tuple[tuple[float, float, float, float, float], ...] = (
    (base.TRAY_X[0], base.TRAY_X[1], base.TRAY_Y[0], base.TRAY_Y[1], TRAY_TOP),
    (base.PLC_LOWER[0][0], base.PLC_LOWER[1][0], base.PLC_LOWER[0][1], base.PLC_LOWER[1][1], base.PLC_LOWER_TOP),
    (base.PLC_UPPER[0][0], base.PLC_UPPER[1][0], base.PLC_UPPER[0][1], base.PLC_UPPER[1][1], base.PLC_PLATE_TOP),
    (-391.0, -132.0, -264.0, 313.0, STATION_PLATE_TOP),
    (-32.0, 155.0, -203.0, 56.0, STATION_PLATE_TOP),
    (-59.0, 181.0, -343.0, -223.0, STATION_PLATE_TOP),
    (-32.0, 155.0, 97.0, 356.0, STATION_PLATE_TOP),
    (193.0, 380.0, 97.0, 356.0, STATION_PLATE_TOP),
    (194.0, 453.0, -309.0, 73.0, STATION_PLATE_TOP),
    (-150.0, -30.0, 100.0, 118.0, 87.0),
    (-150.0, -30.0, -94.0, -80.0, 84.0),
    (-30.0, 300.0, 70.0, 116.0, 91.0),
    (92.0, 155.0, -201.0, 54.0, 97.0),
)

# Where the colour cable of a station ends and its single wires gather (photos 1 to 4: the flat cable ends in a
# plug on the plate, the wires fan out from there). Chosen on free plate next to the parts they serve.
STATION_ENDS: dict[str, list[tuple[float, float, float]]] = {
    "HBW": [(-201.0, -79.0, 80.0), (-162.0, -67.0, 80.0), (-300.0, 266.0, 80.0)],
    "VGR": [(-15.0, -46.0, 80.0)],
    "DPS": [(-45.0, -235.0, 80.0), (138.0, -226.0, 80.0)],
    "SLD": [(225.0, -271.0, 80.0), (288.0, 59.0, 80.0)],
    "MPO": [(351.0, 317.0, 80.0)],
    "SSC": [(63.0, 350.0, 80.0)],
}


# ---------------------------------------------------------------- boards and outlets


def board(station: str) -> str | None:
    """Name of the adapter board of a station in electronics.py, or None if it has none."""
    exact = f"adapter_board_{station}"
    if exact in electronics.ADAPTER_BOARDS:
        return exact
    return next((name for name in electronics.ADAPTER_BOARDS if name.startswith(exact + "_")), None)


def _board_frame(name: str) -> tuple[Vector, float, float, float]:
    """Centre (top of the PCB), turn in radians, half length and half depth of a board."""
    (x, y, surface), turn_deg = electronics.ADAPTER_BOARDS[name]
    sizes = getattr(electronics, "BOARD_SIZES", {})
    length, depth = sizes.get(name, getattr(electronics, "BOARD_SIZE", (128.0, 87.0)))
    top = surface + electronics.STANDOFF + electronics.PCB
    return Vector((x, y, top)), math.radians(turn_deg), length / 2, depth / 2


def on_board(name: str, local_x: float, local_y: float, lift: float = 0.0) -> tuple[float, float, float]:
    """A point of a board, given in the frame of the board (X along the long edge, +Y the model side)."""
    centre, turn, _, _ = _board_frame(name)
    return (
        centre.x + local_x * math.cos(turn) - local_y * math.sin(turn),
        centre.y + local_x * math.sin(turn) + local_y * math.cos(turn),
        centre.z + lift,
    )


def board_heading(name: str, local_heading_deg: float) -> float:
    return local_heading_deg + math.degrees(_board_frame(name)[1])


def _board_rectangles() -> list[tuple[float, float, float, float, float]]:
    found = []
    for name in electronics.ADAPTER_BOARDS:
        centre, turn, half_l, half_d = _board_frame(name)
        quarter = abs(math.sin(turn)) > 0.7
        half_x, half_y = (half_d, half_l) if quarter else (half_l, half_d)
        # Photo 1: the grey cables lie on the relays and headers, about 9 mm above the PCB.
        found.append((centre.x - half_x, centre.x + half_x, centre.y - half_y, centre.y + half_y, centre.z + 9.4))
    return found


def plc_header(name: str) -> tuple[float, float, float]:
    """Top centre of the 34-pin header of a board, where its grey cable plugs in."""
    headers = getattr(electronics, "RIBBON_HEADERS", {})
    if name in headers:
        return tuple(float(value) for value in headers[name][:3])
    return on_board(name, 0.0, -18.0, 9.0)


def model_header(name: str, index: int) -> tuple[float, float, float]:
    """Top of a model-side header on the +Y edge of a board (electronics.MODEL_HEADER_PINS), first or second."""
    _, _, half_l, half_d = _board_frame(name)
    pins = getattr(electronics, "MODEL_HEADER_PINS", {}).get(name, (20, 14))
    # 2.54 mm pitch in two rows; the two headers sit side by side from the middle of the edge.
    spans = [pins[k] / 2 * 2.54 + 5.0 for k in range(2)]
    local_x = -spans[0] / 2 - 4.0 if index == 0 else spans[1] / 2 + 4.0
    return on_board(name, local_x, half_d - 9.0, 9.0)


def outlet(station: str, index: int) -> tuple[float, float, float]:
    """Where a grey cable leaves the PLC carrier (plc.RIBBON_OUTLETS; else a guess beside the carrier)."""
    found = getattr(plc, "RIBBON_OUTLETS", {}).get(station)
    if found is not None:
        return tuple(float(value) for value in found)
    return (base.PLC_UPPER[1][0] + 1.0, 204.0 - 6.0 * index, base.PLC_PLATE_TOP + 34.0)


# ---------------------------------------------------------------- resting on things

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
        side = Vector((-tangent.y, tangent.x, 0.0))
        if abs(normal.z) < 0.7 or side.length < 1e-6:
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
    kind: str  # "ribbon", "wire", "pair"
    size: float  # width of a flat cable, radius of a round one
    colours: str | tuple[str, ...]
    points: list[Point]
    normals: list[Point] | None = None
    # Plug at the start and the end: "idc" for a flat-cable connector, a colour for a fischertechnik plug.
    plugs: tuple[str | None, str | None] = (None, None)
    # Fractions along a wire where a cable tie holds it.
    ties: tuple[float, ...] = ()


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


def fold(at: Point, heading_in_deg: float, heading_out_deg: float, lead: float = 14.0):
    """Points and normals of a flat cable folded flat to change direction: a sharp crease, the second leg on the first.

    A ribbon on a table cannot bend sideways; it turns by a crease. Seen
    from above that is a sharp corner; the leg after the crease lies one
    cable thickness higher.
    """
    into = Vector((math.cos(math.radians(heading_in_deg)), math.sin(math.radians(heading_in_deg)), 0.0))
    out = Vector((math.cos(math.radians(heading_out_deg)), math.sin(math.radians(heading_out_deg)), 0.0))
    x, y = at[0], at[1]
    lying = support(x, y) + RIBBON_THICKNESS
    points = [
        (x - into.x * lead, y - into.y * lead),
        (x, y, lying),
        (x + out.x * lead, y + out.y * lead, lying + RIBBON_THICKNESS),
    ]
    return points, [UP, UP, UP]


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


def centre_line(route: Route, width: float, thickness: float, step: float) -> tuple[list[Vector], list[Vector]]:
    """Dense points and normals of a route that rests on what is below it wherever it is not held."""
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


def ribbon_step(route: Route) -> float:
    # Ten strands cost ten times the faces; the narrow colour cables bend gently and take a longer step.
    return 4.0 if isinstance(route.colours, str) else 6.0


def draw_ribbon(route: Route, parent: bpy.types.Object) -> list[Vector]:
    step = ribbon_step(route)
    path, normals = centre_line(route, route.size, RIBBON_THICKNESS, step)
    kit.ribbon(route.name, parent, path, route.size, route.colours, normals=normals, thickness=RIBBON_THICKNESS, step=step)
    _lay_in_bed(path, normals, route.size, RIBBON_THICKNESS)
    for end, plug in ((0, route.plugs[0]), (-1, route.plugs[1])):
        if plug == "idc":
            inward = path[1] - path[0] if end == 0 else path[-2] - path[-1]
            _idc_plug(f"{route.name}_plug_{'start' if end == 0 else 'end'}", parent, path[end], inward, route.size)
    return path


def _idc_plug(name: str, parent: bpy.types.Object, at: Vector, inward: Vector, width: float) -> None:
    """Press-on connector at the end of a flat cable: a black block a little wider than the cable, over the end."""
    across = math.degrees(math.atan2(inward.y, inward.x)) if Vector((inward.x, inward.y)).length > 1e-6 else 0.0
    holder = kit.group(name, parent, FROM_PHOTOS, tuple(at), across)
    kit.box("body", holder, (-6.0, -width / 2 - 2.5, -4.5), (2.0, width / 2 + 2.5, 4.0), "connector", bevel=0.6)


# The station plates have a raised grid about half a millimetre above their nominal top (9 V CAD).
PLATE_GRID = 0.8


def wire_line(route: Route) -> list[Vector]:
    across = 4.0 * route.size if route.kind == "pair" else 2.0 * route.size
    return centre_line(route, across, across + 2.0 * PLATE_GRID, 1.5)[0]


def draw_wire(route: Route, parent: bpy.types.Object) -> list[Vector]:
    line = wire_line(route)
    if route.kind == "pair":
        _draw_pair(route, line, parent)
    else:
        kit.tube(route.name, parent, line[::3], route.size, route.colours, sides=6, step=5.0)
    if route.plugs[0] is not None:
        _ft_plug(f"{route.name}_plug", parent, line[0], line[min(3, len(line) - 1)] - line[0], route.plugs[0])
    for at in route.ties:
        index = min(len(line) - 2, max(1, round(at * (len(line) - 1))))
        _tie(f"{route.name}_tie", parent, line[index], line[index + 1] - line[index - 1])
    return line


def _draw_pair(route: Route, line: list[Vector], parent: bpy.types.Object) -> None:
    """Two wires twisted about each other, as fischertechnik cables are twisted by hand in the photos."""
    tangents = kit._tangents(line)
    across = tangents[0].orthogonal().normalized()
    # Twisted by hand: a loose lay of about 24 mm (photos 3, 4); also keeps the faces few.
    pitch = 24.0
    strands: list[list[Vector]] = [[], []]
    travelled = 0.0
    for index, (centre, tangent) in enumerate(zip(line, tangents)):
        if index:
            travelled += (centre - line[index - 1]).length
        across = (across - across.dot(tangent) * tangent).normalized()
        other = tangent.cross(across)
        angle = 2.0 * math.pi * travelled / pitch
        offset = route.size * (math.cos(angle) * across + math.sin(angle) * other)
        strands[0].append(centre + offset)
        strands[1].append(centre - offset)
    colours = route.colours if isinstance(route.colours, tuple) else (route.colours, route.colours)
    for strand, colour in zip(strands, colours):
        kit.tube(f"{route.name}_{colour}", parent, strand[::3], route.size, colour, sides=4, step=5.0)


def _turned_box(name: str, parent: bpy.types.Object, at: Vector, along: Vector, half: Point, colour: str) -> None:
    flat = Vector((along.x, along.y, 0.0))
    turn = math.degrees(math.atan2(flat.y, flat.x)) if flat.length > 1e-6 else 0.0
    holder = kit.group(name, parent, FROM_PHOTOS, tuple(at), turn)
    kit.box("body", holder, (-half[0], -half[1], -half[2]), tuple(half), colour, bevel=0.4)


def _ft_plug(name: str, parent: bpy.types.Object, at: Vector, along: Vector, colour: str) -> None:
    """fischertechnik plug: a small box where the wire meets the part (green or red in the photos)."""
    _turned_box(name, parent, at, along, (3.5, 2.5, 2.5), colour)


def _tie(name: str, parent: bpy.types.Object, at: Vector, along: Vector) -> None:
    """Black cable tie round a wire where it is held to a frame (photos 1 and 3)."""
    _turned_box(name, parent, at, along, (1.4, 2.6, 2.6), "rubber")


# ---------------------------------------------------------------- grey flat cables


def _from_plc(station: str, index: int) -> list[Point]:
    """Off the carrier, down onto the lower PLC plate, north along the strip beside the warehouse and east
    between the crane's encoder motor and the Raspberry Pi onto the warehouse plate (photos 1 and 2)."""
    x, y, z = outlet(station, index)
    lane = 262.0 + 2.0 * index
    return [
        (x, y, z),
        (x + 10.0, y, z - 12.0),
        (x + 24.0, y + 6.0),
        (-458.0 + 3.0 * index, y + 40.0),
        (-446.0 + 3.0 * index, 190.0),
        (-430.0, lane - 14.0),
        (-390.0, lane),
        (-300.0, lane + 1.0),
    ]


def _into_header(name: str, heading_deg: float, lift: float = 6.0, lead: float = 14.0) -> list[Point]:
    """Last points of a grey cable: down into the header of a board, arriving along heading_deg."""
    x, y, z = plc_header(name)
    back = Vector((math.cos(math.radians(heading_deg)), math.sin(math.radians(heading_deg)), 0.0))
    return [(x - back.x * lead, y - back.y * lead, z + lift), (x - back.x * 3.0, y - back.y * 3.0, z + 3.0)]


def _route(name: str, width: float, legs: list[tuple[list[Point], list[Point] | None]], plugs=("idc", "idc")) -> Route:
    """A route from pieces: plain points (lying face up) or (points, normals) of a fold or twist."""
    points: list[Point] = []
    normals: list[Point] = []
    for leg, leg_normals in legs:
        points += leg
        normals += leg_normals if leg_normals is not None else [UP] * len(leg)
    return Route(name, "ribbon", width, "ribbon_grey", points, normals, plugs=plugs)


def grey_routes() -> list[Route]:
    """Photo 1: the cables from the PLC cover most of the warehouse's and the camera station's boards."""
    routes = []
    for index, station in enumerate(STATIONS):
        target = board(station)
        if target is None:
            continue
        hx, hy, hz = plc_header(target)
        start = (_from_plc(station, index), None)
        name = f"ribbon_grey_PLC_{station}"
        if station == "HBW":
            crease = fold((hx, hy + 32.0), 0.0, -90.0, lead=12.0)
            legs = [start, ([(-240.0, 266.0)], None), crease, (_into_header(target, -90.0, 6.0, 12.0), None)]
        elif station == "SSC":
            crease = fold((hx, hy + 30.0), 0.0, -90.0, lead=10.0)
            legs = [start, ([(-230.0, 286.0), (-180.0, 298.0), (-120.0, 304.0), (-70.0, hy + 30.0)], None), crease, (_into_header(target, -90.0, 6.0, 12.0), None)]
        elif station == "MPO":
            down = fold((hx - 32.0, 344.0), 0.0, -90.0, lead=12.0)
            across = fold((hx - 32.0, hy), -90.0, 0.0, lead=12.0)
            legs = [start, ([(-230.0, 290.0), (-180.0, 304.0), (-110.0, 318.0), (-60.0, 344.0), (20.0, 350.0), (100.0, 350.0)], None), down, across, (_into_header(target, 0.0, 6.0, 14.0), None)]
        elif station == "VGR":
            # Photo 1: down the aisle behind the warehouse in loose folds, over the rails into the board from behind.
            turn_down = fold((-104.0, 296.0), 0.0, -90.0)
            roll = twist((-100.0, 180.0), -90.0, GREY_WIDTH)
            turn_east = fold((-96.0, 112.0), -90.0, 0.0)
            turn_in = fold((hx, 100.0), 0.0, -90.0)
            legs = [start, ([(-230.0, 280.0), (-170.0, 290.0), (-130.0, 296.0)], None), turn_down, ([(-104.0, 230.0), roll[0], (-96.0, 140.0)], [DOWN, roll[1], UP]), turn_east, ([(-40.0, 106.0)], None), turn_in, (_into_header(target, -90.0, 8.0, 24.0), None)]
        else:
            # Photos 3 and 5: across the middle, over the rails behind the gripper robot, to the sorting line.
            turn_down = fold((-118.0, 288.0), 0.0, -90.0)
            turn_east = fold((-112.0, 124.0), -90.0, 0.0)
            legs = [start, ([(-230.0, 276.0), (-170.0, 284.0), (-140.0, 288.0)], None), turn_down, ([(-116.0, 220.0), (-112.0, 160.0)], None), turn_east, ([(-40.0, 112.0), (40.0, 100.0), (110.0, 96.0), (150.0, 70.0), (174.0, 20.0), (hx - 34.0, hy + 4.0)], None), (_into_header(target, 0.0, 8.0, 16.0), None)]
        routes.append(_route(name, GREY_WIDTH, legs))

    # Photo 1: a narrower grey cable from the gripper robot's board down the aisle to the delivery station, beside the TXT.
    vgr = board("VGR")
    if vgr is not None:
        x0, x1, y0, y1, top = next(r for r, n in zip(_board_rectangles(), electronics.ADAPTER_BOARDS) if n == vgr)
        sx, sy = x0 + 6.0, (y0 + y1) / 2 - 10.0
        end = STATION_ENDS["DPS"][0]
        roll = twist((-80.0, -130.0), -90.0, DPS_GREY_WIDTH, -1.0)
        legs = [([(sx, sy, top + 9.0), (sx - 22.0, sy - 4.0, top + 4.0), (-70.0, -40.0), (-76.0, -90.0)], None), ([roll[0]], [roll[1]]), ([(-74.0, -190.0), (end[0] - 20.0, end[1] + 6.0), (end[0], end[1], STATION_PLATE_TOP + 9.0)], [DOWN, DOWN, DOWN])]
        found = _route("ribbon_grey_VGR_DPS", DPS_GREY_WIDTH, legs)
        routes.append(found)
    return routes


# ---------------------------------------------------------------- colour flat cables


def _from_model_header(name: str, index: int, out_deg: float) -> list[Point]:
    """Up out of a model header, bent over towards out_deg (factory frame)."""
    x, y, z = model_header(name, index)
    ahead = Vector((math.cos(math.radians(out_deg)), math.sin(math.radians(out_deg)), 0.0))
    return [(x, y, z + 3.0), (x + ahead.x * 10.0, y + ahead.y * 10.0, z + 9.0), (x + ahead.x * 24.0, y + ahead.y * 24.0, z + 6.0)]


def rainbow_routes() -> list[Route]:
    rb = tuple(kit.RAINBOW)
    ends = STATION_ENDS
    # (label, station, model header, direction out of it, points between, end)
    plans: list[tuple[str, str, int, float, list[Point], Point]] = [
        # Photo 2: over the grey cables and along the back of the warehouse plate to the crane's motor.
        ("HBW_crane", "HBW", 0, 90.0, [(-250.0, 326.0), (-296.0, 304.0)], ends["HBW"][2]),
        # Photo 1: beside the rack along the edge of the warehouse plate, to the conveyor at the front.
        ("HBW_edge", "HBW", 1, 90.0, [(-118.0, 322.0), (-120.0, 260.0), (-138.0, 200.0), (-142.0, 120.0), (-150.0, 20.0)], ends["HBW"][1]),
        # Photo 2: flat along the warehouse plate under the rack.
        ("HBW_rack", "HBW", 1, 90.0, [(-122.0, 318.0), (-126.0, 250.0), (-150.0, 196.0), (-196.0, 170.0), (-200.0, 80.0), (-204.0, 0.0)], ends["HBW"][0]),
        ("SSC", "SSC", 1, 0.0, [(40.0, 352.0)], ends["SSC"][0]),
        ("VGR", "VGR", 0, -90.0, [], ends["VGR"][0]),
        ("SLD_ramp", "SLD", 0, 0.0, [(290.0, -84.0), (270.0, -110.0), (222.0, -116.0), (214.0, -180.0), (218.0, -240.0)], ends["SLD"][0]),
        ("SLD_entry", "SLD", 1, 0.0, [(292.0, 20.0)], ends["SLD"][1]),
        ("MPO", "MPO", 1, 90.0, [(160.0, 364.0, 80.0), (240.0, 362.0), (310.0, 346.0)], ends["MPO"][0]),
    ]
    routes = []
    for label, station, index, out_deg, middle, end in plans:
        name = board(station)
        if name is None:
            continue
        points = _from_model_header(name, index, out_deg) + middle + [end]
        routes.append(Route(f"ribbon_rainbow_{label}", "ribbon", RAINBOW_WIDTH, rb, points, plugs=("idc", "idc")))
    # The delivery station's grey cable ends on the plate beside the TXT; a colour cable carries on behind its parts.
    start, end = ends["DPS"][0], ends["DPS"][1]
    routes.append(Route("ribbon_rainbow_DPS", "ribbon", RAINBOW_WIDTH, rb, [start, (start[0] + 40.0, start[1] + 6.0), (60.0, -226.0), (110.0, -224.0), end], plugs=("idc", "idc")))
    return routes


# ---------------------------------------------------------------- single wires

# Planned by a script against the 9 V CAD (plan_wires.py in the work directory): from a plug on the part
# (first point, on the face of the CAD node named second), out and down past the part to the plate, along
# free plate to the end of the station's colour cable. (station, part, CAD node, points)
WIRES: tuple[tuple[str, str, str, tuple[Point, ...]], ...] = (
    ('DPS', 'DPSBTSmartController', 'DPSBTSmartController', ((166.2, -313.4, 118.6), (166.2, -313.4, 124.6), (162.2, -303.7, 124.6), (158.2, -294.0, 124.6), (154.1, -284.3, 124.6), (150.1, -274.6, 124.6), (150.1, -274.6, 114.1), (150.1, -274.6, 103.6), (150.1, -274.6, 93.1), (150.1, -274.6, 82.6), (150.1, -274.6, 72.1), (138.0, -238.0), (138.0, -226.0, 80.0))),
    ('DPS', 'DPSBTSmartController_b', 'DPSBTSmartController', ((164.9, -314.6, 118.6), (164.9, -314.6, 124.6), (160.8, -304.9, 124.6), (156.8, -295.2, 124.6), (152.8, -285.5, 124.6), (148.8, -275.8, 124.6), (148.8, -275.8, 114.1), (148.8, -275.8, 103.6), (148.8, -275.8, 93.1), (148.8, -275.8, 82.6), (148.8, -275.8, 72.1), (136.6, -239.2), (138.0, -226.0, 80.0))),
    ('DPS', 'DPSLightBarriersLED', 'DPSLightBarriersLED.001', ((221.2, -314.4, 156.0), (228.2, -314.4, 156.0), (227.3, -299.7, 156.0), (227.3, -299.7, 145.5), (227.3, -299.7, 135.0), (227.3, -299.7, 124.5), (227.3, -299.7, 114.1), (227.3, -299.7, 103.6), (227.3, -299.7, 93.1), (227.3, -299.7, 82.6), (227.3, -299.7, 72.1), (228.0, -298.0), (216.0, -280.0), (213.0, -262.0), (198.0, -226.0), (198.0, -217.0), (195.0, -214.0), (156.0, -214.0), (153.0, -214.0), (138.0, -226.0, 80.0))),
    ('DPS', 'DPSLightBarriersLED_b', 'DPSLightBarriersLED.001', ((221.1, -315.1, 156.0), (228.1, -315.1, 156.0), (227.2, -300.3, 156.0), (227.2, -300.3, 145.5), (227.2, -300.3, 135.0), (227.2, -300.3, 124.5), (227.2, -300.3, 114.1), (227.2, -300.3, 103.6), (227.2, -300.3, 93.1), (227.2, -300.3, 82.6), (227.2, -300.3, 72.1), (227.9, -298.6), (215.9, -280.6), (212.9, -262.6), (197.9, -226.6), (197.9, -217.6), (194.9, -214.6), (155.9, -214.6), (152.9, -214.6), (138.0, -226.0, 80.0))),
    ('DPS', 'DPSPhotoTransistor', 'DPSPhotoTransistor.001', ((246.2, -314.4, 156.0), (239.2, -314.4, 156.0), (230.6, -298.9, 156.0), (230.6, -298.9, 145.5), (230.6, -298.9, 135.0), (230.6, -298.9, 124.5), (230.6, -298.9, 114.1), (230.6, -298.9, 103.6), (230.6, -298.9, 93.1), (230.6, -298.9, 82.6), (230.6, -298.9, 72.1), (213.0, -265.0), (213.0, -262.0), (198.0, -226.0), (198.0, -217.0), (195.0, -214.0), (156.0, -214.0), (153.0, -214.0), (138.0, -226.0, 80.0))),
    ('DPS', 'DPSPhotoTransistor_b', 'DPSPhotoTransistor.001', ((246.1, -313.1, 156.0), (239.1, -313.1, 156.0), (230.6, -297.6, 156.0), (230.6, -297.6, 145.5), (230.6, -297.6, 135.0), (230.6, -297.6, 124.5), (230.6, -297.6, 114.1), (230.6, -297.6, 103.6), (230.6, -297.6, 93.1), (230.6, -297.6, 82.6), (230.6, -297.6, 72.1), (212.9, -263.7), (212.9, -260.7), (197.9, -224.7), (197.9, -215.7), (194.9, -212.7), (155.9, -212.7), (152.9, -212.7), (138.0, -226.0, 80.0))),
    ('HBW', 'HBWEnvironmentalSensor', 'HBWEnvironmentalSensor', ((-226.8, -256.0, 150.8), (-233.8, -256.0, 150.8), (-226.8, -248.0, 150.8), (-226.8, -248.0, 139.6), (-226.8, -248.0, 128.3), (-226.8, -248.0, 117.1), (-226.8, -248.0, 105.9), (-226.8, -248.0, 94.6), (-226.8, -248.0, 83.4), (-226.8, -248.0, 72.1), (-255.0, -220.0), (-264.0, -187.0), (-264.0, -151.0), (-261.0, -124.0), (-258.0, -115.0), (-252.0, -103.0), (-249.0, -100.0), (-222.0, -100.0), (-213.0, -94.0), (-201.0, -79.0, 80.0))),
    ('HBW', 'HBWPhotoResistor', 'HBWPhotoResistor', ((-201.3, -246.2, 165.7), (-201.3, -239.2, 165.7), (-204.4, -238.8, 165.7), (-204.4, -238.8, 155.3), (-204.4, -238.8, 144.9), (-204.4, -238.8, 134.5), (-204.4, -238.8, 124.1), (-204.4, -238.8, 113.7), (-204.4, -238.8, 103.3), (-204.4, -238.8, 92.9), (-204.4, -238.8, 82.5), (-204.4, -238.8, 72.1), (-207.0, -238.0), (-225.0, -235.0), (-249.0, -226.0), (-264.0, -202.0), (-264.0, -163.0), (-264.0, -151.0), (-261.0, -124.0), (-258.0, -115.0), (-252.0, -103.0), (-249.0, -100.0), (-222.0, -100.0), (-213.0, -94.0), (-201.0, -79.0, 80.0))),
    ('HBW', 'HBWConveyorLightBarriersLEDEnd', 'HBWConveyorLightBarriersLEDEnd', ((-141.3, -127.9, 196.2), (-141.3, -127.9, 202.2), (-147.4, -113.1, 202.2), (-147.4, -113.1, 192.2), (-147.4, -113.1, 182.2), (-147.4, -113.1, 172.2), (-147.4, -113.1, 162.2), (-147.4, -113.1, 152.2), (-147.4, -113.1, 142.2), (-147.4, -113.1, 132.2), (-147.4, -113.1, 122.2), (-147.4, -113.1, 112.2), (-147.4, -113.1, 102.2), (-147.4, -113.1, 92.2), (-147.4, -113.1, 82.1), (-147.4, -113.1, 72.1), (-177.0, -97.0), (-201.0, -79.0, 80.0))),
    ('HBW', 'HBWConveyorLightBarriersLEDStart', 'HBWConveyorLightBarriersLEDStart', ((-246.3, -127.9, 196.2), (-246.3, -127.9, 202.2), (-240.2, -113.1, 202.2), (-240.2, -113.1, 192.2), (-240.2, -113.1, 182.2), (-240.2, -113.1, 172.2), (-240.2, -113.1, 162.2), (-240.2, -113.1, 152.2), (-240.2, -113.1, 142.2), (-240.2, -113.1, 132.2), (-240.2, -113.1, 122.2), (-240.2, -113.1, 112.2), (-240.2, -113.1, 102.2), (-240.2, -113.1, 92.2), (-240.2, -113.1, 82.1), (-240.2, -113.1, 72.1), (-213.0, -94.0), (-201.0, -79.0, 80.0))),
    ('HBW', 'HBWConveyorMiniMotor', 'HBWConveyorMiniMotor', ((-165.2, -241.2, 106.2), (-165.2, -248.2, 106.2), (-172.6, -244.3, 106.2), (-172.6, -244.3, 94.9), (-172.6, -244.3, 83.5), (-172.6, -244.3, 72.1), (-180.0, -244.0), (-207.0, -238.0), (-225.0, -235.0), (-249.0, -226.0), (-264.0, -202.0), (-264.0, -163.0), (-264.0, -151.0), (-261.0, -124.0), (-258.0, -115.0), (-252.0, -103.0), (-249.0, -100.0), (-222.0, -100.0), (-213.0, -94.0), (-201.0, -79.0, 80.0))),
    ('HBW', 'HBWConveyorMiniMotor_b', 'HBWConveyorMiniMotor', ((-164.8, -242.6, 106.2), (-164.8, -249.6, 106.2), (-172.2, -245.7, 106.2), (-172.2, -245.7, 94.9), (-172.2, -245.7, 83.5), (-172.2, -245.7, 72.1), (-179.6, -245.4), (-206.6, -239.4), (-224.6, -236.4), (-248.6, -227.4), (-263.6, -203.4), (-263.6, -164.4), (-263.6, -152.4), (-260.6, -125.4), (-257.6, -116.4), (-251.6, -104.4), (-248.6, -101.4), (-221.6, -101.4), (-212.6, -95.4), (-201.0, -79.0, 80.0))),
    ('HBW', 'HBWConveyorOpticalColorSensor', 'HBWConveyorOpticalColorSensor', ((-186.3, -119.9, 195.1), (-186.3, -112.9, 195.1), (-200.2, -110.7, 195.1), (-214.0, -108.5, 195.1), (-214.0, -108.5, 184.9), (-214.0, -108.5, 174.6), (-214.0, -108.5, 164.4), (-214.0, -108.5, 154.1), (-214.0, -108.5, 143.9), (-214.0, -108.5, 133.6), (-214.0, -108.5, 123.4), (-214.0, -108.5, 113.1), (-214.0, -108.5, 102.9), (-214.0, -108.5, 92.6), (-214.0, -108.5, 82.4), (-214.0, -108.5, 72.1), (-201.0, -79.0, 80.0))),
    ('HBW', 'HBWConveyorPhotoTransistorStart', 'HBWConveyorPhotoTransistorStart', ((-256.8, -199.1, 186.1), (-263.8, -199.1, 186.1), (-264.2, -196.0, 186.1), (-264.2, -196.0, 175.7), (-264.2, -196.0, 165.4), (-264.2, -196.0, 155.0), (-264.2, -196.0, 144.7), (-264.2, -196.0, 134.3), (-264.2, -196.0, 123.9), (-264.2, -196.0, 113.6), (-264.2, -196.0, 103.2), (-264.2, -196.0, 92.9), (-264.2, -196.0, 82.5), (-264.2, -196.0, 72.1), (-264.0, -157.0), (-264.0, -151.0), (-261.0, -124.0), (-258.0, -115.0), (-252.0, -103.0), (-249.0, -100.0), (-222.0, -100.0), (-213.0, -94.0), (-201.0, -79.0, 80.0))),
    ('HBW', 'HBWCraneEncoderMotor', 'HBWCraneEncoderMotor', ((-343.8, 206.2, 123.6), (-343.8, 206.2, 129.6), (-336.7, 213.2, 129.6), (-329.7, 220.3, 129.6), (-322.6, 227.4, 129.6), (-322.6, 227.4, 118.4), (-322.6, 227.4, 107.2), (-322.6, 227.4, 96.0), (-322.6, 227.4, 84.8), (-322.6, 227.4, 73.6), (-318.0, 236.0, 74.7), (-318.0, 239.0), (-306.0, 248.0, 79.5), (-306.0, 251.0), (-300.0, 266.0, 80.0))),
    ('HBW', 'HBWCraneEncoderMotor_b', 'HBWCraneEncoderMotor', ((-344.4, 205.6, 123.6), (-344.4, 205.6, 129.6), (-337.3, 212.7, 129.6), (-330.3, 219.8, 129.6), (-323.2, 226.8, 129.6), (-323.2, 226.8, 118.4), (-323.2, 226.8, 107.2), (-323.2, 226.8, 96.0), (-323.2, 226.8, 84.8), (-323.2, 226.8, 73.6), (-318.6, 235.4, 74.7), (-318.6, 238.4), (-306.6, 247.4, 79.5), (-306.6, 250.4), (-300.0, 266.0, 80.0))),
    ('HBW', 'HBWMiniSwitch', 'HBWMiniSwitch', ((-342.6, -263.7, 117.7), (-342.6, -270.7, 117.7), (-336.9, -269.4, 117.7), (-336.9, -269.4, 106.3), (-336.9, -269.4, 94.9), (-336.9, -269.4, 83.5), (-336.9, -269.4, 72.1), (-336.0, -265.0), (-297.0, -265.0), (-285.0, -262.0), (-264.0, -229.0), (-264.0, -190.0), (-264.0, -151.0), (-261.0, -124.0), (-258.0, -115.0), (-252.0, -103.0), (-249.0, -100.0), (-222.0, -100.0), (-213.0, -94.0), (-201.0, -79.0, 80.0))),
    ('MPO', 'MPOConveyorMiniMotor', 'MPOConveyorMiniMotor', ((368.7, 270.2, 111.1), (368.7, 270.2, 117.1), (358.5, 274.4, 117.1), (348.4, 278.6, 117.1), (348.4, 278.6, 105.9), (348.4, 278.6, 94.6), (348.4, 278.6, 83.4), (348.4, 278.6, 72.1), (348.0, 296.0), (351.0, 317.0, 80.0))),
    ('MPO', 'MPOConveyorMiniMotor_b', 'MPOConveyorMiniMotor', ((369.5, 269.3, 111.1), (369.5, 269.3, 117.1), (359.3, 273.5, 117.1), (349.2, 277.7, 117.1), (349.2, 277.7, 105.9), (349.2, 277.7, 94.6), (349.2, 277.7, 83.4), (349.2, 277.7, 72.1), (348.8, 295.1), (351.0, 317.0, 80.0))),
    ('MPO', 'MPOConveyorPhotoTransistor', 'MPOConveyorPhotoTransistor', ((308.4, 121.6, 133.6), (308.4, 121.6, 139.6), (308.4, 132.1, 139.6), (308.4, 142.6, 139.6), (308.4, 153.1, 139.6), (308.4, 163.6, 139.6), (308.4, 163.6, 128.4), (308.4, 163.6, 117.1), (308.4, 163.6, 105.9), (308.4, 163.6, 94.6), (308.4, 163.6, 83.4), (308.4, 163.6, 72.1), (306.0, 203.0), (306.0, 206.0), (306.0, 209.0), (306.0, 212.0), (309.0, 215.0), (312.0, 218.0), (312.0, 221.0), (318.0, 227.0), (327.0, 227.0), (330.0, 230.0), (333.0, 230.0), (336.0, 230.0), (339.0, 230.0), (342.0, 230.0), (345.0, 230.0), (348.0, 230.0), (351.0, 230.0), (354.0, 233.0), (354.0, 236.0), (354.0, 239.0), (354.0, 242.0), (354.0, 245.0), (354.0, 248.0), (354.0, 251.0), (354.0, 254.0), (351.0, 257.0), (348.0, 260.0), (348.0, 296.0), (351.0, 317.0, 80.0))),
    ('MPO', 'MPOFeederMiniMotor', 'MPOFeederMiniMotor', ((327.3, 242.8, 115.9), (327.3, 242.8, 121.9), (333.4, 257.6, 121.9), (333.4, 257.6, 109.5), (333.4, 257.6, 97.0), (333.4, 257.6, 84.6), (333.4, 257.6, 72.1), (333.0, 260.0), (348.0, 296.0), (351.0, 317.0, 80.0))),
    ('MPO', 'MPOFeederMiniMotor_b', 'MPOFeederMiniMotor', ((326.6, 241.9, 115.9), (326.6, 241.9, 121.9), (332.7, 256.7, 121.9), (332.7, 256.7, 109.5), (332.7, 256.7, 97.0), (332.7, 256.7, 84.6), (332.7, 256.7, 72.1), (332.3, 259.1), (347.3, 295.1), (351.0, 317.0, 80.0))),
    ('MPO', 'MPOFeederMiniSwitchSaw', 'MPOFeederMiniSwitchSaw', ((231.2, 242.8, 111.6), (231.2, 242.8, 117.6), (239.7, 251.3, 117.6), (239.7, 251.3, 106.2), (239.7, 251.3, 94.9), (239.7, 251.3, 83.5), (239.7, 251.3, 72.1), (243.0, 254.0), (243.0, 257.0), (267.0, 287.0), (267.0, 317.0), (270.0, 320.0), (273.0, 323.0), (276.0, 326.0), (315.0, 323.0), (351.0, 317.0, 80.0))),
    ('MPO', 'MPOFeederMiniSwitchStart', 'MPOFeederMiniSwitchStart', ((277.2, 143.3, 127.7), (277.2, 150.3, 127.7), (271.6, 149.0, 127.7), (271.6, 149.0, 116.6), (271.6, 149.0, 105.5), (271.6, 149.0, 94.4), (271.6, 149.0, 83.3), (271.6, 149.0, 72.1), (276.0, 152.0), (279.0, 155.0), (279.0, 158.0), (279.0, 161.0), (279.0, 164.0), (282.0, 167.0), (285.0, 170.0), (306.0, 194.0), (306.0, 206.0), (306.0, 209.0), (306.0, 212.0), (309.0, 215.0), (312.0, 218.0), (312.0, 221.0), (318.0, 227.0), (327.0, 227.0), (330.0, 230.0), (333.0, 230.0), (336.0, 230.0), (339.0, 230.0), (342.0, 230.0), (345.0, 230.0), (348.0, 230.0), (351.0, 230.0), (354.0, 233.0), (354.0, 236.0), (354.0, 239.0), (354.0, 242.0), (354.0, 245.0), (354.0, 248.0), (354.0, 251.0), (354.0, 254.0), (351.0, 257.0), (348.0, 260.0), (348.0, 296.0), (351.0, 317.0, 80.0))),
    ('SLD', 'SLDLightBarriersLEDBlue', 'SLDLightBarriersLEDBlue', ((256.2, -302.5, 103.6), (256.2, -302.5, 109.6), (246.0, -298.3, 109.6), (235.9, -294.1, 109.6), (235.9, -294.1, 97.1), (235.9, -294.1, 84.6), (235.9, -294.1, 72.1), (234.0, -295.0), (225.0, -271.0, 80.0))),
    ('SLD', 'SLDPhotoTransistorBlue', 'SLDPhotoTransistorBlue', ((256.2, -249.3, 103.7), (256.2, -249.3, 109.7), (246.0, -253.5, 109.7), (235.9, -257.8, 109.7), (235.9, -257.8, 97.2), (235.9, -257.8, 84.7), (235.9, -257.8, 72.1), (234.0, -259.0), (225.0, -271.0, 80.0))),
    ('SLD', 'SLDLightBarriersLEDEntry', 'SLDLightBarriersLEDEntry', ((323.4, 91.6, 133.6), (323.4, 91.6, 139.6), (308.6, 85.4, 139.6), (308.6, 85.4, 128.9), (308.6, 85.4, 118.2), (308.6, 85.4, 107.4), (308.6, 85.4, 96.7), (308.6, 85.4, 86.0), (308.6, 85.4, 75.3), (308.6, 85.4, 64.6), (306.0, 83.0), (303.0, 83.0), (300.0, 80.0), (297.0, 77.0), (297.0, 74.0), (288.0, 59.0, 80.0))),
    ('SLD', 'SLDPhotoTransistorEntry', 'SLDPhotoTransistorEntry', ((369.1, 91.6, 133.6), (369.1, 91.6, 139.6), (358.8, 91.6, 139.6), (348.5, 91.6, 139.6), (338.2, 91.6, 139.6), (327.9, 91.6, 139.6), (317.6, 91.6, 139.6), (307.3, 91.6, 139.6), (297.1, 91.6, 139.6), (297.1, 91.6, 128.4), (297.1, 91.6, 117.1), (297.1, 91.6, 105.9), (297.1, 91.6, 94.6), (297.1, 91.6, 83.4), (297.1, 91.6, 72.1), (297.0, 95.0), (276.0, 95.0), (273.0, 92.0), (273.0, 89.0), (276.0, 86.0), (279.0, 83.0), (279.0, 80.0), (279.0, 77.0), (279.0, 74.0), (288.0, 59.0, 80.0))),
    ('SLD', 'SLDLightBarriersLEDRed', 'SLDLightBarriersLEDRed', ((271.2, -242.5, 103.7), (271.2, -242.5, 109.7), (261.5, -246.6, 109.7), (251.8, -250.6, 109.7), (242.1, -254.6, 109.7), (232.4, -258.6, 109.7), (232.4, -258.6, 97.2), (232.4, -258.6, 84.7), (232.4, -258.6, 72.1), (225.0, -271.0, 80.0))),
    ('SLD', 'SLDPhotoTransistorRed', 'SLDPhotoTransistorRed', ((271.2, -189.3, 103.7), (271.2, -189.3, 109.7), (261.5, -193.4, 109.7), (251.8, -197.4, 109.7), (242.1, -201.4, 109.7), (232.4, -205.4, 109.7), (232.4, -205.4, 97.2), (232.4, -205.4, 84.7), (232.4, -205.4, 72.1), (225.0, -244.0), (225.0, -271.0, 80.0))),
    ('SLD', 'SLDLightBarriersLEDSecond', 'SLDLightBarriersLEDSecond', ((319.6, -133.4, 133.6), (319.6, -133.4, 139.6), (315.4, -123.3, 139.6), (311.2, -113.1, 139.6), (311.2, -113.1, 128.4), (311.2, -113.1, 117.1), (311.2, -113.1, 105.9), (311.2, -113.1, 94.6), (311.2, -113.1, 83.4), (311.2, -113.1, 72.1), (285.0, -85.0), (285.0, -46.0), (285.0, -7.0), (285.0, 23.0), (288.0, 59.0, 80.0))),
    ('SLD', 'SLDPhotoTransistorSecond', 'SLDPhotoTransistorSecond', ((371.1, -122.9, 126.1), (371.1, -115.9, 126.1), (360.0, -112.5, 126.1), (348.9, -109.1, 126.1), (337.8, -105.7, 126.1), (326.7, -102.2, 126.1), (315.6, -98.8, 126.1), (304.5, -95.4, 126.1), (304.5, -95.4, 115.3), (304.5, -95.4, 104.5), (304.5, -95.4, 93.7), (304.5, -95.4, 82.9), (304.5, -95.4, 72.1), (285.0, -61.0), (285.0, -22.0), (285.0, 17.0), (285.0, 23.0), (288.0, 59.0, 80.0))),
    ('SLD', 'SLDLightBarriersLEDWhite', 'SLDLightBarriersLEDWhite', ((256.2, -182.5, 103.7), (256.2, -182.5, 109.7), (245.2, -182.5, 109.7), (234.2, -182.5, 109.7), (234.2, -182.5, 97.2), (234.2, -182.5, 84.7), (234.2, -182.5, 72.1), (234.0, -223.0), (225.0, -259.0), (225.0, -271.0, 80.0))),
    ('SLD', 'SLDPhotoTransistorWhite', 'SLDPhotoTransistorWhite', ((256.2, -129.3, 103.7), (256.2, -129.3, 109.7), (267.5, -118.0, 109.7), (267.5, -118.0, 98.4), (267.5, -118.0, 87.1), (267.5, -118.0, 75.8), (267.5, -118.0, 64.5), (285.0, -85.0), (285.0, -46.0), (285.0, -7.0), (285.0, 23.0), (288.0, 59.0, 80.0))),
    ('SLD', 'SLDMiniSwitch', 'SLDMiniSwitch', ((311.5, 63.1, 113.9), (311.5, 63.1, 119.9), (311.5, 51.1, 119.9), (311.5, 51.1, 108.0), (311.5, 51.1, 96.0), (311.5, 51.1, 84.1), (311.5, 51.1, 72.1), (306.0, 50.0), (288.0, 59.0, 80.0))),
    ('SLD', 'SLDOpticalColorSensor', 'SLDOpticalColorSensor', ((346.2, -28.4, 166.4), (346.2, -28.4, 172.4), (335.7, -28.4, 172.4), (325.2, -28.4, 172.4), (314.7, -28.4, 172.4), (304.2, -28.4, 172.4), (304.2, -28.4, 162.4), (304.2, -28.4, 152.3), (304.2, -28.4, 142.3), (304.2, -28.4, 132.3), (304.2, -28.4, 122.3), (304.2, -28.4, 112.2), (304.2, -28.4, 102.2), (304.2, -28.4, 92.2), (304.2, -28.4, 82.2), (304.2, -28.4, 72.1), (303.0, 11.0), (303.0, 23.0), (288.0, 59.0, 80.0))),
    ('VGR', 'VGREncoderMotor', 'VGREncoderMotor', ((42.3, -64.6, 111.1), (42.3, -64.6, 117.1), (32.6, -60.6, 117.1), (22.9, -56.6, 117.1), (13.2, -52.6, 117.1), (3.5, -48.6, 117.1), (3.5, -48.6, 105.9), (3.5, -48.6, 94.6), (3.5, -48.6, 83.4), (3.5, -48.6, 72.1), (-15.0, -46.0, 80.0))),
    ('VGR', 'VGREncoderMotor_b', 'VGREncoderMotor', ((42.3, -65.9, 111.1), (42.3, -65.9, 117.1), (32.6, -61.9, 117.1), (22.9, -57.9, 117.1), (13.2, -53.9, 117.1), (3.5, -49.9, 117.1), (3.5, -49.9, 105.9), (3.5, -49.9, 94.6), (3.5, -49.9, 83.4), (3.5, -49.9, 72.1), (-15.0, -46.0, 80.0))),
    ('VGR', 'VGRMiniSwitchRotor', 'VGRMiniSwitchRotor', ((22.2, -80.9, 123.6), (22.2, -80.9, 129.6), (7.4, -74.8, 129.6), (7.4, -74.8, 118.1), (7.4, -74.8, 106.6), (7.4, -74.8, 95.1), (7.4, -74.8, 83.6), (7.4, -74.8, 72.1), (-15.0, -46.0, 80.0))),
    ('VGR', 'VGRMiniSwitchRotor_b', 'VGRMiniSwitchRotor', ((22.1, -82.2, 123.6), (22.1, -82.2, 129.6), (7.3, -76.1, 129.6), (7.3, -76.1, 118.1), (7.3, -76.1, 106.6), (7.3, -76.1, 95.1), (7.3, -76.1, 83.6), (7.3, -76.1, 72.1), (-15.0, -46.0, 80.0))),
)

WIRE_COLOURS = ("wire_orange", "wire_yellow", "wire_green", "wire_blue", "wire_red", "wire_white")
PLUG_COLOURS = ("ft_green", "ft_red")


def wire_routes() -> list[Route]:
    """Colours, pairs and ties are seeded: two builds give the same wires."""
    chance = random.Random(24)
    routes = []
    for number, (station, part, _, points) in enumerate(WIRES):
        pair = chance.random() < 0.65
        first, second = chance.sample(WIRE_COLOURS, 2)
        # A tie where the wire leaves the part's frame and comes down (third and fourth planned points).
        drop = Vector(points[2]) - Vector(points[3]) if len(points) > 3 and len(points[2]) == 3 and len(points[3]) == 3 else Vector()
        ties = (0.12,) if drop.length > 40.0 else ()
        routes.append(
            Route(
                f"wire_{station}_{part}_{number + 1:03d}",
                "pair" if pair else "wire",
                WIRE_RADIUS,
                (first, second) if pair else first,
                list(points),
                plugs=(PLUG_COLOURS[number % 2], None),
                ties=ties,
            )
        )
    return routes


def routes() -> list[Route]:
    """Every route, in the order they are drawn: the grey ones lie lowest."""
    return grey_routes() + rainbow_routes() + wire_routes()


def layout(draw_into: bpy.types.Object | None = None) -> list[tuple[Route, list[Vector]]]:
    """Centre lines of every route as built (cables rest on the ones before); draws them when given a parent."""
    _bed.clear()
    _surface_cache.clear()
    found = []
    holders = {}
    if draw_into is not None:
        holders = {name: kit.group(f"CABLES_{name}", draw_into, FROM_PHOTOS) for name in ("RIBBONS", "WIRES")}
    for route in routes():
        if route.kind == "ribbon":
            if draw_into is not None:
                line = draw_ribbon(route, holders["RIBBONS"])
            else:
                line, normals = centre_line(route, route.size, RIBBON_THICKNESS, ribbon_step(route))
                _lay_in_bed(line, normals, route.size, RIBBON_THICKNESS)
        else:
            line = draw_wire(route, holders["WIRES"]) if draw_into is not None else wire_line(route)
        found.append((route, line))
    return found


def build(factory: bpy.types.Object) -> None:
    cables = kit.group("CABLES", factory, FROM_PHOTOS + "; routes are examples, not a wiring plan")
    layout(cables)
