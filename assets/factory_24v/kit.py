"""Drawing helpers shared by the parts of the factory model.

Every length a caller gives is in millimetres, in the frame of the parent
object. Blender data is in metres; the helpers convert. A helper that a second
module needs moves here; one with a single user stays with it. The smooth
curves are in curves.py, the places of the parts in layout.py.

Colours are names of PALETTE. A part that needs a new colour adds it there,
so that one plastic has one colour in the whole model.
"""

import itertools
import math
from collections.abc import Callable, Sequence
from pathlib import Path

import bmesh
import bpy
import curves
import numpy as np
from mathutils import Matrix, Vector

REPO_ROOT = Path(__file__).resolve().parents[2]

MM = 0.001

FROM_CAD = "fischertechnik CAD of the 9 V factory"
FROM_PHOTOS = "drawn from photos of our factory; shape simplified, position good to a few centimetres"
FROM_DATA_SHEET = "drawn from the data sheet of the part; position from photos of our factory"

Point = Sequence[float]

# name: (sRGB hex, metallic, roughness, emission strength). A hex value is the
# colour of the material, not of a pixel: it is fitted on photos 1, 2 and 3
# together with the light of studio.py (docs/factory_model/look.md).
PALETTE: dict[str, tuple[str, float, float, float]] = {
    "ft_red": ("#9c2320", 0.0, 0.28, 0.0),
    "ft_black": ("#0a0a0c", 0.0, 0.34, 0.0),
    "ft_grey": ("#9a9c9e", 0.0, 0.4, 0.0),
    "ft_yellow": ("#bb8c2a", 0.0, 0.35, 0.0),
    "ft_green": ("#437855", 0.0, 0.35, 0.0),
    "ft_blue": ("#1456b8", 0.0, 0.3, 0.0),
    "ft_white": ("#cecdc7", 0.0, 0.35, 0.0),
    "aluminium": ("#b9bbbe", 1.0, 0.32, 0.0),
    "steel": ("#8d8f92", 1.0, 0.25, 0.0),
    "brass": ("#b08d3c", 1.0, 0.3, 0.0),
    "tray": ("#b9bab8", 0.0, 0.55, 0.0),
    "rubber": ("#101011", 0.0, 0.85, 0.0),
    "black_plate": ("#0b0b0c", 0.0, 0.35, 0.0),
    "plc_housing": ("#55606b", 0.0, 0.5, 0.0),
    "plc_front": ("#8f9aa3", 0.0, 0.5, 0.0),
    "plc_label": ("#d5d9dc", 0.0, 0.6, 0.0),
    "terminal": ("#d9d6cb", 0.0, 0.6, 0.0),
    "plc_flap": ("#818d98", 0.0, 0.45, 0.0),
    "plc_dark": ("#3a3f46", 0.0, 0.55, 0.0),
    "plc_hole": ("#0f1012", 0.0, 0.8, 0.0),
    "terminal_grey": ("#8e9294", 0.0, 0.6, 0.0),
    "siemens_petrol": ("#1f8f99", 0.0, 0.5, 0.0),
    "plc_code_blue": ("#3f7fe6", 0.0, 0.4, 0.0),
    # Siemens blue-grey. Upper fronts between photo 1 (138, 157, 178) and photo 2 (171, 178, 188), read against
    # the board and renders from the same cameras; the grid below them is the same plastic in its own shade.
    "plc_light": ("#8b99a9", 0.0, 0.5, 0.0),
    "plc_anthracite": ("#505a64", 0.0, 0.55, 0.0),
    # Between the lit fronts of photos 1 and 2 (138, 157, 178 and 171, 178, 188), the studio picture of the same PLC
    # (105, 125, 145) and the colour in the Siemens files (89, 101, 112).
    "plc_blue_grey": ("#74838f", 0.0, 0.5, 0.0),
    # Blue single wires of the PLC in photo 2, lighter than the blue of the flat cables.
    "plc_wire_blue": ("#2a72c2", 0.0, 0.5, 0.0),
    # The wire entries of the light BaseUnits are shaded grey in photo 2, not black.
    "terminal_hole": ("#75746e", 0.0, 0.8, 0.0),
    # Zinc-plated mounting rail: beige grey at its open end in photo 2.
    "rail_zinc": ("#aaa598", 0.7, 0.35, 0.0),
    # Single wires of the PLC in photo 2: a light orange brown and a brick red.
    "plc_wire_brown": ("#b06a35", 0.0, 0.5, 0.0),
    "plc_wire_red": ("#b5391f", 0.0, 0.5, 0.0),
    "wire_orange": ("#b5601e", 0.0, 0.5, 0.0),
    "wire_white": ("#cfd0cb", 0.0, 0.5, 0.0),
    "wire_red": ("#c21f1f", 0.0, 0.5, 0.0),
    "wire_blue": ("#1d50b0", 0.0, 0.5, 0.0),
    "wire_green": ("#1f8a3a", 0.0, 0.5, 0.0),
    "wire_yellow": ("#cf9f30", 0.0, 0.5, 0.0),
    "wire_brown": ("#854d2e", 0.0, 0.5, 0.0),
    "wire_violet": ("#6d3a9c", 0.0, 0.5, 0.0),
    "wire_grey": ("#8a8c8f", 0.0, 0.5, 0.0),
    "wire_black": ("#161618", 0.0, 0.5, 0.0),
    "ribbon_grey": ("#b4b6b8", 0.0, 0.55, 0.0),
    # Flat cable as cables.py draws it: PVC with a slight gloss, lighter than the tray in photo 1 and in the
    # official top-down photo; the dark line between two pairs of conductors; the red conductor 1.
    "ribbon_flat": ("#b6bcb8", 0.0, 0.36, 0.0),
    "ribbon_groove": ("#a2a7a5", 0.0, 0.45, 0.0),
    "ribbon_mark": ("#b9666a", 0.0, 0.4, 0.0),
    # Wires and strands of the stations: paler and warmer than the PLC wiring. Peaks across the packs at the warehouse and
    # the sorting line in photos 1 and 3.
    "coded_brown": ("#8a4a30", 0.0, 0.45, 0.0),
    "coded_red": ("#b0502c", 0.0, 0.45, 0.0),
    "coded_orange": ("#cc7f3a", 0.0, 0.45, 0.0),
    "coded_yellow": ("#d8b05c", 0.0, 0.45, 0.0),
    "coded_green": ("#6f9160", 0.0, 0.45, 0.0),
    "coded_blue": ("#36568a", 0.0, 0.45, 0.0),
    "coded_violet": ("#544c6a", 0.0, 0.45, 0.0),
    "coded_grey": ("#99948f", 0.0, 0.45, 0.0),
    "coded_white": ("#dcd7cb", 0.0, 0.45, 0.0),
    "coded_black": ("#28221e", 0.0, 0.45, 0.0),
    # Strands of the colour coded flat cables: from the medians of seven places in photos 1, 2 and 3 against renders of the
    # same views (look.md). Orange, red and yellow are paler than a single wire, blue and violet darker; PVC with a gloss.
    "strand_brown": ("#98684a", 0.0, 0.3, 0.0),
    "strand_red": ("#c67246", 0.0, 0.3, 0.0),
    "strand_orange": ("#ce9a5e", 0.0, 0.3, 0.0),
    "strand_yellow": ("#ecce8a", 0.0, 0.3, 0.0),
    "strand_green": ("#6a8860", 0.0, 0.3, 0.0),
    "strand_blue": ("#285076", 0.0, 0.3, 0.0),
    "strand_violet": ("#433f56", 0.0, 0.3, 0.0),
    "strand_grey": ("#99948f", 0.0, 0.3, 0.0),
    "strand_white": ("#f0f0ec", 0.0, 0.3, 0.0),
    "strand_black": ("#241e1c", 0.0, 0.3, 0.0),
    # Plugs of the stations, the same plastic as ft_green: median of nine places in photos 1 and 3 against renders of the
    # same views (look.md), and darker than that, because faces in shade are darker in the photos than in the renders.
    "plug_green": ("#437855", 0.0, 0.4, 0.0),
    # Print on the grey cables: faded, not black (photos 2 and 3).
    "ribbon_print": ("#6f7274", 0.0, 0.5, 0.0),
    "hose_blue": ("#244b92", 0.0, 0.3, 0.0),
    "circuit_board": ("#1c6b34", 0.0, 0.4, 0.0),
    "solder": ("#c9cbcc", 1.0, 0.4, 0.0),
    "chip": ("#1b1b1e", 0.0, 0.5, 0.0),
    "connector": ("#202023", 0.0, 0.5, 0.0),
    "led_green": ("#35ff5a", 0.0, 0.3, 6.0),
    "led_red": ("#ff2a1f", 0.0, 0.3, 6.0),
    "led_yellow": ("#ffc21f", 0.0, 0.3, 6.0),
    "led_blue": ("#2f7dff", 0.0, 0.3, 6.0),
    # Lamps on the camera station (photos 1 to 3): two caps lit by the bulb inside, clear amber and clear red dark. A cap takes
    # most of the light of its bulb, so the bulb is stronger than an LED.
    "lamp_bulb": ("#fff0d8", 0.0, 0.3, 25.0),
    "lamp_green_lit": ("#78e08a", 0.0, 0.15, 0.2),
    "lamp_red_lit": ("#b8281e", 0.0, 0.15, 0.12),
    "lamp_amber": ("#c47a0c", 0.0, 0.15, 0.0),
    "lamp_red": ("#a81c26", 0.0, 0.15, 0.0),
    "led_off": ("#5d6a5f", 0.0, 0.4, 0.0),
    "screen_blue": ("#3f7fe0", 0.0, 0.2, 1.5),
    "screen_off": ("#0d1016", 0.0, 0.1, 0.0),
    "compressor": ("#0b61c3", 0.0, 0.4, 0.0),
    "router_white": ("#dcdfd9", 0.0, 0.4, 0.0),
    "print_black": ("#101012", 0.0, 0.6, 0.0),
    "print_white": ("#d2d0ca", 0.0, 0.6, 0.0),
    "logo_red": ("#841c1e", 0.0, 0.5, 0.0),
    "logo_blue": ("#0e3b6c", 0.0, 0.5, 0.0),
    "screen_light_blue": ("#2f68c4", 0.0, 0.2, 0.35),
    "screen_ink": ("#c9dcfb", 0.0, 0.3, 0.6),
    "glass_black": ("#060608", 0.0, 0.06, 0.0),
    "tray_laminate": ("#9a9b92", 0.0, 0.42, 0.0),
    # Clear film on the board: in photos 1 and 2 only its gloss tells it from the laminate.
    "sticker_film": ("#9c9d94", 0.0, 0.38, 0.0),
    # Hard foam of the case: dark grey, lighter than the black plates in photos 1, 2 and 5.
    "case_foam": ("#373839", 0.0, 0.95, 0.0),
    # Adapter boards: dark blue-green between the pads in photos 1 and 2, not the lawn green of "circuit_board".
    "adapter_pcb": ("#316b55", 0.0, 0.35, 0.0),
    # Tinned pads and vias: a bright pale gold in photo 1; not metallic, a mirror would turn them dark.
    "solder_pad": ("#b4baa2", 0.0, 0.35, 0.0),
    # Glossy front of the travel router (photo 1): it mirrors the dark rack, so it reads darker than its white shell.
    "router_face": ("#aea6a2", 0.0, 0.08, 0.0),
    # The same front in photos 1 and 3, away from reflections: warm dark grey, (100, 88, 86) and (112, 106, 102).
    "router_front": ("#6a625f", 0.0, 0.12, 0.0),
    "puck_white": ("#e8e9e6", 0.0, 0.18, 0.0),
    "puck_red": ("#b5463b", 0.0, 0.18, 0.0),
    "puck_blue": ("#2075d2", 0.0, 0.18, 0.0),
    "ft_dark_grey": ("#232426", 0.0, 0.45, 0.0),
    # Mirror round the bulb of a light barrier: photos 1 and 3 show it blue white, its bulb burnt out.
    "lamp_mirror": ("#8fa0d8", 0.0, 0.2, 0.8),
    "led_white": ("#f2f5ff", 0.0, 0.3, 5.0),
    "sensor_green": ("#5a9a3a", 0.0, 0.45, 0.0),
    "clear_plastic": ("#e4e6e8", 0.0, 0.12, 0.0),
    # The two cords of the warehouse conveyor: dark red brown rubber (photo 2, web still 9xes 2:55).
    "belt_cord": ("#3b1713", 0.0, 0.55, 0.0),
    # Anodised profiles read as light satin silver in every photo, brighter than bare "aluminium" in a dim room.
    "aluminium_profile": ("#b6b5b1", 0.6, 0.38, 0.0),
    # Cores in the motor leads of the gripper: a mid grey between the frames of the camera and the web picture.
    "ferrite": ("#5f6568", 0.0, 0.5, 0.0),
    # Plated steel frame of the 24 V solenoid valves: bright satin silver in photo 05, not a dark mirror.
    "valve_frame": ("#d6d8da", 0.6, 0.32, 0.0),
}

