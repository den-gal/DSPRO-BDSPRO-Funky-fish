# Vendor CAD for the bought-in devices of the 24 V factory (Art. 560840)

Status: 2026-12-18, Siemens part complete; other devices below. Work dir: `/dev/shm/factory_24v_work/vendor_cad/`
In the repository since 2026-12-19: `files/siemens/` is `ref/siemens/` in the archive `cad_sources` (`uv run python -m datasets.fetch cad_sources`), the 12 converted files of `glb/` that the model uses are `factory_models/sources/base/siemens/`. The rest of the work dir is not kept.
(`files/` downloads, `glb/` full conversions, `glb_lod/` web variants, `render/` check images).

Converter: `assets/factory_24v/step_to_glb.py` (repo), run as
`uv run --no-project --with cadquery python assets/factory_24v/step_to_glb.py IN.step OUT.glb [--tolerance 0.1] [--angle 20] [--colour-by-face]`.
All Siemens files below were converted with `--colour-by-face` at tolerance 0.1 mm / 20 deg.
LOD variants: `blender -b -P vendor_cad/decimate_glb.py -- IN.glb OUT.glb --target N --drop-islands-mm 2.5`
(work-dir script; deletes loose islands under 2.5 mm, which are printed letters and LED dots and make up
80-90 % of the triangles of an I/O module, then welds and collapse-decimates).

## 1. Siemens ET 200SP: OPEN, official STEP from the Siemens Industry image database

Route: `https://www.automation.siemens.com/bilddb/` (no login, no bot check). Search per article:
`https://www.automation.siemens.com/bilddb/search.aspx?mlfb=<MLFB>` (or `interfaces/searchbymlfb.aspx?source=CAX&mlfb=<MLFB>`).
A motif's formats come from the page's own web service; the STEP variant is the "CAD-Grafik" whose file name ends in `V.stp`
(the other "CAD-Grafik" variants are `.jt` and `.dxf`). Download URL: `https://www.automation.siemens.com/bilddb/download.aspx?reqInsID=<ID>`.
Every file names its article inside (STEP PRODUCT name `..._CAx_6ES7...`), which confirms the match.
SiePortal / Industry Mall pages answer 403 to an automated client and were not used.

Colours came through: NX colours per face (Siemens Ti grey 0.35/0.39/0.46, RAL 9003 white print, papyrus-white
terminal box of the light BaseUnit, black dark terminal box, red/blue L+/M markers, green/blue type patches).
NOTE: NX also writes a default part colour (orange) that every face overrides; without `--colour-by-face` the
converter now picks the colour of the largest visible area (Ti grey), but `--colour-by-face` is the right choice
for these files (6-16 primitives per file).

