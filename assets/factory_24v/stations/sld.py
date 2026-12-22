"""SLD: the sorting line."""

import math

import bpy
import kit
from kit import FROM_PHOTOS, MM
from mathutils import Matrix, Vector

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

# Their lamps shine out of the side of the housing that faces the belt (photos 1 and 3): the middle of that side, and the
# radius of the light and of the mirror round it (photo 1, +-0.5).
LAMP_FACES = {"SLDLampEntry": (358.8, 91.7, 123.1), "SLDLampSecond": (362.5, -133.7, 123.2)}
LAMP_LIGHT, LAMP_MIRROR = 2.0, 3.6

# Photo 3, corners triangulated, +-1: half a black block stands on the front left foot of the belt; the CAD ends with
# the red one below it.
FRONT_BLOCK = ((315.2, -321.2, 116.0), (330.2, -313.7, 131.0))

# Photo 3: the hose between the two T-pieces runs straight and low along the belt, x 400 at y -34 to x 386 at y -85, so the
# elbow of the first T-piece points to the front and that of the second to the back; in the CAD both point up.
# (part, corner of the elbow, turn about X)
T_ELBOWS = (("Importiert1_359", (401.2, -28.5, 104.1), math.pi / 2), ("Importiert1_75", (386.3, -88.5, 104.1), -math.pi / 2))


def _turned_elbows(cad: Cad) -> list[Part]:
    turns = {
        name: Matrix.Translation(Vector(corner) * MM) @ Matrix.Rotation(turn, 4, "X") @ Matrix.Translation(-Vector(corner) * MM)
        for name, corner, turn in T_ELBOWS
    }
    return [part.moved(turns[part.name]) if part.name in turns else part for part in cad.parts]


def _node_of(part: Part) -> str | None:
    return f"{part.node}Rod" if part.node in EJECTORS else part.node


def build(factory: bpy.types.Object, cad: Cad) -> None:
    cad.must_match(names=(name for name, _, _ in T_ELBOWS), nodes=(*EJECTORS, *(name for pair in BARRIERS for name in pair)))
    cad.parts = _turned_elbows(cad)
    rods = {f"{name}Rod": (cad.nodes[name]["parent"], (ROD_X, y, ROD_Z)) for name, y in EJECTORS.items()}
    station = cad.station("SLD", factory, node_of=_node_of, new_nodes=rods)
    for pair, (x, y) in BARRIERS.items():
        middle = factory.matrix_world @ Matrix.Translation(Vector((x, y, 0.0)) * MM)
        for name in pair:
            kit.move(bpy.data.objects[name], middle @ Matrix.Rotation(math.pi, 4, "Z") @ middle.inverted())
    for name, (x, y, z) in LAMP_FACES.items():
        for part, radius, proud, colour in (("mirror", LAMP_MIRROR, 0.1, "lamp_mirror"), ("light", LAMP_LIGHT, 0.2, "led_white")):
            kit.cylinder(f"{name}_{part}", station, (x + 0.5, y, z), (x - proud, y, z), radius, colour, segments=20)["source"] = FROM_PHOTOS
    block = kit.box("SLDFrontBlock", station, *FRONT_BLOCK, "ft_black", bevel=0.4)
    block["source"] = FROM_PHOTOS
