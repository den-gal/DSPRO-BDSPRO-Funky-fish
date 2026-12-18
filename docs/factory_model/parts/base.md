# BASE: transport case tray, board, control plates and stickers

The real factory stands on the lower part of its transport case. A grey laminated board lies on hard foam
inside an aluminium case-maker profile. The model shows the case profile, the foam, the board, the two black
plates of the PLC corner and the plate in front of them, the fischertechnik logo sticker and the type label.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/base.py` |
| Part file | `factory_models/factory_24v/parts/base.glb` |
| Nodes | `BASE`; `case` (profile rings, `foam`, `board`), `plates` (`plc_plate_lower`, `plc_plate_upper`, `front_plate`, screws), `stickers` (`logo_*`, `type_label`) |

Coordinates are millimetres in the factory frame (X to the sorting line, Y to the back, Z up).
Other modules read these public constants of `base.py`: `TRAY_X`, `TRAY_Y`, `PLC_PLATE_TOP`, `UNDERSIDE_Z`.

## Dimensions and sources

| Item | Value | Source |
|---|---|---|
| Board size | 1140 x 740 mm | `studica_ft_industry_solutions_guide_2025.pdf`, "Dim. (LxWxH) 1.140 x 740 x 340" for 560840 |
| Board position | x -675 to 465, y -367 to 373 | photo 1, homography of the board corners against the TXT, warehouse, multi-processing and sorting line plates; +-10 to 15 mm |
| Board top, thickness | Z 63 (`kit.TRAY_TOP`), 5 mm | thickness: estimate from photo 5 |
| Case outside | 1190 x 790 mm, centred on the board | `studica_ft_training_factory_40_with_PLC_S7-1500_productsheet_EN.pdf`, storage and transport case |
| Case lower part height | 30 mm, underside at Z 37 (`UNDERSIDE_Z`) | `conrad_2273807_lernfabrik40_24V_productsheet_DS02.pdf`, case text ("Hoehe: 30 mm") |
| Profile width, lip above board | 13 mm, 4 mm | estimate from photos 1 and 5 |
| Foam between board and profile | 12 mm wide, top 5 mm below the board top | estimate from photos 1, 2 and 5 |
| PLC lower plate | x -669 to -412, y -98 to 358, 6 mm thick | photo 1 (homography) and photo 2; +-15 mm |
| PLC lower plate top | Z 69 (`PLC_LOWER_TOP`); the power board of electronics stands on it | photo 2 |
| PLC upper plate | x -655 to -484, y -40 to 300, top at Z 75 (`PLC_PLATE_TOP`); set back 14 mm from the lower plate, which leaves a ledge with two screws | photo 1 and photo 2; total height 12 mm kept from the earlier model |
| Front-left plate | x -669 to -440, y -266 to -90 (runs on under the PLC plates), 3 mm thick | photo 1 (homography) |
| Logo sticker | about 240 x 30 mm, centred on y -321, from x -640 | photo 1 (homography); same sticker seen from the side in photo 2 |
| Type label | 62 x 32 mm, centred at (428, -346) | photos 1 and 5; text read off photo 5 |

## What is simplified or uncertain

- The profile is a set of rounded rings with a dark line for the mitre seam at each corner. No steel ball corners, no handles of the case.
- The carry handle at the outer edge of the PLC plates belongs to the PLC part (`plc.py`), not to BASE.
- The split of the 25 mm per side into profile and visible foam is a guess. Photo 1 suggests the foam is wider at the front than at the sides.
- Plate outlines are good to about 15 mm only: the plates stand above the board, which adds parallax to the homography.
- The lettering uses Blender's built-in font, made bold by thickened strokes and italic by shear. It is not the brand typeface.
- The fish logo is reduced to a dark plate, a white fish shape and a red bar.
- The front-left plate stops at x -440, where the warehouse plate of the 9 V CAD begins. On the real factory the plate seems to reach x -400.
- The brief also described a second logo strip along the left edge. Photo 2 shows the same front-left sticker from the side, so there is only one.

## Open points

- Board colour: the studio lights make the board look cream and near white, but in photos 1 and 5 it is a mid neutral grey. Check again once the studio lighting is final.
- Steel ball corners of the case, if a photo shows them.
- The exact width of the front-left plate where it meets the warehouse plate.
