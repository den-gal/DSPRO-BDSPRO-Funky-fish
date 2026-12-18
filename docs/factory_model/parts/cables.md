# CABLES: flat cables, network cables and single wires

The real factory is full of cables: grey flat cables from the PLC to the adapter boards, colour-coded flat cables from the boards to the stations, short single wires and twisted pairs at every motor and sensor, the white USB cable of the TXT controller and white network cables.
The model draws a representative set of each. The routes are examples read off the photos, not a wiring plan.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/cables.py` |
| Part file | `factory_models/factory_24v/parts/cables.glb` |
| Nodes | `CABLES`, `CABLES_RIBBONS` (`ribbon_grey_PLC_<board>`, `ribbon_rainbow_<station>_<where>`, `*_plug_start/end`), `CABLES_NETWORK` (`usb_TXT`, `lan_gateway_router`), `CABLES_WIRES` (`wire_<station>_<n>`, `*_plug`) |

## Dimensions and sources

| Item | Value | Source |
|---|---|---|
| Grey flat cable | 43 mm wide, 1.2 mm thick (34 wires at 1.27 mm, for the 17 x 2 PLC header) | pitch: standard flat cable; header: `ft_lernfabrik40_24V_occupancy_plans_EN.pdf` p2 |
| Grey cable routes | PLC back, across the warehouse plate in front of its two boards, aisle between warehouse and MPO in loose folds, across the middle to the sorting line board, behind the oven to the MPO board | photos 1, 2, 3, 5 |
| Colour-coded flat cable | 13 mm wide, 10 strands (`kit.RAINBOW`) | photos 1, 2, 3; width estimate |
| Single wires and pairs | radius 0.75 mm; pairs twisted at 9 mm pitch; plug 5 x 5 x 7 mm, green or red | photos 1, 3, 4; estimate |
| USB cable of the TXT | radius 2 mm, white | photos 1, 4; estimate |
| Network cable | radius 2.6 mm, white | photos 1, 2; estimate |
| Board and header positions | from `electronics.ADAPTER_BOARDS` and `RIBBON_HEADERS` | electronics.py |
| Heights | tray 63 mm, station plates 71 mm, link rails 84 to 91 mm, VGR valve block 97 mm | 9 V CAD footprints |
| Part positions for the wires | plug points at motors, switches, light barriers | 9 V CAD bounding boxes, rounded |

## How the cables are drawn

- Each cable is a `Route`: kind, size, control points, normals of the flat side, plugs.
- A point with (x, y) lies on what is below it: `SURFACES` (rectangles of tray, plates and rails), the adapter boards and the flat cables drawn before. A point with (x, y, z) is held there.
- Over an edge a cable bridges the step instead of following it.
- Helpers: `sag` (cable hung between two points), `fold` (flat cable folded over to change direction), `twist` (loose half twist).
- The wires are random with a fixed seed (24); the same build gives the same wires.

## What is simplified or uncertain

- Routes are good to a few centimetres. The real cables are more numerous and more tangled.
- Wires go from a part straight to the end of the station's flat cable, with one hanging loop. They do not follow the frames of the stations, so a few may pass through a part.
- The wire plug points of the camera station and the warehouse crane are rough; the crane moves.
- A fold is drawn as a roll over the edge, not a sharp crease.
- Flat-cable ends at the stations end in the open; the real ones have fischertechnik connectors.

## Open points

- Run a collision check of every route against the station meshes and fix the wires that cut through parts.
- More wires per station (photos show 10 to 20 per station), routed along the frames with cable ties.
- Grey cable from the board area to the delivery station and the spare loops at the PLC (photo 1).
- Connect the PLC patch cables of `plc.py` to the gateway port; check that USB and network ends meet the ports of `electronics.py`.
