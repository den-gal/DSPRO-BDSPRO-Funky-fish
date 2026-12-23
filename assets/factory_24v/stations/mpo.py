"""MPO: the multi-processing station with oven, vacuum crane, turntable, saw and conveyor.

The mechanics are those of the CAD. What stands elsewhere on our factory, because its adapter boards took the
place of the 9 V controllers: the compressor, the saw tower and the valve of the ejector.
"""

import math
from dataclasses import replace

import bmesh
import bpy
import kit
import layout
from kit import MM
from mathutils import Matrix, Vector

from stations import camera_station, fittings
from stations.cad import SPRING, Cad, Part

# Where the rod of the ejector leaves its barrel, and the caps of the two cylinders that lift the oven door, mm.
PUSHER, PUSHER_ROD, PUSHER_AT = "FeederPiston", "FeederPistonRod", (243.0, 184.0, 143.1)
DOOR_ROD, DOOR_AT = "MPOOvenDoorRod", (-6.0, 167.0, 131.0)

# --- Places of our factory --------------------------------------------------------------------------------------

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
# Its motor hangs in a groove along X and is not mirrored but moved. It hangs with its grooved side to the post: the side one
# sees is flat (photos 1 and 3), so it is turned half a turn about its shaft (x, z).
SAW_SLIDES = Matrix.Translation(Vector((layout.MPO_SAW_SHIFT_X, 0.0, 0.0)) * MM)
SAW_MOTOR, SAW_MOTOR_SHAFT = "Importiert1_2282", Vector((231.2, 0.0, 190.6))
SAW_MOTOR_TURNED = SAW_SLIDES @ Matrix.Translation(SAW_MOTOR_SHAFT * MM) @ Matrix.Rotation(math.pi, 4, "Y") @ Matrix.Translation(-SAW_MOTOR_SHAFT * MM)
# The CAD draws the turntable 6.3 degrees past its rest. At rest the platform of ours looks straight to the front: its front left
# corner stands at (224.4, 126.9) in photos 1 and 3, +-0.5, and with the turn at (224.5, 127.0).
TURNTABLE, TURNTABLE_AXIS = ("MPOFeederRotor", "FeederPiston", "FeederPistonRod"), Vector((241.2, 189.1, 0.0))
TURNTABLE_AT_REST = Matrix.Translation(TURNTABLE_AXIS * MM) @ Matrix.Rotation(math.radians(6.34), 4, "Z") @ Matrix.Translation(-TURNTABLE_AXIS * MM)
# A white disc in the middle of the platform (photos 1 and 3, +-0.7): (middle, radius), mm.
PLATFORM_DISC, PLATFORM_DISC_RADIUS = (241.2, 135.6, 130.05), 7.2
# The chute over the belt stands one half brick higher (photos 1 and 3: both ends, +-1), so another red brick lies below its feet on
# both sides. The puck slides through behind a red wall: it stands behind the plates and ends at the slanted roof (photo 3).
CHUTE, CHUTE_FROM_Y = "MPOConveyorRoof", 173.0
CHUTE_KEPT = ("Importiert1_2141", "Importiert1_2401", "Importiert1_2069", "Importiert1_2195", "Importiert1_2314")
CHUTE_UP = Vector((1.2, -2.0, 7.5))
CHUTE_BRICKS, CHUTE_BRICKS_UP = ("Importiert1_2195", "Importiert1_2314"), Vector((0.0, 0.0, 7.5))
CHUTE_FOOT = (316.2, 174.0, 115.6), (331.2, 204.0, 123.1)
CHUTE_WALL, CHUTE_WALL_Y = ((316.4, 131.0), (372.0, 131.0), (372.0, 136.0), (316.4, 150.8)), (172.0, 175.0)
# The lamp across the belt from the yellow sensor (photos 1 and 3, +-0.7).
LAMP, LAMP_SHIFT = "MPOConveyorLightBarriersLED", Vector((2.6, 1.2, 0.0))
# The clamp of the crane on its rail: between its two red ears sits a sleeve half as long as in the CAD, and no bush on the rail
# beside it (photo 3).
RAIL_SLEEVE, RAIL_BUSH = "Importiert1_2237", "Importiert1_2046"
VALVE_PLATE = Matrix.Translation(Vector((0.0, layout.MPO_VALVE_PLATE, 0.0)) * MM)
# The mast of the crane leans to the back, away from the rail: rods 7.5 mm at z 277, front plate 2.3 mm at z 187
# (photos 1 and 3). The foot, below the pivot, stands as in the CAD.
LEAN_DEG, LEAN_PIVOT = -2.9, Vector((0.0, 106.6, 130.0))
LEAN = Matrix.Translation(LEAN_PIVOT * MM) @ Matrix.Rotation(math.radians(LEAN_DEG), 4, "X") @ Matrix.Translation(-LEAN_PIVOT * MM)
# The elbow on the crane cylinder points up on ours (photos 1 and 2), not along the rail.
ELBOW_AXIS = Vector((171.7, 0.0, 259.8))
ELBOW_UP = Matrix.Translation(ELBOW_AXIS * MM) @ Matrix.Rotation(-math.pi / 2, 4, "Y") @ Matrix.Translation(-ELBOW_AXIS * MM)

