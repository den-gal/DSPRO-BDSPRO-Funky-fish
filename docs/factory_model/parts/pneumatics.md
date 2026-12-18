# PNEUMATICS: blue hoses of the compressed-air and vacuum circuits

The real factory has three air circuits: the vacuum gripper robot (VGR), the multi-processing station (MPO)
and the sorting line (SLD). The 9 V CAD has their compressors, cylinders, T-pieces and suction heads, but no
hoses. The model adds the blue hoses and the two T-pieces that the MPO routes need. The valves themselves are
drawn by `parts/valves.py`, placed on the nipple ports of this module.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/pneumatics.py` |
| Part file | `factory_models/factory_24v/parts/pneumatics.glb` |
| Nodes | `PNEUMATICS`; `HOSES_SLD`, `HOSES_VGR`, `HOSES_MPO` (one `hose_<route>` per hose, for example `hose_vgr_vacuum`, `hose_mpo_vacuum`, `hose_sld_valve_red_ejector`); `TEE_PIECES` (`tee_mpo_door_*`, `tee_mpo_supply_*`) |

Coordinates are millimetres in the factory frame (X to the sorting line, Y to the back, Z up).
The module is data: named routes from one nipple (`Port`: tip, direction, straight lead) to another, through
via points. It does not read CAD objects. Each port has a comment that names the CAD node it was measured on.
`centre_line()` samples a spline through the points every 2 mm and relaxes it, which spreads every bend
like a stiff hose. The run over each nipple and its straight lead stay fixed.
`parts/valves.py` imports the valve ports by name (`SLD_VALVE_*_TOP/SIDE`, `MPO_*_VALVE*_TOP/SIDE`, `VGR_VALVE_*`).

## Dimensions and sources

| Item | Value | Source |
|---|---|---|
| Hose | 4 mm outer diameter, blue | fischertechnik hose 4 x 1 mm (data sheet); colour from photos 3 and 5 |
| Hose ends | on the nipple tips of the CAD, 3 mm over the nipple, 9 mm straight lead | positions measured in `training_factory_industry_simplified.glb`; lengths are estimates |
| Valve ports | top nipple: supply loop from the compressor side; side nipple: output to the cylinder | photo 5 |
| SLD routes | compressor - CAD T-pieces - loops above the 3 valves; outputs along the plate to the ejector elbows | photo 5 |
| VGR vacuum hose | straight down the slide to the cup, wide circle to the left, back under the arm to the cylinder pair | photo 3 |
| MPO vacuum hose | out of the oven base, up behind the oven, large loop above the gripper crane, down the slide | photos 1, 2 and 3 |
| MPO feeder hose | loop from the feeder valve over to the back of the pusher on the turntable | photo 1 |
| Added T-pieces | 16 mm bar, 8 mm leg, blue | estimate, after the blue T-pieces of the CAD |
| Clearance | no hose comes closer than 2.3 mm (centre line) to a station part, except where listed below | distance test (BVH) of all centre lines against all other meshes of the model |
| Bend radius | 15 to 40 mm on most hoses | measured on the centre lines; exceptions below |

## What is simplified or uncertain

- Which valve feeds which cylinder is assumed (nearest one). The photos do not show it.
- The paths of the loops are drawn to look like the photos. They are not traced hose by hose.
- MPO: the hoses inside the oven base are hidden in all photos. The vacuum line leaves the rod end of the
  second crane cylinder. The door T-piece hangs on its hoses above the crane cylinders.
- Hoses are static. They fit the pose of the arms in the CAD only.
- Where the vacuum hoses run straight down through the slides of the VGR and MPO grippers, they touch the
  slide guides (up to 1.8 mm overlap at the MPO).
- Tight bends: the loops above the SLD valves and the short MPO jumper between the two CAD T-pieces bend at
  5 to 10 mm. The nipples are too close together for a 15 mm radius without an extra loop.

## Open points

- Trace each hose against a close photo of the MPO back and the VGR base.
- Add a little sag on the long free spans (the relaxation only smooths, it does not pull down).
- If a station is posed differently (arm turned), the vacuum hoses need a route for that pose.
