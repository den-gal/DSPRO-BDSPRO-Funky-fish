"""Mock of the AprilTag layout: the model, a table, the tags of layout.json. Renders top, oblique, and the view of the pan-tilt camera.
Run in the folder that holds layout.json and the tag_ID.png files.
blender -b -P tags_mock.py -- MODEL.glb OUT_DIR"""
import json, math, sys
import bpy
from mathutils import Matrix, Vector
model, out = sys.argv[sys.argv.index("--") + 1 :]
MM = 0.001; UNDER = 37.0
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=model)
scene = bpy.context.scene
def flat(name, colour, rough=0.6):
    m = bpy.data.materials.new(name); m.use_nodes = True
    s = m.node_tree.nodes["Principled BSDF"]; s.inputs["Base Color"].default_value = (*colour, 1); s.inputs["Roughness"].default_value = rough
    return m
def plane(name, cx, cy, z, sx, sy, mat):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(cx * MM, cy * MM, (z - UNDER) * MM)); o = bpy.context.active_object
    o.name = name; o.scale = (sx * MM, sy * MM, 1); o.data.materials.append(mat); return o
wood = flat("wood", (0.72, 0.56, 0.38))
plane("table", -105, 3, 36.5, 1480, 1000, wood)       # the table of the video: little room around the case
plane("table2", -105, 3 + 500 + 6 + 330, 36.5, 1480, 660, wood)  # the table beside it, on the +Y side
paper = flat("paper", (0.93, 0.93, 0.91))
layout = json.load(open("layout.json"))
for t in layout["tags"]:
    m = bpy.data.materials.new(f"tag{t['id']}"); m.use_nodes = True
    tex = m.node_tree.nodes.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(f"//tag_{t['id']}.png".replace("//", bpy.path.abspath("//") or "./")); tex.interpolation = "Closest"
    m.node_tree.links.new(tex.outputs["Color"], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    side = t["size"] * 10 / 8  # the black square is 8 of 10 cells
    lift = 0.6 if t["size"] == 60 else 1.5  # paper, or card on putty
    plane(f"tag_{t['id']}", t["x"], t["y"], t["z"] + lift, side, side, m)
    if t["size"] == 60: plane(f"paper_{t['id']}", t["x"], t["y"], t["z"] + 0.3, 95, 95, paper)
world = bpy.data.worlds.new("w"); world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1); world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55
scene.world = world
bpy.ops.object.light_add(type="AREA", location=(-0.1, 0, 2.2)); bpy.context.active_object.data.energy = 90; bpy.context.active_object.data.size = 2.5
scene.render.engine = "CYCLES"; scene.cycles.samples = 40; scene.cycles.use_denoising = True
scene.view_settings.view_transform = "Standard"
def shoot(name, cam, w, h):
    scene.camera = cam; scene.render.resolution_x = w; scene.render.resolution_y = h
    scene.render.filepath = f"{out}/{name}.png"; bpy.ops.render.render(write_still=True)
def camera(name): 
    d = bpy.data.cameras.new(name); o = bpy.data.objects.new(name, d); scene.collection.objects.link(o); return o
top = camera("top"); top.data.type = "ORTHO"; top.data.ortho_scale = 2.0; top.location = (-0.105, 0.33, 3.0)
# Image up = +X of the factory, as in the video.
top.rotation_euler = (0, 0, -math.pi / 2)
shoot("tags_top", top, 1800, 1500)
obl = camera("oblique"); obl.data.lens = 28; obl.location = (-1.75, -0.75, 1.25)
obl.rotation_euler = (Vector((-0.1, 0.2, 0.0)) - obl.location).to_track_quat("-Z", "Y").to_euler()
shoot("tags_oblique", obl, 1800, 1200)
bpy.context.view_layer.update()
oc = bpy.data.objects["optical_centre"]; tilt = bpy.data.objects["tilt"]
ptu = camera("ptu"); ptu.data.sensor_width = 36; ptu.data.lens = 18 / math.tan(math.radians(30)); ptu.data.clip_start = 0.01
for name, extra in (("tags_camera_rest", 0.0), ("tags_camera_down25", -25.0)):
    if extra:
        tilt.matrix_basis = tilt.matrix_basis @ Matrix.Rotation(math.radians(extra), 4, "X"); bpy.context.view_layer.update()
    ptu.matrix_world = oc.matrix_world @ Matrix.Rotation(math.pi / 2, 4, "X")
    # The lens glass of the model sits right in front of the optical centre.
    ptu.matrix_world = ptu.matrix_world @ Matrix.Translation((0, 0, -0.004))
    shoot(name, ptu, 1280, 960)
