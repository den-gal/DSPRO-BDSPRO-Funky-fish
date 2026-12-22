"""MPO: the multi-processing station with oven, vacuum crane, turntable, saw and conveyor.

The mechanics are those of the CAD. What stands elsewhere on our factory, because its adapter boards took the
place of the 9 V controllers: the compressor, the saw tower and the valve of the ejector.
"""

import math
from dataclasses import replace

import bmesh
import bpy
from mathutils import Matrix, Vector

import kit
from kit import MM
from stations import camera_station
from stations.cad import Cad, Part

# Where the rod of the ejector leaves its barrel, and the caps of the two cylinders that lift the oven door, mm.
PUSHER, PUSHER_ROD, PUSHER_AT = "FeederPiston", "FeederPistonRod", (243.0, 184.0, 143.1)
DOOR_ROD, DOOR_AT = "MPOOvenDoorRod", (-6.0, 167.0, 131.0)

# --- Places of our factory --------------------------------------------------------------------------------------

# The CAD has the compressor beside the rack of the oven tray on the side of the warehouse, with the nipple to the
# back. Ours stands on the other side of the rack and turned round: photo 2 shows its back end at x 60 +-3, y 352
# +-3, top 105 +-2; the slots of the plate are 15 mm apart, so x 61.2, y 354.
COMPRESSOR_NOW = Matrix.Translation(Vector((62.4, 618.0, 0.0)) * MM) @ Matrix.Rotation(math.pi, 4, "Z")
# Two red bars on two posts on top of the compressor clamp the ribbon cable of the MPO board between them (photo 2:
# back post at x 66 +-3, y 332 .. 345, top of the upper bar 132 +-2; order of the bricks from the web still austro-tec).
# (low, high, colour); the ribbon passes at z 129.8.
RIBBON_CLAMP = (
    ((66.0, 331.0, 105.6), (81.0, 346.0, 110.6), "ft_red"),
    ((66.0, 331.0, 110.6), (81.0, 346.0, 125.6), "ft_black"),
    ((66.0, 288.0, 105.6), (81.0, 303.0, 110.6), "ft_red"),
    ((66.0, 288.0, 110.6), (81.0, 303.0, 125.6), "ft_black"),
    ((66.0, 263.0, 125.6), (81.0, 349.0, 129.3), "ft_red"),
    ((66.0, 259.0, 130.2), (81.0, 349.0, 134.0), "ft_red"),
)
# The saw tower is built the other way round: its post stands on the side of the conveyor. Triangulated in photos 1
# and 3: red plate x 240 .. 270, y 262 .. 293, post up to x 284. That is the CAD mirrored in this plane.
TOWER_MIRROR_X = 241.2
# Its motor hangs in a groove along X and is not mirrored but moved: saw by 15 +-2, rear block by 17 +-1, motor by
# 19 +-2 mm (photos 1 and 3, video).
SAW_SLIDES = Vector((17.5, 0.0, 0.0))
# The holder of the ejector valve with all that hangs on it stands a quarter turn round, behind the post of the
# saw: photos 1 and 3 show its hose clip at (307.3, 300.7, 98), 2 mm from this. The block turns about its middle.
VALVE_BLOCK = Vector((308.7, 286.5, 0.0))
VALVE_BLOCK_NOW = Vector((293.7, 301.5, 0.0))
VALVE_NOW = Matrix.Translation(VALVE_BLOCK_NOW * MM) @ Matrix.Rotation(math.pi / 2, 4, "Z") @ Matrix.Translation(-VALVE_BLOCK * MM)
# A red plate lies between the block and the valve (web still DAqP 1:04; parts/valves.py draws it).
VALVE_PLATE = Matrix.Translation(Vector((0.0, 3.75, 0.0)) * MM)
# The mast of the crane leans to the back, away from the rail: rods 7.5 mm at z 277, front plate 2.3 mm at z 187
# (photos 1 and 3). The foot, below the pivot, stands as in the CAD.
LEAN_DEG, LEAN_PIVOT = -2.9, Vector((0.0, 106.6, 130.0))
LEAN = Matrix.Translation(LEAN_PIVOT * MM) @ Matrix.Rotation(math.radians(LEAN_DEG), 4, "X") @ Matrix.Translation(-LEAN_PIVOT * MM)
# The elbow on the crane cylinder points up on ours (photos 1 and 2), not along the rail.
ELBOW_AXIS = Vector((171.7, 0.0, 259.8))
ELBOW_UP = Matrix.Translation(ELBOW_AXIS * MM) @ Matrix.Rotation(-math.pi / 2, 4, "Y") @ Matrix.Translation(-ELBOW_AXIS * MM)

TOWER_MIRROR = Matrix.Translation((2 * TOWER_MIRROR_X * MM, 0.0, 0.0)) @ Matrix.Diagonal((-1.0, 1.0, 1.0, 1.0))
# Parts of the tower that hang with the motor, not with the post.
WITH_MOTOR = ("Schnitt-Rotation5_238", "Importiert1_2036", "Importiert1_2064", "Importiert1_1790")
VALVE_HOLDER = ("Importiert1_2289", "Importiert1_2231")
CRANE_ELBOW = "Importiert1_1847"
ADAPTER = "35328_schlauchanschluss"
# Red racks of the crane and of the oven tray, 60 and 30 mm long. The CAD draws them with 25 coarse teeth of 2.4 mm; ours
# are module 0.5: the pitch measured on photo 3 is 1.57 mm, and 1.54 on the web still DAqP 1:04.
RACKS = ("37351_zahnst", "37457_zahnst")
RACK_PITCH, RACK_TOOTH, RACK_HEIGHT = math.pi / 2, 1.1, 4.2


