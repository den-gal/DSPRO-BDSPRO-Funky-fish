"""CABLES: the electrical cabling of the factory, except the network and USB cables (electronics.py), the PLC
wiring and patch cables (plc.py), the wires of the camera station (camera_station.py) and the pneumatic hoses
(pneumatics.py).

Every cable is a named Route. A flat cable is a list of legs: each leg is a list of control points, and two
legs meet in a fold (a flat cable cannot bend sideways; it turns by a crease at half the angle, and the second
leg lies on the first). A control point with two numbers lies on whatever is below it (SURFACES, the adapter
boards and the cables drawn before it); one with three numbers is held at that height (a plug, a cable that
bridges a gap). Moving a cable means editing its points, not code.

Grey flat cables: one per adapter board, from the five 34-pin headers of the PLC connection board (occupancy
plans p20). They run as one stack along the back of the warehouse plate and fan out by folds, as in the
official top-down photo of the 560840 and the top-down video of our factory. Colour-coded flat cables: from
the model headers of the boards to the stations. Single wires: from the motors, switches and sensors to the
end of a colour cable of their station; their routes (WIRES) were planned against the 9 V CAD by a script
outside the repository and are kept here as plain coordinates.
"""

import math
import random
from dataclasses import dataclass, field
from typing import Sequence

import bmesh
import bpy
from mathutils import Vector

import kit
from kit import FROM_PHOTOS, STATION_PLATE_TOP, TRAY_TOP
from parts import base, electronics, plc

Point = Sequence[float]
Leg = tuple[list[Point], list[Point] | None]
UP = (0.0, 0.0, 1.0)

# Flat cable AWG 28 on a 1.27 mm pitch. 34 wires (occupancy plans p3: ST1 is 34-pin on every board) make
# 43.2 mm. Real cable is 0.9 mm thick; drawn 1.2 mm so that a stack of five still shows its edges.
PITCH = 1.27
GREY_WIDTH = 43.0
RIBBON_THICKNESS = 1.2
# The delivery station cable is narrower in photo 1: 26 wires.
DPS_GREY_WIDTH = 33.0
# Colour-coded flat cable to the models: ten wires at 1.27 mm (photo 2, official top-down photo).
RAINBOW_WIDTH = 13.0
# Dark line between two pairs of conductors of a grey cable (estimate): what makes it read as ribbed.
GROOVE = 0.45
# Height of a strand of the colour cable above the web between two strands (estimate).
STRAND_CREST = 0.2
# fischertechnik single wire is about 2 mm over the insulation (photos); drawn thinner so the loops read as wire.
WIRE_RADIUS = 0.75

STATIONS = ("HBW", "SSC", "MPO", "VGR", "SLD")

# (x_low, x_high, y_low, y_high, top) of what a flat cable may rest on. The plates are footprints of the 9 V
# CAD (HBWBasePlates, VGRBasePlate, DPSBasePlate, MPOBasePlateOven, MPOBasePlateFSC, SLDBasePlate); the PLC
# plates come from base.py. The two link struts across the aisle (ModulePhysicalLinks) are not here: their
# underside is at Z 83.6, the cables pass below them as in the official top-down photo.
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
    # White USB cable of the TXT in the aisle (electronics.py: centre Z 65, radius 1.9, x -70 to -76); wide
    # enough that the grey cable to the delivery station rides on it over its whole width.
    (-100.0, -62.0, -200.0, 62.0, 67.0),
)

