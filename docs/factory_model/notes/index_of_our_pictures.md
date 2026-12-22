# Index of our reference pictures, by part

> Raw notes of a research agent, 2026-12-22, for the second model. Not edited. Paths in `/dev/shm` are scratch and may be
> gone. The files are in `own/` of the archive `picture_research`
> (`uv run python -m datasets.fetch`). "The model" here is the first model.

Made 2026-12-22 from pictures looked at one by one. Factory frame in mm: X to the sorting line, Y to the back, Z up, tray at 63.

- **[X]** contradicts the current model or its pages. **[C]** confirms it. **[?]** not settled.
- Whose factory a picture shows matters: **OURS** = photos, video, pan-tilt frames. **VENDOR** = another unit; the layout is alike, details may differ.
- Distances without a source are read by eye from the picture named and good to 10 to 20 %. Coordinates from `ORTHO/` are good to about 6 mm.

## Short names of paths

| short | path |
|---|---|
| `P1`..`P5` | datasets/external/factory_photos/photo_01..05.jpg (OURS, 2212x1661). P1 front, wide; P2 from the PLC side (-X); P3 front; P4 low, front left; P5 from the sorting line side (+X; use only y > 500, people above) |
| `V43` | /dev/shm/factory_24v_work/ref/video/frames/f_0043.jpg (OURS, top down, sharpest video frame; people at the rim) |
| `F/` | /dev/shm/factory_24v_work/v2/research/own/frames/ (OURS, camera of the factory, 320x240) |
| `OW/` | /dev/shm/factory_24v_work/agent_frames/frames/NNNN.jpg (OURS, order of 2026-11-30) |
| `HQ/` | /dev/shm/factory_24v_work/ref/high_quality/ (VENDOR) |
| `PDF/` | /dev/shm/factory_24v_work/v2/research/own/pdf/ (page renders; section 15 gives PDF and page) |
| `UP/` | /dev/shm/factory_24v_work/v2/research/own/up/ (enlarged crops) |
| `PAIR/` | /dev/shm/factory_24v_work/v2/research/own/pairs/ (left: real frame, right: current model) |
| `MODEL/` | /dev/shm/factory_24v_work/v2/research/own/model_same_view/ (`model_photo_0N.jpg`: current model from the places of P1..P5) |
| `ORTHO/` | /dev/shm/factory_24v_work/v2/research/own/ortho/ (our frames cut on the plane z = NN, 0.5 mm/px, 50 mm grid; `real_zNN`, `model_zNN`). True to place only for things AT that height |

Warnings for `HQ/`:

- `official_24v_factory_lab_*` and `official_560841_tablet_detail` show the 9 V factory. Do not use them.
- `didactic_dps_electronics_1386x803.png` is misnamed: it shows the SORTING LINE. `official_560841_electronics_closeup` is the board of the sorting line.
- `mpo_*`, `hbw_1388x766`, `vgr_1321x1063` and the didactic sorting line are single 24 V training models: mechanics good, position of boards differs from the factory.
- `official_560840_sps` is an older PLC carrier (open end, one wire slot per module). Its ribbons are right, its carrier is not ours.

## Best picture per question

| question | look at |
|---|---|
| where things lie between gripper board, aisle and sorting line board | `ORTHO/real_z86.jpg` beside `ORTHO/model_z86.jpg` |
| route of the ribbon stack | `UP/photo2_ribbons.jpg`, `UP/sps_ribbons.jpg`, `UP/plc_top_left.jpg`, `UP/plc_top_mid.jpg` |
| how a ribbon enters a board | `UP/photo3_sldboard.jpg` |
| PLC carrier without PLC | `HQ/official_560841_modelview_2000x1547.jpg` |
| hose circuits | `UP/airplans.jpg` |
| what is soldered on a board | `UP/boards4.jpg` |

## 0. The pan-tilt camera (read before you use `F/`)

- **[X] The degrees of the camera are nominal.** Fit on 8 frames against points of the 9 V CAD (`tools/calib.py`, `camera_fit.json`):
  `true yaw = 0.78 * pan_deg - 19`, `true tilt = 0.82 * tilt_deg - 4`, horizontal field of view 52 deg.
  Yaw 0 looks to the front (-Y); positive turns to -X (warehouse). Typical error 2 to 5 px of 320, worst 14 px.
