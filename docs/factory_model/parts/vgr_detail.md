# VGR_DETAIL: wiring that moves with the gripper robot

The 9 V CAD has no wires. On our robot two colour ribbons rise in a V from one black cable tie at the foot of the tower: one goes to the lift
motor, one to the motor of the arm. Each motor has a black terminal strip with red and green plugs and a grey ferrite core in its leads.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/detail_vgr.py` |
| Part file | in `factory_models/factory_24v/parts/vgr.glb` |
| Nodes | `VGR_DETAIL_ROTOR` below `vgr_rotate`, `VGR_DETAIL_ARM` below `vgr_lift`; `VGR_DETAIL_FOOT` below the rotor; `vgr_arm_ribbon_0..7` |

Coordinates in the script are those of the CAD drawing: the robot in the pose in which the CAD draws it (lift 47, turned by -2.9). The two
groups have this frame, in every pose.

## The ribbon that changes its shape

`vgr_arm_ribbon_0..7` are the eight wires of the ribbon to the motor of the arm. Each is a node with `flex_points` and `flex_radius_mm`, like a hose
(`pneumatics.md`), so a viewer needs no flat version. Three points ride with the tower and three with the arm.

At rest the ribbon follows photo 3 within about 5 mm. With the arm down it hangs in a loop beside the tower, as in the frames. The real loop
swings out more to the side when the arm is half way down (frame 475). The length of the curve changes by up to a third over the stroke.

## Dimensions and sources

Points are triangulated from pictures with different poses of the robot, after a fit of each pose: photos 1 and 3, frames 29, 35, 37 (rest) and
frames 404, 475, 539 of `order_white_20261130`. The rays meet within 1 mm for most points; good to +-2 mm.

| item | value (CAD drawing, mm) |
|---|---|
| Terminal strips | 30 x 15 x 10; lift motor: behind it, middle (128.5, -138, 335.5); arm motor: on its +X side, middle (104, -60, 251) |
| Plugs | rows 1, 3, 4 and 6: green, red, green, red, on both sides, 12 long |
| Ferrite cores | 9.6 across, 26 long |
| Cable tie | (100.3, -116.5, 174.2) |
| Ribbons | eight wires each, pitch 1.27 (common value); photo 3 shows the colours: brown to grey, and white, black, brown to blue. The one to the lift motor turns its edge to the front on the way down: 10 mm wide below the motor, 7.5 above the tie (photo 3) |
| Ribbons below the tie | flat behind the foot of the tower, y -132 to -112, then a fold at x 35 to 56 and a bow down in front of it (frames 28 and 29 at height 113, photo 1); +-4 |
| Block beside the front end of the arm | x 51 .. 65, y -277.5 .. -262.5, top z 276 |

## Pose of the real robot

A fit of picture patches (static parts correct the camera, parts of the arm give the joints) gives, with the CAD drawn at lift 47:

| picture | `vgr_rotate` | arm out from its place in the CAD (`vgr_extend` + 5) | `vgr_lift` |
|---|---|---|---|
| rest: photo 1 | 0.3 | 8.1 | -1.0 |
| rest: photo 2 | 0.7 | 5.2 | -0.1 |
| rest: photo 3 | -0.2 | 4.2 | 0.2 |
| rest: frames 29, 35, 37 | 0.2, -0.3, 0.3 | - | -0.1, 0.1, -0.2 |
| `sld_white` (1770, 1370, 3100 counts) | 89.9 | 60.2 | 120.7 |
| `mpo` (3500, 3400, 1800) | 179.2 | - | 72.4 |
| `nfc` (700, 900, 2450) | 37.4 | 37.4 | 96.0 |
| `dps_out` (970, 2070, 1480) | 49.9 | 81.2 | 57.4 |
| over the warehouse conveyor (5350 counts) | 271.7 | in motion | 0.1 |

A line through these values gives 19.70 +-0.10 counts per degree, 0.0390 +-0.0005 mm per count for the lift and 0.0377 +-0.0009 for the arm.
The values of `joints.py` (19.75 and 0.0385) hold. The arm rests 5 +-1 mm out from its place in the CAD. The targets are the defaults of fischertechnik's PLC program; ours may be taught anew,
which can explain the differences of up to 2 degrees and 3 mm.

## What is simplified or uncertain

- The single leads follow the pictures only roughly, and which wire goes to which plug is partly an estimate.
- The bow of the ribbons goes down in front of the tower. How they pass the turntable below it is hidden in all pictures.
- The blue hoses and their clips are drawn by `pneumatics.py`.

## Open points

- The strip on the motor of the turntable does not turn with the robot: `cables.py` draws it.
