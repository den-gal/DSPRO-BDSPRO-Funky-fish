# 24 V Training Factory: 3D sources, station data, kinematics

Date of research: 2026-12-18.

## Bottom line (part B, priority)

**I found no public 3D model of the 24 V build, either the whole factory or a single
24 V station (PLC wiring, adapter boards, 24 V encoder motors, no TXT at the stations).**
I downloaded nothing to `files/models_24v/`, so that directory does not exist.

- fischertechnik does not publish its CAD. Every official sheet says that CAD data is
  given **on request**. Studica poster 554868: "If you need CAD data ... please contact
  us". Industry Solutions Guide 2025, p. 4: "Training Factory: Included: CAD data for
  creation a Digital Twin". This makes **asking fischertechnik for the CAD the only real
  route to 24 V geometry.** Contact: fischertechnik-technik@fischer.de. Owners of a
  560840/560841/554868 have a claim on it, going by the guide.
- HSLU (Kilchenmann, BAT 2020) received the Lernfabrik CAD from fischertechnik and worked
  on it in Siemens NX. The model was not published.
- IMT Atlantique has a **24 V** factory. Florent-JIA's repo holds the 24 V Belegungsplan,
  24 V product images and the wiring to the PLC. Its Unity twin was built from `.step`
  files ("model 3", converted with CAD Assistant to `.glb`). This is the source of the
  IMT glTF we already use. **Hypothesis (not verified):** fischertechnik ships one CAD
  for both variants, and its mechanics are the 9 V/TXT layout. In that case even the
  official CAD will lack the 24 V adapter boards.

## B. Table of 3D-source search results

"24V?": how I checked. "No 3D" means that I listed the repo tree and found no
glb/gltf/fbx/step/stp/usd/blend/obj/stl/dae/urdf files.

