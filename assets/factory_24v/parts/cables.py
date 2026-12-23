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


def _into(station: str, way: tuple[float, float]) -> list[tuple[float, float, float]]:
    """The end of a grey cable that comes to the plug on its board this way: over it and round behind it."""
    return ribbon.loop_behind_plug(layout.ST1_HEADER[station], way, ribbon.GREY_LOOP)


GREY = {
    # Folded under the stack between the second and the third holder, then down in a bow (photo 2).
    "HBW": (
        [*_stack("HBW", -225.0), (-193.5, STACK_Y, 119.6)],
        Fold(1.0, over=False),
        [(-193.5, 246.0, 118.0), (-193.5, 257.0, 113.0), (-193.5, 267.5, 103.0), (-193.5, 276.5, 92.5), *_into("HBW", (0.0, 1.0))],
    ),
    # Low behind the third holder and to the back below the MPO cable, clear of the model headers, which photo 1 shows; then
    # on a slant over its own board to the plug. It bulges up against the MPO cable (photo 2: the -X edge at z 98 runs from
    # (-95, 273) over (-80, 292) to (-83, 307), then falls to the plug). +-6.
    "SSC": (
        [*_stack("SSC", -112.0), (-109.5, STACK_Y, 96.0), (-105.5, STACK_Y, 81.0), (-98.0, STACK_Y, 74.0), (-86.0, STACK_Y, 73.5)],
        Fold(1.5),
        [
            Via((-85.5, 250.0, 86.0), (1.0, 0.0, -0.1)), Via((-82.0, 266.0, 99.0), (1.0, -0.1, -0.2)), Via((-70.0, 283.0, 103.0), (0.95, -0.3, -0.25)), Via((-56.0, 298.0, 100.5), (0.95, -0.3, -0.12)), Via((-42.0, 311.0, 95.5), (1.0, -0.15, 0.0)),
            Via((-34.0, 320.5, 92.0), (1.0, 0.0, 0.0)), *(Via(at, (1.0, 0.0, 0.0)) for at in _into("SSC", (0.0, 1.0))),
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
        [(169.5, 306.0, 93.5), *_into("MPO", (0.0, 1.0))],
    ),
    # Below the SLD cable through the aisle and under the strut; then back to its board as a square loop, which stands up below
    # the SLD cable and lies puffed over the board: frame 17, 53.5 pixels wide where it comes out, so z 98 there. +-3.
    "VGR": (
        [*_stack("VGR", -112.0), (-109.0, STACK_Y, 101.0), (-88.5, 221.5, 87.0)],
        Fold(1.5, over=False),
        [Via((-88.0, 180.0, 82.0), (-0.88, 0.0, 0.47)), Via((-91.0, 125.0, 71.5), (-0.95, 0.0, 0.3)), Via((-93.5, 88.0, 65.5), (-0.95, 0.0, 0.3)), Via((-93.0, 50.0, 72.5), (-0.92, 0.0, 0.38)), Via((-88.0, 18.0, 91.0), (-0.92, 0.0, 0.38)), Via((-87.5, -18.5, 95.5), (-0.92, 0.0, 0.38))],
        Fold(4.5, over=False),
        [(-45.0, -18.5, 84.5), (-22.0, -18.5, 87.0), (-1.0, -18.5, 91.5), (28.5, -18.5, 95.0)],
        Fold(3.0),
        [(28.5, 9.0, 99.6), (28.5, 16.0, 98.8), (28.5, 22.0, 96.0), (28.5, 27.0, 91.2), *_into("VGR", (0.0, 1.0))],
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
            Via((175.0, -20.5, 103.6), (0.0, 1.0, -0.17)),
            Via((203.0, -21.0, 108.8), (0.0, 1.0, -0.22)),
            Via((217.0, -21.3, 109.2), (0.0, 1.0, -0.22)),
            Via((228.0, -21.5, 105.0), (0.0, 1.0, -0.12)),
            (233.6, -21.5, 97.0),
            (231.5, -21.5, 89.6),
            (226.0, -21.5, 87.7),
            *_into("SLD", (-1.0, 0.0)),
        ],
    ),
}


# Up to here a cable lies in the stack, below the later ones.
STACKED_TO_X = {"HBW": -215.0, "SSC": -125.0, "MPO": -125.0, "VGR": -125.0, "SLD": None}

# Narrow one from the environment sensor to the socket EXT1 of the TXT: six wires, both edges triangulated in photos 1 and 3
# (7 to 8 mm apart, gaps below 0.5). It stands on its edge in the plug, with the loop on the right and its way out on the left,
# hangs down before the post of the sensor, bends below it, comes out behind the post on its edge, runs through the clip, and
# lies in two folds on the board. +-1.5.
SENSOR_WIRES = 6
SENSOR_CABLE = (
    [
        *(Via(at, (0.0, 0.0, 1.0)) for at in ((-228.0, -262.5, 143.8), (-224.2, -262.3, 143.8), (-221.9, -263.9, 143.8), (-224.2, -265.5, 143.8), (-229.0, -265.6, 143.8), (-232.4, -266.4, 143.6))),
        *(
            Via(at, across)
            for at, across in (
                ((-234.6, -269.6, 140.8), (-0.5, -0.6, 0.6)), ((-235.5, -273.2, 135.1), (-0.5, -0.8, 0.2)), ((-236.3, -273.0, 126.4), (-0.4, -0.9, 0.0)), ((-236.4, -271.5, 116.8), (-0.4, -0.9, 0.0)), ((-236.3, -269.0, 107.4), (-0.5, -0.87, 0.0)), ((-236.1, -266.0, 97.4), (-0.6, -0.8, 0.0)),
                ((-235.6, -262.6, 87.3), (-0.75, -0.65, 0.0)), ((-234.2, -259.6, 78.4), (-0.9, -0.4, 0.0)), ((-230.4, -255.4, 73.2), (-0.9, 0.3, 0.0)), ((-221.0, -247.6, 73.6), (-0.6, 0.5, 0.6)), ((-207.5, -244.8, 74.5), (-0.35, 0.25, 0.9)), ((-201.4, -248.1, 73.0), (-0.5, 0.8, 0.2)), ((-193.2, -251.3, 73.6), (-0.3, 0.85, -0.4)), ((-184.0, -253.5, 75.8), (-0.1, 0.88, -0.4)),
            )
        ),
        (-164.0, -253.8, 75.5), (-149.5, -253.6, 75.8), (-136.5, -252.0, 75.4), (-125.2, -250.6, 71.8),
    ],
    Fold(2.0, over=False),
    [(-125.0, -274.2, 65.4)],
    Fold(2.0),
    [(-111.0, -273.8, 65.4), (-107.0, -272.6, 69.6), (-105.9, -271.4, 76.0), (-103.6, -271.2, 80.3), (-99.0, -271.2, 80.8)],
)
# Its plugs: on the face of the sensor (outline in photos 1 and 3, +-0.5; bar over the cable and the two latches as on the web
# picture of the sensor) and in the side of the TXT (corners in photos 1 and 3, gaps 0.5 to 1.8).
SENSOR_PLUGS = (
    ((-232.2, -264.2, 136.2), (-226.0, -260.0, 151.4), "connector"),
    ((-103.0, -277.3, 74.6), (-93.5, -265.0, 80.0), "connector"),
    ((-231.7, -268.0, 137.0), (-226.5, -266.4, 150.6), "connector"),
    ((-232.4, -267.6, 149.7), (-225.8, -260.0, 151.7), "connector"),
    ((-232.4, -267.6, 135.9), (-225.8, -260.0, 137.9), "connector"),
)

# --- Colour-coded cables: from the model headers of the boards --------------------------------------------------------


def _header(station: str, index: int) -> tuple[float, float, float]:
    x, y, z = layout.MODEL_HEADERS[station][index]
    return x, y, z + ribbon.CABLE_IN_PLUG


# Fourteen wires each: photo 1 shows one white and one blue wire in each of the two that lie side by side at the warehouse,
# and 17.8 mm across the pack at the sorting line.
FOURTEEN = colours(0, 14)
(_, HBW_HEADER_Y, HBW_Z), PACK_Z = _header("HBW", 0), 72.6
SLD_X, _, SLD_Z = _header("SLD", 0)

def _from_header(station: str, index: int, way: tuple[float, float]) -> list[tuple[float, float, float]]:
    """The start of a coded cable that leaves a model header this way."""
    return ribbon.loop_behind_plug(layout.MODEL_HEADERS[station][index], (-way[0], -way[1]), ribbon.CODED_LOOP)[::-1]


