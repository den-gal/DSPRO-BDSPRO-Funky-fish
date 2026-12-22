"""Check a timeline: does anything carried or moving pass through something else?

The timeline is sampled, and joints and workpieces are placed by the rules of
factory_io/camera/joint_player.js. Then the triangles are tested. Reported are:

- "through": two meshes overlap by more than --tolerance mm. The depth is the
  shortest straight shift that frees them, so a cup that touches a puck or a
  puck that stands on a belt has depth 0 and is no finding. A puck between two
  walls of one mesh has no way out; there it is how much smaller the puck must
  be to fit, if that is less. Pairs of machine
  parts that already overlap in the exported pose (a worm in its nut, a slide
  on its rail) count only for what they overlap more than there.
- "jump": a piece is at another place without a move in between.
- "floats", "sinks": a piece that no gripper holds has a gap below it, or is
  in what it stands on. "off the cup": a held piece does not touch the cup.

Not checked: hoses with flex_points (the page draws them, their exported mesh
is hidden), and the turning of belts, saw and camera.

    nice -n 15 uv run --no-project --with numpy --with python-fcl \
        python assets/factory_24v/tools/check_motion.py TIMELINE.json \
        [--parts-dir DIR/parts] [--joints DIR/joints.json] [--from 40 --to 60]

The exit code is 1 when there is a finding.
"""

import argparse
import itertools
import json
import math
import multiprocessing
import re
import struct
import sys
from pathlib import Path

import fcl
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "timelines"))
import make_demo

# Shifts tried to find a depth or a gap, in mm. The last one stands for "that or more".
SHIFTS = [0.1, 0.25, 0.5, 0.75, 1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10, 13, 16, 20, 25, 30, 40]
DIRECTIONS = [(np.array(d) - 1) / np.linalg.norm(np.array(d) - 1) for d in np.ndindex(3, 3, 3) if d != (1, 1, 1)]
UP = np.array([0.0, 1.0, 0.0])
# Joints that turn a round body on the spot, and the camera: they stay as exported.
STILL_JOINTS = {"mpo_saw", "pan", "tilt"}
# Holder joint: the mesh that holds the piece from above.
CUPS = {"vgr_extend": "VGRVaccum", "mpo_crane_lower": "MPOVacuumGripper"}
COMPONENT = {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "<u1"}


def value_at(track: list, t: float) -> float:
    if t <= track[0][0]:
        return track[0][1]
    for before, after in itertools.pairwise(track):
        if t < after[0]:
            u = (t - before[0]) / (after[0] - before[0])
            if after[2:] == ["ease"]:
                u = 4 * u**3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2
            return before[1] + (after[1] - before[1]) * u
    return track[-1][1]


def read_mesh(gltf: dict, data: bytes, mesh: dict) -> tuple[np.ndarray, np.ndarray]:
    """Vertices in metres and triangles of all primitives of a mesh."""
    if "EXT_meshopt_compression" in gltf.get("extensionsUsed", []):
        raise ValueError("web-weight parts (meshopt) cannot be read; give the parts of build.py")
    binary = 20 + struct.unpack("<I", data[12:16])[0] + 8

    def read(index: int, width: int) -> np.ndarray:
        accessor = gltf["accessors"][index]
        view = gltf["bufferViews"][accessor["bufferView"]]
        kind = np.dtype(COMPONENT[accessor["componentType"]])
        start = binary + view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
        stride = view.get("byteStride", kind.itemsize * width)
        return np.ndarray((accessor["count"], width), kind, data, start, (stride, kind.itemsize)).copy()

    vertices, triangles, offset = [], [], 0
    for primitive in mesh["primitives"]:
        points = read(primitive["attributes"]["POSITION"], 3).astype(float)
        if "indices" in primitive:
            corners = read(primitive["indices"], 1).astype(np.int64).reshape(-1, 3)
        else:
            corners = np.arange(len(points)).reshape(-1, 3)
        vertices.append(points)
        triangles.append(corners + offset)
        offset += len(points)
    return np.concatenate(vertices), np.concatenate(triangles)