TOWER_MIRROR = Matrix.Translation((2 * TOWER_MIRROR_X * MM, 0.0, 0.0)) @ Matrix.Diagonal((-1.0, 1.0, 1.0, 1.0))
# Parts of the tower that hang with the motor, not with the post.
SAW_NODES = ("MPOSaw", "MPOSawMotor", "MPOSawMotorReducingGearBox")
WITH_MOTOR = ("Schnitt-Rotation5_238", "Importiert1_2036", "Importiert1_2064", "Importiert1_1790")
VALVE_HOLDER = ("Importiert1_2289", "Importiert1_2231")
# The elbow of that valve; the nipple of the 24 V valve is further out and higher than that of the CAD (parts/pneumatics.py).
VALVE_ELBOW, VALVE_ELBOW_SHIFT = "Importiert1_2253", Matrix.Translation(Vector((0.0, -1.5, 5.9)) * MM)
CRANE_ELBOW = "Importiert1_1847"
ADAPTER, ROUND_BASE = "35328_schlauchanschluss", "drehkranz_unten"
# Nodes of which all or some parts stand elsewhere; _place() says how.
COMPRESSOR, TOWER, CRANE = "MPOCompressor", "MPOSawStructure", "MPOHorizontalCrane"
CRANE_HEAD = ("MPOVerticalCrane", "MPOVacuumGripper")
# Red racks of the crane and of the oven tray, 60 and 30 mm long. The CAD draws them with 25 coarse teeth of 2.4 mm; ours
# are module 0.5: the pitch measured on photo 3 is 1.57 mm, and 1.54 on the web still DAqP 1:04.
RACKS = ("37351_zahnst", "37457_zahnst")
CRANE_RAIL, OVEN_TRAY = "MPOCraneRail", "MPOOvenTray"
RACK_PITCH, RACK_TOOTH, RACK_HEIGHT = math.pi / 2, 1.1, 4.2
# The sign on the beam of the oven is a white sticker: its edges (x, z) in photo 1, +-0.4, and its print, +-1. The CAD has a plate
# 60 x 15 with sharp corners. The type is that of the other signs (parts/signs.py).
SIGN_LOW, SIGN_HIGH, SIGN_RADIUS = (17.4, 169.8), (74.2, 182.9), 2.0
SIGN_BACK, SIGN_THICKNESS = 157.0, 0.2
SIGN_TEXT, SIGN_TEXT_AT, SIGN_TEXT_WIDTH = "Multi Processing Station", (45.7, 176.7), 53.6
SIGN_CAPITAL, SIGN_BOLD, SIGN_SLANT = 2.7, 0.115, 0.22
LAMPS = {"MPOConveyorLightBarriersLED": "MPOLampConveyor", "MPOOvenLightBarriersLED": "MPOLampOven"}
SENSORS = ("MPOConveyorPhotoTransistor", "MPOOvenPhotoTransistor")


