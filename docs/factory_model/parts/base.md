# BASE: case, board, plate of the control parts and stickers

The factory stands on the lower part of its transport case. A grey laminated board lies on hard foam inside an
aluminium profile. One long black plate carries the PLC, from the back to the front.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/base.py`; positions in `assets/factory_24v/layout.py` |
| Part file | `factory_models/factory_24v/parts/base.glb` |
| Nodes | `BASE`; `case` (`profile`, `case_floor`, `foam`, `foam_front/back/left/right`, `board`), `plates` (`control_plate`, `control_plate_cap_1..7`), `stickers` (`logo_*`, `type_label`) |

## Dimensions and sources

| Item | Value | Source |
|---|---|---|
| Board | 1140 x 740 mm, x -675 to 465, y -367 to 373, top at z 63 | industry solutions guide 2025 p13; place: photo 1 |
| Board thickness | 16 mm | estimate from one photo |
| Case, lower part | 1190 x 790 x 30 mm, centred on the board, underside at z 37 (`layout.CASE_UNDERSIDE`) | product sheet of the case |
| Profile | 10 mm wide: a round ridge of 5 mm, a dark groove of 3.4 mm, a thin ridge of 1.6 mm at the foam; its top is 4 mm above the board | photo 2, left edge: 65, 45 and 20 px; heights are estimates |
| Foam strips | 15 mm wide, 5 mm below the board; they end 29 mm before the corners of the board | photos 1 and 2 |
| Control plate | x -656 to -399, y -261 to 353, top at z 75 (+-2) | front: photo 1; back: photo 1 and the video; the front right cap in photos 1 and 2 gives z 73 |
| Tongue of the plate under the handle | to x -667, y -49 to 98 | knobloch/sps-01; width by eye |
| Caps on the plate | black domes of 14.6 mm, 15 mm from the edges; three more beside the carrier | photos 1 and 2, video (+-2); height: estimate |
| Logo sticker | word from x -609 to -458, base line at y -322; box with the fish 29.5 x 12.3 mm at (-435.5, -319.5) | photos 1 and 2 (+-4) |
| Type label | 51 x 29 mm at (434.7, -344.5) | photo 1, four corners (+-2) |

## What is simplified or uncertain

- The profile is one section round the case with mitred corners, without steel corners and handles.
- The foam and the board are smooth; the photos show a fine grain.
- Photo 2 puts the outer edge of the plate 12 mm further in than photo 1 and the video. It shows the edge in its
  corner, where the camera is least certain, so the other two are used.
- The lettering is Blender's font, not the brand typeface.
