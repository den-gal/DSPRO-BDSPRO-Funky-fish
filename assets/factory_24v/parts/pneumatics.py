"""PNEUMATICS: the blue hoses between compressors, valves, cylinders and suction cups, with their elbows and T-pieces.

Which nipple feeds which is settled by the air line plans of fischertechnik (Studica booklet 536634, p. 17, 24, 32).
Where a hose can be seen, its way is triangulated in photos 1, 2 and 3 (+-2 mm) or cut from the frames of the
pan-tilt camera (+-5 mm). The red clips of the CAD that hold the hoses give the way on the plates. The hoses inside
the oven follow a web still of the same station from the back (sM57mpzq9pY, 0:45) and are good to about 15 mm.

End points are nipples of the CAD (frame of the factory, mm); this module never looks at CAD objects.
"""

import math
from dataclasses import dataclass

import bpy
from mathutils import Vector

import joints
import kit
from kit import FROM_PHOTOS, MM, Point

# Silicone hose 1.8 x 3.8 mm (vendor table).
HOSE_RADIUS = 1.9
# The hose slides this far over a nipple; it hides the seam at the tip.
OVER_NIPPLE = 3.0
# Straight run out of a nipple before the hose may bend: a stiff hose leaves along the nipple axis.
LEAD = 9.0
# Sampling of the centre line and how much it is relaxed (see centre_line).
SPACING = 2.5
SMOOTHING = 16

PLUS_X, MINUS_X = (1.0, 0.0, 0.0), (-1.0, 0.0, 0.0)
PLUS_Y, MINUS_Y = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
UP, DOWN = (0.0, 0.0, 1.0), (0.0, 0.0, -1.0)


@dataclass(frozen=True)
class Port:
    """The tip of a nipple, the way it points out of its part, and how far the hose runs straight from it."""

    tip: Point
    out: Point
    lead: float = LEAD


@dataclass(frozen=True)
class Route:
    name: str
    start: Port
    end: Port
    via: tuple[Point, ...] = ()


@dataclass(frozen=True)
class Elbow:
    """Black elbow 36915 on a white hose adapter: a socket along the adapter, then a thin nipple square to it."""

    on: Port
    turn: Point
    node: str | None = None  # the joint it rides on

    @property
    def corner(self) -> Vector:
        return Vector(self.on.tip) + ELBOW_CORNER * Vector(self.on.out)

    @property
    def port(self) -> Port:
        return Port(tuple(self.corner + ELBOW_ARM * Vector(self.turn)), self.turn, lead=5.0)


@dataclass(frozen=True)
class Tee:
    """Blue T-piece 31642. The CAD has four of them; the two that it lacks are drawn here."""

    centre: Point
    bar: Point
    leg: Point

    def port(self, way: Point) -> Port:
        reach = TEE_LEG if way == self.leg else TEE_HALF
        return Port(tuple(Vector(self.centre) + reach * Vector(way)), way, lead=5.0)


# Shapes read off the CAD (36915_winkelanschluss, 31642_T_stuck).
ELBOW_OVER, ELBOW_CORNER, ELBOW_ARM = 3.0, 6.0, 9.0
ELBOW_SOCKET_RADIUS, ELBOW_NIPPLE_RADIUS = 2.5, 1.15
TEE_HALF, TEE_LEG, TEE_RADIUS = 8.0, 8.0, 2.0

# --- Sorting line -------------------------------------------------------------------------------------------------

SLD_COMPRESSOR = Port((428.8, -22.3, 90.1), MINUS_Y)
# Two T-pieces of the CAD with the bar along X; a CAD elbow on the -X end of each turns up.
SLD_T1_RIGHT = Port((422.2, -28.5, 104.1), PLUS_X, lead=5.0)
SLD_T1_TOP = Port((414.2, -28.5, 112.1), UP)
SLD_T1_ELBOW = Port((401.2, -28.5, 112.6), UP)
SLD_T2_RIGHT = Port((407.2, -88.5, 104.1), PLUS_X, lead=5.0)
SLD_T2_TOP = Port((399.2, -88.5, 112.1), UP)
SLD_T2_ELBOW = Port((386.3, -88.5, 112.6), UP)
SLD_VALVE_WHITE_TOP, SLD_VALVE_WHITE_SIDE = Port((412.7, -47.0, 111.0), UP), Port((438.1, -46.9, 89.3), PLUS_X)
SLD_VALVE_RED_TOP, SLD_VALVE_RED_SIDE = Port((427.7, -92.0, 111.0), UP), Port((453.1, -91.9, 89.3), PLUS_X)
SLD_VALVE_BLUE_TOP, SLD_VALVE_BLUE_SIDE = Port((397.7, -107.0, 111.0), UP), Port((423.1, -106.9, 89.3), PLUS_X)
# Tips of the CAD elbows at the back of the ejector cylinders. Photo 1 shows the hoses leave them towards the belt.
SLD_EJECTOR_WHITE = Port((432.7, -137.5, 123.1), MINUS_X, lead=5.0)
SLD_EJECTOR_RED = Port((432.7, -197.5, 123.1), MINUS_X, lead=5.0)
SLD_EJECTOR_BLUE = Port((432.7, -257.5, 123.1), MINUS_X, lead=5.0)
SLD_WHITE_OUT, SLD_RED_OUT, SLD_BLUE_OUT = (Elbow(side, MINUS_Y) for side in (SLD_VALVE_WHITE_SIDE, SLD_VALVE_RED_SIDE, SLD_VALVE_BLUE_SIDE))

