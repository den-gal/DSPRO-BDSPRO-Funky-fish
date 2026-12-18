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
| Board positions and turns | see the next table | photo measurement, `/dev/shm/factory_24v_work/photogrammetry/` tools on photos 1, 2, 3, 5 |
| Standoffs | 9 mm | estimate; keeps boards above the 8 mm station plates |
| Router TP-Link TL-WR902AC | 74 x 67 x 22 mm | `ft_lernfabrik40_24V_commissioning_EN.pdf` p3; tp-link.com |
| Router position | front face (LEDs) at y 209, right side at x -164, top at Z 176, each +-8 mm; so centre (-197.5, 220), bottom at Z 102 | measured in photos 1, 2, 4; its left side is hidden by the rack |
| Router holder | two black 15 mm blocks from the HBW plate (Z 71) to Z 102 | estimate; photo 4 shows a black holder |
| Raspberry Pi 4B case | 85 x 62 x 40 mm, centre (-355, 315) on the HBW plate, top at Z 111 | centre, size and top (115 +- 10) measured in photos 1, 2; the height is an estimate |

### Adapter boards

| Board | Centre (x, y), turn | How settled |
|---|---|---|
| HBW | (-181, 270), 0 | Measured in photo 2: -X end at x -245 +-4, black header strip along y 300 from x -211 to -129. Hidden in photo 1 by the router standing over its front edge and by ribbons. Its y extent (227..314) follows from the strip lying about 14 mm inside the back edge, as on the SSC board. |
| SSC | (-26, 311), 0 | Measured in photo 2: -X edge at x -90 (y 280..354), header strip along y 340 from x -71 to +42, +-4 mm. Its corner is seen in photo 1 at (-86, 329). Station assignment: nearest board to the camera station. |
| VGR | (25, 12), 180 | Partly measured: photo 1 orthophoto at Z 85 shows x -38..16, y -16..38. The rest is hidden under the gripper robot. ST1 is turned to the back, as photos 1 and 4 show the black header at its back edge. |
| SLD | (235, -34), -90 | Measured in photos 1 and 3 (orthophotos at Z 85): x 190..280, y -100..32, +-8 mm. ST1 near its -X edge; rainbow cables leave to +X (photo 3). |
| MPO | (190, 290), 90 | Partly measured: photo 1 shows a green strip at x 204..234, y 252..326. The board is placed with its +X edge on that strip and its long side along Y, against the back edge as in photo 5. Its -X part is hidden. |

## What is simplified or uncertain

- SMD parts on the boards are a deterministic scatter (fixed seed), not the real placement.
- The relays are flat black blocks; the PLC terminals are drawn as an unfitted low strip, as in photo 3.
- Which of the two boards behind the warehouse is HBW and which is SSC is a guess from where they lie.
- The MPO board overlaps the 9 V CAD saw tower; photo 1 shows the board where the CAD has the tower, so one of the two is off.
- The Pi LAN cable is drawn by `plc.py` to the Pi plug; the router LAN cable is drawn here from `plc.ROUTER_HANDOVER` to `LAN_PORTS["router"]`. The grey USB cable from the Pi powers the router.
- TXT labels use Blender's built-in font.

## Open points

- Hidden extents of the VGR, MPO and HBW boards.
- IDC plugs and rainbow ribbons on the model headers (part CABLES).
- Router USB power cable from the Pi; router mode switch.
