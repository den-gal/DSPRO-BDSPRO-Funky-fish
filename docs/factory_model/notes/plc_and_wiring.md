# PLC station, PLC connection board and wiring: findings for the 3D model

Unit: fischertechnik Training Factory Industry 4.0 24V with PLC S7-1500 (Art. 560840).
Research date: 2026-12-18. Abbreviations for the sources:

- OCC = `manuals/ft_lernfabrik40_24V_occupancy_plans_EN.pdf` (status 22.03.2024)
- INTRO = `manuals/ft_lernfabrik40_24V_introduction_EN.pdf`
- COMM = `manuals/ft_lernfabrik40_24V_commissioning_EN.pdf`
- OPM = `manuals/ft_lernfabrik40_24V_560840_operating_manual_EN.pdf` (older)
- MODS = `manuals/ft_BA_BAUGRUPPEN_SIEMENS_S7_1500_LERNFABRIK_4_0_24V_EN.pdf`
- PS = `manuals/studica_ft_training_factory_40_with_PLC_S7-1500_productsheet_EN.pdf` (1-page poster; images extracted to `files/studica_ps_*.png`)
- GUIDE = `manuals/studica_ft_industry_solutions_guide_2025.pdf`
- BUJA = `manuals/siemens_ET200SP_BaseUnits_6ES7193-6BP_manual_JA_2012.pdf`
- CPU = `files/siemens_et200sp_cpu1510sp_1_pn_manual_en.pdf` (CPU 1510SP-1 PN, 05/2021). Downloaded from
  https://cache.industry.siemens.com/dl/files/130/90157130/att_895979/v1/et200sp_cpu1510sp_1_pn_manual_en-US_en-US.pdf.
  The CPU 1512SP(F)-1 PN uses the same housing (100 x 117 x 75 mm). The German CPU 1512SP-1 PN manual is also in `files/`.
- GH = https://github.com/fischertechnik/plc_training_factory_24v (branch master, pushed 2026-09-15). Files saved as `files/gh_*`.
- PHOTO = `ref/photo_02.jpg` (our unit)

Confidence levels: H = stated in a document or measured from a dimensioned drawing; M = derived from a document plus a photo, or from consistent indirect evidence; L = estimate.

---

## 1. PLC connection board ("SPS-Anschlussplatine", also called "Verteilerplatine" / distributor board)