SLD_ROUTES = (
    Route("sld_compressor_t1", SLD_COMPRESSOR, SLD_T1_RIGHT, ((431.0, -41.0, 97.0), (434.0, -37.0, 105.0))),
    # Photo 1 and the web still XkQF 4:41: the supply hoses stand in small loops above the valves; ours are lower
    # than those of the still.
    Route("sld_t1_valve_white", SLD_T1_TOP, SLD_VALVE_WHITE_TOP, ((415.5, -29.0, 130.0), (414.0, -38.0, 141.0), (412.5, -47.0, 130.0))),
    Route("sld_t1_t2", SLD_T1_ELBOW, SLD_T2_RIGHT, ((400.0, -32.0, 129.0), (398.0, -53.0, 143.0), (405.0, -77.0, 134.0), (418.0, -88.0, 115.0))),
    Route("sld_t2_valve_red", SLD_T2_TOP, SLD_VALVE_RED_TOP, ((400.0, -89.0, 130.0), (413.0, -92.0, 141.0), (427.0, -92.5, 131.0))),
    Route("sld_t2_valve_blue", SLD_T2_ELBOW, SLD_VALVE_BLUE_TOP, ((385.5, -90.0, 130.0), (390.0, -99.0, 141.0), (398.0, -107.5, 131.0))),
    # Triangulated at the ejectors in photos 1 and 3; between them the hoses run through the clips of the CAD
    # (x 413.7 at y -163.5; x 398.7 at y -163.5 and -223.5).
    Route(
        "sld_valve_white_ejector",
        SLD_WHITE_OUT.port,
        SLD_EJECTOR_WHITE,
        ((446.0, -72.0, 78.0), (446.0, -92.0, 75.5), (440.0, -109.0, 79.0), (429.0, -121.0, 94.0), (420.0, -131.0, 113.0)),
    ),
    Route(
        "sld_valve_red_ejector",
        SLD_RED_OUT.port,
        SLD_EJECTOR_RED,
        (
            (452.0, -118.0, 78.0),
            (428.0, -140.0, 75.0),
            (414.0, -158.0, 76.0),
            (414.0, -169.0, 76.0),
            (418.0, -180.0, 80.0),
            (418.0, -192.0, 100.0),
            (420.0, -196.5, 114.0),
        ),
    ),
    Route(
        "sld_valve_blue_ejector",
        SLD_BLUE_OUT.port,
        SLD_EJECTOR_BLUE,
        (
            (421.0, -128.0, 77.0),
            (404.0, -146.0, 75.0),
            (398.7, -163.5, 76.0),
            (398.7, -195.0, 75.0),
            (398.7, -223.5, 76.0),
            (404.0, -238.0, 76.0),
            (413.0, -250.0, 90.0),
            (418.0, -256.0, 112.0),
        ),
    ),
)

# --- Gripper robot ------------------------------------------------------------------------------------------------

VGR_COMPRESSOR = Port((136.3, -125.4, 86.1), PLUS_Y, lead=3.0)
# The valve lies on its side. The white adapters (photo 3, frame 17) are where the CAD has them.
VGR_VALVE_TOP, VGR_VALVE_SIDE = Port((111.3, -103.5, 81.6), MINUS_X), Port((133.0, -78.0, 81.6), PLUS_Y)
# Nipples at the back ends of the two foot cylinders.
VGR_DRIVE_CYLINDER, VGR_VACUUM_CYLINDER = Port((113.7, 36.5, 96.6), UP), Port((128.7, 36.5, 96.6), UP)

