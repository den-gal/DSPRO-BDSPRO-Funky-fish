# DPS_DETAIL: small things on the delivery and pickup station

The delivery and pickup station comes from the 9 V CAD, which matches our 24 V station part for part.
Small things that our photos show are missing in the CAD: the "NFC" sticker on the red cover of the NFC reader; at the input bay the "24V" print on
the black lamp, its light and its silver sockets, and the plug that hangs in the yellow sensor; the gold mirrors over the colour sensor; the
light, rough ends of the bricks that stand upright, and the red pins that hold the TXT to two of them.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/detail_dps.py` |
| Part file | `factory_models/factory_24v/parts/dps_detail.glb` |
| Nodes | `DPS_DETAIL`, `nfc_sticker`, `nfc_field`, `nfc_lettering_0..3`, `nfc_wave_left_0..2` and `nfc_wave_right_0..2` with their `_shade`; `input_bay` with `input_lamp_24v`, `input_lamp_leak_1..2`, `input_lamp_socket_1..2`, `input_sensor_*`; `sensor_mirrors`, `brick_ends`, `brick_marks`, `txt_pin_1..2` with `txt_pin_prongs_1..2` |

## Dimensions and sources

| item | value | source |
|---|---|---|
| NFC cover (CAD node `DPSBTSmartController`) | top face x 136.2 to 196.2, y -343.4 to -283.4, z 115.6 mm | CAD |
| NFC sticker | x 151.8 to 181.0, y -330.1 to -321.2, round corners, pale rim of 0.45 round a silver field | photo 3, corners cut with the height of the cover, +-0.5 |
| NFC lettering and waves | chrome print, white above and dark below; letters 5.0 mm high and 14.6 mm wide together, three arcs each side (radii 2.7, 4.3, 6.1 mm) | photo 3, +-0.5 |
| Frame of the input bay | origin (0, -327.96, 107.41), leans back by 15 degrees; the front of the lamp is at y -7.5, its top at z 7.5 | CAD node `DPSLightBarriersLED` |
| "24V" print on the lamp | light grey, x 21.7 to 26.4, 10.1 mm long, reads top to bottom | photo 3, cut with the leaning front, +-0.4 |
| Line of light between lamp and cap | x 28.2, 0.5 mm wide, bright in the upper half | photo 3, +-0.4 |
| Mirrors over the colour sensor | two gutters of radius 8.7 round an axis along Y at x 113.7, z 117.4; old gold | lowest point of the back one in photos 1 and 3, gap 0.2 |
| Plug of the sensor | green, 4.6 mm wide, 11 mm below the sensor, with a grey lead that goes down and round | photo 3, +-0.5; lowest point of the lead in photos 1 and 3, gap 0.1 |
| Pins beside the TXT | radius 1.95 at x -1.8, y -336 and -291; only the two prongs of their end catch the light | photo 3, +-0.4 |
| Ends of upright bricks | two strips with the groove of the CAD brick between them, lighter than the sides, a round mark of radius 1.9 in each corner | photo 3, +-0.2 |

The FC/CE/WEEE marks are in the CAD. What else differs from the CAD is in `stations/dps.py` (`stations.md`).

## What is simplified or uncertain

- The shading of the chrome print has three steps (dark, grey, white), not a gradient.
- The lettering is Inter, the font that comes with Blender, thickened.
- The light of the lamp on the two round red bricks is not drawn: the bake traces it (`light.md`). It does not go out when the lamp does.
- The lamp of the output bay probably carries "24V" too. No photo shows its face, so it is not drawn.

## Open points

- None.
