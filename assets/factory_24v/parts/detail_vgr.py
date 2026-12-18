"""VGR_DETAIL: what the vacuum gripper robot of our factory shows and the 9 V CAD lacks.

The CAD of the robot matches our photos and the 24 V occupancy plan (p5)
part for part: turntable, tower with aluminium rails, vertical and
horizontal axes with red worm screws, arm with suction cup, the two red gear
wheels on top, compressor and valve at the foot. The one difference
confirmed in a photo is the sign: the CAD spells "Vakuum", ours reads
"Vacuum Gripper Robot" (photo 03). A new face with the right text is laid
just in front of the CAD face. Coordinates are in the frame of the factory,
measured on the CAD node named next to them; this module does not touch CAD
objects.
"""

import bpy

import kit

# White face of the sign, CAD node VGRSign (material of the plate): x[12.6,72.6] z[288.3,303.3], front at Y -282.2.
# The sign hangs on the vertical carriage (VGRVerticalArm), drawn where the CAD has it: carriage at the top, as in photo 03.
SIGN_X = (12.6, 72.6)
SIGN_Z = (288.3, 303.3)
SIGN_FRONT_Y = -282.2
# Thick enough to hide the CAD lettering behind it, thin enough not to show as a second plate.
FACE_THICKNESS = 0.6
# Capital height of the CAD lettering on the warehouse sign (HBWSign), so both signs carry the same type size.
CAP_HEIGHT = 3.4
PRINT_DEPTH = 0.15


def sign(parent: bpy.types.Object) -> None:
    face_front = SIGN_FRONT_Y - FACE_THICKNESS
    kit.box("sign_face", parent, (SIGN_X[0], face_front, SIGN_Z[0]), (SIGN_X[1], SIGN_FRONT_Y, SIGN_Z[1]), "print_white")
    kit.text(
        "sign_text",
        parent,
        "Vacuum Gripper Robot",
        (sum(SIGN_X) / 2, face_front - PRINT_DEPTH / 2, sum(SIGN_Z) / 2),
        CAP_HEIGHT,
        "print_black",
        (90.0, 0.0, 0.0),
        depth=PRINT_DEPTH,
    )


def build(factory: bpy.types.Object) -> None:
    detail = kit.group(
        "VGR_DETAIL",
        factory,
        "station sign with the spelling of our factory ('Vacuum', photo 03; the CAD has 'Vakuum'); "
        "plate size and place from the CAD node VGRSign, type size from HBWSign",
    )
    sign(detail)
