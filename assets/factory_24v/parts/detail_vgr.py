"""VGR_DETAIL: the wiring on the arm and the tower of the gripper robot, which moves with them.

None of it is in the 9 V CAD: the terminal strips on the two encoder motors that ride along, with their red and green
plugs, the grey ferrite cores in the motor leads, the leads of the two limit switches, and the two colour ribbons that
rise in a V from one black cable tie at the foot of the tower, one to the lift motor, one to the motor of the arm. The
second changes its shape with the lift.

Coordinates are millimetres in the drawing of the CAD, that is, as if the robot stood in the pose in which the CAD
draws it (lift 47, turned by -2.9). Every place was triangulated from pictures of the robot in several poses, with
the pose of each fitted first: photos 1 and 3, camera frames 29, 35 and 37 at rest, and frames 404, 475 and 539 of
the order of 2026-11-30 with the arm down and turned. The rays of two frames meet within 1 mm; good to +-2.
"""

import math
from collections.abc import Sequence

import bpy
import joints
import kit
import layout
from cabling import ribbon
from cabling.route import Fold, Via
from kit import FROM_PHOTOS, MM
from mathutils import Matrix, Vector

Points = Sequence[tuple[float, float, float]]

# --- Terminal strips: two sockets in line, plugs in rows 1, 3, 4 and 6 on both sides ---------------------------------
SOCKET, STRIP_DEPTH, ROW_PITCH = 15.0, 10.0, 5.0
PLUG_ROWS = ((2.5, "plug_green"), (0.5, "ft_red"), (-0.5, "plug_green"), (-2.5, "ft_red"))
PLUG_LENGTH, PLUG_WIDTH, PLUG_HEIGHT = 12.0, 4.4, 5.6  # photo 3
# Middle of each strip and where its own axes point: across (the plugs), out (away from the motor), along (the rows).
LIFT_STRIP = (128.5, -138.0, 335.5), ((1, 0, 0), (0, 1, 0), (0, 0, 1))
ARM_STRIP = (104.0, -60.0, 251.0), ((0, 0, -1), (1, 0, 0), (0, -1, 0))

# --- Ferrite cores and the red clips beside them ----------------------------------------------------------------------
FERRITE_RADIUS = 4.8  # frames 404 and 539; +-0.7
LIFT_FERRITE = (124.2, -130.5, 311.0), (125.8, -129.0, 285.0)
ARM_FERRITE = (101.6, -103.0, 266.2), (98.5, -78.0, 268.2)
LIFT_CLIP, ARM_CLIP = (118.8, -134.5, 313.0), (109.5, -101.3, 240.1)
CLIP_SIZE = 8.0

# --- Plugs of the encoder at the lower end of the lift motor (end of the housing at z 291) ----------------------------
ENCODER_PLUG = (129.5, -164.0, 277.5), (134.5, -151.5, 291.0)
SUPPLY_PLUGS = (((130.8, -149.5, 277.5), (135.6, -144.5, 291.0), "plug_green"), ((129.3, -171.0, 276.5), (134.8, -166.5, 291.0), "ft_red"))

