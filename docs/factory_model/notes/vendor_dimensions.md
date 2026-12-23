# Dimensions of the bought-in parts, Training Factory 4.0 24V (Art. 560840)

> Raw notes of a research agent, 2026-12-22, for the second model. Not edited. Paths in `/dev/shm` are scratch and may be
> gone. The files are in the archive `data_sheets`: `ft/` is `fischertechnik/` there, the other folders are in `bought_parts/`
> (`uv run python -m datasets.fetch`). "The model" here is the first model.

Collected 2026-12-22. All values in mm. "Tol." is the tolerance the source states; "-" means it states none.

Confidence: **A** data sheet, maker's drawing or official product name. **B** authorised dealer, retailer or database.
**C** derived: scaled from a drawing or picture, computed, or taken from the 9 V CAD.
Only A and B are fit for a hard test. Use C with the margin given, or not at all.

Local paths are relative to this directory. `manuals/` = `/dev/shm/factory_24v_work/manuals/`.
SG26 = Studica "Simulation and Training Model Information Guide" v2.6 (2020), which reprints the fischertechnik data sheets:
https://www.studica.com/Images/uploaded/Resources/FT/ft_sim_training_guidev2_6_2020.pdf (`ft/studica_guide_v2_6.pdf`), PDF page numbers.
KN13 / KN14 / KN15 = Knobloch electronic price lists (authorised fischertechnik service partner), Oct 2012 / Oct 2013 / Jan 2015:
https://docs.fischertechnikclub.nl/onderdeel/2013-k.pdf, 2014-k.pdf, 2015-k.pdf (`lists/`).

## Changes the model needs

| Part | Model now | Should be | Why |
|---|---|---|---|
| Raspberry Pi case | 85 x 62 x 40 | **106.5 x 67 x 41.45** | section 1. Our unit has the HighPi Pro, not the logo case of the official picture |
| 24V encoder motor | 60 x 30 x 30 (144643) | **65 x 30 x 30 (168988)** | section 3. The factory manual describes 168988 |
| Pneumatic hose OD | 4.0 | 3.6 or 3.8, by hose type | section 3. No "4 x 1" data sheet was found |

## 1. Raspberry Pi 4 case

**Two different cases exist.** Both are made by HiPi Industries (HiPi.io, Canada).

- The official fischertechnik top view of 560840 (`ref/high_quality/official_560840_plc_1302x968.jpg`) shows a lid with the
  HiFiBerry logo. The Studica photo (`studica_ps_rpi_case.png`) shows the matching body. That is the **HighPi** case, HiFiBerry print.
- **Our unit** (`ref/photo_02.jpg`) has a double chevron of hexagonal vents above the USB ports and no visible logo on the lid.
  That is the **HighPi Pro** for the Pi 4. The plain HighPi has no hexagons. Port order (USB, USB, RJ45) is that of a Pi 4.

The match is visual (C). The dimensions of each case are A or B. A look at the unit settles it.

| Value | Measures | Tol. | Source | Conf. |
|---|---|---|---|---|
| **106.50 x 67** | HighPi Pro, outer footprint at the lid. The walls taper inwards below it | - | HiPi Industries drawing "HighPi Pro 3/4 Case Dimensions", sheet 1: https://www.welectron.com/mediafiles/datasheets/highpi/HighPi_Pro-Case_Datasheet.pdf (`highpi/pro_ds.pdf`) | A |
| **41.45** | HighPi Pro, height **including** the feet | - | same, sheet 1 | A |
| 40.0 | HighPi Pro, height without feet | +-0.1 | scaled from the vector drawing (1:1) | C |
| 85 x 56 x 30.5 | HighPi Pro, inside volume | - | https://www.pishop.us/product/highpi-pro-case-for-raspberry-pi-4/ (also gives 106.5 x 67 x 41.45) | B |
| 51 x 16.45 | "Universal port" opening of the variant that has it. Not known whether ours does | - | drawing, sheet 2 | A |
| 97 x 66 x 41 | HighPi with HiFiBerry logo, outer. Not our unit | - | https://www.pishop.us/product/highpi-raspberry-pi-case-for-pi4-black-hifiberry/ and https://audiophonics.fr/en/cases-for-raspberry-pi-and-other-sbc/hifiberry-universal-plastic-case-for-raspberry-pi-4-dac-digi-amp-p-15790.html | B |
| 90 x 60 x 28.8 | HighPi, inside volume | - | same pishop page | B |

