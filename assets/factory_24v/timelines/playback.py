"""Where everything is at a time of a timeline: the rules of factory_io/camera/joint_player.js in Python.

docs/factory_model/animation.md has the rules. The state at a time depends on that time only. The tests compare
this file with the page. Plain Python, no numpy, so that it also runs inside Blender (tools/render_timeline.py).
"""

import bisect
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from glb import (
    Matrix,
    Model,
    Vector,
    belt_direction,
    inverse_rigid,
    joint_motion,
    multiply,
    with_followers,
)

IDENTITY: Matrix = [[float(i == j) for j in range(4)] for i in range(4)]


def progress(seconds: float, duration: float, ramp: float) -> float:
    """The share of the way after so many seconds: speeding up for ramp seconds, constant, braking for as long."""
    ramp = min(ramp, duration / 2)
    if ramp <= 0:
        return seconds / duration
    if seconds > duration / 2:
        return 1 - progress(duration - seconds, duration, ramp)
    if seconds < ramp:
        return seconds * seconds / (2 * ramp * (duration - ramp))
    return (seconds - ramp / 2) / (duration - ramp)


def value_at(track: list[list], t: float) -> float:
    """The value of a track [[t, value, ramp?], ...]: the first one before it, the last one after it."""
    after = bisect.bisect_right(track, t, key=lambda key: key[0])
    if after == 0:
        return track[0][1]
    if after == len(track):
        return track[-1][1]
    (t0, v0, *_), (t1, v1, *ramp) = track[after - 1], track[after]
    return v0 + (v1 - v0) * progress(t - t0, t1 - t0, ramp[0] if ramp else 0.0)


def place_of(m: Matrix) -> Vector:
    return m[0][3], m[1][3], m[2][3]


def moved_to(m: Matrix, place: Vector) -> Matrix:
    return [[*row[:3], c] for row, c in zip(m, place)] + [m[3]]


@dataclass
class HandOver:
    time: float
    node: str
    holder: str
    slide: float
    on_belt: bool
    # The piece as seen from its holder. A piece on a belt is seen from the world, or it would turn with the roller.
    local: Matrix = field(default_factory=list)
    slide_from: Vector = (0.0, 0.0, 0.0)
    belt_at: float = 0.0


class Playback:
    """The scene of a timeline. at(t) goes to a time; world(name) says where a node is then."""

    def __init__(self, model: Model, timeline: dict) -> None:
        self.model = model
        self.tracks: dict[str, list[list]] = timeline["tracks"]
        self.duration: float = timeline["duration"]
        self.values: dict[str, float] = {}
        attach = sorted(timeline.get("attach", []), key=lambda event: event[0])
        # What each piece hangs on now, and where. Every other node hangs where the files have it.
        self.home = {
            node: (model.parent[node], model.local[node]) for _, node, *_ in attach
        }
        self.held = dict(self.home)
        self.hand_overs: dict[str, list[HandOver]] = {node: [] for node in self.home}
        for time, node, holder, *to in attach:
            self._hand_over(time, node, holder, *to)
        self.at(0.0)

    def _hand_over(
        self,
        time: float,
        node: str,
        holder: str,
        at_mm: Vector | None = None,
        slide: float = 0.0,
    ) -> None:
        self.at(time)
        on_belt = "belt_mm_per_deg" in self.model.joints.get(holder, {})
        event = HandOver(time, node, holder, slide if at_mm else 0.0, on_belt)
        to_holder = IDENTITY if on_belt else inverse_rigid(self.world(holder))
        world = self.world(node)
        event.slide_from = place_of(multiply(to_holder, world))
        if at_mm:
            world = moved_to(world, tuple(c / 1000 for c in at_mm))
        event.local = multiply(to_holder, world)
        event.belt_at = self.belt_value(holder, time) if on_belt else 0.0
        self.hand_overs[node].append(event)

    def belt_value(self, belt: str, t: float) -> float:
        return value_at(self.tracks.get(belt, [[0.0, 0.0]]), t)

    def last(self, node: str, t: float) -> HandOver | None:
        """The hand-over that says where a piece is at a time; None while it is still in its first place."""
        return next(
            (event for event in reversed(self.hand_overs[node]) if event.time <= t),
            None,
        )

    def at(self, t: float) -> None:
        t = min(max(t, 0.0), self.duration)
        values = {name: value_at(track, t) for name, track in self.tracks.items()}
        self.values = with_followers(self.model.joints, values)
        for node in self.home:
            self.held[node] = self._held(node, t)

    def _held(self, node: str, t: float) -> tuple[str | None, Matrix]:
        event = self.last(node, t)
        if event is None:
            return self.home[node]
        place = place_of(event.local)
        if t < event.time + event.slide:
            # A piece that slides down a chute starts slowly and gains speed.
            share = ((t - event.time) / event.slide) ** 2
            place = tuple(a + (b - a) * share for a, b in zip(event.slide_from, place))
        if event.on_belt:
            turned = self.belt_value(event.holder, t) - event.belt_at
            metres = turned * self.model.joints[event.holder]["belt_mm_per_deg"] / 1000
            place = tuple(
                a + b * metres
                for a, b in zip(place, belt_direction(self.model, event.holder))
            )
        return None if event.on_belt else event.holder, moved_to(event.local, place)

    def local(self, name: str) -> Matrix:
        """The node as seen from what it hangs on."""
        if name in self.held:
            return self.held[name][1]
        local = self.model.local[name]
        if name in self.model.joints and name in self.values:
            local = multiply(
                local, joint_motion(self.model.joints[name], self.values[name])
            )
        return local

    def world(self, name: str) -> Matrix:
        parent = self.held[name][0] if name in self.held else self.model.parent[name]
        return (
            self.local(name)
            if parent is None
            else multiply(self.world(parent), self.local(name))
        )
