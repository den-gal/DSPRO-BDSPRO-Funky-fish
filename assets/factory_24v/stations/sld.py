"""SLD: the sorting line."""

import math

import bpy
from mathutils import Matrix, Vector

import kit
from kit import FROM_PHOTOS, MM
from stations.cad import Cad, Part

# The place where the rod of each ejector leaves the barrel, mm. cylinders.py takes rod and piston out of the
# barrel; clevis, push plate and the guide axle with its end cap belong to the same moving body.
EJECTORS = {"SLDPistonWhite": -156.0, "SLDPistonRed": -216.0, "SLDPistonBlue": -276.0}
ROD_X, ROD_Z = 395.0, 123.1

# Photos 1 and 3: at both light barriers across the belt the lamp stands on the +X side and the yellow sensor on
# the -X side, the other way round than in the CAD. Half a turn about the middle of the belt swaps them.
BARRIERS = {
    ("SLDLightBarriersLEDEntry", "SLDPhotoTransistorEntry"): (346.0, 91.6),
    ("SLDLightBarriersLEDSecond", "SLDPhotoTransistorSecond"): (346.0, -133.6),
}

# Photo 3, corners triangulated, +-1: half a black block stands on the front left foot of the belt; the CAD ends with
# the red one below it.
FRONT_BLOCK = ((315.2, -321.2, 116.0), (330.2, -313.7, 131.0))


def _node_of(part: Part) -> str | None:
    return f"{part.node}Rod" if part.node in EJECTORS else part.node


def _paint(part: Part, code: str) -> str | None:
    # Photo 3: axles, bushes and hose elbows are black, not grey.
    return "ft_black" if code == "666666" else None


def build(factory: bpy.types.Object, cad: Cad) -> None:
    rods = {f"{name}Rod": (cad.nodes[name]["parent"], (ROD_X, y, ROD_Z)) for name, y in EJECTORS.items()}
    station = cad.station("SLD", factory, node_of=_node_of, new_nodes=rods, paint=_paint)
    for pair, (x, y) in BARRIERS.items():
        middle = factory.matrix_world @ Matrix.Translation(Vector((x, y, 0.0)) * MM)
        for name in pair:
            kit.move(bpy.data.objects[name], middle @ Matrix.Rotation(math.pi, 4, "Z") @ middle.inverted())
    block = kit.box("SLDFrontBlock", station, *FRONT_BLOCK, "ft_black", bevel=0.4)
    block["source"] = FROM_PHOTOS