Conflict: photo triangulation gave about 85 x 62 (`from_photos.md`, corners +-10). The width fits 67, the length is about 21 short.
I trust the maker's drawing; the far corners in the photos are probably misread. Re-check the case centre (-355, 315) after the change.
HiFiBerry's own shop no longer lists a plastic Pi 4 case (old page is 404), so there is no HiFiBerry source.

### Port positions, HighPi Pro (all C, read from the vector drawing, about +-0.2)

z = above the underside of the case body, without feet.

USB end (67 wide). x from the left edge, looking at that end:

| Opening | x | z |
|---|---|---|
| USB stack 1 | 5.5 .. 20.8 | 7.1 .. 23.3 |
| USB stack 2 | 23.5 .. 38.8 | 7.1 .. 23.3 |
| RJ45 | 41.6 .. 58.2 | 6.5 .. 20.5 |
| Hexagon vents, each 5.2 x 4.5 | 14.3 .. 52.7 | 25.4 .. 34.7 |

Long side (106.5 wide). x from the left edge, looking at that side; the USB end is on the right:

| Opening | x | z |
|---|---|---|
| USB-C | 21.0 .. 31.4 | 5.9 .. 10.5 |
| micro HDMI 0 | 36.6 .. 45.4 | 5.5 .. 10.7 |
| micro HDMI 1 | 50.1 .. 58.9 | 5.5 .. 10.7 |
| Audio jack, dia. 7.6 | 65.2 .. 72.8 | 5.7 .. 13.3 |

Check: the centre distances 14.8 / 13.5 / 14.5 are those of the Pi 4 board.

## 2. TP-Link TL-WR902AC

| Value | Measures | Tol. | Source | Conf. |
|---|---|---|---|---|
| **74 x 67 x 22** | outer size of the housing | - | https://www.tp-link.com/us/home-networking/wifi-router/tl-wr902ac/ (2.91 x 2.64 x 0.87 in) | A |
| 77 x 67 x 22 | same | - | TP-Link data sheet, July 2016, p.4: https://static.tp-link.com/TL-WR902AC.pdf (`tplink/ds.pdf`) | A, rejected |

Trust **74**: the sheet with 77 also prints "9.1 x 5.7 x 1.5 in", which is 231 x 145 x 38 mm, so that line is faulty.
The front view in TP-Link's 2022 guide has the ratio 0.902; 67/74 = 0.905, 67/77 = 0.870.

Front face is 67 wide and 74 high, with the TP-Link logo upright.

### LEDs and ports (C, about +-0.5)

Scaled at 0.477 mm/pt from the front view in https://static.tp-link.com/upload/manual/2022/202211/20221111/7106509470_TL-WR902AC(EU)_QIG_V1.pdf p.1
(`tplink/qig2022.pdf`). x from the left edge, y down from the top edge.

| Item | x | y |
|---|---|---|
| Strip with 4 LEDs (power, internet, wireless, USB) | 57.6 .. 59.2 | 16.3 .. 40.2 |
| One LED | 1.6 wide | 5.1 high, pitch 6.3 |
| WPS button and LED | 57.1 .. 59.6 | 41.2 .. 56.0 |
| Mode switch, sticks out of the left side by about 0.7 | - | 20.7 .. 23.1 |

