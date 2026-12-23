"""Blender: the light of the room, from light.json. The page makes its mirror picture of the room from the same file."""

import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import strip


def _glow(scene: bpy.types.Scene, name: str, corners: np.ndarray, colour: list[float], radiance: float) -> None:
    glow = bpy.data.materials.new(name)
    glow.use_nodes = True
    nodes, links = glow.node_tree.nodes, glow.node_tree.links
    nodes.clear()
    light, out = nodes.new("ShaderNodeEmission"), nodes.new("ShaderNodeOutputMaterial")
    light.inputs["Color"].default_value = (*colour, 1)
    light.inputs["Strength"].default_value = radiance
    links.new(light.outputs[0], out.inputs["Surface"])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(np.asarray(corners).tolist(), [], [(0, 1, 2, 3)])
    mesh.materials.append(glow)
    made = bpy.data.objects.new(name, mesh)
    made.visible_camera = made.visible_shadow = False
    scene.collection.objects.link(made)


def place(scene: bpy.types.Scene, sections: list[int] | None = None) -> None:
    """All that glows in the room, or only these sections of the lamp, in the frame of the finished model (metres, Z up)."""
    room = strip.read()
    for i in range(len(strip.ends(room))) if sections is None else sections:
        _glow(scene, f"lamp_{i}", strip.corners(room, i), [1, 1, 1], room["lamp"]["radiance"])
    if sections is None:
        half, high = room["half"], room["high"]
        _glow(scene, "ceiling", [[-half, -half, high], [-half, half, high], [half, half, high], [half, -half, high]], [1, 1, 1], room["ceiling"])
        for face in room["faces"]:
            _glow(scene, face["name"], face["corners"], face["colour"], face["radiance"])
