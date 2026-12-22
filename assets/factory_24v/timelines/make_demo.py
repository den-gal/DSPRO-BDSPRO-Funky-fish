"""Write demo.json: one order cycle of the factory, as a timeline for the /factory page.

The cycle: the high-bay warehouse fetches the container of slot A1 to its
conveyor, the belt brings it to the gripper, the vacuum gripper carries the
puck to the oven, the oven bakes it, the crane of the multi-processing
station sets it on the turntable, the saw works it, the conveyor and the
sorting line carry it to the white bin, and the gripper brings it to the
delivery station. docs/factory_model/animation.md describes the format.

The positions come from the named poses of joints.json, which are the
positions of the PLC. Where the PLC gives none (how far a lift goes down
to take a puck, how far a belt runs), this script measures it on the part
files, with the joint rule of docs/factory_model/joints.md. Durations are
plausible, not measured. Plain Python: no Blender, no numpy.

    uv run python assets/factory_24v/timelines/make_demo.py \
        [--parts-dir factory_models/factory_24v/parts] [--joints assets/factory_24v/joints.json]
"""

import argparse
import json
import math
import struct
from collections.abc import Callable
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
TIMELINES_DIR = Path(__file__).resolve().parent
PARTS_DIR = REPO_ROOT / "factory_models" / "factory_24v" / "parts"
JOINTS_FILE = REPO_ROOT / "assets" / "factory_24v" / "joints.json"

Matrix = list[list[float]]
Vector = tuple[float, float, float]

AXES: dict[str, Vector] = {
    "+X": (1.0, 0.0, 0.0),
    "-X": (-1.0, 0.0, 0.0),
    "+Y": (0.0, 1.0, 0.0),
    "-Y": (0.0, -1.0, 0.0),
    "+Z": (0.0, 0.0, 1.0),
    "-Z": (0.0, 0.0, -1.0),
}

# The order of the demo: the container of this slot, and its puck.
SLOT = "A1"
# Height of a puck with its lid (docs/factory_model/parts/workpieces.md).
PUCK_HEIGHT_MM = 14.0
PUCK_RADIUS_MM = 13.0
# Air between the fork and the underside of a container when the fork goes in or out below it.
# The rack leaves little more: the puck of the row below ends 12 mm under the container.
FORK_AIR_MM = 3.0
# How far the fork lifts a container off its supports, and lowers it onto the belt.
FORK_LIFT_MM = 6.0
# How far the fork comes back with a container on it. Further in, the container cuts into the post
# of the arm (HBWCraneArmStructure, ends at x -299); further out, it does not clear the conveyor.
FORK_LOADED_MM = 33.0
# Middle of the container at the end of the belt, x in mm: there it touches the stop
# (HBWConveyorStructure, x -125.8).
BELT_END_X_MM = -141.0
# Lift of the gripper while it turns and extends. The puck must clear the rim of the container on
# the belt (lift 8.7); above lift 3 the arm cuts into the head of the tower (animation.md, known limits).
VGR_TRAVEL_MM = 5.0
# Middle of the well of the oven tray, x and z in mm with the feeder in the oven. Measured on
# MPOOvenTray: the floor is free for x 32.5 .. 61 and z -202 .. -173, the puck needs 26.
TRAY_WELL_MM = (46.9, -187.7)
# Middle of the puck on the turntable, x in mm: 3.7 mm short of the end of the crane, where a wall
# of the turntable begins (MPOFeederRotor, x 250.5).
TABLE_X_MM = 236.9
# From the turntable to the belt the puck passes below the slanted roof (MPOConveyorRoof), over
# the lip of the turntable (x 309) and a short ramp (x 318 .. 331): x and height of its underside.
# A real puck tips over the lip. The timeline cannot tilt it, so at the lip it cuts 3 mm into
# lip and roof; this way shares that evenly.
EJECT_WAY_MM = ((309.0, 93.0), (322.6, 90.0), (344.2, 81.6))
# Middle of a puck in a bin of the sorting line, x in mm: between the back wall of the bin (x 249)
# and the foot of the chute.
BIN_X_MM = 262.3
# The plates of the belts that are flat on top; those at the rollers stand higher.
MPO_BELT_PLATE, SLD_BELT_PLATE = "MPOTrailnode.005", "SLDTrailnode.010"


def multiply(a: Matrix, b: Matrix) -> Matrix:
    return [
        [sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)
    ]


def transform(m: Matrix, p: Vector) -> Vector:
    x, y, z = p
    return (
        m[0][0] * x + m[0][1] * y + m[0][2] * z + m[0][3],
        m[1][0] * x + m[1][1] * y + m[1][2] * z + m[1][3],
        m[2][0] * x + m[2][1] * y + m[2][2] * z + m[2][3],
    )


