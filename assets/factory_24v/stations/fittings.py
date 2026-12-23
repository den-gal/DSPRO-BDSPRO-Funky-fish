"""What more than one station has and the CAD lacks or draws otherwise: the light of the lamps, the screws of the base plates,
suction cups, gears, belts.

Every light barrier is on in photos 1 to 3. Lamp and sensor each sit behind a black cap with a hole of 6 mm. In the hole of the
lamp stands a small white spot in blue light; the front of the cap opposite, the same black plastic, looks silver in that light.
"""

import math
from collections.abc import Callable, Iterable, Sequence
from dataclasses import replace

import bpy
import kit
from kit import FROM_PHOTOS, MM
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

from stations.cad import Cad, Part

CAP = "torlichtkappe"
# The front of a cap in the frame of its CAD mesh, which looks along Z: middle, half of its side, hole; mm.
CAP_FRONT, CAP_HALF, CAP_HOLE = Vector((-12.5, -7.5, 11.5)), 7.5, 3.0
# Photo 1, lamps of both belts, +-0.4: the spot fills half of the hole, and because the diode stands behind the front of the cap, one
# sees it in the upper half of the hole from above. (radius, how far behind the front)
LIGHT, LIGHT_DEPTH, RIM = 1.9, 1.2, 2.4
# Light also leaves between cap and holder, seen on the side with the print (photo 3, DPS: 1 mm wide, 9 long).
LEAK_Z, LEAK_WIDTH = 1.0, 0.9
# Heads of the screws that hold a base plate (photos 1 and 3): M3 with a cross.
PLATE_TOP, SCREW_RADIUS = 70.6, 2.8
# Suction cup: a bellows of cream silicone with one fold above the lip (photo 3, gripper robot, +-0.4). (height, radius)
CUP, CUP_COLOUR = "sauger", "silicone_cup"
CUP_PROFILE = (
    *((2.4, 2.0), (0.0, 5.6), (0.0, 5.9), (0.7, 5.8), (2.7, 4.7), (3.6, 5.2), (4.6, 6.0), (5.4, 6.1), (6.4, 5.5), (7.3, 4.9)),
    *((8.4, 5.3), (15.7, 5.3)),
)
# Gear with 20 teeth of module 1.5. The CAD gives it the thin points of a chain wheel; the teeth of ours are wide, with round tips and
# narrow gaps (photo 1, gripper robot). Half a tooth from its middle: (share of the pitch, radius), mm. The side with the ring
# shaped hollow is the upper one in the frame of the CAD mesh.
GEAR, GEAR_TEETH = "137677_Rastkettenrad20Z", 20
GEAR_TOOTH = ((0.09, 16.5), (0.17, 16.1), (0.25, 15.0), (0.40, 13.2))
GEAR_HOLLOW, GEAR_BORE = (12.0, 3.5, 4.0), 2.0  # outer and inner radius, depth
# Cover of a link of the belts. The CAD draws three low ridges on it; ours has a flat top with two grooves and slants on all four
# sides (photo 3: the one on the front drum of the sorting line, seen square on, 0.32 mm per pixel; +-0.2). Half of its
# profile along the belt from the middle: (place, height), mm; how far the slant runs in at its two ends.
COVER = "31762_raupenbelag"
COVER_PROFILE = ((0.6, 4.5), (0.72, 3.8), (1.23, 3.8), (1.35, 4.5), (2.55, 4.5), (4.5, 2.9), (4.5, 0.0))
COVER_ENDS, COVER_SLANT = (-29.5, 0.0), 2.4


def _cap(cad: Cad, node: str) -> Part:
    return next(part for part in cad.parts if part.node == node and CAP in part.article)


def _put(name: str, node: str, part: Part, points: Sequence[Vector], faces: Sequence[Sequence[int]], colour: str) -> None:
    """A small mesh below a node, its points in mm in the frame of a CAD mesh."""
    obj = bpy.data.objects[node]
    station = obj
    while station.parent is not None:
        station = station.parent
    place = obj.matrix_world.inverted() @ station.matrix_world @ part.matrix
    unit = part.matrix.median_scale / MM
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([place @ (point / unit) for point in points], [], faces)
    kit.add(name, obj, mesh, colour)["source"] = FROM_PHOTOS


