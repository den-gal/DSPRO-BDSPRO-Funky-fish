"""The pneumatic cylinders of the CAD, taken apart: piston, red rod and spring move, barrel and end caps stay.

The CAD draws a cylinder as one body, and all parts of a node become one mesh. An axis that a cylinder drives must
move the rod without the barrel, so rods_apart() makes two parts of each cylinder of RODS before any station is
built. The CAD draws every cylinder with its rod in, which is how the photos show ours at rest.
"""

from dataclasses import replace

import bmesh
import bpy
import kit
from kit import MM

from stations.cad import Cad, Part, box_of

# Cylinder of the CAD -> node of the model that its rod moves with. The two vacuum cylinder pairs (gripper robot,
# oven) are not here: the model has no joint for them.
RODS = {
    "NONE_SAFE_2": "SLDPistonWhiteRod",
    "NONE_SAFE_5": "SLDPistonRedRod",
    "NONE_SAFE_4": "SLDPistonBlueRod",
    "NONE_SAFE_12": "FeederPistonRod",
    "NONE_SAFE_16": "MPOOvenDoorRod",
    "NONE_SAFE_18": "MPOOvenDoorRod",
    "NONE_SAFE_17": "MPOVerticalCrane",
}
# Bodies of their own in the CAD: the wire of the return spring, which goes with the rod.
SPRINGS = {
    "Importiert2_5": "SLDPistonWhiteRod",
    "Importiert2_24": "SLDPistonRedRod",
    "Importiert2_21": "SLDPistonBlueRod",
    "Importiert2_70": "FeederPistonRod",
    "Importiert2_92": "MPOOvenDoorRod",
    "Importiert2_98": "MPOOvenDoorRod",
    "Importiert2_97": "MPOVerticalCrane",
}
# The piston is two black discs with a red seal between them, each as wide as the bore (13 mm) and shorter than this.
# The black collar of the front cap is as wide, but 6.6 mm long, and stays; so does the clear bore itself.
BORE, DISC_LENGTH = 13.0, 5.0
RED, BLACK = "color_ff0000", "color_666666"


def _one_colour(face: bmesh.types.BMFace, other: bmesh.types.BMFace) -> bool:
    return face.material_index == other.material_index


def _slides(part: Part, piece: list[bmesh.types.BMFace]) -> bool:
    colour = part.mesh.materials[piece[0].material_index].name
    if colour.startswith(RED):
        return True
    points = [part.matrix @ vertex.co / MM for face in piece for vertex in face.verts]
    size = sorted(max(point[axis] for point in points) - min(point[axis] for point in points) for axis in range(3))
    return colour.startswith(BLACK) and size[0] < DISC_LENGTH and size[2] < BORE + 0.5


def _with(part: Part, name: str, node: str | None, slides: bool) -> Part:
    built = bmesh.new()
    built.from_mesh(part.mesh)
    gone = [face for piece in kit.patches(built, _one_colour) if _slides(part, piece) != slides for face in piece]
    if len(gone) in (0, len(built.faces)):
        raise RuntimeError(f"{part.name} ({part.article}): rod and barrel are not two bodies")
    bmesh.ops.delete(built, geom=gone, context="FACES")
    mesh = bpy.data.meshes.new(f"{part.mesh.name}_{name}")
    built.to_mesh(mesh)
    built.free()
    for made in part.mesh.materials:
        mesh.materials.append(made)
    mesh.use_fake_user = True
    low, high = box_of([part.matrix @ vertex.co / MM for vertex in mesh.vertices])
    return replace(part, name=f"{part.name}_{name}", node=node, low=low, high=high, mesh=mesh)


def rods_apart(cad: Cad) -> None:
    cad.must_match(names=(*RODS, *SPRINGS))
    parts: list[Part] = []
    for part in cad.parts:
        if part.name in RODS:
            parts += [_with(part, "barrel", part.node, slides=False), _with(part, "rod", RODS[part.name], slides=True)]
        else:
            parts.append(replace(part, node=SPRINGS.get(part.name, part.node)))
    cad.parts = parts
