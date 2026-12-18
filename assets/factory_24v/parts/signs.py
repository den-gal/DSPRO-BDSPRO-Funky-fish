"""SIGNS: the name signs of the stations as they are on our factory.

Each sign of our factory is a white label in a yellow holder that frames it
on all four sides, with bold italic black lettering (photos 01, 03, 04). The
9 V CAD draws the label flush with a yellow block, framed on top only, with
regular lettering, and spells "Vakuum Gripper Robot". The signs drawn here
take the outline and place of the CAD labels (measured on the CAD nodes
named below, factory frame, mm) and supersede them: build() deletes the
faces of the CAD signs where the CAD is in the scene. The sign of the
multi-processing station is a white sticker on the oven beam without
yellow; the CAD has it right and it stays.

Deviation from docs/factory_model/AGENTS.md ("only stations.py and joints.py
touch the CAD"): the coordinator of the model asked that this module delete
the CAD signs it replaces. That is done in remove_cad_signs() and nowhere
else.
"""

import math
from dataclasses import dataclass

import bmesh
import bpy
from mathutils import Vector

import kit
from kit import MM

# Yellow border seen round the label: about 1 mm on every side in photos 03 and 04 (estimate).
FRAME = 1.0
# The frame stands proud of the label, the label proud of the holder (estimate; the step shows in photo 03).
FRAME_LIP = 0.6
LABEL_THICKNESS = 0.3
# A thin clip-on holder; its back is hidden by what it clips on (estimate).
HOLDER_DEPTH = 3.0
# Capital height read off photo 03: about a fifth of the label height on the 15 mm labels.
CAP_HEIGHT = 3.0
# The longest text must leave a margin at both ends of the label (photo 03, "Vacuum Gripper Robot").
MAX_TEXT_SHARE = 0.86
# Italic slant and stroke weight of the print, matched by eye to photo 03.
ITALIC = 0.22
BOLD = 0.22
PRINT_DEPTH = 0.1
# Faces of a CAD sign within this distance of its box are its own.
CAD_TOLERANCE = 0.6
# Node that carries the gripper sign up and down; joints.py hangs it below the joint vgr_lift.
VGR_CARRIAGE = "VGRVerticalArm"


@dataclass(frozen=True)
class Sign:
    station: str
    text: str
    cad_node: str
    x: tuple[float, float]  # outline of the label of the CAD, which is the outline of our holder
    z: tuple[float, float]
    front_y: float  # every sign faces -Y
    # Box of the CAD sign (plate and its yellow block) whose faces are deleted; mounts outside it stay.
    cad_box: tuple[tuple[float, float, float], tuple[float, float, float]]


SIGNS: tuple[Sign, ...] = (
    # HBWSign: label x[-269.8,-209.8] z[310.6,325.6], front Y 156.1; yellow block behind to Y 174.1, down to Z 308.
    Sign("hbw", "High-Bay Warehouse", "HBWSign", (-269.8, -209.8), (310.6, 325.6), 156.1,
         ((-269.8, 156.0, 308.0), (-209.8, 174.1, 325.6))),
    # VGRSign: label x[12.6,72.6] z[288.3,303.3], front Y -282.2; yellow block to Y -258.2. The black mount
    # below it (z down to 273.3) belongs to the same CAD mesh and stays.
    Sign("vgr", "Vacuum Gripper Robot", "VGRSign", (12.6, 72.6), (288.3, 303.3), -282.2,
         ((12.6, -282.2, 288.3), (72.6, -258.2, 303.3))),
    # DPSSign: the one long label, x[91.2,181.2] z[85.6,100.6], front Y -345.5. Photo 03 shows the same width
    # (scaled on the red strut below it), so the CAD outline is kept.
    Sign("dps", "Delivery and Pickup Station", "DPSSign", (91.2, 181.2), (85.6, 100.6), -345.5,
         ((91.2, -345.6, 85.6), (181.2, -340.6, 100.6))),
    # SLDSign: label x[355.7,415.7] z[160.6,175.6], front Y -148.9; the plate is Y to -140.9, the post below stays.
    Sign("sld", "Sorting Line", "SLDSign", (355.7, 415.7), (160.6, 175.6), -148.9,
         ((355.7, -149.0, 160.6), (415.7, -140.9, 175.6))),
    # MPOSign of the camera station (it reads "Sensor Unit" in photo 03): label x[-96.3,-36.3] z[228.1,243.1],
    # front Y 200.6; yellow block to Y 218.6 and x -33.7.
    Sign("ssc", "Sensor Unit", "MPOSign", (-96.3, -36.3), (228.1, 243.1), 200.6,
         ((-96.3, 200.5, 228.1), (-33.7, 218.6, 243.1))),
)


