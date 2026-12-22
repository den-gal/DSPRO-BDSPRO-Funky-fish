# Measurements from the five reference photos

## Apply these changes to the model (second pass)

| object | model now | measured | error | verdict |
|---|---|---|---|---|
| PLC module row, CPU end (y) | 286 | +183 | +-12 | Correct by -103 mm |
| PLC module row, server-module end (y) | -16 | -119 | +-12 | Correct by -103 mm |
| PLC module fronts, top edge | - | x -495, z 194 | x +-8, z +-10 | New data |
| PLC module fronts, bottom edge | - | x -578, z 176 | x +-8, z +-10 | New data |
| PLC lean | 74 deg back from upright | about 77 deg | +-8 deg | Confirmed |
| PLC carrier, inner (+x) edge | x -484 | about -490 | +-15 | Confirmed |
| PLC carrier, outer (-x) edge | x -633 | about -590 or further out (hidden) | lower bound only | Cannot be determined |
| PLC carrier, y range | -38 .. 290 | about -135 .. +200 | +-20 | Move by the same -100 mm as the row |
| Raspberry Pi case (black box behind the HBW rack) | (-458, 326) | centre (-355, 315), about 85 x 62 mm, top at z 115 | +-10 | Correct by +103 mm in x |
| HBW adapter board | (-310, 328) | No green board is visible there in photo 1; the black box and the router stand in that place | - | Probably wrong. Remove it or move it; its true place cannot be determined |
| Router | (-179.5, 194) | front face (LEDs, toward -y) at y = 209; x from -214 or less (the left side is hidden by the rack) to -164; top at z 176 | +-8 | Close: x confirmed (centre about -190); the front face is at y 209. If the model's 194 is the centre, the router is about 10-15 mm too far forward |
| TXT 4.0 | (-44, -298) | (-44, -305), 95 x 85 mm | +-8 | Confirmed |
| Other adapter boards (SSC, VGR, SLD, MPO) | as in the model | not measured yet | - | To follow |
| Board 1140 x 740 | - | My pass gave 1195 x 757 | - | Not resolved (see below) |

### How the PLC row was settled
Photo 2's scale is not the problem. The ruler is the 13 module seams on the top front edge of the I/O modules: in photo 2 they run from pixel (844, 1002) to (1441, 1008). On the plane z = 194 these give y +85.6 and -112.2, a length of 197.8 mm against the true 195 mm (+1.4 %). So photo 2's scale is right to within about 2 %.

The 358 mm of the first pass came from wrong end points at the base of the row. The left end there is a dark block that sits in front of the CPU and is not part of the 302 mm row.

The ends of the row:
- The CPU/IO seam is at y +85.
- The server-module end is at y -112 - 7 = -119.
- The CPU end is at -119 + 302 = +183. The CPU's left edge in photo 2 gives +167 to +175, which agrees.

Independent check in photo 1:
- I projected the seam at (-495, +85, 194) into photo 1. It lands at pixel (612, 701), where the label column of the first I/O module begins in the photo (about 606, 705).
- The CPU's back top corner, projected the same way, falls within about 15 px of the photo.

Against the HBW rack (front upright y -96 .. -81, back upright y 159 .. 174):
- The CPU end (+183) is level with the back face of the back upright, about 10 mm behind it.
- The server-module end (-119) is about 23 mm in front of the front upright.

I also tried forcing photo 2's focal length to other values (1600 to 1900 px). Its fit to the CAD points got much worse (RMS 20-36 px, against 5.7 px), and the row ends barely moved. So the focal length of 2172 px stays.

### Behind the HBW rack (photo 1, with the photo 2 ties)
From left to right (in -x .. +x):
- The power board with 6 green LEDs, from (-535, 289) to (-478, 291), z 86.
- The black box, top corners at (-396, 347), (-391, 285) and (-311, 274), top at z 109-121. This is the Raspberry Pi case. Its foot at z = 71 seen in photo 1 is about (-420, 404) .. (-359, 286); that foot reading is rough.
- In front of the box, a white rounded device with grey cables.
- The rack.
- The white router, at x -214 .. -164 and y 209, standing about 105 mm tall.
- To the right of the router, only cables and a small green PCB corner at about pixel (1150, 605).

