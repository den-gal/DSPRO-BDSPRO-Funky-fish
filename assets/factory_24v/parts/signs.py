"""SIGNS: the name signs of the stations as they are on our factory.

A yellow plate (15 x 60 mm, at the delivery station 15 x 90) with a white sticker and bold italic black print. The
corners of all five were triangulated in photos 1 and 3: each stands where the CAD has its sign, within the error of
the measurement (1 to 2 mm, 4 mm in depth for the two at the back). So the places are those of the CAD, whose own
labels have another look and another spelling and are left out in stations/nodes.json; the mounts stay.

The multi-processing station has no plate: its name is a sticker on the oven beam, drawn by stations/mpo.py.
"""

import math
from dataclasses import dataclass

import bmesh
import bpy
import joints
import kit
import layout
from kit import MM
from mathutils import Matrix, Vector

PLATE_HEIGHT = 15.0
# Upper face of the gripper sign and of the warehouse sign in photo 3: 2.6 to 3.3 mm. The clips behind the plate fill the gap
# to the mount.
PLATE_THICKNESS = 2.9
CLIP_DEPTH, CLIP_SIZE = 1.7, 4.0
CORNER_RADIUS = 0.7
STICKER_THICKNESS = 0.2
# Photo 3, gripper and delivery sign: height of a capital.
CAP_HEIGHT = 2.7
# Slant and weight of the strokes, matched by eye to photo 3. The type is heavy and wide, heavier than kit.text can thicken a letter: so
# it is drawn three times, this far beside each other.
ITALIC = 0.22
BOLD, HEAVIER = 0.1, 0.08
PRINT_DEPTH = 0.05
# The gripper sign rides on the arm.
VGR_CARRIAGE = "vgr_lift"


@dataclass(frozen=True)
class Sign:
    station: str
    text: str
    text_width: float  # photo 3, measured against the width of the plate; +-1
    width: float
    middle: tuple[float, float, float]  # of the front face of the plate, mm, from the CAD sign; it faces -Y
    # Yellow border that the sticker leaves free, left, right, above, below: photo 3, +-0.3. Each one is stuck on by hand.
    border: tuple[float, float, float, float]
    turn_deg: float = 0.0
    print_shift: tuple[float, float] = (0.0, 0.0)  # of the text from the middle of the plate, X and Z, photo 3


SIGNS = (
    Sign("hbw", "High-Bay Warehouse", 44.7, 60.0, (-239.8, 156.4, 318.1), (1.7, 2.0, 1.0, 0.9)),
    Sign("vgr", "Vacuum Gripper Robot", 49.0, 60.0, (42.6, -281.2, 295.8), (2.1, 1.6, 0.9, 1.5), layout.VGR_ARM_TURN_DEG),
    Sign("dps", "Delivery and Pickup Station", 59.8, 90.0, (136.2, -345.2, 93.1), (1.2, 2.5, 1.5, 0.8), print_shift=(-1.2, 1.2)),
    Sign("sld", "Sorting Line", 26.0, 60.0, (385.7, -148.6, 168.1), (2.4, 1.0, 0.8, 0.3), print_shift=(-1.9, 1.0)),
    Sign("ssc", "Sensor Unit", 25.7, 60.0, (-66.3, 200.9, 235.6), (0.9, 1.2, 0.5, 0.7)),
)


def _lettering(parent: bpy.types.Object, sign: Sign, front_y: float) -> None:
    """Bold italic print facing -Y."""
    shift_x, shift_z = sign.print_shift
    letters = kit.text(
        "lettering", parent, sign.text, (shift_x, front_y, shift_z), CAP_HEIGHT, "print_black", (90.0, 0.0, 0.0), depth=PRINT_DEPTH, shear=ITALIC, bold=BOLD, resolution=6
    )
    # The type of the print is wider than ours: stretched to the width seen on the photo.
    along = [vertex.co.x for vertex in letters.data.vertices]
    letters.data.transform(Matrix.Diagonal((sign.text_width * MM / (max(along) - min(along)), 1.0, 1.0, 1.0)))
    heavy = bmesh.new()
    for side in (-1.0, 0.0, 1.0):
        letters.data.transform(Matrix.Translation((side * HEAVIER * MM, 0.0, 0.0)))
        heavy.from_mesh(letters.data)
        letters.data.transform(Matrix.Translation((-side * HEAVIER * MM, 0.0, 0.0)))
    heavy.to_mesh(letters.data)
    heavy.free()


def draw(sign: Sign, parent: bpy.types.Object, origin: Vector) -> None:
    group = kit.group(
        f"sign_{sign.station}", parent, kit.FROM_PHOTOS + "; place of the CAD sign", Vector(sign.middle) - origin, sign.turn_deg
    )
    half, high = sign.width / 2, PLATE_HEIGHT / 2
    kit.box("plate", group, (-half, 0.0, -high), (half, PLATE_THICKNESS, high), "sign_yellow", bevel=0.4)
    for x in (-half / 2, half / 2):
        kit.box(
            "clip",
            group,
            (x - CLIP_SIZE / 2, PLATE_THICKNESS, -CLIP_SIZE / 2),
            (x + CLIP_SIZE / 2, PLATE_THICKNESS + CLIP_DEPTH, CLIP_SIZE / 2),
            "sign_yellow",
        )
    left, right, above, below = sign.border
    outline = kit.rounded_rectangle((-half + left, -high + below), (half - right, high - above), CORNER_RADIUS)
    sticker = kit.prism("label", group, outline, 0.0, STICKER_THICKNESS, "print_white")
    sticker.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    _lettering(group, sign, -STICKER_THICKNESS - PRINT_DEPTH / 2)


def build(factory: bpy.types.Object) -> None:
    signs = kit.group("SIGNS", factory, kit.FROM_PHOTOS + "; places from the CAD signs, checked in photos 1 and 3")
    carriage = bpy.data.objects.get(VGR_CARRIAGE)
    for sign in SIGNS:
        if sign.station == "vgr" and carriage is not None:
            # Drawn in the frame of the joint, whose axes are those of the factory in the pose of the CAD.
            draw(sign, carriage, Vector(joints.BY_NAME[VGR_CARRIAGE].origin))
        else:
            draw(sign, signs, Vector())
