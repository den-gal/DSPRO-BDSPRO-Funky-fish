"""SLD: the sorting line."""

import math

import bpy
import kit
from kit import FROM_PHOTOS, MM
from mathutils import Matrix, Vector

from stations import fittings
from stations.cad import Cad, Part

# The place where the rod of each ejector leaves the barrel, mm. cylinders.py takes rod and piston out of the
# barrel; clevis, push plate and the guide axle with its end cap belong to the same moving body.
EJECTORS = {"SLDPistonWhite": -156.0, "SLDPistonRed": -216.0, "SLDPistonBlue": -276.0}
ROD_X, ROD_Z = 395.0, 123.1

# The guide axle of an ejector ends in a thin pin before its bearing (photo 3, +-0.5), where the CAD has a thick snap end, which goes
# back into the bearing here: (from x, to x, radius), mm.
GUIDE, GUIDE_BACK, GUIDE_PIN = "35087_rastachse_75", Vector((2.0, 0.0, 0.0)), (357.5, 362.0, 1.5)

# The compressor stands further back and to the right than in the CAD (three corners in photos 1 and 3, +-1.5). Its hose and plugs
# are where the photos show them, so the nipple keeps its front end and reaches back to the housing.
COMPRESSOR, HOUSING, COMPRESSOR_SHIFT = "SLDCompressor", "kompressor1", Vector((4.0, 8.7, -1.5))
NIPPLE, NIPPLE_FRONT = "Schnitt-Linear_austragen2_4", Vector((428.75, -22.3, 90.1))
NIPPLE_LONGER = Matrix.Translation(NIPPLE_FRONT * MM) @ Matrix.Diagonal((1.0, 1.68, 1.0, 1.0)) @ Matrix.Translation(-NIPPLE_FRONT * MM)

# Photos 1 and 3: at both light barriers across the belt the lamp stands on the +X side and the yellow sensor on
# the -X side, the other way round than in the CAD. Half a turn about the middle of the belt swaps them. The lamps then stand a little
# off (+-0.7).
LAMP_SHIFTS = {"SLDLightBarriersLEDEntry": Vector((2.2, 1.2, 0.0)), "SLDLightBarriersLEDSecond": Vector((-2.8, 0.0, 0.0))}
BARRIERS = {
    ("SLDLightBarriersLEDEntry", "SLDPhotoTransistorEntry"): (346.0, 91.6),
    ("SLDLightBarriersLEDSecond", "SLDPhotoTransistorSecond"): (346.0, -133.6),
}

LAMPS = {
    "SLDLightBarriersLEDEntry": "SLDLampEntry",
    "SLDLightBarriersLEDSecond": "SLDLampSecond",
    "SLDLightBarriersLEDWhite": "SLDLampWhite",
    "SLDLightBarriersLEDRed": "SLDLampRed",
    "SLDLightBarriersLEDBlue": "SLDLampBlue",
}
SENSORS = ("SLDPhotoTransistorEntry", "SLDPhotoTransistorSecond", "SLDPhotoTransistorWhite", "SLDPhotoTransistorRed", "SLDPhotoTransistorBlue")
# The floor of each bin has the colour of its workpieces (photos 1 and 3); in the CAD all three are red.
BIN_FLOORS = {"Importiert1_703": "ft_white", "Importiert1_705": "ft_blue"}
# Screw of the base plate (photo 1, +-2); no picture shows another one of this station.
SCREWS = ((427.8, -287.6),)

