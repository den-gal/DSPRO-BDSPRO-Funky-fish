"""Render the merged model from a solved camera: a picture and a flat-colour picture of the parts.
blender -b -P render_cam.py -- MODEL.glb CAM.json OUT_PREFIX [scale]"""

import colorsys, json, sys
import bpy
from mathutils import Matrix

model, cam_file, out, *rest = sys.argv[sys.argv.index("--") + 1 :]
scale = float(rest[0]) if rest else 2.0
UNDERSIDE_Z = 37.0  # build.py shifts the factory down by this (parts/base.py)
cam = json.load(open(cam_file))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=model)
scene = bpy.context.scene
# X_cam(cv) = R X_mm + t. Blender camera axes are cv axes with y and z flipped; world is metres, lowered.
R = Matrix(cam["R"])
t = Matrix.Translation(cam["t"])
cv_from_mm = t @ R.to_4x4()
mm_from_world = Matrix.Translation((0, 0, UNDERSIDE_Z)) @ Matrix.Scale(1000.0, 4)
flip = Matrix.Diagonal((1, -1, -1, 1))
world_from_cam = (flip @ cv_from_mm @ mm_from_world).inverted()
data = bpy.data.cameras.new("video")
obj = bpy.data.objects.new("video", data)
scene.collection.objects.link(obj)
loc, rot, _ = world_from_cam.decompose()
obj.location = loc
obj.rotation_euler = rot.to_euler()
data.sensor_fit = "HORIZONTAL"
data.sensor_width = 36.0
data.lens = cam["f"] / cam["w"] * 36.0
data.clip_start = 0.05
data.clip_end = 10
scene.camera = obj
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.render.resolution_x = int(cam["w"] * scale)
scene.render.resolution_y = int(cam["h"] * scale)
scene.render.film_transparent = True
world = bpy.data.worlds.new("w")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.2
scene.world = world
scene.cycles.samples = 24
scene.cycles.use_denoising = True
scene.view_settings.view_transform = "Standard"
scene.render.filepath = out + "_beauty.png"
bpy.ops.render.render(write_still=True)

root = next(o for o in bpy.data.objects if o.name == "factory_24v")
parts = sorted(root.children, key=lambda o: o.name)
legend = {}
for index, part in enumerate(parts):
    r, g, b = colorsys.hsv_to_rgb(index / len(parts), 1.0, 1.0)
    made = bpy.data.materials.new("id_" + part.name)
    made.use_nodes = True
    tree = made.node_tree
    tree.nodes.clear()
    emit = tree.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (r, g, b, 1)
    outn = tree.nodes.new("ShaderNodeOutputMaterial")
    tree.links.new(emit.outputs[0], outn.inputs[0])
    legend[part.name] = [round(255 * r), round(255 * g), round(255 * b)]
    for o in (part, *part.children_recursive):
        if o.type != "MESH":
            continue
        if o.data.users > 1:
            o.data = o.data.copy()
        if not o.material_slots:
            o.data.materials.append(made)
        for slot in o.material_slots:
            slot.material = made
scene.cycles.samples = 1
scene.cycles.use_denoising = False
scene.cycles.filter_width = 0.01
scene.view_settings.view_transform = "Raw"
scene.display_settings.display_device = "sRGB"
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.0
scene.render.filepath = out + "_ids.png"
bpy.ops.render.render(write_still=True)
json.dump(legend, open(out + "_ids.json", "w"))
