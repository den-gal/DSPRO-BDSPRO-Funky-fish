"""WORKPIECES: the pucks of the factory and the containers they lie in.

A full high-bay warehouse holds nine black containers, each with a puck. Every container and every puck is a node of its own, with its origin
at the centre of its underside, because the digital twin moves them.
Slots are named as the PLC and the stock messages name them: rows A (top)
to C, columns 1 (next to the conveyor, -Y) to 3 (back, +Y).
"""

import itertools
import math

import bmesh
import bpy
import kit
from kit import MM
from mathutils import Vector

# Article names of fischertechnik: "Workpiece D26 lower part" (174622), "Workpiece Carrier 29.5x29.5x17.5" (160551).
PUCK_DIAMETER = 26.0
CONTAINER_SIDE = 29.5
CONTAINER_HEIGHT = 17.5
# Not official: 14 is the height of the older wooden workpiece 133200. It agrees with photo 2, see CONTAINER_BED.
PUCK_HEIGHT = 14.0
# Edge of the lid and the seam to the lower part. The rounding is read off photo 2; the seam is hidden by the
# container there, its height is an estimate.
PUCK_ROUNDING = 1.0
PUCK_SEAM = 8.0

# The container on photo 2 (7 fold enlarged, scale from its 29.5 mm): a square rim, inside it a round well that
# touches the four walls and leaves a pocket in each corner; a channel through the underside for the fork, open to
# the crane and to the back, between two feet.
RIM = 1.0  # +-0.2
WELL_DIAMETER = 27.0  # +-0.4
WELL_WALL = 0.9  # +-0.2
POCKET_DEPTH = 9.0  # estimate, the pockets are black
CHANNEL_WIDTH, CHANNEL_HEIGHT = 17.6, 3.3  # +-1, +-0.4, mean of A1, B1, B2, C1, C2
# The puck stands on a floor this high: the back edge of its top lies 18.8 +-0.6 above the underside of the
# container (A1, A2, B2, C1, C2 in photo 2), so 1.3 above the rim, less 14 for the puck.
CONTAINER_BED = 4.8

# Measured on the CAD node HBWBay (fischertechnik CAD of the 9 V factory):
# every bay has a pair of red supports, x[-253.8,-223.8], with 60 degree
# blocks on top whose bases leave a 30 mm gap; the container stands on the
# 5 mm red strips below them. Bay centres in Y are midway between the pair.
# Photo 2 shows the same heights: mean of the six supports of a row +0.6 (A), -0.2 (B), +0.2 (C) mm, +-0.6.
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
    """The walls as rings of points around the well, the feet as two boxes below."""
    half, inner = CONTAINER_SIDE / 2, CONTAINER_SIDE / 2 - RIM
    well, ring = WELL_DIAMETER / 2, WELL_DIAMETER / 2 + WELL_WALL
    # Where the outside of the well leaves the wall, degrees from the middle of a side.
    leaves = math.degrees(math.acos(inner / ring))
    eighth = (0.0, leaves / 2, leaves, 25.0, 33.0, 40.0)
    angles = [math.radians(side + step) for side in range(0, 360, 90) for step in (*eighth, 45.0, *(90.0 - step for step in reversed(eighth[1:])))]
    built = bmesh.new()

    def loop(radius_at, z: float) -> list[bmesh.types.BMVert]:
        return [built.verts.new((radius_at(angle) * math.cos(angle), radius_at(angle) * math.sin(angle), z)) for angle in angles]

    def square(side: float):
        return lambda angle: side / max(abs(math.cos(angle)), abs(math.sin(angle)))

    def join(one: list, two: list) -> None:
        for index in range(len(angles)):
            after = (index + 1) % len(angles)
            built.faces.new((one[index], one[after], two[after], two[index]))

    ring_at = lambda angle: min(ring, square(inner)(angle))
    top, floor = CONTAINER_HEIGHT, CONTAINER_HEIGHT - POCKET_DEPTH
    rings = [
        loop(lambda angle: well, CONTAINER_BED),
        loop(lambda angle: well, top),
        loop(ring_at, top),
        loop(ring_at, floor),
        loop(square(inner), floor),
        loop(square(inner), top),
        loop(square(half - 0.3), top),
        loop(square(half), top - 0.3),
        loop(square(half), CHANNEL_HEIGHT),
    ]
    for one, two in itertools.pairwise(rings):
        join(one, two)
    built.faces.new(rings[0])
    built.faces.new(rings[-1])
    # Along the walls the pocket has no width.
    bmesh.ops.remove_doubles(built, verts=built.verts, dist=1e-4)
    bmesh.ops.dissolve_degenerate(built, edges=built.edges, dist=1e-4)
    for side in (-1, 1):
        foot = bmesh.ops.create_cube(built, size=1.0)["verts"]
        width = (CONTAINER_SIDE - CHANNEL_WIDTH) / 2
        bmesh.ops.scale(built, vec=(CONTAINER_SIDE, width, CHANNEL_HEIGHT), verts=foot)
        bmesh.ops.translate(built, vec=(0.0, side * (half - width / 2), CHANNEL_HEIGHT / 2), verts=foot)
    bmesh.ops.recalc_face_normals(built, faces=built.faces[:])
    return kit.from_bmesh("container", built, smooth=True)


def puck_mesh(colour: str) -> bpy.types.Mesh:
    """A turned profile: lower part, seam, lid with a round edge."""
    radius, top, soft = PUCK_DIAMETER / 2, PUCK_HEIGHT, PUCK_ROUNDING
    edge = [(radius - soft + soft * math.sin(turn), soft * math.cos(turn)) for turn in (math.radians(step) for step in (0, 22.5, 45, 67.5, 90))]
    profile = [
        (0.0, 0.0),
        *((r, soft - z) for r, z in edge),
        (radius, PUCK_SEAM - 0.2),
        (radius - 0.25, PUCK_SEAM),
        (radius, PUCK_SEAM + 0.2),
        *((r, top - soft + z) for r, z in reversed(edge)),
        (0.0, top),
    ]
    built = bmesh.new()
    verts = [built.verts.new((r, 0.0, z)) for r, z in profile]
    edges = [built.edges.new(pair) for pair in itertools.pairwise(verts)]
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
        "diameter 26 and container 29.5 x 29.5 x 17.5 from the article names of fischertechnik (174622, 160551); "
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
