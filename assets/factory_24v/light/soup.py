"""The parts of the model as one soup of triangles, ready to take light (docs/factory_model/light.md).

A part file has a node for every brick, wire and print, 1700 in all. The page moves only a few of them: the joints, the
links of the belts, the containers and pucks, the camera, the hoses. Everything else that hangs on the same one of these
"holders" moves together and is one mesh here, so the browser draws hundreds of things at once.

Plain numpy, so that Blender's Python and the project's can both use it. Lengths are metres in glTF axes (Y up).
"""

import json
import struct
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import glb

REPO_ROOT = glb.REPO_ROOT
DTYPES = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDTHS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
# Vertices closer than this, with the same normal and colour, are one: they share one value of light.
SAME_PLACE_M = 2e-6
# What the extras of a material may say about its surface (kit.py), and what holds where they say nothing.
FINISHES = {"scratches": 0.0, "waves": 0.0, "brushed": 0.0, "haze": 0.0, "shine": 1.0, "fades": 0.0, "grain": 0.0}
# Between the two sides of a sheet, in metres: more than single precision loses at one metre, less than any screen shows.
APART = 2e-5


@dataclass
class Node:
    name: str
    part: str
    parent: str | None
    local: np.ndarray
    extras: dict
    primitives: list[tuple[str, np.ndarray, np.ndarray, np.ndarray]] = field(default_factory=list)  # colour, points, normals, faces


def _matrix(node: dict) -> np.ndarray:
    if "matrix" in node:
        return np.array(node["matrix"], float).reshape(4, 4).T
    x, y, z, w = node.get("rotation", (0, 0, 0, 1))
    turn = np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])
    made = np.eye(4)
    made[:3, :3] = turn * np.array(node.get("scale", (1, 1, 1)))
    made[:3, 3] = node.get("translation", (0, 0, 0))
    return made


def read_part(path: Path) -> tuple[dict[str, Node], dict[str, dict]]:
    """The nodes of a part file by name, parents before children, and its materials by name."""
    data = path.read_bytes()
    length = struct.unpack("<I", data[12:16])[0]
    gltf = json.loads(data[20 : 20 + length])
    binary = data[28 + length :]

    def read(index: int) -> np.ndarray:
        accessor = gltf["accessors"][index]
        view = gltf["bufferViews"][accessor["bufferView"]]
        kind, width = np.dtype(DTYPES[accessor["componentType"]]), WIDTHS[accessor["type"]]
        start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
        stride = view.get("byteStride", kind.itemsize * width)
        raw = np.frombuffer(binary, np.uint8, stride * (accessor["count"] - 1) + kind.itemsize * width, start)
        rows = np.lib.stride_tricks.as_strided(raw, (accessor["count"], kind.itemsize * width), (stride, 1))
        return np.ascontiguousarray(rows).view(kind).reshape(accessor["count"], width)

    materials = {}
    for made in gltf["materials"]:
        look = made.get("pbrMetallicRoughness", {})
        more = made.get("extensions", {})
        materials[made["name"].split(".")[0]] = {
            "colour": look.get("baseColorFactor", [1, 1, 1, 1])[:3],
            "metallic": look.get("metallicFactor", 1.0),
            "roughness": look.get("roughnessFactor", 1.0),
            "emissive": made.get("emissiveFactor", [0, 0, 0]),
            "emission": more.get("KHR_materials_emissive_strength", {}).get("emissiveStrength", 1.0),
            "transmission": more.get("KHR_materials_transmission", {}).get("transmissionFactor", 0.0),
            **{finish: made.get("extras", {}).get(finish, usual) for finish, usual in FINISHES.items()},
        }
    nodes: dict[str, Node] = {}
    stack = [(index, None) for index in gltf["scenes"][gltf.get("scene", 0)]["nodes"]]
    while stack:
        index, parent = stack.pop()
        node = gltf["nodes"][index]
        made = Node(node["name"], path.stem, parent, _matrix(node), node.get("extras", {}))
        if "mesh" in node:
            for primitive in gltf["meshes"][node["mesh"]]["primitives"]:
                points, normals = read(primitive["attributes"]["POSITION"]), read(primitive["attributes"]["NORMAL"])
                faces = read(primitive["indices"]).reshape(-1, 3) if "indices" in primitive else np.arange(len(points)).reshape(-1, 3)
                name = gltf["materials"][primitive["material"]]["name"].split(".")[0]
                made.primitives.append((name, points.astype(np.float64), normals.astype(np.float64), faces.astype(np.int64)))
        nodes[made.name] = made
        stack += [(child, made.name) for child in node.get("children", [])]
    return nodes, materials