VGR_ROUTES = (
    # Photo 3 and frame 17: from the compressor over the valve in one flat loop to the adapter behind it.
    Route(
        "vgr_compressor_valve",
        VGR_COMPRESSOR,
        VGR_VALVE_TOP,
        ((135.5, -115.0, 94.5), (131.0, -101.0, 102.0), (120.0, -82.0, 104.0), (105.0, -74.0, 98.0), (94.0, -80.0, 92.0), (92.0, -95.0, 86.0)),
    ),
    # Frame 17: under the ribbon to the front ends of the cylinders and in a bow over their back ends.
    Route(
        "vgr_valve_cylinder",
        VGR_VALVE_SIDE,
        VGR_DRIVE_CYLINDER,
        ((128.0, -62.0, 80.0), (112.0, -54.0, 77.0), (103.0, -36.0, 75.0), (100.0, -4.0, 77.0), (99.5, 14.0, 88.0), (102.0, 32.0, 103.0)),
    ),
)

# --- Multi-processing station -------------------------------------------------------------------------------------

# Nipple of the compressor where stations/mpo.py puts it.
MPO_COMPRESSOR = Port((76.1, 278.4, 91.1), MINUS_Y, lead=5.0)
# Air plan: three T-pieces feed the four valves. The CAD has two of them on a red brick; ours is the third, on
# the free end of that brick.
MPO_TA = Tee((93.7, 226.5, 109.1), PLUS_Y, UP)
MPO_TB, MPO_TC = (Tee((x, 226.5, 109.1), PLUS_Y, UP) for x in (102.7, 111.7))
MPO_DOOR_VALVE_TOP, MPO_DOOR_VALVE_SIDE = Port((112.7, 210.0, 110.0), UP), Port((138.1, 210.0, 89.4), PLUS_X)
MPO_LOWER_VALVE_TOP, MPO_LOWER_VALVE_SIDE = Port((130.2, 227.5, 110.0), UP), Port((130.2, 252.9, 89.3), PLUS_Y)
MPO_VACUUM_VALVE_TOP, MPO_VACUUM_VALVE_SIDE = Port((109.2, 243.0, 110.0), UP), Port((83.8, 243.0, 89.3), MINUS_X)
# The ejector valve stands behind the saw tower (stations/mpo.py turns its holder); the elbow on it is of the CAD.
MPO_EJECTOR_VALVE_TOP, MPO_EJECTOR_VALVE_SIDE = Port((292.6, 321.8, 110.0), UP), Port((318.0, 321.8, 89.4), PLUS_X)
MPO_EJECTOR_ELBOW = Port((323.2, 313.3, 89.4), MINUS_Y)
MPO_DOOR_OUT = Elbow(MPO_DOOR_VALVE_SIDE, MINUS_Y)
MPO_LOWER_OUT = Elbow(MPO_LOWER_VALVE_SIDE, PLUS_X)
MPO_VACUUM_OUT = Elbow(MPO_VACUUM_VALVE_SIDE, DOWN)
MPO_DOOR_TEE = Tee((126.0, 192.0, 77.0), PLUS_X, MINUS_Y)
# Lower nipples of the two door cylinders; the CAD turns the left cylinder round.
MPO_DOOR_CYLINDER_RIGHT, MPO_DOOR_CYLINDER_LEFT = Port((98.7, 180.0, 73.1), PLUS_Y, lead=5.0), Port((-6.3, 153.0, 73.1), MINUS_Y, lead=5.0)
# Back nipples of the vacuum cylinder pair: the valve pushes the one, the other sucks.
MPO_DRIVE_CYLINDER, MPO_VACUUM_CYLINDER = Port((3.7, 196.5, 96.6), UP), Port((3.7, 211.5, 96.6), UP)
MPO_EJECTOR_PISTON = Elbow(Port((228.5, 232.5, 143.1), MINUS_X), UP, "mpo_turntable")

