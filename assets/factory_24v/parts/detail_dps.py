"""DPS_DETAIL: print on the delivery and pickup station that the 9 V CAD lacks.

The CAD of the station matches our photos part for part (bays, light
barriers, colour sensor, NFC cover, sign), so only two prints are drawn:
the NFC sticker on the red cover of the NFC reader (photos 01 and 03) and
the "24V" print on the lamp of the light barrier of the input bay (photo 03).
Coordinates are in the frame of the factory, measured on the CAD nodes named
next to them; this module does not touch CAD objects.
"""

import math

import bpy

import kit

# Top face of the red NFC cover, CAD node DPSBTSmartController: 60 x 60 mm, x[136.2,196.2] y[-343.4,-283.4], Z 115.6.
NFC_COVER_TOP = 115.6
# The FC/CE/WEEE marks of the CAD lie in a recess x[153.7,178.7] y[-318.4,-308.4] on that cover. In photo 03 the
# sticker sits about 1 mm in front of the recess, starts at its left edge and is a little wider: 27.5 x 9 mm.
STICKER_LOW = (153.7, -328.5)
STICKER_HIGH = (181.2, -319.5)
STICKER_THICKNESS = 0.2
NFC_LETTER_HEIGHT = 5.5
# Three radio arcs either side of the lettering (photo 03), read off the photo.
ARC_RADII = (1.4, 2.4, 3.4)
ARC_HALF_ANGLE_DEG = 55.0
ARC_GAP_FROM_CENTRE = 10.4

# Front face (-Y) of the lamp of the input light barrier, CAD node DPSLightBarriersLED: x[21.2,38.2] at Y -337.1,
# Z 98.2 to 116.6. Photo 03 shows "24V" in white along it, read bottom to top, in the left half of its black
# face, which the CAD shows from X 28.7 on.
LAMP_FRONT_Y = -337.1
LAMP_PRINT_CENTRE = (31.5, 107.5)
LAMP_PRINT_HEIGHT = 4.0


def nfc_sticker(parent: bpy.types.Object) -> None:
    (x_low, y_low), (x_high, y_high) = STICKER_LOW, STICKER_HIGH
    top = NFC_COVER_TOP + STICKER_THICKNESS
    kit.box("nfc_sticker", parent, (x_low, y_low, NFC_COVER_TOP), (x_high, y_high, top), "plc_label")
    centre_x, centre_y = (x_low + x_high) / 2, (y_low + y_high) / 2
    # The print is a heavy face and the built-in font is thin, so the lettering is laid four times, a stroke apart.
    for index, (dx, dy) in enumerate(((-0.22, 0.0), (0.22, 0.0), (0.0, -0.18), (0.0, 0.18))):
        kit.text(
            f"nfc_lettering_{index}", parent, "NFC", (centre_x + dx, centre_y + dy, top), NFC_LETTER_HEIGHT, "ft_dark_grey", depth=0.1
        )
    for side in (-1.0, 1.0):
        # The arcs open away from the lettering, like the waves of the NFC mark.
        hub = centre_x + side * (ARC_GAP_FROM_CENTRE - ARC_RADII[-1])
        for index, radius in enumerate(ARC_RADII):
            points = [
                (
                    hub + side * radius * math.cos(math.radians(angle)),
                    centre_y + radius * math.sin(math.radians(angle)),
                    top + 0.1,
                )
                for angle in (-ARC_HALF_ANGLE_DEG, -ARC_HALF_ANGLE_DEG / 2, 0.0, ARC_HALF_ANGLE_DEG / 2, ARC_HALF_ANGLE_DEG)
            ]
            kit.tube(f"nfc_wave_{'left' if side < 0 else 'right'}_{index}", parent, points, 0.35, "ft_dark_grey", sides=6, step=0.6)


def lamp_print(parent: bpy.types.Object) -> None:
    centre_x, centre_z = LAMP_PRINT_CENTRE
    # Standing on the -Y face, turned a quarter so it reads upwards as on the real lamp.
    kit.text(
        "input_lamp_24v",
        parent,
        "24V",
        (centre_x, LAMP_FRONT_Y - 0.05, centre_z),
        LAMP_PRINT_HEIGHT,
        "print_white",
        turn_deg=(90.0, -90.0, 0.0),
        depth=0.1,
    )


def build(factory: bpy.types.Object) -> None:
    detail = kit.group(
        "DPS_DETAIL",
        factory,
        "prints the 9 V CAD lacks: NFC sticker read off photos 01 and 03, '24V' print read off photo 03; "
        "seated on the CAD nodes DPSBTSmartController and DPSLightBarriersLED; sizes estimated from the photos",
    )
    nfc_sticker(detail)
    lamp_print(detail)