def compose(
    translation: Vector, rotation: tuple[float, float, float, float], scale: Vector
) -> Matrix:
    x, y, z, w = rotation
    sx, sy, sz = scale
    r = [
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ]
    return [
        [r[0][0] * sx, r[0][1] * sy, r[0][2] * sz, translation[0]],
        [r[1][0] * sx, r[1][1] * sy, r[1][2] * sz, translation[1]],
        [r[2][0] * sx, r[2][1] * sy, r[2][2] * sz, translation[2]],
        [0.0, 0.0, 0.0, 1.0],
    ]


def inverse_rigid(m: Matrix) -> Matrix:
    """Inverse of a rotation and a translation; the joint nodes carry no scale."""
    r = [[m[j][i] for j in range(3)] for i in range(3)]
    t = [-sum(r[i][k] * m[k][3] for k in range(3)) for i in range(3)]
    return [r[0] + [t[0]], r[1] + [t[1]], r[2] + [t[2]], [0.0, 0.0, 0.0, 1.0]]


def joint_motion(joint: dict, value: float) -> Matrix:
    """The motion of a joint node in its own frame, on top of its exported transform."""
    delta = value - joint["rest"]
    ax, ay, az = AXES[joint["axis_gltf"]]
    if joint["kind"] == "prismatic":
        metres = delta / 1000.0
        return compose(
            (ax * metres, ay * metres, az * metres),
            (0.0, 0.0, 0.0, 1.0),
            (1.0, 1.0, 1.0),
        )
    half = math.radians(delta) / 2
    s = math.sin(half)
    return compose(
        (0.0, 0.0, 0.0), (ax * s, ay * s, az * s, math.cos(half)), (1.0, 1.0, 1.0)
    )


def read_glb(path: Path) -> tuple[dict, bytes]:
    data = path.read_bytes()
    length = struct.unpack("<I", data[12:16])[0]
    return json.loads(data[20 : 20 + length]), data