MPO_ROUTES = (
    Route(
        "mpo_compressor_ta",
        MPO_COMPRESSOR,
        MPO_TA.port(PLUS_Y),
        ((80.5, 266.0, 97.0), (81.0, 258.0, 125.0), (85.0, 252.0, 146.0), (92.0, 252.0, 134.0), (94.0, 247.0, 114.0)),
    ),
    Route(
        "mpo_ta_tc",
        MPO_TA.port(MINUS_Y),
        MPO_TC.port(MINUS_Y),
        ((92.0, 205.0, 124.0), (96.0, 202.0, 146.0), (108.0, 202.0, 146.0), (113.0, 205.0, 124.0)),
    ),
    Route("mpo_tc_tb", MPO_TC.port(UP), MPO_TB.port(UP), ((116.0, 226.0, 138.0), (107.0, 227.0, 152.0), (98.0, 227.0, 138.0))),
    Route("mpo_tc_lower_valve", MPO_TC.port(PLUS_Y), MPO_LOWER_VALVE_TOP, ((115.0, 248.0, 118.0), (122.0, 248.0, 140.0), (129.0, 234.0, 142.0))),
    Route(
        "mpo_tb_vacuum_valve",
        MPO_TB.port(PLUS_Y),
        MPO_VACUUM_VALVE_TOP,
        ((99.0, 247.0, 116.0), (94.0, 252.0, 132.0), (103.0, 250.0, 142.0), (109.0, 244.5, 132.0)),
    ),
    Route(
        "mpo_tb_door_valve",
        MPO_TB.port(MINUS_Y),
        MPO_DOOR_VALVE_TOP,
        ((101.0, 206.0, 116.0), (100.0, 198.0, 132.0), (107.0, 200.0, 143.0), (112.5, 208.0, 132.0)),
    ),
    # Out of the oven behind its post, through the clip at the foot of the CAD tower, up through the clip on the
    # block of the valve (triangulated 307, 301, 98) and in a loop down to the valve (web still DAqP 1:04).
    Route(
        "mpo_ta_ejector_valve",
        MPO_TA.port(UP),
        MPO_EJECTOR_VALVE_TOP,
        (
            (91.0, 232.0, 136.0),
            (80.0, 246.0, 138.0),
            (78.0, 258.0, 116.0),
            (100.0, 261.0, 98.0),
            (132.0, 259.0, 90.0),
            (152.0, 256.5, 85.0),
            (180.0, 256.5, 77.0),
            (204.0, 256.5, 77.0),
            (245.0, 257.0, 76.0),
            (288.0, 260.0, 77.0),
            (304.0, 272.0, 81.0),
            (307.0, 290.0, 90.0),
            (307.5, 301.0, 98.0),
            (309.0, 303.0, 121.0),
            (304.0, 311.0, 141.0),
            (294.0, 320.0, 135.0),
        ),
    ),
    Route(
        "mpo_vacuum_valve_cylinder",
        MPO_VACUUM_OUT.port,
        MPO_DRIVE_CYLINDER,
        (
            (74.0, 238.0, 73.5),
            (60.0, 228.0, 73.0),
            (32.0, 227.0, 73.0),
            (9.0, 226.0, 77.0),
            (-15.0, 222.0, 82.0),
            (-18.0, 208.0, 100.0),
            (-7.0, 197.5, 114.0),
        ),
    ),
    Route("mpo_door_valve_tee", MPO_DOOR_OUT.port, MPO_DOOR_TEE.port(PLUS_X), ((143.0, 193.0, 82.0),)),
    Route("mpo_door_tee_right", MPO_DOOR_TEE.port(MINUS_X), MPO_DOOR_CYLINDER_RIGHT, ((103.0, 192.0, 75.0),)),
    # Frame 6 and photo 1: along the front edge of the plate, through three clips of the CAD.
    Route(
        "mpo_door_tee_left",
        MPO_DOOR_TEE.port(MINUS_Y),
        MPO_DOOR_CYLINDER_LEFT,
        (
            (127.0, 166.0, 77.0),
            (128.0, 151.5, 77.0),
            (121.0, 141.0, 77.0),
            (100.0, 139.0, 77.0),
            (80.0, 137.5, 77.0),
            (41.0, 136.5, 77.0),
            (20.0, 137.5, 77.0),
            (0.0, 136.5, 76.0),
            (-6.5, 142.0, 74.0),
        ),
    ),
)

ELBOWS = {
    "elbow_sld_white": SLD_WHITE_OUT,
    "elbow_sld_red": SLD_RED_OUT,
    "elbow_sld_blue": SLD_BLUE_OUT,
    "elbow_mpo_door": MPO_DOOR_OUT,
    "elbow_mpo_lower": MPO_LOWER_OUT,
    "elbow_mpo_vacuum": MPO_VACUUM_OUT,
    "elbow_mpo_ejector": MPO_EJECTOR_PISTON,
}
TEES = {"tee_mpo_supply": MPO_TA, "tee_mpo_door": MPO_DOOR_TEE}

# --- Hoses that move with the joints of the stations (docs/factory_model/joints.md) --------------------------------

# The pose of the factory in photos 1, 2 and 3; every point of a moving hose is given where it is in this pose. The
# lift is measured on photo 2: the underside of the arm is 6 mm higher than at 5.
PHOTO_POSE = {"vgr_rotate": 0.0, "vgr_extend": 0.0, "vgr_lift": 0.0, "mpo_crane_travel": 193.7}