def _linear(channel: float) -> float:
    return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4


def material(name: str) -> bpy.types.Material:
    found = bpy.data.materials.get(name)
    if found is not None:
        return found
    colour, metallic, roughness, emission = PALETTE[name]
    red, green, blue = (_linear(int(colour[index : index + 2], 16) / 255.0) for index in (1, 3, 5))
    made = bpy.data.materials.new(name)
    made.use_nodes = True
    shader = made.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (red, green, blue, 1.0)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    if emission > 0.0:
        shader.inputs["Emission Color"].default_value = (red, green, blue, 1.0)
        shader.inputs["Emission Strength"].default_value = emission
    return made


def group(
    name: str,
    parent: bpy.types.Object,
    source: str,
    at: Point = (0.0, 0.0, 0.0),
    turn_deg: float = 0.0,
) -> bpy.types.Object:
    """An empty at a point of the frame of parent, turned about Z. Its children are drawn in its frame."""
    node = bpy.data.objects.new(name, None)
    node.empty_display_size = 0.02
    bpy.context.scene.collection.objects.link(node)
    node.parent = parent
    node.location = Vector(at) * MM
    node.rotation_euler = (0.0, 0.0, math.radians(turn_deg))
    node["source"] = source
    bpy.context.view_layer.update()
    return node


