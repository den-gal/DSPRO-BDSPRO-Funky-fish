from factory_io.camera.ptu_client import (
    RELATIVE_MOVE_BY_DIRECTION,
    validate_ptu_command,
)
from factory_io.camera.ptu_position import (
    PAN_MAX_DEG,
    PAN_MIN_DEG,
    TILT_MAX_DEG,
    TILT_MIN_DEG,
    PtuPosition,
    named_position,
    relative_moves_between,
)

# (pan sign, tilt sign) of each relative move, as observed on the real unit.
AXIS_SIGNS_BY_RELATIVE_MOVE = {
    "relmove_left": (-1, 0),
    "relmove_right": (1, 0),
    "relmove_up": (0, 1),
    "relmove_down": (0, -1),
}


class DummyCamera:
    """In-process stand-in for the pan-tilt unit; nothing is sent anywhere.

    Mirrors send_ptu and move_camera from ptu_client so callers can swap one
    for the other. Idealised on timing: a move shows up in the position at
    once, while the real position feed lags by a few seconds.
    """

    def __init__(self) -> None:
        self.position = named_position("home")

    def send_ptu(self, cmd: str, degree: int | None) -> PtuPosition:
        """Apply one raw pan-tilt command and return the resulting position."""
        validate_ptu_command(cmd, degree)
        pan, tilt = self.position.pan_deg, self.position.tilt_deg

        if cmd in AXIS_SIGNS_BY_RELATIVE_MOVE:
            assert degree is not None
            pan_sign, tilt_sign = AXIS_SIGNS_BY_RELATIVE_MOVE[cmd]
            target = PtuPosition(pan + pan_sign * degree, tilt + tilt_sign * degree)
            # The real unit ignores a relative move that would overshoot a
            # limit; it does not stop at the limit.
            if target.is_reachable():
                self.position = target
            return self.position
        elif cmd == "home":
            return self.move_to("home")
        elif cmd == "start_pan":
            pan = PAN_MIN_DEG
        elif cmd == "end_pan":
            pan = PAN_MAX_DEG
        elif cmd == "start_tilt":
            tilt = TILT_MIN_DEG
        elif cmd == "end_tilt":
            tilt = TILT_MAX_DEG
        # "stop" has nothing to interrupt because moves finish instantly.

        self.position = PtuPosition(pan, tilt)
        return self.position

    def move_camera(self, direction: str, degree: int) -> PtuPosition:
        """Move by degree towards "up", "down", "left" or "right"."""
        if direction not in RELATIVE_MOVE_BY_DIRECTION:
            raise ValueError(
                f"unknown direction: {direction!r}, "
                f"expected one of {sorted(RELATIVE_MOVE_BY_DIRECTION)}"
            )
        return self.send_ptu(RELATIVE_MOVE_BY_DIRECTION[direction], degree)

    def move_camera_to(self, target: PtuPosition) -> PtuPosition:
        """Go to target the way the real unit has to: by relative moves."""
        for cmd, degree in relative_moves_between(self.position, target):
            self.send_ptu(cmd, degree)
        return self.position

    def move_to(self, position_name: str) -> PtuPosition:
        """Jump to a pose from NAMED_POSITIONS."""
        self.position = named_position(position_name)
        return self.position


if __name__ == "__main__":
    camera = DummyCamera()
    print("start      ", camera.position)
    print("left 10    ", camera.move_camera("left", 10))
    print("up 25      ", camera.move_camera("up", 25))
    print("end_pan    ", camera.send_ptu("end_pan", None))
    print("right 10   ", camera.move_camera("right", 10), "(refused at limit)")
    print("home       ", camera.move_to("home"))
