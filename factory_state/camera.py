"""The pan-tilt camera as a station: where it points, and how long a move takes.

Unlike the other stations it does not follow the order but its own commands. It reports a pose only when the
move is over, and shows the way there to whoever looks at the hardware: that is why there are two positions.
"""

import math
import random
import threading
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass

from factory_io.camera.dummy_camera import DummyCamera
from factory_io.camera.ptu_position import PtuPosition

# name: draw one latency in seconds from [low, high]. Add a shape here to make it selectable.
LATENCY_DISTRIBUTIONS: dict[str, Callable[[random.Random, float, float], float]] = {
    "uniform": lambda rng, low, high: rng.uniform(low, high),
}


@dataclass(frozen=True)
class MoveDelay:
    """How long the virtual camera takes to show a move: a drawn latency, then the travel time.

    The latency stands for the way of a command through the broker,
    Node-RED and the PLC. A speed of None moves that axis at once. The
    default is no delay at all.
    """

    latency_s: tuple[float, float] = (0.0, 0.0)
    pan_speed_deg_per_s: float | None = None
    tilt_speed_deg_per_s: float | None = None
    latency_distribution: str = "uniform"

    def __post_init__(self) -> None:
        low, high = self.latency_s
        if not 0 <= low <= high:
            raise ValueError(
                f"latency range must be 0 <= low <= high, got {self.latency_s}"
            )
        for name, speed in (
            ("pan", self.pan_speed_deg_per_s),
            ("tilt", self.tilt_speed_deg_per_s),
        ):
            if speed is not None and speed <= 0:
                raise ValueError(f"{name} speed must be positive, got {speed}")
        if self.latency_distribution not in LATENCY_DISTRIBUTIONS:
            raise ValueError(
                f"unknown latency distribution: {self.latency_distribution!r}, expected one of {sorted(LATENCY_DISTRIBUTIONS)}"
            )

    def draw_latency_s(self, rng: random.Random) -> float:
        return LATENCY_DISTRIBUTIONS[self.latency_distribution](rng, *self.latency_s)

    def travel_s(self, start: PtuPosition, end: PtuPosition) -> float:
        """Both axes turn at the same time, so the slower one decides."""
        pan_s = (
            abs(end.pan_deg - start.pan_deg) / self.pan_speed_deg_per_s
            if self.pan_speed_deg_per_s
            else 0.0
        )
        tilt_s = (
            abs(end.tilt_deg - start.tilt_deg) / self.tilt_speed_deg_per_s
            if self.tilt_speed_deg_per_s
            else 0.0
        )
        return max(pan_s, tilt_s)

    def position_after(
        self, start: PtuPosition, end: PtuPosition, elapsed_s: float
    ) -> PtuPosition:
        """Where a move from start to end is after elapsed_s: each axis turns at its speed until it is there."""

        def axis(begin: float, goal: float, speed: float | None) -> float:
            if speed is None:
                return goal
            return begin + math.copysign(
                min(abs(goal - begin), speed * elapsed_s), goal - begin
            )

        return PtuPosition(
            axis(start.pan_deg, end.pan_deg, self.pan_speed_deg_per_s),
            axis(start.tilt_deg, end.tilt_deg, self.tilt_speed_deg_per_s),
        )


NO_DELAY = MoveDelay()
# Placeholder until a controlled experiment. Read off eight recorded runs
# (2026-11-30 and 2026-12-04): the time from a command to the feed showing
# the target grows by about 0.03 s per degree on both axes, which is about
# 30 degrees per second. The latency range is a guess at what is left once
# the wait for the next position message is taken out.
# The pan speed is the one value that was seen and not inferred: in the frames
# of the runs of 2026-12-04 the picture moves for 25 and 65 degrees of pan at
# about 26 degrees per second (docs/camera/pan_tilt_unit.md).
PLACEHOLDER_DELAY = MoveDelay(
    latency_s=(0.2, 0.6), pan_speed_deg_per_s=26.0, tilt_speed_deg_per_s=30.0
)


@dataclass(frozen=True)
class Move:
    """One move the camera has accepted and not yet finished."""

    # The camera starts to turn: the latency is over and so is the move before this one.
    start_s: float
    end_s: float
    end: PtuPosition


class PanTiltCamera:
    """The state of the camera at the time of clock. Commands and questions may come from different threads."""

    def __init__(
        self,
        delay: MoveDelay = NO_DELAY,
        clock: Callable[[], float] = time.monotonic,
        seed: int | None = None,
        start: PtuPosition | None = None,
    ) -> None:
        # The pose the commands add up to; a relative move counts from here even while an earlier one still travels.
        self.camera = DummyCamera()
        if start is not None:
            # Moves are relative, so a run only comes out right from the pose it began at.
            self.camera.position = start
        self.delay = delay
        self.clock = clock
        # Its own generator, so a seed repeats a run whatever else draws random numbers.
        self.rng = random.Random(seed)
        self.reported = self.camera.position
        # Oldest first.
        self.moves_under_way: deque[Move] = deque()
        # Commands arrive on the MQTT network thread while the timer reads the position.
        self.lock = threading.Lock()

    def command(self, cmd: str, degree: int | None) -> None:
        """Do one command of o/ptu; ValueError if there is no such command."""
        with self.lock:
            before = self.camera.position
            after = self.camera.send_ptu(cmd, degree)
            # A refused move goes nowhere, so there is nothing to wait for.
            if after != before:
                start = self.clock() + self.delay.draw_latency_s(self.rng)
                if self.moves_under_way:
                    # One move at a time: this one starts when the one before it is over.
                    start = max(start, self.moves_under_way[-1].end_s)
                self.moves_under_way.append(
                    Move(start, start + self.delay.travel_s(before, after), after)
                )

    def reported_position(self) -> PtuPosition:
        """The pose the unit shows now: the end of the last move that is over."""
        with self.lock:
            return self._reported_at(self.clock())

    def _reported_at(self, now: float) -> PtuPosition:
        while self.moves_under_way and self.moves_under_way[0].end_s <= now:
            self.reported = self.moves_under_way.popleft().end
        return self.reported

    def true_position(self) -> PtuPosition:
        """Where the camera points now, also in the middle of a move.

        i/ptu/pos never shows this. The picture and the 3D model do: both
        are what the hardware does, not what the factory says about it.
        """
        with self.lock:
            now = self.clock()
            # One clock reading and one lock for both, so the move and the pose it starts from belong together.
            origin = self._reported_at(now)
            if not self.moves_under_way:
                return origin
            move = self.moves_under_way[0]
            return self.delay.position_after(
                origin, move.end, max(0.0, now - move.start_s)
            )