- `docs/camera/model.md` assumes pan 0 = straight to the front (its open point 4) and 1:1 degrees; `page/stage.js` uses 60 deg. By the fit, nominal pan 0 looks about 19 deg towards the sorting line, and the two pan limits are about 140 deg apart, not 178.
- Scale and field of view are partly coupled. Check on site with one known angle.
- Optical centre: that of the model within 5 mm **[C]**.
- File names carry the NOMINAL pan and tilt. `PAIR/pose*` and `PAIR/sle*` were rendered with nominal angles, so the model side is turned. `PAIR/cal*` use nearly the true angles: prefer them.
- Names in `F/`: `poseNN_*` 49 idle poses; `<run>_pan_tilt_best_fNNNN` sharpest frame of a pose; `*_medianN.png` median of N frames (moving things vanish: good for boards and cables); `target_<run>_fNNNN_*` frames of section 14. The run `sorting_line_issue` is a copy of the end of `sorting_line_error` and is left out.

## 1. PLC and carrier

- `HQ/official_560841_modelview_2000x1547.jpg` (VENDOR, front left; bare carrier, same shape as in P2):
  - the lower black plate is one long area from the back to the front edge, with round caps near its rim;
  - the carrier is a closed box with a sloped lid; a slotted, yellow-zinc DIN rail with 3 screws lies on it, nearly full length;
  - a raised strip along the outer long edge of the lid; 3 wide wire slots and 1 small one beside it; screws in the lid and 2 in the outer face;
  - the handle is a wide U with round corners, standing on the lower plate in front of the outer face.
- `UP/photo2_carrier.jpg` (OURS, from -X):
  - **[C]** three wide slots and one small slot for the red/blue supply pair; the strip starts and ends with a step inside the ends of the lid.
  - **[X]** The handle is a thick loop of two parallel rounded bars, about 40 % of the lid length. The model has a thin angular bar on two brackets (`MODEL/model_photo_02.jpg`).
  - **[X]** The three wire bundles are fans: spread at the terminals, gathered towards the middle of the slot. In the model they fall as even curtains.
  - Terminal boxes: light ones first, then dark ones, the last one light **[C]**. Many holes are empty.
- `UP/photo2_plc.jpg` (OURS), CPU end:
  - the lower front of the CPU is one flat grid of openings in the slope of the modules. **[X]** The model shows a blocky step there.
  - two white patch cables with moulded boots plug into the bus adapter and make one wide loop to -X over the connection board.
  - the connection board is under a flat black cover with 3 cut-outs: a long window with 6 green LEDs and 6 beige fuses, a small window "LED1 LED2", and a cut-out where the white 6-pin plug LIES FLAT, cable leaving to -X. **[X]** In the model the plug stands at a step at the rim.
  - the ribbons come out of a long black-framed slot along Y between that cover and the carrier, all on top of each other.
- `UP/plc_top_left.jpg` (VENDOR 560840, from above): the same cut-outs; the stack leaves its slot towards +X and steps down over the edge of the cover. **[X]** `plc.RIBBON_OUTLETS` (y 81..105) is the wrong place; `cables.md` already gives y 215..265.
- `UP/sps_plc.jpg` (VENDOR, back left): good for the end of the DIN rail, housing shapes and the arcs of the wires; carrier not ours.
- `PDF/occ_p20.jpg`: drawing of the connection board. Headers from the back: HBW, SSC, MPO, VGR, SLD. Fuses: PLC, HBW, SSC, MPO, VGR, SLD. `PDF/occ_p21`, `occ_p22`: wire colours per plug.
- `PDF/modules_p1.jpg`: list and photo of the modules.

## 2. Base and case

- `P1`, `P5`: tray, foam strips, profile on all four sides **[C]**. `V43`: the front plate and the PLC plates read as one black area; caps at the corners.
- **[X] Missing strut.** A black slotted strut runs along Y at x -58..-43, from the multi-processing station (y > 100) to the front cross strut (y < -100), with upright black pegs on it. `ORTHO/real_z86.jpg`, `PAIR/cal18.jpg`, `PAIR/cal20.jpg`, `UP/photo1_mid.jpg`, `UP/plc_top_mid.jpg`, `V43`. `PLATE_LINKS` has only the cross struts. The ribbons of gripper and sorting line pass UNDER it.
- `UP/sheet_right.jpg` (product sheet p1): closed case, corner guards, 2 butterfly locks on the long side, 1190 x 790 x 370 mm. `P1` left edge: the lid of OUR case with egg-crate foam and orange stickers.
- The sorting line stands on two plates with a gap (`P5`) **[C]**.

