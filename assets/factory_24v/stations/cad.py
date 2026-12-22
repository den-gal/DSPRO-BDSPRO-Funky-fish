"""fischertechnik's CAD of the 9 V factory, part by part, and the nodes of the model made from it.

The file (Gesamtmodell_5_18_09.fbx) holds every brick, motor and axle as an object of its own, below a group that
is named after its article (32881_baustein_15, 153422_encodermotor_3). nodes.json says to which node of the model
each part belongs. A station module asks for its nodes with station() and says per part what is different on our
24 V factory: another node, another place, or not there at all. All parts of a node become one mesh, because a
browser draws one mesh faster than two hundred.

Lengths are millimetres in the frame of the factory (kit.py).
"""

import json
import math
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Self

import bmesh
import bpy
import kit
import numpy as np
from kit import FROM_CAD, MM
from mathutils import Matrix, Vector

SOURCE = kit.REPO_ROOT / "factory_models" / "sources" / "base" / "modular_gui" / "Gesamtmodell_5_18_09.fbx"
TABLE = Path(__file__).with_name("nodes.json")

# The export lies on its side and is turned half a turn; y was fitted on the boxes of all stations, which agree
# with the IMT Atlantique file within 1 mm (docs/factory_model/notes/local_models.md).
TO_FACTORY = Matrix.Translation((0.0, 0.957, 0.0)) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Rotation(-math.pi / 2, 4, "X")

# The CAD colours are flat codes for kinds of parts: first six digits of the material name.
COLOURS = {
    **dict.fromkeys(("404040", "000000", "282421"), "ft_black"),
    **dict.fromkeys(("ff0000", "c00000"), "ft_red"),
    **dict.fromkeys(("999999", "808080"), "aluminium_profile"),
    # Axles, gears, bushes, bearings, clips and lamp holders: dark grey in the CAD, black on our factory (photos 1 to 3).
    "666666": "ft_black",
    **dict.fromkeys(("cccccc", "c0c0c0", "bfbfbf", "b0b0b0", "a59e96", "97aaae", "00ffff"), "steel"),
    **dict.fromkeys(("cad1ee", "cbd2ee", "cbd2ef"), "steel"),
    "ffffff": "ft_white",
    "effeff": "print_white",
    **dict.fromkeys(("ffed19", "ffff00", "ffff80", "ffffaa", "ffffc0"), "ft_yellow"),
    **dict.fromkeys(("fedec2", "fcbc84"), "clear_plastic"),
    **dict.fromkeys(("0099ff", "3366cc"), "compressor"),
    **dict.fromkeys(("0000ff", "0000c0"), "ft_blue"),
    **dict.fromkeys(("339933", "008000", "00c000", "00ff00", "80ff80", "cbffa2"), "ft_green"),
    **dict.fromkeys(("e87108", "ba5b06", "ff7f00"), "wire_orange"),
    "ff00ff": "led_off",
    "cc9933": "brass",
    "c0ffff": "ft_grey",
}
# (part of the article, CAD colour) -> colour, where the article says more than the CAD colour.
BY_ARTICLE: tuple[tuple[str, str, str], ...] = (
    # 24 V encoder and mini motors are black cylinders in red housings (photos 02 and 04), not grey.
    ("encodermotor", "999999", "ft_black"),
    ("MiniMotor", "999999", "ft_black"),
    ("getriebe", "999999", "ft_black"),
    ("feder", "999999", "steel"),
    # The barrels of the pneumatic cylinders are clear tubes in our factory; the red piston shows through.
    ("ylinder", "ffffff", "clear_plastic"),
    # The lamps of the light barriers are lit in every photo.
    ("linsenlampe", "ffffff", "led_white"),
    # The hose adapters are white plastic.
    ("35328", "c0c0c0", "ft_white"),
)
# Share of light that passes; an index of refraction close to 1 keeps the piston in a thin barrel readable.
TRANSPARENT = {"clear_plastic": (0.95, 1.1)}

