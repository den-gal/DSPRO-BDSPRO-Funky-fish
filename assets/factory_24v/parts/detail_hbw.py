"""HBW_DETAIL: what the high-bay warehouse of our factory shows and the 9 V CAD lacks.

The CAD of the warehouse matches our photos and the 24 V occupancy plan (p7)
part for part: rack, crane on aluminium rails with its red worm drives,
conveyor under the red flat roof, encoder and mini motors, reference
switches, both light barriers, the environment sensor on its pole (the green
box at the front, factory components p4) and the sign. The one difference
confirmed in a photo is the "24V" print on the lamp of the inner light
barrier of the conveyor (photo 02). Coordinates are in the frame of the
factory, measured on the CAD node named next to them; this module does not
touch CAD objects.
"""

import math

import bpy
from mathutils import Matrix

import kit

# Black housing of the lamp, CAD node HBWConveyorLightBarriersLEDStart: x[-253.8,-238.8] y[-137.7,-118.0]
# z[178.2,193.2]; its lens looks along -Y across the belt, so the -X face is a side face, the one photo 02 sees.
LAMP_SIDE_X = -253.8
LAMP_Y = (-137.7, -118.0)
LAMP_Z = (178.2, 193.2)
# Photo 02: "24V" runs down the face near its back (+Y) edge, letters standing towards -Y; size read off the photo.
PRINT_CAP_HEIGHT = 3.5
PRINT_FROM_BACK_EDGE = 5.0
PRINT_DEPTH = 0.1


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


def build(factory: bpy.types.Object) -> None:
    detail = kit.group(
        "HBW_DETAIL",
        factory,
        "print the 9 V CAD lacks: '24V' on the lamp of the inner light barrier, read off photo 02; "
        "seated on the CAD node HBWConveyorLightBarriersLEDStart; size estimated from the photo",
    )
    lamp_print(detail)