| Item | Finding | Source | Conf. |
|---|---|---|---|
| What it is | One green PCB inside the black PLC carrier. It holds the fuses and the 24 V distribution, 5 ribbon-cable headers to the stations, and plug-in connectors for the PLC-side wires. In 560840 it comes pre-wired. "The cover can be removed from below by loosening the four Phillips screws. When the bottom part is removed, the plugs can be used to connect the inputs and outputs to the PLC modules." | OCC p20 | H |
| Where it sits | Under the black carrier cover, so the PLC sits on the board's housing. INTRO p8 (560841): "Mount the PLC on the top-hat rail on the PLC connection board". The top-hat (DIN) rail is screwed onto the carrier top. Only the fuse/LED edge (6 green LEDs), LED1/LED2/SW1/SW2 and the 24 V input connector show, through cut-outs in the cover. In PHOTO they are bottom-left, to the left of the CPU. | INTRO p8, p9; OCC p20; PHOTO | H |
| Ribbon headers | 5 x 34-pin (2 x 17) boxed IDC headers, labelled HBW, SSC, MPO, VGR, SLD (top to bottom in the board drawing), in one column next to the fuse block. Each ribbon goes to the 34-pin header ST1 on that station's adapter board. | OCC p20 ("connected to the individual stations ... via 5 ribbon cables"), OCC p3 (ST1 = 34 pol. for all 5 stations) | H |
| Fuses / LEDs | 6 fuses: PLC-Fuse, HBW-, SSC-, MPO-, VGR-, SLD-Fuse, each with a green LED. "The six LEDs on the edge of the PLC connection board must now light up green." In PHOTO the 6 green LEDs sit beside beige square parts (the fuses or fuse holders). | OCC p20, INTRO p9, PHOTO | H |
| LED1, LED2, SW1, SW2 | Two indicator LEDs and two switches on the board, visible in the second cut-out in PHOTO. The plug assignment suggests the PLC drives them: L1RED/L1GREEN on DO4.6/DO4.7, L2RED/L2GREEN on DO5.6/DO5.7 (so likely bicolour LEDs). SW1 = DI4.4 and SW2 = DI4.5. Note: GH PLCTags has `IX_Fill_HBW` at %I4.6 and `IX_Set_Park_Position` at %I4.7, which does not match the board's DI4.4/DI4.5 numbering. | OCC p20-22; GH `PLC_SCL_sources/TP/PLCTags.xml` | M |
| 24 V input | "PLC-Power 24V DC" connector at the bottom-left of the board. "The 24V power supply unit is connected via the 6-pin connector on the PLC board." PHOTO shows a white 2 x 3 latching plug (Molex Mini-Fit Jr. style, about 4.2 mm pitch, inferred from its look) with a black cable. | INTRO p9; OCC p20; PHOTO | H (6-pin) / L (make) |
| 24 V outputs | 7 x 3-pole connectors (+24V, +24V, minus) labelled PLC, PLC, HBW, SSC, MPO, VGR, SLD. They feed the PLC and each station. | OCC p20 (bottom figure) | H |
| PLC-side plugs | 26 plugs in a row along the board edge. 10-pin: DO1+2a/b, DO3+4a/b, DI1+2a/b. 5-pin: DO5a/b, DO6a/b, DI3a/b, DI4a/b, DI5a/b, DI6a/b. 3-pin: DO7a/b, DO8a/b, DO9a/b, AI1a/b. On each plug, one pin is +24 V (on "a") or GND (on "b"); the other pins are signals. | OCC p20-22 | H |
| Board size | Not stated anywhere. The outline in OCC p20 has an aspect ratio of about 3.6 : 1 (long x short). It must fit inside the carrier, whose footprint is roughly the PLC row (~302 mm) plus the LED/power area. | OCC p20 (drawing proportions) | L |
| "Beige terminal blocks" in PHOTO | These are **not** separate terminal blocks. They are the push-in terminal sections of the Siemens ET 200SP BaseUnits under each I/O module. Light-coloured (white/beige) BaseUnits = BU15-P16+A0+**2D** (opens a new potential group). Dark grey = BU15-P16+A0+**2B** (bridged to the left). Each has 16 process terminals plus 2 infeed terminals (L+ red, M blue), in 2 columns x 9 rows. | MODS; BUJA p48; Siemens DI16 manual p14 ("L+ infeed only with light-colored BaseUnit"); PHOTO | H |
| Light/dark pattern (left to right, slots 2..14) | 8 light (slots 2-9: DQ x7 and DI16), 4 dark (slots 10-13: DI3..DI6), 1 light (slot 14: AI). PHOTO matches the TIA screenshot `files/gh_Conf_CPU1512SP-F-1_PN.png`, and the counts match MODS (5 x 2D + 4 x 2B; the other 4 light BaseUnits come in the trainer package). | PHOTO, GH, MODS | M-H |
| Wire path | Single wires (not ribbon) run from the BaseUnit push-in terminals and arc down into 3 slots in the carrier top plate under the module row. Under the cover they end in the plugs listed above. | PHOTO, OCC p20 | M |

### Wires per module (from the plug pin assignment, OCC p21-22)

Signal wires come from the plug assignments. Each module also gets +24 V and GND from the "a"/"b" plug pins, which feed its L+/M.

