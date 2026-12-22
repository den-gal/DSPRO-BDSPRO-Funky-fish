"""PLC: the Siemens ET 200SP station that controls the factory, on its black carrier, and the cover beside it.

The station lies flat on its back: CPU at the back end of the row, module fronts up, terminals to -X. The wires hang
from the terminals into slots of the carrier, which holds the PLC connection board. The board reaches out behind the
carrier under a low cover; there are its fuses, the 24 V input and the headers of the five grey cables.
"""

import math
import random
from typing import Sequence

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import kit
import layout
from kit import FROM_DATA_SHEET, FROM_PHOTOS, MM, Point

# --- Station -----------------------------------------------------------------------------------------------------

# Frame of the station: X along the rail from the outer end of the CPU, Z up the modules from the terminal end, -Y out
# of the fronts; the module fronts are at Y = 0. Siemens, mm: CPU 1512SP F-1 PN 100 x 117 x 75 (data sheet
# 6ES7512-1SK01-0AB0 p8), BaseUnit 15 x 117 x 35 (6ES7193-6BP00-0DA0 p1-2), I/O module 15 x 73 x 58 (DI 16 manual
# p16), server module 7 x 117 x 36 (its manual p18).
CPU_WIDTH, MODULE_WIDTH, SERVER_MODULE_WIDTH = 100.0, 15.0, 7.0
HEIGHT = 117.0
# Everything is mounted on one plane: 67 from the rail front to the module fronts and 7 behind the rail front (CPU
# manual Fig. A-1, BaseUnit manual Fig. A-2, server module manual Fig. A-1).
RAIL_FACE, BACK = 67.0, 74.0
# TH 35-15: the open end of the rail in knobloch/sps-01 is 0.43 times as deep as wide.
RAIL_WIDTH, RAIL_DEPTH, RAIL_SHEET = 35.0, 15.0, 1.5
RAIL_MIDDLE = 59.0
# The module covers the BaseUnit from here up (Fig. A-2, scaled; photo 2 gives 44.6 +-1.5).
MODULE_BOTTOM = 44.0
# Measured on the Siemens BaseUnit: terminal face 31.8 off the back; entries at x 5.0 and 9.5, nine rows from 41.3
# down at 4.48 mm; levers beside them.
TERMINAL_FACE = BACK - 31.8
ENTRY_X, ENTRY_TOP, ENTRY_PITCH = (5.0, 9.5), 41.3, 4.48
LEVER_X = (1.8, 12.9)
STATION = Matrix.Translation((layout.PLC_UPPER_END_X - HEIGHT, layout.PLC_SEAM_Y + CPU_WIDTH, layout.PLC_FRONT_Z)) @ Matrix(
    ((0.0, 0.0, 1.0, 0.0), (-1.0, 0.0, 0.0, 0.0), (0.0, -1.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0))
)
TO_STATION = STATION.inverted()

# Slot order after the CPU: fischertechnik module list (BA_BAUGRUPPEN p1) and the TIA device view of
# github.com/fischertechnik/plc_training_factory_24v; the colour patches of photo 2 agree.
# (type, channels, class, patch, light BaseUnit, wires, article printed on it). Light BaseUnits (+2D, new load group)
# on slots 2-9 and 14, dark (+2B) on 10-13 (photo 2). Wires: channels and L+/M (photo 2).
MODULES = (
    ("DQ", "16x24VDC/0.5A", "ST", "print_black", True, 18, "6ES7132-6BH01-0BA0"),
    ("DQ", "16x24VDC/0.5A", "ST", "print_black", True, 18, "6ES7132-6BH01-0BA0"),
    ("DQ", "8x24VDC/0.5A", "HF", "print_black", True, 10, "6ES7132-6BF01-0CA0"),
    ("DQ", "8x24VDC/0.5A", "HF", "print_black", True, 10, "6ES7132-6BF01-0CA0"),
    ("DQ", "4x24VDC/2A", "HS", "print_black", True, 6, "6ES7132-6BD20-0DA0"),
    ("DQ", "4x24VDC/2A", "HS", "print_black", True, 6, "6ES7132-6BD20-0DA0"),
    ("DQ", "4x24VDC/2A", "HS", "print_black", True, 6, "6ES7132-6BD20-0DA0"),
    ("DI", "16x24VDC", "ST", "print_white", True, 18, "6ES7131-6BH01-0BA0"),
    ("DI", "8x24VDC", "HF", "print_white", False, 10, "6ES7131-6BF00-0CA0"),
    ("DI", "8x24VDC", "HF", "print_white", False, 10, "6ES7131-6BF00-0CA0"),
    ("DI", "8x24VDC", "HS", "print_white", False, 10, "6ES7131-6BF00-0DA0"),
    ("DI", "8x24VDC", "HS", "print_white", False, 10, "6ES7131-6BF00-0DA0"),
    ("AI", "2xU", "ST", "plc_code_blue", True, 6, "6ES7134-6FB00-0BA1"),
)
STATION_LENGTH = CPU_WIDTH + len(MODULES) * MODULE_WIDTH + SERVER_MODULE_WIDTH

