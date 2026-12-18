"""PLC: the Siemens ET 200SP station that controls the factory, on its tilted carrier."""

import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

import kit
from kit import FROM_PHOTOS, MM, TRAY_TOP

# ET 200SP, width x height x depth from the Siemens data sheets: CPU 1512SP
# F-1 PN 100 x 117 x 75 (with BusAdapter 2xRJ45), BaseUnit 15 x 117 x 35,
# I/O module 15 x 73 x 58, server module 7 x 117 x 36. With a module plugged
# the front splits into a 69 mm module zone above a 58 mm terminal zone, so
# the terminals reach 10 mm below the CPU (photo 2 agrees).
CPU_WIDTH = 100.0
MODULE_WIDTH = 15.0
SERVER_MODULE_WIDTH = 7.0
HEIGHT = 117.0
CPU_DEPTH = 75.0
MODULE_ZONE = 69.0
TERMINAL_ZONE = 58.0
TERMINAL_BOTTOM = HEIGHT - MODULE_ZONE - TERMINAL_ZONE
DIN_RAIL_DEPTH = 7.5
# Slot order after the CPU from the fischertechnik module list (BA_BAUGRUPPEN)
# and its photo: (type, channels, class, colour code patch, light BaseUnit,
# wires we draw). Wire counts follow the channels plus supply; photo 2 shows
# about that many per module.
MODULES = (
    ("DQ", "16x24VDC/0.5A", "ST", "print_black", True, 16),
    ("DQ", "16x24VDC/0.5A", "ST", "print_black", True, 16),
    ("DQ", "8x24VDC/0.5A", "HF", "print_black", True, 10),
    ("DQ", "8x24VDC/0.5A", "HF", "print_black", True, 10),
    ("DQ", "4x24VDC/2A", "HS", "print_black", True, 8),
    ("DQ", "4x24VDC/2A", "HS", "print_black", True, 8),
    ("DQ", "4x24VDC/2A", "HS", "print_black", True, 8),
    ("DI", "16x24VDC", "ST", "print_white", True, 16),
    ("DI", "8x24VDC", "HF", "print_white", False, 10),
    ("DI", "8x24VDC", "HF", "print_white", False, 10),
    ("DI", "8x24VDC", "HS", "print_white", False, 10),
    ("DI", "8x24VDC", "HS", "print_white", False, 10),
    ("AI", "2xU", "ST", "plc_code_blue", True, 4),
)
MODULE_COUNT = len(MODULES)
STATION_LENGTH = CPU_WIDTH + MODULE_COUNT * MODULE_WIDTH + SERVER_MODULE_WIDTH
# Wires of neighbouring modules gather into one slot of the carrier: photo 2
# shows three bundles and the CPU supply pair. Slot centres along the rail.
BUNDLES = (((0, 1, 2), 122.0), ((3, 4, 5, 6, 7), 182.0), ((8, 9, 10, 11, 12), 255.0))

# The PLC lies back on a black wedge so that the module fronts face up and
# away from the factory. Photo 1 (fronts and vented tops both in view) and
# photo 2 (fronts nearly face on from high up) agree on about 66 degrees from
# upright, a 24 degree slope; 56 made the station stand visibly too upright
# against photo 1.
LEAN_BACK_DEG = 66.0
# The wedge, in the factory frame, read off photos 1 and 2: its outer face is
# 28 mm high and leaves a strip of the black plate of base.py for the handle;
# the slope runs from 30 mm below the station to 18 mm above it.
PLATE_TOP = TRAY_TOP + 12.0
WEDGE_OUTER_X = -632.0
WEDGE_OUTER_TOP = PLATE_TOP + 28.0
CARRIER_LOW = TERMINAL_BOTTOM - 22.0
CARRIER_HIGH = HEIGHT + 18.0
# The CPU end stops short of the power board behind it (y from 300, electronics.py).
CPU_END_Y = 286.0
CARRIER_Y = (CPU_END_Y - STATION_LENGTH - 22.0, CPU_END_Y + 10.0)

