# DPS_DETAIL: prints on the delivery and pickup station

The delivery and pickup station comes from the 9 V CAD, which matches our 24 V station part for part.
Two prints that our photos show are missing in the CAD: the "NFC" sticker on the red cover of the NFC reader and the white "24V" print on the black lamp of the light barrier of the input bay.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/detail_dps.py` |
| Part file | `factory_models/factory_24v/parts/dps_detail.glb` |
| Nodes | `DPS_DETAIL`, `nfc_sticker`, `nfc_lettering_0..3`, `nfc_wave_left_0..2`, `nfc_wave_right_0..2`, `input_lamp_24v` |

## Dimensions and sources

| item | value | source |
|---|---|---|
| NFC cover (CAD node `DPSBTSmartController`) | top face x 136.2 to 196.2, y -343.4 to -283.4, z 115.6 mm | CAD |
| NFC sticker | x 151.8 to 181.0, y -330.1 to -321.2, round corners, light silver | photo 3, corners cut with the height of the cover, +-0.5 |
| NFC lettering and waves | letters 4.6 mm high and 14.5 mm wide together, three arcs each side (radii 1.8, 3.0, 4.2 mm) | photo 3, +-0.5 |
| "24V" print on the lamp (CAD node `DPSLightBarriersLED`) | white, at x 25.9, z 110.8, letters 4.8 mm high, reads top to bottom | photo 3, cut with the front face, +-0.5 |

The FC/CE/WEEE marks are in the CAD. What else differs from the CAD is in `stations/dps.py` (`stations.md`).

## What is simplified or uncertain

- The silver print with its white edge is a flat light grey.
- The lettering is the built-in font of Blender, laid four times a fraction of a millimetre apart to look bold.
- The lamp of the output bay probably carries "24V" too. No photo shows its face, so it is not drawn.

## Open points

- None.
