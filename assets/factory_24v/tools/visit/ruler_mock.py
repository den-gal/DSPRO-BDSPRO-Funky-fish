"""Mock of the ruler measurements: the model, a table, steel rulers where they are read. The numbers come from the
model and from layout.py, so a new render shows what the model has then. Writes the renders and
the pixel positions of the measurement ends (points.json) for ruler_annotate.py.
blender -b -P ruler_mock.py -- MODEL.glb OUT_DIR"""
import json
import math
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import layout

model, out = sys.argv[sys.argv.index("--") + 1 :]
MM = 0.001; UNDER = layout.CASE_UNDERSIDE
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=model)
scene = bpy.context.scene
def W(x, y, z): return Vector((x * MM, y * MM, (z - UNDER) * MM))
def flat(name, colour, rough=0.6, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    s = m.node_tree.nodes["Principled BSDF"]; s.inputs["Base Color"].default_value = (*colour, 1)
    s.inputs["Roughness"].default_value = rough; s.inputs["Metallic"].default_value = metal
    return m
steel = flat("steel", (0.78, 0.78, 0.76), 0.35, 0.9); ink = flat("ink", (0.02, 0.02, 0.02)); wood = flat("wood", (0.45, 0.33, 0.22))
red = flat("mark", (0.9, 0.05, 0.05))
bpy.ops.mesh.primitive_plane_add(size=1, location=W(-105, 3, 36.5)); bpy.context.active_object.scale = (2.2, 1.6, 1); bpy.context.active_object.data.materials.append(wood)

def boxes(name, items, mat, frame):
    """One mesh of axis-aligned boxes (x0, x1, y0, y1, z0, z1 in mm, ruler frame), placed with frame."""
    v, f = [], []
    for x0, x1, y0, y1, z0, z1 in items:
        n = len(v)
        v += [(x * MM, y * MM, z * MM) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
        f += [tuple(n + i for i in q) for q in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5))]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.materials.append(mat)
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o); o.matrix_world = frame; return o

def ruler(name, origin, along, face, length, width, mark=None):
    """Steel ruler: zero at origin, length along `along`, graduated face towards `face` (unit vectors)."""
    X = Vector(along); Z = Vector(face); Y = Z.cross(X)
    frame = Matrix(((X.x, Y.x, Z.x, 0), (X.y, Y.y, Z.y, 0), (X.z, Y.z, Z.z, 0), (0, 0, 0, 1)))
    frame.translation = W(*origin)
    boxes(name, [(0, length, 0, width, 0, 1.0)], steel, frame)
    ticks = []
    for t in range(0, int(length) + 1, 5):
        h = width * (0.75 if t % 100 == 0 else 0.55 if t % 50 == 0 else 0.4 if t % 10 == 0 else 0.22)
        ticks.append((t - 0.3, t + 0.3, 0, h, 1.0, 1.15))
    boxes(name + "_ticks", ticks, ink, frame)
    if mark is not None: boxes(name + "_mark", [(mark - 0.6, mark + 0.6, -3, width + 3, 1.0, 1.4)], red, frame)

TOP = 67.0   # top of the case frame
BOARD = layout.BOARD_TOP
world = bpy.data.worlds.new("w"); world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1); world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55
scene.world = world
bpy.ops.object.light_add(type="AREA", location=(-0.1, 0, 2.2)); bpy.context.active_object.data.energy = 90; bpy.context.active_object.data.size = 2.5
scene.render.engine = "CYCLES"; scene.cycles.samples = 40; scene.cycles.use_denoising = True
scene.view_settings.view_transform = "Standard"

def edges(name):
    """Box of a node with all below it, factory mm: x0, x1, y0, y1, top."""
    root = bpy.data.objects[name]
    corners = [o.matrix_world @ Vector(c) for o in (root, *root.children_recursive) if o.type == "MESH" for c in o.bound_box]
    mm = [[round(c[axis] / MM, 1) for c in corners] for axis in range(3)]
    return min(mm[0]), max(mm[0]), min(mm[1]), max(mm[1]), round(max(mm[2]) + UNDER, 1)


def surface(x, y):
    """Height of what lies highest at a place, factory mm."""
    hit, at, *_ = scene.ray_cast(bpy.context.evaluated_depsgraph_get(), W(x, y, 900), Vector((0, 0, -1)))
    assert hit, (x, y)
    return round(at.z / MM + UNDER, 1)


PLATES = {"HBW": "HBWBasePlates", "VGR": "VGRBasePlate", "DPS": "DPSBasePlate", "FSC": "MPOBasePlateFSC", "OVEN": "MPOBasePlateOven", "SLD": "SLDBasePlate"}
B = {name: edges(node)[:4] for name, node in PLATES.items()}
B["board"] = (*layout.BOARD_X, *layout.BOARD_Y)
B["control"] = (*layout.CONTROL_PLATE_X, *layout.CONTROL_PLATE_Y)
B["box"] = (*layout.CARRIER_LID_X, *layout.CARRIER_LID_Y)
B["case"] = edges("case")[:4]


def between(name, kind, first, second, at):
    """A gap from the far edge of one plate to the near edge of the next; the board is read from its own edge."""
    low, high = (0, 1) if kind == "x" else (2, 3)
    a = B[first][low if first == "board" else high]
    b = B[second][high if second == "board" else low]
    ends = ((a, at, 71), (b, at, 71)) if kind == "x" else ((at, a, 71), (at, b, 71))
    return {"id": name, "p0": ends[0], "p1": ends[1], "kind": kind}


