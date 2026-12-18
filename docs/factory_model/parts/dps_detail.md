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
| NFC cover (CAD node `DPSBTSmartController`) | top face 60 x 60 mm, x 136.2 to 196.2, y -343.4 to -283.4, z 115.6 mm | CAD, measured read-only |
| FC/CE/WEEE marks | already in the CAD as a recess x 153.7 to 178.7, y -318.4 to -308.4 | CAD; photo 03 shows them embossed in red, as drawn |
| NFC sticker | 27.5 x 9 x 0.2 mm, x 153.7 to 181.2, y -328.5 to -319.5, light silver | photos 01 and 03; size scaled from the recess beside it, estimate |
| NFC lettering and waves | capital height 5.5 mm, three arcs each side (radii 1.4, 2.4, 3.4 mm), dark grey | photo 03, estimate |
| Lamp of the input light barrier (CAD node `DPSLightBarriersLED`) | x 21.2 to 38.2, front face at y -337.1, z 98.2 to 116.6 mm; black face from x 28.7 | CAD, measured read-only |
| "24V" print | capital height 4 mm, centre x 31.5, z 107.5, reads bottom to top, white | photo 03, size estimated |

## Checked and found in the CAD already

Compared with photos 01 and 03, the occupancy plan p15 and factory components p9 to p10:
input bay and output bay with their light barriers (lamps lit by `stations.py`), the colour sensor, the red NFC cover with its FC/CE/WEEE marks, and the sign "Delivery and Pickup Station" (text and place are right).
No yellow fischertechnik warning plate is visible on our station in the photos, so none is drawn.

## What is simplified or uncertain

- The NFC sticker is a flat box with square corners; the real one has round corners and a silver print with a white edge.
- The lettering is Blender's built-in font, laid four times a fraction of a millimetre apart to look bold.
- The lamp of the output bay (`DPSLightBarriersLED.001`) probably carries "24V" too; no photo shows its face, so it is not drawn.

## Open points

- The sign has a yellow frame on all four sides and bold lettering on the real station (photo 03); the CAD sign has the yellow edge on top only. This holds for every station sign.
