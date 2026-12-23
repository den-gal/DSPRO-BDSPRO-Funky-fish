"""Where the parts of the factory stand that more than one module has to know.

Imports nothing of the model and nothing of Blender, so that scripts, checks and tests can read it too. Plain numbers, millimetres in the frame of the factory (X to the sorting line, Y to the back, Z up; the board top is
at 63). A module draws its part here and takes the place of its neighbours from here, so no module imports another
one for a position. Measured on the pictures with verify/locate.py unless the comment says otherwise; +- is the
uncertainty of the measurement.
"""

import math
from dataclasses import dataclass

# --- The board and the case (data sheets: 1140 x 740 and 1190 x 790) ---------------------------------------------

BOARD_TOP = 63.0
BOARD_X, BOARD_Y = (-672.6, 467.4), (-364.4, 375.6)
# Lowest point of the case. build.py puts it at 0, so a height of the finished model is this much less than one here.
CASE_UNDERSIDE = 37.0
STATION_PLATE_TOP = 71.0

# --- Stations: what stands elsewhere than in the CAD -------------------------------------------------------------

# The CAD draws tower and arm of the gripper robot turned about Z by this angle (direction of its aluminium profiles).
VGR_ARM_TURN_DEG = -1.67
# The CAD of the 9 V factory has the environment sensor behind the warehouse. Ours stands at the front edge of the
# plate: photo 1 cut with the height of the CAD gives green face x -238.3 .. -195.3, y -261.2 (+-1.2); this is the
# nearest place on the grid.
ENV_SENSOR_SHIFT = (-45.0, -480.0, 0.0)
# The saw of the multi-processing station with its motor: saw by 15 +-2, rear block by 17 +-1, motor by 19 +-2 mm
# along X (photos 1 and 3, video).
MPO_SAW_SHIFT_X = 17.5


@dataclass(frozen=True)
class Moved:
    """A group of parts that stands elsewhere on our factory, turned about an upright axis."""

    axis: tuple[float, float]  # the axis in the CAD, x and y
    now: tuple[float, float]  # the same axis on our factory
    quarter_turns: int  # counter-clockwise seen from above

    def __call__(self, x: float, y: float, z: float) -> tuple[float, float, float]:
        """Where a point of the CAD is on our factory."""
        along, across = x - self.axis[0], y - self.axis[1]
        for _ in range(self.quarter_turns):
            along, across = -across, along
        return (self.now[0] + along, self.now[1] + across, z)


# The CAD has the compressor beside the rack of the oven tray on the side of the warehouse, with the nipple to the
# back. Ours stands on the other side of the rack and turned round: photo 2 shows its back end at x 60 +-3, y 352
# +-3, top 105 +-2; the slots of the plate are 15 mm apart, so x 61.2, y 354.
MPO_COMPRESSOR = Moved((0.0, 0.0), (62.4, 618.0), 2)
# The holder of the ejector valve with all that hangs on it stands a quarter turn round, behind the post of the saw:
# photos 1 and 3 show its hose clip at (307.3, 300.7, 98), 2 mm from this. The block turns about its middle.
MPO_VALVE_BLOCK = Moved((308.7, 286.5), (293.7, 301.5), 1)
# A red plate this thick lies between the block and the valve (web still DAqP 1:04); it moves the valve to the back.
MPO_VALVE_PLATE = 3.75

# --- Plate under PLC, carrier and cover --------------------------------------------------------------------------

# One black plate from the back to the front edge. Its front right cap in photos 1 and 2: z 73, gap 0.9; the front
# edge of photo 1 is vertical with the top at 75. +-2. Outline: photo 1 at the front, video at the back, +-3.
CONTROL_PLATE_TOP = 75.0
CONTROL_PLATE_X, CONTROL_PLATE_Y = (-656.0, -399.0), (-261.0, 353.0)

# --- PLC and carrier ---------------------------------------------------------------------------------------------

