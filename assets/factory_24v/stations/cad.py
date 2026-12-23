"""fischertechnik's CAD of the 9 V factory, part by part, and the nodes of the model made from it.

The file (Gesamtmodell_5_18_09.fbx) holds every brick, motor and axle as an object of its own, below a group that
is named after its article (32881_baustein_15, 153422_encodermotor_3). nodes.json says to which node of the model
each part belongs. A station module asks for its nodes with station() and says per part what is different on our
24 V factory: another node, another place, or not there at all. All parts of a node become one mesh, because a
browser draws one mesh faster than two hundred.

Lengths are millimetres in the frame of the factory (kit.py).
"""

import itertools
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
    **dict.fromkeys(("ffed19", "ffff00", "ffff80", "ffffaa", "ffffc0"), "ft_yellow"),
    **dict.fromkeys(("fedec2", "fcbc84"), "clear_plastic"),
    **dict.fromkeys(("0099ff", "3366cc"), "compressor"),
    **dict.fromkeys(("0000ff", "0000c0"), "ft_blue"),
    **dict.fromkeys(("339933", "008000", "00c000", "00ff00", "80ff80", "cbffa2"), "ft_green"),
    **dict.fromkeys(("e87108", "ba5b06", "ff7f00"), "wire_orange"),
    "ff00ff": "led_off",
    "cc9933": "brass",
}
# (part of the article, CAD colour) -> colour, where the article says more than the CAD colour.
BY_ARTICLE: tuple[tuple[str, str, str], ...] = (
    # 24 V encoder and mini motors are black cylinders in red housings (photos 02 and 04), not grey.
    ("encodermotor", "999999", "ft_black_motor"),
    ("MiniMotor", "999999", "ft_black_motor"),
    ("getriebe", "999999", "ft_black_motor"),
    ("feder", "999999", "steel"),
    # The barrels of the pneumatic cylinders are clear tubes in our factory; the red piston shows through.
    ("ylinder", "ffffff", "clear_plastic"),
    # The bulb of a light barrier stands behind the light that fittings.py draws.
    ("linsenlampe", "ffffff", "ft_white"),
    # Smooth plates; the ones with a groove down the middle (bauplatte_15_30_3_75_nut) are as dull as bricks.
    ("382", "ff0000", "ft_red_plate"),
    ("38464", "ff0000", "ft_red_plate"),
    ("31013", "ff0000", "ft_red_plate"),
    ("Rastkettenrad", "ff0000", "ft_red_gear"),
    ("ritzel", "ff0000", "ft_red_gear"),
    # Girders and struts: greyer than the bricks, with a wide sheen (photos 1 to 3).
    ("inkeltr", "404040", "ft_black_girder"),
    ("trebe", "404040", "ft_black_girder"),
    ("trebe", "666666", "ft_black_girder"),
    # The plates with the slots under the stations dip around every slot: their tops return 3 to 4 times the light of the black
    # bricks (photos 1 to 3).
    ("bauplatte_gros", "404040", "ft_plate"),
    ("grundpl", "404040", "ft_plate"),
    # The belts have black grooves and ridges that are worn bright (photos 1 and 3).
    ("raupenbelag", "000000", "ft_black_belt"),
    # The hose adapters are white plastic.
    ("35328", "c0c0c0", "ft_white"),
    ("sauger", "ffffff", "silicone"),
)
# Sockets for the plugs: silver rings in the black lamps, dark holes in the yellow sensors (photos 1 to 3). The CAD has a body
# for each, smaller than this, mm.
SOCKET = 5.2
SOCKETS = (("ampenstein", "404040", "steel"), ("162134_led", "404040", "steel"), ("36134_fototr", "cccccc", "hole_black"))
# Share of light that passes and index of refraction. Below 1 the rest would be white paint: a haze over piston and rod, which the
# barrels in photos 1 and 3 do not have. The page does not bend the light; a path tracer needs the true index for their streaks.
TRANSPARENT = {"clear_plastic": (1.0, 1.5)}