No 128 x 87 green adapter board is visible behind the rack. Photo 5 cannot settle this, because the rack blocks the view of that region.

### Black plates under the PLC
- The front-left plate (top at Z = 71) spans x -675 .. -400, y -278 .. -117, +-5 mm.
- Under the PLC there are two screw rows:
  - x = -573, at y +196, +39 and -118 (photo 2). The spacing is 157 mm, so the y values have about +-5 mm error.
  - x = -496, at y +227 and +70 (photo 1).
- The black area right of the PLC ends at x -480 (photo 1).

I could not see the plate seams under the PLC, so the split between the two plates is not settled. Black continues from y -117 up to about +340.

### Board
The board's X length is still 55 mm too long (1195 against 1140). The left edge lies at the far edge of the ultra-wide photo 1, so it is the suspect. I have not yet re-solved photo 1 with radial distortion; it has only 6 points, and the PLC seams are not yet in its fit. Until that is done, use the data-sheet size (1140 x 740 mm, case 1190 x 790 mm). The type label, logo and plate readings near the left edge carry an extra +-15 mm.

## First pass (kept for reference; the table above supersedes it)

Factory frame in mm (X right, Y back, Z up). Render views use world Z = (factory Z - 37) / 1000.
All scripts are in /dev/shm/factory_24v_work/photogrammetry/.

## Measure a new pixel (one command)

Now `assets/factory_24v/verify/locate.py` ([verify.md](../verify.md)). The scripts below are gone.

    cd /dev/shm/factory_24v_work/photogrammetry
    uv run --no-project --with numpy --with opencv-python-headless python measure.py N u v Z          # ray of photo N meets plane z=Z
    uv run --no-project --with numpy --with opencv-python-headless python measure.py N1 u1 v1 N2 u2 v2 # triangulate (more photos allowed)

The tool prints x, y, z, the ray gap (for triangulation) and the spread for a 3 px pick error.
Helper tools:
- ortho.py N Z out.png [x0 x1 y0 y1 mm/px grid]: top-down orthophoto on plane Z with a mm grid. Read board-level items off it directly.
- around.py x,y,z 1,2,3: crops around a 3D guess in several photos, for picking.
- line3d.py: a 3D edge from two image lines.
- edges.py N out.png: CAD overlay check.
- solve.py N --free f: re-solve a camera from corr_pN.json.
- views.py: prints the --view strings.

## Cameras

All cameras are pinhole with the principal point at the centre and no distortion (k1 = k2 = 0); the fits did not need them. The roll is what Blender's track-to camera cannot reproduce; it is small everywhere.

| photo | --view (eye / target / lens) | f px | RMS | reference points | quality |
|---|---|---|---|---|---|
| 1 | photo_01=-0.106,-0.442,0.671/-0.131,0.174,-0.117/16.0 | 982 | 2.4 px, n=6 | SLD plate FR top corner, HBW sign, MPO green and red LEDs, HBW front plate edge (point and line) | Good: the plates overlay within about 5 px everywhere. Ultra-wide shot (HFOV 97 deg). Roll +2.0 deg. |
| 2 | photo_02=-1.105,-0.013,0.543/-0.220,0.006,0.077/35.3 | 2172 | 5.6 px, n=16 | HBW rack tops, MPO LEDs, far HBW rod (4 pts), worm axle, near rod end; ties to photo 1 (Raspberry Pi case corners, LED row ends) | Fair. f and distance trade off (f moved 1791..2435 between solutions). Scale near the PLC is uncertain by up to about 15 %. Roll -0.8 deg. |
| 3 | photo_03=0.088,-0.833,0.568/0.059,0.060,0.119/32.4 | 1989 | (chamfer fit only) | automatic red-outline fit | Front plates fit within about 5 px. At the back it disagrees with photo 1 by about 30 mm (frame corner, router). Do not trust it behind y = +150. |
| 4 | photo_04=-0.198,-0.303,0.282/0.170,0.578,-0.015/13.7 | 843 | 3.8 px, n=4 | HBW sign, MPO LEDs, HBW rack top | Weak: few points, ultra-wide, low view. Use for looks only. |
| 5 | photo_05=0.909,-0.011,0.567/0.028,-0.005,0.094/31.5 | 1933 | 2.9 px, n=10 | SLD plate near-edge corners (4), FSC plate corner and back edge, HBW rack tops (2), MPO red LED | Good: plate outlines fit across the whole board. |

