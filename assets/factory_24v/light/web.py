"""Writes what pack.mjs makes the web files from: for each part the nodes that the page addresses, one mesh for all that
moves together, and the light in vertex attributes of our own (docs/factory_model/light.md has the table)."""

import json
from dataclasses import dataclass
from pathlib import Path

import edges
import numpy as np
import soup as soups

# Brightest light that is stored. A byte keeps its square root, so the steps are finer in the dark, where eyes are.
BRIGHTEST = 2.5


def root_byte(light: np.ndarray, brightest: float = BRIGHTEST) -> np.ndarray:
    return np.round(255 * np.sqrt(np.clip(light / brightest, 0, 1))).astype(np.uint8)


def byte(share: np.ndarray) -> np.ndarray:
    return np.round(255 * np.clip(share, 0, 1)).astype(np.uint8)


class Numbers:
    """All arrays of one part, one after the other in one file."""

    def __init__(self) -> None:
        self.data = bytearray()

    def add(self, array: np.ndarray, normalized: bool = False) -> dict:
        array = np.atleast_2d(array.T).T
        kind = {"int8": "i1", "uint8": "u1", "int16": "i2", "uint16": "u2", "uint32": "u4", "float32": "f4"}[array.dtype.name]
        self.data += b"\0" * (-len(self.data) % 4)
        start = len(self.data)
        self.data += np.ascontiguousarray(array).tobytes()
        return {"kind": kind, "width": array.shape[1], "start": start, "count": len(array), "normalized": normalized}


@dataclass
class Corners:
    """The vertices of one mesh, as the web file holds them."""

    material: int
    points: np.ndarray
    normals: np.ndarray
    attributes: dict[str, np.ndarray]

    def mesh(self, numbers: Numbers, use: np.ndarray, order: np.ndarray, **more: np.ndarray) -> dict:
        """use: which of the vertices, one row for each vertex to write; of two in a row it takes the place and the colour of the first
        and the mean of their light. order: the triangles or lines, as numbers of these rows."""
        light = {name: np.round(columns[use].mean(1)).astype(np.uint8) for name, columns in self.attributes.items()}
        light["_MORE"][:, :2] = self.attributes["_MORE"][use[:, 0], :2]
        columns = {"POSITION": self.points[use[:, 0]], "NORMAL": self.normals[use[:, 0]], **light, **more}
        return {"material": self.material, "indices": numbers.add(order.reshape(-1).astype(np.uint32 if len(use) > 65535 else np.uint16)),
                "attributes": {name: numbers.add(column, normalized=True) for name, column in columns.items()}}


def rigid(matrix: np.ndarray) -> dict:
    """Translation, rotation and scale of a node. A sheared or mirrored one would come out wrong, so it stops the run."""
    scale = np.linalg.norm(matrix[:3, :3], axis=0)
    turn = matrix[:3, :3] / scale
    if not np.allclose(turn @ turn.T, np.eye(3), atol=1e-5) or np.linalg.det(turn) < 0:
        raise RuntimeError(f"not a turned and scaled node:\n{matrix}")
    # The quaternion is the eigenvector of the largest eigenvalue of this matrix (Bar-Itzhack).
    (a, b, c), (d, e, f), (g, h, i) = turn
    k = np.array([[a - e - i, b + d, c + g, h - f], [b + d, e - a - i, f + h, c - g], [c + g, f + h, i - a - e, d - b], [h - f, c - g, d - b, a + e + i]]) / 3
    quaternion = np.linalg.eigh(k)[1][:, -1]
    quaternion *= np.sign(quaternion[3]) or 1.0
    scale = np.where(np.abs(scale - 1) < 1e-6, 1.0, scale)
    return {"translation": matrix[:3, 3].tolist(), "rotation": quaternion.tolist(), "scale": scale.tolist()}


def mesh_name(mesh: dict) -> str:
    """The page reads the station from it (station_names.js): the last station in the name counts, and ribbon_grey_ is none."""
    if mesh["station"] == "BETWEEN":
        return f"ribbon_grey_{mesh['kind']}_of_{mesh['holder']}"
    return "_".join(word for word in (mesh["kind"], "of", mesh["holder"], mesh["station"]) if word)


