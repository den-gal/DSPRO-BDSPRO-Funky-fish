# HBW_DETAIL: what the CAD of the high-bay warehouse lacks

The warehouse comes from the 9 V CAD (`stations.md`). This part adds what our photos show and the CAD does not have.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/detail_hbw.py` |
| Part file | `factory_models/factory_24v/parts/hbw_detail.glb` |
| Nodes | `HBW_DETAIL`, `lamp_print_24v`, `roof_plate_1` ... `roof_plate_4`, `sensor_cover_socket`, `sensor_cover_supply` |

## Dimensions and sources

| item | value | source |
|---|---|---|
| "24V" print on the lamp of the inner light barrier | capital height 3.5 mm, on the -X face of `HBWConveyorLightBarriersLEDStart` | photo 2, size estimated |
| Plates of the conveyor roof | four, 15 x 75 mm, x -223.8 to -163.8, y -200.8 to -125.8, top z 220.1 | CAD node `HBWConveyorStructure`; photos 1 and 3 show the same edges |
| Bow of the plates | 0.5 to 0.6 mm | estimate: edges straight within 0.6 mm (photos 2 and 3), but the light on them bends (photo 1) |
| Covers on the face of the environment sensor | right socket and 9 V window | photo 1: our sensor has one socket |

`stations/hbw.py` leaves the roof plates of the CAD out, so nothing is drawn twice.

## What is simplified or uncertain

- The roof looks strongly curved in photo 1. That is the reflection of a lamp.
- The lamp of the outer light barrier probably has the same print. No photo shows it.
