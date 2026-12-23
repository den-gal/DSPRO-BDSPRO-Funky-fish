"""The part files as a tree of nodes: where a node is at given joint values, and where its faces are.

Plain Python, no Blender and no numpy, so that scripts, checks and tests can all ask the files themselves.
Lengths are metres in the frame of the model (glTF axes, Y up), as in the files; joint values are mm or degrees
(docs/factory_model/joints.md).
"""

import hashlib
import json
import math
import re
import struct
from functools import cache
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PARTS_DIR = REPO_ROOT / "factory_models" / "factory_24v" / "parts"
JOINTS_FILE = Path(__file__).resolve().with_name("joints.json")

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


def height_at(triangle: list[Vector], x: float, z: float) -> float | None:
    """Height of a triangle straight above or below (x, z); None beside it."""
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = triangle
    det = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz)
    if abs(det) < 1e-15:
        return None
    u = ((bz - cz) * (x - cx) + (cx - bx) * (z - cz)) / det
    v = ((cz - az) * (x - cx) + (ax - cx) * (z - cz)) / det
    if u < 0 or v < 0 or u + v > 1:
        return None
    return u * ay + v * by + (1 - u - v) * cy


@cache
def read_glb(path: Path) -> tuple[dict, bytes]:
    """The JSON of a glTF binary and the whole file. Kept in memory: the callers ask for one mesh after the other."""
    data = path.read_bytes()
    length = struct.unpack("<I", data[12:16])[0]
    return json.loads(data[20 : 20 + length]), data


def digest(parts_dir: Path = PARTS_DIR, joints_file: Path = JOINTS_FILE) -> str:
    """One hash over joints.json and all part files. A generated file carries it, to show when it is out of date.

    A part that Git LFS has not fetched is a pointer, a small text with the hash of the real file; the result is the same.
    """
    hashes = [hashlib.sha256(joints_file.read_bytes()).hexdigest()]
    for path in sorted(parts_dir.glob("*.glb")):
        data = path.read_bytes()
        pointer = re.match(
            rb"version https://git-lfs\S*\noid sha256:([0-9a-f]{64})", data
        )
        found = pointer[1].decode() if pointer else hashlib.sha256(data).hexdigest()
        hashes.append(f"{path.name} {found}")
    return hashlib.sha256("\n".join(hashes).encode()).hexdigest()


def with_followers(
    joints: dict[str, dict], values: dict[str, float]
) -> dict[str, float]:
    """values, and those of the joints that others turn: such a joint has "follows" and never a value of its own."""
    found = dict(values)
    for name, joint in joints.items():
        leader = joint.get("follows", {}).get("joint")
        if leader in values:
            turned = values[leader] - joints[leader]["rest"]
            found[name] = joint["rest"] + joint["follows"]["ratio"] * turned
    return found


class Model:
    """The node tree of all part files, to find where things are at given joint values.

    A node is addressed by its name alone, so a name that two nodes have is an error.
    """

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
                if name in self.local:
                    raise ValueError(f"{path}: another node is already called {name}")
                if name in self.joints and "rest" in node.get("extras", {}):
                    # The file says in which pose it was exported; joints.json may be of a newer build.
                    rest = node["extras"]["rest"]
                    self.joints[name] = {**self.joints[name], "rest": rest}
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

    def bottom(
        self, names: list[str], values: dict[str, float], x: float, z: float
    ) -> float:
        """Height of the lowest face of the meshes below names straight above or below (x, z), in metres."""
        heights = [
            height
            for node in (node for name in names for node in self.subtree(name))
            if node in self.meshes
            for triangle in self.triangles(node)
            if (
                height := height_at(
                    [self.point(node, values, p) for p in triangle], x, z
                )
            )
            is not None
        ]
        if not heights:
            raise ValueError(f"no face of {names} above or below {(x, z)}")
        return min(heights)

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
                corners = [transform(m, p) for p in triangle]
                if max(y for _, y, _ in corners) <= best:
                    continue
                for x, z in under:
                    height = height_at(corners, x, z)
                    if height is not None:
                        best = max(best, height)
        if best == -math.inf:
            raise ValueError(f"no face of {names} above or below {spots[0]}")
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
