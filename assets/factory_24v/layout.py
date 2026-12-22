"""Where the parts of the factory stand that more than one module has to know.

Plain numbers, millimetres in the frame of the factory (X to the sorting line, Y to the back, Z up; the board top is
at 63). A module draws its part here and takes the place of its neighbours from here, so no module imports another
one for a position. Measured on the pictures with verify/locate.py unless the comment says otherwise; +- is the
uncertainty of the measurement.
"""

import math

# --- The board and the case (data sheets: 1140 x 740 and 1190 x 790) ---------------------------------------------

BOARD_TOP = 63.0
BOARD_X, BOARD_Y = (-675.0, 465.0), (-367.0, 373.0)
CASE_UNDERSIDE = 37.0
STATION_PLATE_TOP = 71.0

# --- PLC and carrier ---------------------------------------------------------------------------------------------

# The lid of the carrier is flat: its outer screws (photo 2) and its inner screws (photo 1) face each other only at
# this height, and the module fronts are 75 mm (Siemens) above it. +-2.
CARRIER_LID_TOP = 122.0
CARRIER_LID_X, CARRIER_LID_Y = (-624.0, -445.0), (-127.0, 189.0)  # +-3
# The ET 200SP lies on its back: CPU at the back end, terminals to -X. The seam between CPU and first module is
# at y 85 (+-1), the edge of the module fronts towards the warehouse at x -490 (+-1).
PLC_SEAM_Y = 85.0
PLC_FRONT_INNER_X = -490.0

# --- Adapter boards ----------------------------------------------------------------------------------------------

# Centre and turn about Z of each board; in the frame of a board X runs along the long edge and the PLC header ST1
# lies near the -Y edge.
BOARD_TURN = {"HBW": 180.0, "SSC": 180.0, "MPO": 180.0, "VGR": 180.0, "SLD": -90.0}
BOARD_AT = {
    "HBW": (-181.0, 270.0),
    "SSC": (-26.0, 311.0),
    "MPO": (185.0, 310.0),
    # Frames of the pan-tilt camera: x -30 .. 94, back edge y 68. +-6.
    "VGR": (32.0, 24.5),
    # Frames of the pan-tilt camera and photo 3: x 183 .. 277, y -75 .. 48. +-6.
    "SLD": (230.0, -13.5),
}


def on_board(station: str, along: float, across: float) -> tuple[float, float]:
    """A point given in the frame of an adapter board, in the frame of the factory."""
    turn, (x, y) = math.radians(BOARD_TURN[station]), BOARD_AT[station]
    return (
        x + along * math.cos(turn) - across * math.sin(turn),
        y + along * math.sin(turn) + across * math.cos(turn),
    )


# --- Controllers beside the stations -----------------------------------------------------------------------------

TXT_AT = (-44.0, -310.0)
PI_AT = (-355.0, 315.0)
ROUTER_AT = (-205.5, 203.0)
