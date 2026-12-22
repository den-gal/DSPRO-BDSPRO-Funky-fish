"""Blender: the imported part files in a pose of the joints, with the belts and the hoses that go with it.

The renderers use it (tools/render_timeline.py, verify/render.py). The rules are those of
factory_io/camera/joint_player.js; docs/factory_model/joints.md and animation.md describe them.

World matrices are worked out here and not by the dependency graph, so that many poses can be set without an update.
"""

import itertools
import math
import re

import bpy
import glb
from mathutils import Matrix, Vector

MM = 0.001
TUBE_SIDES = 10


def from_gltf(v) -> Vector:
    return Vector((v[0], -v[2], v[1]))


def matrix_from_gltf(m: list[list[float]]) -> Matrix:
    """A transform between two frames in glTF axes as one between the same frames in Blender axes."""
    axes = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    return axes @ Matrix(m) @ axes.transposed()


def put(node, matrix: Matrix) -> None:
    # An unchanged matrix is not written, so that the renderer has less to update.
    if node.matrix_basis != matrix:
        node.matrix_basis = matrix


def world(node) -> Matrix:
    here = node.matrix_parent_inverse @ node.matrix_basis
    return here if node.parent is None else world(node.parent) @ here


class PosedParts:
    """nodes: the imported objects by the names of the part files. joints: the entries of joints.json by name."""

    def __init__(self, nodes: dict, joints: dict[str, dict]) -> None:
        self.nodes = nodes
        self.problems = [f"no joint node {name}" for name in joints if name not in nodes]
        # The file knows the pose it was exported in; joints.json may be newer.
        self.joints = {name: {**joint, "rest": nodes[name].get("rest", joint["rest"])} for name, joint in joints.items() if name in nodes}
        self.exported = {name: nodes[name].matrix_basis.copy() for name in self.joints}
        self.chains = {name: chain for name, joint in self.joints.items() if joint.get("links") for chain in [self._chain(joint["links"])] if chain}
        self.hoses = [hose for node in list(nodes.values()) if node.get("flex_points") for hose in [self._hose(node)] if hose]

    def pose(self, values: dict[str, float]) -> None:
        """The joints go to values (mm or degrees); a joint without a value goes to the exported pose."""
        values = glb.with_followers(self.joints, values)
        for name, joint in self.joints.items():
            motion = glb.joint_motion(joint, values.get(name, joint["rest"]))
            put(self.nodes[name], self.exported[name] @ matrix_from_gltf(motion))
        for name, chain in self.chains.items():
            self._run_chain(self.joints[name], chain, values.get(name, self.joints[name]["rest"]))
        self._bend_hoses()

    def _chain(self, group_name: str) -> dict | None:
        group = self.nodes.get(group_name)
        links = [] if group is None else [node for node in self.nodes.values() if node.parent == group]
        if len(links) < 3:
            self.problems.append(f"no belt links {group_name}")
            return None
        links.sort(key=lambda node: int((re.search(r"(\d+)$", node.name) or [0, 0])[1]))
        rest = [node.matrix_basis.decompose() for node in links]
        return {"links": links, "rest": rest, "pitch": (rest[0][0] - rest[1][0]).length}

    def _run_chain(self, joint: dict, chain: dict, value: float) -> None:
        """Every link goes along the loop to where the links ahead of it are at rest."""
        steps = (value - joint["rest"]) * joint["belt_mm_per_deg"] * MM / chain["pitch"]
        whole, rest = math.floor(steps), chain["rest"]
        share = steps - whole
        for i, node in enumerate(chain["links"]):
            here, turn, scale = rest[(i + whole) % len(rest)]
            there, next_turn, _ = rest[(i + whole + 1) % len(rest)]
            put(node, Matrix.LocRotScale(here.lerp(there, share), turn.slerp(next_turn, share), scale))

    def _hose(self, node) -> dict | None:
        """A tube in the place of the exported mesh, which would tear when the axes move."""
        anchors = []
        for point in node["flex_points"]:
            holder = self.nodes.get(point["node"])
            if holder is None:
                self.problems.append(f"{node.name}: no node {point['node']}")
                return None
            anchors.append((holder, Vector(point["mm"]) * MM))
        family = [node, *node.children_recursive]
        materials = [m for item in family if item.type == "MESH" for m in item.data.materials]
        for item in family:
            item.hide_render = True
        rings = max(16, 12 * len(anchors)) + 1
        mesh = bpy.data.meshes.new(node.name + "_flex")
        faces = [
            (r * TUBE_SIDES + s, r * TUBE_SIDES + (s + 1) % TUBE_SIDES, (r + 1) * TUBE_SIDES + (s + 1) % TUBE_SIDES, (r + 1) * TUBE_SIDES + s)
            for r in range(rings - 1)
            for s in range(TUBE_SIDES)
        ]
        mesh.from_pydata([(0.0, 0.0, 0.0)] * (rings * TUBE_SIDES), [], faces)
        mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
        for material in materials[:1]:
            mesh.materials.append(material)
        tube = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(tube)
        # The vertices are points of the world. It hangs on its part all the same, which verify/render.py paints as one.
        part = node
        while part.parent is not None:
            part = part.parent
        tube.parent, tube.matrix_parent_inverse = part, world(part).inverted()
        return {"mesh": mesh, "anchors": anchors, "rings": rings, "radius": node.get("flex_radius_mm", 2.0) * MM, "points": None}

    def _bend_hoses(self) -> None:
        for hose in self.hoses:
            points = [world(holder) @ local for holder, local in hose["anchors"]]
            if hose["points"] and all((a - b).length < 1e-6 for a, b in zip(points, hose["points"])):
                continue
            hose["points"] = points
            flat = [c for v in tube_vertices(points, hose["rings"], hose["radius"]) for c in v]
            hose["mesh"].vertices.foreach_set("co", flat)
            hose["mesh"].update()


