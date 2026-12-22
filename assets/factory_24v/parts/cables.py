"""CABLES: the electrical cables of the factory that do not belong to the PLC: grey and colour-coded flat cables, single wires with
their plugs, and the clamps, straps and clips that hold them.

This file is the wiring list: where each cable runs. How a cable is drawn is in cabling/. Points are millimetres in the frame of
the factory. Where the comment says no more, a point was triangulated in photos 1 and 3 or cut from two pictures (+-3).
"""

import bpy
import curves
import kit
import layout
from cabling import ribbon, wires
from cabling.ribbon import colours
from cabling.route import Fold, Via, layer
from mathutils import Vector

# --- Grey cables: one per adapter board, 34 wires, conductor 1 red ---------------------------------------------------

WIRES = 34
# Bottom to top in the stack, as the plugs stand in the slot: the later ones lie over the earlier ones.
STACK_ORDER = ("HBW", "SSC", "MPO", "VGR", "SLD")
# Layers of a stack do not press on each other (photo 1, front edges).
LAYER = 1.1
STACK_Y = 222.3
# The middle of the uppermost cable. Its red edge gives the same line in photos 1 and 2 when it lies at y 244, and the near
# edge at the low bar was triangulated at (-384.8, 201.1, 79.3) in photos 1 and 3. +-3.
STACK_TOP = (
    (-453.0, 219.5, 101.0),
    (-440.0, 220.0, 97.0),
    (-425.5, 220.7, 90.0),
    (-407.0, 221.6, 83.0),
    (-393.0, 222.0, 79.6),
    (-385.0, STACK_Y, 80.0),
    (-379.6, STACK_Y, 85.0),
    (-378.6, STACK_Y, 94.0),
    (-379.0, STACK_Y, 104.0),
    (-375.0, STACK_Y, 114.0),
    (-369.5, STACK_Y, 122.5),
    (-361.0, STACK_Y, 130.0),
    (-350.0, STACK_Y, 133.8),
    (-338.0, STACK_Y, 134.6),
    (-327.0, STACK_Y, 133.0),
    (-314.0, STACK_Y, 128.4),
    (-304.0, STACK_Y, 122.5),
    (-296.0, STACK_Y, 118.6),
    (-288.0, STACK_Y, 117.4),
    (-280.0, STACK_Y, 117.6),
    (-262.0, STACK_Y, 121.5),
    (-235.0, STACK_Y, 124.5),
    (-200.0, STACK_Y, 125.0),
    (-160.0, STACK_Y, 125.0),
    (-135.0, STACK_Y, 124.5),
    (-124.0, STACK_Y, 122.6),
    (-116.0, STACK_Y, 118.0),
    (-110.5, STACK_Y, 109.0),
)


def _stack(station: str, until: float) -> list:
    """The way of one grey cable from its plug on the connection board along the stack, up to x = until."""
    x, y, z = layout.RIBBON_SLOT[station]
    below = LAYER * (len(STACK_ORDER) - 1 - STACK_ORDER.index(station))
    rise = 0.5 + LAYER * STACK_ORDER.index(station)
    # Out of the plug, then over the plugs that stand before it.
    start = [(x - 0.6, y, z - 0.9), (x + 1.2, y, z + 0.1), (x + 8.0, y, z + min(rise, 0.8))]
    if station != "HBW":
        start.append((-466.0, y, z + rise + 1.4))
    return start + [point for point in layer(STACK_TOP, below) if point[0] < until]


def _into(station: str) -> tuple[float, float, float]:
    """Where a grey cable lies in the plug on its board."""
    x, y, z = layout.ST1_HEADER[station]
    return x, y, z + ribbon.CABLE_IN_PLUG


GREY = {
    # Folded under the stack between the second and the third holder, then down in a bow (photo 2).
    "HBW": (
        [*_stack("HBW", -225.0), (-193.5, STACK_Y, 119.6)],
        Fold(1.0, over=False),
        [(-193.5, 256.0, 113.5), (-193.5, 268.0, 103.0), (-193.5, 276.0, 92.5), _into("HBW"), (-193.5, 288.5, 87.6)],
    ),
    # Low behind the third holder and to the back below the MPO cable, clear of the model headers, which photo 1 shows; then
    # on a slant over its own board to the plug (photo 2: the -X edge at z 95 runs from (-86, 272) to (-61, 305)). +-6.
    "SSC": (
        [*_stack("SSC", -112.0), (-109.5, STACK_Y, 96.0), (-105.5, STACK_Y, 81.0), (-98.0, STACK_Y, 74.0), (-86.0, STACK_Y, 73.5)],
        Fold(1.5),
        [
            Via((-85.5, 250.0, 80.0), (1.0, 0.0, 0.0)), Via((-84.5, 266.0, 91.0), (1.0, -0.1, 0.0)), Via((-75.0, 283.0, 97.5), (0.85, -0.5, 0.0)), Via((-60.0, 299.0, 96.5), (0.75, -0.6, 0.0)), Via((-44.0, 312.0, 94.0), (0.85, -0.5, 0.0)),
            Via((-34.0, 320.0, 90.5), (1.0, -0.1, 0.0)), Via(_into("SSC"), (1.0, 0.0, 0.0)), Via((-31.5, 332.5, 88.1), (1.0, 0.0, 0.0)),
        ],
    ),
    # Two folds bring it to the back; then it climbs over the clamp on the compressor of the oven (photos 1 and 2). Behind the
    # clamp it is hidden on our pictures; the fold at its board is that of the official picture from above.
    "MPO": (
        [*_stack("MPO", -114.0), (-111.5, STACK_Y, 98.0), (-109.0, 222.6, 88.0), (-88.0, 225.0, 85.0)],
        Fold(4.0),
        [(-85.0, 261.5, 110.0), (-82.0, 297.0, 102.0)],
        Fold(4.0),
        [(-45.0, 297.5, 107.0), (-14.0, 298.5, 114.0), (18.0, 299.5, 123.5), (45.0, 300.5, 129.5), (66.0, 301.0, 129.9), (81.0, 299.5, 129.7), (100.0, 295.0, 124.0), (132.0, 287.0, 106.0), (169.5, 277.0, 95.5)],
        Fold(1.0),
        [(169.5, 306.0, 91.5), _into("MPO"), (169.5, 318.0, 90.1)],
    ),
    # Below the SLD cable through the aisle and under the strut; then back to its board as a square loop (frames 17, 19, 21).
    "VGR": (
        [*_stack("VGR", -112.0), (-109.0, STACK_Y, 101.0), (-88.5, 221.5, 87.0)],
        Fold(1.5, over=False),
        [Via((-88.0, 180.0, 82.0), (-0.88, 0.0, 0.47)), Via((-91.0, 125.0, 71.5), (-0.95, 0.0, 0.3)), Via((-93.5, 88.0, 65.5), (-0.95, 0.0, 0.3)), Via((-93.0, 50.0, 72.5), (-0.92, 0.0, 0.38)), Via((-88.0, 18.0, 91.0), (-0.92, 0.0, 0.38)), Via((-87.5, -18.5, 95.5), (-0.92, 0.0, 0.38))],
        Fold(7.0, over=False),
        [(-45.0, -18.5, 84.5), (-20.0, -18.5, 87.0), (28.5, -18.5, 86.0)],
        Fold(3.0),
        [(28.5, 12.0, 90.0), (28.5, 22.0, 89.0), _into("VGR"), (28.5, 35.5, 87.2)],
    ),
    # In one free span to the sorting line, past its header and back in a U (photos 1 and 3, frames 15 and 17).
    "SLD": (
        [*_stack("SLD", -112.0), (-108.0, STACK_Y, 102.0), (-87.0, 221.5, 88.0)],
        Fold(2.0),
        [Via((-87.5, 180.0, 86.0), (-0.86, 0.0, 0.5)), Via((-90.0, 125.0, 75.0), (-0.93, 0.0, 0.36)), Via((-92.5, 88.0, 69.0), (-0.95, 0.0, 0.3)), Via((-91.0, 50.0, 77.0), (-0.88, 0.0, 0.47)), Via((-86.0, 18.0, 97.0), (-0.89, 0.0, 0.45)), Via((-81.0, -17.0, 98.9), (-0.89, 0.0, 0.45))],
        Fold(2.0),
        [
            (-42.0, -19.0, 88.0),
            (-21.0, -18.8, 92.0),
            (-2.0, -19.0, 102.5),
            (15.0, -19.0, 105.5),
            (45.0, -18.5, 102.8),
            (100.0, -19.5, 99.8),
            Via((134.0, -20.0, 101.8), (0.0, 1.0, -0.1)),
            Via((175.0, -20.5, 102.8), (0.0, 1.0, -0.17)),
            Via((209.0, -21.0, 104.6), (0.0, 1.0, -0.12)),
            (223.0, -21.5, 103.6),
            (231.5, -21.5, 100.2),
            (234.8, -21.5, 94.8),
            (231.5, -21.5, 89.6),
            (226.0, -21.5, 87.7),
            _into("SLD"),
            (214.0, -21.5, 87.4),
        ],
    ),
}