Corrections found while solving:
- The HBW rack front uprights end at z = 295.6, not 310.6. Only the back upright reaches 310.6.
- The small sign above the MPO in photos 1 and 4 is "Sensor Unit", not the CAD MPOSign. I removed it from the correspondences.

Station offsets: within the plates that are visible, no station shows a consistent offset larger than about 5 px (about 3-5 mm).

Render check: a 16-sample render of these five views was started into photogrammetry/renders/ (the log is there). The 50 % blends are not made yet. Expected misfit from the missing roll: about 2 deg in photo 1, under 1 deg elsewhere.

## Objects

Key: C = confirms the model, X = corrects the model, ? = cannot be determined from these photos.

| item | measured | method, uncertainty | vs model |
|---|---|---|---|
| Board (grey panel) edges | x -710 .. +485, y -372 .. +385 | Orthophotos at Z=63 from photos 1, 3 and 5; the photos agree to +-8 mm on each edge | - |
| Aluminium frame | outer x -745 .. about +515, y about -397 .. +400; inner edge = board edge (about 25-35 mm wide) | Orthophoto; frame top height unknown (about 69). +-10 mm | - |
| Front-left black plate (top Z=71) | x -675 .. -400, y -278 .. -117 | Orthophoto of photo 1 at Z=71. +-5 mm (the back edge is +-10) | - |
| PLC plate screws (front side) | x -573, y +196 / +39 / -118 | Photo 2 at Z=71. +-5 mm in x; y has photo 2's scale error | - |
| PLC plate screws (back side) | x -496, y +227 / +70 | Orthophoto of photo 1 at Z=71. +-5 mm | - |
| PLC module fronts, top edge | x -504 at y +200 to x -486 at y -150, z about 194 | Two-plane intersection, photos 1 and 2. +-10 mm | - |
| PLC module fronts, bottom edge | x -583 at y +200 to x -572 at y -150, z about 176 | Same method. +-10 mm | - |
| PLC lean | about 77 deg back from upright (the front rises 19 mm over 83 mm in x) | From the two edges; the angle is +-8 deg | C (model: 74 deg) |
| PLC carrier footprint | x about -590 .. -480 | Between the screw rows and the front bottom edge. +-15 mm | C for x (model: x -633 .. -484); the outer edge may be 40 mm further in, uncertain |
| Ends of the module row | at the base, y +207 (CPU end) .. -151 (front end), x -548, z 71 | Photo 2 only. Length 358 mm, which fits CPU + 13 modules + server module. The y position is uncertain by +-30 mm (photo 2 scale) | X? (model: y -38 .. 290). The photo puts the row about 100 mm further forward. The front end is hidden by the HBW crane in photo 1, so this needs one more check. |
| Handle cutout | - | not measured | ? |
| Power board LED row | 6 LEDs from (-535, 289, 88) to (-478, 291, 85) | Triangulated, photos 1 and 2; ray gap under 1 mm. +-5 mm | - |
| Raspberry Pi case, top corners | (-396, 347, 116), (-391, 285, 109), (-311, 274, 121) | Triangulated, photos 1 and 2; gaps 1-9 mm | Centre about (-355, 315), about 85 x 62 mm, top z about 115 (+-8). X: model (-458, 326) is about 100 mm too far left. Please check that the black box behind the HBW rack is the Pi. |
| Router (white) | front face toward -y (LEDs on the front, near the +x edge); top front edge at x about -250 .. -190, y about 185 .. 235, z 170-200 | Photos 1, 3 and 4 disagree by 30-40 mm (photo 3 is weak at the back) | C to within about 30 mm (model (-179.5, 194)); the exact value cannot be determined yet |
| TXT 4.0 | top corners (-90, -261), (7, -266), (-92, -348), (-3, -347) at z 95 (assumed) | Photo 1, plane z=95. Centre (-44, -305), about 95 x 85 mm. +-8 mm (the assumed height adds +-5) | C (model (-44, -298), 7 mm apart) |
| Type label (board, Z=63) | x about 410 .. 465, y -335 .. -365 | Orthophotos of photos 1, 3 and 5. +-8 mm | - |
| Logo "fischertechnik" (board) | x -630 .. -430 (the text, then a logo box from -475 to -430), y -318 .. -340 | Orthophoto of photo 1. +-8 mm | - |
| Blue compressors | one near the SLD back (orthophoto footprint about x 370-450, y 15-65); one in front-right of the VGR (about x 60-140, y -165 .. -230) | Orthophoto at Z=63 only; their tops are high, so the true footprint is smaller and moved toward the camera. +-25 mm | ? (still rough) |
| Adapter boards (5) | - | not measured yet | ? |
| Yellow-framed signs | not triangulated yet; labels seen: High-Bay Warehouse, Sensor Unit, Multi Processing Station, Vacuum Gripper Robot, Sorting Line, Delivery and Pickup Station | - | ? |