def _circle(radius: float, z: float, sides: int = 24) -> list[Vector]:
    turns = (2.0 * math.pi * side / sides for side in range(sides))
    return [CAP_FRONT + Vector((radius * math.cos(turn), radius * math.sin(turn), z)) for turn in turns]


def _ring(one: int, other: int, sides: int = 24) -> list[tuple[int, int, int, int]]:
    """Faces between two circles whose points begin at one (inside) and other (outside)."""
    return [(one + side, other + side, other + (side + 1) % sides, one + (side + 1) % sides) for side in range(sides)]


def lamps(cad: Cad, names: dict[str, str], rim: float = RIM) -> None:
    """Light in the caps of lamps: node of the CAD -> name of the light. Call after cad.station(). rim: radius to which it is still
    nearly white; 0: no blue light round it."""
    for node, name in names.items():
        cap = _cap(cad, node)
        if rim:
            _put(f"{name}_mirror", node, cap, [*_circle(LIGHT, -LIGHT_DEPTH), *_circle(rim, -LIGHT_DEPTH)], _ring(0, 24), "lamp_mirror")
            hole = [*_circle(rim, -LIGHT_DEPTH), *_circle(CAP_HOLE, -LIGHT_DEPTH), *_circle(CAP_HOLE, 0.0)]
            _put(f"{name}_glow", node, cap, hole, [*_ring(0, 24), *_ring(24, 48)], "lamp_glow")
        spot = [*_circle(LIGHT, -LIGHT_DEPTH), CAP_FRONT + Vector((0.0, 0.0, 0.6 - LIGHT_DEPTH))]
        _put(f"{name}_light", node, cap, spot, [(side, (side + 1) % 24, 24) for side in range(24)], "led_white")


