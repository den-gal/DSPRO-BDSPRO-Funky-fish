"""Build the 3D model of the camera station (SSC) and render previews.

This is a Blender script, not a module of the project:

    blender -b -P assets/camera_station/build.py -- --renders docs/camera/img

It writes camera_station.glb next to itself. The file holds two joints as
named nodes, "pan" and "tilt"; a viewer moves the camera by setting one
rotation on each. docs/camera/model.md describes that contract and says
which dimensions are measured and which are estimates.

All lengths below are millimetres; the exported file is in metres. The
camera looks along +Y at pan 0, and +X is on its right.
"""

import argparse
import math
import sys
from pathlib import Path

import bpy

MM = 0.001

# fischertechnik building blocks follow a 15 mm grid.
GRID = 15.0

# USB camera 152522, from the official datasheet: 45 x 30 x 30.5 mm. The
# drawing in the occupancy plan shows a flat housing, so the 30.5 mm is
# taken as housing plus lens.
CAMERA_WIDTH = 45.0
CAMERA_HEIGHT = 30.0
CAMERA_BODY_DEPTH = 16.0
LENS_LENGTH = 14.5

# The layout follows the drawing of the station in the occupancy plan
# (page 15); it has no dimensions, so lengths are block counts on the grid.
DECK_TOP = 150.0
# Slewing ring with 58 teeth of module 1.5.
RING_RADIUS = 43.5
RING_BOTTOM = DECK_TOP + GRID
RING_HEIGHT = 8.0
PAN_ORIGIN_Z = RING_BOTTOM + RING_HEIGHT + 4.0
TILT_AXIS_ABOVE_PAN = 72.5
# Tilt gear with 40 teeth of module 1.5, driven by a pinion with 10.
TILT_GEAR_RADIUS = 30.0
PINION_RADIUS = 7.5
PINION_Y = 22.0
CAMERA_BOTTOM_ABOVE_TILT_AXIS = 31.0
# Top of the pan reference switch; the tilt motor passes over it.
SWITCH_TOP = DECK_TOP + 3 * GRID

# Limits measured on the real unit (docs/camera/pan_tilt_unit.md), degrees.
PAN_RANGE_DEG = (-88.8, 89.0)
TILT_RANGE_DEG = (-88.8, 88.4)

Vector = tuple[float, float, float]

# name: (base colour, roughness, metallic, emission strength)
MATERIALS: dict[str, tuple[tuple[float, float, float, float], float, float, float]] = {
    "red": ((0.55, 0.012, 0.012, 1.0), 0.32, 0.0, 0.0),
    "black": ((0.012, 0.012, 0.014, 1.0), 0.42, 0.0, 0.0),
    "groove": ((0.0, 0.0, 0.0, 1.0), 0.9, 0.0, 0.0),
    "slot": ((0.035, 0.035, 0.04, 1.0), 0.8, 0.0, 0.0),
    "metal": ((0.62, 0.63, 0.65, 1.0), 0.28, 1.0, 0.0),
    "glass": ((0.01, 0.015, 0.04, 1.0), 0.05, 0.0, 0.0),
    "plug_green": ((0.02, 0.2, 0.06, 1.0), 0.5, 0.0, 0.0),
    "lamp_green": ((0.05, 0.75, 0.12, 1.0), 0.2, 0.0, 0.9),
    "lamp_yellow": ((0.85, 0.6, 0.02, 1.0), 0.2, 0.0, 0.0),
    "lamp_red": ((0.9, 0.03, 0.02, 1.0), 0.2, 0.0, 0.9),
    "label": ((0.55, 0.53, 0.42, 1.0), 0.6, 0.0, 0.0),
    "wire_yellow": ((0.8, 0.6, 0.02, 1.0), 0.5, 0.0, 0.0),
    "wire_green": ((0.05, 0.4, 0.08, 1.0), 0.5, 0.0, 0.0),
    "wire_orange": ((0.8, 0.25, 0.02, 1.0), 0.5, 0.0, 0.0),
    "floor": ((0.42, 0.42, 0.41, 1.0), 0.7, 0.0, 0.0),
}