Main error sources:
- Photo 2's scale, which affects the PLC y positions.
- Photo 3's error at the back.
- Pick error of 3 px, which is 2-5 mm in most places.

## From the top-down video (started, not finished)

Work dir: /dev/shm/factory_24v_work/video/. Scripts there: vcrop.py (crop a frame with a pixel grid), rect.py (focal length and true aspect of a rectangle from its 4 image corners), vcam.py (frame cameras).

Orientation in the frames: image up = +X, image right = -Y. The PLC is at the bottom (-X) and the logo at the bottom right (-X, -Y).

Board size (item 2), settled in favour of the data sheet:
- In frame 43, the sharpest frame (Laplacian variance 1551), I picked the 4 outer corners of the case by hand: TL (68, 226), TR (513, 139), BR (536, 910) and BL (90, 843). Each pick is good to about 2 px.
- From the vanishing points of the case edges (principal point assumed at the centre): f = 596 px, tilt 16.6 deg, true long/short ratio 1.485.
- The data sheet gives 1190/790 = 1.506. My earlier photo measurement (1257 x 797) gives 1.58, which this rules out.
- With 2 px corner picks, the ratio is about +-0.02. So the data sheet (tray 1140 x 740, case 1190 x 790) is right.
- My earlier left-edge numbers from photo 1 (board x -710, frame -745) are about 35 mm too far left. This is distortion at the edge of the ultra-wide photo 1. The model's TRAY_X (-675, 465) stands.
- The same edge error applies, in part, to the photo 1 orthophoto readings near the left edge (front-left plate x -675, logo). Treat them as +-15 mm until they are re-measured from the video.

Frame cameras (vcam.py):
- Frame 43 is posed by PnP on the 4 case corners.
- The other frames are registered to frame 43 by an ORB homography, with 1200-2000 inliers on frames 49, 55, 135, 157 and 239.
- BUG: the PnP took the mirror solution (the eye comes out at Z = -930), so the poses are not yet usable. Fix: take the other IPPE solution, or flip the sign so the camera sits above the board. The camera is about 1 m above the board, near X +200, Y -125.

Not done (items 1 and 3-7):
- the orthophotos (Z = 63, 85 and the PLC front height);
- the X/Y of the adapter boards, Pi, router, TXT, PLC row, carrier outer edge, handle, plates and seam, screws, compressors, valves, stickers and the white disc;
- the station offsets and the MPO board against the saw tower;
- the cable routes (measurements/cable_routes_from_video.md was not written);
- the motion log (measurements/motion_from_video.md was not written);
- the top-down render check.

The 5-view photo render was stopped, and the 50 % blends with the photos were never made.

## Top-down video against the model (2026-12-19)

Scripts: `tools/topview/`, since removed. Camera of frame 43 from the case corners (residual 1.4 to 3.2 px;
eye at x -62, y -302, 1050 mm above the table; the earlier "mirror solution" is fixed). 83 frames stacked to one
picture. Video and model were cut through the same camera onto a plane and compared on a 10 mm grid.
Resolution about 2 mm per pixel, readings good to about 5 mm.

Agrees within 5 mm: front plate (edges y -274, x -671), base plate of the warehouse, router, left edge of the CPU (y 238).

Corrected in the model:
- TXT controller: centre y -310 (was -298).
- Logo sticker: lettering x -625 to -427, centre y -333 (was 18 mm further left, 12 mm further in, and 10 % too small).

