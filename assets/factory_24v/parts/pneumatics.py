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
import curves
import joint_nodes
import joints
import kit
import layout
from kit import FROM_PHOTOS, MM, Point
from mathutils import Vector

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


@dataclass(frozen=True)
class Straight:
    """Black adapter on the side of a cylinder: a block, then a thin nipple in line with it (photo 5)."""

    foot: Point
    out: Point

    @property
    def port(self) -> Port:
        return Port(tuple(Vector(self.foot) + (STRAIGHT_BLOCK + STRAIGHT_NIPPLE) * Vector(self.out)), self.out, lead=1.0)


# Photo 5, cut with the height of the cylinders; +-0.7.
STRAIGHT_BLOCK, STRAIGHT_NIPPLE, STRAIGHT_HALF = 8.0, 4.4, 2.6
# Shapes read off the CAD (36915_winkelanschluss, 31642_T_stuck).
ELBOW_OVER, ELBOW_CORNER, ELBOW_ARM = 3.0, 6.0, 9.0
ELBOW_SOCKET_RADIUS, ELBOW_NIPPLE_RADIUS = 2.5, 1.15
TEE_HALF, TEE_LEG, TEE_RADIUS = 8.0, 8.0, 2.0

# The tips of the two hose adapters of a 24 V valve, from the middle of its top plate: the first along the coil, the second to
# the side and a little below the plate. Photo 3 (gripper robot, +-0.7) and web still sM57 0:45. The nipples of the 9 V valve in
# the CAD sit elsewhere; from the CAD is only where the holders are. NIPPLE: the piece at the tip that a hose covers.
NIPPLE = 3.5
VALVE_FIRST, VALVE_SECOND, VALVE_SECOND_DOWN = 13.8 + NIPPLE, 23.4 + NIPPLE, 1.8


def _valve(plate: Point, up: Point, across: Point) -> tuple[Port, Port]:
    """The two nipples of the valve whose top plate has its middle at plate."""
    middle, along = Vector(plate), Vector(up)
    second = middle - VALVE_SECOND_DOWN * along + VALVE_SECOND * Vector(across)
    return Port(tuple(middle + VALVE_FIRST * along), up, lead=4.0), Port(tuple(second), across, lead=3.0)


# --- Sorting line -------------------------------------------------------------------------------------------------

SLD_COMPRESSOR = Port((428.8, -22.3, 90.1), MINUS_Y)
# Two T-pieces of the CAD with the bar along X; the elbows on their -X ends point to each other (stations/sld.py).
SLD_T1_RIGHT = Port((422.2, -28.5, 104.1), PLUS_X, lead=5.0)
SLD_T1_TOP = Port((414.2, -28.5, 112.1), UP)
SLD_T1_ELBOW = Port((401.2, -37.0, 104.1), MINUS_Y, lead=5.0)
SLD_T2_RIGHT = Port((407.2, -88.5, 104.1), PLUS_X, lead=5.0)
SLD_T2_TOP = Port((399.2, -88.5, 112.1), UP)
SLD_T2_ELBOW = Port((386.3, -80.0, 104.1), PLUS_Y, lead=5.0)
SLD_VALVE_WHITE_TOP, SLD_VALVE_WHITE_SIDE = _valve((412.7, -47.0, 98.1), UP, PLUS_X)
SLD_VALVE_RED_TOP, SLD_VALVE_RED_SIDE = _valve((427.7, -92.0, 98.1), UP, PLUS_X)
SLD_VALVE_BLUE_TOP, SLD_VALVE_BLUE_SIDE = _valve((397.7, -107.0, 98.1), UP, PLUS_X)
# At the back of the ejector cylinders straight adapters point to the oven, and the hoses hang from them in a bow towards the belt
# (photo 5 with photo 1, gaps below 0.2; the CAD has elbows there, which stations/sld.py leaves out).
SLD_EJECTOR_WHITE = Straight((439.8, -148.9, 123.1), PLUS_Y)
SLD_EJECTOR_RED = Straight((439.8, -208.9, 123.1), PLUS_Y)
SLD_EJECTOR_BLUE = Straight((441.0, -266.5, 123.1), PLUS_Y)
# Their elbows point down, two of them a little to the front (photo 5, +-10 degrees).
SLD_WHITE_OUT, SLD_BLUE_OUT = Elbow(SLD_VALVE_WHITE_SIDE, (0.0, -0.34, -0.94)), Elbow(SLD_VALVE_BLUE_SIDE, (0.0, -0.5, -0.866))
SLD_RED_OUT = Elbow(SLD_VALVE_RED_SIDE, DOWN)

