"""VGR: the vacuum gripper robot. Its signs, terminal strips and the wiring that moves with it: parts/signs.py and
parts/detail_vgr.py."""

import math

import bpy
import kit
import layout
from kit import MM
from mathutils import Matrix, Vector

from stations import fittings
from stations.cad import Cad, Part

# (part of the article, CAD colour or None for all, colour)
PAINT = (
    # Photos 1 and 2: the sleeves at the ends of both worms are red.
    ("zangenmutter", None, "ft_red"),
    # Photo 3 and camera frame 475: between crown wheel and red pinion the shaft of both worms is black.
    ("35112_ritzel", "ff0000", "ft_black"),
    # The green socket of the 9 V encoder motor; the plugs of ours are drawn in detail_vgr.py.
    ("135484_encodermotor", "339933", "ft_black"),
    # Photos 1 and 3: both halves of the turntable are black.
    ("drehkranz_unten", "ff0000", "ft_black"),
    # Photos 2 and 3: the two rods on which the arm slides are dark steel.
    ("159590_Metallachse230", "999999", "steel"),
    # Photo 3: the bar across the front of the gripper is as black as its sleeves, not grey like the girders.
    ("36912_Strebe30_2", None, "ft_black"),
    # Photo 2: black behind the profiles of the arm, where they end at the limit switch.
    ("baustein_5_31", None, "ft_black"),
    ("baustein_5_32", None, "ft_black"),
)


# The shaft of the motor that lifts the arm: silver, and it ends just above its gear (photos 1 and 3); the CAD has it 2 mm above.
MOTOR_SHAFT = "Importiert7_15"
# Along the arm to its rear end.
BACK = Matrix.Rotation(math.radians(layout.VGR_ARM_TURN_DEG), 3, "Z") @ Vector((0.0, 1.0, 0.0))
# The plate, the nut and the bricks with which the arm hangs on its worm. At rest they touch the limit switch (photo 2, +-0.7);
# in the CAD they are so much nearer to the gripper, which itself is in place.
CARRIAGE = (
    *("Importiert1_910", "Importiert2_32", "Importiert3_23", "Schnitt-Linear_austragen1_13", "Schnitt-Rotation5_102"),
    *("Schnitt-Rotation5_101", "Importiert1_887", "Importiert1_895"),
)
# The limit switch of the arm, the plate and brick below it and the sleeve of the worm that touches them (photos 1, 2 and 3, +-0.7).
ARM_SWITCH, ARM_SWITCH_FOOT, WORM_SLEEVE = "VGRMiniSwitchHorizontal", ("Schnitt-Linear_austragen1_18", "Importiert1_954"), "Importiert1_963"
# The limit switch of the lift (photos 1 and 3, +-0.5), and the two clips on the motor of the arm (photos 1 and 2, +-1).
LIFT_SWITCH, CLIPS = "VGRMiniSwitchVertical", ("Importiert1_994", "Importiert1_991")
# The clip at the front left of the plate holds the ribbon one hole further back (photo 4; photos 1 and 3 show the screw before it free).
PLATE_CLIP = "Importiert1_723"
# The profiles of the tower end this far below the head, a dark gap in photo 2.
COLUMN, COLUMN_NODE, COLUMN_DOWN = "alu_profil_210", "VGRRotor", Vector((0.0, 0.0, -2.4))
SHIFTS = {
    MOTOR_SHAFT: Vector((0.0, 0.0, -1.4)),
    ARM_SWITCH: Vector((3.4, 2.9, -1.0)),
    LIFT_SWITCH: Vector((6.0, 0.0, 0.0)),
    CLIPS[0]: Vector((-1.0, 5.0, 0.0)),
    CLIPS[1]: Vector((-2.0, 9.0, 0.0)),
    PLATE_CLIP: Vector((0.0, 15.0, 0.0)),
    **dict.fromkeys(ARM_SWITCH_FOOT, 2.9 * BACK),
    WORM_SLEEVE: 2.0 * BACK,
    **dict.fromkeys(CARRIAGE, 12.4 * BACK),
}
# Both worms end in a clamping piece, whose thread the CAD draws as thin discs. Ours goes on to the sleeve (photo 2). (clamping
# piece, last piece of the worm, the one before it)
WORM_ENDS = (("Importiert1_975", "Importiert1_937", "Importiert1_983"), ("Importiert1_962", "Importiert1_997", "Importiert1_957"), ("Importiert1_825", "Importiert1_833", "Importiert1_817"))
# Brick and red plate at the front of the turntable, left: their groove does not show (photo 3), so they stand a quarter turn away.
TURNED = ("Schnitt-Rotation5_91", "Importiert1_796")
# What our robot has more of than the CAD, copies of its pieces: (piece, node, how far away, mm).
ARM, STRIP = "VGRVerticalArm", "arm_block_stud"
MORE = (
    # The red strip that holds the black block beside the front end of the arm (parts/detail_vgr.py), as on its other side (photos 1
    # and 3, +-1).
    ("Importiert1_970", STRIP, Vector((43.9, -1.8, 0.0))),
    # In the head of the tower a third black brick between the two of the CAD (photo 3).
    ("Schnitt-Rotation5_94", "VGRRotor", Vector((0.0, 0.0, -15.0))),
)
# A black strut on top of the arm, from the crossbar at its rear end to the front (photos 1 and 2, +-1).
STRUT, STRUT_NAME, STRUT_AT = "Importiert1_2045", "VGRArmStrut", Vector((66.4, -88.7, 269.9))
# The black sleeves on the head of the gripper end in a pale ring round a round hole (photo 3, +-0.3): radii, mm.
HEAD, SLEEVES, SLEEVE_RING, SLEEVE_HOLE = "VGRVerticalCrane", ("Fase1_49", "Fase1_50"), 3.6, 1.9
# The front of the gripper behind its black bar is one smooth face (photo 3); the bricks of the CAD have a groove across it. Middle
# of the face, half of its width and height.
GRIPPER, GRIPPER_FRONT, GRIPPER_FRONT_HALF = "VGRHorizontalArmStructure", (41.3, -327.7, 260.75), (22.6, 7.45)
# Screws of the base plate (photos 1 and 3, +-2).
SCREWS = ((-12.1, -162.0), (104.4, -161.4))