def material(name: str) -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    colour, roughness, metallic, emission = MATERIALS[name]
    created = bpy.data.materials.new(name)
    created.use_nodes = True
    shader = created.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = colour
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    if emission > 0:
        shader.inputs["Emission Color"].default_value = colour
        shader.inputs["Emission Strength"].default_value = emission
    return created


def node(name: str, parent: bpy.types.Object | None, location_mm: Vector) -> bpy.types.Object:
    """An empty: a named point in the hierarchy that carries no shape."""
    empty = bpy.data.objects.new(name, None)
    empty.empty_display_size = 0.02
    bpy.context.scene.collection.objects.link(empty)
    empty.parent = parent
    empty.location = [value * MM for value in location_mm]
    return empty


class Part:
    """Shapes that end up as one mesh under one node.

    A viewer only ever moves "pan" and "tilt", so everything that moves
    together is joined: the exported file stays at a handful of nodes
    instead of one per block.
    """

    def __init__(self, name: str, parent: bpy.types.Object) -> None:
        self.name = name
        self.parent = parent
        self.pieces: list[bpy.types.Object] = []

    def _keep(self, obj: bpy.types.Object, colour: str, bevel_mm: float) -> bpy.types.Object:
        obj.data.materials.append(material(colour))
        if bevel_mm > 0:
            bevel = obj.modifiers.new("edges", "BEVEL")
            bevel.width = bevel_mm * MM
            bevel.segments = 2
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.modifier_apply(modifier="edges")
        self.pieces.append(obj)
        return obj

    def box(self, size: Vector, centre: Vector, colour: str, bevel_mm: float = 0.8, rotation: Vector = (0.0, 0.0, 0.0)) -> bpy.types.Object:
        bpy.ops.mesh.primitive_cube_add(size=1.0)
        obj = bpy.context.active_object
        obj.scale = [value * MM for value in size]
        bpy.ops.object.transform_apply(scale=True)
        obj.location = [value * MM for value in centre]
        obj.rotation_euler = rotation
        return self._keep(obj, colour, bevel_mm)

    def cylinder(self, radius: float, length: float, centre: Vector, colour: str, axis: str = "z") -> bpy.types.Object:
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=radius * MM, depth=length * MM)
        obj = bpy.context.active_object
        if axis == "x":
            obj.rotation_euler = (0.0, math.pi / 2, 0.0)
        elif axis == "y":
            obj.rotation_euler = (math.pi / 2, 0.0, 0.0)
        bpy.ops.object.transform_apply(rotation=True)
        obj.location = [value * MM for value in centre]
        # Smooth the wall only; smoothing the two caps as well shades them like domes.
        for polygon in obj.data.polygons:
            polygon.use_smooth = len(polygon.vertices) == 4
        return self._keep(obj, colour, 0.0)

    def block(self, size: Vector, centre: Vector, colour: str) -> None:
        """A building block: a box with the dark mounting groove down each side."""
        self.box(size, centre, colour)
        width, depth, height = size
        groove_length = height * 0.92
        if width >= GRID:
            for sign in (-1.0, 1.0):
                self.box((4.0, 0.3, groove_length), (centre[0], centre[1] + sign * depth / 2, centre[2]), "groove", bevel_mm=0.0)
        if depth >= GRID:
            for sign in (-1.0, 1.0):
                self.box((0.3, 4.0, groove_length), (centre[0] + sign * width / 2, centre[1], centre[2]), "groove", bevel_mm=0.0)

    def blocks(self, x_range: tuple[float, float], y_range: tuple[float, float], z_bottom: float, height: float, colour: str) -> None:
        """Fill a footprint with blocks on the 15 mm grid."""
        columns = round((x_range[1] - x_range[0]) / GRID)
        rows = round((y_range[1] - y_range[0]) / GRID)
        for column in range(columns):
            for row in range(rows):
                centre = (x_range[0] + (column + 0.5) * GRID, y_range[0] + (row + 0.5) * GRID, z_bottom + height / 2)
                self.block((GRID - 0.3, GRID - 0.3, height - 0.3), centre, colour)

    def gear(self, radius: float, thickness: float, centre: Vector, colour: str, teeth: int, axis: str) -> None:
        self.cylinder(radius, thickness, centre, colour, axis)
        for index in range(teeth):
            angle = 2 * math.pi * index / teeth
            along, across = (radius + 0.8) * math.cos(angle), (radius + 0.8) * math.sin(angle)
            if axis == "z":
                self.box((3.2, 2.2, thickness), (centre[0] + along, centre[1] + across, centre[2]), colour, 0.0, (0.0, 0.0, angle))
            else:
                self.box((thickness, 3.2, 2.2), (centre[0], centre[1] + along, centre[2] + across), colour, 0.0, (angle, 0.0, 0.0))

    def wire(self, points: list[Vector], colour: str, radius: float = 0.9) -> None:
        curve = bpy.data.curves.new("wire", "CURVE")
        curve.dimensions = "3D"
        curve.bevel_depth = radius * MM
        curve.bevel_resolution = 3
        spline = curve.splines.new("NURBS")
        spline.points.add(len(points) - 1)
        for point, (x, y, z) in zip(spline.points, points):
            point.co = (x * MM, y * MM, z * MM, 1.0)
        spline.use_endpoint_u = True
        spline.order_u = 3
        obj = bpy.data.objects.new("wire", curve)
        bpy.context.scene.collection.objects.link(obj)
        obj.data.materials.append(material(colour))
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.convert(target="MESH")
        self.pieces.append(bpy.context.active_object)

    def done(self) -> bpy.types.Object:
        bpy.ops.object.select_all(action="DESELECT")
        for piece in self.pieces:
            piece.select_set(True)
        bpy.context.view_layer.objects.active = self.pieces[0]
        bpy.ops.object.join()
        joined = bpy.context.active_object
        joined.name = self.name
        joined.data.name = self.name
        joined.parent = self.parent
        return joined


