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
# Air left between a tool and what it is about to take, so that it is seen to close in.
APPROACH_MM = 8.0
# How far the fork lifts a container off its supports, and lowers it onto the belt.
FORK_LIFT_MM = 6.0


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
        best = -math.inf
        for name in names:
            for node in self.subtree(name):
                if node not in self.meshes:
                    continue
                m = self.world(node, values)
                low, high = self.box(node, values)
                if not (low[0] <= x <= high[0] and low[2] <= z <= high[2]):
                    continue
                for triangle in self.triangles(node):
                    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = (
                        transform(m, p) for p in triangle
                    )
                    det = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz)
                    if abs(det) < 1e-15:
                        continue
                    u = ((bz - cz) * (x - cx) + (cx - bx) * (z - cz)) / det
                    v = ((cz - az) * (x - cx) + (ax - cx) * (z - cz)) / det
                    if u < 0 or v < 0 or u + v > 1:
                        continue
                    best = max(best, u * ay + v * by + (1 - u - v) * cy)
        if best == -math.inf:
            raise ValueError(f"no face of {names} above ({x:.4f}, {z:.4f})")
        return best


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
        self.end = 0.0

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
        self, time: float, node: str, parent: str, at_mm: Vector | None = None
    ) -> None:
        self.attach.append(
            [round(time, 3), node, parent]
            + ([[round(c, 1) for c in at_mm]] if at_mm else [])
        )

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