@dataclass(frozen=True)
class FlexPoint:
    """A control point of a moving hose: the node of the model it rides with, and where it is in PHOTO_POSE, mm."""

    node: str
    at: Point


def over_nipple(port: Port) -> Point:
    return tuple(Vector(port.tip) - OVER_NIPPLE * Vector(port.out))


def lead_end(port: Port) -> Point:
    return tuple(Vector(port.tip) + port.lead * Vector(port.out))


def riding(node: str, *points: Point) -> tuple[FlexPoint, ...]:
    return tuple(FlexPoint(node, point) for point in points)


# A viewer redraws these hoses every frame as a Catmull-Rom tube through the current world positions of
# the points (extras flex_points, flex_radius_mm on the hose node). The drawing in the part file is the
# same curve at the default pose.

# From the foot cylinder through two clips to the front, under the turntable and up through its axis, so a turn of the
# tower only twists the hose (photos 1 and 3). Behind the tower a free bow up to the arm, along the underside of the
# arm in three clips, and one loop beside the head, whose top it enters (photos 2 and 3).
VGR_VACUUM_FLEX = (
    *riding("VGR", over_nipple(VGR_VACUUM_CYLINDER), lead_end(VGR_VACUUM_CYLINDER)),
    *riding("VGR", (120.0, 45.0, 109.0), (104.0, 41.0, 108.0), (93.0, 24.0, 93.0), (95.0, -4.0, 77.0), (95.0, -30.0, 76.0)),
    *riding(
        "VGR", (98.0, -58.5, 77.0), (104.0, -92.0, 79.0), (111.0, -118.0, 79.0), (112.5, -137.0, 77.0), (105.0, -160.0, 75.0), (90.0, -170.0, 74.0)
    ),
    *riding("VGR", (66.0, -166.0, 74.0), (50.0, -158.0, 78.0), (46.2, -155.9, 95.0)),
    *riding("vgr_rotate", (45.0, -158.0, 118.0), (36.0, -178.0, 150.0), (21.0, -178.0, 182.0)),
    *riding("vgr_lift", (3.0, -80.0, 217.0), (12.0, -61.0, 231.0), (26.0, -62.0, 247.0), (41.0, -76.0, 262.0)),
    *riding("vgr_lift", (46.0, -88.0, 265.0), (46.0, -164.5, 265.0), (46.0, -248.0, 265.0)),
    *riding("vgr_lift", (41.0, -278.0, 252.0)),
    *riding("vgr_extend", (8.0, -322.0, 251.0), (-14.0, -331.0, 268.0), (-20.0, -335.0, 295.0), (-13.0, -330.0, 322.0), (5.0, -322.0, 339.0)),
    *riding("vgr_extend", (28.0, -315.0, 339.0), (45.0, -314.0, 332.0), (50.0, -313.5, 318.0), (50.0, -313.0, 280.0)),
    *riding("vgr_extend", (49.7, -313.0, 243.0), (49.7, -313.0, 232.0)),
)

