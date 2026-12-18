# PLC: Siemens ET 200SP station on its tilted carrier

The factory is controlled by a Siemens ET 200SP: a CPU 1512SP F-1 PN, 13 I/O modules and a server module.
The model shows the station on its DIN rail. The rail sits on a black wedge that tilts the station back, so the module fronts face up and away from the factory. It also shows the single wires, the two white patch cables and the carry handle.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/plc.py` |
| Part file | `factory_models/factory_24v/parts/plc.glb` |
| Nodes | `PLC` (factory frame), `ET200SP` (station frame: X along the rail from the CPU, -Y front, Z up the modules), `cpu_1512sp_f_1_pn`, `module_02_*` to `module_14_*`, `wires_bundle_1..3`, `wires_cpu_supply`, `carrier_front`, `wedge`, `handle_and_screws`, `patch_cables` |

## Dimensions and sources

| Item | Value | Source |
|---|---|---|
| CPU 1512SP F-1 PN with BusAdapter | 100 x 117 x 75 mm | Siemens data sheet `siemens_datasheet_6ES7512-1SK01-0AB0_CPU1512SP_F-1_PN_EN.pdf` |
| BaseUnit BU15-P16+A0 | 15 x 117 x 35 mm | `siemens_datasheet_6ES7193-6BP00-0DA0_...pdf` |
| I/O module | 15 x 73 x 58 mm; front split into a 69 mm module zone and a 58 mm terminal zone | Siemens data sheets; coordinator brief |
| Server module | 7 x 117 x 36 mm | `siemens_ET200SP_server_module_..._manual_EN.pdf` |
| Slot order | DQ16 ST, DQ16 ST, DQ8 HF, DQ8 HF, 3x DQ4 HS, DI16 ST, DI8 HF, DI8 HF, DI8 HS, DI8 HS, AI 2xU ST, server | `ft_BA_BAUGRUPPEN_SIEMENS_S7_1500_LERNFABRIK_4_0_24V_EN.pdf` p1 (list and photo); photo 2 |
| BaseUnit colours | slots 2-9 and 14 light, 10-13 dark | coordinator brief (from manuals) |
| Module front layout | type text, DIAG LED, 2D code, wiring print, 2x8 channel LEDs, colour patch, PWR LED | Siemens DI 16x24VDC ST manual p12; photo 2 |
| Lean of the station | 66 degrees back from upright (24 degree slope) | estimate, photos 1 and 2 |
| Wedge | outer face 28 mm high at x = -632, slope up to x of about -480, y from about -45 to 296 | estimate, photos 1 and 2 |
| Wires | 136 wires, 0.8 mm radius, in 3 bundles plus the CPU supply pair; channel count per module | photo 2; colours and paths random with seed 560840 |
| Carry handle | loop 150 x 48 mm at y = 100, leaning out over the frame | estimate, photos 1 and 2 |

## What is simplified or uncertain

- The wires end in three slots of the carrier. Their real route below the carrier is not drawn.
- Which terminal each wire uses is random. Only the count per module follows the channels.
- The terminal holes, LEDs and prints are flat patches. The 2D codes are plain white squares.
- The lean angle, the wedge height and the handle are read off photos, good to about 10 degrees and 1 to 2 cm.
- Patch cable 1 is aimed at where the Raspberry Pi stood in an earlier layout (about x = -490, y = 340). Cable 2 goes over the back of the frame and ends on the desk.

## Open points

- Check the lean against photo 1 again. The station may still stand too high. The inner side of the wedge may be lower in reality.
- Point patch cable 1 at the actual Ethernet port of the Pi and the router in `electronics.py`.
- Draw the side face of the CPU (MAC address label) and the end clamps on the DIN rail.