def encoder_motor(part: Part, corner: Vector, long_axis: str, face: Vector) -> None:
    """A red encoder motor, 30 x 30 x 60, with its 22 mm gearbox on the far end of ``long_axis``.

    ``corner`` is the low corner of the whole unit, ``face`` the centre of the round gearbox cover.
    """
    x, y, z = corner
    if long_axis == "y":
        part.box((30.0, 60.0, 30.0), (x + 15.0, y + 30.0, z + 15.0), "red", bevel_mm=2.0)
        part.box((30.0, 22.0, 30.0), (x + 15.0, y + 71.0, z + 15.0), "red", bevel_mm=1.5)
        for height in (8.0, 15.0, 22.0):
            part.box((0.4, 50.0, 1.4), (x + 30.0, y + 30.0, z + height), "groove", bevel_mm=0.0)
        part.cylinder(9.0, 3.0, face, "red", axis="x")
        part.cylinder(1.6, 3.6, face, "metal", axis="x")
    else:
        part.box((30.0, 30.0, 30.0), (x + 15.0, y + 15.0, z + 15.0), "red", bevel_mm=1.5)
        part.box((30.0, 30.0, 26.0), (x + 15.0, y + 15.0, z + 43.0), "black", bevel_mm=1.5)
        part.box((30.0, 30.0, 6.0), (x + 15.0, y + 15.0, z + 59.0), "red", bevel_mm=1.5)
        part.cylinder(9.0, 3.0, face, "red", axis="y")
        part.cylinder(1.6, 3.6, face, "metal", axis="y")


def lamp(part: Part, centre_xy: tuple[float, float], z_bottom: float, colour: str) -> None:
    """A lamp block on its black socket; the cap is ribbed."""
    x, y = centre_xy
    part.box((GRID, GRID, 7.5), (x, y, z_bottom + 3.75), "black", bevel_mm=0.5)
    part.box((GRID - 0.4, GRID - 0.4, GRID), (x, y, z_bottom + 15.0), colour, bevel_mm=1.2)
    for index in range(4):
        part.box((GRID - 3.0, 1.2, 0.8), (x, y - 4.5 + index * 3.0, z_bottom + 22.6), colour, bevel_mm=0.0)