The RJ45 WAN/LAN port is on the same left side, below the mode switch (picture on the same page). The USB-A port, micro USB power
and reset are on another narrow side. **Exact port positions: not found.** The FCC external photos exist (FCC ID TE7WR902AC,
and 2AXJ4WR902ACV4 for the 2023 version), but fccid.io, fcc.report and apps.fcc.gov answered 403. I did not work around that.

## 3. fischertechnik parts

| Part | Value | Measures | Source | Conf. |
|---|---|---|---|---|
| **Encoder motor 24V 168988** (20.4:1) | **65 x 30 x 30** | body, without shaft | SG26 p.31, data sheet 12.05.2020 | A |
| Encoder motor 24V 144643 (old) | 60 x 30 x 30 | body, without shaft | data sheet 11.04.2017, `measurements/files/datasheets/TDB_144643-ENCODERMOTOR24V.pdf` p.1 | A |
| Both encoder motors | shaft dia. 4, length 7.5, 2 flats of 0.7 each; sockets dia. 2.5 | output shaft, supply sockets | both data sheets | A |
| **Compressor 24V 144740** | **65 x 30 x 30** | housing **without** connections | KN13 p.14: "30 x 30 x 65mm ohne Anschluesse", for 121470 and 144740 | B |
| Compressor nipple | 6 dia., sticks out about 9 | hose nipple | 9 V CAD (`ft_parts.md`) | C |
| **Solenoid valve 24V 77622** | **36 x 30 x 20** (L x W x D) | **including** the connection stubs of the valve. The white hose adapters 35328 (2 per valve) are a separate part | KN14 p.10 "L/B/T inkl. Anschlussstutzen"; KN15 p.9 | B |
| Valve body without stubs; size of 35328 | **not found** | | | |
| **Mini switch 37783** | **30 x 15 x 7.5** | housing. Whether the red button is included is not stated | data sheet 03.08.2017, `measurements/files/datasheets/TDB_37783-MINI-SWITCH.pdf` p.1; SG26 p.13 | A |
| **Base plate 32985** | **258 x 186** | nominal, from the product name | https://fischertechnik.de/en/products/spare-parts/base-plates/32985-base-plate-258x186 | A |
| Base plate 32985 | **259 x 187 x 7.5** | measured by dealers, with thickness | https://fi-tec-shop.de/Einzelteile/schwarze-Teile ; KN13 p.4 "259*187" | B |
| **Container 160551** | **29.5 x 29.5 x 17.5** | outer, from the product name "Workpiece Carrier 29.5x29.5x17.5" | https://fischertechnik.de/en/products/spare-parts/other/160551-workpiece-carrier-29-5x29-5x17-5-black | A |
| **Workpiece with NFC tag** 174622 to 174627 | **dia. 26** | nominal, from the name "Workpiece D26 lower part" | https://www.fischertechnik.de/en/products/spare-parts/174622-workpiece-d26-lower-part-white | A |
| Workpiece height | **not found for the NFC part.** 14 is known only for the older wooden workpiece 133200 (dia. 26.5, h 14, "ca.") | total height | KN13 p.13, KN14 p.12 | B, other part |
| NFC tag diameter (22 in the model) | **not found**. The tag type is NTAG213 | | | |
| **Vacuum suction cup 133028** | **not found**. 9 V CAD mesh: dia. 11.4, height 15.7 | | `local_models.md` | C |
| Building block 15 | 15 x 15 (x 15) | without the pin. Third edge from the 15 mm grid | name "Building block 15x15" (32850): https://fischertechnik.de/en/products/spare-parts/building-blocks/32850-building-block-15x15-black ; ft:pedia 2015-3 p.46 | A / B |
| Building block 30 | 30 x 15 x 15 | without the pin | name plus the 15 mm grid | C |
| **Aluminium profile** 31226 / 31221 | length **210 / 90** | "Aluminium strut 210" / "90" | https://fischertechnik.de/en/products/spare-parts/building-blocks/31226-aluminium-strut-210-silver | A |
| Aluminium profile, cross-section | 15 x 15 | outer | 9 V CAD; no written source found | C |
| **TXT 4.0 controller 560166** | **90 x 90 x 17.5** | housing | `manuals/ft_TXT40_controller_operating_manual_EN.pdf` p.30; product page | A |
| **USB camera 152522** | **45 x 30 x 30.5** | housing without cable. Cable is 800 long | SG26 p.24 | A |
| **Environment sensor 167358** | **45 x 30 x 15** | housing | SG26 p.30 | A |
| Environment sensor 182974 (6-pole, sold next to 167358) | not found | | product page has no size | |
| **Slewing ring 31390 / 31391** | Z58, m 1.5: pitch dia. 87, tip dia. 90 | toothed upper part | tooth data KN13 p.3; diameters computed | C |
| Slewing ring, heights | upper 10.2; lower dia. 78.3 x 15 | | 9 V CAD, `local_models.md` | C |
| **Worm m 1.5, 37926** | **dia. 11.4, usable length 30** | outer dia. of the thread, usable thread per segment | KN13 p.7 | B |
| Worm m 1.5, pitch | **4.71** per turn | axial travel | pi x 1.5; ft:pedia 2021-2 p.106 "etwa 4,7", 2026-1 p.81 "4,71" | C, well supported |
| Worm nut 37925 | 15 x 15 x 15 | block without pins | KN13 p.7 | B |
| Mini motor 24V 37488 | 37.5 x 30 x 22.5 | body ("sizes see 32293") | KN13 p.4 and p.7 | B |