# Faces that lie in one plane within this angle become one: the export cuts flat faces into slivers.
FLAT_DEG = 1.0
# The CAD has every edge sharp, so bricks side by side look like one block. Real ones are rounded a little: the line of light or
# shadow along them is all one sees of a seam (photos 1 and 3). mm; shorter edges stay sharp, they are holes and pegs, and
# so do those below a share of the length of the part: 2400 edges of the slots in each base plate.
EDGE_ROUND, EDGE_LONG, EDGE_SHARE = 0.3, 4.0, 0.1
# An edge is a corner of a brick between these angles; flatter ones are the facets of a round face.
EDGE_FROM_DEG, EDGE_TO_DEG = 50.0, 130.0
SMOOTH_DEG = 35.0
# The CAD draws springs with 13 000 to 17 000 triangles each; ours are a helix of the same size. The second kind is the wire
# of a pneumatic cylinder: a body of one colour. (radius of the wire, length of a turn), mm.
SPRING, CYLINDER = "132875_feder", "Zylinder_mit_feder"
SPRING_WIRE, CYLINDER_WIRE = (0.35, 3.0), (0.2, 2.14)
# Its clear barrel: colour in the CAD, and a width between that of the bore (13) and that of the tube (14.6), mm.
BARREL, BARREL_BETWEEN = "color_ffffff", 14.0
# Worm module 1.5. The CAD draws its thread as thin discs; photos 1 and 2 show the thread of a gear. mm.
WORM = "schneckenteil1"
WORM_LEAD, WORM_CORE, WORM_TIP, WORM_FLANK_DEG = 1.5 * math.pi, 2.9, 5.7, 20.0
# Its axis (x, y) and its two ends (z) in the frame of its mesh, mm.
WORM_AXIS, WORM_ENDS = (-52.5, -82.561), (99.8, 129.8)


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
        self._meshes: dict[str, tuple[bpy.types.Mesh, np.ndarray]] = {}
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
        self.must_match(articles_with=(SPRING, CYLINDER, WORM, *(article for article, _, _ in (*BY_ARTICLE, *SOCKETS))))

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
        bpy.data.batch_remove([*{part.mesh for part in self.parts}, *(mesh for mesh, _ in self._meshes.values())])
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

    def _clean(self, part: Part) -> tuple[bpy.types.Mesh, np.ndarray]:
        """The mesh of a part as we draw it, in the frame of its CAD mesh, and the normal of each of its corners. Many parts
        share one: without the slivers of the export, with round edges, a spring and a worm drawn anew."""
        worm = part.article.startswith(WORM)
        key = part.name if worm else part.mesh.name
        if key not in self._meshes:
            unit = part.matrix.median_scale / MM
            narrow = None
            if worm:
                mesh = _worm(part, unit)
            elif _is_spring(part):
                mesh = _spring(part, unit)
            else:
                built = bmesh.new()
                built.from_mesh(part.mesh)
                bmesh.ops.remove_doubles(built, verts=built.verts, dist=0.01 / unit)
                bmesh.ops.dissolve_limit(built, angle_limit=math.radians(FLAT_DEG), verts=built.verts, edges=built.edges, delimit={"MATERIAL"})
                built, narrow = _round_edges(built, unit)
                if part.article.startswith(CYLINDER):
                    _bore_inwards(built, part, unit)
                mesh = bpy.data.meshes.new(key + "_clean")
                built.to_mesh(mesh)
                built.free()
            self._meshes[key] = mesh, kit.corner_normals(mesh, SMOOTH_DEG, narrow)
        return self._meshes[key]

    def _merge(self, name: str, members: list[Part], to_node: Matrix, shift: Callable, paint: Callable) -> bpy.types.Mesh:
        colours: list[str] = []
        points, normals, corners, sizes, slots = [], [], [], [], []
        first = 0
        for part in members:
            (mesh, normal), matrix = self._clean(part), to_node @ part.matrix
            codes = [made.name.removeprefix("color_")[:6] for made in part.mesh.materials]
            moved = shift(part)
            if moved is not None:
                matrix = to_node @ Matrix.Translation(moved * MM) @ to_node.inverted() @ matrix
            co = np.empty(3 * len(mesh.vertices), np.float32)
            mesh.vertices.foreach_get("co", co)
            turn = np.array(matrix, np.float64)
            points.append(co.reshape(-1, 3) @ turn[:3, :3].T + turn[:3, 3])
            normal = normal @ np.linalg.inv(turn[:3, :3])
            index, size, slot = np.empty(len(mesh.loops), np.int32), np.empty(len(mesh.polygons), np.int32), np.empty(len(mesh.polygons), np.int32)
            mesh.loops.foreach_get("vertex_index", index)
            mesh.polygons.foreach_get("loop_total", size)
            mesh.polygons.foreach_get("material_index", slot)
            if matrix.determinant() < 0:
                # A mirrored part would show its inside.
                ends = np.cumsum(size)
                turned = np.repeat(2 * ends - size - 1, size) - np.arange(len(index))
                index, normal = index[turned], normal[turned]
            corners.append(index + first)
            normals.append(normal)
            sizes.append(size)
            table = []
            for code in codes:
                rules = (*SOCKETS, *BY_ARTICLE) if max(part.high - part.low) < SOCKET else BY_ARTICLE
                wanted = paint(part, code) or next((to for key, of, to in rules if key in part.article and of == code), COLOURS.get(code))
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
        # validate() may drop a face; an attribute loses the same corners.
        kept = made.attributes.new("corner_normal", "FLOAT_VECTOR", "CORNER")
        kept.data.foreach_set("vector", np.concatenate(normals).astype(np.float32).ravel())
        made.validate()
        kept = made.attributes["corner_normal"]
        normal = np.empty(3 * len(made.loops), np.float32)
        kept.data.foreach_get("vector", normal)
        made.attributes.remove(kept)
        normal = normal.reshape(-1, 3)
        made.polygons.foreach_set("use_smooth", [True] * len(made.polygons))
        made.normals_split_custom_set(normal / np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-9))
        return made