def build_support(station: bpy.types.Object) -> None:
    """What does not move: the oven housing of the MPO, the base frame on it, the slewing ring and the pan drive."""
    x_min, x_max, y_half = -75.0, 90.0, 75.0
    x_mid, width = (x_min + x_max) / 2, x_max - x_min
    housing_top = DECK_TOP - 2 * GRID + 4.0

    housing = Part("mpo_housing", station)
    housing.box((width - 6.0, 2 * y_half - 6.0, housing_top), (x_mid, 0.0, housing_top / 2), "red", bevel_mm=2.0)
    housing.box((60.0, 1.0, 9.0), (x_mid - 10.0, y_half - 2.7, housing_top - 14.0), "label", bevel_mm=0.0)
    housing.done()

    deck = Part("deck", station)
    deck.box((width, 2 * y_half, 4.0), (x_mid, 0.0, DECK_TOP - 2.0), "black", bevel_mm=0.5)
    # The base plate is a grid of slots; those under the ring would never be seen.
    for column in range(round(width / GRID)):
        for row in range(round(2 * y_half / GRID)):
            x, y = x_min + (column + 0.5) * GRID, -y_half + (row + 0.5) * GRID
            if math.hypot(x, y) > RING_RADIUS and abs(y) < y_half - GRID and x_min + GRID < x < x_max - GRID:
                deck.box((8.0, 3.0, 0.4), (x, y, DECK_TOP), "slot", bevel_mm=0.0)
    # The frame: two layers of perforated beams round the plate.
    for layer in range(2):
        z = DECK_TOP + 4.0 - (layer + 0.5) * GRID
        for sign in (-1.0, 1.0):
            deck.box((width, GRID, GRID - 0.4), (x_mid, sign * (y_half - GRID / 2), z), "black")
            for index in range(round(width / GRID) - 2):
                deck.box((5.0, 0.4, 5.0), (x_min + (index + 1.5) * GRID, sign * y_half, z), "slot", bevel_mm=0.0)
        for x_edge, outward in ((x_min, -1.0), (x_max, 1.0)):
            deck.box((GRID, 2 * y_half - 2 * GRID, GRID - 0.4), (x_edge - outward * GRID / 2, 0.0, z), "black")
            for index in range(round(2 * y_half / GRID) - 2):
                deck.box((0.4, 5.0, 5.0), (x_edge, -y_half + (index + 1.5) * GRID, z), "slot", bevel_mm=0.0)
    for x in (-22.5, 22.5):
        for y in (-22.5, 22.5):
            deck.block((GRID, GRID, RING_BOTTOM - DECK_TOP), (x, y, (DECK_TOP + RING_BOTTOM) / 2), "black")
    deck.done()

    ring = Part("slew_ring", station)
    # gear() puts the teeth outside its radius, so the body ends at the root circle.
    ring.gear(RING_RADIUS - 1.5, RING_HEIGHT, (0.0, 0.0, RING_BOTTOM + RING_HEIGHT / 2), "black", 58, "z")
    ring.cylinder(34.0, 4.0, (0.0, 0.0, RING_BOTTOM + RING_HEIGHT + 2.0), "black")
    ring.done()

    drive = Part("pan_drive", station)
    # Motor M1 lies along the right edge; its shaft runs in front of the ring and carries the worm.
    motor_x, motor_y = 56.0, -22.0
    shaft_y, shaft_z = RING_RADIUS + 5.5, RING_BOTTOM + RING_HEIGHT / 2
    encoder_motor(drive, (motor_x, motor_y, DECK_TOP), "y", (motor_x + 31.0, motor_y + 71.0, DECK_TOP + 14.0))
    drive.cylinder(4.5, 14.0, (motor_x - 7.0, shaft_y, shaft_z), "black", axis="x")
    drive.cylinder(2.0, motor_x + 26.0, ((motor_x - 26.0) / 2, shaft_y, shaft_z), "metal", axis="x")
    drive.cylinder(5.5, 26.0, (0.0, shaft_y, shaft_z), "black", axis="x")
    drive.box((8.0, GRID, shaft_z - DECK_TOP + 6.0), (-24.0, shaft_y, (DECK_TOP + shaft_z + 6.0) / 2), "red", bevel_mm=1.5)
    # Traffic light on the motor (Q5 green, Q6 yellow, Q7 red); only green is lit when idle.
    for index, colour in enumerate(("lamp_green", "lamp_yellow", "red")):
        lamp(drive, (motor_x + 22.5, motor_y + 7.5 + index * GRID), DECK_TOP + 30.0, colour)
    # The separate red "online" lamp (Q8) on the front corner of the frame.
    lamp(drive, (motor_x + 22.5, 67.5), DECK_TOP + 4.0, "lamp_red")
    # Slotted red plates on the side of the frame, below the motor.
    for index in range(3):
        y = -37.5 + index * 30.0
        drive.box((2.5, 29.0, 22.0), (x_max + 1.25, y, DECK_TOP - 9.0), "red", bevel_mm=0.6)
        drive.box((0.4, 3.0, 12.0), (x_max + 2.5, y, DECK_TOP - 13.0), "groove", bevel_mm=0.0)
    # The factory labels this corner "Sensor Unit".
    drive.box((46.0, 1.2, 12.0), (x_max - 8.0, y_half + 0.8, DECK_TOP - 19.0), "label", bevel_mm=0.0)
    # A ribbon of single wires runs from the back of the motor down the side of the housing.
    for index, colour in enumerate(("wire_yellow", "wire_orange", "wire_green", "wire_yellow", "wire_green", "wire_orange")):
        x = motor_x + 6.0 + index * 3.0
        drive.wire([(x, motor_y, DECK_TOP + 15.0), (x, motor_y - 16.0, DECK_TOP + 16.0), (x + 22.0, -62.0, DECK_TOP - 8.0), (x + 20.0, -64.0, DECK_TOP - 60.0), (x + 12.0, -66.0, DECK_TOP - 110.0)], colour)
    drive.done()

    switch = Part("reference_switch", station)
    # I1, the pan reference switch. It stands outside the ring and stays below the tilt motor that swings over it.
    switch.block((GRID, GRID, SWITCH_TOP - DECK_TOP), (-60.0, 10.0, (DECK_TOP + SWITCH_TOP) / 2), "red")
    switch.box((4.0, 6.0, 6.0), (-51.0, 10.0, SWITCH_TOP - 6.0), "black", bevel_mm=0.4)
    switch.box((6.0, 5.0, 8.0), (-60.0, 19.5, DECK_TOP + 12.0), "plug_green", bevel_mm=0.3)
    switch.done()