class Model:
    """The node tree of all part files, to find where things are at given joint values."""

    def __init__(self, parts_dir: Path, joints: list[dict]) -> None:
        self.joints = {joint["node"]: joint for joint in joints}
        self.local: dict[str, Matrix] = {}
        self.parent: dict[str, str | None] = {}
        self.children: dict[str, list[str]] = {}
        # Corners of the box of each mesh node, in the frame of the node.
        self.corners: dict[str, list[Vector]] = {}
        # Where the triangles of each mesh node are, read only when asked for.
        self.meshes: dict[str, tuple[Path, list[dict]]] = {}
        for path in sorted(parts_dir.glob("*.glb")):
            gltf, _ = read_glb(path)
            nodes = gltf["nodes"]
            names = [
                node.get("name", f"{path.stem}#{i}") for i, node in enumerate(nodes)
            ]
            for i, node in enumerate(nodes):
                name = names[i]
                if "matrix" in node:
                    m = node["matrix"]
                    self.local[name] = [
                        [m[c * 4 + r] for c in range(4)] for r in range(4)
                    ]
                else:
                    self.local[name] = compose(
                        tuple(node.get("translation", (0.0, 0.0, 0.0))),
                        tuple(node.get("rotation", (0.0, 0.0, 0.0, 1.0))),
                        tuple(node.get("scale", (1.0, 1.0, 1.0))),
                    )
                self.children[name] = [names[c] for c in node.get("children", [])]
                self.parent.setdefault(name, None)
                for c in node.get("children", []):
                    self.parent[names[c]] = name
                if "mesh" in node:
                    corners = []
                    for primitive in gltf["meshes"][node["mesh"]]["primitives"]:
                        accessor = gltf["accessors"][
                            primitive["attributes"]["POSITION"]
                        ]
                        low, high = accessor["min"], accessor["max"]
                        corners += [
                            (x, y, z)
                            for x in (low[0], high[0])
                            for y in (low[1], high[1])
                            for z in (low[2], high[2])
                        ]
                    self.corners[name] = corners
                    self.meshes[name] = (
                        path,
                        gltf["meshes"][node["mesh"]]["primitives"],
                    )

    def world(self, name: str, values: dict[str, float]) -> Matrix:
        local = self.local[name]
        if name in self.joints and name in values:
            local = multiply(local, joint_motion(self.joints[name], values[name]))
        parent = self.parent[name]
        return local if parent is None else multiply(self.world(parent, values), local)

    def point(
        self, name: str, values: dict[str, float], offset: Vector = (0.0, 0.0, 0.0)
    ) -> Vector:
        return transform(self.world(name, values), offset)

    def box(self, name: str, values: dict[str, float]) -> tuple[Vector, Vector]:
        """World box of the meshes of name and of everything below it."""
        points: list[Vector] = []
        stack = [name]
        while stack:
            node = stack.pop()
            stack += self.children[node]
            if node in self.corners:
                m = self.world(node, values)
                points += [transform(m, corner) for corner in self.corners[node]]
        low = tuple(min(p[i] for p in points) for i in range(3))
        high = tuple(max(p[i] for p in points) for i in range(3))
        return low, high  # type: ignore[return-value]

    def subtree(self, name: str) -> list[str]:
        found, stack = [], [name]
        while stack:
            node = stack.pop()
            found.append(node)
            stack += self.children[node]
        return found

    def triangles(self, name: str) -> list[tuple[Vector, Vector, Vector]]:
        """The triangles of one mesh node, in the frame of the node."""
        path, primitives = self.meshes[name]
        gltf, data = read_glb(path)
        if "EXT_meshopt_compression" in gltf.get("extensionsUsed", []):
            raise ValueError(
                f"{path} is a web-weight part (meshopt); give the parts of build.py"
            )
        json_length = struct.unpack("<I", data[12:16])[0]
        binary = data[20 + json_length + 8 :]

        def read(accessor_index: int, width: int) -> list[tuple]:
            accessor = gltf["accessors"][accessor_index]
            view = gltf["bufferViews"][accessor["bufferView"]]
            start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
            code, size = {
                5126: ("f", 4),
                5125: ("I", 4),
                5123: ("H", 2),
                5121: ("B", 1),
            }[accessor["componentType"]]
            stride = view.get("byteStride", size * width)
            return [
                struct.unpack_from("<" + code * width, binary, start + i * stride)
                for i in range(accessor["count"])
            ]

        found = []
        for primitive in primitives:
            positions = read(primitive["attributes"]["POSITION"], 3)
            if "indices" in primitive:
                indices = [i[0] for i in read(primitive["indices"], 1)]
            else:
                indices = list(range(len(positions)))
            for i in range(0, len(indices) - 2, 3):
                found.append(tuple(positions[indices[i + k]] for k in range(3)))
        return found  # type: ignore[return-value]

    def top(
        self, names: list[str], values: dict[str, float], x: float, z: float
    ) -> float:
        """Height of the highest face of the meshes below names straight above or below (x, z), in metres."""
        return self.highest(names, values, [(x, z)])

    def highest(
        self,
        names: list[str],
        values: dict[str, float],
        spots: list[tuple[float, float]],
    ) -> float:
        """The same for several points (x, z): the highest of all."""
        best = -math.inf
        for node in (node for name in names for node in self.subtree(name)):
            if node not in self.meshes:
                continue
            low, high = self.box(node, values)
            under = [
                (x, z)
                for x, z in spots
                if low[0] <= x <= high[0] and low[2] <= z <= high[2]
            ]
            if not under or high[1] <= best:
                continue
            m = self.world(node, values)
            for triangle in self.triangles(node):
                (ax, ay, az), (bx, by, bz), (cx, cy, cz) = (
                    transform(m, p) for p in triangle
                )
                det = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz)
                if abs(det) < 1e-15 or max(ay, by, cy) <= best:
                    continue
                for x, z in under:
                    u = ((bz - cz) * (x - cx) + (cx - bx) * (z - cz)) / det
                    v = ((cz - az) * (x - cx) + (ax - cx) * (z - cz)) / det
                    if u >= 0 and v >= 0 and u + v <= 1:
                        best = max(best, u * ay + v * by + (1 - u - v) * cy)
        if best == -math.inf:
            raise ValueError(f"no face of {names} above or below {spots[0]}")
        return best


def stand(
    model: Model, names: list[str], values: dict[str, float], x: float, z: float
) -> float:
    """Height of the underside of an upright puck that stands at (x, z) on the parts names, in metres."""
    # The lower edge of the puck is rounded by 0.8 mm.
    radii = (0.5 * PUCK_RADIUS_MM / 1000, (PUCK_RADIUS_MM - 0.8) / 1000)
    turns = [math.radians(15 * i) for i in range(24)]
    ring = [(x + r * math.cos(a), z + r * math.sin(a)) for r in radii for a in turns]
    return model.highest(names, values, [(x, z), *ring])


def gripper_over(
    model: Model, x: float, z: float, near: dict[str, float]
) -> dict[str, float]:
    """vgr_rotate and vgr_extend that put the cup over (x, z), in metres; near: the pose of the PLC there.

    The poses are within 10 mm of the seats of the model. A puck that is taken or set down that
    far off would stand in a wall, so the gripper goes to the seat itself.
    """
    pose = {"vgr_rotate": near["vgr_rotate"], "vgr_extend": near["vgr_extend"]}
    for _ in range(4):
        here = model.point("VGRVaccum", pose)
        turned = model.point(
            "VGRVaccum", dict(pose, vgr_rotate=pose["vgr_rotate"] + 0.1)
        )
        out = model.point("VGRVaccum", dict(pose, vgr_extend=pose["vgr_extend"] + 0.1))
        (a, c), (b, d) = ((q[0] - here[0], q[2] - here[2]) for q in (turned, out))
        dx, dz = x - here[0], z - here[2]
        det = a * d - b * c
        pose["vgr_rotate"] += 0.1 * (dx * d - b * dz) / det
        pose["vgr_extend"] += 0.1 * (a * dz - c * dx) / det
    return pose


