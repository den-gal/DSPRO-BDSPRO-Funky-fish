# The downloaded 3D models: what they contain, compared with the IMT file

Work dir: /dev/shm/factory_24v_work/mining/ (scripts in scripts/, renders in renders/, parts in parts/).
All coordinates: factory frame of the brief (mm, X right, Y back, Z up, tray top Z = 63).

## 0. Main finding: all four sources are the same 9 V CAD

- The SINDIT STEP files are SolidWorks 2017 exports dated 2018-06-06 / 2018-06-09
  (Hochregallager, Bearbeitungszentrum, Sortierstrecke, Verteiler_animation).
- The digital twin glTF has the same NAUO instance names (STEP NEXT_ASSEMBLY_USAGE_OCCURRENCE),
  the same 43 colours (identical float values to the STEP colours) and the same mat_N names as IMT.
- The FBX (Gesamtmodell_5_18_09, sub-assemblies dated 18_09 .. 22_09, i.e. September 2018) is a
  separate CAD export of the same assembly, with SolidWorks feature names on the bodies.
- After the transforms below, the station bounding boxes of IMT, DT and FBX agree to 1 mm, and the
  STEP stations snap onto DT parts with whole-mm offsets.
- IMT is a fused/simplified derivative of the DT-like export (2.9 M vs 4.7 M triangles, 416 vs 3045 meshes).

So there is no 24 V geometry anywhere: no PLC, no 24 V adapter boards, no 24 V encoder motors
(the motors are 135484 / 153422, 9 V), TXT (old) controllers at every station, no TXT 4.0, no Raspberry Pi,
no hoses, no cables (only hose connectors `35328_schlauchanschluss_komp`), 9 V mini motors 32293.
The DT GitHub repo talks about 24 V, but its geometry is the 9 V factory.

Alignment into the factory frame (verified, bboxes equal to IMT within 1 mm):
- IMT glb: as imported by Blender (this is the factory frame).
- DT glTF: as imported, then translate (0, +17, +47) mm (DT base plate is centred at Y = 0, Z = 0).
- FBX: rotate X -90 deg, then Z 180 deg, then translate (0, +957, 0) mm (comes in lying on its side AND
  turned 180 deg; HBW would end up on the right otherwise).
- STEP (as glb, Y-up imported): HBW rot Z 180 + (-255,-553,176); VGR rot Z 270 + (320,-111,60);
  MPO rot Z 270 + (320,178,45); SLD rot Z 180 + (272,-280,104) (found by voting over same-size parts;
  scripts/align_step.py, step/align.json).

How to import the DT glTF: scripts/patch_dt.py writes a copy (mining/training_factory_official.gltf, .bin is
a symlink) that drops NV_materials_mdl and copies `base_color_factor` from the MDL function calls into
pbrMetallicRoughness. The colours are NOT lost (repo README says "without colours": wrong). The MDL calls
give metallic 1 / roughness 1 for every material: override to metallic 0 or the plastic renders as chrome.
The file also brings its own lights (KHR_lights_punctual: two dome lights and a default light) that blow
the image out to white in Blender: delete the light objects after import (keep the extension in the JSON,
nodes reference it). The patch also drops the COLOR_0 vertex colours (Blender multiplies them into the base
colour; not needed, the material colours match the STEP colours).

STEP route that works: `uv run --no-project --with cadquery-ocp python -I scripts/step2glb.py in.step out.glb 0.2`
(OCP 8.0: STEPCAFControl_Reader + BRepMesh 0.2 mm + RWGltf_CafWriter; 20-35 s per file). Mesh names =
STEP product names (with article numbers), node names = NAUO.

## 1. What each file has that IMT lacks (all 9 V)

