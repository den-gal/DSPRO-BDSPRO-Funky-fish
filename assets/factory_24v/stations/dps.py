"""DPS: the delivery and pickup station. The TXT controller and the joysticks of the 9 V factory have no node."""

import bpy
from mathutils import Vector

import kit
from kit import FROM_PHOTOS
from stations.cad import Cad, Part

# Photo 3: the row of blocks below the output bay ends at x 226, one block earlier than in the CAD. A red plate
# closes it, and the red foot stands below the last block (15 mm to -X, +-1).
FOOT, FOOT_SHIFT = "baustein_7_5_131", Vector((-15.0, 0.0, 0.0))
SENSOR_MIRRORS = ("38246_Bauplatte15x15_18", "38246_Bauplatte15x15_19")
END_PLATE = ((226.2, -343.0, 71.0), (229.9, -328.0, 101.0))


def _shift(part: Part) -> Vector | None:
    return FOOT_SHIFT if part.article == FOOT else None


def _paint(part: Part, code: str) -> str | None:
    # Photo 3: axles and the housing of the colour sensor are black.
    if code == "666666":
        return "ft_black"
    # Photos 1 and 3: the window over the colour sensor has mirrors where the CAD has two red plates.
    if part.article in SENSOR_MIRRORS:
        return "brass"
    # Photo 3: no light edge shows below the red cover of the NFC reader.
    if part.article.startswith("161944-1") and code == "ffffff":
        return "ft_black"
    return None


def build(factory: bpy.types.Object, cad: Cad) -> None:
    station = cad.station("DPS", factory, shift=_shift, paint=_paint)
    plate = kit.box("DPSEndPlate", station, *END_PLATE, "ft_red", bevel=0.4)
    plate["source"] = FROM_PHOTOS
