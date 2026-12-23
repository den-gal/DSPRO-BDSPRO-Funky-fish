# CABLES: flat cables and single wires

Five grey flat cables run in one stack from the PLC to the adapter boards. Colour-coded flat cables run from the boards to the
stations, and single wires with red and green plugs run from there to the motors, switches and lamps.
The PLC wiring and the patch cables are drawn by `plc.py`, the USB cables of the TXT and the Pi by `electronics.py`, the wires
on the arm of the gripper robot by `detail_vgr.py`, the wires of the camera by `stations/camera_station.py`, the hoses by
`pneumatics.py`.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/cables.py` (the wiring list), `assets/factory_24v/cabling/` (how a cable is drawn) |
| Part file | `factory_models/factory_24v/parts/cables.glb`; what rides with the crane is in `hbw.glb` |
| Nodes | `CABLES` with `CABLES_RIBBONS` (`ribbon_grey_<station>`, `ribbon_grey_sensor`, `ribbon_coded_<where>`, `plug_ST1_<station>`, `plug_model_<station>_<n>`), `CABLES_WIRES` (`wire_<where>_<n>`, `plug_<where>`), `CABLES_HOLDERS` (`clamp_*`, `strap_*`, `clip_*`, `strip_*`, `tie_patch_cable`), `CABLES_MOVING` (`wire_HBW_plate_to_foot_<n>`, `wire_HBW_foot_to_arm_<n>`, `wire_MPO_oven_to_crane_<n>`); on the joints `CABLES_ON_hbw_travel`, `CABLES_ON_hbw_lift`. Bundles and plugs of one place share a prefix: `HBW_`, `VGR_`, `DPS_`, `TXT_`, `MPO_`, `SSC_`, `SLD_` |

## Dimensions and sources

| Item | Value | Source |
|---|---|---|
| Grey cable | 34 wires, 1.27 mm pitch, 43.2 mm wide, 0.9 mm thick, conductor 1 red | occupancy plans p3; data of AWG 28 flat cable |
| Start and end | `layout.RIBBON_SLOT`, `layout.ST1_HEADER` | `layout.py` |
| Stack | middle at y 222.3; top of the cable at z 80 below the low bar, 135 over the travel motor, 118 below the second bar, 125 behind rack and router | photos 1 and 2: both give the same line of the red edge when it lies at y 244; +-3 |
| Three holders | red bars at x -383, -288 and -109 | photo 2; the third in photos 1 and 3 (gaps 0.1 to 1.7); +-2 |
| Order in the stack | HBW lowest, then SSC, MPO, VGR, SLD | order of the plugs in the slot, photos 1 and 2 |
| Aisle | VGR and SLD: red edge at x -114 (y 89) to -100 (y 5), and there 109 high; right edge on the board | photo 1 with frames 19 and 21, gaps up to 0.7; +-3 |
| Span to the sorting line | y -41 to 2.5, z 88 at the strut, 105 at x 15, 100 at x 100, 104 at x 210; U-turn at x 235 | photo 3 with frames 15 and 17, gaps up to 0.3; +-3 |
| MPO cable over the compressor | z 130 at x 66 to 81 | clamp of `stations/mpo.py`, photo 2 |
| Cable of the sensor | six wires, 7.6 mm wide, from the environment sensor to EXT1 of the TXT | both edges in photos 1 and 3: 7 to 8 mm apart, gaps below 0.5; its plug at the TXT is 12.3 mm long, as a plug of 2 x 3 pins; +-1.5 |
| Print on the grey cables | words 23 mm apart (13 on the narrow one), 2.2 mm high, 2.2 mm from the edge of conductor 1, letters standing towards it | photo 2: "300V" at (398, 1244), five words between the clamps; photo 3 for the narrow one |
| Coded cables | fourteen wires each for warehouse and sorting line, brown at +X | photo 1: colours across the pack; photos 1 and 3: 17.8 mm at the sorting line |
| Pack of the warehouse | x -198 to -162, on the plate, one cable close beside the other; one folds at y -38 and x -277 | photo 1: white wires at x -190.6 and -172.8 for y -30 to 200, +-0.5; photo 2, frames 11 and 21 |
| Two struts over the pack | 44 mm long, 5.6 wide, at y 158 and 10, between red blocks | photos 1 and 3; +-2 |
| Bow before the foot of the crane | brown at +X, front of the bow at y -255, z 86 to 106; it folds along the white wire | first, white and last wire in photos 1 and 3, gaps below 0.1 |
| Cable from the foot to the arm | six wires, white at -X to yellow at +X, middle at x -307.5, z 238 at y -157, 205 at y -222; lowest at z 116 | both edges in photos 1 and 3, gaps below 0.1; 6.4 mm from the first to the last wire |
| Cable from the foot to the lift motor | nine wires, brown on top; turns over at (-285.5, -210, 118) | brown, yellow, blue and white wire in photos 1 and 3, gaps below 0.1 |
| Pack of the sorting line behind the clip at the corner of the board | folded along the middle by the clip, both edges up, then in a round bow, outermost at x 210 (`BANDS`) | photo 4 with photos 1 and 3, +-3 |
| Side of the belt of the sorting line | blue and green wire of the lamp before the tunnel and the white and violet pair of the far lamp, z 98 to 106, three clips at y 52.6, -11.7 and -104.5 | photo 5, cut with that side of the belt; +-1.5 |
| Roof of the conveyor of the warehouse | brown wire before the green one | photos 3 and 4, gaps 0 right of the crest |
| Plugs behind the bay of the delivery station | noses in the lamp blocks at y -238.5, their wires in two loops through the clip | photos 3 and 4, gaps below 0.8 |
| Plugs on the three small motors of the oven station | two on each | photo 5, cut with the faces of the motors; +-1.5 |
| Two loops over the clip on the belt motor of the sorting line | up to z 135 and 143, down behind it | photos 1 and 3, gaps below 0.1 |
| Flat piece at the belt motor of the sorting line | six wires, in an arch up to z 123 at y 5 | photos 2 and 3, gaps below 0.1; photo 1 agrees to 3 pixels |
| Single wires | 1.2 mm; most places +-2 | photos 1 and 3, most gaps below 0.5; crane also photo 2 |
| Loop at the plug of the gripper board | stands up to z 100 below the SLD cable, puffed over the board, 7 mm out behind the plug | frames 16, 17 and 19: 53.5 pixels wide at the top, which gives the height; +-3 |
| Cable at the turntable of the oven | clip at (316, 243, 119) and (309, 184, 107); between them ten wires, 11 mm wide | photo 3 with frame 12, gaps below 0.5 |
| Cable below the gripper robot | fourteen wires, red on the left; fold at x 101, y -147; clip at (100, -118, 84); on the way it parts between white and black, and both halves roll back | photo 3 with frames 16, 17 and 28, gaps 1.3 to 2.5 |
| Four wires at the front of the warehouse | flat, down at x -141, then below the sensor cable through its clip | photos 1 and 3, gaps 0.1 |
| Black cable of the camera station | 2.8 mm; from the clip at the back corner of the oven down to the USB extension beside the strut | photos 1 and 3, gaps 0.2 to 2 |
| Plug of a single wire | 12 x 4.4 x 6 mm, edges nearly sharp; cross hole 4.3 mm from the nose on one narrow side; seam, notch and two windows on the broad sides | photos 1 and 3; marks from close views of the web (`picture_research/web`) |
| Red clip | foot 14.4 x 7.5 x 3 mm; band 4.6 mm along the wires | CAD (35969); band from photo 3 |
| Clip of the sensor cable | two walls 15 x 14 x 4 mm, 7.6 mm apart, with a narrow bar over them | corners in photos 1 and 3, gaps 0.1 to 2.3 |
| Router | the patch cable leaves the port at z 133 (`layout.ROUTER_LAN_CABLE`) | photo 2: light of the port at 132.6, its upper edge at 134; +-1.5 |
| Terminal strip of a motor | two lamp blocks (38216), 15 x 15 x 5.5 mm, each with a window and two silver bars | official picture of the crane; photo 1 |
| Strip on the lift motor of the crane | rows along Y, 5 and 10 mm apart; its face at x -320.5, level with the plugs, z 304 to 319 | photo 1, cut with that plane; +-3 |
| Ferrite core on the lift motor | 10.8 mm across, 26 long, hole 6.4 | photo 1 |
| Flag on a patch cable | ring at (-301, 193, 136), flag about 11 x 15 mm | photos 1 and 2, gaps 0.1 to 2 |
| Loops of the wires on that motor | up to 20 mm in front of it | photos 1 and 2, gaps below 0.5 for the yellow one |
| Motor of the gripper robot | plugs in rows 1, 3, 4 and 6 at y -75.5 and -48.5, z 113 | frames 16, 17, 28 and 29, cut with the height of the motor; +-3 |
| Colours of single wires | `coded_*` in `kit.PALETTE` | peaks of the pixels across the packs in photos 1 and 3; red, yellow, green and white from the wires at the crane in photo 1 |
| Colours of the strands of a flat cable | `strand_*` in `kit.PALETTE` | strand by strand on the pack between the struts in photo 1 and on the band at the crane foot in photo 3, against renders of the same views, relative to the white wire |
| Colours of the grey cables | `ribbon_*` in `kit.PALETTE` | photo 2 between the clamps, photos 1 and 3 on the last span: strands, the lines between them, conductor 1 |
| Triangles | 172 800 | counted, with what rides with the crane |

## How the cables are drawn

- A flat cable is a list of legs. Two legs meet in a `Fold`: the cable turns over, so conductor 1 changes its side. A fold can lie
  in a tilted plane, and its crease can be a half round (`spacing`).
- Between two points the cable is a ruled strip. `Via(point, across)` says which way conductor 1 lies where the cable is on a slant.
- A coded cable is a row of round wires with a dark valley between them (`ribbon_gap`). The shading breaks there, so every wire shows its own light. The middle of a
  loose cable stands out up to 1 mm against its edges (`bow`), in waves along the cable.
- The lines between the wires of a grey cable and its print are flat faces that lie 0.08 and 0.12 mm over it.
- A cable ends in a plug with `ribbon.loop_behind_plug`: under the bar, round behind it and into the socket.
- The wires of a bundle wind round each other once in 500 mm, and each strays up to 0.5 mm from the others on the way (`wires.STRAY`). The seed is the name of the wire.
- A plug has a middle, the way its wire leaves, and the way its narrow side with the hole looks (`PLUGS`). The marks on it are flat dark faces.
  Plugs on a lamp or a sensor stand in the sockets of the CAD, the plugs of the TXT in its sockets.
- A cable that is rolled up (below the gripper robot) is drawn as two halves, `ribbon_coded_VGR` and `ribbon_coded_VGR_second`.
- Coordinates are measured, not planned: move a cable by its points. Keep a leg straight for about 22 mm before a 90 degree fold.
- The two flat cables of the crane and the lead of the oven crane change their shape. They are drawn wire by wire with `flex_points`, like the hoses
  (`pneumatics.md`). The page draws each wire as a round tube, which is what the cable is made of. No flat hose is needed.
- `wires.Hanging` says how the wires of such a cable lie: in a row, folded along one wire (`pivot`), or two in one lane (`lanes`).
  Wire 1 of `wire_HBW_foot_to_arm` is hidden behind wire 3, because the photos show only six.
- A bundle with a way across in `BUNDLES` is a flat piece of cable: its wires lie side by side.
- The model is exported with the crane at home. All points on the crane are given there.

## What is simplified or uncertain

- The SSC cable between the third holder and its board is hidden in most pictures: +-6 mm, and its slant there is an estimate.
- The MPO cable behind the clamp, and its fold at its board, follow the official picture from above.
- The wires at the lift motor of the crane: only the yellow loop is seen in photos 1 and 2. The others follow photo 1, their distance from the motor is an estimate (+-6).
- Wires seen in one picture only were cut with the face of the part behind them: the coil and the plugs at the red wall of the oven (photo 1 or 2), the
  wire behind the reader (photo 1), the wires round the motor of the gripper robot (frames only). +-5.
- Which socket a wire comes from below a clip is an estimate. The short ends at the strip of the gripper robot (`wire_VGR_strip_*`) follow photo 3 only
  roughly. Some plugs have no wire, because no picture shows where it goes: `DPS_front_red`, `DPS_front_green`, `DPS_entrance_2`, `VGR_compressor_green`, `SSC_red`,
  `SLD_motor_red_0`, `SLD_motor_red_1`, and `strip_4` and `strip_6` on the crane.
- The bow at the crane foot comes out of its clip as in photos 1 and 3, but inside the clip the order of the wires is an estimate.
- The two clips and the loop of white cable beside the gateway are seen in photo 2 only: +-8.
- Behind the lift motor photo 1 shows a third black block in line with the strip. What it is, is not known; it is drawn as a thin plate.
- The loose wires behind the clip of the gripper robot: photo 3 shows only that they pass below the hose and behind the column. +-6.
- The wires from the camera station to its lamps and to the corner of the oven: their colours are read from photo 1, where they are 1 to 2 pixels wide.
- The words of the print are those of a common cable of this kind; only "300V" can be read. It is on one side: photos 1 and 2 show print on the stack and on
  the last span and none in the aisle.
- Not drawn, because no picture shows their way: wires inside the oven, the rest of the wires at the turntable and saw, wires behind the sorting line below
  its plugs, most wires at the lamps of the camera station.

## Open points

- Photo 1 shows a green plug with two white wires below the red lamp of the oven, at (1260, 720). Ours stands behind the cylinder of the oven door.
- When the crane drives to the rack, the cable between plate and crane is a straight line with the bow at the crane. The real
  one lies in a bow that rolls along the plate.