def shade(mesh: bpy.types.Mesh, sharp_above_deg: float = 40.0) -> None:
    """Round faces look round and edges stay edges."""
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.set_sharp_from_angle(angle=math.radians(sharp_above_deg))


def add(
    name: str,
    parent: bpy.types.Object,
    mesh: bpy.types.Mesh,
    colours: str | Sequence[str],
) -> bpy.types.Object:
    """Put a mesh in the scene below parent. Faces pick a colour by their material_index."""
    if not mesh.polygons:
        # The exporter leaves such a node out of the file with no more than a warning.
        raise ValueError(f"{name}, below {parent.name}: the mesh has no faces")
    for colour in (colours,) if isinstance(colours, str) else colours:
        mesh.materials.append(material(colour))
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    return obj


def from_bmesh(name: str, built: bmesh.types.BMesh, smooth: bool = False) -> bpy.types.Mesh:
    """Take a bmesh drawn in millimetres into a mesh in metres."""
    bmesh.ops.scale(built, vec=(MM, MM, MM), verts=built.verts)
    mesh = bpy.data.meshes.new(name)
    built.to_mesh(mesh)
    built.free()
    if smooth:
        shade(mesh)
    return mesh


def box(
    name: str,
    parent: bpy.types.Object,
    low: Point,
    high: Point,
    colour: str,
    bevel: float = 0.0,
) -> bpy.types.Object:
    """A box between two corners. A bevel of half a millimetre is what makes plastic catch the light."""
    size = Vector(high) - Vector(low)
    built = bmesh.new()
    bmesh.ops.create_cube(built, size=1.0)
    bmesh.ops.scale(built, vec=size, verts=built.verts)
    bmesh.ops.translate(built, vec=(Vector(low) + Vector(high)) / 2, verts=built.verts)
    bevel = min(bevel, 0.45 * min(abs(value) for value in size))
    if bevel > 0.0:
        bmesh.ops.bevel(built, geom=built.edges[:], offset=bevel, segments=2, affect="EDGES", profile=0.5)
    return add(name, parent, from_bmesh(name, built, smooth=bevel > 0.0), colour)


