"""SSC: the sensor station with the pan-tilt camera, on top of the oven. camera_station.py gives it its joints."""

import bpy

from stations import camera_station
from stations.cad import Cad


def build(factory: bpy.types.Object, cad: Cad) -> None:
    cad.station(camera_station.UNIT, factory)
    camera_station.build(factory)