### Pneumatic hose

| Hose | ID x OD | Source | Conf. |
|---|---|---|---|
| Silicone, blue, 122363 (3 m) | **1.8 x 3.8** | KN14 p.11 "innen d=1,8mm, aussen d=3,8mm"; KN15 p.11 | B |
| Silicone, blue, 127298 (300 mm) | 1.8 ID, 1.0 wall, so 3.8 OD | product name "1.8x1.0x300" | A for the name, C for the reading |
| PU / PVC, older | 2.0 x 3.6 | KN13 p.6 and p.12; forum quote of ft-datenbank | B |

The same number 122363 is quoted with both sizes; the material changed over the years. KN13 p.12 even prints "aussen 1,8, innen 1",
which is a slip, corrected in KN14. For a factory of 2020 or later I trust **1.8 x 3.8**, as the current product name says so.
Which hose our unit has is not confirmed. A test should accept OD 3.6 to 3.8.

### Conflicts

- **Encoder motor, 60 or 65:** both are official, for different parts. The operating manual of 560840 (p.100) says 20.4:1, 61.2 pulses
  per turn and 200 rpm. The 168988 sheet shows 200 rpm no-load and the product is named "20.4:1"; the 144643 sheet shows 440 rpm.
  So the factory has 168988. Trust 65. The extra 5 mm matters where the motor back is close to another part.
- **Base plate, 258 x 186 or 259 x 187:** the name is nominal. Two dealers and the 9 V CAD (187 x 259 x 7.5) agree on the larger size.
  Allow +-1 in the test.
- **Compressor:** the 9 V CAD gives 65.4 x 32.6 x 30. The 32.6 probably includes ribs or pins. Knobloch also writes that air and power
  connections come "von der Stirnseite" (the end face, singular). `ft_parts.md` puts them on opposite ends. Check on a photo.
- **Worm pitch:** Knobloch writes 5. That is rounded; module 1.5 gives 4.712. Trust 4.71.
- **Workpiece and container in the repo:** `parts/workpieces.md` cites a "fischertechnik parts list (manuals)". No manual we have contains
  these sizes. The container and the 26 are now confirmed by product names. The 14 and the 22 have no source for the NFC part.

## 4. Connectors, flat cable, wires

The makes used by fischertechnik are unknown. These are typical parts of the same standard, so the outer sizes can differ slightly.