# --- Ribbons ----------------------------------------------------------------------------------------------------------
# 1.27 mm is the pitch of every ribbon cable of this kind. Photo 3 shows eight wires in each; the colours run on from
# one ribbon to the other (1 brown to 8 grey, 9 white to 16 blue), so both are halves of one 16-wire cable.
WIRE_PITCH, WIRE_RADIUS = 1.27, 0.64
# From the wire at the outer (+X) edge of the lift ribbon to the inner one (photo 3).
LIFT_WIRES = ("brown", "red", "orange", "yellow", "green", "blue", "violet", "grey")
# From the upper edge of the arm ribbon to the lower one (photo 3, frame 475).
ARM_WIRES = ("white", "black", "brown", "red", "orange", "yellow", "green", "blue")
TIE = (100.3, -116.5, 174.2)
# (point of the middle wire, direction across the ribbon)
ACROSS_LIFT = (0.93, -0.37, 0.0)
# It turns its edge to the front on the way down: in photo 3 it is 10 mm wide below the motor and 7.5 above the tie.
LIFT_RIBBON = (
    ((116.0, -134.0, 311.0), ACROSS_LIFT),
    ((114.5, -131.5, 290.0), ACROSS_LIFT),
    ((111.1, -128.0, 264.8), (0.85, -0.53, 0.0)),
    ((106.4, -121.0, 215.7), (0.66, -0.75, 0.0)),
    (TIE, (0.7, -0.7, 0.0)),
)
# Below the tie the two halves lie side by side: flat behind the foot of the tower, then in one fold and a round bow down
# through the turntable. Photo 1 shows the bow between tower and gear, brown to -X; frames 28 and 29, cut at height 113, the
# flat part (y -132 .. -112) and the fold (x 35 .. 56). Measured with the robot at rest, in the
# frame of the factory.
FOOT_LIFT = (
    [
        Via((98.2, -113.8, 174.2), (0.7, -0.7, 0.0)), Via((97.6, -115.0, 152.0), (0.7, -0.7, 0.0)), Via((95.0, -117.4, 134.0), (0.7, -0.7, 0.0)), Via((89.0, -120.0, 123.4), (0.3, -0.95, 0.0)), Via((78.0, -124.6, 120.6), (0.0, -1.0, 0.0)), Via((68.0, -126.4, 120.8), (0.0, -1.0, 0.0)), (40.9, -126.9, 120.8),
    ],
    Fold(1.6),
    [(40.9, -147.0, 122.6), (40.9, -155.0, 121.0), (40.9, -161.0, 115.0), (40.9, -163.6, 106.0), (40.9, -164.0, 94.0)],
)
FOOT_ARM = (
    [
        Via((98.7, -112.4, 174.2), (-0.93, 0.37, 0.0)), Via((98.2, -113.2, 154.0), (-0.95, 0.1, 0.0)), Via((95.6, -113.4, 136.0), (-0.75, -0.65, 0.0)), Via((89.0, -113.8, 125.6), (-0.3, -0.95, 0.0)), Via((80.0, -115.6, 121.4), (0.0, -1.0, 0.0)), Via((72.0, -116.5, 120.8), (0.0, -1.0, 0.0)), (51.1, -116.7, 120.8),
    ],
    Fold(1.6),
    [(51.1, -147.0, 122.6), (51.1, -155.0, 121.0), (51.1, -161.0, 115.0), (51.1, -163.6, 106.0), (51.1, -164.0, 94.0)],
)
RIBBON_LAYER = Vector((0.55, 1.4, 0.0))  # from the lift ribbon to the arm ribbon lying on it

# The arm ribbon: which body a point rides with, the point, the direction across. A viewer redraws the ribbon from
# these points in every pose. At the top it is the slack arc of photo 3; with the arm down it bulges to the side and
# hangs in a loop, as in frames 539 (lift 57), 475 (96) and 404 (121).
ROTOR, ARM = "VGR_DETAIL_ROTOR", "VGR_DETAIL_ARM"
ACROSS_ARM = (-0.34, 0.94, 0.0)
ARM_RIBBON = (
    (ROTOR, (100.9, -115.1, 168.0), (-0.8, 0.32, 0.0)),
    (ROTOR, (101.3, -115.0, 175.5), (-0.8, 0.32, 0.0)),
    (ROTOR, (127.0, -101.0, 198.0), ACROSS_ARM),
    (ARM, (143.5, -96.0, 190.0), ACROSS_ARM),
    (ARM, (131.0, -98.0, 219.0), (-0.25, 0.7, 0.0)),
    (ARM, (111.5, -101.3, 239.0), (-0.2, 0.55, 0.0)),
)

# --- Leads ------------------------------------------------------------------------------------------------------------
LEAD_RADIUS = 0.7