def boxes(name: str, parent: bpy.types.Object, corners: Sequence[tuple[Point, Point]], colour: str) -> bpy.types.Object:
    """Many small boxes, given by two corners each, as one mesh; a node per solder pad would bloat the glTF."""
    built = bmesh.new()
    for low, high in corners:
        made = bmesh.ops.create_cube(built, size=1.0)["verts"]
        bmesh.ops.scale(built, vec=Vector(high) - Vector(low), verts=made)
        bmesh.ops.translate(built, vec=(Vector(low) + Vector(high)) / 2, verts=made)
    return add(name, parent, from_bmesh(name, built), colour)


def rounded_rectangle(low: Point, high: Point, radius: float, steps: int = 4, start_deg: int = 0) -> list[tuple[float, float]]:
    """Counter-clockwise outline between two corners. Every corner has steps + 1 points, so two outlines with equal
    steps pair up. It starts at the corner whose arc begins at start_deg: 0 is the one at high, -90 the one before it."""
    corners = {
        0: (high[0] - radius, high[1] - radius),
        90: (low[0] + radius, high[1] - radius),
        180: (low[0] + radius, low[1] + radius),
        270: (high[0] - radius, low[1] + radius),
    }
    outline = []
    for quarter in range(4):
        start = start_deg + 90 * quarter
        x, y = corners[start % 360]
        for step in range(steps + 1):
            angle = math.radians(start + 90.0 * step / steps)
            outline.append((x + radius * math.cos(angle), y + radius * math.sin(angle)))
    return outline