| Part | Value | Measures | Tol. | Source | Conf. |
|---|---|---|---|---|---|
| Box header 2x17, 2.54 | 50.80 x 9.15 x 12.90 | bounding box of the CAD; whether 12.90 includes the solder pins was not checked | - | TE 5103308-7, STEP file (`vendor_cad.md`) | A for TE, C for our board |
| Box header 2x17, length | 50.84 | body length | - | Wuerth 61203421721 (right-angle version). Read from a search result; the PDF answered 403 | B |
| Ribbon socket 2x17 | 47.75 x 7.49 | length x width | - | TE 1658622-8, https://docs.rs-online.com/16c0/A700000013671744.pdf p.2-3 | A for TE |
| Ribbon socket 2x17, height | 15.16 (data sheet) or 11.79 (TE STEP) | total height | - | same p.3; `vendor_cad.md` | unresolved |
| **Flat cable, 34-way** | **43.18** | overall width | +-0.51 | 3M 3365/34, TS-0080-15 sheet 2, dimension A: https://www.farnell.com/datasheets/190363.pdf | A |
| Flat cable, 34-way | 41.91 | first to last conductor centre | +-0.38 | same, dimension B | A |
| Flat cable | 1.27 / 0.89 | pitch / thickness | +-0.05 / +-0.08 | same | A |
| Flat cable, 10 / 14 / 16 / 20 / 26-way | 12.70 / 17.78 / 20.32 / 25.40 / 33.02 | overall width | +-0.25 for 10 and 14, +-0.38 for the others | same | A |
| **Single core 0.14 mm2** | **1.1** | outer dia. over insulation | "approx." | Kabeltronik LiYv, p.1: https://docs.rs-online.com/22d5/A700000013422427.pdf | A for LiYv |
| **Single core 0.25 mm2** | **1.3** | outer dia. over insulation | "approx." | same. One RS listing says 1.4 | A for LiYv |

- Socket height: TE's sheet does not say what 15.16 includes, and the two values are both TE's. Do not test it.
- The model draws the flat cable 1.2 thick; the standard is 0.89. The width of 43 is right.
- The model draws single wires with 1.5 dia. That is thicker than both sizes here. The cross-section in our factory is not documented.

## 5. Siemens ET 200SP (all confirmed)

| Part | Value (W x H x D) | Measures | Source | Conf. |
|---|---|---|---|---|
| **CPU 1512SP F-1 PN** 6ES7512-1SK01-0AB0 | **100 x 117 x 75** | overall | `manuals/siemens_datasheet_6ES7512-1SK01-0AB0_CPU1512SP_F-1_PN_EN.pdf` p.8 | A |
| CPU, depth from the rail front edge | 67 | the other 8 reach back beside the rail | CPU 1510SP-1 PN manual, Fig. A-1, printed p.42 (same housing size) | A |
| CPU, rail centre | 58 from the top, 59 from the bottom | | same figure | A |
| **I/O module** (DI 16x24VDC ST) | **15 x 73 x 58** | module alone, not plugged in | `manuals/siemens_ET200SP_DI_16x24VDC_ST_6ES7131-6BH01-0BA0_manual_EN.pdf` PDF p.28 | A |
| **BaseUnit BU15-P16+A0+2D** | **15 x 117 x 35** | without module | `manuals/siemens_datasheet_6ES7193-6BP00-0DA0_*.pdf` p.1 (W x H), p.2 (depth) | A |
| BaseUnit with module | depth 74 overall, 67 from the rail front edge | height 117, or 127 with the label strip up | BaseUnit manual (JA, 03/2012) Fig. A-2, p.48 | A |
| BaseUnit, rail centre | 58 from the bottom | | same figure | A |
| **Server module** 6ES7193-6PA00-0AA0 | **7 x 117 x 36** | overall. 29 from the rail front edge | `manuals/siemens_ET200SP_server_module_*.pdf` p.18; Fig. A-1 p.21 | A |
| Server module, rail centre | 59 / 59 | the figure's halves add to 118, a rounding; overall is 117 | same, p.21 | A |
| **DIN rail TH 35-7.5** | **35 high, 7.5 deep, 1.0 thick** | EN 60715 profile | Weidmueller TS 35x7.5 data sheet p.2: https://uk.misumi-ec.com/pdf/ds/WML1/8000037559_TS35X7_5_ST_FPC_30_HOR_eng.pdf | A for the profile |