| item | IMT | DT glTF | FBX | STEP |
|---|---|---|---|---|
| per-part meshes | no: 416 meshes, fused per function (HBWBay = rack + carriers + workpieces) | yes, 3045 | yes, 3913 bodies under ~1500 named part nodes | yes, one mesh per part |
| part names with article no. | no | some (`mesh_35484_encodermotor`, `mesh_7783_taster`, ...), most NAUO | yes (`153422_encodermotor`, `37783_taster`, `38216_Lampenstein`, ...) | yes, all |
| workpieces (26 x 13.2) | fused into HBWBay | separate, unnamed (NAUO44/51...) | `nfc_rot`, `nfc_blau`, `nfc_weiss` at HBW (-239,-51, z 171/231/284) | no |
| carriers 30x30x15 | fused into HBWBay | separate, unnamed (NAUO37-53) | `container3_1` .. `_9` in HBW rack, centres x -239, y {-51,39,129}, z {168,228,281} | no |
| TXT controllers (old, 90x90x25.5) | dropped except one (`Console`) | 6 `txt_controller` (HBW, VGR, SLD, 2x MPO, SSC) | 6 `txt-controller` | 1 per station |
| router | `HBWRouter` (box) | `icon_tplink` 57x18x57 at (-200,300,101) | `icon_tplink` | no |
| camera (SSC) | `MPOCameraRotor` fused | camera body not found | `152522kompl` 45x33x34 at (41,204,354), sub-assembly `Sensorstation_neu` | no SSC |
| environment sensor | `HBWEnvironmentalSensor` | `mesh_67358` | `167358` 45x16x33 | no |
| NFC/BT module at DPS | `DPSBTSmartController` | NAUO2699 | `161944` 60x60x15 (41 k tris) | no DPS |
| DPS joysticks (9 V input) | no | 2 `joystick` | 2 `joystick` | no |
| 9 V adapter boards | no | `dc_adapter_platine` (2) | `dc_adapter_platine` in `etech_geh_152059` housing 15x30x10 (3) | `Platine_stromversorgung` + `133009_gehaeuse` (MPO) |
| power adapter | no | `netzadapter_3V` (VGR) | `netzadapter_3V` 30x35x19 | no |
| LEDs, USB sockets, pin contacts | no | partly | `162134_led`, `usb_a-usb_b...`, `6941xx...` (Wuerth pins) | no |
| sub-assemblies per axis | yes, named by IMT (HBWCraneHorizontal, VGRVerticalArm...) | NAUO groups (e.g. HBW NAUO47 tower, NAUO48 arm, NAUO49 fork) | named: HBW `Turm_hoch`, `Ausleger`; VGR `Turm`, `querausleger`, `querausleger_sauger`; MPO `Sensorstation_neu` | NAUO groups |
| colours | yes | yes (after patch) | yes, 71 materials `color_RRGGBBAA` | yes, 20 |

## 2. Level of detail per station (triangles / meshes)

| station | IMT | DT | FBX | STEP (0.2 mm tessellation) |
|---|---|---|---|---|
| HBW | 573 k / 41 | 931 k / 781 | 386 k / 981 | 489 k / 736 |
| VGR | 417 k / 27 | 806 k / 380 | 270 k / 540 | 318 k / 363 |
| DPS | 195 k / 13 | 328 k / 175 | 139 k / 248 | - |
| MPO (+SSC) | 947 k / 125 | 1716 k / 854 | 639 k / 1144 | 598 k / 634 (no SSC) |
| SLD | 734 k / 207 | 970 k / 841 | 441 k / 986 | 526 k / 774 |
| total | 2.93 M | 4.76 M | 1.88 M | 1.93 M (4 stations) |

- DT wastes triangles on springs: 5 springs `132875_feder` at 110 400 tris each (0.55 M), pneumatic cylinders
  62 k / 56 k each, TXT 52 k each. FBX has the same springs at 17 k, TXT at 19 k.
- FBX is the leanest with the same visible detail (top-10 meshes are 10 % of its triangles vs 33 % in IMT).
- STEP meshes are clean (OCC tessellation, one mesh per part, multi-material per part) and the
  tessellation is adjustable (0.2 mm used; 0.5 mm would roughly halve it).
- All four look alike in the renders (renders/compare_*.png): same bricks, same colours; DT/FBX/STEP
  show the carriers and workpieces in the rack, IMT shows them fused into the rack.
- None matches the photos in the 24 V items: the photos show the PLC, the TXT 4.0, green 24 V adapter boards,
  blue hoses, ribbon cables; the 9 V CAD shows TXT boxes at each station instead.

Renders (same viewpoint per source, Cycles CPU, 24 samples):
renders/compare_{front,hbw,vgr,mpo,sld,dps,crane}.png (photo crop | IMT | DT | FBX | STEP),
single images renders/{imt,dt,fbx,step_hbw,step_vgr,step_mpo,step_sld}_<view>.png.
Views (mm, eye/target/lens) in mining/views.txt.

## 3. Do they agree on dimensions and layout?