# Faces that lie in one plane within this angle become one: the export cuts flat faces into slivers.
FLAT_DEG = 1.0
# Springs are drawn wire by wire with 17 000 triangles each; ours are a helix of the same size.
SPRING = "132875_feder"


@dataclass(frozen=True)
class Part:
    name: str  # the object of the CAD, the key in nodes.json
    article: str
    node: str | None  # the node of the model it belongs to
    low: Vector  # its box, mm, frame of the factory
    high: Vector
    mesh: bpy.types.Mesh
    matrix: Matrix  # from the frame of the mesh to metres in the frame of the factory

    @property
    def middle(self) -> Vector:
        return (self.low + self.high) / 2

    def moved(self, move: Matrix, **changes) -> Self:
        """The part after a motion (metres, frame of the factory), with other fields changed if given."""
        corners = [
            move @ (Vector((x, y, z)) * MM) / MM
            for x in (self.low.x, self.high.x)
            for y in (self.low.y, self.high.y)
            for z in (self.low.z, self.high.z)
        ]
        low, high = box_of(corners)
        return replace(self, matrix=move @ self.matrix, low=low, high=high, **changes)


def box_of(points: list[Vector]) -> tuple[Vector, Vector]:
    """The two corners of the box round some points."""
    return tuple(Vector(tuple(pick(point[axis] for point in points) for axis in range(3))) for pick in (min, max))


def colour(name: str) -> bpy.types.Material:
    made = kit.material(name)
    if name in TRANSPARENT and made.get("transmission_set") is None:
        shader = made.node_tree.nodes["Principled BSDF"]
        # Transmission and IOR are what the glTF exporter writes as KHR_materials_transmission/ior.
        shader.inputs["Transmission Weight"].default_value, shader.inputs["IOR"].default_value = TRANSPARENT[name]
        made["transmission_set"] = True
    return made