class Body:
    """One mesh node, with its triangles in mm in the frame it moves with."""

    def __init__(self, name: str, group: str | None, vertices: np.ndarray, triangles: np.ndarray) -> None:
        self.name, self.group = name, group
        self.low, self.high = vertices.min(0), vertices.max(0)
        shape = fcl.BVHModel()
        shape.beginModel(len(vertices), len(triangles))
        shape.addSubModel(vertices, triangles)
        shape.endModel()
        self.object = fcl.CollisionObject(shape, fcl.Transform())
        self.at = np.eye(4)
        self.box = (self.low, self.high)
        # Copies of a puck with this many mm taken off all around.
        self.smaller: list[tuple[float, fcl.CollisionObject]] = []

    def add_smaller(self, vertices: np.ndarray, triangles: np.ndarray) -> None:
        middle, size = (self.low + self.high) / 2, self.high - self.low
        for less in (s for s in SHIFTS if 2 * s < size.min()):
            shape = fcl.BVHModel()
            shape.beginModel(len(vertices), len(triangles))
            shape.addSubModel(middle + (vertices - middle) * (size - 2 * less) / size, triangles)
            shape.endModel()
            self.smaller.append((less, fcl.CollisionObject(shape, fcl.Transform())))

    def shrink_to_fit(self, other: Body) -> float:
        for less, copy in self.smaller:
            copy.setTransform(fcl.Transform(self.at[:3, :3], self.at[:3, 3]))
            if not fcl.collide(copy, other.object, fcl.CollisionRequest(), fcl.CollisionResult()):
                return less
        return math.inf

    def place(self, world: np.ndarray) -> None:
        """world: motion in mm on top of the frame of the vertices."""
        self.at = world
        self.object.setTransform(fcl.Transform(world[:3, :3], world[:3, 3]))
        centre = world[:3, :3] @ ((self.low + self.high) / 2) + world[:3, 3]
        half = np.abs(world[:3, :3]) @ ((self.high - self.low) / 2)
        self.box = (centre - half, centre + half)


def near(a: Body, b: Body, shift: np.ndarray, margin: float = 0.0) -> bool:
    return bool(np.all(a.box[0] + shift <= b.box[1] + margin) and np.all(b.box[0] <= a.box[1] + shift + margin))


def touching(a: Body, others: list[Body], shift: np.ndarray) -> bool:
    """Do the triangles of a, moved by shift, cut those of any of the others?"""
    moved = fcl.Transform(a.at[:3, :3], a.at[:3, 3] + shift)
    a.object.setTransform(moved)
    hit = any(
        near(a, b, shift) and fcl.collide(a.object, b.object, fcl.CollisionRequest(), fcl.CollisionResult())
        for b in others
    )
    a.object.setTransform(fcl.Transform(a.at[:3, :3], a.at[:3, 3]))
    return hit


# The direction that freed a pair last time: tried first, it mostly does so again.
way_out: dict[tuple[str, str], int] = {}


def depth(a: Body, b: Body, allowed: float) -> float:
    """The shortest shift that frees a from b; 0 if they are free or a shift of allowed mm frees them."""
    if not touching(a, [b], np.zeros(3)):
        return 0.0
    first = way_out.get((a.name, b.name), 0)
    order = sorted(range(len(DIRECTIONS)), key=lambda i: i != first)
    for shift in ([allowed] if allowed else []) + [s for s in SHIFTS if s > allowed]:
        for i in order:
            if not touching(a, [b], DIRECTIONS[i] * shift):
                way_out[a.name, b.name] = i
                return 0.0 if shift == allowed else min(shift, a.shrink_to_fit(b))
    return min(SHIFTS[-1], a.shrink_to_fit(b))


