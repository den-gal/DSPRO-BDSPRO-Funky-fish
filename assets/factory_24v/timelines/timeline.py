"""A timeline while it is written: the keys of every joint and the hand-overs of the pieces.

docs/factory_model/animation.md describes the format of the file.
"""

import math
import sys
from collections.abc import Callable
from pathlib import Path

TIMELINES_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TIMELINES_DIR.parent))
from glb import Vector


class Timeline:
    """Keys of every joint, written by moves that start where the joint is."""

    def __init__(self, joints: list[dict]) -> None:
        self.joints = {joint["name"]: joint for joint in joints}
        self.value = {name: joint["rest"] for name, joint in self.joints.items()}
        self.tracks: dict[str, list[list]] = {}
        self.attach: list[list] = []
        # The station that does each hand-over; retime() moves the event with the clock of that station.
        self.attach_station: list[str] = []
        # What happens to the slots of the warehouse: [time, slot, state].
        self.slot_changes: list[list] = []
        # When a piece stands at the output, and which one: whoever joins orders has to take it away.
        self.output: list | None = None
        # Named moments of the cycle, for a script that fits the timeline to a recording.
        self.marks: dict[str, float] = {}
        self.end = 0.0

    def mark(self, name: str, time: float) -> None:
        self.marks[name] = round(time, 3)

    def needs(self, joint: str, way: float) -> tuple[float, float]:
        """The seconds a joint needs for a way from rest to rest, and how long it speeds up and brakes."""
        speed, acceleration = (
            self.joints[joint]["speed"],
            self.joints[joint]["acceleration"],
        )
        ramp = speed / acceleration
        if way >= speed * ramp:
            return way / speed + ramp, ramp
        # Too short to reach the full speed.
        ramp = math.sqrt(way / acceleration)
        return 2 * ramp, ramp

    def seconds(self, targets: dict[str, float]) -> float:
        """How long move() takes to targets."""
        return max(
            self.needs(name, abs(target - self.value[name]))[0]
            for name, target in targets.items()
        )

    def free(self, *joints: str) -> float:
        """When the last of these joints has ended its last move."""
        return max(
            (self.tracks[name][-1][0] for name in joints if name in self.tracks),
            default=0.0,
        )

    def move(self, start: float, targets: dict[str, float]) -> float:
        """Every joint of targets goes there at its own speed; returns when the last one is there."""
        ends = [start]
        for name, target in targets.items():
            way = abs(target - self.value[name])
            if way > 1e-6:
                ends.append(self._key(name, start, *self.needs(name, way), target))
        return max(ends)

    def move_slowly(
        self, start: float, duration: float, targets: dict[str, float]
    ) -> float:
        """The joints of targets go there smoothly, all in this time."""
        return max(
            self._key(name, start, duration, duration / 3, target)
            for name, target in targets.items()
        )

    def run(self, start: float, duration: float, targets: dict[str, float]) -> float:
        """The joints of targets go there at a constant speed, all in this time: what belts and the saw do."""
        return max(
            self._key(name, start, duration, 0.0, target)
            for name, target in targets.items()
        )

    def _key(
        self, name: str, start: float, duration: float, ramp: float, target: float
    ) -> float:
        # Keys are written to the millisecond, so times are compared there too.
        start, end, ramp = round(start, 3), round(start + duration, 3), round(ramp, 3)
        low, high = self.joints[name]["range"] or (-math.inf, math.inf)
        if not low - 1e-6 <= target <= high + 1e-6:
            raise ValueError(f"{name} = {target:.1f} is outside {low} .. {high}")
        track = self.tracks.setdefault(name, [[0.0, round(self.value[name], 3)]])
        if start < track[-1][0]:
            raise ValueError(
                f"{name} moves at {start:.2f} s but is still busy until {track[-1][0]:.2f} s"
            )
        if start > track[-1][0]:
            track.append([start, round(self.value[name], 3)])
        track.append([end, round(target, 3)] + ([ramp] if ramp else []))
        self.value[name] = target
        self.end = max(self.end, end)
        return end

    def hand_over(
        self,
        time: float,
        node: str,
        parent: str,
        at_mm: Vector | None = None,
        slide: float = 0.0,
        station: str = "",
    ) -> None:
        """From time, node moves with parent. at_mm: it goes there first, in slide seconds (0: at once)."""
        self.attach.append(
            [round(time, 3), node, parent]
            + ([[round(c, 1) for c in at_mm]] if at_mm else [])
            + ([round(slide, 3)] if at_mm and slide > 0 else [])
        )
        self.attach_station.append(station)

    def retime(self, clocks: dict[str, Callable[[float], float]]) -> None:
        """Move every key and hand-over of a station to where its clock puts that time.

        The stations work on their own, so each has its own clock. A clock must rise, and two
        stations that meet in a hand-over must agree on its time.
        """
        for name, track in self.tracks.items():
            clock = clocks.get(self.joints[name]["station"])
            if clock is None:
                continue
            previous = -1.0
            for key in track:
                # Keys stay apart by a millisecond, so that a squeezed move still has a duration.
                key[0] = max(
                    round(max(clock(key[0]), 0.0), 3), round(previous + 0.001, 3)
                )
                previous = key[0]
        for event, station in zip(self.attach, self.attach_station):
            if station in clocks:
                event[0] = round(max(clocks[station](event[0]), 0.0), 3)
        for change in self.slot_changes:
            change[0] = round(max(clocks["HBW"](change[0]), 0.0), 3)
        if self.output:
            self.output[0] = round(max(clocks["VGR"](self.output[0]), 0.0), 3)
        self.end = max(key[0] for track in self.tracks.values() for key in track)

    def scene(self) -> dict:
        """What the page plays: the part of the file that says what moves when."""
        return {
            "duration": round(self.end + 2.0, 3),
            "tracks": self.tracks,
            "attach": sorted(self.attach, key=lambda event: event[0]),
            "slot_changes": self.slot_changes,
            "output": self.output,
        }
