# BASE: transport case tray, board, control plates and stickers

The real factory stands on the lower part of its transport case. A grey laminated board lies on hard foam
inside an aluminium case-maker profile. The model shows the case profile, the foam, the board, the two black
plates of the PLC corner and the plate in front of them, the fischertechnik logo sticker and the type label.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/base.py` |
| Part file | `factory_models/factory_24v/parts/base.glb` |
| Nodes | `BASE`; `case` (`profile`, `case_floor`, `foam`, `foam_front/back/left/right`, `board`), `plates` (`plc_plate_lower`, `plc_plate_upper`, `front_plate`, screws), `stickers` (`logo_*`, `type_label`) |

Coordinates are millimetres in the factory frame (X to the sorting line, Y to the back, Z up).
Other modules read these public constants of `base.py`: `TRAY_X`, `TRAY_Y`, `UNDERSIDE_Z`, `PLC_LOWER`, `PLC_UPPER`,
`PLC_LOWER_TOP`, `PLC_PLATE_TOP`. "Photo-solved" below means a camera solved on the CAD stations; the
method and its errors are in the measurement notes of the model work (`measurements/from_photos.md`).

## Dimensions and sources

| Item | Value | Source |
|---|---|---|
| Board size | 1140 x 740 mm | `studica_ft_industry_solutions_guide_2025.pdf`, "Dim. (LxWxH) 1.140 x 740 x 340" for 560840 |
| Board position | x -675 to 465, y -367 to 373 | photo 1, homography of the board corners against the TXT, warehouse, multi-processing and sorting line plates; +-10 to 15 mm. The photo-solved cameras gave 1195 x 757 mm, but the left edge lies at the rim of the wide-angle photo 1, so the data sheet size is kept |
| Board top, thickness | Z 63 (`kit.TRAY_TOP`), 16 mm | photo 5: the vertical edge at the front right corner is 35 px long, 16 to 17 mm with the solved camera |
| Board colour | #9a9c98, satin | photos 1 and 5 compared with renders from the photo-solved views; the board renders about 9 % brighter than in photo 1 and inside the range of photo 5 (0.63 to 0.70) |
| Case outside | 1190 x 790 mm, centred on the board | `studica_ft_training_factory_40_with_PLC_S7-1500_productsheet_EN.pdf`, storage and transport case |
| Case lower part height | 30 mm, underside at Z 37 (`UNDERSIDE_Z`) | `conrad_2273807_lernfabrik40_24V_productsheet_DS02.pdf`, case text ("Hoehe: 30 mm") |
| Profile width, lip above board | 10 mm, 4 mm | width: profile to foam is 20 : 29 px in photo 1 (front edge) and 95 : 140 in photo 2 (right edge); lip: estimate |
| Profile section | wide outer ridge, narrow groove, inner ridge, step down to the foam | shape from photos 1, 2 and 5, heights are estimates |
| Profile colour | `aluminium_profile`, satin | photos 1, 2, 5: bright on all four sides. The full metal `aluminium` mirrored the dark room and turned the long sides dark grey |
| Foam strips between board and profile | 15 mm wide, top 5 mm below the board top, 1 mm dark gap to the board | photos 1, 2 and 5 |
| Foam strips end before the board corners | 29 mm; the inside of the case shows there | photo 1, both front corners (28 to 30 mm); the back corners are taken to be the same |
| Foam colour | `case_foam` #434446 | photos 1, 2 and 5 (sRGB 64 to 93) |
| Black area under the PLC (`PLC_LOWER`) | x -669 to -480, y -126 to 340, top at Z 69 (`PLC_LOWER_TOP`) | photo-solved photos 1 and 2: right edge x -480, front y -117 +-5, back about +340; left edge +-15. Front set 9 mm further forward to carry the front screws |
| Upper PLC plate (`PLC_UPPER`) | x -655 to -508, y -126 to 212, top at Z 75 (`PLC_PLATE_TOP`) | the seam between the plates cannot be seen; outline fitted around the screws and the PLC carrier (y -135 to +200). Total height 12 mm: estimate |
| Screws on the upper plate | x -573 at y +196, +39, -118 | photo 2, photo-solved, +-5 mm |
| Screws on the inner ledge of the lower plate | x -496 at y +227, +70 | photo 1, photo-solved, +-5 mm |
| Front-left plate | x -669 to -400, y -278 to -120, 3 mm thick | photo-solved photos 1 and 2: x -675 to -400, y -278 to -117, +-5 mm (+-15 at the left edge) |
| Caps on the front plate | black domes, 15 mm wide, 3 mm high | photo 1: 27 px where the 270 mm plate has 465 px; height: estimate |
| Logo sticker | lettering x -625 to -427, centred on y -333, on clear film | top-down video; film: photos 1 and 2, only its gloss shows |
| Type label | 62 x 32 mm, centred at (428, -346) | photos 1 and 5; text read off photo 5 |

## What is simplified or uncertain

- The profile is one section swept round the case with mitred corners. No steel ball corners, no handles of the case.
- The carry handle at the outer edge of the PLC plates belongs to the PLC part (`plc.py`), not to BASE.
- The foam is smooth; the photos show a fine grain. The board has no brushed grain either.
- Near the left edge of the board every measurement has +-15 mm.
- The two-level split under the PLC is not measured: only the outline of the black area is.
- The lettering uses Blender's built-in font, made bold by thickened strokes and italic by shear. It is not the brand typeface.
- The fish logo is built from two arcs, a red line and the word in Blender's font.
- The front-left plate reaches x -400 as measured. The warehouse base plate of the 9 V CAD starts further left than on our factory, so the right end of the plate runs inside that CAD plate. Both are black, so the overlap does not show.
- The brief also described a second logo strip along the left edge. Photo 2 shows the same front-left sticker from the side, so there is only one.

## Open points

- Steel ball corners of the case, if a photo shows them.
- Board and case size are settled: 1140 x 740 and 1190 x 790 mm from the data sheets; the built meshes have exactly these sizes.
  The top-down video (frame 43) fits a rim of 1190 x 790 with 2 px of error and one of 1195 x 757 with 10 px.
