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
| TXT 4.0 | 90 x 90 x 17.5 mm, centre (-49, -298), z 71 to 88.5 in its middle | manual p30; corners in photos 1 and 3 (+-1) |
| TXT lean | 2.3 degrees about Y, the left side 3.6 mm lower: only two bricks at its right side hold it (`stations/dps.py`) | the four corners of its face in photos 1 and 3, gaps up to 0.4 |
| TXT face | sockets 7.5 mm apart (the drawing of the manual has 8), display 37.4 x 48.8, prints, light line round the face | photos 1 and 3, cut with the leaning face, +-0.4; page on the display from photo 1 |
| TXT display | saturated blue, text a little lighter | photo 1; photo 3 looks from further below and shows it pale grey blue |
| TXT case | step between the two halves at 8.8 mm, speaker slots right below it, two feet | photo 3, +-1 |
| Raspberry Pi case | HighPi Pro, 106.5 x 67 x 41.45 mm, centre (-337, 317), on the plate at z 71 | HiPi Industries drawing; photos 1 and 2: 100 x 62 between the round corners, top at z 112 to 114 (+-3) |
| Openings of the case | USB, USB, RJ45, two arches of hexagons, slot under the lid on the long side | same drawing; photo 2 shows the same |
| Router TL-WR902AC | 67 x 74 x 22 mm, centre (-199, 189), z 116 to 190 | tp-link.com; LEDs in photos 1 and 3 (gaps 0.5 and 0.2, +-2) |
| Router face | warm grey, mirrors its surroundings; a white rim of 1.7 mm round it; three LEDs, dark green with a pale middle | photos 1 and 3; LED places from the TP-Link guide 2022 |
| Router holder | red plate 15 x 60 mm and a column of black 15 mm blocks with grooves, x -163 to -148, front at y 187, top at z 174 | upper corners in photos 1 and 3, gaps up to 1.0 |
| Adapter board | 128 x 87 mm; pads, holes and parts from the drawing at 0.2 mm per pixel | occupancy plans p2, checked on the bare pads of the SLD board in photo 3 |
| Terminal blocks | blocks of four poles, 15.3 mm: smooth lid 9 mm high, four ribs, lower lip with levers | photo 3 (SLD), photo 1 (MPO), photo 2 (105 and 108 mm for seven), +-0.4 |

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

The five boards are the same print with other parts on it. The PLC side has seven blocks (SLD: five, with gaps), the valve side none (HBW, SSC),
one (VGR) or two (MPO, SLD). Only MPO and SLD have pale levers. Only SSC has the 9 V supply of the TXT: choke, capacitor and two posts with plugs;
the others have two bare square pads with a hole there (photo 1, SLD).

## What is simplified or uncertain

- Pads and holes are in their places; pads are 0.15 mm larger than on the drawing, because they glare in the photos. The vias and the dust on the TXT are a scatter with a fixed seed.
- Which small parts are soldered in is an estimate: diodes and resistors stand where the relay beside them stands.
- The front of the router reads a little darker than in photos 1 and 3, although its colour is light: little light reaches it in the model.
- The display shows one page of the program on the TXT. Length and place of every row are from photo 1. Most of its small text cannot be read in the photos; those words are invented, and so are those on the type plate of the router.
- Photos 1 and 3 show the MPO board 15 mm further to the back and the SLD board 2.6 mm further to +X than the table above. The cables hang on
  the same numbers of `layout.py`, so board and cables have to move together.
- The valve terminals of the gripper board (one block) are an estimate. The third header of the SSC board is placed
  with the drawing only.
- The length of the Pi case is 4 % less in the photos than on the drawing. Its round corners explain about half of it.
- The power cable of the router is hidden between the Pi and the router; its path there is a guess.
- The black USB cable of the TXT runs on to the camera station; the model ends it beside the long strut.
