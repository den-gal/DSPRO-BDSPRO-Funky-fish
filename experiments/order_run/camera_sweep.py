"""Which pose the camera should be at, for recording runs that only need coverage.

No MQTT here: the schedule says which named position is due, the caller
moves the camera.
"""

from collections.abc import Sequence

# Station poses from factory_io.camera.ptu_position, ordered by pan from left to
# right. Chosen from the pose frames in datasets/camera/poses: at tilt 0 the
# camera mostly sees the room, so all of these look down at the stations.
SWEEP_WAYPOINTS: tuple[str, ...] = ("mpo", "sld", "vgr", "dso", "hbw")

# Each move is relative and computed from the reported position. After a
# move the feed is distrusted for its lag (about 6 s), so the dwell has to
# leave a few seconds after that for the feed to be read back; otherwise a
# lost command is never noticed and every later pose is off.
SWEEP_DWELL_S = 12.0


class CameraSweep:
    """Steps through the waypoints back and forth, one every dwell_s seconds.

    Back and forth rather than round robin, so no step swings across the
    whole pan range.
    """

    def __init__(self, waypoints: Sequence[str] = SWEEP_WAYPOINTS, dwell_s: float = SWEEP_DWELL_S) -> None:
        if not waypoints:
            raise ValueError("a sweep needs at least one waypoint")
        self.waypoints = tuple(waypoints)
        self.dwell_s = dwell_s
        self.index = 0
        self.step = 1
        self.arrived_at: float | None = None

    def due(self, now: float) -> str | None:
        """The waypoint to move to at monotonic time now, or None to stay."""
        if self.arrived_at is None:
            self.arrived_at = now
            return self.waypoints[0]
        if len(self.waypoints) == 1 or now - self.arrived_at < self.dwell_s:
            return None
        if not 0 <= self.index + self.step < len(self.waypoints):
            self.step = -self.step
        self.index += self.step
        self.arrived_at = now
        return self.waypoints[self.index]
