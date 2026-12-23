# PNEUMATICS: blue hoses, elbows and T-pieces

The factory has three air circuits: the gripper robot (VGR), the multi-processing station (MPO) and the sorting
line (SLD). The 9 V CAD has compressors, cylinders, most fittings and suction cups, but no hose. This part adds the
hoses, the elbows and two T-pieces that the CAD lacks, and the red clips under the arm of the gripper.
The valves are a part of their own (`valves.md`).

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/pneumatics.py` |
| Part file | `factory_models/factory_24v/parts/pneumatics.glb` |
| Nodes | `PNEUMATICS`; `HOSES_SLD`, `HOSES_VGR`, `HOSES_MPO` with one `hose_<route>` per hose; `HOSE_FITTINGS` |
| In other files | `elbow_mpo_ejector_*` (on `mpo_turntable`, `mpo.glb`), `vgr_arm_clip_*` (on `vgr_lift`, `vgr.glb`) |

Coordinates are millimetres in the frame of the factory. The module is data: a `Route` goes from one nipple (`Port`)
to another through via points; it does not read the CAD.

## Circuits

From the air line plans of fischertechnik (Studica booklet 536634, p. 17, 24, 32):

| station | supply | output |
|---|---|---|
| MPO | compressor, three T-pieces in a row, first nipple of the four valves (oven door, lowering, vacuum, ejector) | door valve: T-piece, both door cylinders in parallel. Lowering valve: crane cylinder. Vacuum valve: one cylinder of the pair at the foot of the oven; the other one sucks at the cup. Ejector valve: pusher on the turntable |
| SLD | compressor, two T-pieces, three valves | each valve to its ejector |
| VGR | compressor, valve | one foot cylinder; the other one sucks at the cup |

## Dimensions and sources

| item | value | source |
|---|---|---|
| hose | silicone, 1.8 x 3.8 mm | vendor table (`HOSE_RADIUS`) |
| hose ends | nipples of the CAD, hose 3 mm over the nipple | CAD; at the three ejectors straight adapters (`adapter_sld_*`) instead of the elbows of the CAD, photo 5 |
| hose ends at the valves | `_valve()`: 17.3 from the top plate along the coil; 26.9 to the side and 1.8 below the plate | photo 3, +-0.7, and web still sM57 0:45 (`valves.md`) |
| two hoses at the valve of the gripper | from the compressor past the corner of the valve and over its adapter in one flat loop, x 91 to 134, z 83 to 92; from the side back to the clip of the CAD at y -58 | photo 3, cut with estimated heights, +-3 mm |
| the two hoses of the oven crane | roof slots x 128.7, y 166.5 and 181.5; clip on the crane; loops up to z 310 and out to x 280 | triangulated in photos 1, 2 and 3, ray gap below 3 mm |
| hose of the gripper cup, loop and arm | loop 75 mm wide, top z 341; three clips under the arm at y -88, -164.5, -248 | photos 2 and 3, gap below 1.5 mm |
| its way down | from the arm to a clip on the back of the left profile of the tower at z 168, from there into the axis of the turntable, two clips on the plate, foot cylinder | photos 4 and 5, gap 0; frames 30 and 36 agree; between clip and axis an estimate; photo 3 (plate, +-2 mm) |
| hose of the ejector | small arch at the pusher, down through the hole in the turntable | photos 1 and 3, frame 12 (+-3 mm); under the turntable web still DAqP 1:04 |
| door hose | along the front edge of the oven plate, y 137, z 77 | frame 6 and photo 1 (+-4 mm), clips of the CAD |
| hoses inside the oven | loops up to z 150 above the T-pieces | web still sM57 0:45 of another unit, +-15 mm |
| SLD supply | arcs over the valves, tops at z 126 to 130; straight hose between the T-pieces at z 105 | photos 1 and 3 (+-2 mm); behind the sign photo 1 only (+-4 mm) |
| SLD outputs | flat on the plate (z 74) through the clips of the CAD, up behind the cylinder in a bow to the adapter, which points to the oven | photos 1 and 5, gaps below 0.2; on the plate photo 5 |

## Moving hoses

Four hoses cross joints: `hose_vgr_vacuum`, `hose_mpo_vacuum`, `hose_mpo_lower`, `hose_mpo_ejector`. Each has two
custom properties (glTF `extras`):

- `flex_radius_mm`.
- `flex_points`: records `{"node": name, "mm": [x, y, z]}`. The point is fixed in the frame of the node: millimetres,
  Blender axes (Z up). In glTF it is `(x, z, -y) / 1000`; apply the current world matrix of the node.

Draw a centripetal Catmull-Rom curve through the current world points (three.js `CatmullRomCurve3(points, false,
"centripetal")`). The mesh in the file is that curve at the default pose. `class Hoses` in
`factory_io/camera/joint_player.js` does this for every node with `flex_points`, with the same curve in `page/tube.js`;
the cable of the camera uses it too.

In the module the points are given in `PHOTO_POSE`, the pose of the factory in the photos, because they were measured
there. `draw_flex()` moves the joints to that pose and back.

The hose of the gripper goes through the axis of the turntable, so a turn of the tower only twists it.

## Length and bends in the named poses

| hose | length at rest, mm | in the named poses |
|---|---|---|
| `hose_vgr_vacuum` | 1105 | 99 to 114 %, longest with the arm down and out |
| `hose_mpo_vacuum` | 574 | 105 % over the oven, 92 % half way; 109 % over the oven with the cup down |
| `hose_mpo_lower` | 487 | 106 % over the oven, 92 % half way |
| `hose_mpo_ejector` | 297 | 100 % at every turn |

Smallest bend radius 3 to 9 mm (centre line); 4 mm at the clip of the crane over the oven.

A control point rides on one node, so a length cannot stay the same in every pose. Two choices keep it within 10 percent:
the loop at the crane goes down with the cup, and the first part of the loop at the gripper stays with the lift when the arm
goes out. Between the roof slots of the oven and the crane there is one point per hose; the measured points there are within 4 mm of the curve.

## What is simplified or uncertain

- The tube keeps no length. See the table.
- Bends at nipples are tighter (3 to 6 mm) than a real hose makes them.
- `verify/overlay.py` does not redraw moving hoses: it shows them in the default pose.

## Open points

- The hoses inside the oven of our unit: no picture shows them.
- Photo 1 shows one more small loop beside the second T-piece of the sorting line (x 387 to 400, y -85 to -70, z about 110). Both its ends are
  hidden and the air plan has no hose for it, so it is not drawn.