Seen, not changed (the video is not sharp enough to give a number that is better than the photos):
- (Settled, see "Official top-down photo" below: the plate is right, the grey band is a ribbon cable.) The base plate of the gripper station ends at about y -35; the model (9 V CAD) has it to y +56. Between y +50 and
  +10, x 140 to -30, the video shows grey tray with a strip of adapter boards. Either the 24 V plate is narrower or it
  is turned by a quarter. Measure on site.
- The PLC row ends at about y -113 (bracket to -131); the model ends at -95 (-122). The left edge agrees, so the
  real row is about 15 mm longer.
- The sign of the warehouse stands about 15 mm further out (+y) and 23 mm further to the front (-x).
- The green terminal board left of the CPU is about 36 mm wide and reaches to x -571; the model has 18 mm and two pieces.
- A grey bar lies along the left edge at y 362 to 375, x -430 to -590; the model has nothing there.

Tried and dropped: finding the shift of each part by correlating edge pictures. The peak was not distinct
(the base, which is fixed by construction, came out 15 mm off).

## Official product photo against the model (2026-12-19)

Photo `560841_model.jpg` of the fischertechnik product page (in `/dev/shm/factory_24v_work/ref/product_560841/`, not in
the repository): the 24 V factory on its bare board, without case and without the PLC modules, seen from the front
right corner. Script since removed. Three board corners are visible; the fourth
is the cut of the two back edges, of which the right one shows only 80 px. The board (1140 x 740) is rectified to a top
view for two readings of that edge (slope 0.30 from the DIN rail, 0.37 read directly). Only what lies on the board is
true to place; the readings differ by up to 8 mm between the two.

| Edge on the board | Photo | Model |
|---|---|---|
| Warehouse plate, front (-x) | -388 to -393 | -391 |
| Warehouse plate, right (-y) | -259 to -267 | -264 |
| Gripper plate, front (-x) | -32 to -35 | -32 |
| Gripper plate, right (-y) | -199 to -202 | -203 |
| Sorting line plate, right (-y) | about -309 | -309 |
| Front plate, back edge (+x) and right edge (-y) | -400, -277 | -400, -278 |
| Logo lettering | x -635 to -415, centre y about -335 | x -625 to -427, centre y -333 |

So the plates stand where the 9 V CAD has them, within the 5 to 8 mm this photo gives, and the board sits where
`base.py` put it. The logo agrees with the correction made from the video. The back (+y) edge of the gripper plate,
which the video put in question, is hidden in this photo.

The photo is also the best view we have of the empty PLC carrier (DIN rail, the two plate levels, the plug field).
The other two product photos show the 9 V version and help nothing.

## Official top-down photo against the model (2026-12-19)

`official_560840_plc_1302x968.jpg` (fischertechnik webshop, 560840; in `/dev/shm/factory_24v_work/ref/high_quality/`,
not in the repository): the factory with PLC in its open case, from above, about 1 mm per pixel. Camera from the four
outer corners of the case (script since removed): focal length 1650 px, residual 0.7 px, eye 1.8 m up. Photo and
model were cut through that camera as for the video.

- All station plates, the front plate and the board lie inside the model's outlines at the scale of the overview.
- Gripper station: the back (+y) edge of its plate is at y +53 (model +56). The adapter board on it shows from
  x -38 to +88 along the plate's back edge (model -39 to +89). The video's "bare tray from y +10 to -35" is a wide grey
  ribbon cable that lies on the plate along x, from about y +3 to -38, and runs on toward the sorting line.
  **The model does not have this cable there**: its ribbons reach the board from the back. That is the one visible
  difference in this region; it belongs to `cables`/`electronics`.
- PLC: the module row starts at y +102 (model +104) and ends at about -111 (model -104); CPU with bus adapter
  94 mm wide (model 93). The row is 5 to 10 mm longer than the model, at the limit of the reading; the video said 15.
- The logo of this unit sits further left (x about -650 to -520) than on ours. The model follows our unit.

Other pictures of the set: `official_554868_fabrik` (the version without PLC, from the sorting line side) shows the
gripper plate, its board, the two vacuum cylinders, valve and compressor in close view, and black struts that tie the
station plates to each other; `official_560840_sps` shows the PLC and the adapter boards of the back row from the
warehouse side. Both are good for detail, neither was measured.

