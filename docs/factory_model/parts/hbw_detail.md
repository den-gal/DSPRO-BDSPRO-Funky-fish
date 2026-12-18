# HBW_DETAIL: print on the high-bay warehouse

The warehouse comes from the 9 V CAD, which matches our 24 V warehouse part for part.
The one thing our photos show and the CAD lacks is the white "24V" print on the black lamp of the inner light barrier of the conveyor.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/detail_hbw.py` |
| Part file | `factory_models/factory_24v/parts/hbw_detail.glb` |
| Nodes | `HBW_DETAIL`, `lamp_print_24v` |

## Dimensions and sources

| item | value | source |
|---|---|---|
| Lamp housing (CAD node `HBWConveyorLightBarriersLEDStart`) | x -253.8 to -238.8, y -137.7 to -118.0, z 178.2 to 193.2 mm | CAD, measured read-only |
| Face with the print | -X side face of that housing (the lens looks along -Y) | photo 02 |
| "24V" print | capital height 3.5 mm, runs down the face 5 mm from its back edge, letters stand towards -Y | photo 02, size estimated |

## Checked and found in the CAD already

Compared with photos 01 to 05, the occupancy plan p7 and factory components p4:
rack, crane on aluminium rails, red worm drives, conveyor under the red flat roof, encoder motors and mini motors, reference switches, both light barriers (their lamps are lit by `stations.py`), the environment sensor (the green box on the pole at the front, factory components p4) and the sign "High-Bay Warehouse" (text and place are right).

## What is simplified or uncertain

- The print is flat lettering in Blender's built-in font, 0.1 mm proud of the housing.
- Only the lamp at the -X end is seen in a photo. The lamp of the outer barrier (`HBWConveyorLightBarriersLEDEnd`) probably carries the same print; it is not drawn.

## Open points

- The real sign has a yellow frame on all four sides and bold lettering (photo 03); the CAD sign has the yellow edge on top only and regular lettering. This holds for every station sign.
- The crane stands at a different place along its rail in the photos; that is the pose of the CAD, not a missing part.