Station bounding boxes in the factory frame (x / y / z, mm):

| station | IMT | DT | FBX | STEP |
|---|---|---|---|---|
| HBW | [-472,-105] [-264,313] [63,361] | [-472,-106] [-264,312] [63,361] | [-472,-105] [-264,312] [63,361] | [-472,-106] [-265,312] [62,360] |
| VGR | [-32,155] [-331,56] [63,377] | [-49,154] [-331,56] [63,376] | [-48,155] [-331,56] [63,377] | [-32,154] [-353,56] [63,376] |
| DPS | [-59,270] [-349,-216] [63,162] | [-59,269] [-349,-213] [63,161] | [-59,270] [-349,-213] [63,162] | - |
| MPO | [-96,396] [66,356] [63,371] | [-149,396] [66,356] [63,371] | [-149,396] [66,356] [63,371] | [-37,400] [66,356] [63,280] |
| SLD | [194,455] [-328,102] [63,176] | [194,455] [-322,102] [63,176] | [194,455] [-329,102] [63,176] | [193,454] [-329,93] [63,165] |

Differences explained:
- VGR x -49 in DT/FBX: the 9 V `netzadapter_3V` (IMT dropped it). VGR y -353 in STEP: arm in another pose.
- MPO x -149 in DT/FBX: the SSC's TXT controller (IMT dropped it). STEP MPO has no camera station (z 280).
- Base plates (258 x 186 x 7.5, top Z 70.5 +/- 0.5 in all): HBW plates x[-391,-132], y gaps 8 mm, identical
  in DT/FBX/STEP. MPO: gap between oven plate and FSC plate is 38 mm in DT and FBX (x 154 -> 192/193) but
  42 mm in STEP (154 -> 196): the whole FSC/conveyor half (235 parts) is 4-5 mm further +X in STEP.
  Only real layout disagreement found; check on our factory with a ruler.
- HBW rack: the top row of the bay (x -254..-221, z 265..295; 60 deg angle blocks, spring cams) sits 5 mm
  lower in DT than in STEP. Rest of the rack (bay spacing 90 mm in Y: carrier centres y -51 / 39 / 129;
  shelf heights z 168 / 228 / 281 carrier centres) agrees.
- STEP vs DT part-level match (same centre within 1.5 mm, same size within 0.8 mm): SLD 746/774,
  HBW 456/736 (crane parked 250 mm further -Y in STEP, a pose), MPO 274/634 (the 5 mm FSC shift),
  VGR 85/363 (arm pose). No scale or axis errors in any export.
- Nothing points to a 24 V layout change in these files; the 24 V differences (PLC region at x < -470,
  TXT 4.0 at front) are simply absent.

## 4. Extracted single parts (glb in /dev/shm/factory_24v_work/mining/parts/)

Each glb: one part, Z up, centred in X/Y, standing on Z = 0, metres, CAD colours; `source` extra names the node.
Sizes are the CAD bounding box (x, y, z after export) in mm.

