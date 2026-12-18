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
        kit.tube(route.name, parent, line[::3], route.size, route.colours, sides=6, step=4.0)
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
    pitch = 10.0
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
        kit.tube(f"{route.name}_{colour}", parent, strand[::2], route.size, colour, sides=6, step=3.0)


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
    ('DPS', 'DPSBTSmartController', 'DPSBTSmartController', ((166.2, -313.4, 118.6), (166.2, -313.4, 124.6), (170.5, -303.0, 124.6), (174.9, -292.5, 124.6), (179.2, -282.0, 124.6), (179.2, -282.0, 113.4), (179.2, -282.0, 102.3), (179.2, -282.0, 91.1), (179.2, -282.0, 79.9), (179.2, -282.0, 68.7), (180.0, -280.0), (168.0, -277.0), (150.0, -259.0), (150.0, -230.0, 80.0))),
    ('DPS', 'DPSBTSmartController_b', 'DPSBTSmartController', ((164.9, -314.6, 118.6), (164.9, -314.6, 124.6), (169.2, -304.2, 124.6), (173.5, -293.7, 124.6), (177.9, -283.2, 124.6), (177.9, -283.2, 113.4), (177.9, -283.2, 102.3), (177.9, -283.2, 91.1), (177.9, -283.2, 79.9), (177.9, -283.2, 68.7), (178.6, -281.2), (166.6, -278.2), (148.6, -260.2), (150.0, -230.0, 80.0))),
    ('DPS', 'DPSLightBarriersLED', 'DPSLightBarriersLED', ((15.5, -327.9, 111.1), (8.5, -327.9, 111.1), (6.3, -331.7, 111.1), (6.3, -331.7, 97.9), (6.3, -331.7, 84.7), (6.3, -331.7, 71.5), (6.0, -343.0), (3.0, -346.0), (-36.0, -346.0), (-75.0, -346.0), (-90.0, -346.0), (-93.0, -343.0), (-93.0, -304.0), (-93.0, -265.0), (-93.0, -253.0), (-75.0, -241.0), (-40.0, -236.0, 80.0))),
    ('DPS', 'DPSLightBarriersLED_b', 'DPSLightBarriersLED', ((15.4, -328.5, 111.1), (8.4, -328.5, 111.1), (6.1, -332.3, 111.1), (6.1, -332.3, 97.9), (6.1, -332.3, 84.7), (6.1, -332.3, 71.5), (5.9, -343.6), (2.9, -346.6), (-36.1, -346.6), (-75.1, -346.6), (-90.1, -346.6), (-93.1, -343.6), (-93.1, -304.6), (-93.1, -265.6), (-93.1, -253.6), (-75.1, -241.6), (-40.0, -236.0, 80.0))),
    ('DPS', 'DPSLightBarriersLED', 'DPSLightBarriersLED.001', ((208.4, -314.4, 164.5), (208.4, -314.4, 170.5), (212.9, -303.4, 170.5), (217.5, -292.3, 170.5), (217.5, -292.3, 159.5), (217.5, -292.3, 148.5), (217.5, -292.3, 137.5), (217.5, -292.3, 126.5), (217.5, -292.3, 115.5), (217.5, -292.3, 104.5), (217.5, -292.3, 93.5), (217.5, -292.3, 82.5), (217.5, -292.3, 71.5), (219.0, -283.0), (213.0, -262.0), (198.0, -226.0), (198.0, -217.0), (195.0, -214.0), (156.0, -214.0), (153.0, -214.0), (150.0, -217.0), (150.0, -230.0, 80.0))),
    ('DPS', 'DPSLightBarriersLED_b', 'DPSLightBarriersLED.001', ((208.3, -313.1, 164.5), (208.3, -313.1, 170.5), (212.9, -302.0, 170.5), (217.5, -291.0, 170.5), (217.5, -291.0, 159.5), (217.5, -291.0, 148.5), (217.5, -291.0, 137.5), (217.5, -291.0, 126.5), (217.5, -291.0, 115.5), (217.5, -291.0, 104.5), (217.5, -291.0, 93.5), (217.5, -291.0, 82.5), (217.5, -291.0, 71.5), (218.9, -281.7), (212.9, -260.7), (197.9, -224.7), (197.9, -215.7), (194.9, -212.7), (155.9, -212.7), (152.9, -212.7), (149.9, -215.7), (150.0, -230.0, 80.0))),
    ('DPS', 'DPSOpticalColorSensor', 'DPSOpticalColorSensor', ((113.7, -313.4, 103.6), (113.7, -313.4, 109.6), (119.8, -299.5, 127.4), (125.8, -285.6, 136.3), (131.9, -271.7, 136.3), (137.9, -257.8, 127.4), (144.0, -243.9, 109.7), (150.0, -230.0, 83.0))),
    ('DPS', 'DPSOpticalColorSensor_b', 'DPSOpticalColorSensor', ((114.2, -314.8, 103.6), (114.2, -314.8, 109.6), (120.2, -300.9, 127.4), (126.2, -287.0, 136.3), (132.3, -273.1, 136.3), (138.3, -259.2, 127.4), (144.4, -245.3, 109.7), (150.4, -231.4, 83.0))),
    ('DPS', 'DPSPhotoTransistor', 'DPSPhotoTransistor', ((79.1, -340.1, 111.1), (79.1, -347.1, 111.1), (88.3, -343.9, 111.1), (88.3, -343.9, 97.9), (88.3, -343.9, 84.7), (88.3, -343.9, 71.5), (90.0, -340.0), (90.0, -337.0), (90.0, -334.0), (90.0, -331.0), (90.0, -328.0), (90.0, -325.0), (90.0, -322.0), (90.0, -319.0), (90.0, -316.0), (90.0, -313.0), (90.0, -310.0), (90.0, -307.0), (90.0, -304.0), (87.0, -301.0), (84.0, -298.0), (81.0, -292.0, 83.6), (78.0, -292.0), (75.0, -286.0), (102.0, -259.0), (105.0, -250.0), (117.0, -238.0), (150.0, -230.0, 80.0))),
    ('DPS', 'DPSPhotoTransistor_b', 'DPSPhotoTransistor', ((78.4, -340.7, 111.1), (78.4, -347.7, 111.1), (87.7, -344.5, 111.1), (87.7, -344.5, 97.9), (87.7, -344.5, 84.7), (87.7, -344.5, 71.5), (89.4, -340.6), (89.4, -337.6), (89.4, -334.6), (89.4, -331.6), (89.4, -328.6), (89.4, -325.6), (89.4, -322.6), (89.4, -319.6), (89.4, -316.6), (89.4, -313.6), (89.4, -310.6), (89.4, -307.6), (89.4, -304.6), (86.4, -301.6), (83.4, -298.6), (80.4, -292.6, 83.6), (77.4, -292.6), (74.4, -286.6), (101.4, -259.6), (104.4, -250.6), (116.4, -238.6), (150.0, -230.0, 80.0))),
    ('DPS', 'DPSPhotoTransistor', 'DPSPhotoTransistor.001', ((259.1, -314.4, 164.5), (259.1, -314.4, 170.5), (248.6, -310.1, 170.5), (238.1, -305.8, 170.5), (227.6, -301.4, 170.5), (227.6, -301.4, 159.5), (227.6, -301.4, 148.5), (227.6, -301.4, 137.5), (227.6, -301.4, 126.5), (227.6, -301.4, 115.5), (227.6, -301.4, 104.5), (227.6, -301.4, 93.5), (227.6, -301.4, 82.5), (227.6, -301.4, 71.5), (228.0, -298.0), (216.0, -280.0), (213.0, -262.0), (198.0, -226.0), (198.0, -217.0), (195.0, -214.0), (156.0, -214.0), (153.0, -214.0), (150.0, -217.0), (150.0, -230.0, 80.0))),
    ('DPS', 'DPSPhotoTransistor_b', 'DPSPhotoTransistor.001', ((259.9, -315.4, 164.5), (259.9, -315.4, 170.5), (249.4, -311.0, 170.5), (238.9, -306.7, 170.5), (228.4, -302.3, 170.5), (228.4, -302.3, 159.5), (228.4, -302.3, 148.5), (228.4, -302.3, 137.5), (228.4, -302.3, 126.5), (228.4, -302.3, 115.5), (228.4, -302.3, 104.5), (228.4, -302.3, 93.5), (228.4, -302.3, 82.5), (228.4, -302.3, 71.5), (228.8, -298.9), (216.8, -280.9), (213.8, -262.9), (198.8, -226.9), (198.8, -217.9), (195.8, -214.9), (156.8, -214.9), (153.8, -214.9), (150.8, -217.9), (150.0, -230.0, 80.0))),
    ('HBW', 'HBWEnvironmentalSensor', 'HBWEnvironmentalSensor', ((-175.8, -256.0, 150.8), (-168.8, -256.0, 150.8), (-165.8, -256.0, 150.8), (-165.8, -256.0, 139.5), (-165.8, -256.0, 128.2), (-165.8, -256.0, 116.8), (-165.8, -256.0, 105.5), (-165.8, -256.0, 94.2), (-165.8, -256.0, 82.9), (-165.8, -256.0, 71.5), (-141.0, -244.0), (-114.0, -217.0), (-102.0, -202.0), (-102.0, -163.0), (-102.0, -124.0), (-132.0, -100.0), (-142.0, -100.0, 80.0))),
    ('HBW', 'HBWPhotoResistor', 'HBWPhotoResistor', ((-201.3, -246.2, 165.7), (-201.3, -239.2, 165.7), (-208.4, -239.1, 165.7), (-208.4, -239.1, 155.3), (-208.4, -239.1, 144.8), (-208.4, -239.1, 134.3), (-208.4, -239.1, 123.9), (-208.4, -239.1, 113.4), (-208.4, -239.1, 102.9), (-208.4, -239.1, 92.5), (-208.4, -239.1, 82.0), (-208.4, -239.1, 71.5), (-225.0, -235.0), (-249.0, -226.0), (-264.0, -202.0), (-264.0, -163.0), (-264.0, -151.0), (-261.0, -124.0), (-258.0, -115.0), (-252.0, -103.0), (-249.0, -100.0), (-210.0, -100.0), (-196.0, -100.0, 80.0))),
    ('HBW', 'HBWConveyorLightBarriersLEDEnd', 'HBWConveyorLightBarriersLEDEnd', ((-141.3, -127.9, 196.2), (-141.3, -127.9, 202.2), (-132.1, -124.1, 202.2), (-132.1, -124.1, 192.1), (-132.1, -124.1, 182.1), (-132.1, -124.1, 172.0), (-132.1, -124.1, 162.0), (-132.1, -124.1, 151.9), (-132.1, -124.1, 141.9), (-132.1, -124.1, 131.8), (-132.1, -124.1, 121.8), (-132.1, -124.1, 111.7), (-132.1, -124.1, 101.7), (-132.1, -124.1, 91.6), (-132.1, -124.1, 81.6), (-132.1, -124.1, 71.5), (-129.0, -121.0), (-129.0, -115.0), (-142.0, -100.0, 80.0))),
    ('HBW', 'HBWConveyorLightBarriersLEDStart', 'HBWConveyorLightBarriersLEDStart', ((-246.3, -127.9, 196.2), (-246.3, -127.9, 202.2), (-255.5, -124.1, 202.2), (-255.5, -124.1, 192.1), (-255.5, -124.1, 182.1), (-255.5, -124.1, 172.0), (-255.5, -124.1, 162.0), (-255.5, -124.1, 151.9), (-255.5, -124.1, 141.9), (-255.5, -124.1, 131.8), (-255.5, -124.1, 121.8), (-255.5, -124.1, 111.7), (-255.5, -124.1, 101.7), (-255.5, -124.1, 91.6), (-255.5, -124.1, 81.6), (-255.5, -124.1, 71.5), (-258.0, -121.0), (-258.0, -115.0), (-252.0, -103.0), (-249.0, -100.0), (-210.0, -100.0), (-196.0, -100.0, 80.0))),
    ('HBW', 'HBWConveyorMiniMotor', 'HBWConveyorMiniMotor', ((-165.2, -223.2, 116.0), (-165.2, -223.2, 122.0), (-156.8, -231.7, 122.0), (-148.3, -240.2, 122.0), (-148.3, -240.2, 111.9), (-148.3, -240.2, 101.8), (-148.3, -240.2, 91.7), (-148.3, -240.2, 81.6), (-148.3, -240.2, 71.5), (-147.0, -244.0), (-141.0, -244.0), (-114.0, -217.0), (-102.0, -202.0), (-102.0, -163.0), (-102.0, -124.0), (-132.0, -100.0), (-142.0, -100.0, 80.0))),
    ('HBW', 'HBWConveyorMiniMotor_b', 'HBWConveyorMiniMotor', ((-165.9, -224.1, 116.0), (-165.9, -224.1, 122.0), (-157.4, -232.6, 122.0), (-149.0, -241.1, 122.0), (-149.0, -241.1, 111.9), (-149.0, -241.1, 101.8), (-149.0, -241.1, 91.7), (-149.0, -241.1, 81.6), (-149.0, -241.1, 71.5), (-147.7, -244.9), (-141.7, -244.9), (-114.7, -217.9), (-102.7, -202.9), (-102.7, -163.9), (-102.7, -124.9), (-132.7, -100.9), (-142.0, -100.0, 80.0))),
    ('HBW', 'HBWConveyorOpticalColorSensor', 'HBWConveyorOpticalColorSensor', ((-186.3, -119.9, 195.1), (-186.3, -112.9, 195.1), (-186.3, -109.9, 195.1), (-186.3, -109.9, 184.8), (-186.3, -109.9, 174.5), (-186.3, -109.9, 164.2), (-186.3, -109.9, 153.9), (-186.3, -109.9, 143.6), (-186.3, -109.9, 133.3), (-186.3, -109.9, 123.0), (-186.3, -109.9, 112.7), (-186.3, -109.9, 102.4), (-186.3, -109.9, 92.1), (-186.3, -109.9, 81.8), (-186.3, -109.9, 71.5), (-196.0, -100.0, 80.0))),
    ('HBW', 'HBWConveyorPhotoTransistorEnd', 'HBWConveyorPhotoTransistorEnd', ((-130.8, -198.6, 186.1), (-123.8, -198.6, 186.1), (-123.7, -205.7, 186.1), (-123.7, -205.7, 175.9), (-123.7, -205.7, 165.7), (-123.7, -205.7, 155.6), (-123.7, -205.7, 145.4), (-123.7, -205.7, 135.2), (-123.7, -205.7, 125.0), (-123.7, -205.7, 114.8), (-123.7, -205.7, 104.7), (-123.7, -205.7, 94.5), (-123.7, -205.7, 84.3), (-123.7, -205.7, 74.1), (-123.7, -205.7, 63.9), (-105.0, -205.0), (-102.0, -202.0), (-102.0, -163.0), (-102.0, -124.0), (-132.0, -100.0), (-142.0, -100.0, 80.0))),
    ('HBW', 'HBWConveyorPhotoTransistorStart', 'HBWConveyorPhotoTransistorStart', ((-256.8, -199.1, 186.1), (-263.8, -199.1, 186.1), (-263.9, -192.0, 186.1), (-263.9, -192.0, 175.7), (-263.9, -192.0, 165.3), (-263.9, -192.0, 154.9), (-263.9, -192.0, 144.4), (-263.9, -192.0, 134.0), (-263.9, -192.0, 123.6), (-263.9, -192.0, 113.2), (-263.9, -192.0, 102.8), (-263.9, -192.0, 92.4), (-263.9, -192.0, 82.0), (-263.9, -192.0, 71.5), (-264.0, -154.0), (-264.0, -151.0), (-261.0, -124.0), (-258.0, -115.0), (-252.0, -103.0), (-249.0, -100.0), (-210.0, -100.0), (-196.0, -100.0, 80.0))),
    ('HBW', 'HBWCraneEncoderMotor', 'HBWCraneEncoderMotor', ((-343.8, 206.2, 123.6), (-343.8, 206.2, 129.6), (-354.3, 201.8, 129.6), (-364.7, 197.5, 129.6), (-375.2, 193.2, 129.6), (-375.2, 193.2, 118.0), (-375.2, 193.2, 106.4), (-375.2, 193.2, 94.8), (-375.2, 193.2, 83.2), (-375.2, 193.2, 71.5), (-378.0, 194.0), (-381.0, 185.0, 86.8), (-382.0, 186.0, 80.0))),
    ('HBW', 'HBWCraneEncoderMotor_b', 'HBWCraneEncoderMotor', ((-343.8, 204.9, 123.6), (-343.8, 204.9, 129.6), (-354.3, 200.5, 129.6), (-364.8, 196.2, 129.6), (-375.3, 191.8, 129.6), (-375.3, 191.8, 118.0), (-375.3, 191.8, 106.4), (-375.3, 191.8, 94.8), (-375.3, 191.8, 83.2), (-375.3, 191.8, 71.5), (-378.0, 192.7), (-381.0, 183.7, 86.8), (-382.0, 186.0, 80.0))),
    ('HBW', 'HBWCranArmMiniSwitchDeplyed', 'HBWCranArmMiniSwitchDeplyed', ((-356.6, 142.4, 289.5), (-356.6, 142.4, 295.5), (-348.8, 156.6, 268.5), (-345.9, 168.1, 238.0), (-347.7, 176.8, 204.3), (-354.3, 182.6, 167.2), (-365.8, 185.7, 126.8), (-382.0, 186.0, 83.0))),
    ('HBW', 'HBWCraneArmMiniSwitchRetracted', 'HBWCraneArmMiniSwitchRetracted', ((-432.6, 129.3, 289.5), (-432.6, 129.3, 295.5), (-457.3, 168.4, 260.1), (-468.8, 195.6, 224.7), (-467.0, 210.9, 189.3), (-451.9, 214.5, 153.8), (-423.6, 206.2, 118.4), (-382.0, 186.0, 83.0))),
    ('HBW', 'HBWCraneVerticalEncoderMotor', 'HBWCraneVerticalEncoderMotor', ((-333.3, 39.5, 294.5), (-326.3, 39.5, 294.5), (-322.4, -19.1, 281.4), (-307.8, -63.7, 259.5), (-282.4, -94.0, 228.7), (-246.4, -110.2, 189.0), (-199.5, -112.2, 140.5), (-142.0, -100.0, 83.0))),
    ('HBW', 'HBWCraneVerticalEncoderMotor_b', 'HBWCraneVerticalEncoderMotor', ((-333.4, 38.2, 294.5), (-326.4, 38.2, 294.5), (-322.5, -20.5, 281.4), (-307.9, -65.0, 259.5), (-282.5, -95.3, 228.7), (-246.5, -111.5, 189.0), (-199.7, -113.5, 140.5), (-142.1, -101.3, 83.0))),
    ('HBW', 'HBWMiniSwitch', 'HBWMiniSwitch', ((-342.6, -239.7, 117.7), (-342.6, -232.7, 117.7), (-335.5, -232.7, 117.7), (-335.5, -232.7, 106.2), (-335.5, -232.7, 94.6), (-335.5, -232.7, 83.1), (-335.5, -232.7, 71.5), (-306.0, -202.0, 86.8), (-303.0, -202.0), (-276.0, -175.0), (-264.0, -151.0), (-261.0, -124.0), (-258.0, -115.0), (-252.0, -103.0), (-249.0, -100.0), (-210.0, -100.0), (-196.0, -100.0, 80.0))),
    ('MPO', 'MPOConveyorLightBarriersLED', 'MPOConveyorLightBarriersLED', ((396.9, 121.6, 126.1), (403.9, 121.6, 126.1), (400.7, 130.8, 126.1), (400.7, 130.8, 115.7), (400.7, 130.8, 105.4), (400.7, 130.8, 95.0), (400.7, 130.8, 84.7), (400.7, 130.8, 74.3), (400.7, 130.8, 64.0), (402.0, 170.0), (402.0, 209.0), (402.0, 215.0), (396.0, 239.0), (387.0, 275.0), (387.0, 296.0), (354.0, 317.0), (350.0, 318.0, 80.0))),
    ('MPO', 'MPOConveyorMiniMotor', 'MPOConveyorMiniMotor', ((368.7, 270.2, 111.1), (368.7, 270.2, 117.1), (360.2, 278.7, 117.1), (351.7, 287.2, 117.1), (351.7, 287.2, 105.7), (351.7, 287.2, 94.3), (351.7, 287.2, 82.9), (351.7, 287.2, 71.5), (348.0, 287.0), (348.0, 296.0), (350.0, 318.0, 80.0))),
    ('MPO', 'MPOConveyorMiniMotor_b', 'MPOConveyorMiniMotor', ((369.6, 270.5, 111.1), (369.6, 270.5, 117.1), (361.1, 278.9, 117.1), (352.6, 287.4, 117.1), (352.6, 287.4, 105.7), (352.6, 287.4, 94.3), (352.6, 287.4, 82.9), (352.6, 287.4, 71.5), (348.9, 287.2), (348.9, 296.2), (350.0, 318.0, 80.0))),
    ('MPO', 'MPOConveyorPhotoTransistor', 'MPOConveyorPhotoTransistor', ((308.4, 121.6, 133.6), (308.4, 121.6, 139.6), (300.2, 129.7, 139.6), (292.1, 137.8, 139.6), (284.0, 146.0, 139.6), (275.8, 154.1, 139.6), (275.8, 154.1, 128.3), (275.8, 154.1, 116.9), (275.8, 154.1, 105.6), (275.8, 154.1, 94.2), (275.8, 154.1, 82.9), (275.8, 154.1, 71.5), (279.0, 158.0), (279.0, 161.0), (279.0, 164.0), (282.0, 167.0), (285.0, 170.0), (306.0, 194.0), (306.0, 206.0), (306.0, 209.0), (306.0, 212.0), (309.0, 215.0), (312.0, 218.0), (312.0, 221.0), (318.0, 227.0), (327.0, 227.0), (330.0, 230.0), (333.0, 230.0), (336.0, 230.0), (339.0, 230.0), (342.0, 230.0), (345.0, 230.0), (348.0, 230.0), (351.0, 230.0), (354.0, 233.0), (354.0, 236.0), (354.0, 239.0), (354.0, 242.0), (354.0, 245.0), (354.0, 248.0), (354.0, 251.0), (354.0, 254.0), (351.0, 257.0), (348.0, 260.0), (348.0, 296.0), (350.0, 318.0, 80.0))),
    ('MPO', 'MPOFeederMiniMotor', 'MPOFeederMiniMotor', ((327.3, 242.8, 115.9), (327.3, 242.8, 121.9), (333.4, 257.6, 121.9), (333.4, 257.6, 111.8), (333.4, 257.6, 101.8), (333.4, 257.6, 91.7), (333.4, 257.6, 81.6), (333.4, 257.6, 71.5), (333.0, 260.0), (348.0, 296.0), (350.0, 318.0, 80.0))),
    ('MPO', 'MPOFeederMiniMotor_b', 'MPOFeederMiniMotor', ((327.0, 243.7, 115.9), (327.0, 243.7, 121.9), (333.2, 258.5, 121.9), (333.2, 258.5, 111.8), (333.2, 258.5, 101.8), (333.2, 258.5, 91.7), (333.2, 258.5, 81.6), (333.2, 258.5, 71.5), (332.8, 260.9), (347.8, 296.9), (350.0, 318.0, 80.0))),
    ('MPO', 'MPOFeederMiniSwitchEnd', 'MPOFeederMiniSwitchEnd', ((289.0, 157.6, 127.7), (289.0, 164.6, 127.7), (289.0, 167.6, 127.7), (289.0, 167.6, 116.5), (289.0, 167.6, 105.2), (289.0, 167.6, 94.0), (289.0, 167.6, 82.8), (289.0, 167.6, 71.5), (288.0, 170.0), (306.0, 203.0), (306.0, 206.0), (306.0, 209.0), (306.0, 212.0), (309.0, 215.0), (312.0, 218.0), (312.0, 221.0), (318.0, 227.0), (327.0, 227.0), (330.0, 230.0), (333.0, 230.0), (336.0, 230.0), (339.0, 230.0), (342.0, 230.0), (345.0, 230.0), (348.0, 230.0), (351.0, 230.0), (354.0, 233.0), (354.0, 236.0), (354.0, 239.0), (354.0, 242.0), (354.0, 245.0), (354.0, 248.0), (354.0, 251.0), (354.0, 254.0), (351.0, 257.0), (348.0, 260.0), (348.0, 296.0), (350.0, 318.0, 80.0))),
    ('MPO', 'MPOFeederMiniSwitchSaw', 'MPOFeederMiniSwitchSaw', ((231.2, 242.8, 111.6), (231.2, 242.8, 117.6), (242.5, 254.1, 117.6), (242.5, 254.1, 106.1), (242.5, 254.1, 94.6), (242.5, 254.1, 83.1), (242.5, 254.1, 71.5), (243.0, 257.0), (243.0, 260.0), (261.0, 278.0), (273.0, 311.0), (276.0, 314.0), (279.0, 317.0), (282.0, 320.0), (321.0, 317.0), (350.0, 318.0, 80.0))),
    ('MPO', 'MPOFeederMiniSwitchStart', 'MPOFeederMiniSwitchStart', ((277.2, 143.3, 127.7), (277.2, 150.3, 127.7), (277.2, 159.3, 127.7), (277.2, 159.3, 116.5), (277.2, 159.3, 105.2), (277.2, 159.3, 94.0), (277.2, 159.3, 82.8), (277.2, 159.3, 71.5), (279.0, 161.0), (279.0, 164.0), (282.0, 167.0), (285.0, 170.0), (306.0, 194.0), (306.0, 206.0), (306.0, 209.0), (306.0, 212.0), (309.0, 215.0), (312.0, 218.0), (312.0, 221.0), (318.0, 227.0), (327.0, 227.0), (330.0, 230.0), (333.0, 230.0), (336.0, 230.0), (339.0, 230.0), (342.0, 230.0), (345.0, 230.0), (348.0, 230.0), (351.0, 230.0), (354.0, 233.0), (354.0, 236.0), (354.0, 239.0), (354.0, 242.0), (354.0, 245.0), (354.0, 248.0), (354.0, 251.0), (354.0, 254.0), (351.0, 257.0), (348.0, 260.0), (348.0, 296.0), (350.0, 318.0, 80.0))),
    ('MPO', 'MPOCraneMiniSwitchFeeder', 'MPOCraneMiniSwitchFeeder', ((276.5, 107.3, 112.7), (269.5, 107.3, 112.7), (270.3, 122.1, 112.7), (270.3, 122.1, 102.4), (270.3, 122.1, 92.1), (270.3, 122.1, 81.8), (270.3, 122.1, 71.5), (267.0, 128.0), (267.0, 131.0), (267.0, 134.0), (267.0, 137.0), (270.0, 140.0), (270.0, 143.0), (273.0, 146.0), (273.0, 149.0), (276.0, 152.0), (279.0, 155.0), (279.0, 158.0), (279.0, 161.0), (279.0, 164.0), (282.0, 167.0), (285.0, 170.0), (306.0, 194.0), (306.0, 206.0), (306.0, 209.0), (306.0, 212.0), (309.0, 215.0), (312.0, 218.0), (312.0, 221.0), (318.0, 227.0), (327.0, 227.0), (330.0, 230.0), (333.0, 230.0), (336.0, 230.0), (339.0, 230.0), (342.0, 230.0), (345.0, 230.0), (348.0, 230.0), (351.0, 230.0), (354.0, 233.0), (354.0, 236.0), (354.0, 239.0), (354.0, 242.0), (354.0, 245.0), (354.0, 248.0), (354.0, 251.0), (354.0, 254.0), (351.0, 257.0), (348.0, 260.0), (348.0, 296.0), (350.0, 318.0, 80.0))),
    ('MPO', 'MPOCraneMiniSwitchOven', 'MPOCraneMiniSwitchOven', ((-7.8, 137.5, 107.7), (-0.8, 137.5, 107.7), (11.0, 131.7, 107.7), (22.9, 125.8, 107.7), (34.7, 119.9, 107.7), (34.7, 119.9, 96.7), (34.7, 119.9, 85.6), (34.7, 119.9, 74.5), (75.0, 125.0), (93.0, 125.0), (96.0, 128.0), (99.0, 128.0), (102.0, 125.0), (105.0, 128.0), (108.0, 125.0), (111.0, 125.0), (123.0, 125.0), (150.0, 152.0), (177.0, 155.0), (186.0, 167.0), (186.0, 206.0), (186.0, 245.0), (186.0, 284.0), (186.0, 293.0), (189.0, 296.0), (195.0, 302.0, 77.8), (201.0, 302.0), (219.0, 317.0), (234.0, 317.0), (243.0, 314.0), (273.0, 311.0), (276.0, 314.0), (279.0, 317.0), (282.0, 320.0), (321.0, 317.0), (350.0, 318.0, 80.0))),
    ('MPO', 'MPOOvenLightBarriersLED', 'MPOOvenLightBarriersLED', ((16.2, 136.6, 148.6), (23.2, 136.6, 148.6), (35.0, 130.7, 148.6), (46.9, 124.8, 148.6), (58.7, 119.0, 148.6), (58.7, 119.0, 138.0), (58.7, 119.0, 127.4), (58.7, 119.0, 116.9), (58.7, 119.0, 106.3), (58.7, 119.0, 95.7), (58.7, 119.0, 85.1), (58.7, 119.0, 74.5), (66.0, 125.0), (93.0, 125.0), (96.0, 128.0), (99.0, 128.0), (102.0, 125.0), (105.0, 128.0), (108.0, 125.0), (111.0, 125.0), (123.0, 125.0), (150.0, 152.0), (177.0, 155.0), (186.0, 167.0), (186.0, 206.0), (186.0, 245.0), (186.0, 284.0), (186.0, 293.0), (189.0, 296.0), (195.0, 302.0, 77.8), (201.0, 302.0), (219.0, 317.0), (234.0, 317.0), (243.0, 314.0), (273.0, 311.0), (276.0, 314.0), (279.0, 317.0), (282.0, 320.0), (321.0, 317.0), (350.0, 318.0, 80.0))),
    ('MPO', 'MPOOvenPhotoTransistor', 'MPOOvenPhotoTransistor', ((89.1, 126.1, 148.6), (89.1, 119.1, 148.6), (101.1, 122.6, 148.6), (113.1, 126.1, 148.6), (113.1, 126.1, 137.6), (113.1, 126.1, 126.6), (113.1, 126.1, 115.6), (113.1, 126.1, 104.6), (113.1, 126.1, 93.6), (113.1, 126.1, 82.6), (113.1, 126.1, 71.5), (123.0, 125.0), (150.0, 152.0), (177.0, 155.0), (186.0, 167.0), (186.0, 206.0), (186.0, 245.0), (186.0, 284.0), (186.0, 293.0), (189.0, 296.0), (195.0, 302.0, 77.8), (201.0, 302.0), (219.0, 317.0), (234.0, 317.0), (243.0, 314.0), (273.0, 311.0), (276.0, 314.0), (279.0, 317.0), (282.0, 320.0), (321.0, 317.0), (350.0, 318.0, 80.0))),
    ('MPO', 'MPOOvenTrayMiniMotor', 'MPOOvenTrayMiniMotor', ((64.2, 265.2, 92.6), (71.2, 265.2, 92.6), (115.1, 287.7, 91.0), (160.0, 304.6, 89.4), (206.0, 316.2, 87.8), (252.9, 322.2, 86.2), (301.0, 322.8, 84.6), (350.0, 318.0, 83.0))),
    ('MPO', 'MPOOvenTrayMiniMotor_b', 'MPOOvenTrayMiniMotor', ((63.0, 265.7, 92.6), (70.0, 265.7, 92.6), (113.9, 288.1, 91.0), (158.8, 305.1, 89.4), (204.7, 316.7, 87.8), (251.7, 322.7, 86.2), (299.7, 323.3, 84.6), (348.8, 318.5, 83.0))),
    ('MPO', 'MPOOvenTrayMiniSwitch', 'MPOOvenTrayMiniSwitch', ((86.7, 153.1, 107.7), (93.7, 153.1, 107.7), (105.5, 147.2, 107.7), (117.4, 141.3, 107.7), (129.2, 135.5, 107.7), (129.2, 135.5, 95.7), (129.2, 135.5, 83.6), (129.2, 135.5, 71.5), (162.0, 155.0), (177.0, 155.0), (186.0, 167.0), (186.0, 206.0), (186.0, 245.0), (186.0, 284.0), (186.0, 293.0), (189.0, 296.0), (195.0, 302.0, 77.8), (198.0, 302.0, 77.8), (201.0, 302.0), (219.0, 317.0), (234.0, 317.0), (243.0, 314.0), (273.0, 311.0), (276.0, 314.0), (279.0, 317.0), (282.0, 320.0), (321.0, 317.0), (350.0, 318.0, 80.0))),
    ('MPO', 'MPOSawMotor', 'MPOSawMotor', ((244.2, 285.2, 196.6), (251.2, 285.2, 196.6), (253.4, 289.0, 196.6), (253.4, 289.0, 186.2), (253.4, 289.0, 175.8), (253.4, 289.0, 165.3), (253.4, 289.0, 154.9), (253.4, 289.0, 144.5), (253.4, 289.0, 134.1), (253.4, 289.0, 123.6), (253.4, 289.0, 113.2), (253.4, 289.0, 102.8), (253.4, 289.0, 92.4), (253.4, 289.0, 82.0), (253.4, 289.0, 71.5), (273.0, 311.0), (276.0, 314.0), (279.0, 317.0), (282.0, 320.0), (321.0, 317.0), (350.0, 318.0, 80.0))),
    ('SLD', 'SLDLightBarriersLEDBlue', 'SLDLightBarriersLEDBlue', ((256.2, -302.5, 103.6), (256.2, -302.5, 109.6), (245.1, -297.9, 109.6), (234.0, -293.3, 109.6), (234.0, -293.3, 96.9), (234.0, -293.3, 84.2), (234.0, -293.3, 71.5), (222.0, -292.0, 80.0))),
    ('SLD', 'SLDPhotoTransistorBlue', 'SLDPhotoTransistorBlue', ((256.2, -249.3, 103.7), (256.2, -249.3, 109.7), (245.1, -253.9, 109.7), (234.0, -258.5, 109.7), (234.0, -258.5, 98.3), (234.0, -258.5, 86.8), (234.0, -258.5, 75.4), (234.0, -258.5, 64.0), (222.0, -292.0, 80.0))),
    ('SLD', 'SLDLightBarriersLEDEntry', 'SLDLightBarriersLEDEntry', ((323.4, 91.6, 133.6), (323.4, 91.6, 139.6), (308.6, 97.7, 139.6), (308.6, 97.7, 128.3), (308.6, 97.7, 116.9), (308.6, 97.7, 105.6), (308.6, 97.7, 94.2), (308.6, 97.7, 82.9), (308.6, 97.7, 71.5), (291.0, 77.0), (290.0, 58.0, 80.0))),
    ('SLD', 'SLDPhotoTransistorEntry', 'SLDPhotoTransistorEntry', ((369.1, 91.6, 133.6), (369.1, 91.6, 139.6), (359.1, 91.6, 139.6), (349.1, 91.6, 139.6), (339.1, 91.6, 139.6), (329.1, 91.6, 139.6), (319.1, 91.6, 139.6), (309.1, 91.6, 139.6), (309.1, 91.6, 128.8), (309.1, 91.6, 118.0), (309.1, 91.6, 107.2), (309.1, 91.6, 96.4), (309.1, 91.6, 85.6), (309.1, 91.6, 74.8), (309.1, 91.6, 64.0), (297.0, 83.0), (290.0, 58.0, 80.0))),
    ('SLD', 'SLDLightBarriersLEDRed', 'SLDLightBarriersLEDRed', ((271.2, -242.5, 103.7), (271.2, -242.5, 109.7), (259.9, -242.5, 109.7), (248.5, -242.5, 109.7), (237.2, -242.5, 109.7), (237.2, -242.5, 97.0), (237.2, -242.5, 84.3), (237.2, -242.5, 71.5), (234.0, -244.0), (222.0, -280.0), (222.0, -292.0, 80.0))),
    ('SLD', 'SLDPhotoTransistorRed', 'SLDPhotoTransistorRed', ((271.2, -189.3, 103.7), (271.2, -189.3, 109.7), (259.9, -189.3, 109.7), (248.5, -189.3, 109.7), (237.2, -189.3, 109.7), (237.2, -189.3, 97.0), (237.2, -189.3, 84.3), (237.2, -189.3, 71.5), (234.0, -190.0), (225.0, -226.0), (225.0, -241.0), (222.0, -280.0), (222.0, -292.0, 80.0))),
    ('SLD', 'SLDLightBarriersLEDSecond', 'SLDLightBarriersLEDSecond', ((319.6, -133.4, 133.6), (319.6, -133.4, 139.6), (313.5, -118.7, 139.6), (313.5, -118.7, 128.8), (313.5, -118.7, 118.0), (313.5, -118.7, 107.2), (313.5, -118.7, 96.4), (313.5, -118.7, 85.6), (313.5, -118.7, 74.8), (313.5, -118.7, 64.0), (300.0, -82.0), (300.0, -55.0), (303.0, -46.0), (303.0, -7.0), (303.0, 23.0), (300.0, 32.0), (290.0, 58.0, 80.0))),
    ('SLD', 'SLDPhotoTransistorSecond', 'SLDPhotoTransistorSecond', ((371.1, -133.4, 133.6), (371.1, -133.4, 139.6), (361.8, -129.6, 139.6), (352.6, -125.8, 139.6), (343.3, -122.0, 139.6), (334.1, -118.1, 139.6), (324.9, -114.3, 139.6), (315.6, -110.5, 139.6), (306.4, -106.6, 139.6), (297.1, -102.8, 139.6), (297.1, -102.8, 128.3), (297.1, -102.8, 116.9), (297.1, -102.8, 105.6), (297.1, -102.8, 94.2), (297.1, -102.8, 82.9), (297.1, -102.8, 71.5), (285.0, -76.0), (285.0, -37.0), (285.0, 2.0), (285.0, 41.0), (285.0, 44.0), (290.0, 58.0, 80.0))),
    ('SLD', 'SLDLightBarriersLEDWhite', 'SLDLightBarriersLEDWhite', ((256.2, -182.5, 103.7), (256.2, -182.5, 109.7), (245.1, -187.1, 109.7), (234.0, -191.7, 109.7), (234.0, -191.7, 98.3), (234.0, -191.7, 86.8), (234.0, -191.7, 75.4), (234.0, -191.7, 64.0), (225.0, -229.0), (225.0, -241.0), (222.0, -280.0), (222.0, -292.0, 80.0))),
    ('SLD', 'SLDPhotoTransistorWhite', 'SLDPhotoTransistorWhite', ((256.2, -129.3, 103.7), (256.2, -129.3, 109.7), (271.0, -123.2, 109.7), (271.0, -123.2, 97.0), (271.0, -123.2, 84.3), (271.0, -123.2, 71.5), (285.0, -88.0), (285.0, -49.0), (285.0, -10.0), (285.0, 29.0), (285.0, 44.0), (290.0, 58.0, 80.0))),
    ('SLD', 'SLDMiniSwitch', 'SLDMiniSwitch', ((311.5, 63.1, 113.9), (311.5, 63.1, 119.9), (296.7, 56.9, 119.9), (296.7, 56.9, 107.8), (296.7, 56.9, 95.7), (296.7, 56.9, 83.6), (296.7, 56.9, 71.5), (290.0, 58.0, 80.0))),
    ('SLD', 'SLDOpticalColorSensor', 'SLDOpticalColorSensor', ((346.2, -28.4, 166.4), (346.2, -28.4, 172.4), (334.9, -28.4, 172.4), (323.5, -28.4, 172.4), (312.2, -28.4, 172.4), (312.2, -28.4, 162.3), (312.2, -28.4, 152.2), (312.2, -28.4, 142.1), (312.2, -28.4, 132.1), (312.2, -28.4, 122.0), (312.2, -28.4, 111.9), (312.2, -28.4, 101.8), (312.2, -28.4, 91.7), (312.2, -28.4, 81.6), (312.2, -28.4, 71.5), (309.0, -28.0), (303.0, -22.0), (303.0, 17.0), (303.0, 23.0), (300.0, 32.0), (290.0, 58.0, 80.0))),
    ('SSC', 'MPOEncoderMotor', 'MPOEncoderMotor', ((-21.3, 259.6, 248.3), (-21.3, 266.6, 248.3), (-36.1, 265.7, 248.3), (-36.1, 265.7, 238.1), (-36.1, 265.7, 227.8), (-36.1, 265.7, 217.6), (-36.1, 265.7, 207.3), (-36.1, 265.7, 197.1), (-36.1, 265.7, 186.9), (-36.1, 265.7, 176.6), (-36.1, 265.7, 166.4), (-36.1, 265.7, 156.1), (-36.1, 265.7, 145.9), (-36.1, 265.7, 135.6), (-36.1, 265.7, 125.4), (-36.1, 265.7, 115.2), (-36.1, 265.7, 104.9), (-36.1, 265.7, 94.7), (-36.1, 265.7, 84.4), (-36.1, 265.7, 74.2), (-36.1, 265.7, 64.0), (-39.0, 266.0), (-39.0, 269.0), (-36.0, 287.0), (-33.0, 326.0), (-33.0, 332.0), (-9.0, 359.0), (15.0, 359.0), (54.0, 356.0), (93.0, 350.0), (102.0, 350.0), (104.0, 346.0, 80.0))),
    ('SSC', 'MPOEncoderMotor_b', 'MPOEncoderMotor', ((-22.3, 260.0, 248.3), (-22.3, 267.0, 248.3), (-37.1, 266.1, 248.3), (-37.1, 266.1, 238.1), (-37.1, 266.1, 227.8), (-37.1, 266.1, 217.6), (-37.1, 266.1, 207.3), (-37.1, 266.1, 197.1), (-37.1, 266.1, 186.9), (-37.1, 266.1, 176.6), (-37.1, 266.1, 166.4), (-37.1, 266.1, 156.1), (-37.1, 266.1, 145.9), (-37.1, 266.1, 135.6), (-37.1, 266.1, 125.4), (-37.1, 266.1, 115.2), (-37.1, 266.1, 104.9), (-37.1, 266.1, 94.7), (-37.1, 266.1, 84.4), (-37.1, 266.1, 74.2), (-37.1, 266.1, 64.0), (-40.0, 266.4), (-40.0, 269.4), (-37.0, 287.4), (-34.0, 326.4), (-34.0, 332.4), (-10.0, 359.4), (14.0, 359.4), (53.0, 356.4), (92.0, 350.4), (101.0, 350.4), (104.0, 346.0, 80.0))),
    ('SSC', 'MPOLEDGreen', 'MPOLEDGreen', ((-28.8, 241.6, 280.6), (-28.8, 241.6, 286.6), (-34.1, 293.9, 252.7), (-28.5, 332.3, 218.7), (-11.9, 356.7, 184.8), (15.8, 367.1, 150.9), (54.4, 363.5, 116.9), (104.0, 346.0, 83.0))),
    ('SSC', 'MPOLEDGreen_b', 'MPOLEDGreen', ((-29.6, 240.9, 280.6), (-29.6, 240.9, 286.6), (-34.9, 293.2, 252.7), (-29.2, 331.6, 218.7), (-12.6, 356.0, 184.8), (15.0, 366.4, 150.9), (53.6, 362.8, 116.9), (103.2, 345.3, 83.0))),
    ('SSC', 'MPOLEDOrange', 'MPOLEDOrange', ((-28.8, 219.1, 280.6), (-28.8, 219.1, 286.6), (-37.4, 272.4, 274.9), (-33.7, 312.8, 254.3), (-17.7, 340.4, 224.8), (10.6, 355.1, 186.4), (51.2, 357.0, 139.2), (104.0, 346.0, 83.0))),
    ('SSC', 'MPOLEDOrange_b', 'MPOLEDOrange', ((-27.9, 217.6, 280.6), (-27.9, 217.6, 286.6), (-36.5, 270.9, 274.9), (-32.7, 311.3, 254.3), (-16.8, 338.9, 224.8), (11.5, 353.6, 186.4), (52.1, 355.5, 139.2), (104.9, 344.5, 83.0))),
    ('SSC', 'MPOLEDRed', 'MPOLEDRed', ((-39.3, 196.6, 270.9), (-46.3, 196.6, 270.9), (-52.6, 253.0, 239.6), (-46.3, 296.8, 208.3), (-27.6, 328.0, 177.0), (3.8, 346.6, 145.6), (47.6, 352.6, 114.3), (104.0, 346.0, 83.0))),
    ('SSC', 'MPOLEDRed_b', 'MPOLEDRed', ((-40.1, 196.0, 270.9), (-47.1, 196.0, 270.9), (-53.4, 252.5, 239.6), (-47.2, 296.3, 208.3), (-28.4, 327.5, 177.0), (2.9, 346.1, 145.6), (46.8, 352.1, 114.3), (103.2, 345.5, 83.0))),
    ('SSC', 'MPOMiniSwitch', 'MPOMiniSwitch', ((124.2, 219.1, 250.3), (131.2, 219.1, 250.3), (153.8, 246.0, 214.1), (165.6, 270.7, 181.2), (166.5, 293.0, 151.6), (156.5, 313.0, 125.4), (135.7, 330.7, 102.5), (104.0, 346.0, 83.0))),
    ('SSC', 'MPOMiniSwitch_b', 'MPOMiniSwitch', ((123.6, 220.2, 250.3), (130.6, 220.2, 250.3), (153.3, 247.2, 214.1), (165.0, 271.8, 181.2), (165.9, 294.1, 151.6), (156.0, 314.1, 125.4), (135.1, 331.8, 102.5), (103.4, 347.1, 83.0))),
    ('SSC', 'MPOEncoderMotor', 'MPOEncoderMotor.001', ((84.2, 259.6, 285.8), (84.2, 266.6, 285.8), (114.5, 273.1, 252.0), (133.9, 282.3, 218.2), (142.6, 294.2, 184.4), (140.5, 308.8, 150.6), (127.7, 326.0, 116.8), (104.0, 346.0, 83.0))),
    ('SSC', 'MPOEncoderMotor_b', 'MPOEncoderMotor.001', ((83.3, 258.3, 285.8), (83.3, 265.3, 285.8), (113.5, 271.8, 252.0), (133.0, 281.0, 218.2), (141.7, 292.9, 184.4), (139.6, 307.5, 150.6), (126.7, 324.7, 116.8), (103.1, 344.7, 83.0))),
    ('SSC', 'MPOMiniSwitch', 'MPOMiniSwitch.001', ((36.4, 232.4, 288.2), (36.4, 239.4, 288.2), (10.2, 280.9, 254.0), (-1.1, 313.0, 219.8), (2.6, 335.5, 185.6), (21.4, 348.5, 151.4), (55.2, 352.0, 117.2), (104.0, 346.0, 83.0))),
    ('SSC', 'MPOMiniSwitch_b', 'MPOMiniSwitch.001', ((37.5, 233.2, 288.2), (37.5, 240.2, 288.2), (11.3, 281.7, 254.0), (0.0, 313.8, 219.8), (3.8, 336.3, 185.6), (22.5, 349.3, 151.4), (56.3, 352.8, 117.2), (105.1, 346.8, 83.0))),
    ('VGR', 'VGREncoderMotor', 'VGREncoderMotor', ((42.3, -64.6, 111.1), (42.3, -64.6, 117.1), (34.3, -56.6, 117.1), (26.3, -48.6, 117.1), (18.3, -40.6, 117.1), (18.3, -40.6, 105.7), (18.3, -40.6, 94.3), (18.3, -40.6, 82.9), (18.3, -40.6, 71.5), (-14.0, -36.0, 80.0))),
    ('VGR', 'VGREncoderMotor_b', 'VGREncoderMotor', ((41.9, -64.8, 111.1), (41.9, -64.8, 117.1), (33.9, -56.7, 117.1), (25.9, -48.7, 117.1), (17.9, -40.7, 117.1), (17.9, -40.7, 105.7), (17.9, -40.7, 94.3), (17.9, -40.7, 82.9), (17.9, -40.7, 71.5), (-14.0, -36.0, 80.0))),
    ('VGR', 'VGRMiniSwitchRotor', 'VGRMiniSwitchRotor', ((22.2, -80.9, 123.6), (22.2, -80.9, 129.6), (7.4, -74.8, 129.6), (7.4, -74.8, 118.0), (7.4, -74.8, 106.4), (7.4, -74.8, 94.8), (7.4, -74.8, 83.2), (7.4, -74.8, 71.5), (-15.0, -43.0), (-14.0, -36.0, 80.0))),
    ('VGR', 'VGRMiniSwitchRotor_b', 'VGRMiniSwitchRotor', ((22.3, -81.7, 123.6), (22.3, -81.7, 129.6), (7.5, -75.6, 129.6), (7.5, -75.6, 118.0), (7.5, -75.6, 106.4), (7.5, -75.6, 94.8), (7.5, -75.6, 83.2), (7.5, -75.6, 71.5), (-14.9, -43.8), (-14.0, -36.0, 80.0))),
    ('VGR', 'VGREncoderMotorVertical', 'VGREncoderMotorVertical', ((122.3, -158.1, 361.4), (122.3, -158.1, 367.4), (129.2, -104.7, 328.3), (124.3, -64.4, 285.9), (107.5, -37.5, 240.2), (78.9, -23.7, 191.1), (38.4, -23.2, 138.7), (-14.0, -36.0, 83.0))),
    ('VGR', 'VGREncoderMotorVertical_b', 'VGREncoderMotorVertical', ((121.1, -157.5, 361.4), (121.1, -157.5, 367.4), (128.1, -104.0, 328.3), (123.2, -63.8, 285.9), (106.4, -36.9, 240.2), (77.7, -23.1, 191.1), (37.2, -22.6, 138.7), (-15.2, -35.4, 83.0))),
    ('VGR', 'VGRMiniSwitchVertical', 'VGRMiniSwitchVertical', ((30.2, -196.4, 325.2), (30.2, -203.4, 325.2), (-20.1, -186.9, 284.8), (-53.3, -165.8, 244.5), (-69.2, -140.1, 204.1), (-68.0, -110.0, 163.7), (-49.6, -75.3, 123.4), (-14.0, -36.0, 83.0))),
    ('VGR', 'VGRMiniSwitchVertical_b', 'VGRMiniSwitchVertical', ((29.2, -196.7, 325.2), (29.2, -203.7, 325.2), (-21.1, -187.1, 284.8), (-54.3, -166.0, 244.5), (-70.3, -140.4, 204.1), (-69.0, -110.2, 163.7), (-50.6, -75.5, 123.4), (-15.0, -36.2, 83.0))),
    ('VGR', 'VGREncoderMotorHorizontal', 'VGREncoderMotorHorizontal', ((84.9, -34.0, 251.8), (84.9, -27.0, 251.8), (81.0, -24.7, 251.8), (81.0, -24.7, 241.7), (81.0, -24.7, 231.7), (81.0, -24.7, 221.7), (81.0, -24.7, 211.7), (81.0, -24.7, 201.7), (81.0, -24.7, 191.7), (81.0, -24.7, 181.7), (81.0, -24.7, 171.7), (81.0, -24.7, 161.6), (81.0, -24.7, 151.6), (81.0, -24.7, 141.6), (81.0, -24.7, 131.6), (81.0, -24.7, 121.6), (81.0, -24.7, 111.6), (81.0, -24.7, 101.6), (81.0, -24.7, 91.6), (81.0, -24.7, 81.6), (81.0, -24.7, 71.5), (45.0, -13.0), (33.0, -13.0), (27.0, -16.0), (-6.0, -37.0), (-14.0, -36.0, 80.0))),
    ('VGR', 'VGREncoderMotorHorizontal_b', 'VGREncoderMotorHorizontal', ((85.4, -34.2, 251.8), (85.4, -27.2, 251.8), (81.6, -25.0, 251.8), (81.6, -25.0, 241.7), (81.6, -25.0, 231.7), (81.6, -25.0, 221.7), (81.6, -25.0, 211.7), (81.6, -25.0, 201.7), (81.6, -25.0, 191.7), (81.6, -25.0, 181.7), (81.6, -25.0, 171.7), (81.6, -25.0, 161.6), (81.6, -25.0, 151.6), (81.6, -25.0, 141.6), (81.6, -25.0, 131.6), (81.6, -25.0, 121.6), (81.6, -25.0, 111.6), (81.6, -25.0, 101.6), (81.6, -25.0, 91.6), (81.6, -25.0, 81.6), (81.6, -25.0, 71.5), (45.6, -13.2), (33.6, -13.2), (27.6, -16.2), (-5.4, -37.2), (-14.0, -36.0, 80.0))),
    ('VGR', 'VGRMiniSwitchHorizontal', 'VGRMiniSwitchHorizontal', ((32.9, -52.0, 289.1), (32.9, -52.0, 295.1), (20.6, -62.4, 259.7), (10.1, -67.7, 224.4), (1.4, -67.6, 189.0), (-5.5, -62.4, 153.7), (-10.7, -51.8, 118.3), (-14.0, -36.0, 83.0))),
    ('VGR', 'VGRMiniSwitchHorizontal_b', 'VGRMiniSwitchHorizontal', ((31.5, -51.7, 289.1), (31.5, -51.7, 295.1), (19.2, -62.2, 259.7), (8.7, -67.4, 224.4), (-0.0, -67.4, 189.0), (-6.9, -62.1, 153.7), (-12.1, -51.6, 118.3), (-15.4, -35.8, 83.0))),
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
