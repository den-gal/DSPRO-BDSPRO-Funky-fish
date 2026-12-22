"""DPS: the delivery and pickup station. The TXT controller and the joysticks of the 9 V factory have no node."""

import bpy

from stations.cad import Cad


def build(factory: bpy.types.Object, cad: Cad) -> None:
    cad.station("DPS", factory)