SLD_ROUTES = (
    Route("sld_compressor_t1", SLD_COMPRESSOR, SLD_T1_RIGHT, ((431.0, -41.0, 97.0), (434.0, -37.0, 105.0))),
    # The supply hoses stand in small arcs over the valves, tops at z 126 to 130: photos 1 and 3 triangulated where both show
    # them (+-2), photo 1 cut with the plane through the two nipples where the sign hides them in photo 3 (+-4).
    Route("sld_t1_valve_white", SLD_T1_TOP, SLD_VALVE_WHITE_TOP, ((413.5, -37.8, 130.0),)),
    # It hangs down to the plate and comes to the second one from above (photo 5; photo 3 shows the middle, gap 0).
    Route("sld_t1_t2", SLD_T1_ELBOW, SLD_T2_ELBOW, ((399.0, -49.0, 97.0), (394.0, -55.0, 80.0), (391.5, -61.5, 74.6), (390.0, -69.2, 77.5), (389.4, -73.4, 88.8), (388.8, -75.6, 104.0), (388.0, -80.0, 113.4), (387.2, -86.6, 111.0))),
    Route(
        "sld_t2_valve_red",
        SLD_T2_RIGHT,
        SLD_VALVE_RED_TOP,
        ((421.0, -80.0, 100.0), (428.1, -75.4, 105.0), (433.0, -73.5, 111.0), (434.0, -76.0, 119.0), (431.0, -84.0, 125.5)),
    ),
    Route("sld_t2_valve_blue", SLD_T2_TOP, SLD_VALVE_BLUE_TOP, ((398.4, -97.8, 130.0),)),
    # From the elbows of the valves flat over the plate, the two longer ones through the clips of the CAD (x 413.7 at y
    # -163.5; x 398.7 at y -163.5 and -223.5), then up to the adapters. On the plate: photo 5 cut with its height; the way up: photos 1
    # and 5, gaps below 0.2.
    Route(
        "sld_valve_white_ejector",
        SLD_WHITE_OUT.port,
        SLD_EJECTOR_WHITE.port,
        (
            (435.6, -62.0, 76.0),
            (438.6, -72.0, 74.0),
            (440.6, -86.9, 74.0),
            (441.4, -100.6, 75.0),
            (440.5, -111.0, 81.5),
            (445.1, -114.4, 90.2),
            (447.2, -118.6, 99.4),
            (445.6, -126.0, 111.4),
            (442.0, -133.0, 119.6),
        ),
    ),
    Route(
        "sld_valve_red_ejector",
        SLD_RED_OUT.port,
        SLD_EJECTOR_RED.port,
        (
            (450.2, -98.0, 74.0),
            (444.2, -102.8, 74.0),
            (432.1, -106.6, 74.0),
            (421.0, -111.4, 74.0),
            (414.6, -117.5, 74.0),
            (413.2, -128.2, 74.0),
            (412.6, -142.4, 74.2),
            (413.7, -160.5, 77.5),
            (414.1, -171.9, 81.9),
            (415.2, -181.4, 89.1),
            (416.5, -189.2, 98.7),
            (419.6, -194.0, 107.9),
            (425.4, -195.6, 114.9),
            (433.0, -194.6, 120.0),
        ),
    ),
    Route(
        "sld_valve_blue_ejector",
        SLD_BLUE_OUT.port,
        SLD_EJECTOR_BLUE.port,
        (
            (417.4, -114.6, 79.6),
            (418.9, -120.4, 78.4),
            (422.1, -128.7, 77.8),
            (418.6, -136.1, 77.0),
            (408.0, -147.0, 75.0),
            (398.7, -163.5, 75.6),
            (392.0, -180.3, 74.4),
            (391.8, -196.0, 74.0),
            (394.0, -210.0, 74.4),
            (398.7, -223.5, 76.4),
            (403.0, -234.5, 80.0),
            (410.0, -243.5, 85.0),
            (418.0, -250.0, 92.5),
            (426.0, -253.4, 101.0),
            (434.8, -253.2, 110.7),
            (439.4, -252.6, 117.6),
        ),
    ),
)

# --- Gripper robot ------------------------------------------------------------------------------------------------