def holders(nodes: dict[str, Node], joints: dict) -> set[str]:
    """The nodes that the page or a timeline addresses, or that move on their own (docs/factory_model/light.md)."""
    wanted = {joint["node"] for joint in joints["joints"]} | {"optical_centre"}
    links = {joint["links"] for joint in joints["joints"] if joint.get("links")}
    wanted |= links | {node.name for node in nodes.values() if node.parent in links}
    wanted |= {node.name for node in nodes.values() if node.parent is None or node.name.startswith(("workpiece_", "container_"))}
    for node in nodes.values():
        if "flex_points" in node.extras:
            wanted |= {node.name} | {point["node"] for point in node.extras["flex_points"]}
    missing = wanted - set(nodes)
    if missing:
        raise RuntimeError(f"not in the parts: {', '.join(sorted(missing))}")
    return wanted


def world(nodes: dict[str, Node], name: str) -> np.ndarray:
    found = np.eye(4)
    step: str | None = name
    while step is not None:
        found = nodes[step].local @ found
        step = nodes[step].parent
    return found


@dataclass
class Soup:
    """Triangles in the frame of the world at rest. mesh, colour: per vertex, indices into meshes and colours."""

    points: np.ndarray
    normals: np.ndarray
    colour: np.ndarray
    mesh: np.ndarray
    faces: np.ndarray
    colours: list[str]
    meshes: list[dict]  # holder, part, station, kind

    def arrays(self) -> dict[str, np.ndarray]:
        return {"points": self.points.astype(np.float32), "normals": self.normals.astype(np.float32), "colour": self.colour.astype(np.uint8),
                "mesh": self.mesh.astype(np.uint16), "faces": self.faces.astype(np.uint32)}


def rows(*columns: np.ndarray) -> np.ndarray:
    """One number for each row of integers. Sorting whole rows takes numpy minutes for a million of them; two different
    rows get the same number here with a chance of one in a million for the whole model."""
    odd = np.random.default_rng(7).integers(1, 2**63, sum(np.atleast_2d(run.T).shape[0] for run in columns), np.uint64) | np.uint64(1)
    mixed = np.zeros(len(columns[0]), np.uint64)
    for factor, column in zip(odd, (column for run in columns for column in np.atleast_2d(run.T))):
        mixed = (mixed ^ (column.astype(np.int64).astype(np.uint64) * factor)) * np.uint64(0x9E3779B97F4A7C15)
        mixed ^= mixed >> np.uint64(29)
    return mixed


def weld(soup: Soup) -> Soup:
    """One vertex for corners in the same place with the same normal, colour and mesh; no triangle without area."""
    key = rows(np.round(soup.points / SAME_PLACE_M), np.round(soup.normals * 200), soup.colour, soup.mesh)
    _, first, where = np.unique(key, return_index=True, return_inverse=True)
    faces = where.reshape(-1)[soup.faces]
    a, b, c = (soup.points[first][faces[:, i]] for i in range(3))
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    faces = faces[(faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 2] != faces[:, 0]) & (area > 1e-12)]
    return keep(Soup(soup.points[first], soup.normals[first], soup.colour[first], soup.mesh[first], faces, soup.colours, soup.meshes), np.ones(len(faces), bool))


def keep(soup: Soup, wanted: np.ndarray) -> Soup:
    """Only these triangles, and no vertex that none of them uses."""
    faces = soup.faces[wanted]
    used = np.zeros(len(soup.points), bool)
    used[faces] = True
    new = np.cumsum(used) - 1
    return Soup(soup.points[used], soup.normals[used], soup.colour[used], soup.mesh[used], new[faces], soup.colours, soup.meshes)