class Cad:
    def __init__(self, source: Path = SOURCE) -> None:
        known = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=str(source))
        bpy.context.view_layer.update()
        imported = [obj for obj in bpy.data.objects if obj not in known]
        table = json.loads(TABLE.read_text())
        self.nodes: dict[str, dict] = table["nodes"]
        self.parts: list[Part] = []
        # Names of the parts that a station has taken, or has left out because our factory does not have them.
        self._settled: set[str] = set()
        self._meshes: dict[str, bpy.types.Mesh] = {}
        for obj in imported:
            if obj.type != "MESH":
                continue
            entry = table["parts"][obj.name]
            matrix = TO_FACTORY @ obj.matrix_world
            corners = [matrix @ Vector(corner) / MM for corner in obj.bound_box]
            low, high = box_of(corners)
            self.parts.append(Part(obj.name, entry["article"], entry["node"], low, high, obj.data, matrix))
            # The mesh outlives its object, which only slows Blender down.
            obj.data.use_fake_user = True
        bpy.data.batch_remove(imported)
        self.must_match(articles_with=(SPRING, *(article for article, _, _ in BY_ARTICLE)))

    def must_match(
        self,
        *,
        names: Iterable[str] = (),
        nodes: Iterable[str] = (),
        articles: Iterable[str] = (),
        articles_with: Iterable[str] = (),
    ) -> None:
        """Raise if one of the words by which a station picks its parts picks none: without this a typing error changes
        nothing and says nothing. articles_with: a piece of an article is enough."""
        has = {kind: {getattr(part, kind) for part in self.parts} for kind in ("name", "node", "article")}
        missing = [
            *(name for name in names if name not in has["name"]),
            *(node for node in nodes if node not in has["node"]),
            *(article for article in articles if article not in has["article"]),
            *(piece for piece in articles_with if not any(piece in article for article in has["article"])),
        ]
        if missing:
            raise RuntimeError(f"no part of the CAD is called {', '.join(missing)}")

    def close(self) -> None:
        """Forget the CAD; the nodes made from it stay. Raises if a part is lost: nodes.json gives it a node, but no
        station has made that node or left the part out."""
        lost = [f"{part.name} ({part.article}) -> {part.node}" for part in self.parts if part.node is not None and part.name not in self._settled]
        if lost:
            raise RuntimeError(f"{len(lost)} parts of the CAD are in no station: {'; '.join(lost[:20])}")
        bpy.data.batch_remove([*{part.mesh for part in self.parts}, *self._meshes.values()])
        bpy.data.batch_remove([made for made in bpy.data.materials if made.users == 0])

    def station(
        self,
        name: str,
        factory: bpy.types.Object,
        *,
        without: tuple[str, ...] = (),
        node_of: Callable[[Part], str | None] = lambda part: part.node,
        shift: Callable[[Part], Vector | None] = lambda part: None,
        new_nodes: dict[str, tuple[str, tuple[float, float, float]]] | None = None,
        paint: Callable[[Part, str], str | None] = lambda part, code: None,
    ) -> bpy.types.Object:
        """The node name of the table with everything below it, hung below factory.

        without: branches of the tree to leave out here; their parts need a station() of their own. node_of: the node a
        part goes to (None: our factory does not have it). shift: how far it stands from its place in the CAD, mm. new_nodes: nodes that the table does not have, as (parent, place of the origin).
        paint: a palette colour for a CAD colour (first six digits) of a part, where COLOURS is wrong.
        """
        plan = {node: self.nodes[node] for node in self.below(name, without)}
        for added, (parent, at) in (new_nodes or {}).items():
            plan[added] = {"parent": parent, "at": at}
        of_node: dict[str, list[Part]] = {}
        for part in self.parts:
            target = node_of(part)
            if target in plan:
                of_node.setdefault(target, []).append(part)
                self._settled.add(part.name)
            elif target is None and part.node in plan:
                self._settled.add(part.name)
            elif part.node in plan and target not in self.nodes:
                raise RuntimeError(f"{name}: {part.name} ({part.article}) goes to {target}, which is no node")
        made: dict[str, bpy.types.Object] = {}
        for node, entry in plan.items():
            place = Matrix(entry["turn"]).to_4x4() if "turn" in entry else Matrix.Identity(4)
            place.translation = Vector(entry["at"]) * MM
            members = of_node.get(node)
            mesh = self._merge(node, members, place.inverted(), shift, paint) if members else None
            obj = bpy.data.objects.new(node, mesh)
            bpy.context.scene.collection.objects.link(obj)
            obj.matrix_world = factory.matrix_world @ place
            made[node] = obj
        bpy.context.view_layer.update()
        for node, entry in plan.items():
            kit.adopt(made[node], factory if node == name else made[entry["parent"]])
        made[name]["source"] = FROM_CAD
        return made[name]

    def below(self, name: str, without: tuple[str, ...] = ()) -> list[str]:
        """The node and everything below it, parents first."""
        found = [name]
        for node in found:
            found += [child for child, entry in self.nodes.items() if entry["parent"] == node and child not in without]
        return found

    def _clean(self, part: Part) -> bpy.types.Mesh:
        """The mesh of a part without the slivers of the export. Many parts share one."""
        source = part.mesh
        if source.name not in self._meshes:
            built = bmesh.new()
            built.from_mesh(source)
            bmesh.ops.remove_doubles(built, verts=built.verts, dist=1e-5 / part.matrix.median_scale)
            bmesh.ops.dissolve_limit(built, angle_limit=math.radians(FLAT_DEG), verts=built.verts, edges=built.edges, delimit={"MATERIAL"})
            mesh = bpy.data.meshes.new(source.name + "_clean")
            built.to_mesh(mesh)
            built.free()
            self._meshes[source.name] = mesh
        return self._meshes[source.name]

    def _merge(self, name: str, members: list[Part], to_node: Matrix, shift: Callable, paint: Callable) -> bpy.types.Mesh:
        colours: list[str] = []
        points, corners, sizes, slots = [], [], [], []
        first = 0
        for part in members:
            if part.article.startswith(SPRING):
                mesh, matrix, codes = _spring(part), to_node, ["999999"]
            else:
                mesh, matrix = self._clean(part), to_node @ part.matrix
                codes = [made.name.removeprefix("color_")[:6] for made in part.mesh.materials]
            moved = shift(part)
            if moved is not None:
                matrix = to_node @ Matrix.Translation(moved * MM) @ to_node.inverted() @ matrix
            co = np.empty(3 * len(mesh.vertices), np.float32)
            mesh.vertices.foreach_get("co", co)
            turn = np.array(matrix, np.float64)
            points.append(co.reshape(-1, 3) @ turn[:3, :3].T + turn[:3, 3])
            index, size, slot = np.empty(len(mesh.loops), np.int32), np.empty(len(mesh.polygons), np.int32), np.empty(len(mesh.polygons), np.int32)
            mesh.loops.foreach_get("vertex_index", index)
            mesh.polygons.foreach_get("loop_total", size)
            mesh.polygons.foreach_get("material_index", slot)
            if matrix.determinant() < 0:
                # A mirrored part would show its inside.
                index = np.concatenate([run[::-1] for run in np.split(index, np.cumsum(size)[:-1])])
            corners.append(index + first)
            sizes.append(size)
            table = []
            for code in codes:
                wanted = paint(part, code) or next((to for key, of, to in BY_ARTICLE if key in part.article and of == code), COLOURS.get(code))
                if wanted is None:
                    raise RuntimeError(f"{part.name} ({part.article}): CAD colour {code} has no colour of kit.PALETTE")
                if wanted not in colours:
                    colours.append(wanted)
                table.append(colours.index(wanted))
            slots.append(np.array(table, np.int32)[np.clip(slot, 0, len(table) - 1)])
            first += len(mesh.vertices)
        made = bpy.data.meshes.new(name)
        made.vertices.add(first)
        made.vertices.foreach_set("co", np.concatenate(points).astype(np.float32).ravel())
        index, size = np.concatenate(corners), np.concatenate(sizes)
        made.loops.add(len(index))
        made.loops.foreach_set("vertex_index", index)
        made.polygons.add(len(size))
        made.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(size)[:-1]]).astype(np.int32))
        for wanted in colours:
            made.materials.append(colour(wanted))
        made.polygons.foreach_set("material_index", np.concatenate(slots))
        made.update(calc_edges=True)
        made.validate()
        kit.shade(made, 35.0)
        return made


