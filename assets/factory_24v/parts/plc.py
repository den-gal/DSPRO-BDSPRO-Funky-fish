"""PLC: the Siemens ET 200SP station that controls the factory, lying on its black carrier."""

import math
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

import kit
from kit import FROM_PHOTOS, MM
from parts.base import PLC_LOWER_TOP, PLC_PLATE_TOP, PLC_UPPER, UNDERSIDE_Z

# ET 200SP sizes, Siemens: CPU 1512SP F-1 PN 100 x 117 x 75 with BusAdapter
# (CPU manual, Fig. A-1), BaseUnit 15 x 117 x 35 (data sheet 6ES7193-6BP00),
# I/O module 15 x 73 x 58, server module 7 x 117 x 36. BaseUnit manual p48
# (Fig. A-2): the module covers the BaseUnit from 44 mm above its bottom
# edge; below it lies the push-in terminal field, 2 columns x 9 rows at
# about 4.4 mm pitch, its face 32 mm off the mounting surface; module fronts
# are 67 mm off the rail face, 75 mm off the mounting surface.
CPU_WIDTH = 100.0
MODULE_WIDTH = 15.0
SERVER_MODULE_WIDTH = 7.0
HEIGHT = 117.0
DEPTH = 75.0
RAIL_FACE = 67.5
MODULE_BOTTOM = 44.0
# The Siemens BaseUnit model puts the terminal face 31.8 mm off the rail face.
TERMINAL_FACE = RAIL_FACE - 31.8
TERMINAL_PITCH = 4.4
# Slot order after the CPU: fischertechnik module list (BA_BAUGRUPPEN p1,
# photo) and the TIA device view of github.com/fischertechnik/plc_training_factory_24v.
# (type, channels, class, colour code patch, light BaseUnit, wires drawn).
# Light BaseUnits (BU15-P16+A0+2D, new load group) on slots 2-9 and 14, dark
# (+2B) on 10-13: BA_BAUGRUPPEN lists 5 light and 4 dark, the trainer package
# brings the rest. Wire counts: 16 channels plus L+/M, 8 plus L+/M, 4 or 2
# channels about 6 (photo 2).
MODULES = (
    ("DQ", "16x24VDC/0.5A", "ST", "print_black", True, 18),
    ("DQ", "16x24VDC/0.5A", "ST", "print_black", True, 18),
    ("DQ", "8x24VDC/0.5A", "HF", "print_black", True, 10),
    ("DQ", "8x24VDC/0.5A", "HF", "print_black", True, 10),
    ("DQ", "4x24VDC/2A", "HS", "print_black", True, 6),
    ("DQ", "4x24VDC/2A", "HS", "print_black", True, 6),
    ("DQ", "4x24VDC/2A", "HS", "print_black", True, 6),
    ("DI", "16x24VDC", "ST", "print_white", True, 18),
    ("DI", "8x24VDC", "HF", "print_white", False, 10),
    ("DI", "8x24VDC", "HF", "print_white", False, 10),
    ("DI", "8x24VDC", "HS", "print_white", False, 10),
    ("DI", "8x24VDC", "HS", "print_white", False, 10),
    ("AI", "2xU", "ST", "plc_code_blue", True, 6),
)
MODULE_COUNT = len(MODULES)
STATION_LENGTH = CPU_WIDTH + MODULE_COUNT * MODULE_WIDTH + SERVER_MODULE_WIDTH
# Photo 2: the wires of neighbouring modules go down through three slots of
# the carrier; the CPU supply pair through a fourth. Slot centres along the rail.
BUNDLES = (((0, 1, 2), 122.0), ((3, 4, 5, 6, 7), 182.0), ((8, 9, 10, 11, 12), 255.0))

# The station lies on the sloped top of a black box (the carrier) that holds
# the PLC connection board. Lean fitted by overlay on photos 1 and 2: at 70
# degrees from upright the module fronts and the vented tops show in about
# the ratio photo 1 has, and photo 2 sees the fronts nearly face on; the
# Studica product sheet photo shows the same nearly flat pose.
LEAN_BACK_DEG = 74.0
# Carrier box: outer face and how far the slope runs past the station, from
# photos 1 and 2 (estimate, good to about 1 cm). The inner side ends at the
# inner edge of the upper plate of base.py.
CARRIER_OUTER_HEIGHT = 22.0
CARRIER_LOW = -14.0
CARRIER_HIGH = HEIGHT + 8.0
WEDGE_INNER_X = PLC_UPPER[1][0]
# The CPU end stops short of the Raspberry Pi case (electronics.py, y from 294).
CPU_END_Y = 282.0
CARRIER_Y = (PLC_UPPER[0][1] + 2.0, CPU_END_Y + 8.0)