def _paint(part: Part, code: str) -> str | None:
    if part.name == MOTOR_SHAFT:
        return "plc_screw"
    if part.name == STRUT_NAME:
        return "ft_black"
    if part.article.startswith(fittings.CUP):
        return fittings.CUP_COLOUR
    return next((colour for article, of, colour in PAINT if part.article.startswith(article) and of in (None, code)), None)


def _shift(part: Part) -> Vector | None:
    if part.node == COLUMN_NODE and part.article.startswith(COLUMN):
        return COLUMN_DOWN
    return SHIFTS.get(part.name) or SHIFTS.get(part.node)


def _pieces(cad: Cad) -> list[Part]:
    by_name = {part.name: part for part in cad.parts}
    worms = {
        end: by_name[last].moved(Matrix.Translation((by_name[last].middle - by_name[before].middle) * MM), name=end)
        for end, last, before in WORM_ENDS
    }
    turned = {name: by_name[name].moved(fittings.quarter(by_name[name], "Z")) for name in TURNED}
    strut = by_name[STRUT]
    along = Matrix.Rotation(math.radians(layout.VGR_ARM_TURN_DEG), 4, "Z")
    more = [by_name[name].moved(Matrix.Translation(away * MM), name=f"{name}_more", node=node) for name, node, away in MORE]
    more.append(strut.moved(Matrix.Translation(STRUT_AT * MM) @ along @ Matrix.Translation(-strut.middle * MM), name=STRUT_NAME, node=ARM))
    return [*(worms.get(part.name) or turned.get(part.name) or part for part in cad.parts), *more]


def build(factory: bpy.types.Object, cad: Cad) -> None:
    cad.must_match(
        names=(MOTOR_SHAFT, WORM_SLEEVE, *SLEEVES, *CARRIAGE, *ARM_SWITCH_FOOT, *CLIPS, PLATE_CLIP, *TURNED, STRUT, *(name for name, _, _ in MORE), *(name for ends in WORM_ENDS for name in ends)),
        nodes=(ARM, HEAD, GRIPPER, ARM_SWITCH, LIFT_SWITCH, COLUMN_NODE),
        articles_with=[*(article for article, _, _ in PAINT), fittings.CUP, fittings.GEAR, COLUMN],
    )
    cad.parts = [fittings.redrawn(part) for part in _pieces(cad)]
    strip = next(part for part in cad.parts if part.node == STRIP)
    station = cad.station("VGR", factory, shift=_shift, new_nodes={STRIP: (ARM, tuple(strip.middle))}, paint=_paint)
    fittings.screws(station, SCREWS)
    gripper = bpy.data.objects[GRIPPER]
    at = gripper.matrix_world.inverted() @ station.matrix_world @ (Vector(GRIPPER_FRONT) * MM) / MM
    front = kit.group("VGRGripperFront", gripper, kit.FROM_PHOTOS, at, layout.VGR_ARM_TURN_DEG)
    wide, high = GRIPPER_FRONT_HALF
    kit.box("VGRGripperFront_plate", front, (-wide, -0.3, -high), (wide, 0.1, high), "ft_red")
    head = bpy.data.objects[HEAD]
    into = head.matrix_world.inverted() @ station.matrix_world
    for part in (part for part in cad.parts if part.name in SLEEVES):
        x, y, z = into @ (Vector((part.middle.x, part.middle.y, part.high.z)) * MM) / MM
        for what, radius, high, colour in (("ring", SLEEVE_RING, 0.05, "brick_end"), ("hole", SLEEVE_HOLE, 0.08, "hole_black")):
            kit.cylinder(f"VGRSleeve_{part.name}_{what}", head, (x, y, z), (x, y, z + high), radius, colour, segments=24)["source"] = kit.FROM_PHOTOS