## 3. TXT, Raspberry Pi, router

- TXT, `UP/photo1_txt.jpg` (OURS):
  - **[X]** A narrow grey ribbon (about 10 wires) goes from the socket on the LEFT side of the TXT over the tray to the warehouse plate, through a red clip, to the underside of the green environment sensor. The model has no such cable. It is the likely source of the wrong "33 mm cable to the delivery station" in `cables.md`.
  - A thin yellow/green/brown pair runs beside it from the photoresistor to one red and one green plug in the left column of sockets.
  - White USB cable with grey plug in the top edge, near the left third **[C]**. Colour wires leave the right side towards the delivery station.
- **[X] Other end of the white USB cable**: it goes under the front cross strut and meets a black plug with a white paper flag. The black cable lies on the tray as a ring of about 50 mm, centre (-95, -70), and goes back along the strut towards the camera (`ORTHO/real_z86.jpg`, `PAIR/cal18.jpg`, `UP/photo1_mid.jpg`). The model ends it at (-76, 60), an estimate, without ring.
- Pi, `UP/photo2_ribbons.jpg` (OURS): plain black case, honeycomb vents above the ports; ports face -X; one USB and the LAN port used. Vendor cases carry a "HiFiBerry" print, ours does not.
- Router, `UP/photo1_backleft.jpg`, `UP/photo2_ribbons.jpg` (OURS): upright behind the rack, white shell. **[X]** Its face to the front is dark, glossy grey-brown with green LEDs; the model draws it light. LAN and USB plugs low on the -X side. The colour cables of the warehouse pass below it **[C]**.

## 4. Adapter boards

Common (`PDF/occ_p2.jpg`, `PDF/occ_p3.jpg`, `UP/boards4.jpg` = extended booklet p7, 13, 21, 28, photographed from above):

- ST1 (34 pins, black box) lies just inside the row of PLC terminals. The plugs of the colour cables sit on the opposite edge. Valve clamps on the short side near terminal 1.
- Terminals: black blocks with light levers. HBW: 1..24, the right end is bare. Others: a gap at 15/16.
- Relays (table on `occ_p3`): HBW 8, VGR 6 (R1..R6), MPO 6 (not R3/R4), SSC 4 (R3..R6), SLD none. **[X]** The model puts 8 on every board but SLD.
- The booklet has the photos of MPO (p13) and SLD (p21) swapped: the board without relays is the sorting line (`HQ/didactic_dps_electronics`, `P3`).
- Model headers of SSC: 10 + 14 + 10 pins (`occ_p3`). **[X]** `electronics.md` estimates 20 + 10.

| board | ST1 and terminals | model headers | covered by | seen extent | pictures |
|---|---|---|---|---|---|
| HBW | terminals along the back edge, ST1 just in front | front edge; colour cables go to the front below the router | ribbon bridge above its front half, router, Pi at the -X end | back half with strip and plug | `UP/photo2_ribbons.jpg`, `UP/plc_top_left.jpg`, `UP/sps_ribbons.jpg` |
| SSC | same turn | front | oven frame and blue MPO compressor with red bracket at the +X end; the MPO ribbon passes over it | -X end and strip | `UP/photo2_ribbons.jpg`, `UP/sps_ribbons.jpg`, `UP/plc_top_mid.jpg` |
| MPO | same turn | front; a colour cable rises to the turntable (`PAIR/pose12.jpg`) | oven at the -X end, saw tower at the +X end; its ribbon comes from above | middle | `UP/plc_top_mid.jpg`, `P5` |
| VGR | terminals along the back edge; ST1 at y about 25..33, x 5..50 | front edge, hidden | SLD ribbon over y -10..-60; the front post of the MPO rail at x 20 | x -30..94, back edge y 68. Model 5 mm to -X and -Y of this: inside the error | `ORTHO/real_z86.jpg`, `PAIR/cal17.jpg`, `PAIR/cal18.jpg` |
| SLD | terminals along the -X edge, ST1 beside them | +X edge, two plugs at y about -10 and -45 | only its own ribbon, across the middle | x 183..277, y -75..48. **[X]** The model is about 10 mm too far to the front | `UP/photo3_sldboard.jpg`, `ORTHO/real_z86.jpg`, `PAIR/cal14.jpg`, `HQ/official_560841_electronics_closeup_1500x2250.png` |