def demo(model: Model, joints: dict) -> Timeline:
    poses = joints["poses"]
    timeline = Timeline(joints["joints"])
    move = timeline.move
    container, puck = (
        f"container_{SLOT}",
        next(
            name
            for name in model.children[f"container_{SLOT}"]
            if name.startswith("workpiece_")
        ),
    )
    mm = 1000.0

    def look(start: float, point: Vector, duration: float = 1.5) -> float:
        return move(start, duration, aim(model, point))

    # --- HBW: the container out of its slot and onto the conveyor ---------------------
    slot = dict(poses["HBW"][f"slot_{SLOT}"])
    underside = model.point(container, {})[1]
    centre = model.point(container, {})
    fork_out = dict(slot, hbw_fork=76.0)
    fork_top = model.top(["hbw_fork"], fork_out, centre[0], centre[2])
    # The lift counts down: more lift is lower.
    lift_under = slot["hbw_lift"] + (fork_top - underside) * mm + APPROACH_MM
    lift_carry = slot["hbw_lift"] + (fork_top - underside) * mm - FORK_LIFT_MM
    t = look(0.0, centre)
    t = move(0.5, 4.0, {"hbw_travel": slot["hbw_travel"], "hbw_lift": lift_under})
    t = move(t, 2.0, {"hbw_fork": 76.0})
    t = move(t, 1.0, {"hbw_lift": lift_carry})
    timeline.hand_over(t, container, "hbw_fork")
    t = move(t, 2.0, {"hbw_fork": 0.0})

    conveyor = dict(poses["HBW"]["conveyor"])
    carried_from = dict(slot, hbw_lift=lift_carry, hbw_fork=76.0)
    at_conveyor = dict(conveyor, hbw_fork=76.0)
    # Where the container is when the fork is out over the belt with the lift of the pose.
    drop = tuple(
        centre[i]
        + model.point("hbw_fork", at_conveyor)[i]
        - model.point("hbw_fork", carried_from)[i]
        for i in range(3)
    )
    drop = (drop[0], drop[1] - FORK_LIFT_MM / mm, drop[2])
    belt_top = model.box("HBWConveyorAxeWheelStartLeft", {})[1][1]
    # Lower the container until it stands on the belt, then a little more to free the fork.
    lift_over = conveyor["hbw_lift"] + (drop[1] - belt_top) * mm - FORK_LIFT_MM
    lift_place = lift_over + FORK_LIFT_MM
    t = look(t, drop)
    t = move(
        t - 1.5, 4.0, {"hbw_travel": conveyor["hbw_travel"], "hbw_lift": lift_over}
    )
    t = move(t, 2.0, {"hbw_fork": 76.0})
    t = move(t, 1.0, {"hbw_lift": lift_place})
    timeline.hand_over(t, container, "hbw_belt")
    t = move(t, 0.5, {"hbw_lift": lift_place + APPROACH_MM})
    t = move(t, 2.0, {"hbw_fork": 0.0})
    hbw_free = t

    # --- Conveyor of the HBW: the container to the gripper ----------------------------
    vgr_at_hbw = poses["VGR"]["hbw"]
    cup = model.point("VGRVaccum", vgr_at_hbw)
    direction = belt_direction(model, "hbw_belt")
    distance = (cup[0] - drop[0]) * direction[0] + (cup[2] - drop[2]) * direction[2]
    belt_turn = distance * mm / model.joints["hbw_belt"]["belt_mm_per_deg"]
    t = move(t, distance * mm / 30.0, {"hbw_belt": belt_turn}, ease=False)
    t = look(t - 2.0, cup)
    belt_done = t

    # --- VGR: the puck out of the container ---------------------------------------------
    t = move(
        belt_done - 6.0,
        6.0,
        {
            "vgr_rotate": vgr_at_hbw["vgr_rotate"],
            "vgr_extend": vgr_at_hbw["vgr_extend"],
        },
    )
    puck_top = belt_top + (model.point(puck, {})[1] - underside) + PUCK_HEIGHT_MM / mm
    cup_bottom = model.box("VGRVaccum", vgr_at_hbw)[0][1]
    lift_take = clamp_lift(
        timeline,
        "vgr_lift",
        vgr_at_hbw["vgr_lift"] + (cup_bottom - puck_top) * mm,
        "VGR takes the puck from the container",
    )
    t = move(belt_done, 1.5, {"vgr_lift": lift_take})
    timeline.hand_over(t, puck, "vgr_extend")
    t = move(t, 1.5, {"vgr_lift": 0.0})
    vgr_loaded = t

    # The empty container goes back to its slot, while the puck goes on.
    t = move(vgr_loaded, distance * mm / 30.0, {"hbw_belt": 0.0}, ease=False)
    t = move(max(t - 4.0, hbw_free), 4.0, {"hbw_lift": lift_place + APPROACH_MM})
    t = move(t, 2.0, {"hbw_fork": 76.0})
    t = move(t, 1.0, {"hbw_lift": lift_over})
    timeline.hand_over(t, container, "hbw_fork")
    t = move(t, 2.0, {"hbw_fork": 0.0})
    t = move(t, 4.0, {"hbw_travel": slot["hbw_travel"], "hbw_lift": lift_carry})
    t = move(t, 2.0, {"hbw_fork": 76.0})
    t = move(t, 1.0, {"hbw_lift": lift_under})
    timeline.hand_over(t, container, "WORKPIECES")
    t = move(t, 2.0, {"hbw_fork": 0.0})
    move(
        t,
        4.0,
        {
            "hbw_travel": poses["HBW"]["park"]["hbw_travel"],
            "hbw_lift": poses["HBW"]["park"]["hbw_lift"],
        },
    )

    # --- VGR: the puck into the oven ---------------------------------------------------
    vgr_at_mpo = poses["VGR"]["mpo"]
    t = move(
        vgr_loaded,
        5.0,
        {
            "vgr_rotate": vgr_at_mpo["vgr_rotate"],
            "vgr_extend": vgr_at_mpo["vgr_extend"],
        },
    )
    move(t - 2.5, 2.0, poses["MPO"]["oven_open"])
    cup = model.point("VGRVaccum", vgr_at_mpo)
    oven_open = dict(poses["MPO"]["oven_open"])
    tray_top = model.top(["MPOOvenTray"], oven_open, cup[0], cup[2])
    t = look(t - 2.0, (cup[0], tray_top, cup[2]))
    cup_bottom = model.box("VGRVaccum", vgr_at_mpo)[0][1]
    lift_drop = clamp_lift(
        timeline,
        "vgr_lift",
        vgr_at_mpo["vgr_lift"] + (cup_bottom - tray_top - PUCK_HEIGHT_MM / mm) * mm,
        "VGR sets the puck on the oven feeder",
    )
    t = move(t, 1.5, {"vgr_lift": lift_drop})
    timeline.hand_over(t, puck, "mpo_oven_feeder")
    t = move(t, 1.5, {"vgr_lift": 0.0})
    park = poses["VGR"]["park"]
    move(t, 4.0, {"vgr_rotate": park["vgr_rotate"], "vgr_extend": park["vgr_extend"]})

    # --- Oven ------------------------------------------------------------------------------
    t = move(t, 2.0, {"mpo_oven_feeder": 0.0})
    t = move(t, 1.0, {"mpo_oven_door": 0.0})
    t += 4.0  # baking
    t = move(t, 1.0, {"mpo_oven_door": oven_open["mpo_oven_door"]})
    t = move(t, 2.0, {"mpo_oven_feeder": oven_open["mpo_oven_feeder"]})
    baked = t

    # --- Crane of the MPO: from the feeder to the turntable ----------------------------
    at_oven = poses["MPO"]["gripper_at_oven"]
    move(baked - 4.0, 3.0, at_oven)
    gripper = model.box("MPOVacuumGripper", at_oven)[0][1]
    puck_on_tray = tray_top + PUCK_HEIGHT_MM / mm
    lower_take = clamp_lift(
        timeline,
        "mpo_crane_lower",
        (gripper - puck_on_tray) * mm,
        "MPO crane takes the puck",
    )
    t = move(baked, 1.0, {"mpo_crane_lower": lower_take})
    timeline.hand_over(t, puck, "mpo_crane_lower")
    t = move(t, 1.0, {"mpo_crane_lower": 0.0})
    move(t, 3.0, {"mpo_oven_feeder": 0.0, "mpo_oven_door": 0.0})
    at_turntable = poses["MPO"]["gripper_at_turntable"]
    t = move(t, 3.0, at_turntable)
    cup = model.point("MPOVacuumGripper", at_turntable)
    table_top = model.top(["mpo_turntable"], {}, cup[0], cup[2])
    t = look(t - 2.0, (cup[0], table_top, cup[2]))
    lower_put = clamp_lift(
        timeline,
        "mpo_crane_lower",
        lower_take + (puck_on_tray - table_top - PUCK_HEIGHT_MM / mm) * mm,
        "MPO crane sets the puck on the turntable",
    )
    t = move(t, 1.0, {"mpo_crane_lower": lower_put})
    timeline.hand_over(t, puck, "mpo_turntable")
    t = move(t, 1.0, {"mpo_crane_lower": 0.0})
    move(t, 2.0, {"mpo_crane_travel": model.joints["mpo_crane_travel"]["rest"]})

    # --- Turntable and saw -----------------------------------------------------------------
    t = move(t, 2.0, poses["MPO"]["turntable_at_saw"])
    t = move(t, 0.5, {"mpo_saw": 360.0}, ease=False)
    t = move(t, 2.0, {"mpo_saw": 360.0 * 6}, ease=False)
    t = move(t, 0.5, {"mpo_saw": 360.0 * 6.5}, ease=False)
    t = move(t, 2.0, poses["MPO"]["turntable_at_conveyor"])

    # --- Conveyor of the MPO, sorting line ---------------------------------------------
    # The ejector of the turntable pushes the puck to the edge of the turntable. From
    # there the model has no slope down to the belt, so the puck is set onto the middle
    # of the belt, abreast of where it stood.
    timeline.hand_over(t, puck, "mpo_eject")
    t = move(t, 0.6, poses["MPO"]["eject_out"])
    move(t, 0.6, poses["MPO"]["eject_in"])
    axis = model.point("mpo_turntable", {})
    quarter = math.radians(poses["MPO"]["turntable_at_conveyor"]["mpo_turntable"])
    rx, rz = cup[0] - axis[0], cup[2] - axis[2]
    puck_z = axis[2] - rx * math.sin(quarter) + rz * math.cos(quarter)
    links = model.box("MPOTrailnodeLinks", {})
    belt_x, mpo_top = (links[0][0] + links[1][0]) / 2, links[1][1]
    timeline.hand_over(t, puck, "mpo_belt", (belt_x * mm, mpo_top * mm, puck_z * mm))
    t = look(t - 1.0, (belt_x, mpo_top, puck_z))
    sld_links = model.box("SLDTrailnodeLinks", {})
    # The hand-over between the two belts, where the links of the sorting line begin.
    handover_z = sld_links[0][2] + PUCK_HEIGHT_MM / mm
    step = (handover_z - puck_z) * belt_direction(model, "mpo_belt")[2]
    t = move(
        t,
        step * mm / 40.0,
        {"mpo_belt": step * mm / model.joints["mpo_belt"]["belt_mm_per_deg"]},
        ease=False,
    )
    timeline.hand_over(t, puck, "sld_belt")
    white = model.box("sld_eject_white", {})
    eject_z = (white[0][2] + white[1][2]) / 2
    step = (eject_z - handover_z) * belt_direction(model, "sld_belt")[2]
    look(t, (belt_x, sld_links[1][1], eject_z), 3.0)
    t = move(
        t,
        step * mm / 40.0,
        {"sld_belt": step * mm / model.joints["sld_belt"]["belt_mm_per_deg"]},
        ease=False,
    )

    # The white ejector pushes it off the belt to the edge of the chute; the chute is not
    # modelled as a slope, so the puck is set into the bin, where the gripper takes it.
    timeline.hand_over(t, puck, "sld_eject_white")
    t = move(t, 0.6, poses["SLD"]["eject_white"])
    vgr_at_bin = poses["VGR"]["sld_white"]
    cup = model.point("VGRVaccum", vgr_at_bin)
    bin_floor = model.top(["SLDSortingRamp"], {}, cup[0], cup[2])
    timeline.hand_over(t + 0.3, puck, "SLD", (cup[0] * mm, bin_floor * mm, cup[2] * mm))
    move(t, 0.6, poses["SLD"]["ejectors_in"])
    t = look(t, (cup[0], bin_floor, cup[2]))

    # --- VGR: from the bin to the delivery station --------------------------------------
    t = move(
        t,
        3.0,
        {
            "vgr_rotate": vgr_at_bin["vgr_rotate"],
            "vgr_extend": vgr_at_bin["vgr_extend"],
        },
    )
    cup_bottom = model.box("VGRVaccum", vgr_at_bin)[0][1]
    lift_take = clamp_lift(
        timeline,
        "vgr_lift",
        vgr_at_bin["vgr_lift"] + (cup_bottom - bin_floor - PUCK_HEIGHT_MM / mm) * mm,
        "VGR takes the puck from the white bin",
    )
    t = move(t, 1.5, {"vgr_lift": lift_take})
    timeline.hand_over(t, puck, "vgr_extend")
    t = move(t, 1.5, {"vgr_lift": 0.0})
    vgr_at_dps = poses["VGR"]["dps_out"]
    t = move(
        t,
        4.0,
        {
            "vgr_rotate": vgr_at_dps["vgr_rotate"],
            "vgr_extend": vgr_at_dps["vgr_extend"],
        },
    )
    cup = model.point("VGRVaccum", vgr_at_dps)
    out_floor = model.top(["DPS"], {}, cup[0], cup[2])
    t = look(t - 2.0, (cup[0], out_floor, cup[2]))
    cup_bottom = model.box("VGRVaccum", vgr_at_dps)[0][1]
    lift_put = clamp_lift(
        timeline,
        "vgr_lift",
        vgr_at_dps["vgr_lift"] + (cup_bottom - out_floor - PUCK_HEIGHT_MM / mm) * mm,
        "VGR sets the puck down at the delivery station",
    )
    t = move(t, 1.5, {"vgr_lift": lift_put})
    timeline.hand_over(t, puck, "DPS")
    t = move(t, 1.5, {"vgr_lift": 0.0})
    move(t, 4.0, {"vgr_rotate": park["vgr_rotate"], "vgr_extend": park["vgr_extend"]})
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