def _round_edges(built: bmesh.types.BMesh, unit: float) -> tuple[bmesh.types.BMesh, np.ndarray]:
    """The brick with a narrow face along its long edges, and which faces those are. unit: mm per unit of the mesh."""
    from_angle, to_angle = math.radians(EDGE_FROM_DEG), math.radians(EDGE_TO_DEG)

    def broad(face: bmesh.types.BMFace, edge: bmesh.types.BMEdge) -> bool:
        """Not the tip of a tooth or a lip, which would be all rounding."""
        foot = edge.verts[0].co
        way = (edge.verts[1].co - foot).normalized()
        return any((vertex.co - foot).cross(way).length * unit > 4 * EDGE_ROUND for vertex in face.verts)

    corner = [
        edge
        for edge in built.edges
        if edge.is_manifold and edge.is_convex and from_angle < edge.calc_face_angle(0.0) < to_angle and all(broad(face, edge) for face in edge.link_faces)
    ]
    # The faces beside it cut a straight edge into pieces; what counts is the whole of it.
    whole = {edge: edge for edge in corner}

    def find(edge: bmesh.types.BMEdge) -> bmesh.types.BMEdge:
        while whole[edge] is not edge:
            edge = whole[edge]
        return edge

    for vertex in {vertex for edge in corner for vertex in edge.verts}:
        here = [(edge, (edge.other_vert(vertex).co - vertex.co).normalized()) for edge in vertex.link_edges if edge in whole]
        for (one, way), (two, other) in itertools.combinations(here, 2):
            if way.dot(other) < -0.9998:
                whole[find(one)] = find(two)
    length: dict[bmesh.types.BMEdge, float] = {}
    for edge in corner:
        length[find(edge)] = length.get(find(edge), 0.0) + edge.calc_length() * unit
    points = np.array([vertex.co for vertex in built.verts])
    size = (points.max(0) - points.min(0)) * unit
    long = [edge for edge in corner if length[find(edge)] >= max(EDGE_LONG, EDGE_SHARE * size.max())]
    plain = np.zeros(len(built.faces), bool)
    if not long or size.min() < 6 * EDGE_ROUND:
        return built, plain
    sharp = built.copy()
    volume, open_edges = built.calc_volume(signed=True), sum(not edge.is_manifold for edge in built.edges)
    narrow = bmesh.ops.bevel(built, geom=long, offset=EDGE_ROUND / unit, offset_type="OFFSET", segments=1, profile=0.5, affect="EDGES", clamp_overlap=False)
    # Where two edges are closer than the rounding, the new faces fold over: such a part stays as it is.
    if abs(built.calc_volume(signed=True) / volume - 1.0) > 0.04 or sum(not edge.is_manifold for edge in built.edges) > open_edges:
        built.free()
        return sharp, plain
    sharp.free()
    made = set(narrow["faces"])
    return built, np.array([face in made for face in built.faces])