# Up to here a cable lies in the stack, below the later ones.
STACKED_TO_X = {"HBW": -215.0, "SSC": -125.0, "MPO": -125.0, "VGR": -125.0, "SLD": None}

# Narrow one from the environment sensor to the socket EXT1 of the TXT: ten wires (photos 1 and 3). It hangs down before
# the post of the sensor, turns below it to the clip, and lies in two folds on the board. +-2.
SENSOR_CABLE = (
    [
        Via((-236.5, -268.0, 143.5), (0.8, 0.6, 0.0)), Via((-237.0, -272.0, 137.0), (0.75, 0.65, 0.0)), Via((-237.6, -274.0, 122.0), (0.7, 0.7, 0.0)), Via((-237.2, -273.0, 102.0), (0.7, 0.7, 0.0)), Via((-235.8, -268.0, 84.0), (0.85, 0.5, 0.0)),
        (-234.5, -259.0, 73.8), (-233.0, -245.5, 72.8),
    ],
    Fold(3.0),
    [(-203.0, -249.5, 79.0), (-190.0, -252.5, 77.5), (-172.0, -253.0, 75.6), (-145.0, -251.0, 75.4), (-122.6, -250.0, 74.6)],
    Fold(2.0, over=False),
    [(-122.4, -276.4, 65.0)],
    Fold(2.0),
    [(-108.0, -275.5, 64.6), (-102.5, -274.0, 71.0), (-100.0, -273.2, 79.0), (-93.6, -273.0, 82.0)],
)
# Its plugs: on the face of the sensor and in the side of the TXT (photos 1 and 3).
SENSOR_PLUGS = (((-237.0, -273.5, 139.5), (-224.5, -260.0, 152.5), "connector"), ((-98.5, -281.0, 76.5), (-93.5, -264.5, 86.5), "connector"))

# --- Colour-coded cables: from the model headers of the boards --------------------------------------------------------


def _header(station: str, index: int) -> tuple[float, float, float]:
    x, y, z = layout.MODEL_HEADERS[station][index]
    return x, y, z + ribbon.CABLE_IN_PLUG


# Fourteen wires each: photo 1 shows one white and one blue wire in each of the two that lie side by side at the warehouse,
# and 17.8 mm across the pack at the sorting line.
FOURTEEN = colours(0, 14)
(_, HBW_HEADER_Y, HBW_Z), PACK_Z = _header("HBW", 0), 72.6
SLD_X, _, SLD_Z = _header("SLD", 0)

