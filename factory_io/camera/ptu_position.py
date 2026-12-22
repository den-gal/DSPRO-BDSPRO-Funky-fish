"""Positions of the pan-tilt unit: its own degrees, its limits, and where the camera really looks.

The degrees that the unit reports and takes in commands are not degrees. PtuPosition holds those: everything that
talks to the unit uses them. RealAngles holds what an instrument would measure: everything that draws or calculates
what the camera sees uses them. real_angles() leads from the first to the second.
"""

# For Blender, which runs assets/factory_24v/joints.py with an older Python than this project.
from __future__ import annotations

from dataclasses import dataclass

# Measured on the real unit: relative moves of 2, 5, 10 and 25 degrees changed
# the pan and tilt values reported on i/ptu/pos by about this much per degree.
PTU_UNITS_PER_DEGREE = 0.0112

# Where the limit commands (start_pan, end_pan, start_tilt, end_tilt) settle,
# as the mean of 5 to 7 runs each. Individual runs scatter by about +/-0.003
# units (0.3 degrees), so these are not exact to the last digit.
PAN_MIN_UNITS = -0.9945
PAN_MAX_UNITS = 0.9965
TILT_MIN_UNITS = -0.9940
TILT_MAX_UNITS = 0.9897


def units_to_degrees(units: float) -> float:
    """Convert a raw pan or tilt value from i/ptu/pos into degrees."""
    return units / PTU_UNITS_PER_DEGREE


def degrees_to_units(degrees: float) -> float:
    """Convert degrees into the raw pan or tilt value used on i/ptu/pos."""
    return degrees * PTU_UNITS_PER_DEGREE


PAN_MIN_DEG = units_to_degrees(PAN_MIN_UNITS)
PAN_MAX_DEG = units_to_degrees(PAN_MAX_UNITS)
TILT_MIN_DEG = units_to_degrees(TILT_MIN_UNITS)
TILT_MAX_DEG = units_to_degrees(TILT_MAX_UNITS)


@dataclass(frozen=True)
class PtuPosition:
    """Absolute camera pose in the degrees of the unit, as i/ptu/pos and the commands have them.

    Pan grows to the right and tilt grows upwards; (0, 0) is the middle of
    both axes, which is neither the home pose nor straight ahead: see real_angles().
    """

    pan_deg: float
    tilt_deg: float

    @classmethod
    def from_units(cls, pan: float, tilt: float) -> PtuPosition:
        return cls(units_to_degrees(pan), units_to_degrees(tilt))

    def is_reachable(self) -> bool:
        return (
            PAN_MIN_DEG <= self.pan_deg <= PAN_MAX_DEG
            and TILT_MIN_DEG <= self.tilt_deg <= TILT_MAX_DEG
        )

    def to_units(self) -> tuple[float, float]:
        return degrees_to_units(self.pan_deg), degrees_to_units(self.tilt_deg)


@dataclass(frozen=True)
class RealAngles:
    """Where the camera looks, in true degrees: the values of the joints pan and tilt of the model.

    Pan 0 is the front of the factory and pan grows to the warehouse; tilt 0 is level and tilt grows upwards.
    """

    real_pan_deg: float
    real_tilt_deg: float


# Solved on 19 frames of datasets/camera/poses and checked on 10 others: assets/factory_24v/verify/cameras/pan_tilt.json.
REAL_PAN_PER_REPORTED, REAL_PAN_AT_ZERO_DEG = 0.7756, -19.27
REAL_TILT_PER_REPORTED, REAL_TILT_AT_ZERO_DEG = 0.8112, -5.11


def real_angles(reported: PtuPosition) -> RealAngles:
    """Where the camera looks when the unit reports this position."""
    return RealAngles(
        REAL_PAN_PER_REPORTED * reported.pan_deg + REAL_PAN_AT_ZERO_DEG,
        REAL_TILT_PER_REPORTED * reported.tilt_deg + REAL_TILT_AT_ZERO_DEG,
    )


def relative_moves_between(
    current: PtuPosition, target: PtuPosition
) -> list[tuple[str, int]]:
    """Return the (cmd, degree) relative moves that take current to target.

    The unit has no absolute move and only accepts whole degrees, so the
    result lands within half a degree of target on each axis.
    """
    moves: list[tuple[str, int]] = []
    pan_delta = round(target.pan_deg - current.pan_deg)
    tilt_delta = round(target.tilt_deg - current.tilt_deg)
    if pan_delta:
        moves.append(
            ("relmove_right" if pan_delta > 0 else "relmove_left", abs(pan_delta))
        )
    if tilt_delta:
        moves.append(
            ("relmove_up" if tilt_delta > 0 else "relmove_down", abs(tilt_delta))
        )
    return moves


# Add a pose here to make it reachable by name.
NAMED_POSITIONS: dict[str, PtuPosition] = {
    # Where the real unit settles after the "home" command.
    "home": PtuPosition(pan_deg=9.0, tilt_deg=-6.0),
    # Station ids as in f/i/state/<id>. Picked by eye from the sweep frames
    # in datasets/camera/poses. hbw and vgr were confirmed by the recorded
    # order run (datasets/recorded/order_white_20261130). mpo and sld were
    # retuned after the white order of 2026-12-04: at pan -50 the oven pose
    # showed mostly the room, and the conveyor sat at the lower edge of the
    # sld pose. mpo now holds oven, saw and the start of the conveyor.
    # dsi and dso share one pose. It is centred on where the white piece
    # stood at the input in the delivery of 2026-12-04 (seen at the upper
    # left of a frame taken at pan 35, tilt -40). Confirmed for the input
    # only; the earlier pan 60, tilt -30 never showed a piece.
    "vgr": PtuPosition(pan_deg=15.0, tilt_deg=-20.0),
    "hbw": PtuPosition(pan_deg=80.0, tilt_deg=-20.0),
    "mpo": PtuPosition(pan_deg=-30.0, tilt_deg=-30.0),
    "sld": PtuPosition(pan_deg=-10.0, tilt_deg=-29.0),
    "dsi": PtuPosition(pan_deg=25.0, tilt_deg=-27.0),
    "dso": PtuPosition(pan_deg=25.0, tilt_deg=-27.0),
}


def named_position(name: str) -> PtuPosition:
    if name not in NAMED_POSITIONS:
        raise ValueError(
            f"unknown position: {name!r}, expected one of {sorted(NAMED_POSITIONS)}"
        )
    return NAMED_POSITIONS[name]
