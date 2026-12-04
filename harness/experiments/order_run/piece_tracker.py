"""Which pose shows the workpiece, decided from the station states.

No MQTT here: the tracker is told which station turned active and answers
with the named position to move to, if any.

The path of an order, with the times of the white order recorded on
2026-12-04 (seconds after the order was placed):

    hbw active                 16   rack hands the piece out
    vgr active, target mpo     35   gripper carries it to the oven
    mpo active                 53   oven, then saw
    sld active                 93   conveyor and colour sorting
    vgr active, target dso    118   gripper picks it from the sorting bin
    dso active                154   piece is at the output
"""

# Input and output are one physical station next to the camera.
POSE_BY_STATION = {
    "hbw": "hbw",
    "vgr": "vgr",
    "mpo": "mpo",
    "sld": "sld",
    "dsi": "dso",
    "dso": "dso",
}
TRACKED_POSES = tuple(sorted(set(POSE_BY_STATION.values())))

# The rack is the first station to act on an order, some 15 to 50 s after it.
START_POSE = "hbw"

OUTPUT_STATION = "dso"
OUTPUT_POSE = "dso"
# dso only reports active when the piece has already arrived, and a camera
# move takes a few seconds. So the camera watches the pickup for this long
# and is then at the output before the gripper is (it took 27 to 36 s).
HANDOVER_TO_OUTPUT_S = 15.0


class PieceTracker:
    def __init__(self) -> None:
        self.pose: str | None = None
        # Target each active station was last seen with.
        self.active_targets: dict[str, str] = {}
        self.output_due_at: float | None = None

    def start(self) -> str:
        """The pose to take when the order is placed."""
        self.pose = START_POSE
        return START_POSE

    def station_active(self, station: str, target: str, now: float) -> str | None:
        """A station reports active; returns the pose to move to, or None.

        Stations repeat their state every second and several are active at
        once, so only a station turning active, or changing its target,
        counts.
        """
        if station not in POSE_BY_STATION or self.active_targets.get(station) == target:
            return None
        self.active_targets[station] = target
        if station == "vgr" and target == OUTPUT_STATION:
            self.output_due_at = now + HANDOVER_TO_OUTPUT_S
        return self.move_to(POSE_BY_STATION[station])

    def station_idle(self, station: str) -> None:
        self.active_targets.pop(station, None)

    def due(self, now: float) -> str | None:
        """A move that is due by time alone, or None."""
        if self.output_due_at is None or now < self.output_due_at:
            return None
        self.output_due_at = None
        return self.move_to(OUTPUT_POSE)

    def move_to(self, pose: str) -> str | None:
        if pose == self.pose:
            return None
        self.pose = pose
        return pose