def build_pan_assembly(pan: bpy.types.Object) -> None:
    """Everything that turns with the pan axis. The origin of ``pan`` is on that axis, on top of the ring."""
    body = Part("pan_body", pan)
    body.cylinder(38.0, 5.0, (0.0, 0.0, 2.5), "black")
    # Two cheeks carry the tilt axle: a black column, the red bearing block, an arch on top.
    for x in (-22.5, 22.5):
        body.box((GRID, 2 * GRID, 7.5), (x, 0.0, 8.75), "red", bevel_mm=0.6)
        body.blocks((x - 7.5, x + 7.5), (-GRID, GRID), 12.5, 45.0, "black")
        body.box((GRID - 0.3, 2 * GRID - 0.3, 30.0), (x, 0.0, 72.5), "red")
        # Shorter than the block: caps in one plane with the block faces render as dark patches.
        body.cylinder(GRID - 0.15, GRID - 1.0, (x, 0.0, 87.5), "red", axis="x")
        body.cylinder(3.5, GRID + 0.6, (x, 0.0, TILT_AXIS_ABOVE_PAN), "black", axis="x")
    body.box((30.0, GRID, GRID), (0.0, -7.5, 20.0), "black")
    body.box((30.0, GRID, 7.5), (0.0, -7.5, 8.75), "red", bevel_mm=0.6)

    # Tilt drive: motor M2 stands beside the left cheek, above the height of the pan reference switch.
    motor_bottom = SWITCH_TOP - PAN_ORIGIN_Z + 2.0
    pinion_z = TILT_AXIS_ABOVE_PAN - math.sqrt((TILT_GEAR_RADIUS + PINION_RADIUS) ** 2 - PINION_Y**2)
    # Its foot has to pass inside the switch, so it is one block only.
    body.block((GRID, GRID, motor_bottom - 5.0), (-37.5, 7.5, (motor_bottom + 5.0) / 2), "black")
    encoder_motor(body, (-60.0, PINION_Y - 15.0, motor_bottom), "z", (-45.0, PINION_Y + 16.0, motor_bottom + 14.0))
    body.cylinder(4.5, 12.0, (-24.0, PINION_Y, pinion_z), "black", axis="x")
    body.cylinder(2.0, 44.0, (-10.0, PINION_Y, pinion_z), "metal", axis="x")
    body.gear(PINION_RADIUS - 1.5, 8.0, (4.0, PINION_Y, pinion_z), "black", 10, "x")
    # I2, the tilt reference switch, on the front of the right cheek.
    body.box((GRID, 8.0, GRID), (22.5, 19.0, 42.0), "black", bevel_mm=0.8)
    body.box((6.0, 5.0, 8.0), (31.0, 19.0, 42.0), "plug_green", bevel_mm=0.3)
    for y in (PINION_Y - 8.0, PINION_Y + 8.0):
        body.box((5.0, 6.0, 8.0), (-62.5, y, motor_bottom + 44.0), "plug_green", bevel_mm=0.3)
    for y in (-8.0, 8.0):
        body.box((5.0, 6.0, 8.0), (32.0, y, 22.0), "plug_green", bevel_mm=0.3)

    # Leads of the motor, its encoder and the switch. They stay above the fixed pan switch and drop through the ring behind the cheeks.
    body.wire([(-65.0, PINION_Y - 8.0, motor_bottom + 44.0), (-74.0, 4.0, 52.0), (-62.0, -22.0, 44.0), (-36.0, -26.0, 30.0), (-12.0, -22.0, 8.0)], "wire_yellow")
    body.wire([(-65.0, PINION_Y + 8.0, motor_bottom + 44.0), (-78.0, 16.0, 58.0), (-68.0, -24.0, 50.0), (-38.0, -32.0, 34.0), (-6.0, -24.0, 8.0)], "wire_green")
    body.wire([(34.0, 19.0, 42.0), (44.0, 12.0, 36.0), (40.0, -14.0, 30.0), (24.0, -24.0, 18.0), (8.0, -22.0, 8.0)], "wire_orange")
    body.wire([(34.5, 8.0, 22.0), (44.0, 14.0, 30.0), (42.0, 28.0, 46.0), (33.5, 21.0, 44.0)], "wire_yellow")
    body.wire([(34.5, -8.0, 22.0), (42.0, -16.0, 24.0), (30.0, -26.0, 14.0), (14.0, -24.0, 8.0)], "wire_green")
    body.done()