| # | URL | Format / contents | 24 V? (how checked) | Licence | Size | Verdict |
|---|-----|-------------------|---------------------|---------|------|---------|
| 1 | fischertechnik CAD "on request" (product sheets; Studica guide 2025 p.4) | native CAD, format not stated | covers 24 V products | proprietary, on request | n/a | **Only real 24 V route. Ask for it.** |
| 2 | https://github.com/Florent-JIA/Digital-twin-of-a-Fischertechnik-factory | Unity/Blender workflow doc, `ControlAnimationPistons.cs`; **no meshes in repo** | yes, the physical unit is 24 V (24V Belegungsplan, MDuino PLC wiring). The CAD source is the IMT STEP that we already have | none stated | 26 MB (images, PDFs) | nothing new |
| 3 | https://gitlab.com/YBachmann/digitaler-zwilling-eines-fischertechnik-roboters | Unity twin of the VGR. ~100 single-part STL/X3D from fischertechnik Designer (e.g. `153422_Encodermotor.x3d`, `153513_TXT_Controller.x3d`, `35327_2_Wege_Magnetventil.x3d`, `37783_Mini_Taster.x3d`, `31390/31391_Drehkranz`, `33028_Vakuumsauger.stl`) | **no**, 9 V (153422 is the 9 V encoder motor, TXT controller) | **none stated** (all rights reserved by default) | 580 files | single parts are generic ft parts. Not downloaded: no licence and not 24 V |
| 4 | https://gitlab.com/YBachmann/fischertechnik-roboter-unity-prototyp | `3Axis_Prototype.blend`, `Gears.blend` | 9 V VGR prototype | none | small | not useful |
| 5 | https://github.com/laspp/FTsim-ADS | Unity project. Meshes live inside Unity `.asset`/`.prefab`. Scenes L2N, PS, RR | other 24 V sim models (not the training factory) | none stated | 18 MB | not relevant |
| 6 | https://github.com/FabianBellgardt/Fischertechnik-Digital-Twin-and-Dashboard-Implementation-Using-AWS `factory_modell_elements_named.glb` | low-poly glb | already known | none | 0.6 MB | already have |
| 7 | https://github.com/chrisdutz/virtual-factory | README + photos of a 24 V factory (Fatek PLC) | yes, 24 V; **no 3D** | Apache-2.0 | 20 MB photos | photos only |
| 8 | https://github.com/UofI-CDACS/Mini-Factory, .../Factory-4.0-Sp22 | HMI/PLC projects (.emtp) | 24 V; **no 3D** | none | 27 MB | no |
| 9 | https://github.com/AndrewGBelcher/FischertechnikFactory_Siemens_PLC | S7-1200 PLC project | 24 V; no 3D | none | 24 MB | no |
| 10 | https://github.com/mahdichaaben/DigitalTwin-Dashboard-For-APS | Unity WebGL twin of the **APS** (Agile Production Simulation) | APS 24 V, not the training factory; no mesh files in tree | none | 12 MB | no |
| 11 | https://github.com/UR-Programming-and-Software-Engineering/DT-Fischertechnik-UR (Zenodo 21028197) | React/Spring twin, MQTT logs, videos; **no 3D** | not stated | CC-BY-4.0 (Zenodo) | 134 MB zip | no |
| 12 | https://github.com/AnneLouisa/SDG_IsaacSim_Lernfabrik | Isaac Sim SDG scripts; USD not included; other "Lernfabrik" objects | no | none | 34 kB | no |
| 13 | https://github.com/IMI-KIT/lernfabrik_ss15g3 | .blend/.dae of the KIT "Lernfabrik" (not fischertechnik) | no | GPL-3.0 | 59 MB | no |
| 14 | https://github.com/hypnotoad/ft-models | ft Designer `.ftm`/`.wrl` of a plotter | no | none | | no |
| 15 | https://github.com/giorgionocera/fischertechnik-3D-robot | 3D robot 24 V (511938) software | not the factory | MIT | 35 MB | no |
| 16 | https://github.com/fischertechnik/plc_training_factory_24v, .../Agile-Production-Simulation-24V, .../txt_training_factory | code and docs only; no 3D | official | none stated | | used for part A |
| 17 | Siemens SCE DigitalTwin@Education 150-00x (NX MCD) | the module PDF URL returned 404 | not checked | | | dead end |
| 18 | Fraunhofer IPT "Digital Twin Demonstrator" (Unity + realvirtual.io on the 9 V Learning Factory 4.0) | white paper only | 9 V | | | no model published |
| 19 | TU Liberec thesis Hanzlik 2023 (Unity) https://dspace.tul.cz/items/247fe4d6-98f7-4c66-9803-880fc0908027 | Unity standalone | unknown | theses.cz returned HTML instead of the PDF; dspace.tul.cz answered HTTP 429. **Not retried** | | open |
| 20 | ZCU thesis Svelchova (Tecnomatix Plant Simulation, `files/papers/zcu_Svelchova_DP.pdf`) | 2D/3D Plant Simulation, no CAD | **9 V** (six TXTs, text p. ~1219) | | | no |
| 21 | Simultech 2022 "FischerTwin" (RWTH), `files/papers/simultech_2022_112778.pdf` | swivel-arm robot EDT | not the factory | | | no |
| 22 | HSLU BAT 2020 Kilchenmann, `files/papers/hslu_kilchenmann_BAT_2020.pdf` | NX model from fischertechnik CAD (1-page poster) | not stated | not published | | proves that ft supplies CAD |

Places searched with no relevant hit:
- GitHub repo search ("fischertechnik 24V", "Lernfabrik", "training factory", "fischertechnik twin/unity/omniverse/urdf/step", ~200 repos screened).
- GitHub code search: "fischertechnik" with extension gltf/usda/urdf/xacro/dae/obj/sdf/x3d/wrl/tscn gave no hits. The code-search rate limit then stopped the other queries.
- GitLab project API (fischertechnik, lernfabrik, training factory).
- Zenodo API (fischertechnik: 7 records, all data sets or the twin above. lernfabrik: 0).
- Sketchfab (web search, no ft factory model); GrabCAD (no hits).
- NVIDIA Omniverse/Isaac (none); realvirtual.io (only the Fraunhofer mention); Factory I/O / Visual Components / Tecnomatix libraries (none).
- fischertechnik product pages and the 24 V eLearning page (PDFs only, no CAD); ft Design Studio (web builder, no factory model found).
- 24 V encoder motor STEP/STL (no file; only the 60x30x30 mm data sheet).

