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

The housings come from Siemens CAx models (STEP from `https://www.automation.siemens.com/bilddb/interfaces/searchbymlfb.aspx?source=CAX&mlfb=<article number>`, converted to GLB). Siemens names the files by drawing number (`G_ST70_XX_<number>V`). `VENDOR_FILES` in `plc.py` maps each article number to its file; the article numbers come from the STEP headers. Files are looked up in `factory_models/vendor/siemens/` first, then in the work directory. A missing file means the drawn box is used.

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
- Siemens colours are mapped to the palette. The housing colour becomes the part's own colour: blue-grey for module fronts as in photo 2, white or grey for the BaseUnits.
- Drawn on top of the vendor models: the module prints, DIAG/PWR/channel LEDs, type-colour patches, CPU prints and labels, RJ45 plugs and the red/blue L+/M levers.
- Drawn without a vendor model: the wires, DIN rail and end clamps, carrier, connection-board windows, 24 V plug and cable, handle and patch cables.
- The whole PLC is about 145k triangles.

## Dimensions and sources

| Item | Value | Source |
|---|---|---|
| CPU 1512SP F-1 PN with BusAdapter | 100 x 117 x 75 mm. Front: 22 mm left column, 20 mm BusAdapter with 2 RJ45 at its lower end, right section with flap, mode switch and card slot | `siemens_datasheet_6ES7512-1SK01-0AB0_CPU1512SP_F-1_PN_EN.pdf`; CPU 1510SP-1 PN manual Fig. 2-2 and Fig. A-1 (`measurements/files/siemens_et200sp_cpu1510sp_1_pn_manual_en.pdf`) |
| BaseUnit BU15-P16+A0 | 15 x 117 x 35 mm. Module covers it from 44 mm above its bottom. Terminal field 2 x 9 push-in terminals: entries at x 5.0 and 9.5 mm, rows from 41.3 mm down at 4.48 mm (measured on the Siemens model); bottom row L+/M with red and blue levers. Terminal face 31.8 mm from the rail face | `siemens_datasheet_6ES7193-6BP00-0DA0_...pdf` p2; `siemens_ET200SP_BaseUnits_6ES7193-6BP_manual_JA_2012.pdf` p48 Fig. A-2 |
| I/O module | 15 x 73 x 58 mm | `siemens_ET200SP_DI_16x24VDC_ST_6ES7131-6BH01-0BA0_manual_EN.pdf` |
| Server module | 7 x 117 x 36 mm | `siemens_ET200SP_server_module_6ES7193-6PA00-0AA0_manual_EN.pdf` |
| Slot order | DQ16 ST, DQ16 ST, DQ8 HF, DQ8 HF, 3x DQ4 HS, DI16 ST, DI8 HF, DI8 HF, DI8 HS, DI8 HS, AI 2xU ST, server | `ft_BA_BAUGRUPPEN_SIEMENS_S7_1500_LERNFABRIK_4_0_24V_EN.pdf` p1 (list and photo); TIA device view in github.com/fischertechnik/plc_training_factory_24v |
| BaseUnit colours | light on slots 2-9 and 14, dark on 10-13 | BA_BAUGRUPPEN p1 (5 x BU ...0DA0 light, 4 x BU ...0BA0 dark); TIA device view |
| Wires | 18 per 16-channel module, 10 per 8-channel module, 6 per 4- or 2-channel module (152 in all), in three bundles into carrier slots, plus the CPU supply pair | channel counts; photo 2 for the bundles; colours and terminals random, seed 560840 |
| Connection board in the carrier | 5 boxed 34-pin headers HBW, SSC, MPO, VGR, SLD; 6 fuses with green LEDs; LED1/LED2 and SW1/SW2; 6-pin 24 V input | `ft_lernfabrik40_24V_occupancy_plans_EN.pdf` p20; `ft_lernfabrik40_24V_introduction_EN.pdf` p9 |
| Board windows | lower box beside the CPU end, x -652..-562, y 290..352, top z = 97. Fuse LED window x -622..-568, LED1/LED2 window x -646..-628 (both y 314..332). 24 V plug in the outer face at y = 340; its black cable runs over the frame and off the model | photo 2 (estimate) |
| Lean of the station | 74 degrees back from upright (16 degree slope) | fit by overlay on photos 1 and 2 |
| Carrier | outer face 22 mm high; slope from 14 mm below the station to 8 mm above it; inner side at x = -484 (edge of the upper plate of base.py); y from -38 to 290 | estimate, photos 1 and 2, Studica product sheet |
| Ribbon outlets | inner side of the carrier, y 180 to 204 (6 mm apart), z = 109 | estimate, photos 1 and 2 |
| Carry handle | loop 150 x 46 mm at y = 100, leaning out over the frame | estimate, photos 1 and 2 |

## What is simplified or uncertain

- The lean angle and the carrier height are fitted by eye on photo overlays. The photo cameras do not match the model exactly. Expect errors of about 5 degrees and 1 cm.
- Which terminal each wire uses is random. Only the count per module follows the channels.
- The connection board is drawn only where it shows through the cut-outs. Window sizes are read off photo 2.
- The vendor models are decimated, so small features are rough up close. Their one-piece housings carry a single colour; the dark lower half of the real module fronts is not shown.
- The article numbers of the DQ8 and DI8 HF modules come from the trainer package, not from a parts list.

## Open points

- Check the lean and the carrier height again once `measurements/from_photos.md` has measured values.
- Use the measured values of `measurements/from_photos.md` once that file exists.
- `cables.py` should start its grey ribbons at `RIBBON_OUTLETS`.
- `electronics.py` still ends its router LAN cable at (-500, 290, 90), inside the carrier. The patch cable of `plc.py` ends at (-500, 297, 90).
- Colour the lower half of the vendor module fronts dark, as in photo 2. This needs per-face colours on the decimated mesh.
