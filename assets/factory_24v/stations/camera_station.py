"""The camera station (SSC): the unit of the 9 V CAD with joints, dressed like ours.

stations/ssc.py calls build() with the CAD unit in the scene. build() gives the
unit the nodes "camera_station", "pan", "tilt" and "optical_centre"
(docs/camera/model.md), which the viewer and the twin address, and draws
what our 24 V station has and the 9 V CAD does not: lens glass, the USB
cable with its ferrite and bridge, plugs and leads. ssc.py has the colours.

The CAD has no named axes and does not stand at pan 0 and tilt 0. build()
therefore works in a frame of the station: the pan axis is the Z axis, the
floor of the unit is Z = 0, and at pan 0 the camera looks along +Y with +X
on its right. In the factory +Y of this frame is the front of the factory
turned round: the camera faces the front, and +X here is the warehouse
side. Every position below is in that frame; build() puts the finished
station back where the CAD has it.
"""

import math
from collections.abc import Sequence

import bmesh
import bpy
import kit
import numpy as np
from mathutils import Matrix, Vector

UNIT = "MPOSensorUnit"
PAN_PART = "MPORotor"
TILT_PART = "MPOCameraRotor"


def flat_round_faces(obj: bpy.types.Object) -> list[tuple[float, np.ndarray, np.ndarray]]:
    """(radius, centre, normal) of every flat circular patch of the mesh, largest first.

    The CAD has no named axes. A flat round patch is the face of a gear, a
    turntable or a lens, and its centre and normal are a point on the axis
    and the direction of the axis.
    """
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    mesh.normal_update()
    found = []
    for patch in kit.patches(mesh, lambda face, other: face.normal.dot(other.normal) > 0.9998):
        island = {vertex for face in patch for vertex in face.verts}
        if len(island) < 24:
            continue
        points = np.array([obj.matrix_world @ vertex.co for vertex in island])
        centre = points.mean(axis=0)
        variance, directions = np.linalg.eigh(np.cov((points - centre).T))
        spread = np.sqrt(np.abs(variance))
        if spread[0] < 0.0003 and abs(spread[1] - spread[2]) < 0.15 * spread[2]:
            box_centre = (points.min(axis=0) + points.max(axis=0)) / 2
            found.append((float(spread[2]), box_centre, directions[:, 0]))
    mesh.free()
    return sorted(found, key=lambda patch: -patch[0])