def parent_of(nodes: dict[str, soups.Node], places: dict[str, np.ndarray], name: str) -> str | None:
    """The next node above that the web part keeps."""
    above = nodes[name].parent
    while above is not None and above not in places:
        above = nodes[above].parent
    return above


def addressed(nodes: dict[str, soups.Node], places: dict[str, np.ndarray]) -> dict[str, dict[str, tuple[str | None, list[float]]]]:
    """For check.mjs: the nodes of each web part, their parents, and where the part of build.py has them (columns first)."""
    found: dict[str, dict] = {}
    for name in places:
        found.setdefault(nodes[name].part, {})[name] = (parent_of(nodes, places, name), soups.world(nodes, name).T.ravel().tolist())
    return found


def write_part(out: Path, part: str, soup: soups.Soup, nodes: dict[str, soups.Node], places: dict[str, np.ndarray], materials: dict, moves: np.ndarray,
               attributes: dict[str, np.ndarray], lines: edges.Edges) -> None:
    """attributes: bytes per vertex. The first of _MORE becomes a row of the list of colours that the material carries."""
    numbers, made_nodes, made_materials, index = Numbers(), [], [], {}
    of_part = [i for i, mesh in enumerate(soup.meshes) if mesh["part"] == part]
    # One list of colours for the part. A puck has a list of its own: the page swaps these materials to paint a puck.
    used = [name for i, name in enumerate(soup.colours) if np.isin(soup.mesh[soup.colour == i], of_part).any()]

    def row(name: str) -> list:
        look = materials[name]
        # Of clear plastic only the light that does not go through shows its colour; what goes through is the tint.
        own = np.array(look["colour"]) * (1 - look["transmission"])
        return [name, *own, look["metallic"], look["roughness"], *(np.array(look["emissive"]) * look["emission"]), *(look[finish] for finish in soups.FINISHES)]

    def material(mesh: dict, moving: bool) -> tuple[int, list[str]]:
        kind = mesh["kind"]
        own = [kind] if kind.startswith("puck_") else used
        key = (kind, moving)
        if key not in index:
            look = materials[kind.removeprefix("glass_")] if kind != "plain" else {"colour": [0.5] * 3, "metallic": 0.0, "roughness": 0.5}
            extras = {"colours": [row(name) for name in own], "moves": moving}
            if kind.startswith("glass_"):
                extras["tint"] = [c * look["transmission"] for c in look["colour"]]
            index[key] = len(made_materials)
            made_materials.append({"name": kind + ("_moving" if moving else ""), "colour": list(look["colour"]), "metallic": look["metallic"], "roughness": look["roughness"], "extras": extras})
        return index[key], own

    exported: dict[str, np.ndarray] = {}
    for name, node in nodes.items():
        if node.part != part or name not in places:
            continue
        above = parent_of(nodes, places, name)
        exported[name] = soups.world(nodes, name)
        between = np.linalg.inv(exported[above]) @ exported[name] if above else exported[name]
        made_nodes.append({"name": name, "parent": above, **rigid(between), "extras": node.extras})
    triangles = 0
    for i in of_part:
        mesh = soup.meshes[i]
        faces = soup.faces[soup.mesh[soup.faces[:, 0]] == i]
        if not len(faces):
            continue
        triangles += len(faces)
        old, new = np.unique(faces, return_inverse=True)
        back = np.linalg.inv(places[mesh["holder"]])
        points = soup.points[old] @ back[:3, :3].T + back[:3, 3]
        normals = soup.normals[old] @ np.linalg.inv(back[:3, :3])
        normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)
        middle = (points.min(0) + points.max(0)) / 2
        half = max(float(np.abs(points - middle).max()), 1e-6)
        chosen, own = material(mesh, bool(moves[i]))
        place = np.array([own.index(name) if name in own else 0 for name in soup.colours], np.uint8)
        where = {"parent": mesh["holder"], "translation": middle.tolist(), "rotation": [0, 0, 0, 1], "scale": [half] * 3, "extras": {}}

        # What lines and triangles of this mesh have in common, for each of its vertices.
        corners = Corners(chosen, np.round((points - middle) / half * 32767).astype(np.int16), np.round(normals * 127).astype(np.int8), {name: columns[old] for name, columns in attributes.items()})
        corners.attributes["_MORE"][:, 0] = place[soup.colour[old]]
        made_nodes.append({"name": mesh_name(mesh), **where, "mesh": corners.mesh(numbers, np.arange(len(old))[:, None], new)})
        own = soup.mesh[lines.one[:, 0]] == i
        if own.any():
            # Lines that follow each other share the corner between them, unless a groove meets an edge there.
            sides = np.searchsorted(old, np.stack([lines.one[own].reshape(-1), lines.other[own].reshape(-1)], 1))
            use, order = np.unique(sides, axis=0, return_inverse=True)
            other = np.where(use[:, :1] == use[:, 1:], 0, normals[use[:, 1]])
            line = corners.mesh(numbers, use, order, _OTHER=np.round(other * 127).astype(np.int8))
            made_nodes.append({"name": mesh_name({**mesh, "kind": "edges_" + mesh["kind"]}), **where, "mesh": {**line, "lines": True}})
    write(out, part, made_nodes, made_materials, numbers, triangles)


