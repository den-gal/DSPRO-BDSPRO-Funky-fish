# PLC: Siemens ET 200SP station on its black carrier

The factory is controlled by a Siemens ET 200SP: a CPU 1512SP F-1 PN with a BusAdapter, 13 I/O modules and a server module.
The station sits on a DIN rail on a sloped black carrier. The carrier holds the PLC connection board. The model shows the station, the single wires into the carrier, the carrier with its lip, slots, screws and ribbon headers, the carry handle and the two white patch cables.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/plc.py` |
| Part file | `factory_models/factory_24v/parts/plc.glb` |
| Nodes | `PLC` (factory frame); `ET200SP` (station frame: X along the rail from the CPU, -Y front, Z up the modules); `cpu_1512sp_f_1_pn`; `module_02_*` to `module_14_*`; `wires_bundle_1..3`; `wires_cpu_supply`; `carrier_front`; `carrier`; `handle_and_screws`; `patch_cables`; Siemens housings `cpu_1512sp_f_1_pn_housing`, `bus_adapter_ba_2xrj45`, `module_NN_*_housing`, `base_unit_NN_*`, `server_module` |

Public constants for other modules: `RIBBON_OUTLETS` (where the five grey ribbons HBW, SSC, MPO, VGR, SLD leave the carrier, factory frame, mm), `STATION` (station frame to factory frame, mm), `LEAN_BACK_DEG`, `FOOT`.

## Geometry: vendor CAD or drawn

The housings come from Siemens CAx models (STEP from `https://www.automation.siemens.com/bilddb/interfaces/searchbymlfb.aspx?source=CAX&mlfb=<article number>`, converted to GLB). Siemens names the files by drawing number (`G_ST70_XX_<number>V`). `VENDOR_FILES` in `plc.py` maps each article number to its file; the article numbers come from the STEP headers. Files are looked up in `factory_models/sources/base/siemens/` first, then in the work directory. A missing file means the drawn box is used.

| Part | Article (file) | Note |
|---|---|---|
| CPU | 6ES7512-1DK01-0AB0 (93813V) | CPU 1512SP-1 PN, same housing as our F-1 PN. The server module in the file and the printed text are left out |
| BusAdapter BA 2xRJ45 | 6AG2193-6AR00-4AA0 (10266V) | SIPLUS variant, same housing |
| DQ 16x24VDC/0.5A ST | 6ES7132-6BH01-0BA0 (02124V) | |
| DQ 8x24VDC/0.5A HF | 6ES7132-6BF01-0CA0 (05619V) | |
| DQ 4x24VDC/2A HS | 6ES7132-6BD20-0DA0 (93607V) | |
| DI 16x24VDC ST | 6ES7131-6BH01-0BA0 (02119V) | |
| DI 8x24VDC HF | 6ES7131-6BF00-0CA0 (98309V) | a DI 8 ST stands in |
| DI 8x24VDC HS | 6ES7131-6BF00-0DA0 (93606V) | |
| AI 2xU ST | 6ES7134-6FB00-0BA1 (91819V) | |
| BaseUnit light / dark | 6ES7193-6BP00-0DA0 (97956V) / 6ES7193-6BP00-0BA0 (97954V) | |
| Server module | 6AG1193-6PA00-7AA0 (10246V) | SIPLUS variant, same housing |

