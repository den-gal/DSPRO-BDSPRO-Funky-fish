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
    "HBW": [(-196.0, -100.0, 80.0), (-142.0, -100.0, 80.0), (-382.0, 186.0, 80.0)],
    "VGR": [(-14.0, -36.0, 80.0)],
    "DPS": [(-40.0, -236.0, 80.0), (150.0, -230.0, 80.0)],
    "SLD": [(222.0, -292.0, 80.0), (290.0, 58.0, 80.0)],
    "MPO": [(350.0, 318.0, 80.0)],
    "SSC": [(104.0, 346.0, 80.0)],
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
        found.append((centre.x - half_x, centre.x + half_x, centre.y - half_y, centre.y + half_y, centre.z))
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
    """Off the carrier, down onto the lower PLC plate and across the strip to the warehouse plate (photo 2)."""
    x, y, z = outlet(station, index)
    lane = 262.0 + 6.0 * (index - 2)
    return [
        (x, y, z),
        (x + 10.0, y, z - 14.0),
        (x + 26.0, y + 4.0),
        (x + 46.0, y + 18.0 + 4.0 * index),
        (-414.0, lane - 14.0),
        (-372.0, lane),
    ]


def _into_header(name: str, heading_deg: float, lift: float = 6.0, lead: float = 34.0) -> list[Point]:
    """Last points of a grey cable: down into the header of a board, arriving along heading_deg."""
    x, y, z = plc_header(name)
    back = Vector((math.cos(math.radians(heading_deg)), math.sin(math.radians(heading_deg)), 0.0))
    return [(x - back.x * lead, y - back.y * lead, z + lift), (x - back.x * 4.0, y - back.y * 4.0, z + 3.0)]


def _slack_loop(at: Point, heading_deg: float) -> tuple[list[Point], list[Point]]:
    """Spare length laid back on itself in a loose loop beside the PLC (photo 2)."""
    point, normal = twist(at, heading_deg, GREY_WIDTH)
    ahead = Vector((math.cos(math.radians(heading_deg)), math.sin(math.radians(heading_deg)), 0.0))
    return [tuple(Vector(at[:2]) - ahead.xy * 20.0), point, tuple(Vector(at[:2]) + ahead.xy * 22.0)], [UP, normal, DOWN]


def grey_routes() -> list[Route]:
    grey = "ribbon_grey"
    routes = []
    for index, station in enumerate(STATIONS):
        target = board(station)
        if target is None:
            continue
        hx, hy, hz = plc_header(target)
        points: list[Point] = _from_plc(station, index)
        normals: list[Point] = [UP] * len(points)
        heading = board_heading(target, 90.0)
        if station in ("HBW", "SSC"):
            # Both boards stand behind the warehouse, their headers face its plate: straight in from the front.
            if station == "HBW":
                loop, loop_normals = _slack_loop((-446.0, 232.0), 60.0)
                points[3:3], normals[3:3] = loop, loop_normals
                normals[len(loop) + 3 :] = [DOWN] * (len(points) - len(loop) - 3)
            points += [(hx - 30.0 + 10.0 * index, hy - 44.0)]
            normals += [normals[-1]]
            tail = _into_header(target, heading)
        elif station == "MPO":
            # Behind the oven along the back edge, then across the top of its board into the header.
            points += [(-240.0, 270.0), (-150.0, 286.0), (-108.0, 330.0), (-40.0, 360.0), (40.0, 362.0), (96.0, 356.0)]
            normals += [UP] * 6
            tail = _into_header(target, heading, 8.0, 40.0)
        elif station == "VGR":
            # Photo 1: through the aisle behind the warehouse in loose folds, over the rail into the board from behind.
            crease, crease_normals = fold((-104.0, 266.0), 0.0, -92.0)
            roll, roll_normal = twist((-98.0, 186.0), -88.0, GREY_WIDTH)
            points += [(-260.0, 264.0), (-170.0, 266.0)] + crease + [(-100.0, 226.0), roll, (-82.0, 148.0), (hx - 30.0, hy + 70.0, 96.0)]
            normals += [UP, UP] + crease_normals + [UP, roll_normal, DOWN, DOWN]
            tail = _into_header(target, heading, 9.0, 36.0)
            normals += [DOWN, DOWN]
            routes.append(Route(f"ribbon_grey_PLC_{station}", "ribbon", GREY_WIDTH, grey, points + tail, normals, plugs=("idc", "idc")))
            continue
        else:
            # Photos 3 and 5: across the middle, over the gripper robot's board and the rail behind it.
            crease, crease_normals = fold((-122.0, 150.0), -90.0, -8.0)
            points += [(-250.0, 256.0), (-150.0, 258.0), (-124.0, 220.0)] + crease + [
                (-50.0, 138.0),
                (20.0, 132.0, 96.0),
                (90.0, 118.0, 96.0),
                (140.0, 86.0),
                (172.0, 46.0),
                (hx - 60.0, hy + 8.0),
            ]
            normals += [UP] * 3 + crease_normals + [UP] * 6
            tail = _into_header(target, heading + 0.0, 8.0, 40.0)
        normals += [normals[-1]] * len(tail)
        routes.append(Route(f"ribbon_grey_PLC_{station}", "ribbon", GREY_WIDTH, grey, points + tail, normals, plugs=("idc", "idc")))

    # Photo 1: a narrower grey cable from the gripper robot's board down the aisle to the delivery station, beside the TXT.
    vgr = board("VGR")
    if vgr is not None:
        sx, sy, sz = on_board(vgr, -64.0 + 6.0, -10.0, 9.0)
        roll, roll_normal = twist((-112.0, -30.0), -90.0, DPS_GREY_WIDTH, -1.0)
        points = [(sx, sy, sz), (sx - 26.0, sy - 4.0, sz - 4.0), (-108.0, 40.0), roll, (-104.0, -130.0), (-96.0, -196.0), (-70.0, -226.0), (-44.0, -238.0, STATION_PLATE_TOP + 9.0)]
        normals = [UP, UP, UP, roll_normal, DOWN, DOWN, DOWN, DOWN]
        routes.append(Route("ribbon_grey_VGR_DPS", "ribbon", DPS_GREY_WIDTH, grey, points, normals, plugs=("idc", "idc")))
    return routes


# ---------------------------------------------------------------- colour flat cables


def _from_model_header(name: str, index: int, out_deg: float) -> list[Point]:
    """Up out of a model header, bent over towards out_deg (factory frame)."""
    x, y, z = model_header(name, index)
    ahead = Vector((math.cos(math.radians(out_deg)), math.sin(math.radians(out_deg)), 0.0))
    return [(x, y, z + 3.0), (x + ahead.x * 10.0, y + ahead.y * 10.0, z + 9.0), (x + ahead.x * 26.0, y + ahead.y * 26.0, z + 4.0)]


