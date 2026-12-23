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
(`pneumatics.md`), so a viewer needs no flat version. Three points ride with the tower and eight with the arm.

At rest the ribbon runs from the tie to the right and up to a red clip below the motor of the arm. The front sees its edge, the back its flat
side: white and blue wire were followed in photos 3 and 5, gaps 0.0, and frame 36 agrees. Its white wire goes round the clip. With the arm
down the ribbon hangs in a loop beside the tower, as in the frames. The real loop swings out more to the side when the arm is half way
down (frame 475). The length of the curve grows by up to a half over the stroke, 73 mm; the real one hangs higher then.

## Dimensions and sources

Points are triangulated from pictures with different poses of the robot, after a fit of each pose: photos 1, 2 and 3, frames 29, 35, 37 (rest) and
frames 404, 475, 539 of `order_white_20261130`. The rays meet within 1 mm for most points; good to +-2 mm.

| item | value (CAD drawing, mm) |
|---|---|
| Terminal strips | 30 x 15 x 10; lift motor: behind it, middle (129.3, -140.5, 336); arm motor: on its +X side, middle (107.5, -59.2, 251.3) (photos 1, 2 and 3; height photo 5) |
| Plugs | rows 1, 3, 4 and 6: green, red, green, red, on both sides, 12 long |
| Ferrite cores | 9.6 across; the one of the arm lies on the edge of its motor, its front end 1.8 lower and over the edge (photos 1 and 5, gaps below 0.1) |
| Leads of the arm motor | from the upper plugs in one bundle through the red clip, once round the ferrite and to the blue plug of the encoder; from the lower plugs in one bow to the clip where the arm ribbon ends (photo 5, cut 4 mm before the motor) |
| Leads of the lift motor | four loops to the right of the strip: their course in photo 3, how far they come to the front in photo 1 |
| Pair of the lift switch | from the end of a six-wire ribbon behind the gears along the crossbar, once round the first clip, through the second, in an arc over the front of the head to the switch (photos 1, 2 and 3: gaps up to 0.8) |
| Plugs of the limit switches | green over red at the lift, red before green at the arm (photos 1 and 3, +-0.7) |
| Cable tie | (100.3, -116.5, 174.2) |
| Ribbons | eight wires each, pitch 1.27 (common value); photo 3 shows the colours: brown to grey, and white, black, brown to blue. The one to the lift motor turns its edge to the front on the way down: 10 mm wide below the motor, 7.5 above the tie (photo 3). Both are drawn as round wires, because they hang in the shade |
| Ribbons below the tie | behind the profile of the tower from z 133 on (photo 3), then on each other along the turntable, a fold at x 39 to 57 and a round bow, top at z 124, down through the middle of the turntable (photo 1); +-4 |
| Block beside the front end of the arm | three black bricks, x 50.2 .. 65, y -274.9 .. -259.9, z 223.3 .. 268.3, with a groove across the top (photos 1 and 3, +-0.7) |
| Red brick on the crossbar at the rear end of the arm | x 61 .. 69, y -58 .. -51, top z 283 (photos 1 and 2, +-1) |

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
- How the ribbons get from the tower to their bow, and how they pass the turntable below it, is hidden in all pictures.
- Which wire of the arm ribbon goes to which plug is hidden in its clip.
- How far the loops at the encoder of the arm motor stand out: photo 5 sees them from that side. They stand out so far that the ribbon of the
  lift passes 2.5 mm behind them when the arm goes down.
- The blue hoses are drawn by `pneumatics.py`; the clip of the hose on the tower (`hose_clip`) is here, because it turns with it.

## Open points

- The strip on the motor of the turntable does not turn with the robot: `cables.py` draws it.