def lens_axis(camera: bpy.types.Object, tilt_axis: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(centre of the front of the lens, direction the camera looks), from the round faces of the lens."""
    across = [patch for patch in flat_round_faces(camera) if abs(float(np.dot(patch[2], tilt_axis))) < 0.3 and patch[0] > 0.004]
    barrel = [patch for patch in across if abs(float(np.dot(patch[2], across[0][2]))) > 0.99]
    centres = np.array([patch[1] for patch in barrel])
    direction = across[0][2]
    # The lens sticks out of the housing: its faces lie on the side the camera looks to.
    if float(np.dot(centres.mean(axis=0) - kit.world_points(camera).mean(axis=0), direction)) < 0:
        direction = -direction
    front = centres[np.argmax(centres @ direction)]
    return front, direction


def about(point: Vector, angle: float, axis: str) -> Matrix:
    return Matrix.Translation(point) @ Matrix.Rotation(angle, 4, axis) @ Matrix.Translation(-point)


Point = Sequence[float]

SOURCE_PHOTOS = "triangulated in photos 1, 2 and 3 of our factory, +-3 mm; ends that no photo shows are estimates"
SOURCE_LENS = "glass and rings drawn on the lens of the CAD; colours from photos 1 and 3"

# Articles of the CAD that our station does not have: the round caps on the two posts (no photo shows them), and the
# bearing with its pin and brick on the side of the tilt motor, where ours has the strip of plugs (photo 3).
NOT_OURS = ("163201_", "37636_rollenlager_13", "verbindungsstuck_15_125", "baustein_5_92")

# --- Seen in the photos, mm in the frame of the factory, with pan and tilt where the photos have them -------------

# Fitted to the corners of the camera and to its lens in photos 1 and 3 (+-3): not the pose of the frames.
PHOTO_PAN, PHOTO_TILT = 35.0, -18.0

# The USB cable: out of the back of the camera, in a high arc to the ferrite at the end of the bridge behind the
# posts, out of its other end and down past the motor to the turntable.
CABLE_FROM_CAMERA = ((29.0, 214.0, 345.0), (27.5, 232.0, 347.5), (38.0, 245.0, 351.5))
CABLE_ARC = ((56.0, 251.0, 356.0), (72.0, 253.5, 358.5), (87.0, 254.0, 357.3), (101.0, 253.0, 351.7), (112.0, 250.0, 342.5), (118.0, 248.5, 331.0), (118.4, 246.5, 322.0))
FERRITE = ((118.5, 246.8, 322.2), (106.4, 229.0, 308.4))
# Two slots across its shell, on the side of the factory: gaps 0.0 and 0.2.
FERRITE_SLOTS = ((114.8, 238.2, 323.4), (109.2, 231.7, 317.9))
CABLE_DOWN = (
    (107.5, 230.0, 309.3),
    (98.0, 208.0, 303.0),
    (96.0, 188.0, 303.0),
    (99.0, 179.0, 296.0),
    (103.0, 184.0, 283.0),
    (104.0, 188.0, 271.0),
    (102.0, 200.0, 261.0),
    (90.0, 214.0, 256.0),
)
# A grey cylinder on the leads of the tilt motor, tied to the front of the motor.
LEAD_FERRITE = ((52.0, 184.0, 303.0), (69.5, 168.0, 308.5))
# The end of its cable tie stands off to the back, with the lock on it (gaps 0.7 and 1.3).
TIE_END = ((62.9, 180.1, 310.6), (66.5, 186.0, 313.6), (73.3, 194.7, 314.8))

# --- Plugs and leads that turn with pan, mm in the frame of the factory at pan 0 ----------------------------------

# Triangulated in photos 1 and 3 (+-2) and turned back by PHOTO_PAN; the leads are cut from photo 3 with the plane they
# hang in, 5 mm in front of the motor or beside it (+-3 along the view). What goes where: photo 3 and the press picture
# of 2020 (official_press_2020_24v_studio).
# Black strip of two blocks on the side of the motor. Four pairs of plugs sit in it, one in front, one behind.
STRIP = (((99.8, 203.5, 262.5), (105.6, 217.5, 277.4)), ((99.8, 203.5, 277.6), (105.6, 217.5, 293.5)))
STRIP_PLUG_X = (100.8, 105.0)
STRIP_PLUG_FRONT_Y, STRIP_PLUG_BACK_Y = (189.5, 203.5), (217.5, 231.5)
STRIP_PLUGS = ((290.2, "plug_green"), (280.3, "ft_red"), (275.0, "plug_green"), (265.2, "ft_red"))  # middle, z
PLUG_HEIGHT = 4.8
# In the switch of the tilt axis.
SWITCH_PLUGS = (((16.5, 203.0, 282.8), (31.6, 207.2, 287.4), "ft_red"), ((16.5, 203.0, 277.0), (31.6, 207.2, 281.6), "plug_green"))
# In the front of the tilt motor: supply left and right, encoder between them.
MOTOR_PLUGS = (
    ((62.0, 181.0, 266.3), (72.3, 185.8, 270.8), "plug_green"),
    ((74.8, 181.5, 267.8), (85.2, 185.8, 272.0), "wire_blue"),
    ((86.2, 181.0, 265.0), (97.8, 185.8, 269.6), "ft_red"),
)
# The motor of the pan axis is the same, this far away in the CAD; there too the photos show the three plugs.
PAN_MOTOR_FROM_TILT_MOTOR = (-106.0, -0.6, -37.5)
MOTOR_LEADS = (
    # From the left end of the grey cylinder to the plugs of the motor, four side by side (photos 2 and 3), and over the cylinder.
    ("strand_orange", ((74.3, 184.5, 302.0), (62.0, 180.6, 297.0), (55.6, 179.3, 288.8), (54.2, 179.2, 279.0), (58.5, 180.2, 271.8), (66.0, 181.5, 268.8))),
    ("strand_yellow", ((74.6, 183.4, 302.4), (67.0, 178.6, 295.0), (64.0, 178.2, 286.0), (66.2, 178.8, 277.0), (72.5, 180.0, 271.6), (78.6, 182.0, 270.6))),
    ("strand_orange", ((74.0, 184.0, 303.0), (64.5, 180.0, 296.0), (59.6, 179.0, 288.4), (58.4, 179.0, 279.3), (61.5, 180.0, 273.3), (67.0, 181.5, 270.5))),
    ("strand_yellow", ((74.5, 183.0, 301.5), (71.5, 179.0, 292.0), (73.1, 178.5, 282.3), (77.0, 179.5, 274.5), (80.0, 182.0, 271.5))),
    ("strand_yellow", ((74.0, 184.5, 304.0), (72.0, 184.5, 309.0), (81.3, 184.0, 313.2), (92.8, 183.5, 316.0), (99.3, 182.5, 313.0), (100.5, 181.5, 308.0), (97.0, 181.7, 305.5))),
    ("plc_wire_green", ((74.0, 183.0, 304.5), (72.0, 181.5, 308.5), (81.3, 181.0, 312.6), (92.8, 180.5, 315.2), (99.8, 180.0, 310.5), (97.2, 181.0, 307.5))),
    # From its right end: two in a bundle down to the motor, one of them with a small loop.
    ("strand_yellow", ((97.0, 181.5, 309.0), (102.5, 178.5, 305.0), (102.7, 177.0, 299.9), (98.5, 177.0, 290.4), (93.7, 176.5, 279.6), (88.8, 176.5, 268.5), (85.0, 175.0, 263.7), (80.4, 174.5, 262.2), (75.7, 176.0, 265.6), (71.6, 178.5, 269.0), (68.0, 181.5, 268.5))),
    ("strand_orange", ((97.0, 181.7, 307.0), (101.0, 177.5, 300.5), (96.8, 175.8, 291.0), (92.0, 175.5, 280.0), (87.3, 176.5, 270.0), (83.5, 178.0, 269.4), (80.5, 181.8, 269.0))),
    # And to the plugs of the strip.
    ("plc_wire_green", ((97.0, 181.7, 306.0), (100.0, 178.0, 303.0), (96.0, 177.5, 298.5), (93.3, 178.0, 292.6), (95.4, 177.5, 288.1), (101.0, 178.5, 289.3), (103.0, 184.5, 291.0), (103.0, 189.7, 290.2))),
    ("strand_yellow", ((97.0, 181.7, 305.0), (97.0, 179.5, 297.0), (90.5, 180.5, 286.0), (91.0, 180.5, 277.5), (96.4, 179.5, 272.3), (102.5, 182.0, 270.0), (103.0, 185.5, 267.4), (103.0, 189.7, 265.2))),
    ("wire_black", ((80.0, 182.0, 271.0), (88.0, 180.5, 274.0), (97.0, 181.5, 276.3), (102.2, 185.0, 275.4), (103.0, 189.7, 275.0))),
    # Over the top of the strip to the plugs behind it; where they end is an estimate.
    ("wire_red", ((103.0, 189.7, 280.3), (103.0, 186.0, 281.5), (103.0, 180.1, 284.1), (103.0, 176.2, 288.3), (103.0, 179.7, 292.3), (103.0, 189.5, 296.5), (103.4, 203.2, 298.5), (104.5, 217.0, 297.0), (106.6, 228.0, 293.0), (106.0, 236.5, 286.0), (103.0, 231.3, 280.3))),
    ("strand_yellow", ((97.0, 181.7, 307.5), (103.0, 183.0, 306.8), (103.0, 190.9, 304.2), (103.0, 201.3, 300.2), (102.6, 214.0, 297.5), (102.8, 228.0, 296.5), (103.0, 236.0, 294.0), (103.0, 231.3, 290.2))),
)
# The two leads of the end switch of the tilt axis: the red loop below the lens in every frame that looks down.
SWITCH_LEAD = ((13.0, 203.0, 281.5), (10.8, 196.0, 276.4), (17.5, 185.5, 273.0), (30.0, 178.5, 271.5), (41.0, 177.0, 270.4), (54.0, 180.0, 269.8), (64.0, 182.5, 269.0))

# --- Bricks that the CAD lacks, mm in the frame of the factory at pan 0 -------------------------------------------

# A bridge joins the backs of the two posts at the height of the tilt axis; its corners are the two round bricks that
# the CAD puts on top of the posts (web still austro-tec from the back; top z 318.5 +-2 in photos 1 and 3).
BRIDGE_LEFT, BRIDGE_RIGHT, BRIDGE_Y, BRIDGE_Z = 16.8, 84.4, 241.0, (304.0, 319.0)
BRIDGE_BRICKS = (("ft_black", 15.0), ("ft_red", 7.6), ("ft_black", 15.0))
BRICK = 15.0
# The two plugs of a lamp sit in the side of its holder away from the warehouse, the red one behind the green one
# and 2 mm higher (triangulated in photos 1 and 3, +-2). (x of that side, y of the middle, underside of the holder) of
# the four lamps; from there y and z of the middle of each plug.
LAMPS = ((-21.3, 196.5, 255.4), (-21.3, 219.0, 255.4), (-21.3, 241.5, 255.4), (-13.8, 166.5, 217.9))
LAMP_PLUG = (12.0, 4.2, 4.8)
LAMP_PLUGS = ((5.0, 6.2, "ft_red"), (-3.8, 4.2, "plug_green"))
# Leads of the three lamps on top: forward past the plugs in a bundle, then down in front of them to the lamp at the front (photos 1 and
# 3, gaps 0.5 to 2.5). Which strand belongs to which plug is a guess; the white ones shine from afar.
_BUNDLE = ((-0.6, 199.5, 259.6), (2.2, 184.0, 257.2), (2.6, 176.6, 251.0), (1.0, 175.0, 243.6), (-3.0, 173.0, 236.4), (-8.6, 171.4, 231.6))
LAMP_LEADS = (
    ("coded_white", ((-9.3, 246.5, 261.6), (-5.6, 241.0, 260.4), (-3.9, 214.7, 260.7), *_BUNDLE)),
    ("coded_white", ((-9.3, 237.7, 259.6), (-6.0, 233.0, 259.4), (-4.4, 214.5, 259.4), *((x - 1.0, y + 0.3, z - 1.1) for x, y, z in _BUNDLE))),
    ("coded_violet", ((-9.3, 224.0, 261.6), (-6.6, 219.0, 261.4), (-5.0, 210.0, 260.6), *((x - 2.2, y + 0.4, z - 0.6) for x, y, z in _BUNDLE))),
    ("coded_grey", ((-9.3, 215.2, 259.6), (-6.4, 212.0, 259.8), (-3.4, 206.0, 260.4), *((x + 1.0, y - 0.2, z + 0.9) for x, y, z in _BUNDLE))),
    ("coded_black", ((-9.3, 201.5, 261.6), (-5.5, 201.0, 262.0), (0.8, 197.0, 259.8), (4.0, 189.5, 254.6), (4.6, 178.0, 247.5), (2.0, 174.4, 241.0), (-4.0, 172.2, 234.4), (-8.6, 171.0, 231.0))),
    ("coded_brown", ((-9.3, 192.7, 259.6), (-6.0, 192.0, 259.8), (-0.6, 189.0, 256.8), (2.0, 183.0, 250.0), (1.6, 178.0, 243.6), (-3.2, 174.0, 236.0), (-8.0, 172.0, 230.0))),
    # From the plugs of the lamp at the front in a loop back to the bundle.
    ("coded_orange", ((-1.8, 171.5, 224.1), (3.0, 171.5, 223.6), (7.4, 173.4, 225.2), (4.6, 174.4, 228.0), (-2.0, 173.0, 230.0), (-8.6, 171.6, 231.8))),
    ("coded_orange", ((-1.8, 162.7, 222.1), (3.4, 164.4, 222.4), (8.0, 170.0, 224.2), (6.2, 173.2, 227.0), (-1.0, 172.4, 229.2), (-8.6, 171.0, 231.0))),
)

# Fischertechnik single wires are about 1.3 mm thick (photo 4, against the 15 mm bricks).
WIRE_RADIUS = 0.65
# Photos 1 and 3: cable 4 mm; ferrite 13.5 and 14.2 mm across; the grey cylinder 14 mm.
USB_RADIUS, FERRITE_RADIUS, LEAD_FERRITE_RADIUS = 2.0, 7.0, 7.0
CORE_EDGE = 1.4


def _mm(point: Vector | np.ndarray) -> Vector:
    return Vector(tuple(float(value) / kit.MM for value in point))


def _frame(name: str, parent: bpy.types.Object, source: str) -> tuple[bpy.types.Object, Vector]:
    """A group at the origin of parent, and that origin in mm, to draw station coordinates in it."""
    origin = parent.matrix_world.translation / kit.MM
    # kit.group places relative to the parent with no parent inverse; at rest pan and tilt are not turned.
    return kit.group(name, parent, source), origin


def _wire(name: str, group: bpy.types.Object, origin: Vector, points: Sequence[Point], colour: str, radius: float = WIRE_RADIUS) -> None:
    kit.tube(name, group, [Vector(point) - origin for point in points], radius, colour, sides=8)


def lens(tilt: bpy.types.Object, camera: bpy.types.Object, front: np.ndarray, looks: np.ndarray, tilt_axis: np.ndarray) -> None:
    """Glossy dark glass in the dull ring at the front of the lens tube of the CAD."""
    patches = [patch for patch in flat_round_faces(camera) if abs(float(np.dot(patch[2], tilt_axis))) < 0.3 and patch[0] > 0.004]
    # spread is the standard deviation of a ring of points, radius / sqrt(2).
    front_radius = min(patches, key=lambda patch: float(np.linalg.norm(patch[1] - front)))[0] * 2**0.5 / kit.MM
    group, origin = _frame("lens_glass", tilt, SOURCE_LENS)
    centre, ahead = _mm(front) - origin, Vector(tuple(float(value) for value in looks))
    kit.cylinder("iris_ring", group, centre, centre + 0.25 * ahead, 0.92 * front_radius, "lens_tube", segments=32)
    kit.cylinder("glass", group, centre, centre + 0.4 * ahead, 0.74 * front_radius, "print_black", segments=32)
    kit.cylinder("glass_ring", group, centre, centre + 0.5 * ahead, 0.46 * front_radius, "lens_tube", segments=24)
    kit.cylinder("pupil", group, centre, centre + 0.55 * ahead, 0.36 * front_radius, "glass_black", segments=24)


def _factory_to_station(station: bpy.types.Object, point: Point) -> Vector:
    """Factory mm to the frame of the station, which stands half a turn round on the pan axis."""
    x, y, z = point
    axis_x, axis_y, floor = station["pan_axis_mm"]
    return Vector((axis_x - x, axis_y - y, z - floor))


def _unturned(station: bpy.types.Object, tilt: bpy.types.Object, point: Point, tilts: bool) -> Vector:
    """A point seen in the photos, where it is at pan 0 (and tilt 0 if it tilts), mm, frame of the station."""
    seen = _factory_to_station(station, point)
    seen = Matrix.Rotation(math.radians(PHOTO_PAN), 3, "Z") @ seen
    if tilts:
        seen = about(_mm(tilt.matrix_world.translation), -math.radians(PHOTO_TILT), "X") @ seen
    return seen


def usb_cable(station: bpy.types.Object, pan: bpy.types.Object, tilt: bpy.types.Object) -> None:
    """The cable crosses the tilt joint; a viewer redraws that piece like a hose (parts/pneumatics.py)."""
    group, origin = _frame("usb_cable_pan", pan, SOURCE_PHOTOS)
    # The file has the tilt of the photos; the viewer bends it to any other.
    drawn = [_unturned(station, tilt, point, False) - origin for point in (*CABLE_FROM_CAMERA, *CABLE_ARC)]
    riding = [
        (node.name, _unturned(station, tilt, point, node is tilt) - _mm(node.matrix_world.translation))
        for node, points in ((tilt, CABLE_FROM_CAMERA), (pan, CABLE_ARC))
        for point in points
    ]
    kit.flex_tube("usb_cable_arc", group, drawn, riding, USB_RADIUS, "wire_black", sides=10)
    start, end = (_unturned(station, tilt, point, False) - origin for point in FERRITE)
    _core("ferrite", group, start, end, FERRITE_RADIUS, "wire_black")
    along = (end - start).normalized()
    for index, point in enumerate(FERRITE_SLOTS):
        from_start = _unturned(station, tilt, point, False) - origin - start
        out = (from_start - from_start.dot(along) * along).normalized()
        middle, across = start + from_start.dot(along) * along, out.cross(along)
        # Six pieces that follow the round shell for 5 mm.
        bow = [middle + (FERRITE_RADIUS + 0.02) * (math.cos(turn) * out + math.sin(turn) * across) for turn in (0.36 * (step / 3 - 1.0) for step in range(7))]
        built = bmesh.new()
        low, high = ([built.verts.new(point + side * 0.5 * along) for point in bow] for side in (-1, 1))
        for step in range(6):
            built.faces.new((low[step], low[step + 1], high[step + 1], high[step]))
        name = f"ferrite_slot_{index}"
        kit.add(name, group, kit.from_bmesh(name, built), "hole_black")
    pan_z = pan.matrix_world.translation.z / kit.MM
    down = [_unturned(station, tilt, point, False) for point in CABLE_DOWN]
    _wire("usb_cable_loop", group, origin, [*down, Vector((0.0, 0.0, pan_z - 2.0))], "wire_black", USB_RADIUS)

    group, _ = _frame("usb_cable_fixed", station, SOURCE_PHOTOS)
    # Below the turntable it goes on inside the deck; the cables of the factory take it from there.
    below = [Vector((0.0, 0.0, pan_z - 2.0)), Vector((0.0, 0.0, pan_z - 14.0)), Vector((-15.0, -25.0, 20.0))]
    _wire("usb_cable_down", group, Vector(), below, "wire_black", USB_RADIUS)


def _core(name: str, group: bpy.types.Object, start: Vector, end: Vector, radius: float, colour: str) -> None:
    """The shell of a ferrite core: a cylinder with broken edges (photos 1 and 3)."""
    along = (end - start).normalized()
    kit.cylinder(name, group, start + CORE_EDGE * along, end - CORE_EDGE * along, radius, colour, segments=24)
    for index, (tip, way) in enumerate(((start, along), (end, -along))):
        kit.cylinder(f"{name}_end_{index}", group, tip + CORE_EDGE * way, tip, radius, colour, segments=24, end_radius=radius - CORE_EDGE)


def _box(station: bpy.types.Object, group: bpy.types.Object, origin: Vector, name: str, low: Point, high: Point, colour: str) -> None:
    """A box between two corners in the frame of the factory at pan 0."""
    # Half a turn about Z swaps low and high.
    a, b = _factory_to_station(station, low) - origin, _factory_to_station(station, high) - origin
    kit.box(name, group, (b.x, b.y, a.z), (a.x, a.y, b.z), colour, bevel=0.4)


def leads(station: bpy.types.Object, pan: bpy.types.Object, tilt: bpy.types.Object) -> None:
    group, origin = _frame("m2_wiring", pan, SOURCE_PHOTOS)
    start, end = (_unturned(station, tilt, point, False) - origin for point in LEAD_FERRITE)
    _core("m2_grey_cylinder", group, start, end, LEAD_FERRITE_RADIUS, "ferrite")
    middle, along = (start + end) / 2, (end - start).normalized()
    kit.cylinder("m2_cable_tie", group, middle - 0.9 * along, middle + 0.9 * along, LEAD_FERRITE_RADIUS + 0.5, "rubber", segments=20)
    tie = [_unturned(station, tilt, point, False) - origin for point in TIE_END]
    kit.tube("m2_cable_tie_end", group, tie, 0.8, "rubber", sides=6)
    kit.box("m2_cable_tie_lock", group, tie[-1] - Vector((2.0, 2.0, 1.6)), tie[-1] + Vector((2.0, 2.0, 1.6)), "rubber", bevel=0.4)
    switch = []
    for (low, high, _), below in zip(SWITCH_PLUGS, (0.0, 1.4)):
        end_of_plug = (low[0], (low[1] + high[1]) / 2, (low[2] + high[2]) / 2)
        switch.append(("coded_red", (end_of_plug, *((x, y, z - below) for x, y, z in SWITCH_LEAD))))
    for index, (colour, points) in enumerate((*MOTOR_LEADS, *switch)):
        _wire(f"m2_lead_{index}", group, origin, [_factory_to_station(station, point) for point in points], colour)


def plugs(station: bpy.types.Object, pan: bpy.types.Object) -> None:
    group, origin = _frame("m2_plugs", pan, SOURCE_PHOTOS)
    for index, (low, high) in enumerate(STRIP):
        _box(station, group, origin, f"m2_strip_{index}", low, high, "ft_black")
    for index, (z, colour) in enumerate(STRIP_PLUGS):
        for side, (y_low, y_high) in (("front", STRIP_PLUG_FRONT_Y), ("back", STRIP_PLUG_BACK_Y)):
            low, high = (STRIP_PLUG_X[0], y_low, z - PLUG_HEIGHT / 2), (STRIP_PLUG_X[1], y_high, z + PLUG_HEIGHT / 2)
            _box(station, group, origin, f"m2_strip_plug_{side}_{index}", low, high, colour)
    for index, (low, high, colour) in enumerate((*SWITCH_PLUGS, *MOTOR_PLUGS)):
        _box(station, group, origin, f"m2_plug_{index}", low, high, colour)

    group, origin = _frame("lamp_plugs", station, SOURCE_PHOTOS)
    away = Vector(PAN_MOTOR_FROM_TILT_MOTOR)
    for index, (low, high, colour) in enumerate(MOTOR_PLUGS):
        _box(station, group, origin, f"m1_plug_{index}", Vector(low) + away, Vector(high) + away, colour)
    _, width, height = LAMP_PLUG
    for index, (x, y, z) in enumerate(LAMPS):
        for shift, up, colour in LAMP_PLUGS:
            low = Vector((x, y + shift - width / 2, z + up - height / 2))
            high = low + Vector(LAMP_PLUG)
            _box(station, group, origin, f"lamp_plug_{index}_{colour}", low, high, colour)
    for index, (colour, points) in enumerate(LAMP_LEADS):
        _wire(f"lamp_lead_{index}", group, origin, [_factory_to_station(station, point) for point in points], colour)


def bricks(station: bpy.types.Object, pan: bpy.types.Object) -> None:
    group, origin = _frame("bridge", pan, SOURCE_PHOTOS)
    low_z, high_z = BRIDGE_Z
    for name, x in (("left", BRIDGE_LEFT), ("right", BRIDGE_RIGHT - BRICK)):
        _box(station, group, origin, f"bridge_post_{name}", (x, BRIDGE_Y - BRICK, low_z), (x + BRICK, BRIDGE_Y, high_z), "ft_black")
    x = BRIDGE_LEFT + BRICK
    for index, (colour, length) in enumerate(BRIDGE_BRICKS):
        _box(station, group, origin, f"bridge_{index}", (x, BRIDGE_Y, low_z), (x + length, BRIDGE_Y + BRICK, high_z), colour)
        x += length
    for name, corner_x, side in (("left", BRIDGE_LEFT + BRICK, -1.0), ("right", BRIDGE_RIGHT - BRICK, 1.0)):
        arc = [
            (corner_x + side * BRICK * math.cos(turn), BRIDGE_Y + BRICK * math.sin(turn)) for turn in (math.pi / 2 * step / 8 for step in range(9))
        ]
        outline = [_factory_to_station(station, (px, py, low_z)) - origin for px, py in ((corner_x, BRIDGE_Y), *arc)]
        kit.prism(f"bridge_corner_{name}", group, [(point.x, point.y) for point in outline], outline[0].z, outline[0].z + high_z - low_z, "ft_red")


def dress(
    station: bpy.types.Object, pan: bpy.types.Object, tilt: bpy.types.Object, front: np.ndarray, looks: np.ndarray, tilt_axis: np.ndarray
) -> None:
    """What our station has and the CAD does not. Call with pan and tilt at 0."""
    lens(tilt, bpy.data.objects[TILT_PART], front, looks, tilt_axis)
    usb_cable(station, pan, tilt)
    leads(station, pan, tilt)
    plugs(station, pan)
    bricks(station, pan)


def build(factory: bpy.types.Object) -> None:
    """Make the unit of the CAD the part SSC of factory, with joints and extras. The CAD must be in the scene."""
    unit = bpy.data.objects[UNIT]
    pan_part, tilt_part = bpy.data.objects[PAN_PART], bpy.data.objects[TILT_PART]
    in_factory = unit.matrix_world.copy()
    unit.parent = None
    unit.matrix_world = in_factory
    bpy.context.view_layer.update()
    meshes = [obj for obj in (unit, *unit.children_recursive) if obj.type == "MESH"]

    # The turntable is the largest round face of the pan part, the tilt gear that of the tilt part.
    turntable = flat_round_faces(pan_part)[0]
    tilt_gear = flat_round_faces(tilt_part)[0]
    _, looks = lens_axis(tilt_part, tilt_gear[2])
    lowest = min(float(kit.world_points(obj)[:, 2].min()) for obj in meshes)

    # Into the frame of the station: the pan axis onto the Z axis and the floor of the unit to Z = 0, then
    # quarter turns until the camera looks towards +Y. Whole quarter turns keep the unit square to the factory.
    to_station = Matrix.Rotation(round(math.atan2(looks[0], looks[1]) / (math.pi / 2)) * (math.pi / 2), 4, "Z") @ Matrix.Translation(
        Vector((-turntable[1][0], -turntable[1][1], -lowest))
    )
    kit.move(unit, to_station)

    station = kit.empty("camera_station", None, Vector((0.0, 0.0, 0.0)))
    station["pan_axis_mm"] = [float(turntable[1][0]) / kit.MM, float(turntable[1][1]) / kit.MM, lowest / kit.MM]
    kit.adopt(unit, station)
    turntable = flat_round_faces(pan_part)[0]
    pan = kit.empty("pan", station, Vector((0.0, 0.0, turntable[1][2])))
    # The CAD is not drawn at pan 0 and tilt 0. Turn each part back by what the lens shows, so that zero means straight and level.
    _, looks = lens_axis(tilt_part, flat_round_faces(tilt_part)[0][2])
    rest_pan = math.atan2(looks[0], looks[1])
    kit.move(pan_part, Matrix.Rotation(rest_pan, 4, "Z"))
    kit.adopt(pan_part, pan)

    tilt_gear = flat_round_faces(tilt_part)[0]
    tilt_origin = Vector((0.0, 0.0, float(tilt_gear[1][2])))
    tilt = kit.empty("tilt", pan, tilt_origin)
    _, looks = lens_axis(tilt_part, tilt_gear[2])
    rest_tilt = math.asin(max(-1.0, min(1.0, float(looks[2]))))
    kit.move(tilt_part, about(tilt_origin, -rest_tilt, "X"))
    kit.adopt(tilt_part, tilt)

    front, looks = lens_axis(tilt_part, flat_round_faces(tilt_part)[0][2])
    kit.empty("optical_centre", tilt, Vector(front))
    print(f"REST pan {math.degrees(rest_pan):.2f} deg, tilt {math.degrees(rest_tilt):.2f} deg; now looks along {np.round(looks, 3)}")
    print(
        f"AXES pan joint {pan.matrix_world.translation.z * 1000:.1f} mm above the floor of the unit, tilt axis {tilt_origin.z * 1000:.1f} mm, lens {np.round(front * 1000, 1)} mm"
    )

    dress(station, pan, tilt, front, looks, flat_round_faces(tilt_part)[0][2])

    station["dimensions"] = "fischertechnik CAD of the factory"

    stands_at = to_station.inverted()
    ssc = kit.group("SSC", factory, kit.FROM_CAD, tuple(stands_at.translation / kit.MM))
    station.matrix_world = stands_at
    bpy.context.view_layer.update()
    kit.adopt(station, ssc)
