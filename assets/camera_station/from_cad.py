"""Cut the camera station out of a CAD model of the whole factory.

This is a Blender script, not a module of the project:

    blender -b -P assets/camera_station/from_cad.py -- --source FACTORY.glb

It writes factory_models/camera_station/camera_station.glb, with the same
nodes and axes as the model that build.py makes (docs/camera/model.md), so
the viewer shows it in place of that one.

The source is fischertechnik's CAD of the factory, which is not ours to
pass on: factory_models/ is ignored by git, and neither the source nor the
result belongs in the repository.

The node names below are those of the glTF file that IMT Atlantique made
from that CAD ("training_factory_industry_simplified.glb"). All lengths
are metres. After the script the camera looks along +Y at pan 0, and +X is
on its right, like in build.py.
"""

import argparse
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

UNIT = "MPOSensorUnit"
PAN_PART = "MPORotor"
TILT_PART = "MPOCameraRotor"

# Limits measured on the real unit (docs/camera/pan_tilt_unit.md), degrees.
PAN_RANGE_DEG = (-88.8, 89.0)
TILT_RANGE_DEG = (-88.8, 88.4)


def world_points(obj: bpy.types.Object) -> np.ndarray:
    return np.array([obj.matrix_world @ vertex.co for vertex in obj.data.vertices])


def flat_round_faces(obj: bpy.types.Object) -> list[tuple[float, np.ndarray, np.ndarray]]:
    """(radius, centre, normal) of every flat circular patch of the mesh, largest first.

    The CAD has no named axes. A flat round patch is the face of a gear, a
    turntable or a lens, and its centre and normal are a point on the axis
    and the direction of the axis.
    """
    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    seen: set[int] = set()
    found = []
    for first in mesh.verts:
        if first.index in seen:
            continue
        seen.add(first.index)
        stack, island = [first], []
        while stack:
            vertex = stack.pop()
            island.append(vertex)
            for edge in vertex.link_edges:
                other = edge.other_vert(vertex)
                if other.index not in seen:
                    seen.add(other.index)
                    stack.append(other)
        if len(island) < 30:
            continue
        points = np.array([obj.matrix_world @ vertex.co for vertex in island])
        centre = points.mean(axis=0)
        variance, directions = np.linalg.eigh(np.cov((points - centre).T))
        spread = np.sqrt(np.abs(variance))
        if spread[0] < 0.0003 and abs(spread[1] - spread[2]) < 0.15 * spread[2]:
            box_centre = (points.min(axis=0) + points.max(axis=0)) / 2
            found.append((float(spread[2]), box_centre, directions[:, 0]))
    mesh.free()
    return sorted(found, key=lambda patch: -patch[0])