# (colour of the wire, points). On the tower: the plugs on the +X side of the strip run in one bundle to the clip.
ROTOR_LEADS = (
    ("green", ((147.5, -138.0, 348.0), (161.0, -136.5, 343.0), (167.0, -134.5, 328.0), (159.0, -134.0, 317.0), (142.0, -134.0, 313.5), (122.0, -134.5, 313.0))),
    ("brown", ((147.5, -138.0, 338.0), (160.0, -136.0, 338.5), (170.0, -134.0, 328.0), (161.0, -133.0, 315.5), (142.0, -133.0, 312.0), (122.0, -133.5, 312.0))),
    ("black", ((147.5, -138.0, 333.0), (157.0, -137.0, 332.5), (165.0, -135.5, 324.0), (157.0, -135.0, 314.5), (140.0, -135.5, 311.5), (122.0, -135.5, 312.0))),
    ("yellow", ((147.5, -138.0, 323.0), (155.0, -137.0, 325.0), (162.0, -136.0, 321.5), (154.0, -134.5, 313.0), (139.0, -134.0, 310.5), (122.0, -134.0, 311.0))),
    # The other side goes straight up from the clip (frame 35).
    ("blue", ((116.0, -135.0, 316.0), (107.5, -136.5, 326.0), (106.0, -138.0, 342.0), (109.5, -138.0, 348.0))),
    ("orange", ((116.0, -135.0, 315.0), (107.5, -137.5, 322.0), (106.5, -138.5, 333.0), (109.5, -138.0, 338.0))),
    ("yellow", ((116.0, -135.0, 314.0), (107.0, -138.5, 319.0), (106.0, -139.0, 328.0), (109.5, -138.0, 333.0))),
    ("white", ((116.0, -134.5, 313.0), (108.0, -137.0, 315.0), (106.5, -138.0, 320.0), (109.5, -138.0, 323.0))),
    # Encoder and motor supply: a loop below the motor, then up through the ferrite core (frames 404 and 539).
    ("yellow", ((131.5, -160.0, 279.0), (132.0, -158.0, 266.0), (131.5, -147.0, 257.5), (129.5, -137.0, 264.0), (126.5, -130.0, 286.0))),
    ("orange", ((132.5, -156.0, 279.0), (133.0, -154.0, 266.5), (132.5, -146.0, 260.0), (130.5, -136.5, 266.0), (125.0, -128.5, 286.0))),
    ("green", ((133.0, -147.0, 279.0), (133.0, -146.0, 268.0), (131.5, -140.0, 262.0), (129.0, -134.0, 268.0), (126.5, -128.0, 286.0))),
    ("yellow", ((123.0, -130.0, 310.0), (121.5, -131.5, 313.0), (118.8, -133.0, 314.5))),
    ("white", ((120.0, -131.0, 314.0), (125.0, -125.0, 310.0), (128.0, -122.5, 298.0), (126.5, -126.0, 284.0))),
    # Limit switch of the lift, a pair that arcs over the front of the head (photos 1, 2 and 3).
    *(
        (
            colour,
            (
                (109.5, -137.0, 338.0 + d), (98.0, -131.0, 352.0 + d), (72.0, -130.5, 353.0 + d), (55.0, -136.0, 354.5 + d),
                (56.5 + d, -157.0, 354.0), (54.0 + d, -177.0, 356.0), (50.5 + d, -200.0, 351.5), (48.0 + d, -207.5, 340.0),
                (43.0 + d, -210.0, 328.0 - d), (36.0, -210.0, 319.5 - d), (28.5, -208.0, 316.0 - d), (24.5 + d, -205.0, 317.3),
            ),
        )
        for colour, d in (("white", 0.0), ("violet", 1.4))
    ),
)
# On the arm: from the plugs above the strip to the ferrite core, from those below it to the clip, and from the core to
# the encoder at the front end of the motor (frames 404, 475 and 539).
ARM_LEADS = (
    ("green", ((104.0, -72.5, 269.0), (102.0, -73.5, 275.0), (99.5, -78.0, 270.0))),
    ("brown", ((104.0, -62.5, 269.0), (102.0, -64.0, 276.0), (98.5, -72.0, 275.5), (98.0, -80.0, 269.0))),
    ("yellow", ((104.0, -57.5, 269.0), (101.0, -57.0, 277.0), (97.5, -66.0, 277.0), (97.5, -79.0, 269.5))),
    ("white", ((104.0, -47.5, 269.0), (101.0, -45.5, 279.0), (97.0, -56.0, 279.5), (96.5, -70.0, 273.0), (97.5, -80.0, 267.5))),
    ("white", ((104.0, -72.5, 233.0), (107.0, -73.5, 227.0), (109.5, -80.0, 229.0), (109.5, -98.0, 241.0))),
    ("orange", ((104.0, -62.5, 233.0), (107.5, -62.0, 222.5), (110.0, -70.0, 217.5), (110.5, -84.0, 228.0), (110.0, -98.0, 240.5))),
    ("yellow", ((104.0, -57.5, 233.0), (108.0, -56.5, 221.5), (110.5, -68.0, 215.8), (111.5, -84.5, 226.5), (110.5, -98.0, 239.5))),
    ("white", ((104.0, -47.5, 233.0), (108.0, -48.5, 223.0), (110.0, -62.0, 215.0), (112.0, -84.0, 224.5), (111.0, -98.0, 238.5))),
    ("yellow", ((93.0, -107.0, 250.0), (94.5, -116.0, 251.0), (98.0, -113.5, 260.0), (101.5, -101.0, 266.0))),
    ("brown", ((90.0, -107.0, 256.0), (93.0, -118.0, 256.0), (98.0, -114.0, 264.0), (101.0, -101.0, 267.5))),
    ("green", ((96.0, -107.0, 246.0), (98.0, -114.0, 248.0), (101.5, -112.0, 258.0), (102.0, -101.0, 265.0))),
    ("orange", ((101.5, -106.0, 267.0), (100.0, -99.0, 273.5), (98.0, -86.0, 275.5), (99.0, -75.0, 271.0))),
    # Limit switch of the arm.
    ("white", ((49.0, -47.5, 280.5), (58.0, -48.5, 284.0), (74.0, -60.0, 277.0), (95.0, -72.0, 272.0))),
    ("blue", ((49.0, -49.0, 280.5), (58.0, -51.0, 282.0), (74.0, -63.0, 275.0), (95.0, -74.0, 270.5))),
)
# Plugs on the limit switches: lift (on the tower), arm (on the arm).
LIFT_SWITCH_PLUG = (21.7, -206.0, 315.0), (27.3, -194.0, 319.4)
ARM_SWITCH_PLUG = (38.0, -50.8, 278.3), (50.0, -45.2, 282.7)