CODED = {
    # The pack of the warehouse, x -200 .. -163 (photos 1 and 2, frames 11 and 21). One cable folds below the rack to the
    # crane, the other narrows to a bundle that goes on to the red block at the conveyor.
    "HBW_crane": (
        [(-209.0, HBW_HEADER_Y + 3.0, HBW_Z), (-205.0, HBW_HEADER_Y - 6.0, HBW_Z), (-195.0, 210.0, 80.0), (-190.8, 194.0, PACK_Z), (-190.6, 150.0, PACK_Z), (-190.8, 10.0, PACK_Z), (-190.0, -38.0, PACK_Z)],
        Fold(1.6),
        [(-277.5, -38.0, PACK_Z)],
        Fold(1.6),
        [(-272.0, -70.0, PACK_Z)],
    ),
    "HBW_conveyor": (
        [
            (-176.8, HBW_HEADER_Y + 3.0, HBW_Z), (-176.0, HBW_HEADER_Y - 6.0, HBW_Z), (-173.0, 210.0, 80.0), (-172.0, 194.0, PACK_Z), (-172.2, 150.0, PACK_Z), (-172.4, 10.0, PACK_Z),
            Via((-171.6, -4.0, PACK_Z), (1.0, 0.0, 0.1)), Via((-169.5, -22.0, 74.0), (0.9, 0.0, 0.4)),
        ],
    ),
    # Below the turntable of the gripper robot, up between tower and valve, and down to its board under the SLD cable (photo 3
    # and frame 28: (96.6, -136.9, 89.7) and (88, -101, 112)), moved out by 4 and down by
    # up to 9 so that the tower clears it when it turns. The rest of its way is an estimate.
    "VGR": (
        [(60.0, -152.0, 72.4), (100.5, -152.0, 72.8)],
        Fold(1.6),
        [(101.0, -138.0, 82.5), (98.5, -121.0, 94.0), (92.5, -102.0, 100.0), (85.0, -84.0, 97.0), (72.0, -62.0, 87.0), (56.0, -42.0, 82.0), (45.0, -30.0, 86.5), (42.7, -21.0, 87.6)],
    ),
    # Both cables of the sorting line fold into one pack beside the board, go round its front corner in a flat bow, and end at
    # the first clip below the bins (photos 1 and 3, +-2).
    "SLD_1": (
        [(SLD_X - 3.0, -4.8, SLD_Z), (SLD_X + 7.0, -5.2, SLD_Z + 2.4), (SLD_X + 14.0, -6.0, SLD_Z + 5.4), (294.7, -6.8, 93.0)],
        Fold(3.0, over=False),
        [(292.4, -45.0, 84.0), (291.0, -62.0, 79.5), (290.8, -88.6, 74.4)],
        Fold(2.0),
        [(262.0, -91.0, 75.8), (245.0, -92.5, 78.0), (228.0, -91.5, 76.5), (215.0, -90.4, 75.6)],
        Fold(3.0, over=False),
        [(215.5, -108.0, 75.6), Via((219.0, -121.0, 76.4), (0.8, 0.0, 0.6))],
    ),
    "SLD_2": (
        [(SLD_X - 3.0, -38.0, SLD_Z), (SLD_X + 7.0, -38.4, SLD_Z + 1.6), (SLD_X + 12.0, -39.5, SLD_Z + 2.0), (291.0, -42.0, 87.0)],
        Fold(6.0, over=False),
        [(290.4, -62.0, 78.0), (290.2, -87.4, 73.0)],
        Fold(4.2),
        [(262.0, -89.8, 77.0), (245.0, -91.2, 79.3), (228.0, -90.5, 77.9), (216.0, -89.4, 76.9)],
        Fold(5.4, over=False),
        [(216.5, -108.0, 73.6), Via((220.0, -121.0, 74.6), (0.8, 0.0, 0.6))],
    ),
    # From the board of the camera station up to its lamps, and to the delivery station: through the clip at the corner of the
    # oven, beside the strut, under the SLD cable, and through three clips along the gripper plate (photos 1 and 3, +-3).
    "SSC_lamps": (
        [Via(at, (1.0, 0.0, 0.0)) for at in ((-48.0, 276.0, 88.1), (-48.0, 269.0, 88.5), (-48.8, 264.0, 94.0), (-49.2, 263.0, 110.0), (-47.0, 267.0, 140.0), (-45.0, 270.0, 170.0), (-43.3, 271.6, 200.0), (-42.8, 271.6, 218.0))],
    ),
    "delivery": (
        [
            Via((-70.0, 244.0, 80.0), (1.0, 0.0, 0.0)), Via((-58.0, 222.0, 88.0), (0.9, 0.0, 0.4)), Via((-40.0, 191.0, 90.0), (0.6, 0.0, 0.8)), Via((-37.0, 170.0, 82.0), (0.9, 0.0, 0.4)),
            Via((-35.6, 140.0, 74.0), (1.0, 0.0, 0.2)), Via((-35.2, 105.0, 67.0), (1.0, 0.0, 0.2)), Via((-35.2, 60.0, 66.0), (1.0, 0.0, 0.2)), Via((-35.0, 5.0, 67.0), (0.9, 0.0, 0.4)), Via((-34.8, -30.0, 73.0), (0.7, 0.0, 0.7)),
            Via((-34.0, -44.0, 76.5), (0.5, 0.2, 0.8)), Via((-24.0, -56.0, 75.5), (0.6, 0.5, 0.6)), Via((-11.0, -67.0, 75.0), (0.6, 0.3, 0.7)), Via((-8.2, -78.0, 74.5), (0.6, 0.0, 0.8)), Via((-8.6, -110.0, 74.5), (0.9, 0.0, 0.4)),
            Via((-8.6, -143.0, 74.0), (0.6, 0.0, 0.8)), Via((-3.0, -166.0, 76.5), (0.9, 0.2, 0.3)), Via((1.0, -181.0, 76.5), (1.0, 0.2, 0.2)), Via((4.6, -194.0, 74.5), (1.0, 0.1, 0.1)),
            Via((7.6, -212.0, 73.4), (1.0, 0.0, 0.1)), Via((9.0, -231.0, 73.6), (1.0, 0.0, 0.1)), Via((8.0, -247.0, 78.5), (1.0, 0.0, 0.2)), Via((7.5, -258.0, 79.0), (1.0, 0.0, 0.2)),
        ],
    ),
}
# Wires of a coded cable, brown first; the others have fourteen.
CODED_WIRES = {"SSC_lamps": colours(0, 10), "delivery": colours(0, 9)}


# --- Single wires ----------------------------------------------------------------------------------------------------