def curve_points(points: list, count: int) -> list:
    """count points at equal distances on the centripetal Catmull-Rom curve of three.js through points."""
    ends = [points[0] * 2 - points[1], *points, points[-1] * 2 - points[-2]]
    fine = [points[0].copy()]
    for p0, p1, p2, p3 in zip(ends, ends[1:], ends[2:], ends[3:]):
        d0, d1, d2 = (math.sqrt((b - a).length) for a, b in ((p0, p1), (p1, p2), (p2, p3)))
        # The same guards as three.js against control points that are repeated.
        d1 = d1 if d1 >= 1e-4 else 1.0
        d0 = d0 if d0 >= 1e-4 else d1
        d2 = d2 if d2 >= 1e-4 else d1
        m1 = ((p1 - p0) / d0 - (p2 - p0) / (d0 + d1) + (p2 - p1) / d1) * d1
        m2 = ((p2 - p1) / d1 - (p3 - p1) / (d1 + d2) + (p3 - p2) / d2) * d1
        for i in range(1, 41):
            u = i / 40
            fine.append(p1 + m1 * u + (p2 * 3 - p1 * 3 - m1 * 2 - m2) * u**2 + (p1 * 2 - p2 * 2 + m1 + m2) * u**3)
    along = [0.0]
    for a, b in itertools.pairwise(fine):
        along.append(along[-1] + (b - a).length)
    found, k = [], 0
    for i in range(count):
        want = along[-1] * i / (count - 1)
        while k < len(along) - 2 and along[k + 1] < want:
            k += 1
        found.append(fine[k].lerp(fine[k + 1], (want - along[k]) / max(along[k + 1] - along[k], 1e-12)))
    return found


def tube_vertices(points: list, rings: int, radius: float) -> list:
    centres = curve_points(points, rings)
    tangents = [(centres[min(i + 1, rings - 1)] - centres[max(i - 1, 0)]).normalized() for i in range(rings)]
    side = tangents[0].orthogonal().normalized()
    found = []
    for i, (centre, tangent) in enumerate(zip(centres, tangents)):
        if i:
            # Carried along the curve without twist, so that the tube does not wring itself.
            side = (tangents[i - 1].rotation_difference(tangent) @ side).normalized()
        other = tangent.cross(side)
        for k in range(TUBE_SIDES):
            angle = 2 * math.pi * k / TUBE_SIDES
            found.append(centre + (side * math.cos(angle) + other * math.sin(angle)) * radius)
    return found
