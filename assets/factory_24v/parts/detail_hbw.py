"""HBW_DETAIL: what the high-bay warehouse of our factory shows and the 9 V CAD lacks.

The "24V" print on the lamp of the inner light barrier (photo 2), and the four plates of the conveyor roof: the CAD
draws them as one flat face, on photo 1 the joints between them are seen and each mirrors the lamp of the room at
another place, because it is slightly bent. stations/hbw.py leaves the plates of the CAD out. The environment sensor of
the CAD is the older one with two sockets and a 9 V input; ours has one socket (photo 1), so two covers close the
others. Coordinates are in the frame of the factory, measured on the CAD node named next to them.
"""

import itertools
import math

import bmesh
import bpy
import kit
import layout
from mathutils import Matrix, Vector

# Black housing of the lamp, CAD node HBWConveyorLightBarriersLEDStart: x[-253.8,-238.8] y[-137.7,-118.0]
# z[178.2,193.2]; its lens looks along -Y across the belt, so the -X face is a side face, the one photo 02 sees.
LAMP_SIDE_X = -253.8
LAMP_Y = (-137.7, -118.0)
LAMP_Z = (178.2, 193.2)
# Photo 02: "24V" runs down the face near its back (+Y) edge, letters standing towards -Y; size read off the photo.
PRINT_CAP_HEIGHT = 3.5
PRINT_FROM_BACK_EDGE = 5.0
PRINT_DEPTH = 0.1

# Plates 38244 (15 x 75 mm) of the CAD node HBWConveyorStructure: x -223.8 .. -163.8, top at 220.1. Photos 1 and 3
# show the same edges.
ROOF_X, ROOF_Y, ROOF_TOP = (-223.8, -208.8, -193.8, -178.8), (-200.8, -125.8), 220.1
PLATE_WIDTH, PLATE_THICKNESS = 15.0, 2.0
# Height of the bow of each plate. The outer edge in photos 2 and 3 is straight within 0.6 mm; the band of light in
# photo 1 is short and lies further back on the two inner plates, so the plates are bent, and not alike. Estimate.
ROOF_BOWS = (0.5, 0.6, 0.6, 0.5)
# The joints are hairlines, a little darker than the plates: photos 1 and 3 show the roof almost as one plate. A gap would read as a
# black line, so the plates touch and a thin line lies on the joint: its width, and how high above the plates.
JOINT_LINE, JOINT_ABOVE = 0.3, 0.03
# On each plate a raised dot near both ends: way from the end, radius, height. So flat that it mirrors the lamp only where the plate
# nearly does: photo 1 shows some of them white, photo 3 hardly one.
ROOF_DOT_FROM_END, ROOF_DOT_RADIUS, ROOF_DOT_HEIGHT = 6.5, 1.0, 0.06

# Green face of the CAD node HBWEnvironmentalSensor in the CAD, y 219, and over it the covers: x and z of the right
# socket and of the window of the 9 V input. The sensor stands elsewhere on ours.
SENSOR_FACE_Y = 219.0 + layout.ENV_SENSOR_SHIFT[1]
SENSOR_COVERS = {
    "sensor_cover_socket": ((-163.8, -154.2), (133.2, 154.8)),
    "sensor_cover_supply": ((-178.2, -164.4), (132.2, 142.2)),
}


def lamp_print(parent: bpy.types.Object) -> None:
    # Text frame -> factory frame: reading direction +X -> -Z, letter up +Y -> -Y, face normal +Z -> -X.
    facing = Matrix(((0.0, 0.0, -1.0), (0.0, -1.0, 0.0), (-1.0, 0.0, 0.0)))
    turn = tuple(math.degrees(angle) for angle in facing.to_euler("XYZ"))
    kit.text(
        "lamp_print_24v",
        parent,
        "24V",
        (LAMP_SIDE_X - PRINT_DEPTH / 2, LAMP_Y[1] - PRINT_FROM_BACK_EDGE, sum(LAMP_Z) / 2),
        PRINT_CAP_HEIGHT,
        "print_white",
        turn,
        depth=PRINT_DEPTH,
    )


