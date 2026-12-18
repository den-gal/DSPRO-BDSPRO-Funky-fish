# SIGNS: name signs of the stations

Each station of our factory has a name sign: a white label in a yellow holder that frames it on all four sides, with bold italic black print.
The model draws the five signs of this kind (warehouse, gripper robot, delivery station, sorting line, sensor unit) in place of the signs of the 9 V CAD.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/signs.py` |
| Part file | `factory_models/factory_24v/parts/signs.glb` (the gripper sign is in the VGR part, see below) |
| Nodes | `SIGNS`, `sign_hbw`, `sign_vgr`, `sign_dps`, `sign_sld`, `sign_ssc`; each has `holder`, `frame_top/bottom/left/right`, `label`, `lettering` |

## The CAD signs are removed

The new signs supersede the CAD signs. `build()` deletes the faces of the CAD nodes `HBWSign`, `VGRSign`, `DPSSign`, `SLDSign` and `MPOSign` (the sensor unit sign in the camera station) that lie in the box of the sign. A node left without faces is removed.
The black mount under the gripper sign and the post of the sorting line sign are in the same CAD meshes, but they lie outside the box, so they stay.
Without the CAD (`--no-cad`) nothing is removed.
This goes against the rule that only `stations.py` and `joints.py` touch the CAD; the coordinator of the model asked for it. The removal is all in `remove_cad_signs()`.

The gripper sign hangs below the CAD node `VGRVerticalArm`, which `joints.py` moves with the joint `vgr_lift`. It goes up and down with the carriage, as on the real robot, and is exported with the VGR part.

The sign of the multi-processing station is a white sticker on the oven beam without yellow. The CAD has it right, so it stays.

## Dimensions and sources

| item | value | source |
|---|---|---|
| Texts | "High-Bay Warehouse", "Vacuum Gripper Robot", "Delivery and Pickup Station", "Sorting Line", "Sensor Unit" | photo 03 (also 01, 04); the CAD spells "Vakuum" |
| Outline and place | that of the CAD label: 60 x 15 mm (DPS 90 x 15 mm), all facing -Y | CAD nodes above, measured read-only |
| DPS sign size | 90 mm wide, as in the CAD | photo 03, scaled on the red strut below the sign |
| Yellow frame | 1.0 mm wide on all four sides, 0.6 mm proud of the label | photos 03 and 04, estimate |
| Holder | 3 mm deep behind the label | estimate |
| Print | capital height 3.0 mm, slant 0.22, strokes thickened by 0.22 mm; long texts shrink to 86 % of the label width | photo 03, matched by eye |

## What is simplified or uncertain

- The print uses Blender's built-in font, slanted and thickened. The real type is a different bold italic sans serif.
- The holder is a plain box. The clip of the real holder is hidden behind the label and not drawn.
- In photo 03 the DPS sign may sit about 3 mm lower than the CAD label. That is within the error of the comparison, so the CAD place is kept.

## Open points

- None.
