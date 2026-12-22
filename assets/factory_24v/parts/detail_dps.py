"""DPS_DETAIL: print on the delivery and pickup station that the 9 V CAD lacks.

The NFC sticker on the red cover of the NFC reader (photos 1 and 3) and the "24V" print on the lamp of the light
barrier of the input bay (photo 3). Coordinates are in the frame of the factory, measured on the CAD nodes named next
to them. Everything else that differs from the CAD is in stations/dps.py.
"""

import math

import bpy

import kit

# Top face of the red NFC cover, CAD node DPSBTSmartController: x[136.2,196.2] y[-343.4,-283.4], Z 115.6.
NFC_COVER_TOP = 115.6
# Corners of the sticker in photo 3, cut with that height: x 151.8 .. 181.0, y -330.1 .. -321.2, +-0.5.
STICKER_LOW, STICKER_HIGH = (151.8, -330.1), (181.0, -321.2)
STICKER_CORNER = 1.8
STICKER_THICKNESS = 0.2
# Photo 3: the print fills the sticker, "NFC" 14 mm wide between three arcs on either side.
NFC_LETTER_HEIGHT, NFC_WIDTH = 4.6, 14.5
ARC_RADII = (1.8, 3.0, 4.2)
ARC_HALF_ANGLE_DEG = 50.0
ARC_HUB_FROM_CENTRE = 7.6

# Front face (-Y) of the lamp of the input light barrier, CAD node DPSLightBarriersLED: x[21.2,38.2] at Y -337.1,
# Z 98.2 to 116.6. Photo 3, cut with that face: "24V" stands at x 25.9, reads top to bottom, 12.5 mm long.
LAMP_FRONT_Y = -337.1
LAMP_PRINT_CENTRE = (25.9, 110.8)
LAMP_PRINT_HEIGHT = 4.8


def nfc_sticker(parent: bpy.types.Object) -> None:
    (x_low, y_low), (x_high, y_high) = STICKER_LOW, STICKER_HIGH
    top, r = NFC_COVER_TOP + STICKER_THICKNESS, STICKER_CORNER
    outline = [
        (x + r * math.cos(math.radians(start + turn)), y + r * math.sin(math.radians(start + turn)))
        for x, y, start in ((x_high - r, y_high - r, 0), (x_low + r, y_high - r, 90), (x_low + r, y_low + r, 180), (x_high - r, y_low + r, 270))
        for turn in (0, 30, 60, 90)
    ]
    kit.prism("nfc_sticker", parent, outline, NFC_COVER_TOP, top, "plc_label")
    centre_x, centre_y = (x_low + x_high) / 2, (y_low + y_high) / 2
    # The print is a heavy face and the built-in font is thin, so the lettering is laid four times, a stroke apart.
    for index, (dx, dy) in enumerate(((-0.3, 0.0), (0.3, 0.0), (0.0, -0.22), (0.0, 0.22))):
        letters = kit.text(
            f"nfc_lettering_{index}", parent, "NFC", (centre_x + dx, centre_y + dy, top), NFC_LETTER_HEIGHT, "ft_dark_grey", depth=0.1, shear=0.2
        )
        along = [vertex.co.x / kit.MM for vertex in letters.data.vertices]
        letters.scale.x = NFC_WIDTH / (max(along) - min(along))
    for side in (-1.0, 1.0):
        # The arcs open away from the lettering, like the waves of the NFC mark.
        hub = centre_x + side * ARC_HUB_FROM_CENTRE
        for index, radius in enumerate(ARC_RADII):
            points = [
                (hub + side * radius * math.cos(angle), centre_y + radius * math.sin(angle), top + 0.1)
                for angle in (math.radians(ARC_HALF_ANGLE_DEG * share) for share in (-1.0, -0.5, 0.0, 0.5, 1.0))
            ]
            kit.tube(f"nfc_wave_{'left' if side < 0 else 'right'}_{index}", parent, points, 0.4, "ft_dark_grey", sides=6, step=0.6)


def lamp_print(parent: bpy.types.Object) -> None:
    centre_x, centre_z = LAMP_PRINT_CENTRE
    # Standing on the -Y face, turned a quarter so it reads downwards as on the real lamp.
    kit.text(
        "input_lamp_24v",
        parent,
        "24V",
        (centre_x, LAMP_FRONT_Y - 0.05, centre_z),
        LAMP_PRINT_HEIGHT,
        "print_white",
        turn_deg=(90.0, 90.0, 0.0),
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
