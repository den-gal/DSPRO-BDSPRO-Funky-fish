"""HBW: the high-bay warehouse with its crane and conveyor, the environment sensor (ENV) and the struts between
the plates of the stations (PLATE_LINKS).

The shelves are those of the CAD: matched on photo 2, all 18 supports lie within 1.5 mm of it, the mean of each row
within 0.6 mm. Below is what differs on our factory. t is the travel of the crane, P1 to P3 are photos 1 to 3.
"""

import math

import bpy
import kit
import layout
from kit import FROM_CAD, MM
from mathutils import Matrix, Vector

from stations import fittings
from stations.cad import Cad, Part

SENSOR_POLE = "HBWSensorPole"
STRUTS = "ModulePhysicalLinks"
# Containers and pucks are nodes of their own (parts/workpieces.py).
WORKPIECES = ("container3", "nfc_")
# The four plates of the conveyor roof; parts/detail_hbw.py draws them with their joints.
ROOF_PLATE, ROOF_ABOVE_Z = "38244_Bauplatte15x75", 215.0

# --- Crane -----------------------------------------------------------------------------------------------------

# The head of the mast sits lower on its profiles than in the CAD: post tops, gear and rod ends in P1 and P2
# together give 3.2 mm, the seam between post and head in P2 alone 4.6. The motor below it fits where the CAD has it.
HEAD_SINKS = Vector((0.0, 0.0, -4.0))
HEAD_NODES = ("HBWCraneVerticalArmWormGear", "HBWCraneVerticalDrivenGear", "HBWCraneVerticalMotorGear")
MAST = "HBWCraneVerticalStructure"
HEAD_FROM_Z = 291.0
MAST_RODS = "159576_Metallachse260"
# The posts end at the head, so they are shorter by as much; between the blocks they run from 113.1 to 323.1.
MAST_POST, POST_FOOT, POST_LENGTH = "alu_profil_210", Vector((0.0, 0.0, 113.1)), 210.0
SHORTER_POST = Matrix.Diagonal((1.0, 1.0, 1.0 + HEAD_SINKS.z / POST_LENGTH, 1.0))
# The terminal strip of the lift motor lies across it on ours and not along it (P1): parts/cables.py draws it with its plugs. The claw with
# its sleeve at the foot of the mast is not there (P1, P3).
MOTOR_SOCKETS, FOOT_CLAW = "38216_Lampenstein", ("36819_lagerhulse_16", "31436_Gelenkwurfel_Klaue_14")
# The limit switches of the fork are pushed further through their holders (P2, +-1.5).
ARM_SWITCHES = {
    "HBWCraneArmMiniSwitchRetracted": Vector((0.0, -2.0, -3.5)),
    "HBWCranArmMiniSwitchDeplyed": Vector((0.0, 1.5, -2.5)),
}
# The end block of the arm sits between its two bricks, not on the front one (P2, +-1.5).
ARM_END, ARM_END_SHIFT = "baustein_7_5_96", Vector((0.0, 9.0, 0.0))

# The axle of the worm that moves the arm is silver and ends in its brick (P2); in the CAD it is black and sticks out.
ARM_AXLE, ARM_AXLE_SHIFT = "31063_U-Achse60", Vector((5.5, 0.0, 0.0))
# The two rods of the rail stick out of its end block to the front (tips at y -272.7 +-0.3 in P1 and P2).
RAIL_RODS, RAIL_RODS_SHIFT = ("achse440", "achse440_2"), Vector((0.0, -11.9, 0.0))
# Screws of the base plate (P3, +-3; the two beside the cables P1, one of them also in P3).
SCREWS = ((-366.0, 98.4), (-156.1, 146.2), (-157.4, 93.6), (-365.9, -47.8), (-365.7, -98.1))

# --- Conveyor --------------------------------------------------------------------------------------------------