Frame of all Siemens files (mm, STEP frame = Blender frame after glTF import): **X along the rail** (module width,
modules stack in +X), **Y up the front of the station** (the 117 mm height; terminals at low Y, module/BusAdapter
at high Y), **Z out of the mounting plane** (depth; Z = 0 is the plane the parts' backs sit on).
**Rail channel**: every rail-mounted part is open at the back over STEP Y 38.35 .. 73.43 (35.08 mm), so the
**rail centreline is at STEP Y = 55.9 mm, Z = 0 to 7.5 (rail in the channel)**. Same for CPU, BaseUnits and server module (within 1 mm).
glTF output = (X, Z, -Y) / 1000 m.

| Device (slot) | Article | Official STEP (motif, reqInsID) | Status | File | Full glb (tri) | LOD glb (tri) | Box mm X x Y x Z (min corner) |
|---|---|---|---|---|---|---|---|
| CPU 1512SP F-1 PN (1) | 6ES7512-1SK01-0AB0 | none for this article: image DB has only DXF (G_ST70_XX_00276, 91649) and a render. PROXY: CPU 1512SP-1 PN 6ES7512-1DK01-0AB0, G_ST70_XX_93813, reqInsID 1311754 (same housing 100x117x75; differs in front print "F-1" and article text) | open (proxy) | files/siemens/G_ST70_XX_93813V.stp | glb/G_ST70_XX_93813V.glb (89 925) | glb_lod/G_ST70_XX_93813V_lod.glb (35 995) | 107.16 x 117.19 x 74.06 (0,0,0); X 100-107 are three small parts at x = 100 (right-side cover pieces) |
| BusAdapter BA 2xRJ45 (on CPU) | 6ES7193-6AR00-0AA0 | none for this article (photos only). PROXY: SIPLUS BA 2xRJ45 / RAIL 6AG2193-6AR00-4AA0, G_ST70_XX_10266, reqInsID 2318187 (SIPLUS = same mechanics, coated electronics) | open (proxy) | files/siemens/G_ST70_XX_10266V.stp | glb/G_ST70_XX_10266V.glb (34 312) | glb_lod/G_ST70_XX_10266V_lod.glb (4 998) | 22.57 x 69.38 x 63.71 (0, 0, -4.59) |
| BaseUnit light BU15-P16+A0+2D (2-9, 14) | 6ES7193-6BP00-0DA0 | G_ST70_XX_97956, reqInsID 871646 | open | files/siemens/G_ST70_XX_97956V.stp | glb/G_ST70_XX_97956V.glb (64 264) | glb_lod/G_ST70_XX_97956V_lod.glb (3 506) | 20.45 x 117.10 x 35.03 (-5.31, 0, 0) |
| BaseUnit dark BU15-P16+A0+2B (10-13) | 6ES7193-6BP00-0BA0 | G_ST70_XX_97954, reqInsID 871644 | open | files/siemens/G_ST70_XX_97954V.stp | glb/G_ST70_XX_97954V.glb (64 878) | glb_lod/G_ST70_XX_97954V_lod.glb (3 506) | 20.43 x 117.10 x 35.03 (-5.31, 0, 0) |
| DQ 16x24VDC/0.5A ST (2, 3) | 6ES7132-6BH01-0BA0 | G_ST70_XX_02124, reqInsID 1581027 (identical to the owner's copy, sha256 8adbf508...) | open | files/siemens/G_ST70_XX_02124V.stp | glb/G_ST70_XX_02124V.glb (45 830) | glb_lod/G_ST70_XX_02124V_lod.glb (4 498) | 15.09 x 73.27 x 58.34 (0,0,0) |
| DQ 8x24VDC/0.5A HF (4, 5) | 6ES7132-6BF01-0CA0 | G_ST70_XX_05619, reqInsID 2219345 | open | files/siemens/G_ST70_XX_05619V.stp | glb/G_ST70_XX_05619V.glb (30 906) | glb_lod/G_ST70_XX_05619V_lod.glb (4 462) | 15.09 x 74.12 x 58.34 (0,0,0) |
| DQ 4x24VDC/2A HS (6, 7, 8) | 6ES7132-6BD20-0DA0 | G_ST70_XX_93607, reqInsID 1277262 | open | files/siemens/G_ST70_XX_93607V.stp | glb/G_ST70_XX_93607V.glb (26 226) | glb_lod/G_ST70_XX_93607V_lod.glb (3 766) | 15.16 x 73.27 x 58.34 (0,0,0) |
| DI 16x24VDC ST (9) | 6ES7131-6BH01-0BA0 | G_ST70_XX_02119, reqInsID 1581022 | open | files/siemens/G_ST70_XX_02119V.stp | glb/G_ST70_XX_02119V.glb (34 072) | glb_lod/G_ST70_XX_02119V_lod.glb (4 498) | 15.09 x 73.27 x 58.34 (0,0,0) |
| DI 8x24VDC HF (10, 11) | 6ES7131-6BF00-0CA0 | G_ST70_XX_98309, reqInsID 979371 | open | files/siemens/G_ST70_XX_98309V.stp | glb/G_ST70_XX_98309V.glb (31 210) | glb_lod/G_ST70_XX_98309V_lod.glb (3 964) | 15.13 x 73.27 x 58.35 (0,0,0) |
| DI 8x24VDC HS (12, 13) | 6ES7131-6BF00-0DA0 | G_ST70_XX_93606, reqInsID 1277261 | open | files/siemens/G_ST70_XX_93606V.stp | glb/G_ST70_XX_93606V.glb (28 074) | glb_lod/G_ST70_XX_93606V_lod.glb (3 766) | 15.16 x 73.27 x 58.34 (0,0,0) |
| AI 2xU ST (14) | 6ES7134-6FB00-0BA1 | G_ST70_XX_91819, reqInsID 1344068 | open | files/siemens/G_ST70_XX_91819V.stp | glb/G_ST70_XX_91819V.glb (26 600) | glb_lod/G_ST70_XX_91819V_lod.glb (4 498) | 15.21 x 73.36 x 58.69 (0, -0.1, 0) |
| Server module (end) | 6ES7193-6PA00-0AA0 | none for this article (DXF G_ST70_XX_98020 and EPLAN only). PROXY: SIPLUS server module 6AG1193-6PA00-7AA0, G_ST70_XX_10246, reqInsID 2317955 | open (proxy) | files/siemens/G_ST70_XX_10246V.stp | glb/G_ST70_XX_10246V.glb (22 808) | glb_lod/G_ST70_XX_10246V_lod.glb (2 499) | 12.11 x 117.14 x 35.93 (-5.0, 0, 0) |
| Mounting rail 35 mm | 6ES5710-8MA11 | G_ST70_XX_95551 ("LOGO! Hutschienen"), reqInsID 752184; product name CAx_6ES57108MA11 | open | files/siemens/G_ST70_XX_95551V.stp | glb/G_ST70_XX_95551V.glb (952) | same file copied to glb_lod/ | 482.63 x 35.00 x 15.03 (0,0,0): 483 mm long, 35 wide, **15 mm deep** profile |

Conversion times: 2-10 s per file (read 2-9 s, mesh < 1 s). Full set: 4 MB of glb per module is too much for the
web; use the LOD set.

### How to place them (station frame = STEP frame of the CPU, mm)

Checked by assembling all parts in Blender (`vendor_cad/station_test.py`; renders
`render/station_full_front.png`, `render/station_full_side.png`, `render/station_lod_front.png`):

- CPU at (0, 0, 0). It spans X 0 .. 100 (+ three small cover parts out to 107.1).
- BusAdapter (proxy file) at **(0, 47.8, 14.9)**: flush with the CPU top (Y 117.1) and front (Z 74.0), in the
  CPU's top-left pocket. Confidence medium (fitted from geometry, not from a drawing); check against photo_02.
- Slot n = 2 .. 14: BaseUnit at **(100 + 15 (n - 2), 0, 0)**; its I/O module at **(100 + 15 (n - 2), 44.0, 19.75)**.
  dy = 44.0 puts the module top flush with the BaseUnit top (117.2 vs 117.04); dz = 19.75 is the lowest seat where
  no BaseUnit geometry pokes through the module (fitted from both meshes); module front then at Z 78.1.
  The BaseUnit's -5.3 mm tab overlaps the left neighbour, as in reality.
- Server module at (100 + 15 x 13, 0, 0) = (295, 0, 0); the station ends at X = 302.1.
- Rail: rail file at (x0, 55.9 - 17.5, 0) = (x0, 38.4, 0); its own centreline is at its Y = 17.5. Our real rail is
  probably the 7.5 mm deep one; the Siemens file is the 15 mm profile and pokes 7.5 mm into the channel only where
  the parts have none (visually fine; swap for a 7.5 mm box if it matters).
- To put the station into the factory frame: rotate so STEP X -> factory rail direction, STEP Y -> factory "up the
  front", STEP Z -> out of the carrier plate, then translate the rail centreline (Y 55.9, Z 0) onto the rail of the
  PLC carrier. In glTF terms the converter already turned the files to Y up: glTF (x, y, z) = STEP (X, Z, -Y) / 1000.

Triangle budget of the LOD station: CPU 35 995 + BA 4 998 + 13 modules 53 674 + 13 BaseUnits 45 578 + server 2 499 +
rail 952 = **143 696**. Identical modules share one file, so a page can instance them (GPU memory once, draw count per slot).

## 2. Other devices

Box = converter output, STEP frame, mm (size, then min corner). All conversions with `--colour-by-face`, 0.1 mm / 20 deg.

| Device | Article | Official CAD URL | Status | File | glb (tri) | Box mm |
|---|---|---|---|---|---|---|
| Raspberry Pi 4 Model B | RPi 4B | Raspberry Pi publishes **no STEP for the Pi 4**. Its Product Information Portal category https://pip.raspberrypi.com/categories/545-raspberry-pi-4-model-b has only the mechanical drawing as DXF (RP-008342-DS-1) and PDF (RP-008343-DS-1). STEP exists only for Pi 5, CM4, CM5, Camera 3, Radio Module 2. (raspberrypi.com documentation pages sit behind a Cloudflare bot check; not used.) | open (drawing only) | files/rpi4/RP-008342-DS-1-raspberry-pi-4-mechanical-drawing.dxf, .pdf | - | 85 x 56 board (drawing) |
| Raspberry Pi 5 (stand-in for the Pi 4) | RPi 5 | https://pip.raspberrypi.com/categories/892-raspberry-pi-5 -> "RP-010083-CA-1 rpi-5 3D STEP - No Graphics small file" (MIT licence, LICENSE.txt in the zip) | open | files/rpi5/rpi-5b_no_graphics.step (78 MB) | glb/rpi5_board.glb (1 199 726, 30 MB; read 81 s, total 96 s, 1.8 GB RAM); LOD glb_lod/rpi5_board_lod.glb (PI5LOD) | 88.59 x 57.64 x 18.98 (-0.45, -1.63, -1.45) |
| Pi case in our factory | not identified | Black open-top ABS box with lid, hexagonal vents, side cut-outs (studica product sheet photo `measurements/files/studica_ps_rpi_case.png`). No maker named anywhere; generic. No official CAD can be named. | - | - | - | ~95 x 65 x 30 (estimate, plc_and_wiring.md) |
| fischertechnik maker Pi housing (NOT the case in our factory) | - | https://www.fischertechnik.de/en/maker -> "3D data" -> https://www.fischertechnik.de/-/media/fischertechnik/rebrush/maker/maker-landingpage/cad-daten-microcontroller-halterungen.zip (STEP + STL housings for Arduino Uno/Mega, Raspberry Pi, Pi Zero) | open | files/fischertechnik/CAD-Daten Microcontroller-Halterungen/RaspberryPi/ft_RaspberryPi-Housing_flat.stp | glb/ft_RaspberryPi-Housing_flat.glb (16 960) | 90.04 x 60.03 x 12.03 (-44.82, -29.18, -15.47) |
| fischertechnik Pi Zero housing | - | same zip | open | files/fischertechnik/.../ft_housing-RaspberryPiZero-with-top.stp | glb/ft_housing-RaspberryPiZero-with-top.glb (12 330) | 75.03 x 30.04 x 15.03 |
| TXT 4.0 Controller | 560166 | The maker page has **no TXT 4.0 housing** (only the microcontroller brackets above). No official STEP found (product page, manuals, search). Dimensions: 90 x 90 x 17.5 mm, connector drawings in `manuals/ft_TXT40_controller_operating_manual_EN.pdf` p6-7. | not published | - | - | - |
| fischertechnik single parts | - | fischertechnik publishes no STEP of building-block parts; the only open CAD is the maker zip above. (The station CAD of the 9 V factory used by stations.py is the existing source.) | not published | - | - | - |
| TP-Link TL-WR902AC | TL-WR902AC | TP-Link publishes **no CAD** (product/support pages: datasheet only, 74 x 67 x 22 mm). Only third-party STL mounts exist (not used: not official). | not published | - | - | 74 x 67 x 22 (datasheet) |
| Box header 2x17, 2.54 mm, shrouded (PLC board ribbon headers; also station adapter ST1) | TE 5103308-7 (AMP-LATCH, 34 pos) | https://www.te.com/en/product-5103308-7.html -> CAD "3D STEP" (DocumentDelivery link, open) | open (generic part, not confirmed to be the exact make on the board) | files/te/c-5103308-7-b-3d.stp | glb/c-5103308-7-b-3d.glb (1 936) | 50.80 x 9.15 x 12.90 (-25.40, -4.57, -12.90): origin = footprint centre on the board top, body at negative Z -> mirror/rotate so it stands up |
| Box header 2x13 | TE 5103308-6 (26 pos) | https://www.te.com/en/product-5103308-6.html | open | files/te/c-5103308-6-b-3d.stp | glb/c-5103308-6-b-3d.glb (1 680) | 40.64 x 9.15 x 12.90 |
| IDC ribbon socket 2x17 (on the grey ribbon) | TE 1658622-8 (34 pos) | https://www.te.com/en/product-1658622-8.html | open | files/te/c-1658622-8-b-3d.stp | glb/c-1658622-8-b-3d.glb (5 036) | 47.75 x 7.49 x 11.79 |
| IDC ribbon socket 2x13 | TE 1658622-6 (26 pos) | https://www.te.com/en/product-1658622-6.html | open | files/te/c-1658622-6-b-3d.stp | glb/c-1658622-6-b-3d.glb (4 104) | 37.59 x 7.49 x 11.79 |
| PCB terminal block 5.08 mm, 2 pos | TE 282836-2 (Buchanan, green) | https://www.te.com/en/product-282836-2.html | open | files/te/c-282836-2-j-3d.stp | glb/c-282836-2-j-3d.glb (536) | 10.60 x 13.51 x 8.20 |
| RJ45 plug (patch cable into the BusAdapter / router) | TE 5-569552-3 (8P8C modular plug; product name in STEP "C-5-569552-3"; page shows no spec text, type from catalogue memory: check) | https://www.te.com/en/product-5-569552-3.html | open | files/te/c-5-569552-3-k-3d.stp | glb/c-5-569552-3-k-3d.glb (6 575) | 11.69 x 14.63 x 23.01 |
| 24 V input plug 2x3 (Molex Mini-Fit Jr style, plc_and_wiring.md) | e.g. Molex 39-01-2060 | molex.com did not answer (timeout); not retried | unreachable | - | - | - |

Notes on the "beige terminal blocks under the PLC": plc_and_wiring.md shows these are the push-in terminal boxes of
the light BaseUnits (BU15-P16+A0+2D), which the Siemens files above already contain with the correct papyrus-white
colour. A separate 5.08 mm terminal block is not needed for them; 282836-2 is there only in case one turns up elsewhere.
TE files carry no colours (one default grey primitive); colour them in the build.

Sintef test (`datasets/external/cad_sources/ref/sintef_sindit/hbw.step`, 32 MB, read-only): read 22.2 s, mesh 3.5 s, total 26.9 s
(29 s wall, 0.74 GB RAM); 646 062 triangles, 736 meshes; 5.3 MB glb `glb/sintef_hbw.glb`;
box 366.55 x 298.04 x 576.80 mm (min -149.39, -113.54, 288.40).

## 3. Shopping list for the owner (login-gated or refused files)

Nothing that matters is login-gated: every Siemens file came from the open image database. What is missing is
missing because the vendor does not publish it, or because the site refused an automated client:

1. CPU 1512SP F-1 PN exact STEP (optional; the CPU 1512SP-1 PN proxy has the same housing): with a Siemens
   account, https://support.industry.siemens.com/cs/ww/en/ps/6ES7512-1SK01-0AB0/cax (CAx Download Manager) ->
   tick "3D model (STEP)" -> add to CAx shopping cart -> download. File comes as a zip named after the article.
2. BusAdapter BA 2xRJ45 6ES7193-6AR00-0AA0 and server module 6ES7193-6PA00-0AA0 exact STEP (optional; SIPLUS
   proxies used): same route, .../ps/6ES7193-6AR00-0AA0/cax and .../ps/6ES7193-6PA00-0AA0/cax.
3. Wuerth Elektronik (we-online.com) and Phoenix Contact (phoenixcontact.com) answered 403 to the script. If you
   prefer their parts: Wuerth WR-BHD 2x17 box header 612 034 216 21 at
   https://www.we-online.com/en/components/products/WR-BHD_2_54_MALE_BOX_HEADER ("Downloads" -> "3D model STEP");
   Phoenix MKDS 1,5/2-5,08 (1715721) at https://www.phoenixcontact.com/en-pc/products/pcb-terminal-block-mkds-15-2-508-1715721
   ("Downloads" -> "CAD data" -> STEP). Both open in a browser without login as far as known.
4. Molex Mini-Fit Jr 2x3 plug 39-01-2060: https://www.molex.com/en-us/products/part-detail/39012060 -> "3D model".
5. Siemens SiePortal / Industry Mall product pages also returned 403 to the script; not needed.

## 4. How the factory build should place converted parts

- step_to_glb.py keeps the vendor origin and axes, turns Z up -> Y up and mm -> m: glTF = (X, Z, -Y) / 1000.
  assemble.py's GLTF_TO_BLENDER matrix undoes this on import, so in the factory (Z-up, mm) a converted part is
  in its STEP frame. Place it with a translation + rotation entry in assembly.json (glTF axes, metres).
- Siemens station: frame and offsets in section 1 ("How to place them"). To mount it on the PLC carrier, map STEP X
  to the rail direction of our carrier (factory Y, the PLC region x[-670,-470] y[-40,356] runs along Y), STEP Z to
  factory Z (out of the carrier top, if the station lies flat on the carrier, as in photo_02) or to the horizontal
  if it stands, and put the rail centreline (STEP Y 55.9, Z 0) on the carrier rail.
- TE connectors: origin at the footprint centre on the PCB top face, body below Z = 0 in the file; rotate 180 deg
  about X to stand them on a board.
- Pi 5 stand-in: origin at the board corner, board in the XY plane, components up (+Z).