- **[X] The VGR board has no header at its -X edge.** The model draws a black one there with a grey ribbon (`PAIR/cal18.jpg`).
- SLD: the valve clamps stand at the +X, +Y corner. The SLD board has bare pads where the relays would be **[C]**.

## 5. Ribbon cables

- **[X] The stack is a raised bridge, not flat.** Route in OURS (`UP/photo2_ribbons.jpg`, `UP/photo1_backleft.jpg`); the same in VENDOR (`UP/sps_ribbons.jpg`, `UP/plc_top_left.jpg`, modelview):
  1. out of the slot of the connection board, flat to the edge of the warehouse plate;
  2. under a red clamp bar, low, at the -X edge of that plate;
  3. up in a round arc over the end of the travel motor of the crane;
  4. under a second red clamp bar on black posts, beside the back upright of the rack;
  5. along X as a bridge behind the rack and the router;
  6. over a third holder at the +X edge of the warehouse plate (black posts, red end pieces) and down to the tray.

  The model lays it at z 78.8 without clamps. The height of the bridge is not measured: triangulate on P1 and P2.
- HBW cable: leaves the stack between holders 2 and 3, hangs down to the back and turns into ST1.
- SSC and MPO cables: turn to the back after holder 3. SSC goes in a small loop into ST1. **[X]** MPO climbs over a red bracket on top of the blue MPO compressor, is clamped there, and goes down to ST1 of the MPO board. The model runs it flat along the back edge (y 349).
- VGR and SLD cables: on the tray in the aisle, x about -115..-62, to the front (`ORTHO/real_z64.jpg` for the tray level). A fold turns them to +X near y -20; then under the strut and over the front half of the VGR board. The red wire is on the back side after the fold.
- VGR cable: turns to the back under the SLD cable and enters ST1 as a square loop, x 5..50.
- SLD cable: one free span over cylinders and valve to the SLD board. **[X]** It overshoots ST1 by about 35 mm (to x about 247), makes a round U-turn and enters ST1 from the +X side (`UP/photo3_sldboard.jpg`). In the model it ends straight at the header, and the blue hoses go over it; in reality they stay below it.
- **[X] Delete `ribbon_grey_VGR_DPS`.** No grey ribbon lies in the aisle in front of the fold (`P1`, `P3`, `P4`, `PAIR/cal18.jpg`, `V43`). The delivery station gets a colour cable that runs along the -X edge of the gripper plate through red clips (`UP/photo1_mid.jpg`, `P4`).
- Look: plain light grey, faint ribs, black print every few centimetres, pink-red edge wire.

## 6. Warehouse (HBW)

- `P2` (from -X): rack face with 9 black containers, red supports, rails, crane. `HQ/hbw_1388x766.png` (VENDOR single model): same side without PLC, white containers.
- `P1`, `P3`, `P4` (front): conveyor with red roof, red front plate, green environment sensor with a yellow photoresistor on top. A thin yellow/green pair arcs over the roof **[?]** compare with the model.
- `F/pose22`, `F/target_ebw_*`: back side of rack and conveyor.
- Colour cables, `PAIR/cal20.jpg`, `ORTHO/real_z72.jpg`: a pack about 40 mm wide, x -192..-152, held by black strips with red end blocks, one at y about 15 and one nearer the router. **[X]** At y about -20 one part makes a sharp 90 degree FOLD to -X under the rack; the model bends it in a round curve. The rest goes on to a red block at about (-155, -75).
- Their colours: white, orange, brown, blue, yellow; paler and with more white than in the model.
- **[X]** A hanging loop of colour cable joins plate and crane at the foot of the crane (`P1`, `P3` left edge, `HQ/official_press_2020_24v_studio_5004x3394.jpg`). The model has none.

## 7. Gripper robot (VGR)

