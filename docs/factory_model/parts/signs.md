# SIGNS: name signs of the stations

Five stations have a name sign: a yellow plate with a white sticker and bold italic black print. The model draws all five. The CAD has signs of
another look at the same places; their plates and labels are set to `null` in `stations/nodes.json`, and only the mounts are used.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/signs.py` |
| Part file | `factory_models/factory_24v/parts/signs.glb`; the sign of the gripper robot is in `vgr.glb` |
| Nodes | `SIGNS`, `sign_hbw`, `sign_vgr`, `sign_dps`, `sign_sld`, `sign_ssc`; each has `plate`, two `clip`, `label`, `lettering` |

`sign_vgr` hangs on the joint `vgr_lift`, so it goes up and down with the arm. Without the CAD it hangs on `SIGNS`.
The multi-processing station has no plate: its name is a white sticker on the oven beam, drawn by `stations/mpo.py` as `MPOOvenSign` (`stations.md`).

## Dimensions and sources

| item | value | source |
|---|---|---|
| Plates | 60 x 15 mm, delivery station 90 x 15 mm, 2.9 mm thick | photos 1 and 3: 59.4 x 15.1 and 90.8 x 14.8 measured; thickness from the upper face of two signs in photo 3 (2.6 and 3.3) |
| Places | those of the CAD signs | corners triangulated in photos 1 and 3, see below |
| Yellow border | another one for every sign, 0.3 to 2.5 mm: the stickers are put on by hand; their corners are nearly square (radius 0.7) | photo 3, +-0.3 |
| Colour of the plates | `sign_yellow`, more lemon than the yellow bricks: 1.3 times as much green for the same red | photos 1, 2 and 3 |
| Print | capitals 2.7 mm; widths 44.7, 49.0, 59.8, 26.0 and 25.7 mm | photo 3, +-1 |

Middle of the front face, measured minus CAD (mm). The depth (y) of the two signs at the back is good to 4 mm, all else to 1 or 2 mm.

| sign | x | y | z |
|---|---|---|---|
| High-Bay Warehouse | +2.3 | +2.2 | -0.8 |
| Vacuum Gripper Robot (arm at rest) | +1.0 | -0.2 | +0.4 |
| Delivery and Pickup Station | +0.5 | +1.0 | -1.3 |
| Sorting Line | -1.1 | +1.3 | -0.3 |
| Sensor Unit | -0.4 | +5.1 | -2.5 |

## What is simplified or uncertain

- The print is Inter, the font that comes with Blender: thickened, stretched and slanted. The real type is another
  heavy sans serif, much like Helvetica.
- The clips behind the plate are plain boxes.

## Open points

- None.