Single-part note: the fischertechnik Designer part library is the usual source of community
part meshes (YBachmann's STL/X3D come from it). I found no 24 V encoder motor (144643/168988),
24 V adapter board or TXT 4.0 mesh in any open source.

## A1. Station data (official)

Dimensions are "Dim. (LxWxH)" from the Studica/fischertechnik Industry Solutions Guide 2025,
p. 21-22 (`manuals/studica_ft_industry_solutions_guide_2025.pdf`). It is unclear whether
they are the model or the packaging. MPO and SLD have the same value (502x342x302), which
looks like a copy error. Component counts come from the guide and from the
fischertechnik.de product pages. The product pages give no dimensions, only "mounted on a
solid wooden plate".

| Station | Art. | Dim. LxWxH mm | Weight | Motors | Sensors | Pneumatics | Travel (official) | Conf. |
|---|---|---|---|---|---|---|---|---|
| Vacuum Gripper Robot 24V | 536630 | 222x482x382 | 3.12 kg | 3 encoder motors | 3 limit push buttons; 3 or 6 counting inputs | compressor, vacuum exhauster, 1 solenoid valve | **rotation 270 deg, forward/back 140 mm, up/down 120 mm** (product page + factory components p. ~5) | high |
| Automated High-Bay Warehouse 24V | 536631 | 472x722x382 | 8.0 kg | 2 encoder motors, 2 mini motors | 4 push buttons, 2 phototransistors, 2 LED light barriers | none | 9 slots (3x3); travel not stated | high |
| Multi Processing Station with Oven 24V | 536632 | 502x342x302 (?) | 4.68 kg | 5 mini motors | 6 push buttons, 2 phototransistors, 2 LED barriers | compressor, 4 solenoid valves | n/a | medium |
| Sorting Line with Colour Detection 24V | 536633 | 502x342x302 | 4.29 kg | 1 mini motor | 5 phototransistors, 5 LED barriers, colour sensor, pulse push button | compressor, 3 solenoid valves | n/a | high |
| Factory Simulation 24V (4 stations, no TXT) | 536634 | 972x772x402 | 19.5 kg | | | | | high |
| Training Factory 4.0 24V (sim./no PLC) | 554868 | 1140x740x340 (guide 2025); 972x772x402 on the older Studica poster | 24.8 kg (24 kg poster) | | | | | high |
| ... with PLC connection board / S7-1500 | 560841 / 560840 | 1140x740x340 | 29.0 / 33.0 kg (guide columns may be swapped) | | | | | medium |
| Transport case | 563147 | 1190x790x370; older case 551587 inside 1000x780x370, outside 1040x820x410; case base height 30 mm, hood 340 mm | 19 kg | | | | | high |

The 1140 x 740 board matches our tray x[-675,465], y[-368,372] (1140 x 740 mm) exactly.

Motors (24 V operating manual 560840 p. 100-101, `manuals/ft_lernfabrik40_24V_560840_operating_manual_EN.pdf`):
- Encoder motor 24 V: 0.9 W, 200 rpm, 180 mA, **3 pulses per motor rev, 20.4:1 gearbox, 61.2 pulses per output rev**. Data sheet 144643: body **60x30x30 mm**, output shaft D 4 mm, L 7.5 mm (`files/datasheets/TDB_144643-ENCODERMOTOR24V.pdf`).
- The older Studica station manuals say 25:1 and 75 pulses/rev. The PLC numbers below fit 20.4:1, not 25:1 (see the check in A2).
- Mini motor 24 V with U-gearbox 64.8:1.
- Compressor 24 V: 0.7 bar, 36 mA.

## A2. Positions from the official code, with conversion

Sources:
- 24 V: `fischertechnik/plc_training_factory_24v` @ a8d23f1, `PLC_SCL_sources/TP/Main.scl`, data blocks `gtyp_HBW` (line ~1130), `gtyp_VGR` (~1187), `gtyp_SSC` (~548). Copy in `files/src/`.
- 9 V: `fischertechnik/txt_training_factory` @ 27526cc, `TxtSmartFactoryLib/src/*CalibData.cpp` (saveDefault). Copy in `files/src/`.

**Counts.** The PLC decodes the encoders in `Cyclic interrupt.scl` (FB at line ~300). It
counts every edge of channel A and of channel B, which is x4 quadrature. So
**1 output rev = 4 x 61.2 = 244.8 counts**.

**Spindles.** fischertechnik worm m1.5 has a pitch of pi x 1.5 = 4.712 mm per rev.

**Gearing, read from our CAD bounding boxes.**
- HBW: motor gear OD 33 mm (Z20) drives a ~17 mm gear (Z10) on the spindle. That is 2:1, so **9.42 mm per output rev = 0.03850 mm/count (26.0 counts/mm)**.
- The same 0.0385 mm/count reproduces the official VGR ranges: horizontal max 3400 counts gives 131 mm (spec 140), vertical max 3100 counts gives 119 mm (spec 120). I therefore use it for all linear axes.
- Caveat: in our 9 V CAD the VGR gear pair looks 1:1 (both ~33 mm). That would halve the VGR values. The official 140/120 mm favours 2:1, so check against photos.

**Cross-check with the 9 V code.** The 9 V HBW column pitch is 607 to 610 counts. At
63.3 counts/rev (9 V motor, TXT) that is 9.6 rev. The 24 V pitch of 2330 counts is
9.52 rev at 244.8 counts/rev. The same mechanics with 20.4:1 agree within 1 %; with
25:1 the 24 V pitch would be only 7.8 rev. The CAD rack `HBWBay` spans y[-96,174] = 270 mm
for 3 columns, about 90 mm per column. That matches 2330 x 0.0385 = 89.7 mm.

### HBW (gtyp_HBW). Horizontal is measured from the reference switch at the conveyor end; vertical increases downward from the top reference.

| Item | Horizontal counts -> mm | Vertical counts -> mm | Conf. |
|---|---|---|---|
| Conveyor (belt) | 18 -> 0.7 | 2800 -> 107.8 | medium-high |
| Column 1 / 2 / 3 (Rack_Pos[*,1..3]) | 2870 / 5200 / 7550 -> 110.5 / 200.2 / 290.7 (**pitch 89.7, 90.5 mm**) | | high (pitch) |
| Row 1 / 2 / 3 (Rack_Pos[1..3,*]) | | 400 / 1750 / 3150 -> 15.4 / 67.4 / 121.3 (**pitch 52.0, 53.9 mm**) | medium (vertical gearing assumed 2:1) |
| Pick lift offset (rack and belt) | | 370 -> 14.2 | medium |
| Park | 600 -> 23.1 | 3200 -> 123.2 | medium |
| Soft limits | 7900 -> 304 mm travel | 3350 -> 129 mm | medium |

Cantilever (Z, in/out) has no encoder. It runs between 2 limit switches (9 V axisZ has
N switches). Its stroke is not in the code: measure it from the CAD/photo.

9 V equivalents (TXT counts): hbx 780/1390/1995, hby 80/445/855, conv (20, 720);
axis ends X 2050, Y 1050.

### VGR (gtyp_VGR). The 24 V "horizontal" is forward/back (the 9 V code's z). The 24 V "vertical" is up/down (the 9 V code's y). I checked this by matching pairs: 24 V MPO h 3400 / 3.865 = 880 against 9 V z 880 to 934; 24 V v 1800 / 3.865 = 466 against 9 V y 490; DIN and HBW match the same way.

Rotation: 24 V soft limit is 20000, so disabled. Assumption: the 9 V end stop 1500 counts
= 270 deg, which gives 1500 x 3.865 = 5800 counts over 270 deg = **21.5 counts/deg**. The
order DSI < colour < NFC < DSO < NiO < SLD < MPO < HBW matches a CCW sweep
front -> right -> back -> left of the board. A crude CAD estimate of DSI -> HBW (~264 deg)
gives about 20 counts/deg. Confidence medium-low; calibrate on two CAD targets.

| Target | Rotate counts -> deg | Horizontal counts -> mm extension | Vertical counts -> mm down |
|---|---|---|---|
| DSI (delivery in) | 30 -> 1.4 | 20 -> 0.8 | collect 2950 -> 113.6 (NFC offset 1200 -> 46.2) |
| Colour sensor | 430 -> 20.0 | 150 -> 5.8 | 2450 -> 94.3 |
| NFC reader | 700 -> 32.6 | 900 -> 34.7 | 2450 -> 94.3 |
| DSO (delivery out) | 970 -> 45.1 | 2070 -> 79.7 | discard 1480 -> 57.0 (offset 500 -> 19.3) |
| NiO (reject) | 1100 -> 51.2 | (not set) | 2700 -> 104.0 |
| SLD blue / red / white | 1200 / 1460 / 1770 -> 55.8 / 67.9 / 82.3 | 2150 / 1580 / 1370 -> 82.8 / 60.8 / 52.7 | 3100 -> 119.4 |
| MPO | 3500 -> 162.8 | 3400 -> 130.9 | 1800 -> 69.3 (offset 650 -> 25.0) |
| HBW (conveyor) | 5350 -> 248.8 | 600 -> 23.1 | collect 650 -> 25.0, discard 200 -> 7.7 (offset 100) |
| Park | 1750 -> 81.4 | 150 -> 5.8 | 3000 -> 115.5 |

9 V VGR defaults (x = rot, y = vert, z = horiz), for comparison: DIN (22,758,19),
DCS (123,645,75), DNFC (200,643,260), DOUT (263,320,590), WDC (300,600,0),
MPO (931,490,934), HBW (1410,50/170,186), SSD1/2/3 (469/390/316, 845, 380/434/588);
axis ends rot 1500, vert 900, horiz 1100.

Distances between stations: in polar form (angle, r0 + extension) around the VGR pivot.
r0 is the radius of the suction cup at horizontal = 0 (measure it in the CAD: VGRRotorBase
centre is about (46,-123) in our frame). With r0, the table gives every pickup point on the
board.

### SSC pan-tilt camera (gtyp_SSC, 24 V)
- Pan: centre 3000, HBW 5400, park 3000, soft limit 5450.
- Tilt: centre 1400, park 200, soft limit 3000.
- The dashboard maps 0..soft-limit linearly to 0..180 deg (Main.scl ~3850, FC_Scale_linear). That is a **software convention, not measured geometry**. Gear ratios of the pan/tilt units are not documented.
- 9 V: pan centre 925 / end 1500 / HBW 1450; tilt centre 425 / end 700.

### SLD / MPO
- SLD ejector positions are conveyor pulse-wheel counts: white 5, red 16, blue 26 (24 V). 9 V: 5 / 15 / 26.
- The mm per pulse is not documented; it comes from the pulse-wheel teeth and the belt drive in the CAD.

## A3. Layout drawings
- No dimensioned top view or "Aufbauplan" exists in any public 24 V document I checked (operating manual 560840, introduction, factory components, occupancy plans, Studica sheets).
- The best official image is the oblique photo of the 24 V PLC-board version: `files/manual_images/ft_lernfabrik40_24V_introduction_EN_p8_2_1131x873.png`.
- I extracted the other station photos from the manuals to `files/manual_images/`.
- Scale reference for photos: the board is 1140 x 740 mm, and the station footprints are those in the table above.

## Three most useful finds for the model

1. **24 V PLC position data blocks with a verified conversion: 244.8 counts per output rev and about 0.0385 mm/count on the m1.5 spindles.** They give the HBW column pitch of about 90 mm and row pitch of about 52-54 mm, the crane travel (about 304 x 129 mm), and every VGR pickup as angle, extension and depth. Use them to place and animate the stations. Confidence: high for HBW columns, medium for the rest.
2. **Official 24 V footprint and travel numbers.**
   - Board 1140 x 740 x 340 mm (matches our tray).
   - VGR 270 deg / 140 mm / 120 mm.
   - Station counts of motors, sensors and valves.
   - Encoder motor 24 V body 60x30x30 mm, 20.4:1.
3. **The route to real 24 V CAD: fischertechnik supplies CAD on request, and the guide lists it as included with the Training Factory.** No public 24 V mesh exists anywhere I searched. A request to fischertechnik-technik@fischer.de is the only way to get better geometry than the IMT/9 V STEP.
