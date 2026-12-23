"""SSC: the sensor station with the pan-tilt camera, on top of the oven. camera_station.py gives it its joints."""

import math
from collections.abc import Sequence

import bmesh
import bpy
import kit
from kit import FROM_PHOTOS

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
    # The camera is black all over: its lens tube dull, its housing greyer than the bricks and without their marks (photo 3).
    ("152522", "999999", "lens_tube"),
    *(("152522", code, "camera_housing") for code in ("404040", "000000", "666666")),
)
# Share of light that passes the caps, and their index of refraction, that of clear plastic: in photo 3 the tops of three caps
# are white with the window. Those of the lit ones are full of light, and the ribs inside the amber one catch it.
CAPS, CAP_REFRACTION = {"lamp_green_lit": 0.2, "lamp_amber": 0.45, "lamp_red": 0.6, "lamp_red_lit": 0.3}, 1.5
# The motor of the tray stands 13 mm before the lit red lamp, which makes its round red front glow (photos 1 and 3): a dome in a round
# recess, with a hot spot. Front of the motor (x and z from .. to, y), middle of the dome, and its rings as (radius, colour); mm, +-0.7.
MOTOR_FRONT = "Importiert9_17"
MOTOR_FACE, MOTOR_DOME = ((-36.1, -6.5), 185.4, (228.9, 254.4)), (-21.3, 242.9)
MOTOR_RINGS = ((8.4, "lamp_red_rim"), (6.4, "lamp_red_dome"), (4.4, "lamp_red_lit"))
MOTOR_SPOT = (1.1, "glow_red_near", (-23.4, 242.4))

# A cap from its holder to its top: two corners, mm.
Cap = tuple[tuple[float, float, float], tuple[float, float, float]]
GREEN: Cap = ((-36.3, 234.0, 265.6), (-21.3, 249.0, 277.6))
AMBER: Cap = ((-36.3, 211.5, 265.6), (-21.3, 226.5, 277.6))
RED: Cap = ((-36.3, 189.0, 265.6), (-21.3, 204.0, 277.6))
RED_FRONT: Cap = ((-28.8, 159.0, 228.1), (-13.8, 174.0, 240.1))
# What of the light inside is seen on the faces of a cap, as flat ellipses: middle and half axes along the face (from the middle of the
# side, from the holder up; on the top along X and Y), from the dim edge to the burnt out middle. Photos 1 to 3, +-1.
Spot = tuple[float, float, float, float]
GREEN_GLOW: tuple[tuple[str, Spot, Spot], ...] = (
    ("lamp_green_mid", (0.0, 7.4, 7.2, 6.4), (0.0, 0.0, 7.4, 7.4)),
    ("lamp_green_light", (0.0, 8.0, 6.3, 6.2), (0.0, 0.0, 6.6, 6.6)),
    ("lamp_green_pale", (0.0, 8.6, 5.2, 5.9), (0.0, 0.0, 5.6, 5.6)),
    ("lamp_white_hot", (0.0, 9.2, 3.8, 5.4), (-0.4, -0.3, 4.3, 4.3)),
)
# The bulb of the red one lies along Y: from the front it is a bright streak from top to bottom (photo 1), from the side two spots, one
# above the other (photo 2). (colour, on the front and back, on the other two sides, on the top)
RED_GLOW: tuple[tuple[str, Spot | None, Spot | None, Spot | None], ...] = (
    ("glow_red_near", (-1.2, 9.0, 2.7, 6.4), (0.6, 7.2, 3.4, 4.6), (-1.2, -3.0, 2.6, 8.2)),
    ("glow_red_core", (-1.2, 9.6, 2.0, 6.0), None, (-1.2, -3.6, 1.9, 7.8)),
    ("lamp_red_hot", (-1.2, 10.2, 1.4, 5.4), (0.6, 9.9, 2.4, 1.7), (-1.2, -4.2, 1.35, 7.2)),
    ("lamp_red_hot", None, (0.6, 5.7, 2.0, 1.5), None),
)
# The dark bulbs show through their caps. The tops have five ribs on the inside, along X, and the light runs along the edges.
AMBER_BULB: Spot = (0.0, 6.4, 1.2, 4.4)
RED_BULB: Spot = (-0.6, 6.6, 1.7, 2.0)
RIB_PITCH, RIB_HALF = 2.3, (5.2, 0.62)
# Holes for the plugs on the side of the warehouse, silver inside (photo 2). Middle of a holder in Y, height; how far they lie from it.
SOCKETS, SOCKET_Z, SOCKET_SIDE, SOCKET_X = (241.5, 219.0, 196.5), 262.1, 5.0, -36.3
# "24V" on the black holders of the two red lamps (photos 1 and 3): left edge of the letters, front, height of the middle.
PRINTS = {"MPOLEDRed": (-34.6, 189.0, 260.2), "MPOLEDRedFront": (-27.1, 159.0, 222.4)}
PRINT_HEIGHT = 3.4


