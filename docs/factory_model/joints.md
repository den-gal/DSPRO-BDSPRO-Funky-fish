# Joints of the stations

Each axis of a station is a joint node in the part file of its station. The
parts that the axis moves hang below the joint node. A joint that rides on
another joint hangs below it (HBW: travel, lift, fork). The data is
`JOINTS` in `assets/factory_24v/joints.py`. The same data is in
`assets/factory_24v/joints.json`: joints, named poses (`slot_A1`, `dps_in`,
`eject_red`, ...) and blocked axes (none at the moment). `build.py` writes the
JSON on export.

## How a value moves a node

- The model is exported in the default pose. Each joint has the value
  `rest` in that pose. `rest` is in the `extras` of the node and in the JSON.
- For a value `v`, start from the exported transform of the node. Prismatic:
  move the node by `(v - rest)` mm along `axis_gltf`. Revolute and continuous:
  turn the node by `(v - rest)` degrees about `axis_gltf`, through the origin
  of the node. Use the frame of the node itself; this is the camera rule of
  `docs/camera/model.md`.
- The joints of `joints.py` are not turned in the world. Their axes are thus
  the glTF axes of the model (Y up).
- Keep `v` in `range`. A belt moves `belt_mm_per_deg` per degree of its roller.

## Joints

Axes in glTF axes. PLC: positions of `plc_training_factory_24v` (Main.scl,
`gtyp_HBW`, `gtyp_VGR`), converted with 0.0385 mm per count and 19.75 counts
per degree (VGR, calibrated on two targets in the CAD).

| Joint | Rides on | Kind | Axis | Range | Rest | Zero | Source |
|---|---|---|---|---|---|---|---|
| `hbw_travel` | - | prismatic | -Z | 0 .. 304.1 | 23.1 (park) | switch at the conveyor end | PLC |
| `hbw_lift` | `hbw_travel` | prismatic | -Y | 0 .. 129 | 123.2 (park) | top; positive is down | PLC |
| `hbw_fork` | `hbw_lift` | prismatic | +X | 0 .. 76 | 0 | retracted | CAD (limit switches) |
| `hbw_belt` | - | continuous | -Z | - | 0 | drive roller | CAD |
| `vgr_rotate` | - | revolute | +Y | 0 .. 272 | 0 | reference, arm to the front | manual 270 deg, PLC |
| `vgr_lift` | `vgr_rotate` | prismatic | -Y | 0 .. 120 | 47 (CAD) | top; positive is down | manual; zero fitted to the PLC targets and photo 5 |
| `vgr_extend` | `vgr_lift` | prismatic | +Z | 0 .. 140 | 0 | retracted | manual, PLC |
| `mpo_oven_door` | - | prismatic | +Y | 0 .. 30 | 0 | closed | estimate |
| `mpo_oven_feeder` | - | prismatic | +Z | 0 .. 70 | 0 | in the oven | estimate |
| `mpo_crane_travel` | - | prismatic | +X | 0 .. 193.7 | 124 | cup over the feeder | CAD |
| `mpo_crane_lower` | `mpo_crane_travel` | prismatic | -Y | 0 .. 40 | 0 | up | estimate |
| `mpo_turntable` | - | revolute | +Y | 0 .. 180 | 0 | at the gripper; 90 conveyor, 180 saw | estimate |
| `mpo_eject` | `mpo_turntable` | prismatic | +Z | 0 .. 31 | 0 | retracted; 31 at the turntable edge | CAD |
| `sld_eject_white`, `_red`, `_blue` | - | prismatic | -X | 0 .. 37 | 0 | retracted; 24 at the chute edge, 37 end of the guide | CAD |
| `mpo_saw`, `mpo_belt`, `sld_belt` | - | continuous | +Y, +X, +X | - | 0 | - | CAD |
| `pan` (SSC) | - | revolute | -Y | -88.8 .. 89 | 22.5 | camera to the front | measured |
| `tilt` (SSC) | `pan` | revolute | +X | -88.8 .. 88.4 | -15 | level; negative is down | measured |

DPS has no axes. The default pose: HBW in its park position at the conveyor
end, the camera turned 22.5 degrees to the left and 15 degrees down (photos),
all other axes as in the CAD.

## Cylinder rods and what does not move

In the CAD, the cylinder rods are one mesh with their barrels.
`stations.split_rods` cuts them free before the joints are made:
`SLDPiston*Rod` move with `sld_eject_*`, `FeederPistonRod` with `mpo_eject`,
and `MPOOvenDoorRod` (the two rod tips) with `mpo_oven_door`.

The links of the MPO and SLD belts run with their rollers (`links` in the JSON);
the HBW belt is one mesh and stays. The pneumatic
hoses are static and fit the CAD pose only.

## Open points

Check on the real factory: the zero of `vgr_lift` (47 mm above the CAD pose), the VGR angle scale (calibrated on the CAD only),
the strokes of the oven door, the feeder and the MPO gripper, and the angles
of the turntable.