- `HQ/vgr_1321x1063.png` (VENDOR single, side): best view of tower, arm, hose, foot. `P1`, `P3`, `P4`: ours. `F/pose36`, `F/pose43`: rear of the arm from the camera, with two red gears, pinion, black strip with green and red plugs.
- **[X] Hose of the cup** (`P3`, `P4`, `F/target_ow_f0385*`, `F/target_sle_f0062*`, vendor side view): from the cup up through the head, one free loop, then along the UNDERSIDE of the arm in red clips to the tower, down beside it to a red clip at the foot, and to the cylinders. In the model it leaves the arm and swings free to the foot.
- **[X] Cable of the tower**: a broad colour cable hangs from the motor block of the arm to the turntable and moves with lift and turn (`F/target_ow_f0404*`, `f0456`, `f0475`, `P5`). Not in the model (open point in `cables.md`). Grey ferrite cylinders sit on the motor leads.
- Foot, `F/pose17`, `F/pose29`, `P5`: blue compressor, valve, two clear cylinders with red pistons side by side, axis along Y, black caps to the back. **[X]** Short blue hoses at the cylinders stay under the ribbon.
- Circuit (`UP/airplans.jpg`, right): compressor, valve, one cylinder; the other cylinder, cup.
- **[X] Idle pose**: arm to the front, in, up. In `OW/0001..0006`, after `OW/0281` and after `OW/0562`, in `F/pose36`, P1 and P3 the gears face the camera, so `vgr_rotate` is about 0. The named pose `park` (rotate 88.6, lift 115.5) is used at t = 0 in `timelines/order_white_20261130.json`; our robot does not rest there. Its first turn goes front, sorting line, camera, warehouse (`OW/0011..0071`): about 270 deg, not 182.

## 8. Multi-processing station (MPO)

- `HQ/mpo_1382x1041.png` (VENDOR single, front right): oven, feeder rail, crane, turntable with pusher, saw, belt motor, valve. `P5`: ours from +X. `F/pose12`, `F/color_recognition_failure_pan-075_tilt-067*`: turntable from above.
- **[X] Crane cylinder is clear** with a red piston, two black rods with springs beside it. The model has an opaque white cylinder (`PAIR/cal14.jpg`, `PAIR/sle-60-50.jpg`).
- **[X] Hoses of the crane**: two blue hoses rise side by side through the black top plate of the oven (`F/pose01`, `F/pose02`), make two loops close above the crane and end at the crane (`F/sorting_line_error_pan-048_tilt-032_best_f0992.jpg`, `P2`, `P5`). The model has one hose there, and another hose of it swings far out behind the station and along the rear boards (`MODEL/model_mpo_back.jpg`, `MODEL/model_photo_02.jpg`); no photo shows that.
- Feeder: smooth red bar with a fine rack along its side. **[X]** The model shows coarse teeth on top (`PAIR/pose06.jpg`). A single brown wire hangs from the feeder in an arc over the tray.
- Front post of the rail (red head, black legs, x 20) and steel rod **[C]**. Turntable, pusher, red gear wheel **[C]**.
- Compressor: at the back beside the oven, over the SSC board; it carries the red ribbon bracket (`UP/sps_ribbons.jpg`).
- Circuit (`UP/airplans.jpg`, left): the compressor feeds 4 valves: ejector, vacuum, lowering, oven door. Two door cylinders in parallel. Vacuum: valve, cylinder pair, cup. Lowering has its own cylinder. This answers "which valve feeds which cylinder" in `pneumatics.md`.
- Valve in the back right corner with its own hose loop and white nipples (`P5`, right edge).

## 9. Sorting line (SLD)

- `HQ/didactic_dps_electronics_1386x803.png` (single model, front left), `HQ/official_560841_electronics_closeup_1500x2250.png`, `P5` (ours, +X), `UP/photo1_vgrhead.jpg`, `UP/photo3_sldboard.jpg` (ours).
- **[X] Colour cables**: from the two plugs up in an arc, folded into one thick pack beside the board, around the front corner of the board (y about -80), then along the foot of the red bin wall through red clips to the front; a thin pair branches up at each bin. Another branch goes to a black strip with plugs beside the red tunnel. The model has short ribbons that end at the plate.
- Valves: three, white nipples, open steel frame, loops above them; the outputs lie on the plate towards the ejectors (`P5`) **[C]**. Circuit: `UP/airplans.jpg`, middle.
- **[X] Compressors are clearly lighter blue** in all our pictures than the navy of the model. All stations.
- Ejector cylinders: clear, red piston, spring, black rod **[C]**.

## 10. Delivery station (DPS)

- `UP/photo1_txt.jpg`, `P3`: input bay with lamp "24V" and yellow sensor, black tunnel, red NFC cover with silver sticker, output bay **[C]**.
- `P4`, lower right: strip with plugs, red/white wires and the colour cable from the gripper plate behind the bays; red open box beside the sorting line.
- `PDF/occ_p15.jpg`: drawing with I3, A1, I4.