def cylinder(
    name: str,
    parent: bpy.types.Object,
    start: Point,
    end: Point,
    radius: float,
    colour: str,
    segments: int = 32,
    end_radius: float | None = None,
) -> bpy.types.Object:
    """A cylinder, or a cone when end_radius differs, between two points on its axis."""
    axis = Vector(end) - Vector(start)
    built = bmesh.new()
    bmesh.ops.create_cone(
        built,
        cap_ends=True,
        segments=segments,
        radius1=radius,
        radius2=radius if end_radius is None else end_radius,
        depth=axis.length,
    )
    turn = Vector((0.0, 0.0, 1.0)).rotation_difference(axis.normalized()).to_matrix().to_4x4()
    bmesh.ops.transform(
        built,
        matrix=Matrix.Translation((Vector(start) + Vector(end)) / 2) @ turn,
        verts=built.verts,
    )
    return add(name, parent, from_bmesh(name, built, smooth=True), colour)


def prism(
    name: str,
    parent: bpy.types.Object,
    outline: Sequence[Point],
    z_low: float,
    z_high: float,
    colour: str,
) -> bpy.types.Object:
    """A flat outline in XY, given counter-clockwise, pulled up from z_low to z_high."""
    built = bmesh.new()
    face = built.faces.new([built.verts.new((x, y, z_low)) for x, y in outline])
    pulled = bmesh.ops.extrude_face_region(built, geom=[face])
    bmesh.ops.translate(
        built,
        vec=(0.0, 0.0, z_high - z_low),
        verts=[item for item in pulled["geom"] if isinstance(item, bmesh.types.BMVert)],
    )
    bmesh.ops.recalc_face_normals(built, faces=built.faces[:])
    return add(name, parent, from_bmesh(name, built), colour)


