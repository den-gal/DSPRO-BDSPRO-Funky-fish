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
| Nodes | `CABLES` with `CABLES_RIBBONS` (`ribbon_grey_<station>`, `ribbon_grey_sensor`, `ribbon_coded_<where>`, `plug_ST1_<station>`, `plug_model_<station>_<n>`), `CABLES_WIRES` (`wire_<where>_<n>`, `plug_<where>`), `CABLES_HOLDERS` (`clamp_*`, `strap_*`, `clip_*`), `CABLES_MOVING` (`wire_HBW_plate_to_foot_<n>`, `wire_HBW_foot_to_arm_<n>`, `wire_MPO_oven_to_crane_<n>`); on the joints `CABLES_ON_hbw_travel`, `CABLES_ON_hbw_lift`. Bundles and plugs of one place share a prefix: `HBW_`, `VGR_`, `DPS_`, `TXT_`, `MPO_`, `SSC_`, `SLD_` |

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
| Cable of the sensor | ten wires, from the environment sensor to EXT1 of the TXT | photos 1 and 3, gaps up to 1.5 (loop below the sensor 4.2) |
| Coded cables | fourteen wires each for warehouse and sorting line, brown at +X | photo 1: colours across the pack; photos 1 and 3: 17.8 mm at the sorting line |
| Pack of the warehouse | x -200 to -163, on the plate; one cable folds at y -38 and x -277 | photos 1 and 2, frames 11 and 21; +-3 |
| Single wires | 1.2 mm; most places +-2 | photos 1 and 3, most gaps below 0.5; crane also photo 2 |
| Loop at the plug of the gripper board | stands up to z 100 below the SLD cable, puffed over the board, 7 mm out behind the plug | frames 16, 17 and 19: 53.5 pixels wide at the top, which gives the height; +-3 |
| Cable at the turntable of the oven | clip at (316, 243, 119) and (309, 184, 107); between them ten wires, 11 mm wide | photo 3 with frame 12, gaps below 0.5 |
| Cable below the gripper robot | fold at x 98, y -148; clip at (97, -117, 88) | photo 3 with frames 16, 17 and 28, gaps 1.3 to 2.5 |
| Strip on the lift motor of the crane | rows along Y, 5 and 10 mm apart, in the plane x -321 | photo 1, cut with that plane; +-3 |
| Loops of its wires | up to 20 mm in front of the motor | photos 1 and 2, gaps below 0.5 for the yellow one |
| Motor of the gripper robot | plugs in rows 1, 3, 4 and 6 at y -75.5 and -48.5, z 113 | frames 16, 17, 28 and 29, cut with the height of the motor; +-3 |
| Colours of single wires | `coded_*` in `kit.PALETTE` | peaks of the pixels across the packs in photos 1 and 3 |
| Colours of the strands of a flat cable | `strand_*` in `kit.PALETTE` | medians of seven places in photos 1, 2 and 3 against renders of the same views (`look.md`) |
| Triangles | 173 000 | counted, with what rides with the crane |

## How the cables are drawn

- A flat cable is a list of legs. Two legs meet in a `Fold`: the cable turns over, so conductor 1 changes its side. A fold can lie
  in a tilted plane, and its crease can be a half round (`spacing`).
- Between two points the cable is a ruled strip. `Via(point, across)` says which way conductor 1 lies where the cable is on a slant.
- A coded cable is a row of round wires with a web between them. The shading breaks at each web, so every wire shows its own light. The middle of a
  loose cable stands out up to 1 mm against its edges (`bow`), in waves along the cable.
- A cable ends in a plug with `ribbon.loop_behind_plug`: under the bar, round behind it and into the socket.
- The wires of a bundle wind round each other, and each strays up to 1 mm from the others on the way (`wires.STRAY`). The seed is the name of the wire.
- Coordinates are measured, not planned: move a cable by its points. Keep a leg straight for about 22 mm before a 90 degree fold.
- The two flat cables of the crane and the lead of the oven crane change their shape. They are drawn wire by wire with `flex_points`, like the hoses
  (`pneumatics.md`). The page draws each wire as a round tube, which is what the cable is made of. No flat hose is needed.
- The model is exported with the crane at home. All points on the crane are given there.

## What is simplified or uncertain

- The SSC cable between the third holder and its board is hidden in most pictures: +-6 mm, and its slant there is an estimate.
- The MPO cable behind the clamp, and its fold at its board, follow the official picture from above.
- The wires at the lift motor of the crane: only the yellow loop is seen in photos 1 and 2. The others follow photo 1, their distance from the motor is an estimate (+-6).
- Wires seen in one picture only were cut with the face of the part behind them: the coil and the plugs at the red wall of the oven (photo 1 or 2), the
  wire behind the reader (photo 1), the wires round the motor of the gripper robot (frames only). +-5.
- Which socket a wire comes from below a clip is an estimate.
- Print on the grey cables is a row of marks, not text.
- Not drawn, because no picture shows their way: wires inside the oven, the rest of the wires at the turntable and saw, wires behind the sorting line below
  its plugs, most wires at the lamps of the camera station.

## Open points

- When the crane drives to the rack, the cable between plate and crane is a straight line with the bow at the crane. The real
  one lies in a bow that rolls along the plate.