VGR_COMPRESSOR = Port((136.3, -125.4, 86.1), PLUS_Y, lead=3.0)
# The valve lies on its side (photo 3, +-0.7).
VGR_VALVE_TOP, VGR_VALVE_SIDE = _valve((124.8, -103.5, 81.6), MINUS_X, PLUS_Y)
# Nipples at the back ends of the two foot cylinders.
VGR_DRIVE_CYLINDER, VGR_VACUUM_CYLINDER = Port((113.7, 36.5, 96.6), UP), Port((128.7, 36.5, 96.6), UP)

VGR_ROUTES = (
    # Photo 3, cut with estimated heights: past the front corner of the valve, over its adapter and in one flat loop back to it.
    Route(
        "vgr_compressor_valve",
        VGR_COMPRESSOR,
        VGR_VALVE_TOP,
        (
            (134.0, -117.0, 87.0),
            (128.5, -117.5, 88.5),
            (121.0, -111.0, 91.0),
            (113.3, -101.5, 92.0),
            (105.0, -93.0, 91.5),
            (96.0, -90.5, 89.5),
            (91.0, -95.0, 86.0),
            (95.0, -102.0, 83.0),
        ),
    ),
    # Photo 3: back to the clip of the CAD. Frame 17: from there to the front ends of the cylinders and in a bow over their back ends.
    Route(
        "vgr_valve_cylinder",
        VGR_VALVE_SIDE,
        VGR_DRIVE_CYLINDER,
        (
            (124.5, -67.0, 80.0),
            (115.0, -63.5, 79.0),
            (105.5, -62.0, 78.0),
            (102.6, -54.0, 77.5),
            (102.0, -36.0, 75.0),
            (100.0, -4.0, 77.0),
            (99.5, 14.0, 88.0),
            (102.0, 32.0, 103.0),
        ),
    ),
)

# --- Multi-processing station -------------------------------------------------------------------------------------

# Nipple of the compressor, which stands elsewhere than in the CAD.
MPO_COMPRESSOR = Port(layout.MPO_COMPRESSOR(-13.7, 339.6, 91.1), MINUS_Y, lead=5.0)
# Air plan: three T-pieces feed the four valves. The CAD has two of them on a red brick; ours is the third, on
# the free end of that brick.
MPO_TA = Tee((93.7, 226.5, 109.1), PLUS_Y, UP)
MPO_TB, MPO_TC = (Tee((x, 226.5, 109.1), PLUS_Y, UP) for x in (102.7, 111.7))
MPO_DOOR_VALVE_TOP, MPO_DOOR_VALVE_SIDE = _valve((112.7, 210.0, 97.1), UP, PLUS_X)
MPO_LOWER_VALVE_TOP, MPO_LOWER_VALVE_SIDE = _valve((130.2, 227.5, 97.1), UP, PLUS_Y)
MPO_VACUUM_VALVE_TOP, MPO_VACUUM_VALVE_SIDE = _valve((109.2, 243.0, 97.1), UP, MINUS_X)


def _on_ejector_valve(x: float, y: float, z: float) -> Point:
    """A point of the ejector valve in the CAD, where it is on ours: behind the saw tower, with a plate below the valve."""
    x, y, z = layout.MPO_VALVE_BLOCK(x, y, z)
    return (x, y + layout.MPO_VALVE_PLATE, z)