_SLOPE_UP = Vector((math.sin(math.radians(LEAN_BACK_DEG)), 0.0, math.cos(math.radians(LEAN_BACK_DEG))))
_INTO_PLATE = Vector((math.cos(math.radians(LEAN_BACK_DEG)), 0.0, -math.sin(math.radians(LEAN_BACK_DEG))))
_PLATE_Y = CPU_DEPTH + DIN_RAIL_DEPTH
_ORIGIN = (
    Vector((WEDGE_OUTER_X, CPU_END_Y, WEDGE_OUTER_TOP)) - CARRIER_LOW * _SLOPE_UP - _PLATE_Y * _INTO_PLATE
)
WEDGE_INNER_X = WEDGE_OUTER_X + (CARRIER_HIGH - CARRIER_LOW) * _SLOPE_UP.x
WEDGE_INNER_TOP = WEDGE_OUTER_TOP + (CARRIER_HIGH - CARRIER_LOW) * _SLOPE_UP.z
# Station frame -> factory frame, in mm. In the station frame X runs along the
# rail from the outer end of the CPU, -Y is the front, Z is up the modules.
STATION = (
    Matrix.Translation(_ORIGIN)
    @ Matrix.Rotation(-math.pi / 2, 4, "Z")
    @ Matrix.Rotation(-math.radians(LEAN_BACK_DEG), 4, "X")
)
# Lower front edge of the CPU, at its outer end (factory x, y).
FOOT = (round(_ORIGIN.x, 1), CPU_END_Y)

WIRE_RADIUS = 0.8
WIRE_STEP = 5.0
TEXT_ON_FRONT = (90.0, 0.0, 0.0)


def _merge(name: str, parent: bpy.types.Object, parts: list[bpy.types.Object]) -> bpy.types.Object:
    """One mesh for many small pieces: a browser draws one node faster than hundreds."""
    combined = bmesh.new()
    colours: list[bpy.types.Material] = []
    for part in parts:
        mesh = part.data
        mesh.transform(part.matrix_basis)
        remap = []
        for material in mesh.materials:
            if material not in colours:
                colours.append(material)
            remap.append(colours.index(material))
        indices = [0] * len(mesh.polygons)
        mesh.polygons.foreach_get("material_index", indices)
        mesh.polygons.foreach_set("material_index", [remap[index] for index in indices])
        combined.from_mesh(mesh)
        bpy.data.objects.remove(part)
        bpy.data.meshes.remove(mesh)
    mesh = bpy.data.meshes.new(name)
    combined.to_mesh(mesh)
    combined.free()
    for material in colours:
        mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    return obj


def _front_text(parent: bpy.types.Object, body: str, at: tuple[float, float, float], size: float, align: str = "LEFT") -> bpy.types.Object:
    return kit.text(body, parent, body, at, size, "print_white", TEXT_ON_FRONT, align=align)


def _screw(name: str, parent: bpy.types.Object, at: Vector, outward: Vector) -> bpy.types.Object:
    return kit.cylinder(name, parent, at - 0.2 * outward, at + 1.2 * outward, 3.0, "steel", segments=12)


