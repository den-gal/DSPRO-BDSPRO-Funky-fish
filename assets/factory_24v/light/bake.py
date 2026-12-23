"""Blender: how much light reaches a soup of triangles (soup.py), traced by Cycles.

    blender -b -P assets/factory_24v/light/bake.py -- JOB.json

Every triangle gets a few points spread over it (charts.py); Cycles takes them for the pixels of a picture. The job says
which triangles are there, which take light, and what is asked for:

- "open": the share of the half space above the point from which nothing hides it, weighted by the cosine.
- "close": the same, but only what is nearer than job["reach"] (metres) hides anything.
- "light": the light that arrives, in units of the radiance that a white matt surface then has. Bounces included. With
  job["beams"], the radiance of things of some colours, only their light: the room is dark.
"""

import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import charts
import rig


def white(colour: str, look: dict, bounce: bool, beam: list[float] | None) -> bpy.types.Material:
    """The colour for all other rays, but plain white for the first hit: that asks for the light and not for the look. What glows
    lights nothing unless it has a beam: the light of an LED on a board is gone after a few millimetres, finer than the corners
    that would have to hold it."""
    made = bpy.data.materials.new(colour)
    made.use_nodes = True
    nodes, links = made.node_tree.nodes, made.node_tree.links
    nodes.clear()
    ask = nodes.new("ShaderNodeBsdfDiffuse")
    ask.inputs["Color"].default_value = (1, 1, 1, 1)
    other = nodes.new("ShaderNodeBsdfPrincipled")
    r, g, b = look["colour"] if bounce else (0, 0, 0)
    other.inputs["Base Color"].default_value = (r, g, b, 1)
    other.inputs["Metallic"].default_value = look["metallic"] if bounce else 0.0
    other.inputs["Roughness"].default_value = max(0.3, look["roughness"])
    if not bounce:
        other.inputs["Specular IOR Level"].default_value = 0.0
    if beam:
        other.inputs["Emission Color"].default_value, other.inputs["Emission Strength"].default_value = (*beam, 1), 1.0
    path, mix, out = nodes.new("ShaderNodeLightPath"), nodes.new("ShaderNodeMixShader"), nodes.new("ShaderNodeOutputMaterial")
    links.new(path.outputs["Is Camera Ray"], mix.inputs["Fac"])
    links.new(other.outputs[0], mix.inputs[1])
    links.new(ask.outputs[0], mix.inputs[2])
    if look["transmission"] > 0:
        # Light goes through clear plastic; its thin walls would otherwise throw hard shadows.
        clear, share, both = nodes.new("ShaderNodeBsdfTransparent"), nodes.new("ShaderNodeMath"), nodes.new("ShaderNodeMixShader")
        share.operation = "SUBTRACT"
        share.inputs[0].default_value = 1.0
        links.new(path.outputs["Is Camera Ray"], share.inputs[1])
        links.new(share.outputs[0], both.inputs["Fac"])
        links.new(mix.outputs[0], both.inputs[1])
        links.new(clear.outputs[0], both.inputs[2])
        clear.inputs["Color"].default_value = (*[look["transmission"] ** 3] * 3, 1)
        links.new(both.outputs[0], out.inputs["Surface"])
    else:
        links.new(mix.outputs[0], out.inputs["Surface"])
    picture = nodes.new("ShaderNodeTexImage")
    picture.image = bpy.data.images["bake"]
    nodes.active = picture
    return made


def sky() -> bpy.types.World:
    """White from everywhere."""
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    world.cycles.sampling_method = "NONE"
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1)
    return world


def main() -> None:
    job = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text())
    began = time.time()
    data = np.load(job["soup"])
    colours, _ = json.loads(str(data["names"]))
    points, normals, colour, faces = data["points"], data["normals"], data["colour"], data["faces"].astype(np.int32)
    size = data["size"]
    there = data["there"] if "there" in data else np.ones(len(faces), bool)
    if "shift" in data:
        points = points + data["shift"]
    faces, size = faces[there], size[there]

    bpy.ops.wm.read_factory_settings(use_empty=True)
    side = charts.side(size)
    image = bpy.data.images.new("bake", side, side, float_buffer=True, is_data=True)
    mesh = bpy.data.meshes.new("soup")
    # glTF (x, y, z) is Blender (x, -z, y).
    mesh.vertices.add(len(points))
    mesh.vertices.foreach_set("co", np.stack([points[:, 0], -points[:, 2], points[:, 1]], 1).astype(np.float32).ravel())
    mesh.loops.add(3 * len(faces))
    mesh.loops.foreach_set("vertex_index", faces.ravel())
    mesh.polygons.add(len(faces))
    mesh.polygons.foreach_set("loop_start", np.arange(0, 3 * len(faces), 3, np.int32))
    beams = job.get("beams", {})
    for name in colours:
        mesh.materials.append(white(name, job["materials"][name], job["ask"] == "light" and job["sections"] is None, beams.get(name)))
    mesh.polygons.foreach_set("material_index", colour[faces[:, 0]].astype(np.int32))
    mesh.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
    mesh.uv_layers.new(name="points").data.foreach_set("uv", charts.corners(size).astype(np.float32).ravel())
    mesh.update(calc_edges=True)
    mesh.normals_split_custom_set_from_vertices(np.stack([normals[:, 0], -normals[:, 2], normals[:, 1]], 1).astype(np.float32))
    thing = bpy.data.objects.new("soup", mesh)
    scene = bpy.context.scene
    scene.collection.objects.link(thing)

    scene.render.engine = "CYCLES"
    cycles = scene.cycles
    cycles.device, cycles.samples = "CPU", job["samples"]
    cycles.use_adaptive_sampling = cycles.use_denoising = False
    cycles.caustics_reflective = cycles.caustics_refractive = False
    cycles.sample_clamp_indirect, cycles.use_light_tree = 6.0, True
    scene.render.threads_mode, scene.render.threads = "FIXED", job.get("threads", 8)
    if job["ask"] == "light":
        bounces = 4 if job["sections"] is None else 0
        cycles.max_bounces, cycles.diffuse_bounces, cycles.glossy_bounces, cycles.transparent_max_bounces = bounces, min(3, bounces), min(2, bounces), 8
        if not beams:
            rig.place(scene, job["sections"])
    else:
        cycles.max_bounces, cycles.transparent_max_bounces = 0, 8
        scene.world = sky()
        scene.world.light_settings.distance = job.get("reach", 10.0)
    bpy.context.view_layer.objects.active = thing
    thing.select_set(True)
    print(f"BAKE {job['ask']}: {len(faces)} triangles, picture {side}, ready after {time.time() - began:.0f} s", flush=True)
    began = time.time()
    if job["ask"] == "close":
        bpy.ops.object.bake(type="AO", margin=0, use_clear=True)
    else:
        bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=0, use_clear=True)
    pixels = np.empty(4 * side * side, np.float32)
    image.pixels.foreach_get(pixels)
    np.save(job["out"], charts.values(size, pixels.reshape(side, side, 4)[..., :3]).astype(np.float16))
    print(f"BAKE done in {time.time() - began:.0f} s", flush=True)


if __name__ == "__main__":
    main()