MPO_EJECTOR_VALVE_TOP, MPO_EJECTOR_VALVE_SIDE = _valve(_on_ejector_valve(325.25, 287.6, 97.1), UP, PLUS_X)
# This elbow is of the CAD; stations/mpo.py moves it to the nipple.
MPO_EJECTOR_ELBOW = Port(_on_ejector_valve(316.75, 255.5, 95.3), MINUS_Y)
MPO_DOOR_OUT = Elbow(MPO_DOOR_VALVE_SIDE, MINUS_Y)
MPO_LOWER_OUT = Elbow(MPO_LOWER_VALVE_SIDE, PLUS_X)
MPO_VACUUM_OUT = Elbow(MPO_VACUUM_VALVE_SIDE, DOWN)
MPO_DOOR_TEE = Tee((126.0, 192.0, 77.0), PLUS_X, MINUS_Y)
# Lower nipples of the two door cylinders; the CAD turns the left cylinder round.
MPO_DOOR_CYLINDER_RIGHT, MPO_DOOR_CYLINDER_LEFT = Port((98.7, 180.0, 73.1), PLUS_Y, lead=5.0), Port((-6.3, 153.0, 73.1), MINUS_Y, lead=5.0)
# Back nipples of the vacuum cylinder pair: the valve pushes the one, the other sucks.
MPO_DRIVE_CYLINDER, MPO_VACUUM_CYLINDER = Port((3.7, 196.5, 96.6), UP), Port((3.7, 211.5, 96.6), UP)
MPO_EJECTOR_PISTON = Elbow(Port((223.8, 230.8, 143.1), MINUS_X), UP, "mpo_turntable")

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
    # block of the valve (triangulated 307, 301, 98) and in a loop down to the valve (web still DAqP 1:04; from the tower on photo 5).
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
            (286.0, 262.0, 75.0),
            (299.0, 274.0, 73.4),
            (304.6, 288.0, 73.4),
            (306.0, 299.0, 78.6),
            (307.0, 303.4, 89.3),
            (307.0, 304.1, 103.0),
            (306.0, 305.0, 117.3),
            (304.0, 308.0, 129.0),
            (299.4, 314.0, 138.0),
            (294.6, 320.0, 136.0),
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
STRAIGHTS = {"adapter_sld_white": SLD_EJECTOR_WHITE, "adapter_sld_red": SLD_EJECTOR_RED, "adapter_sld_blue": SLD_EJECTOR_BLUE}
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

# Red clips 35969 under the arm of the gripper, which the CAD lacks (photo 2: y -88, -164.5, -248), where the hose
# goes through them.
ARM_CLIPS = ((46.0, -88.0, 265.0), (46.0, -164.5, 265.0), (46.0, -248.0, 265.0))
# Outline of the clip as in the CAD: 14.4 across, 7.5 along the hose. The foot reaches the arm, 5.7 above the hose.
CLIP_ACROSS, CLIP_ALONG, CLIP_FOOT_TOP = 14.4, 7.5, 5.7

# From the foot cylinder through two clips to the front, under the turntable and up through its axis, so a turn of the
# tower only twists the hose (photos 1 and 3). Behind the tower a free bow up to the arm, along the underside of the
# arm in three clips, and one loop beside the head, whose top it enters (photos 2 and 3).
VGR_VACUUM_FLEX = (
    *riding("VGR", over_nipple(VGR_VACUUM_CYLINDER), lead_end(VGR_VACUUM_CYLINDER)),
    *riding("VGR", (125.0, 40.5, 112.5), (115.0, 44.0, 115.0), (104.0, 41.0, 108.0), (93.0, 24.0, 93.0), (95.0, -4.0, 77.0), (96.5, -30.0, 76.0)),
    *riding(
        "VGR", (98.8, -58.5, 76.5), (106.4, -81.5, 76.5), (111.8, -105.0, 75.6), (114.5, -134.0, 76.0), (108.5, -156.0, 74.0), (90.0, -170.5, 74.0)
    ),
    *riding("VGR", (66.0, -166.0, 74.0), (50.0, -158.0, 78.0), (46.2, -155.9, 95.0)),
    # Out of the middle of the turntable to the clip on the back of the left profile (parts/detail_vgr.py), and from there up to the arm
    # (photos 4 and 5, gaps 0).
    *riding("vgr_rotate", (45.0, -157.0, 118.0), (36.0, -143.0, 134.0), (24.0, -127.0, 143.0), (13.0, -121.0, 150.0), (5.5, -120.0, 161.0), (3.7, -115.5, 173.0)),
    *riding("vgr_lift", (2.6, -79.5, 216.6), (12.0, -61.0, 231.0), (26.0, -62.0, 247.0), (41.0, -76.0, 262.0)),
    *riding("vgr_lift", *ARM_CLIPS),
    *riding("vgr_lift", (41.0, -278.0, 252.0)),
    # The way up into the loop stays behind when the arm goes out: the loop gets longer and flatter, not the hose.
    *riding("vgr_lift", (8.0, -322.0, 251.0), (-14.0, -331.0, 268.0)),
    *riding("vgr_extend", (-20.0, -335.0, 295.0), (-13.0, -330.0, 322.0), (5.0, -322.0, 339.0)),
    *riding("vgr_extend", (28.0, -315.0, 339.0), (45.0, -314.0, 332.0), (50.0, -313.5, 318.0), (50.0, -313.0, 280.0)),
    *riding("vgr_extend", (49.7, -313.0, 243.0), (49.7, -313.0, 232.0)),
)