## 11. Camera station (SSC)

- `P1`, `P3`, `P4` (front), `P2` (from -X), `P5` (from +X). Drawings: `PDF/occ_p15.jpg`, `ssc_drawing.png` beside the photos.
- Red front lamp lit; green, yellow and red lamp on the red block at the -X side. `F/pose11`, `F/pose20` show lamps, green and blue plugs and wires from the lens.
- The black USB cable with ferrite, `P1`, `P3`. A black cable and the colour cable of the lamps go down the -X side of the oven (`UP/photo2_ribbons.jpg`, `UP/photo1_mid.jpg`); it probably is the one that ends in the ring of section 3 **[?]**.
- A red cable or tube loops directly under the lens (`F/pose00`, `F/pose05..07`, lower edge).

## 12. Signs

- `UP/photo3_full.jpg`: signs together; yellow frame on all sides, white plate, bold italic. "Multi Processing Station" is a white sticker without yellow **[C]** (`UP/photo1_mid.jpg`).
- `F/target_ow_f0182*`, `F/target_sle_f0883*`: "Vacuum Gripper Robot" close.

## 13. Loose wiring

- Thin leads in pairs, bundled by red clips on the plates. Plugs green and red.
- Densest spots: rear of the gripper arm (`F/pose36`), front of the oven (`UP/photo1_mid.jpg`), strip beside the tunnel (`UP/photo1_vgrhead.jpg`), foot of the crane (`P3` left edge).
- White paper label on the tray behind the HBW board, near the Pi (`UP/photo2_ribbons.jpg`).

## 14. Checks for the joints: frames at known targets

Files `F/target_<run>_fNNNN_*.jpg`. Runs: ow = order_white_20261130 (2026-11-30); sle = sorting_line_error, crf = color_recognition_failure, ebw = empty_buck_white, nbw = no_bucket_white (all 2026-11-23). Frame numbers count from 1 in `factory_cam.jsonl` without the header line. Times are UTC. Pan and tilt are nominal degrees at the last position message: apply section 0.
Targets are the named poses of `joints.json`. The moments of `ow` come from `assets/factory_24v/timelines/observed/order_white_20261130.json` and were looked at again. All others are read from the picture.

| axis, target | run | frame | UTC | pan | tilt | note |
|---|---|---|---|---|---|---|
| VGR idle (rotate 0, in, up) | ow | 4 | 13:03:31.248 | 9 | -6 | gears to the camera |
| | ow | 290 | 13:04:53.025 | 15 | -31 | |
| | ow | 600 | 13:06:22.832 | 15 | -30 | |
| | crf | 417 | 13:21:46.954 | 27 | -16 | |
| | sle | 181 | 13:03:01.273 | 20 | -19 | |
| | sle | 916 | 13:09:31.789 | 12 | -31 | |
| VGR over warehouse conveyor (`hbw`), up | ow | 98 | 13:03:58.385 | 80 | -20 | puck waits below |
| VGR above conveyor with puck | crf | 103 | 13:19:00.801 | 55 | -24 | |
| | sle | 62 | 13:01:58.006 | 49 | -16 | |
| VGR `hbw`, lowest | ow | 108 | 13:04:01.127 | 80 | -20 | frames 107 to 109 |
| VGR over oven feeder (`mpo`), out, sinking | ow | 182 | 13:04:22.050 | 15 | -20 | the sign gives the height |
| VGR `mpo`, lowest | ow | 186 | 13:04:23.186 | 15 | -20 | frames 185 to 187 |
| | crf | 139 | 13:19:19.840 | 5 | -86 | puck on the feeder, from above |
| | sle | 96 | 13:02:16.068 | -1 | -79 | same |
| VGR over white bin (`sld_white`), out | ow | 385 | 13:05:20.333 | 15 | -20 | arm across the picture |
| VGR `sld_white`, lowest | ow | 404 | 13:05:25.799 | 15 | -20 | frames 401 to 408 |
| VGR over NFC reader | ow | 456 | 13:05:40.720 | 15 | -20 | |
| VGR `nfc`, lowest | ow | 475 | 13:05:46.477 | 15 | -20 | still for frames 464 to 490 |
| | crf | 319 | 13:20:54.912 | 16 | -26 | same look; low confidence |
| VGR over output (`dps_out`) | ow | 530 | 13:06:02.501 | 15 | -20 | lowering |
| VGR `dps_out`, puck set down | ow | 539 | 13:06:05.185 | 15 | -20 | frames 538 to 541 |
| HBW crane at column 1 (travel 290.7) | sle | 1 | 13:01:26.268 | 89 | -16 | container just lifted from the top row (A1) |
| HBW crane at column 2 (200.2) | nbw | 37 | 12:59:23.365 | 89 | -16 | about still, frames 25 to 41 |
| HBW crane near column 3 (110.5) | ebw | 62 | 12:56:33.973 | 89 | -16 | low confidence |
| HBW crane at conveyor (0.7) | ebw | 100 | 12:56:53.965 | 89 | -16 | still |
| | nbw | 110 | 13:00:01.556 | 89 | -16 | still from about frame 57 |
| HBW crane at rest (park 23.1?) | ebw | 5 | 12:56:03.871 | 89 | -16 | also frame 155, after the run |
| MPO feeder out, puck on it | crf | 139 | 13:19:19.840 | 5 | -86 | |
| MPO feeder in the oven | crf | 151 | 13:19:26.171 | 5 | -86 | no carriage to be seen |
| MPO crane at feeder (travel 0) | sle | 121 | 13:02:29.672 | -1 | -79 | cup on the puck |
| | crf | 172 | 13:19:36.995 | 15 | -86 | |
| MPO crane at turntable (193.7) | crf | 199 | 13:19:51.556 | -44 | -46 | puck set down |
| | sle | 233 | 13:03:28.593 | -60 | -50 | idle, 612 frames of this pose |
| MPO turntable at the gripper (0) | crf | 229 | 13:20:07.331 | -75 | -67 | as in the idle `F/pose12` |
| MPO turntable turned | crf | 211 | 13:19:57.869 | -75 | -67 | conveyor or saw side not settled |