def tube(
    name: str,
    parent: bpy.types.Object,
    points: Sequence[Point],
    radius: float,
    colour: str,
    sides: int = 8,
    step: float | None = None,
) -> bpy.types.Object:
    """A round cable or hose on a smooth curve through the points."""
    path, _ = curves.uniform(points, step or max(2.0, 2.0 * radius))
    tangents = curves.tangents(path)
    # The ring is carried along the path without twist; a fixed "up" would flip where the cable runs straight up.
    across = tangents[0].orthogonal().normalized()
    built = bmesh.new()
    rings = []
    for centre, tangent in zip(path, tangents):
        across = (across - across.dot(tangent) * tangent).normalized()
        other = tangent.cross(across)
        rings.append(
            [
                built.verts.new(
                    centre
                    + radius * (math.cos(2 * math.pi * side / sides) * across + math.sin(2 * math.pi * side / sides) * other)
                )
                for side in range(sides)
            ]
        )
    for before, after in itertools.pairwise(rings):
        for side in range(sides):
            built.faces.new((before[side], before[(side + 1) % sides], after[(side + 1) % sides], after[side]))
    built.faces.new(reversed(rings[0]))
    built.faces.new(rings[-1])
    return add(name, parent, from_bmesh(name, built, smooth=True), colour)


def flex_tube(
    name: str,
    parent: bpy.types.Object,
    points: Sequence[Point],
    riding: Sequence[tuple[str, Point]],
    radius: float,
    colour: str,
    sides: int = 8,
    step: float | None = None,
) -> bpy.types.Object:
    """A tube that bends when the joints move (docs/factory_model/parts/pneumatics.md).

    points: its course in the pose of the part file, in the frame of parent. riding: the control points from which a
    viewer draws it again in every pose, each as (node that it moves with, its place in the frame of that node).
    """
    made = tube(name, parent, points, radius, colour, sides, step)
    made["flex_radius_mm"] = radius
    # ID properties take no mixed lists, so each point is a small record.
    made["flex_points"] = [{"node": node, "mm": [round(value, 2) for value in place]} for node, place in riding]
    return made


def ribbon(
    name: str,
    parent: bpy.types.Object,
    points: Sequence[Point],
    width: float,
    colours: str | Sequence[str],
    normals: Sequence[Point] | None = None,
    thickness: float = 1.0,
    step: float = 4.0,
) -> bpy.types.Object:
    """A flat cable on a smooth curve through the points.

    normals says, for every given point, which way the flat side faces
    there (default: up). Between two points the cable turns evenly from one
    to the other, which is how a twist or a fold is drawn. With several
    colours the cable has that many strands side by side.
    """
    strands = (colours,) if isinstance(colours, str) else tuple(colours)
    hints = [Vector(normal).normalized() for normal in (normals or [(0.0, 0.0, 1.0)] * len(points))]
    if len(hints) != len(points):
        raise ValueError("ribbon: one normal for every point")
    path, where = curves.uniform(points, step)
    tangents = curves.tangents(path)
    built = bmesh.new()
    rows = []
    for centre, tangent, at in zip(path, tangents, where):
        span = min(int(at), len(hints) - 2)
        facing = hints[span].lerp(hints[span + 1], at - span)
        facing = facing - facing.dot(tangent) * tangent
        # A cable that runs along its own normal has no side to face; it keeps the last one.
        facing = facing.normalized() if facing.length > 1e-6 else rows[-1][1]
        side = tangent.cross(facing).normalized()
        rows.append((centre, facing, side))
    half = thickness / 2
    for strand in range(len(strands)):
        left = -width / 2 + width * strand / len(strands)
        right = -width / 2 + width * (strand + 1) / len(strands)
        rings = [
            [
                built.verts.new(centre + left * side - half * facing),
                built.verts.new(centre + right * side - half * facing),
                built.verts.new(centre + right * side + half * facing),
                built.verts.new(centre + left * side + half * facing),
            ]
            for centre, facing, side in rows
        ]
        for before, after in itertools.pairwise(rings):
            for corner in range(4):
                face = built.faces.new(
                    (before[corner], before[(corner + 1) % 4], after[(corner + 1) % 4], after[corner])
                )
                face.material_index = strand
        built.faces.new(reversed(rings[0])).material_index = strand
        built.faces.new(rings[-1]).material_index = strand
    return add(name, parent, from_bmesh(name, built, smooth=True), strands)