def _lettering(name: str, parent: bpy.types.Object, body: str, at: Vector, max_width: float) -> bpy.types.Object:
    """Bold italic print facing -Y. kit.text has no weight; the strokes are thickened here instead."""
    curve = bpy.data.curves.new(name, "FONT")
    curve.body = body
    # A capital of the built-in font is 0.72 of its em box (as in kit.text).
    curve.size = CAP_HEIGHT / 0.72 * MM
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.extrude = PRINT_DEPTH * MM / 2
    curve.shear = ITALIC
    curve.offset = BOLD * MM
    # Thickened strokes would run into each other; the gap between letters grows with them.
    curve.space_character = 1.0 + 2.5 * BOLD / CAP_HEIGHT
    drawn = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(drawn)
    mesh = bpy.data.meshes.new_from_object(drawn.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(drawn)
    bpy.data.curves.remove(curve)
    mesh.materials.clear()
    width = (max(v.co.x for v in mesh.vertices) - min(v.co.x for v in mesh.vertices)) / MM
    obj = kit.add(name, parent, mesh, "print_black")
    obj.location = at * MM
    obj.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    if width > max_width:
        obj.scale = (max_width / width,) * 3
    return obj


def draw(sign: Sign, parent: bpy.types.Object) -> bpy.types.Object:
    group = kit.group(f"sign_{sign.station}", parent, kit.FROM_PHOTOS + "; outline and place from the CAD node " + sign.cad_node)
    (x0, x1), (z0, z1), y = sign.x, sign.z, sign.front_y
    # The holder spans the CAD block sideways too: the camera station sign clips on its unit 2.6 mm right of the label.
    (body_x0, _, _), (body_x1, _, _) = sign.cad_box
    kit.box("holder", group, (body_x0, y, z0), (body_x1, y + HOLDER_DEPTH, z1), "ft_yellow", bevel=0.3)
    lip = y - FRAME_LIP
    kit.box("frame_top", group, (x0, lip, z1 - FRAME), (x1, y, z1), "ft_yellow")
    kit.box("frame_bottom", group, (x0, lip, z0), (x1, y, z0 + FRAME), "ft_yellow")
    kit.box("frame_left", group, (x0, lip, z0 + FRAME), (x0 + FRAME, y, z1 - FRAME), "ft_yellow")
    kit.box("frame_right", group, (x1 - FRAME, lip, z0 + FRAME), (x1, y, z1 - FRAME), "ft_yellow")
    label_front = y - LABEL_THICKNESS
    kit.box("label", group, (x0 + FRAME, label_front, z0 + FRAME), (x1 - FRAME, y, z1 - FRAME), "print_white")
    inner_width = x1 - x0 - 2 * FRAME
    _lettering(
        "lettering",
        group,
        sign.text,
        Vector(((x0 + x1) / 2, label_front - PRINT_DEPTH / 2, (z0 + z1) / 2)),
        MAX_TEXT_SHARE * inner_width,
    )
    return group


def _inside(point: Vector, box: tuple[tuple[float, float, float], tuple[float, float, float]]) -> bool:
    low, high = box
    return all(low[axis] - CAD_TOLERANCE <= point[axis] <= high[axis] + CAD_TOLERANCE for axis in range(3))


def remove_cad_signs(factory: bpy.types.Object) -> list[str]:
    """Delete the faces of the CAD signs that SIGNS replaces. Returns the nodes touched; none without the CAD."""
    to_factory = factory.matrix_world.inverted()
    touched = []
    for sign in SIGNS:
        node = bpy.data.objects.get(sign.cad_node)
        if node is None:
            continue
        for obj in (node, *node.children_recursive):
            if obj.type != "MESH":
                continue
            to_frame = to_factory @ obj.matrix_world
            built = bmesh.new()
            built.from_mesh(obj.data)
            doomed = [
                face for face in built.faces if all(_inside(to_frame @ vert.co / MM, sign.cad_box) for vert in face.verts)
            ]
            bmesh.ops.delete(built, geom=doomed, context="FACES")
            built.to_mesh(obj.data)
            built.free()
            obj.data.update()
        # A node left without faces (the whole node was the sign) goes, so no empty mesh is exported.
        for obj in reversed((node, *node.children_recursive)):
            if obj.type == "MESH" and not obj.data.polygons and not obj.children:
                bpy.data.objects.remove(obj)
        touched.append(sign.cad_node)
    return touched


def build(factory: bpy.types.Object) -> None:
    signs = kit.group(
        "SIGNS",
        factory,
        "station signs of our factory: texts and look (yellow frame on four sides, bold italic print) from photos 01, 03, 04; "
        "outline and place of each from the CAD sign it supersedes; frame and print sizes estimated",
    )
    remove_cad_signs(factory)
    for sign in SIGNS:
        drawn = draw(sign, signs)
        carriage = bpy.data.objects.get(VGR_CARRIAGE) if sign.station == "vgr" else None
        if carriage is not None:
            # The real sign rides on the vertical carriage (photo 03); hung below it, it follows the joint.
            kit.from_cad.adopt(drawn, carriage)
