"""What our 24 V camera station has and the 9 V CAD does not: colours, lit lamps, lens glass, cables.

from_cad.py calls dress() after it has put the joints in. Everything here
is drawn with the helpers of assets/factory_24v/kit.py, in millimetres, and
coloured from kit.PALETTE, so the station matches the rest of the factory
model and stations.py leaves its materials alone.

Positions are in the frame of the cut-out station at pan 0 and tilt 0:
the camera looks along +Y, +X is on its right, Z = 0 is the floor of the
unit. In the factory +Y of this frame is the front of the factory turned
round: the camera faces the front, and +X here is the warehouse side.

Photos: ref/photo_01.jpg (front, above), photo_04.jpg (front left),
photo_05.jpg (right side of the factory, so the -X side here).
"""

import sys
from pathlib import Path
from typing import Sequence

import bpy
import numpy as np
from mathutils import Vector

ASSETS = Path(__file__).resolve().parents[1]
for needed in (ASSETS / "factory_24v", ASSETS / "camera_station"):
    if str(needed) not in sys.path:
        sys.path.insert(0, str(needed))
import from_cad  # noqa: E402
import kit  # noqa: E402

Point = Sequence[float]

SOURCE_PHOTOS = "drawn from photos 01, 04 and 05 of our factory; routes and sizes estimated to a few millimetres"
SOURCE_LENS = "lens glass and iris ring drawn on the lens of the CAD; colours from photos 01 and 04"

# The CAD colours are flat codes for kinds of parts; the same table as stations.py, for the materials of this unit.
CAD_COLOURS: dict[str, str] = {
    "mat_1": "ft_black",
    "mat_2": "ft_red",
    "mat_4": "ft_dark_grey",
    "mat_5": "steel",
    "mat_6": "wire_orange",
    "mat_7": "ft_white",
    "mat_10": "steel",
    "mat_11": "ft_green",
    "mat_12": "ft_red",
    "mat_13": "aluminium",
    "mat_19": "ft_black",
    "mat_20": "steel",
    "mat_21": "print_white",
    "mat_23": "ft_yellow",
    "mat_38": "wire_orange",
}
# (part of an object name, CAD material, colour): the part says more than the CAD colour. First match wins.
BY_PART: tuple[tuple[str, str, str], ...] = (
    # The USB camera and its holder are black (photos 01, 04, 05); the CAD draws the housing grey.
    ("MPOCameraRotor", "mat_4", "ft_black"),
    ("MPOCameraRotor", "mat_13", "ft_black"),
    # Motors of the 24 V factory show black cans in red housings (photos 02, 04), as in stations.py.
    ("EncoderMotor", "mat_13", "ft_black"),
    ("EncoderMotor", "mat_4", "ft_black"),
    ("Gear", "mat_4", "ft_black"),
    # Q5 green lamp and Q8 red "online" lamp are lit in photos 01 and 04; Q6 yellow and Q7 red are off.
    ("MPOLEDGreen", "mat_11", "led_green"),
    ("MPOLEDGreen", "mat_7", "led_green"),
    ("MPOLEDRedFront", "mat_2", "led_red"),
    ("MPOLEDRedFront", "mat_7", "led_red"),
    ("MPOLEDOrange", "mat_38", "ft_yellow"),
    ("MPOLED", "mat_13", "ft_dark_grey"),
    # Sign: white plate in a yellow frame with black text (photos 01, 04), like the signs of the other stations.
    ("MPOSign", "mat_2", "ft_yellow"),
    ("MPOSign", "mat_7", "print_white"),
    ("MPOSign", "mat_1", "print_black"),
)

# Fischertechnik single wires are about 1.3 mm thick (estimate from photo_04 against the 15 mm blocks).
WIRE_RADIUS = 0.65
# USB cable of camera 152522: about 4 mm (photo_01, against the 30 mm camera); ferrite about 30 x 13 mm (same photo).
USB_RADIUS = 2.0
FERRITE_RADIUS = 6.5
FERRITE_LENGTH = 30.0