def text(
    name: str,
    parent: bpy.types.Object,
    body: str,
    at: Point,
    size: float,
    colour: str,
    turn_deg: Point = (0.0, 0.0, 0.0),
    align: str = "CENTER",
    depth: float = 0.15,
    shear: float = 0.0,
    bold: float = 0.0,
    resolution: int | None = None,
) -> bpy.types.Object:
    """Raised lettering, or a flat print with depth 0. Unturned it lies in XY and reads from +Z.

    size is the height of a capital. bold thickens the strokes by that many mm. resolution: pieces of each curve of a
    letter, by default as many as can be seen.
    """
    curve = bpy.data.curves.new(name, "FONT")
    curve.body = body
    # The size of a font is that of its em box; a capital of the built-in font is 0.72 of it.
    curve.size = size / 0.72 * MM
    curve.align_x = align
    curve.align_y = "CENTER"
    curve.extrude = depth * MM / 2
    curve.shear = shear
    curve.offset = bold * MM
    # Thickened strokes would run into each other; the gap between letters grows with them.
    curve.space_character = 1.0 + 2.5 * bold / size
    # Blender cuts each curve of a letter into 12 pieces; nobody sees that on a print of a few millimetres.
    curve.resolution_u = resolution or (2 if size < 4.0 else 4)
    drawn = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(drawn)
    mesh = bpy.data.meshes.new_from_object(drawn.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(drawn)
    bpy.data.curves.remove(curve)
    mesh.materials.clear()
    obj = add(name, parent, mesh, colour)
    obj.location = Vector(at) * MM
    obj.rotation_euler = tuple(math.radians(angle) for angle in turn_deg)
    return obj


def patches(built: bmesh.types.BMesh, joined: Callable[[bmesh.types.BMFace, bmesh.types.BMFace], bool]) -> list[list[bmesh.types.BMFace]]:
    """The faces in groups: two faces with a common edge are in one group where joined says so."""
    seen: set[int] = set()
    found = []
    for first in built.faces:
        if first.index in seen:
            continue
        seen.add(first.index)
        patch, stack = [], [first]
        while stack:
            face = stack.pop()
            patch.append(face)
            for edge in face.edges:
                for other in edge.link_faces:
                    if other.index not in seen and joined(face, other):
                        seen.add(other.index)
                        stack.append(other)
        found.append(patch)
    return found


def world_points(obj: bpy.types.Object) -> np.ndarray:
    return np.array([obj.matrix_world @ vertex.co for vertex in obj.data.vertices])


def move(obj: bpy.types.Object, transform: Matrix) -> None:
    obj.matrix_world = transform @ obj.matrix_world
    bpy.context.view_layer.update()


def adopt(child: bpy.types.Object, parent: bpy.types.Object) -> None:
    """Make parent the parent of child without moving child."""
    world = child.matrix_world.copy()
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()
    child.matrix_world = world
    bpy.context.view_layer.update()


def empty(name: str, parent: bpy.types.Object | None, location: Vector) -> bpy.types.Object:
    """An empty at a point of the world; with a parent, adopted by it."""
    node = bpy.data.objects.new(name, None)
    node.empty_display_size = 0.02
    bpy.context.scene.collection.objects.link(node)
    node.location = location
    bpy.context.view_layer.update()
    if parent is not None:
        adopt(node, parent)
    return node