_LEAN = math.radians(LEAN_BACK_DEG)
_SLOPE_UP = Vector((math.sin(_LEAN), 0.0, math.cos(_LEAN)))
_INTO_PLATE = Vector((math.cos(_LEAN), 0.0, -math.sin(_LEAN)))
WEDGE_OUTER_X = WEDGE_INNER_X - (CARRIER_HIGH - CARRIER_LOW) * _SLOPE_UP.x
WEDGE_OUTER_TOP = PLC_PLATE_TOP + CARRIER_OUTER_HEIGHT
WEDGE_INNER_TOP = WEDGE_OUTER_TOP + (CARRIER_HIGH - CARRIER_LOW) * _SLOPE_UP.z
_ORIGIN = Vector((WEDGE_OUTER_X, CPU_END_Y, WEDGE_OUTER_TOP)) - CARRIER_LOW * _SLOPE_UP - DEPTH * _INTO_PLATE
# Station frame -> factory frame, in mm. In the station frame X runs along the
# rail from the outer end of the CPU, -Y is the front, Z is up the modules
# from the bottom edge of the BaseUnits; the carrier top is at Y = DEPTH.
STATION = (
    Matrix.Translation(_ORIGIN) @ Matrix.Rotation(-math.pi / 2, 4, "Z") @ Matrix.Rotation(-_LEAN, 4, "X")
)
# Lower front edge of the CPU, at its outer end (factory x, y).
FOOT = (round(_ORIGIN.x, 1), CPU_END_Y)

# The PLC connection board inside the carrier has five boxed 34-pin headers,
# HBW, SSC, MPO, VGR, SLD from the CPU end on (occupancy plans p20). The grey
# ribbons leave the carrier on its inner side under the vented module tops
# (photo 1, Studica product sheet); a few mm apart as in photo 2. Points are
# where a ribbon leaves the carrier, factory frame, mm; ribbons run to +x.
RIBBON_OUTLETS: dict[str, tuple[float, float, float]] = {
    name: (WEDGE_INNER_X + 1.0, 204.0 - 6.0 * index, PLC_PLATE_TOP + 34.0)
    for index, name in enumerate(("HBW", "SSC", "MPO", "VGR", "SLD"))
}
# Where electronics.py ends its white patch cables near the CPU (Pi LAN, router LAN).
# The router end moves to y >= 296, out of the carrier (agreed with electronics.py).
PATCH_CABLE_ENDS = ((-535.0, 296.0, 86.0), (-500.0, 297.0, 90.0))

# Siemens CAx models: STEP from
# https://www.automation.siemens.com/bilddb/interfaces/searchbymlfb.aspx?source=CAX&mlfb=<article number>,
# converted to GLB by step_to_glb.py. Siemens names the files by drawing
# number; the article numbers are in the STEP headers. A part whose file is
# missing is drawn instead. Where Siemens had no file for our exact article
# a part with the same housing stands in (noted per entry).
VENDOR_DIR = kit.REPO_ROOT / "factory_models" / "vendor" / "siemens"
VENDOR_FALLBACK_DIR = Path("/dev/shm/factory_24v_work/vendor_cad/glb")
VENDOR_FILES = {
    "6ES7512-1DK01-0AB0": "G_ST70_XX_93813V",  # CPU 1512SP-1 PN, same housing as our F-1 PN
    "6AG2193-6AR00-4AA0": "G_ST70_XX_10266V",  # BusAdapter BA 2xRJ45 (SIPLUS variant, same housing)
    "6ES7132-6BH01-0BA0": "G_ST70_XX_02124V",  # DQ 16x24VDC/0.5A ST
    "6ES7132-6BF01-0CA0": "G_ST70_XX_05619V",  # DQ 8x24VDC/0.5A HF
    "6ES7132-6BD20-0DA0": "G_ST70_XX_93607V",  # DQ 4x24VDC/2A HS
    "6ES7131-6BH01-0BA0": "G_ST70_XX_02119V",  # DI 16x24VDC ST
    "6ES7131-6BF00-0CA0": "G_ST70_XX_98309V",  # DI 8x24VDC ST, stands in for the DI8 HF
    "6ES7131-6BF00-0DA0": "G_ST70_XX_93606V",  # DI 8x24VDC HS
    "6ES7134-6FB00-0BA1": "G_ST70_XX_91819V",  # AI 2xU ST
    "6ES7193-6BP00-0DA0": "G_ST70_XX_97956V",  # BaseUnit BU15-P16+A0+2D, light
    "6ES7193-6BP00-0BA0": "G_ST70_XX_97954V",  # BaseUnit BU15-P16+A0+2B, dark
    "6AG1193-6PA00-7AA0": "G_ST70_XX_10246V",  # server module (SIPLUS variant, same housing)
}
VENDOR_CPU = "6ES7512-1DK01-0AB0"
VENDOR_BUS_ADAPTER = "6AG2193-6AR00-4AA0"
VENDOR_MODULES = (
    "6ES7132-6BH01-0BA0",
    "6ES7132-6BH01-0BA0",
    "6ES7132-6BF01-0CA0",
    "6ES7132-6BF01-0CA0",
    "6ES7132-6BD20-0DA0",
    "6ES7132-6BD20-0DA0",
    "6ES7132-6BD20-0DA0",
    "6ES7131-6BH01-0BA0",
    "6ES7131-6BF00-0CA0",
    "6ES7131-6BF00-0CA0",
    "6ES7131-6BF00-0DA0",
    "6ES7131-6BF00-0DA0",
    "6ES7134-6FB00-0BA1",
)
VENDOR_BASE_UNIT = {True: "6ES7193-6BP00-0DA0", False: "6ES7193-6BP00-0BA0"}
VENDOR_SERVER = "6AG1193-6PA00-7AA0"
# The files keep the STEP frame (checked on the files): X across the slot from
# its left edge, Y up from the bottom edge, Z out of the mounting side towards
# the front. So station X = x + slot left, station Z = y + height of the
# part's bottom, station Y = (station Y of the part's back) - z.
# Triangles each part may keep: the whole PLC must stay under 150k.
VENDOR_TRIANGLES = {"module": 1300, "base_unit": 1300, "cpu": 7000, "bus_adapter": 1200, "server": 1000}
# Meshes left out: the printed text (we draw the prints that matter as
# patches; the text alone is 40k triangles a module) and, in the CPU file, a
# server module and its print that Siemens ships with it.
VENDOR_SKIP = ("labeling", "A5E36679882A", "A5E30911135A", "A5E30911136A")
# Siemens colours of the STEP files (linear RGB) -> palette. The housing
# colour goes to the part's own colour, so a light BaseUnit reads white as
# in photo 2 and the module fronts get the blue-grey of the photo.
VENDOR_COLOURS = (
    ((0.10, 0.13, 0.16), None),
    ((0.0, 0.01, 0.01), "plc_hole"),
    ((0.05, 0.05, 0.05), "connector"),
    ((0.58, 0.59, 0.58), "plc_flap"),
    ((0.82, 0.83, 0.81), "plc_label"),
    ((1.0, 1.0, 1.0), "print_white"),
    ((0.0, 0.0, 0.0), "plc_hole"),
    ((0.0, 0.34, 0.07), "led_off"),
    ((1.0, 0.32, 0.0), "wire_orange"),
    ((0.0, 0.8, 0.61), "siemens_petrol"),
)
_vendor_meshes: dict[tuple[str, str, str], bpy.types.Mesh | None] = {}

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