def rainbow_routes() -> list[Route]:
    rb = tuple(kit.RAINBOW)
    plans: list[tuple[str, str, int, float, list[Point]]] = [
        # Photo 2: from the warehouse board round its outer end and along the back of the plate to the crane.
        ("HBW_crane", "HBW", 0, -90.0, [(-384.0, 330.0), (-390.0, 270.0), (-386.0, 220.0)]),
        # Photo 2: flat along the warehouse plate under the rack to the conveyor at the front.
        ("HBW_rack", "HBW", 1, -90.0, [(-266.0, 300.0, 88.0), (-262.0, 270.0), (-232.0, 238.0), (-200.0, 170.0), (-198.0, 90.0), (-194.0, 10.0), (-206.0, -60.0)]),
        # Photo 1: beside the rack, along the edge of the warehouse plate.
        ("HBW_edge", "HBW", 1, -90.0, [(-262.0, 300.0, 89.0), (-252.0, 266.0), (-150.0, 246.0), (-139.0, 170.0), (-160.0, 90.0), (-166.0, 0.0), (-150.0, -70.0)]),
        # The camera station's board behind the warehouse: along the back edge behind the oven.
        ("SSC", "SSC", 0, 0.0, [(-90.0, 362.0), (-20.0, 364.0), (60.0, 360.0)]),
        ("VGR", "VGR", 0, -90.0, [(-26.0, 112.0, 90.0), (-40.0, 70.0), (-26.0, 30.0), (-22.0, 0.0)]),
        ("SLD_ramp", "SLD", 0, 180.0, [(196.0, -40.0), (214.0, -110.0), (216.0, -200.0), (218.0, -260.0)]),
        ("SLD_entry", "SLD", 1, 180.0, [(198.0, 20.0), (220.0, 50.0), (256.0, 60.0)]),
        ("MPO", "MPO", 1, 180.0, [(100.0, 352.0, 80.0), (150.0, 366.0, 84.0), (220.0, 356.0), (290.0, 344.0), (330.0, 330.0)]),
    ]
    ends = {station: list(points) for station, points in STATION_ENDS.items()}
    chosen = {"HBW_crane": ends["HBW"][2], "HBW_rack": ends["HBW"][0], "HBW_edge": ends["HBW"][1], "SSC": ends["SSC"][0], "VGR": ends["VGR"][0], "SLD_ramp": ends["SLD"][0], "SLD_entry": ends["SLD"][1], "MPO": ends["MPO"][0]}
    routes = []
    for label, station, index, out_deg, middle in plans:
        name = board(station)
        if name is None:
            continue
        end = chosen[label]
        points = _from_model_header(name, index, out_deg) + middle + [end]
        routes.append(Route(f"ribbon_rainbow_{label}", "ribbon", RAINBOW_WIDTH, rb, points, plugs=("idc", "idc")))
    # The delivery station's grey cable ends at the plate beside the TXT; a colour cable carries on behind its parts.
    start, end = ends["DPS"][0], ends["DPS"][1]
    routes.append(Route("ribbon_rainbow_DPS", "ribbon", RAINBOW_WIDTH, rb, [start, (start[0] + 40.0, start[1] + 6.0), (60.0, -228.0), (110.0, -226.0), end], plugs=("idc", "idc")))
    return routes


# ---------------------------------------------------------------- single wires