def _matrix(moved: layout.Moved) -> Matrix:
    turn = Matrix.Rotation(moved.quarter_turns * math.pi / 2, 4, "Z")
    return Matrix.Translation(Vector((*moved.now, 0.0)) * MM) @ turn @ Matrix.Translation(-Vector((*moved.axis, 0.0)) * MM)


COMPRESSOR_NOW, VALVE_NOW = _matrix(layout.MPO_COMPRESSOR), _matrix(layout.MPO_VALVE_BLOCK)


def _place(part: Part) -> Matrix | None:
    """How a part of the CAD gets to its place on our factory; None if it is there."""
    if part.node == COMPRESSOR and part.low.x < 5.0:
        return COMPRESSOR_NOW
    if part.name == SAW_MOTOR:
        return SAW_MOTOR_TURNED
    if part.node in SAW_NODES or part.name in WITH_MOTOR:
        return SAW_SLIDES
    if part.node in TURNTABLE:
        return TURNTABLE_AT_REST
    if part.node == CHUTE and part.low.y > CHUTE_FROM_Y and part.name not in CHUTE_KEPT:
        return Matrix.Translation(CHUTE_UP * MM)
    if part.node == LAMP:
        return Matrix.Translation(LAMP_SHIFT * MM)
    if part.name == RAIL_SLEEVE:
        return Matrix.Translation(part.middle * MM) @ Matrix.Diagonal((0.5, 1.0, 1.0, 1.0)) @ Matrix.Translation(-part.middle * MM)
    if part.node == TOWER:
        return TOWER_MIRROR
    if part.name in VALVE_HOLDER:
        return VALVE_NOW
    if part.name == VALVE_ELBOW:
        return VALVE_PLATE @ VALVE_NOW @ VALVE_ELBOW_SHIFT
    if part.name == CRANE_ELBOW:
        return LEAN @ ELBOW_UP
    if part.node in CRANE_HEAD or (part.node == CRANE and part.low.z > 120.0):
        return LEAN
    return None


def _fine_rack(part: Part) -> Part:
    """The same bar with teeth as on ours, on the side away from the bricks it is pinned to."""
    size = part.high - part.low
    along, across = (0, 1) if size.x > size.y else (1, 0)
    up = part.node == CRANE_RAIL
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
    part = fittings.redrawn(part)
    if part.article.startswith(RACKS) and part.node in (CRANE_RAIL, OVEN_TRAY) and part.high.z - part.low.z > 5.0:
        return _fine_rack(part)
    move = _place(part)
    return part if move is None else part.moved(move)


# The clip on the motor of the feeder stands across the ribbon in the CAD; parts/cables.py draws ours. And the red plate before the lamp
# at the end of the belt has no hole (photo 5). It is as thick as the pin of the lamp behind it is long; mm.
RIBBON_CLIP, HOLED_PLATE = "Importiert1_1782", "Schnitt-Linear_austragen1_53"
LAMP_PLATE = ((391.2, 114.0, 100.6), (396.0, 129.0, 130.6))


def _node_of(part: Part) -> str | None:
    if part.name in (RAIL_BUSH, RIBBON_CLIP, HOLED_PLATE):
        return None
    if part.node == PUSHER and part.low.y < 205.0 and not part.article.startswith(SPRING):
        return PUSHER_ROD
    return part.node


def _paint(part: Part, code: str) -> str | None:
    # Hose adapters are white all through (web still sM57 0:45), and both halves of the turntables are black, as at the gripper robot.
    if part.article.startswith(ADAPTER):
        return "ft_white"
    if part.article.startswith(fittings.CUP):
        return fittings.CUP_COLOUR
    return "ft_black" if part.article.startswith(ROUND_BASE) and code == "ff0000" else None