class Scene:
    def __init__(self, parts_dir: Path, joints: list[dict], timeline: dict) -> None:
        self.model = make_demo.Model(parts_dir, joints)
        self.tracks = timeline["tracks"]
        self.duration = timeline["duration"]
        self.parent = {event[1]: self.model.parent[event[1]] for event in timeline["attach"]}
        self.local = {name: np.array(self.model.local[name]) for name in self.parent}
        self.home = dict(self.parent), dict(self.local)
        self.bodies: list[Body] = []
        self.pieces: dict[str, Body] = {}
        self.load(parts_dir)
        self.rest = {
            body.group: np.linalg.inv(np.array(self.model.world(body.group, {}))) for body in self.bodies if body.group
        }
        self.values: dict[str, float] = {}
        self.events: list[dict] = []
        for event in sorted(timeline["attach"], key=lambda event: event[0]):
            self.add_event(*event)

    def load(self, parts_dir: Path) -> None:
        for path in sorted(parts_dir.glob("*.glb")):
            gltf, data = make_demo.read_glb(path)
            flexible = {n.get("name") for n in gltf["nodes"] if "flex_points" in n.get("extras", {})}
            for i, node in enumerate(gltf["nodes"]):
                name = node.get("name", f"{path.stem}#{i}")
                # The file says in which pose it was exported; joints.json may be of a newer build.
                if name in self.model.joints and "rest" in node.get("extras", {}):
                    self.model.joints[name]["rest"] = node["extras"]["rest"]
                chain, above = [], name
                while above is not None:
                    chain.append(above)
                    above = self.model.parent[above]
                if "mesh" not in node or not flexible.isdisjoint(chain):
                    continue
                vertices, triangles = read_mesh(gltf, data, gltf["meshes"][node["mesh"]])
                if name in self.parent:
                    self.pieces[name] = Body(name, None, vertices * 1000, triangles)
                    if name.startswith("workpiece_"):
                        self.pieces[name].add_smaller(vertices * 1000, triangles)
                    continue
                world = np.array(self.model.world(name, {}))
                vertices = (vertices @ world[:3, :3].T + world[:3, 3]) * 1000
                group = next(
                    (
                        n
                        for n in chain
                        if n in self.model.joints
                        and n not in STILL_JOINTS
                        and "belt_mm_per_deg" not in self.model.joints[n]
                    ),
                    None,
                )
                self.bodies.append(Body(name, group, vertices, triangles))

    def world(self, name: str) -> np.ndarray:
        if name in self.parent:
            holder = self.parent[name]
            return (self.world(holder) if holder else np.eye(4)) @ self.local[name]
        return np.array(self.model.world(name, self.values))

    def add_event(self, time: float, node: str, holder: str, at_mm: list | None = None, slide: float = 0) -> None:
        """The hand-over rule of Player.prepare(): seen from the holder, at the time of the hand-over."""
        self.put_pieces(time)
        world = self.world(node)
        belt = holder if "belt_mm_per_deg" in self.model.joints.get(holder, {}) else None
        to_holder = np.eye(4) if belt else np.linalg.inv(self.world(holder))
        event = {"time": time, "node": node, "holder": holder, "belt": belt, "slide": slide if at_mm else 0}
        event["from"] = (to_holder @ world)[:3, 3]
        if at_mm:
            world[:3, 3] = np.array(at_mm) / 1000
        event["local"] = to_holder @ world
        if belt:
            step = make_demo.belt_direction(self.model, belt)
            event["step"] = np.array(step) * self.model.joints[belt]["belt_mm_per_deg"] / 1000
            event["belt_at"] = value_at(self.tracks.get(belt, [[0, 0]]), time)
        self.events.append(event)

    def last_event(self, node: str, t: float) -> dict | None:
        return next((e for e in reversed(self.events) if e["node"] == node and e["time"] <= t), None)

    def put_pieces(self, t: float) -> None:
        self.values = {name: value_at(track, t) for name, track in self.tracks.items()}
        for node in self.parent:
            event = self.last_event(node, t)
            if event is None:
                self.parent[node], self.local[node] = self.home[0][node], self.home[1][node]
                continue
            local = event["local"].copy()
            if event["slide"] and t < event["time"] + event["slide"]:
                u = (t - event["time"]) / event["slide"]
                local[:3, 3] = event["from"] + (local[:3, 3] - event["from"]) * u * u
            if event["belt"]:
                local[:3, 3] += event["step"] * (value_at(self.tracks[event["belt"]], t) - event["belt_at"])
            self.parent[node] = None if event["belt"] else event["holder"]
            self.local[node] = local

    def set_state(self, t: float) -> None:
        self.put_pieces(t)
        motion = {}
        for group, back in self.rest.items():
            motion[group] = np.array(self.model.world(group, self.values)) @ back
        in_mm = np.array([1000.0, 1000.0, 1000.0])
        for body in self.bodies:
            if body.group:
                world = motion[body.group].copy()
                world[:3, 3] *= in_mm
                body.place(world)
        for name, body in self.pieces.items():
            world = self.world(name)
            world[:3, 3] *= in_mm
            body.place(world)

    def where(self, node: str, t: float) -> np.ndarray:
        self.put_pieces(t)
        return self.world(node)[:3, 3] * 1000