Which rail fischertechnik fitted (7.5 or 15 deep) is not documented. The Siemens figures are drawn with a flat rail (74 - 67 = 7), which fits 7.5.
The Siemens STEP rail in our vendor CAD is the 15 mm one.

## 6. Factory board and case

| Value | Measures | Source | Conf. |
|---|---|---|---|
| **1140 x 740 x 340** | "Dimensions of the model incl. base plate: 114 x 74 x 34 cm". So 340 includes the board | official page of 560840: https://www.fischertechnik.de/en/products/industry-and-universities/training-models/560840-training-factory-industry-4-0-24v-complete-set-with-plc-s7-1500 ; same on 560841; `manuals/studica_ft_industry_solutions_guide_2025.pdf` p.13 | A |
| **1190 x 790 x 370** | storage and transport case 563147. The sheets do not say "outside", but it must be: see below | guide 2025 p.12; `manuals/studica_ft_training_factory_40_with_PLC_S7-1500_productsheet_EN.pdf` p.1 | A |
| **30** | height of the case's lower part | official page of 563147: https://www.fischertechnik.de/en/products/industry-and-universities/industry-4-0/563147-storage-transport-case-for-training-factory-factory-simulation | A |
| **340** | height of the case's upper hood | same | A |
| Board thickness | **not found** (16 in the model is a photo estimate) | | |

Consistency: 30 + 340 = 370, the case height. The case is 50 larger than the board in both directions, 25 per side.

### Contradicting numbers

- **972 x 772 x 402** is on the 560840 product sheet (2022), the 2020 poster and the Conrad sheet. **Do not use it.**
  - The 2020 sheets give the same three numbers for the 9 V factory (551584) and for 554868. The guide 2025 (p.22) gives them for the
    four-station Factory Simulation 536634.
  - The 2022 sheet prints the EAN of the case row in the factory row too (4048962429961), so its table was filled by copying.
  - The official page and the guide 2025 agree on 1140 x 740 x 340, and the board in our photos fits that.
  - My reading: it is the size of the older, smaller build, carried over. fischertechnik does not explain it. The height of 402 is not
    explained either: it exceeds the 370 inside height of the older case.
- **1000 x 780 x 370 inside, 1040 x 820 x 410 outside** is the older case 551587 (Conrad sheet p.1, 2020 poster p.1). Our board of 1140 does not fit in it.
- **1160 x 770 x 420, 24 kg** comes from a thesis (MINDfactoree, `search_2026-12-19.md`). Low trust, not official.
- Photo cameras gave 1195 x 757 for the board (`parts/base.md`). Trust the official 1140 x 740.

## Not found

1. Suction cup 133028: any written size.
2. NFC workpiece: height and tag diameter.
3. Valve 77622: body without stubs, and the hose adapter 35328.
4. TL-WR902AC: exact port positions.
5. Aluminium profile: a written cross-section. Slewing ring: a written diameter.
6. Factory board thickness, and the DIN rail type in our unit.
7. Make of the 34-pin connectors and cross-section of the single wires.

A caliper on the unit settles 1, 2, 3, 5 and 6 in a few minutes.

## Sources I could not or did not use

- **ft-datenbank.de**: its robots.txt disallows all automated access. Not fetched. A person can look up items 1, 3 and 5 there.
- 403, not worked around: fccid.io exhibits, fcc.report, apps.fcc.gov, we-online.com, 3m.com, te.com, core-electronics.com.au, fischertechnik.biz. thepihut.com: 429.