def _sign(station: bpy.types.Object) -> None:
    group = kit.group("MPOOvenSign", station, kit.FROM_PHOTOS, (0.0, SIGN_BACK, 0.0))
    label = kit.prism("MPOOvenSign_label", group, kit.rounded_rectangle(SIGN_LOW, SIGN_HIGH, SIGN_RADIUS), 0.0, SIGN_THICKNESS, "print_white")
    label.rotation_euler = (math.pi / 2, 0.0, 0.0)
    x, z = SIGN_TEXT_AT
    at = (x, -SIGN_THICKNESS - 0.03, z)
    print_ = kit.text("MPOOvenSign_print", group, SIGN_TEXT, at, SIGN_CAPITAL, "print_black", (90.0, 0.0, 0.0), depth=0.05, shear=SIGN_SLANT, bold=SIGN_BOLD)
    # The type of the print is wider than ours.
    along = [vertex.co.x for vertex in print_.data.vertices]
    print_.data.transform(Matrix.Diagonal((SIGN_TEXT_WIDTH * MM / (max(along) - min(along)), 1.0, 1.0, 1.0)))


def build(factory: bpy.types.Object, cad: Cad) -> None:
    cad.must_match(
        names=(*WITH_MOTOR, *VALVE_HOLDER, VALVE_ELBOW, CRANE_ELBOW, SAW_MOTOR, *CHUTE_KEPT, RAIL_SLEEVE, RAIL_BUSH, RIBBON_CLIP, HOLED_PLATE),
        nodes=(PUSHER, COMPRESSOR, TOWER, CRANE, *CRANE_HEAD, *SAW_NODES, CRANE_RAIL, OVEN_TRAY, *TURNTABLE, CHUTE, *LAMPS, *SENSORS),
        articles_with=(ADAPTER, ROUND_BASE, *RACKS),
    )
    bricks = [part.moved(Matrix.Translation(CHUTE_BRICKS_UP * MM), name=f"{part.name}_upper") for part in cad.parts if part.name in CHUTE_BRICKS]
    cad.parts = [*(_placed(part) for part in cad.parts), *bricks]
    rods = {
        PUSHER_ROD: (cad.nodes[PUSHER]["parent"], PUSHER_AT),
        DOOR_ROD: ("MPOOvenDoorModule", DOOR_AT),
    }
    # The camera station stands on the oven, but it is a part of its own.
    station = cad.station("MPO", factory, without=(camera_station.UNIT,), node_of=_node_of, new_nodes=rods, paint=_paint)
    fittings.lamps(cad, LAMPS)
    fittings.lit_caps(cad, SENSORS)
    _sign(station)
    turntable = bpy.data.objects[TURNTABLE[0]]
    x, y, z = turntable.matrix_world.inverted() @ station.matrix_world @ (Vector(PLATFORM_DISC) * MM) / MM
    kit.cylinder("MPOPlatformDisc", turntable, (x, y, z), (x, y, z + 0.2), PLATFORM_DISC_RADIUS, "platform_disc", segments=32)["source"] = kit.FROM_PHOTOS
    kit.box("MPOLampPlate", station, *LAMP_PLATE, "ft_red", bevel=0.4)["source"] = kit.FROM_PHOTOS
    kit.box("MPOChuteFoot", station, *CHUTE_FOOT, "ft_red", bevel=0.5)["source"] = kit.FROM_PHOTOS
    front, back = CHUTE_WALL_Y
    wall = kit.prism("MPOChuteWall", station, CHUTE_WALL, 0.0, back - front, "ft_red_plate")
    wall.location, wall.rotation_euler, wall["source"] = Vector((0.0, back, 0.0)) * MM, (math.pi / 2, 0.0, 0.0), kit.FROM_PHOTOS
    clamp = kit.group("MPORibbonClamp", station, kit.FROM_PHOTOS)
    for index, (low, high, colour) in enumerate(RIBBON_CLAMP):
        kit.box(f"MPORibbonClamp_{index}", clamp, low, high, colour, bevel=0.5)
