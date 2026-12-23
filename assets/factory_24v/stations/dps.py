"""DPS: the delivery and pickup station. The TXT controller and the joysticks of the 9 V factory have no node."""

import math

import bpy
import kit
from kit import FROM_PHOTOS, MM
from mathutils import Matrix, Vector

from stations import fittings
from stations.cad import Cad, Part

# Photo 3: the row of blocks below the output bay ends at x 226, one block earlier than in the CAD. A red plate
# closes it, and the red foot with the bar above it stands below the last block (15 mm to -X, +-1).
FOOT, FOOT_SHIFT = ("baustein_7_5_131", "verbindungsstuck_45_50"), Vector((-15.0, 0.0, 0.0))
# The red strips along the front edge of the plate and the front of the input bay sit further to -X in their grooves (photos 1 and 3,
# +-0.7).
SLID = {**dict.fromkeys(("Importiert1_1656", "Importiert1_1731", "Importiert1_1648"), Vector((-3.5, 0.0, 0.0))), "Importiert1_1673": Vector((-2.0, 0.0, 0.0))}
# Photos 1 and 3: the bricks at both ends of the bay of the colour sensor stand upright, with the end without a peg on top.
UPRIGHT = ("Schnitt-Rotation5_183", "Schnitt-Rotation5_184")
# Two more, a quarter turn round, hold the TXT: corners of their upper ends in photos 1 and 3, gaps up to 0.4. They stand in the middle of
# the grid holes at y -336 and -291. Their red pins are in parts/detail_dps.py.
TXT_BRICKS = ((3.6, -336.0, 78.1), (3.6, -291.0, 78.1))
END_UP, QUARTER = Matrix.Rotation(math.pi / 2, 4, "Y"), Matrix.Rotation(math.pi / 2, 4, "Z")
SENSOR_MIRRORS = ("38246_Bauplatte15x15_18", "38246_Bauplatte15x15_19")
NFC_READER = "161944-1"
END_PLATE = ((226.2, -343.0, 71.0), (229.9, -328.0, 101.0))
# The front of the reader is closed but for two slots (photo 3, +-0.5); the CAD shows its inside there.
READER_FRONT = ((136.3, -344.0, 102.2), (196.1, -343.3, 115.3))
READER_SLOTS = (((148.7, -344.02, 106.3), (153.7, -343.6, 107.0)), ((178.9, -344.02, 106.3), (183.8, -343.6, 107.0)))
LAMPS = {"DPSLightBarriersLED": "DPSLampInput", "DPSLightBarriersLED.001": "DPSLampOutput"}
SENSORS = ("DPSPhotoTransistor", "DPSPhotoTransistor.001")
# The outer bricks on both sides of the input bay have their groove on the other side (photos 1 and 3): it is filled up to the top of the
# bay, which leans back by 15 degrees. In the frame of the bay (parts/detail_dps.py).
BAY_AT, BAY_TILT_DEG = (0.0, -327.96, 107.41), -15.0
GROOVES = (((23.2, 13.3, 5.5), (26.15, 17.7, 7.49)), ((81.25, 13.3, 5.5), (84.2, 17.7, 7.49)))


def _middle(part: Part) -> Vector:
    """The middle of a brick of 15 mm; its peg looks out at +X."""
    return Vector((part.low.x + 7.5, part.middle.y, part.middle.z))


def _put(part: Part, turn: Matrix, at: Vector) -> Matrix:
    return Matrix.Translation(at * MM) @ turn @ Matrix.Translation(-_middle(part) * MM)


def _bricks(cad: Cad) -> list[Part]:
    """The bricks that stand upright, and those that hold the TXT."""
    brick = next(part for part in cad.parts if part.name == UPRIGHT[0])
    added = [brick.moved(_put(brick, QUARTER @ END_UP, Vector(at)), name=f"txt_brick_{index + 1}") for index, at in enumerate(TXT_BRICKS)]
    return [part.moved(_put(part, END_UP, _middle(part))) if part.name in UPRIGHT else part for part in cad.parts] + added


def _shift(part: Part) -> Vector | None:
    return FOOT_SHIFT if part.article in FOOT else SLID.get(part.name)


def _paint(part: Part, code: str) -> str | None:
    # Photos 1 and 3: the plates over the colour sensor carry its mirrors; their edges are dull and brownish.
    if part.article in SENSOR_MIRRORS:
        return "wire_brown"
    # Photo 3: no light edge shows below the red cover of the NFC reader.
    if part.article.startswith(NFC_READER) and code == "ffffff":
        return "ft_red"
    return None


def build(factory: bpy.types.Object, cad: Cad) -> None:
    cad.must_match(names=(*SLID, *UPRIGHT), articles=(*FOOT, *SENSOR_MIRRORS), articles_with=(NFC_READER,), nodes=(*LAMPS, *SENSORS))
    cad.parts = _bricks(cad)
    station = cad.station("DPS", factory, shift=_shift, paint=_paint)
    for name, corners, bevel in (("DPSEndPlate", END_PLATE, 0.4), ("DPSReaderFront", READER_FRONT, 0.3)):
        kit.box(name, station, *corners, "ft_red", bevel=bevel)["source"] = FROM_PHOTOS
    kit.boxes("DPSReaderSlots", station, READER_SLOTS, "hole_black")["source"] = FROM_PHOTOS
    fittings.lamps(cad, LAMPS)
    fittings.lit_caps(cad, SENSORS)
    bay = kit.group("DPSInputBay", station, FROM_PHOTOS, BAY_AT)
    bay.rotation_euler.x = math.radians(BAY_TILT_DEG)
    kit.boxes("DPSInputBay_grooves", bay, GROOVES, "ft_red")
