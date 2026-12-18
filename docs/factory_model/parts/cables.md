# CABLES: flat cables and single wires

The real factory is full of cables. Grey flat cables run from the PLC to the adapter boards, colour-coded flat cables run from the boards to the stations, and short single wires and twisted pairs run to every motor, switch and sensor.
The model draws all of these. The USB and network cables are drawn by `electronics.py`, the PLC wiring and patch cables by `plc.py`, and the hoses by `pneumatics.py`.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/cables.py` |
| Part file | `factory_models/factory_24v/parts/cables.glb` |
| Nodes | `CABLES`, `CABLES_RIBBONS` (`ribbon_grey_PLC_<station>`, `ribbon_grey_VGR_DPS`, `ribbon_rainbow_<station>_<where>`, `*_plug_start`, `*_plug_end`), `CABLES_WIRES` (`wire_<station>_<CAD part>_<n>`, `*_plug`, `*_tie`) |

## Dimensions and sources

| Item | Value | Source |
|---|---|---|
| Grey flat cables | 5 cables of 34 wires, 43 mm wide, 1.2 mm thick, from the five headers HBW, SSC, MPO, VGR and SLD of the PLC connection board to header ST1 of each adapter board | occupancy plans p3 and p20 (`ft_lernfabrik40_24V_occupancy_plans_EN.pdf`); 1.27 mm pitch |
| Where they leave the PLC | `plc.RIBBON_OUTLETS` | plc.py |
| Grey cable to the delivery station | 33 mm (26 wires), from the gripper robot's board to the plate beside the TXT | photo 1; width estimate |
| Routes of the grey cables | across the warehouse plate in front of its two boards; down the aisle behind the warehouse, with a crease and a loose twist; across the middle to the sorting line board; behind the oven to the MPO board; a spare loop beside the PLC | photos 1, 2, 3, 5 |
| Colour-coded flat cables | 13 mm, 10 strands (`kit.RAINBOW`), from the model headers on the +Y edge of each board (`electronics.MODEL_HEADER_PINS`) to an end plug on the station plate (`STATION_ENDS`) | photos 1 to 4; width estimate |
| Single wires and pairs | 75 wires, 12 to 14 per station, radius 0.75 mm; pairs twisted at a lay of 24 mm; plug 7 x 5 x 5 mm, green or red; black cable ties where a wire comes down a frame | photos 1, 3, 4; sizes estimated |
| Wire end points | plug points on the motors, switches, light barriers and sensors of the 9 V CAD (node named in `WIRES`) | 9 V CAD |
| Heights | tray 63 mm, station plates 71 mm (raised grid 0.8 mm more), link rails 84 to 91 mm, VGR valve block 97 mm | 9 V CAD footprints |

## How the cables are drawn

- Each cable is a `Route`: kind, size, control points, normals of the flat side, plugs and ties.
- A point with (x, y) lies on what is below it: `SURFACES` (rectangles of tray, plates and rails), the adapter boards, or a flat cable drawn earlier. A point with (x, y, z) is held at that height.
- Over an edge, a cable bridges the step instead of following it.
- Helpers: `sag` (cable hung between two points), `fold` (sharp crease, the second leg on top of the first) and `twist` (loose half twist on edge).
- Board names, sizes and header positions are read from `electronics.py` at build time, and the cable outlets from `plc.py`.
- The wire routes in `WIRES` were planned against the 9 V CAD by a script in the work directory, so `cables.py` uses no CAD objects. Each wire comes out of its plug, goes down past the part to the plate, then follows free plate to the end of its station's colour-coded cable.
- A route check against the station meshes found 38 sample points in 28 routes still touching a part by less than a millimetre. Nothing passes through a body.

## What is simplified or uncertain

- Routes are good to a few centimetres. The real wires follow the frames more closely and are bundled more.
- Parts on the moving warehouse crane carriage have no wires. Their drag chain is not drawn.
- These parts got no wire because no clear route was found: the oven light barrier and switches, the oven crane switch, the blinker, the front LED of the camera station, and the sorting line motor.
- A fold is a sharp corner with the cable doubled. The doubled layer is not cut at 45 degrees.
- The model-side header positions on the boards are estimates.

## Open points

- Route the oven and camera station wires up the frames, and add the skipped parts.
- Add drag chains to the moving crane and the gripper arm.
- Check the outer edges of the wide grey cables for contact. The route check only looks at their centre line.
- If boards or stations move, run the wire planner again (`plan_wires.py` in the work directory).
- Third pass (done): grey and colour routes re-planned for the measured PLC and board positions; grey cables
  lie on the relays of the boards (PCB top + 9.4 mm). Wires no longer fly: the planner drops a wire without a
  short route on a plate (no bare tray, descent within 18 mm of a part); 40 wires remain, 33 dropped.
- Third pass (open): MPO, VGR crane and SLD parts have no wires; the grey cables to VGR and SLD still touch the
  MPO crane rail and carriage near y 100; the router at (-197, 220) blocks the line where the top-view video
  shows three colour cables at x -200; take the routes from measurements/cable_routes_from_video.md.
