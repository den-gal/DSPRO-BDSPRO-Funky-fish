"""SSC: the sensor station with the pan-tilt camera, on top of the oven. camera_station.py gives it its joints."""

import bpy
import kit

from stations import camera_station
from stations.cad import Cad, Part

# (part of the article, CAD colour, colour). Photos 1 to 3: the green lamp and the red one at the front are lit, the
# amber and the red one beside the green are dark. The caps are clear plastic; in each is a small bulb (37875).
BULBS_LIT, BULBS_OFF = ("37875_linsenlampe_8", "37875_linsenlampe_10"), ("37875_linsenlampe_9", "37875_linsenlampe_11")
LAMPS = (
    *((bulb, "ffffff", "lamp_bulb") for bulb in BULBS_LIT),
    *((bulb, "ffffff", "steel") for bulb in BULBS_OFF),
    ("35084_kappe_grun", "00ff00", "lamp_green_lit"),
    ("35079_kappe_gelb", "e87108", "lamp_amber"),
    ("35079_kappe_rot_2", "ff0000", "lamp_red"),
    ("35079_kappe_rot", "ff0000", "lamp_red_lit"),
    # The camera is black all over, its lens tube too.
    ("152522", "999999", "ft_black"),
)
# Share of light that passes the caps, and their index of refraction: near 1, so that the bulb is seen in its place.
CAPS, CAP_CLEAR, CAP_REFRACTION = ("lamp_green_lit", "lamp_amber", "lamp_red", "lamp_red_lit"), 0.8, 1.1


def _node_of(part: Part) -> str | None:
    return None if part.article.startswith(camera_station.NOT_OURS) else part.node


def _paint(part: Part, code: str) -> str | None:
    for article, of, colour in LAMPS:
        if article in part.article and code == of:
            return colour
    return None


def build(factory: bpy.types.Object, cad: Cad) -> None:
    cad.must_match(articles_with=(*camera_station.NOT_OURS, *(article for article, _, _ in LAMPS)))
    cad.station(camera_station.UNIT, factory, node_of=_node_of, paint=_paint)
    for cap in CAPS:
        shader = kit.material(cap).node_tree.nodes["Principled BSDF"]
        shader.inputs["Transmission Weight"].default_value, shader.inputs["IOR"].default_value = CAP_CLEAR, CAP_REFRACTION
    camera_station.build(factory)