# The belt runs over two wheels side by side, 22 mm wide each, dull and with fine grooves of two depths (P2, +-0.5).
# (middle along the wheel, width, depth)
WHEEL, WHEEL_WIDTH, WHEEL_RADIUS = "felge", 22.3, 16.5
WHEEL_GROOVES = ((2.3, 0.5, 0.4), (4.6, 0.9, 1.0), (7.8, 0.5, 0.4), (11.1, 0.9, 1.0), (14.3, 0.5, 0.4), (17.6, 0.9, 1.0), (20.0, 0.5, 0.4))
LAMP_END = "HBWConveyorLightBarriersLEDEnd"
LAMPS = {"HBWConveyorLightBarriersLEDStart": "HBWLampStart"}
# In P3 the beam before this lamp hides its light, rim and all, which it does not where the CAD has the lamp.
LAMP_END_UP = Matrix.Translation(Vector((0.0, 0.0, 2.0)) * MM)
SENSORS = ("HBWConveyorPhotoTransistorStart", "HBWConveyorPhotoTransistorEnd")
# This axle does not stick out of its bearing to the front (P1, P3); in the CAD it does by 7.5 mm.
WHEEL_AXLE, WHEEL_AXLE_SHIFT = "stang90_3", Vector((0.0, 8.0, 0.0))
# Red plates 15 x 30 lie across both ends of the bricks beside the wheels (P1 and P3, +-1); what the caps of the light barriers
# leave free of them.
END_PLATES = (((-133.8, -200.8, 175.6), (-108.8, -185.8, 177.8)), ((-133.8, -140.8, 175.6), (-108.8, -125.8, 177.8)))
# A red plate 30 x 45 (38248) closes the middle of the back, under the roof: frames 37 and 38 cut with the face of the
# posts give x -209 .. -178, z 160 .. 205 (+-2); another unit has it too (web, github-virtual-factory). The CAD shows
# a socket there, which the plate does not leave room for, and a sensor, which must stand behind the plate.
BACK_PLATE = ((-208.8, -125.8, 160.6), (-178.8, -123.8, 205.6))
BACK_SOCKET, BACK_SENSOR, BACK_SENSOR_SHIFT = "38216_Lampenstein_11", "HBWConveyorOpticalColorSensor", Vector((0.0, -3.0, 0.0))

# --- Environment sensor ----------------------------------------------------------------------------------------

SENSOR_SHIFT = Vector(layout.ENV_SENSOR_SHIFT)

# --- Struts between the plates ---------------------------------------------------------------------------------

# Front strut, 30 mm further to the front than in the CAD: slots at y -116.4 +-2.2 (P1 with P3), CAD -88.5.
FRONT_STRUT = ("Importiert1_1646", "Importiert1_2", "Importiert1_715", "Schnitt-Rotation5_82")
FRONT_STRUT_SHIFT = Vector((0.0, -30.0, 0.0))
# Back strut: at the place of the CAD, but its girders are turned, the upright flange to the back and open to the
# front (P3 shows only the lip of the upper flange).
BACK_STRUT = ("Importiert1_3", "Importiert1_1647", "Importiert1_2394")
OPEN_TO_FRONT = Matrix.Rotation(-math.pi / 2, 4, "X")
# Bricks of the 9 V factory behind the back strut; ribbons run there on ours (P1).
NOT_OURS = ("Importiert1_2110", "Fase1_117")
# The strut along the aisle lies on the two others: three girders in a row, 120, 60 and 60 mm, open to the top, the
# upright flange to the sorting line, end plates standing up. P1 with P3: x -59.1 .. -44.6, joints at y -9 and -65,
# ends at y 114 and -122, top 100 (+-2). Upper girder of the CAD -> centres of its copies.
AISLE_X, AISLE_Z = -51.3, 93.1
GIRDERS = (
    # (CAD part, centre of its body without the peg, centres in y)
    ("Importiert1_1817", Vector((61.2, 181.5, 198.1)), (54.0,)),
    ("Importiert1_2", Vector((-58.8, -88.5, 78.1)), (-36.0, -96.0)),
)
ALONG_AISLE = Matrix.Rotation(math.pi / 2, 4, "Y") @ Matrix.Rotation(math.pi / 2, 4, "Z")
# A red pin locks each end to the strut below (P1 with P3: x -50.8, y 108.7; the front one only in P1).
PIN, PIN_AT = "Importiert1_1299", (Vector((AISLE_X, 107.5, 89.5)), Vector((AISLE_X, -117.5, 89.5)))
PIN_UPRIGHT = Matrix.Rotation(-math.pi / 2, 4, "Y")

# --- Colours that the codes of the CAD do not tell: (part of the article, code or None for all) -> colour ------

PAINT = (
    # Ends of the worms: red in P1 and P2, black in the CAD. The pinions are black with a red nut on top.
    ("zangenmutter", None, "ft_red"),
    ("35112_ritzel", None, "ft_black"),
    ("alu_profil", "c0c0c0", "aluminium_profile"),
    # The belt is two thin cords, dark red brown (P2, web still 9xes 2:55), over a black drum with a red nut.
    ("Gummi", None, "belt_cord"),
    ("schraube_rad", None, "ft_red"),
    (WHEEL, None, "wheel_rubber"),
    ("fototransitor_neu", None, "light_sensor"),
    ("167358", "00ff00", "sensor_green"),
    ("167358", "ff00ff", "sensor_green"),
    ("fototransitor", "e87108", "steel"),
    (ARM_AXLE, None, "steel"),
)


def _paint(part: Part, code: str) -> str | None:
    for article, of, colour in PAINT:
        if article in part.article and of in (None, code):
            return colour
    return None


def _node_of(part: Part) -> str | None:
    if part.article in (BACK_SOCKET, *FOOT_CLAW) or part.article.startswith(WORKPIECES) or (part.article.startswith(ROOF_PLATE) and part.low.z > ROOF_ABOVE_Z):
        return None
    if part.node == MAST and MOTOR_SOCKETS in part.article:
        return None
    return part.node