| Slot | TIA name (GH) | Board plugs | Module type (inferred) | Signal wires | Power wires | Stations served |
|---|---|---|---|---|---|---|
| 1 | CPU 1512SP F-1 PN | PLC 3-pole | CPU | - | 2-4 (24 V push-in plug) | - |
| 2 | DO1+2 | DO1+2a/b (2 x 10) | DQ 16x24VDC ST | 16 | 2 | HBW Q1-Q8, VGR Q1-Q8 |
| 3 | DO3+4 | DO3+4a/b (2 x 10) | DQ 16x24VDC ST | 16 (14 MPO + L1RED/L1GREEN) | 2 | MPO Q1-Q14 |
| 4 | DO5 | DO5a/b (2 x 5) | DQ 8 (trainer package) | 7 used (5 SLD + L2RED/L2GREEN), 1 "frei" | 2 | SLD Q1-Q5 |
| 5 | DO6 | DO6a/b (2 x 5) | DQ 8 | 8 | 2 | SSC Q1-Q8 |
| 6 | DO7-14 | DO7a/b (2 x 3) | DQ 4x24VDC/2A HS (PWM) | 4 | 2 | HBW PWM1-4 |
| 7 | DO15-22 | DO8a/b (2 x 3) | DQ 4 HS (PWM) | 3 used, 1 "frei" | 2 | VGR PWM1-3 |
| 8 | DO23-30 | DO9a/b (2 x 3) | DQ 4 HS (PWM) | 4 | 2 | MPO PWM1+3, SSC PWM2+3 |
| 9 | DI1+2 | DI1+2a/b (2 x 10) | DI 16x24VDC ST | 16 | 2 | HBW I1-I6, VGR I1, MPO I1-I9 |
| 10 | DI3 | DI3a/b (2 x 5) | DI 8 (trainer package) | 8 | 2 | SLD I1-I7, VGR I2-I3 |
| 11 | DI4 | DI4a/b (2 x 5) | DI 8 | 6 (4 SSC + SW1/SW2), 2 "frei" | 2 | SSC I1-I4 |
| 12 | DI5 | DI5a/b (2 x 5) | DI 8x24VDC HS (counter) | 8 | 2 | HBW encoders + trail sensor, SSC encoder vertical |
| 13 | DI6 | DI6a/b (2 x 5) | DI 8 HS | 8 | 2 | VGR encoders, SSC encoder horizontal |
| 14 | AI7-10 | AI1a/b (2 x 3) | AI 2xU ST | 2 signal + 2 GND | 2 | SLD and SSC colour sensors |
| 15 | (server module) | - | server module | 0 | 0 | - |

Confidence: the module types for slots 2, 3, 6-9 and 12-14 are M. They are inferred from the address widths in the PLCTags (byte vs. word, 8 vs. 16 bit) and the MODS quantities (2 x DQ16, 3 x DQ4 HS, 1 x DI16, 2 x DI8 HS, 1 x AI2xU). DQ8/DI8 for slots 4, 5, 10 and 11 are L-M (by elimination, from the trainer package). Wire counts are H, read from OCC.
For the model: plan on about 18 wires on a 16-channel BaseUnit, about 10 on an 8-channel one and about 6 on a 4- or 2-channel one. PHOTO bears this out: dense bundles on the left, thinner ones on the right.

### Wire colours

OCC p21-22 shows a cyclic colour code on each plug: brown, red, orange, yellow, green, blue, violet, grey, then white for +24 V/GND. PHOTO shows mostly orange/brown/red/yellow plus white, with some blue/green/violet on the 16-channel modules (H).

---

## 2. ET 200SP mechanics