# Two wires that lie together wind round each other about once in this length (photo 3, estimate).
WIRE_LAY = 160.0
# name: (colours, points). Matched between photos 1 and 3, most gaps below 0.5 mm; where a wire runs in the plane of both
# cameras its ends are measured and the middle lies in the plane of the part behind it.
BUNDLES = {
    # Along the foot of the bins, through the three clips of the CAD.
    "SLD_trunk": (
        ("white", "blue", "violet", "white", "black", "orange", "brown", "green", "orange", "grey"),
        ((219.6, -119.0, 75.6), (220.0, -128.0, 76.5), (219.6, -145.0, 73.6), (218.0, -160.0, 74.6), (217.4, -177.0, 77.0), (217.0, -200.0, 75.6), (216.8, -222.0, 76.0), (215.4, -238.0, 79.0)),
    ),
    "SLD_front": (("white", "black", "violet", "white"), ((215.4, -238.0, 79.5), (213.0, -252.0, 82.0), (208.0, -267.0, 84.0), (203.0, -283.0, 82.0))),
    "SLD_sensor_1": (("orange", "yellow"), ((219.0, -126.0, 79.5), (226.0, -121.0, 84.0), (236.3, -124.0, 96.0), (244.6, -129.3, 104.4), (252.1, -131.0, 109.0), (258.0, -128.5, 112.0), (261.0, -124.9, 111.4))),
    "SLD_lamp_2": (
        ("orange", "brown"),
        ((219.0, -174.0, 79.0), (220.5, -186.0, 80.0), (225.0, -194.0, 85.0), (233.0, -198.5, 93.0), (242.1, -199.2, 99.9), (250.6, -197.3, 107.6), (255.7, -192.4, 111.2), (259.4, -186.0, 111.6)),
    ),
    "SLD_sensor_2": (
        ("green", "blue"),
        ((213.0, -181.0, 75.0), (213.4, -190.0, 77.5), (222.0, -198.0, 85.0), (241.1, -200.5, 100.7), (257.3, -198.7, 107.7), (267.5, -194.2, 109.4), (274.3, -188.0, 113.2)),
    ),
    "SLD_lamp_3": (("violet", "grey"), ((215.6, -240.0, 81.0), (219.0, -251.0, 84.0), (229.0, -257.0, 92.0), (241.9, -258.5, 102.0), (249.0, -257.5, 109.0), (255.0, -253.0, 111.8), (259.1, -245.7, 112.4))),
    "SLD_sensor_3": (("brown", "white"), ((216.0, -240.0, 80.0), (220.0, -252.0, 83.0), (231.0, -259.5, 92.0), (247.8, -260.5, 105.0), (263.5, -257.1, 110.9), (271.4, -252.0, 113.0), (275.5, -245.6, 113.3))),
    # From the board past the tunnel up to the light barrier at the belt (photos 1 and 3, frame 14).
    "SLD_barrier": (
        ("orange", "yellow", "orange", "brown"),
        ((292.0, -46.0, 88.5), (301.0, -46.5, 89.0), (306.5, -39.0, 93.0), (308.5, -26.0, 108.0), (307.0, -13.7, 118.5), (301.5, 5.0, 123.0), (302.0, 22.0, 119.0), (300.0, 37.0, 114.0), (292.0, 47.0, 116.0), (286.4, 51.0, 125.0),
         (285.1, 54.8, 133.8), (286.1, 56.0, 146.3), (289.9, 55.2, 157.6), (295.0, 53.8, 163.6), (301.0, 52.0, 163.5)),
    ),
    "SLD_tunnel": (("green", "blue"), ((300.0, -60.0, 78.0), (304.0, -82.0, 75.0), (312.0, -98.0, 74.0), (325.0, -101.0, 74.5), (338.0, -92.0, 78.0))),
    # Motor that turns the gripper robot: from the switch of the turntable and to the plugs beside the ribbon (photo 1 with
    # frames 17 and 28; the strip cut at the height of the motor, 108).
    "VGR_switch": (("orange", "white"), ((16.5, -92.0, 117.0), (20.0, -86.0, 121.0), (28.0, -72.0, 121.0), (36.0, -56.0, 118.0), (41.5, -47.0, 113.0), (42.0, -40.0, 112.0))),
    "VGR_motor_1": (("white", "grey"), ((49.0, -83.0, 113.0), (53.0, -86.0, 114.0), (62.0, -80.0, 114.0), (71.0, -74.0, 113.0), (78.0, -63.0, 112.0), (80.5, -54.0, 110.0))),
    "VGR_motor_2": (("yellow", "green"), ((33.7, -39.5, 112.5), (37.0, -35.5, 110.5), (48.0, -36.5, 107.5), (62.0, -42.0, 105.0), (74.0, -48.0, 101.0), (80.0, -52.0, 96.0))),
    # Delivery station: across the front of the bay (photos 1 and 3), and the pair of its light barrier.
    "DPS_strip": (
        ("white", "blue", "blue", "green", "violet", "white"),
        ((7.5, -258.0, 78.5), (7.0, -266.0, 78.0), (8.0, -272.0, 80.0), (14.0, -272.0, 83.0), (20.0, -271.5, 83.6), (30.0, -274.0, 81.0), (52.0, -274.6, 80.0), (78.0, -277.0, 80.5), (90.0, -276.0, 82.0), (98.0, -268.0, 84.0)),
    ),
    "DPS_plug_A1": (("red", "white"), ((112.0, -250.0, 100.0), (106.0, -246.0, 104.5), (96.0, -246.0, 103.0), (90.0, -250.0, 97.0), (91.0, -256.0, 91.0), (95.0, -260.0, 88.0))),
    "TXT_supply_1": (("green", "yellow"), ((-20.5, -251.0, 99.5), (-17.5, -245.0, 97.5), (-12.6, -235.0, 90.5), (-5.0, -231.4, 87.6), (1.9, -233.0, 84.0), (6.0, -240.0, 80.0), (7.5, -248.0, 78.0))),
    "TXT_supply_2": (("yellow", "green"), ((-13.0, -254.0, 101.5), (-10.0, -259.0, 101.0), (-4.0, -258.5, 97.0), (1.5, -255.5, 90.0), (3.0, -262.0, 86.0), (4.0, -268.0, 81.0))),
    # Warehouse: photoresistor on the environment sensor, down to the clip and on to the TXT.
    "HBW_photoresistor": (
        ("green", "brown"),
        ((-196.5, -254.0, 167.5), (-191.0, -253.0, 164.0), (-189.0, -252.0, 150.0), (-190.5, -252.0, 124.0), (-190.0, -252.5, 105.0), (-187.0, -253.0, 90.0), (-181.0, -254.0, 80.0), (-172.0, -256.0, 77.4),
         (-164.0, -258.0, 76.0), (-150.0, -266.0, 74.8), (-135.0, -273.7, 72.0), (-122.9, -282.1, 72.0), (-115.2, -290.9, 76.5), (-108.2, -296.5, 87.0), (-97.1, -299.5, 99.6), (-86.0, -298.0, 104.0)),
    ),
    "HBW_roof": (
        ("green", "brown"),
        ((-246.0, -122.0, 208.0), (-239.0, -123.0, 219.0), (-224.0, -126.0, 228.2), (-207.2, -121.7, 231.1), (-190.6, -113.6, 228.7), (-176.6, -108.6, 223.6), (-162.5, -105.5, 215.5), (-150.7, -106.0, 209.5), (-141.4, -113.0, 208.5), (-137.0, -119.0, 208.0)),
    ),
    "HBW_barrier_left": (
        ("orange", "brown"),
        ((-244.0, -199.0, 203.0), (-247.0, -203.0, 203.0), (-251.1, -210.0, 195.8), (-258.0, -214.0, 177.4), (-259.5, -217.0, 158.0), (-252.0, -219.0, 146.0), (-240.0, -218.0, 142.0), (-229.0, -214.0, 139.0)),
    ),
    "HBW_barrier_right": (
        ("green", "blue", "blue"),
        ((-144.6, -204.4, 211.0), (-146.5, -208.0, 204.0), (-146.0, -208.5, 185.0), (-143.5, -208.0, 163.0), (-142.0, -206.5, 143.0), (-141.5, -205.6, 127.0), (-137.0, -207.0, 113.0), (-130.0, -210.0, 104.0), (-123.0, -213.0, 93.0), (-122.0, -217.0, 82.0), (-128.0, -221.0, 74.0), (-137.0, -224.0, 74.0)),
    ),
    "HBW_motor": (("white", "black"), ((-131.0, -227.0, 91.0), (-124.0, -224.0, 91.0), (-120.0, -222.0, 85.0), (-122.0, -223.0, 79.0), (-131.0, -225.0, 76.0), (-141.0, -227.0, 76.0))),
    "HBW_pack_end": (
        ("brown", "orange", "yellow", "white", "blue", "orange", "brown", "red", "yellow", "white", "green", "orange", "black", "grey"),
        ((-170.0, -18.0, 74.2), (-168.0, -30.0, 74.6), (-164.5, -48.0, 75.2), (-160.5, -66.0, 77.0), (-157.8, -79.0, 79.5)),
    ),
    "HBW_conveyor": (
        ("orange", "yellow", "brown", "white", "blue", "orange", "brown"),
        ((-157.5, -80.0, 80.0), (-158.0, -92.0, 77.0), (-160.0, -107.0, 73.6), (-158.0, -130.0, 73.6), (-151.0, -165.0, 73.8), (-144.0, -195.0, 75.0), (-142.0, -232.0, 76.0), (-141.0, -243.0, 75.0), (-146.0, -249.5, 74.0), (-160.0, -250.5, 73.8), (-172.0, -251.0, 74.0)),
    ),
    # From the limit switch at the front end of the crane rails along the edge of the plate.
    "HBW_limit_switch": (
        ("red", "brown"),
        ((-331.0, -246.5, 119.0), (-331.0, -247.5, 113.0), (-328.8, -250.0, 104.7), (-323.8, -255.5, 92.0), (-315.2, -262.0, 84.0), (-306.8, -264.5, 78.0), (-296.0, -263.0, 74.0), (-279.9, -258.0, 72.6), (-264.8, -254.0, 73.0), (-253.5, -254.0, 76.0), (-246.0, -257.0, 80.5), (-240.0, -252.0, 77.0), (-232.0, -240.0, 74.0)),
    ),
    "HBW_front": (("orange", "yellow", "brown", "white"), ((-172.0, -251.0, 74.0), (-186.0, -247.5, 74.5), (-200.0, -243.0, 75.5), (-215.0, -238.0, 76.0), (-228.0, -236.0, 75.0))),
    # Camera station: from the clip at the corner of the oven up to its lamps (photos 1 and 3).
    "SSC_corner": (("brown", "red"), ((-38.0, 190.0, 96.0), (-34.0, 194.0, 104.0), (-31.5, 197.0, 118.0), (-31.0, 199.0, 135.0), (-29.0, 199.0, 148.0), (-24.0, 196.0, 154.0), (-22.0, 195.0, 163.0), (-27.0, 200.0, 180.0))),
    "SSC_green": (("green",), ((-58.0, 262.0, 97.0), (-48.0, 250.0, 101.0), (-40.0, 235.0, 101.0), (-36.0, 215.0, 98.0), (-36.0, 192.0, 92.0))),
}