def _cpu(station: bpy.types.Object) -> None:
    pieces = [
        kit.box("body", station, (0.5, 8.0, 0.0), (CPU_WIDTH - 0.5, CPU_DEPTH, HEIGHT), "plc_housing"),
        kit.box("upper", station, (0.5, 0.0, 62.0), (CPU_WIDTH - 0.5, 8.0, HEIGHT), "plc_front"),
        # The front flap carries the lettering; photo 2 shows it lighter than the housing.
        kit.box("flap", station, (33.0, -1.5, 64.0), (CPU_WIDTH - 1.5, 0.0, HEIGHT - 1.0), "plc_flap"),
        kit.box("logo_strip", station, (35.0, -1.8, 111.5), (58.0, -1.5, 115.5), "siemens_petrol"),
        kit.box("card_cover", station, (52.0, -1.8, 94.0), (60.0, -1.5, 109.0), "plc_dark"),
        kit.box("flap_code", station, (72.0, -1.8, 72.0), (82.0, -1.5, 82.0), "plc_label"),
        kit.box("left_code", station, (8.0, -0.3, 100.0), (20.0, 0.0, 110.0), "plc_label"),
        # BusAdapter BA 2xRJ45 below the left part of the upper front.
        kit.box("bus_adapter", station, (1.0, -10.0, 40.0), (32.0, 8.0, 62.0), "plc_front"),
        kit.box("lower_right", station, (33.0, -2.0, 40.0), (CPU_WIDTH - 0.5, 8.0, 62.0), "plc_front"),
        kit.box("card_slot", station, (80.0, -2.3, 43.0), (83.0, -2.0, 58.0), "plc_hole"),
        kit.box("vent_block", station, (25.0, -8.0, 6.0), (CPU_WIDTH - 0.5, 8.0, 40.0), "plc_housing"),
        kit.box("left_lower", station, (1.0, -2.0, 6.0), (25.0, 8.0, 40.0), "plc_housing"),
        kit.box("mac_label", station, (4.0, -2.3, 28.0), (18.0, -2.0, 34.0), "plc_label"),
        kit.box("supply_plug", station, (6.0, -6.0, 10.0), (18.0, -2.0, 20.0), "connector"),
        kit.box("bottom_bar", station, (0.5, -6.0, 0.0), (CPU_WIDTH - 0.5, 8.0, 6.0), "plc_housing"),
    ]
    for led in range(3):
        pieces.append(kit.box(f"led_{led}", station, (23.0, -0.3, 104.0 + 3.0 * led), (25.0, 0.0, 105.5 + 3.0 * led), "led_off"))
    for socket, left in enumerate((4.0, 18.0)):
        pieces.append(kit.box(f"rj45_{socket}", station, (left, -10.3, 44.0), (left + 10.0, -10.0, 56.0), "plc_hole"))
        pieces.append(kit.box(f"plug_{socket}", station, (left + 0.5, -24.0, 45.0), (left + 9.5, -10.0, 55.0), "router_white"))
    for column in range(8):
        for row in range(5):
            x = 29.0 + 8.6 * column
            z = 9.0 + 6.2 * row
            pieces.append(kit.box(f"vent_{column}_{row}", station, (x, -8.3, z), (x + 5.4, -8.0, z + 4.2), "plc_hole"))
    for column in range(14):
        x = 4.0 + 6.8 * column
        pieces.append(kit.box(f"slot_{column}", station, (x, -6.3, 1.5), (x + 4.0, -6.0, 4.5), "plc_hole"))
    pieces.append(kit.text("SIEMENS", station, "SIEMENS", (46.5, -1.9, 113.5), 2.2, "print_white", TEXT_ON_FRONT))
    pieces.append(_front_text(station, "SIMATIC", (37.0, -1.6, 88.0), 3.0))
    pieces.append(_front_text(station, "ET 200SP", (37.0, -1.6, 83.0), 3.0))
    _merge("cpu_1512sp_f_1_pn", station, pieces)


