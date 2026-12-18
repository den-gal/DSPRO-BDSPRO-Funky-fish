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
| VGR vacuum hose | straight down the slide to the cup, wide circle to the left, back along the left of the arm and tower to the cylinder pair | photo 3; route changed for the joints |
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
- Where the vacuum hoses run straight down through the slides of the VGR and MPO grippers, they touch the
  slide guides (up to 1.8 mm overlap at the MPO).
- Tight bends: the loops above the SLD valves and the short MPO jumper between the two CAD T-pieces bend at
  5 to 10 mm. The nipples are too close together for a 15 mm radius without an extra loop.

## Open points

- Trace each hose against a close photo of the MPO back and the VGR base.
- Add a little sag on the long free spans (the relaxation only smooths, it does not pull down).
- Flexible hoses: the tube does not keep its length, and it can pass through the VGR tower at some poses (below).

## Flexible hoses

Three hoses run from a fixed port to a moving one: `hose_vgr_vacuum` (rides on `vgr_rotate`, `vgr_lift`,
`vgr_extend`), `hose_mpo_vacuum` (`mpo_crane_travel`, `mpo_crane_lower`), `hose_mpo_feeder_piston` (`mpo_turntable`).
The other hoses are static. Each of the three has two custom properties (glTF `extras`):

- `flex_radius_mm`: 2.0.
- `flex_points`: 10 to 13 records `{"node": name, "mm": [x, y, z]}`. Blender does not store a mixed list such as
  `[name, x, y, z]`, so each point is a record. The ends sit on the nipples; loop points hang from the side they ride with.

Frame: `mm` is the point in the local frame of `node`, millimetres, Blender axes (factory axes: X to the sorting line,
Y to the back, Z up). The joint nodes and stations have no rotation at the default pose. In glTF the node-local point is
`(x, z, -y) / 1000`; apply the current world matrix of the node. Example: `{"node": "mpo_crane_lower",
"mm": [0.2, 0.2, 13.0]}` is glTF local `[0.0002, 0.013, -0.0002]`, world `[0.1717, 0.145, -0.1367]` m at the default pose.
The export was checked against this rule: 0.000 mm error on all points.

Draw a centripetal Catmull-Rom curve through the current world points (three.js `CatmullRomCurve3(points, false,
"centripetal")`). The static mesh is that curve at the default pose (`centripetal_spline()`), so it equals the viewer at rest.

Tested at the named poses (VGR `dps_in`, `mpo`, `sld_white`, `hbw`, `park`, `dps_out`; MPO both crane ends, turntable 90 and 180):
length 94 to 116 % of the rest length, smallest bend radius 5 mm. Residual error: the VGR route differs from the
pass-2 static route by up to 120 mm (moved off the plate so that it clears the plate when the arm goes down);
the feeder hose by up to 65 mm; the MPO vacuum hose by 12 mm. The curves touch the slide guides as before, and at
`mpo`, `sld_white` and `park` they pass through the VGR rotor or vertical arm for 10 to 25 mm.
