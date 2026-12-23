"""VGR_DETAIL: the wiring on the arm and the tower of the gripper robot, which moves with them.

None of it is in the 9 V CAD: the terminal strips on the two encoder motors that ride along, with their red and green
plugs, the grey ferrite cores in the motor leads, the leads of the two limit switches, and the two colour ribbons that
rise in a V from one black cable tie at the foot of the tower, one to the lift motor, one to the motor of the arm. The
second changes its shape with the lift.

Coordinates are millimetres in the drawing of the CAD, that is, as if the robot stood in the pose in which the CAD
draws it (lift 47, turned by -2.9). Every place was triangulated from pictures of the robot in several poses, with
the pose of each fitted first: photos 1, 2 and 3, camera frames 29, 35 and 37 at rest, and frames 404, 475 and 539 of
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
LIFT_STRIP = (129.3, -140.5, 336.0), ((1, 0, 0), (0, 1, 0), (0, 0, 1))
ARM_STRIP = (107.5, -59.2, 253.5), ((0, 0, -1), (1, 0, 0), (0, -1, 0))

# --- Ferrite cores and the red clips beside them ----------------------------------------------------------------------
FERRITE_RADIUS = 4.8  # frames 404 and 539; +-0.7
LIFT_FERRITE = (124.2, -130.5, 311.0), (125.8, -129.0, 285.0)
ARM_FERRITE = (92.0, -78.0, 267.9), (92.5, -100.0, 268.0)  # photos 1 and 2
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
TIE_RADIUS = 1.1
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
# Below the tie the two halves run behind the foot of the tower (photo 3: they are gone behind its profile at z 133), on each other
# along the turntable, and end in a round bow down through its middle, which stands in the light between tower and gear (photo 1:
# the front half with its blue wire to +X, the back half with its white one). Measured with the robot at rest, in the frame of the
# factory; +-2 where a photo shows it.
FOOT_LIFT = (
    [
        Via((98.2, -113.8, 174.2), (0.7, -0.7, 0.0)), Via((94.2, -114.6, 152.0), (0.7, -0.7, 0.0)), Via((88.0, -115.6, 131.0), (0.6, -0.8, 0.0)), Via((79.0, -115.6, 113.0), (0.2, -0.98, 0.0)), Via((69.0, -115.5, 105.2), (0.0, -1.0, 0.0)), Via((60.0, -115.2, 104.6), (0.0, -1.0, 0.0)), (43.6, -115.2, 104.6),
    ],
    Fold(1.6),
    [(43.6, -121.0, 109.5), (43.9, -126.5, 119.0), (44.3, -135.5, 123.5), (44.3, -146.0, 116.0), (43.5, -149.5, 105.0), (42.5, -148.5, 94.0)],
)
FOOT_ARM = (
    [
        Via((98.7, -112.4, 174.2), (-0.93, 0.37, 0.0)), Via((94.6, -112.8, 152.0), (-0.95, 0.1, 0.0)), Via((87.2, -113.6, 130.0), (-0.75, -0.65, 0.0)), Via((78.0, -115.4, 111.6), (-0.3, -0.95, 0.0)), Via((68.0, -114.6, 103.6), (0.0, -1.0, 0.0)), Via((60.0, -113.6, 102.6), (0.0, -1.0, 0.0)), (52.0, -113.6, 102.6),
    ],
    Fold(1.6),
    [(52.0, -119.0, 109.0), (52.3, -124.5, 119.0), (52.5, -133.5, 124.0), (52.0, -143.0, 117.0), (51.0, -146.5, 106.0), (50.0, -145.0, 94.0)],
)
# A bare end of wire that sticks out behind the foot of the tower (photo 3).
FOOT_LOOP = ((91.0, -112.0, 131.5), (94.5, -113.0, 131.8), (97.0, -113.5, 127.7), (94.5, -114.0, 123.6), (91.0, -114.0, 123.8))
RIBBON_LAYER = Vector((0.55, 1.4, 0.0))  # from the lift ribbon to the arm ribbon lying on it

# The arm ribbon: which body a point rides with, the point, the direction across. A viewer redraws the ribbon from
# these points in every pose. At rest it runs from the tie to the right and up, seen on its edge from the front, and ends in a fan
# of single wires below the motor (photos 2 and 3: the rays along both of its edges meet within 0.1 mm); with the arm down it bulges
# to the side and hangs in a loop, as in frames 539 (lift 57), 475 (96) and 404 (121).
ROTOR, ARM = "VGR_DETAIL_ROTOR", "VGR_DETAIL_ARM"
ACROSS_ARM = (-0.23, 0.97, 0.05)
ARM_RIBBON = (
    (ROTOR, (100.9, -115.1, 168.0), (-0.8, 0.32, 0.0)),
    (ROTOR, (101.6, -115.0, 177.5), (-0.7, 0.45, 0.1)),
    (ROTOR, (111.2, -112.9, 189.7), (-0.4, 0.75, 0.2)),
    (ARM, (132.0, -107.5, 163.8), (-0.3, 0.9, 0.1)),
    (ARM, (138.8, -103.7, 177.5), ACROSS_ARM),
    (ARM, (137.8, -102.2, 182.3), ACROSS_ARM),
)
ARM_FAN = (137.8, -102.2, 182.3)

# --- Leads ------------------------------------------------------------------------------------------------------------
LEAD_RADIUS = 0.65


# The pair of the limit switch of the lift: from the end of a ribbon behind the gears along the crossbar, once around the first clip,
# through the second one and in an arc over the front of the head (photos 1, 2 and 3: rays along it meet within 0.5 mm). (point of
# the white wire, where the violet one lies)
SWITCH_PAIR = (
    ((106.0, -131.5, 349.5), (0, 1, 0)), ((101.0, -131.5, 351.2), (0, 1, 0)), ((90.0, -131.3, 351.3), (0, 1, 0)), ((78.0, -131.0, 351.3), (0, 1, 0)),
    ((68.0, -131.5, 352.2), (0, 1, 0)), ((61.0, -132.4, 354.6), (0, 1, 0)), ((56.0, -132.6, 357.0), (0, 0, 1)), ((51.8, -132.8, 357.4), (0, 0, 1)),
    ((48.4, -135.1, 355.4), (0, 0, 1)), ((49.6, -139.4, 353.2), (0, 0, 1)), ((53.5, -141.6, 353.4), (0, 0, 1)), ((56.4, -143.0, 356.8), (1, 0, 0)),
    ((56.7, -149.0, 359.4), (1, 0, 0)), ((57.4, -156.3, 359.4), (1, 0, 0)), ((58.0, -162.5, 357.2), (1, 0, 0)), ((56.4, -168.5, 356.9), (1, 0, 0)),
    ((54.0, -174.8, 356.0), (1, 0, 0)), ((53.8, -181.0, 354.0), (1, 0, 0)), ((53.0, -188.5, 352.7), (1, 0, 0)), ((51.6, -196.0, 351.0), (1, 0, 0)),
    ((49.8, -202.4, 346.0), (1, 0, 0)), ((47.9, -208.2, 339.8), (1, 0, 0)), ((45.4, -213.2, 332.8), (1, 0, 0)), ((41.6, -215.8, 326.0), (1, 0, -0.5)),
    ((36.6, -214.0, 320.0), (0.7, 0, -0.7)), ((31.2, -210.2, 317.8), (0, 0, -1)), ((27.0, -205.6, 320.0), (0, 0, -1)), ((25.0, -203.0, 322.0), (0, 0, -1)),
)
# The ribbon in whose end it begins: bent over at the top, down behind the plugs of the strip to its clip (photos 1 and 3).
SWITCH_RIBBON_WIRES = ("red", "orange", "yellow", "green", "blue", "violet")
SWITCH_RIBBON = tuple(
    Via(point, (0.78, -0.62, 0.0))
    for point in ((109.9, -128.8, 351.4), (109.0, -130.2, 352.8), (107.9, -131.8, 351.4), (107.6, -132.6, 346.0), (108.4, -133.0, 332.0), (112.0, -133.2, 318.0))
)

# (colour of the wire, points). On the tower: the plugs on the +X side of the strip run in one bundle to the clip.
ROTOR_LEADS = (
    # Photo 3 shows them whole, and photo 1 how far they come to the front.
    ("green", ((147.9, -141.0, 347.5), (152.0, -144.0, 347.0), (156.0, -148.0, 345.4), (160.5, -151.0, 339.6), (161.2, -151.0, 335.6), (160.1, -148.0, 327.6), (156.9, -145.0, 322.3), (146.8, -139.0, 316.5), (141.8, -137.0, 315.2), (122.0, -134.5, 313.0))),
    ("brown", ((147.9, -141.0, 337.9), (151.9, -144.0, 339.5), (159.1, -150.0, 340.7), (162.3, -152.0, 338.4), (164.1, -152.4, 333.0), (162.2, -150.0, 325.6), (158.9, -147.0, 321.1), (148.6, -140.0, 315.3), (141.9, -137.0, 314.1), (122.0, -133.5, 312.0))),
    ("black", ((147.9, -141.0, 332.7), (152.5, -143.0, 333.6), (159.1, -148.0, 335.2), (161.6, -149.5, 334.2), (162.8, -150.0, 332.0), (160.7, -148.0, 325.2), (157.0, -145.0, 321.1), (146.8, -139.0, 315.6), (141.8, -137.0, 314.8), (122.0, -135.5, 312.0))),
    ("yellow", ((147.9, -141.0, 322.6), (151.6, -141.0, 323.9), (155.8, -142.0, 326.7), (159.5, -144.0, 329.0), (161.0, -148.0, 330.4), (160.5, -153.0, 330.8), (157.7, -157.0, 330.4), (154.4, -158.0, 328.8), (149.9, -153.0, 323.9), (145.6, -146.0, 319.4), (141.4, -139.0, 316.6), (122.0, -134.0, 311.0))),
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
    # Limit switch of the lift.
    ("white", tuple(point for point, _ in SWITCH_PAIR)),
    ("violet", tuple(tuple(here + 1.3 * way for here, way in zip(point, side, strict=True)) for point, side in SWITCH_PAIR)),
)
# On the arm: from the plugs above the strip in one bundle through the clip, over the ferrite core and round to the encoder at
# the front end of the motor (photos 1 and 2); from those below it to the end of the arm ribbon (photos 2 and 3).
ARM_LEADS = (
    ("yellow", ((107.5, -46.7, 271.0), (104.5, -46.0, 274.4), (98.1, -47.0, 275.2), (92.6, -51.0, 273.8), (91.7, -55.5, 273.2), (92.8, -65.6, 270.9), (93.6, -74.0, 270.0))),
    ("brown", ((107.5, -56.7, 272.0), (104.0, -53.0, 275.0), (97.0, -52.5, 274.4), (91.9, -57.5, 271.4), (92.4, -66.0, 269.8), (93.0, -74.0, 269.0))),
    ("green", ((107.5, -71.7, 272.0), (106.8, -70.0, 276.8), (104.6, -66.0, 278.6), (98.6, -57.8, 277.6), (94.4, -58.5, 272.6), (93.4, -67.0, 270.0), (93.8, -74.0, 268.8))),
    ("orange", ((93.6, -74.0, 270.2), (93.5, -78.5, 273.8), (92.4, -84.0, 276.6), (92.0, -89.0, 277.1), (91.9, -95.0, 275.9), (91.7, -100.0, 273.0), (91.7, -106.0, 270.4), (92.0, -112.0, 269.4))),
    ("yellow", ((93.0, -74.0, 269.6), (92.4, -78.5, 272.8), (91.2, -84.0, 275.4), (90.8, -89.0, 275.9), (90.8, -95.0, 274.8), (91.0, -100.0, 272.0), (92.0, -107.0, 268.6))),
    ("yellow", ((94.2, -74.0, 270.0), (98.4, -79.9, 272.4), (100.6, -88.0, 273.2), (99.6, -97.0, 272.0), (96.4, -106.0, 269.2))),
    ("green", ((93.0, -99.0, 270.0), (93.2, -108.0, 271.4), (94.4, -116.5, 270.6), (96.4, -122.0, 264.0), (97.0, -119.0, 250.0), (96.0, -107.0, 246.0))),
    ("brown", ((92.0, -99.0, 267.6), (91.6, -106.0, 268.4), (91.6, -113.5, 267.6), (92.0, -119.0, 263.0), (92.0, -116.5, 257.0), (90.0, -107.0, 256.0))),
    ("yellow", ((92.6, -99.0, 269.0), (92.6, -109.0, 269.6), (93.4, -118.5, 268.0), (94.8, -121.8, 260.0), (94.5, -117.5, 252.5), (93.0, -107.0, 250.0))),
    ("yellow", ((107.5, -46.7, 235.0), (109.0, -52.0, 226.0), (116.0, -66.0, 213.0), (126.5, -84.0, 199.0), (132.0, -95.0, 190.0), ARM_FAN)),
    ("yellow", ((107.5, -61.7, 235.0), (110.0, -65.0, 226.0), (118.0, -75.0, 212.0), (129.5, -90.0, 198.0), (134.0, -97.5, 189.0), ARM_FAN)),
    ("white", ((107.5, -56.7, 235.0), (108.0, -62.0, 222.0), (114.0, -74.0, 208.0), (122.5, -87.0, 199.0), (130.0, -95.0, 190.5), ARM_FAN)),
    ("blue", ((107.5, -71.7, 235.0), (108.0, -74.0, 222.0), (113.5, -81.0, 206.0), (121.5, -90.0, 197.6), (129.5, -96.5, 189.0), ARM_FAN)),
    ("black", ((113.0, -84.0, 222.0), (128.0, -88.0, 214.0), (138.5, -93.0, 204.0), (139.4, -98.0, 194.0), (138.4, -101.0, 187.0), ARM_FAN)),
    ("green", ((114.0, -88.0, 218.0), (130.0, -92.0, 210.0), (139.5, -95.5, 200.0), (140.0, -99.5, 191.0), (139.0, -101.5, 186.0), ARM_FAN)),
    ("orange", ((140.5, -97.0, 199.0), (143.0, -99.0, 194.5), (140.8, -100.0, 191.0), (142.4, -101.0, 187.0), (140.6, -102.0, 183.4), ARM_FAN)),
    # Limit switch of the arm: from its red plug down behind the crossbar.
    ("blue", ((52.0, -52.9, 278.0), (57.0, -54.5, 276.5), (60.5, -58.5, 271.0), (61.0, -65.0, 264.0), (61.5, -72.0, 254.0), (64.0, -76.0, 244.0))),
    ("white", ((52.0, -47.7, 278.0), (56.5, -50.0, 276.0), (59.0, -55.5, 270.0), (59.5, -63.0, 262.0), (60.0, -70.0, 252.0), (63.0, -74.0, 243.0))),
)
# Black bricks that the CAD lacks beside the front end of the arm, 45 mm high, with a groove across the top in which the red strip of
# stations/vgr.py ends, and a red one on the crossbar at its rear end (photos 1, 2 and 3; +-0.7).
ARM_BLOCK = (
    ((50.2, -274.9, 253.5), (65.0, -269.2, 268.3)), ((50.2, -274.9, 223.3), (65.0, -269.2, 253.2)),
    ((50.2, -265.4, 223.3), (65.0, -259.9, 268.3)), ((50.2, -270.0, 223.3), (61.0, -265.0, 264.5)),
)
ARM_REAR_BRICK = (61.2, -58.4, 272.0), (69.0, -50.8, 282.7)
# Plugs on the limit switches: lift (on the tower), arm (on the arm; photos 1 and 3, +-0.7).
LIFT_SWITCH_PLUGS = (((21.7, -204.0, 320.0), (27.3, -192.0, 324.4), "plug_green"), ((21.9, -201.5, 314.8), (27.1, -191.5, 319.0), "ft_red"))
ARM_SWITCH_PLUGS = (((41.4, -55.0, 275.8), (52.0, -50.8, 280.2), "ft_red"), ((41.4, -49.8, 275.8), (52.0, -45.6, 280.2), "plug_green"))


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


def _lift_ribbon(rotor: bpy.types.Object) -> None:
    """Eight round wires side by side, like the arm ribbon: it hangs in the shade of the head, where the dark valleys that
    ribbon.coded() draws would make it nearly black (photo 3)."""
    group = kit.group("lift_ribbon", rotor, FROM_PHOTOS)
    for index, (colour, offset) in enumerate(_wires(LIFT_WIRES)):
        kit.tube(f"lift_ribbon_{index}", group, [Vector(point) + offset * Vector(across) for point, across in LIFT_RIBBON], WIRE_RADIUS, colour, sides=6, step=4.0)


def _tie(parent: bpy.types.Object) -> None:
    across = Vector(ACROSS_LIFT).normalized()
    out = Vector((-across.y, across.x, 0.0))
    middle = Vector(TIE) + RIBBON_LAYER / 2
    # It hangs a little askew, its head lower (photo 3).
    drop = Vector((0.0, 0.0, -2.2))
    corners = [middle + a * (6.2 * across + drop) + b * 2.2 * out for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]
    kit.tube("cable_tie", parent, corners, TIE_RADIUS, "wire_black", sides=6)
    head = middle + 8.0 * across + drop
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
    for low, high, colour in LIFT_SWITCH_PLUGS:
        kit.box("lift_switch_plug", rotor, low, high, colour, bevel=0.4)
    _lift_ribbon(rotor)
    foot = _as_drawn(rotor)
    for name, course, colours in (("lift_ribbon_foot", FOOT_LIFT, LIFT_WIRES), ("arm_ribbon_foot", FOOT_ARM, ARM_WIRES)):
        ribbon.coded(name, foot, course, [f"strand_{colour}" for colour in colours], "left")
    kit.tube("foot_loop", foot, FOOT_LOOP, LEAD_RADIUS, "coded_yellow", sides=6, step=2.0)
    _tie(rotor)
    ribbon.coded("switch_ribbon", rotor, (SWITCH_RIBBON,), [f"strand_{colour}" for colour in SWITCH_RIBBON_WIRES], "left")
    _leads(rotor, ROTOR_LEADS)

    _strip("arm_strip", arm, *ARM_STRIP)
    kit.cylinder("arm_ferrite", arm, *ARM_FERRITE, FERRITE_RADIUS, "ferrite", segments=20)
    _clip("arm_clip", arm, ARM_CLIP)
    for low, high, colour in ARM_SWITCH_PLUGS:
        kit.box("arm_switch_plug", arm, low, high, colour, bevel=0.4)
    _leads(arm, ARM_LEADS)
    for low, high in ARM_BLOCK:
        kit.box("arm_block", arm, low, high, "ft_black", bevel=0.5)
    kit.box("arm_rear_brick", arm, *ARM_REAR_BRICK, "ft_red", bevel=0.5)

    _arm_ribbon({ROTOR: rotor, ARM: arm})