- **[X] Default pose of the MPO crane**: at rest it stands at the turntable, not at 124 as exported (`F/pose12..14`, `sle` 233, P1).
- HBW columns are read from the crane mast against the rack uprights, not from messages.
- No frame was found with a sorting line ejector out.

## 15. PDF pages with pictures of parts

| render | PDF in /dev/shm/factory_24v_work/manuals/ | shows |
|---|---|---|
| `PDF/occ_pN` | ft_lernfabrik40_24V_occupancy_plans_EN.pdf | p2 board drawing, p3 ST1 pins, relays and headers per station, p5 VGR, p7 HBW, p9 MPO, p13 SLD, p15 SSC and DPS, p16 sensor and TXT, p20 to 22 connection board |
| `PDF/studica_pN` | studica_536634_factory_simulation_24v_extended.pdf | p3 board; p4, 10, 18, 25 stations; p7, 13, 21, 28 board photos (13 and 21 swapped); p17, 24, 32 air plans; p34 to 36 circuits |
| `PDF/comp_pN` | ft_lernfabrik40_24V_factory_components_EN.pdf | p3 to p10 stations with small pictures of sensors and actuators, p11 block diagram |
| `PDF/intro_p7`, `intro_p8` | ft_lernfabrik40_24V_introduction_EN.pdf | unpacking, the three variants, cable set |
| `PDF/commis_p3`, `p4`, `p30` | ft_lernfabrik40_24V_commissioning_EN.pdf | network cables, router, CPU drawing |
| `PDF/modules_p1` | ft_BA_BAUGRUPPEN_SIEMENS_S7_1500_LERNFABRIK_4_0_24V_EN.pdf | module list and photo |
| `PDF/valve_p1` | ft_BA_35327_Hinweisblatt_Magnetventil_solenoid_valve_info_sheet.pdf | valve and nipples |
| `PDF/didactic_pN` | ft_lernfabrik40_24V_560840_operating_manual_EN.pdf | p102 valve, p103 cylinder, p105 environment sensor, p106 NFC reader, router, camera |
| `PDF/sheet_p1`, `conrad_p1`, `poster_p1` | the three product sheets | case, Pi, router, board close-ups |
| `PDF/guide_p12` to `p14` | studica_ft_industry_solutions_guide_2025.pdf | variants, case, sizes |

Seen only as thumbnails: most PDF pages above except occ p2, p3, p20 and studica p7, 13, 17, 21, 24, 28, 32. Not looked at: the German doubles, Siemens manuals, TXT manual, the single-station Studica booklets, video frames other than 43. Of the recorded runs, every 4th to 14th frame was seen on contact sheets, the targets enlarged.