def recolour(meshes: list[bpy.types.Object]) -> None:
    """Put every CAD material of the unit onto a colour of kit.PALETTE."""
    unknown: set[str] = set()
    for obj in meshes:
        for slot in obj.material_slots:
            if slot.material is None or slot.material.name in kit.PALETTE:
                continue
            cad = slot.material.name.split(".")[0]
            colour = next(
                (colour for part, material, colour in BY_PART if part in obj.name and material == cad),
                CAD_COLOURS.get(cad),
            )
            if colour is None:
                unknown.add(cad)
                continue
            slot.material = kit.material(colour)
    if unknown:
        raise RuntimeError(f"CAD materials of the camera station without a colour: {sorted(unknown)}")
    for made in [made for made in bpy.data.materials if made.users == 0]:
        bpy.data.materials.remove(made)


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
    """Glossy dark glass in a light iris ring on the front of the lens of the CAD."""
    patches = [patch for patch in from_cad.flat_round_faces(camera) if abs(float(np.dot(patch[2], tilt_axis))) < 0.3 and patch[0] > 0.004]
    # spread is the standard deviation of a ring of points, radius / sqrt(2).
    front_radius = min(patches, key=lambda patch: float(np.linalg.norm(patch[1] - front)))[0] * 2**0.5 / kit.MM
    group, origin = _frame("lens_glass", tilt, SOURCE_LENS)
    centre, ahead = _mm(front) - origin, Vector(tuple(float(value) for value in looks))
    kit.cylinder("iris_ring", group, centre, centre + 0.25 * ahead, 0.92 * front_radius, "steel", segments=32)
    kit.cylinder("glass", group, centre, centre + 0.45 * ahead, 0.68 * front_radius, "screen_off", segments=32)
    kit.cylinder("pupil", group, centre + 0.45 * ahead, centre + 0.5 * ahead, 0.22 * front_radius, "print_black", segments=16)


def usb_cable(station: bpy.types.Object, pan: bpy.types.Object, tilt: bpy.types.Object, camera_box: tuple[Vector, Vector]) -> None:
    """The black USB cable: out of the back of the camera, through a ferrite, down in a loop on the -X side.

    The cable crosses both joints. Each piece belongs to the side that moves
    and ends on the axis of its joint, so it turns there without a gap: the
    tilt piece ends on the tilt axis beside the left cheek, the pan piece
    on the pan axis inside the turntable, where the fixed piece goes on.
    """
    low, high = camera_box
    tilt_z = tilt.matrix_world.translation.z / kit.MM
    pan_z = pan.matrix_world.translation.z / kit.MM
    # photo_05: the cable leaves the top of the back face near the -X edge, arcs back and down beside the cheek.
    leaves = Vector((low.x + 7.0, low.y + 1.0, high.z - 7.0))
    on_tilt_axis = Vector((-60.0, 0.0, tilt_z))
    group, origin = _frame("usb_cable_tilt", tilt, SOURCE_PHOTOS)
    _wire(
        "usb_cable_camera",
        group,
        origin,
        [
            leaves + Vector((0.0, 4.0, 0.0)),
            leaves + Vector((0.0, -8.0, 2.0)),
            Vector((low.x - 8.0, low.y - 28.0, high.z + 2.0)),
            Vector((-42.0, -34.0, tilt_z + 32.0)),
            Vector((-52.0, -14.0, tilt_z + 12.0)),
            on_tilt_axis,
        ],
        "wire_black",
        USB_RADIUS,
    )

    group, origin = _frame("usb_cable_pan", pan, SOURCE_PHOTOS)
    # photos 01, 04, 05: the ferrite hangs behind the -X cheek a little below the tilt axis, slanted down to the back.
    ferrite_start = Vector((-64.0, -14.0, tilt_z - 6.0))
    ferrite_end = ferrite_start + Vector((2.0, -FERRITE_LENGTH * 0.9, -FERRITE_LENGTH * 0.44))
    kit.cylinder("ferrite", group, ferrite_start - origin, ferrite_end - origin, FERRITE_RADIUS, "rubber", segments=16)
    _wire(
        "usb_cable_loop",
        group,
        origin,
        [
            on_tilt_axis,
            Vector((-62.0, -6.0, tilt_z - 2.0)),
            ferrite_start,
            ferrite_end,
            Vector((-62.0, -50.0, tilt_z - 40.0)),
            # The loop hangs down the -X side to just above the turntable (photo_04), clear of the
            # reference switch of the pan axis, which the loop passes over at every pan angle.
            Vector((-62.0, -28.0, pan_z + 28.0)),
            Vector((-48.0, -40.0, pan_z + 19.0)),
            Vector((-22.0, -22.0, pan_z + 9.0)),
            Vector((0.0, 0.0, pan_z - 2.0)),
        ],
        "wire_black",
        USB_RADIUS,
    )

    group, origin = _frame("usb_cable_fixed", station, SOURCE_PHOTOS)
    # Below the turntable the cable runs out at the back of the deck and down into the oven roof; hidden but continuous.
    _wire(
        "usb_cable_down",
        group,
        origin,
        [
            Vector((0.0, 0.0, pan_z - 2.0)),
            Vector((0.0, 0.0, pan_z - 14.0)),
            Vector((-20.0, -40.0, 20.0)),
            Vector((-30.0, -68.0, 10.0)),
            Vector((-30.0, -72.0, -6.0)),
        ],
        "wire_black",
        USB_RADIUS,
    )


