# ELECTRONICS: TXT controller, adapter boards, Raspberry Pi, router

The electronics that are not a station or the PLC: the TXT 4.0 controller at the front, five green adapter boards (one
for each station with PLC I/O), the Raspberry Pi in its case and the travel router.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/electronics.py`; positions in `assets/factory_24v/layout.py` |
| Part files | `txt.glb`, `adapter_boards.glb`, `iot_gateway.glb`, `router.glb` in `factory_models/factory_24v/parts/` |
| Nodes | `TXT` (`housing`), `ADAPTER_BOARDS` with `adapter_board_HBW`, `_SSC`, `_MPO`, `_VGR`, `_SLD`, `IOT_GATEWAY` (`pi_case`), `ROUTER` (`housing`) |

For the cables: `layout.ST1_HEADER` and `layout.MODEL_HEADERS` give the top centre of every header, `layout.on_board()`
any other point of a board.

## Dimensions and sources

| Item | Value | Source |
|---|---|---|
| TXT 4.0 | 90 x 90 x 17.5 mm, centre (-49, -298), on the plate at z 71 | manual p30; two corners in photos 1 and 3 (gaps 0.1 and 0.5, +-1) |
| TXT face | sockets, display, prints | connection drawing of the manual p3 |
| Raspberry Pi case | HighPi Pro, 106.5 x 67 x 41.45 mm, centre (-337, 317), on the plate at z 71 | HiPi Industries drawing; photos 1 and 2: 100 x 62 between the round corners, top at z 112 to 114 (+-3) |
| Openings of the case | USB, USB, RJ45, two arches of hexagons | same drawing; photo 2 shows the same |
| Router TL-WR902AC | 67 x 74 x 22 mm, centre (-199, 189), z 116 to 190 | tp-link.com; LEDs in photos 1 and 3 (gaps 0.5 and 0.2, +-2) |
| Router face | dark, glossy, three green LEDs | photos 1 and 3; LED places from the TP-Link guide 2022 |
| Adapter board | 128 x 87 mm; all parts from the drawing at 0.19 mm per pixel | occupancy plans p2 |
| PLC terminals | seven blocks of four, 107 mm | photo 2 (105 and 108 mm), frame of the gripper board |

### Adapter boards

| Board | Centre, turn | Top | How measured | Relays | Model headers |
|---|---|---|---|---|---|
| HBW | (-190, 266.5), 180 | 75 | photo 2: -X edge and terminal strip, +-3 | 8 | 20 + 14 |
| SSC | (-28, 310.5), 180 | 75.5 | corner in photos 1 and 2, gap 0.1, +-1.5 | 4 (R3 to R6) | 10 + 14 + 10 |
| MPO | (173, 296), 180 | 77.5 | corner in photos 1 and 3, gap 1.2, +-2 | 6 (not R3, R4) | 20 + 20 |
| VGR | (32, 13), 180 | 75 | corner in photos 1 and 3, gap 0.9; frame 17 fits on all edges, +-2 | 6 (R1 to R6) | 16 + 10 |
| SLD | (236.5, -18), -90 | 75 | two corners in photos 1 and 3, gaps 0.8 and 2.3; frames 14 and 15, +-1.5 | none | 20 + 14 |

Relays and pins: tables on occupancy plans p3. Places of the model headers: photos of four boards in the Studica
booklet 536634, checked on the two plugs of the SLD board in photo 3.

## What is simplified or uncertain

- Solder pads and small parts are a scatter with a fixed seed. Relays, chips, headers and terminals are in their places.
- The valve terminals of the gripper board (one block) are an estimate. The third header of the SSC board is placed
  with the drawing only.
- The length of the Pi case is 4 % less in the photos than on the drawing. Its round corners explain about half of it.
- The power cable of the router is hidden between the Pi and the router; its path there is a guess.
- The black USB cable of the TXT runs on to the camera station; the model ends it beside the long strut.
