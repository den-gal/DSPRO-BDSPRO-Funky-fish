# ELECTRONICS: TXT controller, adapter boards, gateway, router, power board

The electronics that are not a station or the PLC: the TXT 4.0 controller at
the front, five green adapter boards between the stations, the Raspberry Pi
IoT gateway, the travel router and the 24 V power distribution board. The
model shows their housings, the lettering, LEDs and connectors that are
visible in our photos.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/electronics.py` |
| Part file | `factory_models/factory_24v/parts/txt.glb`, `adapter_boards.glb`, `iot_gateway.glb`, `router.glb`, `power_distribution.glb` |
| Nodes | `TXT`, `ADAPTER_BOARDS` with `adapter_board_HBW_1`, `adapter_board_HBW_2`, `adapter_board_VGR`, `adapter_board_SLD`, `adapter_board_MPO`, `IOT_GATEWAY`, `ROUTER`, `POWER_DISTRIBUTION` |

Each adapter board node has a `plc_header` property: the factory-frame point
(mm) where the grey PLC ribbon plugs in. The module exports the same points as
`RIBBON_HEADERS` and the board positions as `ADAPTER_BOARDS`.

## Dimensions and sources

| Item | Value | Source |
|---|---|---|
| TXT 4.0 housing | 90 x 90 x 17.5 mm | `ft_TXT40_controller_operating_manual_EN.pdf` p30 |
| TXT face layout: display, sockets I1-I8, O1-O8/M1-M4, C1-C4, 9V, S1-S3, ON/OFF | positions to 0.5 mm | same manual, connection drawing p3 |
| TXT display | 36 x 48.5 mm, 2.4 inch, light blue start screen | manual; photo 3 |
| TXT position | centre (-44, -298), stands on Z = 70 | 9 V CAD "Console"; photos 1, 3 |
| TXT mounting frame under the housing | 6 mm | estimate, photo 3 |
| White USB cable from USB2 into the aisle at x = -75 | path | photos 1, 3, 4; end point at (-76, 60) is an estimate |
| Adapter board 24V layout: PLC header ST1 (17x2), model headers, valve clamps, terminals | arrangement | `ft_lernfabrik40_24V_occupancy_plans_EN.pdf` p2 |
| Adapter board size | 125 x 85 mm; the MPO board 110 x 40 mm | estimate from photos 1, 3, 5 |
| Adapter board positions and turns | see `ADAPTER_BOARDS` | photos 1-5; good to about 3 cm |
| Standoffs | 9 mm | estimate; keeps boards above the 8 mm station plates |
| Router TP-Link TL-WR902AC | 74 x 67 x 22 mm, on edge at (-179.5, 194) on the 9 V router holder (top Z = 88) | Update 1 of the brief (2024 booklet); position from photos 1, 2, 4 and the 9 V CAD "HBWRouter" |
| Raspberry Pi 4B case | 94 x 64 x 30 mm at (-458, 326) | board 85 x 56 mm; case size and position estimate from photos 1, 2 |
| Power board with 8 green LEDs, LED1/LED2, 24 V plug | cover 162 x 44 mm at (-586, 330) | photos 1, 2; sizes estimate |

## What is simplified or uncertain

- SMD parts on the boards are a deterministic scatter (fixed seed), not the real placement.
- The relays of the drawing are drawn as flat black blocks.
- Which board serves which station is a guess from where it lies.
- The MPO board in the gap between the two MPO plates is partly hidden in the photos; its size is a guess.
- Network and USB cables of the gateway and router end at the PLC CPU at about (-535, 296, 86) and (-500, 290, 90); the real ports are not modelled.
- TXT labels use Blender's built-in font, not the fischertechnik font.

## Open points

- Check the board positions against more photos, in particular the two behind the warehouse.
- Model the IDC plugs and the rainbow ribbons on the model headers (cables part).
- Router brand print and the Pi power cable.