| file | source | name in CAD | size mm | tris |
|---|---|---|---|---|
| encoder_motor_135484.glb | STEP vgr | 135484_encodermotor (9 V) | 30 x 67.8 x 32.6 | 7.4 k |
| encoder_motor_153422.glb | STEP vgr | 153422_encodermotor (9 V) | 71.1 x 30 x 32.6 | 7.1 k |
| mini_motor_32293.glb | STEP hbw | 32293_MiniMotor | 30 x 47.7 x 22.5 | 2.8 k |
| gearbox_small.glb / u_gearbox.glb | STEP hbw | getriebe_klein / u_getriebe | 18.3 x 32.8 x 16.8 | 2.6 k |
| compressor.glb | STEP vgr | kompressor1 (9 V, blue) | 68.8 x 30 x 32.6 | 11.3 k |
| valve_solenoid.glb | STEP vgr | ventil | 18 x 30.5 x 32.5 | 3.3 k |
| cylinder_no_glass.glb | STEP vgr | Zylinder ohne glas | 15 x 65 x 21 | 14.2 k |
| cylinder_with_spring.glb | STEP mpo | Zylinder mit feder | 15 x 65 x 21 | 11.9 k |
| cylinder_glass.glb | STEP mpo | zylinder_glas_neu | 15 x 14.9 x 44 | 0.2 k |
| spring_132875.glb | STEP vgr | 132875_feder | 5 x 5 x 45.1 | 17.3 k (decimate) |
| vacuum_suction_cup.glb | STEP vgr | sauger | 11.4 x 11.4 x 15.7 | 1.0 k |
| mini_switch_37783.glb | STEP vgr | 37783_taster | 9.5 x 35.6 x 18 | 0.8 k |
| phototransistor_36134.glb | STEP hbw | 36134_fototr | 15 x 15 x 10.7 | 2.6 k |
| lens_lamp_37875.glb | STEP hbw | 37875_linsenlampe | 11.5 x 5.7 x 15.7 | 0.9 k |
| lamp_block_38216.glb | STEP hbw | 38216_Lampenstein | 15 x 15 x 10.2 | 2.2 k |
| color_sensor_128599.glb | STEP hbw | 128599_Farbsensor | 35.2 x 18.3 x 15 | 2.1 k |
| slewing_ring_lower.glb | STEP vgr | drehkranz_unten | 78.3 x 78.3 x 15 | 2.0 k |
| slewing_ring_upper.glb | STEP vgr | drehkranz_oben | 89.9 x 90 x 10.2 | 2.1 k |
| worm_35072.glb | STEP vgr | 35072_Rastschnecke | 21 x 30 x 21 | 1.3 k |
| worm_segment.glb / worm_nut.glb | STEP vgr | schneckenteil1 / schneckenmutter | 11.4 x 11.4 x 32.3 / 20.6 x 20.6 x 15 | 1.6 k / 1.3 k |
| bevel_gear_35061.glb | STEP vgr | 35061_rasta_kegelz | 11.4 x 11.3 x 27.3 | 0.9 k |
| sprocket_20z_137677.glb | STEP vgr | 137677_Rastkettenrad20Z | 32.9 x 32.9 x 5.5 | 0.6 k |
| gear_z15_31021.glb | STEP mpo | 31021_zahnradZ15 | 32.9 x 32.9 x 5.5 | 2.1 k |
| pinion_36334.glb | STEP hbw | 36334_ritzel | 11 x 11 x 2.4 | 0.9 k |
| rack_60_37351.glb | STEP mpo | 37351_zahnst_60 | 67.5 x 15 x 6.9 | 1.5 k |
| chain_link_36248.glb / track_pad_31762.glb | STEP mpo | 36248_kettenglied / 31762_raupenbelag | 8.7 x 11.5 x 4 / 9 x 29.5 x 8.7 | 0.7 k / 0.2 k |
| alu_profile_210.glb / bracket_rail_alu_90.glb | STEP vgr / hbw | alu_profil_210 / alu_profil_90 | 15 x 214.8 x 15 / 15 x 94.8 x 15 | 0.9 k / 1.7 k |
| axle_260_159576.glb / axle_230_159590.glb | STEP | Metallachse260 / 230 | 4 x 260 x 4 / 4 x 235 x 4 | 0.2 k |
| brick_15_32881.glb, brick_30.glb, brick_7_5.glb, brick_5.glb | STEP hbw | 32881_baustein 15, baustein 30 sw, baustein_7_5, baustein_5 | 15x17.4x15, 15x32.4x15, 15x15x7.5, 15x15x7.8 | 0.1-0.8 k |
| angle_block_60.glb | STEP hbw | winkelstein60grad | 15 x 15 x 13 | 0.3 k |
| angle_girder_120.glb | STEP mpo | winkeltraeger_120 | 15 x 122.8 x 15 | 1.4 k |
| strut_75_36923.glb | STEP hbw | 36923_strebe75 | 8 x 83.9 x 2.8 | 1.8 k |
| plate_15x30_38241.glb, building_plate_15x75_38244.glb, plate_115x60_38464.glb | STEP hbw | 38241 / 38244 / 38464 | 15x30x4.8, 15x75x4.8, 15x60x4.8 | 0.2-0.3 k |
| cover_plate_35431.glb | STEP mpo | 35431_abdeckplatte | 90 x 90 x 2 | 0.9 k |
| base_plate_258x186.glb | STEP hbw | bauplatte gro (art. 32985) | 187 x 259 x 7.5 | 9.1 k |
| rack_rubber.glb | STEP hbw | Gummi_hochregal | 128.1 x 106.3 x 1.5 | 0.3 k |
| txt_controller_9v.glb | STEP hbw | txt-controller (old TXT, not 4.0) | 90 x 90 x 25.5 | 37 k |
| power_board_9v.glb / housing_133009.glb | STEP mpo | Platine_stromversorgung / 133009 | 43 x 28 x 9.2 / 45 x 16.2 x 32.6 | 4.5 k / 0.5 k |
| workpiece_red/blue/white.glb | FBX | nfc_rot / nfc_blau / nfc_weiss | 25.2-25.5 dia x 13.2 | 0.6 k |
| carrier_hbw.glb | FBX | container3_1 | 30 x 30 x 15 | 0.6 k |
| camera_usb_152522.glb | FBX | 152522kompl | 45.4 x 33 x 33.9 | 1.0 k |
| nfc_reader_161944.glb | FBX | 161944 (DPS module) | 60 x 60 x 15.3 | 41 k (decimate) |
| env_sensor_167358.glb | FBX | 167358 | 45 x 16.4 x 32.6 | 2.5 k |
| router_tplink.glb | FBX | icon_tplink (generic TP-Link, not TL-WR902AC size) | 57 x 18 x 57 | 0.5 k |
| led_162134.glb | FBX | 162134_led | 18.7 x 18.4 x 18.4 | 1.6 k |
| dc_adapter_board_9v.glb / adapter_housing_152059.glb | FBX | dc_adapter_platine / etech_geh_152059 | 13 x 28 x 9.3 / 15 x 30 x 10.3 | 4.3 k / 0.5 k |
| power_adapter_3v.glb | FBX | netzadapter_3V | 30 x 35 x 19.3 | 4.0 k |
| joystick.glb | FBX | joystick | 39.7 x 27.5 x 32.3 | 2.8 k |

