"""HBW: the high-bay warehouse with its crane and conveyor, the environment sensor (ENV) and the struts between
the plates of the stations (PLATE_LINKS)."""

import bpy

import kit
from kit import FROM_CAD, MM
from stations.cad import Cad, Part

# The router of the 9 V factory; ours is drawn in parts/electronics.py.
ROUTER = "HBWRouter"
SENSOR_POLE = "HBWSensorPole"
# Containers and pucks are nodes of their own (parts/workpieces.py).
WORKPIECES = ("container3", "nfc_")


def _node_of(part: Part) -> str | None:
    return None if part.article.startswith(WORKPIECES) else part.node


def build(factory: bpy.types.Object, cad: Cad) -> None:
    cad.station("HBW", factory, without=(ROUTER, SENSOR_POLE), node_of=_node_of)

    pole = cad.station(SENSOR_POLE, factory)
    env = kit.group("ENV", factory, FROM_CAD, tuple(pole.matrix_world.translation / MM))
    kit.adopt(pole, env)

    links = kit.group("PLATE_LINKS", factory, FROM_CAD)
    kit.adopt(cad.station("ModulePhysicalLinks", factory), links)