# Both hoses of the crane leave the oven through slots of its black roof (frames 1 to 3) and share the clip on top of
# the crane cylinder. The hose of the cup comes from the cylinder pair at the foot of the oven, hangs in a clip under
# the roof (web still DAqP 1:04), and ends in a wide loop on the front of the crane.
MPO_VACUUM_FLEX = (
    *riding("MPO", over_nipple(MPO_VACUUM_CYLINDER), lead_end(MPO_VACUUM_CYLINDER)),
    *riding("MPO", (7.0, 211.0, 125.0), (13.0, 209.0, 155.0), (20.0, 202.0, 180.0), (36.0, 196.0, 189.0), (58.0, 197.0, 186.0), (88.0, 199.0, 184.0)),
    *riding(
        "MPO",
        (116.0, 190.0, 184.0),
        (127.0, 172.0, 192.0),
        (129.0, 166.0, 206.0),
        (131.0, 166.0, 218.0),
        (137.0, 166.0, 231.0),
        (150.0, 166.0, 247.0),
    ),
    *riding("mpo_crane_travel", (219.0, 144.0, 275.5), (239.0, 127.0, 272.0), (244.0, 112.0, 272.0), (249.0, 97.0, 269.5), (258.0, 83.0, 259.0)),
    *riding("mpo_crane_travel", (269.0, 76.0, 245.0), (279.0, 79.0, 229.0), (280.0, 85.0, 219.0), (275.0, 97.0, 214.0), (268.5, 114.0, 214.0)),
    *riding("mpo_crane_travel", (259.0, 131.0, 218.0)),
    *riding("mpo_crane_lower", (250.0, 139.0, 216.0), (243.0, 141.0, 206.0), (241.5, 141.0, 192.0)),
)
# From its valve through the clip on the front beam of the oven to the other slot; behind the crane one upright loop
# back to the elbow of the cylinder that lowers the cup.
MPO_LOWER_FLEX = (
    *riding("MPO", over_nipple(MPO_LOWER_OUT.port), lead_end(MPO_LOWER_OUT.port)),
    *riding(
        "MPO",
        (147.0, 256.0, 108.0),
        (143.0, 246.0, 128.0),
        (128.0, 212.0, 146.0),
        (114.0, 183.0, 154.0),
        (124.0, 184.0, 170.0),
        (128.5, 182.0, 190.0),
    ),
    *riding("MPO", (128.7, 181.5, 206.0), (131.0, 181.0, 217.0), (137.0, 179.5, 230.0), (150.0, 177.0, 247.0)),
    *riding("mpo_crane_travel", (219.0, 148.0, 277.0), (240.5, 129.5, 273.0), (250.0, 115.0, 272.0), (259.0, 107.0, 276.0), (257.0, 101.0, 288.0)),
    *riding("mpo_crane_travel", (250.0, 99.0, 301.0), (244.0, 108.0, 310.0), (241.0, 122.0, 310.0), (239.5, 134.0, 304.0), (240.0, 142.0, 293.0)),
    *riding("mpo_crane_travel", (241.0, 146.0, 280.0), (241.4, 147.0, 263.5)),
)
# From the valve behind the saw tower forward over the plate, up through the hole in the middle of the turntable and
# in a small arch to the back of the pusher (frame 12, photos 1 and 3).
MPO_EJECTOR_FLEX = (
    *riding("MPO", over_nipple(MPO_EJECTOR_ELBOW), lead_end(MPO_EJECTOR_ELBOW)),
    *riding(
        "MPO",
        (318.0, 285.0, 86.0),
        (311.0, 258.0, 76.0),
        (307.0, 239.0, 74.0),
        (296.0, 228.5, 74.0),
        (262.0, 228.0, 74.0),
        (248.0, 214.0, 76.0),
        (241.2, 191.0, 97.0),
    ),
    *riding("mpo_turntable", (239.0, 195.5, 116.0), (232.0, 192.5, 131.0), (222.5, 187.0, 143.0), (219.0, 203.0, 153.0), (220.5, 220.0, 160.0)),
    *riding("mpo_turntable", lead_end(MPO_EJECTOR_PISTON.port), over_nipple(MPO_EJECTOR_PISTON.port)),
)

# hose node name: (group, control points)
FLEX_HOSES: dict[str, tuple[str, tuple[FlexPoint, ...]]] = {
    "hose_vgr_vacuum": ("HOSES_VGR", VGR_VACUUM_FLEX),
    "hose_mpo_vacuum": ("HOSES_MPO", MPO_VACUUM_FLEX),
    "hose_mpo_lower": ("HOSES_MPO", MPO_LOWER_FLEX),
    "hose_mpo_ejector": ("HOSES_MPO", MPO_EJECTOR_FLEX),
}

# Red clips 35969 under the arm of the gripper, which the CAD lacks (photo 2: y -88, -164.5, -248).
ARM_CLIPS = tuple(point for point in VGR_VACUUM_FLEX if point.at[2] == 265.0)
# Outline of the clip as in the CAD: 14.4 across, 7.5 along the hose. The foot reaches the arm, 5.7 above the hose.
CLIP_ACROSS, CLIP_ALONG, CLIP_FOOT_TOP = 14.4, 7.5, 5.7


def path_of(route: Route) -> list[Point]:
    """Points of the hose centre line: over the start nipple, straight out, the via points, and back on the end nipple."""
    return [over_nipple(route.start), lead_end(route.start), *route.via, lead_end(route.end), over_nipple(route.end)]


def _resample(points: list[Vector], spacing: float) -> list[Vector]:
    """The same polyline with its points evenly spaced along its length."""
    lengths = [0.0]
    for before, after in zip(points, points[1:]):
        lengths.append(lengths[-1] + (after - before).length)
    count = max(2, round(lengths[-1] / spacing) + 1)
    out, span = [], 0
    for index in range(count):
        at = lengths[-1] * index / (count - 1)
        while span < len(points) - 2 and lengths[span + 1] < at:
            span += 1
        piece = lengths[span + 1] - lengths[span]
        out.append(points[span].lerp(points[span + 1], 0.0 if piece == 0.0 else (at - lengths[span]) / piece))
    return out