# White USB cable along the strut (photo 1 with photo 3, gaps 0.7 and 0.9): radius as in parts/electronics.py.
USB_WHITE = ((-92.0, 214.0, 69.0), (-79.0, 206.0, 71.5), (-67.5, 195.4, 73.6), (-57.4, 163.0, 78.0), (-57.0, 140.0, 76.0), (-61.5, 112.0, 69.0), (-62.8, 60.0, 69.0), (-62.5, 10.0, 72.0), (-61.5, -20.0, 73.0), (-60.5, -40.0, 70.0))

# name: (middle, way that its wire leaves, colour). Triangulated in photos 1 and 3, gaps up to 1.8.
PLUGS = {
    "SLD_lamp_1": ((250.0, -122.0, 104.0), (0.0, 0.0, 1.0), "plug_green"),
    "SLD_sensor_1": ((261.2, -124.0, 106.0), (0.0, 0.0, 1.0), "ft_red"),
    "SLD_lamp_2": ((250.8, -187.1, 104.5), (0.0, 0.0, 1.0), "plug_green"),
    "SLD_lamp_2_red": ((259.7, -185.2, 106.5), (0.0, 0.0, 1.0), "ft_red"),
    "SLD_sensor_2_red": ((267.0, -185.8, 107.5), (0.0, 0.0, 1.0), "ft_red"),
    "SLD_sensor_2": ((274.3, -186.4, 107.5), (0.0, 0.0, 1.0), "plug_green"),
    "SLD_lamp_3": ((249.5, -247.3, 107.0), (0.0, 0.0, 1.0), "plug_green"),
    "SLD_lamp_3_red": ((259.2, -245.0, 107.0), (0.0, 0.0, 1.0), "ft_red"),
    "SLD_sensor_3_red": ((267.4, -245.2, 108.0), (0.0, 0.0, 1.0), "ft_red"),
    "SLD_sensor_3": ((275.5, -245.0, 108.0), (0.0, 0.0, 1.0), "plug_green"),
    "VGR_strip_back_1": ((49.1, -78.0, 113.2), (0.0, -1.0, 0.0), "plug_green"),
    "VGR_strip_back_2": ((43.3, -78.0, 113.2), (0.0, -1.0, 0.0), "ft_red"),
    "VGR_strip_back_3": ((34.5, -78.0, 113.2), (0.0, -1.0, 0.0), "plug_green"),
    "VGR_strip_front_1": ((48.2, -46.0, 113.2), (0.0, 1.0, 0.0), "plug_green"),
    "VGR_strip_front_2": ((42.1, -46.0, 113.2), (0.0, 1.0, 0.0), "ft_red"),
    "VGR_strip_front_3": ((33.7, -46.0, 113.2), (0.0, 1.0, 0.0), "plug_green"),
    "VGR_motor_green": ((82.8, -54.1, 103.6), (1.0, 0.0, 0.0), "plug_green"),
    "VGR_motor_blue": ((82.6, -53.9, 96.8), (1.0, 0.0, 0.0), "ft_blue"),
    "TXT_supply_red": ((-20.5, -254.0, 94.0), (0.0, 0.0, 1.0), "ft_red"),
    "TXT_supply_green": ((-13.2, -254.3, 95.0), (0.0, 0.0, 1.0), "plug_green"),
    "TXT_input_red": ((-86.2, -295.4, 97.0), (0.0, 0.0, 1.0), "ft_red"),
    "TXT_input_green": ((-79.2, -295.2, 97.0), (0.0, 0.0, 1.0), "plug_green"),
    "DPS_red": ((106.4, -252.0, 95.0), (0.0, 0.0, 1.0), "ft_red"),
    "DPS_green_1": ((116.6, -252.0, 95.0), (0.0, 0.0, 1.0), "plug_green"),
    "DPS_green_2": ((121.6, -252.0, 95.0), (0.0, 0.0, 1.0), "plug_green"),
    "HBW_photoresistor_green": ((-203.4, -250.5, 167.6), (1.0, 0.0, 0.0), "plug_green"),
    "HBW_photoresistor_red": ((-203.1, -257.9, 165.4), (1.0, 0.0, 0.0), "ft_red"),
    "HBW_back_left_red": ((-251.3, -124.8, 202.0), (0.0, 0.0, 1.0), "ft_red"),
    "HBW_back_left_green": ((-243.8, -124.6, 201.0), (0.0, 0.0, 1.0), "plug_green"),
    "HBW_back_right_green": ((-145.6, -119.4, 202.0), (0.0, 0.0, 1.0), "plug_green"),
    "HBW_back_right_red": ((-136.7, -120.3, 203.0), (0.0, 0.0, 1.0), "ft_red"),
    "HBW_front_left_red": ((-253.3, -198.9, 197.5), (0.0, 0.0, 1.0), "ft_red"),
    "HBW_front_left_green": ((-243.9, -198.5, 197.0), (0.0, 0.0, 1.0), "plug_green"),
    "HBW_front_right_green": ((-144.6, -204.4, 205.0), (0.0, 0.0, 1.0), "plug_green"),
    "HBW_front_right_red": ((-136.8, -201.4, 200.2), (0.0, 0.0, 1.0), "ft_red"),
    "HBW_motor_green": ((-137.4, -213.2, 91.2), (1.0, 0.0, 0.0), "plug_green"),
    "HBW_limit_switch_red": ((-333.3, -245.0, 125.4), (0.7, 0.0, -0.4), "ft_red"),
    "HBW_limit_switch_green": ((-336.1, -251.5, 124.1), (0.7, 0.0, -0.4), "plug_green"),
    "HBW_motor_red": ((-137.0, -227.1, 90.9), (1.0, 0.0, 0.0), "ft_red"),
}