# Both hoses of the crane leave the oven through slots of its black roof (frames 1 to 3) and share the clip on top of
# the crane cylinder. Between slot and clip there is one point only: with the two that photos 1 to 3 gave as well, the
# hose must go out and back when the crane is over the oven, 5 percent longer. Without them it lies within 4 mm of them. The hose of the cup comes from the cylinder pair at the foot of the oven, hangs in a clip under
# the roof (web still DAqP 1:04), and ends in a wide loop on the front of the crane.
MPO_VACUUM_FLEX = (
    *riding("MPO", over_nipple(MPO_VACUUM_CYLINDER), lead_end(MPO_VACUUM_CYLINDER)),
    *riding("MPO", (7.0, 211.0, 125.0), (13.0, 209.0, 155.0), (20.0, 202.0, 180.0), (36.0, 196.0, 189.0), (58.0, 197.0, 186.0), (88.0, 199.0, 184.0)),
    *riding(
        "MPO",
        (116.0, 190.0, 184.0),
        (127.0, 172.0, 192.0),
        (129.0, 166.0, 206.0),
        (137.0, 166.0, 233.0),
    ),
    *riding("mpo_crane_travel", (219.0, 144.0, 275.5)),
    # The loop goes down with the cup.
    *riding("mpo_crane_lower", (243.0, 114.5, 272.0), (249.0, 97.0, 269.5), (258.0, 83.0, 259.0)),
    *riding("mpo_crane_lower", (269.0, 76.0, 245.0), (279.0, 79.0, 229.0), (280.0, 85.0, 219.0), (275.0, 97.0, 214.0), (268.5, 114.0, 214.0)),
    *riding("mpo_crane_lower", (259.0, 131.0, 218.0), (250.0, 139.0, 216.0), (243.0, 141.0, 206.0), (241.5, 141.0, 192.0)),
)
# From its valve through the clip on the front beam of the oven to the other slot; behind the crane one upright loop
# back to the elbow of the cylinder that lowers the cup.
MPO_LOWER_FLEX = (
    *riding("MPO", over_nipple(MPO_LOWER_OUT.port), lead_end(MPO_LOWER_OUT.port)),
    *riding(
        "MPO",
        (151.5, 257.0, 96.0),
        (151.0, 252.5, 112.0),
        (143.0, 246.0, 128.0),
        (128.0, 212.0, 146.0),
        (114.0, 183.0, 154.0),
        (124.0, 184.0, 170.0),
        (128.5, 182.0, 190.0),
    ),
    *riding("MPO", (128.7, 181.5, 206.0), (137.0, 180.0, 233.0)),
    *riding("mpo_crane_travel", (219.0, 148.0, 277.0), (250.0, 115.0, 272.0), (259.0, 107.0, 276.0), (257.0, 101.0, 288.0)),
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
    *riding("mpo_turntable", (238.3, 195.2, 116.0), (231.7, 191.5, 131.0), (222.8, 184.9, 143.0), (217.6, 200.5, 153.0), (217.2, 217.5, 160.0)),
    *riding("mpo_turntable", lead_end(MPO_EJECTOR_PISTON.port), over_nipple(MPO_EJECTOR_PISTON.port)),
)

# hose node name: (group, control points)
FLEX_HOSES: dict[str, tuple[str, tuple[FlexPoint, ...]]] = {
    "hose_vgr_vacuum": ("HOSES_VGR", VGR_VACUUM_FLEX),
    "hose_mpo_vacuum": ("HOSES_MPO", MPO_VACUUM_FLEX),
    "hose_mpo_lower": ("HOSES_MPO", MPO_LOWER_FLEX),
    "hose_mpo_ejector": ("HOSES_MPO", MPO_EJECTOR_FLEX),
}


def path_of(route: Route) -> list[Point]:
    """Points of the hose centre line: over the start nipple, straight out, the via points, and back on the end nipple."""
    return [over_nipple(route.start), lead_end(route.start), *route.via, lead_end(route.end), over_nipple(route.end)]