def tilt_motor_wires(pan: bpy.types.Object) -> None:
    """Grey cylinder and the yellow, orange and green wire loops at the front of the tilt motor M2 (photos 01, 04)."""
    group, origin = _frame("m2_wiring", pan, SOURCE_PHOTOS)
    # In both photos a grey cylinder lies across the top of the front of M2, tied with a black band; most likely
    # a ferrite on the motor leads. M2 of the CAD ends at y = 34, x -38..-8, z 75..108 (this frame).
    axis_y, axis_z = 41.0, 104.0
    kit.cylinder("m2_grey_cylinder", group, Vector((-37.0, axis_y, axis_z)) - origin, Vector((-11.0, axis_y, axis_z)) - origin, 6.0, "steel", segments=16)
    kit.cylinder("m2_cable_tie", group, Vector((-25.0, axis_y, axis_z)) - origin, Vector((-23.5, axis_y, axis_z)) - origin, 6.4, "rubber", segments=16)
    loops = {
        "wire_yellow": [(-40, 35, 96), (-47, 44, 88), (-44, 48, 76), (-30, 46, 72), (-14, 44, 80), (-6, 42, 96), (-12, 38, 109)],
        "wire_orange": [(-36, 35, 100), (-44, 46, 104), (-40, 50, 86), (-26, 48, 78), (-12, 46, 90), (-4, 40, 102)],
        "wire_green": [(-20, 35, 82), (-24, 45, 92), (-16, 48, 101), (-6, 44, 96), (0, 38, 86)],
        "wire_red": [(-46, 30, 90), (-52, 40, 80), (-50, 44, 68), (-38, 42, 66)],
    }
    for colour, points in loops.items():
        _wire(f"m2_{colour}", group, origin, [Vector(point) for point in points], colour)

    # photo_05: purple, blue, white and green leads loop over the back of the pan body to the green plugs.
    group, origin = _frame("pan_back_wiring", pan, SOURCE_PHOTOS)
    for offset, colour in enumerate(("wire_violet", "wire_blue", "wire_white", "wire_green")):
        shift = 3.0 * offset
        _wire(
            f"pan_back_{colour}",
            group,
            origin,
            [
                Vector((-30.0 + shift, -32.0, 100.0 - shift)),
                Vector((-34.0 + shift, -40.0, 88.0 - shift)),
                Vector((-20.0 + shift, -42.0, 72.0)),
                Vector((-6.0 + shift, -36.0, 76.0 + shift)),
                Vector((0.0 + shift, -32.0, 90.0)),
            ],
            colour,
        )


def lamp_wires(station: bpy.types.Object) -> None:
    """Leads of the lamps and the pan motor M1 on the fixed side (photos 01, 04): red, orange, white loops down the +X side.

    They end a little below the floor of the unit, inside the roof of the oven it stands on, where the real
    leads go down to the terminal strip.
    """
    group, origin = _frame("lamp_wiring", station, SOURCE_PHOTOS)
    loops = {
        "wire_orange": [(99, -22, 80), (104, -16, 66), (103, 2, 58), (101, 20, 40), (100, 34, 14), (100, 38, -6)],
        "wire_red": [(99, -18, 84), (106, -8, 70), (105, 10, 60), (102, 30, 44), (101, 42, 16), (101, 44, -6)],
        "wire_white": [(99, 26, 76), (105, 30, 62), (104, 22, 44), (101, 6, 30), (100, -10, 12), (100, -14, -6)],
        "wire_green": [(92, 50, 44), (96, 58, 36), (99, 54, 20), (100, 48, 4), (100, 46, -6)],
    }
    for colour, points in loops.items():
        _wire(f"lamp_{colour}", group, origin, [Vector(point) for point in points], colour)


def camera_box(camera: bpy.types.Object, tilt_z_m: float) -> tuple[Vector, Vector]:
    """Corners (mm) of the camera housing: the part of the tilt part above the tilt gear (outer radius 23.8 mm)."""
    points = from_cad.world_points(camera)
    above = points[points[:, 2] > tilt_z_m + 0.026]
    return _mm(above.min(axis=0)), _mm(above.max(axis=0))


def dress(station: bpy.types.Object, pan: bpy.types.Object, tilt: bpy.types.Object, front: np.ndarray, looks: np.ndarray, tilt_axis: np.ndarray) -> None:
    """Colours of our factory, lit lamps, lens glass, cables. Call with pan and tilt at 0."""
    camera = bpy.data.objects[from_cad.TILT_PART]
    recolour([obj for obj in station.children_recursive if obj.type == "MESH"])
    box = camera_box(camera, tilt.matrix_world.translation.z)
    print(f"CAMERA housing x[{box[0].x:.1f},{box[1].x:.1f}] y[{box[0].y:.1f},{box[1].y:.1f}] z[{box[0].z:.1f},{box[1].z:.1f}] mm")
    lens(tilt, camera, front, looks, tilt_axis)
    usb_cable(station, pan, tilt, box)
    tilt_motor_wires(pan)
    lamp_wires(station)