# --- Black block with a red stud beside the front end of the arm, which the CAD lacks (photos 1 and 3; +-1.5) ---------
ARM_BLOCK, ARM_BLOCK_SEAM = ((51.0, -277.5, 246.0), (64.8, -262.5, 276.0)), 261.0
ARM_BLOCK_STUD = (64.8, -272.0, 266.5), (67.8, -267.5, 271.0)


def _frame(name: str, parent: bpy.types.Object, at: Sequence[float], axes: Sequence[Sequence[float]]) -> bpy.types.Object:
    """An empty whose x, y and z point along axes, turned as the CAD turns the robot."""
    node = kit.group(name, parent, FROM_PHOTOS)
    turn = Matrix.Rotation(math.radians(layout.VGR_ARM_TURN_DEG), 4, "Z") @ Matrix(axes).transposed().to_4x4()
    node.matrix_basis = Matrix.Translation(Vector(at) * MM) @ turn
    bpy.context.view_layer.update()
    return node


def _strip(name: str, parent: bpy.types.Object, at: Sequence[float], axes: Sequence[Sequence[float]]) -> None:
    strip = _frame(name, parent, at, axes)
    half, deep = SOCKET / 2, STRIP_DEPTH / 2
    for z in (-SOCKET, 0.0):
        kit.box("socket", strip, (-half, -deep, z + 0.1), (half, deep, z + SOCKET - 0.1), "ft_black", bevel=0.5)
    for row, colour in PLUG_ROWS:
        z = row * ROW_PITCH
        # The bare contact between the two plugs of a row shines in every frame.
        kit.box("contact", strip, (-1.6, deep, z - 0.9), (1.6, deep + 0.2, z + 0.9), "steel")
        for side in (-1.0, 1.0):
            inner, outer = sorted((side * half, side * (half + PLUG_LENGTH)))
            kit.box(
                "plug", strip, (inner, -PLUG_HEIGHT / 2, z - PLUG_WIDTH / 2), (outer, PLUG_HEIGHT / 2, z + PLUG_WIDTH / 2), colour, bevel=0.4
            )


def _clip(name: str, parent: bpy.types.Object, at: tuple[float, float, float]) -> None:
    half = CLIP_SIZE / 2
    kit.box(name, parent, tuple(value - half for value in at), tuple(value + half for value in at), "ft_red", bevel=1.0)


def _wires(colours: Sequence[str]) -> list[tuple[str, float]]:
    """Colour and place across the ribbon, in mm from its middle, of each wire."""
    return [(f"strand_{colour}", ((len(colours) - 1) / 2 - index) * WIRE_PITCH) for index, colour in enumerate(colours)]


def _as_drawn(rotor: bpy.types.Object) -> bpy.types.Object:
    """A group on the rotor in which the coordinates of the factory hold when the robot stands at rest."""
    joint = joints.BY_NAME["vgr_rotate"]
    group = kit.group("VGR_DETAIL_FOOT", rotor, FROM_PHOTOS)
    if "vgr_rotate" in bpy.data.objects:
        middle = Matrix.Translation(Vector(joint.origin) * MM)
        group.matrix_basis = middle @ Matrix.Rotation(math.radians(joint.cad), 4, "Z") @ middle.inverted()
    return group


