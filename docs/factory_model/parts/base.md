# BASE: case, board, plate of the control parts and stickers

The factory stands on the lower part of its transport case. A silver laminated board lies on hard foam inside a frame of
bright aluminium. One long black plate carries the PLC, from the back to the front.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/base.py`; positions in `assets/factory_24v/layout.py` |
| Part file | `factory_models/factory_24v/parts/base.glb`, about 32 300 triangles, 21 000 of them the foam strips |
| Nodes | `BASE`; `case` (`profile`, `case_floor`, `foam`, `foam_front/back/left/right`, `board`), `plates` (`control_plate`, `control_plate_cap_1..8`, `control_plate_dust`), `stickers` (`logo_*`, `type_label`, `simatic_label`) |

## Dimensions and sources

| Item | Value | Source |
|---|---|---|
| Board | 1140 x 740 mm, x -672.6 to 467.4, y -364.4 to 375.6 (+-1.5) before the turn, top at z 63 | industry solutions guide 2025 p13; place: its four edges in photo 1 and the video |
| Board thickness | 16 mm | estimate from one photo |
| Case, lower part | 1190 x 790 mm, x -696.9 to 493.1, y -390.6 to 399.4 (+-1) before the turn; underside at z 37 (`layout.CASE_UNDERSIDE`), 30 mm high (z 67) and a rim 5.4 mm above that | size: product sheet of the case; place: the distance of the lip from the edge of the board at three bars, photos 1 to 3 |
| Turn of case and board | -0.21 degrees (left end to the back) about the middle of the case: `CASE_TURN_DEG`, on the node `case` | the front, back and left edge of the board in photo 1 and the video, +-0.07 |
| Frame | 10.5 mm wide. Its top falls to the inside: an outer edge at z 72.4, a thin step, a band with a second step, a groove, a lip at z 68.8 at the foam. Under the lip a slot, a hollow wall with a rib at z 52, and a flange that reaches 22 mm in | the light and dark lines along the front, right and back bar in photos 1 to 3, unrolled with the cameras; two views of one bar give height and place, +-0.5 |
| Foam strips | 13.7 mm wide between lip and gap, 2.8 mm above the board (+-0.5), up to the lip at the frame, 2 mm black gap at the board, none at the back; lumps of 0.2 to 0.4 mm. They end 29 mm before the corners of the board; left and right a gap for the hand, y -94 to 100 | photos 1 to 3, as the frame; corners: photo 1 |
| Control plate | x -656 to -399, y -261 to 353, top at z 75 (+-2) | front: photo 1; back: photo 1 and the video; the front right cap in photos 1 and 2 gives z 73 |
| Tongue of the plate under the handle | to x -670.5, y -49 to 98 | knobloch/sps-01; width by eye |
| Caps on the plate | black domes of 14.6 mm: four at the corners, 15 mm from the edges, and four beside the carrier; the left four stand in one line | photos 1 and 2, video (+-3); height: estimate |
| Dust on the plate | short dark threads all over; white specks only beside the carrier, in heaps along its foot and round the caps | photo 2 |
| Logo sticker | word from x -619 to -459, base line at y -327; behind it the box with the fish, 31 x 12 mm; film 207 x 31 mm | photo 1 and the video (+-1.5); shape: vector logo in the TXT 4.0 manual, page 1 |
| Type label | 51 x 29 mm at (434.7, -344.5) | photo 1, four corners (+-2) |
| Label at the back | 48 mm wide, back edge at y 339.5, x -220 to -172; the word SIMATIC, 5 mm high, to be read from the back | photo 2 and the video (+-1) |
| Colours | `tray_laminate`, `sticker_film`, `black_plate`, `case_*` and `logo_*` in `kit.PALETTE` | places away from shadows in photos 1, 2 and 3 against traced pictures from the same cameras |

## What is simplified or uncertain

- The board is brushed from front to back. The lines show in photo 3 where a lamp is mirrored; the model has none.
- The colour of the board is a compromise: in photo 1 it is up to 1.4 times too bright at the front left, in photo 2 a little too
  dark. The light of the model is not that of the lab at every place.
- The film of the logo sticker has the colour of the board and shows only by its edges, as in the photos.
- The frame has no steel ball corners, and its bars meet in plain mitred corners. The foam has lumps, but not the fine grain of
  the photos.
- No data sheet shows the rim of 5.4 mm above the 30 mm of the product sheet; it probably sits inside the lid when the case is closed.
- The channel below the lip is darker at the gap for the hand than in photo 1, where a lamp shines into it.
- The real board measures about 1137 x 736.5 mm in photo 1; the size of the guide is kept.
- What stands on the board is not turned with it: photos 1 and 2 give the places of the stations and of the stickers.
- The adapter board of the warehouse hides the front half of the label at the back in every picture. Its depth (29 mm) is
  an estimate, and there may be more text.
- The small word in the fish and the text of the labels are Blender's font.
