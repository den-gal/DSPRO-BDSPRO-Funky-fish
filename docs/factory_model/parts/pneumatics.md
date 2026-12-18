# PNEUMATICS: blue hoses of the compressed-air and vacuum circuits

The real factory has three air circuits: the vacuum gripper robot (VGR), the multi-processing station (MPO)
and the sorting line (SLD). The 9 V CAD already has their compressors, valves, cylinders, T-pieces and suction
heads, but no hoses. The model adds the blue hoses and the two T-pieces that the routes need.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/pneumatics.py` |
| Part file | `factory_models/factory_24v/parts/pneumatics.glb` |
| Nodes | `PNEUMATICS`; `HOSES_SLD`, `HOSES_VGR`, `HOSES_MPO` (one `hose_<route>` per hose, for example `hose_vgr_vacuum`, `hose_mpo_vacuum`, `hose_sld_valve_red_ejector`); `TEE_PIECES` (`tee_mpo_door_*`, `tee_mpo_supply_*`) |

Coordinates are millimetres in the factory frame (X to the sorting line, Y to the back, Z up).
The module is data: named routes from one nipple (`Port`: tip and direction) to another, through via points.
It does not read CAD objects. Each port has a comment that names the CAD node it was measured on.

## Dimensions and sources

| Item | Value | Source |
|---|---|---|
| Hose | 4 mm outer diameter, blue | fischertechnik hose 4 x 1 mm (data sheet); colour from photos 3 and 5 |
| Hose ends | on the nipple tips of the CAD, slid 3 mm over the nipple, 9 mm straight before the first bend | positions measured in `training_factory_industry_simplified.glb`; lead lengths are estimates |
| Valve ports | side nipple = supply (P), top nipple = output (A) | `manuals/ref_images/ftdb_77622_solenoid_valve_24V_drawing.gif` |
| SLD routes | compressor - T-pieces - 3 valves - 3 ejector cylinders, hoses in curls on the plate | photo 5 |
| VGR vacuum hose | wide arc in front of the tower, along the arm, down to the suction head | photos 3 and 5 |
| MPO vacuum hose | behind the oven, large loop above the gripper crane, down to the suction head | photos 1, 2 and 3 |
| MPO feeder hose | from the feeder valve over the turntable to the back of the pusher cylinder | photo 1; path estimate |
| Added T-pieces | 16 mm bar, 8 mm leg, blue | estimate, after the blue T-pieces of the CAD |

## What is simplified or uncertain

- Which valve feeds which cylinder is assumed (nearest one); the photos do not show it.
- The exact path of each loop is drawn to look like the photos, not traced hose by hose.
- MPO: where the vacuum line leaves the cylinder pair and how the oven door cylinders are fed is hidden;
  the hoses end on plausible ports (rod end of the second crane cylinder, foot of the door cylinders).
- Hoses are static: they fit the pose of the arms in the CAD only.
- Some hoses may touch station parts where the routes pass inside the oven and the VGR base.

## Open points

- Trace each hose against more photos (the back of the MPO, the VGR base) and fix the routes.
- Check for intersections with the station bodies systematically (distance test against CAD meshes).
- The CAD positions of the SLD valves differ from photo 5 (ours stand in a row); that is a station question.
