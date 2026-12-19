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
Other modules read these public constants of `base.py`: `TRAY_X`, `TRAY_Y`, `UNDERSIDE_Z`, `PLC_LOWER`, `PLC_UPPER`,
`PLC_LOWER_TOP`, `PLC_PLATE_TOP`. "Photo-solved" below means a camera solved on the CAD stations; the
method and its errors are in the measurement notes of the model work (`measurements/from_photos.md`).

## Dimensions and sources

| Item | Value | Source |
|---|---|---|
| Board size | 1140 x 740 mm | `studica_ft_industry_solutions_guide_2025.pdf`, "Dim. (LxWxH) 1.140 x 740 x 340" for 560840 |
| Board position | x -675 to 465, y -367 to 373 | photo 1, homography of the board corners against the TXT, warehouse, multi-processing and sorting line plates; +-10 to 15 mm. The photo-solved cameras gave 1195 x 757 mm, but the left edge lies at the rim of the wide-angle photo 1, so the data sheet size is kept |
| Board top, thickness | Z 63 (`kit.TRAY_TOP`), 5 mm | thickness: estimate from photo 5 |
| Board colour | #9a9c98, satin | photos 1 and 5 compared with renders from the photo-solved views; the board renders about 9 % brighter than in photo 1 and inside the range of photo 5 (0.63 to 0.70) |
| Case outside | 1190 x 790 mm, centred on the board | `studica_ft_training_factory_40_with_PLC_S7-1500_productsheet_EN.pdf`, storage and transport case |
| Case lower part height | 30 mm, underside at Z 37 (`UNDERSIDE_Z`) | `conrad_2273807_lernfabrik40_24V_productsheet_DS02.pdf`, case text ("Hoehe: 30 mm") |
| Profile width, lip above board | 13 mm, 4 mm | estimate from photos 1 and 5 |
| Foam between board and profile | 12 mm wide, top 5 mm below the board top | estimate from photos 1, 2 and 5 |
| Black area under the PLC (`PLC_LOWER`) | x -669 to -480, y -126 to 340, top at Z 69 (`PLC_LOWER_TOP`) | photo-solved photos 1 and 2: right edge x -480, front y -117 +-5, back about +340; left edge +-15. Front set 9 mm further forward to carry the front screws |
| Upper PLC plate (`PLC_UPPER`) | x -655 to -508, y -126 to 212, top at Z 75 (`PLC_PLATE_TOP`) | the seam between the plates cannot be seen; outline fitted around the screws and the PLC carrier (y -135 to +200). Total height 12 mm: estimate |
| Screws on the upper plate | x -573 at y +196, +39, -118 | photo 2, photo-solved, +-5 mm |
| Screws on the inner ledge of the lower plate | x -496 at y +227, +70 | photo 1, photo-solved, +-5 mm |
| Front-left plate | x -669 to -400, y -278 to -120, 3 mm thick | photo-solved photos 1 and 2: x -675 to -400, y -278 to -117, +-5 mm (+-15 at the left edge) |
| Logo sticker | about 240 x 30 mm, centred on y -321, from x -640 | photo 1 (homography); same sticker seen from the side in photo 2 |
| Type label | 62 x 32 mm, centred at (428, -346) | photos 1 and 5; text read off photo 5 |

## What is simplified or uncertain

- The profile is a set of rounded rings with a dark line for the mitre seam at each corner. No steel ball corners, no handles of the case.
- The carry handle at the outer edge of the PLC plates belongs to the PLC part (`plc.py`), not to BASE.
- The split of the 25 mm per side into profile and visible foam is a guess. Photo 1 suggests the foam is wider at the front than at the sides.
- Near the left edge of the board every measurement has +-15 mm.
- The two-level split under the PLC is not measured: only the outline of the black area is.
- The lettering uses Blender's built-in font, made bold by thickened strokes and italic by shear. It is not the brand typeface.
- The fish logo is reduced to a dark plate, a white fish shape and a red bar.
- The front-left plate reaches x -400 as measured. The warehouse base plate of the 9 V CAD starts further left than on our factory, so the right end of the plate runs inside that CAD plate. Both are black, so the overlap does not show.
- The brief also described a second logo strip along the left edge. Photo 2 shows the same front-left sticker from the side, so there is only one.

## Open points

- Steel ball corners of the case, if a photo shows them.
- Board size: settle 1140 x 740 (data sheet) against 1195 x 757 (photos) with a photo that shows the left edge undistorted.
  The top-down video (frame 43, four corners of the case rim) fits a rim of 1190 x 790 with 2 px of error and one of
  1195 x 757 with 10 px: the side ratio of the data sheet holds, the photo figure does not. The video cannot tell the
  scale (a thesis gives 1160 x 770, the same ratio); that needs a ruler.