# The lid of the carrier is flat. Its front corner and the screw there in photos 1 and 2: z 118.0 and 117.3, gaps
# 1.4 and 0.5. The Siemens depth of 67 in front of a 15 mm rail (knobloch/sps-01) under the module fronts at 198.5
# gives the same 116.5. +-1.5.
CARRIER_LID_TOP = 116.5
# The outer edge of the lid: three places along it in photo 1 and one in photo 2 agree to 1.5 mm. The other edges +-2.
CARRIER_LID_X, CARRIER_LID_Y = (-627.7, -449.0), (-128.0, 191.0)
# The ET 200SP lies on its back: CPU at the back end, terminals to -X. Seam between CPU and first module, upper end of CPU and
# BaseUnits, and module fronts: eight colour patches on the fronts, seen in photos 1 and 2. +-0.4.
PLC_SEAM_Y = 88.0
PLC_UPPER_END_X = -478.0
PLC_FRONT_Z = 199.2

# --- Cover of the PLC connection board, behind the carrier -------------------------------------------------------

# Its back right corner in photos 1 and 2: z 85.3, gap 0.4. +-1.5.
COVER_TOP = 85.0
# Outer edge, in line with the wall of the carrier, and back edge: photo 2, and photo 1 to 1 mm (screw, LEDs). The others +-3.
COVER_X, COVER_Y = (-624.3, -449.5), (191.0, 331.7)
# Five 34-pin headers with their plugs, one behind the other, long side along Y. The SLD header is seen in photo 2;
# the pitch is that of the drawing (occupancy plans p20), scaled by the fuses beside it (9.45 mm, photo 2). +-2.
RIBBON_SLOT_Y = (198.5, 249.3)
_SLD_SLOT_X, _SLOT_PITCH = -557.5, 18.3
# Middle of the top of each plug: there the grey cable comes out and lies over to +X, the later ones over the
# earlier ones. The height is that of a plug in its header on the board at 77 (estimate). +-3.
RIBBON_SLOT = {
    station: (_SLD_SLOT_X + _SLOT_PITCH * (4 - index), sum(RIBBON_SLOT_Y) / 2, 94.0)
    for index, station in enumerate(("HBW", "SSC", "MPO", "VGR", "SLD"))
}

# --- Adapter boards ----------------------------------------------------------------------------------------------

# Drawing on occupancy plans p2 at 0.19 mm per pixel (34-pin header 50.8 mm long).
ADAPTER_BOARD_SIZE = (128.0, 87.0)
ADAPTER_PCB = 1.6
# Centre and turn about Z of each board; in the frame of a board X runs along the long edge from terminal 1, and
# the PLC header ST1 lies near the -Y edge. The top of the boards is measured with the corners named here.
BOARD_TURN = {"HBW": 180.0, "SSC": 180.0, "MPO": 180.0, "VGR": 180.0, "SLD": -90.0}
BOARD_AT = {
    # Photo 2 only: -X edge and both ends of the terminal strip. +-3 along X, +-2 along Y.
    "HBW": (-190.0, 266.5),
    # Back corner at -X: photos 1 and 2, gap 0.1. +-1.5.
    "SSC": (-28.0, 310.5),
    # Photos 1 and 3 agree on 12 to 16 mm behind the back corner that was measured first: one step of the plates (15 mm) further.
    "MPO": (173.0, 311.0),
    # Back corner at -X: photos 1 and 3, gap 0.9; the frame at pan -20, tilt -59 fits on all four edges. +-2.
    "VGR": (32.0, 13.0),
    # Photos 1 and 3 agree on X, by the parts on the board; both front corners say 2.6 less. +-1.5.
    "SLD": (239.1, -18.0),
}
BOARD_PCB_TOP = {"HBW": 75.0, "SSC": 75.5, "MPO": 77.5, "VGR": 75.0, "SLD": 75.0}