def _spring(part: Part, sides: int = 5, steps: int = 10) -> bpy.types.Mesh:
    """A helix in the box of the spring, metres in the frame of the factory."""
    size = part.high - part.low
    axis = max(range(3), key=lambda index: size[index])
    across = [index for index in range(3) if index != axis]
    wire = 0.35
    radius = min(size[index] for index in across) / 2 - wire
    turns = max(4, round(size[axis] / 3.0))
    centre = part.middle
    ring, faces = [], []
    count = turns * steps + 1
    for step in range(count):
        angle = 2 * math.pi * step / steps
        along = part.low[axis] + wire + (size[axis] - 2 * wire) * step / (count - 1)
        for side in range(sides):
            bend = 2 * math.pi * side / sides
            out = radius + wire * math.cos(bend)
            point = [0.0, 0.0, 0.0]
            point[axis] = along + wire * math.sin(bend)
            point[across[0]] = centre[across[0]] + out * math.cos(angle)
            point[across[1]] = centre[across[1]] + out * math.sin(angle)
            ring.append(tuple(value * MM for value in point))
            if step:
                a, b = (step - 1) * sides, step * sides
                faces.append((a + side, a + (side + 1) % sides, b + (side + 1) % sides, b + side))
    mesh = bpy.data.meshes.new("spring")
    mesh.from_pydata(ring, [], faces)
    return mesh