CODED = {
    # The pack of the warehouse, x -198 .. -162, one cable close beside the other (white wires at x -190.6 and -172.8 in photo 1, y -30
    # to 200; photo 2, frames 11 and 21). One cable folds below the rack to the crane, the other goes on, on a slant, under the plate of the red
    # block at the conveyor. Where they come from below the router the second one stands on its edge (photo 1).
    "HBW_crane": (
        [*_from_header("HBW", 1, (0.0, -1.0)), (-201.0, HBW_HEADER_Y - 9.0, 85.0), (-193.0, 214.0, 79.0), (-189.4, 202.0, 73.6), (-189.0, 188.0, PACK_Z), (-188.9, 160.0, PACK_Z), (-189.3, 130.0, PACK_Z + 0.8), (-188.6, 85.0, PACK_Z), (-189.0, 45.0, PACK_Z + 1.2), (-188.8, 10.0, PACK_Z), (-189.0, -12.0, 73.2), (-189.0, -38.0, PACK_Z)],
        Fold(1.6),
        [(-277.5, -38.0, PACK_Z)],
        Fold(1.6),
        [(-272.0, -70.0, PACK_Z)],
    ),
    # Its last part: photo 1 (straight on to y -31), photo 2 (17 pixels wide where it goes under the plate at (1260, 850), so flat there) and
    # frame 11.
    "HBW_conveyor": (
        [
            *(Via(at, (1.0, 0.0, 0.0)) for at in _from_header("HBW", 0, (0.0, -1.0))),
            Via((-175.0, HBW_HEADER_Y - 8.0, 85.0), (0.8, 0.0, 0.5)), Via((-174.2, 212.0, 80.0), (0.4, 0.0, 0.9)), Via((-171.8, 198.0, 75.4), (0.85, 0.0, 0.5)),
            *((-170.9, 184.0, PACK_Z), (-170.9, 160.0, PACK_Z), (-171.3, 125.0, PACK_Z), (-170.4, 80.0, PACK_Z + 1.0), (-170.9, 42.0, PACK_Z + 0.6), (-170.9, 10.0, PACK_Z), (-170.9, -10.0, 73.2)),
            Via((-170.6, -30.0, 74.0), (1.0, 0.0, -0.1)), Via((-165.4, -54.0, 75.4), (0.95, 0.0, -0.3)), Via((-156.9, -80.0, 73.4), (1.0, 0.0, -0.15)),
        ],
    ),
    # From below the turntable of the gripper robot it folds up into a red clip. On the way it parts between the white and the
    # black wire, and both halves roll back from there (photo 3: 43 pixels wide at the fold, 24 in the middle, 12 at the clip;
    # fold and clip also in frames 16, 17 and 28, gaps 1.3 to 2.5). Behind the clip it is loose wires.
    "VGR": (
        [(58.0, -152.1, 72.0), (96.0, -152.1, 72.4)],
        Fold(2.4),
        [Via((96.7, -136.2, 75.5), (-0.85, 0.15, -0.5)), Via((97.9, -125.5, 78.5), (-0.55, 0.3, -0.78)), Via((98.1, -116.2, 81.4), (-0.45, 0.35, -0.82)), Via((98.1, -110.2, 81.8), (-0.45, 0.35, -0.82))],
    ),
    "VGR_second": (
        [(58.0, -143.2, 72.0), (104.9, -143.2, 72.4)],
        Fold(2.4),
        [Via((104.2, -136.4, 76.1), (-0.85, -0.15, 0.5)), Via((102.4, -125.9, 79.3), (-0.45, -0.3, 0.84)), Via((102.1, -116.7, 82.5), (-0.45, -0.35, 0.82)), Via((102.1, -110.7, 82.9), (-0.45, -0.35, 0.82))],
    ),
    "VGR_board": ([*_from_header("VGR", 0, (0.0, -1.0)), (43.5, -33.0, 85.0), (50.0, -43.0, 81.0)],),
    # Both cables of the sorting line fold into one pack beside the board. Before the clip at its front corner they go on as BANDS.
    "SLD_1": (
        [*_from_header("SLD", 0, (1.0, 0.0)), (SLD_X + 7.0, -5.2, SLD_Z + 2.4), (SLD_X + 14.0, -6.0, SLD_Z + 5.4), (294.7, -6.8, 93.0)],
        Fold(3.0, over=False),
        [(292.4, -45.0, 84.0), (291.0, -62.0, 79.5), (290.8, -88.6, 74.4)],
        Fold(2.0),
        [(272.0, -89.4, 75.2)],
    ),
    "SLD_2": (
        [*_from_header("SLD", 1, (1.0, 0.0)), (SLD_X + 7.0, -38.2, SLD_Z + 3.0), (291.0, -39.0, 94.0)],
        Fold(4.0, over=False),
        [(290.8, -62.0, 80.8), (290.2, -87.4, 73.2)],
        Fold(4.2),
        [(272.0, -88.2, 76.4)],
    ),
    # Beside the turntable of the oven: it stands up in a loop over the front of the board, turns to +X on its edge, lies flat
    # beside the turntable and rises to the clip on the motor of the feeder; from there it drops before the saw tower to a
    # second clip (photo 3 with photo 1, frame 12 cut at these heights; gaps 0.1 to 0.3 behind the clip). The first ten of the
    # twenty wires; the others go down behind the gear.
    "MPO_turntable": (
        [
            *(Via((x + 6.35, y, z), (1.0, 0.0, 0.0)) for x, y, z in _from_header("MPO", 0, (0.0, -1.0))),
            Via((192.5, 252.5, 97.0), (1.0, 0.0, 0.0)), Via((192.5, 247.0, 103.0), (1.0, 0.0, 0.0)), Via((192.5, 243.6, 101.0), (1.0, 0.0, 0.0)), Via((192.5, 243.0, 88.0), (1.0, 0.0, 0.0)),
        ],
        Fold(1.6),
        [
            Via((210.0, 245.0, 88.4), (0.0, 0.2, -1.0)), Via((222.0, 250.5, 89.0), (0.0, 0.85, -0.5)), Via((238.0, 254.4, 88.4), (0.0, 1.0, -0.15)), Via((257.0, 257.5, 80.5), (0.0, 1.0, 0.0)), Via((278.0, 256.5, 86.0), (0.0, 1.0, -0.1)),
            Via((296.0, 252.5, 100.0), (0.0, 1.0, -0.3)), Via((308.0, 248.0, 115.0), (-0.3, 0.9, 0.1)), Via((315.0, 242.5, 122.0), (-0.75, 0.5, 0.4)), Via((316.5, 235.0, 122.5), (-0.8, 0.0, 0.6)), Via((313.2, 220.0, 118.0), (-0.95, 0.0, 0.3)),
            Via((310.6, 202.0, 113.5), (-1.0, 0.0, 0.0)), Via((309.0, 190.0, 108.8), (-0.95, 0.0, 0.3)), Via((308.6, 181.0, 105.0), (-0.7, 0.0, 0.7)),
        ],
    ),
    "MPO_board": (
        [
            *(Via((x - 6.35, y, z), (1.0, 0.0, 0.0)) for x, y, z in _from_header("MPO", 0, (0.0, -1.0))),
            *(Via(at, (1.0, 0.0, 0.0)) for at in ((179.5, 252.5, 96.0), (179.4, 247.0, 101.0), (179.0, 242.4, 98.0), (178.0, 240.0, 86.0), (176.0, 238.0, 74.0))),
        ],
    ),
    # From the board of the camera station up to the clip at the corner of the oven, two halves that part on the way, and in a
    # roll over it to the lamps (photos 1 and 2, gaps 0.3 to 3.0).
    "SSC_lamps": (
        [Via(at, across) for at, across in (((-51.0, 270.0, 88.5), (1.0, 0.0, 0.0)), ((-52.0, 265.0, 94.0), (1.0, 0.0, 0.0)), ((-48.5, 266.0, 114.0), (0.97, 0.1, 0.0)), ((-44.5, 270.0, 141.0), (0.97, 0.22, 0.0)), ((-41.0, 275.5, 172.0), (0.94, 0.34, 0.0)), ((-38.8, 276.0, 204.0), (0.96, 0.28, 0.0)), ((-38.5, 275.6, 216.0), (0.8, 0.6, 0.0)), ((-38.0, 272.0, 223.5), (0.6, 0.8, 0.0)), ((-36.0, 266.0, 224.0), (0.5, 0.8, 0.3)), ((-34.0, 263.0, 216.0), (0.4, 0.9, 0.0)))],
    ),
    # Four wires of the conveyor that stay together: down below the plugs of the crane motor, round below the sensor cable and with
    # it through the clip, then behind the post of the sensor (photos 1 and 3, gaps 0.1).
    "HBW_front": (
        [(-144.0, -195.0, 76.0), (-141.6, -222.0, 77.6), (-141.0, -236.0, 79.5), (-141.3, -246.0, 74.6), (-141.6, -257.0, 72.2)],
        Fold(1.0, over=False),
        [(-158.0, -255.8, 72.0), (-172.0, -253.6, 72.2), (-185.0, -249.4, 73.0), (-197.4, -245.4, 75.6), (-205.7, -242.0, 76.4), (-215.0, -238.0, 76.2)],
    ),
    # From the board of the camera station to the clip at the corner of the oven: other wires than behind it, white, grey and brown
    # ones in a band 10 to 13 mm wide (photo 1).
    "delivery_start": ([Via(at, (0.55, 0.53, 0.64)) for at in ((-70.0, 244.0, 80.0), (-58.0, 222.0, 88.0), (-46.5, 200.5, 91.0), (-41.0, 191.0, 90.4))],),
    # To the delivery station: through the clip at the corner of the oven, beside the strut, under the SLD cable, and through
    # three clips along the gripper plate, the last one at y -148.5. Photos 1 and 3 show it on its edge as far as there, as dark as a
    # bundle beside the strut. Behind it it lies flat beside the black blocks (both edges in photos 3 and 4, gaps below 0.5). +-3.
    "delivery": (
        [
            Via((-46.5, 200.5, 90.0), (-0.6, -0.2, 0.75)), Via((-41.0, 191.0, 89.6), (-0.8, 0.0, 0.6)), Via((-38.0, 170.0, 82.0), (-0.95, 0.0, 0.3)),
            Via((-36.6, 140.0, 74.0), (-0.7, 0.0, 0.7)), Via((-36.2, 105.0, 71.0), (0.1, 0.0, 1.0)), Via((-36.2, 60.0, 70.0), (0.6, 0.0, 0.8)), Via((-35.6, 5.0, 70.0), (0.7, 0.0, 0.7)), Via((-34.8, -30.0, 73.0), (0.5, 0.0, 0.87)),
            Via((-34.0, -44.0, 76.5), (-0.1, -0.3, 0.95)), Via((-24.0, -56.0, 76.5), (-0.42, -0.49, 0.76)), Via((-11.0, -67.0, 76.5), (-0.4, -0.45, 0.8)), Via((-8.2, -78.0, 76.0), (0.3, 0.0, 0.95)), Via((-8.6, -110.0, 75.0), (0.6, 0.0, 0.8)),
            Via((-7.4, -148.5, 77.5), (0.3, 0.0, 0.95)), Via((-4.6, -160.0, 80.8), (0.7, 0.0, 0.7)), Via((-0.4, -173.0, 83.3), (0.9, 0.0, 0.4)), Via((3.4, -187.5, 82.4), (0.95, 0.0, 0.3)),
            Via((6.1, -201.0, 81.6), (0.99, 0.0, -0.1)), Via((7.8, -215.0, 80.8), (0.98, 0.0, -0.15)), Via((8.9, -227.0, 80.0), (0.97, 0.0, -0.1)), Via((9.0, -240.0, 79.8), (0.9, 0.0, 0.3)), Via((8.0, -252.0, 80.0), (0.5, 0.0, 0.85)),
        ],
    ),
}
# The two cables of the sorting line from the board to the first clip below the bins: the clip at the corner of the board folds them along
# their middle, and so they go round in a bow, both edges up (photos 1, 3 and 4; +-3).
# (middle, step from wire to wire in the first and in the second half)
BANDS = {
    "SLD_1": (
        ((274.0, -89.4, 75.2), (0.0, 1.27, 0.0), (0.0, 1.27, 0.0)), ((264.0, -89.2, 75.2), (0.0, 0.95, -0.1), (0.0, 0.95, 0.2)),
        ((256.0, -89.0, 74.0), (0.0, 0.5, -0.45), (0.0, 0.35, 0.6)), ((248.8, -89.0, 73.2), (0.0, 0.22, -0.75), (0.0, 0.16, 0.8)),
        ((240.0, -88.8, 73.2), (0.0, 0.2, -0.9), (0.0, 0.14, 0.92)), ((230.0, -88.2, 73.2), (0.0, 0.2, -0.92), (0.0, 0.14, 0.92)),
        ((222.0, -88.6, 73.2), (-0.03, 0.2, -0.92), (-0.02, 0.14, 0.92)), ((215.5, -91.6, 73.2), (-0.1, 0.17, -0.92), (-0.07, 0.12, 0.92)),
        ((213.2, -97.6, 73.2), (-0.2, 0.0, -0.92), (-0.14, 0.0, 0.92)), ((214.0, -105.4, 73.2), (-0.19, -0.05, -0.9), (-0.13, -0.04, 0.9)),
        ((216.0, -113.0, 73.4), (-0.17, -0.1, -0.8), (-0.12, -0.07, 0.8)), ((218.6, -119.6, 73.8), (-0.14, -0.14, -0.65), (-0.1, -0.1, 0.65)),
        ((220.4, -125.6, 74.2), (-0.1, -0.1, -0.5), (-0.07, -0.07, 0.5)),
    ),
    "SLD_2": (
        ((274.0, -88.2, 76.4), (0.0, 1.27, 0.0), (0.0, 1.27, 0.0)), ((264.0, -88.0, 76.4), (0.0, 0.95, -0.1), (0.0, 0.95, 0.2)),
        ((256.0, -86.8, 75.2), (0.0, 0.5, -0.45), (0.0, 0.35, 0.6)), ((248.8, -86.6, 74.2), (0.0, 0.22, -0.75), (0.0, 0.16, 0.8)),
        ((240.0, -86.2, 74.2), (0.0, 0.2, -0.9), (0.0, 0.14, 0.92)), ((229.6, -85.6, 74.2), (0.0, 0.2, -0.92), (0.0, 0.14, 0.92)),
        ((221.0, -86.0, 74.2), (-0.03, 0.2, -0.92), (-0.02, 0.14, 0.92)), ((213.0, -89.6, 74.2), (-0.1, 0.17, -0.92), (-0.07, 0.12, 0.92)),
        ((210.0, -97.4, 74.2), (-0.2, 0.0, -0.92), (-0.14, 0.0, 0.92)), ((211.0, -106.6, 74.2), (-0.19, -0.05, -0.9), (-0.13, -0.04, 0.9)),
        ((213.6, -115.0, 74.4), (-0.17, -0.1, -0.8), (-0.12, -0.07, 0.8)), ((216.8, -121.8, 74.8), (-0.14, -0.14, -0.65), (-0.1, -0.1, 0.65)),
        ((219.0, -127.2, 75.0), (-0.1, -0.1, -0.5), (-0.07, -0.07, 0.5)),
    ),
}
# Flat band of the delivery station, off the TXT and across the front of the bay behind the light barrier: white at the back
# (photos 1 and 3, gaps 0.1 to 0.4). The short arch beside the TXT is its other end.
BAND_WIRES = ("strand_white", "strand_violet", "strand_blue", "strand_blue", "strand_green")
BAND = {
    "DPS_band": (
        [Via(at, across) for at, across in (((3.0, -266.0, 74.0), (0.3, 1.0, 0.4)), ((7.0, -271.4, 78.4), (0.2, 1.0, 0.5)), ((13.0, -270.4, 81.4), (0.0, 1.0, 0.5)), ((18.6, -269.0, 81.2), (0.0, 1.0, 0.4)), ((22.6, -271.0, 77.4), (0.0, 1.0, 0.5)), ((30.0, -273.6, 76.6), (0.0, 1.0, 0.4)), ((41.5, -274.3, 77.8), (0.0, 1.0, 0.3)), ((65.0, -275.7, 78.8), (0.0, 1.0, 0.3)), ((80.0, -275.6, 79.8), (0.0, 1.0, 0.2)), ((92.0, -275.0, 80.6), (0.0, 1.0, 0.0)))],
    ),
    "DPS_band_end": ([Via(at, (0.0, 1.0, 0.3)) for at in ((-5.4, -271.4, 80.4), (-3.4, -271.2, 84.2), (0.0, -271.0, 85.4), (3.0, -271.0, 83.6), (4.4, -271.2, 78.6))],),
}
# Wires of a coded cable, conductor 1 first; the others have fourteen. Two do not follow the colour code on the side that photo 1
# shows, so their colours are read there.
CODED_WIRES = {"HBW_front": colours(0, 4), "VGR": colours(1, 8), "VGR_second": colours(9, 6), "VGR_board": colours(0, 8), "MPO_turntable": colours(0, 10), "MPO_board": colours(0, 10), "SSC_lamps": tuple(f"strand_{name}" for name in ("orange", "brown", "black", "black", "grey", "white", "black", "brown", "orange", "brown")), "delivery": colours(0, 9), "delivery_start": tuple(f"strand_{name}" for name in ("white", "black", "brown", "grey", "brown", "grey", "white", "grey"))}
# Their first wire is on the right at the start, that of the others on the left.
FIRST_ON_THE_RIGHT = ("VGR", "VGR_second")


# --- Single wires ----------------------------------------------------------------------------------------------------