def _place(part: Part) -> Matrix | None:
    """How a part of the CAD gets to its place on our factory; None if it is there."""
    if part.node == "MPOCompressor" and part.low.x < 5.0:
        return COMPRESSOR_NOW
    if part.node in ("MPOSaw", "MPOSawMotor", "MPOSawMotorReducingGearBox") or part.name in WITH_MOTOR:
        return Matrix.Translation(SAW_SLIDES * MM)
    if part.node == "MPOSawStructure":
        return TOWER_MIRROR
    if part.name in VALVE_HOLDER:
        return VALVE_NOW
    if part.node == "MPOFeederCompressorCircuit":
        return VALVE_PLATE @ VALVE_NOW
    if part.name == CRANE_ELBOW:
        return LEAN @ ELBOW_UP
    if part.node in ("MPOVerticalCrane", "MPOVacuumGripper") or (part.node == "MPOHorizontalCrane" and part.low.z > 120.0):
        return LEAN
    return None


def _fine_rack(part: Part) -> Part:
    """The same bar with teeth as on ours, on the side away from the bricks it is pinned to."""
    size = part.high - part.low
    along, across = (0, 1) if size.x > size.y else (1, 0)
    up = part.node == "MPOCraneRail"
    tips = part.high.z if up else part.low.z
    back = tips - RACK_HEIGHT if up else tips + RACK_HEIGHT
    roots = tips - RACK_TOOTH if up else tips + RACK_TOOTH
    outline = [(part.low[along], back)]
    for tooth in range(round(size[along] / RACK_PITCH)):
        start = part.low[along] + tooth * RACK_PITCH
        outline += [(start, roots), (start + 0.3 * RACK_PITCH, tips), (start + 0.6 * RACK_PITCH, tips), (start + 0.9 * RACK_PITCH, roots)]
    outline += [(part.high[along], roots), (part.high[along], back)]
    built = bmesh.new()
    sides = []
    for edge in (part.low[across], part.high[across]):
        corners = []
        for run, z in outline:
            point = [0.0, 0.0, z]
            point[along], point[across] = run, edge
            corners.append(built.verts.new(Vector(point) * MM))
        sides.append(corners)
        built.faces.new(corners)
    for index in range(len(outline)):
        after = (index + 1) % len(outline)
        built.faces.new((sides[0][index], sides[0][after], sides[1][after], sides[1][index]))
    bmesh.ops.recalc_face_normals(built, faces=built.faces)
    mesh = bpy.data.meshes.new(f"{part.name}_fine")
    built.to_mesh(mesh)
    built.free()
    mesh.materials.append(part.mesh.materials[0])
    mesh.use_fake_user = True
    return replace(part, mesh=mesh, matrix=Matrix.Identity(4))


def _placed(part: Part) -> Part:
    if part.article.startswith(RACKS) and part.node in ("MPOCraneRail", "MPOOvenTray") and part.high.z - part.low.z > 5.0:
        return _fine_rack(part)
    move = _place(part)
    if move is None:
        return part
    corners = [
        move @ (Vector(corner) * MM) / MM
        for corner in ((x, y, z) for x in (part.low.x, part.high.x) for y in (part.low.y, part.high.y) for z in (part.low.z, part.high.z))
    ]
    low, high = (Vector(tuple(pick(corner[axis] for corner in corners) for axis in range(3))) for pick in (min, max))
    return replace(part, matrix=move @ part.matrix, low=low, high=high)


def _node_of(part: Part) -> str | None:
    if part.node == PUSHER and part.low.y < 205.0 and not part.article.startswith("132875_feder"):
        return PUSHER_ROD
    return part.node


def _paint(part: Part, code: str) -> str | None:
    # The CAD marks axles, gears, caps and lamp holders as dark grey; on our factory they are black (photos 1 to 3).
    if code == "666666":
        return "ft_black"
    # Hose adapters are white all through (web still sM57 0:45).
    return "ft_white" if part.article.startswith(ADAPTER) else None


def build(factory: bpy.types.Object, cad: Cad) -> None:
    cad.parts = [_placed(part) for part in cad.parts]
    rods = {
        PUSHER_ROD: (cad.nodes[PUSHER]["parent"], PUSHER_AT),
        DOOR_ROD: ("MPOOvenDoorModule", DOOR_AT),
    }
    # The camera station stands on the oven, but it is a part of its own.
    station = cad.station("MPO", factory, without=(camera_station.UNIT,), node_of=_node_of, new_nodes=rods, paint=_paint)
    clamp = kit.group("MPORibbonClamp", station, kit.FROM_PHOTOS)
    for index, (low, high, colour) in enumerate(RIBBON_CLAMP):
        kit.box(f"MPORibbonClamp_{index}", clamp, low, high, colour, bevel=0.5)