Contact sheet: renders/parts_sheet.png. Notes: carriers here are 30 x 30 x 15 (brief: 29.5 x 29.5 x 17.5
for art. 160551, the 24 V carrier); workpiece 25.5 x 13.2 matches the brief's 26 x 14 within lid/rounding.
Several parts are 9 V versions (encoder motors, compressor, TXT); the 24 V encoder motor (144643),
24 V compressor (144740) and valve (77622) are not in any file.

## 5. Recommendation per station

General: switch the station source from IMT to the FBX for most stations (or to the patched DT, which is the
same with more triangles). Reasons: per-part nodes with article-number names, named axis sub-assemblies,
carriers and workpieces as separate named nodes, 36 % fewer triangles than IMT at the same visual detail,
and the same frame after one fixed transform. The STEP files are the cleanest source for single parts and
for re-tessellating at a chosen density, but miss DPS and SSC.

| station | source | what to do |
|---|---|---|
| HBW | FBX `Hochregallager_22_09` | drop `txt-controller_3`; keep `container3_*` and `nfc_*` as separate nodes; axes = `Turm_hoch` (Y travel), `Ausleger` (fork); re-map colours `color_*` to kit PALETTE; check the rack top row (5 mm) against a photo |
| VGR | FBX `vakuumsauggreifer_neu_18_09` | drop `txt-controller_2`, `netzadapter_3V`; axes = `Turm`, `querausleger`, `querausleger_sauger`; swap encoder motors 135484/153422 for a 24 V encoder motor shape if one is drawn |
| DPS | FBX `Ein_ausgabe_18_09` | drop both `joystick`, keep `161944` (decimate from 41 k), the 9 V DPS has no TXT 4.0: add ours |
| MPO + SSC | FBX `Bearbeitungszentrum_mit_kamera_22_09` | drop `txt-controller_4/5/6`, `dc_adapter_platine*`; replace the 6 springs (17 k each) by low-poly ones or drop them; SSC = `Sensorstation_neu` with `152522kompl` camera; measure the oven/FSC plate gap (38 vs 42 mm) |
| SLD | FBX `Sortierstrecke_21_09` | drop `txt-controller`; `kette_mit_raupenbelag` (113 k) can be decimated by half |
| single parts | STEP via step2glb.py | re-tessellate at 0.3-0.5 mm for the web model |

For all: decimate parts above about 10 k triangles (springs, cylinders, TXT, 161944), merge static bricks per
station into one mesh per material after picking out the moving sub-assemblies, and recolour from the
CAD colours (pure #FF0000 red, #404040 black) to the photo-matched PALETTE. Using the DT instead of the FBX:
apply scripts/patch_dt.py (colours + metallic 0), then decimate harder (4.8 M triangles).