def leak(cad: Cad, node: str, name: str, side: Vector, length: float, up: float) -> None:
    """The line of light on one side of a lamp; side: the way that side looks in the factory. up: how far above its middle."""
    cap = _cap(cad, node)
    into = cap.matrix.to_3x3().normalized().inverted()
    out, rise = into @ side, into @ Vector((0.0, 0.0, 1.0))
    # The nearest of the axes of the cap, which can stand at an angle.
    out = Vector(tuple(round(value) for value in out)).normalized()
    rise = (rise - rise.dot(out) * out - Vector((0.0, 0.0, rise.z))).normalized()
    middle = Vector((CAP_FRONT.x, CAP_FRONT.y, LEAK_Z)) + (CAP_HALF + 0.05) * out + up * rise
    along = Vector((0.0, 0.0, LEAK_WIDTH / 2))
    points = [middle + a * length / 2 * rise + b * along for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    face = (0, 1, 2, 3) if (points[1] - points[0]).cross(points[2] - points[1]).dot(out) > 0 else (3, 2, 1, 0)
    _put(name, node, cap, points, [face], "led_leak")


def lit_caps(cad: Cad, nodes: Iterable[str]) -> None:
    """The front of the caps that a lamp shines at."""
    for node in nodes:
        square = []
        for corner in _circle(1.0, 0.0):
            way = corner - CAP_FRONT
            square.append(CAP_FRONT + way * (CAP_HALF - 0.35) / max(abs(way.x), abs(way.y)) + Vector((0.0, 0.0, 0.03)))
        _put(f"{node.replace('.', '_')}_lit", node, _cap(cad, node), [*_circle(CAP_HOLE, 0.03), *square], _ring(0, 24), "lamp_lit_cap")


def screws(station: bpy.types.Object, places: Iterable[tuple[float, float]]) -> None:
    for index, (x, y) in enumerate(places):
        name = f"{station.name}Screw{index + 1}"
        head = kit.group(name, station, FROM_PHOTOS, (x, y, PLATE_TOP), turn_deg=20.0)
        kit.cylinder(f"{name}_rim", head, (0.0, 0.0, 0.0), (0.0, 0.0, 0.9), SCREW_RADIUS, "plc_screw", segments=20)
        kit.cylinder(f"{name}_top", head, (0.0, 0.0, 0.9), (0.0, 0.0, 1.4), 0.75 * SCREW_RADIUS, "plc_screw", segments=20)
        kit.boxes(f"{name}_cross", head, [((-1.3, -0.25, 1.4), (1.3, 0.25, 1.42)), ((-0.25, -1.3, 1.4), (0.25, 1.3, 1.42))], "print_black")


def turned(part: Part, profile: Sequence[tuple[float, float]], sides: int = 32) -> Part:
    """The part as a body of revolution about its longest or, if flat, its shortest axis: (way along it from the low end, radius), mm."""
    unit = part.matrix.median_scale / MM
    corners = [vertex.co * unit for vertex in part.mesh.vertices]
    low, high = (Vector(tuple(pick(corner[axis] for corner in corners) for axis in range(3))) for pick in (min, max))
    size = high - low
    # The one side that differs from the two others.
    axis = max(range(3), key=lambda index: min(abs(size[index] - size[other]) for other in range(3) if other != index))
    first, second = (axis + 1) % 3, (axis + 2) % 3
    points, faces = [], []
    for along, radius in profile:
        for side in range(sides):
            angle, point = 2.0 * math.pi * side / sides, (low + high) / 2
            point[axis] = low[axis] + along
            point[first] += radius * math.cos(angle)
            point[second] += radius * math.sin(angle)
            points.append(point / unit)
    for step in range(len(profile) - 1):
        faces += [(step * sides + a, step * sides + b, (step + 1) * sides + b, (step + 1) * sides + a) for a, b in ((side, (side + 1) % sides) for side in range(sides))]
    faces += [tuple(range(sides))[::-1], tuple(range((len(profile) - 1) * sides, len(profile) * sides))]
    mesh = bpy.data.meshes.new(f"{part.name}_turned")
    mesh.from_pydata(points, [], faces)
    mesh.materials.append(part.mesh.materials[0])
    mesh.use_fake_user = True
    return replace(part, mesh=mesh)


def _shared(part: Part, name: str, draw: Callable[[Part, float], tuple[list[Vector], list[Sequence[int]]]]) -> Part:
    """The part with another mesh, drawn once for all parts of one CAD mesh: draw(part, mm per unit) gives points in mm in its frame."""
    if part.mesh.name.endswith(f"_{name}"):
        return part
    key = f"{part.mesh.name}_{name}"
    mesh = bpy.data.meshes.get(key)
    if mesh is None:
        unit = part.matrix.median_scale / MM
        points, faces = draw(part, unit)
        mesh = bpy.data.meshes.new(key)
        mesh.from_pydata([point / unit for point in points], [], faces)
        mesh.materials.append(part.mesh.materials[0])
        mesh.use_fake_user = True
    return replace(part, mesh=mesh)


def _gear(part: Part, unit: float) -> tuple[list[Vector], list[Sequence[int]]]:
    corners = [vertex.co * unit for vertex in part.mesh.vertices]
    low, high = min(corner.z for corner in corners), max(corner.z for corner in corners)
    pitch = 2.0 * math.pi / GEAR_TEETH
    # The teeth stay where the CAD has them, so that two wheels still mesh.
    tips = [corner for corner in corners if corner.xy.length > 16.0]
    phase = math.atan2(*(sum(turn(GEAR_TEETH * math.atan2(tip.y, tip.x)) for tip in tips) for turn in (math.sin, math.cos))) / GEAR_TEETH
    tooth = [(-share, radius) for share, radius in reversed(GEAR_TOOTH)] + list(GEAR_TOOTH)
    points: list[Vector] = []
    faces: list[Sequence[int]] = []

    def loop(outline: Iterable[tuple[float, float]], z: float) -> range:
        first = len(points)
        points.extend(Vector((radius * math.cos(angle), radius * math.sin(angle), z)) for angle, radius in outline)
        return range(first, len(points))

    def circle(radius: float, z: float, sides: int) -> range:
        return loop([(2.0 * math.pi * side / sides, radius) for side in range(sides)], z)

    def wall(lower: range, upper: range, outwards: bool = True) -> None:
        count = len(lower)
        for here, there in ((side, (side + 1) % count) for side in range(count)):
            face = (lower[here], lower[there], upper[there], upper[here])
            faces.append(face if outwards else face[::-1])

    def flat(outer: range, inner: range, up: bool) -> None:
        corner = [*outer, *inner]
        for triangle in tessellate_polygon([[points[index] for index in outer], [points[index] for index in inner]]):
            face = tuple(corner[index] for index in triangle)
            normal = (points[face[1]] - points[face[0]]).cross(points[face[2]] - points[face[0]])
            faces.append(face if (normal.z > 0.0) == up else face[::-1])

    outline = [(phase + (number + share) * pitch, radius) for number in range(GEAR_TEETH) for share, radius in tooth]
    outer, inner, depth = GEAR_HOLLOW
    below, above = loop(outline, low), loop(outline, high)
    bore_low, bore_high = circle(GEAR_BORE, low, 12), circle(GEAR_BORE, high, 12)
    rim_high, rim_low = circle(outer, high, 40), circle(outer, high - depth, 40)
    hub_high, hub_low = circle(inner, high, 20), circle(inner, high - depth, 20)
    wall(below, above)
    wall(bore_low, bore_high, outwards=False)
    wall(rim_low, rim_high, outwards=False)
    wall(hub_low, hub_high)
    flat(below, bore_low, up=False)
    flat(above, rim_high, up=True)
    flat(rim_low, hub_low, up=True)
    flat(hub_high, bore_high, up=True)
    return points, faces


def _cover(part: Part, unit: float) -> tuple[list[Vector], list[Sequence[int]]]:
    """In the frame of the CAD mesh the belt runs along X, and Z points away from the link. The clips below stay as they are."""
    corners = [vertex.co * unit for vertex in part.mesh.vertices]
    clips = [tuple(face.vertices) for face in part.mesh.polygons if min(corners[index].z for index in face.vertices) < -0.01]
    used = sorted({index for face in clips for index in face})
    place = {index: number for number, index in enumerate(used)}
    points, faces = [corners[index] for index in used], [tuple(place[index] for index in face) for face in clips]
    profile = [(-x, z) for x, z in reversed(COVER_PROFILE)] + list(COVER_PROFILE)
    (_, edge), (_, top) = COVER_PROFILE[-2], COVER_PROFILE[-3]
    ends = []
    for end, into in ((COVER_ENDS[0], 1.0), (COVER_ENDS[1], -1.0)):
        ends.append(range(len(points), len(points) + len(profile)))
        points += [Vector((x, end + into * COVER_SLANT * max(0.0, z - edge) / (top - edge), z)) for x, z in profile]
    first, second = ends
    count = len(profile)
    faces += [(first[here], first[(here + 1) % count], second[(here + 1) % count], second[here]) for here in range(count)]
    # At each end the upright part and the slant above it.
    for end, turn in ((first, -1), (second, 1)):
        faces += [(end[0], end[1], end[-2], end[-1])[::turn], tuple(end[1:-1])[::turn]]
    return points, faces


def redrawn(part: Part) -> Part:
    """The part in the shape that ours has, if the CAD draws another one. Every station may ask for all parts of the CAD."""
    if part.article.startswith(CUP) and not part.mesh.name.endswith("_turned"):
        return turned(part, CUP_PROFILE)
    if part.article.startswith(GEAR):
        return _shared(part, "gear", _gear)
    if part.article.startswith(COVER):
        return _shared(part, "cover", _cover)
    return part


def quarter(part: Part, axis: str, at: Vector | None = None) -> Matrix:
    """A quarter turn about the middle of the part, which then lies at another place if one is given."""
    return Matrix.Translation((at or part.middle) * MM) @ Matrix.Rotation(math.pi / 2, 4, axis) @ Matrix.Translation(-part.middle * MM)