def _module(station: bpy.types.Object, index: int) -> None:
    kind, channels, grade, code, light_base, _ = MODULES[index]
    left = CPU_WIDTH + index * MODULE_WIDTH
    # Half a millimetre between modules keeps them apart to the eye, as the seams do on the real station.
    low, high = left + 0.25, left + MODULE_WIDTH - 0.25
    module_bottom = HEIGHT - MODULE_ZONE
    pieces = [
        kit.box("base_unit", station, (low, 12.0, TERMINAL_BOTTOM), (high, CPU_DEPTH, HEIGHT), "plc_housing"),
        kit.box("terminal_box", station, (low, -4.0, TERMINAL_BOTTOM), (high, 12.0, module_bottom), "terminal" if light_base else "terminal_grey"),
        kit.box("front_upper", station, (low, 0.0, 77.0), (high, 12.0, HEIGHT), "plc_front"),
        kit.box("front_lower", station, (low, 0.0, module_bottom), (high, 12.0, 77.0), "plc_dark"),
        kit.box("matrix_code", station, (left + 3.0, -0.3, 97.0), (left + 11.0, 0.0, 105.0), "plc_label"),
        kit.box("diag_led", station, (left + 2.0, -0.3, 108.0), (left + 3.5, 0.0, 109.2), "led_off"),
        kit.box("type_patch", station, (left + 8.5, -0.3, 50.0), (left + 13.0, 0.0, 54.5), code),
        kit.box("pwr_led", station, (left + 2.0, -0.3, 49.5), (left + 3.5, 0.0, 50.7), "led_green"),
    ]
    # Wiring diagram print, a few white lines.
    for line in range(5):
        z = 80.0 + 3.0 * line
        pieces.append(kit.box(f"print_{line}", station, (left + 2.5, -0.2, z), (left + 12.5, 0.0, z + 0.5), "print_white"))
    # Channel LEDs, two columns of 8; the outputs that are on glow (photo 2 shows some lit).
    lit = random.Random(index)
    for column in range(2):
        for row in range(8):
            x, z = left + 2.0 + 3.0 * column, 56.0 + 2.4 * row
            colour = "led_green" if lit.random() < 0.12 else "led_off"
            pieces.append(kit.box(f"led_{column}_{row}", station, (x, -0.3, z), (x + 1.6, 0.0, z + 1.4), colour))
    # Push-in terminals: two columns of wire openings beside their release buttons, 8 rows.
    for column in range(2):
        for row in range(8):
            x = left + 1.8 + 6.4 * column
            z = TERMINAL_BOTTOM + 4.0 + 6.2 * row
            pieces.append(kit.box(f"hole_{column}_{row}", station, (x, -4.3, z), (x + 2.6, -4.0, z + 2.6), "plc_hole"))
            pieces.append(kit.box(f"release_{column}_{row}", station, (x + 3.3, -4.3, z - 0.6), (x + 4.7, -4.0, z + 3.4), "plc_dark"))
    pieces.append(_front_text(station, kind, (left + 1.5, -0.3, 113.5), 1.8))
    pieces.append(_front_text(station, grade, (left + 13.5, -0.3, 113.5), 1.5, align="RIGHT"))
    pieces.append(_front_text(station, channels.split("/")[0], (left + 1.5, -0.3, 110.6), 1.2))
    _merge(f"module_{index + 2:02d}_{kind}_{channels.split('/')[0]}_{grade}".replace("x", "x"), station, pieces)


def _terminal(index: int, row: int, column: int) -> Vector:
    left = CPU_WIDTH + index * MODULE_WIDTH
    return Vector((left + 3.1 + 6.4 * column, -2.0, TERMINAL_BOTTOM + 5.3 + 6.2 * row))


WIRE_COLOURS = (
    ("wire_orange", 4.0),
    ("wire_white", 3.0),
    ("wire_yellow", 1.4),
    ("wire_blue", 0.8),
    ("wire_violet", 0.6),
    ("wire_red", 0.5),
    ("wire_green", 0.4),
    ("wire_brown", 0.2),
)