def belt_direction(model: Model, belt: str) -> Vector:
    """Where the top of a belt goes when its roller turns forward: the roller axis crossed with up."""
    joint = model.joints[belt]
    m = model.world(belt, {})
    ax, _, az = (
        sum(m[i][k] * AXES[joint["axis_gltf"]][k] for k in range(3)) for i in range(3)
    )
    # (ax, ay, az) x (0, 1, 0)
    return (-az, 0.0, ax)


class Timeline:
    """Keys of every joint, written by moves that start where the joint is."""

    def __init__(self, joints: list[dict]) -> None:
        self.joints = {joint["name"]: joint for joint in joints}
        self.value = {name: joint["rest"] for name, joint in self.joints.items()}
        self.tracks: dict[str, list[list]] = {}
        self.attach: list[list] = []
        # The station that does each hand-over; retime() moves the event with the clock of that station.
        self.attach_station: list[str] = []
        # Named moments of the cycle, for a script that fits the timeline to a recording.
        self.marks: dict[str, float] = {}
        self.end = 0.0

    def mark(self, name: str, time: float) -> None:
        self.marks[name] = round(time, 3)

    def move(
        self,
        start: float,
        duration: float,
        targets: dict[str, float],
        ease: bool = True,
    ) -> float:
        """Move the joints of targets from where they are to there, all in the same time; returns the end."""
        # Keys are written to the millisecond, so times are compared there too.
        start = round(start, 3)
        end = round(start + duration, 3)
        for name, target in targets.items():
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
            track.append([end, round(target, 3)] + (["ease"] if ease else []))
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
        self.end = max(key[0] for track in self.tracks.values() for key in track)

    def to_json(self, name: str, note: str) -> dict:
        return {
            "name": name,
            "note": note,
            "duration": round(self.end + 2.0, 3),
            "tracks": self.tracks,
            "attach": sorted(self.attach, key=lambda event: event[0]),
        }


def clamp_lift(timeline: Timeline, joint: str, wanted: float, what: str) -> float:
    """wanted inside the range of joint; says so when the model cannot reach it."""
    low, high = timeline.joints[joint]["range"]
    if low <= wanted <= high:
        return wanted
    reached = min(max(wanted, low), high)
    print(
        f"warning: {what}: {joint} would need {wanted:.1f}, the range ends at {reached:.1f}"
    )
    return reached


def aim(model: Model, target: Vector) -> dict[str, float]:
    """Pan and tilt that point the optical axis of the station's camera at target (metres)."""
    pose = {"pan": 0.0, "tilt": 0.0}
    # The optical centre moves a little with the joints, so a second pass corrects the first.
    for _ in range(3):
        o = model.point("optical_centre", pose)
        dx, dy, dz = (target[i] - o[i] for i in range(3))
        length = math.sqrt(dx * dx + dy * dy + dz * dz)
        # At pan 0 and tilt 0 the camera looks along +Z of the model; positive pan turns it towards -X.
        pose = {
            "pan": math.degrees(math.atan2(-dx, dz)),
            "tilt": math.degrees(math.asin(dy / length)),
        }
    return {name: round(value, 1) for name, value in pose.items()}