def _bore_inwards(built: bmesh.types.BMesh, part: Part, unit: float) -> None:
    """Turns the wall of the bore to the axis. In the CAD it looks outwards like the tube round it, so one would see the near
    side twice and never the far one, which mirrors the lamps a second time, below the rod (photo 3)."""
    built.faces.index_update()
    for piece in kit.patches(built, lambda face, other: face.material_index == other.material_index):
        low, high = box_of([vertex.co * unit for face in piece for vertex in face.verts])
        if part.mesh.materials[piece[0].material_index].name.startswith(BARREL) and sorted(high - low)[1] < BARREL_BETWEEN:
            for face in piece:
                face.normal_flip()


def _worm(part: Part, unit: float, sides: int = 24) -> bpy.types.Mesh:
    """A worm with the thread of a gear. The thread is counted along its axis in the factory, so that the pieces of a row go on
    in each other."""
    turned = part.matrix.to_3x3().normalized()
    way = turned @ Vector((0.0, 0.0, 1.0))
    across = min((Vector((1.0, 0.0, 0.0)), Vector((0.0, 1.0, 0.0)), Vector((0.0, 0.0, 1.0))), key=lambda axis: abs(axis.dot(way)))
    zero = turned.inverted() @ across
    (x, y), (low, high) = WORM_AXIS, WORM_ENDS
    # Where the thread is at the direction from which its turns are counted, in turns.
    begin = math.atan2(zero.y, zero.x) / (2.0 * math.pi) + (part.matrix @ (Vector((x, y, 0.0)) / unit) / MM).dot(way) / WORM_LEAD
    slope = (WORM_TIP - WORM_CORE) * math.tan(math.radians(WORM_FLANK_DEG))
    land = 0.27 * WORM_LEAD
    profile = ((0.0, WORM_TIP), (land, WORM_TIP), (land + slope, WORM_CORE), (WORM_LEAD - slope, WORM_CORE))
    first, last = math.floor((low / WORM_LEAD + begin - 1.0) * sides), math.ceil((high / WORM_LEAD + begin) * sides)
    points, faces = [], []
    for step in range(first, last + sides + 1):
        angle = 2.0 * math.pi * step / sides
        for along, radius in profile:
            z = (step / sides - begin) * WORM_LEAD + along
            points.append(Vector((x + radius * math.cos(angle), y + radius * math.sin(angle), min(max(z, low), high))) / unit)
    for step in range(last - first):
        for place in range(len(profile)):
            a, b = step * len(profile) + place, (step + 1) * len(profile) + place
            # The next turn begins where this one ends.
            c, d = (a + 1, b + 1) if place + 1 < len(profile) else (a + 1 + (sides - 1) * len(profile), b + 1 + (sides - 1) * len(profile))
            if len({points[corner].z for corner in (a, b, c, d)}) > 1:
                faces.append((a, b, d, c))
    mesh = bpy.data.meshes.new("worm")
    mesh.from_pydata(points, [], faces)
    return mesh


def _is_spring(part: Part) -> bool:
    return part.article.startswith(SPRING) or (part.article.startswith(CYLINDER) and len(part.mesh.materials) == 1)


def _spring(part: Part, unit: float, sides: int = 5, steps: int = 10) -> bpy.types.Mesh:
    """A helix in the box of the spring."""
    low, high = box_of([vertex.co * unit for vertex in part.mesh.vertices])
    size, centre = high - low, (low + high) / 2
    axis = max(range(3), key=lambda index: size[index])
    across = [index for index in range(3) if index != axis]
    wire, turn = CYLINDER_WIRE if part.article.startswith(CYLINDER) else SPRING_WIRE
    radius = min(size[index] for index in across) / 2 - wire
    count = max(4, round(size[axis] / turn)) * steps + 1
    ring, faces = [], []
    for step in range(count):
        angle = 2 * math.pi * step / steps
        along = low[axis] + wire + (size[axis] - 2 * wire) * step / (count - 1)
        for side in range(sides):
            bend = 2 * math.pi * side / sides
            out = radius + wire * math.cos(bend)
            point = Vector()
            point[axis] = along + wire * math.sin(bend)
            point[across[0]] = centre[across[0]] + out * math.cos(angle)
            point[across[1]] = centre[across[1]] + out * math.sin(angle)
            ring.append(point / unit)
            if step:
                a, b = (step - 1) * sides, step * sides
                faces.append((a + side, a + (side + 1) % sides, b + (side + 1) % sides, b + side))
    mesh = bpy.data.meshes.new("spring")
    mesh.from_pydata(ring, [], faces)
    return mesh