# Two wires that lie together wind round each other about once in this length: those of the photoresistor lie side by side all the
# way in photo 3, 330 mm (estimate).
WIRE_LAY = 500.0
# name: (colours, points, and the way across where the wires lie flat side by side). Matched between photos 1 and 3, most gaps below 0.5 mm; where a wire runs in the plane of both
# cameras its ends are measured and the middle lies in the plane of the part behind it. The frames of the pan-tilt camera
# have one place for all of them, so a point that only they show was cut with the height or the face of the part it lies on.
BUNDLES = {
    # Along the foot of the bins, through the three clips of the CAD; between the clips the pack opens to both sides.
    "SLD_trunk": (("white", "white", "black", "grey"), ((219.6, -119.0, 75.6), (219.5, -134.0, 76.5), (219.6, -147.0, 73.6), (217.5, -162.0, 74.6), (217.4, -177.0, 77.0), (217.8, -200.0, 75.6), (216.2, -222.0, 76.0), (215.4, -238.0, 79.0))),
    "SLD_trunk_cold": (("green", "blue", "blue"), ((219.6, -119.0, 76.5), (216.5, -130.0, 77.5), (213.6, -144.0, 74.6), (213.4, -157.0, 74.0), (216.0, -169.0, 76.0), (217.4, -177.0, 77.5))),
    "SLD_trunk_warm": (("orange", "yellow", "orange", "brown"), ((220.0, -119.0, 77.5), (223.0, -130.0, 78.5), (225.2, -146.0, 76.0), (223.4, -161.0, 76.0), (219.6, -171.0, 78.0), (217.6, -177.0, 78.5))),
    "SLD_trunk_end": (("violet", "brown", "violet"), ((217.4, -177.0, 78.5), (214.6, -190.0, 75.5), (214.2, -206.0, 74.2), (218.4, -224.0, 75.5), (215.6, -238.0, 80.0))),
    "SLD_front": (("white", "white", "grey"), ((215.4, -238.0, 79.5), (213.0, -252.0, 82.0), (208.0, -267.0, 84.0), (203.0, -283.0, 82.0))),
    "SLD_sensor_1": (("orange", "yellow"), ((219.0, -126.0, 79.5), (226.0, -121.0, 84.0), (236.3, -124.0, 96.0), (244.6, -129.3, 104.4), (252.1, -131.0, 109.0), (257.0, -129.6, 114.2), (260.6, -127.4, 115.8), (261.2, -126.2, 112.0))),
    "SLD_lamp_1": (("white",), ((247.0, -130.0, 106.0), (251.4, -130.5, 113.0), (252.4, -127.4, 116.0), (251.2, -126.2, 112.0))),
    "SLD_lamp_2": (
        ("orange", "brown"),
        ((219.0, -174.0, 79.0), (220.5, -186.0, 80.0), (225.0, -194.0, 85.0), (233.0, -198.5, 93.0), (242.1, -199.2, 99.9), (250.6, -197.3, 107.6), (256.4, -191.4, 112.4), (260.4, -187.0, 114.8), (261.2, -185.7, 111.0)),
    ),
    "SLD_lamp_2_short": (("yellow",), ((251.5, -197.0, 108.0), (255.4, -193.0, 114.0), (252.8, -187.8, 115.4), (251.2, -185.7, 111.0))),
    "SLD_sensor_2_short": (("blue",), ((263.0, -196.0, 108.8), (270.0, -193.0, 115.0), (268.6, -187.8, 116.4), (266.2, -186.3, 112.2))),
    "SLD_lamp_3_short": (("violet",), ((246.0, -258.0, 107.0), (252.0, -255.0, 114.0), (252.2, -248.4, 116.2), (251.2, -246.2, 112.0))),
    "SLD_sensor_3_short": (("grey",), ((261.0, -257.6, 110.5), (268.5, -254.0, 117.0), (268.6, -247.8, 117.0), (266.2, -245.8, 112.2))),
    "SLD_sensor_2": (
        ("green", "blue"),
        ((213.0, -181.0, 75.0), (213.4, -190.0, 77.5), (222.0, -198.0, 85.0), (241.1, -200.5, 100.7), (257.3, -198.7, 107.7), (268.5, -193.4, 110.6), (274.8, -188.4, 115.4), (276.2, -186.3, 112.2)),
    ),
    "SLD_lamp_3": (("violet", "grey"), ((215.6, -240.0, 81.0), (219.0, -251.0, 84.0), (229.0, -257.0, 92.0), (241.9, -258.5, 102.0), (249.0, -257.5, 109.0), (255.6, -252.4, 113.2), (260.0, -247.8, 115.6), (261.2, -246.2, 112.0))),
    "SLD_sensor_3": (("brown", "grey"), ((216.0, -240.0, 80.0), (220.0, -252.0, 83.0), (231.0, -259.5, 92.0), (247.8, -260.5, 105.0), (263.5, -257.1, 110.9), (271.4, -252.0, 114.2), (275.4, -247.6, 115.8), (276.2, -245.8, 112.2))),
    # Six wires, a flat piece of cable, from the pack beside the board past the tunnel to the clip on the motor of the belt, in an arch that
    # stands out over the strip (photos 2 and 3, gaps below 0.1; photo 1 agrees to 3 pixels).
    "SLD_motor": (
        ("yellow", "orange", "orange", "red", "orange", "brown"),
        ((294.0, -50.0, 81.5), (301.3, -50.5, 84.0), (307.0, -49.0, 91.0), (309.8, -44.0, 100.6), (310.2, -37.5, 107.6), (309.9, -30.0, 111.6), (309.9, -23.5, 115.6), (309.9, -16.3, 119.1), (309.8, -8.8, 121.3), (309.6, -1.0, 122.5), (308.4, 6.9, 122.9), (307.6, 14.6, 121.5), (308.4, 19.0, 118.0), (309.4, 21.0, 114.5)),
        (1.0, -0.3, 0.0),
    ),
    "SLD_motor_strip": (("brown", "red"), ((304.0, -23.6, 97.2), (304.0, -28.0, 94.6), (304.6, -34.0, 88.4), (307.0, -42.0, 86.6), (308.4, -46.0, 87.0))),
    "SLD_motor_strip_green": (("brown",), ((304.0, -23.6, 104.7), (304.4, -28.4, 102.4), (305.4, -34.0, 94.6), (307.2, -41.4, 87.6), (308.4, -46.0, 87.0))),
    "SLD_motor_strip_red": (("red",), ((304.0, -23.6, 112.2), (304.8, -28.8, 109.6), (306.0, -34.4, 99.6), (307.6, -41.0, 88.8), (308.6, -46.0, 87.2))),
    "SLD_motor_strip_high": (("brown", "black"), ((304.0, 14.6, 104.7), (303.8, 18.8, 107.0), (305.6, 20.6, 113.4), (309.0, 21.0, 114.5))),
    # From that clip on: over the tunnel, to the light barrier in front of the oven, to the limit switch and to a strip below it.
    "MPO_over_tunnel": (("brown", "orange", "green"), ((309.4, 21.0, 115.0), (303.8, 21.5, 121.0), (303.4, 24.0, 129.0), (308.0, 31.0, 134.0), (315.4, 38.0, 133.6), (323.0, 46.0, 132.0))),
    # Two loops of spare length that stand over the clip and go down behind it (photos 1 and 3, gaps below 0.1; their far ends are hidden).
    "MPO_loop": (
        ("yellow", "orange", "yellow", "green"),
        ((309.2, 21.2, 114.6), (305.0, 22.4, 117.6), (302.4, 16.9, 129.0), (303.8, 17.3, 134.3), (307.1, 22.3, 135.3), (310.3, 31.9, 130.5), (311.8, 40.9, 123.7), (312.3, 48.1, 116.3), (313.0, 54.1, 107.1)),
    ),
    "MPO_loop_outer": (
        ("red", "brown"),
        ((309.0, 21.0, 115.4), (303.1, 18.2, 123.4), (301.4, 11.4, 135.3), (304.4, 12.8, 140.3), (308.8, 16.8, 142.6), (313.9, 27.5, 139.0), (316.5, 39.2, 131.7), (317.4, 49.2, 123.8), (317.2, 57.4, 115.6), (316.3, 63.5, 106.6)),
    ),
    "MPO_sensor_2": (
        ("yellow", "orange"),
        ((319.8, 96.7, 142.2), (318.6, 96.6, 146.4), (314.4, 96.2, 146.8), (309.0, 95.6, 142.0), (302.5, 94.7, 134.2), (295.8, 91.3, 120.8), (294.6, 88.0, 111.8), (293.5, 78.0, 104.0), (294.0, 64.0, 101.5), (297.0, 48.0, 103.0), (302.0, 33.0, 109.0), (309.0, 21.0, 114.5)),
    ),
    "MPO_sensor_2_red": (("yellow",), ((319.8, 86.7, 142.2), (318.4, 87.0, 145.8), (314.0, 88.4, 145.6), (308.4, 90.6, 140.0), (302.0, 92.4, 131.0), (296.2, 90.2, 120.0), (294.6, 87.0, 112.0))),
    "MPO_switch": (("brown",), ((285.0, 91.0, 113.9), (284.8, 87.4, 112.0), (283.7, 81.0, 106.6), (283.8, 70.0, 105.1), (288.2, 55.0, 106.1), (291.9, 44.2, 109.4), (299.0, 35.0, 112.0), (309.0, 21.5, 114.0))),
    "MPO_switch_white": (("white",), ((290.0, 91.0, 113.9), (289.4, 87.2, 111.6), (287.0, 81.0, 106.4), (284.8, 75.6, 104.4), (284.2, 70.0, 104.0))),
    "MPO_strip": (("brown", "grey"), ((289.8, 60.0, 80.7), (289.2, 51.0, 93.3), (291.2, 42.0, 104.6), (293.3, 33.0, 113.0), (299.4, 26.8, 115.5), (309.0, 21.0, 114.0))),
    "MPO_grey": (("grey",), ((301.7, 30.0, 100.0), (301.4, 30.0, 111.0), (303.4, 29.0, 120.7), (308.0, 23.0, 117.0))),
    # Light barriers of the conveyor in front of the oven: plugs and what is seen of their wires (gaps 0.2 to 1.6).
    "MPO_sensor_1": (("violet", "blue"), ((305.2, 126.5, 142.2), (305.8, 125.6, 147.0), (308.8, 121.6, 149.4), (312.0, 119.0, 146.4), (313.6, 118.0, 138.6), (311.9, 118.0, 129.0))),
    "MPO_sensor_1_green": (("green",), ((305.2, 116.5, 142.2), (306.2, 116.6, 146.8), (309.8, 116.8, 147.8), (312.2, 117.0, 143.4), (311.5, 117.0, 136.0), (309.8, 117.0, 129.0))),
    "MPO_sensor_1_back": (("orange", "white"), ((301.7, 130.0, 128.9), (299.0, 130.0, 135.0), (293.6, 130.0, 137.2), (289.0, 130.0, 135.0), (286.4, 130.0, 129.4))),
    # The lamp of the light barrier before the tunnel: along the side of the belt to the valves, held by two clips (photo 5, cut with that
    # side; +-1.5).
    "MPO_lamp_blue": (("blue",), ((372.0, 85.8, 143.4), (373.6, 86.6, 148.0), (377.6, 89.4, 149.4), (381.0, 91.7, 145.2), (382.2, 91.6, 138.0), (382.2, 88.6, 130.0))),
    "MPO_lamp_green": (("green",), ((372.0, 95.8, 143.6), (373.4, 97.4, 148.2), (377.6, 99.2, 148.6), (381.6, 97.6, 143.0), (382.8, 94.0, 135.4), (382.4, 89.4, 129.4))),
    "MPO_lamp_long": (("blue", "green"), ((382.2, 89.0, 129.6), (382.2, 83.4, 123.0), (382.0, 77.1, 117.6), (381.6, 69.5, 112.4), (381.2, 63.3, 109.0), (381.2, 52.6, 105.6), (380.4, 44.0, 102.8), (380.0, 38.4, 102.9), (380.0, 27.5, 104.1), (380.0, 9.3, 105.2), (380.0, 0.2, 104.4), (381.0, -11.7, 103.8), (383.6, -18.0, 101.8), (384.4, -23.2, 97.4), (384.8, -30.3, 91.0), (385.4, -41.1, 81.1), (388.0, -49.0, 75.4), (395.0, -57.0, 73.4))),
    # The lamp across the belt from its sensor (photo 5; the peak also in photos 1 and 3).
    "MPO_far": (("white", "grey"), ((388.7, 116.5, 142.2), (389.8, 117.8, 147.6), (392.0, 121.4, 151.4), (394.0, 124.9, 151.4), (394.6, 128.7, 147.3), (395.4, 134.0, 138.4), (396.0, 136.9, 129.3), (396.4, 138.4, 120.1), (396.6, 138.2, 110.7), (396.6, 136.2, 100.3), (396.4, 131.9, 91.5), (396.0, 127.1, 85.6), (395.4, 123.4, 83.6), (394.4, 120.8, 85.6), (392.0, 119.4, 90.0), (385.0, 119.0, 90.6))),
    "MPO_far_short": (("black",), ((388.7, 126.5, 142.2), (389.4, 125.8, 146.6), (391.8, 124.8, 149.8), (394.2, 126.4, 149.6))),
    # Between the plugs of the motors: belt before the oven, feeder and saw (photo 5; +-2).
    "MPO_belt_motor": (("white", "blue"), ((370.0, 297.2, 100.5), (374.6, 299.6, 101.0), (380.0, 304.0, 99.6), (385.0, 305.8, 97.4), (386.2, 301.6, 98.8))),
    "MPO_belt_motor_down": (("blue", "green"), ((385.6, 302.0, 97.6), (385.0, 305.0, 92.0), (381.0, 304.6, 84.0), (374.0, 301.0, 76.0), (364.0, 298.0, 72.4))),
    "MPO_feeder_motor": (("white", "black"), ((345.0, 266.0, 103.2), (345.6, 269.4, 102.4), (346.0, 270.8, 98.4), (345.6, 268.6, 94.0), (345.0, 264.0, 92.4))),
    "MPO_saw_motor": (("violet", "grey"), ((252.0, 321.4, 195.6), (252.0, 324.6, 193.8), (252.0, 326.0, 189.5), (252.0, 325.6, 183.7), (252.0, 324.3, 175.1), (252.0, 321.5, 165.3), (252.0, 316.7, 155.4), (252.0, 311.4, 145.3), (252.0, 309.0, 125.0), (253.0, 310.0, 100.0), (256.0, 313.0, 76.0))),
    "MPO_saw_motor_green": (("grey",), ((252.0, 321.6, 183.8), (252.4, 323.6, 185.4), (252.4, 325.4, 187.8))),
    # Colour sensor of the sorting line: up from the pack, through a clip on the edge of the belt, and over to its plugs.
    "SLD_tunnel": (
        ("green", "blue", "green"),
        ((297.0, -52.0, 77.0), (300.6, -61.0, 75.5), (297.8, -75.6, 75.5), (298.7, -89.6, 78.0), (302.0, -98.0, 84.0), (302.0, -101.5, 95.0), (302.4, -101.5, 107.0), (304.6, -103.5, 113.0), (308.2, -106.0, 111.0), (312.0, -112.0, 109.5), (313.0, -118.0, 113.0), (309.0, -124.0, 124.0), (306.1, -127.8, 134.7)),
    ),
    "SLD_tunnel_red": (("blue", "violet"), ((306.1, -127.8, 134.7), (306.0, -131.6, 141.0), (307.5, -132.6, 145.1), (311.2, -132.0, 148.0), (316.0, -129.4, 147.4), (317.8, -128.7, 142.2))),
    "SLD_tunnel_green": (("green", "brown"), ((307.5, -127.2, 134.3), (308.6, -130.0, 138.5), (310.7, -130.8, 141.5), (313.8, -135.0, 145.0), (317.0, -138.0, 146.0), (317.8, -138.7, 142.2))),
    # Lamp across the belt from it, its wires along the side of the belt to the valves (photo 5, cut with that side; +-1.5), and the plugs of
    # the compressor behind.
    "SLD_far_lamp": (("white", "violet"), ((372.7, -128.7, 142.3), (373.8, -128.8, 146.8), (378.2, -128.6, 144.0), (380.6, -126.2, 138.0), (380.6, -123.0, 130.4), (380.2, -120.0, 118.9), (380.6, -116.4, 112.0), (381.2, -112.0, 108.6), (381.6, -104.5, 107.0), (381.0, -95.6, 103.0), (381.0, -88.4, 99.8), (381.6, -79.4, 97.4), (382.4, -70.4, 93.7), (383.4, -63.2, 88.6), (385.0, -57.6, 81.8), (388.0, -55.6, 75.6), (394.0, -58.0, 73.0))),
    "SLD_far_lamp_green": (("white",), ((372.7, -138.7, 142.3), (374.0, -137.6, 146.4), (378.8, -134.0, 142.0), (380.8, -128.4, 135.0), (380.8, -123.8, 129.4))),
    "SLD_compressor_red": (("white",), ((442.4, -13.8, 101.4), (443.3, -19.3, 97.4), (441.8, -22.4, 87.7), (436.0, -22.0, 78.0))),
    "SLD_compressor_green": (("grey",), ((419.7, -13.8, 101.5), (422.3, -19.3, 97.0), (421.2, -21.9, 87.0), (424.0, -21.0, 78.0))),
    # Motor that turns the gripper robot (frames 16, 17, 28 and 29, cut at the height of the motor and of its strip, 113; photo 3
    # shows the clip). From the clip the wires of the coded cable go loose to the plugs of the motor and to the board.
    "VGR_loose_1": (("white", "violet", "grey", "blue"), ((99.6, -115.0, 86.0), (98.0, -104.0, 77.6), (95.0, -96.0, 77.6), (92.5, -88.0, 84.0), (92.0, -78.0, 90.0), (93.0, -68.0, 91.0), (94.0, -57.0, 86.0), (89.0, -44.0, 78.5), (74.0, -38.0, 77.0), (60.0, -40.0, 79.0), (51.0, -43.0, 80.8))),
    "VGR_loose_2": (("white", "black", "brown", "orange"), ((99.4, -115.0, 84.6), (97.0, -104.0, 76.6), (94.0, -92.0, 76.0), (92.4, -76.0, 77.0), (91.4, -60.0, 77.0), (85.0, -47.0, 76.5), (68.0, -41.0, 78.0), (51.0, -43.5, 80.6))),
    "VGR_motor_feed": (("white", "violet"), ((99.6, -115.0, 86.6), (97.0, -104.0, 78.2), (93.0, -95.0, 82.0), (91.6, -84.0, 95.0), (91.4, -71.0, 104.0), (90.4, -60.0, 106.0), (88.0, -54.6, 104.0))),
    # Three wires from the strip over the motor to its green plug, and four from the front of the strip round to the blue one.
    "VGR_motor_1": (("white", "violet", "green"), ((50.0, -71.0, 114.6), (56.0, -70.0, 115.6), (64.0, -68.6, 115.8), (72.0, -67.0, 115.2), (79.0, -63.0, 112.0), (84.6, -57.4, 108.6), (88.0, -54.4, 104.6))),
    "VGR_motor_2": (("yellow", "green"), ((47.5, -43.5, 113.0), (49.5, -38.0, 109.5), (56.0, -39.6, 109.0), (66.0, -41.0, 108.0), (78.0, -41.0, 105.0), (89.0, -40.4, 100.0), (96.6, -42.0, 95.6), (97.4, -49.0, 95.4), (92.0, -53.4, 96.4), (87.6, -53.9, 96.8))),
    "VGR_motor_3": (("white", "orange"), ((42.5, -43.5, 113.0), (45.0, -36.4, 109.0), (54.0, -38.0, 107.0), (66.0, -40.0, 105.4), (80.0, -40.4, 101.4), (91.0, -41.0, 95.4), (94.6, -46.0, 92.0), (91.0, -52.0, 94.0), (87.6, -54.0, 96.0))),
    # Short ends at the other plugs of that strip: loops before its front and a bridge behind it (photo 3).
    "VGR_strip_1": (("white",), ((32.5, -81.0, 113.2), (32.6, -84.6, 112.0), (34.4, -86.0, 106.0), (39.0, -83.0, 98.0))),
    "VGR_strip_2": (("white",), ((42.5, -81.0, 113.2), (41.6, -84.6, 111.6), (42.4, -86.0, 105.6), (47.0, -83.0, 100.0))),
    "VGR_strip_3": (("green",), ((47.5, -81.0, 113.2), (49.6, -84.8, 112.4), (52.0, -85.8, 107.6), (49.4, -83.6, 102.6))),
    "VGR_strip_4": (("violet",), ((57.5, -81.0, 113.2), (56.4, -84.6, 111.0), (52.6, -85.4, 104.6), (54.4, -82.0, 97.0))),
    "VGR_strip_bridge": (("green",), ((57.5, -43.0, 113.2), (56.4, -39.4, 114.6), (50.0, -39.0, 114.8), (47.5, -43.0, 113.4))),
    "VGR_strip_front": (("orange",), ((32.5, -43.0, 113.2), (33.0, -38.6, 112.0), (36.4, -37.4, 106.6), (41.0, -39.0, 100.0))),
    "VGR_switch_other": (("white",), ((23.6, -81.4, 116.8), (24.0, -77.0, 118.8), (25.4, -71.0, 121.0), (28.6, -62.0, 122.2))),
    # A flat pair from there over the strip to the switch of the turntable.
    "VGR_switch": (("orange", "white"), ((40.6, -43.5, 114.0), (38.0, -45.0, 119.0), (33.6, -52.0, 121.6), (29.0, -61.0, 122.6), (24.4, -70.0, 122.4), (20.4, -76.0, 120.4), (17.8, -80.0, 117.4))),
    "VGR_compressor": (("black", "black"), ((100.4, -119.0, 84.6), (103.4, -124.0, 80.6), (112.0, -127.0, 78.4), (122.8, -128.0, 79.9))),
    # Delivery station: across the front of the bay (photos 1 and 3), and the pair of its light barrier.
    # The supply of the TXT: photo 3 shows both pairs as red wires that go on in green.
    # Two red and two white wires: out of the backs of the plugs, to the left in two loops, through the clip and to the front (photos 3 and
    # 4, gaps below 0.7; where they end in front is hidden).
    "DPS_plug_A1": (("red", "red"), ((117.4, -229.0, 77.0), (116.4, -225.6, 76.0), (113.8, -221.5, 74.6), (110.0, -217.5, 73.0), (106.0, -214.5, 71.4), (101.2, -213.3, 70.4), (96.5, -215.0, 71.0), (92.6, -218.6, 72.0), (91.1, -225.6, 73.0), (93.1, -233.0, 74.9), (96.2, -238.7, 76.6), (96.8, -246.0, 77.6), (99.5, -251.0, 76.4), (104.6, -257.0, 75.0), (108.8, -265.0, 74.0), (111.0, -275.0, 73.0))),
    "DPS_plug_A1_white": (("white", "white"), ((123.4, -229.0, 77.0), (120.5, -224.5, 75.0), (115.3, -221.4, 72.4), (111.2, -220.0, 70.4), (107.0, -220.1, 69.4), (102.6, -220.2, 69.0), (98.5, -221.7, 69.4), (94.4, -227.1, 71.1), (93.7, -232.4, 72.0), (94.6, -238.0, 74.6), (95.8, -246.0, 75.8), (98.5, -251.6, 74.8), (103.4, -258.0, 73.6), (107.4, -266.0, 72.6), (109.6, -275.0, 72.0))),
    "DPS_green": (("yellow", "green"), ((5.5, -268.0, 78.5), (9.0, -276.0, 77.4), (17.0, -281.0, 76.6), (30.0, -283.0, 76.4), (54.0, -284.0, 76.4), (72.0, -283.0, 77.0), (85.0, -279.4, 80.0), (91.0, -275.0, 81.0))),
    "DPS_white_end": (("white",), ((88.0, -273.4, 81.4), (92.4, -277.0, 82.0), (97.4, -280.4, 82.0), (104.0, -281.0, 82.0))),
    # Down beside the box of the light barrier at the entrance to its lamp (photo 1 with the plug in photo 3, gap 0.2).
    "DPS_entrance": (("green", "brown", "orange"), ((31.0, -282.6, 77.4), (28.6, -286.0, 79.4), (24.6, -294.0, 83.4), (20.0, -304.0, 87.0), (16.2, -312.5, 90.0), (14.2, -319.0, 91.4), (11.4, -325.0, 92.6), (11.6, -328.4, 92.2), (13.4, -329.0, 91.8))),
    # Behind the plate of the reader to the light barrier at the exit (photo 1, in the plane of its back edge).
    "DPS_exit": (("green", "orange"), ((150.0, -265.4, 66.0), (163.0, -265.4, 65.0), (168.4, -265.4, 70.5), (177.0, -265.4, 66.0), (196.0, -265.4, 64.0), (206.0, -266.0, 65.0), (212.3, -267.4, 71.4), (218.7, -268.4, 72.8), (226.4, -269.4, 75.8), (228.7, -273.0, 82.0), (225.0, -282.0, 92.0), (224.5, -291.0, 95.0), (224.4, -298.0, 91.4))),
    "TXT_supply_1": (("orange", "green"), ((-21.2, -247.2, 93.9), (-20.6, -243.2, 94.0), (-17.9, -238.5, 93.3), (-13.2, -235.0, 92.5), (-5.0, -231.0, 88.6), (1.9, -233.0, 86.0), (6.4, -240.0, 83.0), (8.0, -249.0, 81.5))),
    "TXT_supply_2": (("red", "green"), ((-20.9, -261.8, 101.2), (-21.2, -262.2, 105.1), (-17.3, -262.5, 108.0), (-12.4, -262.7, 109.2), (-5.2, -260.0, 106.1), (0.4, -257.4, 96.0), (3.0, -257.0, 86.6), (5.0, -263.0, 80.0))),
    "TXT_supply_short": (("green",), ((-13.4, -261.8, 101.5), (-14.3, -262.0, 104.8), (-16.8, -262.5, 105.5), (-18.4, -262.8, 106.2), (-15.6, -262.8, 108.0))),
    "TXT_supply_back": (("green",), ((-13.7, -247.2, 94.2), (-13.3, -242.8, 94.0), (-10.2, -236.5, 91.9), (-5.0, -231.8, 88.8))),
    "TXT_input": (("brown",), ((-78.5, -296.4, 98.9), (-79.6, -297.2, 102.6), (-84.7, -299.2, 104.4), (-93.0, -300.2, 102.4))),
    # Warehouse: photoresistor on the environment sensor, down to the clip and on to the TXT.
    "HBW_photoresistor": (
        ("green", "red"),
        ((-197.2, -258.5, 164.6), (-192.4, -257.6, 163.8), (-189.2, -254.4, 157.6), (-189.0, -252.0, 148.0), (-190.5, -252.0, 124.0), (-190.0, -252.5, 105.0), (-187.0, -253.0, 90.0), (-181.0, -254.0, 80.0), (-172.0, -256.0, 77.4),
         (-164.0, -258.0, 76.0), (-150.0, -266.0, 74.8), (-135.0, -273.7, 72.0), (-122.9, -282.1, 72.0), (-115.2, -290.9, 76.5), (-108.2, -296.5, 87.0), (-97.1, -299.5, 100.2), (-88.6, -297.6, 104.4), (-85.1, -295.95, 100.1)),
    ),
    "HBW_photoresistor_green": (("green",), ((-197.2, -248.5, 164.6), (-192.2, -248.8, 163.6), (-189.4, -250.6, 157.0), (-189.4, -251.8, 146.0))),
    "HBW_roof_green": (("green",), ((-241.3, -124.8, 204.8), (-243.5, -121.6, 207.8), (-246.6, -119.6, 212.0), (-245.4, -120.6, 216.4), (-241.0, -121.0, 219.0), (-235.2, -121.4, 222.2), (-227.6, -121.6, 226.0), (-214.8, -121.6, 230.0), (-200.6, -121.8, 232.4), (-189.8, -119.6, 232.6), (-182.0, -112.8, 230.2), (-172.2, -110.0, 227.0), (-162.6, -107.4, 223.2), (-155.0, -102.4, 216.2), (-147.6, -102.0, 208.4), (-144.6, -104.8, 202.0), (-146.3, -110.2, 199.5))),
    # The brown one lies before the green one, which shows only left of the crest (photos 3 and 4, gaps 0 to the right of it; to the left
    # both rays run in one plane, so it is cut with the plane of the plugs).
    "HBW_roof": (("brown",), ((-251.3, -124.8, 204.8), (-249.6, -124.8, 209.4), (-243.2, -124.5, 216.1), (-237.0, -124.5, 220.7), (-231.0, -124.5, 223.7), (-222.7, -124.5, 226.8), (-214.3, -124.5, 229.4), (-201.6, -124.4, 231.8), (-190.6, -121.4, 232.4), (-182.6, -115.0, 229.4), (-172.8, -111.9, 226.6), (-162.9, -109.7, 222.6), (-154.7, -104.6, 215.6), (-146.5, -104.0, 207.6), (-140.3, -106.3, 200.0), (-136.3, -110.2, 199.5))),
    # From the tops of the plugs at the other end in small arches to the gap between them and down along the post, through its clip, to the
    # red block of the pack (photo 1; photo 2 with frame 38, gaps below 1; frame 29).
    "HBW_post_left": (("yellow",), ((-146.3, -124.8, 206.8), (-145.8, -125.2, 210.2), (-143.8, -124.8, 212.4), (-142.0, -122.6, 210.0), (-141.8, -119.4, 202.0))),
    "HBW_post_right": (("orange",), ((-136.3, -124.8, 206.8), (-136.8, -125.2, 210.2), (-138.8, -124.8, 212.4), (-140.8, -122.6, 210.0), (-141.4, -119.4, 202.0))),
    "HBW_post": (
        ("yellow", "orange", "orange"),
        ((-141.6, -119.4, 203.0), (-142.4, -116.4, 196.0), (-143.0, -114.6, 187.5), (-144.5, -115.0, 161.6), (-145.1, -115.8, 141.1), (-145.0, -116.6, 124.6), (-148.4, -119.4, 108.6), (-150.4, -124.4, 91.0), (-151.6, -121.0, 81.4), (-153.4, -109.0, 75.0), (-154.0, -93.0, 74.0), (-155.0, -80.0, 73.8)),
    ),
    "HBW_front_left_short": (("yellow",), ((-251.3, -202.3, 202.2), (-251.9, -204.6, 205.2), (-253.6, -207.4, 202.6), (-256.2, -209.8, 197.0))),
    "HBW_front_right_short": (("violet", "blue"), ((-146.3, -201.8, 202.2), (-145.4, -202.4, 206.8), (-141.4, -202.8, 208.2), (-137.2, -202.2, 206.4), (-136.3, -201.8, 202.2))),
    # One wire from the green plug in a wide bow beside the leg to a clip on its front (photo 4 with photo 3, gap 0 at z 170 to 140; below that
    # cut 13 mm before the leg), and a short yellow one from the red plug that joins it.
    "HBW_barrier_left": (("orange",), ((-241.3, -202.3, 202.2), (-242.6, -204.4, 205.6), (-248.6, -207.6, 203.4), (-256.6, -210.4, 196.0), (-262.6, -212.4, 185.0), (-264.6, -215.0, 172.6), (-264.4, -217.0, 162.0), (-262.6, -214.6, 151.8), (-261.0, -214.0, 145.1), (-257.7, -213.6, 139.4), (-252.8, -212.0, 134.4), (-247.6, -208.4, 131.0), (-243.0, -205.4, 129.4), (-238.0, -205.0, 128.2))),
    # Down before the red plate under the plugs (photo 3), through the clip on the leg and round to the plugs of the motor (photos 1 and 3,
    # gaps 0.2 to 1.4).
    "HBW_barrier_right": (
        ("green", "blue", "blue"),
        ((-146.3, -201.8, 202.2), (-145.4, -204.6, 206.2), (-144.4, -209.0, 204.4), (-145.7, -211.0, 195.9), (-146.0, -211.0, 185.1), (-144.9, -210.9, 175.4), (-144.1, -210.6, 165.7), (-142.4, -210.0, 155.8), (-140.6, -208.4, 144.5), (-140.6, -205.6, 127.0), (-140.0, -204.6, 113.1),
         (-130.1, -210.1, 104.0), (-125.5, -212.8, 85.2), (-128.6, -219.6, 74.6), (-137.0, -224.0, 73.6)),
    ),
    "HBW_motor_red": (("white",), ((-131.0, -227.4, 91.6), (-126.0, -227.0, 91.0), (-121.0, -224.8, 88.0), (-119.6, -223.2, 84.0))),
    "HBW_motor_green": (("black",), ((-131.4, -213.4, 91.4), (-127.0, -215.6, 90.2), (-121.8, -219.8, 87.4), (-119.4, -223.4, 83.6))),
    "HBW_motor": (("white", "black"), ((-119.5, -223.2, 84.0), (-122.5, -225.0, 79.4), (-131.2, -228.8, 77.0), (-141.0, -228.4, 76.0))),
    "HBW_conveyor": (
        ("orange", "yellow", "brown", "white", "blue", "red", "green"),
        ((-156.6, -80.0, 73.4), (-157.4, -92.0, 73.4), (-160.0, -107.0, 73.6), (-158.0, -130.0, 73.6), (-151.0, -165.0, 73.8), (-144.0, -195.0, 75.0), (-141.0, -210.0, 75.0), (-139.0, -224.0, 74.6)),
    ),
    # From the limit switch at the front end of the crane rails along the edge of the plate.
    "HBW_limit_switch": (
        ("red", "red"),
        ((-326.2, -248.3, 121.9), (-322.2, -249.0, 119.6), (-320.0, -251.4, 108.0), (-319.4, -256.0, 94.0), (-315.2, -262.0, 84.0), (-306.8, -264.5, 78.0), (-296.0, -263.0, 74.0), (-279.9, -258.0, 72.6), (-264.8, -254.0, 73.0), (-253.5, -254.0, 76.0), (-246.0, -257.0, 80.5), (-240.0, -252.0, 77.0), (-232.0, -240.0, 74.0)),
    ),
    "HBW_limit_switch_green": (("red",), ((-326.2, -253.3, 121.9), (-322.0, -253.6, 119.0), (-320.4, -254.4, 108.0), (-319.4, -256.8, 95.0))),
    "HBW_front": (("orange", "yellow", "brown", "red"), ((-215.0, -238.0, 76.2), (-221.0, -236.6, 75.8), (-228.0, -236.0, 75.0))),
    # Camera station: from the clip at the corner of the oven up to its lamps (photos 1 and 3).
    "SSC_corner": (("brown", "red"), ((-38.0, 190.0, 96.0), (-34.0, 194.0, 104.0), (-31.5, 197.0, 118.0), (-31.0, 199.0, 135.0), (-29.0, 199.0, 148.0), (-24.0, 196.0, 154.0), (-22.0, 195.0, 163.0), (-27.0, 200.0, 180.0))),
    "SSC_green": (("green",), ((-52.0, 262.0, 97.0), (-41.0, 250.0, 102.0), (-33.4, 235.0, 103.0), (-32.0, 215.0, 99.0), (-34.6, 192.0, 92.0))),
    # Along the red wall of the oven from the clip at its corner to the lamps (photo 2, 3 mm before the wall), with a coil on
    # the way, and the plugs at the front edge of the wall (photo 1, in the plane of that edge, +-6).
    "SSC_wall": (
        ("yellow", "white", "brown", "orange"),
        ((-37.0, 274.1, 209.0), (-39.6, 272.9, 217.2), (-39.6, 268.3, 220.7), (-36.6, 264.3, 215.5), (-34.4, 260.8, 203.3), (-34.0, 254.9, 194.0), (-34.0, 244.6, 189.9), (-34.0, 234.0, 188.7), (-34.0, 224.9, 187.9), (-34.0, 212.0, 189.0), (-33.6, 203.0, 193.0), (-32.0, 197.0, 199.0)),
    ),
    "SSC_wall_coil": (("green", "yellow"), ((-34.4, 206.0, 192.0), (-34.6, 215.0, 196.0), (-34.6, 224.3, 195.3), (-34.4, 231.0, 192.2), (-34.0, 234.1, 187.5), (-34.4, 232.1, 180.2), (-34.6, 226.1, 174.7), (-34.6, 216.0, 172.0))),
    # They loop before the edge of the wall; the wires of the lamp above it hang between its two plugs (photo 1).
    "SSC_plugs": (("orange", "yellow"), ((-32.8, 160.0, 204.0), (-29.4, 155.0, 193.6), (-25.8, 154.0, 182.3), (-23.0, 154.0, 173.4), (-24.4, 154.0, 166.2), (-29.6, 156.0, 160.6), (-33.6, 168.0, 153.0), (-35.0, 178.0, 148.4))),
    "SSC_plugs_upper": (("yellow",), ((-32.9, 160.0, 203.0), (-30.8, 156.0, 196.5), (-27.3, 155.0, 184.0), (-26.9, 155.0, 173.8), (-28.9, 156.0, 167.0), (-32.0, 162.0, 160.6), (-34.6, 174.0, 155.6), (-35.0, 178.0, 156.0))),
    "SSC_lamp_bridge": (("orange", "yellow"), ((-2.4, 171.5, 224.1), (3.0, 173.0, 224.6), (8.2, 173.0, 224.2), (7.6, 168.0, 223.2), (2.6, 163.6, 222.4), (-2.4, 162.7, 222.1))),
    "SSC_lamp": (("brown",), ((8.4, 173.4, 224.4), (5.5, 176.0, 228.0), (-2.5, 176.6, 231.0), (-10.0, 177.0, 233.0))),
    "MPO_oven_switch": (("white",), ((-32.4, 187.0, 62.0), (-32.6, 185.4, 72.0), (-29.0, 185.0, 80.4), (-22.0, 185.0, 84.4), (-13.6, 185.0, 84.2), (-6.0, 185.0, 80.4), (-3.0, 185.0, 78.6))),
    # Beside the oven to the coded cable at the turntable (frame 12, on the plate).
    "MPO_corner": (("white", "orange"), ((301.0, 312.0, 78.0), (294.0, 303.0, 82.0), (280.0, 293.0, 82.0), (264.0, 284.0, 81.0), (251.0, 270.0, 80.0), (239.0, 259.0, 87.0), (224.0, 254.0, 92.0), (206.0, 249.0, 93.0))),
}