# Photo 3, corners cut with the height of the divider, +-1: two black bricks 15 x 15 x 5 stand one behind the other on the front
# left foot of the belt, their grooves upright and to the front, a red pin in the second; the CAD ends with the red brick below
# them. They are copies of another one of the CAD, whose groove lies.
FRONT_BLOCK, FRONT_BLOCK_OF = "SLDFrontBlock", "Importiert1_1008"
FRONT_BLOCK_AT = (Vector((322.0, -318.6, 123.5)), Vector((322.0, -309.7, 123.5)))
FRONT_PIN, FRONT_PIN_RADIUS = (322.3, -309.5, 131.0), 2.2
# Their upper ends (photo 3, +-0.3): paler than the sides, though less so in photo 1, with the round hole of the groove, open to the
# front, and a ring shaped pit on either side of it. Middle of the ends; half of their sides; radius of the hole and half the width of
# its opening; the pits.
FRONT_END_AT = ((322.0, -319.3, 131.05), (322.0, -309.6, 131.05))
END_HALF, END_HOLE, END_NECK = (7.5, 2.7), 2.2, 1.5
END_PITS, END_PIT_RADII = ((-5.0, 0.2), (5.0, 0.2)), (0.75, 1.3)
# The divider before the last bin ends with a red plate like the two others (photos 1 and 3), here 15 x 15.
FRONT_PLATE = ((327.4, -306.0, 115.7), (329.4, -291.0, 130.7))
# Bricks of the two front feet that stand a quarter turn from the CAD (photo 3): the black one at the bottom left about the way of
# the belt, its groove upright like that on the right; the red ones at the top about the upright, the groove of their side in front.
FEET_TURNED = {"Schnitt-Rotation5_17": "Y", "Importiert1_210": "Z", "Importiert1_77": "Z"}

# The tunnel over the colour sensor. Where the CAD has a mosaic of plates, photos 1 and 3 show no seam but that in the raised strip
# across the lid, so the front and the left side are drawn as one plate; the right side shows the seams of the CAD (photo 5). On the lid
# the strips beside the raised one are smooth, the rest is dull like bricks. In the middle of its front edge the lid is cut back.
TUNNEL_LEFT_OUT = (
    *("Importiert1_310", "Importiert1_21", "Importiert1_45", "Importiert1_157"),
    *("Importiert1_278", "Importiert1_682", "Importiert1_148", "Importiert1_347"),
    *("Importiert1_89", "Importiert1_262", "Importiert1_372", "Importiert1_654", "Importiert1_14", "Importiert1_317", "Importiert1_193"),
)
# Width of a seam between two plates, mm (photo 5: a dark line of 0.5 to 1 pixels).
SEAM = 0.25
TUNNEL_PLATES = {
    "SLDTunnelLeft": ((314.2, -81.0, 115.6), (318.2, 24.0, 160.6), "ft_red_plate"),
    **{
        f"SLDTunnelRight{index}": ((374.2, low + SEAM / 2, 115.6), (378.2, high - SEAM / 2, 160.6), "ft_red_plate")
        for index, (low, high) in enumerate(((-81.0, -51.0), (-51.0, -36.0), (-36.0, -21.0), (-21.0, -6.0), (-6.0, 24.0)), 1)
    },
    "SLDTunnelLidFront": ((316.2, -80.9, 158.0), (376.2, -51.0, 162.6), "ft_red"),
    "SLDTunnelLidFrontStrip": ((316.2, -51.0, 158.0), (376.2, -36.0, 162.6), "ft_red_plate"),
    "SLDTunnelLidBackStrip": ((316.2, -21.0, 158.0), (376.2, -6.0, 162.6), "ft_red_plate"),
    "SLDTunnelLidBack": ((316.2, -6.0, 158.0), (376.2, 24.0, 162.6), "ft_red"),
}
# Its front with the opening for the belt: outline (x, z), front and back.
TUNNEL_FRONT = (
    *((316.2, 115.7), (331.2, 115.7), (331.2, 130.6), (361.2, 130.6), (361.2, 115.7), (376.2, 115.7)),
    *((376.2, 162.6), (361.2, 162.6), (361.2, 160.9), (331.2, 160.9), (331.2, 162.6), (316.2, 162.6)),
)
TUNNEL_FRONT_Y, TUNNEL_BACK_Y = -83.0, -80.9