def write(out: Path, name: str, nodes: list[dict], materials: list[dict], numbers: Numbers, triangles: int) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{name}.bytes").write_bytes(numbers.data)
    (out / f"{name}.json").write_text(json.dumps({"name": name, "numbers": f"{name}.bytes", "triangles": triangles, "materials": materials, "nodes": nodes}))


def write_light(out: Path, floor: tuple[np.ndarray, np.ndarray, dict[str, np.ndarray]], near: tuple[np.ndarray, np.ndarray, np.ndarray], cell: float, farthest: float,
                probes: tuple[np.ndarray, np.ndarray, np.ndarray], step: float, room: dict) -> None:
    """light.glb: the floor with its shadows, and the two grids as attributes of meshes that nobody draws."""
    numbers = Numbers()
    points, triangles, bytes_of_floor = floor
    middle, half = (points.min(0) + points.max(0)) / 2, float(np.abs(points - (points.min(0) + points.max(0)) / 2).max())
    still = {"translation": [0, 0, 0], "rotation": [0, 0, 0, 1], "scale": [1, 1, 1]}
    low, size, rows = near
    grid = np.column_stack([root_byte(rows[:, :3], 1.0), byte(rows[:, 3] / farthest)])
    probe_low, probe_size, sides = probes
    nodes = [
        {"name": "floor", "parent": None, **still, "translation": middle.tolist(), "scale": [half] * 3, "extras": {},
         "mesh": {"material": 0, "indices": numbers.add(triangles.reshape(-1).astype(np.uint32)), "attributes": {
             "POSITION": numbers.add(np.round((points - middle) / half * 32767).astype(np.int16), normalized=True),
             **{name: numbers.add(columns, normalized=True) for name, columns in bytes_of_floor.items()}}}},
        {"name": "near", "parent": None, **still, "extras": {"low": low.tolist(), "size": [int(n) for n in size], "cell": cell, "farthest": farthest},
         "mesh": {"material": 0, "indices": None, "attributes": {"_CELL": numbers.add(grid, normalized=True)}}},
        {"name": "probes", "parent": None, **still, "extras": {"low": probe_low.tolist(), "size": [int(n) for n in probe_size], "step": step},
         "mesh": {"material": 0, "indices": None, "attributes": {"_CELL": numbers.add(root_byte(sides), normalized=True)}}},
        {"name": "room", "parent": None, **still, "extras": room},
    ]
    write(out, "light", nodes, [{"name": "floor", "colour": [0.5] * 3, "metallic": 0.0, "roughness": 1.0, "extras": {}}], numbers, len(triangles))