# White USB cable along the strut (photo 1 with photo 3, gaps 0.7 and 0.9): radius as in parts/electronics.py.
USB_WHITE = ((-92.0, 214.0, 69.0), (-79.0, 206.0, 71.5), (-67.5, 195.4, 73.6), (-57.4, 163.0, 78.0), (-57.0, 140.0, 76.0), (-61.5, 112.0, 69.0), (-62.8, 60.0, 69.0), (-62.5, 10.0, 72.0), (-61.5, -20.0, 73.0), (-60.5, -40.0, 70.0))

# Thin black cable of the camera station: from the clip at the back corner of the oven down past the grey cables and along the
# strut to the end of the USB extension that parts/electronics.py draws (photos 1 and 3, gaps 0.2 to 2; 2.3 to 3 mm across in photo 1).
CAMERA_BLACK = (
    (-38.5, 273.0, 205.0), (-46.0, 270.0, 185.0), (-55.5, 268.3, 161.7), (-60.4, 267.4, 146.9), (-64.3, 263.0, 131.4), (-65.2, 261.5, 113.1), (-64.3, 257.6, 108.0), (-60.2, 250.0, 94.7), (-55.0, 238.0, 84.0),
    (-49.0, 216.0, 82.0), (-41.5, 197.0, 88.0), (-43.0, 178.0, 84.0), (-49.0, 163.0, 76.0), (-53.8, 145.5, 70.0), (-50.0, 125.0, 66.0), (-46.0, 120.0, 65.0),
)