class Checker:
    def __init__(self, scene: Scene, tolerance: float, jump: float, gap: float) -> None:
        self.scene, self.tolerance, self.jump, self.gap = scene, tolerance, jump, gap
        scene.values = {}
        moving = [body for body in scene.bodies if body.group]
        self.machine = [
            (a, b)
            for i, a in enumerate(scene.bodies)
            for b in scene.bodies[i + 1 :]
            if a.group != b.group and (a in moving or b in moving) and not self.screwed(a, b)
        ]
        self.drawn: dict[tuple[str, str], float] = {}
        # Depth per pair, with the relative placement it was measured at: what stands still is measured once.
        self.known: dict[tuple[str, str], tuple[np.ndarray, float]] = {}

    def screwed(self, a: Body, b: Body) -> bool:
        """A worm and what runs on it: their threads cut each other at most heights, by design of the CAD."""
        joints = self.scene.model.joints
        linked = any(p.group and joints[p.group]["parent"] == q.group for p, q in ((a, b), (b, a)))
        return linked and ("WormGear" in a.name or "WormGear" in b.name)

    def measured(self, a: Body, b: Body, allowed: float) -> float:
        if not near(a, b, np.zeros(3)):
            return 0.0
        relative = np.linalg.inv(b.at) @ a.at
        known = self.known.get((a.name, b.name))
        if known is None or np.abs(known[0] - relative).max() > 1e-3:
            known = (relative, depth(a, b, allowed))
            self.known[a.name, b.name] = known
        return known[1]

    def as_drawn(self, index: int) -> float:
        """How deep the machine parts of a pair are in each other in the exported pose."""
        a, b = self.machine[index]
        return depth(a, b, 0.0) if near(a, b, np.zeros(3)) else 0.0

    def at(self, t: float) -> list[tuple[str, float, str, str, float]]:
        """Findings (kind, time, node, node, mm) at one time."""
        scene = self.scene
        scene.set_state(t)
        found = []
        pieces = list(scene.pieces.values())
        for i, piece in enumerate(pieces):
            for other in scene.bodies + pieces[i + 1 :]:
                deep = self.measured(piece, other, self.tolerance)
                if deep:
                    found.append(("through", t, piece.name, other.name, deep))
            found += self.stands(piece, t)
        for a, b in self.machine:
            drawn = self.drawn.get((a.name, b.name), 0.0)
            # What cannot be freed in the exported pose is one mechanism, for example a worm in its nut.
            deep = self.measured(a, b, drawn + self.tolerance) if drawn < SHIFTS[-1] else 0.0
            if deep:
                found.append(("through", t, a.name, b.name, deep))
        return found

    def of_holder(self, body: Body, holder: str) -> bool:
        """Is body a mesh of the joint or part that holds a piece? For a belt, of its station; for the store, of the HBW."""
        joint = self.scene.model.joints.get(holder, {})
        if joint and "belt_mm_per_deg" not in joint:
            return body.group == holder
        part = joint.get("station", "HBW" if holder == "WORKPIECES" else holder)
        node: str | None = body.name
        while node is not None and node != part:
            node = self.scene.model.parent[node]
        return node == part

    def carried(self, node: str | None, by: str) -> bool:
        while node is not None and node != by:
            node = self.scene.parent.get(node)
        return node == by

    def stands(self, piece: Body, t: float) -> list[tuple[str, float, str, str, float]]:
        event = self.scene.last_event(piece.name, t)
        holder = event["holder"] if event else self.scene.parent[piece.name]
        if event and t < event["time"] + event["slide"]:
            return []
        # What the piece carries (the puck in a container) is no support for it.
        others = self.scene.bodies + [b for n, b in self.scene.pieces.items() if not self.carried(n, piece.name)]
        kind, down = "floats", -UP
        if holder in CUPS:
            kind, down = "off the cup", UP
            others = [b for b in others if b.name == CUPS[holder]]
        others = [b for b in others if near(piece, b, np.zeros(3), SHIFTS[-1])]
        if touching(piece, others, np.zeros(3)):
            if kind != "floats":
                return []
            # Only in what carries it: any other body is a finding of its own. Body by body, because one
            # that cuts the piece from the side or lies on top of it is not what it stands on.
            carriers = [b for b in others if b.name == holder or self.of_holder(b, holder)]
            ways = [next((s for s in SHIFTS if not touching(piece, [b], UP * s)), math.inf) for b in carriers]
            up = max((way for way in ways if way < piece.high[1] - piece.low[1]), default=0.0)
            return [("sinks", t, piece.name, holder, up)] if up > self.gap else []
        gap = next((s for s in SHIFTS if touching(piece, others, down * s)), SHIFTS[-1])
        return [(kind, t, piece.name, holder, gap)] if gap > self.gap else []

    def jumps(self, start: float, end: float) -> list[tuple[str, float, str, str, float]]:
        """A fast move gets short when the interval does; a jump does not."""
        found = []
        for node in self.scene.pieces:
            a, b = start, end
            pa, pb = self.scene.where(node, a), self.scene.where(node, b)
            while np.linalg.norm(pb - pa) > self.jump and b - a > 1e-4:
                middle = (a + b) / 2
                pm = self.scene.where(node, middle)
                if np.linalg.norm(pm - pa) > np.linalg.norm(pb - pm):
                    b, pb = middle, pm
                else:
                    a, pa = middle, pm
            if np.linalg.norm(pb - pa) > self.jump:
                event = self.scene.last_event(node, b)
                holder = event["holder"] if event else "-"
                found.append(("jump", b, node, holder, float(np.linalg.norm(pb - pa))))
        return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("timeline", type=Path)
    parser.add_argument("--parts-dir", type=Path, default=make_demo.PARTS_DIR)
    parser.add_argument("--joints", type=Path, default=make_demo.JOINTS_FILE)
    parser.add_argument("--step", type=float, default=0.1, help="seconds between samples (default: %(default)s)")
    parser.add_argument("--from", dest="start", type=float, default=0.0)
    parser.add_argument("--to", dest="end", type=float, default=math.inf)
    parser.add_argument("--tolerance", type=float, default=1.0, help="mm of overlap that is a contact")
    parser.add_argument("--jump", type=float, default=5.0, help="mm")
    parser.add_argument("--gap", type=float, default=2.0, help="mm that a piece may float or sink")
    parser.add_argument("--ignore", default="", help="regular expression on 'NODE / NODE' of findings to leave out")
    parser.add_argument("--jobs", type=int, default=6)
    args = parser.parse_args()

    joints = json.loads(args.joints.read_text())["joints"]
    timeline = json.loads(args.timeline.read_text())
    scene = Scene(args.parts_dir, joints, timeline)
    checker = Checker(scene, args.tolerance, args.jump, args.gap)
    end = min(args.end, timeline["duration"])
    count = round((end - args.start) / args.step)
    times = [round(args.start + i * args.step, 4) for i in range(count + 1)]

    # The workers get the scene by fork: fcl objects cannot be sent.
    global check_chunk, as_drawn

    def as_drawn(index: int) -> float:
        return checker.as_drawn(index)

    def check_chunk(chunk: list[float]) -> list:
        found = [finding for t in chunk for finding in checker.at(t)]
        for t in chunk:
            found += checker.jumps(max(t - args.step, 0.0), t)
        return found

    with multiprocessing.get_context("fork").Pool(args.jobs) as pool:
        drawn = pool.map(as_drawn, range(len(checker.machine)), chunksize=200)
    checker.drawn = {(a.name, b.name): deep for (a, b), deep in zip(checker.machine, drawn) if deep}
    size = max(1, min(25, math.ceil(len(times) / args.jobs)))
    chunks = [times[i : i + size] for i in range(0, len(times), size)]
    with multiprocessing.get_context("fork").Pool(args.jobs) as pool:
        found = [finding for part in pool.map(check_chunk, chunks, chunksize=1) for finding in part]
    if args.ignore:
        found = [f for f in found if not re.search(args.ignore, f"{f[2]} / {f[3]}")]

    # One line per pair and unbroken stretch of time.
    lines: list[list] = []
    for kind, t, a, b, size_mm in sorted(found, key=lambda f: (f[0], f[2], f[3], f[1])):
        last = lines[-1] if lines else None
        if last and last[0] == (kind, a, b) and t - last[2] < 1.5 * args.step:
            last[2] = t
            if size_mm > last[3]:
                last[3], last[4] = size_mm, t
        else:
            lines.append([(kind, a, b), t, t, size_mm, t])
    for (kind, a, b), first, last_t, worst, worst_t in sorted(lines, key=lambda line: line[1]):
        more = ">=" if worst == SHIFTS[-1] else ""
        print(f"{first:7.2f} .. {last_t:7.2f} s  {kind:11s} {more}{worst:.1f} mm at {worst_t:.2f} s  {a} / {b}")
    print(f"{args.timeline}: {len(times)} samples, {len(lines)} findings")
    return 1 if lines else 0


if __name__ == "__main__":
    raise SystemExit(main())
