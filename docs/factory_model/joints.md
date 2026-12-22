# Joints of the stations

Each axis of a station is a joint node in the part file of its station. The
parts that the axis moves hang below the joint node. A joint that rides on
another joint hangs below it (HBW: travel, lift, fork). The data is
`JOINTS` in `assets/factory_24v/joints.py`. The same data is in
`assets/factory_24v/joints.json`: joints, named poses (`slot_A1`, `dps_in`,
`eject_red`, ...) and speeds. `build.py` writes the JSON on export.

## How a value moves a node

- The model is exported in the default pose. Each joint has the value
  `rest` in that pose. `rest` is in the `extras` of the node and in the JSON.
- For a value `v`, start from the exported transform of the node. Prismatic:
  move the node by `(v - rest)` mm along `axis_gltf`. Revolute and continuous:
  turn the node by `(v - rest)` degrees about `axis_gltf`, through the origin
  of the node. Use the frame of the node itself; this is the camera rule of
  `docs/camera/model.md`.
- The joints of `joints.py` are not turned in the world. Their axes are thus
  the glTF axes of the model (Y up). One is turned: `vgr_extend`, by -1.67 degrees, because the arm does not run
  along the axis of the factory.
- `travel` of `vgr_lift` (5 mm) is the lift at which the arm may turn and extend. The order and the moves of the page use it.
- `travel`, if a joint has it, is where the joint stands while the station moves its other axes
  (`vgr_lift`: 5, because the arm touches the head of the tower above that).
- Keep `v` in `range`. A belt moves `belt_mm_per_deg` per degree of its roller.

## Joints

Axes in glTF axes. PLC: positions of `plc_training_factory_24v` (Main.scl,
`gtyp_HBW`, `gtyp_VGR`), converted with 0.0385 mm per count and 19.75 counts
per degree (VGR, calibrated on two targets in the CAD).

| Joint | Rides on | Kind | Axis | Range | Rest | Zero | Source |
|---|---|---|---|---|---|---|---|
| `hbw_travel` | - | prismatic | -Z | 0 .. 304.1 | 0 | switch at the conveyor end | PLC; zero from photos 1 and 2 |
| `hbw_lift` | `hbw_travel` | prismatic | -Y | 0 .. 129 | 0 | top; positive is down | PLC; zero from photos 1 and 2 |
| `hbw_fork` | `hbw_lift` | prismatic | +X | 0 .. 38.8 | 0 | retracted; 38.8 below the container and over the belt | photos 1 and 2 |
| `hbw_belt` | - | continuous | -Z | - | 0 | drive drum | CAD |
| `hbw_wheel_end`, `_left`, `_right` | - | follows `hbw_belt` | -Z | - | 0 | wheels that the belt turns | CAD |
| `vgr_rotate` | - | revolute | +Y | 0 .. 272 | 0 | reference, arm to the front | manual 270 deg, PLC |
| `vgr_lift` | `vgr_rotate` | prismatic | -Y | 0 .. 120 | 0 | top; positive is down; the CAD draws 47 | manual; zero from 3 photos and 12 frames |
| `vgr_extend` | `vgr_lift` | prismatic | +Z | 0 .. 140 | 0 | retracted; the CAD draws -5 | manual; zero from photos and frames |
| `mpo_oven_door` | - | prismatic | +Y | 0 .. 30 | 0 | closed | estimate |
| `mpo_oven_feeder` | - | prismatic | +Z | 0 .. 70 | 0 | in the oven | estimate |
| `mpo_crane_travel` | - | prismatic | +X | 0 .. 193.7 | 124 (CAD) | cup over the feeder | CAD |
| `mpo_crane_lower` | `mpo_crane_travel` | prismatic | -Y | 0 .. 40 | 0 | up | estimate |
| `mpo_turntable` | - | revolute | +Y | -270 .. 0 | 0 | at the gripper; -180 saw, -270 conveyor (clockwise from above) | frames |
| `mpo_eject` | `mpo_turntable` | prismatic | +Z | 0 .. 31 | 0 | retracted; 31 at the turntable edge | CAD |
| `sld_eject_white`, `_red`, `_blue` | - | prismatic | -X | 0 .. 28 | 0 | retracted; 24 at the chute edge, at 28 the axle meets its bearing | CAD |
| `mpo_saw`, `mpo_belt`, `sld_belt` | - | continuous | +Y, +X, +X | - | 0 | - | CAD |
| `pan` (SSC) | - | revolute | -Y | -88.1 .. 49.7 | -12.3 (home) | camera to the front | measured |
| `tilt` (SSC) | `pan` | revolute | +X | -77.1 .. 66.6 | -10 (home) | level; negative is down | measured |

DPS has no axes. `pan` and `tilt` are real degrees. The unit reports other numbers: `docs/camera/pan_tilt_unit.md` has the conversion.

## Joints that follow

A joint with `follows` in the JSON has no motor. Another joint turns it:
value = `rest` + `ratio` x (value of the leader - `rest` of the leader).
No timeline and no move may set it. The page (`joint_player.js`) and Python (`with_followers` in `glb.py`) calculate it.
The three wheels of the warehouse conveyor turn 1.4 times as far as the drum `hbw_belt`.

## Idle poses

The pose `idle` of a station is where the camera frames and photos show it before and after an order. Orders start and end there.
`park` of the PLC is another position; nothing uses it as a rest. A station without the pose `idle` waits as exported (`rest`).

| Pose | Values | Seen in |
|---|---|---|
| `HBW.idle` | travel 0, lift 0, fork 0 | photos 1 and 2 |
| `VGR.idle` | arm to the front, in, lift 0 | 3 photos, 12 frames |
| `MPO.idle` | crane over the turntable (193.7) | frame 233 of `errors/sorting_line_error` |

## Speeds

`speed` and `acceleration` are in the JSON, with the source of each number (last fields of each `Joint` in `joints.py`).

| Joints | Speed | From |
|---|---|---|
| `hbw_travel`, `hbw_lift`, `hbw_fork` | 18 mm/s | recordings |
| `vgr_lift`, `vgr_extend` | 16 mm/s | recordings |
| `vgr_rotate` | 16 deg/s | recordings |
| `mpo_crane_travel` | 17.5 mm/s | recordings |
| `mpo_oven_feeder` | 60 mm/s | recordings |
| belts | about 50 mm/s (190 deg/s) | recordings, HBW only |
| `mpo_turntable` | 130 deg/s | frames |
| cylinders, saw | 80 mm/s, 900 deg/s | estimate |
| `pan`, `tilt` | 90 deg/s | set higher than the real 20, so that the model catches up |

## Cylinder rods and what does not move

In the CAD, the cylinder rods are one mesh with their barrels.
`stations/cylinders.py` takes them apart before the joints are made:
`SLDPiston*Rod` move with `sld_eject_*`, `FeederPistonRod` with `mpo_eject`,
and `MPOOvenDoorRod` (the two rod tips) with `mpo_oven_door`.

The links of the MPO and SLD belts run with their rollers (`links` in the JSON).
The belt of the HBW is two smooth cords: only its drum and its wheels are seen to turn.
Hoses with `flex_points` bend with the axes (`animation.md`); the others are static.

## Open points

Check on the real factory: the VGR targets (single ones are up to 3 mm and 2 degrees off in the frames),
the strokes of the oven door, the feeder and the MPO gripper, and the angles
of the turntable.