def centre_line(route: Route) -> list[Vector]:
    """The hose centre line, evenly sampled and relaxed like a stiff hose.

    A Catmull-Rom curve through hand-placed points kinks where the points are
    unevenly spaced. Relaxing the sampled curve (each point moves halfway to
    the mean of its neighbours, SMOOTHING times) spreads every bend over about
    SPACING * sqrt(SMOOTHING) mm, which keeps the bend radius near the 15 mm that
    the hose takes. The run over each nipple and its straight lead stay fixed.
    """
    given = [Vector(point) for point in path_of(route)]
    curve, where = kit._spline(given, SPACING / 2)
    # The spline bows the first and last span towards the next via point; over a nipple and along
    # its lead the hose is straight, so those spans are put back on the straight line.
    last = len(given) - 1
    for index, at in enumerate(where):
        if at <= 1.0:
            curve[index] = given[0].lerp(given[1], at)
        elif at >= last - 1:
            curve[index] = given[last - 1].lerp(given[last], at - (last - 1))
    line = _resample(curve, SPACING)
    head = math.ceil((OVER_NIPPLE + route.start.lead) / SPACING)
    tail = math.ceil((OVER_NIPPLE + route.end.lead) / SPACING)
    for _ in range(SMOOTHING):
        line = (
            line[:head]
            + [0.5 * line[index] + 0.25 * (line[index - 1] + line[index + 1]) for index in range(head, len(line) - tail)]
            + line[len(line) - tail :]
        )
    return line


def centripetal_spline(points: list[Vector], step: float) -> list[Vector]:
    """Points about step apart on the centripetal Catmull-Rom curve through points.

    The same curve as three.js CatmullRomCurve3(points, false, "centripetal"), which a viewer uses to
    redraw a moving hose: the end points are mirrored, and the knots are spaced by the square root
    of the chord. Unlike the uniform curve it does not overshoot or loop where one span is much
    longer than the next, which happens when a joint pulls two control points apart.
    """
    padded = [2 * points[0] - points[1], *points, 2 * points[-1] - points[-2]]
    out = []
    for span in range(len(points) - 1):
        x0, x1, x2, x3 = padded[span : span + 4]
        dt0, dt1, dt2 = ((b - a).length ** 0.5 for a, b in ((x0, x1), (x1, x2), (x2, x3)))
        # three.js guards the knots the same way when two points coincide.
        dt1 = 1.0 if dt1 < 1e-4 else dt1
        dt0 = dt1 if dt0 < 1e-4 else dt0
        dt2 = dt1 if dt2 < 1e-4 else dt2
        t1 = ((x1 - x0) / dt0 - (x2 - x0) / (dt0 + dt1) + (x2 - x1) / dt1) * dt1
        t2 = ((x2 - x1) / dt1 - (x3 - x1) / (dt1 + dt2) + (x3 - x2) / dt2) * dt1
        c2 = -3 * x1 + 3 * x2 - 2 * t1 - t2
        c3 = 2 * x1 - 2 * x2 + t1 + t2
        pieces = max(1, math.ceil((x2 - x1).length / step))
        out += [x1 + t1 * u + c2 * u * u + c3 * u * u * u for u in (piece / pieces for piece in range(pieces))]
    out.append(points[-1])
    return out


def draw_flex(factory: bpy.types.Object, groups: dict[str, bpy.types.Object]) -> None:
    if any(joint not in bpy.data.objects for joint in PHOTO_POSE):
        # A build without the stations has no joints: the hose as in the photos.
        for name, (group, points) in FLEX_HOSES.items():
            drawn = [tuple(point) for point in centripetal_spline([Vector(point.at) for point in points], SPACING)]
            kit.tube(name, groups[group], drawn, HOSE_RADIUS, "hose_blue", step=SPACING)
        return
    to_mm = factory.matrix_world.inverted()
    joints.pose(PHOTO_POSE)
    # Where each point is in the frame of its node, m: the same in every pose.
    places = {
        name: [bpy.data.objects[point.node].matrix_world.inverted() @ factory.matrix_world @ (Vector(point.at) * MM) for point in points]
        for name, (_, points) in FLEX_HOSES.items()
    }
    joints.pose({})
    for name, (group, points) in FLEX_HOSES.items():
        now = [to_mm @ bpy.data.objects[point.node].matrix_world @ place / MM for point, place in zip(points, places[name])]
        hose = kit.tube(name, groups[group], [tuple(point) for point in centripetal_spline(now, SPACING)], HOSE_RADIUS, "hose_blue", step=SPACING)
        hose["flex_radius_mm"] = HOSE_RADIUS
        # ID properties take no mixed lists, so each point is a small record.
        hose["flex_points"] = [{"node": point.node, "mm": [round(value / MM, 2) for value in place]} for point, place in zip(points, places[name])]