# --- Cables of the crane ----------------------------------------------------------------------------------------------

# At home, against its switches, as in photos 1 and 2 and as the model is exported. The points that both photos show were
# triangulated; those of the lift motor are seen in photo 1 only and lie in the plane of its terminal strip, y -256.
CRANE_BUNDLES = {
    "hbw_travel": {
        # In front of the block of the arm that presses the switch and passes behind these wires on its way down.
        "limit_switch_1": (("orange", "red"), ((-307.0, -162.6, 331.0), (-300.0, -170.0, 339.0), (-295.0, -180.0, 344.0), (-289.5, -190.5, 346.0), (-291.3, -191.5, 337.0), (-295.7, -191.5, 325.0), (-306.2, -191.5, 310.9), (-320.6, -192.0, 296.0), (-326.0, -204.0, 299.0), (-322.0, -211.0, 306.0))),
        "limit_switch_2": (("brown", "orange"), ((-322.0, -211.0, 306.0), (-315.0, -215.0, 304.0), (-306.7, -218.0, 295.3), (-305.7, -224.0, 282.3), (-310.0, -232.0, 275.0), (-316.0, -243.0, 281.0), (-318.8, -250.0, 291.2))),
        "strip_green": (("green",), ((-330.8, -256.0, 318.8), (-340.5, -256.0, 307.0), (-350.4, -256.5, 287.8), (-358.2, -257.0, 267.4), (-362.8, -257.0, 249.0), (-364.0, -256.0, 236.5))),
        "strip_red": (("red",), ((-329.0, -256.0, 311.7), (-337.3, -257.0, 302.4), (-342.6, -257.0, 287.9), (-349.6, -258.0, 267.5), (-357.0, -258.0, 251.3), (-364.0, -256.0, 236.5))),
        "strip_yellow": (
            ("yellow",),
            ((-335.0, -257.0, 305.0), (-344.4, -259.0, 284.9), (-344.4, -260.0, 273.8), (-340.6, -260.0, 264.4), (-343.9, -260.0, 246.9), (-352.0, -260.0, 230.6), (-360.6, -259.0, 222.2), (-361.1, -258.0, 230.5), (-352.7, -258.0, 246.7), (-339.2, -258.0, 264.4), (-324.4, -257.0, 280.1), (-316.4, -256.0, 283.3)),
        ),
        "strip_low": (("green", "brown"), ((-361.4, -256.0, 239.9), (-343.8, -256.0, 259.0), (-328.9, -256.0, 271.9), (-318.3, -256.0, 278.2))),
        "strip_supply": (("orange", "yellow", "orange"), ((-316.7, -255.0, 298.8), (-314.5, -255.0, 291.2), (-315.3, -254.0, 279.3), (-319.0, -253.0, 262.0))),
        "strip_white": (("white", "white"), ((-325.0, -255.0, 271.0), (-321.0, -257.0, 264.7), (-323.0, -258.0, 254.0), (-330.2, -257.0, 246.2), (-335.4, -256.0, 243.9))),
        "motor_loop": (("orange",), ((-327.0, -256.0, 226.0), (-329.5, -257.0, 214.2), (-331.5, -258.0, 200.3), (-339.2, -258.0, 185.8), (-350.4, -258.0, 176.1), (-360.5, -258.0, 173.2), (-366.5, -258.0, 182.6), (-367.0, -258.0, 203.6), (-364.0, -257.0, 232.9))),
        "motor_lead": (("brown", "orange"), ((-327.0, -256.0, 226.0), (-340.5, -258.0, 217.7), (-351.2, -258.0, 216.3), (-357.2, -258.0, 221.1), (-362.1, -257.0, 235.3))),
    },
    "hbw_lift": {
        "fork_motor_green": (("orange",), ((-445.0, -166.0, 358.5), (-445.0, -162.9, 356.0), (-443.0, -157.3, 344.4), (-441.0, -151.7, 332.5), (-438.0, -147.9, 319.2), (-435.0, -146.9, 303.7), (-433.5, -147.0, 286.0))),
        "fork_motor_red": (("red",), ((-456.0, -166.0, 359.5), (-452.0, -159.8, 356.0), (-448.0, -154.7, 344.4), (-444.0, -149.6, 332.0), (-440.0, -146.4, 319.3), (-436.0, -145.5, 304.1), (-433.5, -146.0, 286.0))),
        "fork_loop": (("yellow", "yellow"), ((-433.5, -146.5, 284.0), (-430.0, -148.5, 289.0), (-430.0, -152.3, 291.0), (-430.0, -153.9, 294.0), (-430.0, -152.2, 296.6), (-431.0, -148.5, 296.0), (-433.0, -146.5, 288.0))),
        # In a loop below the clip and in a shallow sag under the arm to its other end (photo 2; web still sM57 1:47).
        "fork_arm": (
            ("orange", "yellow", "brown", "orange", "white", "yellow"),
            ((-433.5, -147.0, 283.0), (-430.0, -147.2, 270.0), (-428.0, -147.4, 257.0), (-424.0, -146.5, 249.6), (-416.0, -145.0, 247.0), (-396.0, -147.0, 243.0), (-365.0, -150.0, 241.0), (-335.0, -152.0, 243.0), (-312.0, -153.0, 246.5)),
        ),
        "fork_switch": (("yellow", "green"), ((-436.0, -145.6, 278.0), (-438.5, -146.5, 270.0), (-436.0, -149.5, 265.5))),
        # In the plane x -362: photo 3 does not show it, so it hangs behind the mast.
        "fork_pair": (
            ("white", "black"),
            ((-362.0, -134.0, 267.1), (-362.0, -128.5, 260.8), (-362.0, -124.7, 248.2), (-362.0, -124.6, 235.5), (-362.0, -128.7, 225.8), (-362.0, -134.8, 222.5), (-362.0, -143.9, 226.3), (-362.0, -149.6, 232.0), (-362.0, -151.2, 237.6), (-360.0, -149.5, 242.0)),
        ),
    },
}
CRANE_PLUGS = {
    "hbw_travel": {
        "limit_switch": ((-312.6, -162.4, 330.6), (1.0, 0.0, 0.0), "plug_green"),
        "strip_1": ((-318.0, -256.0, 336.0), (-0.3, -0.2, 0.6), "plug_green"),
        "strip_2": ((-326.6, -256.0, 318.0), (-1.0, 0.0, 0.3), "ft_red"),
        "strip_3": ((-329.0, -256.0, 309.0), (-1.0, 0.0, 0.3), "plug_green"),
        "strip_4": ((-313.7, -256.0, 316.0), (1.0, 0.0, 0.0), "plug_green"),
        "strip_5": ((-314.5, -256.0, 304.5), (1.0, 0.0, 0.0), "ft_red"),
        "strip_6": ((-327.0, -256.0, 297.8), (-1.0, 0.0, 0.3), "ft_red"),
        "strip_7": ((-328.6, -256.0, 283.0), (-1.0, 0.0, 0.3), "plug_green"),
        "lift_motor": ((-364.0, -263.0, 239.0), (0.0, 0.0, -1.0), "plug_green"),
    },
    "hbw_lift": {
        "fork_motor_red": ((-456.0, -168.0, 353.0), (0.0, 0.0, 1.0), "ft_red"),
        "fork_motor_green": ((-445.0, -166.0, 353.0), (0.0, 0.0, 1.0), "plug_green"),
        "fork_switch": ((-434.0, -152.5, 265.0), (0.0, 1.0, 0.0), "plug_green"),
        "fork_pair": ((-362.0, -140.5, 268.0), (0.0, 1.0, 0.0), "ft_red"),
    },
}
CRANE_CLIPS = {
    "hbw_travel": {"foot_right": ((-281.8, -231.0, 117.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)), "foot_left": ((-331.5, -227.0, 115.5), (1.0, 0.3, 0.0), (0.0, 0.0, 1.0))},
    "hbw_lift": {"arm": ((-433.5, -147.5, 283.0), (0.0, 0.0, 1.0), (0.0, 1.0, 0.0))},
}
# Ferrite core in the leads of the lift motor, as on the gripper robot (photo 1): (lower end, upper end), radius.
CRANE_FERRITE, FERRITE_RADIUS = ((-325.5, -256.5, 228.0), (-319.5, -253.5, 262.0)), 4.8
# From the clip at the foot up to the lift motor: nine wires of the plate cable, brown on top (photos 1 and 3).
CRANE_FOOT = (
    [
        Via((-281.8, -236.0, 117.0), (1.0, 0.0, 0.2)), Via((-281.5, -224.0, 121.0), (1.0, 0.0, 0.3)), Via((-282.0, -214.5, 120.5), (0.6, 0.5, 0.6)), Via((-287.5, -212.4, 119.5), (0.0, 0.5, 0.8)), Via((-297.0, -218.0, 121.8), (0.1, 0.4, 0.9)),
        Via((-306.0, -226.0, 123.5), (0.1, 0.3, 0.9)), Via((-317.0, -229.5, 120.5), (0.1, 0.3, 0.9)), Via((-329.0, -228.5, 117.0), (0.1, 0.4, 0.9)), Via((-335.0, -234.0, 123.0), (0.5, -0.3, 0.7)), Via((-337.5, -241.0, 138.0), (0.9, -0.3, 0.3)),
        Via((-336.0, -249.0, 165.0), (1.0, 0.0, 0.1)), Via((-331.0, -255.0, 200.0), (1.0, 0.0, 0.1)), Via((-326.5, -256.5, 226.0), (1.0, 0.0, 0.1)),
    ],
)
_STEP = ribbon.PITCH
# The oven crane stood at 193.7 in the pictures; the model is exported with it at 124.
OVEN_CRANE_SHIFT = 124.0 - 193.7
# Cables between a fixed and a moving point: at the oven crane, between the plate and the foot of the warehouse crane, and
# between that foot and its arm: (node, place at home, step from wire to wire).
# Of the cable to the arm as much rides with the arm as stays above the plate when the arm is down (121 mm); the rest of it
# makes a bow then.
HANGING = {
    # Lead of the motor of the oven crane, in an arc from the front of the oven (photo 3 with frames 14, 15 and 17, gaps 0.1).
    "MPO_oven_to_crane": (
        ("brown", "orange"),
        (
            *(("MPO", at, (0.0, 0.5, 1.2)) for at in ((107.0, 99.0, 77.0), (109.0, 94.0, 84.0), (112.0, 91.0, 90.0), (120.0, 84.8, 104.3))),
            *(
                ("mpo_crane_travel", (x + OVEN_CRANE_SHIFT, y, z), (0.0, 0.5, 1.2))
                for x, y, z in ((174.0, 77.1, 147.8), (186.0, 77.5, 154.9), (198.0, 78.0, 160.5), (202.0, 80.5, 159.0), (199.5, 84.0, 152.0), (196.4, 88.0, 143.5), (192.1, 93.0, 131.4))
            ),
        ),
    ),
    "HBW_plate_to_foot": (
        FOURTEEN,
        (
            ("HBW", (-272.0, -62.0, 72.6), (_STEP, 0.0, 0.0)), ("HBW", (-271.8, -84.0, 72.6), (_STEP, 0.0, 0.0)), ("hbw_travel", (-272.2, -190.0, 73.6), (_STEP, 0.0, 0.0)), ("hbw_travel", (-273.5, -226.0, 74.4), (_STEP, 0.0, 0.0)),
            ("hbw_travel", (-272.0, -243.0, 80.5), (0.95, 0.0, 0.5)), ("hbw_travel", (-276.0, -253.0, 92.0), (0.6, 0.0, 0.6)), ("hbw_travel", (-283.0, -253.5, 103.0), (0.5, 0.0, 0.3)), ("hbw_travel", (-284.0, -246.0, 109.0), (0.5, 0.0, 0.2)),
            ("hbw_travel", (-281.8, -233.0, 115.5), (0.45, 0.0, 0.0)),
        ),
    ),
    "HBW_foot_to_arm": (
        ("grey", "white", "black", "brown", "red", "orange", "yellow"),
        (
            ("hbw_lift", (-307.0, -146.0, 247.5), (_STEP, 0.0, 0.0)), ("hbw_lift", (-306.6, -156.0, 243.5), (_STEP, 0.0, 0.0)), ("hbw_lift", (-305.0, -188.0, 232.0), (_STEP, 0.0, 0.0)), ("hbw_lift", (-302.0, -211.0, 222.0), (_STEP, 0.0, 0.0)),
            ("hbw_lift", (-303.2, -231.0, 203.0), (_STEP, 0.0, 0.0)), ("hbw_travel", (-309.8, -247.0, 146.0), (_STEP, 0.0, 0.0)), ("hbw_travel", (-310.5, -243.5, 130.0), (1.2, 0.0, -0.4)),
            ("hbw_travel", (-307.0, -238.0, 119.5), (1.0, 0.0, -0.6)), ("hbw_travel", (-303.0, -230.0, 115.0), (0.8, 0.0, 0.8)), ("hbw_travel", (-297.0, -221.0, 117.5), (0.2, 0.0, 1.0)), ("hbw_travel", (-288.0, -216.0, 118.0), (0.1, 0.0, 1.0)),
        ),
    ),
}