def demo(
    model: Model,
    joints: dict,
    slot: str = SLOT,
    bake_s: float = 4.0,
    saw_s: float = 2.0,
    belt_mm_s: float = 40.0,
) -> Timeline:
    """One order with the puck of slot. bake_s, saw_s: how long the oven and the saw hold the puck."""
    poses = joints["poses"]
    timeline = Timeline(joints["joints"])
    move = timeline.move
    mark = timeline.mark
    container, puck = (
        f"container_{slot}",
        next(
            name
            for name in model.children[f"container_{slot}"]
            if name.startswith("workpiece_")
        ),
    )
    # The sorting line pushes each colour into its own bin.
    colour = puck.rsplit("_", 1)[1]
    mm = 1000.0
    # The factory waits for an order with the gripper parked.
    park = poses["VGR"]["park"]
    timeline.value.update(park)

    def look(start: float, point: Vector, duration: float = 1.5) -> float:
        return move(start, duration, aim(model, point))

    def cup_lift(cup: str, joint: str, height: float, what: str) -> float:
        """The lift at which the underside of a suction cup is at height (metres)."""
        rest = model.joints[joint]["rest"]
        return clamp_lift(
            timeline, joint, rest + (model.box(cup, {})[0][1] - height) * mm, what
        )

    def vgr_lift_for(height: float, what: str) -> float:
        return cup_lift("VGRVaccum", "vgr_lift", height, what)

    def vgr_turn(start: float, duration: float, goal: dict[str, float]) -> float:
        """Only with the gripper up: turn and extend to goal."""
        return move(
            start, duration, {name: goal[name] for name in ("vgr_rotate", "vgr_extend")}
        )

    def vgr_home(start: float) -> float:
        end = vgr_turn(start, 3.0, park)
        return move(end, 1.5, {"vgr_lift": park["vgr_lift"]})

    # --- HBW: the container out of its slot and onto the conveyor ---------------------
    in_slot = dict(poses["HBW"][f"slot_{slot}"])
    conveyor = dict(poses["HBW"]["conveyor"])
    centre = model.point(container, {})
    underside = centre[1]
    # The container must stand in the middle of the belt, or it cuts into a guide rail. The crane
    # cannot go that far at the belt, so the fork takes the container off its own middle.
    cables = [model.box(f"HBWConveyorCable{side}", {}) for side in ("Left", "Right")]
    belt_z = sum(low[2] + high[2] for low, high in cables) / 4
    conveyor["hbw_travel"] = 0.0
    in_slot["hbw_travel"] = (belt_z - centre[2]) * mm
    fork_out = dict(in_slot, hbw_fork=76.0)
    fork_top = model.top(["hbw_fork"], fork_out, centre[0], centre[2])
    # The lift counts down: more lift is lower. At lift_touch the fork touches the container.
    wanted = in_slot["hbw_lift"] + (fork_top - underside) * mm
    lift_touch = clamp_lift(
        timeline, "hbw_lift", wanted, "HBW fork below the container"
    )
    # In row C the lift ends before the fork is below the container; the fork then sits this deep in it.
    fork_sunk = wanted - lift_touch
    lift_under = min(lift_touch + FORK_AIR_MM, timeline.joints["hbw_lift"]["range"][1])
    lift_carry = lift_touch - FORK_LIFT_MM
    t = look(0.0, centre)
    mark("hbw_start", 0.5)
    t = move(0.5, 4.0, {"hbw_travel": in_slot["hbw_travel"], "hbw_lift": lift_under})
    t = move(t, 2.0, {"hbw_fork": 76.0})
    t = move(t, 0.3, {"hbw_lift": lift_touch})
    timeline.hand_over(t, container, "hbw_fork", station="HBW")
    t = move(t, 0.7, {"hbw_lift": lift_carry})
    mark("container_out", t)
    t = move(t, 2.0, {"hbw_fork": FORK_LOADED_MM})

    # The container stands on the rims of the wheels, which are a little higher than the cables.
    belt_top = model.box("HBWConveyorAxeWheelStartLeft", {})[1][1]
    lift_place = lift_touch + (underside - belt_top) * mm
    lift_over = lift_place - FORK_LIFT_MM
    drop = (centre[0], belt_top, belt_z)
    t = look(t, drop)
    t = move(
        t - 1.5, 4.0, {"hbw_travel": conveyor["hbw_travel"], "hbw_lift": lift_over}
    )
    t = move(t, 2.0, {"hbw_fork": 76.0})
    t = move(t, 0.7, {"hbw_lift": lift_place})
    timeline.hand_over(t, container, "hbw_belt", station="HBW")
    t = move(t, 0.8, {"hbw_lift": lift_place + fork_sunk + FORK_AIR_MM})
    t = move(t, 2.0, {"hbw_fork": 0.0})
    hbw_free = t

    # --- Conveyor of the HBW: the container to the gripper ----------------------------
    at_gripper = (BELT_END_X_MM / mm, belt_top, belt_z)
    distance = (at_gripper[0] - drop[0]) * belt_direction(model, "hbw_belt")[0]
    belt_turn = distance * mm / model.joints["hbw_belt"]["belt_mm_per_deg"]
    t = move(t, distance * mm / 30.0, {"hbw_belt": belt_turn}, ease=False)
    vgr_at_hbw = gripper_over(model, at_gripper[0], at_gripper[2], poses["VGR"]["hbw"])
    t = look(t - 2.0, at_gripper)
    belt_done = t
    mark("container_at_gripper", belt_done)

    # --- VGR: the puck out of the container ---------------------------------------------
    # The gripper is over the end of the belt before the container comes, and waits there.
    mark("vgr_start", belt_done - 8.0)
    t = move(belt_done - 8.0, 1.5, {"vgr_lift": VGR_TRAVEL_MM})
    t = vgr_turn(t, 4.5, vgr_at_hbw)
    mark("vgr_ready", t)
    mark("vgr_lowers", belt_done)
    puck_top = belt_top + (model.point(puck, {})[1] - underside) + PUCK_HEIGHT_MM / mm
    lift_take = vgr_lift_for(puck_top, "VGR takes the puck from the container")
    t = move(belt_done, 1.5, {"vgr_lift": lift_take})
    timeline.hand_over(t, puck, "vgr_extend", station="VGR")
    mark("puck_taken", t)
    t = move(t, 1.5, {"vgr_lift": VGR_TRAVEL_MM})
    vgr_loaded = t
    mark("container_leaves", vgr_loaded)

    # The empty container goes back to its slot, while the puck goes on.
    t = move(vgr_loaded, distance * mm / 30.0, {"hbw_belt": 0.0}, ease=False)
    # The fork goes in below the container only when that has stopped.
    t = move(max(t, hbw_free), 2.0, {"hbw_fork": 76.0})
    t = move(t, 0.3, {"hbw_lift": lift_place})
    timeline.hand_over(t, container, "hbw_fork", station="HBW")
    t = move(t, 0.7, {"hbw_lift": lift_over})
    t = move(t, 2.0, {"hbw_fork": FORK_LOADED_MM})
    t = move(t, 4.0, {"hbw_travel": in_slot["hbw_travel"], "hbw_lift": lift_carry})
    t = move(t, 2.0, {"hbw_fork": 76.0})
    t = move(t, 0.7, {"hbw_lift": lift_touch})
    timeline.hand_over(t, container, "WORKPIECES", station="HBW")
    mark("container_back", t)
    t = move(t, 0.3, {"hbw_lift": lift_under})
    t = move(t, 2.0, {"hbw_fork": 0.0})
    t = move(
        t,
        4.0,
        {
            "hbw_travel": poses["HBW"]["park"]["hbw_travel"],
            "hbw_lift": poses["HBW"]["park"]["hbw_lift"],
        },
    )
    mark("hbw_parked", t)

    # --- VGR: the puck into the oven ---------------------------------------------------
    # The feeder comes out as far as its well is below the crane that takes the puck later.
    at_oven = poses["MPO"]["gripper_at_oven"]
    crane = model.point("MPOVacuumGripper", at_oven)
    feeder_out = crane[2] * mm - TRAY_WELL_MM[1]
    door_open = poses["MPO"]["oven_open"]["mpo_oven_door"]
    tray = {"mpo_oven_feeder": feeder_out}
    well = (TRAY_WELL_MM[0] / mm, crane[2])
    tray_top = stand(model, ["MPOOvenTray"], tray, *well)
    vgr_at_mpo = gripper_over(model, *well, poses["VGR"]["mpo"])
    # The puck is between the guide rails of the belt: first out over the stop, then the turn. At
    # the oven the arm goes in straight, beside the crane.
    t = move(vgr_loaded, 1.5, {"vgr_extend": 0.0})
    t = move(t, 2.5, {"vgr_rotate": vgr_at_mpo["vgr_rotate"]})
    over_tray = t = move(t, 2.0, {"vgr_extend": vgr_at_mpo["vgr_extend"]})
    mark("oven_opens", t - 3.0)
    move(t - 3.0, 1.0, {"mpo_oven_door": door_open})
    move(t - 2.0, 1.5, tray)
    t = look(t - 2.0, (well[0], tray_top, well[1]))
    puck_on_tray = tray_top + PUCK_HEIGHT_MM / mm
    t = move(
        max(t, over_tray),
        1.5,
        {"vgr_lift": vgr_lift_for(puck_on_tray, "VGR sets the puck on the feeder")},
    )
    timeline.hand_over(t, puck, "mpo_oven_feeder", station="VGR")
    mark("puck_in_oven", t)
    t = move(t, 1.0, {"vgr_lift": VGR_TRAVEL_MM})
    # Out straight before the turn: in a recording the gripper turns late, and the crane of the
    # oven comes to where the arm would still be.
    back = move(t, 1.5, {"vgr_extend": park["vgr_extend"]})
    mark("vgr_parked_1", vgr_home(back))

    # --- Oven ------------------------------------------------------------------------------
    t = move(t, 2.0, {"mpo_oven_feeder": 0.0})
    t = move(t, 1.0, {"mpo_oven_door": 0.0})
    t += bake_s
    t = move(t, 1.0, {"mpo_oven_door": door_open})
    t = move(t, 2.0, tray)
    baked = t

    # --- Crane of the MPO: from the feeder to the turntable ----------------------------
    move(baked - 4.0, 3.0, at_oven)
    lower_take = cup_lift(
        "MPOVacuumGripper", "mpo_crane_lower", puck_on_tray, "MPO crane takes the puck"
    )
    t = move(baked, 1.0, {"mpo_crane_lower": lower_take})
    timeline.hand_over(t, puck, "mpo_crane_lower", station="MPO")
    t = move(t, 1.0, {"mpo_crane_lower": 0.0})
    move(move(t, 2.0, {"mpo_oven_feeder": 0.0}), 1.0, {"mpo_oven_door": 0.0})
    t = move(
        t,
        3.0,
        {
            "mpo_crane_travel": at_oven["mpo_crane_travel"]
            + TABLE_X_MM
            - TRAY_WELL_MM[0]
        },
    )
    on_table = (TABLE_X_MM / mm, well[1])
    table_top = stand(model, ["mpo_turntable"], {}, *on_table)
    t = look(t - 2.0, (on_table[0], table_top, on_table[1]))
    lower_put = cup_lift(
        "MPOVacuumGripper",
        "mpo_crane_lower",
        table_top + PUCK_HEIGHT_MM / mm,
        "MPO crane sets the puck on the turntable",
    )
    t = move(t, 1.0, {"mpo_crane_lower": lower_put})
    timeline.hand_over(t, puck, "mpo_turntable", station="MPO")
    t = move(t, 1.0, {"mpo_crane_lower": 0.0})
    move(t, 2.0, {"mpo_crane_travel": model.joints["mpo_crane_travel"]["rest"]})

    # --- Turntable and saw -----------------------------------------------------------------
    t = move(t, 2.0, poses["MPO"]["turntable_at_saw"])
    # The saw runs up, turns at 2.5 turns per second, and runs down.
    turns = 1.0 + 2.5 * saw_s
    t = move(t, 0.5, {"mpo_saw": 360.0}, ease=False)
    t = move(t, saw_s, {"mpo_saw": 360.0 * turns}, ease=False)
    t = move(t, 0.5, {"mpo_saw": 360.0 * (turns + 0.5)}, ease=False)
    t = move(t, 2.0, poses["MPO"]["turntable_at_conveyor"])

    # --- Conveyor of the MPO, sorting line ---------------------------------------------
    axis = model.point("mpo_turntable", {})
    quarter = math.radians(poses["MPO"]["turntable_at_conveyor"]["mpo_turntable"])
    rx, rz = on_table[0] - axis[0], on_table[1] - axis[2]
    puck_x = axis[0] + rx * math.cos(quarter) + rz * math.sin(quarter)
    puck_z = axis[2] - rx * math.sin(quarter) + rz * math.cos(quarter)
    links = model.box("MPOTrailnodeLinks", {})
    belt_x, mpo_top = (
        (links[0][0] + links[1][0]) / 2,
        model.box(MPO_BELT_PLATE, {})[1][1],
    )
    # The ejector pushes the puck to the lip of the turntable and follows it over the lip.
    timeline.hand_over(t, puck, "mpo_eject", station="MPO")
    mark("mpo_eject", t)
    (lip_x, _), over_lip, ramp_end = EJECT_WAY_MM
    to_lip = lip_x - puck_x * mm
    t = move(t, 0.4, {"mpo_eject": to_lip})
    slide_s = 0.3
    timeline.hand_over(
        t, puck, "MPO", (*over_lip, puck_z * mm), slide=slide_s, station="MPO"
    )
    pushed = t
    for part in (1 / 3, 2 / 3, 1.0):
        # The puck gains speed as it slides (animation.md); the ejector must not overtake it.
        pushed = move(
            pushed,
            slide_s / 3,
            {"mpo_eject": to_lip + (over_lip[0] - lip_x) * part**2},
            ease=False,
        )
    t = round(t + slide_s, 3)
    timeline.hand_over(
        t, puck, "MPO", (*ramp_end, puck_z * mm), slide=slide_s, station="MPO"
    )
    pushed = move(pushed, 0.2, poses["MPO"]["eject_out"])
    move(pushed, 0.6, poses["MPO"]["eject_in"])
    t = round(t + slide_s, 3)
    timeline.hand_over(
        t,
        puck,
        "mpo_belt",
        (belt_x * mm, mpo_top * mm, puck_z * mm),
        slide=0.15,
        station="MPO",
    )
    t = look(t - 0.8, (belt_x, mpo_top, puck_z))
    sld_links = model.box("SLDTrailnodeLinks", {})
    # The hand-over between the two belts, where the links of the sorting line begin.
    handover_z = sld_links[0][2] + PUCK_HEIGHT_MM / mm
    step = (handover_z - puck_z) * belt_direction(model, "mpo_belt")[2]
    t = move(
        t,
        step * mm / belt_mm_s,
        {"mpo_belt": step * mm / model.joints["mpo_belt"]["belt_mm_per_deg"]},
        ease=False,
    )
    timeline.hand_over(t, puck, "sld_belt", station="SLD")
    mark("on_sld_belt", t)
    ejector = model.box(f"sld_eject_{colour}", {})
    eject_z = (ejector[0][2] + ejector[1][2]) / 2
    step = (eject_z - handover_z) * belt_direction(model, "sld_belt")[2]
    look(t, (belt_x, model.box(SLD_BELT_PLATE, {})[1][1], eject_z), 3.0)
    t = move(
        t,
        step * mm / belt_mm_s,
        {"sld_belt": step * mm / model.joints["sld_belt"]["belt_mm_per_deg"]},
        ease=False,
    )

    # The ejector of the colour pushes the puck off the belt to the edge of the chute. The chute
    # falls evenly from there to the bin, so the puck slides down it in a straight line.
    timeline.hand_over(t, puck, f"sld_eject_{colour}", station="SLD")
    mark("sld_eject", t)
    t = move(t, 0.6, poses["SLD"][f"eject_{colour}"])
    bin_x = BIN_X_MM / mm
    bin_floor = stand(model, ["SLDSortingRamp"], {}, bin_x, eject_z)
    timeline.hand_over(
        t,
        puck,
        "SLD",
        (BIN_X_MM, bin_floor * mm, eject_z * mm),
        slide=0.9,
        station="SLD",
    )
    mark("puck_in_bin", t + 0.9)
    move(t, 0.6, poses["SLD"]["ejectors_in"])
    t = look(t, (bin_x, bin_floor, eject_z))

    # --- VGR: from the bin to the NFC reader and the delivery station --------------------
    vgr_at_bin = gripper_over(model, bin_x, eject_z, poses["VGR"][f"sld_{colour}"])
    mark("vgr_to_bin", t)
    t = move(t, 1.5, {"vgr_lift": VGR_TRAVEL_MM})
    t = vgr_turn(t, 1.5, vgr_at_bin)
    lift_take = vgr_lift_for(
        bin_floor + PUCK_HEIGHT_MM / mm, f"VGR takes the puck from the {colour} bin"
    )
    t = move(t, 1.5, {"vgr_lift": lift_take})
    timeline.hand_over(t, puck, "vgr_extend", station="VGR")
    mark("puck_from_bin", t)
    t = move(t, 1.5, {"vgr_lift": VGR_TRAVEL_MM})
    # The factory writes the order onto the tag of the puck: the gripper holds it over the reader,
    # as low as the plugs and wires there let it.
    vgr_at_nfc = poses["VGR"]["nfc"]
    t = vgr_turn(t, 3.0, vgr_at_nfc)
    cup = model.point("VGRVaccum", vgr_at_nfc)
    reader_top = stand(
        model,
        [name for name in ("DPS", "CABLES") if name in model.children],
        {},
        cup[0],
        cup[2],
    )
    lift_nfc = vgr_lift_for(
        reader_top + PUCK_HEIGHT_MM / mm, "VGR holds the puck over the NFC reader"
    )
    t = move(t, 1.5, {"vgr_lift": lift_nfc})
    mark("puck_at_nfc", t)
    t = move(t + 1.5, 1.5, {"vgr_lift": VGR_TRAVEL_MM})
    # The pose of the PLC sets the puck against the light barrier of the output; it goes in the middle.
    gate = [
        model.box(name, {})
        for name in ("DPSLightBarriersLED.001", "DPSPhotoTransistor.001")
    ]
    cup = model.point("VGRVaccum", poses["VGR"]["dps_out"])
    out = ((gate[0][1][0] + gate[1][0][0]) / 2, cup[2])
    vgr_at_dps = gripper_over(model, *out, poses["VGR"]["dps_out"])
    t = vgr_turn(t, 4.0, vgr_at_dps)
    out_floor = stand(model, ["DPS"], {}, *out)
    t = look(t - 2.0, (out[0], out_floor, out[1]))
    lift_put = vgr_lift_for(
        out_floor + PUCK_HEIGHT_MM / mm,
        "VGR sets the puck down at the delivery station",
    )
    t = move(t + 0.5, 1.5, {"vgr_lift": lift_put})
    timeline.hand_over(t, puck, "DPS", station="VGR")
    mark("puck_delivered", t)
    t = move(t, 1.5, {"vgr_lift": VGR_TRAVEL_MM})
    mark("vgr_parked_2", vgr_home(t))
    move(t + 1.0, 2.0, poses["SSC"]["default"])
    return timeline


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--parts-dir",
        type=Path,
        default=PARTS_DIR,
        help="part files with the joint nodes",
    )
    parser.add_argument(
        "--joints", type=Path, default=JOINTS_FILE, help="joints.json of the same build"
    )
    parser.add_argument("--out", type=Path, default=TIMELINES_DIR / "demo.json")
    args = parser.parse_args()
    joints = json.loads(args.joints.read_text())
    model = Model(args.parts_dir, joints["joints"])
    timeline = demo(model, joints)
    note = (
        "One order cycle, made by make_demo.py from the named poses of joints.json. "
        "Durations are plausible, not measured."
    )
    args.out.write_text(json.dumps(timeline.to_json("demo", note), indent=1) + "\n")
    print(
        f"{args.out}: {timeline.end:.1f} s, {len(timeline.tracks)} joints, {len(timeline.attach)} hand-overs"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