def build_tilt_assembly(tilt: bpy.types.Object) -> None:
    """Everything that turns with the tilt axis. The origin of ``tilt`` is on that axis."""
    cradle = Part("tilt_cradle", tilt)
    cradle.cylinder(2.0, 66.0, (0.0, 0.0, 0.0), "metal", axis="x")
    cradle.gear(TILT_GEAR_RADIUS - 1.5, 6.0, (4.0, 0.0, 0.0), "black", 40, "x")
    cradle.cylinder(9.0, 9.0, (4.0, 0.0, 0.0), "red", axis="x")
    for index in range(6):
        angle = math.pi * index / 3
        cradle.cylinder(3.0, 6.4, (4.0, 19.0 * math.cos(angle), 19.0 * math.sin(angle)), "groove", axis="x")
    # The camera stands on the rim of the gear, between the two cheeks.
    cradle.box((28.0, GRID, 10.0), (0.0, 0.0, CAMERA_BOTTOM_ABOVE_TILT_AXIS - 5.0), "red")
    cradle.done()

    camera = Part("camera_body", tilt)
    centre_z = CAMERA_BOTTOM_ABOVE_TILT_AXIS + CAMERA_HEIGHT / 2
    centre_y = 2.0
    front_y = centre_y + CAMERA_BODY_DEPTH / 2
    back_y = centre_y - CAMERA_BODY_DEPTH / 2
    camera.box((CAMERA_WIDTH, CAMERA_BODY_DEPTH, CAMERA_HEIGHT), (0.0, centre_y, centre_z), "black", bevel_mm=3.0)
    camera.box((CAMERA_WIDTH - 8.0, 0.6, CAMERA_HEIGHT - 7.0), (0.0, front_y, centre_z), "slot", bevel_mm=0.0)
    # The housing has mounting grooves like a building block.
    for sign in (-1.0, 1.0):
        for offset in (-6.0, 6.0):
            camera.box((0.3, CAMERA_BODY_DEPTH * 0.6, 2.5), (sign * CAMERA_WIDTH / 2, centre_y, centre_z + offset), "groove", bevel_mm=0.0)
    camera.cylinder(12.5, 4.0, (0.0, front_y + 2.0, centre_z), "black", axis="y")
    camera.cylinder(9.5, LENS_LENGTH - 4.0, (0.0, front_y + 4.0 + (LENS_LENGTH - 4.0) / 2, centre_z), "black", axis="y")
    camera.cylinder(10.4, 3.0, (0.0, front_y + LENS_LENGTH - 1.5, centre_z), "black", axis="y")
    camera.cylinder(8.0, 0.6, (0.0, front_y + LENS_LENGTH, centre_z), "groove", axis="y")
    camera.cylinder(5.0, 0.6, (0.0, front_y + LENS_LENGTH + 0.2, centre_z), "glass", axis="y")
    # USB cable: out of the back, in an arc to the left, with its ferrite hanging free behind the tilt motor.
    camera.cylinder(3.0, 6.0, (-12.0, back_y - 3.0, centre_z + 4.0), "black", axis="y")
    camera.wire(
        [(-12.0, back_y - 5.0, centre_z + 4.0), (-22.0, back_y - 26.0, centre_z + 14.0), (-44.0, back_y - 32.0, centre_z - 2.0), (-50.0, back_y - 30.0, centre_z - 22.0), (-50.0, back_y - 30.0, centre_z - 34.0)],
        "black",
        radius=1.7,
    )
    camera.cylinder(6.0, 24.0, (-50.0, back_y - 30.0, centre_z - 46.0), "black")
    camera.wire([(-50.0, back_y - 30.0, centre_z - 57.0), (-48.0, back_y - 28.0, centre_z - 70.0), (-40.0, back_y - 24.0, centre_z - 82.0)], "black", radius=1.7)
    camera.done()
    # Where a renderer puts its virtual camera; it looks along local +Y (glTF -Z).
    node("optical_centre", tilt, (0.0, front_y + LENS_LENGTH, centre_z))