- How a model is placed: the STEP frame is kept, then turned 90 degrees about X. Each part sits at its slot by its left edge, its mounting side and its bottom edge. Vertices are not scaled or fitted.
- Printed text is dropped: it is about 40k triangles per module. Each model is decimated at load, to 1300 triangles for a module or BaseUnit and 7000 for the CPU. A mesh is shared by every slot of the same article.
- Siemens colours are mapped to the palette. The housing colour becomes the part's own colour: white or grey for the BaseUnits.
- Module and CPU housings are split in two shades of the Siemens blue-grey by face height. Faces below 36.5 mm above the module bottom edge (the 73 mm module covers the 117 mm BaseUnit from 44 mm up) and below 40 mm on the CPU get the darker shade, for the grid of openings there.
- Housing colours (`plc_light` #8795a6, `plc_anthracite` #59626d) are fitted on pixels: the blank CPU front is sRGB (171, 178, 188) in photo 2 and (138, 157, 178) in photo 1, the render gives (155, 169, 185) and (152, 166, 181). The board beside it agrees within 12 steps in both, so the exposure is comparable. In the whole photo the PLC looks darker than it is, next to the white plugs.
- A vent grid is drawn on the lower front of the Siemens CPU. It follows the lean of that front, measured on the model: 7.6 mm back at the bottom and 5.7 mm at 40 mm.
- Drawn on top of the vendor models: the module prints, DIAG/PWR/channel LEDs, type-colour patches, CPU prints and labels, RJ45 plugs and the red/blue L+/M levers.
- Drawn without a vendor model: the wires, DIN rail and end clamps, carrier, connection-board windows, 24 V plug and cable, handle and patch cables.
- The whole PLC is about 140k triangles.

## Dimensions and sources

| Item | Value | Source |
|---|---|---|
| CPU 1512SP F-1 PN with BusAdapter | 100 x 117 x 75 mm. Front: 22 mm left column, 20 mm BusAdapter with 2 RJ45 at its lower end, right section with flap, mode switch and card slot | `siemens_datasheet_6ES7512-1SK01-0AB0_CPU1512SP_F-1_PN_EN.pdf`; CPU 1510SP-1 PN manual Fig. 2-2 and Fig. A-1 (`measurements/files/siemens_et200sp_cpu1510sp_1_pn_manual_en.pdf`) |
| BaseUnit BU15-P16+A0 | 15 x 117 x 35 mm. Module covers it from 44 mm above its bottom. Terminal field 2 x 9 push-in terminals: entries at x 5.0 and 9.5 mm, rows from 41.3 mm down at 4.48 mm (measured on the Siemens model); bottom row L+/M with red and blue levers. Terminal face 31.8 mm from the rail face | `siemens_datasheet_6ES7193-6BP00-0DA0_...pdf` p2; `siemens_ET200SP_BaseUnits_6ES7193-6BP_manual_JA_2012.pdf` p48 Fig. A-2 |
| I/O module | 15 x 73 x 58 mm | `siemens_ET200SP_DI_16x24VDC_ST_6ES7131-6BH01-0BA0_manual_EN.pdf` |
| Server module | 7 x 117 x 36 mm | `siemens_ET200SP_server_module_6ES7193-6PA00-0AA0_manual_EN.pdf` |
| Slot order | DQ16 ST, DQ16 ST, DQ8 HF, DQ8 HF, 3x DQ4 HS, DI16 ST, DI8 HF, DI8 HF, DI8 HS, DI8 HS, AI 2xU ST, server | `ft_BA_BAUGRUPPEN_SIEMENS_S7_1500_LERNFABRIK_4_0_24V_EN.pdf` p1 (list and photo); TIA device view in github.com/fischertechnik/plc_training_factory_24v |
| BaseUnit colours | light on slots 2-9 and 14, dark on 10-13 | BA_BAUGRUPPEN p1 (5 x BU ...0DA0 light, 4 x BU ...0BA0 dark); TIA device view |
| Wires | 18 per 16-channel module, 10 per 8-channel module, 6 per 4- or 2-channel module (152 in all). Channels fill the terminal rows from the top, L+/M is the lowest row. Colour goes by row: brown, red, orange, yellow, green, blue, violet, white, white. Each column hangs as a fan. The bundles narrow to 0.85, 0.68 and 0.75 of their width at the three slots; the CPU supply pair has its own | photo 2; that channels fill from the top is read off the colours there |
| Connection board in the carrier | 5 boxed 34-pin headers HBW, SSC, MPO, VGR, SLD; 6 fuses with green LEDs; LED1/LED2 and SW1/SW2; 6-pin 24 V input | `ft_lernfabrik40_24V_occupancy_plans_EN.pdf` p20; `ft_lernfabrik40_24V_introduction_EN.pdf` p9 |
| Board windows | fuse LEDs from (-535, 289) to (-478, 291) at z 86, a row along x (photo measurement, +-10 mm). The box around them spans x -655..-469, y 191..304, top z = 84.5. The LED1/LED2 window is at x -578..-558 and the 24 V plug in the box's back face at x -600; both are placed relative to the fuse row from photo 2 (estimate) |
| Lean of the station | 77 degrees back from upright (13 degree slope) | photo measurement: 77 +-8 degrees (`measurements/from_photos.md`, second pass) |
| Module row position | top front edge at x -495, z 194; CPU end at y +183, CPU/IO seam at +85, server-module end at -119. The bottom front edge comes out at x -566, z 178 (measured -578, 176) | photo measurement: x +-8, z +-10, y +-12 mm; photo 2 scale checked on the 13 module seams (197.8 mm against 195 mm) |
| Carrier | slope from 30 mm below the station (room for the hanging wires, photo 2) to the inner edge of the upper plate of base.py (x -484; measured -490 +-15). The outer face comes out at x -621, 13 mm high (hidden in the photos; measured only as -590 or further out). y from -135 to 191 (measured about -135 .. +200 +-20) | photo measurement; outer face derived |
| Ribbon outlets | inner side of the carrier, y 105 to 81 (6 mm apart, 78 mm in front of the CPU end), z = 99 | estimate, photos 1 and 2 |
| Carry handle | loop 150 x 46 mm at y = 1 (182 mm in front of the CPU end), leaning out over the frame | estimate, photos 1 and 2 |

## What is simplified or uncertain

- The row position and lean come from the photo measurement (errors in the table). The carrier's outer edge and height are derived from them, not seen.
- The rows used and their colours follow the pattern of photo 2, not a wiring plan.
- The connection board is drawn only where it shows through the cut-outs. Window sizes are read off photo 2.
- The vendor models are decimated, so small features are rough up close. The openings of the lower fronts are drawn as black patches.
- The article numbers of the DQ8 and DI8 HF modules come from the trainer package, not from a parts list.

## Open points

- Check the lean and the carrier height again once `measurements/from_photos.md` has measured values.
- `cables.py` should start its grey ribbons at `RIBBON_OUTLETS`.
- Patch cable 1 ends in the Pi's Ethernet plug, read from `electronics.GATEWAY_AT` at build time. Cable 2 ends at `ROUTER_HANDOVER` (-462, 250, 92), where the router cable of `electronics.py` should start. `electronics.py` should drop its own Pi-to-PLC LAN cable.
- The patch cables loop out over the board box to the Pi and router cable ends of `electronics.py`. Their exact path is read off photo 2.