def _wires(station: bpy.types.Object) -> None:
    """Single wires from the push-in terminals down in a fan and back into a slot of the carrier (photo 2)."""
    rng = random.Random(560840)
    names, weights = zip(*WIRE_COLOURS)
    slot_z = CARRIER_LOW + 16.0
    for bundle, (modules, slot_x) in enumerate(BUNDLES):
        wires = []
        for index in modules:
            count = MODULES[index][5]
            for terminal in sorted(rng.sample(range(16), count)):
                start = _terminal(index, 7 - terminal % 8, terminal // 8)
                bulge = rng.uniform(0.0, 9.0)
                sway = rng.uniform(-2.5, 2.5)
                end_x = slot_x + rng.uniform(-11.0, 11.0)
                points = [
                    start,
                    (start.x, -7.0, start.z - 2.5),
                    (start.x + 0.12 * (end_x - start.x) + sway, -9.0 - bulge, TERMINAL_BOTTOM - 4.0),
                    (start.x + 0.6 * (end_x - start.x), -2.0 - 0.6 * bulge, slot_z + 3.0),
                    (end_x, 35.0, slot_z),
                    (end_x, _PLATE_Y + 1.5, slot_z),
                ]
                colour = rng.choices(names, weights)[0]
                wires.append(kit.tube(f"wire_{len(wires)}", station, points, WIRE_RADIUS, colour, step=WIRE_STEP))
        _merge(f"wires_bundle_{bundle + 1}", station, wires)
    supply = []
    for offset, colour in ((-1.5, "wire_red"), (1.5, "wire_blue")):
        x = 12.0 + offset
        points = [(x, -4.0, 15.0), (x, -9.0, 8.0), (x + 4.0, -8.0, TERMINAL_BOTTOM - 2.0), (20.0 + offset, 35.0, slot_z), (20.0 + offset, _PLATE_Y + 1.5, slot_z)]
        supply.append(kit.tube(f"supply_{colour}", station, points, WIRE_RADIUS, colour, step=WIRE_STEP))
    _merge("wires_cpu_supply", station, supply)


def _carrier_front(station: bpy.types.Object) -> None:
    """What lies on the slope in the station frame: DIN rail, lip at the lower edge, wire slots, screws."""
    on_plate = _PLATE_Y
    pieces = [
        kit.box("din_rail", station, (-18.0, CPU_DEPTH, 40.0), (STATION_LENGTH + 18.0, on_plate, 75.0), "steel"),
        kit.box("server_module", station, (STATION_LENGTH - SERVER_MODULE_WIDTH + 0.25, 6.0, TERMINAL_BOTTOM), (STATION_LENGTH, CPU_DEPTH, HEIGHT), "plc_housing"),
        kit.box("server_cover", station, (STATION_LENGTH - SERVER_MODULE_WIDTH + 0.25, 5.7, 48.0), (STATION_LENGTH - 0.25, 6.0, HEIGHT - 1.0), "plc_front"),
    ]
    near = CPU_END_Y - CARRIER_Y[1]
    far = STATION_LENGTH + (CPU_END_Y - STATION_LENGTH - CARRIER_Y[0])
    # The lip along the lower edge, higher at both ends (photo 2).
    pieces.append(kit.box("lip", station, (near + 18.0, on_plate - 9.0, CARRIER_LOW), (far - 18.0, on_plate, CARRIER_LOW + 11.0), "black_plate"))
    pieces.append(kit.box("lip_cpu_end", station, (near, on_plate - 9.0, CARRIER_LOW), (near + 18.0, on_plate, CARRIER_LOW + 20.0), "black_plate"))
    pieces.append(kit.box("lip_far_end", station, (far - 18.0, on_plate - 9.0, CARRIER_LOW), (far, on_plate, CARRIER_LOW + 20.0), "black_plate"))
    slot_z = CARRIER_LOW + 16.0
    for slot_x, width in ((20.0, 8.0), *((x, 30.0) for _, x in BUNDLES)):
        pieces.append(kit.box(f"slot_{slot_x:.0f}", station, (slot_x - width / 2, on_plate - 0.3, slot_z - 3.0), (slot_x + width / 2, on_plate, slot_z + 3.0), "plc_hole"))
    outward = Vector((0.0, -1.0, 0.0))
    for x, z in ((near + 9.0, CARRIER_LOW + 14.0), (far - 9.0, CARRIER_LOW + 14.0), (near + 9.0, CARRIER_HIGH - 9.0), (far - 9.0, CARRIER_HIGH - 9.0)):
        pieces.append(_screw("screw", station, Vector((x, on_plate - (9.0 if z < 0 else 0.0), z)), outward))
    for x in (60.0, 150.0, 220.0):
        pieces.append(_screw("screw", station, Vector((x, on_plate - 9.0, CARRIER_LOW + 5.5)), outward))
    _merge("carrier_front", station, pieces)


def _wedge(plc: bpy.types.Object) -> None:
    """The black wedge the station lies on, drawn in the factory frame from its side profile."""
    side = kit.group("wedge", plc, FROM_PHOTOS)
    # Turned so that the profile is drawn in x, z and pulled along -y.
    side.rotation_euler = (math.pi / 2, 0.0, 0.0)
    outline = [
        (WEDGE_OUTER_X, PLATE_TOP),
        (WEDGE_INNER_X, PLATE_TOP),
        (WEDGE_INNER_X, WEDGE_INNER_TOP),
        (WEDGE_OUTER_X, WEDGE_OUTER_TOP),
    ]
    kit.prism("wedge_body", side, outline, -CARRIER_Y[1], -CARRIER_Y[0], "black_plate")
    pieces = []
    for y in (CARRIER_Y[0] + 25.0, (CARRIER_Y[0] + CARRIER_Y[1]) / 2, CARRIER_Y[1] - 25.0):
        pieces.append(_screw("screw", plc, Vector((WEDGE_OUTER_X, y, PLATE_TOP + 15.0)), Vector((-1.0, 0.0, 0.0))))
    # Carry handle at the outer edge (photos 1 and 2): a loop leaning out over the frame, on two feet.
    handle_y, half_width, reach, lean = 100.0, 75.0, 48.0, math.radians(40.0)
    out = Vector((-math.cos(lean), 0.0, math.sin(lean)))
    root = Vector((WEDGE_OUTER_X - 22.0, handle_y, PLATE_TOP + 6.0))
    corner = 12.0
    loop = []
    for along, y in ((0.0, -half_width), (reach, -half_width), (reach, half_width), (0.0, half_width)):
        loop.append(root + along * out + Vector((0.0, y, 0.0)))
    path = [loop[0], loop[1] - corner * out, loop[1] + Vector((0.0, corner, 0.0)), loop[2] - Vector((0.0, corner, 0.0)), loop[2] - corner * out, loop[3]]
    pieces.append(kit.tube("handle_grip", plc, path, 5.0, "rubber", sides=10))
    for y in (-half_width, half_width):
        foot = root + Vector((0.0, y, 0.0))
        pieces.append(kit.box("handle_foot", plc, (foot.x - 8.0, foot.y - 8.0, PLATE_TOP), (foot.x + 8.0, foot.y + 8.0, foot.z + 4.0), "rubber"))
        pieces.append(kit.cylinder("plate_screw", plc, (foot.x + 2.0, foot.y + (-20.0 if y < 0 else 20.0), PLATE_TOP), (foot.x + 2.0, foot.y + (-20.0 if y < 0 else 20.0), PLATE_TOP + 2.0), 6.0, "steel", segments=16))
    _merge("handle_and_screws", plc, pieces)


def _patch_cables(plc: bpy.types.Object) -> None:
    """The two white patch cables of the BusAdapter: one into the Raspberry Pi, one off the back of the tray (photos 1, 2)."""
    to_factory = STATION
    cables = []
    for socket, left in enumerate((4.0, 18.0)):
        plug = to_factory @ Vector((left + 5.0, -24.0, 50.0))
        away = to_factory @ Vector((left + 5.0, -45.0, 50.0))
        if socket == 0:
            # Into the Raspberry Pi case of electronics.py, over the power board.
            points = [plug, away, (-640.0, 310.0, 210.0), (-600.0, 345.0, 140.0), (-520.0, 342.0, 95.0), (-490.0, 340.0, 80.0)]
            cables.append(kit.box("pi_plug", plc, (-492.0, 335.0, 75.0), (-477.0, 345.0, 85.0), "router_white"))
        else:
            # Over the back of the frame down to the desk (photo 1).
            points = [plug, away, (-655.0, 300.0, 215.0), (-640.0, 360.0, 150.0), (-610.0, 400.0, 95.0), (-590.0, 440.0, 45.0), (-580.0, 470.0, 41.0)]
        cables.append(kit.tube(f"patch_cable_{socket + 1}", plc, points, 2.6, "wire_white", step=6.0))
    _merge("patch_cables", plc, cables)


def build(factory: bpy.types.Object) -> None:
    plc = kit.group(
        "PLC",
        factory,
        FROM_PHOTOS + "; ET 200SP sizes from the Siemens data sheets, slot order from the fischertechnik module list",
    )
    plc["modules"] = "CPU 1512SP F-1 PN with BusAdapter 2xRJ45, " + ", ".join(
        f"{kind} {channels} {grade}" for kind, channels, grade, *_ in MODULES
    ) + ", server module"
    station = kit.group("ET200SP", plc, FROM_PHOTOS + "; sizes from the Siemens data sheets")
    station.matrix_basis = Matrix.Translation(STATION.translation * MM) @ STATION.to_3x3().to_4x4()
    _cpu(station)
    for index in range(MODULE_COUNT):
        _module(station, index)
    _wires(station)
    _carrier_front(station)
    _wedge(plc)
    _patch_cables(plc)
    bpy.context.view_layer.update()
