# PLC: Siemens ET 200SP station on its black carrier

A Siemens ET 200SP controls the factory: a CPU 1512SP F-1 PN with a BusAdapter, 13 I/O modules and a server module.
The station lies flat on its back on a mounting rail. The rail is on a closed black box, the carrier. The PLC
connection board lies in the box and comes out behind it, under a low cover with the fuses, the 24 V input and the
plugs of the five grey cables.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/plc.py`; positions in `assets/factory_24v/layout.py` |
| Part file | `factory_models/factory_24v/parts/plc.glb`, about 100 000 triangles |
| Nodes | `PLC`; `ET200SP` (station frame: X along the rail from the CPU, Z up the modules, -Y out of the fronts) with `cpu_1512sp_f_1_pn`, `cpu_1512sp_f_1_pn_housing`, `bus_adapter_ba_2xrj45`, `module_NN_*`, `module_NN_*_housing`, `base_unit_NN_*`, `server_module`, `mounting_rail`, `wires_bundle_1..3`, `wires_cpu_supply`; `carrier` (`walls`, `lid`, `strip`, `carrier_screws`); `handle`; `connection_board` (`cover`, `board_and_fuses`, `ribbon_headers`, `power_input`); `patch_cables` |

For the cables: `layout.RIBBON_SLOT` gives the point on top of each plug where a grey cable comes out. It runs to +X.

## Siemens models and what is drawn

The housings are Siemens CAx models (STEP, converted to GLB, in `factory_models/sources/base/siemens/`). `VENDOR_FILES`
in `plc.py` maps the article numbers to the files.

| Part | Article | Note |
|---|---|---|
| CPU | 6ES7512-1DK01-0AB0 | CPU 1512SP-1 PN, stands in for the F-1 PN: same housing |
| BusAdapter BA 2xRJ45, server module | 6AG2193-6AR00-4AA0, 6AG1193-6PA00-7AA0 | SIPLUS variants, same housing |
| I/O modules | 6ES7132-6BH01-0BA0, -6BF01-0CA0, -6BD20-0DA0; 6ES7131-6BH01-0BA0, -6BF00-0CA0, -6BF00-0DA0; 6ES7134-6FB00-0BA1 | a DI 8 ST stands in for the DI 8 HF |

- The models keep their full detail. Only faces that cannot be seen are removed: the inside, and the sides that touch
  the next module. A module then has about 800 triangles.
- Siemens ships a server module inside the CPU file. It is left out there, and only there.
- The BaseUnits are drawn to the measures of the Siemens file. The file has 18 000 visible triangles for each unit.
- The Siemens files have no print and no ventilation openings. Both are drawn, from photos 1 and 2.
- The foot of the real CPU leans in by 6.5 mm at its back (photo 2). The Siemens file is changed to that.

## Dimensions and sources

| Item | Value | Source |
|---|---|---|
| CPU, I/O module, BaseUnit, server module | 100 x 117 x 75, 15 x 73 x 58, 15 x 117 x 35, 7 x 117 x 36 mm | Siemens data sheets and manuals; `verify/sizes.py` checks them |
| Depth of the station | fronts 67 in front of the rail, backs 7 behind the rail front, for all parts | CPU manual Fig. A-1, BaseUnit manual Fig. A-2, server module manual Fig. A-1 |
| Place of the station | seam CPU to first module at y 85 (+-1), upper end at x -480 (+-1), fronts at z 198.5 (+-1.5) | photos 1 and 2 |
| Mounting rail | TH 35-15, as long as the lid | knobloch/sps-01 (depth is 0.43 of the width); photo 2 (front end) |
| Lid of the carrier | flat, top at z 116.5 (+-1.5), x -623 to -449, y -128 to 191 (+-2), 10 mm thick | corner and screw in photos 1 and 2: z 118.0 and 117.3; fronts minus 67 minus 15 is 116.5; video |
| Walls | 3 mm inside the lid | photo 2 |
| Strip in the cut-out of the lid | y -74 to 139, 1.2 mm below the lid, level with the wall | photo 2, knobloch/sps-01 |
| Wire slots | 5.5 mm wide; y 126 to 138, 40 to 79, -23 to 25, -94 to -43; each with a notch to the cut-out | photo 2 (+-2); shape from official_560841_modelview |
| Handle | bow of 133 x 50 mm with a groove outside, x -663.5 to -650, y -42 to 91, top at z 125 (+-2) | photos 1 and 2 |
| Cover of the connection board | x -613.5 to -449.5, y 191 to 325, top at z 85 (+-1.5) | photos 1 and 2 (corner, gap 0.4) |
| Fuses, LEDs, switches | six fuses from x -472 at 9.45 mm, y 279; LEDs at y 288 | photos 1 and 2 (+-1); layout from occupancy plans p20 |
| Headers of the grey cables | long side along Y, y 193.5 to 244.3; SLD at x -547.5, then SSC and so on every 18.3 mm to +X, HBW last | SLD in photo 2 (+-2), pitch from occupancy plans p20 |
| Slot order, light and dark BaseUnits | see `MODULES` | BA_BAUGRUPPEN p1, TIA device view, photo 2 |
| Wires | 1.7 mm; 18, 10 or 6 for each module; the colour goes by the row, in the order of the resistor code; the lowest row is white | photo 2 |
| Patch cables | three: BusAdapter P1 and P2, CPU port P3; in two loops to a tie at (-593, 225, 147) | matched between photos 1 and 2 |

## What is simplified or uncertain

- In photo 2 the lower ends of the BaseUnits and the server module lie about 4 mm higher than in the model. The cause
  is not known; the Siemens depths are kept.
- Only the header of SLD is seen. The other four are placed with the drawing.
- Which patch cable goes to which device is not known. One goes to the Raspberry Pi and one to the router. The third
  goes past the router and is lost there; the model ends it on the plate of the warehouse.
- The 24 V cable ends beside the case.
- The openings in the housings are dark patches, not holes.
- The single wires follow the pattern of photo 2, not a wiring plan.
- The windows of the cover are hidden in part by the cables: their edges towards the carrier are from another unit.
