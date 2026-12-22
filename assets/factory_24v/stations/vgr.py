"""VGR: the vacuum gripper robot."""

import bpy

from stations.cad import Cad


def build(factory: bpy.types.Object, cad: Cad) -> None:
    cad.station("VGR", factory)