def centre_line(route: Route) -> list[Vector]:
    """The hose centre line, evenly sampled and relaxed like a stiff hose.

    A Catmull-Rom curve through hand-placed points kinks where the points are
    unevenly spaced. Relaxing the sampled curve (each point moves halfway to
    the mean of its neighbours, SMOOTHING times) spreads every bend over about
    SPACING * sqrt(SMOOTHING) mm, which keeps the bend radius near the 15 mm that
    the hose takes. The run over each nipple and its straight lead stay fixed.
    """
    given = [Vector(point) for point in path_of(route)]
    curve, where = curves.uniform(given, SPACING / 2)
    # The spline bows the first and last span towards the next via point; over a nipple and along
    # its lead the hose is straight, so those spans are put back on the straight line.
    last = len(given) - 1
    for index, at in enumerate(where):
        if at <= 1.0:
            curve[index] = given[0].lerp(given[1], at)
        elif at >= last - 1:
            curve[index] = given[last - 1].lerp(given[last], at - (last - 1))
    line = curves.along(curve, max(2, round(curves.length(curve) / SPACING) + 1))
    head = math.ceil((OVER_NIPPLE + route.start.lead) / SPACING)
    tail = math.ceil((OVER_NIPPLE + route.end.lead) / SPACING)
    for _ in range(SMOOTHING):
        line = (
            line[:head]
            + [0.5 * line[index] + 0.25 * (line[index - 1] + line[index + 1]) for index in range(head, len(line) - tail)]
            + line[len(line) - tail :]
        )
    return line


def draw_flex(factory: bpy.types.Object, groups: dict[str, bpy.types.Object]) -> None:
    if any(joint not in bpy.data.objects for joint in PHOTO_POSE):
        # A build without the stations has no joints: the hose as in the photos.
        for name, (group, points) in FLEX_HOSES.items():
            drawn = [tuple(point) for point in curves.centripetal_spline([Vector(point.at) for point in points], SPACING)]
            kit.tube(name, groups[group], drawn, HOSE_RADIUS, "hose_blue", step=SPACING)
        return
    to_mm = factory.matrix_world.inverted()
    joint_nodes.pose(PHOTO_POSE)
    # Where each point is in the frame of its node, m: the same in every pose.
    places = {
        name: [bpy.data.objects[point.node].matrix_world.inverted() @ factory.matrix_world @ (Vector(point.at) * MM) for point in points]
        for name, (_, points) in FLEX_HOSES.items()
    }
    joint_nodes.pose({})
    for name, (group, points) in FLEX_HOSES.items():
        now = [to_mm @ bpy.data.objects[point.node].matrix_world @ place / MM for point, place in zip(points, places[name])]
        course = [tuple(point) for point in curves.centripetal_spline(now, SPACING)]
        riding = [(point.node, place / MM) for point, place in zip(points, places[name])]
        kit.flex_tube(name, groups[group], course, riding, HOSE_RADIUS, "hose_blue", step=SPACING)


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


def draw_straight(name: str, parent: bpy.types.Object, piece: Straight) -> None:
    foot, out, half = Vector(piece.foot), Vector(piece.out), STRAIGHT_HALF
    aside = Vector((half * (1.0 - abs(out.x)), half * (1.0 - abs(out.y)), half))
    ends = (foot, foot + STRAIGHT_BLOCK * out)
    low, high = (Vector(tuple(pick(a, b) for a, b in zip(*ends))) for pick in (min, max))
    kit.box(f"{name}_block", parent, tuple(low - aside), tuple(high + aside), "ft_black", bevel=0.5)
    kit.cylinder(f"{name}_nipple", parent, tuple(ends[1]), piece.port.tip, ELBOW_NIPPLE_RADIUS, "ft_black", segments=10)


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
    for name, piece in STRAIGHTS.items():
        draw_straight(name, fittings, piece)
    for name, elbow in ELBOWS.items():
        rides = elbow.node is not None and elbow.node in bpy.data.objects
        draw_elbow(name, bpy.data.objects[elbow.node] if rides else fittings, elbow, Vector(joints.BY_NAME[elbow.node].origin) if rides else Vector())
    if "vgr_lift" in bpy.data.objects:
        joint_nodes.pose(PHOTO_POSE)
        arm = bpy.data.objects["vgr_lift"]
        for index, clip in enumerate(ARM_CLIPS):
            place = arm.matrix_world.inverted() @ factory.matrix_world @ (Vector(clip) * MM) / MM
            draw_arm_clip(f"vgr_arm_clip_{index}", arm, tuple(place))
        joint_nodes.pose({})
