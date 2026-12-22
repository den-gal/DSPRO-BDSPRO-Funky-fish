"""SIGNS: the name signs of the stations as they are on our factory.

A yellow plate (15 x 60 mm, at the delivery station 15 x 90) with a white sticker and bold italic black print. The
corners of all five were triangulated in photos 1 and 3: each stands where the CAD has its sign, within the error of
the measurement (1 to 2 mm, 4 mm in depth for the two at the back). So the places are those of the CAD, whose own
labels have another look and another spelling and are left out in stations/nodes.json; the mounts stay.

The sign of the multi-processing station is a sticker on the oven beam and belongs to the CAD of that station.
"""

import math
from dataclasses import dataclass

import bpy
from mathutils import Matrix, Vector

import joints
import kit
from kit import MM

PLATE_HEIGHT = 15.0
# Photo 2 shows the edge of the warehouse sign; estimate from it. The clips behind the plate fill the gap to the mount.
PLATE_THICKNESS = 2.2
CLIP_DEPTH, CLIP_SIZE = 2.4, 4.0
# Photo 3, gripper sign, 3.2 px per mm: yellow border 2.0 at the ends, 1.7 above and below, round corners.
BORDER_SIDE, BORDER_TOP = 2.0, 1.7
CORNER_RADIUS = 1.5
STICKER_THICKNESS = 0.3
# Photo 3, gripper and delivery sign: height of a capital.
CAP_HEIGHT = 2.7
# Slant and weight of the strokes, matched by eye to photo 3.
ITALIC = 0.22
BOLD = 0.22
PRINT_DEPTH = 0.1
# The gripper sign rides on the arm.
VGR_CARRIAGE = "vgr_lift"


@dataclass(frozen=True)
class Sign:
    station: str
    text: str
    text_width: float  # photo 3, measured against the width of the plate; +-1
    width: float
    middle: tuple[float, float, float]  # of the front face of the plate, mm, from the CAD sign; it faces -Y
    turn_deg: float = 0.0
    print_shift: tuple[float, float] = (0.0, 0.0)  # of the text from the middle of the plate, X and Z, photo 3


SIGNS = (
    Sign("hbw", "High-Bay Warehouse", 44.7, 60.0, (-239.8, 156.4, 318.1)),
    # The CAD draws the arm turned by this angle, and the sign with it.
    Sign("vgr", "Vacuum Gripper Robot", 49.0, 60.0, (42.6, -281.2, 295.8), -1.67),
    Sign("dps", "Delivery and Pickup Station", 59.8, 90.0, (136.2, -345.2, 93.1), print_shift=(-1.2, 1.2)),
    Sign("sld", "Sorting Line", 26.0, 60.0, (385.7, -148.6, 168.1), print_shift=(-1.9, 1.0)),
    Sign("ssc", "Sensor Unit", 25.7, 60.0, (-66.3, 200.9, 235.6)),
)


def _rounded(width: float, height: float, radius: float) -> list[tuple[float, float]]:
    outline = []
    for quarter, (x, y) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for step in range(5):
            angle = math.radians(90.0 * quarter + 22.5 * step)
            outline.append(
                (x * (width / 2 - radius) + radius * math.cos(angle), y * (height / 2 - radius) + radius * math.sin(angle))
            )
    return outline


def _lettering(parent: bpy.types.Object, sign: Sign, front_y: float) -> None:
    """Bold italic print facing -Y. kit.text has no weight; the strokes are thickened here instead."""
    curve = bpy.data.curves.new("lettering", "FONT")
    curve.body = sign.text
    # A capital of the built-in font is 0.72 of its em box (as in kit.text).
    curve.size = CAP_HEIGHT / 0.72 * MM
    curve.align_x = curve.align_y = "CENTER"
    curve.extrude = PRINT_DEPTH * MM / 2
    curve.shear = ITALIC
    curve.offset = BOLD * MM
    # Thickened strokes would run into each other; the gap between letters grows with them.
    curve.space_character = 1.0 + 2.5 * BOLD / CAP_HEIGHT
    drawn = bpy.data.objects.new("lettering", curve)
    bpy.context.scene.collection.objects.link(drawn)
    mesh = bpy.data.meshes.new_from_object(drawn.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(drawn)
    bpy.data.curves.remove(curve)
    mesh.materials.clear()
    along = [vertex.co.x for vertex in mesh.vertices]
    # The type of the print is wider than the built-in font: stretched to the width seen on the photo.
    mesh.transform(Matrix.Diagonal((sign.text_width * MM / (max(along) - min(along)), 1.0, 1.0, 1.0)))
    letters = kit.add("lettering", parent, mesh, "print_black")
    letters.location = Vector((sign.print_shift[0], front_y, sign.print_shift[1])) * MM
    letters.rotation_euler = (math.radians(90.0), 0.0, 0.0)


def draw(sign: Sign, parent: bpy.types.Object, origin: Vector) -> None:
    group = kit.group(
        f"sign_{sign.station}", parent, kit.FROM_PHOTOS + "; place of the CAD sign", Vector(sign.middle) - origin, sign.turn_deg
    )
    half, high = sign.width / 2, PLATE_HEIGHT / 2
    kit.box("plate", group, (-half, 0.0, -high), (half, PLATE_THICKNESS, high), "ft_yellow", bevel=0.4)
    for x in (-half / 2, half / 2):
        kit.box(
            "clip",
            group,
            (x - CLIP_SIZE / 2, PLATE_THICKNESS, -CLIP_SIZE / 2),
            (x + CLIP_SIZE / 2, PLATE_THICKNESS + CLIP_DEPTH, CLIP_SIZE / 2),
            "ft_yellow",
        )
    outline = _rounded(sign.width - 2 * BORDER_SIDE, PLATE_HEIGHT - 2 * BORDER_TOP, CORNER_RADIUS)
    sticker = kit.prism("label", group, outline, 0.0, STICKER_THICKNESS, "print_white")
    sticker.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    _lettering(group, sign, -STICKER_THICKNESS - PRINT_DEPTH / 2)


def build(factory: bpy.types.Object) -> None:
    signs = kit.group("SIGNS", factory, kit.FROM_PHOTOS + "; places from the CAD signs, checked in photos 1 and 3")
    carriage = bpy.data.objects.get(VGR_CARRIAGE)
    for sign in SIGNS:
        if sign.station == "vgr" and carriage is not None:
            # Drawn in the frame of the joint, whose axes are those of the factory in the pose of the CAD.
            origin = next(joint.origin for joint in joints.JOINTS if joint.name == VGR_CARRIAGE)
            draw(sign, carriage, Vector(origin))
        else:
            draw(sign, signs, Vector())
