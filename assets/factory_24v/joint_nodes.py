"""Blender: the joints of joints.py as nodes of the model, and the model in a pose of them.

This module cuts no mesh: stations/cylinders.py has taken rod and barrel of each cylinder apart before apply() runs.
"""

import math

import bpy
import kit
from joints import BELT_MM_PER_DEG, DEFAULT_POSE, GLTF_AXIS, JOINTS
from kit import MM
from mathutils import Matrix, Vector

AXES = {"+X": (1, 0, 0), "-X": (-1, 0, 0), "+Y": (0, 1, 0), "-Y": (0, -1, 0), "+Z": (0, 0, 1), "-Z": (0, 0, -1)}

# Transform of every joint in the pose of the CAD, to measure pose() against.
_cad_basis: dict[str, Matrix] = {}


def apply(factory: bpy.types.Object) -> None:
    """Make the joints and put them in DEFAULT_POSE. Call after stations.build, while the CAD nodes have their names."""
    _cad_basis.clear()
    frame = factory.matrix_world
    for joint in JOINTS:
        if joint.moves:
            # Made without a parent, the joint has the axes of the factory (but for turned); adopt keeps that.
            node = kit.empty(joint.name, None, frame @ (Vector(joint.origin) * MM))
            node.rotation_euler.z = math.radians(joint.turned)
            bpy.context.view_layer.update()
            kit.adopt(node, bpy.data.objects[joint.parent or joint.station])
            for moved in joint.moves:
                kit.adopt(bpy.data.objects[moved], node)
        else:
            node = bpy.data.objects[joint.name]
        node["joint_kind"] = joint.kind
        node["joint_axis_gltf"] = GLTF_AXIS[joint.axis]
        node["unit"] = joint.unit
        node["rest"] = joint.default
        if joint.range is not None:
            node["range"] = list(joint.range)
        if joint.name in BELT_MM_PER_DEG:
            node["belt_mm_per_deg"] = BELT_MM_PER_DEG[joint.name]
        node["range_source"] = joint.range_from
        node["note"] = joint.note
        _cad_basis[joint.name] = node.matrix_basis.copy()
    pose({})


def pose(values: dict[str, float]) -> None:
    """Move joints to values (mm or degrees); joints not named go to DEFAULT_POSE."""
    unknown = set(values) - set(DEFAULT_POSE)
    if unknown:
        raise KeyError(f"no such joints: {sorted(unknown)}")
    for joint in JOINTS:
        delta = values.get(joint.name, joint.default) - joint.cad
        axis = Vector(AXES[joint.axis])
        motion = (
            Matrix.Translation(axis * delta * MM)
            if joint.kind == "prismatic"
            else Matrix.Rotation(math.radians(delta), 4, axis)
        )
        bpy.data.objects[joint.name].matrix_basis = _cad_basis[joint.name] @ motion
    bpy.context.view_layer.update()