def roof_plate(parent: bpy.types.Object, index: int) -> None:
    low, bow = ROOF_X[index], ROOF_BOWS[index]
    width, length = PLATE_WIDTH, ROOF_Y[1] - ROOF_Y[0]
    across = ((0.0, -PLATE_THICKNESS), (0.0, 0.0), (width, 0.0), (width, -PLATE_THICKNESS))
    steps = 12
    built = bmesh.new()
    rows = []
    for step in range(steps + 1):
        along = step / steps
        lift = ROOF_TOP + bow * (1.0 - (2.0 * along - 1.0) ** 2)
        rows.append([built.verts.new((low + x, ROOF_Y[0] + length * along, lift + z)) for x, z in across])
    for one, two in itertools.pairwise(rows):
        for corner in range(len(across)):
            after = (corner + 1) % len(across)
            built.faces.new((one[corner], one[after], two[after], two[corner]))
    built.faces.new(rows[0])
    built.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(built, faces=built.faces[:])
    kit.add(f"roof_plate_{index + 1}", parent, kit.from_bmesh(f"roof_plate_{index + 1}", built, smooth=True), "ft_red_gloss")
    for end, y in enumerate((ROOF_Y[0] + ROOF_DOT_FROM_END, ROOF_Y[1] - ROOF_DOT_FROM_END)):
        along = (y - ROOF_Y[0]) / length
        top = ROOF_TOP + bow * (1.0 - (2.0 * along - 1.0) ** 2)
        _dot(f"roof_dot_{index + 1}_{end}", parent, Vector((low + width / 2, y, top)))


def _joint(parent: bpy.types.Object, index: int) -> None:
    """The line between a plate and the next one, on the higher of the two."""
    x, bow, steps = ROOF_X[index] + PLATE_WIDTH, max(ROOF_BOWS[index : index + 2]), 12
    built = bmesh.new()
    before = None
    for step in range(steps + 1):
        along = step / steps
        z = ROOF_TOP + JOINT_ABOVE + bow * (1.0 - (2.0 * along - 1.0) ** 2)
        now = [built.verts.new((x + side * JOINT_LINE / 2, ROOF_Y[0] + (ROOF_Y[1] - ROOF_Y[0]) * along, z)) for side in (-1.0, 1.0)]
        if before:
            built.faces.new((before[0], before[1], now[1], now[0]))
        before = now
    kit.add(f"roof_joint_{index + 1}", parent, kit.from_bmesh(f"roof_joint_{index + 1}", built, smooth=True), "roof_joint")


def _dot(name: str, parent: bpy.types.Object, at: Vector) -> None:
    sides, steps = 12, 4
    built = bmesh.new()
    rings = []
    for step in range(steps):
        share = 1.0 - step / steps
        rings.append([built.verts.new(at + Vector((share * ROOF_DOT_RADIUS * math.cos(2 * math.pi * k / sides), share * ROOF_DOT_RADIUS * math.sin(2 * math.pi * k / sides), ROOF_DOT_HEIGHT * (1.0 - share**2)))) for k in range(sides)])
    tip = built.verts.new(at + Vector((0.0, 0.0, ROOF_DOT_HEIGHT)))
    for one, two in itertools.pairwise(rings):
        for k in range(sides):
            built.faces.new((one[k], one[(k + 1) % sides], two[(k + 1) % sides], two[k]))
    for k in range(sides):
        built.faces.new((rings[-1][k], rings[-1][(k + 1) % sides], tip))
    kit.add(name, parent, kit.from_bmesh(name, built, smooth=True), "ft_red_gloss")


def build(factory: bpy.types.Object) -> None:
    detail = kit.group(
        "HBW_DETAIL",
        factory,
        "'24V' on the lamp of the inner light barrier (photo 2), the plates of the conveyor roof (CAD places, bow from photo 1) and covers on the face of the environment sensor (photo 1)",
    )
    lamp_print(detail)
    for index in range(len(ROOF_X)):
        roof_plate(detail, index)
    for index in range(len(ROOF_X) - 1):
        _joint(detail, index)
    shift = layout.ENV_SENSOR_SHIFT[0]
    for name, (x, z) in SENSOR_COVERS.items():
        kit.box(name, detail, (x[0] + shift, SENSOR_FACE_Y - 0.2, z[0]), (x[1] + shift, SENSOR_FACE_Y + 0.2, z[1]), "sensor_green")
