# PLC: Siemens ET 200SP station on its black carrier

A Siemens ET 200SP controls the factory: a CPU 1512SP F-1 PN with a BusAdapter, 13 I/O modules and a server module.
The station lies flat on its back on a mounting rail. The rail is on a closed black box, the carrier. The PLC
connection board lies in the box and comes out behind it, under a low cover with the fuses, the 24 V input and the
plugs of the five grey cables.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/plc.py`; positions in `assets/factory_24v/layout.py` |
| Part file | `factory_models/factory_24v/parts/plc.glb`, about 148 000 triangles |
| Nodes | `PLC`; `ET200SP` (station frame: X along the rail from the CPU, Z up the modules, -Y out of the fronts) with `cpu_1512sp_f_1_pn`, `cpu_1512sp_f_1_pn_housing`, `bus_adapter_ba_2xrj45`, `module_NN_*`, `module_NN_*_housing`, `base_unit_NN_*`, `server_module`, `mounting_rail`, `wires_bundle_1..3`, `wires_cpu_supply`; `carrier` (`walls`, `wall_outside`, `lid`, `lid_dust`, `strip`, `carrier_screws`); `handle`; `connection_board` (`cover`, `board_and_fuses`, `ribbon_headers`, `power_input`); `patch_cables` |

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
- Two of the files have their zero elsewhere. `VENDOR_SHIFT` moves them, so that all fronts and ends are in line.
- The BaseUnits are drawn to the measures of the Siemens file. The file has 18 000 visible triangles for each unit.
  All light units share one mesh, and all dark ones. The feet are dark on the light units too, and the upper end of
  the light units is a light blue grey (`plc_slide`): so it is in the file, and photos 1 and 2 show it.
- The end walls are plain in the Siemens files. They are cut away, and `_grille` draws a wall with real openings:
  rows and columns from photo 2 (lower ends) and photo 1 (upper ends). Three of the module files have a cup behind the
  wall; it is cut away as well, or it would close the openings. The openings beside the lock are flat dark fields
  (`_lock`).
- The foot of the real CPU leans in by 6.5 mm at its back (photo 2). The Siemens file is changed to that.
- The Siemens files have no print that can be used. The lettering is `kit.text`. Its places are from the label mesh in
  the Siemens files, its words from photo 2 and from a sharp video still of the same modules
  (`picture_research/web/youtube-XkQF14c--Xs`, 1:05). The 2D codes are a random scatter with a fixed seed.
- The fronts have their own colour (`plc_front`): they are grained and catch the lamps. The walls (`plc_blue_grey`) are
  smooth and look much darker in the photos. Photo 1 shows the fronts darker and bluer than photo 2. The colour lies
  between them, nearer to photo 1.
- The supply plug of the CPU sits elsewhere in photo 2 than in the Siemens file. It is left out there and drawn in
  `_cpu`.

## Wires

The 138 single wires in the three bundles are traced in photo 2, one by one. `WIRES` in `plc.py` has a row for each
column of terminals. For each wire it gives the row of the terminal, the place in the pile (0 is at the back), and how
far the wire has moved along the rail at the stations of `WIRE_COURSE`. `WIRE_COURSE` is the side view of a bundle, for
the wires on the housing and for the outermost ones (outline in photo 1). The numbers are fitted: the wires of the model
cover their lines in the photo within 0.7 px (rms), about 0.2 mm.

`_bundle` lays the wires in the order of the photo. Each wire rests on those that it crosses. The pile then fills the
room between the two lines of the side view. The wires of rows 5 to 8 (`COVERED_ROWS`) start behind those that hang from
the rows above: photo 1 looks over the row and sees the arcs of the upper rows only. The white wires of the lowest row do the
same where all nine rows are wired. `_settled` takes out the bends that are too tight for a wire.

## Network cables

Three white cables hang in loops from port P3 of the CPU and from both ports of the BusAdapter to a black tie. Behind the CPU
two of them go on through the clip on the warehouse to the router, one of them with a CE tag, and the third under them to the
Raspberry Pi, also with a tag. The points in `PATCH_LOOPS` and `PATCH_BEHIND_CPU` are elastic rods fitted to the lines of the
cables in photos 1 and 2 at once. `_print_on_cable` winds the printed lines round the cable, `_patch_plug` draws plug and boot.

## Light of the LEDs

The page does not light other parts with a lamp. The green light of the six LEDs on the wall of the window and on the board is
drawn: flat ellipses inside each other that shine by themselves (`_lit_leds`, colours `led_glow_1..4` and `board_glow_*`).

## Dimensions and sources

| Item | Value | Source |
|---|---|---|
| CPU, I/O module, BaseUnit, server module | 100 x 117 x 75, 15 x 73 x 58, 15 x 117 x 35, 7 x 117 x 36 mm | Siemens data sheets and manuals; `verify/sizes.py` checks them |
| Depth of the station | fronts 67 in front of the rail, backs 7 behind the rail front, for all parts | CPU manual Fig. A-1, BaseUnit manual Fig. A-2, server module manual Fig. A-1 |
| Place of the station | seam CPU to first module at y 88, upper end at x -478, fronts at z 199.2 (+-0.4): the place in `layout.py` moved by `STATION_SHIFT` | eight colour patches in photos 1 and 2 |
| Mounting rail | TH 35-15, as long as the lid | knobloch/sps-01 (depth is 0.43 of the width); photo 2 (front end) |
| Lid of the carrier | flat, top at z 116.5 (+-1.5), x -627.7 (`LID_X`; `layout.py` has -623) to -449, y -128 to 191 (+-2), 10 mm thick | corner and screw in photos 1 and 2: z 118.0 and 117.3; fronts minus 67 minus 15 is 116.5; video |
| Walls | 3 mm inside the lid | photo 2 |
| Dust on the lid | about 5 threads and white specks in 1 cm2; none under the station | photo 2 |
| Strip in the cut-out of the lid | y -74 to 143.5, 0.5 mm below the lid, level with the wall; two pieces that meet at y -40 | photo 2, knobloch/sps-01 |
| Wire slots | 5.7 mm wide; y 129 to 141, 42 to 82, -21 to 28, -92 to -41; round ends; each with a notch to the cut-out | photo 2 (+-2); shape from official_560841_modelview |
| Handle | bow of 128 x 50 mm with a groove outside, x -668 to -653, y -40 to 88, top at z 125 (+-2); bar 11.5 mm, with a fine line and a bevel low on its side | photos 1 and 2 |
| Cover of the connection board | x -624.3 to -449.5, y 191 to 331.7 (`COVER_X`, `COVER_Y`; `layout.py` has -613.5 and 325), top at z 85 (+-1.5) | photos 1 and 2 |
| Fuses, LEDs, switches | six fuses from x -474 at 9.75 mm, y 286; LEDs at y 295, 2.5 mm from the wall of the window | photos 1 and 2 (+-1); layout from occupancy plans p20 |
| 24 V plug | in a cut-out of the cover, x -585 to -566; the boot begins at y 330 | photos 1 and 2 (+-2) |
| Headers of the grey cables | long side along Y, y 198.5 to 249.3; SLD at x -557.5, then SSC and so on every 18.3 mm to +X, HBW last | SLD in photo 2 (+-2), pitch from occupancy plans p20 |
| Slot order, light and dark BaseUnits | see `MODULES` | BA_BAUGRUPPEN p1, TIA device view, photo 2 |
| Wires | 1.4 mm; 18, 10 or 6 for each module; the colour goes by the row, in the order of the resistor code; the lowest row is white | photo 2 |
| Openings of the end walls | modules: three rows, 5 mm wide, with narrow ones beside them; CPU: pitch 3.95 x 6.9 mm, two rows in the foot | photo 2 (+-0.2); upper ends photo 1 (+-0.5) |
| Patch cables | 5.5 mm; tie at (-595, 226, 145) | lines of the cables in photos 1 and 2, off them by 1 px in the middle and 6 px at most |

## What is simplified or uncertain

- The camera of photo 2 had a bend (`k1` 0.14) until 2026-12-23, which its straight edges do not have. A place that was read off
  photo 2 alone before that can be up to 10 mm off at the lower left of the picture.
- Only the header of SLD is seen. The other four are placed with the drawing.
- Which patch cable goes to which device is not known. One goes to the Raspberry Pi and one to the router. The third
  goes past the router and is lost there; the model ends it on the plate of the warehouse.
- The 24 V cable lies on the desk to the place where it goes over the edge in photo 1, and ends there.
- The milky 24 V plug is not clear: it has a pale and a cream layer instead.
- The openings in the housings are 1.3 mm deep with a black ground. The real ones go through.
- The single wires follow photo 2, not a wiring plan. Parts of a wire that are hidden behind others are guessed.
- The fronts are smooth. The real plastic has a fine grain, which needs a texture.
- The windows of the cover are hidden in part by the cables: their edges towards the carrier are from another unit.