# Box headers stand 9 mm above the board (as on the drawing of a standard header; +-1).
HEADER_HEIGHT = 9.0
# In the frame of a board, from the same drawing: ST1 for the grey cable, and the row of the model headers.
ST1_ALONG, ST1_ACROSS = 3.5, -17.9
MODEL_HEADER_ACROSS = 37.0
# Pins of the model headers per board, first to last (occupancy plans p3).
MODEL_HEADER_PINS = {"HBW": (20, 14), "SSC": (10, 14, 10), "MPO": (20, 20), "VGR": (16, 10), "SLD": (20, 14)}
# The three places for model headers: the first is filled up to its right end, the others from their left end
# (photos of four boards, studica 536634 p7, 13, 21, 28; checked on the plugs of the SLD board, photo 3). +-1.5.
_FIRST_HEADER_END, _SECOND_HEADER_START, _THIRD_HEADER_START = 3.3, 7.3, 41.9


def header_length(pins: int) -> float:
    """Outside length of a box header: two rows at 2.54 mm and 3.8 mm of shroud at each end."""
    return pins / 2 * 2.54 + 7.6


def on_board(station: str, along: float, across: float, above: float = 0.0) -> tuple[float, float, float]:
    """A point given in the frame of an adapter board, above its surface, in the frame of the factory."""
    turn, (x, y) = math.radians(BOARD_TURN[station]), BOARD_AT[station]
    return (
        x + along * math.cos(turn) - across * math.sin(turn),
        y + along * math.sin(turn) + across * math.cos(turn),
        BOARD_PCB_TOP[station] + above,
    )


def model_header_along(station: str) -> tuple[float, ...]:
    """Middle of each model header of a board, along the long edge in the frame of the board."""
    lengths = [header_length(pins) for pins in MODEL_HEADER_PINS[station]]
    middles = (_FIRST_HEADER_END - lengths[0] / 2, _SECOND_HEADER_START + lengths[1] / 2)
    return middles if len(lengths) == 2 else (*middles, _THIRD_HEADER_START + lengths[2] / 2)


# Top centre of every header, where a cable plugs in. The long side of a header runs along the board.
ST1_HEADER = {station: on_board(station, ST1_ALONG, ST1_ACROSS, HEADER_HEIGHT) for station in BOARD_AT}
MODEL_HEADERS = {
    station: tuple(on_board(station, along, MODEL_HEADER_ACROSS, HEADER_HEIGHT) for along in model_header_along(station))
    for station in BOARD_AT
}

# --- Controllers beside the stations -----------------------------------------------------------------------------

# Centre and underside of each housing.
# Two corners of the face in photos 1 and 3, gaps 0.1 and 0.5: x -93.5 .. -4.7, y -341 .. -255, top at 88.3. +-1.
TXT_AT = (-49.0, -298.0, STATION_PLATE_TOP)
# Upper corners in photos 1 and 2 (z 112 and 114, gaps 2.5 and 2.3), far end in photo 2. +-3. It stands on the plate
# of the warehouse with its ports to -X.
PI_AT = (-337.0, 317.0, STATION_PLATE_TOP)
# LEDs in photos 1 and 3 (gaps 0.5 and 0.2), placed on the front of the TP-Link drawing; -X side in photo 2. +-2.
ROUTER_AT = (-199.0, 189.0, 116.0)

# --- Network cables ----------------------------------------------------------------------------------------------

# Where a patch cable leaves the boot of its plug, and the way it leaves. plc.py draws the cables, electronics.py the
# plugs at these ends.
# Ethernet port of the Pi: HighPi Pro drawing (41.6 .. 58.2 from the left edge, 6.5 .. 20.5 up), plug and boot 32 mm.
PI_LAN_CABLE = (PI_AT[0] - 106.5 / 2 - 32.0, PI_AT[1] + 67.0 / 2 - 49.9, PI_AT[2] + 1.45 + 13.5)
# Port of the router, on its -X side: photo 2 cut with that side (y 190; its light at z 132.6, its upper edge at 134). +-1.5.
ROUTER_LAN_CABLE = (ROUTER_AT[0] - 67.0 / 2 - 32.0, 190.0, 133.0)