| Item | Value | Source | Conf. |
|---|---|---|---|
| Rail | Standard 35 mm top-hat rail (EN 60715). The drawing shows a 35 x 7.5 rail: the rail spans about 34.4 mm in BUJA Fig. A-2, and the depth is 74 overall vs. 67 to the rail face, a difference of ~7. In PS image `studica_ps_plc_top.png` the rail sticks out to the right of the last module (bright aluminium, slotted). | BUJA p48; BaseUnit datasheet ("35 mm"); PS | H |
| BaseUnit BU15-P16+A0+2D | W 15, H 117, D 35 mm; 40 g. 16 process terminals + 2 terminals to P1/P2 (L+, M); push-in, 0.14-2.5 mm2. | `siemens_datasheet_6ES7193-6BP00-0DA0...pdf` p2 | H |
| BaseUnit + module, front view | Total height 127 mm. The rail centreline is **58 mm above the bottom edge and 69 mm below the top**. The I/O module covers the upper part. The terminal field is the lower ~44 mm, uncovered. Terminals: 2 columns x 9 rows (rows 1-8 = 16 process terminals, bottom row = L+/M marked by red (left) and blue (right) release tabs). Each terminal has a round wire entry with a small rectangular release lever on the outer side. Measured pitch: about 4.4-4.5 mm vertical and horizontal (from Fig. A-2 at 300 dpi, scale 7.9 px/mm). | BUJA p48 Fig. A-2 | H (heights) / M (pitch) |
| Side view | 117 mm BaseUnit height (module top to bottom). 127 including the top latch. Depth 67 mm from the rail front face to the module front, 74 mm from the mounting surface. The module's lower edge is ~44 mm above the BaseUnit bottom. The terminal block front face is ~32 mm from the mounting surface. | BUJA p48 | H / M (derived) |
| I/O module | 15 x 73 x 58 mm (W x H x D). The front has a white label strip area, a colour-coded patch (black = DQ, white = DI, blue = AI in PHOTO) and status LEDs. | Siemens DI16 manual p16; PHOTO | H |
| CPU front (CPU 1510SP/1512SP family, with BA 2xRJ45) | 100 W x 117 H x 75 D mm. Rail centreline 58 mm from the top and 59 mm from the bottom. Depth 67 to the front from the rail face, 75 overall. Front layout (left to right): (a) left column ~22 mm wide: RJ45 port P3 at the top, cable support at mid-height, MAC-address label and the **4-pole 24 V push-in power connector** (red/blue) at the bottom. (b) **BusAdapter BA 2xRJ45**: a ~20 mm wide, ~73 mm tall column with 2 RJ45 sockets (X1 P1R, P2R) at its lower end, LEDs LK1/LK2. (c) Right section ~57 mm wide: upper part with the SIEMENS logo, a long cyan label strip, RUN/ERROR/MAINT LEDs top right and the PWR LED. Lower part: **RUN/STOP/MRES mode switch** (round, ~8 mm) and a vertical **SIMATIC memory card slot** below it, near the right edge. Mounting-rail release on the top edge. | CPU manual p19 (Fig. 2-2) and p42 (Fig. A-1); COMM p30 (LED list for the CPU 1512SP F-1 PN) | H (overall), M (sub-positions, scaled from the figure at 2.81 px/mm) |
| Server module | 7 x 117 x 36 (given) | `siemens_ET200SP_server_module...` | H |
| Colours | Siemens publishes no RAL values. The housings are light blue-grey on the front and darker anthracite-grey for the BaseUnit body. Average sRGB sampled from PHOTO (indoor light, so only indicative): CPU upper front #acb3bc, CPU lower front #8d939a, I/O module front #969fa7, black carrier #343435. The light BaseUnit terminal field is off-white/beige; the dark one is anthracite. | PHOTO | L |

Dimension-drawing PDF pages: BaseUnit `BUJA` p48 (Fig. A-2, BU15-P16+A0+2D, rendered at 300 dpi). CPU: `files/siemens_et200sp_cpu1510sp_1_pn_manual_en.pdf` p43 (printed page 42), Fig. A-1. The German CPU 1512SP-1 PN manual ("Massbild", Appendix A) is also in `files/`. I did not find a separate drawing for the F-1 PN; Siemens gives the same 100 x 117 x 75 housing for it.

---

## 3. Power supply and the green-LED board

| Item | Finding | Source | Conf. |
|---|---|---|---|
| Power supply | External **desktop power supply 24 V, 280 W**. GUIDE p13 says "Power supply unit 24V / 11 A". It is not mounted on the model; its cable plugs into the 6-pin connector on the PLC connection board. | INTRO p6, p9; GUIDE p13 | H |
| Green LED row (bottom left in PHOTO) | Not a separate "Spannungsverteiler" module. It is the fuse edge of the **PLC connection board**: 6 green LEDs, one per fuse (PLC, HBW, SSC, MPO, VGR, SLD), seen through a rectangular window in the black cover. A second small window shows LED1/LED2 (and SW1/SW2). A third opening shows the 6-pin 24 V input. | INTRO p9; OCC p20; PHOTO | H |
| Window sizes | Not documented. From PHOTO: the LED window is about 2-2.5x the length of the 6-pin connector housing; the LED1/LED2 window is about half as long. | PHOTO | L |

---

## 4. IoT gateway (Raspberry Pi 4) case

| Item | Finding | Source | Conf. |
|---|---|---|---|
| Computer | Raspberry Pi 4 B | INTRO p8, GUIDE p13, COMM p3 | H |
| Case | Black plastic box case with a removable lid (open in the PS photo, so the board and GPIO header show). Two rows of hexagonal vent holes above the USB/Ethernet end. Side cut-outs for USB-C, 2 x micro-HDMI and audio. In PS a small board with a blue screw terminal and red/black wires sits on top of the Pi, probably a 24 V to 5 V supply HAT (not confirmed). **Make and model not identified.** No fischertechnik document names it, and a web search found no match. thepihut.com returned HTTP 429, so I did not retry it. | PS image `files/studica_ps_rpi_case.png`; PHOTO | M (description) / unknown (model) |
| Outer size | Not documented. The Pi 4 B board is 85 x 56 mm (see `manuals/raspberrypi_4B_mechanical_drawing.pdf`), so a typical case of this kind is about 95 x 65 x 30 mm. | estimate | L |