def height(name, z):
    return {"id": name, "p0": (462, -200, BOARD), "p1": (462, -200, z), "kind": "h"}


def outside(name, kind, box, off, z):
    x0, x1, y0, y1 = B[box]
    return {"id": name, "p0": (x0, y0, z), "p1": (x1, y0, z) if off[0] == 0 else (x0, y1, z), "kind": kind, "off": off}


M = [
    outside("C1", "case", "case", (0, -50), TOP), outside("C2", "case", "case", (-50, 0), TOP),
    outside("B1", "board", "board", (0, -95), BOARD), outside("B2", "board", "board", (-95, 0), BOARD),
    between("X1", "x", "control", "HBW", -30), between("X2", "x", "HBW", "OVEN", 262), between("X3", "x", "HBW", "VGR", -100),
    between("X4", "x", "HBW", "DPS", -250), between("X5", "x", "OVEN", "FSC", 200), between("X6", "x", "VGR", "SLD", -100),
    between("X7", "x", "DPS", "SLD", -280), between("X8", "x", "FSC", "board", 200), between("X9", "x", "SLD", "board", -100),
    between("X10", "x", "board", "control", -200),
    between("Y1", "y", "board", "HBW", -300), between("Y2", "y", "HBW", "board", -240), between("Y3", "y", "board", "DPS", 60),
    between("Y4", "y", "DPS", "VGR", 100), between("Y5", "y", "VGR", "OVEN", 100), between("Y6", "y", "OVEN", "board", 60),
    between("Y7", "y", "board", "SLD", 320), between("Y8", "y", "SLD", "FSC", 300), between("Y9", "y", "FSC", "board", 290),
    between("Y10", "y", "board", "control", -550), between("Y11", "y", "control", "board", -570),
    {"id": "P1", "p0": (B["box"][0], -100, 117), "p1": (B["box"][1], -100, 117), "kind": "box"},
    {"id": "P2", "p0": (-612, B["box"][2], 117), "p1": (-612, B["box"][3], 117), "kind": "box"},
    height("H1", edges("SLDBasePlate")[4]), height("H2", surface(346, -130)),  # the belt of the sorting line, where nothing is above it
]
SIZE = {m["id"]: math.dist(m["p0"], m["p1"]) for m in M}

# 1 m ruler on the frame along the front long side, zero at the outer left corner; a second length follows from the mark at 1000.
x0, x1, y0, y1 = B["case"]
ruler("case_len_a", (x0, y0, TOP), (1, 0, 0), (0, 0, 1), 1000, 25, mark=1000)
ruler("case_len_b", (x0 + 1000, y0, TOP), (1, 0, 0), (0, 0, 1), 300, 25, mark=SIZE["C1"] - 1000)
ruler("case_wid", (x0, y0, TOP + 1.2), (0, 1, 0), (0, 0, 1), 1000, -25, mark=SIZE["C2"])
# 300 mm ruler on the board, zero against the inner front wall of the tray, read at the plate edge (Y1)
ruler("gap_y1", (-300, B["board"][2], BOARD), (0, 1, 0), (0, 0, 1), 300, -25, mark=SIZE["Y1"])
# 300 mm ruler standing on the board beside the sorting line
ruler("height", (462, -200, BOARD), (0, 0, 1), (1, 0, 0), 300, 25, mark=SIZE["H2"])

points = {"boxes": B, "measure": M, "views": {}}
def shoot(name, cam, w, h):
    scene.camera = cam; scene.render.resolution_x = w; scene.render.resolution_y = h
    bpy.context.view_layer.update()
    px = lambda p: [round(c, 1) for c in ((lambda v: (v.x * w, (1 - v.y) * h))(world_to_camera_view(scene, cam, W(*p))))]
    points["views"][name] = {m["id"]: [px(m["p0"]), px(m["p1"])] for m in M}
    points["views"][name]["_boxes"] = {k: [px((b[0], b[2], 71)), px((b[1], b[2], 71)), px((b[1], b[3], 71)), px((b[0], b[3], 71))] for k, b in B.items()}
    scene.render.filepath = f"{out}/{name}.png"; bpy.ops.render.render(write_still=True)
def camera(name):
    d = bpy.data.cameras.new(name); o = bpy.data.objects.new(name, d); scene.collection.objects.link(o); return o
def look(cam, eye, target): cam.location = W(*eye); cam.rotation_euler = (W(*target) - W(*eye)).to_track_quat("-Z", "Y").to_euler()
top = camera("top"); top.data.type = "ORTHO"; top.data.ortho_scale = 1.42; top.location = (-0.125, -0.015, 3.0)
shoot("top", top, 2000, 1440)
c = camera("case"); c.data.lens = 46; look(c, (-1500, -1500, 1100), (-90, -60, 60)); shoot("case", c, 1800, 1200)
c = camera("gap"); c.data.lens = 45; look(c, (-560, -760, 420), (-300, -310, 66)); shoot("gap", c, 1600, 1200)
c = camera("height"); c.data.lens = 50; look(c, (1150, -520, 190), (440, -180, 100)); shoot("height", c, 1600, 1200)
json.dump(points, open(f"{out}/points.json", "w"), indent=1)