# --- What holds the cables -------------------------------------------------------------------------------------------

# Red bars and their feet along the stack: (low, high, colour). The low bar: corners in photo 2 at x -385. The second one:
# photo 2 with the cable below it. The third one: photos 1 and 3, gaps 0.1 to 1.7. +-2.
CLAMPS = {
    "clamp_low": (((-386.0, 198.0, 90.3), (-380.2, 258.0, 104.6), "ft_red"), ((-386.0, 246.0, 71.0), (-380.5, 257.0, 90.3), "ft_red")),
    "clamp_bridge": (
        ((-296.5, 189.0, 118.4), (-280.5, 264.0, 122.0), "ft_red"),
        ((-296.5, 249.0, 110.5), (-281.5, 264.0, 118.4), "ft_red"),
        ((-296.5, 249.0, 71.0), (-281.5, 264.0, 110.5), "ft_black"),
        ((-296.5, 189.0, 71.0), (-281.5, 199.0, 118.4), "ft_black"),
    ),
    "clamp_end": (
        ((-111.2, 188.0, 115.2), (-107.6, 261.5, 120.0), "ft_red"),
        ((-119.6, 188.5, 98.0), (-111.0, 200.0, 114.0), "ft_red"),
        ((-119.6, 247.0, 98.0), (-111.0, 261.5, 114.0), "ft_red"),
        ((-150.0, 187.5, 98.0), (-119.6, 200.0, 112.0), "ft_black"),
        ((-150.0, 187.5, 71.0), (-134.0, 261.5, 98.0), "ft_black"),
    ),
    # Terminal strip on the motor that turns the gripper robot (frame 17, cut at its height).
    "strip_VGR_motor": (((28.5, -71.5, 108.2), (44.4, -52.5, 118.0), "ft_black"), ((44.6, -71.5, 108.2), (60.5, -52.5, 118.0), "ft_black")),
}
# Clips that the CAD does not have: (middle, way of the wires, up).
CLIPS = {
    "corner_of_the_oven": ((-39.5, 190.5, 90.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),
    "delivery": ((8.0, -249.0, 81.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),
    "sensor": ((-172.0, -253.5, 77.5), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
    "limit_switch": ((-245.7, -258.5, 80.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
}
# Ends of the two rubber straps over the pack: photos 1 and 3, gaps 0.6 and 2.1; the front one in photo 1 at the same height.
STRAPS = (((-200.6, 155.0, 74.4), (-162.6, 154.2, 74.4)), ((-200.6, 9.5, 74.4), (-162.8, 9.0, 74.4)))

# --- Drawing ----------------------------------------------------------------------------------------------------------

# How far a cable lies out of its measured course here and there: no real one is quite flat (estimate).
UNEVEN = 0.4


def _grey_cables(parent: bpy.types.Object) -> None:
    for station in STACK_ORDER:
        # The lower layers of the stack have no room for waves of their own.
        uneven = UNEVEN if station == STACK_ORDER[-1] else 0.0
        ribbon.grey(f"ribbon_grey_{station}", parent, GREY[station], WIRES, "left", uneven=uneven, seed=1, covered_to_x=STACKED_TO_X[station])
        ribbon.plug(f"plug_ST1_{station}", parent, layout.ST1_HEADER[station], WIRES, layout.BOARD_TURN[station])
    ribbon.grey("ribbon_grey_sensor", parent, SENSOR_CABLE, 10, "left", uneven=UNEVEN, seed=2)
    wires.blocks("plug_sensor", parent, SENSOR_PLUGS)


def _coded_cables(parent: bpy.types.Object) -> None:
    for name, course in CODED.items():
        ribbon.coded(f"ribbon_coded_{name}", parent, course, CODED_WIRES.get(name, FOURTEEN), "left", uneven=UNEVEN, seed=3)
    for station, pins in layout.MODEL_HEADER_PINS.items():
        for index, count in enumerate(pins):
            ribbon.plug(f"plug_model_{station}_{index + 1}", parent, layout.MODEL_HEADERS[station][index], count, layout.BOARD_TURN[station])


def _holders(parent: bpy.types.Object) -> None:
    for name, corners in CLAMPS.items():
        wires.blocks(name, parent, corners)
    for index, (low, high) in enumerate(STRAPS):
        wires.strap(f"strap_{index + 1}", parent, low, high, 6.0)
    for name, (at, along, up) in CLIPS.items():
        wires.clip(f"clip_{name}", parent, at, along, up)


def _bundles(parent: bpy.types.Object, bundles: dict) -> None:
    for name, (names, points) in bundles.items():
        turns = curves.length([Vector(point) for point in points]) / WIRE_LAY
        wires.bundle(f"wire_{name}", parent, points, names, turns=turns)


def _single_wires(parent: bpy.types.Object) -> None:
    _bundles(parent, BUNDLES)
    for name, (at, out, colour) in PLUGS.items():
        wires.plug(f"plug_{name}", parent, at, out, colour)
    wires.wire("cable_usb_white", parent, USB_WHITE, "wire_white", radius=1.9)


def _moving_cables(factory: bpy.types.Object, parent: bpy.types.Object) -> None:
    """What rides with the crane is drawn where it is at home, the exported pose, and then hung on the joint."""
    for joint, bundles in CRANE_BUNDLES.items():
        riding = kit.group(f"CABLES_ON_{joint}", parent, kit.FROM_PHOTOS)
        _bundles(riding, bundles)
        for name, (at, out, colour) in CRANE_PLUGS[joint].items():
            wires.plug(f"plug_HBW_{name}", riding, at, out, colour)
        for name, (at, along, up) in CRANE_CLIPS[joint].items():
            wires.clip(f"clip_HBW_{name}", riding, at, along, up)
        if joint == "hbw_travel":
            ribbon.coded("ribbon_coded_HBW_foot", riding, CRANE_FOOT, colours(0, 9), "right")
            kit.cylinder("ferrite_HBW", riding, *CRANE_FERRITE, FERRITE_RADIUS, "ferrite", segments=20)
        if joint in bpy.data.objects:
            kit.adopt(riding, bpy.data.objects[joint])
    for name, (names, points) in HANGING.items():
        wires.hanging(f"wire_{name}", factory, parent, points, [colour.removeprefix("coded_") for colour in names])


def build(factory: bpy.types.Object) -> None:
    cables = kit.group("CABLES", factory, kit.FROM_PHOTOS)
    ribbons = kit.group("CABLES_RIBBONS", cables, kit.FROM_PHOTOS)
    _grey_cables(ribbons)
    _coded_cables(ribbons)
    _single_wires(kit.group("CABLES_WIRES", cables, kit.FROM_PHOTOS))
    _holders(kit.group("CABLES_HOLDERS", cables, kit.FROM_PHOTOS))
    _moving_cables(factory, kit.group("CABLES_MOVING", cables, kit.FROM_PHOTOS))
