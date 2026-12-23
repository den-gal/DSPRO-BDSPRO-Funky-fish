# WORKPIECES: the pucks and their containers in the high-bay warehouse

The rack is full in the model: nine black containers, each with a puck, three of each colour.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/workpieces.py` |
| Part file | `factory_models/factory_24v/parts/workpieces.glb` |
| Nodes | `WORKPIECES`; `container_A1` ... `container_C3` (property `slot`); child of each: `workpiece_<slot>_<colour>` (property `colour`) |

Slots: rows A (top) to C (bottom), columns 1 (next to the conveyor, -Y) to 3 (back, +Y), as the PLC counts.
Every container and puck has its origin at the centre of its underside.
To move a container with its puck, move `container_<slot>`. To move only the puck, reparent `workpiece_*`.
The colours are the stock of the recorded white order (`STOCK` in the script). Photo 2 shows another stock.

## Dimensions and sources

Positions are in mm, in the frame of the factory.

| Item | Value | Source |
|---|---|---|
| Puck, diameter | 26 | fischertechnik, name of article 174622 ("Workpiece D26 lower part") |
| Puck, height | 14 | not official for this puck; the older one (133200) has it, and photo 2 agrees |
| Puck, edge of the lid | round, 1 mm | photo 2 |
| Container (art. 160551) | 29.5 x 29.5 x 17.5 | fischertechnik, name of the article |
| Container, rim and wall of the round well | 1.0 and 0.9 (+-0.2) | photo 2, 7 fold enlarged |
| Channel through the underside, for the fork | 17.6 wide (+-1), 3.3 high (+-0.4) | photo 2, five containers |
| Top of the puck above the underside of the container | 18.8 (+-0.6), so 1.3 above the rim | photo 2, five containers |
| Floor of the container | 4.8 | from the line above, less 14 |
| Rack centre in X | -238.8 | CAD node `HBWBay` |
| Columns, centre in Y | 1: -50.7, 2: 39.3, 3: 129.3 | CAD node `HBWBay` |
| Rows, underside of the container in Z | A: 273.6, B: 220.1, C: 160.1 | CAD node `HBWBay`; photo 2 agrees within 0.6 (mean of a row) |

The channel is open to the crane and to the back. The plate of the fork is 15 mm wide and goes into it.

## What is simplified or uncertain

- In our photos the containers stand up to 2 mm off the middle of their slot. The model puts them in the middle.
- The seam between lid and lower part is at an estimated height. The container hides it.
- The pockets in the corners of the container are 9 mm deep, an estimate.
- No print is drawn on the lid. Our photos show none.
- The sides are vertical. No taper can be seen in photo 2.

## Open points

- Measure the height of a puck and the floor of a container on site.