# Where a colour cable ends on the plate and the single wires of its station gather (photos 1 to 4 and the
# official top-down photo: the flat cable ends in a plug, the wires fan out from there). The first three of
# the warehouse are the ends of the three cables that run side by side under the rack; the fourth is the
# edge of its board, where the wires of the crane motor go under the grey cables.
END_Z = STATION_PLATE_TOP + 5.0
STATION_ENDS: dict[str, list[tuple[float, float, float]]] = {
    "HBW": [(-186.0, -48.0, END_Z), (-168.0, -76.0, END_Z), (-282.0, -150.0, END_Z), (-252.0, 250.0, STATION_PLATE_TOP + 2.0)],
    "VGR": [(-12.0, -50.0, END_Z)],
    "DPS": [(-38.0, -240.0, END_Z), (95.0, -252.0, END_Z)],
    "SLD": [(277.0, -108.0, END_Z), (288.0, 59.0, END_Z)],
    "MPO": [(204.0, 246.0, END_Z), (154.0, 230.0, END_Z)],
    "SSC": [(-7.0, 246.0, END_Z)],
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


# Photo 1: the grey cables lie on the relays and headers of a board, about 9 mm above the PCB.
ON_BOARD = 9.4


def _board_rectangles() -> list[tuple[float, float, float, float, float]]:
    found = []
    for name in electronics.ADAPTER_BOARDS:
        centre, turn, half_l, half_d = _board_frame(name)
        quarter = abs(math.sin(turn)) > 0.7
        half_x, half_y = (half_d, half_l) if quarter else (half_l, half_d)
        found.append((centre.x - half_x, centre.x + half_x, centre.y - half_y, centre.y + half_y, centre.z + ON_BOARD))
    return found


def plc_header(name: str) -> tuple[float, float, float]:
    """Top centre of the 34-pin header of a board, where its grey cable plugs in."""
    headers = getattr(electronics, "RIBBON_HEADERS", {})
    if name in headers:
        return tuple(float(value) for value in headers[name][:3])
    return on_board(name, 0.0, -18.0, 9.0)


def model_header(name: str, index: int, along: float = 0.0) -> tuple[float, float, float]:
    """Top of a model-side header on the +Y edge of the board's own frame (electronics.MODEL_HEADER_PINS), first or second;
    along shifts the point along the header (two ten-wire cables share a 20-pin header)."""
    _, _, half_l, half_d = _board_frame(name)
    pins = getattr(electronics, "MODEL_HEADER_PINS", {}).get(name, (20, 14))
    # 2.54 mm pitch in two rows; the two headers sit side by side from the middle of the edge.
    spans = [pins[k] / 2 * 2.54 + 5.0 for k in range(2)]
    local_x = -spans[0] / 2 - 4.0 if index == 0 else spans[1] / 2 + 4.0
    return on_board(name, local_x + along, half_d - 9.0, 9.0)


def outlet(station: str, index: int) -> tuple[float, float, float]:
    """Where a grey cable leaves the PLC carrier (plc.RIBBON_OUTLETS; else a guess beside the carrier)."""
    found = getattr(plc, "RIBBON_OUTLETS", {}).get(station)
    if found is not None:
        return tuple(float(value) for value in found)
    return (base.PLC_UPPER[1][0] + 1.0, 105.0 - 6.0 * index, base.PLC_PLATE_TOP + 24.0)


# ---------------------------------------------------------------- resting on things

# Cables lie on the cables drawn before them: a coarse grid of the top of every flat cable and plug so far.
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


def _raise_bed(centre: Vector, along: Vector, half_along: float, half_across: float, top: float) -> None:
    """Mark a rectangle (centre, direction of its long side, half sizes) as covered up to top."""
    flat = Vector((along.x, along.y, 0.0))
    if flat.length < 1e-6:
        return
    flat.normalize()
    across = Vector((-flat.y, flat.x, 0.0))
    steps_a = max(1, math.ceil(2.0 * half_along / (BED_CELL * 0.75)))
    steps_b = max(1, math.ceil(2.0 * half_across / (BED_CELL * 0.75)))
    for a in range(steps_a + 1):
        for b in range(steps_b + 1):
            spot = centre + flat * (-half_along + 2.0 * half_along * a / steps_a) + across * (-half_across + 2.0 * half_across * b / steps_b)
            key = _cell(spot.x, spot.y)
            _bed[key] = max(_bed.get(key, 0.0), top)


def _lay_in_bed(path: list[Vector], normals: list[Vector], width: float, thickness: float) -> None:
    tangents = kit._tangents(path)
    for centre, normal, tangent in zip(path, normals, tangents):
        # A cable that stands on edge or is still turning flat covers nothing.
        if abs(normal.z) < 0.98:
            continue
        _raise_bed(centre, Vector((-tangent.y, tangent.x, 0.0)), width / 2, 0.0, centre.z + thickness / 2)


# ---------------------------------------------------------------- route data


@dataclass
class Route:
    name: str
    kind: str  # "ribbon", "wire", "pair"
    size: float  # width of a flat cable, radius of a round one
    colours: str | tuple[str, ...]
    # A round cable: its points. A flat cable: empty, see legs.
    points: list[Point] = field(default_factory=list)
    # A flat cable: (points, normals or None) per leg; two legs meet in a fold at their common point.
    legs: list[Leg] = field(default_factory=list)
    # Plug at the start and the end: "idc" for a flat-cable connector, a colour for a fischertechnik plug.
    plugs: tuple[str | None, str | None] = (None, None)
    # Fractions along a wire where a cable tie holds it.
    ties: tuple[float, ...] = ()
    # Joint node of joints.py that the cable moves with ("" for a cable that stays).
    rides: str = ""


# ---------------------------------------------------------------- centre lines


def _lowest_reach(normal: Vector, tangent: Vector, width: float, thickness: float) -> float:
    side = tangent.cross(normal)
    side = side.normalized() if side.length > 1e-6 else Vector((1.0, 0.0, 0.0))
    return 0.5 * width * abs(side.z) + 0.5 * thickness * abs(normal.z)


def _support_under(centre: Vector, side: Vector, width: float) -> float:
    return max(support(*(centre + side * offset).xy) for offset in (-0.5 * width, -0.25 * width, 0.0, 0.25 * width, 0.5 * width))


def centre_line(points: list[Point], normals: list[Point] | None, width: float, thickness: float, step: float) -> tuple[list[Vector], list[Vector]]:
    """Dense points and normals of a leg that rests on what is below it wherever it is not held."""
    control = [
        Vector(point) if len(point) >= 3 else Vector((point[0], point[1], support(point[0], point[1]) + 0.5 * thickness))
        for point in points
    ]
    hints = [Vector(normal).normalized() for normal in (normals or [UP] * len(control))]
    if len(hints) != len(control):
        raise ValueError("one normal for every point")
    held = [len(point) >= 3 for point in points]
    path, where = kit._spline(control, step)
    tangents = kit._tangents(path)
    facings, needed = [], []
    for centre, tangent, at in zip(path, tangents, where):
        span = min(int(at), len(hints) - 2)
        facing = hints[span].lerp(hints[span + 1], at - span)
        facing = facing.normalized() if facing.length > 1e-6 else Vector(UP)
        facings.append(facing)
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
    return path, facings


# ---------------------------------------------------------------- flat cables: legs, folds, mesh

RIBBON_STEP = 4.0
# How far before and after a fold a leg must run straight: half the width of the widest cable and a margin.
FOLD_GUARD = 24.0


def _flat(vector: Vector) -> Vector:
    found = Vector((vector.x, vector.y, 0.0))
    return found.normalized() if found.length > 1e-6 else Vector((1.0, 0.0, 0.0))


def _guarded(points: list[Point], normals: list[Point] | None, fold_at_start: bool, fold_at_end: bool) -> tuple[list[Point], list[Point] | None]:
    """The points of a leg with one more point before a fold, so that the curve through them ends straight."""
    found = list(points)
    facing = list(normals) if normals is not None else None
    if fold_at_end and len(found) >= 2:
        a, b = Vector(found[-2][:2]), Vector(found[-1][:2])
        if (b - a).length > FOLD_GUARD + 6.0:
            guard = b - (b - a).normalized() * FOLD_GUARD
            found.insert(-1, (guard.x, guard.y, found[-1][2]) if len(found[-1]) >= 3 else (guard.x, guard.y))
            if facing is not None:
                facing.insert(-1, facing[-1])
    if fold_at_start and len(found) >= 2:
        a, b = Vector(found[0][:2]), Vector(found[1][:2])
        if (b - a).length > FOLD_GUARD + 6.0:
            guard = a + (b - a).normalized() * FOLD_GUARD
            found.insert(1, (guard.x, guard.y, found[0][2]) if len(found[0]) >= 3 else (guard.x, guard.y))
            if facing is not None:
                facing.insert(1, facing[0])
    return found, facing


@dataclass
class _Piece:
    """One leg as built: its centre line, the way its flat side faces, and the creases that cut its ends."""

    path: list[Vector]
    facings: list[Vector]
    # (corner, direction of the leg there, shear): the cable ends on the line through the corner whose
    # points at s across the cable lie shear * s along it.
    start_cut: tuple[Vector, Vector, float] | None = None
    end_cut: tuple[Vector, Vector, float] | None = None


def _shear(crease: Vector, along: Vector) -> float:
    side = Vector((along.y, -along.x, 0.0))
    across = crease.dot(side)
    return crease.dot(along) / across if abs(across) > 1e-6 else 0.0


def ribbon_pieces(route: Route) -> list[_Piece]:
    """The legs of a flat cable as they lie: each one rests on the legs and cables laid before it."""
    pieces: list[_Piece] = []
    last = len(route.legs) - 1
    for index, (points, normals) in enumerate(route.legs):
        points, normals = _guarded(points, normals, index > 0, index < last)
        path, facings = centre_line(points, normals, route.size, RIBBON_THICKNESS, RIBBON_STEP)
        piece = _Piece(path, facings)
        if index > 0:
            before = pieces[-1]
            into, out = _flat(before.path[-1] - before.path[-2]), _flat(path[1] - path[0])
            crease = into - out
            corner = path[0].copy()
            reach = 0.5 * route.size * abs(_shear(crease, out)) + 2.0
            count = math.ceil(reach / RIBBON_STEP)
            # Both legs run on past the corner to the far end of the crease; the mesh is cut on the crease.
            piece.path = [corner - out * (RIBBON_STEP * k) for k in range(count, 0, -1)] + path
            piece.facings = [facings[0]] * count + facings
            piece.start_cut = (corner, out, _shear(crease, out))
            end = before.path[-1].copy()
            before.path += [end + into * (RIBBON_STEP * k) for k in range(1, count + 1)]
            before.facings += [before.facings[-1]] * count
            before.end_cut = (end, into, _shear(crease, into))
        _lay_in_bed(piece.path, piece.facings, route.size, RIBBON_THICKNESS)
        pieces.append(piece)
    return pieces


def _stations_across(route: Route) -> tuple[list[tuple[float, float]], list[int], list[str]]:
    """Across a flat cable: (offset, lift) of every line of vertices on its top, the material of every strip
    between two lines, and the materials."""
    half = route.size / 2
    if isinstance(route.colours, str):
        # A grey cable: one red conductor at the edge (conductor 1), then pairs of conductors with a dark
        # line between them.
        materials = [route.colours, "ribbon_groove", "ribbon_mark"]
        lines, strips = [(-half, 0.0), (-half + PITCH, 0.0)], [2]
        at = -half + PITCH
        while at < half - 1e-6:
            rib = min(2.0 * PITCH - GROOVE, half - at)
            at += rib
            lines.append((at, 0.0))
            strips.append(0)
            if at < half - GROOVE - 1e-6:
                at += GROOVE
                lines.append((at, 0.0))
                strips.append(1)
        return lines, strips, materials
    # A colour cable: every strand a low ridge.
    materials = list(route.colours)
    strand = route.size / len(materials)
    lines, strips = [(-half, 0.0)], []
    for index in range(len(materials)):
        lines += [(-half + strand * (index + 0.5), STRAND_CREST), (-half + strand * (index + 1), 0.0)]
        strips += [index, index]
    return lines, strips, materials


def _thinned(path: list[Vector], facings: list[Vector], tolerance: float = 0.15, turn_deg: float = 4.0) -> list[int]:
    """Indices of the points that are needed: a straight, untwisted run keeps its two ends only."""
    keep = [0]
    anchor = 0
    limit = math.cos(math.radians(turn_deg))
    for index in range(2, len(path)):
        run = path[index] - path[anchor]
        length = run.length
        straight = length > 1e-6 and facings[index].dot(facings[anchor]) > limit
        if straight:
            for between in range(anchor + 1, index):
                offset = path[between] - path[anchor]
                if (offset - run * (offset.dot(run) / (length * length))).length > tolerance or facings[between].dot(facings[anchor]) < limit:
                    straight = False
                    break
        if not straight:
            anchor = index - 1
            keep.append(anchor)
    keep.append(len(path) - 1)
    return keep


def _cut(point: Vector, row: Vector, offset: float, piece: _Piece, reach: float) -> Vector:
    """Move a vertex of a row back onto the crease of a fold if it lies beyond it."""
    if piece.end_cut is not None:
        corner, along, shear = piece.end_cut
        beyond = (row - corner).xy.dot(along.xy)
        if abs(beyond) <= reach and beyond > shear * offset:
            point = point - along * (beyond - shear * offset)
    if piece.start_cut is not None:
        corner, along, shear = piece.start_cut
        beyond = (row - corner).xy.dot(along.xy)
        if abs(beyond) <= reach and beyond < shear * offset:
            point = point + along * (shear * offset - beyond)
    return point


def draw_ribbon(route: Route, parent: bpy.types.Object) -> list[Vector]:
    pieces = ribbon_pieces(route)
    lines, strips, materials = _stations_across(route)
    half = RIBBON_THICKNESS / 2
    reach = route.size + RIBBON_STEP
    # The underside is one strip: grey for a grey cable, the middle strand for a colour cable.
    underside = 0 if isinstance(route.colours, str) else len(materials) // 2
    built = bmesh.new()

    def face(corners: list, material: int) -> None:
        # A strip that a crease cut down to nothing leaves no face.
        if (corners[1].co - corners[0].co).cross(corners[3].co - corners[0].co).length + (corners[1].co - corners[2].co).cross(corners[3].co - corners[2].co).length < 1e-4:
            return
        built.faces.new(corners).material_index = material

    for piece in pieces:
        tangents = kit._tangents(piece.path)
        rows = []
        for index in _thinned(piece.path, piece.facings):
            centre, tangent = piece.path[index], tangents[index]
            facing = piece.facings[index] - piece.facings[index].dot(tangent) * tangent
            # A cable that runs along its own normal has no side to face; it keeps the last one.
            facing = facing.normalized() if facing.length > 1e-6 else rows[-1][1]
            side = tangent.cross(facing).normalized()
            top = [built.verts.new(_cut(centre + side * offset + facing * (half + lift), centre, offset, piece, reach)) for offset, lift in lines]
            bottom = [built.verts.new(_cut(centre + side * offset - facing * half, centre, offset, piece, reach)) for offset in (lines[0][0], lines[-1][0])]
            rows.append((top, facing, bottom))
        for (top_a, _, bottom_a), (top_b, _, bottom_b) in zip(rows, rows[1:]):
            for strip, material in enumerate(strips):
                face([top_a[strip], top_a[strip + 1], top_b[strip + 1], top_b[strip]], material)
            face([bottom_a[0], bottom_b[0], bottom_b[1], bottom_a[1]], underside)
            face([top_a[0], top_b[0], bottom_b[0], bottom_a[0]], strips[0])
            face([top_a[-1], bottom_a[1], bottom_b[1], top_b[-1]], strips[-1])
    kit.add(route.name, parent, kit.from_bmesh(route.name, built, smooth=True), materials)
    line = [point for piece in pieces for point in piece.path]
    for end, plug in ((0, route.plugs[0]), (-1, route.plugs[1])):
        if plug == "idc":
            path = pieces[end].path
            inward = path[1] - path[0] if end == 0 else path[-2] - path[-1]
            _idc_plug(f"{route.name}_plug_{'start' if end == 0 else 'end'}", parent, path[end], inward, route.size)
    return line


# Press-on connector of a flat cable: 6 mm along the cable, 8.5 mm high, 2.5 mm wider than the cable on each
# side (TE Micro-MaTch and IDC sockets are about that; estimate).
IDC_ALONG = (-6.0, 2.0)
IDC_HEIGHT = (-4.5, 4.0)
IDC_MARGIN = 2.5


def _idc_plug(name: str, parent: bpy.types.Object | None, at: Vector, inward: Vector, width: float) -> None:
    """A black block a little wider than the cable, over its end. The cables laid later lie on it."""
    middle = at + _flat(inward) * (0.5 * (IDC_ALONG[0] + IDC_ALONG[1]))
    _raise_bed(middle, _flat(inward), 0.5 * (IDC_ALONG[1] - IDC_ALONG[0]), width / 2 + IDC_MARGIN, at.z + IDC_HEIGHT[1])
    if parent is None:
        return
    across = math.degrees(math.atan2(inward.y, inward.x)) if Vector((inward.x, inward.y)).length > 1e-6 else 0.0
    holder = kit.group(name, parent, FROM_PHOTOS, tuple(at), across)
    kit.box("body", holder, (IDC_ALONG[0], -width / 2 - IDC_MARGIN, IDC_HEIGHT[0]), (IDC_ALONG[1], width / 2 + IDC_MARGIN, IDC_HEIGHT[1]), "connector", bevel=0.6)


def lay_ribbon(route: Route) -> list[Vector]:
    """The centre line of a flat cable without drawing it; the bed is filled as when it is drawn."""
    pieces = ribbon_pieces(route)
    for end, plug in ((0, route.plugs[0]), (-1, route.plugs[1])):
        if plug == "idc":
            path = pieces[end].path
            _idc_plug("", None, path[end], path[1] - path[0] if end == 0 else path[-2] - path[-1], route.size)
    return [point for piece in pieces for point in piece.path]


# ---------------------------------------------------------------- round cables


def _rounded(points: Sequence[Point], radius: float = 3.0) -> list[Vector]:
    """A polyline with its corners rounded: a wire planned on a grid keeps to its route and has no kinks."""
    given = [Vector(point) for point in points]
    found = [given[0]]
    for before, corner, after in zip(given, given[1:], given[2:]):
        into, out = corner - before, after - corner
        if into.length < 1e-6 or out.length < 1e-6:
            continue
        cut = min(radius, 0.45 * into.length, 0.45 * out.length)
        a, b = corner - into.normalized() * cut, corner + out.normalized() * cut
        if into.normalized().dot(out.normalized()) > 0.995:
            found.append(corner)
            continue
        found += [a, 0.25 * a + 0.5 * corner + 0.25 * b, b]
    found.append(given[-1])
    return found


def _tube(name: str, parent: bpy.types.Object, path: list[Vector], radius: float, colour: str, sides: int) -> bpy.types.Object:
    """A round cable along the given points, one ring at each (kit.tube puts a ring every few millimetres,
    which a straight wire does not need)."""
    tangents = kit._tangents(path)
    across = tangents[0].orthogonal().normalized()
    built = bmesh.new()
    rings = []
    for centre, tangent in zip(path, tangents):
        across = across - across.dot(tangent) * tangent
        across = across.normalized() if across.length > 1e-6 else tangent.orthogonal().normalized()
        other = tangent.cross(across)
        rings.append([built.verts.new(centre + radius * (math.cos(2 * math.pi * side / sides) * across + math.sin(2 * math.pi * side / sides) * other)) for side in range(sides)])
    for before, after in zip(rings, rings[1:]):
        for side in range(sides):
            built.faces.new((before[side], before[(side + 1) % sides], after[(side + 1) % sides], after[side]))
    built.faces.new(reversed(rings[0]))
    built.faces.new(rings[-1])
    return kit.add(name, parent, kit.from_bmesh(name, built, smooth=True), colour)


def wire_line(route: Route) -> list[Vector]:
    return _rounded(route.points)


def _resampled(line: list[Vector], step: float) -> list[Vector]:
    found = [line[0]]
    for a, b in zip(line, line[1:]):
        pieces = max(1, math.ceil((b - a).length / step))
        found += [a.lerp(b, piece / pieces) for piece in range(1, pieces + 1)]
    return found


# Twisted by hand: a loose lay of about 30 mm (photos 3, 4).
PAIR_LAY = 30.0


def draw_wire(route: Route, parent: bpy.types.Object) -> list[Vector]:
    line = wire_line(route)
    if route.kind == "pair":
        _draw_pair(route, line, parent)
    else:
        _tube(route.name, parent, line, route.size, route.colours, sides=6)
    if route.plugs[0] is not None:
        _turned_box(f"{route.name}_plug", parent, line[0], line[1] - line[0], PLUG_HALF, route.plugs[0])
    total = sum((b - a).length for a, b in zip(line, line[1:]))
    for at in route.ties:
        travelled = 0.0
        for a, b in zip(line, line[1:]):
            if travelled + (b - a).length >= at * total:
                _turned_box(f"{route.name}_tie", parent, a.lerp(b, 0.5), b - a, TIE_HALF, "rubber")
                break
            travelled += (b - a).length
    return line


def _draw_pair(route: Route, line: list[Vector], parent: bpy.types.Object) -> None:
    """Two wires twisted about each other, as fischertechnik cables are twisted by hand in the photos."""
    line = _resampled(line, PAIR_LAY / 6.0)
    tangents = kit._tangents(line)
    across = tangents[0].orthogonal().normalized()
    strands: list[list[Vector]] = [[], []]
    travelled = 0.0
    for index, (centre, tangent) in enumerate(zip(line, tangents)):
        if index:
            travelled += (centre - line[index - 1]).length
        across = across - across.dot(tangent) * tangent
        across = across.normalized() if across.length > 1e-6 else tangent.orthogonal().normalized()
        other = tangent.cross(across)
        angle = 2.0 * math.pi * travelled / PAIR_LAY
        offset = route.size * (math.cos(angle) * across + math.sin(angle) * other)
        strands[0].append(centre + offset)
        strands[1].append(centre - offset)
    colours = route.colours if isinstance(route.colours, tuple) else (route.colours, route.colours)
    for strand, colour in zip(strands, colours):
        _tube(f"{route.name}_{colour}", parent, strand, route.size, colour, sides=4)


# fischertechnik plug: 7 x 5 x 5 mm, green or red (photos). Cable tie: a black band round the wire (photos 1, 3).
PLUG_HALF = (3.5, 2.5, 2.5)
TIE_HALF = (1.4, 2.4, 2.4)


def _turned_box(name: str, parent: bpy.types.Object, at: Vector, along: Vector, half: Point, colour: str) -> None:
    flat = Vector((along.x, along.y, 0.0))
    turn = math.degrees(math.atan2(flat.y, flat.x)) if flat.length > 1e-6 else 0.0
    holder = kit.group(name, parent, FROM_PHOTOS, tuple(at), turn)
    kit.box("body", holder, (-half[0], -half[1], -half[2]), tuple(half), colour)


# ---------------------------------------------------------------- grey flat cables

# The five cables leave the carrier as five sheets on edge (plc.RIBBON_OUTLETS: headers 6 mm apart), turn
# flat and run as one stack. Each lies 0.75 mm beside the one below it, so that the stack shows its edges.
STACK_SHIFT = 0.75
# First leg, to the east, on the tray beside the carrier: each cable keeps the y of its header, so the five
# lie fanned out like a hand of cards (estimate: this stretch is hidden in every photo).
# Second leg, to the back, on the strip of tray between the carrier and the warehouse plate: its east edge
# stays 2 mm off the plate (x -391), its west edge off the router cable that comes down at x -437.
# 5 mm further west than that: the foot of the warehouse crane (HBWCraneVerticalStructure, from Z 75) travels
# along x -399 and would scrape the top cables of the stack at the fold.
LANE_NORTH_X = -421.0
# Third leg, along the back of the warehouse plate, between the crane's encoder motor (y 240) and the
# Raspberry Pi (y 284); official top-down photo: y 220 to 265 on that unit.
LANE_BACK = 261.0
# The stack lies on the router's network cable and the Pi's USB cable (electronics.py: tops at Z 77.6 and
# 76), from where it crosses them on the tray to where they leave the lane on the plate.
OVER_CABLES = 80.3
# The aisle between the warehouse and the gripper robot: the cables to VGR and SLD side by side, half
# over each other (official top-down photo: x -112 to -45; video: x -120 to -60).
AISLE_VGR_X = -86.0
AISLE_SLD_X = -62.0
# The cables to SSC and MPO turn to the back between the two boards of the back row.
BACK_ROW_X = -104.0
# Across the gripper plate in front of its board, to the sorting line (official photo: y -40 to +3;
# from_photos.md, "Official top-down photo").
LANE_FRONT = -17.0


def _trunk(station: str, index: int) -> tuple[list[Leg], float, float]:
    """The legs from the PLC to the back of the warehouse plate, the y of the lane there and the height of
    the cable on a board under the stack."""
    x, y, z = outlet(station, index)
    shift = STACK_SHIFT * (index - 2)
    first, north, lane = y, LANE_NORTH_X - shift, LANE_BACK + shift
    over = OVER_CABLES + RIBBON_THICKNESS * index
    on_edge = (0.0, 1.0, 0.0)
    legs: list[Leg] = [
        (
            # The CPU housing hangs over the headers from Z 118: the sheet on edge starts 4 mm below their middle.
            [(x, y, z - 4.0), (x + 12.0, y, z - 7.0), (x + 32.0, first, z - 15.0), (x + 52.0, first), (north - FOLD_GUARD, first), (north, first)],
            [on_edge, on_edge, (0.0, 0.6, 0.8), UP, UP, UP],
        ),
        ([(north, first), (north, 200.0), (north, 238.0, over), (north, lane, over)], None),
    ]
    return legs, lane, over


def _on_board(index: int) -> float:
    """Centre height of the cable number index of the stack where the stack lies on a board."""
    return TRAY_TOP + electronics.STANDOFF + electronics.PCB + ON_BOARD + RIBBON_THICKNESS * (index - 0.5) + 0.2


def grey_routes() -> list[Route]:
    """One grey cable per board, in the order they are laid: the first lies lowest."""
    routes = []
    for index, station in enumerate(STATIONS):
        target = board(station)
        if target is None:
            continue
        hx, hy, hz = plc_header(target)
        legs, lane, over = _trunk(station, index)
        north = legs[-1][0][0][0]
        # Along the back of the warehouse plate: on the two cables, then up onto the warehouse's board.
        east: list[Point] = [(north, lane, over), (-391.0, lane, over), (-335.0, lane, over), (-300.0, lane, over + 1.0), (-262.0, lane, over + 2.6)]
        end_z = hz + 3.0
        if station == "HBW":
            # The lowest of the stack: on its own board it folds to the back, into ST1 (electronics.py: ST1
            # lies at the back of the board, 27 mm behind the lane).
            legs += [(east + [(-236.0, lane), (hx, lane)], None), ([(hx, lane), (hx, hy - 3.0, end_z)], None)]
        else:
            # Over the gap between the warehouse's board and the next one the stack keeps its height.
            east += [(-236.0, lane), (-140.0, lane), (-118.0, lane, _on_board(index))]
            if station == "SSC":
                # On along the lane, half on the front edge of the camera station's board, then to the back
                # into ST1. Held at the height of the relays: the lane's middle is in front of the board.
                held = _on_board(index)
                legs += [
                    (east + [(-100.0, lane, held), (hx - FOLD_GUARD, lane, held), (hx, lane, held)], None),
                    ([(hx, lane, held), (hx, lane + FOLD_GUARD, held), (hx, hy - 3.0, end_z)], None),
                ]
            elif station == "MPO":
                # Along the back edge of the tray (official photo: y 335 to 365), then onto the MPO's board.
                back = BACK_ROW_X - STACK_SHIFT * (index - 2)
                # ST1 lies 21 mm in front of that lane: the cable folds forward and goes down into it.
                along = 349.0
                legs += [
                    (east + [(back, lane, _on_board(index))], None),
                    ([(back, lane), (back, along)], None),
                    ([(back, along), (-60.0, along), (40.0, along), (100.0, along), (hx, along)], None),
                    ([(hx, along), (hx, hy + 3.0, end_z)], None),
                ]
            elif station == "VGR":
                # Down the aisle, across the front of the gripper's board and back into ST1.
                legs += [
                    (east + [(-100.0, lane, _on_board(index)), (AISLE_VGR_X, lane)], None),
                    ([(AISLE_VGR_X, lane), (AISLE_VGR_X, 120.0), (AISLE_VGR_X, LANE_FRONT + 1.0)], None),
                    ([(AISLE_VGR_X, LANE_FRONT + 1.0), (-45.0, LANE_FRONT + 1.0), (hx, LANE_FRONT + 1.0)], None),
                    ([(hx, LANE_FRONT + 1.0), (hx, hy - 3.0, end_z)], None),
                ]
            else:
                # Beside the VGR cable down the aisle, over the gripper's board and its compressor block
                # (9 V CAD: VGRCompressorCircuit and VGRMobilePart, tops at Z 92 to 93), to the sorting line.
                block = 93.4
                legs += [
                    (east + [(-100.0, lane, _on_board(index)), (AISLE_SLD_X, lane)], None),
                    ([(AISLE_SLD_X, lane), (AISLE_SLD_X, 120.0), (AISLE_SLD_X, LANE_FRONT - 1.0)], None),
                    (
                        [
                            (AISLE_SLD_X, LANE_FRONT - 1.0),
                            (-30.0, LANE_FRONT - 1.0),
                            (60.0, LANE_FRONT - 1.0),
                            (94.0, LANE_FRONT - 1.0, block - 5.0),
                            (110.0, LANE_FRONT - 1.0, block),
                            (150.0, LANE_FRONT - 1.0, block),
                            (182.0, 0.5 * (LANE_FRONT - 1.0 + hy), block - 4.0),
                            (hx - 14.0, hy, end_z + 3.0),
                            (hx - 3.0, hy, end_z),
                        ],
                        None,
                    ),
                ]
        # No plug at the PLC end: plc.py draws the headers there.
        routes.append(Route(f"ribbon_grey_PLC_{station}", "ribbon", GREY_WIDTH, "ribbon_flat", legs=legs, plugs=(None, "idc")))

    # Photo 1 and the official top-down photo: a narrower grey cable from the gripper robot's board down the
    # aisle to the delivery station, beside the TXT.
    vgr = board("VGR")
    if vgr is not None:
        x0, x1, y0, y1, top = next(r for r, n in zip(_board_rectangles(), electronics.ADAPTER_BOARDS) if n == vgr)
        sx, sy = x0 + 6.0, y1 - 20.0
        # West of the TXT's USB cable, which leaves the aisle at y -170 for its plug at x -60.
        aisle = 0.5 * (AISLE_VGR_X + AISLE_SLD_X) - 9.0
        end = STATION_ENDS["DPS"][0]
        legs = [
            ([(sx, sy, top + 5.0), (sx - 13.0, sy, top + 3.0), (aisle, sy)], None),
            ([(aisle, sy), (aisle, -60.0), (aisle, -200.0), (aisle, end[1])], None),
            # Flat on the plate below the USB cable (bottom Z 74 there), then up into the plug.
            ([(aisle, end[1]), (end[0] - 12.0, end[1]), end], None),
        ]
        routes.append(Route("ribbon_grey_VGR_DPS", "ribbon", DPS_GREY_WIDTH, "ribbon_flat", legs=legs, plugs=("idc", "idc")))
    return routes


# ---------------------------------------------------------------- colour flat cables


def _from_model_header(name: str, index: int, out_deg: float, along: float = 0.0) -> list[Point]:
    """Up out of a model header, bent over towards out_deg (factory frame)."""
    x, y, z = model_header(name, index, along)
    ahead = Vector((math.cos(math.radians(out_deg)), math.sin(math.radians(out_deg)), 0.0))
    return [(x, y, z + 3.0), (x + ahead.x * 10.0, y + ahead.y * 10.0, z + 5.0), (x + ahead.x * 24.0, y + ahead.y * 24.0, z + 3.5)]


# Top-down video of our factory and the official top-down photo: three colour cables side by side on the
# warehouse plate, x -167 to -205, from under the router (y 205) to the conveyor (y -35 to -80), held by two
# black cable ties (video: y 160 and y 5).
RACK_LANES = (-199.0, -186.0, -173.0)
RACK_TIES = (160.0, 5.0)
# Where they pass the router's holder (electronics.ROUTER_HOLDER_X: blocks 15 mm wide at x -222 and -173):
# two between the blocks, the third east of the east block. A foot of the 9 V CAD's router bracket stands
# at x -212, y 186 to 201, so the first keeps east of x -209.
UNDER_ROUTER = (-201.5, -188.0, -157.5)


def rainbow_routes() -> list[Route]:
    rb = tuple(kit.RAINBOW)
    ends = STATION_ENDS
    plans: list[tuple[str, list[list[Point]]]] = []
    hbw = board("HBW")
    if hbw is not None:
        # The model headers are at the front edge of the board (electronics.py), half under the router: the
        # cables leave them to the front and drop onto the plate.
        heads = (model_header(hbw, 1), model_header(hbw, 0, 6.5), model_header(hbw, 0, -6.5))
        tails: tuple[list[Point], ...] = (
            # Photo 2: the first turns under the rack and runs along the plate to the crane. On the way it
            # passes below a box of the 9 V CAD (HBWOthers, underside Z 75.6) and through a link strut
            # (ModulePhysicalLinks: a channel open below, free from Z 72.6 to 76.6 for y -26 to -50).
            [(-199.0, 0.0), (-199.0, -20.0), (-203.0, -32.0), (-214.0, -38.0), (-240.0, -38.0), (-250.0, -38.0, 74.0), (-270.0, -38.0, 74.0), (-277.0, -42.0), (-281.0, -54.0), (-282.0, -95.0), ends["HBW"][2]],
            [(-186.0, 0.0), ends["HBW"][0]],
            [(-173.0, 0.0), (-171.0, -40.0), ends["HBW"][1]],
        )
        front = electronics.ROUTER_AT[1] - electronics.ROUTER_SIZE[1] / 2
        for label, (x, y, z), under, lane, tail in zip(("crane", "rack", "conveyor"), heads, UNDER_ROUTER, RACK_LANES, tails):
            start = [(x, y, z + 3.0), (x, y - 7.0, z + 4.0), (0.5 * (x + under), y - 14.0), (under, front + 22.0), (under, front + 14.0)]
            middle = [(under, front + 2.0), (0.4 * under + 0.6 * lane, front - 14.0), (lane, front - 30.0), (lane, 100.0)]
            plans.append((f"HBW_{label}", [start + middle + tail]))
    ssc = board("SSC")
    if ssc is not None:
        # From the first header to the front, down onto the plate at the foot of the camera station.
        plans.append(("SSC", [_from_model_header(ssc, 0, -90.0) + [ends["SSC"][0]]]))
    vgr = board("VGR")
    if vgr is not None:
        plans.append(("VGR", [_from_model_header(vgr, 1, -90.0) + [(4.0, -47.0), ends["VGR"][0]]]))
    sld = board("SLD")
    if sld is not None:
        # Two belt supports of the sorting line stand 6 mm in front of the board (9 V CAD: x 285 to 302,
        # y 10 to 25 and y -50 to -35). Each cable folds right at its header and runs along the edge of the board.
        for label, index, towards, tail in (
            ("SLD_entry", 0, 26.0, [(281.0, 44.0), ends["SLD"][1]]),
            ("SLD_ramp", 1, -90.0, [ends["SLD"][0]]),
        ):
            x, y, z = model_header(sld, index)
            turn = x + RAINBOW_WIDTH / 2 + 2.0
            plans.append((label, [[(x, y, z + 3.0), (turn, y, z + 3.4)], [(turn, y), (turn, towards)] + tail]))
    mpo = board("MPO")
    if mpo is not None:
        # Both leave the front edge of the board and end on the plate in front of it.
        # The second header hangs over the gap between the two plates of the station: its cable crosses
        # to the oven's plate. The other passes over a valve of the 9 V CAD (NAUO1044, top Z 81.5).
        x, y, z = model_header(mpo, 1)
        plans.append(("MPO_oven", [[(x, y, z + 3.0), (x, y - 8.0, z + 4.0), (x - 1.0, y - 18.0), (x - 2.0, y - 31.0), ends["MPO"][1]]]))
        x, y, z = model_header(mpo, 0)
        plans.append(("MPO_saw", [[(x, y, z + 3.0), (x, y - 8.0, z + 3.0), (x, y - 19.0, 83.0), ends["MPO"][0]]]))
    # The delivery station's grey cable ends on the plate beside the TXT; a colour cable carries on behind its parts.
    start, end = ends["DPS"][0], ends["DPS"][1]
    # It passes below the TXT's USB cable where that climbs to its plug (bottom Z 80 at y -250), south of the
    # two link struts between the plates (9 V CAD: ModulePhysicalLinks, to y -245).
    plans.append(("DPS", [[(start[0] + 4.0, start[1], start[2]), (-28.0, -243.0), (-20.0, -250.0), (-8.0, -252.0), (40.0, -252.0), (80.0, -252.0), end]]))
    return [Route(f"ribbon_rainbow_{label}", "ribbon", RAINBOW_WIDTH, rb, legs=[(leg, None) for leg in legs], plugs=("idc", "idc")) for label, legs in plans]


def _rack_ties(parent: bpy.types.Object) -> None:
    """The two black cable ties that hold the three colour cables on the warehouse plate."""
    low, high = RACK_LANES[0] - RAINBOW_WIDTH / 2 - 1.5, RACK_LANES[-1] + RAINBOW_WIDTH / 2 + 1.5
    for number, y in enumerate(RACK_TIES):
        kit.box(f"ribbon_tie_{number + 1}", parent, (low, y - 1.8, STATION_PLATE_TOP), (high, y + 1.8, STATION_PLATE_TOP + RIBBON_THICKNESS + 1.6), "rubber")


# ---------------------------------------------------------------- single wires

# Planned by a script against the 9 V CAD (plan3d.py in the work directory) on 3 mm cells: a wire only passes
# through free cells that touch fixed geometry of its station, so it hugs frames and plates and never crosses
# bare tray. The first point lies on the part (CAD node named third), the last is an end of STATION_ENDS; a
# wire on a moving body ends at the foot of that body.
# (station, part, CAD node, joint the wire moves with or "", points)
WIRES: tuple[tuple[str, str, str, str, tuple[Point, ...]], ...] = (
    ('DPS', 'DPSBTSmartController', 'DPSBTSmartController', '', ((135.6, -282.8, 99.4), (133.5, -280.5, 96.2), (112.5, -280.5, 81.2), (106.5, -280.5, 75.2), (106.5, -277.5, 72.2), (100.5, -262.5, 72.2), (97.5, -259.5, 72.2), (95.0, -252.0, 76.0))),
    ('DPS', 'DPSBTSmartController_b', 'DPSBTSmartController', '', ((135.4, -282.6, 100.0), (133.5, -280.5, 99.2), (106.5, -280.5, 78.2), (103.5, -277.5, 78.2), (100.5, -262.5, 72.2), (97.5, -259.5, 72.2), (95.0, -252.0, 76.0))),
    ('DPS', 'DPSLightBarriersLED', 'DPSLightBarriersLED', '', ((39.0, -338.0, 97.6), (43.5, -340.5, 93.2), (46.5, -340.5, 90.2), (46.5, -337.5, 87.2), (49.5, -331.5, 84.2), (49.5, -304.5, 72.2), (91.5, -259.5, 72.2), (95.0, -252.0, 76.0))),
    ('DPS', 'DPSLightBarriersLED_b', 'DPSLightBarriersLED', '', ((38.6, -338.1, 97.4), (40.5, -340.5, 93.2), (43.5, -340.5, 90.2), (43.5, -337.5, 87.2), (49.5, -331.5, 87.2), (49.5, -307.5, 78.2), (46.5, -307.5, 75.2), (46.5, -304.5, 72.2), (91.5, -259.5, 72.2), (95.0, -252.0, 76.0))),
    ('DPS', 'DPSLightBarriersLED', 'DPSLightBarriersLED.001', '', ((208.7, -313.8, 143.5), (208.5, -313.5, 138.2), (208.5, -313.5, 129.2), (208.5, -310.5, 120.2), (208.5, -307.5, 117.2), (199.5, -283.5, 117.2), (196.5, -280.5, 117.2), (145.5, -280.5, 72.2), (121.5, -256.5, 72.2), (103.5, -256.5, 75.2), (95.0, -252.0, 76.0))),
    ('DPS', 'DPSLightBarriersLED_b', 'DPSLightBarriersLED.001', '', ((208.7, -313.8, 143.5), (208.5, -313.5, 138.2), (211.5, -313.5, 129.2), (211.5, -310.5, 120.2), (211.5, -307.5, 117.2), (199.5, -280.5, 117.2), (148.5, -280.5, 72.2), (124.5, -256.5, 72.2), (103.5, -256.5, 78.2), (95.0, -252.0, 76.0))),
    ('DPS', 'DPSOpticalColorSensor', 'DPSOpticalColorSensor', '', ((106.8, -295.2, 81.5), (109.5, -292.5, 78.2), (109.5, -277.5, 72.2), (97.5, -259.5, 72.2), (95.0, -252.0, 76.0))),
    ('DPS', 'DPSOpticalColorSensor_b', 'DPSOpticalColorSensor', '', ((107.0, -295.8, 81.4), (109.5, -295.5, 78.2), (109.5, -274.5, 72.2), (97.5, -259.5, 72.2), (95.0, -252.0, 76.0))),
    ('DPS', 'DPSPhotoTransistor', 'DPSPhotoTransistor', '', ((88.5, -318.0, 96.5), (88.5, -313.5, 93.2), (88.5, -304.5, 87.2), (85.5, -286.5, 87.2), (88.5, -280.5, 87.2), (91.5, -277.5, 81.2), (91.5, -262.5, 72.2), (91.5, -259.5, 72.2), (95.0, -252.0, 76.0))),
    ('DPS', 'DPSPhotoTransistor_b', 'DPSPhotoTransistor', '', ((88.5, -318.3, 96.2), (88.5, -316.5, 93.2), (88.5, -301.5, 90.2), (85.5, -286.5, 90.2), (91.5, -280.5, 87.2), (91.5, -265.5, 72.2), (91.5, -259.5, 72.2), (95.0, -252.0, 76.0))),
    ('DPS', 'DPSPhotoTransistor', 'DPSPhotoTransistor.001', '', ((259.7, -313.8, 143.5), (259.5, -313.5, 138.2), (244.5, -310.5, 117.2), (238.5, -307.5, 114.2), (223.5, -307.5, 99.2), (220.5, -310.5, 99.2), (217.5, -310.5, 96.2), (214.5, -307.5, 96.2), (208.5, -301.5, 96.2), (148.5, -301.5, 72.2), (106.5, -259.5, 72.2), (103.5, -256.5, 75.2), (95.0, -252.0, 76.0))),
    ('DPS', 'DPSPhotoTransistor_b', 'DPSPhotoTransistor.001', '', ((259.7, -313.8, 143.5), (259.5, -313.5, 138.2), (241.5, -310.5, 117.2), (235.5, -307.5, 114.2), (214.5, -310.5, 96.2), (205.5, -301.5, 96.2), (148.5, -301.5, 75.2), (145.5, -295.5, 72.2), (106.5, -256.5, 72.2), (103.5, -256.5, 75.2), (95.0, -252.0, 76.0))),
    ('HBW', 'HBWConveyorLightBarriersLEDEnd', 'HBWConveyorLightBarriersLEDEnd', '', ((-149.5, -121.5, 177.2), (-151.5, -121.5, 174.2), (-151.5, -121.5, 75.2), (-151.5, -118.5, 72.2), (-160.5, -79.5, 72.2), (-168.0, -76.0, 76.0))),
    ('HBW', 'HBWConveyorLightBarriersLEDStart', 'HBWConveyorLightBarriersLEDStart', '', ((-254.3, -138.6, 177.5), (-256.5, -142.5, 174.2), (-256.5, -142.5, 105.2), (-256.5, -145.5, 75.2), (-259.5, -145.5, 72.2), (-274.5, -145.5, 72.2), (-282.0, -150.0, 76.0))),
    ('HBW', 'HBWConveyorMiniMotor', 'HBWConveyorMiniMotor', '', ((-194.0, -204.9, 108.6), (-193.5, -205.5, 111.2), (-199.5, -196.5, 111.2), (-211.5, -196.5, 99.2), (-211.5, -190.5, 90.2), (-217.5, -190.5, 78.2), (-220.5, -190.5, 75.2), (-235.5, -178.5, 72.2), (-274.5, -154.5, 72.2), (-282.0, -150.0, 76.0))),
    ('HBW', 'HBWConveyorMiniMotor_b', 'HBWConveyorMiniMotor', '', ((-193.9, -205.7, 107.5), (-193.5, -208.5, 108.2), (-208.5, -208.5, 108.2), (-211.5, -205.5, 102.2), (-211.5, -199.5, 99.2), (-211.5, -193.5, 93.2), (-217.5, -193.5, 78.2), (-220.5, -193.5, 75.2), (-235.5, -181.5, 72.2), (-274.5, -154.5, 72.2), (-282.0, -150.0, 76.0))),
    ('HBW', 'HBWConveyorOpticalColorSensor', 'HBWConveyorOpticalColorSensor', '', ((-194.3, -141.1, 169.5), (-196.5, -142.5, 165.2), (-256.5, -142.5, 102.2), (-256.5, -142.5, 75.2), (-259.5, -142.5, 72.2), (-274.5, -145.5, 72.2), (-282.0, -150.0, 76.0))),
    ('HBW', 'HBWConveyorPhotoTransistorEnd', 'HBWConveyorPhotoTransistorEnd', '', ((-149.4, -202.5, 174.6), (-151.5, -202.5, 171.2), (-151.5, -202.5, 126.2), (-151.5, -157.5, 81.2), (-151.5, -133.5, 78.2), (-151.5, -127.5, 72.2), (-160.5, -79.5, 72.2), (-168.0, -76.0, 76.0))),
    ('HBW', 'HBWConveyorPhotoTransistorStart', 'HBWConveyorPhotoTransistorStart', '', ((-254.4, -202.5, 174.6), (-256.5, -202.5, 171.2), (-259.5, -199.5, 102.2), (-259.5, -181.5, 81.2), (-256.5, -181.5, 78.2), (-256.5, -181.5, 75.2), (-256.5, -178.5, 72.2), (-277.5, -157.5, 72.2), (-282.0, -150.0, 76.0))),
    ('HBW', 'HBWCraneEncoderMotor', 'HBWCraneEncoderMotor', '', ((-328.2, 226.5, 89.5), (-325.5, 226.5, 84.2), (-310.5, 226.5, 72.2), (-286.5, 226.5, 72.2), (-259.5, 244.5, 72.2), (-252.0, 250.0, 73.0))),
    ('HBW', 'HBWCraneEncoderMotor_b', 'HBWCraneEncoderMotor', '', ((-328.0, 226.5, 89.7), (-325.5, 226.5, 87.2), (-313.5, 226.5, 78.2), (-310.5, 223.5, 75.2), (-307.5, 223.5, 72.2), (-280.5, 229.5, 72.2), (-259.5, 244.5, 72.2), (-252.0, 250.0, 73.0))),
    ('HBW', 'HBWEnvironmentalSensor', 'HBWEnvironmentalSensor', '', ((-211.5, -247.8, 129.4), (-211.5, -247.5, 123.2), (-211.5, -247.5, 75.2), (-211.5, -244.5, 72.2), (-277.5, -178.5, 72.2), (-277.5, -157.5, 72.2), (-282.0, -150.0, 76.0))),
    ('HBW', 'HBWMiniSwitch', 'HBWMiniSwitch', '', ((-337.2, -244.9, 92.3), (-334.5, -241.5, 90.2), (-316.5, -241.5, 72.2), (-289.5, -235.5, 72.2), (-286.5, -232.5, 72.2), (-286.5, -157.5, 72.2), (-282.0, -150.0, 76.0))),
    ('HBW', 'HBWPhotoResistor', 'HBWPhotoResistor', '', ((-208.5, -249.0, 157.1), (-208.5, -244.5, 153.2), (-208.5, -247.5, 96.2), (-211.5, -247.5, 72.2), (-280.5, -175.5, 72.2), (-280.5, -157.5, 72.2), (-282.0, -150.0, 76.0))),
    ('MPO', 'MPOBlinker', 'MPOBlinker', '', ((61.8, 178.5, 182.0), (64.5, 178.5, 186.2), (79.5, 178.5, 201.2), (112.5, 193.5, 201.2), (130.5, 193.5, 186.2), (139.5, 193.5, 177.2), (148.5, 193.5, 123.2), (148.5, 229.5, 84.2), (154.0, 230.0, 76.0))),
    ('MPO', 'MPOConveyorLightBarriersLED', 'MPOConveyorLightBarriersLED', '', ((379.5, 129.9, 114.8), (379.5, 133.5, 111.2), (379.5, 133.5, 96.2), (355.5, 133.5, 72.2), (274.5, 196.5, 72.2), (250.5, 205.5, 72.2), (211.5, 241.5, 72.2), (204.0, 246.0, 76.0))),
    ('MPO', 'MPOConveyorMiniMotor', 'MPOConveyorMiniMotor', '', ((350.8, 253.5, 86.7), (349.5, 253.5, 81.2), (337.5, 253.5, 81.2), (307.5, 253.5, 72.2), (253.5, 253.5, 72.2), (211.5, 250.5, 72.2), (204.0, 246.0, 76.0))),
    ('MPO', 'MPOConveyorMiniMotor_b', 'MPOConveyorMiniMotor', '', ((350.6, 253.5, 86.8), (349.5, 253.5, 84.2), (289.5, 253.5, 84.2), (247.5, 253.5, 72.2), (211.5, 250.5, 72.2), (204.0, 246.0, 76.0))),
    ('MPO', 'MPOConveyorPhotoTransistor', 'MPOConveyorPhotoTransistor', '', ((298.0, 129.8, 114.8), (295.5, 133.5, 111.2), (295.5, 154.5, 108.2), (292.5, 154.5, 105.2), (292.5, 157.5, 102.2), (283.5, 169.5, 99.2), (274.5, 169.5, 90.2), (274.5, 178.5, 81.2), (268.5, 178.5, 75.2), (268.5, 181.5, 72.2), (211.5, 241.5, 72.2), (204.0, 246.0, 76.0))),
    ('MPO', 'MPOCraneMiniSwitchFeeder', 'MPOCraneMiniSwitchFeeder', '', ((282.0, 111.2, 93.2), (280.5, 115.5, 93.2), (280.5, 118.5, 90.2), (280.5, 118.5, 84.2), (271.5, 118.5, 75.2), (271.5, 121.5, 72.2), (205.5, 208.5, 72.2), (205.5, 238.5, 72.2), (204.0, 246.0, 76.0))),
    ('MPO', 'MPOFeederMiniMotor', 'MPOFeederMiniMotor', '', ((301.9, 234.6, 88.1), (298.5, 232.5, 84.2), (289.5, 232.5, 81.2), (271.5, 232.5, 81.2), (253.5, 232.5, 72.2), (211.5, 241.5, 72.2), (204.0, 246.0, 76.0))),
    ('MPO', 'MPOFeederMiniMotor_b', 'MPOFeederMiniMotor', '', ((302.3, 249.7, 86.7), (298.5, 250.5, 84.2), (253.5, 253.5, 78.2), (253.5, 247.5, 72.2), (211.5, 247.5, 72.2), (204.0, 246.0, 76.0))),
    ('MPO', 'MPOFeederMiniSwitchEnd', 'MPOFeederMiniSwitchEnd', '', ((285.2, 155.1, 100.3), (280.5, 157.5, 99.2), (277.5, 160.5, 96.2), (274.5, 178.5, 75.2), (274.5, 181.5, 72.2), (211.5, 241.5, 72.2), (204.0, 246.0, 76.0))),
    ('MPO', 'MPOFeederMiniSwitchSaw', 'MPOFeederMiniSwitchSaw', '', ((250.0, 244.5, 89.9), (253.5, 244.5, 87.2), (253.5, 244.5, 75.2), (250.5, 244.5, 72.2), (211.5, 244.5, 72.2), (204.0, 246.0, 76.0))),
    ('MPO', 'MPOFeederMiniSwitchStart', 'MPOFeederMiniSwitchStart', '', ((270.7, 141.2, 102.2), (268.5, 145.5, 99.2), (268.5, 148.5, 96.2), (265.5, 151.5, 96.2), (253.5, 151.5, 84.2), (250.5, 166.5, 72.2), (229.5, 217.5, 72.2), (229.5, 226.5, 75.2), (220.5, 229.5, 72.2), (211.5, 241.5, 72.2), (204.0, 246.0, 76.0))),
    ('MPO', 'MPOOvenLightBarriersLED', 'MPOOvenLightBarriersLED', '', ((-7.2, 144.9, 137.6), (-10.5, 148.5, 135.2), (-10.5, 157.5, 117.2), (1.5, 157.5, 105.2), (4.5, 166.5, 93.2), (4.5, 172.5, 81.2), (4.5, 175.5, 78.2), (4.5, 178.5, 75.2), (7.5, 178.5, 72.2), (55.5, 196.5, 72.2), (127.5, 199.5, 72.2), (148.5, 220.5, 72.2), (148.5, 223.5, 72.2), (154.0, 230.0, 76.0))),
    ('MPO', 'MPOOvenPhotoTransistor', 'MPOOvenPhotoTransistor', '', ((99.7, 144.8, 137.6), (103.5, 148.5, 135.2), (103.5, 154.5, 126.2), (124.5, 154.5, 105.2), (124.5, 172.5, 87.2), (130.5, 178.5, 84.2), (136.5, 196.5, 72.2), (148.5, 223.5, 72.2), (154.0, 230.0, 76.0))),
    ('MPO', 'MPOOvenTrayMiniMotor', 'MPOOvenTrayMiniMotor', '', ((61.9, 248.7, 75.9), (64.5, 247.5, 72.2), (79.5, 247.5, 72.2), (97.5, 256.5, 72.2), (124.5, 256.5, 72.2), (148.5, 235.5, 72.2), (154.0, 230.0, 76.0))),
    ('MPO', 'MPOOvenTrayMiniMotor_b', 'MPOOvenTrayMiniMotor', '', ((61.8, 264.8, 76.1), (64.5, 268.5, 72.2), (106.5, 265.5, 72.2), (139.5, 244.5, 72.2), (148.5, 235.5, 72.2), (154.0, 230.0, 76.0))),
    ('MPO', 'MPOOvenTrayMiniSwitch', 'MPOOvenTrayMiniSwitch', '', ((84.2, 159.8, 84.8), (88.5, 166.5, 78.2), (88.5, 178.5, 72.2), (109.5, 196.5, 72.2), (133.5, 202.5, 72.2), (148.5, 223.5, 72.2), (154.0, 230.0, 76.0))),
    ('MPO', 'MPOSawMotor', 'MPOSawMotor', '', ((211.9, 263.7, 174.7), (214.5, 262.5, 171.2), (214.5, 262.5, 81.2), (211.5, 262.5, 75.2), (211.5, 259.5, 72.2), (211.5, 250.5, 72.2), (204.0, 246.0, 76.0))),
    ('SLD', 'SLDLightBarriersLEDBlue', 'SLDLightBarriersLEDBlue', '', ((248.0, -292.1, 101.4), (244.5, -289.5, 105.2), (238.5, -283.5, 105.2), (238.5, -226.5, 102.2), (238.5, -196.5, 102.2), (241.5, -151.5, 105.2), (244.5, -145.5, 105.2), (250.5, -139.5, 105.2), (253.5, -139.5, 102.2), (265.5, -127.5, 102.2), (274.5, -127.5, 93.2), (274.5, -121.5, 84.2), (274.5, -121.5, 75.2), (274.5, -118.5, 72.2), (274.5, -115.5, 72.2), (277.0, -108.0, 76.0))),
    ('SLD', 'SLDLightBarriersLEDEntry', 'SLDLightBarriersLEDEntry', '', ((313.0, 83.3, 114.8), (310.5, 79.5, 111.2), (310.5, 76.5, 111.2), (304.5, 70.5, 111.2), (304.5, 61.5, 102.2), (304.5, 61.5, 84.2), (298.5, 61.5, 78.2), (298.5, 61.5, 75.2), (295.5, 61.5, 72.2), (288.0, 59.0, 76.0))),
    ('SLD', 'SLDLightBarriersLEDRed', 'SLDLightBarriersLEDRed', '', ((274.5, -231.5, 96.2), (274.5, -229.5, 96.2), (277.5, -220.5, 96.2), (277.5, -205.5, 96.2), (277.5, -199.5, 102.2), (277.5, -166.5, 102.2), (277.5, -166.5, 99.2), (277.5, -163.5, 96.2), (277.5, -148.5, 96.2), (277.5, -142.5, 102.2), (274.5, -127.5, 102.2), (274.5, -121.5, 96.2), (277.5, -121.5, 75.2), (277.5, -118.5, 72.2), (277.5, -115.5, 72.2), (277.0, -108.0, 76.0))),
    ('SLD', 'SLDLightBarriersLEDSecond', 'SLDLightBarriersLEDSecond', '', ((309.4, -125.3, 115.0), (304.5, -121.5, 111.2), (280.5, -121.5, 75.2), (280.5, -118.5, 72.2), (280.5, -115.5, 72.2), (277.0, -108.0, 76.0))),
    ('SLD', 'SLDLightBarriersLEDWhite', 'SLDLightBarriersLEDWhite', '', ((259.5, -171.5, 90.2), (259.5, -169.5, 90.2), (277.5, -151.5, 93.2), (280.5, -139.5, 102.2), (280.5, -121.5, 102.2), (280.5, -121.5, 75.2), (280.5, -118.5, 72.2), (280.5, -115.5, 72.2), (277.0, -108.0, 76.0))),
    ('SLD', 'SLDMiniMotor', 'SLDMiniMotor', '', ((387.6, 36.7, 75.2), (379.5, 37.5, 72.2), (316.5, 37.5, 72.2), (295.5, 55.5, 72.2), (288.0, 59.0, 76.0))),
    ('SLD', 'SLDMiniMotor_b', 'SLDMiniMotor', '', ((387.6, 34.5, 75.2), (379.5, 34.5, 72.2), (313.5, 37.5, 72.2), (295.5, 55.5, 72.2), (288.0, 59.0, 76.0))),
    ('SLD', 'SLDMiniSwitch', 'SLDMiniSwitch', '', ((305.8, 53.8, 75.2), (301.5, 52.5, 72.2), (295.5, 55.5, 72.2), (288.0, 59.0, 76.0))),
    ('SLD', 'SLDOpticalColorSensor', 'SLDOpticalColorSensor', '', ((328.0, -20.0, 163.8), (325.5, -16.5, 165.2), (313.5, -4.5, 165.2), (310.5, 1.5, 156.2), (310.5, 28.5, 129.2), (313.5, 28.5, 123.2), (313.5, 31.5, 120.2), (313.5, 46.5, 114.2), (313.5, 52.5, 108.2), (304.5, 52.5, 84.2), (298.5, 52.5, 78.2), (298.5, 55.5, 75.2), (295.5, 55.5, 72.2), (288.0, 59.0, 76.0))),
    ('SLD', 'SLDPhotoTransistorBlue', 'SLDPhotoTransistorBlue', '', ((248.0, -238.8, 101.3), (244.5, -235.5, 105.2), (238.5, -196.5, 105.2), (238.5, -193.5, 102.2), (241.5, -145.5, 105.2), (262.5, -127.5, 102.2), (265.5, -121.5, 99.2), (265.5, -121.5, 90.2), (274.5, -121.5, 75.2), (274.5, -118.5, 72.2), (274.5, -115.5, 72.2), (277.0, -108.0, 76.0))),
    ('SLD', 'SLDPhotoTransistorEntry', 'SLDPhotoTransistorEntry', '', ((379.1, 88.5, 114.4), (379.5, 88.5, 111.2), (379.5, 88.5, 96.2), (325.5, 88.5, 84.2), (313.5, 88.5, 72.2), (313.5, 79.5, 72.2), (307.5, 73.5, 72.2), (298.5, 73.5, 72.2), (292.5, 64.5, 72.2), (288.0, 59.0, 76.0))),
    ('SLD', 'SLDPhotoTransistorRed', 'SLDPhotoTransistorRed', '', ((262.9, -178.7, 101.0), (259.5, -175.5, 102.2), (238.5, -175.5, 102.2), (241.5, -142.5, 105.2), (262.5, -124.5, 102.2), (265.5, -118.5, 99.2), (265.5, -121.5, 87.2), (274.5, -121.5, 75.2), (274.5, -118.5, 72.2), (274.5, -115.5, 72.2), (277.0, -108.0, 76.0))),
    ('SLD', 'SLDPhotoTransistorSecond', 'SLDPhotoTransistorSecond', '', ((379.5, -125.1, 114.7), (379.5, -121.5, 111.2), (379.5, -121.5, 96.2), (337.5, -121.5, 99.2), (328.5, -121.5, 96.2), (307.5, -121.5, 96.2), (286.5, -121.5, 75.2), (286.5, -118.5, 72.2), (283.5, -112.5, 72.2), (277.0, -108.0, 76.0))),
    ('SLD', 'SLDPhotoTransistorWhite', 'SLDPhotoTransistorWhite', '', ((264.1, -121.5, 84.6), (265.5, -121.5, 81.2), (271.5, -121.5, 75.2), (271.5, -118.5, 72.2), (274.5, -115.5, 72.2), (277.0, -108.0, 76.0))),
    ('VGR', 'VGREncoderMotor', 'VGREncoderMotor', '', ((9.6, -58.6, 77.5), (7.5, -58.5, 75.2), (4.5, -58.5, 72.2), (-7.5, -58.5, 72.2), (-7.5, -55.5, 72.2), (-12.0, -50.0, 76.0))),
    ('VGR', 'VGREncoderMotor_b', 'VGREncoderMotor', '', ((9.3, -67.6, 77.6), (4.5, -67.5, 75.2), (-1.5, -64.5, 72.2), (-7.5, -55.5, 72.2), (-12.0, -50.0, 76.0))),
    ('VGR', 'VGRMiniSwitchRotor', 'VGRMiniSwitchRotor', '', ((12.2, -67.9, 110.1), (10.5, -67.5, 111.2), (7.5, -67.5, 108.2), (4.5, -67.5, 87.2), (-7.5, -67.5, 75.2), (-7.5, -64.5, 72.2), (-10.5, -58.5, 72.2), (-12.0, -50.0, 76.0))),
    ('VGR', 'VGRMiniSwitchRotor_b', 'VGRMiniSwitchRotor', '', ((15.1, -76.5, 110.6), (10.5, -76.5, 108.2), (7.5, -73.5, 105.2), (4.5, -70.5, 87.2), (1.5, -70.5, 84.2), (-1.5, -67.5, 78.2), (-4.5, -67.5, 75.2), (-4.5, -64.5, 72.2), (-10.5, -58.5, 72.2), (-12.0, -50.0, 76.0))),
)

WIRE_COLOURS = ("wire_orange", "wire_yellow", "wire_green", "wire_blue", "wire_red", "wire_white")
PLUG_COLOURS = ("ft_green", "ft_red")


def wire_routes() -> list[Route]:
    """Colours, pairs and ties are seeded: two builds give the same wires."""
    chance = random.Random(24)
    routes = []
    for number, (station, part, _, rides, points) in enumerate(WIRES):
        pair = chance.random() < 0.65
        first, second = chance.sample(WIRE_COLOURS, 2)
        # A tie where a wire comes down a frame by more than 40 mm, a third of the way down.
        drop = max(point[2] for point in points) - min(point[2] for point in points)
        routes.append(
            Route(
                f"wire_{station}_{part}_{number + 1:03d}",
                "pair" if pair else "wire",
                WIRE_RADIUS,
                (first, second) if pair else first,
                list(points),
                plugs=(PLUG_COLOURS[number % 2], None),
                ties=(0.3,) if drop > 40.0 else (),
                rides=rides,
            )
        )
    return routes


def routes() -> list[Route]:
    """Every route, in the order they are laid: the warehouse's grey cable lies lowest, the colour cables
    start under the other grey cables."""
    grey = grey_routes()
    return grey[:1] + rainbow_routes() + grey[1:] + wire_routes()


def layout(draw_into: bpy.types.Object | None = None) -> list[tuple[Route, list[Vector]]]:
    """Centre lines of every route as built (cables rest on the ones before); draws them when given a parent."""
    _bed.clear()
    _surface_cache.clear()
    found = []
    holders: dict[str, bpy.types.Object] = {}
    if draw_into is not None:
        holders = {name: kit.group(f"CABLES_{name}", draw_into, FROM_PHOTOS) for name in ("RIBBONS", "WIRES")}
        _rack_ties(holders["RIBBONS"])
    for route in routes():
        if route.kind == "ribbon":
            line = draw_ribbon(route, holders["RIBBONS"]) if draw_into is not None else lay_ribbon(route)
        elif draw_into is None:
            line = wire_line(route)
        else:
            if route.rides and route.rides not in holders:
                holders[route.rides] = kit.group(f"CABLES_ON_{route.rides}", draw_into, FROM_PHOTOS + "; moves with the joint " + route.rides)
            line = draw_wire(route, holders[route.rides or "WIRES"])
        found.append((route, line))
    # A wire on a moving part hangs on the joint node of joints.py, so that it moves with the axis. Without
    # the stations (build.py --no-cad) there is no such node and it stays where it is.
    for name, holder in holders.items():
        joint = bpy.data.objects.get(name)
        if joint is not None and name not in ("RIBBONS", "WIRES"):
            kit.adopt(holder, joint)
    return found


def build(factory: bpy.types.Object) -> None:
    cables = kit.group("CABLES", factory, FROM_PHOTOS + "; routes are examples, not a wiring plan")
    layout(cables)