# White cable that hangs out of the clip beside the gateway in a loop (photo 2, 2.5 mm across).
GATEWAY_LOOP = ((-318.0, 266.0, 77.4), (-314.4, 274.7, 77.4), (-311.4, 281.4, 78.0), (-313.7, 287.2, 77.5), (-320.8, 287.4, 76.0), (-327.0, 283.4, 74.0), (-327.5, 274.9, 73.0), (-322.0, 266.0, 73.0))

UPWARD, DOWNWARD, FRONT, BACK, LEFT, RIGHT = (0.0, 0.0, 1.0), (0.0, 0.0, -1.0), (0.0, -1.0, 0.0), (0.0, 1.0, 0.0), (-1.0, 0.0, 0.0), (1.0, 0.0, 0.0)
# name: (middle, way that its wire leaves, way that the narrow side with the hole looks, colour). A plug on a lamp or a sensor
# stands in the socket of the CAD: photos 1 and 3 agree with that to 5 mm. In photo 3 the narrow side of a plug runs along the
# row of its two sockets.
PLUGS = {
    "SLD_lamp_1": ((251.2, -126.2, 106.6), UPWARD, FRONT, "plug_green"),
    "SLD_sensor_1": ((261.2, -126.2, 106.6), UPWARD, FRONT, "ft_red"),
    "SLD_lamp_2": ((251.2, -185.7, 105.5), UPWARD, BACK, "plug_green"),
    "SLD_lamp_2_red": ((261.2, -185.7, 105.5), UPWARD, FRONT, "ft_red"),
    "SLD_sensor_2_red": ((266.2, -186.3, 106.7), UPWARD, FRONT, "ft_red"),
    "SLD_sensor_2": ((276.2, -186.3, 106.7), UPWARD, FRONT, "plug_green"),
    "SLD_lamp_3": ((251.2, -246.2, 106.6), UPWARD, BACK, "plug_green"),
    "SLD_lamp_3_red": ((261.2, -246.2, 106.6), UPWARD, FRONT, "ft_red"),
    "SLD_sensor_3_red": ((266.2, -245.8, 106.7), UPWARD, FRONT, "ft_red"),
    "SLD_sensor_3": ((276.2, -245.8, 106.7), UPWARD, FRONT, "plug_green"),
    # Rows 1, 3, 4 and 6 of the strip on the motor (frames 16, 17, 28, 29), as on the other two motors of the robot.
    "VGR_strip_back_1": ((32.5, -75.5, 113.2), FRONT, DOWNWARD, "plug_green"),
    "VGR_strip_back_2": ((42.5, -75.5, 113.2), FRONT, DOWNWARD, "ft_red"),
    "VGR_strip_back_3": ((47.5, -75.5, 113.2), FRONT, DOWNWARD, "plug_green"),
    "VGR_strip_back_4": ((57.5, -75.5, 113.2), FRONT, DOWNWARD, "ft_red"),
    "VGR_strip_front_1": ((32.5, -48.5, 113.2), BACK, DOWNWARD, "plug_green"),
    "VGR_strip_front_2": ((42.5, -48.5, 113.2), BACK, DOWNWARD, "ft_red"),
    "VGR_strip_front_3": ((47.5, -48.5, 113.2), BACK, DOWNWARD, "plug_green"),
    "VGR_strip_front_4": ((57.5, -48.5, 113.2), BACK, DOWNWARD, "ft_red"),
    "VGR_motor_green": ((82.8, -54.1, 103.6), RIGHT, DOWNWARD, "plug_green"),
    "VGR_motor_blue": ((82.6, -53.9, 96.8), RIGHT, DOWNWARD, "ft_blue"),
    "VGR_switch_red": ((17.6, -86.0, 116.6), BACK, DOWNWARD, "ft_red"),
    "VGR_switch_green": ((23.6, -87.0, 116.6), BACK, DOWNWARD, "plug_green"),
    # Behind the valve only the end of the green one is seen (frame 16, cut at the end of the compressor).
    "VGR_compressor_green": ((146.0, -126.0, 84.0), BACK, DOWNWARD, "plug_green"),
    # Strip at the motor of the belt: two rows in each block, 7.5 mm apart; plugs in both sides of a row (photos 1 and 3, +-2).
    "SLD_motor_green_1": ((304.0, 9.0, 104.7), BACK, UPWARD, "plug_green"),
    "SLD_motor_red_0": ((304.0, 9.0, 112.2), BACK, UPWARD, "ft_red"),
    "SLD_motor_red_1": ((304.0, 9.0, 97.2), BACK, UPWARD, "ft_red"),
    "SLD_motor_red_2": ((304.0, -18.0, 112.2), FRONT, DOWNWARD, "ft_red"),
    "SLD_motor_green_2": ((304.0, -18.0, 104.7), FRONT, DOWNWARD, "plug_green"),
    "SLD_motor_red_3": ((304.0, -18.0, 97.2), FRONT, DOWNWARD, "ft_red"),
    "SLD_tunnel_green": ((317.8, -138.7, 136.6), UPWARD, LEFT, "plug_green"),
    "SLD_tunnel_red": ((317.8, -128.7, 136.6), UPWARD, LEFT, "ft_red"),
    "SLD_far_lamp_red": ((372.7, -128.7, 136.7), UPWARD, RIGHT, "ft_red"),
    "SLD_far_lamp_green": ((372.7, -138.7, 136.7), UPWARD, RIGHT, "plug_green"),
    "SLD_compressor_red": ((442.4, -8.4, 101.5), FRONT, DOWNWARD, "ft_red"),
    "SLD_compressor_green": ((419.7, -8.4, 101.5), FRONT, DOWNWARD, "plug_green"),
    # In the front of the switch, below its lever (photos 1 and 3, left over 0.7 pixels).
    "MPO_switch_red": ((285.0, 96.5, 113.9), FRONT, DOWNWARD, "ft_red"),
    "MPO_switch_green": ((290.0, 96.5, 113.9), FRONT, UPWARD, "plug_green"),
    "MPO_sensor_1_green": ((305.2, 116.5, 136.6), UPWARD, LEFT, "plug_green"),
    "MPO_sensor_1_red": ((305.2, 126.5, 136.6), UPWARD, LEFT, "ft_red"),
    "MPO_sensor_2_green": ((319.8, 96.7, 136.6), UPWARD, LEFT, "plug_green"),
    "MPO_sensor_2_red": ((319.8, 86.7, 136.6), UPWARD, LEFT, "ft_red"),
    "MPO_lamp_green": ((372.0, 95.8, 137.6), UPWARD, RIGHT, "plug_green"),
    "MPO_lamp_red": ((372.0, 85.8, 137.6), UPWARD, RIGHT, "ft_red"),
    "MPO_far_red": ((388.7, 126.5, 136.6), UPWARD, RIGHT, "ft_red"),
    "MPO_far_green": ((388.7, 116.5, 136.6), UPWARD, RIGHT, "plug_green"),
    # On the three small motors of the oven station (photo 5, cut with their faces; +-1.5).
    "MPO_belt_motor_red": ((364.0, 297.2, 100.5), RIGHT, UPWARD, "ft_red"),
    "MPO_belt_motor_green": ((386.0, 295.6, 98.9), BACK, UPWARD, "plug_green"),
    "MPO_feeder_motor_green": ((345.0, 260.0, 103.2), BACK, UPWARD, "plug_green"),
    "MPO_feeder_motor_red": ((345.0, 258.0, 92.4), BACK, UPWARD, "ft_red"),
    "MPO_saw_motor_red": ((252.0, 315.4, 195.4), BACK, UPWARD, "ft_red"),
    "MPO_saw_motor_green": ((252.0, 315.6, 183.8), BACK, UPWARD, "plug_green"),
    "MPO_oven_switch": ((2.0, 185.0, 77.6), LEFT, DOWNWARD, "plug_green"),
    # They stand out beside the edge of the red wall. The second one is green too (photo 3), whatever its name says.
    "SSC_red": ((-35.0, 178.0, 173.0), DOWNWARD, FRONT, "ft_red"),
    "SSC_blue": ((-35.0, 178.0, 160.0), DOWNWARD, FRONT, "plug_green"),
    "SSC_green": ((-35.0, 178.0, 142.0), UPWARD, FRONT, "plug_green"),
    "DPS_entrance_1": ((19.0, -329.0, 91.6), LEFT, DOWNWARD, "plug_green"),
    "DPS_entrance_2": ((26.0, -334.0, 91.3), DOWNWARD, LEFT, "plug_green"),
    # Supply of the TXT: one plug stands in each socket, a second one lies in the cross hole of the first (photos 1 and 3).
    "TXT_supply_red": ((-20.9, -261.8, 95.6), UPWARD, BACK, "ft_red"),
    "TXT_supply_green": ((-13.4, -261.8, 95.9), UPWARD, BACK, "plug_green"),
    "TXT_supply_red_back": ((-21.2, -252.8, 93.9), BACK, DOWNWARD, "ft_red"),
    "TXT_supply_green_back": ((-13.7, -252.8, 94.2), BACK, DOWNWARD, "plug_green"),
    # Socket I3 and the one beside it.
    "TXT_input_red": ((-86.0, -296.4, 93.0), UPWARD, RIGHT, "ft_red"),
    "TXT_input_green": ((-78.5, -296.4, 93.3), UPWARD, RIGHT, "plug_green"),
    # Level in the backs of two lamp blocks of the CAD (lampenstein_7 and _8): both ends in photos 3 and 4, gaps below 0.8.
    "DPS_red": ((107.5, -233.7, 76.6), BACK, LEFT, "ft_red"),
    "DPS_green_1": ((117.4, -233.9, 76.8), BACK, LEFT, "plug_green"),
    "DPS_green_2": ((123.6, -233.9, 76.8), BACK, LEFT, "plug_green"),
    # In the fronts of the same two lamp blocks (photo 4).
    "DPS_front_red": ((107.5, -259.5, 76.6), FRONT, LEFT, "ft_red"),
    "DPS_front_green": ((117.4, -259.5, 76.8), FRONT, LEFT, "plug_green"),
    "HBW_photoresistor_green": ((-202.8, -248.5, 164.6), RIGHT, DOWNWARD, "plug_green"),
    "HBW_photoresistor_red": ((-202.8, -258.5, 164.6), RIGHT, DOWNWARD, "ft_red"),
    "HBW_back_left_red": ((-251.3, -124.8, 199.2), UPWARD, LEFT, "ft_red"),
    "HBW_back_left_green": ((-241.3, -124.8, 199.2), UPWARD, FRONT, "plug_green"),
    "HBW_back_right_green": ((-146.3, -124.8, 201.2), UPWARD, BACK, "plug_green"),
    # A second plug in the hole at the back of each, level (photo 2 with frame 38; photo 1).
    "HBW_back_right_green_side": ((-146.3, -115.8, 199.5), BACK, DOWNWARD, "plug_green"),
    "HBW_back_right_red_side": ((-136.3, -115.8, 199.5), BACK, DOWNWARD, "ft_red"),
    "HBW_back_right_red": ((-136.3, -124.8, 201.2), UPWARD, BACK, "ft_red"),
    "HBW_front_left_red": ((-251.3, -202.3, 196.6), UPWARD, FRONT, "ft_red"),
    "HBW_front_left_green": ((-241.3, -202.3, 196.6), UPWARD, FRONT, "plug_green"),
    "HBW_front_right_green": ((-146.3, -201.8, 196.6), UPWARD, FRONT, "plug_green"),
    "HBW_front_right_red": ((-136.3, -201.8, 196.6), UPWARD, BACK, "ft_red"),
    # The two plugs of the motor lie on different sides (photo 3).
    "HBW_motor_green": ((-137.4, -213.2, 91.2), RIGHT, FRONT, "plug_green"),
    "HBW_motor_red": ((-137.0, -227.1, 90.9), RIGHT, UPWARD, "ft_red"),
    "HBW_limit_switch_red": ((-331.8, -248.3, 121.9), RIGHT, DOWNWARD, "ft_red"),
    "HBW_limit_switch_green": ((-331.8, -253.3, 121.9), RIGHT, DOWNWARD, "plug_green"),
}