---

## 5. Sloped carrier and router

| Item | Finding | Source | Conf. |
|---|---|---|---|
| Carrier construction | A black plastic housing that encloses the PLC connection board, with a removable bottom (4 Phillips screws). The top plate carries the DIN rail and the PLC, with slots for the wire bundles. The cover has cut-outs for the fuse LEDs and the power connector. The housing is screwed to the grey base plate (screw heads visible in PHOTO). | OCC p20; INTRO p7-8 photos; PHOTO | H/M |
| Angle | **Not documented.** The side view `files/studica_ps_plc_carrier_side.png` (358 x 288 px, low resolution) shows the top plate rising towards the back, a low front edge and the fuse LED window at the front-left corner. INTRO p8 (560841, no PLC) shows the empty carrier with the bare DIN rail. Measure the angle on the real unit. | PS; INTRO p8 | L |
| Orientation caveat | In PS image `studica_ps_plc_top.png` the fuse/LED window is on the **right** of the PLC. In PHOTO it is on the left of the CPU. Either an older board layout or the image is mirrored. Follow PHOTO. | PS, PHOTO | M |
| Router | **TP-Link TL-WR902AC** (AC750 travel router), 74 x 67 x 22 mm. It is powered by USB from the Raspberry Pi, and its Ethernet goes to a free PLC port. PHOTO shows a white box standing on edge behind the HBW, with a side mode switch and RJ45, which matches the WR902AC. The older OPM names the TL-WR802N (57 x 57 x 18 mm), so earlier units shipped that one. | COMM p3 ("Router TP-Link (WR902AC)"); OPM (WR802N); tp-link.com/us/home-networking/wifi-router/tl-wr902ac/ (dimensions); PHOTO | H |

---

## 6. GitHub project `fischertechnik/plc_training_factory_24v`

`doc/` contains only images, no wiring lists or I/O tables:

| File | Content | Downloaded |
|---|---|---|
| CPU1512SP.JPG | TIA network view, CPU 1512SP-1 PN, IP 192.168.0.1 | `files/gh_CPU1512SP.JPG` |
| CPU1516F_ET200SP_PN.JPG | Alternative: CPU 1516F + IM 155-6 PN HF over PROFINET | `files/gh_CPU1516F_ET200SP_PN.JPG` |
| Conf_CPU1512SP-1_PN.png, Conf_CPU1512SP-F-1_PN.png | TIA device view: slot order and module names (DO1+2 ... AI7-10), BaseUnit colours | `files/gh_Conf_*.png` |
| factory_overview_en.png | Block diagram: stations, PCBs, TXT, IoT gateway, router, IPs | `files/gh_factory_overview_en.png` |
| overview_communication_en.png | MQTT/OPC-UA communication diagram | `files/gh_overview_communication_en.png` |
| TXT_new.png | TXT controller | `files/gh_TXT_new.png` |
| Connect.PNG, DataBlocksGlobal.PNG, DeviceSet_PLC_DataBlocksGlobal_gtyp_*.PNG (9 files), hints_TIA15_TIA16_*.png | TIA software screenshots (no hardware) | not downloaded |

The I/O list is in `PLC_SCL_sources/TP/PLCTags.xml` (saved as `files/gh_PLCTags.xml`). Slot order from the TIA screenshot: 1 CPU | 2 DO1+2 | 3 DO3+4 | 4 DO5 | 5 DO6 | 6 DO7-14 | 7 DO15-22 | 8 DO23-30 | 9 DI1+2 | 10 DI3 | 11 DI4 | 12 DI5 | 13 DI6 | 14 AI7-10 | 15 server module.

### I/O per station (H: PLCTags.xml; motor-to-PWM mapping from OCC p4)

**HBW, high-bay warehouse**: 4 bidirectional motors, all with PWM.
- M1 conveyor belt (Q1 fwd / Q2 back, PWM QW7); M2 horizontal axis (Q3 towards rack / Q4 towards belt, QW9); M3 vertical axis (Q5 down / Q6 up, QW11); M4 cantilever (Q7 fwd / Q8 back, QW13)
- I1 ref switch horizontal; I2 light barrier inside; I3 light barrier outside; I4 ref switch vertical; I5 cantilever front switch; I6 cantilever back switch
- Encoders: B1/B2 horizontal, B3/B4 vertical; trail sensor A1 (lower) / A2 (upper)