def lens_axis(camera: bpy.types.Object, tilt_axis: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(centre of the front of the lens, direction the camera looks), from the round faces of the lens."""
    across = [patch for patch in flat_round_faces(camera) if abs(float(np.dot(patch[2], tilt_axis))) < 0.3 and patch[0] > 0.004]
    barrel = [patch for patch in across if abs(float(np.dot(patch[2], across[0][2]))) > 0.99]
    centres = np.array([patch[1] for patch in barrel])
    direction = across[0][2]
    # The lens sticks out of the housing: its faces lie on the side the camera looks to.
    if float(np.dot(centres.mean(axis=0) - world_points(camera).mean(axis=0), direction)) < 0:
        direction = -direction
    front = centres[np.argmax(centres @ direction)]
    return front, direction


def move(obj: bpy.types.Object, transform: Matrix) -> None:
    obj.matrix_world = transform @ obj.matrix_world
    bpy.context.view_layer.update()


def adopt(child: bpy.types.Object, parent: bpy.types.Object) -> None:
    """Make parent the parent of child without moving child."""
    world = child.matrix_world.copy()
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()
    child.matrix_world = world
    bpy.context.view_layer.update()


def empty(name: str, parent: bpy.types.Object | None, location: Vector) -> bpy.types.Object:
    node = bpy.data.objects.new(name, None)
    node.empty_display_size = 0.02
    bpy.context.scene.collection.objects.link(node)
    node.location = location
    bpy.context.view_layer.update()
    if parent is not None:
        adopt(node, parent)
    return node


def about(point: Vector, angle: float, axis: str) -> Matrix:
    return Matrix.Translation(point) @ Matrix.Rotation(angle, 4, axis) @ Matrix.Translation(-point)


def build(source: Path) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source))
    unit = bpy.data.objects[UNIT]
    kept = {unit, *unit.children_recursive}
    for obj in list(bpy.data.objects):
        if obj not in kept:
            bpy.data.objects.remove(obj)
    unit.parent = None
    bpy.context.view_layer.update()
    pan_part, tilt_part = bpy.data.objects[PAN_PART], bpy.data.objects[TILT_PART]

    # The turntable is the largest round face of the pan part, the tilt gear that of the tilt part.
    turntable = flat_round_faces(pan_part)[0]
    tilt_gear = flat_round_faces(tilt_part)[0]
    _, looks = lens_axis(tilt_part, tilt_gear[2])
    lowest = min(float(world_points(obj)[:, 2].min()) for obj in kept if obj.type == "MESH")

    # Put the pan axis on the Z axis and the floor of the unit at Z = 0, then turn the unit so that the camera looks towards +Y.
    move(unit, Matrix.Translation(Vector((-turntable[1][0], -turntable[1][1], -lowest))))
    heading = math.atan2(looks[0], looks[1])
    move(unit, Matrix.Rotation(round(heading / (math.pi / 2)) * (math.pi / 2), 4, "Z"))

    station = empty("camera_station", None, Vector((0.0, 0.0, 0.0)))
    adopt(unit, station)
    pan = empty("pan", station, Vector((0.0, 0.0, turntable[1][2] - lowest)))
    # The CAD is not drawn at pan 0 and tilt 0. Turn each part back by what the lens shows, so that zero means straight and level.
    _, looks = lens_axis(tilt_part, flat_round_faces(tilt_part)[0][2])
    rest_pan = math.atan2(looks[0], looks[1])
    move(pan_part, Matrix.Rotation(rest_pan, 4, "Z"))
    adopt(pan_part, pan)

    tilt_gear = flat_round_faces(tilt_part)[0]
    tilt_origin = Vector((0.0, 0.0, float(tilt_gear[1][2])))
    tilt = empty("tilt", pan, tilt_origin)
    _, looks = lens_axis(tilt_part, tilt_gear[2])
    rest_tilt = math.asin(max(-1.0, min(1.0, float(looks[2]))))
    move(tilt_part, about(tilt_origin, -rest_tilt, "X"))
    adopt(tilt_part, tilt)

    front, looks = lens_axis(tilt_part, flat_round_faces(tilt_part)[0][2])
    empty("optical_centre", tilt, Vector(front))
    print(f"REST pan {math.degrees(rest_pan):.2f} deg, tilt {math.degrees(rest_tilt):.2f} deg; now looks along {np.round(looks, 3)}")
    print(f"AXES pan joint {pan.matrix_world.translation.z * 1000:.1f} mm above the floor of the unit, tilt axis {tilt_origin.z * 1000:.1f} mm, lens {np.round(front * 1000, 1)} mm")

    # The file marks every material as metal, which renders plastic as dark glass.
    for material in bpy.data.materials:
        shader = material.node_tree.nodes.get("Principled BSDF") if material.node_tree else None
        if shader is None:
            continue
        red, green, blue, _ = shader.inputs["Base Color"].default_value
        if max(red, green, blue) < 0.2:
            # The black of the CAD is a dark grey that lights up to mid grey.
            shader.inputs["Base Color"].default_value = (0.015, 0.015, 0.017, 1.0)
        bare_metal = abs(red - green) < 0.02 and abs(green - blue) < 0.02 and 0.4 < red < 0.7
        shader.inputs["Metallic"].default_value = 1.0 if bare_metal else 0.0
        shader.inputs["Roughness"].default_value = 0.3 if bare_metal else 0.4

    pan["joint_axis_gltf"] = "-Y"
    pan["range_deg"] = list(PAN_RANGE_DEG)
    tilt["joint_axis_gltf"] = "+X"
    tilt["range_deg"] = list(TILT_RANGE_DEG)
    station["dimensions"] = "fischertechnik CAD of the factory; local use only, do not pass on"


def render(path: Path, pan_deg: float, tilt_deg: float, direction: Vector) -> None:
    scene = bpy.context.scene
    bpy.data.objects["pan"].rotation_euler = (0.0, 0.0, -math.radians(pan_deg))
    bpy.data.objects["tilt"].rotation_euler = (math.radians(tilt_deg), 0.0, 0.0)
    target = Vector((0.0, 0.0, 0.09))
    camera = bpy.data.objects.new("preview", bpy.data.cameras.new("preview"))
    scene.collection.objects.link(camera)
    camera.location = target + direction.normalized() * 0.62
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(camera)


def setup_render() -> list[bpy.types.Object]:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("backdrop")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.85, 0.87, 0.9, 1.0)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
    scene.world = world
    helpers = []
    bpy.ops.mesh.primitive_plane_add(size=20.0)
    floor = bpy.context.active_object
    floor_material = bpy.data.materials.new("floor")
    floor_material.diffuse_color = (0.42, 0.42, 0.41, 1.0)
    floor.data.materials.append(floor_material)
    helpers.append(floor)
    for location, energy in (((-0.3, 0.45, 0.6), 9.0), ((0.5, 0.15, 0.45), 5.0), ((0.1, -0.45, 0.5), 5.0)):
        bpy.ops.object.light_add(type="AREA", location=location)
        light = bpy.context.active_object
        light.data.energy = energy
        light.data.size = 0.5
        light.rotation_euler = (Vector((0.0, 0.0, 0.08)) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
        helpers.append(light)
    return helpers


def main() -> None:
    arguments = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source", type=Path, required=True, help="glTF file of the whole factory")
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[2] / "factory_models" / "camera_station" / "camera_station.glb")
    parser.add_argument("--renders", type=Path, help="directory for preview images (default: none)")
    args = parser.parse_args(arguments)

    build(args.source)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=str(args.out), export_format="GLB", use_selection=True, export_apply=True, export_extras=True, export_yup=True)
    if args.renders is not None:
        args.renders.mkdir(parents=True, exist_ok=True)
        setup_render()
        render(args.renders / "cad_front.png", 0.0, 0.0, Vector((0.35, 1.0, 0.55)))
        render(args.renders / "cad_rear.png", 0.0, 0.0, Vector((-0.6, -1.0, 0.6)))
        render(args.renders / "cad_posed.png", 50.0, -35.0, Vector((0.35, 1.0, 0.55)))


if __name__ == "__main__":
    main()
