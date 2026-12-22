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
        Fold(7.0, over=False),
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

def _from_header(station: str, index: int, way: tuple[float, float]) -> list[tuple[float, float, float]]:
    """The start of a coded cable that leaves a model header this way."""
    return ribbon.loop_behind_plug(layout.MODEL_HEADERS[station][index], (-way[0], -way[1]), ribbon.CODED_LOOP)[::-1]


CODED = {
    # The pack of the warehouse, x -200 .. -163 (photos 1 and 2, frames 11 and 21). One cable folds below the rack to the
    # crane, the other goes on, on a slant, under the plate of the red block at the conveyor.
    "HBW_crane": (
        [*_from_header("HBW", 1, (0.0, -1.0)), (-205.0, HBW_HEADER_Y - 7.0, HBW_Z), (-195.0, 210.0, 80.0), (-191.0, 194.0, PACK_Z), (-190.6, 160.0, PACK_Z), (-191.0, 130.0, PACK_Z + 0.8), (-190.2, 85.0, PACK_Z), (-190.7, 45.0, PACK_Z + 1.6), (-190.5, 10.0, PACK_Z), (-191.0, -12.0, 73.6), (-190.0, -38.0, PACK_Z)],
        Fold(1.6),
        [(-277.5, -38.0, PACK_Z)],
        Fold(1.6),
        [(-272.0, -70.0, PACK_Z)],
    ),
    # Its last part: photo 2 (17 pixels wide where it goes under the plate at (1260, 850), so flat there) and frame 11.
    "HBW_conveyor": (
        [
            *(Via(at, (1.0, 0.0, 0.0)) for at in _from_header("HBW", 0, (0.0, -1.0))),
            *((-176.0, HBW_HEADER_Y - 7.0, HBW_Z), (-173.0, 210.0, 80.0), (-172.2, 194.0, PACK_Z), (-172.2, 160.0, PACK_Z), (-172.8, 125.0, PACK_Z), (-171.7, 80.0, PACK_Z + 1.2), (-172.4, 42.0, PACK_Z + 0.6), (-172.4, 10.0, PACK_Z)),
            Via((-172.4, -8.0, 74.0), (1.0, 0.0, -0.1)), Via((-168.5, -28.0, 75.4), (0.93, 0.0, -0.35)), Via((-162.5, -52.0, 75.4), (0.95, 0.0, -0.3)), Via((-156.6, -80.0, 73.4), (1.0, 0.0, -0.15)),
        ],
    ),
    # From below the turntable of the gripper robot it folds up into a red clip, curling on the way (photo 3: 15 mm wide at the
    # fold, 9 at the clip; fold and clip also in frames 16, 17 and 28, gaps 1.3 to 2.5). Behind the clip it is loose wires.
    "VGR": (
        [(58.0, -148.0, 72.0), (98.5, -148.0, 72.4)],
        Fold(2.4),
        [Via((98.4, -133.0, 77.0), (0.98, 0.0, -0.2)), Via((98.0, -124.0, 83.5), (0.75, 0.2, 0.6)), Via((97.5, -115.0, 88.0), (0.5, 0.2, 0.85))],
    ),
    "VGR_board": ([*_from_header("VGR", 0, (0.0, -1.0)), (43.5, -33.0, 85.0), (50.0, -43.0, 81.0)],),
    # Both cables of the sorting line fold into one pack beside the board, go round its front corner in a flat bow, and end at
    # the first clip below the bins (photos 1 and 3, +-2).
    "SLD_1": (
        [*_from_header("SLD", 0, (1.0, 0.0)), (SLD_X + 7.0, -5.2, SLD_Z + 2.4), (SLD_X + 14.0, -6.0, SLD_Z + 5.4), (294.7, -6.8, 93.0)],
        Fold(3.0, over=False),
        [(292.4, -45.0, 84.0), (291.0, -62.0, 79.5), (290.8, -88.6, 74.4)],
        Fold(2.0),
        [(262.0, -91.0, 75.8), (245.0, -93.5, 78.0), (228.0, -91.5, 76.5), (215.0, -90.4, 75.6)],
        Fold(3.0, over=False),
        [(215.5, -108.0, 75.6), Via((219.0, -121.0, 76.4), (0.8, 0.0, 0.6))],
    ),
    "SLD_2": (
        [*_from_header("SLD", 1, (1.0, 0.0)), (SLD_X + 7.0, -38.2, SLD_Z + 3.0), (291.0, -39.0, 94.0)],
        Fold(4.0, over=False),
        [(290.8, -62.0, 80.8), (290.2, -87.4, 73.2)],
        Fold(4.2),
        [(262.0, -89.8, 77.0), (245.0, -91.8, 79.3), (228.0, -90.5, 77.9), (216.0, -89.4, 76.9)],
        Fold(5.4, over=False),
        [(216.5, -108.0, 73.6), Via((220.0, -121.0, 74.6), (0.8, 0.0, 0.6))],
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
    # To the delivery station: through the clip at the corner of the oven, beside the strut, under the SLD cable, and through
    # three clips along the gripper plate. Photos 1 and 3 show it on its edge most of the way, as dark as a bundle beside the
    # strut, and flat only before the last clip. +-3.
    "delivery": (
        [
            Via((-70.0, 244.0, 80.0), (0.5, 0.3, 0.8)), Via((-58.0, 222.0, 88.0), (0.5, 0.0, 0.85)), Via((-41.0, 191.0, 90.0), (0.3, 0.0, 0.95)), Via((-38.0, 170.0, 82.0), (0.6, 0.0, 0.8)),
            Via((-36.6, 140.0, 74.0), (0.5, 0.0, 0.87)), Via((-36.2, 105.0, 71.0), (0.4, 0.0, 0.9)), Via((-36.2, 60.0, 70.0), (0.6, 0.0, 0.8)), Via((-35.6, 5.0, 70.0), (0.7, 0.0, 0.7)), Via((-34.8, -30.0, 73.0), (0.5, 0.0, 0.87)),
            Via((-34.0, -44.0, 76.5), (0.3, 0.2, 0.93)), Via((-24.0, -56.0, 76.5), (0.4, 0.4, 0.8)), Via((-11.0, -67.0, 76.5), (0.3, 0.2, 0.93)), Via((-8.2, -78.0, 76.0), (0.3, 0.0, 0.95)), Via((-8.6, -110.0, 75.0), (0.6, 0.0, 0.8)),
            Via((-8.6, -143.0, 76.0), (0.3, 0.0, 0.95)), Via((-6.6, -158.0, 77.0), (0.6, 0.0, 0.8)), Via((-1.5, -172.0, 78.0), (0.95, 0.0, 0.3)), Via((2.2, -190.0, 76.0), (0.8, 0.0, -0.6)),
            Via((5.8, -208.0, 74.6), (0.95, 0.0, 0.3)), Via((9.0, -226.0, 75.0), (0.85, 0.0, 0.5)), Via((9.0, -240.0, 78.0), (0.6, 0.0, 0.8)), Via((8.0, -252.0, 80.0), (0.4, 0.0, 0.9)),
        ],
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
# Wires of a coded cable, brown first; the others have fourteen.
CODED_WIRES = {"VGR_board": colours(0, 8), "MPO_turntable": colours(0, 10), "MPO_board": colours(0, 10), "SSC_lamps": colours(0, 10), "delivery": colours(0, 9)}


# --- Single wires ----------------------------------------------------------------------------------------------------

# Two wires that lie together wind round each other about once in this length (photo 3, estimate).
WIRE_LAY = 160.0
# name: (colours, points). Matched between photos 1 and 3, most gaps below 0.5 mm; where a wire runs in the plane of both
# cameras its ends are measured and the middle lies in the plane of the part behind it. The frames of the pan-tilt camera
# have one place for all of them, so a point that only they show was cut with the height or the face of the part it lies on.
BUNDLES = {
    # Along the foot of the bins, through the three clips of the CAD; between the clips the pack opens to both sides.
    "SLD_trunk": (("white", "white", "black", "grey"), ((219.6, -119.0, 75.6), (219.5, -134.0, 76.5), (219.6, -147.0, 73.6), (217.5, -162.0, 74.6), (217.4, -177.0, 77.0), (217.8, -200.0, 75.6), (216.2, -222.0, 76.0), (215.4, -238.0, 79.0))),
    "SLD_trunk_cold": (("green", "blue", "blue"), ((219.6, -119.0, 76.5), (216.5, -130.0, 77.5), (213.6, -144.0, 74.6), (213.4, -157.0, 74.0), (216.0, -169.0, 76.0), (217.4, -177.0, 77.5))),
    "SLD_trunk_warm": (("orange", "yellow", "orange", "brown"), ((220.0, -119.0, 77.5), (223.0, -130.0, 78.5), (225.2, -146.0, 76.0), (223.4, -161.0, 76.0), (219.6, -171.0, 78.0), (217.6, -177.0, 78.5))),
    "SLD_trunk_end": (("violet", "brown", "violet"), ((217.4, -177.0, 78.5), (214.6, -190.0, 75.5), (214.2, -206.0, 74.2), (218.4, -224.0, 75.5), (215.6, -238.0, 80.0))),
    "SLD_front": (("white", "white", "grey"), ((215.4, -238.0, 79.5), (213.0, -252.0, 82.0), (208.0, -267.0, 84.0), (203.0, -283.0, 82.0))),
    "SLD_sensor_1": (("orange", "yellow"), ((219.0, -126.0, 79.5), (226.0, -121.0, 84.0), (236.3, -124.0, 96.0), (244.6, -129.3, 104.4), (252.1, -131.0, 109.0), (258.0, -128.5, 112.0), (261.0, -124.9, 111.4))),
    "SLD_lamp_1": (("white",), ((247.0, -130.0, 106.0), (252.0, -129.5, 113.0), (252.5, -125.5, 115.0), (250.0, -122.0, 109.5))),
    "SLD_lamp_2": (
        ("orange", "brown"),
        ((219.0, -174.0, 79.0), (220.5, -186.0, 80.0), (225.0, -194.0, 85.0), (233.0, -198.5, 93.0), (242.1, -199.2, 99.9), (250.6, -197.3, 107.6), (255.7, -192.4, 111.2), (259.4, -186.0, 111.6)),
    ),
    "SLD_lamp_2_short": (("yellow",), ((251.5, -197.0, 108.0), (256.0, -194.0, 114.5), (253.5, -189.5, 116.0), (250.8, -187.1, 110.0))),
    "SLD_sensor_2_short": (("blue",), ((263.0, -196.0, 108.8), (270.0, -193.0, 115.0), (269.5, -188.0, 117.0), (267.0, -185.8, 113.0))),
    "SLD_lamp_3_short": (("violet",), ((246.0, -258.0, 107.0), (252.0, -255.0, 114.0), (251.5, -250.0, 116.0), (249.5, -247.3, 112.5))),
    "SLD_sensor_3_short": (("grey",), ((261.0, -257.6, 110.5), (268.5, -254.0, 117.0), (269.5, -249.0, 118.0), (267.4, -245.2, 113.5))),
    "SLD_sensor_2": (
        ("green", "blue"),
        ((213.0, -181.0, 75.0), (213.4, -190.0, 77.5), (222.0, -198.0, 85.0), (241.1, -200.5, 100.7), (257.3, -198.7, 107.7), (267.5, -194.2, 109.4), (274.3, -188.0, 113.2)),
    ),
    "SLD_lamp_3": (("violet", "grey"), ((215.6, -240.0, 81.0), (219.0, -251.0, 84.0), (229.0, -257.0, 92.0), (241.9, -258.5, 102.0), (249.0, -257.5, 109.0), (255.0, -253.0, 111.8), (259.1, -245.7, 112.4))),
    "SLD_sensor_3": (("brown", "grey"), ((216.0, -240.0, 80.0), (220.0, -252.0, 83.0), (231.0, -259.5, 92.0), (247.8, -260.5, 105.0), (263.5, -257.1, 110.9), (271.4, -252.0, 113.0), (275.5, -245.6, 113.3))),
    # Six wires from the pack beside the board past the tunnel to the clip on the motor of the belt.
    "SLD_motor": (
        ("orange", "yellow", "orange", "white", "brown", "orange"),
        ((294.0, -50.0, 81.5), (301.3, -49.0, 83.1), (309.0, -45.0, 88.0), (311.6, -38.0, 95.6), (311.8, -27.0, 101.6), (313.4, -13.0, 104.4), (314.0, 6.3, 106.4), (311.4, 17.0, 110.0), (309.4, 21.0, 114.5)),
    ),
    "SLD_motor_strip": (("brown", "red"), ((303.3, -23.0, 95.0), (303.6, -28.0, 92.0), (304.6, -34.0, 87.4), (307.0, -42.0, 86.6), (308.4, -46.0, 87.0))),
    "SLD_motor_strip_high": (("brown", "black"), ((303.7, 14.0, 108.7), (303.4, 18.6, 110.4), (305.6, 20.6, 113.4), (309.0, 21.0, 114.5))),
    # From that clip on: over the tunnel, to the light barrier in front of the oven, to the limit switch and to a strip below it.
    "MPO_over_tunnel": (("brown", "orange", "green"), ((309.4, 21.0, 115.0), (303.8, 21.5, 121.0), (303.4, 24.0, 129.0), (308.0, 31.0, 134.0), (315.4, 38.0, 133.6), (323.0, 46.0, 132.0))),
    "MPO_sensor_2": (
        ("yellow", "orange"),
        ((318.0, 93.0, 147.0), (314.7, 95.5, 147.6), (309.0, 95.6, 142.0), (302.5, 94.7, 134.2), (295.8, 91.3, 120.8), (294.6, 88.0, 111.8), (293.5, 78.0, 104.0), (294.0, 64.0, 101.5), (297.0, 48.0, 103.0), (302.0, 33.0, 109.0), (309.0, 21.0, 114.5)),
    ),
    "MPO_switch": (("brown",), ((280.5, 97.5, 114.0), (285.6, 92.7, 110.7), (283.5, 84.0, 106.3), (283.8, 70.0, 105.1), (288.2, 55.0, 106.1), (291.9, 44.2, 109.4), (299.0, 35.0, 112.0), (309.0, 21.5, 114.0))),
    "MPO_switch_white": (("white",), ((286.8, 97.4, 114.2), (287.9, 95.0, 110.5), (286.4, 91.0, 105.4), (284.4, 82.0, 105.0), (284.2, 70.0, 104.0))),
    "MPO_strip": (("brown", "grey"), ((289.8, 60.0, 80.7), (289.2, 51.0, 93.3), (291.2, 42.0, 104.6), (293.3, 33.0, 113.0), (299.4, 26.8, 115.5), (309.0, 21.0, 114.0))),
    "MPO_grey": (("grey",), ((301.7, 30.0, 100.0), (301.4, 30.0, 111.0), (303.4, 29.0, 120.7), (308.0, 23.0, 117.0))),
    # Light barriers of the conveyor in front of the oven: plugs and what is seen of their wires (gaps 0.2 to 1.6).
    "MPO_sensor_1": (("violet", "blue"), ((305.4, 129.0, 146.0), (307.5, 124.0, 151.0), (311.6, 119.0, 147.5), (313.6, 118.0, 138.6), (311.9, 118.0, 129.0))),
    "MPO_sensor_1_green": (("green",), ((306.9, 119.7, 143.5), (309.4, 118.0, 149.0), (312.3, 117.0, 146.0), (311.5, 117.0, 137.0), (309.8, 117.0, 129.0))),
    "MPO_sensor_1_back": (("orange", "white"), ((301.7, 130.0, 128.9), (299.0, 130.0, 135.0), (293.6, 130.0, 137.2), (289.0, 130.0, 135.0), (286.4, 130.0, 129.4))),
    "MPO_lamp": (("grey", "white"), ((371.4, 93.0, 151.5), (371.2, 96.0, 155.0), (374.4, 105.0, 157.0), (380.0, 116.0, 154.0), (386.6, 126.0, 147.6), (389.8, 131.4, 140.4))),
    "MPO_lamp_down": (("blue", "green"), ((371.4, 92.0, 151.0), (374.9, 92.0, 149.0), (379.4, 93.0, 141.4), (384.0, 94.0, 134.0), (386.7, 95.0, 128.8), (387.5, 96.0, 118.0))),
    # Colour sensor of the sorting line: up from the pack, through a clip on the edge of the belt, and over to its plugs.
    "SLD_tunnel": (
        ("green", "blue", "green"),
        ((297.0, -52.0, 77.0), (300.6, -61.0, 75.5), (297.8, -75.6, 75.5), (298.7, -89.6, 78.0), (302.0, -98.0, 84.0), (302.0, -101.5, 95.0), (302.4, -101.5, 107.0), (304.6, -103.5, 113.0), (308.2, -106.0, 111.0), (312.0, -112.0, 109.5), (313.0, -118.0, 113.0), (309.0, -124.0, 124.0), (306.1, -127.8, 134.7)),
    ),
    "SLD_tunnel_red": (("blue", "violet"), ((306.1, -127.8, 134.7), (306.0, -131.6, 141.0), (307.5, -132.6, 145.1), (311.2, -132.0, 149.0), (316.0, -127.4, 147.0))),
    "SLD_tunnel_green": (("green", "brown"), ((307.5, -127.2, 134.3), (308.6, -130.0, 138.5), (310.7, -130.8, 141.5), (314.5, -134.4, 145.6), (318.7, -135.6, 141.5))),
    # Lamp across the belt from it, and the plugs of the compressor behind.
    "SLD_far_lamp": (("white", "violet"), ((371.1, -127.7, 140.8), (373.4, -127.6, 145.8), (376.4, -129.0, 143.0), (377.6, -130.5, 134.0), (378.5, -130.5, 118.0))),
    "SLD_far_lamp_green": (("white",), ((371.5, -137.0, 140.0), (375.0, -135.4, 144.0), (378.0, -132.0, 139.0), (379.0, -130.5, 118.0))),
    "SLD_compressor_red": (("white",), ((439.7, -19.0, 106.0), (440.6, -24.5, 102.0), (440.4, -25.0, 90.0), (436.0, -22.0, 78.0))),
    "SLD_compressor_green": (("grey",), ((418.0, -18.0, 107.5), (420.6, -23.5, 103.0), (420.4, -24.0, 90.0), (424.0, -21.0, 78.0))),
    # Motor that turns the gripper robot (frames 16, 17, 28 and 29, cut at the height of the motor and of its strip, 113; photo 3
    # shows the clip). From the clip the wires of the coded cable go loose to the plugs of the motor and to the board.
    "VGR_loose_1": (("white", "violet", "grey", "blue"), ((97.5, -114.0, 88.5), (99.4, -100.0, 92.5), (98.4, -85.0, 95.5), (98.4, -70.0, 93.5), (97.6, -57.0, 86.0), (89.0, -44.0, 78.5), (74.0, -38.0, 77.0), (60.0, -40.0, 79.0), (51.0, -43.0, 80.8))),
    "VGR_loose_2": (("white", "black", "brown", "orange"), ((97.0, -114.0, 87.5), (95.4, -102.0, 87.0), (96.0, -88.0, 82.5), (93.4, -74.0, 79.0), (91.4, -60.0, 77.0), (85.0, -47.0, 76.5), (68.0, -41.0, 78.0), (51.0, -43.5, 80.6))),
    "VGR_motor_feed": (("white", "violet"), ((97.5, -114.0, 89.0), (95.6, -99.0, 97.5), (94.8, -84.0, 103.0), (92.6, -70.0, 106.0), (90.4, -60.0, 106.0), (88.0, -54.6, 104.0))),
    # Three wires from the strip over the motor to its green plug, and four from the front of the strip round to the blue one.
    "VGR_motor_1": (("white", "violet", "green"), ((50.0, -71.0, 114.6), (56.0, -70.0, 115.6), (64.0, -68.6, 115.8), (72.0, -67.0, 115.2), (79.0, -63.0, 112.0), (84.6, -57.4, 108.6), (88.0, -54.4, 104.6))),
    "VGR_motor_2": (("yellow", "green"), ((47.5, -43.5, 113.0), (49.5, -38.0, 109.5), (56.0, -39.6, 109.0), (66.0, -41.0, 108.0), (78.0, -41.0, 105.0), (89.0, -40.4, 100.0), (96.6, -42.0, 95.6), (97.4, -49.0, 95.4), (92.0, -53.4, 96.4), (87.6, -53.9, 96.8))),
    "VGR_motor_3": (("white", "orange"), ((42.5, -43.5, 113.0), (45.0, -36.4, 109.0), (54.0, -38.0, 107.0), (66.0, -40.0, 105.4), (80.0, -40.4, 101.4), (91.0, -41.0, 95.4), (94.6, -46.0, 92.0), (91.0, -52.0, 94.0), (87.6, -54.0, 96.0))),
    # A flat pair from there over the strip to the switch of the turntable.
    "VGR_switch": (("orange", "white"), ((40.6, -43.5, 114.0), (38.0, -45.0, 119.0), (33.6, -52.0, 121.6), (29.0, -61.0, 122.6), (24.4, -70.0, 122.4), (20.4, -76.0, 120.4), (17.8, -80.0, 117.4))),
    "VGR_compressor": (("black", "black"), ((97.0, -118.5, 85.0), (102.0, -124.0, 80.0), (112.0, -127.0, 78.4), (122.8, -128.0, 79.9))),
    # Delivery station: across the front of the bay (photos 1 and 3), and the pair of its light barrier.
    # The supply of the TXT: photo 3 shows both pairs as red wires that go on in green.
    "DPS_plug_A1": (("red",), ((95.4, -258.0, 83.0), (92.4, -254.5, 90.0), (90.4, -251.0, 95.4), (92.4, -248.4, 99.0), (99.6, -247.0, 99.8), (108.0, -248.0, 98.4), (113.0, -249.6, 98.0), (116.6, -252.0, 99.6))),
    "DPS_plug_A1_white": (("white",), ((93.0, -259.0, 82.0), (93.4, -254.0, 87.4), (98.0, -249.8, 91.4), (105.0, -248.0, 93.0), (112.0, -248.6, 95.4), (115.6, -251.0, 98.8))),
    "DPS_green": (("yellow", "green"), ((5.5, -268.0, 78.5), (9.0, -276.0, 77.4), (17.0, -281.0, 76.6), (30.0, -283.0, 76.4), (54.0, -284.0, 76.4), (72.0, -283.0, 77.0), (85.0, -279.4, 80.0), (91.0, -275.0, 81.0))),
    "DPS_white_end": (("white",), ((88.0, -273.4, 81.4), (92.4, -277.0, 82.0), (97.4, -280.4, 82.0), (104.0, -281.0, 82.0))),
    # Down beside the box of the light barrier at the entrance to its lamp (photo 1 with the plug in photo 3, gap 0.2).
    "DPS_entrance": (("green", "brown", "orange"), ((31.0, -282.6, 77.4), (28.6, -286.0, 79.4), (24.6, -294.0, 83.4), (20.0, -304.0, 87.0), (16.2, -312.5, 90.0), (14.2, -319.0, 91.4), (11.4, -325.0, 92.6), (11.6, -328.4, 92.2), (13.4, -329.0, 91.8))),
    # Behind the plate of the reader to the light barrier at the exit (photo 1, in the plane of its back edge).
    "DPS_exit": (("green", "orange"), ((150.0, -265.4, 66.0), (163.0, -265.4, 65.0), (168.4, -265.4, 70.5), (177.0, -265.4, 66.0), (196.0, -265.4, 64.0), (206.0, -266.0, 65.0), (212.3, -267.4, 71.4), (218.7, -268.4, 72.8), (226.4, -269.4, 75.8), (228.7, -273.0, 82.0), (225.0, -282.0, 92.0), (224.5, -291.0, 95.0), (224.4, -298.0, 91.4))),
    "TXT_supply_1": (("orange", "green"), ((-20.5, -254.0, 99.6), (-20.4, -249.0, 101.0), (-18.5, -242.5, 98.0), (-13.2, -235.0, 92.5), (-5.0, -231.0, 88.6), (1.9, -233.0, 86.0), (6.4, -240.0, 83.0), (8.0, -249.0, 81.5))),
    "TXT_supply_2": (("red", "green"), ((-20.5, -255.0, 99.6), (-20.6, -260.0, 103.4), (-17.0, -262.6, 107.4), (-12.4, -262.7, 109.2), (-5.2, -260.0, 106.1), (0.4, -257.4, 96.0), (3.0, -257.0, 86.6), (5.0, -263.0, 80.0))),
    "TXT_supply_short": (("green",), ((-13.2, -254.3, 100.6), (-15.0, -257.6, 103.6), (-18.4, -260.4, 104.6), (-20.4, -258.0, 101.0))),
    # Warehouse: photoresistor on the environment sensor, down to the clip and on to the TXT.
    "HBW_photoresistor": (
        ("green", "brown"),
        ((-196.5, -254.0, 167.5), (-191.0, -253.0, 164.0), (-189.0, -252.0, 150.0), (-190.5, -252.0, 124.0), (-190.0, -252.5, 105.0), (-187.0, -253.0, 90.0), (-181.0, -254.0, 80.0), (-172.0, -256.0, 77.4),
         (-164.0, -258.0, 76.0), (-150.0, -266.0, 74.8), (-135.0, -273.7, 72.0), (-122.9, -282.1, 72.0), (-115.2, -290.9, 76.5), (-108.2, -296.5, 87.0), (-97.1, -299.5, 99.6), (-86.0, -298.0, 104.0)),
    ),
    "HBW_roof": (
        ("green", "brown"),
        ((-250.0, -124.8, 207.0), (-247.4, -126.4, 210.6), (-243.2, -125.3, 213.4), (-231.0, -124.4, 222.0), (-218.8, -123.4, 228.6), (-204.2, -120.4, 231.5), (-190.4, -114.8, 230.2), (-176.4, -109.7, 226.0), (-165.7, -107.0, 220.0), (-154.1, -104.4, 212.4), (-148.0, -103.0, 207.0), (-145.0, -105.6, 203.4)),
    ),
    # From the plugs at the other end over their back and down along the post, through its clip, to the red block of the pack
    # (photo 2 with frame 38, gaps below 1; frame 29).
    "HBW_post": (
        ("yellow", "orange", "white"),
        ((-139.0, -120.0, 208.4), (-139.4, -115.6, 212.4), (-142.0, -113.0, 209.0), (-143.3, -114.0, 200.0), (-143.0, -114.0, 187.5), (-144.5, -115.0, 161.6), (-145.1, -115.8, 141.1), (-145.0, -116.6, 124.6), (-148.4, -119.4, 108.6), (-150.4, -124.4, 91.0), (-151.6, -121.0, 81.4), (-153.4, -109.0, 75.0), (-154.0, -93.0, 74.0), (-155.0, -80.0, 73.8)),
    ),
    "HBW_front_left_short": (("yellow", "orange"), ((-253.3, -198.9, 203.0), (-251.0, -201.6, 207.4), (-247.0, -201.4, 207.6), (-243.9, -198.5, 202.6))),
    "HBW_front_right_short": (("violet", "blue"), ((-144.6, -204.4, 210.6), (-142.0, -205.6, 213.6), (-138.6, -203.6, 211.0), (-136.8, -201.4, 205.8))),
    "HBW_barrier_left": (
        ("orange", "brown"),
        ((-244.0, -199.0, 203.0), (-247.0, -203.0, 203.0), (-251.1, -210.0, 195.8), (-258.0, -214.0, 177.4), (-259.5, -217.0, 158.0), (-252.0, -219.0, 146.0), (-240.0, -218.0, 142.0), (-229.0, -214.0, 139.0)),
    ),
    "HBW_barrier_right": (
        ("green", "blue", "blue"),
        ((-144.6, -204.4, 211.0), (-146.5, -208.0, 204.0), (-146.0, -208.5, 185.0), (-143.5, -208.0, 163.0), (-142.0, -206.5, 143.0), (-141.5, -205.6, 127.0), (-137.0, -207.0, 113.0), (-130.0, -210.0, 104.0), (-123.0, -213.0, 93.0), (-122.0, -217.0, 82.0), (-128.0, -221.0, 74.0), (-137.0, -224.0, 74.0)),
    ),
    "HBW_motor": (("white", "black"), ((-131.0, -227.0, 91.0), (-124.0, -224.0, 91.0), (-120.0, -222.0, 85.0), (-122.0, -223.0, 79.0), (-131.0, -225.0, 76.0), (-141.0, -227.0, 76.0))),
    "HBW_conveyor": (
        ("orange", "yellow", "brown", "white", "blue", "orange", "brown"),
        ((-156.6, -80.0, 73.4), (-157.4, -92.0, 73.4), (-160.0, -107.0, 73.6), (-158.0, -130.0, 73.6), (-151.0, -165.0, 73.8), (-144.0, -195.0, 75.0), (-142.0, -232.0, 76.0), (-141.0, -243.0, 75.0), (-146.0, -249.5, 74.0), (-160.0, -250.5, 73.8), (-172.0, -251.0, 74.0)),
    ),
    # From the limit switch at the front end of the crane rails along the edge of the plate.
    "HBW_limit_switch": (
        ("red", "brown"),
        ((-331.0, -246.5, 119.0), (-331.0, -247.5, 113.0), (-328.8, -250.0, 104.7), (-323.8, -255.5, 92.0), (-315.2, -262.0, 84.0), (-306.8, -264.5, 78.0), (-296.0, -263.0, 74.0), (-279.9, -258.0, 72.6), (-264.8, -254.0, 73.0), (-253.5, -254.0, 76.0), (-246.0, -257.0, 80.5), (-240.0, -252.0, 77.0), (-232.0, -240.0, 74.0)),
    ),
    "HBW_front": (("orange", "yellow", "brown", "white"), ((-172.0, -251.0, 74.0), (-186.0, -247.5, 74.5), (-200.0, -243.0, 75.5), (-215.0, -238.0, 76.0), (-228.0, -236.0, 75.0))),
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
    "SSC_plugs": (("orange", "brown"), ((-31.5, 180.0, 190.0), (-30.4, 172.0, 180.0), (-28.6, 170.6, 169.0), (-25.4, 170.6, 158.0), (-25.0, 170.8, 151.0), (-27.4, 171.0, 146.4), (-31.4, 173.0, 146.0), (-33.4, 176.0, 150.0), (-33.0, 177.0, 155.0))),
    "MPO_oven_switch": (("white",), ((-32.4, 187.0, 62.0), (-32.6, 185.4, 72.0), (-29.0, 185.0, 80.4), (-22.0, 185.0, 84.4), (-13.6, 185.0, 84.2), (-6.0, 185.0, 80.4), (-3.0, 185.0, 78.6))),
    # Beside the oven to the coded cable at the turntable (frame 12, on the plate).
    "MPO_corner": (("white", "orange"), ((303.0, 321.0, 96.0), (295.0, 306.0, 100.5), (280.0, 294.0, 92.0), (264.0, 284.0, 81.0), (251.0, 270.0, 80.0), (239.0, 259.0, 87.0), (224.0, 254.0, 92.0), (206.0, 249.0, 93.0))),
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
    # Rows 1, 3, 4 and 6 of the strip on the motor (frames 16, 17, 28, 29), as on the other two motors of the robot.
    "VGR_strip_back_1": ((32.5, -75.5, 113.2), (0.0, -1.0, 0.0), "plug_green"),
    "VGR_strip_back_2": ((42.5, -75.5, 113.2), (0.0, -1.0, 0.0), "ft_red"),
    "VGR_strip_back_3": ((47.5, -75.5, 113.2), (0.0, -1.0, 0.0), "plug_green"),
    "VGR_strip_back_4": ((57.5, -75.5, 113.2), (0.0, -1.0, 0.0), "ft_red"),
    "VGR_strip_front_1": ((32.5, -48.5, 113.2), (0.0, 1.0, 0.0), "plug_green"),
    "VGR_strip_front_2": ((42.5, -48.5, 113.2), (0.0, 1.0, 0.0), "ft_red"),
    "VGR_strip_front_3": ((47.5, -48.5, 113.2), (0.0, 1.0, 0.0), "plug_green"),
    "VGR_strip_front_4": ((57.5, -48.5, 113.2), (0.0, 1.0, 0.0), "ft_red"),
    "VGR_motor_green": ((82.8, -54.1, 103.6), (1.0, 0.0, 0.0), "plug_green"),
    "VGR_motor_blue": ((82.6, -53.9, 96.8), (1.0, 0.0, 0.0), "ft_blue"),
    "VGR_switch_red": ((17.6, -86.0, 116.6), (0.0, 1.0, 0.0), "ft_red"),
    "VGR_switch_green": ((23.6, -87.0, 116.6), (0.0, 1.0, 0.0), "plug_green"),
    # Behind the valve only the end of the green one is seen (frame 16, cut at the end of the compressor).
    "VGR_compressor_green": ((146.0, -126.0, 84.0), (0.0, 1.0, 0.0), "plug_green"),
    # Strip at the motor of the belt: its rows go down, its plugs stand out to the back and to the front (photos 1 and 3).
    "SLD_motor_back_green": ((303.5, 9.0, 108.7), (0.0, 1.0, 0.0), "plug_green"),
    "SLD_motor_back_red": ((304.0, 9.0, 96.0), (0.0, 1.0, 0.0), "ft_red"),
    "SLD_motor_front_red": ((304.0, -17.8, 109.0), (0.0, -1.0, 0.0), "ft_red"),
    "SLD_motor_front_green": ((303.5, -17.8, 101.0), (0.0, -1.0, 0.0), "plug_green"),
    "SLD_motor_front_red_low": ((303.0, -17.8, 93.5), (0.0, -1.0, 0.0), "ft_red"),
    "SLD_tunnel_green": (("green", "brown"), ((307.5, -127.2, 134.3), (308.6, -130.0, 138.5), (310.7, -130.8, 141.5), (314.5, -134.4, 145.6), (318.7, -135.6, 141.5))),
    # Lamp across the belt from it, and the plugs of the compressor behind.
    "SLD_far_lamp": (("white", "violet"), ((371.1, -127.7, 140.8), (373.4, -127.6, 145.8), (376.4, -129.0, 143.0), (377.6, -130.5, 134.0), (378.5, -130.5, 118.0))),
    "SLD_far_lamp_green": (("white",), ((371.5, -137.0, 140.0), (375.0, -135.4, 144.0), (378.0, -132.0, 139.0), (379.0, -130.5, 118.0))),
    "SLD_compressor_red": (("white",), ((439.7, -19.0, 106.0), (440.6, -24.5, 102.0), (440.4, -25.0, 90.0), (436.0, -22.0, 78.0))),
    "SLD_compressor_green": (("grey",), ((418.0, -18.0, 107.5), (420.6, -23.5, 103.0), (420.4, -24.0, 90.0), (424.0, -21.0, 78.0))),
    # Motor that turns the gripper robot (frames 16, 17, 28 and 29, cut at the height of the motor and of its strip, 113; photo 3
    # shows the clip). From the clip the wires of the coded cable go loose to the plugs of the motor and to the board.
    "VGR_loose_1": (("white", "violet", "grey", "blue"), ((97.5, -114.0, 88.5), (99.4, -100.0, 92.5), (98.4, -85.0, 95.5), (98.4, -70.0, 93.5), (97.6, -57.0, 86.0), (89.0, -44.0, 78.5), (74.0, -38.0, 77.0), (60.0, -40.0, 79.0), (51.0, -43.0, 80.8))),
    "VGR_loose_2": (("white", "black", "brown", "orange"), ((97.0, -114.0, 87.5), (95.4, -102.0, 87.0), (96.0, -88.0, 82.5), (93.4, -74.0, 79.0), (91.4, -60.0, 77.0), (85.0, -47.0, 76.5), (68.0, -41.0, 78.0), (51.0, -43.5, 80.6))),
    "VGR_motor_feed": (("white", "violet"), ((97.5, -114.0, 89.0), (95.6, -99.0, 97.5), (94.8, -84.0, 103.0), (92.6, -70.0, 106.0), (90.4, -60.0, 106.0), (88.0, -54.6, 104.0))),
    # Three wires from the strip over the motor to its green plug, and four from the front of the strip round to the blue one.
    "VGR_motor_1": (("white", "violet", "green"), ((50.0, -71.0, 114.6), (56.0, -70.0, 115.6), (64.0, -68.6, 115.8), (72.0, -67.0, 115.2), (79.0, -63.0, 112.0), (84.6, -57.4, 108.6), (88.0, -54.4, 104.6))),
    "VGR_motor_2": (("yellow", "green"), ((47.5, -43.5, 113.0), (49.5, -38.0, 109.5), (56.0, -39.6, 109.0), (66.0, -41.0, 108.0), (78.0, -41.0, 105.0), (89.0, -40.4, 100.0), (96.6, -42.0, 95.6), (97.4, -49.0, 95.4), (92.0, -53.4, 96.4), (87.6, -53.9, 96.8))),
    "VGR_motor_3": (("white", "orange"), ((42.5, -43.5, 113.0), (45.0, -36.4, 109.0), (54.0, -38.0, 107.0), (66.0, -40.0, 105.4), (80.0, -40.4, 101.4), (91.0, -41.0, 95.4), (94.6, -46.0, 92.0), (91.0, -52.0, 94.0), (87.6, -54.0, 96.0))),
    # A flat pair from there over the strip to the switch of the turntable.
    "VGR_switch": (("orange", "white"), ((40.6, -43.5, 114.0), (38.0, -45.0, 119.0), (33.6, -52.0, 121.6), (29.0, -61.0, 122.6), (24.4, -70.0, 122.4), (20.4, -76.0, 120.4), (17.8, -80.0, 117.4))),
    "VGR_compressor": (("black", "black"), ((97.0, -118.5, 85.0), (102.0, -124.0, 80.0), (112.0, -127.0, 78.4), (122.8, -128.0, 79.9))),
    # Delivery station: across the front of the bay (photos 1 and 3), and the pair of its light barrier.
    # The supply of the TXT: photo 3 shows both pairs as red wires that go on in green.
    "DPS_plug_A1": (("red",), ((95.4, -258.0, 83.0), (92.4, -254.5, 90.0), (90.4, -251.0, 95.4), (92.4, -248.4, 99.0), (99.6, -247.0, 99.8), (108.0, -248.0, 98.4), (113.0, -249.6, 98.0), (116.6, -252.0, 99.6))),
    "DPS_plug_A1_white": (("white",), ((93.0, -259.0, 82.0), (93.4, -254.0, 87.4), (98.0, -249.8, 91.4), (105.0, -248.0, 93.0), (112.0, -248.6, 95.4), (115.6, -251.0, 98.8))),
    "DPS_green": (("yellow", "green"), ((5.5, -268.0, 78.5), (9.0, -276.0, 77.4), (17.0, -281.0, 76.6), (30.0, -283.0, 76.4), (54.0, -284.0, 76.4), (72.0, -283.0, 77.0), (85.0, -279.4, 80.0), (91.0, -275.0, 81.0))),
    "DPS_white_end": (("white",), ((88.0, -273.4, 81.4), (92.4, -277.0, 82.0), (97.4, -280.4, 82.0), (104.0, -281.0, 82.0))),
    # Down beside the box of the light barrier at the entrance to its lamp (photo 1 with the plug in photo 3, gap 0.2).
    "DPS_entrance": (("green", "brown", "orange"), ((31.0, -282.6, 77.4), (28.6, -286.0, 79.4), (24.6, -294.0, 83.4), (20.0, -304.0, 87.0), (16.2, -312.5, 90.0), (14.2, -319.0, 91.4), (11.4, -325.0, 92.6), (11.6, -328.4, 92.2), (13.4, -329.0, 91.8))),
    # Behind the plate of the reader to the light barrier at the exit (photo 1, in the plane of its back edge).
    "DPS_exit": (("green", "orange"), ((150.0, -265.4, 66.0), (163.0, -265.4, 65.0), (168.4, -265.4, 70.5), (177.0, -265.4, 66.0), (196.0, -265.4, 64.0), (206.0, -266.0, 65.0), (212.3, -267.4, 71.4), (218.7, -268.4, 72.8), (226.4, -269.4, 75.8), (228.7, -273.0, 82.0), (225.0, -282.0, 92.0), (224.5, -291.0, 95.0), (224.4, -298.0, 91.4))),
    "TXT_supply_1": (("orange", "green"), ((-20.5, -254.0, 99.6), (-20.4, -249.0, 101.0), (-18.5, -242.5, 98.0), (-13.2, -235.0, 92.5), (-5.0, -231.0, 88.6), (1.9, -233.0, 86.0), (6.4, -240.0, 83.0), (8.0, -249.0, 81.5))),
    "TXT_supply_2": (("red", "green"), ((-20.5, -255.0, 99.6), (-20.6, -260.0, 103.4), (-17.0, -262.6, 107.4), (-12.4, -262.7, 109.2), (-5.2, -260.0, 106.1), (0.4, -257.4, 96.0), (3.0, -257.0, 86.6), (5.0, -263.0, 80.0))),
    "TXT_supply_short": (("green",), ((-13.2, -254.3, 100.6), (-15.0, -257.6, 103.6), (-18.4, -260.4, 104.6), (-20.4, -258.0, 101.0))),
    # Warehouse: photoresistor on the environment sensor, down to the clip and on to the TXT.
    "HBW_photoresistor": (
        ("green", "brown"),
        ((-196.5, -254.0, 167.5), (-191.0, -253.0, 164.0), (-189.0, -252.0, 150.0), (-190.5, -252.0, 124.0), (-190.0, -252.5, 105.0), (-187.0, -253.0, 90.0), (-181.0, -254.0, 80.0), (-172.0, -256.0, 77.4),
         (-164.0, -258.0, 76.0), (-150.0, -266.0, 74.8), (-135.0, -273.7, 72.0), (-122.9, -282.1, 72.0), (-115.2, -290.9, 76.5), (-108.2, -296.5, 87.0), (-97.1, -299.5, 99.6), (-86.0, -298.0, 104.0)),
    ),
    "HBW_roof": (
        ("green", "brown"),
        ((-250.0, -124.8, 207.0), (-247.4, -126.4, 210.6), (-243.2, -125.3, 213.4), (-231.0, -124.4, 222.0), (-218.8, -123.4, 228.6), (-204.2, -120.4, 231.5), (-190.4, -114.8, 230.2), (-176.4, -109.7, 226.0), (-165.7, -107.0, 220.0), (-154.1, -104.4, 212.4), (-148.0, -103.0, 207.0), (-145.0, -105.6, 203.4)),
    ),
    # From the plugs at the other end over their back and down along the post, through its clip, to the red block of the pack
    # (photo 2 with frame 38, gaps below 1; frame 29).
    "HBW_post": (
        ("yellow", "orange", "white"),
        ((-139.0, -120.0, 208.4), (-139.4, -115.6, 212.4), (-142.0, -113.0, 209.0), (-143.3, -114.0, 200.0), (-143.0, -114.0, 187.5), (-144.5, -115.0, 161.6), (-145.1, -115.8, 141.1), (-145.0, -116.6, 124.6), (-148.4, -119.4, 108.6), (-150.4, -124.4, 91.0), (-151.6, -121.0, 81.4), (-153.4, -109.0, 75.0), (-154.0, -93.0, 74.0), (-155.0, -80.0, 73.8)),
    ),
    "HBW_front_left_short": (("yellow", "orange"), ((-253.3, -198.9, 203.0), (-251.0, -201.6, 207.4), (-247.0, -201.4, 207.6), (-243.9, -198.5, 202.6))),
    "HBW_front_right_short": (("violet", "blue"), ((-144.6, -204.4, 210.6), (-142.0, -205.6, 213.6), (-138.6, -203.6, 211.0), (-136.8, -201.4, 205.8))),
    "HBW_barrier_left": (
        ("orange", "brown"),
        ((-244.0, -199.0, 203.0), (-247.0, -203.0, 203.0), (-251.1, -210.0, 195.8), (-258.0, -214.0, 177.4), (-259.5, -217.0, 158.0), (-252.0, -219.0, 146.0), (-240.0, -218.0, 142.0), (-229.0, -214.0, 139.0)),
    ),
    "HBW_barrier_right": (
        ("green", "blue", "blue"),
        ((-144.6, -204.4, 211.0), (-146.5, -208.0, 204.0), (-146.0, -208.5, 185.0), (-143.5, -208.0, 163.0), (-142.0, -206.5, 143.0), (-141.5, -205.6, 127.0), (-137.0, -207.0, 113.0), (-130.0, -210.0, 104.0), (-123.0, -213.0, 93.0), (-122.0, -217.0, 82.0), (-128.0, -221.0, 74.0), (-137.0, -224.0, 74.0)),
    ),
    "HBW_motor": (("white", "black"), ((-131.0, -227.0, 91.0), (-124.0, -224.0, 91.0), (-120.0, -222.0, 85.0), (-122.0, -223.0, 79.0), (-131.0, -225.0, 76.0), (-141.0, -227.0, 76.0))),
    "HBW_conveyor": (
        ("orange", "yellow", "brown", "white", "blue", "orange", "brown"),
        ((-156.6, -80.0, 73.4), (-157.4, -92.0, 73.4), (-160.0, -107.0, 73.6), (-158.0, -130.0, 73.6), (-151.0, -165.0, 73.8), (-144.0, -195.0, 75.0), (-142.0, -232.0, 76.0), (-141.0, -243.0, 75.0), (-146.0, -249.5, 74.0), (-160.0, -250.5, 73.8), (-172.0, -251.0, 74.0)),
    ),
    # From the limit switch at the front end of the crane rails along the edge of the plate.
    "HBW_limit_switch": (
        ("red", "brown"),
        ((-331.0, -246.5, 119.0), (-331.0, -247.5, 113.0), (-328.8, -250.0, 104.7), (-323.8, -255.5, 92.0), (-315.2, -262.0, 84.0), (-306.8, -264.5, 78.0), (-296.0, -263.0, 74.0), (-279.9, -258.0, 72.6), (-264.8, -254.0, 73.0), (-253.5, -254.0, 76.0), (-246.0, -257.0, 80.5), (-240.0, -252.0, 77.0), (-232.0, -240.0, 74.0)),
    ),
    "HBW_front": (("orange", "yellow", "brown", "white"), ((-172.0, -251.0, 74.0), (-186.0, -247.5, 74.5), (-200.0, -243.0, 75.5), (-215.0, -238.0, 76.0), (-228.0, -236.0, 75.0))),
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
    "SSC_plugs": (("orange", "brown"), ((-31.5, 180.0, 190.0), (-30.4, 172.0, 180.0), (-28.6, 170.6, 169.0), (-25.4, 170.6, 158.0), (-25.0, 170.8, 151.0), (-27.4, 171.0, 146.4), (-31.4, 173.0, 146.0), (-33.4, 176.0, 150.0), (-33.0, 177.0, 155.0))),
    "MPO_oven_switch": (("white",), ((-32.4, 187.0, 62.0), (-32.6, 185.4, 72.0), (-29.0, 185.0, 80.4), (-22.0, 185.0, 84.4), (-13.6, 185.0, 84.2), (-6.0, 185.0, 80.4), (-3.0, 185.0, 78.6))),
    # Beside the oven to the coded cable at the turntable (frame 12, on the plate).
    "MPO_corner": (("white", "orange"), ((303.0, 321.0, 96.0), (295.0, 306.0, 100.5), (280.0, 294.0, 92.0), (264.0, 284.0, 81.0), (251.0, 270.0, 80.0), (239.0, 259.0, 87.0), (224.0, 254.0, 92.0), (206.0, 249.0, 93.0))),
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
    # Rows 1, 3, 4 and 6 of the strip on the motor (frames 16, 17, 28, 29), as on the other two motors of the robot.
    "VGR_strip_back_1": ((32.5, -75.5, 113.2), (0.0, -1.0, 0.0), "plug_green"),
    "VGR_strip_back_2": ((42.5, -75.5, 113.2), (0.0, -1.0, 0.0), "ft_red"),
    "VGR_strip_back_3": ((47.5, -75.5, 113.2), (0.0, -1.0, 0.0), "plug_green"),
    "VGR_strip_back_4": ((57.5, -75.5, 113.2), (0.0, -1.0, 0.0), "ft_red"),
    "VGR_strip_front_1": ((32.5, -48.5, 113.2), (0.0, 1.0, 0.0), "plug_green"),
    "VGR_strip_front_2": ((42.5, -48.5, 113.2), (0.0, 1.0, 0.0), "ft_red"),
    "VGR_strip_front_3": ((47.5, -48.5, 113.2), (0.0, 1.0, 0.0), "plug_green"),
    "VGR_strip_front_4": ((57.5, -48.5, 113.2), (0.0, 1.0, 0.0), "ft_red"),
    "VGR_motor_green": ((82.8, -54.1, 103.6), (1.0, 0.0, 0.0), "plug_green"),
    "VGR_motor_blue": ((82.6, -53.9, 96.8), (1.0, 0.0, 0.0), "ft_blue"),
    "VGR_switch_red": ((17.6, -86.0, 116.6), (0.0, 1.0, 0.0), "ft_red"),
    "VGR_switch_green": ((23.6, -87.0, 116.6), (0.0, 1.0, 0.0), "plug_green"),
    # Behind the valve only the end of the green one is seen (frame 16, cut at the end of the compressor).
    "VGR_compressor_green": ((146.0, -126.0, 84.0), (0.0, 1.0, 0.0), "plug_green"),
    "SLD_motor_green_1": ((303.7, 10.3, 106.4), (0.0, 0.0, 1.0), "plug_green"),
    "SLD_motor_red_2": ((307.2, -10.7, 107.0), (0.0, 0.0, 1.0), "ft_red"),
    "SLD_motor_green_2": ((302.9, -18.7, 105.4), (0.0, 0.0, 1.0), "plug_green"),
    "SLD_motor_red_3": ((302.7, -19.7, 95.0), (0.0, 0.0, -1.0), "ft_red"),
    "SLD_tunnel_green": ((318.9, -135.6, 136.1), (0.0, 0.0, 1.0), "plug_green"),
    "SLD_tunnel_red": ((316.0, -127.2, 141.7), (0.0, 0.0, 1.0), "ft_red"),
    "SLD_far_lamp_red": ((371.1, -127.7, 135.5), (0.0, 0.0, 1.0), "ft_red"),
    "SLD_far_lamp_green": ((371.5, -137.0, 134.5), (0.0, 0.0, 1.0), "plug_green"),
    "SLD_compressor_red": ((439.7, -13.6, 106.1), (0.0, -1.0, 0.0), "ft_red"),
    "SLD_compressor_green": ((418.0, -12.6, 107.5), (0.0, -1.0, 0.0), "plug_green"),
    "MPO_switch_red": ((280.5, 97.5, 120.0), (0.0, 0.0, -1.0), "ft_red"),
    "MPO_switch_green": ((286.8, 97.4, 120.2), (0.0, 0.0, -1.0), "plug_green"),
    "MPO_sensor_1_green": ((306.9, 119.7, 138.5), (0.0, 0.0, 1.0), "plug_green"),
    "MPO_sensor_1_red": ((305.4, 129.0, 140.9), (0.0, 0.0, 1.0), "ft_red"),
    "MPO_sensor_2_green": ((316.6, 97.0, 144.0), (0.0, 0.0, 1.0), "plug_green"),
    "MPO_sensor_2_red": ((318.1, 91.6, 137.4), (0.0, 0.0, 1.0), "ft_red"),
    "MPO_lamp_green": ((371.4, 93.0, 146.8), (0.0, 0.0, 1.0), "plug_green"),
    "MPO_lamp_red": ((372.3, 85.8, 138.0), (0.0, 0.0, 1.0), "ft_red"),
    "MPO_far_red": ((389.7, 132.6, 133.4), (0.0, 0.0, 1.0), "ft_red"),
    "MPO_far_green": ((393.6, 124.3, 132.2), (0.0, 0.0, 1.0), "plug_green"),
    "MPO_oven_switch": ((2.0, 185.0, 77.6), (-1.0, 0.0, 0.0), "plug_green"),
    "SSC_red": ((-33.0, 178.0, 173.0), (0.0, 0.0, -1.0), "ft_red"),
    "SSC_blue": ((-33.0, 178.0, 160.0), (0.0, 0.0, -1.0), "ft_blue"),
    "SSC_green": ((-34.0, 178.0, 142.0), (0.0, 0.0, 1.0), "plug_green"),
    "DPS_entrance_1": ((19.0, -329.0, 91.6), (-1.0, 0.0, 0.0), "plug_green"),
    "DPS_entrance_2": ((26.0, -334.0, 94.0), (0.0, 0.0, -1.0), "plug_green"),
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
    # A second plug in the hole at the back of the first one, level (photo 2 with frame 38).
    "HBW_back_right_green_side": ((-144.6, -111.6, 203.2), (0.0, 1.0, 0.0), "plug_green"),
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
# triangulated. The lift motor has the terminal strip of the other encoder motors: its rows run along Y (photo 1: the plugs
# stand 5 and 10 mm apart in the plane x -321), and its wires stand up to 20 mm before the motor (yellow loop in photos 1 and 2).
CRANE_BUNDLES = {
    "hbw_travel": {
        # In front of the block of the arm that presses the switch and passes behind these wires on its way down.
        "limit_switch_1": (("orange", "brown"), ((-307.0, -162.6, 330.6), (-299.6, -171.0, 335.0), (-294.0, -183.0, 337.0), (-292.4, -192.0, 337.4), (-292.4, -198.3, 336.0), (-298.4, -205.6, 331.6), (-309.6, -213.4, 327.0), (-317.6, -217.6, 324.6))),
        "limit_switch_2": (("brown", "orange"), ((-317.6, -217.6, 324.6), (-314.6, -216.3, 310.0), (-309.8, -218.2, 303.0), (-305.0, -217.8, 288.0), (-306.6, -222.0, 277.6), (-307.6, -230.7, 276.0), (-310.8, -238.8, 279.6), (-314.5, -247.0, 288.0), (-317.9, -250.0, 290.6))),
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
        "strip_1": ((-322.4, -248.5, 325.0), (0.0, 0.0, 1.0), "plug_green"),
        "strip_2": ((-322.4, -258.5, 325.0), (0.0, 0.0, 1.0), "ft_red"),
        "strip_3": ((-322.4, -263.5, 325.0), (0.0, 0.0, 1.0), "plug_green"),
        "strip_4": ((-322.4, -273.5, 325.0), (0.0, 0.0, 1.0), "ft_red"),
        "strip_5": ((-322.4, -248.5, 297.6), (0.0, 0.0, -1.0), "plug_green"),
        "strip_6": ((-322.4, -258.5, 297.6), (0.0, 0.0, -1.0), "ft_red"),
        "strip_7": ((-322.4, -263.5, 297.6), (0.0, 0.0, -1.0), "plug_green"),
        "strip_8": ((-322.4, -273.5, 297.6), (0.0, 0.0, -1.0), "ft_red"),
        "lift_motor": ((-361.8, -263.3, 243.6), (0.0, 0.0, -1.0), "plug_green"),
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
# The terminal strip: two sockets in line, from the end of the upper plugs to that of the lower ones.
CRANE_STRIP = (((-326.0, -275.9, 303.7), (-316.0, -261.1, 318.9), "ft_black"), ((-326.0, -260.9, 303.7), (-316.0, -246.1, 318.9), "ft_black"))
# Ferrite core in the leads of the lift motor, as on the gripper robot (photo 1, 26 mm long there): (lower end, upper end), radius.
CRANE_FERRITE, FERRITE_RADIUS = ((-322.4, -266.0, 247.9), (-314.1, -257.6, 272.4)), 5.4
# From the clip at the foot up to the lift motor: nine wires of the plate cable, brown on top (photos 1 and 3).
CRANE_FOOT = (
    [
        Via((-281.8, -236.0, 117.0), (1.0, 0.0, 0.2)), Via((-281.5, -224.0, 121.0), (1.0, 0.0, 0.3)), Via((-282.0, -214.5, 120.5), (0.6, 0.5, 0.6)), Via((-287.5, -212.4, 119.5), (0.0, 0.5, 0.8)), Via((-297.0, -218.0, 121.8), (0.1, 0.4, 0.9)),
        Via((-306.0, -226.0, 123.5), (0.1, 0.3, 0.9)), Via((-317.0, -229.5, 120.5), (0.1, 0.3, 0.9)), Via((-329.0, -228.5, 117.0), (0.1, 0.4, 0.9)), Via((-335.0, -234.0, 123.0), (0.5, -0.3, 0.7)), Via((-337.5, -241.0, 138.0), (0.9, -0.3, 0.3)),
        Via((-336.0, -249.0, 165.0), (1.0, 0.0, 0.1)), Via((-331.0, -255.0, 200.0), (0.9, 0.4, 0.1)), Via((-325.0, -261.0, 228.0), (0.7, 0.7, 0.1)), Via((-321.6, -265.4, 246.0), (0.6, 0.8, 0.1)),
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
    "strip_VGR_motor": (((30.1, -69.6, 108.2), (44.9, -54.4, 118.0), "ft_black"), ((45.1, -69.6, 108.2), (59.9, -54.4, 118.0), "ft_black")),
    # Strip at the motor of the belt of the sorting line: its top in photos 1 and 3, the rest by its plugs.
    "strip_SLD_motor": (((298.5, -12.0, 86.0), (308.5, 3.0, 100.9), "ft_black"), ((298.5, -12.0, 101.1), (308.5, 3.0, 116.0), "ft_black")),
    # Block in which the ribbon beside the turntable of the oven lies (frame 12).
    "clip_MPO_turntable": (((250.0, 250.6, 71.0), (262.0, 253.0, 84.0), "ft_red"), ((250.0, 250.6, 84.0), (262.0, 264.4, 88.4), "ft_red")),
    "hook_DPS": (((11.6, -321.6, 88.6), (17.6, -316.2, 94.4), "ft_red"),),
}
# Clips that the CAD does not have: (middle, way of the wires, up).
CLIPS = {
    "corner_of_the_oven": ((-39.5, 190.5, 90.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),
    "delivery": ((8.0, -249.0, 81.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),
    "VGR": ((97.5, -117.0, 87.6), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),
    "SLD_tunnel": ((308.2, -106.0, 111.0), (1.0, -0.4, 0.0), (0.0, 0.0, 1.0)),
    "SLD_motor": ((309.4, 20.6, 114.6), (0.6, 0.3, -0.5), (0.4, 0.0, 1.0)),
    "SLD_motor_low": ((312.4, -34.0, 98.6), (0.0, 1.0, 0.3), (-0.6, 0.0, 0.8)),
    "MPO_ribbon": ((308.8, 184.0, 106.6), (0.0, 1.0, 0.4), (0.0, 0.0, 1.0)),
    "SSC_corner": ((-37.4, 275.4, 210.0), (0.0, 0.0, 1.0), (-1.0, 0.0, 0.0)),
    "sensor": ((-172.0, -253.5, 77.5), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
    "limit_switch": ((-245.7, -258.5, 80.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)),
}
# Ends of the two rubber straps over the pack: photos 1 and 3, gaps 0.6 and 2.1; the front one in photo 1 at the same height.
STRAPS = (((-200.6, 155.0, 74.4), (-162.6, 154.2, 74.4)), ((-200.6, 9.5, 74.4), (-162.8, 9.0, 74.4)))

# --- Drawing ----------------------------------------------------------------------------------------------------------

# How far a cable lies out of its measured course here and there: no real one is quite flat (estimate).
UNEVEN, UNEVEN_CODED = 0.4, 1.1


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
        ribbon.coded(f"ribbon_coded_{name}", parent, course, CODED_WIRES.get(name, FOURTEEN), "left", uneven=UNEVEN_CODED, seed=3)
    for name, course in BAND.items():
        ribbon.coded(f"ribbon_coded_{name}", parent, course, BAND_WIRES, "left", uneven=UNEVEN, seed=3)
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
            wires.blocks("strip_HBW_motor", riding, CRANE_STRIP)
            ribbon.coded("ribbon_coded_HBW_foot", riding, CRANE_FOOT, colours(0, 9), "right")
            kit.cylinder("ferrite_HBW", riding, *CRANE_FERRITE, FERRITE_RADIUS, "ferrite", segments=20)
        if joint in bpy.data.objects:
            kit.adopt(riding, bpy.data.objects[joint])
    for name, (names, points) in HANGING.items():
        wires.hanging(f"wire_{name}", factory, parent, points, [colour.removeprefix("strand_") for colour in names])


def build(factory: bpy.types.Object) -> None:
    cables = kit.group("CABLES", factory, kit.FROM_PHOTOS)
    ribbons = kit.group("CABLES_RIBBONS", cables, kit.FROM_PHOTOS)
    _grey_cables(ribbons)
    _coded_cables(ribbons)
    _single_wires(kit.group("CABLES_WIRES", cables, kit.FROM_PHOTOS))
    _holders(kit.group("CABLES_HOLDERS", cables, kit.FROM_PHOTOS))
    _moving_cables(factory, kit.group("CABLES_MOVING", cables, kit.FROM_PHOTOS))