def _shift(part: Part) -> Vector | None:
    if part.node in HEAD_NODES:
        return HEAD_SINKS
    if part.node == MAST:
        return HEAD_SINKS if part.low.z >= HEAD_FROM_Z or part.article.startswith(MAST_RODS) else None
    if part.article == ARM_END:
        return ARM_END_SHIFT
    if part.article == WHEEL_AXLE:
        return WHEEL_AXLE_SHIFT
    if part.article == ARM_AXLE:
        return ARM_AXLE_SHIFT
    if part.article in RAIL_RODS:
        return RAIL_RODS_SHIFT
    if part.node == BACK_SENSOR:
        return BACK_SENSOR_SHIFT
    return ARM_SWITCHES.get(part.node)


def _turned(part: Part, about: Vector, turn: Matrix, to: Vector, node: str = STRUTS) -> Part:
    """The part turned about a point that then lies at another place."""
    move = Matrix.Translation(to * MM) @ turn @ Matrix.Translation(-about * MM)
    return part.moved(move, name=part.name + "_turned", node=node)


def _wheel(part: Part) -> Part:
    profile = [(0.0, WHEEL_RADIUS)]
    for middle, width, depth in WHEEL_GROOVES:
        profile += [(middle + share * width, WHEEL_RADIUS - deep) for share, deep in ((-0.5, 0.0), (-0.3, depth), (0.3, depth), (0.5, 0.0))]
    return fittings.turned(part, [*profile, (WHEEL_WIDTH, WHEEL_RADIUS)], sides=40)


def _aisle_strut(cad: Cad) -> list[Part]:
    named = {part.name: part for part in cad.parts}
    girders = [
        _turned(named[name], centre, ALONG_AISLE, Vector((AISLE_X, y, AISLE_Z)))
        for name, centre, places in GIRDERS
        for y in places
    ]
    return girders + [_turned(named[PIN], named[PIN].middle, PIN_UPRIGHT, at) for at in PIN_AT]


def build(factory: bpy.types.Object, cad: Cad) -> None:
    cad.must_match(
        names=(*FRONT_STRUT, *BACK_STRUT, *NOT_OURS),
        nodes=(*HEAD_NODES, MAST, BACK_SENSOR, *ARM_SWITCHES, *LAMPS, LAMP_END, *SENSORS),
        articles=(ARM_END, ARM_AXLE, WHEEL_AXLE, BACK_SOCKET, *FOOT_CLAW, *RAIL_RODS),
        articles_with=(*WORKPIECES, ROOF_PLATE, MAST_RODS, MAST_POST, MOTOR_SOCKETS, *(article for article, _, _ in PAINT)),
    )
    cad.parts = [
        _turned(part, POST_FOOT, SHORTER_POST, POST_FOOT, part.node)
        if part.node == MAST and part.article.startswith(MAST_POST)
        else _wheel(part)
        if part.article.startswith(WHEEL)
        else part.moved(LAMP_END_UP)
        if part.node == LAMP_END
        else fittings.redrawn(part)
        for part in cad.parts
    ]
    station = cad.station("HBW", factory, without=(SENSOR_POLE,), node_of=_node_of, shift=_shift, paint=_paint)
    kit.box("HBWConveyorBackPlate", station, *BACK_PLATE, "ft_red_plate", bevel=0.4)["source"] = kit.FROM_PHOTOS
    for side, plate in zip(("Front", "Back"), END_PLATES):
        kit.box(f"HBWConveyorEndPlate{side}", station, *plate, "ft_red_plate", bevel=0.4)["source"] = kit.FROM_PHOTOS
    fittings.lamps(cad, LAMPS)
    fittings.lamps(cad, {LAMP_END: "HBWLampEnd"}, rim=0.0)
    fittings.lit_caps(cad, SENSORS)
    fittings.leak(cad, "HBWConveyorLightBarriersLEDStart", "HBWLampStart_leak", Vector((-1.0, 0.0, 0.0)), 4.0, 2.0)
    fittings.screws(station, SCREWS)

    pole = cad.station(SENSOR_POLE, factory, shift=lambda part: SENSOR_SHIFT, paint=_paint)
    env = kit.group("ENV", factory, FROM_CAD, tuple(pole.matrix_world.translation / MM))
    kit.adopt(pole, env)

    aisle = _aisle_strut(cad)
    cad.parts = aisle + [_turned(part, part.middle, OPEN_TO_FRONT, part.middle) if part.name in BACK_STRUT else part for part in cad.parts]
    links = kit.group("PLATE_LINKS", factory, FROM_CAD)
    kit.adopt(
        cad.station(
            STRUTS,
            factory,
            node_of=lambda part: None if part.name in NOT_OURS else part.node,
            shift=lambda part: FRONT_STRUT_SHIFT if part.name in FRONT_STRUT else None,
        ),
        links,
    )
