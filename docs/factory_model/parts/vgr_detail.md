# VGR_DETAIL: sign of the vacuum gripper robot

The robot comes from the 9 V CAD, which matches our 24 V robot part for part.
The CAD sign reads "Vakuum Gripper Robot". Ours reads "Vacuum Gripper Robot", so the model puts a new face with that text just in front of the CAD face.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/detail_vgr.py` |
| Part file | `factory_models/factory_24v/parts/vgr_detail.glb` |
| Nodes | `VGR_DETAIL`, `sign_face`, `sign_text` |

## Dimensions and sources

| item | value | source |
|---|---|---|
| Sign face (CAD node `VGRSign`) | x 12.6 to 72.6, z 288.3 to 303.3 mm, front at y -282.2 | CAD, measured read-only |
| New face | same outline, 0.6 mm thick, in front of the CAD face | thickness chosen to cover the CAD letters |
| Text | "Vacuum Gripper Robot", capital height 3.4 mm, black | spelling: photo 03; size: lettering of the CAD node `HBWSign` |

## Checked and found in the CAD already

Compared with photos 01, 03, 04, 05, the occupancy plan p5 and factory components p3:
turntable with the black gear ring, tower with aluminium rails, vertical and horizontal axes with red worm screws, arm with suction cup, the two red gear wheels on top, encoder motors, reference switches, the blue compressor and a valve at the foot.

## What is simplified or uncertain

- The sign hangs on the vertical carriage. The new face is drawn where the CAD has the sign (carriage at the top, as in photo 03). If the carriage is posed lower, the face does not follow it.
- Lettering in Blender's built-in font; the real sign uses bold italic type in a yellow frame.

## Open points

- The valve at the foot of the robot is the 9 V valve in the CAD (grey body, blue coil). Ours is the 24 V valve: white body in a metal frame, copper coil (occupancy plan p5, photos 03 and 05). Changing it means replacing a CAD part.
- The CAD has two white pneumatic cylinders behind the valve (inside `VGRCompressorCircuit`). They are not visible in photos 03 and 05 or in occupancy plan p5. They are in the same mesh as the rest of the pneumatic circuit, so taking them out means cutting that mesh.