def _node_of(part: Part) -> str | None:
    return None if part.article.startswith(camera_station.NOT_OURS) else part.node


def _paint(part: Part, code: str) -> str | None:
    if part.name == MOTOR_FRONT:
        return "lamp_red_near"
    for article, of, colour in LAMPS:
        if article in part.article and code == of:
            return colour
    return None


def _in(node: str, factory: bpy.types.Object, name: str) -> bpy.types.Object:
    """A group below a node that keeps the frame of the factory."""
    group = kit.group(name, factory, FROM_PHOTOS)
    kit.adopt(group, bpy.data.objects[node])
    return group


def _on_faces(name: str, parent: bpy.types.Object, cap: Cap, front: Spot | None, side: Spot | None, top: Spot | None, out: float, colour: str) -> None:
    """An ellipse on the front and the back of a cap, one on its other two sides, and one on its top, this far before them."""
    (x0, y0, z0), (x1, y1, z1) = cap
    x, y, half = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 + out
    turn = [2 * math.pi * step / 20 for step in range(20)]
    built = bmesh.new()

    def face(points: Sequence[tuple[float, float, float]]) -> None:
        built.faces.new([built.verts.new(point) for point in points])

    def flat(spot: Spot) -> list[tuple[float, float]]:
        middle, up, wide, high = spot
        return [(middle + wide * math.cos(angle), min(z0 + up + high * math.sin(angle), z1)) for angle in turn]

    if front is not None:
        face([(x + u, y - half, z) for u, z in flat(front)])
        face([(x + u, y + half, z) for u, z in reversed(flat(front))])
    if side is not None:
        face([(x + half, y + u, z) for u, z in flat(side)])
        face([(x - half, y + u, z) for u, z in reversed(flat(side))])
    if top is not None:
        middle_x, middle_y, wide, deep = top
        face([(x + middle_x + wide * math.cos(angle), min(max(y + middle_y + deep * math.sin(angle), y0), y1), z1 + out) for angle in turn])
    kit.add(name, parent, kit.from_bmesh(name, built), colour)


def _dark_cap(name: str, parent: bpy.types.Object, cap: Cap, bulb: tuple[Spot, str], rib: str, edge: str) -> None:
    """What shows on a cap whose lamp is off: its bulb, the ribs of its top, and light along its edges."""
    _on_faces(f"{name}_bulb", parent, cap, bulb[0], bulb[0], None, 0.04, bulb[1])
    (x0, y0, z0), (x1, y1, z1) = cap
    x, y, (long, wide) = (x0 + x1) / 2, (y0 + y1) / 2, RIB_HALF
    kit.boxes(f"{name}_ribs", parent, [((x - long, y + RIB_PITCH * step - wide, z1), (x + long, y + RIB_PITCH * step + wide, z1 + 0.04)) for step in (-2, -1, 0, 1, 2)], rib)
    lines = [((x0 - 0.05, y0 - 0.05, z), (x1 + 0.05, y0 + 0.4, z + 0.4)) for z in (z0, z1 - 0.35)] + [((x0 - 0.05, y0 - 0.05, z), (x0 + 0.4, y1 + 0.05, z + 0.4)) for z in (z0, z1 - 0.35)]
    kit.boxes(f"{name}_edges", parent, lines, edge)


