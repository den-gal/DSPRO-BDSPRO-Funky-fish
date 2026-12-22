# CABLES: flat cables and single wires

The real factory is full of cables. Grey flat cables run from the PLC to the adapter boards, colour-coded flat cables run from the boards to the stations, and short single wires and twisted pairs run to every motor, switch and sensor.
The model draws all of these. The USB and network cables are drawn by `electronics.py`, the PLC wiring and patch cables by `plc.py`, and the hoses by `pneumatics.py`.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/cables.py` |
| Part file | `factory_models/factory_24v/parts/cables.glb` |
| Nodes | `CABLES`, `CABLES_RIBBONS` (`ribbon_grey_PLC_<station>`, `ribbon_grey_VGR_DPS`, `ribbon_rainbow_<station>_<where>`, `*_plug_start`, `*_plug_end`, `ribbon_tie_<n>`), `CABLES_WIRES` (`wire_<station>_<CAD part>_<n>`, `*_plug`, `*_tie`), `CABLES_ON_<joint>` (wires that move with a joint, hung on the joint node; none at present) |

## Dimensions and sources

| Item | Value | Source |
|---|---|---|
| Grey flat cables | 5 cables of 34 wires, 43 mm wide, 1.2 mm thick, from the five headers HBW, SSC, MPO, VGR and SLD of the PLC connection board to header ST1 of each adapter board | occupancy plans p3 and p20 (`ft_lernfabrik40_24V_occupancy_plans_EN.pdf`); 1.27 mm pitch |
| Where they leave the PLC | `plc.RIBBON_OUTLETS` | plc.py |
| Grey cable to the delivery station | 33 mm (26 wires), from the gripper robot's board to the plate beside the TXT | photo 1; width estimate |
| Routes of the grey cables | one stack: east beside the carrier, 45 degree fold north at x -416, fold east along y 261 over the router LAN and Pi USB cables (Z 78.8) and the warehouse board. From there: HBW folds to the back into ST1 on its own board; SSC runs on along the lane and folds to the back into ST1; MPO goes to the back at x -104, along y 349 and folds forward into ST1; VGR and SLD down the aisle (x -86 and -62) and across the front of the gripper plate (y -17), away from the MPO crane rail | vendor top-down photo (`official_560840_plc`), stacked top-down video, photos 1 and 2; the stretch beside the PLC is an estimate |
| Colour-coded flat cables | 13 mm, 10 strands (`kit.RAINBOW`), from the model headers of each board (`electronics.MODEL_HEADER_PINS`) to an end plug on the station plate (`STATION_ENDS`). The headers of the HBW, SSC and MPO boards face the front (boards turned 180 degrees in `electronics.py`), so their cables leave the front edge directly. Three from the warehouse board pass the router holder (two between its blocks, one east of the east block), then run side by side at x -199, -186, -173 to y -48, -76 and under the rack to the crane; two rubber ties at y 160 and 5. SSC and MPO cables are short and end on the plate in front of their boards | vendor top-down photo, top-down video, photo 2; width estimate |
| Look of the flat cables | grey: light ribs, darker grooves 0.45 mm deep, red stripe on wire 1 (`ribbon_flat`, `ribbon_groove`, `ribbon_mark`); colour: each strand a ridge 0.2 mm high | photos 1 to 4; depths estimated |
| Single wires and pairs | 59 wires (HBW 12, DPS 12, MPO 17, SLD 14, VGR 4), radius 0.75 mm; pairs twisted at a lay of 30 mm; plug 7 x 5 x 5 mm, green or red; black cable ties where a wire comes down a frame | photos 1, 3, 4; sizes estimated |
| Wire end points | on the surface of the motors, switches, light barriers and sensors of the 9 V CAD (node named in `WIRES`) | 9 V CAD |
| Heights | tray 63 mm, station plates 71 mm, link struts between plates: underside 83.6 mm (cables pass below), boards: PCB top + 9.4 mm (relays) | 9 V CAD, electronics.py |
| Triangles | 69 910 (grey 31 666, colour 7 384, plugs and ties 2 940, wires 27 920) | counted on the built part |

## How the cables are drawn

- Each cable is a `Route`. A flat cable has `legs`; a wire has `points`.
- Two legs of a flat cable meet in a true fold: both are cut along the 45 degree crease and the second lies on the first.
- A point with (x, y) lies on what is below it: `SURFACES` (tray, plates), the adapter boards, or a cable or plug drawn earlier (a 4 mm grid of heights, `_bed`). A point with (x, y, z) is held at that height.
- Order: grey cable to the warehouse, colour cables, other grey cables, wires. Later cables rest on earlier ones.
- Board names, sizes and header positions are read from `electronics.py` at build time, and the cable outlets from `plc.py`.
- The wire routes in `WIRES` were planned against the 9 V CAD by scripts in the work directory (`cables/v4/plan3d.py`, `snap.py`), so `cables.py` uses no CAD objects. The planner uses 3 mm cells. A wire may only pass through free cells that touch fixed geometry of its own station, above the plates, and not next to a moving body. So it hugs frames and plates, never crosses bare tray, and ends at the end plug of a colour cable.
- The planner also closes every cell that something passes through in the timeline `order_white_20261130` (`swept.py`: moving bodies, containers, pucks with 4 mm around and 6 mm above), the same chute shifted to the red and blue bins, and the places where pucks are set down at the delivery station. `tools/check_motion.py` on that timeline reports no finding that names a cable.
- A wire on a moving body names its joint (`rides`) and is hung on the joint node (`CABLES_ON_<joint>`). None is drawn at present: on the gripper tower no route is clear of both the turntable (full circle) and the lifting carriage.
- A route check against the station meshes (cable edges included) finds 38 sample points in 17 routes that touch a part (scene cache rebuilt after the boards moved); the list is under Open points.

## What is simplified or uncertain

- Routes are good to a few centimetres. Real wires are bundled more.
- Not drawn, 8 parts: three on the warehouse crane carriage and two on the lifting carriage of the gripper (motor and switch of the arm) because their loops change with the pose; motor and switch on the gripper tower because no route is clear of the turntable and the carriage; the oven crane switch because no supported route was found.
- The wires of the camera station are drawn by `camera_station.py`.
- The fan of the five grey cables beside the PLC is an estimate. In the vendor photo the cables leave the carrier at its back end (about x -450, y 215 to 265), not at `plc.RIBBON_OUTLETS`.
- The model-side header positions on the boards are estimates.

## Open points

- Contacts that remain: grey SSC cable through the 9 V CAD's MPOCompressor and oven structure at x -29, y 252 to 314 (17 samples; the compressor overlaps the SSC board and its ST1); grey MPO cable on the compressor and one hose near x -17 to 1, y 328 to 349; grey HBW edge on the plate edge at (-390, 105); grey VGR corner on the VGREncoderMotor at (35, -56); colour cable to the crane on a link strut (-254 to -269, y -40); SLD ramp cable on a belt support (286, -44); MPO saw cable on the MPOSawStructure, which stands on its header (204, 264); DPS colour cable on a link strut (-13, -246); five wires graze a part.
- The MPO grey cable along y 349 reaches y 370.5, close to the tray rim.
- The SLD grey cable rides over the compressor block on the gripper plate (Z 93); in the vendor photo it lies flat there.
- Add drag chains to the moving crane and the gripper arm, and the wires of the gripper tower.
- If boards, stations or cables move, run the wire planner again (scene cache, `swept.py`, `ribs.py`, `plan3d.py`, `snap.py`, check with `chk.py` and `tools/check_motion.py`).