# At the back of the ejector cylinders ours has straight adapters (parts/pneumatics.py, photo 5) where the CAD has elbows.
EJECTOR_ELBOWS = ("Importiert1_246", "Importiert1_285", "Importiert1_76")
# Photo 3: seen from above, the hose between the two T-pieces runs straight along the belt, x 400 at y -34 to x 386 at y -85, so the
# elbow of the first T-piece points to the front and that of the second to the back; in the CAD both point up.
# (part, corner of the elbow, turn about X)
T_ELBOWS = (("Importiert1_359", (401.2, -28.5, 104.1), math.pi / 2), ("Importiert1_75", (386.3, -88.5, 104.1), -math.pi / 2))


# The red plate before the lamp at the start of the belt has no hole (photo 5). It is as thick as the pin of the lamp behind it is long; mm.
HOLED_PLATE, LAMP_PLATE = "Schnitt-Linear_austragen1_3", ((376.2, 69.0, 115.6), (381.0, 99.0, 130.6))


def _turned_elbows(cad: Cad) -> list[Part]:
    turns = {
        name: Matrix.Translation(Vector(corner) * MM) @ Matrix.Rotation(turn, 4, "X") @ Matrix.Translation(-Vector(corner) * MM)
        for name, corner, turn in T_ELBOWS
    }
    return [part.moved(turns[part.name]) if part.name in turns else part for part in cad.parts]


def _front_blocks(cad: Cad) -> list[Part]:
    of = next(part for part in cad.parts if part.name == FRONT_BLOCK_OF)
    return [of.moved(fittings.quarter(of, "Y", at), name=f"{FRONT_BLOCK}_{index}", node=FRONT_BLOCK) for index, at in enumerate(FRONT_BLOCK_AT)]


def _node_of(part: Part) -> str | None:
    if part.name in (*TUNNEL_LEFT_OUT, *EJECTOR_ELBOWS, HOLED_PLATE):
        return None
    return f"{part.node}Rod" if part.node in EJECTORS else part.node


def _is_guide(part: Part) -> bool:
    return part.article.startswith(GUIDE) and part.node in EJECTORS


def _shift(part: Part) -> Vector | None:
    if part.node == COMPRESSOR and part.article == HOUSING:
        return COMPRESSOR_SHIFT
    return GUIDE_BACK if _is_guide(part) else None


def _placed(part: Part) -> Part:
    if part.name == NIPPLE:
        return part.moved(NIPPLE_LONGER)
    return fittings.redrawn(part.moved(fittings.quarter(part, FEET_TURNED[part.name])) if part.name in FEET_TURNED else part)


def _paint(part: Part, code: str) -> str | None:
    return "ft_black" if part.node == FRONT_BLOCK else BIN_FLOORS.get(part.name)


def _tunnel(station: bpy.types.Object) -> None:
    for name, (low, high, colour) in TUNNEL_PLATES.items():
        # Round edges would draw a seam between two plates of the lid.
        kit.box(name, station, low, high, colour, bevel=0.0)["source"] = FROM_PHOTOS
    front = kit.group("SLDTunnelFront", station, FROM_PHOTOS, (0.0, TUNNEL_BACK_Y, 0.0))
    plate = kit.prism("SLDTunnelFront_plate", front, TUNNEL_FRONT, 0.0, TUNNEL_BACK_Y - TUNNEL_FRONT_Y, "ft_red_plate")
    plate.rotation_euler = (math.pi / 2, 0.0, 0.0)