def draw_elbow(name: str, parent: bpy.types.Object, elbow: Elbow, origin: Vector) -> None:
    corner, out, turn = elbow.corner - origin, Vector(elbow.on.out), Vector(elbow.turn)
    start = Vector(elbow.on.tip) - ELBOW_OVER * out - origin
    kit.cylinder(f"{name}_socket", parent, tuple(start), tuple(corner), ELBOW_SOCKET_RADIUS, "ft_black", segments=14)
    kit.cylinder(
        f"{name}_corner",
        parent,
        tuple(corner - 0.01 * out),
        tuple(corner + ELBOW_NIPPLE_RADIUS * out),
        ELBOW_SOCKET_RADIUS,
        "ft_black",
        segments=14,
        end_radius=ELBOW_NIPPLE_RADIUS,
    )
    kit.cylinder(f"{name}_nipple", parent, tuple(corner), tuple(corner + ELBOW_ARM * turn), ELBOW_NIPPLE_RADIUS, "ft_black", segments=10)


def draw_tee(name: str, parent: bpy.types.Object, tee: Tee) -> None:
    centre, bar, leg = Vector(tee.centre), Vector(tee.bar), Vector(tee.leg)
    kit.cylinder(f"{name}_bar", parent, tuple(centre - TEE_HALF * bar), tuple(centre + TEE_HALF * bar), TEE_RADIUS, "ft_blue", segments=12)
    kit.cylinder(f"{name}_leg", parent, tuple(centre), tuple(centre + TEE_LEG * leg), TEE_RADIUS, "ft_blue", segments=12)


def draw_arm_clip(name: str, parent: bpy.types.Object, hose: Point) -> None:
    """A clip round a hose along Y, its foot up against the arm."""
    x, y, z = hose
    half = CLIP_ALONG / 2
    kit.box(f"{name}_foot", parent, (x - CLIP_ACROSS / 2, y - half, z + 2.6), (x + CLIP_ACROSS / 2, y + half, z + CLIP_FOOT_TOP), "ft_red", bevel=0.4)
    ring = [(x + 3.1 * math.cos(angle), y, z + 3.1 * math.sin(angle)) for angle in (math.pi * (0.25 - 1.5 * step / 12) for step in range(13))]
    for index, shift in enumerate((-half + 1.2, 0.0, half - 1.2)):
        kit.tube(f"{name}_ring_{index}", parent, [(px, py + shift, pz) for px, py, pz in ring], 1.2, "ft_red", sides=6)


def build(factory: bpy.types.Object) -> None:
    pneumatics = kit.group(
        "PNEUMATICS",
        factory,
        FROM_PHOTOS.split(";")[0] + "; circuits from the air line plans of fischertechnik; hose ends on nipples of the 9 V CAD; hose 1.8 x 3.8 mm",
    )
    groups = {}
    for station, routes in (("SLD", SLD_ROUTES), ("VGR", VGR_ROUTES), ("MPO", MPO_ROUTES)):
        hoses = groups[f"HOSES_{station}"] = kit.group(f"HOSES_{station}", pneumatics, FROM_PHOTOS)
        for route in routes:
            kit.tube(f"hose_{route.name}", hoses, [tuple(point) for point in centre_line(route)], HOSE_RADIUS, "hose_blue", step=SPACING)
    draw_flex(factory, groups)
    fittings = kit.group("HOSE_FITTINGS", pneumatics, "elbows 36915 and T-pieces 31642 the CAD lacks; shape of those it has")
    for name, tee in TEES.items():
        draw_tee(name, fittings, tee)
    origins = {joint.name: Vector(joint.origin) for joint in joints.JOINTS if joint.moves}
    for name, elbow in ELBOWS.items():
        rides = elbow.node is not None and elbow.node in bpy.data.objects
        draw_elbow(name, bpy.data.objects[elbow.node] if rides else fittings, elbow, origins[elbow.node] if rides else Vector())
    if "vgr_lift" in bpy.data.objects:
        joints.pose(PHOTO_POSE)
        arm = bpy.data.objects["vgr_lift"]
        for index, clip in enumerate(ARM_CLIPS):
            place = arm.matrix_world.inverted() @ factory.matrix_world @ (Vector(clip.at) * MM) / MM
            draw_arm_clip(f"vgr_arm_clip_{index}", arm, tuple(place))
        joints.pose({})
