# fischertechnik part dimensions for the 24 V Training Factory model

Research pass of 2026-12-18. Downloads are in `files/` (ft:pedia issues in
`files/ftpedia/`, renders of the board drawings in `files/render/`).

Confidence classes:
- **data sheet**: an official fischertechnik document (data sheet, manual, product name).
- **community**: measured or stated by the community (ft:pedia, ftcommunity forum).
- **9V CAD**: bounding box of a mesh in the repo's 9 V CAD
  (`datasets/external/cad_sources/ref/imt_atlantique/training_factory_industry_simplified.glb`, simplified model
  of unknown accuracy). The mesh can contain attached parts. It applies to the 24 V part only
  where the 24 V part uses the same housing, and that is not proven.
- **scaled**: scaled from a drawing. It is an estimate.
- **derived**: computed from an official or community value (for example d = m * z).
- **not found**

## Table

| # | Item | Value | Source | Confidence |
|---|------|-------|--------|------------|
| 1 | Compressor 24 V 144740 / 9 V 121470: housing L x W x H | not found in any official or community text. The 9 V CAD mesh (body + nipple) is 30.0 x 32.6 x 77.6 mm. Its blue box is 30.0 x 65.4 x 32.6 mm | [144740 page](https://fischertechnik.de/en/products/spare-parts/electronics/144740-compressor-24v) (no dimensions); 9 V CAD, mesh `35328_schlauchanschluss_komp`, parts listed in `/dev/shm/factory_24v_work/pneumatics/parts2.txt` (VGRCompressor) | 9V CAD / official: not found |
| 1 | Compressor outlet nipple | In the 9 V CAD: centred on one end face, about 6 mm in diameter, sticks out about 9 mm past the white end cap (12.9 mm long in total). Electrical terminals are at the other end | same as above | 9V CAD |
| 1 | Compressor pressure | approx. 0.7 to 0.8 bar overpressure, diaphragm pump | [144740 page](https://fischertechnik.de/en/products/spare-parts/electronics/144740-compressor-24v) | data sheet |
| 1 | Hose connection for the compressor | separate part 121640 (no dimensions) | [121640](https://fischertechnik.de/en/products/spare-parts/pneumatics/121640-hose-connection-compressor) | data sheet (part no.) |
| 2 | 3/2-way solenoid valve 24 V 77622 (and 35327): body | not found. 35327 has an old version (with 2 x hose connection 35328) and a new version (without 35328) | [77622](https://fischertechnik.de/en/products/spare-parts/electronics/77622-3-2-way-solenoid-valve-24v); `manuals/ft_BA_35327_Hinweisblatt_Magnetventil_solenoid_valve_info_sheet.pdf` | not found |
| 2 | Valve type | made by a third party and brought to ft hose size with white adapters (the 2002 valve) | ft:pedia 2013-4 p.14 ("Ein unabhaengig von fischertechnik produziertes Ventil ... mit den weissen Adaptern auf ft-Schlauchmass gebracht") https://ftcommunity.de/ftpedia/2013/2013-4/ftpedia-2013-4.pdf | community |
| 3 | Cylinders "45" and "60": meaning of the number | the length of the cylinder (45 mm and 60 mm). The current versions have a blue plastic piston rod | ft:pedia 2013-4 p.9 (Abb. 11) | community |
| 3 | Cylinder stroke | 30 mm | ft:pedia 2012-2 ("mindestens 105 mm Laenge, bei gerade einmal 30 mm Hubweg"); ft:pedia 2026-1 ("wie auch die fischertechnik-Zylinder, einen Hub von 30 mm") | community |
| 3 | Cylinder installed length | at least 105 mm of straight space (probably the 60 cylinder extended, including the end fittings) | ft:pedia 2012-2 https://ftcommunity.de/ftpedia/2012/2012-2/ftpedia-2012-2.pdf | community |
| 3 | 60 cylinder with spring 133027 | single-acting, spring return. No dimensions on the page | [133027](https://www.fischertechnik.de/en/products/spare-parts/pneumatics/133027-cylinder-60-with-spring) | data sheet (function only) |
| 3 | Cylinder diameter | not found | - | not found |
| 3 | Vacuum suction cup: diameter | not found in text. 9 V CAD mesh `sauger`: 11.4 x 11.4 x 15.7 mm (simplified, doubtful) | 9 V CAD | 9V CAD / not found |
| 4 | Pneumatic hose blue 122363 | ID 2.0 mm x OD 3.6 mm ("specified as 2,0 x 3,6 mm", taken from ft-datenbank). All other ft hoses have ID 2.0 mm. 2 x 4 mm aftermarket hose works | https://forum.ftcommunity.de/viewtopic.php?p=51668 | community |
| 4 | Silicone tube blue 127298 | official name "1.8x1.0x300" (read as ID 1.8 mm, wall 1.0 mm, 300 mm long, so OD about 3.8 mm; the reading of the name is my inference) | [127298](https://fischertechnik.de/en/products/spare-parts/pneumatics/127298-silicone-tube-blue-1-8x1-0x300) | data sheet (name) |
| 4 | Other blue hose part no. | 156107 "Pneumatic hose, blue" (no dimensions) | [156107](https://fischertechnik.de/en/products/spare-parts/pneumatics/156107-pneumatic-hose-blue) | data sheet (part no.) |
| 5 | Encoder motor 24 V 144643 | 60 x 30 x 30 mm. Output shaft D = 4 mm, L = 7.5 mm, 2 flats of 0.7 mm. 2 ft sockets D = 2.5 mm. 4-pin header for the encoder (cable 119785: red +24 V, green 0 V, black pulse 1, yellow pulse 2) | Datenblatt Encodermotor 24V Art.-Nr. 144643 (FT-T-KN 11.04.2017), copy inside Conrad PDF https://asset.conrad.com/media10/add/160267/c1/-/de/002861952DS00/karta-katalogowa-2861952-fischertechnik-3-achs-roboter-mit-greifzange-24v-model-treningowo-symulacyjny.pdf (`files/conrad_2861952_DS.pdf`) | data sheet |
| 5 | Encoder motor 24 V 168988 | 24 V, max. 0.34 A, gearbox 20:1 (in the name), 3 pulses per motor revolution. No dimensions | [168988](https://fischertechnik.de/en/products/spare-parts/electronics/168988-encoder-motor-24v-new-20-4-1) | data sheet (no size) |
| 5 | XS motor (137096) | "just as long and tall as a fischertechnik building block" (that is 30 x 15 mm; reading it as BS30 is my inference) | [137096](https://fischertechnik.de/en/products/spare-parts/electronics/137096-motor-xs-9v-black) | data sheet (qualitative) |
| 5 | Mini motor 24 V 37488 / 9 V 32293 | not found in text. 9 V CAD mesh `32293_MiniMotor`: 47.7 x 30.0 x 22.5 mm (probably includes the shaft and worm) | 9 V CAD | 9V CAD |
| 5 | U-gearbox 31078 (red) | not found in text. 9 V CAD mesh `31078_U_getriebe` / `u_getriebe`: 32.8 x 18.3 x 16.8 mm | 9 V CAD | 9V CAD |
| 5 | S-motor | not found | - | not found |
| 6 | Mini switch 37783 | not found in text. 9 V CAD `mini_switch`: 35.6 x 18.0 x 9.5 mm | 9 V CAD | 9V CAD |
| 6 | Phototransistor 36134 | not found in text. 9 V CAD `photo_transistor`: 15 x 15 x 19.7 mm (building-block housing) | 9 V CAD | 9V CAD |
| 6 | Light barrier LED / lens tip lamp | not found in text. 9 V CAD `light_barriers_led`: 15 x 15 x 19.7 mm | 9 V CAD | 9V CAD |
| 6 | Colour sensor | not found for 152063. 9 V CAD `128599_Farbsensor`: 35.2 x 18.3 x 15 mm | 9 V CAD | 9V CAD |
| 6 | NTC | not found | - | not found |
| 6 | USB camera 152522: lens | 1 MP, focus by turning the lens. Lens diameter and position not found | [152522](https://fischertechnik.de/en/products/spare-parts/electronics/152522-usb-camera-black) | data sheet (no size) |
| 6 | Environmental sensor 167358 | board in a housing, connected by ribbon cable (10-pin for TXT, 6-pin version for TXT 4.0), Bosch BME680. Housing size not found | [167358](https://www.fischertechnik.de/en/products/spare-parts/sensors/167358-environmental-sensor); ft:pedia 2025-4, 2026-2/3 | data sheet / community (no size) |
| 6 | NFC reader | on the TXT 4.0 over I2C. NFC workpieces are 174622 to 174627. No ft article number or size for the reader or its red cover found | `manuals/ft_lernfabrik40_24V_occupancy_plans_EN.pdf` p.16; ft:pedia 2023-4 p.58 | data sheet / not found |
| 7 | Adapter board 24 V: connector to PLC | 34-pin, 17 x 2 pin header ST1/ST3 with shroud (box header) | occupancy plans p.2-3; studica extended p.3; operating manual p.8 ("34-pole ST1 connectors") | data sheet |
| 7 | Adapter board: model headers | HBW 20 + 14 pins, VGR 16 + 10, MPO 20 + 20, SLD 20 + 14 (ST1 + ST2, ribbon cable to the model) | `manuals/studica_536634_factory_simulation_24v_extended.pdf` p.3 table | data sheet |
| 7 | Adapter board: other parts | 8 relays (R1..R8, 4 bidirectional motor channels), 4 valve terminal pairs V1..V4, 32 (drawing A) or 30 (drawing B) pluggable screw terminals for the PLC as an alternative to ST1/ST3, PWM jumpers PWM1..4 | same two drawings | data sheet |
| 7 | Adapter board: PCB size, drawing A (occupancy plans p.2) | about 128 x 87 mm (estimate) | scaled, see notes | scaled |
| 7 | Adapter board: PCB size, drawing B (studica extended p.3) | about 118 x 77 mm (estimate; the drawing is schematic) | scaled, see notes | scaled |
| 7 | Adapter board article number | not found | - | not found |
| 8 | Flat plug 31336 (green) / 31337 (red) | pin about 2.5 mm at the base (socket ID about 2.6 mm). Plug body size not found | ft:pedia 2020-1 p.23 ("beim fischertechnik-Stecker knapp 2,5 mm an der Basis"); part names from the ft:pedia 2022-1 parts list | community |
| 8 | Cable from the adapter board to the PLC | 34-conductor flat ribbon cable (follows from the 34-pole ST1 connector). Pitch 1.27 mm is the standard for 2.54 mm IDC, but no fischertechnik source says so | operating manual p.8 | data sheet (pin count) / inference (pitch) |
| 8 | Ribbon cable to the model | conductor count = header pin count (10/14/16/20, see row 7). Colour and pitch not found | studica extended p.3 | data sheet (pin count) |
| 9 | Gears Z10/Z15/Z20/Z30/Z40 | module 1.5. Pitch diameters 15 / 22.5 / 30 / 45 / 60 mm (from the grid). Measured module of the rack is 1.48 mm, so a Z40 pitch radius is about 29.6 mm. Pressure angle about 20 deg. Tip diameter = d + 2m (+3 mm) | ft:pedia 2011-2 p.31-32; ft:pedia 2012-1 p.20-21 | community |
| 9 | Rack (large teeth) | 13 teeth over 60.3 mm, pitch 4.64 mm | ft:pedia 2012-1 p.21 | community |
| 9 | Slewing ring top 31390 | Z58, m 1.5 ("Drehkranz-Oberteil Z58 m1,5 (schwarz)"); bottom 31391 is red. Pitch diameter 87 mm. The 9 V CAD `drehkranz_oben`: 90 x 90 x 10.3 mm (= 87 + 2 x 1.5, consistent) | ft:pedia 2011-2 p.31 ("Drehkranz mit 58 Zaehnen"); ft:pedia 2022-1 parts list; 9 V CAD | community + derived |
| 9 | Worm | ft has worms of m 1.0 (with worm nut) and m 1.5 ("Rastschnecke 20 m1,5", fits Rastachsen). One worm revolution turns a gear one tooth. 9 V CAD `35072_Rastschnecke`: about 21 mm OD. Length of 37926 not found | ft:pedia 2011-3 p.25-26; ft:pedia 2016-1 parts list | community / 9V CAD |
| 9 | Aluminium profile 31226 etc. | not found (cross-section). An eBay listing gives only a length of 270 mm for 31227. Community replaces them with 15 x 15 MakerBeam because the ft profiles are discontinued | ft:pedia 2026-3 p.12 | not found |
| 10 | Station signs | not found as a dimension. In the 9 V CAD the signs are about 60 mm wide (`VGRSign` 60.1 x 30.0 x 24.1 mm with its holder, `HBWSign`/`MPOSign` on a 38464 plate, about 60 x 15-18 mm). DPS sign on plate 38245 = 90 x 15 x 5 mm | 9 V CAD | 9V CAD |

## Notes

### Sources that refused access, or that I did not use
- **ft-datenbank.de**: `robots.txt` is `Disallow: /`. I did not fetch it. The hose value
  (2.0 x 3.6 mm) reaches us only as a quote of ft-datenbank in the forum.
- **printables.com**: WebFetch got HTTP 403. I did not retry.
- **fischertechnik.de product pages** (144740, 121470, 77622, 133027, 31390, 167358, 152522,
  168988, 137096, 122363, 156107): fetched, but none has dimensions in "Technical Data". The
  site search runs on the client, so I could not query it.
- **fiproductmedia.azureedge.net**: no public index. I found the TDB 144643 data sheet as a
  copy inside a Conrad PDF.
- ft:pedia: I downloaded all 63 issues from 2011-1 to 2026-4 (public, ftcommunity.de,
  `files/ftpedia/`) and searched their full text. The pedia.faler.ch title and abstract index
  helped.

### Adapter board scaling (item 7). These are estimates.
Drawing A: `manuals/ft_lernfabrik40_24V_occupancy_plans_EN.pdf` page 2, embedded raster 693 x
493 px, saved as `files/render/occ_board.png`.
- Board outline: x 22.5..660 px (637.5 px), y 46..481 px (435 px).
- ST1 34-pin box header: 255 px long, 44-45 px wide.
- References. A standard 2 x 17 box header at 2.54 mm pitch is about 50.8 mm long and 8.85 mm
  wide. The 8 x 4-pole terminal blocks have 75.9 px per block, which is 18.97 px per pole. At
  3.81 mm pitch (a common pluggable terminal pitch), 3.81 / 18.97 = 0.2008 mm/px.
- The header length (0.199 mm/px), header width (8.85 / 44 = 0.201 mm/px) and terminal pitch
  (0.2008 mm/px) agree. Result at 0.200 mm/px: **about 128 x 87 mm**.
- At this scale the three model headers along the top edge are 35.8, 33.2 and 20.4 mm long.
  These match 2 x 11, 2 x 10 and 2 x 5 box headers (35.6 / 33.0 / 20.3 mm).

Drawing B: `manuals/studica_536634_factory_simulation_24v_extended.pdf` page 3, raster 1021 x
681 px, saved as `files/render/studica_board.png`.
- Board outline: 1004 x 656 px.
- ST3 (34-pin) is 433 px long, which gives 0.117 mm/px. The 30 terminals have a pitch of
  32.7 px; at 3.81 mm that gives 0.1165 mm/px. Both agree. Result: **about 118 x 77 mm**.
- But at this scale the header is drawn only 7.7 mm wide, and ST1/ST2 do not fit their stated
  pin counts. So drawing B is schematic, not to scale. Trust it less than A.
- There are 4 mounting holes at about (100,145), (918,145), (100,537), (918,537) px, which is
  about 96 x 46 mm between centres at 0.117 mm/px.

The two drawings show different board revisions: A has the valve terminals at the top and 32
PLC terminals, B has the valve terminals on the left side and 30 PLC terminals. Neither drawing
has a dimension on it. The inset photo on occupancy plan p.2 (green PCB) matches A. If the model
needs one size, use about 128 x 87 mm and say that it is an estimate.

### About the 9 V CAD values
In the 9 V Training Factory, the compressor, mini motor, U-gearbox, mini switch, phototransistor
and slewing ring look the same as in the 24 V version (the 24 V versions differ in the coil or
motor winding). So the 9 V CAD is the best geometry source I found for them. Caveats:
- The values are axis-aligned bounding boxes of whole glTF meshes in their local frame
  (`glb_mesh.py` was a throwaway script in my scratchpad). A mesh can include attached parts.
  Example: `kompressor1.002` is 150 mm because the mesh contains more than the compressor.
- Use `pneumatics/loose_parts.py` (Blender) to split a mesh into single parts before you trust a
  number. The compressor rows come from that split (`pneumatics/parts2.txt`, VGRCompressor:
  blue 30.0 x 65.4 x 32.6, dark blue 24.4 x 32.2 x 24.4, white 27 x 33 x 27, nipple 6 x 12.9 x 6).
- The 9 V encoder motor 135484/153422 is 30 x 32.6 x 67.8-71 mm in the CAD. The 24 V encoder
  motor data sheet gives 60 x 30 x 30. They are different parts: use the data sheet for 24 V.

### What is official and what is not
- Official (fischertechnik documents): encoder motor 24 V size and shaft, compressor pressure,
  34-pin 17 x 2 PLC header, model header pin counts, relay and valve layout, part names
  (127298 "1.8x1.0x300"; "Drehkranz-Oberteil Z58 m1,5" is the community parts list name, which
  follows the ft naming), XS motor = building-block size (qualitative).
- Community (ft:pedia / forum): gear module 1.5 and pitch diameters, rack 60.3 mm / 13 teeth,
  Z58 slewing ring, cylinder stroke 30 mm and lengths 45/60, 105 mm installed length, hose
  2.0 x 3.6, plug pin about 2.5 mm.
- Everything else is 9V CAD, scaled, derived or not found, as marked in the table.