def _arm_ribbon(bodies: dict[str, bpy.types.Object]) -> None:
    """One node for each wire, which a viewer bends as it bends a hose."""
    rotor = bodies[ROTOR]
    for index, (colour, offset) in enumerate(_wires(ARM_WIRES)):
        riding = [(body, Vector(point) + offset * Vector(across)) for body, point, across in ARM_RIBBON]
        now = [(rotor.matrix_world.inverted() @ bodies[body].matrix_world @ (point * MM)) / MM for body, point in riding]
        kit.flex_tube(f"vgr_arm_ribbon_{index}", rotor, now, riding, WIRE_RADIUS, colour, sides=6, step=4.0)


def _tie(parent: bpy.types.Object) -> None:
    across = Vector(ACROSS_LIFT).normalized()
    out = Vector((-across.y, across.x, 0.0))
    middle = Vector(TIE) + RIBBON_LAYER / 2
    corners = [middle + a * 6.6 * across + b * 2.2 * out for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]
    kit.tube("cable_tie", parent, corners, 0.8, "wire_black", sides=6)
    head = middle + 8.5 * across
    kit.box("cable_tie_head", parent, tuple(head - Vector((2.5, 2.5, 2.0))), tuple(head + Vector((2.5, 2.5, 2.0))), "wire_black", bevel=0.5)


def _leads(parent: bpy.types.Object, leads: Sequence[tuple[str, Points]]) -> None:
    for colour, points in leads:
        kit.tube("lead", parent, points, LEAD_RADIUS, f"coded_{colour}", sides=6, step=3.0)


def _body(name: str, factory: bpy.types.Object, joint_name: str) -> bpy.types.Object:
    """A group on a joint in which the coordinates of the CAD drawing hold in every pose."""
    joint = bpy.data.objects.get(joint_name)
    if joint is None:
        # A build without the stations has no joints; the wiring then stands as the CAD would.
        return kit.group(name, factory, FROM_PHOTOS)
    return kit.group(name, joint, FROM_PHOTOS, tuple(-value for value in joints.BY_NAME[joint_name].origin))


def build(factory: bpy.types.Object) -> None:
    rotor, arm = _body(ROTOR, factory, "vgr_rotate"), _body(ARM, factory, "vgr_lift")

    _strip("lift_strip", rotor, *LIFT_STRIP)
    kit.cylinder("lift_ferrite", rotor, *LIFT_FERRITE, FERRITE_RADIUS, "ferrite", segments=20)
    _clip("lift_clip", rotor, LIFT_CLIP)
    kit.box("encoder_plug", rotor, *ENCODER_PLUG, "ft_blue", bevel=0.4)
    for low, high, colour in SUPPLY_PLUGS:
        kit.box("supply_plug", rotor, low, high, colour, bevel=0.4)
    kit.box("lift_switch_plug", rotor, *LIFT_SWITCH_PLUG, "plug_green", bevel=0.4)
    ribbon.coded("lift_ribbon", rotor, ([Via(point, across) for point, across in LIFT_RIBBON],), [f"strand_{colour}" for colour in LIFT_WIRES], "left", uneven=0.8, seed=5)
    foot = _as_drawn(rotor)
    for name, course, colours in (("lift_ribbon_foot", FOOT_LIFT, LIFT_WIRES), ("arm_ribbon_foot", FOOT_ARM, ARM_WIRES)):
        ribbon.coded(name, foot, course, [f"strand_{colour}" for colour in colours], "left")
    _tie(rotor)
    _leads(rotor, ROTOR_LEADS)

    _strip("arm_strip", arm, *ARM_STRIP)
    kit.cylinder("arm_ferrite", arm, *ARM_FERRITE, FERRITE_RADIUS, "ferrite", segments=20)
    _clip("arm_clip", arm, ARM_CLIP)
    kit.box("arm_switch_plug", arm, *ARM_SWITCH_PLUG, "plug_green", bevel=0.4)
    _leads(arm, ARM_LEADS)
    (x_low, y_low, z_low), (x_high, y_high, z_high) = ARM_BLOCK
    for low, high in ((z_low, ARM_BLOCK_SEAM - 0.3), (ARM_BLOCK_SEAM + 0.3, z_high)):
        kit.box("arm_block", arm, (x_low, y_low, low), (x_high, y_high, high), "ft_black", bevel=0.6)
    kit.box("arm_block_stud", arm, *ARM_BLOCK_STUD, "ft_red", bevel=0.4)

    _arm_ribbon({ROTOR: rotor, ARM: arm})
