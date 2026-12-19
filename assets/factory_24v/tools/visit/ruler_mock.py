"""Mock of the ruler measurements: the model, a table, steel rulers where they are read. Writes the renders and
the pixel positions of the measurement ends (points.json) for ruler_annotate.py.
blender -b -P ruler_mock.py -- MODEL.glb OUT_DIR"""
import json, math, sys
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector
model, out = sys.argv[sys.argv.index("--") + 1 :]
MM = 0.001; UNDER = 37.0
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
BOARD = 63.0
# 1 m ruler on the frame along the front long side, zero at the outer left corner; a second length follows from the mark at 1000.
ruler("case_len_a", (-700, -392, TOP), (1, 0, 0), (0, 0, 1), 1000, 25, mark=1000)
ruler("case_len_b", (300, -392, TOP), (1, 0, 0), (0, 0, 1), 300, 25, mark=190)
ruler("case_wid", (-700, -392, TOP + 1.2), (0, 1, 0), (0, 0, 1), 1000, -25, mark=790)
# 300 mm ruler on the board, zero against the inner front wall of the tray, read at the plate edge (Y1)
ruler("gap_y1", (-300, -367, BOARD), (0, 1, 0), (0, 0, 1), 300, -25, mark=102.8)
ruler("gap_x3", (-131.8 - 60, 262, 70.6), (1, 0, 0), (0, 0, 1), 300, 25)
# 300 mm ruler standing on the board beside the sorting line
ruler("height", (462, -200, BOARD), (0, 0, 1), (1, 0, 0), 300, 25, mark=51.5)

world = bpy.data.worlds.new("w"); world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1); world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55
scene.world = world
bpy.ops.object.light_add(type="AREA", location=(-0.1, 0, 2.2)); bpy.context.active_object.data.energy = 90; bpy.context.active_object.data.size = 2.5
scene.render.engine = "CYCLES"; scene.cycles.samples = 40; scene.cycles.use_denoising = True
scene.view_settings.view_transform = "Standard"

B = dict(HBW=(-390.8, -131.8, -264.2, 312.6), VGR=(-32.3, 154.7, -202.9, 56.1), DPS=(-58.8, 181.2, -343.4, -223.4),
         FSC=(192.7, 379.7, 97.1, 356.1), OVEN=(-32.3, 154.7, 97.1, 356.1), SLD=(194.2, 453.2, -309.4, 72.6),
         board=(-675, 465, -367, 373), front=(-669, -400, -278, -120), plc=(-669, -480, -126, 340), case=(-700, 490, -392, 398))
def gx(i, a, b, y): return dict(id=i, p0=(a, y, 71), p1=(b, y, 71), kind="x")
def gy(i, a, b, x): return dict(id=i, p0=(x, a, 71), p1=(x, b, 71), kind="y")
M = [
    dict(id="C1", p0=(-700, -392, TOP), p1=(490, -392, TOP), kind="case", off=(0, -50)),
    dict(id="C2", p0=(-700, -392, TOP), p1=(-700, 398, TOP), kind="case", off=(-50, 0)),
    dict(id="B1", p0=(-675, -367, BOARD), p1=(465, -367, BOARD), kind="board", off=(0, -95)),
    dict(id="B2", p0=(-675, -367, BOARD), p1=(-675, 373, BOARD), kind="board", off=(-95, 0)),
    gx("X1", -480, -390.8, 200), gx("X2", -400, -390.8, -200), gx("X3", -131.8, -32.3, 262), gx("X4", -131.8, -32.3, -100),
    gx("X5", -131.8, -58.8, -250), gx("X6", 154.7, 192.7, 200), gx("X7", 154.7, 194.2, -100), gx("X8", 181.2, 194.2, -280),
    gx("X9", 379.7, 465, 200), gx("X10", 453.2, 465, -100), gx("X11", -675, -669, 100),
    gy("Y1", -367, -264.2, -300), gy("Y2", 312.6, 373, -300), gy("Y3", -367, -343.4, 60), gy("Y4", -223.4, -202.9, 100),
    gy("Y5", 56.1, 97.1, 100), gy("Y6", 356.1, 373, 60), gy("Y7", -367, -309.4, 320), gy("Y8", 72.6, 97.1, 300),
    gy("Y9", 356.1, 373, 290), gy("Y10", -367, -278, -550), gy("Y11", 340, 373, -570),
    dict(id="H1", p0=(462, -200, BOARD), p1=(462, -200, 70.6), kind="h", note="plate top"),
    dict(id="H2", p0=(462, -200, BOARD), p1=(462, -200, 114.5), kind="h", note="belt top"),
    dict(id="H3", p0=(-190, -160, BOARD), p1=(-190, -160, 220.1), kind="h", note="warehouse conveyor frame top"),
    dict(id="H4", p0=(-240, 150, BOARD), p1=(-240, 150, 283.9), kind="h", note="rack top"),
]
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