def build_station() -> tuple[bpy.types.Object, bpy.types.Object]:
    station = node("camera_station", None, (0.0, 0.0, 0.0))
    build_support(station)
    pan = node("pan", station, (0.0, 0.0, PAN_ORIGIN_Z))
    build_pan_assembly(pan)
    tilt = node("tilt", pan, (0.0, 0.0, TILT_AXIS_ABOVE_PAN))
    build_tilt_assembly(tilt)
    # Exported as glTF "extras", so a viewer needs no second file for the joints.
    pan["joint_axis_gltf"] = "-Y"
    pan["range_deg"] = list(PAN_RANGE_DEG)
    tilt["joint_axis_gltf"] = "+X"
    tilt["range_deg"] = list(TILT_RANGE_DEG)
    station["dimensions"] = "camera body from datasheet, layout from the drawing in the occupancy plan, lengths are block counts"
    return pan, tilt


def set_pose(pan: bpy.types.Object, tilt: bpy.types.Object, pan_deg: float, tilt_deg: float) -> None:
    """Pan grows to the right (clockwise from above), tilt grows upwards."""
    pan.rotation_euler = (0.0, 0.0, -math.radians(pan_deg))
    tilt.rotation_euler = (math.radians(tilt_deg), 0.0, 0.0)


def setup_render() -> list[bpy.types.Object]:
    """Lights, floor and render settings. Returns the helpers so they can be kept out of the export."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    # The default view transform desaturates; the block colours are the point here.
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("backdrop")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.85, 0.87, 0.9, 1.0)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55
    scene.world = world

    helpers: list[bpy.types.Object] = []
    bpy.ops.mesh.primitive_plane_add(size=40.0)
    floor = bpy.context.active_object
    floor.name = "render_floor"
    floor.data.materials.append(material("floor"))
    helpers.append(floor)
    for location, energy, size in (((-0.35, 0.5, 0.75), 11.0, 0.5), ((0.55, 0.15, 0.5), 6.0, 0.6), ((0.1, -0.5, 0.6), 6.0, 0.6)):
        bpy.ops.object.light_add(type="AREA", location=location)
        light = bpy.context.active_object
        light.data.energy = energy
        light.data.size = size
        aim = light.constraints.new("TRACK_TO")
        aim.target = floor
        aim.track_axis = "TRACK_NEGATIVE_Z"
        aim.up_axis = "UP_Y"
        helpers.append(light)
    return helpers


def render_view(path: Path, eye_mm: Vector, target_mm: Vector, focal_length_mm: float = 50.0) -> None:
    scene = bpy.context.scene
    camera_data = bpy.data.cameras.new("preview")
    camera_data.lens = focal_length_mm
    camera = bpy.data.objects.new("preview", camera_data)
    scene.collection.objects.link(camera)
    target = node("preview_target", None, target_mm)
    camera.location = [value * MM for value in eye_mm]
    aim = camera.constraints.new("TRACK_TO")
    aim.target = target
    aim.track_axis = "TRACK_NEGATIVE_Z"
    aim.up_axis = "UP_Y"
    scene.camera = camera
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(camera)
    bpy.data.objects.remove(target)


def export_glb(path: Path, helpers: list[bpy.types.Object]) -> None:
    bpy.ops.object.select_all(action="SELECT")
    for helper in helpers:
        helper.select_set(False)
    bpy.ops.export_scene.gltf(
        filepath=str(path),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_extras=True,
        export_yup=True,
    )


def main() -> None:
    arguments = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "camera_station.glb")
    parser.add_argument("--renders", type=Path, help="directory for preview images (default: none)")
    parser.add_argument("--only", help="render just this view, for a quick look while editing")
    args = parser.parse_args(arguments)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    pan, tilt = build_station()

    helpers: list[bpy.types.Object] = []
    if args.renders is not None:
        args.renders.mkdir(parents=True, exist_ok=True)
        helpers = setup_render()
        head = (0.0, 0.0, PAN_ORIGIN_Z + 50.0)
        whole = (0.0, 0.0, 150.0)
        # name: (eye, target, pan, tilt). The eyes repeat the viewpoints of the reference photos.
        views: dict[str, tuple[Vector, Vector, float, float]] = {
            "model_front": ((130.0, 480.0, 300.0), head, 0.0, 0.0),
            "model_head": ((150.0, 280.0, 330.0), head, 0.0, 0.0),
            "model_rear": ((-300.0, -330.0, 360.0), head, 0.0, -20.0),
            "model_whole": ((-420.0, 640.0, 430.0), whole, 0.0, 0.0),
            "model_posed": ((-420.0, 640.0, 430.0), whole, 50.0, -35.0),
            # The viewpoint of the drawing in the occupancy plan.
            "model_drawing_view": ((330.0, 330.0, 470.0), (5.0, 0.0, DECK_TOP + 55.0), 0.0, 0.0),
        }
        for name, (eye, target, pan_deg, tilt_deg) in views.items():
            if args.only is not None and name != args.only:
                continue
            set_pose(pan, tilt, pan_deg, tilt_deg)
            render_view(args.renders / f"{name}.png", eye, target)
        set_pose(pan, tilt, 0.0, 0.0)
    if args.only is None:
        export_glb(args.out, helpers)


if __name__ == "__main__":
    main()