def _front_ends(station: bpy.types.Object) -> None:
    (wide, deep), low = END_HALF, -math.sqrt(END_HOLE**2 - END_NECK**2)
    # From one side of the opening clockwise round the hole to the other.
    begin = math.atan2(low, -END_NECK)
    turn = math.atan2(low, END_NECK) - begin - 2.0 * math.pi
    hole = [(END_HOLE * math.cos(begin + turn * step / 20), END_HOLE * math.sin(begin + turn * step / 20)) for step in range(21)]
    outline = [(-wide, -deep), (-END_NECK, -deep), *hole, (END_NECK, -deep), (wide, -deep), (wide, deep), (-wide, deep)]
    for index, at in enumerate(FRONT_END_AT):
        end = kit.group(f"{FRONT_BLOCK}End{index + 1}", station, FROM_PHOTOS, at)
        # The groove of the CAD is narrower than the hole.
        kit.cylinder(f"{FRONT_BLOCK}End{index + 1}_hole", end, (0.0, 0.0, 0.0), (0.0, 0.0, 0.02), END_HOLE + 0.3, "hole_black", segments=20)
        kit.prism(f"{FRONT_BLOCK}End{index + 1}_top", end, outline, 0.0, 0.05, "brick_end")
        for number, (x, y) in enumerate(END_PITS):
            inner, outer = END_PIT_RADII
            for radius, high, colour in ((outer, 0.07, "hole_black"), (inner, 0.09, "brick_end")):
                kit.cylinder(f"{FRONT_BLOCK}End{index + 1}_pit{number + 1}", end, (x, y, 0.05), (x, y, high), radius, colour, segments=16)


def build(factory: bpy.types.Object, cad: Cad) -> None:
    cad.must_match(names=(*(name for name, _, _ in T_ELBOWS), *BIN_FLOORS, FRONT_BLOCK_OF, *FEET_TURNED, *TUNNEL_LEFT_OUT, *EJECTOR_ELBOWS, HOLED_PLATE, NIPPLE), nodes=(*EJECTORS, *LAMPS, *SENSORS, COMPRESSOR), articles_with=(GUIDE, HOUSING, fittings.COVER))
    cad.parts = [_placed(part) for part in (*_turned_elbows(cad), *_front_blocks(cad))]
    added = {f"{name}Rod": (cad.nodes[name]["parent"], (ROD_X, y, ROD_Z)) for name, y in EJECTORS.items()}
    station = cad.station("SLD", factory, node_of=_node_of, shift=_shift, new_nodes={**added, FRONT_BLOCK: ("SLD", tuple(FRONT_BLOCK_AT[0]))}, paint=_paint)
    fittings.lamps(cad, LAMPS)
    fittings.lit_caps(cad, SENSORS)
    fittings.screws(station, SCREWS)
    for pair, (x, y) in BARRIERS.items():
        middle = factory.matrix_world @ Matrix.Translation(Vector((x, y, 0.0)) * MM)
        for name in pair:
            shift = Matrix.Translation(LAMP_SHIFTS.get(name, Vector()) * MM)
            kit.move(bpy.data.objects[name], shift @ middle @ Matrix.Rotation(math.pi, 4, "Z") @ middle.inverted())
    bpy.data.objects[FRONT_BLOCK]["source"] = FROM_PHOTOS
    _front_ends(station)
    x, y, z = FRONT_PIN
    kit.cylinder("SLDFrontBlockPin", station, (x, y, z - 4.0), (x, y, z + 0.9), FRONT_PIN_RADIUS, "ft_red", segments=20)
    kit.cylinder("SLDFrontBlockPin_hole", station, (x, y, z + 0.9), (x, y, z + 0.92), 0.4 * FRONT_PIN_RADIUS, "hole_black", segments=16)
    _tunnel(station)
    for axle in (part for part in cad.parts if _is_guide(part)):
        rod = bpy.data.objects[f"{axle.node}Rod"]
        into = rod.matrix_world.inverted() @ station.matrix_world
        begin, end, radius = GUIDE_PIN
        ends = [into @ (Vector((x, axle.middle.y, axle.middle.z)) * MM) / MM for x in (begin, end)]
        kit.cylinder(f"{axle.node}GuidePin", rod, *ends, radius, "ft_black", segments=16)["source"] = FROM_PHOTOS
    kit.box("SLDLampPlate", station, *LAMP_PLATE, "ft_red", bevel=0.4)["source"] = FROM_PHOTOS
    kit.box("SLDFrontDividerPlate", station, *FRONT_PLATE, "ft_red_plate", bevel=0.4)["source"] = FROM_PHOTOS
