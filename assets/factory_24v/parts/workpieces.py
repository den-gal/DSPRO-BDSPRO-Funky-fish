"""WORKPIECES: the pucks of the factory and the containers they lie in.

A full high-bay warehouse holds nine black containers, each with a puck. Every container and every puck is a node of its own, with its origin
at the centre of its underside, because the digital twin moves them.
Slots are named as the PLC and the stock messages name them: rows A (top)
to C, columns 1 (next to the conveyor, -Y) to 3 (back, +Y).
"""

import math

import bmesh
import bpy
from mathutils import Vector

import kit
from kit import MM

# Sizes from the fischertechnik parts list (manuals): workpiece 26 x 14 mm
# with lid, NFC tag 22 mm; warehouse container art. 160551, 29.5 x 29.5 x 17.5.
PUCK_DIAMETER = 26.0
PUCK_HEIGHT = 14.0
NFC_TAG_DIAMETER = 22.0
CONTAINER_SIDE = 29.5
CONTAINER_HEIGHT = 17.5
CONTAINER_WALL = 1.25
# The puck stands about 3 to 4 mm proud of the rim in photo 2, so it does not lie
# on the bottom of the container but on a bed this high (read off the photo).
CONTAINER_BED = 7.0

# Measured on the CAD node HBWBay (fischertechnik CAD of the 9 V factory):
# every bay has a pair of red supports, x[-253.8,-223.8], with 60 degree
# blocks on top whose bases leave a 30 mm gap; the container stands on the
# 5 mm red strips below them. Bay centres in Y are midway between the pair.
RACK_X = -238.8
# Column 1 is next to the conveyor, as the PLC counts (joints.HBW_COLUMN_COUNTS).
COLUMN_Y = {1: -50.7, 2: 39.3, 3: 129.3}
# Top of the red strips, where the underside of the container rests.
ROW_Z = {"A": 273.6, "B": 220.1, "C": 160.1}

# The stock before the recorded white order (f/i/stock, datasets/recorded/order_white_20261130). C1 was empty
# there; red fills it, so that the rack holds three of each colour.
STOCK = {
    "A1": "white", "A2": "white", "A3": "white",
    "B1": "blue", "B2": "red", "B3": "red",
    "C1": "red", "C2": "blue", "C3": "blue",
}


def container_mesh() -> bpy.types.Mesh:
    """An open box with the walls and a raised bed, one closed mesh."""
    half = CONTAINER_SIDE / 2
    built = bmesh.new()
    bmesh.ops.create_cube(built, size=1.0)
    bmesh.ops.scale(built, vec=(CONTAINER_SIDE, CONTAINER_SIDE, CONTAINER_HEIGHT), verts=built.verts)
    bmesh.ops.translate(built, vec=(0.0, 0.0, CONTAINER_HEIGHT / 2), verts=built.verts)
    top = next(face for face in built.faces if face.normal.z > 0.5)
    # The inset leaves the old top face as the inner one; lowered, it is the bed.
    bmesh.ops.inset_individual(built, faces=[top], thickness=CONTAINER_WALL)
    bmesh.ops.translate(built, vec=(0.0, 0.0, -(CONTAINER_HEIGHT - CONTAINER_BED)), verts=list(top.verts))
    # A small chamfer on the outer edges is what makes the black box read as a box in the photo.
    outer = [
        edge for edge in built.edges
        if all(abs(abs(vert.co.x) - half) < 1e-4 or abs(abs(vert.co.y) - half) < 1e-4 for vert in edge.verts)
        and not (edge.verts[0].co.z < 1e-4 and edge.verts[1].co.z < 1e-4)
    ]
    bmesh.ops.bevel(built, geom=outer, offset=0.5, segments=1, affect="EDGES", profile=0.5)
    return kit.from_bmesh("container", built, smooth=True)


def puck_mesh(colour: str) -> bpy.types.Mesh:
    """A turned profile: rounded lower and upper edge, the NFC tag as a shallow ring under the lid."""
    radius = PUCK_DIAMETER / 2
    tag = NFC_TAG_DIAMETER / 2
    round_edge = 0.8
    profile = [
        (0.0, 0.0),
        (radius - round_edge, 0.0),
        (radius - 0.23 * round_edge, 0.23 * round_edge),
        (radius, round_edge),
        (radius, PUCK_HEIGHT - round_edge),
        (radius - 0.23 * round_edge, PUCK_HEIGHT - 0.23 * round_edge),
        (radius - round_edge, PUCK_HEIGHT),
        (tag + 0.4, PUCK_HEIGHT),
        (tag, PUCK_HEIGHT - 0.3),
        (tag - 0.4, PUCK_HEIGHT),
        (0.0, PUCK_HEIGHT),
    ]
    built = bmesh.new()
    verts = [built.verts.new((r, 0.0, z)) for r, z in profile]
    edges = [built.edges.new(pair) for pair in zip(verts, verts[1:])]
    bmesh.ops.spin(
        built, geom=verts + edges, cent=(0.0, 0.0, 0.0), axis=(0.0, 0.0, 1.0),
        angle=2 * math.pi, steps=40, use_merge=True,
    )
    bmesh.ops.remove_doubles(built, verts=built.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(built, faces=built.faces[:])
    return kit.from_bmesh(f"puck_{colour}", built, smooth=True)


def build(factory: bpy.types.Object) -> None:
    workpieces = kit.group(
        "WORKPIECES",
        factory,
        "sizes from the fischertechnik parts list (workpiece 26 x 14 mm, container 160551 29.5 x 29.5 x 17.5); "
        "seats measured on the CAD node HBWBay; colours and stock read off photo 2",
    )
    # One mesh per kind, shared by all its nodes, keeps the glTF small.
    container = container_mesh()
    container.materials.append(kit.material("ft_black"))
    pucks = {}
    for colour in sorted(set(STOCK.values())):
        pucks[colour] = puck_mesh(colour)
        pucks[colour].materials.append(kit.material(f"puck_{colour}"))
    for slot, colour in STOCK.items():
        row, column = slot[0], int(slot[1])
        holder = bpy.data.objects.new(f"container_{slot}", container)
        bpy.context.scene.collection.objects.link(holder)
        holder.parent = workpieces
        holder.location = Vector((RACK_X, COLUMN_Y[column], ROW_Z[row])) * MM
        holder["slot"] = slot
        # The puck hangs below its container: the crane moves both, the gripper lifts the puck out.
        puck = bpy.data.objects.new(f"workpiece_{slot}_{colour}", pucks[colour])
        bpy.context.scene.collection.objects.link(puck)
        puck.parent = holder
        puck.location = Vector((0.0, 0.0, CONTAINER_BED)) * MM
        puck["colour"] = colour
    bpy.context.view_layer.update()