# --- Cables of the crane ----------------------------------------------------------------------------------------------

# At home, against its switches, as in photos 1 and 2 and as the model is exported. The points that both photos show were
# triangulated. The lift motor has the terminal strip of the other encoder motors: its rows run along Y (photo 1: the plugs
# stand 5 and 10 mm apart in the plane x -321), and its wires stand up to 20 mm before the motor (yellow loop in photos 1 and 2).
CRANE_BUNDLES = {
    "hbw_travel": {
        # In front of the block of the arm that presses the switch and passes behind these wires on its way down.
        "limit_switch_1": (("brown", "brown"), ((-307.0, -162.6, 330.6), (-299.6, -171.0, 335.0), (-294.0, -183.0, 337.0), (-292.4, -192.0, 337.4), (-292.4, -198.3, 336.0), (-298.4, -205.6, 331.6), (-309.6, -213.4, 327.0), (-317.6, -217.6, 324.6))),
        # Round the clip once and in a wide loop before the mast to the strip (photo 1, cut in planes x -317 to -305).
        "limit_switch_coil": (("brown",), ((-316.6, -219.0, 325.6), (-317.0, -224.0, 331.0), (-317.0, -230.6, 334.2), (-317.0, -233.4, 331.0), (-317.0, -231.0, 325.0), (-317.0, -224.6, 317.8), (-317.0, -219.8, 315.4), (-316.6, -218.6, 320.4), (-316.0, -221.0, 324.0))),
        "limit_switch_2": (("brown", "brown"), ((-317.6, -217.6, 324.6), (-316.0, -220.6, 324.4), (-313.0, -221.4, 321.6), (-311.0, -221.3, 316.4), (-308.0, -220.5, 307.4), (-306.0, -220.9, 298.2), (-305.5, -222.5, 289.0), (-306.0, -226.1, 279.3), (-308.5, -233.9, 275.8), (-312.0, -242.0, 281.1), (-316.5, -249.5, 290.2))),
        "strip_green": (("green",), ((-322.0, -248.5, 330.0), (-325.0, -253.0, 334.0), (-330.0, -263.0, 328.0), (-332.8, -270.0, 318.0), (-338.0, -271.6, 304.2), (-346.1, -272.6, 288.9), (-349.0, -272.0, 273.4), (-351.2, -271.8, 262.0), (-355.6, -271.0, 248.0), (-361.6, -263.4, 237.4))),
        "strip_red": (("red",), ((-322.4, -258.5, 330.0), (-321.2, -262.4, 336.6), (-320.5, -268.7, 339.0), (-319.8, -273.7, 335.0), (-320.4, -276.6, 327.0), (-329.4, -275.0, 308.3), (-340.7, -273.0, 284.9), (-350.0, -272.0, 264.0), (-354.8, -271.0, 248.0), (-361.0, -263.6, 237.4))),
        "strip_yellow": (
            ("yellow",),
            ((-322.0, -263.5, 330.0), (-326.4, -268.0, 330.4), (-330.7, -270.9, 317.0), (-328.8, -273.4, 312.1), (-322.4, -277.5, 312.1), (-317.6, -281.0, 311.0), (-317.8, -283.5, 300.6), (-322.6, -285.4, 291.6), (-329.4, -285.4, 285.0), (-331.6, -283.8, 290.0),
             (-325.2, -281.4, 300.4), (-318.8, -279.6, 307.4), (-311.4, -277.0, 313.0), (-308.4, -271.6, 311.0), (-308.6, -265.6, 301.4)),
        ),
        "strip_low": (("red", "brown"), ((-353.0, -271.4, 257.0), (-346.0, -272.0, 273.0), (-337.2, -272.6, 285.6), (-324.7, -274.0, 299.2), (-316.4, -272.6, 302.6), (-312.1, -270.0, 301.0), (-311.4, -266.0, 294.0), (-315.0, -262.0, 288.0))),
        "strip_back": (("green", "white"), ((-352.6, -268.8, 258.0), (-346.6, -271.0, 267.5), (-335.4, -273.6, 280.5), (-323.8, -275.2, 295.2), (-315.9, -273.8, 302.6), (-310.6, -270.0, 304.0), (-309.4, -266.0, 299.4))),
        "strip_supply": (("orange", "yellow", "orange"), ((-318.6, -251.0, 289.0), (-316.6, -253.6, 285.6), (-315.4, -256.4, 279.0), (-315.2, -258.6, 271.0))),
        "strip_white": (("white",), ((-318.4, -264.0, 290.4), (-315.6, -267.4, 292.4), (-312.0, -268.8, 289.4), (-311.7, -269.6, 284.6), (-315.0, -269.6, 279.6), (-319.6, -268.4, 274.6), (-324.4, -266.8, 271.0))),
        "strip_white_low": (("white",), ((-322.4, -273.5, 291.4), (-326.8, -271.4, 283.6), (-329.2, -269.4, 277.4), (-327.8, -268.6, 273.4), (-322.6, -267.6, 273.6))),
        "strip_violet": (("white", "violet"), ((-319.6, -263.5, 291.0), (-317.4, -262.6, 296.0), (-317.6, -262.0, 290.0), (-318.4, -261.0, 280.0))),
        "strip_blue": (("blue", "green"), ((-321.4, -249.0, 291.6), (-318.6, -250.4, 288.4), (-317.0, -251.6, 300.8), (-312.1, -253.2, 310.3), (-309.8, -253.2, 311.2), (-310.6, -251.6, 303.7), (-313.4, -250.4, 292.0))),
        "motor_loop": (("orange", "brown"), ((-321.4, -266.0, 246.6), (-326.0, -260.0, 230.0), (-329.0, -256.8, 214.0), (-333.0, -258.0, 202.6), (-341.0, -262.6, 197.6), (-349.6, -267.0, 201.6), (-356.6, -267.4, 210.0), (-361.8, -264.4, 221.0), (-363.6, -262.4, 231.0), (-362.6, -262.8, 236.6))),
        "motor_lead": (("brown", "orange"), ((-322.4, -266.0, 247.4), (-326.6, -267.4, 245.6), (-336.5, -267.8, 242.0), (-349.0, -265.8, 236.4), (-357.0, -260.0, 232.6), (-361.0, -255.4, 235.6))),
        "motor_drop": (("grey",), ((-336.5, -267.8, 242.0), (-337.6, -266.0, 232.0), (-341.0, -264.8, 222.0), (-346.0, -266.6, 208.0))),
    },
    "hbw_lift": {
        "fork_motor_green": (("brown",), ((-445.0, -166.0, 358.5), (-445.0, -162.9, 356.0), (-443.0, -157.3, 344.4), (-441.0, -151.7, 332.5), (-438.0, -147.9, 319.2), (-435.0, -146.9, 303.7), (-433.5, -147.0, 286.0))),
        "fork_motor_red": (("red",), ((-456.0, -166.0, 359.5), (-452.0, -159.8, 356.0), (-448.0, -154.7, 344.4), (-444.0, -149.6, 332.0), (-440.0, -146.4, 319.3), (-436.0, -145.5, 304.1), (-433.5, -146.0, 286.0))),
        "fork_loop": (("orange", "orange"), ((-433.5, -146.5, 284.0), (-430.0, -151.8, 292.0), (-430.0, -157.6, 300.6), (-430.0, -160.6, 308.0), (-430.0, -159.2, 312.4), (-430.0, -154.4, 311.4), (-430.0, -150.4, 303.4), (-431.4, -147.6, 294.0), (-433.4, -146.6, 286.0))),
        # In a loop below the clip and in a shallow sag under the arm to its other end (photo 2; web still sM57 1:47).
        "fork_arm": (
            ("orange", "yellow", "brown", "orange", "red", "yellow"),
            ((-433.5, -147.0, 283.0), (-430.0, -147.2, 270.0), (-428.0, -147.4, 257.0), (-424.0, -146.5, 249.6), (-416.0, -145.0, 247.0), (-396.0, -147.0, 243.0), (-365.0, -150.0, 241.0), (-335.0, -152.0, 243.0), (-312.0, -153.0, 246.5)),
        ),
        "fork_switch": (("yellow", "green"), ((-436.0, -145.6, 278.0), (-438.5, -146.5, 270.0), (-436.0, -149.5, 265.5))),
        # In the plane x -362: photo 3 does not show it, so it hangs behind the mast.
        "fork_pair_more": (("orange", "orange", "green"), ((-362.0, -133.6, 267.1), (-362.4, -130.0, 264.0), (-362.0, -133.4, 259.6), (-361.4, -141.8, 250.5), (-360.8, -147.0, 245.6), (-360.0, -150.0, 243.0))),
        "fork_pair": (
            ("white", "black"),
            ((-362.0, -134.0, 267.1), (-362.0, -128.5, 260.8), (-362.0, -124.7, 248.2), (-362.0, -124.6, 235.5), (-362.0, -128.7, 225.8), (-362.0, -134.8, 222.5), (-362.0, -143.9, 226.3), (-362.0, -149.6, 232.0), (-362.0, -151.2, 237.6), (-360.0, -149.5, 242.0)),
        ),
    },
}
CRANE_PLUGS = {
    "hbw_travel": {
        "limit_switch": ((-312.6, -162.4, 330.6), RIGHT, DOWNWARD, "plug_green"),
        "strip_1": ((-322.4, -248.5, 325.0), UPWARD, LEFT, "plug_green"),
        "strip_2": ((-322.4, -258.5, 325.0), UPWARD, LEFT, "ft_red"),
        "strip_3": ((-322.4, -263.5, 325.0), UPWARD, LEFT, "plug_green"),
        "strip_4": ((-322.4, -273.5, 325.0), UPWARD, LEFT, "ft_red"),
        "strip_5": ((-322.4, -248.5, 297.6), DOWNWARD, LEFT, "plug_green"),
        "strip_6": ((-322.4, -258.5, 297.6), DOWNWARD, LEFT, "ft_red"),
        "strip_7": ((-322.4, -263.5, 297.6), DOWNWARD, LEFT, "plug_green"),
        "strip_8": ((-322.4, -273.5, 297.6), DOWNWARD, LEFT, "ft_red"),
        "lift_motor": ((-361.8, -263.3, 243.6), DOWNWARD, FRONT, "plug_green"),
    },
    "hbw_lift": {
        "fork_motor_red": ((-456.0, -168.0, 353.0), UPWARD, FRONT, "ft_red"),
        "fork_motor_green": ((-445.0, -166.0, 353.0), UPWARD, FRONT, "plug_green"),
        "fork_switch": ((-434.0, -152.5, 265.0), BACK, DOWNWARD, "plug_green"),
        "fork_pair": ((-362.0, -140.5, 268.0), BACK, DOWNWARD, "ft_red"),
    },
}
CRANE_CLIPS = {
    "hbw_travel": {"foot_right": ((-281.8, -231.0, 117.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)), "foot_left": ((-331.5, -227.0, 115.5), (1.0, 0.3, 0.0), (0.0, 0.0, 1.0))},
    # The second one holds the cable from the foot, below the end of the arm: its foot is up (photo 3, in line with the cable).
    "hbw_lift": {"arm": ((-433.5, -147.5, 283.0), (0.0, 0.0, 1.0), (0.0, 1.0, 0.0)), "arm_end": ((-306.4, -147.3, 244.3), (0.0, 1.0, 0.4), (0.0, 0.0, -1.0), 10.0)},
}
# The terminal strip lies between the two rows of plugs, its faces level with them, and goes on to the back in a plain black block that
# sits half a grid higher (two pairs of light edges in photo 1, 10 mm apart, cut at x -320.5).
CRANE_STRIP = ((-320.5, -253.6, 311.5), (-320.5, -268.4, 311.5))
CRANE_STRIP_END = (((-322.0, -246.1, 314.0), (-320.5, -231.3, 325.4), "ft_black"),)
# Ferrite core in the leads of the lift motor, as on the gripper robot (photo 1, 26 mm long there): (lower end, upper end), radius, that of
# its hole.
CRANE_FERRITE, FERRITE_RADIUS, FERRITE_HOLE = ((-322.4, -266.0, 247.9), (-314.1, -257.6, 272.4)), 5.4, 3.2
# The first nine wires of the plate cable: out of the clip at the foot, over in a roll, through the second clip and up to the lift motor. Brown,
# yellow, blue and white wire in photos 1 and 3, gaps below 0.1; from the second clip on photo 1 alone.
CRANE_FOOT = (
    [
        Via((-281.8, -236.0, 115.0), (-1.0, 0.0, 0.0)), Via((-282.0, -226.0, 117.4), (-1.0, 0.0, 0.0)), Via((-285.5, -209.8, 117.6), (-1.0, -0.16, 0.0)),
    ],
    Fold(2.8),
    [
        Via((-291.6, -215.4, 120.8), (-0.8, 0.6, 0.25)), Via((-297.4, -222.4, 124.2), (-0.6, 0.4, 0.7)), Via((-303.0, -228.6, 126.2), (-0.35, 0.2, 0.9)), Via((-309.5, -232.0, 126.0), (0.0, 0.1, 1.0)), Via((-318.0, -231.0, 121.5), (0.1, 0.5, 0.85)), Via((-330.0, -228.5, 117.0), (0.1, 0.8, 0.5)),
        Via((-339.0, -231.0, 119.0), (0.3, 0.8, 0.4)), Via((-344.0, -239.0, 134.0), (0.8, 0.4, 0.3)), Via((-338.0, -249.0, 165.0), (1.0, 0.1, 0.1)), Via((-331.0, -255.0, 200.0), (0.9, 0.4, 0.1)), Via((-325.0, -261.0, 228.0), (0.7, 0.7, 0.1)),
        Via((-321.6, -265.4, 246.0), (0.6, 0.8, 0.1)),
    ],
)
_STEP = ribbon.PITCH
# The oven crane stood at 193.7 in the pictures; the model is exported with it at 124.
OVEN_CRANE_SHIFT = 124.0 - 193.7
# Cables between a fixed and a moving point: at the oven crane, between the plate and the foot of the warehouse crane, and
# between that foot and its arm: (node, place at home, step from wire to wire).
HANGING = {
    # Lead of the motor of the oven crane, in an arc from the front of the oven (photo 3 with frames 14, 15 and 17, gaps 0.1).
    "MPO_oven_to_crane": wires.Hanging(
        ("strand_brown", "strand_orange"),
        (
            *(("MPO", at, (0.0, 0.5, 1.2)) for at in ((107.0, 99.0, 77.0), (109.0, 94.0, 84.0), (112.0, 91.0, 90.0), (120.0, 84.8, 104.3))),
            *(
                ("mpo_crane_travel", (x + OVEN_CRANE_SHIFT, y, z), (0.0, 0.5, 1.2))
                for x, y, z in ((174.0, 77.1, 147.8), (186.0, 77.5, 154.9), (198.0, 78.0, 160.5), (202.0, 80.5, 159.0), (199.5, 84.0, 152.0), (196.4, 88.0, 143.5), (192.1, 93.0, 131.4))
            ),
        ),
    ),
    # Brown lies at +X. In the bow before the foot it stands up and folds along the white wire: in the clip the last five wires lie
    # before the first eight (first, white and last wire in photos 1 and 3, most gaps below 0.1). The places are those of the white one.
    "HBW_plate_to_foot": wires.Hanging(
        FOURTEEN,
        (
            ("HBW", (-273.9, -62.0, 72.6), (-_STEP, 0.0, 0.0)), ("HBW", (-273.7, -84.0, 72.6), (-_STEP, 0.0, 0.0)), ("hbw_travel", (-272.2, -196.0, 73.4), (-_STEP, 0.0, 0.0)), ("hbw_travel", (-271.0, -214.0, 73.6), (-1.25, 0.0, -0.25)),
            ("hbw_travel", (-270.0, -231.0, 75.4), (-1.15, 0.0, -0.35)), ("hbw_travel", (-269.6, -246.5, 85.5), (-0.9, 0.1, -0.7), (-1.2, 0.0, -0.35)), ("hbw_travel", (-274.0, -254.8, 98.6), (-0.95, -0.25, -0.85), (-1.1, -0.2, -0.6)),
            ("hbw_travel", (-279.0, -250.8, 103.2), (-0.56, -0.5, -0.2), (-1.1, -0.2, -0.1)), ("hbw_travel", (-279.4, -240.0, 107.0), (0.6, -0.4, 0.0), (-1.0, -0.4, -0.1)), ("hbw_travel", (-277.8, -233.0, 114.0), (0.95, -0.15, 0.0), (-0.95, -0.15, 0.0)),
        ),
        pivot=8,
    ),
    # The last six wires of that cable, white to yellow, edges in photos 1 and 3 (gaps below 0.1); the grey one is seen in neither. As
    # much rides with the arm as stays above the plate when the arm is down (121 mm); the rest makes a bow then.
    "HBW_foot_to_arm": wires.Hanging(
        colours(7, 7),
        (
            ("hbw_lift", (-307.6, -146.0, 244.6), (_STEP, 0.0, 0.0)), ("hbw_lift", (-307.5, -157.0, 238.3), (_STEP, 0.0, 0.0)), ("hbw_lift", (-307.5, -185.3, 223.9), (_STEP, 0.0, 0.0)), ("hbw_lift", (-306.6, -204.0, 214.0), (_STEP, 0.0, 0.0)),
            ("hbw_lift", (-305.0, -222.5, 204.6), (_STEP, 0.0, 0.0)), ("hbw_travel", (-304.6, -250.5, 146.0), (_STEP, 0.0, 0.0)), ("hbw_travel", (-305.4, -247.0, 125.0), (_STEP, 0.0, 0.0)),
            ("hbw_travel", (-306.0, -236.0, 117.6), (1.2, 0.0, -0.3)), ("hbw_travel", (-309.0, -225.6, 115.2), (0.9, 0.5, 0.1)), ("hbw_travel", (-307.4, -217.4, 115.2), (0.3, 1.0, 0.4)), ("hbw_travel", (-300.6, -211.8, 114.6), (0.2, 0.9, 0.3)),
            ("hbw_travel", (-291.0, -212.0, 113.8), (0.1, 0.9, 0.3)), ("hbw_travel", (-284.5, -217.5, 113.6), (0.9, 0.4, 0.1)),
        ),
        lanes=(1, 0, 1, 2, 3, 4, 5),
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
    # Block in which the ribbon beside the turntable of the oven lies (frame 12).
    "clip_MPO_turntable": (((250.0, 250.6, 71.0), (262.0, 253.0, 84.0), "ft_red"), ((250.0, 250.6, 84.0), (262.0, 264.4, 88.4), "ft_red")),
    "hook_DPS": (((11.6, -321.6, 88.6), (17.6, -316.2, 94.4), "ft_red"),),
}
# Terminal strips of two lamp blocks each: (middles of their faces, way of the strip, way the faces look). On the motor that turns the
# gripper robot (frame 17, cut at its height) and at the motor of the belt of the sorting line (its top in photos 1 and 3, the rest by its
# plugs).
STRIPS = {
    "strip_VGR_motor": (((37.5, -62.0, 118.0), (52.5, -62.0, 118.0)), RIGHT, UPWARD),
    "strip_SLD_motor": (((298.5, -4.5, 93.5), (298.5, -4.5, 108.5)), UPWARD, LEFT),
}
# Block on the edge of the plate through which the cable of the environment sensor and two wires run: a front and a back wall and
# a narrow bar over them, corners in photos 1 and 3 (gaps 0.1 to 2.3). The holes (middle on the front wall, radius): photo 3.
SENSOR_CLIP = (
    ((-180.0, -261.3, 69.0), (-164.9, -257.3, 83.3), "ft_red"),
    ((-180.0, -249.7, 69.0), (-164.9, -245.8, 83.3), "ft_red"),
    ((-180.0, -259.0, 69.0), (-164.9, -247.0, 71.6), "ft_red"),
    ((-173.2, -260.0, 82.6), (-170.8, -244.6, 86.4), "ft_red"),
)
SENSOR_CLIP_HOLES = (((-172.4, -261.3, 79.6), 1.7), ((-178.0, -261.3, 75.6), 1.5), ((-166.9, -261.3, 75.6), 1.5))
# Clips that the CAD does not have: (middle, way of the wires, up, its room where it is wider than usual).
CLIPS = {
    "corner_of_the_oven": ((-39.5, 190.5, 90.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), 12.0),
    "delivery": ((8.0, -249.0, 81.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),
    # Where the cable of the delivery station turns to the plate of the gripper robot (photos 1 and 3, gap 0.9).
    "delivery_bend": ((-34.5, -43.0, 78.4), (0.3, 1.0, 0.0), (0.0, 0.0, 1.0)),
    "VGR": ((99.9, -118.5, 84.5), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),
    "SLD_tunnel": ((308.2, -106.0, 111.0), (1.0, -0.4, 0.0), (0.0, 0.0, 1.0)),
    "SLD_motor": ((309.4, 20.6, 114.6), (0.6, 0.3, -0.5), (0.4, 0.0, 1.0)),
    # Upside down: photos 1 and 3 look on its foot.
    "SLD_motor_low": ((310.6, -38.0, 107.4), (0.0, 1.0, 0.7), (0.0, 0.0, -1.0)),
    # On the motor of the feeder, round the ribbon beside the turntable (photo 5; the CAD has a clip there that stands across).
    "MPO_feeder": ((316.0, 238.4, 121.6), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), 13.0),
    # On the side of the belt (photo 5, +-1).
    "SLD_side_back": ((381.7, 52.6, 106.6), (0.0, 1.0, 0.0), (1.0, 0.0, 0.0)),
    "SLD_side_middle": ((381.7, -11.7, 106.0), (0.0, 1.0, 0.0), (1.0, 0.0, 0.0)),
    "SLD_side_front": ((381.7, -104.5, 108.6), (0.0, 1.0, 0.0), (1.0, 0.0, 0.0)),
    "MPO_ribbon": ((308.8, 184.0, 106.6), (0.0, 1.0, 0.4), (0.0, 0.0, 1.0)),
    "SSC_corner": ((-37.4, 275.4, 210.0), (0.0, 0.0, 1.0), (-1.0, 0.0, 0.0)),
    "limit_switch": ((-245.7, -258.5, 80.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
    "HBW_leg": ((-244.4, -205.4, 129.8), (1.0, 0.0, -0.3), (0.0, -1.0, 0.0)),
    # Round the white patch cables where they pass the travel motor of the crane (photos 1 and 2, gap 0.7).
    "patch_cables": ((-363.0, 196.0, 128.2), (1.0, 0.0, 0.1), (0.0, 0.0, 1.0), 13.6, 9.4),
    # Two beside the gateway (photo 2 alone, on the plate; +-8), the front one with a loop of white cable.
    "gateway_back": ((-281.8, 282.9, 77.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),
    "gateway_front": ((-314.0, 274.7, 77.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),
}
# Black tie round one patch cable, with a flag for a label: ring and corners in photos 1 and 2, gaps 0.1 to 2.0.
FLAG_RING, FLAG_RADIUS = ((-302.8, 193.1, 136.1), (-299.4, 193.1, 136.5)), 3.5
FLAG = ((-307.5, 198.7, 139.4), (-300.2, 201.6, 138.6), (-299.5, 207.6, 153.5), (-310.4, 208.3, 147.9))
FLAG_STEM = ((-303.4, 196.0, 137.6), (-299.4, 196.0, 138.0), (-300.2, 201.6, 138.6), (-307.5, 198.7, 139.4))
# Where its white letter stands, the way it reads and the way it looks (photos 1 and 2 show a "C" or "G").
FLAG_PRINT = ((-304.6, 204.2, 145.2), (1.0, 0.0, 0.0), (0.0, -0.85, 0.5))
# The two struts over the pack, by the red blocks at their ends (photos 1 and 3, +-2).
STRAPS = (((-201.3, 158.0, 74.6), (-157.6, 158.0, 74.6)), ((-201.3, 10.0, 74.6), (-157.6, 10.0, 74.6)))

# --- Drawing ----------------------------------------------------------------------------------------------------------

# How far a cable lies out of its measured course here and there: no real one is quite flat (estimate).
UNEVEN, UNEVEN_CODED = 0.4, 1.1


def _grey_cables(parent: bpy.types.Object) -> None:
    for station in STACK_ORDER:
        # The lower layers of the stack have no room for waves of their own.
        uneven = UNEVEN if station == STACK_ORDER[-1] else 0.0
        ribbon.grey(f"ribbon_grey_{station}", parent, GREY[station], WIRES, "left", uneven=uneven, seed=1, covered_to_x=STACKED_TO_X[station])
        ribbon.plug(f"plug_ST1_{station}", parent, layout.ST1_HEADER[station], WIRES, layout.BOARD_TURN[station])
    ribbon.grey("ribbon_grey_sensor", parent, SENSOR_CABLE, SENSOR_WIRES, "left", uneven=UNEVEN, seed=2, print_every=ribbon.PRINT_EVERY_NARROW)
    wires.blocks("plug_sensor", parent, SENSOR_PLUGS)


def _coded_cables(parent: bpy.types.Object) -> None:
    for name, course in CODED.items():
        ribbon.coded(f"ribbon_coded_{name}", parent, course, CODED_WIRES.get(name, FOURTEEN), "right" if name in FIRST_ON_THE_RIGHT else "left", uneven=UNEVEN_CODED, seed=3)
    for name, rows in BANDS.items():
        wires.band(f"ribbon_coded_{name}_bow", parent, rows, FOURTEEN)
    for name, course in BAND.items():
        ribbon.coded(f"ribbon_coded_{name}", parent, course, BAND_WIRES, "left", uneven=UNEVEN, seed=3)
    for station, pins in layout.MODEL_HEADER_PINS.items():
        for index, count in enumerate(pins):
            ribbon.plug(f"plug_model_{station}_{index + 1}", parent, layout.MODEL_HEADERS[station][index], count, layout.BOARD_TURN[station])


def _strip(name: str, parent: bpy.types.Object, faces: tuple, along: tuple, look: tuple) -> None:
    for index, at in enumerate(faces):
        wires.lamp_block(f"{name}_{index + 1}", parent, at, along, look)


def _holders(parent: bpy.types.Object) -> None:
    for name, corners in CLAMPS.items():
        wires.blocks(name, parent, corners)
    for index, (low, high) in enumerate(STRAPS):
        wires.strap(f"strap_{index + 1}", parent, low, high)
    for name, (faces, along, look) in STRIPS.items():
        _strip(name, parent, faces, along, look)
    for name, (at, along, up, *wide) in CLIPS.items():
        wires.clip(f"clip_{name}", parent, at, along, up, *wide)
    tie = kit.group("tie_patch_cable", parent, kit.FROM_PHOTOS)
    kit.cylinder("ring", tie, *FLAG_RING, FLAG_RADIUS, "connector", segments=16)
    wires.sheet("flag", tie, FLAG, "connector")
    wires.sheet("stem", tie, FLAG_STEM, "connector")
    kit.text("letter", wires.turned("print", tie, *FLAG_PRINT), "G", (0.0, 0.0, 0.25), 5.0, "print_white", depth=0.0)
    clip = kit.group("clip_sensor", parent, kit.FROM_PHOTOS)
    wires.blocks("wall", clip, SENSOR_CLIP)
    for index, ((x, y, z), radius) in enumerate(SENSOR_CLIP_HOLES):
        kit.cylinder(f"hole_{index + 1}", clip, (x, y + 1.0, z), (x, y - wires.MARK_ABOVE, z), radius, "hole_black", segments=12)


def _bundles(parent: bpy.types.Object, bundles: dict) -> None:
    for name, (names, points, *row) in bundles.items():
        turns = curves.length([Vector(point) for point in points]) / WIRE_LAY
        wires.bundle(f"wire_{name}", parent, points, names, turns=turns, row=row[0] if row else None)


def _single_wires(parent: bpy.types.Object) -> None:
    _bundles(parent, BUNDLES)
    for name, (at, out, face, colour) in PLUGS.items():
        wires.plug(f"plug_{name}", parent, at, out, face, colour)
    wires.wire("cable_usb_white", parent, USB_WHITE, "wire_white", radius=2.1)
    wires.wire("cable_gateway_white", parent, GATEWAY_LOOP, "wire_white", radius=1.25)
    wires.wire("cable_camera_black", parent, CAMERA_BLACK, "wire_black", radius=1.4)


def _moving_cables(factory: bpy.types.Object, parent: bpy.types.Object) -> None:
    """What rides with the crane is drawn where it is at home, the exported pose, and then hung on the joint."""
    for joint, bundles in CRANE_BUNDLES.items():
        riding = kit.group(f"CABLES_ON_{joint}", parent, kit.FROM_PHOTOS)
        _bundles(riding, bundles)
        for name, (at, out, face, colour) in CRANE_PLUGS[joint].items():
            wires.plug(f"plug_HBW_{name}", riding, at, out, face, colour)
        for name, (at, along, up, *wide) in CRANE_CLIPS[joint].items():
            wires.clip(f"clip_HBW_{name}", riding, at, along, up, *wide)
        if joint == "hbw_travel":
            _strip("strip_HBW_motor", riding, CRANE_STRIP, FRONT, RIGHT)
            wires.blocks("strip_HBW_motor_end", riding, CRANE_STRIP_END)
            ribbon.coded("ribbon_coded_HBW_foot", riding, CRANE_FOOT, colours(0, 9), "right")
            wires.core("ferrite_HBW", riding, *CRANE_FERRITE, FERRITE_RADIUS, FERRITE_HOLE)
        if joint in bpy.data.objects:
            kit.adopt(riding, bpy.data.objects[joint])
    for name, cable in HANGING.items():
        wires.hanging(f"wire_{name}", factory, parent, cable)


def build(factory: bpy.types.Object) -> None:
    cables = kit.group("CABLES", factory, kit.FROM_PHOTOS)
    ribbons = kit.group("CABLES_RIBBONS", cables, kit.FROM_PHOTOS)
    _grey_cables(ribbons)
    _coded_cables(ribbons)
    _single_wires(kit.group("CABLES_WIRES", cables, kit.FROM_PHOTOS))
    _holders(kit.group("CABLES_HOLDERS", cables, kit.FROM_PHOTOS))
    _moving_cables(factory, kit.group("CABLES_MOVING", cables, kit.FROM_PHOTOS))