def apart(soup: Soup, mark: np.ndarray) -> tuple[Soup, np.ndarray]:
    """The same triangles, but where triangles with different marks share a vertex each mark gets one of its own: two bricks that
    lie in one plane share the corners where they touch. mark: a small number for each triangle. Also which old vertex each one was;
    all old ones keep their numbers."""
    key = soup.faces.reshape(-1).astype(np.int64) * (int(mark.max()) + 1) + np.repeat(mark, 3)
    wanted, where = np.unique(key, return_inverse=True)
    old = wanted // (int(mark.max()) + 1)
    again = np.append(False, old[1:] == old[:-1])
    number = np.where(again, len(soup.points) + np.cumsum(again) - 1, old)
    was = np.concatenate([np.arange(len(soup.points)), old[again]])
    faces = number[where.reshape(-1)].reshape(-1, 3)
    return Soup(soup.points[was], soup.normals[was], soup.colour[was], soup.mesh[was], faces, soup.colours, soup.meshes), was


def two_sided(soup: Soup, front: np.ndarray, back: np.ndarray) -> tuple[Soup, np.ndarray]:
    """Every triangle with the side outwards that somebody sees: turned if that is the back one, twice if it is both. Also
    where each old vertex is now, or -1."""
    count = len(soup.points)
    faces = np.concatenate([soup.faces[front], soup.faces[back][:, ::-1] + count])
    # The back lies a hair behind the front. Of two faces at the same place each hides the light from the other, or not, by chance.
    points = np.concatenate([soup.points, soup.points - APART * soup.normals])
    both = Soup(points, np.concatenate([soup.normals, -soup.normals]), np.tile(soup.colour, 2), np.tile(soup.mesh, 2), faces, soup.colours, soup.meshes)
    used = np.zeros(2 * count, bool)
    used[faces] = True
    where = np.where(used, np.cumsum(used) - 1, -1)
    return keep(both, np.ones(len(faces), bool)), np.where(where[:count] >= 0, where[:count], where[count:])


def _cot(corner: np.ndarray, one: np.ndarray, other: np.ndarray) -> np.ndarray:
    """Cotangent of the angle at corner between the ways to the two others."""
    a, b = one - corner, other - corner
    return (a * b).sum(1) / np.maximum(np.linalg.norm(np.cross(a, b), axis=1), 1e-30)