def _lamp_light(factory: bpy.types.Object) -> None:
    green = _in("MPOLEDGreen", factory, "MPOLEDGreenLight")
    for step, (colour, side, top) in enumerate(GREEN_GLOW, 1):
        _on_faces("MPOLEDGreen_core" if step == len(GREEN_GLOW) else f"MPOLEDGreen_glow_{step}", green, GREEN, side, side, top, 0.04 * step, colour)
    # The foot of the cap is lime (photo 2): there the light comes through the most plastic.
    (x0, y0, z0), (x1, y1, _) = GREEN
    kit.boxes("MPOLEDGreen_foot", green, [((x0 - 0.03, y0 - 0.03, z0), (x1 + 0.03, y1 + 0.03, z0 + 2.4))], "lamp_green_foot")

    front = _in("MPOLEDRedFront", factory, "MPOLEDRedFrontLight")
    for step, (colour, *spots) in enumerate(RED_GLOW, 1):
        _on_faces("MPOLEDRedFront_spots" if step == len(RED_GLOW) else f"MPOLEDRedFront_glow_{step}", front, RED_FRONT, *spots, 0.04 * step, colour)

    _dark_cap("MPOLEDOrange", _in("MPOLEDOrange", factory, "MPOLEDOrangeLight"), AMBER, (AMBER_BULB, "lamp_amber_bulb"), "wire_brown", "lamp_amber_edge")
    _dark_cap("MPOLEDRed", _in("MPOLEDRed", factory, "MPOLEDRedLight"), RED, (RED_BULB, "plc_wire_red"), "belt_cord", "ribbon_mark")


def _sockets(factory: bpy.types.Object) -> None:
    built = bmesh.new()
    turn = [2 * math.pi * step / 14 for step in range(15)]
    for y, z in ((middle + side * SOCKET_SIDE, SOCKET_Z) for middle in SOCKETS for side in (-1, 1)):
        rim, inside = ([built.verts.new((SOCKET_X + deep, y - radius * math.cos(angle), z + radius * math.sin(angle))) for angle in turn] for radius, deep in ((1.75, -0.03), (0.75, 0.35)))
        for index in range(14):
            built.faces.new((rim[index], rim[index + 1], inside[index + 1], inside[index]))
    kit.add("MPOLED_sockets", _in("MPOLEDGreen", factory, "MPOLEDSockets"), kit.from_bmesh("MPOLED_sockets", built, smooth=True), "plc_screw")


def _motor_front(factory: bpy.types.Object) -> None:
    group = _in("MPOEncoderMotor", factory, "MPOMotorFrontLight")
    (x0, x1), y, (z0, z1) = MOTOR_FACE
    # The CAD has raised marks there; the front of ours is smooth.
    kit.boxes("MPOMotorFront_plate", group, [((x0, y - 0.1, z0), (x1, y + 0.1, z1))], "lamp_red_near")
    for step, (radius, colour, (x, z)) in enumerate((*((radius, colour, MOTOR_DOME) for radius, colour in MOTOR_RINGS), MOTOR_SPOT), 1):
        kit.cylinder(f"MPOMotorFront_ring_{step}", group, (x, y, z), (x, y - 0.1 - 0.04 * step, z), radius, colour, segments=28)


def _prints(factory: bpy.types.Object) -> None:
    for node, (x, y, z) in PRINTS.items():
        kit.text(f"{node}_24v", _in(node, factory, f"{node}Print"), "24V", (x, y - 0.05, z), PRINT_HEIGHT, "terminal_grey", (90.0, 0.0, 0.0), align="LEFT", depth=0.1)


def build(factory: bpy.types.Object, cad: Cad) -> None:
    cad.must_match(names=(MOTOR_FRONT,), articles_with=(*camera_station.NOT_OURS, *(article for article, _, _ in LAMPS)))
    cad.station(camera_station.UNIT, factory, node_of=_node_of, paint=_paint)
    _lamp_light(factory)
    _sockets(factory)
    _motor_front(factory)
    _prints(factory)
    for cap, clear in CAPS.items():
        shader = kit.material(cap).node_tree.nodes["Principled BSDF"]
        shader.inputs["Transmission Weight"].default_value, shader.inputs["IOR"].default_value = clear, CAP_REFRACTION
    camera_station.build(factory)