**VGR, vacuum gripper robot**: 3 bidirectional motors with PWM, compressor, 1 valve.
- M1 vertical (Q1 up / Q2 down, QW15); M2 horizontal (Q3 back / Q4 fwd, QW17); M3 rotate (Q5 cw / Q6 ccw, QW19); Q7 compressor; Q8 vacuum valve
- I1 ref vertical; I2 ref horizontal; I3 ref rotate
- Encoders B1/B2 vertical, B3/B4 horizontal, B5/B6 rotate

**MPO, multi-processing station with oven**: 5 motors (2 bidirectional with PWM), lamp, compressor, 4 valves.
- M1 turn-table (Q1 cw / Q2 ccw, QW23); M2 conveyor belt (Q3, one direction); M3 saw (Q4); M4 oven feeder/slide (Q5 retract / Q6 extend); M5 vacuum gripper carriage (Q7 to oven / Q8 to turn-table, QW25)
- Q9 oven light; Q10 compressor; Q11 vacuum valve; Q12 lowering valve; Q13 oven door valve; Q14 feeder valve
- I1 turn-table at vacuum; I2 turn-table at belt; I3 light barrier end of belt; I4 turn-table at saw; I5 vacuum at turn-table; I6 oven feeder inside; I7 oven feeder outside; I8 vacuum at oven; I9 light barrier oven

**SLD, sorting line with colour detection**: 1 motor (one direction, no PWM), compressor, 3 ejector valves.
- Q1 belt motor; Q2 compressor; Q3 ejector white; Q4 ejector red; Q5 ejector blue
- I1 pulse counter; I2 light barrier inlet; I3 light barrier behind colour sensor; I5/I6/I7 light barriers white/red/blue (no I4); A4 colour sensor (analog, IW7)

**SSC, sensor station with camera (pan-tilt)**: 2 bidirectional motors with PWM, 4 lamps.
- M1 vertical/tilt (Q1 up / Q2 down, QW27); M2 horizontal/pan (Q3/Q4, QW29)
- Q5 LED green; Q6 LED yellow; Q7 LED red; Q8 LED red "online" (the traffic-light lamps on SSC)
- I1 ref vertical; I2 ref horizontal; I3 light barrier "storage"/inlet; I4 light barrier "outsourcing"; A1 colour sensor (analog, IW9)
- Encoders B1/B2 vertical, B3/B4 horizontal

**DPS (delivery and pickup) and environment sensor, camera, NFC**: no PLC I/O. They run on the 9 V TXT 4.0 controller (light barriers LS1/LS2, NFC, BME680, USB camera) (GH `factory_overview_en.png`). The SSC camera and the NFC reader reach the PLC only through MQTT and OPC-UA.

Pneumatics summary for modelling: compressors in VGR, MPO and SLD (3 in total). Valves: VGR 1, MPO 4, SLD 3. OCC p3 lists solenoid valves V1-V4 for MPO (vacuum, lowering, oven door, slider), SLD (ejectors) and VGR V4 (vacuum).

---

## Still unknown

1. **PLC connection board dimensions** and the exact positions of its headers and plugs. Only a schematic outline exists (OCC p20, aspect about 3.6:1). Measure the board on the unit, or take the cover off (4 screws from below).
2. **Carrier slope angle**, outer size and wall thickness. No document gives them. Measure on the unit.
3. **Fuse type** (beige squares beside the LEDs: PTC or blade/miniature fuse holders?) and the make of the 6-pin power connector. Both read from the photo only.
4. **Raspberry Pi case make/model and size.** Not identified. The value given is an estimate.
5. **DQ8/DI8 module part numbers** in the trainer package (slots 4, 5, 10, 11). They come from the address widths, not from a parts list. MODS lists only the modules added on top of the trainer package 6ES7512-1SK00-4AB2.
6. **Siemens colours.** No official RAL values. The sampled sRGB values depend on the lighting.
7. **SW1/SW2 addresses**: the board drawing says DI4.4/DI4.5, while the PLC tags have Fill_HBW and Set_Park_Position at I4.6/I4.7. This is a documentation mismatch, unresolved.
8. **Orientation of the fuse/LED window** differs between the Studica photo (right of the PLC) and our unit (left). Follow PHOTO.
