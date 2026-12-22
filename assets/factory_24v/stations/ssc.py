"""SSC: the sensor station with the pan-tilt camera, on top of the oven. camera_station.py gives it its joints."""

import bpy

from stations import camera_station
from stations.cad import Cad, Part

# (part of the article, CAD colour, colour). Photos 1 to 3: the green lamp and the red one at the front are lit, the
# amber and the red one beside the green are dark.
LAMPS = (
    ("35084_kappe_grun", "00ff00", "lamp_green_lit"),
    ("35079_kappe_gelb", "e87108", "lamp_amber"),
    ("35079_kappe_rot_2", "ff0000", "lamp_red"),
    ("35079_kappe_rot", "ff0000", "lamp_red_lit"),
    # The camera is black all over, its lens tube too.
    ("152522", "999999", "ft_black"),
)


def _node_of(part: Part) -> str | None:
    return None if part.article.startswith(camera_station.NOT_OURS) else part.node


def _paint(part: Part, code: str) -> str | None:
    for article, of, colour in LAMPS:
        if article in part.article and code == of:
            return colour
    # The CAD marks axles, gears, caps and lamp holders as dark grey; on our factory they are black.
    return "ft_black" if code == "666666" else None


def build(factory: bpy.types.Object, cad: Cad) -> None:
    cad.station(camera_station.UNIT, factory, node_of=_node_of, paint=_paint)
    camera_station.build(factory)
