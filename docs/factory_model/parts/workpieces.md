# WORKPIECES: the pucks and their containers in the high-bay warehouse

On our factory the high-bay warehouse is full. Nine black containers each hold one puck.
The model shows the nine containers on the shelves of the rack, each with its puck in the colour of photo 2.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/workpieces.py` |
| Part file | `factory_models/factory_24v/parts/workpieces.glb` |
| Nodes | `WORKPIECES`; `container_A1` ... `container_C3` (property `slot`); child of each: `workpiece_<slot>_<colour>` (property `colour`) |

Slots: rows A (top) to C (bottom), columns 1 (back, +Y) to 3 (front, -Y), seen from the crane side.
Every container and puck has its origin at the centre of its underside.
To move a container with its puck, move `container_<slot>`. To move only the puck, reparent `workpiece_*`.

| Slot | 1 | 2 | 3 |
|---|---|---|---|
| A | white | white | red |
| B | red | red | white |
| C | blue | blue | blue |

## Dimensions and sources

Positions are in mm, in the frame of the factory (the frame of the 9 V CAD).

| Item | Value | Source |
|---|---|---|
| Puck | 26 mm diameter, 14 mm high including the lid | fischertechnik parts list (manuals) |
| NFC tag (ring on top of the puck) | 22 mm diameter | fischertechnik parts list (manuals) |
| Container (art. 160551) | 29.5 x 29.5 x 17.5 mm, black | fischertechnik parts list (manuals) |
| Container wall | 1.25 mm | estimate |
| Bed in the container | 7 mm above its underside, so the puck stands about 3.5 mm above the rim | photo 2 |
| Rack centre in X | -238.8 | CAD node `HBWBay`: red supports at x -253.8 to -223.8 |
| Columns, centre in Y | 1: 129.3, 2: 39.3, 3: -50.7 | CAD node `HBWBay`: midway between each pair of supports |
| Rows, underside of the container in Z | A: 273.6, B: 220.1, C: 160.1 | CAD node `HBWBay`: top of the red strips of the supports |
| Which colour is in which slot | table above | photo 2 |
| Puck colours | `puck_white`, `puck_red`, `puck_blue` in `kit.PALETTE` | photo 2 |

Each bay has two red supports. Each support is a 5 mm red strip with a 60-degree block on top.
The blocks leave a 30 mm gap, and the 29.5 mm container stands in it on the strips.
The 9 V CAD has no containers and no pucks, so nothing is duplicated.

## What is simplified or uncertain

- The container is a plain box with a 0.5 mm chamfer. The real one looks slightly tapered and may have slots.
- The lid is not a separate part. The 14 mm height is taken as including it.
- The NFC tag is only a shallow groove, in the colour of the puck.
- One red is used for all red pucks. The red pucks of row B look duller in photo 2.
- How high the puck sits in the container is read off photo 2, not taken from a drawing.
- The slot names follow the view of photo 2. They are not yet checked against the numbering of the fischertechnik dashboard.

## Open points

- Check photos 3 and 5 for a loose puck at the delivery station or the sorting line. None is modelled now.
- Check the slot numbering against the stock messages of the factory over MQTT.
- Add the taper and rim of the container.
