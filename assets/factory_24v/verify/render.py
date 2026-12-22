"""Blender script: draws the part files from solved cameras. overlay.py calls it.

    blender -b -P render.py -- JOBS.json

JOBS.json: {"parts": DIR, "joints": joints.json, "samples": 16, "shots": [{"camera": {...}, "values": {joint: value},
"out": PREFIX, "scale": 1.0, "margin": 1.25}, ...], "places": false}. Writes PREFIX_look.png and PREFIX_ids.png
(every part in one flat colour, legend in PREFIX_ids.json), both without lens distortion and wider than the photo
by margin, so that overlay.py can bend them to the lens of the photo. With places also PREFIX_places.png, 16 bit:
the point of the model that each pixel shows; overlay.places() reads it.
"""

import colorsys
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

UNDERSIDE_Z = 37.0  # build.py puts the underside of the case at 0 (parts/base.py)
AXES = {"X": (1, 0, 0), "Y": (0, 0, 1), "Z": (0, -1, 0)}  # glTF axes in Blender


def set_joints(joints: dict, values: dict) -> None:
    for name, joint in joints.items():
        node = bpy.data.objects.get(name)
        if node is None:
            continue
        sign = -1.0 if joint["axis_gltf"][0] == "-" else 1.0
        axis = Vector(AXES[joint["axis_gltf"][1]]) * sign
        # The file knows the pose it was exported in; joints.json may be newer.
        rest = node.get("rest", joint["rest"])
        delta = values.get(name, rest) - rest
        motion = Matrix.Translation(axis * delta / 1000.0) if joint["kind"] == "prismatic" else Matrix.Rotation(math.radians(delta), 4, axis)
        node.matrix_basis = exported[name] @ motion


def place_camera(shot: dict) -> None:
    camera, scale, margin = shot["camera"], shot.get("scale", 1.0), shot.get("margin", 1.25)
    turn = Matrix.Rotation(Vector(camera["rvec"]).length, 4, Vector(camera["rvec"]))
    from_factory = Matrix.Translation(camera["tvec"]) @ turn
    factory_from_world = Matrix.Translation((0.0, 0.0, UNDERSIDE_Z)) @ Matrix.Scale(1000.0, 4)
    # A Blender camera looks along -Z with Y up.
    world = (Matrix.Diagonal((1, -1, -1, 1)) @ from_factory @ factory_from_world).inverted()
    place, look, _ = world.decompose()
    lens.location, lens.rotation_mode, lens.rotation_quaternion = place, "QUATERNION", look
    width, height = camera["W"] * margin, camera["H"] * margin
    lens.data.sensor_fit, lens.data.sensor_width = "HORIZONTAL", 36.0
    lens.data.lens = camera["fx"] / width * 36.0
    lens.data.shift_x = (camera["W"] / 2 - camera["cx"]) / width
    lens.data.shift_y = (camera["cy"] - camera["H"] / 2) / width
    scene.render.resolution_x, scene.render.resolution_y = round(width * scale), round(height * scale)


def flat_materials(top_nodes: list) -> dict:
    legend, made = {}, {}
    for index, node in enumerate(top_nodes):
        colour = colorsys.hsv_to_rgb(index / len(top_nodes), 1.0 if index % 2 else 0.6, 1.0)
        material = bpy.data.materials.new("id_" + node.name)
        material.use_nodes = True
        tree = material.node_tree
        tree.nodes.clear()
        glow, out = tree.nodes.new("ShaderNodeEmission"), tree.nodes.new("ShaderNodeOutputMaterial")
        glow.inputs["Color"].default_value = (*colour, 1.0)
        tree.links.new(glow.outputs[0], out.inputs[0])
        legend[node.name] = [round(255 * value) for value in colour]
        for obj in (node, *node.children_recursive):
            made[obj.name] = material
    return legend, made


jobs = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
for path in sorted(Path(jobs["parts"]).glob("*.glb")):
    bpy.ops.import_scene.gltf(filepath=str(path))
joints = {joint["name"]: joint for joint in json.loads(Path(jobs["joints"]).read_text())["joints"]}
for obj in bpy.data.objects:
    obj.rotation_mode = "QUATERNION"
bpy.context.view_layer.update()
exported = {name: bpy.data.objects[name].matrix_basis.copy() for name in joints if name in bpy.data.objects}
top_nodes = sorted((obj for obj in bpy.data.objects if obj.parent is None), key=lambda obj: obj.name)

lens = bpy.data.objects.new("lens", bpy.data.cameras.new("lens"))
lens.data.clip_start, lens.data.clip_end = 0.005, 10.0
scene.collection.objects.link(lens)
scene.camera = lens
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.render.film_transparent = True
# Dither would give one part many colours in the _ids picture.
scene.render.dither_intensity = 0.0
world = bpy.data.worlds.new("light")
world.use_nodes = True
light = world.node_tree.nodes["Background"].inputs
scene.world = world
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.data.angle, sun.rotation_euler = 2.0, 0.5, (0.35, 0.2, 0.0)
scene.collection.objects.link(sun)


def draw(kind: str) -> None:
    for shot in jobs["shots"]:
        set_joints(joints, shot.get("values", {}))
        place_camera(shot)
        scene.render.filepath = f"{shot['out']}_{kind}.png"
        bpy.ops.render.render(write_still=True)


light["Color"].default_value, light["Strength"].default_value = (1, 1, 1, 1), 0.7
scene.cycles.samples, scene.cycles.use_denoising = jobs.get("samples", 16), True
scene.view_settings.view_transform = "Standard"
draw("look")

def repaint(material_of) -> None:
    for obj in bpy.data.objects:
        if obj.type != "MESH" or material_of(obj) is None:
            continue
        if obj.data.users > 1:
            obj.data = obj.data.copy()
        if not obj.material_slots:
            obj.data.materials.append(material_of(obj))
        for slot in obj.material_slots:
            slot.material = material_of(obj)


legend, flat = flat_materials(top_nodes)
repaint(lambda obj: flat.get(obj.name))
light["Strength"].default_value = 0.0
sun.data.energy = 0.0
scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.filter_width = 1, False, 0.01
scene.view_settings.view_transform = "Raw"
draw("ids")
for shot in jobs["shots"]:
    Path(f"{shot['out']}_ids.json").write_text(json.dumps(legend, indent=1))

if jobs.get("places"):
    material = bpy.data.materials.new("place")
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    where, glow, out = (tree.nodes.new(kind) for kind in ("ShaderNodeNewGeometry", "ShaderNodeEmission", "ShaderNodeOutputMaterial"))
    # -2 .. 2 m of the world go to 0 .. 1 of a colour.
    shift = tree.nodes.new("ShaderNodeVectorMath")
    shift.operation = "MULTIPLY_ADD"
    shift.inputs[1].default_value, shift.inputs[2].default_value = (0.25, 0.25, 0.25), (0.5, 0.5, 0.5)
    tree.links.new(where.outputs["Position"], shift.inputs[0])
    tree.links.new(shift.outputs[0], glow.inputs["Color"])
    tree.links.new(glow.outputs[0], out.inputs[0])
    repaint(lambda obj: material)
    scene.render.image_settings.color_depth = "16"
    draw("places")