def rounder(soup: Soup, rounds: int = 25) -> Soup:
    """Turns the edge between two triangles of a flat face where that gives them less sharp corners (Delaunay). The CAD
    fills a plate with long fans around its holes, and light between far corners of a fan has nothing to do with each other."""
    faces, at = soup.faces.copy(), soup.points
    normal = np.cross(at[faces[:, 1]] - at[faces[:, 0]], at[faces[:, 2]] - at[faces[:, 0]])
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-30)
    flat = np.flatnonzero((np.einsum("nd,nkd->nk", normal, soup.normals[faces]) > 0.9999).all(1))
    for _ in range(rounds):
        some = faces[flat]
        ends = some[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
        key = ends.min(1) * len(at) + ends.max(1)
        order = np.argsort(key, kind="stable")
        same = key[order][1:] == key[order][:-1]
        alone = same & ~np.append(same[1:], False) & ~np.append(False, same[:-1])
        first, second = order[:-1][alone], order[1:][alone]
        i, j = ends[first].T
        # The corners across from the edge.
        k, m = (some[side // 3, (side % 3 + 2) % 3] for side in (first, second))
        gain = -(_cot(at[k], at[i], at[j]) + _cot(at[m], at[i], at[j]))
        ok = (gain > 1e-3) & (ends[second] == ends[first][:, ::-1]).all(1) & (np.einsum("nd,nd->n", normal[flat[first // 3]], normal[flat[second // 3]]) > 0.99999)
        # Only where both triangles gain most from this edge, so that none is turned twice at once.
        best = np.full(len(some), -np.inf)
        np.maximum.at(best, first[ok] // 3, gain[ok])
        np.maximum.at(best, second[ok] // 3, gain[ok])
        ok &= (gain == best[first // 3]) & (gain == best[second // 3])
        if not ok.any():
            break
        i, j, k, m = i[ok], j[ok], k[ok], m[ok]
        faces[flat[first[ok] // 3]], faces[flat[second[ok] // 3]] = np.stack([i, m, k], 1), np.stack([j, k, m], 1)
    return Soup(soup.points, soup.normals, soup.colour, soup.mesh, faces, soup.colours, soup.meshes)


def split(soup: Soup, longest: np.ndarray) -> tuple[Soup, np.ndarray]:
    """Halves every edge that is longer than allowed at one of its triangles, until none is. longest: metres, per triangle.
    Returns the soup and, for each new triangle, the one it is a piece of.

    Whether an edge is cut is decided once for all triangles at it, so no gap opens between them. A triangle of which no
    edge is cut stays as it is for good, so each round has only the pieces of the round before.
    """
    points, normals, colour, mesh = [soup.points], [soup.normals], [soup.colour], [soup.mesh]
    done, done_origin = [], []
    faces, origin = soup.faces, np.arange(len(soup.faces))
    count = len(soup.points)
    while len(faces):
        at, facing = np.concatenate(points), np.concatenate(normals)
        ends = np.sort(faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), axis=1)
        length = np.linalg.norm(at[ends[:, 0]] - at[ends[:, 1]], axis=1)
        # Triangles meet at an edge although their vertices differ in the normal: the place decides.
        places = np.sort(rows(np.round(at / SAME_PLACE_M))[ends], axis=1)
        _, of = np.unique(rows(places.view(np.int64)), return_inverse=True)
        limit = np.full(of.max() + 1, np.inf)
        np.minimum.at(limit, of, np.repeat(longest[origin], 3))
        cut = (length > limit[of] * 1.0001).reshape(-1, 3)
        whole = ~cut.any(1)
        done.append(faces[whole])
        done_origin.append(origin[whole])
        faces, origin, cut, ends = faces[~whole], origin[~whole], cut[~whole], ends.reshape(-1, 3, 2)[~whole].reshape(-1, 2)
        if not len(faces):
            break
        # A new vertex in the middle of each cut edge, one for each pair of end vertices.
        flat = cut.reshape(-1)
        _, first, which = np.unique(ends[flat, 0] * count + ends[flat, 1], return_index=True, return_inverse=True)
        a, b = ends[np.flatnonzero(flat)[first]].T
        between = facing[a] + facing[b]
        points.append((at[a] + at[b]) / 2)
        normals.append(between / np.maximum(np.linalg.norm(between, axis=1, keepdims=True), 1e-9))
        colour.append(np.concatenate(colour)[a])
        mesh.append(np.concatenate(mesh)[a])
        middle = np.full(len(flat), -1)
        middle[flat] = count + which.reshape(-1)
        middle, count = middle.reshape(-1, 3), count + len(a)
        pieces, of_piece = [], []
        cuts = cut.sum(1)
        for number, turn in ((1, 0), (1, 1), (1, 2), (2, 0), (2, 1), (2, 2), (3, 0)):
            # Turned so that the cut edges come first: one cut at edge 0, or two cuts at edges 0 and 1.
            fits = (cuts == number) & (np.roll(cut, -turn, 1) == [True, number > 1, number > 2]).all(1)
            (f0, f1, f2), (m0, m1, m2) = np.roll(faces[fits], -turn, 1).T, np.roll(middle[fits], -turn, 1).T
            made = {1: [(f0, m0, f2), (m0, f1, f2)], 2: [(m0, f1, m1), (f0, m0, m1), (f0, m1, f2)], 3: [(f0, m0, m2), (m0, f1, m1), (m2, m1, f2), (m0, m1, m2)]}[number]
            pieces += [np.stack(three, 1) for three in made]
            of_piece += [origin[fits]] * len(made)
        faces, origin = np.concatenate(pieces), np.concatenate(of_piece)
    return Soup(*(np.concatenate(run) for run in (points, normals, colour, mesh, done)), soup.colours, soup.meshes), np.concatenate(done_origin)


def longest_edge(soup: Soup) -> np.ndarray:
    corners = soup.points[soup.faces]
    return np.linalg.norm(corners - np.roll(corners, -1, 1), axis=2).max(1)


def station_names(names: list[str]) -> dict[str, str | None]:
    """The station that the page takes each name for: asked from its own module, so that the two cannot differ."""
    code = ("import { BETWEEN_STATIONS, stationOf } from './factory_io/camera/page/station_names.js';"
            "const names = JSON.parse(await new Promise((done) => { let text = ''; process.stdin.on('data', (piece) => { text += piece; }).on('end', () => done(text)); }));"
            "console.log(JSON.stringify(names.map((name) => BETWEEN_STATIONS.test(name) ? 'BETWEEN' : stationOf(name))));")
    answer = subprocess.run(["node", "--input-type=module", "-e", code], input=json.dumps(names), capture_output=True, text=True, check=True, cwd=REPO_ROOT)
    return dict(zip(names, json.loads(answer.stdout)))


def read_model(parts_dir: Path, joints_file: Path, values: dict[str, float]) -> tuple[Soup, dict[str, Node], dict[str, np.ndarray], dict[str, dict]]:
    """All parts with the joints at values (mm, degrees; the others as exported): the soup, the nodes as exported, where
    each holder is now, and the materials."""
    nodes: dict[str, Node] = {}
    materials: dict[str, dict] = {}
    for path in sorted(parts_dir.glob("*.glb")):
        found, looks = read_part(path)
        if nodes.keys() & found.keys():
            raise RuntimeError(f"{path}: names that another part has: {', '.join(sorted(nodes.keys() & found.keys()))}")
        nodes |= found
        materials |= looks
    joints = json.loads(joints_file.read_text())
    held = holders(nodes, joints)
    stations = station_names(list(nodes))
    posed = {name: Node(node.name, node.part, node.parent, node.local, node.extras) for name, node in nodes.items()}
    for joint in joints["joints"]:
        node = posed[joint["node"]]
        rest = node.extras.get("rest", joint["rest"])
        if joint["name"] in values:
            node.local = node.local @ np.array(glb.joint_motion({**joint, "rest": rest}, values[joint["name"]]))
    places: dict[str, np.ndarray] = {}
    colours, meshes, index = sorted(materials), [], {}
    points, normals, colour, mesh, faces, count = [], [], [], [], [], 0
    for node in nodes.values():
        if not node.primitives:
            continue
        chain = [node.name]
        while (above := nodes[chain[-1]].parent) is not None:
            chain.append(above)
        holder = next(name for name in chain if name in held)
        # As the page does it: the name nearest to the mesh that names a station decides.
        station = next((stations[name] for name in chain if stations[name]), None)
        place = places.setdefault(node.name, world(posed, node.name))
        turn = np.linalg.inv(place[:3, :3]).T
        for name, own_points, own_normals, own_faces in node.primitives:
            # A glass tints what is behind it, and a puck changes its colour: each of these is a mesh of its own.
            kind = "glass_" + name if materials[name]["transmission"] > 0 else name if name.startswith("puck_") else "plain"
            key = (holder, station, kind)
            if key not in index:
                index[key] = len(meshes)
                meshes.append({"holder": holder, "part": node.part, "station": station, "kind": kind})
            at = own_points @ place[:3, :3].T + place[:3, 3]
            facing = own_normals @ turn.T
            facing /= np.maximum(np.linalg.norm(facing, axis=1, keepdims=True), 1e-12)
            points.append(at)
            normals.append(facing)
            colour.append(np.full(len(at), colours.index(name)))
            mesh.append(np.full(len(at), index[key]))
            faces.append((own_faces if np.linalg.det(place[:3, :3]) > 0 else own_faces[:, ::-1]) + count)
            count += len(at)
    soup = Soup(*(np.concatenate(run) for run in (points, normals, colour, mesh, faces)), colours, meshes)
    return weld(soup), nodes, {name: world(posed, name) for name in held}, materials
