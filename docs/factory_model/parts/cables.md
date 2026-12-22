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
| Nodes | `CABLES` with `CABLES_RIBBONS` (`ribbon_grey_<station>`, `ribbon_grey_sensor`, `ribbon_coded_<where>`, `plug_ST1_<station>`, `plug_model_<station>_<n>`), `CABLES_WIRES` (`wire_<where>_<n>`, `plug_<where>`), `CABLES_HOLDERS` (`clamp_*`, `strap_*`, `clip_*`), `CABLES_MOVING` (`wire_HBW_plate_to_foot_<n>`, `wire_HBW_foot_to_arm_<n>`, `wire_MPO_oven_to_crane_<n>`); on the joints `CABLES_ON_hbw_travel`, `CABLES_ON_hbw_lift` |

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
| Colours of the coded wires | `coded_*` in `kit.PALETTE` | peaks of the pixels across the packs in photos 1 and 3 |
| Triangles | 128 000 | counted, with what rides with the crane |

## How the cables are drawn

- A flat cable is a list of legs. Two legs meet in a `Fold`: the cable turns over, so conductor 1 changes its side. A fold can lie
  in a tilted plane, and its crease can be a half round (`spacing`).
- Between two points the cable is a ruled strip. `Via(point, across)` says which way conductor 1 lies where the cable is on a slant.
- Coordinates are measured, not planned: move a cable by its points. Keep a leg straight for about 22 mm before a 90 degree fold.
- The two flat cables of the crane and the lead of the oven crane change their shape. They are drawn wire by wire with `flex_points`, like the hoses
  (`pneumatics.md`). The page draws each wire as a round tube, which is what the cable is made of. No flat hose is needed.
- The model is exported with the crane at home. All points on the crane are given there.

## What is simplified or uncertain

- The SSC cable between the third holder and its board is hidden in most pictures: +-6 mm, and its slant there is an estimate.
- The MPO cable behind the clamp, and its fold at its board, follow the official picture from above.
- The wires at the lift motor of the crane are seen in photo 1 only. They lie in one plane, y -256.
- The colour cable from the board of the gripper robot to its turntable is measured at two points only, and drawn up to
  9 mm lower than there, because the tower of the model would touch it when it turns.
- Print on the grey cables is a row of marks, not text.
- Not drawn: wires inside the oven and at the turntable, saw and conveyor of the multi-processing station, wires behind the
  sorting line, most wires at the lamps of the camera station, colour cables of the MPO board. No picture shows their way well.

## Open points

- When the crane drives to the rack, the cable between plate and crane is a straight line with the bow at the crane. The real
  one lies in a bow that rolls along the plate.