def _vendor_file(article: str) -> Path | None:
    drawing = VENDOR_FILES.get(article)
    for folder in (VENDOR_DIR, VENDOR_FALLBACK_DIR):
        for stem in (article, drawing):
            if stem and (folder / f"{stem}.glb").is_file():
                return folder / f"{stem}.glb"
    return None


def _palette_for(material: bpy.types.Material | None, housing: str) -> str:
    if material is None or not material.use_nodes:
        return housing
    colour = Vector(material.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value[:3])
    _, name = min(VENDOR_COLOURS, key=lambda entry: (Vector(entry[0]) - colour).length)
    return name or housing


def _vendor_mesh(article: str, kind: str, housing: str) -> bpy.types.Mesh | None:
    """The Siemens part in its STEP frame, mm -> m, palette colours, decimated; one mesh shared by every slot of that article."""
    key = (article, kind, housing)
    if key in _vendor_meshes:
        return _vendor_meshes[key]
    path = _vendor_file(article)
    if path is None:
        _vendor_meshes[key] = None
        return None
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    imported = [obj for obj in bpy.data.objects if obj not in before]
    combined = bmesh.new()
    colours: list[str] = []
    for obj in imported:
        if obj.type != "MESH" or any(word.lower() in obj.name.lower() for word in VENDOR_SKIP):
            continue
        mesh = obj.data.copy()
        mesh.transform(obj.matrix_world)
        remap = []
        for material in mesh.materials or [None]:
            name = _palette_for(material, housing)
            if name not in colours:
                colours.append(name)
            remap.append(colours.index(name))
        indices = [0] * len(mesh.polygons)
        mesh.polygons.foreach_get("material_index", indices)
        mesh.polygons.foreach_set("material_index", [remap[min(index, len(remap) - 1)] for index in indices])
        combined.from_mesh(mesh)
        bpy.data.meshes.remove(mesh)
    for obj in imported:
        bpy.data.objects.remove(obj)
    mesh = bpy.data.meshes.new(f"siemens_{article}")
    combined.to_mesh(mesh)
    combined.free()
    for name in colours:
        mesh.materials.append(kit.material(name))
    triangles = sum(len(polygon.vertices) - 2 for polygon in mesh.polygons)
    if triangles > VENDOR_TRIANGLES[kind]:
        holder = bpy.data.objects.new("decimate", mesh)
        bpy.context.scene.collection.objects.link(holder)
        modifier = holder.modifiers.new("decimate", "DECIMATE")
        modifier.ratio = VENDOR_TRIANGLES[kind] / triangles
        reduced = bpy.data.meshes.new_from_object(holder.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(holder)
        bpy.data.meshes.remove(mesh)
        mesh = reduced
        mesh.name = f"siemens_{article}"
    kit.shade(mesh, 30.0)
    _vendor_meshes[key] = mesh
    return mesh


def _vendor_part(name: str, station: bpy.types.Object, article: str, kind: str, housing: str, left: float, back_y: float, bottom_z: float) -> bpy.types.Object | None:
    """Place the Siemens part with its slot's left edge at X = left, its mounting side at Y = back_y and its bottom at Z = bottom_z; None without a file."""
    mesh = _vendor_mesh(article, kind, housing)
    if mesh is None:
        return None
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = station
    # STEP (x, y, z) -> station (x, -z, y): a turn of +90 degrees about X.
    obj.rotation_euler = (math.pi / 2, 0.0, 0.0)
    obj.location = Vector((left, back_y, bottom_z)) * MM
    obj["source"] = f"Siemens CAx model {article} ({_vendor_file(article).name}), decimated to about {VENDOR_TRIANGLES[kind]} triangles"
    return obj


def _front_text(parent: bpy.types.Object, body: str, at: tuple[float, float, float], size: float, align: str = "LEFT") -> bpy.types.Object:
    return kit.text(body, parent, body, at, size, "print_white", TEXT_ON_FRONT, align=align)


def _screw(name: str, parent: bpy.types.Object, at: Vector, outward: Vector) -> bpy.types.Object:
    return kit.cylinder(name, parent, at - 0.2 * outward, at + 1.2 * outward, 3.0, "steel", segments=12)


def _cpu(station: bpy.types.Object) -> None:
    """CPU front after the CPU manual (Fig. 2-2) and photo 2: left column, BusAdapter, right section."""
    vendor = _vendor_part("cpu_1512sp_f_1_pn_housing", station, VENDOR_CPU, "cpu", "plc_front", 0.0, DEPTH, 0.0)
    if vendor is not None:
        # BusAdapter: 22.5 wide, 69 tall, plugged in left of the right section with its top level with the CPU (CPU manual Fig. 2-2).
        _vendor_part("bus_adapter_ba_2xrj45", station, VENDOR_BUS_ADAPTER, "bus_adapter", "plc_front", 21.0, 60.1, HEIGHT - 69.35)
    pieces = [
        kit.box("body", station, (0.5, 8.0, 0.0), (CPU_WIDTH - 0.5, DEPTH - 7.5, HEIGHT), "plc_housing"),
        # Left column, 22 mm: port P3 at the top, MAC label, 24 V push-in connector at the bottom.
        kit.box("left_column", station, (0.5, 0.0, 6.0), (22.0, 8.0, HEIGHT), "plc_front"),
        kit.box("p3_socket", station, (5.0, -0.3, 98.0), (17.0, 0.0, 110.0), "plc_hole"),
        kit.box("mac_label", station, (3.0, -0.3, 40.0), (19.0, 0.0, 47.0), "plc_label"),
        kit.box("supply_plug", station, (4.0, -5.0, 10.0), (18.0, 0.0, 22.0), "connector"),
        kit.box("supply_red", station, (5.0, -5.3, 18.0), (10.0, -5.0, 21.0), "wire_red"),
        kit.box("supply_blue", station, (12.0, -5.3, 18.0), (17.0, -5.0, 21.0), "wire_blue"),
        # BusAdapter BA 2xRJ45: 20 mm wide, 73 mm tall, its two sockets at the lower end.
        kit.box("bus_adapter", station, (22.5, -4.0, 40.0), (42.0, 8.0, HEIGHT - 1.0), "plc_front"),
        kit.box("bus_adapter_code", station, (25.0, -4.3, 98.0), (39.0, -4.0, 110.0), "plc_label"),
        # Right section: light flap above, vented block below (photo 2).
        kit.box("upper", station, (42.5, 0.0, 62.0), (CPU_WIDTH - 0.5, 8.0, HEIGHT), "plc_front"),
        kit.box("flap", station, (43.0, -1.5, 63.0), (CPU_WIDTH - 1.5, 0.0, HEIGHT - 1.0), "plc_flap"),
        kit.box("logo_strip", station, (45.0, -1.8, 111.5), (66.0, -1.5, 115.5), "siemens_petrol"),
        kit.box("label_strip", station, (68.0, -1.8, 112.0), (96.0, -1.5, 114.5), "siemens_petrol"),
        kit.box("flap_code", station, (80.0, -1.8, 70.0), (90.0, -1.5, 80.0), "plc_label"),
        kit.box("lower_right", station, (42.5, -2.0, 40.0), (CPU_WIDTH - 0.5, 8.0, 62.0), "plc_front"),
        kit.box("card_slot", station, (90.0, -2.3, 42.0), (93.0, -2.0, 55.0), "plc_hole"),
        kit.box("vent_block", station, (22.5, -8.0, 6.0), (CPU_WIDTH - 0.5, 8.0, 40.0), "plc_housing"),
        kit.box("bottom_bar", station, (0.5, -6.0, 0.0), (CPU_WIDTH - 0.5, 8.0, 6.0), "plc_housing"),
        kit.cylinder("mode_switch", station, (90.0, -2.0, 58.5), (90.0, -4.0, 58.5), 3.5, "plc_dark", segments=16),
        # Label on the outer end face (photo 2 shows a white sticker there).
        kit.box("side_label", station, (-0.3, 12.0, 20.0), (0.5, 50.0, 45.0), "plc_label"),
    ]
    for led, colour in enumerate(("led_green", "led_off", "led_off", "led_green")):
        pieces.append(kit.box(f"led_{led}", station, (88.0 + 2.6 * (led % 3), -1.8, 105.0 - 3.0 * (led // 3)), (89.6 + 2.6 * (led % 3), -1.5, 106.2 - 3.0 * (led // 3)), colour))
    for socket in range(2):
        z = 44.0 + 9.0 * socket
        pieces.append(kit.box(f"rj45_{socket}", station, (24.5, -4.3, z), (40.0, -4.0, z + 8.0), "plc_hole"))
        pieces.append(kit.box(f"plug_{socket}", station, (25.0, -18.0, z + 0.5), (39.5, -4.0, z + 7.5), "router_white"))
    for column in range(9):
        for row in range(5):
            x, z = 25.5 + 8.2 * column, 9.0 + 6.2 * row
            pieces.append(kit.box(f"vent_{column}_{row}", station, (x, -8.3, z), (x + 5.2, -8.0, z + 4.2), "plc_hole"))
    for column in range(14):
        x = 4.0 + 6.8 * column
        pieces.append(kit.box(f"slot_{column}", station, (x, -6.3, 1.5), (x + 4.0, -6.0, 4.5), "plc_hole"))
    pieces.append(kit.text("SIEMENS", station, "SIEMENS", (55.5, -1.9, 113.5), 2.2, "print_white", TEXT_ON_FRONT))
    pieces.append(_front_text(station, "SIMATIC", (46.0, -1.6, 88.0), 3.0))
    pieces.append(_front_text(station, "ET 200SP", (46.0, -1.6, 83.0), 3.0))
    pieces.append(_front_text(station, "CPU 1512SP F-1 PN", (68.0, -1.9, 109.0), 1.3))
    if vendor is not None:
        # The Siemens model brings the housing; only prints, LEDs and plugs stay drawn.
        housing = {"logo_strip", "label_strip", "SIEMENS", "body", "left_column", "bus_adapter", "upper", "flap", "lower_right", "vent_block", "bottom_bar", "mode_switch", "supply_plug"}
        for piece in [piece for piece in pieces if piece.name.split(".")[0] in housing or piece.name.startswith(("vent_", "slot_", "rj45_", "card_slot", "p3_socket"))]:
            pieces.remove(piece)
            mesh = piece.data
            bpy.data.objects.remove(piece)
            bpy.data.meshes.remove(mesh)
        # The Siemens front lies about 2.6 mm further back than the drawn flap.
        for piece in pieces:
            piece.location.y += 2.6 * MM
    _merge("cpu_1512sp_f_1_pn", station, pieces)


def _terminal(index: int, row: int, column: int) -> Vector:
    """Wire entry of a push-in terminal; row 0 at the top, row 8 is L+/M."""
    left = CPU_WIDTH + index * MODULE_WIDTH
    # Entry centres measured on the Siemens BaseUnit model: x 5.0 and 9.5, rows from 41.3 down at 4.48.
    return Vector((left + 5.0 + 4.5 * column, TERMINAL_FACE + 0.5, 41.3 - 4.48 * row))


def _module(station: bpy.types.Object, index: int) -> None:
    kind, channels, grade, code, light_base, _ = MODULES[index]
    left = CPU_WIDTH + index * MODULE_WIDTH
    # Half a millimetre between modules, as the seams show on the real station.
    low, high = left + 0.25, left + MODULE_WIDTH - 0.25
    tag = f"{index + 2:02d}_{kind}_{channels.split('/')[0]}_{grade}"
    pieces = []
    vendor_base = _vendor_part(f"base_unit_{tag}", station, VENDOR_BASE_UNIT[light_base], "base_unit", "terminal" if light_base else "terminal_grey", left, RAIL_FACE, 0.0)
    if vendor_base is None:
        pieces += [
            kit.box("base_unit", station, (low, TERMINAL_FACE, 0.0), (high, RAIL_FACE, HEIGHT), "plc_housing"),
            kit.box("terminal_field", station, (low + 0.5, TERMINAL_FACE, 0.5), (high - 0.5, TERMINAL_FACE + 4.0, MODULE_BOTTOM - 0.5), "terminal" if light_base else "terminal_grey"),
        ]
    vendor_module = _vendor_part(f"module_{tag}_housing", station, VENDOR_MODULES[index], "module", "plc_front", left, 58.3, MODULE_BOTTOM)
    if vendor_module is None:
        pieces += [
            kit.box("module_body", station, (low, 0.0, MODULE_BOTTOM), (high, TERMINAL_FACE, HEIGHT), "plc_housing"),
            # Light front above, darker lower part with the LEDs (photo 2).
            kit.box("front_upper", station, (low, -0.2, 78.0), (high, 0.0, HEIGHT), "plc_front"),
            kit.box("front_lower", station, (low, -0.2, MODULE_BOTTOM), (high, 0.0, 78.0), "plc_dark"),
        ]
    pieces += [
        kit.box("matrix_code", station, (left + 3.0, -0.5, 97.0), (left + 11.0, -0.2, 105.0), "plc_label"),
        kit.box("diag_led", station, (left + 2.0, -0.5, 108.0), (left + 3.5, -0.2, 109.2), "led_off"),
        kit.box("type_patch", station, (left + 8.5, -0.5, 47.5), (left + 13.0, -0.2, 52.0), code),
        kit.box("pwr_led", station, (left + 2.0, -0.5, 46.5), (left + 3.5, -0.2, 47.7), "led_off"),
    ]
    for line in range(5):
        z = 81.0 + 3.0 * line
        pieces.append(kit.box(f"print_{line}", station, (left + 2.5, -0.4, z), (left + 12.5, -0.2, z + 0.5), "print_white"))
    # Channel LEDs, two columns of 8; photo 2 shows hardly any lit.
    lit = random.Random(index)
    for column in range(2):
        for row in range(8):
            x, z = left + 2.0 + 3.0 * column, 55.0 + 2.6 * row
            colour = "led_green" if lit.random() < 0.04 else "led_off"
            pieces.append(kit.box(f"led_{column}_{row}", station, (x, -0.5, z), (x + 1.6, -0.2, z + 1.4), colour))
    # Push-in terminals: round entry with its release lever outboard; the bottom row (L+/M) has red and blue levers.
    for column in range(2):
        # The Siemens BaseUnit brings its own openings; only the coloured L+/M levers stay drawn on it.
        for row in range(9) if vendor_base is None else (8,):
            entry = _terminal(index, row, column)
            pieces.append(kit.box(f"entry_{column}_{row}", station, (entry.x - 1.2, TERMINAL_FACE - 0.3, entry.z - 1.2), (entry.x + 1.2, TERMINAL_FACE, entry.z + 1.2), "plc_hole"))
            lever_x = entry.x - 3.8 if column == 0 else entry.x + 3.0
            lever = ("wire_red", "wire_blue")[column] if row == 8 else "plc_dark"
            pieces.append(kit.box(f"lever_{column}_{row}", station, (lever_x, TERMINAL_FACE - 0.3, entry.z - 1.6), (lever_x + 1.4, TERMINAL_FACE, entry.z + 1.6), lever))
    pieces.append(_front_text(station, kind, (left + 1.5, -0.5, 113.5), 1.8))
    pieces.append(_front_text(station, grade, (left + 13.5, -0.5, 113.5), 1.5, align="RIGHT"))
    pieces.append(_front_text(station, channels.split("/")[0], (left + 1.5, -0.5, 110.6), 1.2))
    _merge(f"module_{tag}", station, pieces)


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
SLOT_Z = CARRIER_LOW + 9.0


def _wires(station: bpy.types.Object) -> None:
    """Single wires from the push-in terminals out past the station edge in a fan and back down into a slot of the carrier (photo 2)."""
    rng = random.Random(560840)
    names, weights = zip(*WIRE_COLOURS)
    for bundle, (modules, slot_x) in enumerate(BUNDLES):
        wires = []
        for index in modules:
            count = MODULES[index][5]
            for terminal in sorted(rng.sample(range(18), count)):
                start = _terminal(index, terminal // 2, terminal % 2)
                reach = rng.uniform(12.0, 30.0)
                lift = rng.uniform(0.0, 12.0)
                end_x = slot_x + rng.uniform(-12.0, 12.0)
                points = [
                    start,
                    (start.x, TERMINAL_FACE - 5.0, start.z - 2.0),
                    # Photo 2: the wires hang nearly straight down past the station edge and only gather at the slot.
                    (start.x + rng.uniform(-1.0, 1.0), TERMINAL_FACE - 10.0 - lift, 0.0),
                    (start.x + 0.2 * (end_x - start.x), TERMINAL_FACE - 6.0 - 0.6 * lift, -reach),
                    (end_x, DEPTH - 10.0, SLOT_Z - 3.0),
                    (end_x, DEPTH + 2.0, SLOT_Z),
                ]
                colour = rng.choices(names, weights)[0]
                wires.append(kit.tube(f"wire_{len(wires)}", station, points, WIRE_RADIUS, colour, step=WIRE_STEP))
        _merge(f"wires_bundle_{bundle + 1}", station, wires)
    supply = []
    for offset, colour in ((-3.5, "wire_red"), (3.5, "wire_blue")):
        x = 11.0 + offset
        points = [(x, -4.0, 15.0), (x, -10.0, 8.0), (x + 2.0, -6.0, -10.0), (14.0 + offset, DEPTH - 10.0, SLOT_Z - 3.0), (14.0 + offset, DEPTH + 2.0, SLOT_Z)]
        supply.append(kit.tube(f"supply_{colour}", station, points, WIRE_RADIUS, colour, step=WIRE_STEP))
    _merge("wires_cpu_supply", station, supply)


def _carrier_front(station: bpy.types.Object) -> None:
    """What lies on the slope, in the station frame: DIN rail with end clamps, server module, lip, wire slots, screws."""
    near = CPU_END_Y - CARRIER_Y[1]
    far = CPU_END_Y - CARRIER_Y[0]
    server = (Vector((STATION_LENGTH - SERVER_MODULE_WIDTH + 0.25, RAIL_FACE - 36.0, 0.0)), Vector((STATION_LENGTH, RAIL_FACE, HEIGHT)))
    vendor_server = _vendor_part("server_module", station, VENDOR_SERVER, "server", "plc_housing", STATION_LENGTH - SERVER_MODULE_WIDTH, RAIL_FACE, 0.0)
    pieces = [
        kit.box("din_rail", station, (-14.0, RAIL_FACE, 40.5), (STATION_LENGTH + 14.0, DEPTH, 75.5), "steel"),
        # Lip along the lower edge, higher at both ends (photo 2).
        kit.box("lip", station, (near + 18.0, DEPTH - 6.0, CARRIER_LOW), (far - 18.0, DEPTH, CARRIER_LOW + 4.0), "black_plate"),
        kit.box("lip_cpu_end", station, (near, DEPTH - 6.0, CARRIER_LOW), (near + 18.0, DEPTH, CARRIER_LOW + 8.0), "black_plate"),
        kit.box("lip_far_end", station, (far - 18.0, DEPTH - 6.0, CARRIER_LOW), (far, DEPTH, CARRIER_LOW + 8.0), "black_plate"),
    ]
    if vendor_server is None:
        pieces.append(kit.box("server_module", station, tuple(server[0]), tuple(server[1]), "plc_housing"))
        pieces.append(kit.box("server_cover", station, (server[0].x, server[0].y - 0.3, 44.0), (STATION_LENGTH - 0.25, server[0].y, HEIGHT - 1.0), "plc_front"))
    # Rail end clamps (grey, with a screw), at both ends of the station (Studica product sheet).
    for x0 in (-11.0, STATION_LENGTH + 1.0):
        pieces.append(kit.box("end_clamp", station, (x0, DEPTH - 24.0, 36.0), (x0 + 9.0, RAIL_FACE, 80.0), "terminal_grey"))
        pieces.append(kit.cylinder("end_clamp_screw", station, (x0 + 4.5, DEPTH - 24.0, 66.0), (x0 + 4.5, DEPTH - 25.5, 66.0), 2.2, "steel", segments=12))
    for slot_x, width in ((14.0, 12.0), *((x, 34.0) for _, x in BUNDLES)):
        pieces.append(kit.box(f"slot_{slot_x:.0f}", station, (slot_x - width / 2, DEPTH - 0.3, SLOT_Z - 3.0), (slot_x + width / 2, DEPTH, SLOT_Z + 3.0), "plc_hole"))
    outward = Vector((0.0, -1.0, 0.0))
    for x, z in ((near + 9.0, CARRIER_HIGH - 6.0), (far - 9.0, CARRIER_HIGH - 6.0), (near + 9.0, 20.0), (far - 9.0, 20.0)):
        pieces.append(_screw("screw", station, Vector((x, DEPTH, z)), outward))
    for x in (60.0, 150.0, 220.0, 290.0):
        pieces.append(_screw("lip_screw", station, Vector((x, DEPTH - 6.0, CARRIER_LOW + 2.0)), outward))
    _merge("carrier_front", station, pieces)


def _carrier(plc: bpy.types.Object) -> None:
    """The black carrier box under the station, drawn in the factory frame from its side profile."""
    side = kit.group("carrier", plc, FROM_PHOTOS + "; holds the PLC connection board (occupancy plans p20)")
    # Turned so that the profile is drawn in x, z and pulled along -y.
    side.rotation_euler = (math.pi / 2, 0.0, 0.0)
    outline = [
        (WEDGE_OUTER_X, PLC_PLATE_TOP),
        (WEDGE_INNER_X, PLC_PLATE_TOP),
        (WEDGE_INNER_X, WEDGE_INNER_TOP),
        (WEDGE_OUTER_X, WEDGE_OUTER_TOP),
    ]
    kit.prism("carrier_box", side, outline, -CARRIER_Y[1], -CARRIER_Y[0], "black_plate")
    pieces = []
    for y in (CARRIER_Y[0] + 25.0, (CARRIER_Y[0] + CARRIER_Y[1]) / 2, CARRIER_Y[1] - 25.0):
        pieces.append(_screw("screw", plc, Vector((WEDGE_OUTER_X, y, PLC_PLATE_TOP + CARRIER_OUTER_HEIGHT / 2)), Vector((-1.0, 0.0, 0.0))))
    # Boxed 34-pin headers of the connection board where the ribbons leave on the inner side.
    for name, (x, y, z) in RIBBON_OUTLETS.items():
        pieces.append(kit.box(f"header_{name}", plc, (x - 1.0, y - 2.6, z - 22.0), (x + 5.0, y + 2.6, z + 22.0), "connector"))
    _board_windows(pieces, plc)
    # Carry handle at the outer edge (photos 1 and 2): a loop leaning out over the frame, on two feet.
    handle_y, half_width, reach, lean = 100.0, 75.0, 46.0, math.radians(40.0)
    out = Vector((-math.cos(lean), 0.0, math.sin(lean)))
    root = Vector((WEDGE_OUTER_X - 16.0, handle_y, PLC_PLATE_TOP + 6.0))
    corner = 12.0
    loop = [root + along * out + Vector((0.0, y, 0.0)) for along, y in ((0.0, -half_width), (reach, -half_width), (reach, half_width), (0.0, half_width))]
    path = [loop[0], loop[1] - corner * out, loop[1] + Vector((0.0, corner, 0.0)), loop[2] - Vector((0.0, corner, 0.0)), loop[2] - corner * out, loop[3]]
    pieces.append(kit.tube("handle_grip", plc, path, 5.0, "rubber", sides=10))
    for y in (-half_width, half_width):
        foot = root + Vector((0.0, y, 0.0))
        pieces.append(kit.box("handle_foot", plc, (foot.x - 8.0, foot.y - 8.0, PLC_PLATE_TOP), (foot.x + 8.0, foot.y + 8.0, foot.z + 4.0), "rubber"))
    _merge("handle_and_screws", plc, pieces)


# The PLC connection board shows through three cut-outs in a lower part of the
# carrier beside the CPU end (photo 2; occupancy plans p20, introduction p9):
# the fuse edge with 6 green LEDs beside their fuses, LED1/LED2 with SW1/SW2,
# and the 6-pin 24 V input. Sizes are read off photo 2 (estimate).
BOARD_BOX = ((-652.0, CARRIER_Y[1]), (-562.0, 352.0))
BOARD_BOX_TOP = WEDGE_OUTER_TOP
LED_WINDOW = ((-622.0, 314.0), (-568.0, 332.0))
SIGNAL_WINDOW = ((-646.0, 314.0), (-628.0, 332.0))


def _board_windows(pieces: list[bpy.types.Object], plc: bpy.types.Object) -> None:
    (x0, y0), (x1, y1) = BOARD_BOX
    pieces.append(kit.box("board_box", plc, (x0, y0, PLC_LOWER_TOP), (x1, y1, BOARD_BOX_TOP), "black_plate", bevel=1.0))
    top = BOARD_BOX_TOP
    for (wx0, wy0), (wx1, wy1) in (LED_WINDOW, SIGNAL_WINDOW):
        # The board seen 3 mm down in the cut-out.
        pieces.append(kit.box("window_board", plc, (wx0, wy0, top - 3.0), (wx1, wy1, top + 0.05), "circuit_board"))
        pieces.append(kit.box("window_rim", plc, (wx0 - 1.0, wy0 - 1.0, top), (wx1 + 1.0, wy0, top + 0.3), "connector"))
    (wx0, wy0), _ = LED_WINDOW
    for fuse in range(6):
        x = wx0 + 5.0 + 8.6 * fuse
        pieces.append(kit.box(f"fuse_led_{fuse}", plc, (x, wy0 + 3.0, top + 0.05), (x + 3.0, wy0 + 5.5, top + 1.6), "led_green"))
        pieces.append(kit.box(f"fuse_{fuse}", plc, (x - 0.5, wy0 + 8.0, top + 0.05), (x + 4.5, wy0 + 15.0, top + 2.0), "terminal"))
    (sx0, sy0), _ = SIGNAL_WINDOW
    for signal in range(2):
        x = sx0 + 3.0 + 7.0 * signal
        pieces.append(kit.box(f"signal_led_{signal}", plc, (x, sy0 + 3.0, top + 0.05), (x + 3.0, sy0 + 5.5, top + 1.6), "led_green"))
        pieces.append(kit.box(f"signal_switch_{signal}", plc, (x - 0.5, sy0 + 9.0, top + 0.05), (x + 4.0, sy0 + 14.0, top + 2.5), "connector"))
    # 24 V input: a white 2 x 3 latching plug in the outer face, black cable over the frame and off the model (photo 2).
    plug_y, plug_z = 340.0, PLC_LOWER_TOP + 14.0
    pieces.append(kit.box("power_socket", plc, (x0 - 0.5, plug_y - 9.0, plug_z - 6.0), (x0 + 0.5, plug_y + 9.0, plug_z + 6.0), "plc_hole"))
    pieces.append(kit.box("power_plug", plc, (x0 - 12.0, plug_y - 7.5, plug_z - 5.0), (x0, plug_y + 7.5, plug_z + 5.0), "router_white", bevel=0.8))
    path = [
        (x0 - 11.0, plug_y, plug_z),
        (-682.0, plug_y + 1.0, plug_z),
        (-700.0, plug_y + 2.0, PLC_LOWER_TOP - 2.0),
        (-710.0, plug_y + 6.0, UNDERSIDE_Z + 8.0),
        (-740.0, plug_y + 16.0, UNDERSIDE_Z + 2.6),
        (-860.0, plug_y + 55.0, UNDERSIDE_Z + 2.6),
    ]
    pieces.append(kit.tube("power_cable", plc, path, 2.5, "wire_black"))


def _patch_cables(plc: bpy.types.Object) -> None:
    """The two white patch cables of the BusAdapter, up out of the plugs and back round the CPU end to where electronics.py takes them over (photo 2)."""
    cables = []
    for socket, end in enumerate(PATCH_CABLE_ENDS):
        z = 48.0 + 9.0 * socket
        plug = STATION @ Vector((32.0, -17.0, z))
        out = STATION @ Vector((30.0, -40.0 - 8.0 * socket, z - 10.0))
        # Round the CPU end and over the board windows (photo 2), not through them.
        round_end = Vector((-612.0 + 10.0 * socket, CARRIER_Y[1] + 6.0, 150.0 - 8.0 * socket))
        points = [plug, out, round_end, (end[0] - 22.0, end[1] + 6.0, end[2] + 34.0), end]
        cables.append(kit.tube(f"patch_cable_{socket + 1}", plc, points, 2.6, "wire_white", step=6.0))
    _merge("patch_cables", plc, cables)


def build(factory: bpy.types.Object) -> None:
    plc = kit.group(
        "PLC",
        factory,
        FROM_PHOTOS + "; ET 200SP sizes from the Siemens data sheets and manuals, slot order from the fischertechnik module list",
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
    _carrier(plc)
    _patch_cables(plc)
    bpy.context.view_layer.update()
    triangles = sum(sum(len(p.vertices) - 2 for p in obj.data.polygons) for obj in plc.children_recursive if obj.type == "MESH")
    print(f"PLC triangles: {triangles}")
