# ELECTRONICS: TXT controller, adapter boards, gateway, router

The electronics that are not a station or the PLC: the TXT 4.0 controller at
the front, the five green adapter boards (one per station with PLC I/O), the
Raspberry Pi IoT gateway and the travel router. The model shows their
housings, the lettering, LEDs and connectors that are visible in our photos.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/electronics.py` |
| Part file | `factory_models/factory_24v/parts/txt.glb`, `adapter_boards.glb`, `iot_gateway.glb`, `router.glb` |
| Nodes | `TXT`, `ADAPTER_BOARDS` with `adapter_board_HBW`, `adapter_board_SSC`, `adapter_board_MPO`, `adapter_board_VGR`, `adapter_board_SLD`, `IOT_GATEWAY`, `ROUTER` |

Each adapter board node has a `plc_header` property: the factory-frame point
(mm) where the grey PLC ribbon plugs into ST1. The module exports the same
points as `RIBBON_HEADERS` and the board positions as `ADAPTER_BOARDS`.

The green LED row at the bottom left of photo 2 is not drawn here: it is the
fuse edge of the PLC connection board inside the PLC carrier (part PLC).

## Dimensions and sources

| Item | Value | Source |
|---|---|---|
| TXT 4.0 housing | 90 x 90 x 17.5 mm | `ft_TXT40_controller_operating_manual_EN.pdf` p30 |
| TXT face layout: display, sockets I1-I8, O1-O8/M1-M4, C1-C4, 9V, S1-S3, ON/OFF | positions to 0.5 mm | same manual, connection drawing p3 |
| TXT display | 36 x 48.5 mm, 2.4 inch, light blue start screen | manual; photo 3 |
| TXT position | centre (-44, -298), stands on Z = 70 | 9 V CAD node `Console`; photos 1, 3 |
| TXT mounting frame under the housing | 6 mm | estimate, photo 3 |
| White USB cable from USB2 into the aisle at x = -75 | path | photos 1, 3, 4; end at (-76, 60) is an estimate |
| Adapter board size | about 128 x 87 mm | scaled from the drawing in `ft_lernfabrik40_24V_occupancy_plans_EN.pdf` p2 (0.2 mm/px; header length, header width and terminal pitch agree) |
| Adapter board layout: ST1, valve clamps, 8 relays, terminals, capacitors | positions from the same drawing | occupancy plans p2 |
| PLC header ST1 | 34-pin (17 x 2) box header, 50.8 x 8.9 x 9 mm | occupancy plans p2-3 |
| Model headers per station | HBW 20 + 14, VGR 16 + 10, MPO 20 + 20, SLD 20 + 14 pins; SSC 20 + 10 | `studica_536634_factory_simulation_24v_extended.pdf` p3; SSC is an estimate |
| One board per station HBW, SSC, MPO, VGR, SLD | 5 boards | PLC connection board has 5 ribbon headers, occupancy plans p20 |
| Board positions and turns | see `ADAPTER_BOARDS` | photos 1-5; good to about 3 cm |
| Standoffs | 9 mm | estimate; keeps boards above the 8 mm station plates |
| Router TP-Link TL-WR902AC | 74 x 67 x 22 mm, on edge at (-179.5, 194) on the 9 V router holder (top Z = 88) | `ft_lernfabrik40_24V_commissioning_EN.pdf` p3; tp-link.com; position from photos 1, 2, 4 and the 9 V CAD node `HBWRouter` |
| Raspberry Pi 4B case | 94 x 64 x 30 mm at (-458, 326) on the lower PLC plate | board 85 x 56 mm; case size and position estimated from photos 1, 2 |

## What is simplified or uncertain

- SMD parts on the boards are a deterministic scatter (fixed seed), not the real placement.
- The relays are flat black blocks; the PLC terminals are drawn as an unfitted low strip, as in photo 3.
- Which of the two boards behind the warehouse is HBW and which is SSC is a guess: the outer one is HBW.
- The MPO board lies in the crowded corner behind the saw tower; its position is the least certain.
- The Pi and router cables end at the PLC CPU at about (-535, 296, 86) and (-500, 290, 90); the real ports are not modelled.
- TXT labels use Blender's built-in font.

## Open points

- Use the photogrammetry positions (`measurements/from_photos.md`) for the boards, Pi and router when they exist.
- IDC plugs and rainbow ribbons on the model headers (part CABLES).
- Router USB power cable from the Pi; router mode switch.
