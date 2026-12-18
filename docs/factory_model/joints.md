# Joints of the stations

Each axis of a station is a joint node in the part file of its station. The
parts that the axis moves hang below the joint node. A joint that rides on
another joint hangs below it (HBW: travel, lift, fork). The data is
`JOINTS` in `assets/factory_24v/joints.py`. The same data is in
`assets/factory_24v/joints.json`: joints, named poses (`slot_A1`, `dps_in`, ...)
and blocked axes.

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
| `vgr_lift` | `vgr_rotate` | prismatic | -Y | 0 .. 120 | 0 | top; positive is down | manual, PLC |
| `vgr_extend` | `vgr_lift` | prismatic | +Z | 0 .. 140 | 0 | retracted | manual, PLC |
| `mpo_oven_door` | - | prismatic | +Y | 0 .. 30 | 0 | closed | estimate |
| `mpo_oven_feeder` | - | prismatic | +Z | 0 .. 70 | 0 | in the oven | estimate |
| `mpo_crane_travel` | - | prismatic | +X | 0 .. 193.7 | 124 | cup over the feeder | CAD |
| `mpo_crane_lower` | `mpo_crane_travel` | prismatic | -Y | 0 .. 40 | 0 | up | estimate |
| `mpo_turntable` | - | revolute | +Y | 0 .. 180 | 0 | at the gripper; 90 conveyor, 180 saw | estimate |
| `mpo_saw`, `mpo_belt`, `sld_belt` | - | continuous | +Y, +X, +X | - | 0 | - | CAD |
| `pan` (SSC) | - | revolute | -Y | -88.8 .. 89 | 22.5 | camera to the front | measured |
| `tilt` (SSC) | `pan` | revolute | +X | -88.8 .. 88.4 | -15 | level; negative is down | measured |

DPS has no axes. The default pose: HBW in its park position at the conveyor
end, the camera turned 22.5 degrees to the left and 15 degrees down (photos),
all other axes as in the CAD.

## Axes that do not move yet

The moving part of these axes is in one CAD mesh with a fixed part. Cut the
mesh into the moving part (rod, push plate) and the fixed part (barrel,
holder) first:

- SLD ejectors white, red, blue: `SLDPistonWhite`, `SLDPistonRed`, `SLDPistonBlue`.
- MPO ejector: `FeederPiston` (it rides on `mpo_turntable`).

Also: the rod of the oven door cylinder is in `MPOOvenDoorCompressorCircuit`
and stays when the door opens. The belts themselves do not move; only the
drive rollers turn.

## Open points

Check on the real factory: the VGR angle scale (calibrated on the CAD only),
the strokes of the oven door, the feeder and the MPO gripper, and the angles
of the turntable.