# Siemens CAx models: STEP from
# https://www.automation.siemens.com/bilddb/interfaces/searchbymlfb.aspx?source=CAX&mlfb=<article number>,
# converted by step_to_glb.py. Siemens names the files by drawing number; the article numbers are in the STEP headers.
# Where Siemens had no file for our article, a part with the same housing stands in.
VENDOR_DIR = kit.REPO_ROOT / "factory_models" / "sources" / "base" / "siemens"
VENDOR_CPU = "6ES7512-1DK01-0AB0"  # CPU 1512SP-1 PN for our F-1 PN
VENDOR_BUS_ADAPTER = "6AG2193-6AR00-4AA0"  # SIPLUS variant of the BA 2xRJ45
VENDOR_SERVER = "6AG1193-6PA00-7AA0"  # SIPLUS variant
VENDOR_FILES = {
    VENDOR_CPU: "G_ST70_XX_93813V",
    VENDOR_BUS_ADAPTER: "G_ST70_XX_10266V",
    VENDOR_SERVER: "G_ST70_XX_10246V",
    "6ES7132-6BH01-0BA0": "G_ST70_XX_02124V",
    "6ES7132-6BF01-0CA0": "G_ST70_XX_05619V",
    "6ES7132-6BD20-0DA0": "G_ST70_XX_93607V",
    "6ES7131-6BH01-0BA0": "G_ST70_XX_02119V",
    "6ES7131-6BF00-0CA0": "G_ST70_XX_98309V",  # DI 8x24VDC ST for the HF
    "6ES7131-6BF00-0DA0": "G_ST70_XX_93606V",
    "6ES7134-6FB00-0BA1": "G_ST70_XX_91819V",
}
# The printed text has 20 to 40 thousand triangles for every part; the prints that can be read are drawn here.
VENDOR_PRINTS = ("labeling", "A5E36679882A", "A5E30911136A")
# Siemens ships a server module inside the CPU file. The same drawing number is the server module in its own file.
SERVER_IN_CPU_FILE = "A5E30911135A"
# Siemens colours (linear RGB) to palette.
VENDOR_COLOURS = (
    ((0.10, 0.13, 0.16), "plc_blue_grey"),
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

# --- Carrier -----------------------------------------------------------------------------------------------------

LID_TOP, LID_THICKNESS = layout.CARRIER_LID_TOP, 10.0
LID_BOTTOM = LID_TOP - LID_THICKNESS
# Photo 2: the lid stands 3 mm over the walls all round. Along the outer edge it is cut out; the wall reaches up into
# the cut-out and ends in a strip a little below the lid (knobloch/sps-01).
OVERHANG, STRIP_DROP = 3.0, 1.2
CUT_BACK_X, CUT_Y = -611.5, (-74.0, 139.0)
# Wire slots, photo 2 cut with the lid: ends along Y and the notch through which the wires were laid in. +-2.
SLOT_X = (-607.0, -601.5)
SLOTS = (((126.0, 138.3), 127.8), ((39.7, 79.2), 59.8), ((-23.5, 25.3), 1.3), ((-94.5, -43.4), -68.6))
SLOT_NOTCH = 4.0
# Photos 1 and 2 and the video, cut with the lid. +-2.
LID_SCREWS = ((-603.0, 175.5), (-605.5, 33.0), (-605.5, -111.5), (-459.5, 179.7), (-459.8, 34.0), (-460.0, -112.0))
# On the outer wall, y from photo 2; the height is where their ray meets the wall.
WALL_SCREWS = ((150.0, 95.0), (-87.0, 92.0))

# Carry handle: a bow with a groove along its outside. Rims in photos 1 and 2: top at z 125, x -663.5 and -651. +-2.
HANDLE_X, HANDLE_Y, HANDLE_TOP = (-663.5, -650.0), (-42.0, 91.0), 125.0
HANDLE_CORNER, HANDLE_BAR = 27.0, 10.5

# --- Cover of the connection board -------------------------------------------------------------------------------

COVER_TOP = layout.COVER_TOP
# Top of the board: its LEDs are at z 81 (photos 1 and 2); photo 2 looks 8 mm down to it.
BOARD_TOP = 77.0
# The window over the fuses and the one over LED1/LED2 (photo 2, +-2; ends towards the carrier from the official
# picture of another unit).
FUSE_WINDOW, SIGNAL_WINDOW = ((-522.0, 259.0), (-464.0, 291.0)), ((-550.0, 257.5), (-525.5, 289.5))
FUSES = tuple((-472.0 - 9.45 * index, 279.3) for index in range(6))
FUSE_LED_Y = 287.7
FUSE_NAMES = ("PLC", "HBW", "SSC", "MPO", "VGR", "SLD")
SIGNAL_LEDS = ((-532.0, 286.5), (-537.5, 286.5))
SIGNAL_SWITCHES = ((-545.5, 279.0), (-545.5, 266.0))
COVER_SCREWS = ((-531.5, 316.0), (-609.0, 255.0), (-458.0, 261.5))
# 24 V input: a 2 x 3 plug that lies flat in a cut-out at the back edge of the cover (photo 2).
POWER_X, POWER_NOTCH_Y = (-576.0, -557.5), 288.0

# --- Wires and cables --------------------------------------------------------------------------------------------

# 5.1 px wide where a module is 45 px (photo 2): 1.7 mm.
WIRE_RADIUS = 0.85
# Photo 2: the colour goes by the row of the terminal, top to bottom, in the order of the resistor code; the lowest
# row, L+ and M, is white. A module with fewer channels starts at the top as well.
ROW_COLOURS = ("plc_wire_brown", "plc_wire_red", "wire_orange", "wire_yellow", "wire_green", "plc_wire_blue", "wire_violet", "ribbon_grey", "wire_white")
# Which modules go down through which slot (photo 2).
BUNDLES = (((0, 1, 2), 1), ((3, 4, 5, 6, 7), 2), ((8, 9, 10, 11, 12), 3))
PATCH_RADIUS = 2.9
# The three patch cables of the CPU are held together by a tie: photos 1 and 2, gap 1.7.
TIE = (-593.0, 225.0, 147.0)


# --- Shapes ------------------------------------------------------------------------------------------------------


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
        for polygon in mesh.polygons:
            polygon.material_index = remap[polygon.material_index]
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


def _boxes(name: str, parent: bpy.types.Object, corners: Sequence[tuple[Point, Point]], colour: str) -> bpy.types.Object:
    built = bmesh.new()
    for low, high in corners:
        made = bmesh.ops.create_cube(built, size=1.0)["verts"]
        bmesh.ops.scale(built, vec=Vector(high) - Vector(low), verts=made)
        bmesh.ops.translate(built, vec=(Vector(low) + Vector(high)) / 2, verts=made)
    return kit.add(name, parent, kit.from_bmesh(name, built), colour)


def _rectangle(low: Sequence[float], high: Sequence[float]) -> list[tuple[float, float]]:
    return [(low[0], low[1]), (high[0], low[1]), (high[0], high[1]), (low[0], high[1])]


def _plate(name: str, parent: bpy.types.Object, outline: Sequence[Sequence[float]], holes: Sequence[Sequence[Sequence[float]]], z_low: float, z_high: float) -> bpy.types.Object:
    """A black plate in XY with holes cut through it."""
    built = bmesh.new()
    edges = []
    for loop in (outline, *holes):
        corners = [built.verts.new((x, y, z_low)) for x, y in loop]
        edges += [built.edges.new(pair) for pair in zip(corners, corners[1:] + corners[:1])]
    filled = bmesh.ops.triangle_fill(built, edges=edges, use_beauty=True, use_dissolve=False)
    faces = [item for item in filled["geom"] if isinstance(item, bmesh.types.BMFace)]
    pulled = bmesh.ops.extrude_face_region(built, geom=faces, use_keep_orig=True)
    bmesh.ops.translate(built, vec=(0.0, 0.0, z_high - z_low), verts=[item for item in pulled["geom"] if isinstance(item, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(built, faces=built.faces[:])
    return kit.add(name, parent, kit.from_bmesh(name, built), "black_plate")


def _sweep(name: str, parent: bpy.types.Object, rings: Sequence[Sequence[Point]], colour: str) -> bpy.types.Object:
    """A closed cross-section carried along a path: every ring is the section at one place."""
    built = bmesh.new()
    loops = [[built.verts.new(point) for point in ring] for ring in rings]
    for before, after in zip(loops, loops[1:]):
        for index in range(len(before)):
            following = (index + 1) % len(before)
            built.faces.new((before[index], before[following], after[following], after[index]))
    built.faces.new(loops[0])
    built.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(built, faces=built.faces[:])
    return kit.add(name, parent, kit.from_bmesh(name, built, smooth=True), colour)


def _screw(name: str, parent: bpy.types.Object, at: Point, outward: Point = (0.0, 0.0, 1.0), radius: float = 3.6) -> list[bpy.types.Object]:
    """A countersunk screw, level with the plate, with its cross as a dark spot."""
    at, outward = Vector(at), Vector(outward)
    return [
        kit.cylinder(f"{name}_rim", parent, at - 0.3 * outward, at + 0.05 * outward, radius + 0.8, "plc_hole", segments=16),
        kit.cylinder(name, parent, at - 0.3 * outward, at + 0.3 * outward, radius, "steel", segments=16),
        kit.cylinder(f"{name}_cross", parent, at, at + 0.35 * outward, 0.4 * radius, "ft_dark_grey", segments=6),
    ]


def _print(parent: bpy.types.Object, body: str, at: Point, size: float, turn_deg: Point = (90.0, 0.0, 0.0), align: str = "LEFT", colour: str = "print_white") -> bpy.types.Object:
    """Flat lettering with few triangles; unlike kit.text it has no edge, which nobody sees at 1 to 3 mm."""
    curve = bpy.data.curves.new(body, "FONT")
    curve.body, curve.align_x, curve.align_y = body, align, "CENTER"
    curve.size, curve.resolution_u = size / 0.72 * MM, 1
    drawn = bpy.data.objects.new(body, curve)
    bpy.context.scene.collection.objects.link(drawn)
    mesh = bpy.data.meshes.new_from_object(drawn.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(drawn)
    bpy.data.curves.remove(curve)
    mesh.materials.clear()
    obj = kit.add(body, parent, mesh, colour)
    obj.location = Vector(at) * MM
    obj.rotation_euler = tuple(math.radians(angle) for angle in turn_deg)
    return obj


def _tiles(name: str, parent: bpy.types.Object, spots: Sequence[tuple[float, float, float, float]], y: float, colour: str) -> bpy.types.Object:
    """Flat prints (x0, z0, x1, z1) on a front of the station, which looks to -Y."""
    built = bmesh.new()
    for x0, z0, x1, z1 in spots:
        built.faces.new([built.verts.new(point) for point in ((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1))])
    return kit.add(name, parent, kit.from_bmesh(name, built), colour)


def _code(parent: bpy.types.Object, x: float, z: float, width: float, height: float, seed: int) -> list[bpy.types.Object]:
    """The printed 2D code: a white frame with a scatter of light squares in it."""
    rng, y, rim, cells = random.Random(seed), -0.12, 0.35, 13
    frame = [(x, z, x + width, z + rim), (x, z + height - rim, x + width, z + height), (x, z, x + rim, z + height), (x + width - rim, z, x + width, z + height)]
    step_x, step_z = (width - 3 * rim) / cells, (height - 3 * rim) / cells
    dots = [
        (x + 1.5 * rim + step_x * column, z + 1.5 * rim + step_z * row, x + 1.5 * rim + step_x * (column + 1), z + 1.5 * rim + step_z * (row + 1))
        for column in range(cells)
        for row in range(cells)
        if rng.random() < 0.55
    ]
    return [_tiles("code", parent, frame + dots, y, "ribbon_grey")]


# --- Siemens housings --------------------------------------------------------------------------------------------


def _palette_for(material: bpy.types.Material) -> str:
    colour = Vector(material.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value[:3])
    return min(VENDOR_COLOURS, key=lambda entry: (Vector(entry[0]) - colour).length)[1]


def _seen(built: bmesh.types.BMesh, beside: Sequence[float]) -> None:
    """Take away the faces that no eye in front of the station can reach: the inside, and the sides that touch the
    same housing standing at the given distances along the rail. It leaves a fifth of a module, in full detail."""
    corners, faces = [], []
    built.verts.index_update()
    for offset in (0.0, *beside):
        first = len(corners)
        corners += [vert.co + Vector((offset * MM, 0.0, 0.0)) for vert in built.verts]
        faces += [[first + vert.index for vert in face.verts] for face in built.faces]
    tree = BVHTree.FromPolygons(corners, faces)
    views = [
        Vector((math.cos(turn) * math.cos(rise), math.sin(turn) * math.cos(rise), math.sin(rise)))
        for rise in (0.12, 0.45, 0.8, 1.2)
        for turn in (step * math.pi / 8 for step in range(16))
    ]

    def reached(face: bmesh.types.BMFace) -> bool:
        middle = face.calc_center_median()
        for point in (middle, *(middle.lerp(vert.co, 0.8) for vert in face.verts)):
            for view in views:
                side = face.normal if face.normal.dot(view) > 0 else -face.normal
                if tree.ray_cast(point + 2e-5 * (side + view), view)[0] is None:
                    return True
        return False

    bmesh.ops.delete(built, geom=[face for face in built.faces if not reached(face)], context="FACES")
    bmesh.ops.remove_doubles(built, verts=built.verts[:], dist=1e-5)
    bmesh.ops.dissolve_limit(built, angle_limit=math.radians(0.5), verts=built.verts[:], edges=built.edges[:], delimit={"MATERIAL"})


# The foot of the real CPU leans in towards its back, from 48 behind the fronts on: photo 2 shows its lower edge 18 px
# above that of the Siemens file, 6.5 mm. The file is upright there.
FOOT_START, FOOT_LEAN = 48.0, 6.5


def _foot(y: float) -> float:
    """How far the lower end of the CPU is set in at this distance behind the fronts."""
    return FOOT_LEAN * max(0.0, y - FOOT_START) / (BACK - FOOT_START)


_vendor_meshes: dict[tuple[str, tuple[float, ...]], bpy.types.Mesh] = {}


def _vendor_mesh(article: str, beside: tuple[float, ...]) -> bpy.types.Mesh:
    """A Siemens part in its STEP frame (X across the slot from its left edge, Y up, Z out of the back towards the
    front), in palette colours and without what cannot be seen. One mesh is shared by all slots of an article."""
    key = (article, beside)
    if key in _vendor_meshes:
        return _vendor_meshes[key]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(VENDOR_DIR / f"{VENDOR_FILES[article]}.glb"))
    imported = [obj for obj in bpy.data.objects if obj not in before]
    left_out = (*VENDOR_PRINTS, SERVER_IN_CPU_FILE) if article == VENDOR_CPU else VENDOR_PRINTS
    built, colours = bmesh.new(), []
    for obj in imported:
        if obj.type != "MESH" or any(word.lower() in obj.name.lower() for word in left_out):
            continue
        mesh = obj.data
        mesh.transform(obj.matrix_world)
        names = [_palette_for(material) for material in mesh.materials]
        colours += [name for name in dict.fromkeys(names) if name not in colours]
        for polygon in mesh.polygons:
            polygon.material_index = colours.index(names[polygon.material_index])
        built.from_mesh(mesh)
    for obj in imported:
        bpy.data.objects.remove(obj)
    if article == VENDOR_CPU:
        for vert in built.verts:
            vert.co.y = max(vert.co.y, _foot(BACK - vert.co.z / MM) * MM)
    # Hooks and contacts that reach into the slot on the left.
    bmesh.ops.bisect_plane(built, geom=[*built.verts, *built.edges, *built.faces], plane_co=(0.0, 0.0, 0.0), plane_no=(1.0, 0.0, 0.0), clear_inner=True)
    _seen(built, beside)
    mesh = bpy.data.meshes.new(f"siemens_{article}")
    built.to_mesh(mesh)
    built.free()
    if not mesh.polygons:
        raise RuntimeError(f"plc: nothing is left of the Siemens model {article}")
    # Flat faces only: the large ones have many corners, and smooth shading draws shadows across them.
    for name in colours:
        mesh.materials.append(kit.material(name))
    _vendor_meshes[key] = mesh
    return mesh


def _vendor_part(name: str, station: bpy.types.Object, article: str, left: float, back: float, bottom: float, beside: tuple[float, ...] = ()) -> None:
    obj = bpy.data.objects.new(name, _vendor_mesh(article, beside))
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = station
    # STEP (x, y, z) to station (x, -z, y).
    obj.rotation_euler = (math.pi / 2, 0.0, 0.0)
    obj.location = Vector((left, back, bottom)) * MM
    obj["source"] = f"Siemens CAx model {article} ({VENDOR_FILES[article]}), hidden faces removed"


# --- Station -----------------------------------------------------------------------------------------------------

# Rows of openings in the lower end of a module, distance from the front (photo 2, by eye): the Siemens files have a
# plain wall there. Each row has a wide opening and a narrow one at each side of it.
MODULE_VENTS = ((4.0, 8.6), (10.6, 16.0), (18.4, 23.4))
MODULE_VENT_X = ((1.6, 2.7), (5.0, 10.0), (12.0, 13.2))
# Upper end of a module, 70.8 above its lower end: a grid of three columns (photo 1).
MODULE_UPPER_VENTS = tuple(3.4 + 4.6 * row for row in range(9))


BUS_ADAPTER_X = 23.5


def _cpu(station: bpy.types.Object) -> None:
    _vendor_part("cpu_1512sp_f_1_pn_housing", station, VENDOR_CPU, 0.0, BACK, 0.0)
    # The BusAdapter is 69.3 mm tall; its top is level with the CPU, its front with the CPU front, and its right side
    # touches the front block at x 43.5 (CPU manual Fig. 2-2; photo 2).
    _vendor_part("bus_adapter_ba_2xrj45", station, VENDOR_BUS_ADAPTER, BUS_ADAPTER_X, 59.6, HEIGHT - 69.35)

    # Openings of both ends, which the Siemens files leave out. Lower end, photo 2: under the front block one flat grid
    # with a rib after the sixth column, beside it a row of slots, and two rows in the leaning foot, most of them open.
    # Upper end, photo 1: one grid from the front to the rail.
    columns = [45.0 + 4.05 * column + (1.2 if column > 5 else 0.0) for column in range(13)]
    holes = [((x, 8.8 + 6.2 * row, -0.12), (x + 2.95, 13.5 + 6.2 * row, 0.4)) for x in columns for row in range(6)]
    holes += [((20.5 + 3.8 * column, 44.2, -0.12), (23.2 + 3.8 * column, 47.0, 0.4)) for column in range(6)]
    holes += [((x, 3.6 + 5.4 * row, 111.5), (x + 2.95, 7.6 + 5.4 * row, 114.02)) for x in columns for row in range(9)]
    pieces = [_boxes("vents", station, holes, "plc_hole")]
    foot = bmesh.new()
    for column in (2, 3, *range(6, 17), 22, 23):
        for y in (52.5, 60.8):
            x = 2.0 + 3.83 * column
            foot.faces.new([foot.verts.new((px, py, _foot(py) - 0.15)) for px, py in ((x, y), (x + 2.7, y), (x + 2.7, y + 6.2), (x, y + 6.2))])
    pieces.append(kit.add("foot_vents", station, kit.from_bmesh("foot_vents", foot), "plc_hole"))
    # Dark gaps beside the label strip in the recess of the front (photo 2).
    pieces.append(_tiles("label_gaps", station, [(48.8, 72.0, 50.0, 100.0), (59.9, 72.0, 60.7, 100.0)], 0.75, "plc_hole"))

    # Prints: places from the print of the Siemens file, codes and texts from photo 2.
    y = -0.12
    pieces += [
        _print(station, "CPU 1512SP F-1 PN", (95.5, y, 109.8), 1.5, align="RIGHT"),
        _print(station, "SIMATIC", (47.0, y, 67.1), 2.9),
        _print(station, "ET 200SP", (47.0, y, 63.4), 2.9),
        _print(station, "BA 2xRJ45", (42.5, 0.6, 113.0), 1.4, align="RIGHT"),
        _print(station, "6ES7 512-1SK01-0AB0", (47.0, y, 47.8), 1.2),
        *(_print(station, body, (81.0, 7.2, z), 1.2) for body, z in (("RUN", 38.6), ("STOP", 36.0), ("MRES", 33.4))),
        _tiles("cpu_leds", station, [(x, 105.7, x + 1.1, 106.8) for x in (81.6, 83.9, 86.2)] + [(82.0, 52.2, 83.1, 53.3)], y, "plc_label"),
        _print(station, "MAC ADDRESS", (2.0, 42.55, 40.0), 1.7),
    ]
    pieces += _code(station, 69.4, 51.7, 11.4, 11.8, seed=1)
    pieces += _code(station, 27.6, 74.2, 13.0, 13.0, seed=2)
    _merge("cpu_1512sp_f_1_pn", station, pieces)


def _terminal(index: int, row: int, column: int) -> Vector:
    """Wire entry of a push-in terminal; row 0 at the top, row 8 is L+ and M."""
    return Vector((CPU_WIDTH + index * MODULE_WIDTH + ENTRY_X[column], TERMINAL_FACE, ENTRY_TOP - ENTRY_PITCH * row))


def _base_unit(tag: str, station: bpy.types.Object, index: int, light: bool) -> None:
    """Drawn to the measures of the Siemens file: that has 18 000 visible triangles, and fewer ruin the terminals."""
    left = CPU_WIDTH + index * MODULE_WIDTH
    low, high = left + 0.1, left + MODULE_WIDTH - 0.1
    face, hole, lever = ("terminal", "terminal_hole", "plc_label") if light else ("plc_anthracite", "plc_hole", "plc_flap")
    entries = [_terminal(index, row, column) for row in range(9) for column in range(2)]
    holes = bmesh.new()
    for entry in entries:
        ring = [(entry.x + 1.75 * math.cos(math.radians(30.0 * step)), entry.y - 0.05, entry.z + 1.6 * math.sin(math.radians(30.0 * step))) for step in range(12)]
        holes.faces.new([holes.verts.new(point) for point in ring])
    levers = [((left + x - 0.75, TERMINAL_FACE - 0.25, entry.z - 1.7), (left + x + 0.75, TERMINAL_FACE, entry.z + 1.7)) for x in LEVER_X for entry in entries[:16:2]]
    slots = [((left + x - 0.3, TERMINAL_FACE - 0.3, entry.z - 1.0), (left + x + 0.3, TERMINAL_FACE, entry.z + 0.2)) for x in LEVER_X for entry in entries[:16:2]]
    bottom = entries[16].z
    pieces = [
        # Body behind the module, foot below the terminals and the hook over the rail (side view of Fig. A-2).
        _boxes("body", station, [((low, 58.3, 26.0), (high, 65.2, 113.5)), ((low, 54.6, 0.0), (high, BACK - 9.0, 40.0)), ((low, BACK - 18.0, 100.0), (high, BACK - 8.0, HEIGHT))], "plc_anthracite"),
        _boxes("foot", station, [((low + 0.8, BACK - 9.0, 0.6), (high - 0.8, BACK, 34.0))], "plc_dark"),
        # Terminal block with its coding tongue, which reaches the full 35 mm.
        _boxes("terminals", station, [((low, TERMINAL_FACE, 0.0), (high, 54.6, 44.0)), ((left + 1.6, BACK - 35.0, 43.0), (left + 13.4, 50.0, 45.0))], face),
        # The lock at the lower end, a dark tongue in a lighter field (photo 2).
        _boxes("lock", station, [((left + 5.2, 47.5, -0.35), (left + 9.8, 58.0, 0.2))], "plc_dark"),
        _boxes("lock_opening", station, [((left + 3.6, 60.0, -0.35), (left + 11.4, 64.4, 0.2)), ((left + 6.6, 49.0, -0.5), (left + 8.4, 53.0, 0.2))], "plc_hole"),
        kit.add("entries", station, kit.from_bmesh("entries", holes), hole),
        _boxes("levers", station, levers, lever),
        _boxes("lever_slots", station, slots, "plc_dark"),
    ]
    for x, colour in zip(LEVER_X, ("wire_red", "wire_blue")):
        pieces.append(kit.box("supply_lever", station, (left + x - 0.75, TERMINAL_FACE - 0.25, bottom - 1.7), (left + x + 0.75, TERMINAL_FACE, bottom + 1.7), colour))
    _merge(f"base_unit_{tag}", station, pieces)


def _module(station: bpy.types.Object, index: int) -> None:
    kind, channels, grade, patch, light, _, article = MODULES[index]
    left, base = CPU_WIDTH + index * MODULE_WIDTH, MODULE_BOTTOM
    tag = f"{index + 2:02d}_{kind}_{channels.split('/')[0]}_{grade}"
    _base_unit(tag, station, index, light)
    # The last module shows its side above the server module.
    beside = (-MODULE_WIDTH, MODULE_WIDTH) if index + 1 < len(MODULES) else (-MODULE_WIDTH,)
    _vendor_part(f"module_{tag}_housing", station, article, left, BACK - 15.7, base, beside)

    # Prints where the Siemens file has them (its Y above base); the code label and the wiring print below it are a
    # paper strip in the recess of the front (photo 2).
    y = -0.12
    rng = random.Random(index)
    wiring = [(left + x, base + 28.0 + 1.55 * row, left + x + 0.7, base + 28.7 + 1.55 * row) for x in (2.6, 11.0) for row in range(10)]
    wiring += [(left + 4.4, base + z, left + 9.8, base + z + 0.25) for z in (29.0, 33.0, 36.5, 41.0)]
    wiring += [(left + x, base + 30.0 + 5.0 * rng.random(), left + x + 0.25, base + 41.0) for x in (4.4, 9.6)]
    pieces = [
        _print(station, kind, (left + 0.9, y, base + 67.4), 1.6),
        _print(station, grade, (left + 13.9, y, base + 67.4), 1.6, align="RIGHT"),
        _print(station, channels, (left + 0.9, y, base + 64.9), 1.4),
        _print(station, "DIAG", (left + 0.9, y, base + 60.3), 1.2),
        _print(station, article[4:], (left + 7.5, 0.55, base + 5.1), 1.1, align="CENTER"),
        _tiles("patch", station, [(left + 9.6, base + 20.5, left + 14.1, base + 25.0)], y, patch),
        _tiles("versions", station, [(left + 9.6 + 0.6 * row, base + 13.0 - 1.9 * row, left + 13.8, base + 13.6 - 1.9 * row) for row in range(3)], y, "plc_label"),
        _tiles("wiring_print", station, wiring, 0.9, "plc_flap"),
        _tiles("lit_leds", station, [(left + 0.9, base + 8.0, left + 2.0, base + 9.1), (left + 0.9, base + 62.0, left + 2.0, base + 63.1)], y - 0.1, "sensor_green"),
        _boxes("vents", station, [((left + x0, y0, base + 1.6), (left + x1, y1, base + 4.4)) for y0, y1 in MODULE_VENTS for x0, x1 in MODULE_VENT_X], "plc_hole"),
        _boxes("upper_vents", station, [((left + x, y0, base + 69.5), (left + x + 3.2, y0 + 3.4, base + 71.1)) for y0 in MODULE_UPPER_VENTS for x in (1.4, 5.9, 10.4)], "plc_hole"),
        _tiles("label_gaps", station, [(left + 1.0, base + 28.0, left + 1.6, base + 56.0), (left + 12.9, base + 28.0, left + 13.3, base + 56.0)], 0.7, "plc_hole"),
    ]
    pieces += _code(station, left + 1.9, base + 45.4, 10.6, 11.4, seed=100 + index)
    _merge(f"module_{tag}", station, pieces)


def _rail(station: bpy.types.Object) -> None:
    """Mounting rail TH 35-15, as long as the lid (its open end in photo 2 lies over the front edge of the lid)."""
    half, wall, sheet = RAIL_WIDTH / 2, 13.5, RAIL_SHEET
    front, back = RAIL_FACE, RAIL_FACE + RAIL_DEPTH
    side = [(half, front), (half, front + sheet), (wall, front + sheet), (wall, back), (-wall, back), (-wall, front + sheet), (-half, front + sheet), (-half, front)]
    side += [(-wall + sheet, front), (-wall + sheet, back - sheet), (wall - sheet, back - sheet), (wall - sheet, front)]
    start, end = (TO_STATION @ Vector((0.0, y, 0.0)) for y in (layout.CARRIER_LID_Y[1] - 4.0, layout.CARRIER_LID_Y[0]))
    pieces = [_sweep("rail", station, [[(x, y, RAIL_MIDDLE + z) for z, y in side] for x in (start.x, end.x)], "rail_zinc")]
    pieces += _screw("rail_screw", station, (end.x - 7.0, back - sheet, RAIL_MIDDLE), (0.0, -1.0, 0.0), radius=4.5)
    _merge("mounting_rail", station, pieces)


# --- Wires -------------------------------------------------------------------------------------------------------


def _wires(station: bpy.types.Object) -> None:
    """Single wires from the push-in terminals over the lower end of the BaseUnits into the slots of the lid. They leave
    a terminal upright, spread as the terminals are, and come together over the width of the slot; the middle ones end in
    its notch (photo 2)."""
    rng = random.Random(560840)
    slot_height = (TO_STATION @ Vector((sum(SLOT_X) / 2, 0.0, 0.0))).z
    lid = layout.PLC_FRONT_Z - LID_TOP
    for number, (modules, slot) in enumerate(BUNDLES, start=1):
        (y_low, y_high), notch_y = SLOTS[slot]
        ends = [(TO_STATION @ Vector((0.0, y, 0.0))).x for y in (y_high - 1.5, y_low + 1.5, notch_y)]
        first, last = CPU_WIDTH + modules[0] * MODULE_WIDTH, CPU_WIDTH + (modules[-1] + 1) * MODULE_WIDTH
        wires = []
        for index in modules:
            count = MODULES[index][5]
            for terminal in (*range(count - 2), 16, 17):
                row, column = divmod(terminal, 2)
                start = _terminal(index, row, column)
                # At the slot a module keeps its order: L+/M on the left, the top row on the right.
                order = CPU_WIDTH + (index + 0.12 + 0.42 * column + 0.045 * (8 - row)) * MODULE_WIDTH
                end_x = ends[0] + (order - first) / (last - first) * (ends[1] - ends[0]) + rng.uniform(-0.6, 0.6)
                end_z = slot_height + rng.uniform(-1.6, 1.6)
                if abs(end_x - ends[2]) < 2.2:
                    end_x, end_z = ends[2] + rng.uniform(-1.2, 1.2), slot_height - rng.uniform(2.0, 6.0)
                # A wire from a higher row lies over those of the lower rows.
                height = 4.5 + 0.7 * (8 - row) + rng.uniform(-0.8, 0.8)
                over_z = -1.0 + 0.35 * (8 - row)
                hang = Vector((end_x, lid - 14.0, end_z + 0.3 * (8 - row) + 0.6))
                rise = Vector((start.x, start.y - 0.75 * height, start.z - 0.8))
                crest = Vector((start.x + 0.12 * (end_x - start.x), start.y - height, start.z - 0.18 * (start.z - over_z) - 2.0))
                edge = Vector((start.x + 0.62 * (end_x - start.x), start.y - 0.35 * height + 2.0, over_z))
                wires.append(kit.tube("wire", station, [start + Vector((0.0, 1.0, 0.0)), rise, crest, edge, hang, (end_x, lid + 3.0, end_z)], WIRE_RADIUS, ROW_COLOURS[row], sides=5, step=5.5))
        _merge(f"wires_bundle_{number}", station, wires)
    # Supply of the CPU: two red and two blue wires from its plug (Siemens part, x 4 to 14) into the small slot.
    notch = (TO_STATION @ Vector((0.0, SLOTS[0][1], 0.0))).x
    supply = []
    for index, colour in enumerate(("wire_red", "plc_wire_blue", "wire_red", "plc_wire_blue")):
        x, end = 7.0 + 4.6 * (index % 2), notch + 1.7 * (index - 1.5)
        points = [(x, 41.0, 18.5), (x + 0.5, 32.0 - index, 21.0), (x + 7.0, 33.0, 15.0), (22.0 + 1.5 * index, 44.0, 2.0), (0.4 * x + 0.6 * end, 60.0, -3.0), (end, lid - 5.0, slot_height + 1.5), (end, lid + 3.0, slot_height - 1.0)]
        supply.append(kit.tube("supply_wire", station, points, WIRE_RADIUS + 0.1, colour, sides=6, step=5.0))
    _merge("wires_cpu_supply", station, supply)


# --- Carrier -----------------------------------------------------------------------------------------------------


def _lid_outline() -> list[tuple[float, float]]:
    """Outline of the lid, counter-clockwise. The wire slots open through their notches into the cut-out of the outer
    edge, so they are part of the outline."""
    (x0, x1), (y0, y1) = layout.CARRIER_LID_X, layout.CARRIER_LID_Y
    outer, inner = SLOT_X
    outline = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, CUT_Y[1]), (CUT_BACK_X, CUT_Y[1])]
    for (low, high), notch in SLOTS:
        # The first notch lies at the end of its slot, the others in the middle of theirs.
        sides = min(notch + SLOT_NOTCH / 2, high), max(notch - SLOT_NOTCH / 2, low)
        around = [(CUT_BACK_X, sides[0]), (outer, sides[0]), (outer, high), (inner, high), (inner, low), (outer, low), (outer, sides[1]), (CUT_BACK_X, sides[1])]
        # A notch at the very end of its slot leaves no corner there.
        outline += [point for place, point in enumerate(around) if point not in around[:place]]
    return [*outline, (CUT_BACK_X, CUT_Y[0]), (x0, CUT_Y[0])]


def _carrier(plc: bpy.types.Object) -> None:
    carrier = kit.group("carrier", plc, FROM_PHOTOS + "; holds the PLC connection board (occupancy plans p20)")
    (x0, x1), (y0, y1) = layout.CARRIER_LID_X, layout.CARRIER_LID_Y
    floor = layout.CONTROL_PLATE_TOP
    outer = x0 + OVERHANG
    kit.box("walls", carrier, (outer, y0 + OVERHANG, floor), (x1 - OVERHANG, y1 - OVERHANG, LID_BOTTOM), "black_plate")
    _plate("lid", carrier, _lid_outline(), (), LID_BOTTOM, LID_TOP)
    kit.box("strip", carrier, (outer, CUT_Y[0] + 0.4, LID_BOTTOM), (CUT_BACK_X - 0.4, CUT_Y[1] - 0.4, LID_TOP - STRIP_DROP), "black_plate", bevel=0.4)
    screws = [piece for x, y in LID_SCREWS for piece in _screw("lid_screw", carrier, (x, y, LID_TOP))]
    screws += [piece for y, z in WALL_SCREWS for piece in _screw("wall_screw", carrier, (outer, y, z), (-1.0, 0.0, 0.0))]
    _merge("carrier_screws", carrier, screws)


def _handle(plc: bpy.types.Object) -> None:
    (x0, x1), (y0, y1), foot = HANDLE_X, HANDLE_Y, layout.CONTROL_PLATE_TOP
    # Section as (x, distance inwards from the outside of the bow): two rims and the groove between them.
    rim, groove = 2.6, 6.0
    section = [(x0, 0.6), (x0 + 0.6, 0.0), (x0 + rim, 0.0), (x0 + rim, groove), (x1 - rim, groove), (x1 - rim, 0.0), (x1 - 0.6, 0.0), (x1, 0.6), (x1, HANDLE_BAR - 3.0), (x1 - 3.0, HANDLE_BAR), (x0 + 3.0, HANDLE_BAR), (x0, HANDLE_BAR - 3.0)]
    # Path as (middle of the bend or foot, direction outwards).
    path = [((y0, foot), 180.0)]
    for middle_y, start in ((y0 + HANDLE_CORNER, 180.0), (y1 - HANDLE_CORNER, 90.0)):
        path += [((middle_y, HANDLE_TOP - HANDLE_CORNER), start - 11.25 * step) for step in range(9)]
    path.append(((y1, foot), 0.0))
    rings = []
    for (y, z), angle in path:
        out_y, out_z = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        radius = 0.0 if z == foot else HANDLE_CORNER
        rings.append([(x, y + (radius - inwards) * out_y, z + (radius - inwards) * out_z) for x, inwards in section])
    pieces = [_sweep("bow", plc, rings, "ft_black")]
    middle = (x0 + x1) / 2
    for y in (y0 + 3.4, y1 - 3.4):
        pieces.append(kit.box("handle_foot", plc, (x0, y - 3.4, foot), (x1, y + 3.4, foot + 5.0), "ft_black"))
        pieces += _screw("handle_screw", plc, (middle, y, foot + 5.0), radius=2.8)
    _merge("handle", plc, pieces)


# --- Cover of the connection board -------------------------------------------------------------------------------


def _connection_board(plc: bpy.types.Object) -> None:
    cover = kit.group("connection_board", plc, FROM_PHOTOS + "; board layout from occupancy plans p20")
    (x0, x1), (y0, y1) = layout.COVER_X, layout.COVER_Y
    floor = layout.CONTROL_PLATE_TOP
    header_y0, header_y1 = layout.RIBBON_SLOT_Y
    outline = [(x0, y0), (x1, y0), (x1, y1), (POWER_X[1], y1), (POWER_X[1], POWER_NOTCH_Y), (POWER_X[0], POWER_NOTCH_Y), (POWER_X[0], y1), (x0, y1)]
    openings = [_rectangle((x - 5.2, header_y0 - 0.8), (x + 5.2, header_y1 + 0.8)) for x, _, _ in layout.RIBBON_SLOT.values()]
    _plate("cover", cover, outline, [_rectangle(*FUSE_WINDOW), _rectangle(*SIGNAL_WINDOW), *openings], floor, COVER_TOP)

    seen = ((x0 + 25.0, header_y0 - 1.0), (x1 - 8.0, 312.0))
    pieces = [kit.box("board", cover, (*seen[0], floor), (*seen[1], BOARD_TOP), "circuit_board")]
    pieces += [piece for x, y in COVER_SCREWS for piece in _screw("cover_screw", cover, (x, y, COVER_TOP), radius=3.0)]
    # Six fuses that look like push buttons, each with its LED and its name.
    fuses, buttons = [], []
    for name, (x, y) in zip(FUSE_NAMES, FUSES):
        fuses.append(((x - 3.0, y - 3.0, BOARD_TOP), (x + 3.0, y + 3.0, BOARD_TOP + 3.4)))
        buttons.append(kit.cylinder("fuse_button", cover, (x, y, BOARD_TOP + 3.4), (x, y, BOARD_TOP + 5.2), 1.7, "terminal", segments=12))
        pieces.append(_print(cover, f"{name}-Fuse", (x - 0.5, y - 5.0, BOARD_TOP + 0.05), 1.7, (0.0, 0.0, -90.0)))
    pieces += buttons
    pieces.append(_boxes("fuse_leds", cover, [((x - 1.6, FUSE_LED_Y - 0.9, BOARD_TOP), (x + 1.6, FUSE_LED_Y + 0.9, BOARD_TOP + 2.0)) for x, _ in FUSES], "led_green"))
    pieces.append(_boxes("signal_leds", cover, [((x - 1.0, y - 0.8, BOARD_TOP), (x + 1.0, y + 0.8, BOARD_TOP + 1.2)) for x, y in SIGNAL_LEDS], "terminal"))
    for body, (x, y) in zip(("LED1", "LED2"), SIGNAL_LEDS):
        pieces.append(_print(cover, body, (x, y - 4.0, BOARD_TOP + 0.05), 1.9, (0.0, 0.0, -90.0)))
    for x, y in SIGNAL_SWITCHES:
        fuses.append(((x - 3.0, y - 3.0, BOARD_TOP), (x + 3.0, y + 3.0, BOARD_TOP + 3.4)))
        pieces.append(kit.cylinder("switch_button", cover, (x, y, BOARD_TOP + 3.4), (x, y, BOARD_TOP + 5.0), 1.7, "terminal", segments=12))
    pieces.append(_boxes("switches", cover, fuses, "chip"))
    rng = random.Random(20)
    solder = [((x - rng.uniform(3.6, 4.4), y + rng.uniform(4.0, 5.5), BOARD_TOP), (x - 3.0, y + 6.2, BOARD_TOP + 0.5)) for x, y in FUSES]
    solder += [((x - 1.0, y + rng.choice((-3.9, 3.1)), BOARD_TOP), (x + 1.0, y + 3.9, BOARD_TOP + 0.4)) for x, y in FUSES[:3]]
    pieces.append(_boxes("solder", cover, solder, "solder_pad"))
    _merge("board_and_fuses", cover, pieces)

    # A box header with its plug for each grey cable; the cable itself is drawn by cables.py from layout.RIBBON_SLOT.
    # The plug has a strap over the cable, which comes round it from the outer side (knobloch/sps-01).
    boxes_, rolls = [], []
    for x, y, top in layout.RIBBON_SLOT.values():
        boxes_ += [
            ((x - 4.6, header_y0, BOARD_TOP), (x - 3.4, header_y1, BOARD_TOP + 9.6)),
            ((x + 3.4, header_y0, BOARD_TOP), (x + 4.6, header_y1, BOARD_TOP + 9.6)),
            ((x - 4.6, header_y0, BOARD_TOP), (x + 4.6, header_y0 + 1.5, BOARD_TOP + 9.6)),
            ((x - 4.6, header_y1 - 1.5, BOARD_TOP), (x + 4.6, header_y1, BOARD_TOP + 9.6)),
            # 47.75 x 7.5 mm (TE 1658622-8, a ribbon socket of this kind).
            ((x - 3.0, y - 23.5, BOARD_TOP + 2.0), (x + 3.0, y + 23.5, top - 3.4)),
            ((x + 0.4, y - 23.5, top - 3.4), (x + 3.0, y + 23.5, top - 0.6)),
        ]
        rolls.append(kit.ribbon("cable_roll", cover, [(x - 2.4, y, top - 6.5), (x - 3.8, y, top - 4.6), (x - 3.2, y, top - 1.8), (x - 0.6, y, top - 0.9), (x + 0.2, y, top - 1.2)], 43.2, "ribbon_flat", normals=[(-1.0, 0.0, 0.0), (-1.0, 0.0, 0.2), (-0.7, 0.0, 0.7), (0.0, 0.0, 1.0), (0.0, 0.0, 1.0)], thickness=0.9, step=1.5))
    _merge("ribbon_headers", cover, [_boxes("headers", cover, boxes_, "connector"), *rolls])
    _power(cover)


def _power(cover: bpy.types.Object) -> None:
    """24 V input: the pins of the board header, the milky plug lying in the cut-out, its boot, and the cable that
    goes over the frame of the case (photos 1 and 2)."""
    x0, x1 = POWER_X[0] + 0.8, POWER_X[1] - 0.8
    middle, low = (x0 + x1) / 2, layout.CONTROL_PLATE_TOP + 0.8
    pins = [((middle + 5.0 * side - 0.6, 289.0, low + 1.5 + 5.0 * level), (middle + 5.0 * side + 0.6, 296.0, low + 2.6 + 5.0 * level)) for side in (-1, 0, 1) for level in range(2)]
    pieces = [
        _boxes("power_pins", cover, pins, "brass"),
        kit.box("power_plug", cover, (x0, 294.0, low), (x1, 319.0, low + 11.0), "wire_white", bevel=0.8),
        kit.box("power_latch", cover, (middle - 3.0, 298.0, low + 11.0), (middle + 3.0, 313.0, low + 12.4), "wire_white"),
        kit.box("power_boot", cover, (x0 - 1.5, 317.0, low - 0.3), (x1 + 1.5, 345.0, low + 12.5), "connector", bevel=2.0),
    ]
    # Photo 1 shows the ferrite over the back frame, 75 mm to the outside; the cable goes on to the power supply.
    ferrite = (Vector((-655.0, 411.0, 77.0)), Vector((-625.0, 415.0, 79.0)))
    path = [(middle, 343.0, low + 6.0), (middle - 1.0, 362.0, low + 9.0), (-575.0, 390.0, 86.0), (-600.0, 410.0, 83.0), ferrite[1], ferrite[0], (-690.0, 398.0, 70.0), (-730.0, 380.0, 48.0), (-775.0, 366.0, 40.0)]
    pieces.append(kit.tube("power_cable", cover, path, 2.4, "wire_black"))
    pieces.append(kit.cylinder("power_ferrite", cover, *ferrite, 7.5, "connector", segments=16))
    _merge("power_input", cover, pieces)


# --- Network cables ----------------------------------------------------------------------------------------------


def _patch_plug(parent: bpy.types.Object, tip: Point, inwards: Point, flat: Point) -> list[bpy.types.Object]:
    """RJ45 plug with a ribbed boot; tip is in the socket, inwards the way it was pushed in, flat across the plug."""
    into, across = Vector(inwards).normalized(), Vector(flat).normalized()
    other = into.cross(across)

    def block(name: str, start: float, end: float, half_width: float, half_height: float) -> bpy.types.Object:
        corners = [Vector(tip) - at * into + side * half_width * across + up * half_height * other for at in (start, end) for side in (-1, 1) for up in (-1, 1)]
        low = [min(corner[axis] for corner in corners) for axis in range(3)]
        return kit.box(name, parent, low, [max(corner[axis] for corner in corners) for axis in range(3)], "router_white", bevel=0.8)

    ribs = [block("boot_rib", 17.0 + 3.4 * rib, 19.0 + 3.4 * rib, 5.4 - 0.5 * rib, 4.8 - 0.35 * rib) for rib in range(4)]
    return [block("plug", 0.0, 16.0, 5.9, 4.2), kit.cylinder("boot", parent, Vector(tip) - 15.0 * into, Vector(tip) - 32.0 * into, 4.6, "router_white", segments=12, end_radius=PATCH_RADIUS + 0.3), *ribs]


def _patch_cables(plc: bpy.types.Object) -> None:
    """Three white cables: from both ports of the BusAdapter and from port P3 of the CPU, in two loops to a tie, then one
    to the Raspberry Pi and two through the clip on the warehouse to the router. All points that carry no other note
    are matched between photos 1 and 2 along the epipolar lines (gap below 0.1 except at the tie)."""

    def port(x: float, y: float, z: float) -> Vector:
        return STATION @ Vector((x, y, z))

    # Sockets of the Siemens files: the BusAdapter opens towards the terminals, P3 to the front.
    port_x = BUS_ADAPTER_X + 8.5
    upper, lower, p3 = port(port_x, 16.0, 49.5), port(port_x, 35.2, 49.5), port(10.0, 39.0, 101.5)
    down, front = Vector((1.0, 0.0, 0.0)), Vector((0.0, 0.0, -1.0))
    pieces = []
    for tip, into in ((upper, down), (lower, down), (p3, front)):
        pieces += _patch_plug(plc, tip, into, (0.0, 1.0, 0.0))

    tie = Vector(TIE)
    # Behind the CPU, to the clip on the encoder motor of the warehouse.
    along = [(-560.0, 228.0, 138.0), (-520.0, 229.0, 130.0), (-483.0, 227.0, 127.0), (-440.0, 224.0, 119.0), (-400.0, 208.0, 124.0), (-365.0, 196.0, 129.0)]
    router = [Vector(point) + Vector((0.0, 2.0, 1.0)) for point in along] + [(-325.0, 195.0, 135.0), Vector(layout.ROUTER_LAN_CABLE) + Vector((-16.0, 1.0, 0.0)), layout.ROUTER_LAN_CABLE]
    # Photo 2 loses the third cable behind the router, where it bends down; its end is not known.
    spare = [Vector(point) + Vector((0.0, -4.5, -1.5)) for point in along] + [(-325.0, 186.0, 131.0), (-292.0, 188.0, 124.0), (-281.0, 202.0, 104.0), (-284.0, 214.0, 80.0), (-296.0, 226.0, layout.STATION_PLATE_TOP + PATCH_RADIUS)]
    pi = [(-560.0, 233.0, 122.0), (-505.0, 243.0, 98.0), (-460.0, 250.0, 88.0), (-430.0, 256.0, 82.0), (-421.0, 276.0, 83.0), (-425.0, 292.0, 85.0), layout.PI_LAN_CABLE]
    loops = (
        (upper, [upper - 31.0 * down, (-598.0, 158.0, 180.0), (-617.0, 170.0, 185.0), (-624.0, 194.0, 180.0), (-611.0, 214.0, 166.0), tie + Vector((-1.5, 0.0, 3.0))], router),
        (lower, [lower - 31.0 * down, (-600.0, 160.0, 160.0), (-622.0, 180.0, 158.0), (-620.0, 206.0, 153.0), tie + Vector((-2.0, 2.0, -3.0))], pi),
        (p3, [p3 - 31.0 * front, (-506.0, 175.0, 201.0), (-525.0, 175.0, 212.0), (-553.0, 176.0, 226.0), (-574.0, 188.0, 221.0), (-592.0, 197.0, 213.0), (-605.0, 206.0, 198.0), (-608.0, 217.0, 173.0), tie + Vector((3.0, 2.0, 0.0))], spare),
    )
    for _, loop, onwards in loops:
        pieces.append(kit.tube("patch_cable", plc, [*loop, *onwards], PATCH_RADIUS, "wire_white", step=6.0))
    pieces.append(kit.cylinder("cable_tie", plc, tie - Vector((1.0, 0.3, -1.6)), tie + Vector((1.0, 0.3, -1.6)), 7.2, "connector", segments=12))
    _merge("patch_cables", plc, pieces)


def build(factory: bpy.types.Object) -> None:
    plc = kit.group("PLC", factory, FROM_DATA_SHEET + "; slot order from the fischertechnik module list")
    plc["modules"] = "CPU 1512SP F-1 PN with BusAdapter 2xRJ45, " + ", ".join(f"{kind} {channels} {grade}" for kind, channels, grade, *_ in MODULES) + ", server module"
    station = kit.group("ET200SP", plc, FROM_DATA_SHEET)
    station.matrix_basis = Matrix.Translation(STATION.translation * MM) @ STATION.to_3x3().to_4x4()
    _cpu(station)
    for index in range(len(MODULES)):
        _module(station, index)
    _vendor_part("server_module", station, VENDOR_SERVER, STATION_LENGTH - SERVER_MODULE_WIDTH, BACK, 0.0)
    _rail(station)
    _wires(station)
    _carrier(plc)
    _handle(plc)
    _connection_board(plc)
    _patch_cables(plc)
    bpy.context.view_layer.update()


# cables.py still reads this name.
RIBBON_OUTLETS = layout.RIBBON_SLOT