# Planned by a script against the 9 V CAD (plan_wires.py in the work directory): from a plug on the part
# (first point, on the face of the CAD node named second), out and down past the part to the plate, along
# free plate to the end of the station's colour cable. (station, part, CAD node, points)
WIRES: tuple[tuple[str, str, str, tuple[Point, ...]], ...] = (
    ('DPS', 'DPSBTSmartController', 'DPSBTSmartController', ((166.2, -313.4, 118.6), (166.2, -313.4, 124.6), (161.8, -302.8, 124.6), (157.4, -292.2, 124.6), (153.0, -281.6, 124.6), (148.6, -270.9, 124.6), (148.6, -270.9, 114.0), (148.6, -270.9, 103.4), (148.6, -270.9, 92.8), (148.6, -270.9, 82.2), (148.6, -270.9, 71.5), (147.0, -268.0), (147.0, -232.0), (150.0, -230.0, 80.0))),
    ('DPS', 'DPSBTSmartController_b', 'DPSBTSmartController', ((164.9, -314.6, 118.6), (164.9, -314.6, 124.6), (160.5, -304.0, 124.6), (156.1, -293.4, 124.6), (151.7, -282.8, 124.6), (147.2, -272.1, 124.6), (147.2, -272.1, 114.0), (147.2, -272.1, 103.4), (147.2, -272.1, 92.8), (147.2, -272.1, 82.2), (147.2, -272.1, 71.5), (145.6, -269.2), (145.6, -233.2), (150.0, -230.0, 80.0))),
    ('DPS', 'DPSLightBarriersLED', 'DPSLightBarriersLED', ((28.4, -327.9, 119.6), (28.4, -327.9, 125.6), (-5.3, -329.2, 140.7), (-30.1, -323.8, 147.0), (-45.9, -311.8, 144.3), (-52.9, -293.2, 132.8), (-50.9, -267.9, 112.3), (-40.0, -236.0, 83.0))),
    ('DPS', 'DPSLightBarriersLED_b', 'DPSLightBarriersLED', ((28.2, -328.5, 119.6), (28.2, -328.5, 125.6), (-5.4, -329.8, 140.7), (-30.2, -324.4, 147.0), (-46.1, -312.4, 144.3), (-53.0, -293.8, 132.8), (-51.0, -268.5, 112.3), (-40.1, -236.6, 83.0))),
    ('DPS', 'DPSLightBarriersLED', 'DPSLightBarriersLED.001', ((208.4, -314.4, 164.5), (208.4, -314.4, 170.5), (198.6, -300.4, 155.9), (188.9, -286.3, 141.3), (179.2, -272.2, 126.7), (169.5, -258.1, 112.2), (159.7, -244.1, 97.6), (150.0, -230.0, 83.0))),
    ('DPS', 'DPSLightBarriersLED_b', 'DPSLightBarriersLED.001', ((208.3, -313.1, 164.5), (208.3, -313.1, 170.5), (198.6, -299.0, 155.9), (188.8, -285.0, 141.3), (179.1, -270.9, 126.7), (169.4, -256.8, 112.2), (159.7, -242.7, 97.6), (149.9, -228.7, 83.0))),
    ('DPS', 'DPSOpticalColorSensor', 'DPSOpticalColorSensor', ((113.7, -313.4, 103.6), (113.7, -313.4, 109.6), (119.8, -299.5, 127.4), (125.8, -285.6, 136.3), (131.9, -271.7, 136.3), (137.9, -257.8, 127.4), (144.0, -243.9, 109.7), (150.0, -230.0, 83.0))),
    ('DPS', 'DPSOpticalColorSensor_b', 'DPSOpticalColorSensor', ((114.2, -314.8, 103.6), (114.2, -314.8, 109.6), (120.2, -300.9, 127.4), (126.2, -287.0, 136.3), (132.3, -273.1, 136.3), (138.3, -259.2, 127.4), (144.4, -245.3, 109.7), (150.4, -231.4, 83.0))),
    ('DPS', 'DPSPhotoTransistor', 'DPSPhotoTransistor', ((79.1, -327.9, 119.6), (79.1, -327.9, 125.6), (79.6, -303.4, 118.5), (84.7, -282.2, 111.4), (94.3, -264.3, 104.3), (108.4, -249.6, 97.2), (126.9, -238.2, 90.1), (150.0, -230.0, 83.0))),
    ('DPS', 'DPSPhotoTransistor_b', 'DPSPhotoTransistor', ((78.4, -328.5, 119.6), (78.4, -328.5, 125.6), (79.0, -304.0, 118.5), (84.1, -282.8, 111.4), (93.7, -264.8, 104.3), (107.7, -250.1, 97.2), (126.3, -238.7, 90.1), (149.4, -230.6, 83.0))),
    ('DPS', 'DPSPhotoTransistor', 'DPSPhotoTransistor.001', ((259.1, -314.4, 164.5), (259.1, -314.4, 170.5), (240.9, -300.4, 155.9), (222.7, -286.3, 141.3), (204.5, -272.2, 126.7), (186.4, -258.1, 112.2), (168.2, -244.1, 97.6), (150.0, -230.0, 83.0))),
    ('DPS', 'DPSPhotoTransistor_b', 'DPSPhotoTransistor.001', ((259.9, -315.4, 164.5), (259.9, -315.4, 170.5), (241.7, -301.3, 155.9), (223.5, -287.2, 141.3), (205.3, -273.1, 126.7), (187.1, -259.1, 112.2), (169.0, -245.0, 97.6), (150.8, -230.9, 83.0))),
    ('HBW', 'HBWEnvironmentalSensor', 'HBWEnvironmentalSensor', ((-226.8, -256.0, 150.8), (-233.8, -256.0, 150.8), (-236.0, -252.2, 150.8), (-236.0, -252.2, 139.5), (-236.0, -252.2, 128.2), (-236.0, -252.2, 116.8), (-236.0, -252.2, 105.5), (-236.0, -252.2, 94.2), (-236.0, -252.2, 82.9), (-236.0, -252.2, 71.5), (-243.0, -238.0), (-264.0, -214.0), (-264.0, -175.0), (-264.0, -136.0), (-264.0, -127.0), (-258.0, -118.0), (-258.0, -115.0), (-252.0, -103.0), (-249.0, -100.0), (-246.0, -100.0), (-243.0, -100.0), (-231.0, -106.0), (-201.0, -106.0), (-196.0, -100.0, 80.0))),
    ('HBW', 'HBWPhotoResistor', 'HBWPhotoResistor', ((-201.3, -246.2, 165.7), (-201.3, -239.2, 165.7), (-208.4, -239.1, 165.7), (-208.4, -239.1, 155.3), (-208.4, -239.1, 144.8), (-208.4, -239.1, 134.3), (-208.4, -239.1, 123.9), (-208.4, -239.1, 113.4), (-208.4, -239.1, 102.9), (-208.4, -239.1, 92.5), (-208.4, -239.1, 82.0), (-208.4, -239.1, 71.5), (-222.0, -235.0), (-225.0, -235.0), (-246.0, -232.0), (-264.0, -214.0), (-264.0, -175.0), (-264.0, -136.0), (-264.0, -127.0), (-258.0, -118.0), (-258.0, -115.0), (-252.0, -103.0), (-249.0, -100.0), (-246.0, -100.0), (-243.0, -100.0), (-231.0, -106.0), (-201.0, -106.0), (-196.0, -100.0, 80.0))),
    ('HBW', 'HBWConveyorLightBarriersLEDEnd', 'HBWConveyorLightBarriersLEDEnd', ((-141.3, -127.9, 196.2), (-141.3, -127.9, 202.2), (-147.4, -113.1, 202.2), (-147.4, -113.1, 192.1), (-147.4, -113.1, 182.1), (-147.4, -113.1, 172.0), (-147.4, -113.1, 162.0), (-147.4, -113.1, 151.9), (-147.4, -113.1, 141.9), (-147.4, -113.1, 131.8), (-147.4, -113.1, 121.8), (-147.4, -113.1, 111.7), (-147.4, -113.1, 101.7), (-147.4, -113.1, 91.6), (-147.4, -113.1, 81.6), (-147.4, -113.1, 71.5), (-144.0, -103.0), (-142.0, -100.0, 80.0))),
    ('HBW', 'HBWConveyorLightBarriersLEDStart', 'HBWConveyorLightBarriersLEDStart', ((-246.3, -127.9, 196.2), (-246.3, -127.9, 202.2), (-240.2, -113.1, 202.2), (-240.2, -113.1, 192.1), (-240.2, -113.1, 182.1), (-240.2, -113.1, 172.0), (-240.2, -113.1, 162.0), (-240.2, -113.1, 151.9), (-240.2, -113.1, 141.9), (-240.2, -113.1, 131.8), (-240.2, -113.1, 121.8), (-240.2, -113.1, 111.7), (-240.2, -113.1, 101.7), (-240.2, -113.1, 91.6), (-240.2, -113.1, 81.6), (-240.2, -113.1, 71.5), (-225.0, -109.0), (-201.0, -106.0), (-196.0, -100.0, 80.0))),
    ('HBW', 'HBWConveyorMiniMotor', 'HBWConveyorMiniMotor', ((-165.2, -241.2, 106.2), (-165.2, -248.2, 106.2), (-174.5, -245.1, 106.2), (-174.5, -245.1, 94.7), (-174.5, -245.1, 83.1), (-174.5, -245.1, 71.5), (-180.0, -244.0), (-183.0, -241.0), (-186.0, -238.0), (-189.0, -238.0), (-198.0, -238.0), (-201.0, -238.0), (-204.0, -238.0), (-207.0, -238.0), (-222.0, -235.0), (-225.0, -235.0), (-246.0, -232.0), (-264.0, -214.0), (-264.0, -175.0), (-264.0, -136.0), (-264.0, -127.0), (-258.0, -118.0), (-258.0, -115.0), (-252.0, -103.0), (-249.0, -100.0), (-246.0, -100.0), (-243.0, -100.0), (-231.0, -106.0), (-201.0, -106.0), (-196.0, -100.0, 80.0))),
    ('HBW', 'HBWConveyorMiniMotor_b', 'HBWConveyorMiniMotor', ((-165.9, -242.1, 106.2), (-165.9, -249.1, 106.2), (-175.2, -245.9, 106.2), (-175.2, -245.9, 94.7), (-175.2, -245.9, 83.1), (-175.2, -245.9, 71.5), (-180.7, -244.9), (-183.7, -241.9), (-186.7, -238.9), (-189.7, -238.9), (-198.7, -238.9), (-201.7, -238.9), (-204.7, -238.9), (-207.7, -238.9), (-222.7, -235.9), (-225.7, -235.9), (-246.7, -232.9), (-264.7, -214.9), (-264.7, -175.9), (-264.7, -136.9), (-264.7, -127.9), (-258.7, -118.9), (-258.7, -115.9), (-252.7, -103.9), (-249.7, -100.9), (-246.7, -100.9), (-243.7, -100.9), (-231.7, -106.9), (-201.7, -106.9), (-196.0, -100.0, 80.0))),
    ('HBW', 'HBWConveyorOpticalColorSensor', 'HBWConveyorOpticalColorSensor', ((-186.3, -119.9, 195.1), (-186.3, -112.9, 195.1), (-186.3, -109.9, 195.1), (-186.3, -109.9, 184.8), (-186.3, -109.9, 174.5), (-186.3, -109.9, 164.2), (-186.3, -109.9, 153.9), (-186.3, -109.9, 143.6), (-186.3, -109.9, 133.3), (-186.3, -109.9, 123.0), (-186.3, -109.9, 112.7), (-186.3, -109.9, 102.4), (-186.3, -109.9, 92.1), (-186.3, -109.9, 81.8), (-186.3, -109.9, 71.5), (-196.0, -100.0, 80.0))),
    ('HBW', 'HBWConveyorPhotoTransistorEnd', 'HBWConveyorPhotoTransistorEnd', ((-141.3, -198.6, 193.6), (-141.3, -198.6, 199.6), (-97.0, -181.8, 180.2), (-70.4, -165.2, 160.7), (-61.7, -148.7, 141.3), (-70.7, -132.4, 121.9), (-97.4, -116.1, 102.4), (-142.0, -100.0, 83.0))),
    ('HBW', 'HBWConveyorPhotoTransistorStart', 'HBWConveyorPhotoTransistorStart', ((-256.8, -199.1, 186.1), (-263.8, -199.1, 186.1), (-263.9, -192.0, 186.1), (-263.9, -192.0, 175.7), (-263.9, -192.0, 165.3), (-263.9, -192.0, 154.9), (-263.9, -192.0, 144.4), (-263.9, -192.0, 134.0), (-263.9, -192.0, 123.6), (-263.9, -192.0, 113.2), (-263.9, -192.0, 102.8), (-263.9, -192.0, 92.4), (-263.9, -192.0, 82.0), (-263.9, -192.0, 71.5), (-264.0, -154.0), (-264.0, -127.0), (-258.0, -118.0), (-258.0, -115.0), (-252.0, -103.0), (-249.0, -100.0), (-246.0, -100.0), (-243.0, -100.0), (-231.0, -106.0), (-201.0, -106.0), (-196.0, -100.0, 80.0))),
    ('HBW', 'HBWCraneEncoderMotor', 'HBWCraneEncoderMotor', ((-343.8, 206.2, 123.6), (-343.8, 206.2, 129.6), (-355.1, 206.2, 129.6), (-366.5, 206.2, 129.6), (-377.8, 206.2, 129.6), (-377.8, 206.2, 118.0), (-377.8, 206.2, 106.4), (-377.8, 206.2, 94.8), (-377.8, 206.2, 83.2), (-377.8, 206.2, 71.5), (-381.0, 185.0, 86.8), (-382.0, 186.0, 80.0))),
    ('HBW', 'HBWCraneEncoderMotor_b', 'HBWCraneEncoderMotor', ((-343.8, 204.9, 123.6), (-343.8, 204.9, 129.6), (-355.2, 204.9, 129.6), (-366.5, 204.9, 129.6), (-377.8, 204.9, 129.6), (-377.8, 204.9, 118.0), (-377.8, 204.9, 106.4), (-377.8, 204.9, 94.8), (-377.8, 204.9, 83.2), (-377.8, 204.9, 71.5), (-381.0, 183.7, 86.8), (-382.0, 186.0, 80.0))),
    ('HBW', 'HBWMiniSwitch', 'HBWMiniSwitch', ((-342.6, -239.7, 117.7), (-342.6, -232.7, 117.7), (-333.3, -235.9, 117.7), (-333.3, -235.9, 106.2), (-333.3, -235.9, 94.6), (-333.3, -235.9, 83.1), (-333.3, -235.9, 71.5), (-321.0, -220.0), (-306.0, -205.0, 86.8), (-303.0, -205.0), (-291.0, -190.0), (-264.0, -163.0), (-264.0, -127.0), (-258.0, -118.0), (-258.0, -115.0), (-252.0, -103.0), (-249.0, -100.0), (-246.0, -100.0), (-243.0, -100.0), (-231.0, -106.0), (-201.0, -106.0), (-196.0, -100.0, 80.0))),
    ('MPO', 'MPOConveyorLightBarriersLED', 'MPOConveyorLightBarriersLED', ((384.1, 121.6, 133.6), (384.1, 121.6, 139.6), (422.2, 161.9, 130.2), (442.8, 199.2, 120.7), (445.9, 233.4, 111.3), (431.4, 264.7, 101.9), (399.5, 292.9, 92.4), (350.0, 318.0, 83.0))),
    ('MPO', 'MPOConveyorMiniMotor', 'MPOConveyorMiniMotor', ((368.7, 270.2, 111.1), (368.7, 270.2, 117.1), (357.6, 274.8, 117.1), (346.5, 279.4, 117.1), (346.5, 279.4, 105.7), (346.5, 279.4, 94.3), (346.5, 279.4, 82.9), (346.5, 279.4, 71.5), (348.0, 296.0), (350.0, 318.0, 80.0))),
    ('MPO', 'MPOConveyorMiniMotor_b', 'MPOConveyorMiniMotor', ((368.6, 268.9, 111.1), (368.6, 268.9, 117.1), (357.5, 273.5, 117.1), (346.4, 278.1, 117.1), (346.4, 278.1, 105.7), (346.4, 278.1, 94.3), (346.4, 278.1, 82.9), (346.4, 278.1, 71.5), (347.9, 294.7), (350.0, 318.0, 80.0))),
    ('MPO', 'MPOConveyorPhotoTransistor', 'MPOConveyorPhotoTransistor', ((295.5, 121.6, 126.1), (288.5, 121.6, 126.1), (294.7, 132.2, 126.1), (300.8, 142.8, 126.1), (307.0, 153.4, 126.1), (313.1, 164.1, 126.1), (313.1, 164.1, 115.2), (313.1, 164.1, 104.3), (313.1, 164.1, 93.4), (313.1, 164.1, 82.5), (313.1, 164.1, 71.5), (309.0, 164.0), (306.0, 167.0), (306.0, 206.0), (306.0, 209.0), (306.0, 212.0), (309.0, 215.0), (312.0, 218.0), (312.0, 221.0), (315.0, 224.0), (327.0, 224.0), (330.0, 224.0), (333.0, 227.0), (336.0, 230.0), (339.0, 230.0), (342.0, 230.0), (345.0, 230.0), (348.0, 230.0), (351.0, 230.0), (354.0, 233.0), (354.0, 236.0), (354.0, 239.0), (351.0, 242.0), (354.0, 245.0), (354.0, 248.0), (354.0, 251.0), (354.0, 254.0), (351.0, 257.0), (348.0, 260.0), (348.0, 296.0), (350.0, 318.0, 80.0))),
    ('MPO', 'MPOFeederMiniMotor', 'MPOFeederMiniMotor', ((327.3, 242.8, 115.9), (327.3, 242.8, 121.9), (333.4, 257.6, 121.9), (333.4, 257.6, 111.8), (333.4, 257.6, 101.8), (333.4, 257.6, 91.7), (333.4, 257.6, 81.6), (333.4, 257.6, 71.5), (333.0, 260.0), (336.0, 272.0), (348.0, 287.0), (348.0, 296.0), (350.0, 318.0, 80.0))),
    ('MPO', 'MPOFeederMiniMotor_b', 'MPOFeederMiniMotor', ((328.1, 243.1, 115.9), (328.1, 243.1, 121.9), (334.2, 257.8, 121.9), (334.2, 257.8, 111.8), (334.2, 257.8, 101.8), (334.2, 257.8, 91.7), (334.2, 257.8, 81.6), (334.2, 257.8, 71.5), (333.9, 260.2), (336.9, 272.2), (348.9, 287.2), (348.9, 296.2), (350.0, 318.0, 80.0))),
    ('MPO', 'MPOFeederMiniSwitchEnd', 'MPOFeederMiniSwitchEnd', ((289.0, 145.6, 141.4), (289.0, 145.6, 147.4), (297.5, 154.0, 147.4), (306.0, 162.5, 147.4), (306.0, 162.5, 136.6), (306.0, 162.5, 125.7), (306.0, 162.5, 114.9), (306.0, 162.5, 104.1), (306.0, 162.5, 93.2), (306.0, 162.5, 82.4), (306.0, 162.5, 71.5), (306.0, 203.0), (306.0, 206.0), (306.0, 209.0), (306.0, 212.0), (309.0, 215.0), (312.0, 218.0), (312.0, 221.0), (315.0, 224.0), (327.0, 224.0), (330.0, 224.0), (333.0, 227.0), (336.0, 230.0), (339.0, 230.0), (342.0, 230.0), (345.0, 230.0), (348.0, 230.0), (351.0, 230.0), (354.0, 233.0), (354.0, 236.0), (354.0, 239.0), (351.0, 242.0), (354.0, 245.0), (354.0, 248.0), (354.0, 251.0), (354.0, 254.0), (351.0, 257.0), (348.0, 260.0), (348.0, 296.0), (350.0, 318.0, 80.0))),
    ('MPO', 'MPOFeederMiniSwitchSaw', 'MPOFeederMiniSwitchSaw', ((231.2, 242.8, 111.6), (231.2, 242.8, 117.6), (242.5, 254.1, 117.6), (242.5, 254.1, 106.1), (242.5, 254.1, 94.6), (242.5, 254.1, 83.1), (242.5, 254.1, 71.5), (243.0, 257.0), (243.0, 260.0), (261.0, 278.0), (270.0, 293.0), (270.0, 302.0), (273.0, 311.0), (279.0, 317.0, 64.8), (282.0, 317.0), (285.0, 317.0), (300.0, 314.0), (339.0, 314.0), (345.0, 314.0), (350.0, 318.0, 80.0))),
    ('MPO', 'MPOFeederMiniSwitchStart', 'MPOFeederMiniSwitchStart', ((277.2, 143.3, 127.7), (277.2, 150.3, 127.7), (283.7, 162.5, 127.7), (290.2, 174.7, 127.7), (290.2, 174.7, 116.5), (290.2, 174.7, 105.2), (290.2, 174.7, 94.0), (290.2, 174.7, 82.8), (290.2, 174.7, 71.5), (291.0, 182.0), (306.0, 200.0), (306.0, 206.0), (306.0, 209.0), (306.0, 212.0), (309.0, 215.0), (312.0, 218.0), (312.0, 221.0), (315.0, 224.0), (327.0, 224.0), (330.0, 224.0), (333.0, 227.0), (336.0, 230.0), (339.0, 230.0), (342.0, 230.0), (345.0, 230.0), (348.0, 230.0), (351.0, 230.0), (354.0, 233.0), (354.0, 236.0), (354.0, 239.0), (351.0, 242.0), (354.0, 245.0), (354.0, 248.0), (354.0, 251.0), (354.0, 254.0), (351.0, 257.0), (348.0, 260.0), (348.0, 296.0), (350.0, 318.0, 80.0))),
    ('MPO', 'MPOCraneMiniSwitchFeeder', 'MPOCraneMiniSwitchFeeder', ((276.5, 107.3, 112.7), (269.5, 107.3, 112.7), (270.3, 122.1, 112.7), (270.3, 122.1, 102.4), (270.3, 122.1, 92.1), (270.3, 122.1, 81.8), (270.3, 122.1, 71.5), (267.0, 128.0), (267.0, 131.0), (267.0, 134.0), (267.0, 137.0), (270.0, 140.0), (270.0, 143.0), (273.0, 146.0), (273.0, 149.0), (276.0, 152.0), (276.0, 155.0), (279.0, 158.0), (279.0, 161.0), (279.0, 164.0), (282.0, 167.0), (285.0, 170.0), (291.0, 176.0), (291.0, 182.0), (306.0, 200.0), (306.0, 206.0), (306.0, 209.0), (306.0, 212.0), (309.0, 215.0), (312.0, 218.0), (312.0, 221.0), (315.0, 224.0), (327.0, 224.0), (330.0, 224.0), (333.0, 227.0), (336.0, 230.0), (339.0, 230.0), (342.0, 230.0), (345.0, 230.0), (348.0, 230.0), (351.0, 230.0), (354.0, 233.0), (354.0, 236.0), (354.0, 239.0), (351.0, 242.0), (354.0, 245.0), (354.0, 248.0), (354.0, 251.0), (354.0, 254.0), (351.0, 257.0), (348.0, 260.0), (348.0, 296.0), (350.0, 318.0, 80.0))),
    ('MPO', 'MPOOvenTrayMiniMotor', 'MPOOvenTrayMiniMotor', ((64.2, 265.2, 92.6), (71.2, 265.2, 92.6), (115.1, 287.7, 91.0), (160.0, 304.6, 89.4), (206.0, 316.2, 87.8), (252.9, 322.2, 86.2), (301.0, 322.8, 84.6), (350.0, 318.0, 83.0))),
    ('MPO', 'MPOOvenTrayMiniMotor_b', 'MPOOvenTrayMiniMotor', ((64.0, 266.1, 92.6), (71.0, 266.1, 92.6), (114.9, 288.5, 91.0), (159.8, 305.5, 89.4), (205.7, 317.0, 87.8), (252.7, 323.1, 86.2), (300.7, 323.7, 84.6), (349.8, 318.9, 83.0))),
    ('MPO', 'MPOSawMotor', 'MPOSawMotor', ((244.2, 285.2, 196.6), (251.2, 285.2, 196.6), (253.4, 289.0, 196.6), (253.4, 289.0, 186.2), (253.4, 289.0, 175.8), (253.4, 289.0, 165.3), (253.4, 289.0, 154.9), (253.4, 289.0, 144.5), (253.4, 289.0, 134.1), (253.4, 289.0, 123.6), (253.4, 289.0, 113.2), (253.4, 289.0, 102.8), (253.4, 289.0, 92.4), (253.4, 289.0, 82.0), (253.4, 289.0, 71.5), (270.0, 305.0), (273.0, 311.0), (279.0, 317.0, 64.8), (282.0, 317.0), (285.0, 317.0), (300.0, 314.0), (339.0, 314.0), (345.0, 314.0), (350.0, 318.0, 80.0))),
    ('SLD', 'SLDLightBarriersLEDBlue', 'SLDLightBarriersLEDBlue', ((256.2, -302.5, 103.6), (256.2, -302.5, 109.6), (245.1, -297.9, 109.6), (234.0, -293.3, 109.6), (234.0, -293.3, 96.9), (234.0, -293.3, 84.2), (234.0, -293.3, 71.5), (222.0, -292.0, 80.0))),
    ('SLD', 'SLDPhotoTransistorBlue', 'SLDPhotoTransistorBlue', ((256.2, -249.3, 103.7), (256.2, -249.3, 109.7), (244.2, -249.3, 109.7), (232.2, -249.3, 109.7), (232.2, -249.3, 97.0), (232.2, -249.3, 84.3), (232.2, -249.3, 71.5), (222.0, -286.0), (222.0, -292.0, 80.0))),
    ('SLD', 'SLDLightBarriersLEDEntry', 'SLDLightBarriersLEDEntry', ((323.4, 91.6, 133.6), (323.4, 91.6, 139.6), (307.4, 91.6, 139.6), (307.4, 91.6, 128.8), (307.4, 91.6, 118.0), (307.4, 91.6, 107.2), (307.4, 91.6, 96.4), (307.4, 91.6, 85.6), (307.4, 91.6, 74.8), (307.4, 91.6, 64.0), (303.0, 89.0), (300.0, 86.0), (297.0, 83.0), (297.0, 80.0), (297.0, 77.0), (297.0, 74.0), (297.0, 71.0), (294.0, 71.0), (291.0, 68.0), (290.0, 58.0, 80.0))),
    ('SLD', 'SLDPhotoTransistorEntry', 'SLDPhotoTransistorEntry', ((369.1, 91.6, 133.6), (369.1, 91.6, 139.6), (359.1, 91.6, 139.6), (349.1, 91.6, 139.6), (339.1, 91.6, 139.6), (329.1, 91.6, 139.6), (319.1, 91.6, 139.6), (309.1, 91.6, 139.6), (309.1, 91.6, 128.8), (309.1, 91.6, 118.0), (309.1, 91.6, 107.2), (309.1, 91.6, 96.4), (309.1, 91.6, 85.6), (309.1, 91.6, 74.8), (309.1, 91.6, 64.0), (306.0, 89.0), (303.0, 86.0), (300.0, 86.0), (297.0, 83.0), (297.0, 80.0), (297.0, 77.0), (297.0, 74.0), (297.0, 71.0), (294.0, 71.0), (291.0, 68.0), (290.0, 58.0, 80.0))),
    ('SLD', 'SLDLightBarriersLEDRed', 'SLDLightBarriersLEDRed', ((271.2, -242.5, 103.7), (271.2, -242.5, 109.7), (260.6, -246.9, 109.7), (250.0, -251.3, 109.7), (239.3, -255.7, 109.7), (228.7, -260.1, 109.7), (228.7, -260.1, 97.0), (228.7, -260.1, 84.3), (228.7, -260.1, 71.5), (222.0, -292.0, 80.0))),
    ('SLD', 'SLDPhotoTransistorRed', 'SLDPhotoTransistorRed', ((271.2, -189.3, 103.7), (271.2, -189.3, 109.7), (260.6, -193.7, 109.7), (250.0, -198.1, 109.7), (239.3, -202.5, 109.7), (228.7, -206.9, 109.7), (228.7, -206.9, 97.0), (228.7, -206.9, 84.3), (228.7, -206.9, 71.5), (228.0, -217.0), (225.0, -241.0), (222.0, -280.0), (222.0, -292.0, 80.0))),
    ('SLD', 'SLDLightBarriersLEDSecond', 'SLDLightBarriersLEDSecond', ((319.6, -133.4, 133.6), (319.6, -133.4, 139.6), (315.0, -122.3, 139.6), (310.4, -111.3, 139.6), (310.4, -111.3, 128.3), (310.4, -111.3, 116.9), (310.4, -111.3, 105.6), (310.4, -111.3, 94.2), (310.4, -111.3, 82.9), (310.4, -111.3, 71.5), (300.0, -100.0), (300.0, -61.0), (300.0, -55.0), (303.0, -46.0), (303.0, -7.0), (303.0, 23.0), (300.0, 32.0), (297.0, 53.0), (290.0, 58.0, 80.0))),
    ('SLD', 'SLDPhotoTransistorSecond', 'SLDPhotoTransistorSecond', ((371.1, -133.4, 133.6), (371.1, -133.4, 139.6), (361.8, -129.6, 139.6), (352.6, -125.8, 139.6), (343.3, -122.0, 139.6), (334.1, -118.1, 139.6), (324.9, -114.3, 139.6), (315.6, -110.5, 139.6), (306.4, -106.6, 139.6), (297.1, -102.8, 139.6), (297.1, -102.8, 128.3), (297.1, -102.8, 116.9), (297.1, -102.8, 105.6), (297.1, -102.8, 94.2), (297.1, -102.8, 82.9), (297.1, -102.8, 71.5), (300.0, -64.0), (300.0, -55.0), (303.0, -46.0), (303.0, -7.0), (303.0, 23.0), (300.0, 32.0), (297.0, 53.0), (290.0, 58.0, 80.0))),
    ('SLD', 'SLDLightBarriersLEDWhite', 'SLDLightBarriersLEDWhite', ((256.2, -182.5, 103.7), (256.2, -182.5, 109.7), (244.2, -182.5, 109.7), (232.2, -182.5, 109.7), (232.2, -182.5, 97.0), (232.2, -182.5, 84.3), (232.2, -182.5, 71.5), (228.0, -217.0), (225.0, -241.0), (222.0, -280.0), (222.0, -292.0, 80.0))),
    ('SLD', 'SLDPhotoTransistorWhite', 'SLDPhotoTransistorWhite', ((256.2, -129.3, 103.7), (256.2, -129.3, 109.7), (267.5, -118.0, 109.7), (267.5, -118.0, 98.3), (267.5, -118.0, 86.8), (267.5, -118.0, 75.4), (267.5, -118.0, 63.9), (267.0, -115.0), (267.0, -112.0), (285.0, -94.0), (300.0, -76.0), (300.0, -55.0), (303.0, -46.0), (303.0, -7.0), (303.0, 23.0), (300.0, 32.0), (297.0, 53.0), (290.0, 58.0, 80.0))),
    ('SLD', 'SLDMiniSwitch', 'SLDMiniSwitch', ((311.5, 63.1, 113.9), (311.5, 63.1, 119.9), (296.7, 56.9, 119.9), (296.7, 56.9, 107.8), (296.7, 56.9, 95.7), (296.7, 56.9, 83.6), (296.7, 56.9, 71.5), (290.0, 58.0, 80.0))),
    ('SLD', 'SLDOpticalColorSensor', 'SLDOpticalColorSensor', ((346.2, -28.4, 166.4), (346.2, -28.4, 172.4), (335.6, -24.0, 172.4), (325.0, -19.6, 172.4), (314.3, -15.2, 172.4), (303.7, -10.8, 172.4), (303.7, -10.8, 162.3), (303.7, -10.8, 152.2), (303.7, -10.8, 142.1), (303.7, -10.8, 132.1), (303.7, -10.8, 122.0), (303.7, -10.8, 111.9), (303.7, -10.8, 101.8), (303.7, -10.8, 91.7), (303.7, -10.8, 81.6), (303.7, -10.8, 71.5), (303.0, 23.0), (300.0, 32.0), (297.0, 53.0), (290.0, 58.0, 80.0))),
    ('SSC', 'MPOEncoderMotor', 'MPOEncoderMotor', ((-39.3, 221.0, 248.3), (-46.3, 221.0, 248.3), (-49.7, 276.0, 220.8), (-41.7, 317.4, 193.2), (-22.3, 345.0, 165.7), (8.4, 359.0, 138.1), (50.5, 359.3, 110.6), (104.0, 346.0, 83.0))),
    ('SSC', 'MPOEncoderMotor_b', 'MPOEncoderMotor', ((-40.5, 221.5, 248.3), (-47.5, 221.5, 248.3), (-50.9, 276.5, 220.8), (-42.9, 317.8, 193.2), (-23.5, 345.5, 165.7), (7.2, 359.5, 138.1), (49.3, 359.8, 110.6), (102.8, 346.5, 83.0))),
    ('SSC', 'MPOLEDGreen', 'MPOLEDGreen', ((-28.8, 241.6, 280.6), (-28.8, 241.6, 286.6), (-34.1, 293.9, 252.7), (-28.5, 332.3, 218.7), (-11.9, 356.7, 184.8), (15.8, 367.1, 150.9), (54.4, 363.5, 116.9), (104.0, 346.0, 83.0))),
    ('SSC', 'MPOLEDGreen_b', 'MPOLEDGreen', ((-29.8, 242.0, 280.6), (-29.8, 242.0, 286.6), (-35.2, 294.3, 252.7), (-29.5, 332.7, 218.7), (-12.9, 357.1, 184.8), (14.7, 367.5, 150.9), (53.3, 364.0, 116.9), (103.0, 346.4, 83.0))),
    ('SSC', 'MPOLEDOrange', 'MPOLEDOrange', ((-28.8, 219.1, 280.6), (-28.8, 219.1, 286.6), (-37.4, 272.4, 274.9), (-33.7, 312.8, 254.3), (-17.7, 340.4, 224.8), (10.6, 355.1, 186.4), (51.2, 357.0, 139.2), (104.0, 346.0, 83.0))),
    ('SSC', 'MPOLEDOrange_b', 'MPOLEDOrange', ((-29.6, 218.4, 280.6), (-29.6, 218.4, 286.6), (-38.1, 271.7, 274.9), (-34.4, 312.1, 254.3), (-18.4, 339.7, 224.8), (9.8, 354.4, 186.4), (50.4, 356.3, 139.2), (103.2, 345.3, 83.0))),
    ('SSC', 'MPOLEDRed', 'MPOLEDRed', ((-39.3, 196.6, 270.9), (-46.3, 196.6, 270.9), (-52.6, 253.0, 239.6), (-46.3, 296.8, 208.3), (-27.6, 328.0, 177.0), (3.8, 346.6, 145.6), (47.6, 352.6, 114.3), (104.0, 346.0, 83.0))),
    ('SSC', 'MPOLEDRed_b', 'MPOLEDRed', ((-38.4, 195.1, 270.9), (-45.4, 195.1, 270.9), (-51.7, 251.5, 239.6), (-45.4, 295.3, 208.3), (-26.6, 326.5, 177.0), (4.7, 345.1, 145.6), (48.5, 351.1, 114.3), (104.9, 344.5, 83.0))),
    ('SSC', 'MPOMiniSwitch', 'MPOMiniSwitch', ((124.2, 219.1, 250.3), (131.2, 219.1, 250.3), (153.8, 246.0, 214.1), (165.6, 270.7, 181.2), (166.5, 293.0, 151.6), (156.5, 313.0, 125.4), (135.7, 330.7, 102.5), (104.0, 346.0, 83.0))),
    ('SSC', 'MPOMiniSwitch_b', 'MPOMiniSwitch', ((123.4, 218.5, 250.3), (130.4, 218.5, 250.3), (153.0, 245.5, 214.1), (164.8, 270.2, 181.2), (165.7, 292.5, 151.6), (155.7, 312.5, 125.4), (134.9, 330.1, 102.5), (103.2, 345.5, 83.0))),
    ('SSC', 'MPOEncoderMotor', 'MPOEncoderMotor.001', ((84.2, 259.6, 285.8), (84.2, 266.6, 285.8), (114.5, 273.1, 252.0), (133.9, 282.3, 218.2), (142.6, 294.2, 184.4), (140.5, 308.8, 150.6), (127.7, 326.0, 116.8), (104.0, 346.0, 83.0))),
    ('SSC', 'MPOEncoderMotor_b', 'MPOEncoderMotor.001', ((83.6, 260.7, 285.8), (83.6, 267.7, 285.8), (113.9, 274.2, 252.0), (133.4, 283.4, 218.2), (142.1, 295.3, 184.4), (140.0, 309.9, 150.6), (127.1, 327.2, 116.8), (103.4, 347.1, 83.0))),
    ('SSC', 'MPOMiniSwitch', 'MPOMiniSwitch.001', ((36.4, 232.4, 288.2), (36.4, 239.4, 288.2), (10.2, 280.9, 254.0), (-1.1, 313.0, 219.8), (2.6, 335.5, 185.6), (21.4, 348.5, 151.4), (55.2, 352.0, 117.2), (104.0, 346.0, 83.0))),
    ('SSC', 'MPOMiniSwitch_b', 'MPOMiniSwitch.001', ((35.5, 231.1, 288.2), (35.5, 238.1, 288.2), (9.2, 279.6, 254.0), (-2.0, 311.7, 219.8), (1.7, 334.2, 185.6), (20.5, 347.2, 151.4), (54.3, 350.7, 117.2), (103.1, 344.7, 83.0))),
    ('VGR', 'VGREncoderMotor', 'VGREncoderMotor', ((42.3, -64.6, 111.1), (42.3, -64.6, 117.1), (34.3, -56.6, 117.1), (26.3, -48.6, 117.1), (18.3, -40.6, 117.1), (18.3, -40.6, 105.7), (18.3, -40.6, 94.3), (18.3, -40.6, 82.9), (18.3, -40.6, 71.5), (-14.0, -36.0, 80.0))),
    ('VGR', 'VGREncoderMotor_b', 'VGREncoderMotor', ((43.4, -63.8, 111.1), (43.4, -63.8, 117.1), (35.4, -55.8, 117.1), (27.4, -47.8, 117.1), (19.4, -39.8, 117.1), (19.4, -39.8, 105.7), (19.4, -39.8, 94.3), (19.4, -39.8, 82.9), (19.4, -39.8, 71.5), (-14.0, -36.0, 80.0))),
    ('VGR', 'VGRMiniSwitchRotor', 'VGRMiniSwitchRotor', ((22.2, -80.9, 123.6), (22.2, -80.9, 129.6), (7.4, -74.8, 129.6), (7.4, -74.8, 118.0), (7.4, -74.8, 106.4), (7.4, -74.8, 94.8), (7.4, -74.8, 83.2), (7.4, -74.8, 71.5), (3.0, -76.0), (0.0, -73.0), (0.0, -70.0), (-3.0, -58.0), (-15.0, -43.0), (-14.0, -36.0, 80.0))),
    ('VGR', 'VGRMiniSwitchRotor_b', 'VGRMiniSwitchRotor', ((21.8, -81.1, 123.6), (21.8, -81.1, 129.6), (7.1, -74.9, 129.6), (7.1, -74.9, 118.0), (7.1, -74.9, 106.4), (7.1, -74.9, 94.8), (7.1, -74.9, 83.2), (7.1, -74.9, 71.5), (2.6, -76.1), (-0.4, -73.1), (-0.4, -70.1), (-3.4, -58.1), (-15.4, -43.1), (-14.0, -36.0, 80.0))),
    ('VGR', 'VGREncoderMotorVertical', 'VGREncoderMotorVertical', ((122.3, -158.1, 361.4), (122.3, -158.1, 367.4), (129.2, -104.7, 328.3), (124.3, -64.4, 285.9), (107.5, -37.5, 240.2), (78.9, -23.7, 191.1), (38.4, -23.2, 138.7), (-14.0, -36.0, 83.0))),
    ('VGR', 'VGREncoderMotorVertical_b', 'VGREncoderMotorVertical', ((122.4, -158.9, 361.4), (122.4, -158.9, 367.4), (129.3, -105.5, 328.3), (124.4, -65.3, 285.9), (107.6, -38.3, 240.2), (79.0, -24.6, 191.1), (38.5, -24.1, 138.7), (-13.9, -36.8, 83.0))),
    ('VGR', 'VGRMiniSwitchVertical', 'VGRMiniSwitchVertical', ((30.2, -196.4, 325.2), (30.2, -203.4, 325.2), (-20.1, -186.9, 284.8), (-53.3, -165.8, 244.5), (-69.2, -140.1, 204.1), (-68.0, -110.0, 163.7), (-49.6, -75.3, 123.4), (-14.0, -36.0, 83.0))),
    ('VGR', 'VGRMiniSwitchVertical_b', 'VGRMiniSwitchVertical', ((29.1, -195.8, 325.2), (29.1, -202.8, 325.2), (-21.3, -186.3, 284.8), (-54.4, -165.2, 244.5), (-70.4, -139.5, 204.1), (-69.2, -109.4, 163.7), (-50.8, -74.6, 123.4), (-15.2, -35.4, 83.0))),
    ('VGR', 'VGREncoderMotorHorizontal', 'VGREncoderMotorHorizontal', ((84.9, -34.0, 251.8), (84.9, -27.0, 251.8), (81.0, -24.7, 251.8), (81.0, -24.7, 241.7), (81.0, -24.7, 231.7), (81.0, -24.7, 221.7), (81.0, -24.7, 211.7), (81.0, -24.7, 201.7), (81.0, -24.7, 191.7), (81.0, -24.7, 181.7), (81.0, -24.7, 171.7), (81.0, -24.7, 161.6), (81.0, -24.7, 151.6), (81.0, -24.7, 141.6), (81.0, -24.7, 131.6), (81.0, -24.7, 121.6), (81.0, -24.7, 111.6), (81.0, -24.7, 101.6), (81.0, -24.7, 91.6), (81.0, -24.7, 81.6), (81.0, -24.7, 71.5), (66.0, -13.0), (45.0, -10.0), (33.0, -10.0), (9.0, -25.0), (3.0, -25.0), (-14.0, -36.0, 80.0))),
    ('VGR', 'VGREncoderMotorHorizontal_b', 'VGREncoderMotorHorizontal', ((83.8, -34.2, 251.8), (83.8, -27.2, 251.8), (80.0, -25.0, 251.8), (80.0, -25.0, 241.7), (80.0, -25.0, 231.7), (80.0, -25.0, 221.7), (80.0, -25.0, 211.7), (80.0, -25.0, 201.7), (80.0, -25.0, 191.7), (80.0, -25.0, 181.7), (80.0, -25.0, 171.7), (80.0, -25.0, 161.6), (80.0, -25.0, 151.6), (80.0, -25.0, 141.6), (80.0, -25.0, 131.6), (80.0, -25.0, 121.6), (80.0, -25.0, 111.6), (80.0, -25.0, 101.6), (80.0, -25.0, 91.6), (80.0, -25.0, 81.6), (80.0, -25.0, 71.5), (65.0, -13.2), (44.0, -10.2), (32.0, -10.2), (8.0, -25.2), (2.0, -25.2), (-14.0, -36.0, 80.0))),
    ('VGR', 'VGRMiniSwitchHorizontal', 'VGRMiniSwitchHorizontal', ((32.9, -52.0, 289.1), (32.9, -52.0, 295.1), (20.6, -62.4, 259.7), (10.1, -67.7, 224.4), (1.4, -67.6, 189.0), (-5.5, -62.4, 153.7), (-10.7, -51.8, 118.3), (-14.0, -36.0, 83.0))),
    ('VGR', 'VGRMiniSwitchHorizontal_b', 'VGRMiniSwitchHorizontal', ((33.4, -52.2, 289.1), (33.4, -52.2, 295.1), (21.1, -62.7, 259.7), (10.6, -67.9, 224.4), (1.9, -67.9, 189.0), (-5.0, -62.6, 153.7), (-10.1, -52.0, 118.3), (-13.4, -36.2, 83.0))),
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
