# Web reference pictures, fischertechnik 24V factory (collected 2026-12-22)

> Raw notes of a research agent, 2026-12-22, for the second model. Not edited. Paths in `/dev/shm` are scratch and may be
> gone. The files are in `web/` of the archive `picture_research`
> (`uv run python -m datasets.fetch`). "The model" here is the first model.

For model comparison only. Licence is "none stated" (= all rights reserved) unless noted.
Everything is 24V unless noted. YouTube stills: the sharpest frame within +-0.5 s of the time in the file name.

## Read this first: there are two PLC carriers

| | NEW carrier = the one in our photo_02 | OLD carrier |
|---|---|---|
| Seen in | knobloch/sps-01, knobloch/komplett-01, ref/high_quality/official_560841_modelview | austro-tec/*, studica-pdf/*, ref/high_quality/official_560840_sps |
| End faces | closed walls | open, one looks through under the lid |
| Wire entry | T/L-shaped slots in the lid, in a loose strip at the outer edge | about 10 comb slots in the outer side wall |
| Ribbons leave | vertical headers beside the box, in the low cover | from headers under the inner side of the box |
| Handle | yes | none |

Do not copy carrier details from the OLD pictures. The ribbon path past the warehouse is the same in both.

## A. PLC carrier and handle

### knobloch/sps-01-large.jpg - 2048x1360 - BEST PICTURE FOR THE CARRIER
URL: https://www.knobloch-gmbh.de/media/images/sps-01-large.jpg (page https://www.knobloch-gmbh.de/lernfabrik-4-0-24v-sps.html)
Proves:
- Carrier is a closed black box with a separate lid; the lid overhangs the walls by a few mm all round.
- Lid plane is flat, no lean visible (see also komplett-01).
- At the outer edge the lid is cut away in the middle; a separate strip, flush with the lid, fills the gap. That is the "stepped lip". The strip is held by the side-wall screws.
- Module wires go down in three bundles into slots at that strip. The red/blue 24 V pair has its own small notch near the CPU end.
- Low cover (fuse board) beside the CPU end is much lower than the box, roughly a quarter of its height (estimate by eye). It has two windows: the long one with the fuses, printed PLC-, HBW-, SSC-, MPO-, VGR-Fuse (the last one is hidden), the short one with LED1, LED2. A white power connector sits in a notch at its edge.
- Five black ribbon headers in one row beside the box. The ribbon of the nearest header lies on top of the others.
- Handle: black U-bar with rounded corners, on its own foot plate, screwed to the big black base plate, which has a tab there. It is NOT attached to the box; there is a gap.
- Box, cover and handle all stand on one large thin black base plate with round black plugs.
- Two white network cables, tied together, plug into the CPU; one goes to the router, one to the Raspberry Pi.
- Ribbon stack: under red bar 1 (vertical face, at the motor end of the warehouse), up over the red motor, under red bar 2 on top. Ribbon edge marking is red/magenta.

### knobloch/komplett-01-large_white.jpg - 2048x1322
URL: https://www.knobloch-gmbh.de/media/images/komplett-01-large.png (alpha flattened on white here)
Proves: far end wall of the box is closed; wall height at its two ends looks equal within perspective error, so no modelled slope is justified; DIN rail sticks out at the end; base plate extends well beyond the box; HiFiBerry box stands in the back corner next to the warehouse motor. Also good for the warehouse crane cable loops (motor side) and the VGR.
Supplement: ref/high_quality/official_560841_modelview shows the same carrier WITHOUT the PLC: rail with 3 screws, four slots along the strip.

### austro-tec/560840_back_left_3000x1783.jpg - 3000x1783 - BEST PICTURE FOR THE RIBBONS (OLD carrier)
URL: https://www.austro-tec.at/fischertechnik/fischertechnik%20shop/560840_Lernfabrik-4.0-24V-kompl.-SPS-S7-1500_2_Training-Factory-4.0-PLC_2.jpg
Same shot as ref/high_quality/official_560840_sps_1920x1141, 1.56 times the resolution.
Proves:
- Ribbons are stacked flat on each other, fold 45 degrees on the board, go under red bar 1, over the motor, under red bar 2.
- The HBW ribbon leaves the stack behind bar 2, drops down and plugs into the board behind the HiFiBerry box.
- The rest folds down at a black/red block at the end of the warehouse plate and runs low to the oven.
- One ribbon rises over the blue oven compressor: a red clamp bar sits on red/black blocks ON TOP of the compressor. Then it goes down to the board at the saw tower (MPO).
- One ribbon plugs into the board between compressor and HBW (SSC).
- Order along the back edge: MPO board, compressor, SSC board, HBW board, HiFiBerry box.
- Adapter boards: ribbon plugs into the header next to the long terminal row, terminal row faces the outer edge. Boards stand on short posts.

### austro-tec/560840_front_right_3000x1839.jpg - 3000x1839 (OLD carrier)
URL: https://www.austro-tec.at/fischertechnik/fischertechnik%20shop/560840_Lernfabrik-4.0-24V-kompl.-SPS-S7-1500_Training-Factory-4.0-PLC.jpg
Proves: warehouse crane loops from the front; big blue hose loop on the VGR gripper; two hoses in an arch from oven roof to the oven gripper; single wide ribbon arching down to the SLD board; four pneumatic parts of the sorting line; router stands upright behind the VGR.

### studica-pdf/560840_front_1207x611.png - 1207x611 (OLD carrier)
### studica-pdf/560840_right_2505x1828.png - 2505x1828
URL (both, embedded images, black = lost transparency): https://www.studica.com/Images/uploaded/Resources/FT/fischertechnik%20Training%20Factory%204.0%20with%20PLC%20S7-1500%20EN.pdf
Prove: front = old carrier end-on, lid horizontal, both side walls equally high, five ribbons side by side leaving their headers. Right = high-resolution view of valves, sorting line, VGR, ribbon to the SLD board.

## B. Ribbon cables and boards

### github-florent-jia/2.1_wiring_to_mother_board.png - 1145x636 - BEST PLAN VIEW
URL: https://github.com/Florent-JIA/Digital-twin-of-a-Fischertechnik-factory (imgs/). Yellow lines were drawn by the author.
Proves, from straight above, NEW handle-type unit with the lid off:
- PLC connection board lies inside the box, along its length, small white connectors along the outer edge.
- Stack leaves near the back, crosses the warehouse plate parallel to the back edge, passes two red clamps.
- Between warehouse and oven it turns 90 degrees (45 degree fold), runs parallel to the warehouse, turns 90 degrees again and ends at the SLD board.
- The VGR board is under/next to that last run; the SSC board is at the back edge next to the oven; the HBW board next to the HiFiBerry box.
- Router stands on edge at the warehouse plate; a loose white network cable is coiled on the warehouse floor (this unit only).
### github-florent-jia/2.3_the_mother_board.png - 1387x554
Proves: PLC connection board, connector side: one long row of white connectors, group of capacitors at one end.

### youtube-9xesaatX6uc/ - 2224x1080 stills - https://www.youtube.com/watch?v=9xesaatX6uc
Phoenix Contact PLC in the table, so the ribbons OUTSIDE the boards are routed differently. Hand-written labels prove which board is which:
- 9xes_3m08.0s.jpg, 9xes_3m06.0s.jpg: "SSC" = board at the back edge next to the oven/warehouse gap; pink label, reads HBW (hard to read) = board at the motor end of the warehouse; "SLD" = board at the sorting line.
- 9xes_0m50.5s.jpg: "MPO" = board on the other side of the oven compressor, at the saw tower; "SLD" again. The fifth board, at the VGR, is VGR by elimination.
- 9xes_0m38.0s.jpg: warehouse from the PLC side, no carrier in front. 9xes_0m40.5s.jpg: oven and camera from the back.
- 9xes_1m53.0s.jpg: ribbon arch down to the VGR board. 
- 9xes_2m45.5s.jpg: see D. 9xes_2m55.5s.jpg: warehouse conveyor and crane ribbon from above.

### youtube-XkQF14c--Xs/ - 3840x2160 stills - https://www.youtube.com/watch?v=XkQF14c--Xs
Official fischertechnik film. Licence: Creative Commons Attribution (as set on YouTube). The film MIXES 9V and 24V shots.
- XkQF_0m58.0s.jpg: SLD board from above. Ribbon arrives flat, makes a 45 degree fold just before the header. Two rainbow cables on the opposite side.
- XkQF_1m02.0s.jpg: HBW board, router back and HiFiBerry box in one shot. Relay layout 2+4+2, header 34 pin in the middle, terminals numbered 1 to 32 at the edge, two rainbow plugs. Pi gets power by a red wire pair through a red clip. (Here the ribbon runs off over the back edge, not as in the product.)
- XkQF_2m07.0s.jpg: router front; wide ribbon runs UNDER the black girder that links the plates, then folds 45 degrees upward toward the VGR/SLD side.
- XkQF_1m05.5s.jpg: ET 200SP front, sharp. Wire colours differ from ours.
- XkQF_1m19.0s.jpg: HiFiBerry box behind the warehouse motor, logo sharp.
- XkQF_1m38.0s.jpg: old TXT controller at the delivery station (ours has the TXT 4.0).

## C. Oven station and vacuum hoses

### youtube-sM57mpzq9pY/ - 1920x1080 stills - https://www.youtube.com/watch?v=sM57mpzq9pY
24V factory with single wires instead of grey ribbons, no camera on the oven. Best walk-around found.
- sM57_0m36.0s.jpg, sM57_0m45.0s.jpg: BEST VIEW of the oven from the back. Adapter board left, blue compressor directly right of it (gap about half a compressor width or less), compressor long axis points into the oven, one red connector block right of it. Valves stand inside the left rear leg with a tangle of about five hose loops. Two diagonal struts at the rear frame.
- sM57_0m54.5s.jpg: order along the plate: saw tower, board, compressor. sM57_0m59.0s.jpg: hose loop of the oven gripper is a full circle, hangs free from the top.
- sM57_1m13.0s.jpg: sorting line and SLD board.
- sM57_1m19.0s.jpg, sM57_1m23.0s.jpg, sM57_1m33.0s.jpg, sM57_1m47.0s.jpg, sM57_2m00.5s.jpg: see D.

### youtube-DAqPumNu8-w/ - 1920x1080 stills - https://www.youtube.com/watch?v=DAqPumNu8-w
Black/grey ribbons on the original boards, other PLC, no camera on the oven.
- DAqP_1m04.0s.jpg: BEST PLAN VIEW of the oven. The board lies between saw tower and compressor, all on the outer edge of the same plate. Two hoses leave the oven roof in a shallow arch to the gripper. One valve stands alone at the far corner behind the saw tower, hose on top, nipple at the side.
- DAqP_0m53.0s.jpg: same from the front, plus VGR board, VGR valve (label readable), SLD ribbon with fold.
- DAqP_1m27.0s.jpg: gripper hose and corner valve, close, dark.

### youtube-6GGwXYAHWuE/ - 1906x1080 stills - https://www.youtube.com/watch?v=6GGwXYAHWuE
Older 24V factory simulation (536634 type): no camera, no delivery station, rainbow cables instead of grey ribbons.
- 6GGw_0m14.0s.jpg, 6GGw_0m58.0s.jpg: hose arch oven roof to gripper, from the front. 6GGw_0m28.0s.jpg: sorting line.
### knobloch/sauggreifer_detail-01-large.jpg - 2048x1360
URL: https://www.knobloch-gmbh.de/media/images/sauggreifer_detail-01-large.jpg
Proves: oven gripper: hose is held by a red clip on the front of the slider, makes a small loop to the right and enters the suction block from above; suction cup is translucent white with two bellows; cylinder detail.

## D. Moving carriages

- github-virtual-factory/robot-arm_robot-arm.jpg - 4032x3024 - Apache-2.0 (repository) - https://github.com/chrisdutz/virtual-factory
  BEST VIEW of the VGR wiring (older 536634 type, same robot). Two rainbow ribbons rise from ONE cable tie at the foot in a V: one to the lift motor, one to the arm motor. Dark grey cylinders in the wiring are at both motors. Arm hose is clipped to the underside of the arm, loops down, then over the top into the gripper.
- github-virtual-factory/robot-arm_customization.jpg - 4032x3024 - VGR cylinders and board, some wiring is the author's own.
- github-virtual-factory/high-bay-storage_model.jpg - 4032x3024 - warehouse from outside, crane at the far end; apply the EXIF rotation.
- github-virtual-factory/high-bay-storage_customization.jpg - 4032x3024 - conveyor of the warehouse; RFID board and thin wires are the author's own, ignore them.
- sM57_1m23.0s.jpg, sM57_1m19.0s.jpg: same V of ribbons in two arm positions: ribbon bulges outward when the arm is low.
- sM57_1m47.0s.jpg, sM57_1m33.0s.jpg: BEST VIEW of the warehouse crane from outside: a flat orange/yellow/brown strip hangs in a shallow sag under the boom from the fork end to the motor end, with a small double loop at the motor; one white/black pair hangs as a short loop at the fork.
- 9xes_2m45.5s.jpg: crane lift motor side: yellow/green loops at the connectors, ribbon goes straight down along the column, then a wide arch at the foot.
- sM57_2m00.5s.jpg: warehouse floor cables, bundled flat under black straps with red ends, up to the board.
- youtube-3Fk6_dwTO6w/3Fk6_0m16.5s.jpg, 3Fk6_1m05.5s.jpg - 1920x1080 - https://www.youtube.com/watch?v=3Fk6_dwTO6w - VGR and crane from other sides (older type).

## E. Raspberry Pi, router, small electronics

- knobloch/router-01-large.jpg - 2048x1269 - https://www.knobloch-gmbh.de/media/images/router-01-large.jpg
  Proves: TP-Link TL-WR802N (EU) Ver 4.0 on the label. Stands on edge on a red flat plate; light blue front plate, white body, rounded corners, small dark LED window. Shows the ribbon stack bending over red bar 2, and rainbow cables under a black strap.
- fischertechnikwebshop/raspberry_open_router_1000x715.jpg - 1000x715 - https://www.fischertechnikwebshop.com/image/catalog/fischertechnik/industry2023fotos/fischertechnik-leerfabriek-4-0-24v-complete-set-met-siemens-plc-s7-1500-560840-90940-1.jpg
  Proves: Pi box without lid: port order USB2, USB3 (blue), LAN; add-on board with blue screw terminal and red supply pair; position next to the HBW board and the red warehouse motor. White USB cable feeds the router.
- knobloch/txt_mit_adapterplatine-01-large.jpg - 2048x1320 - .../media/images/txt_mit_adapterplatine-01-large.jpg - old TXT controller with small green adapter board (ours has TXT 4.0).
- knobloch/umweltsensor_03-large.jpg - 2048x1360 - .../media/images/umweltsensor_03-large.jpg - environment sensor: black box, green front, grey 10-wire ribbon.
- knobloch/detail_farbsortierer-01-large.jpg - 2048x1360 - .../media/images/detail_farbsortierer-01-large.jpg - sorting line cylinders and sign.

## F. Solenoid valves

- XkQF_4m41.5s.jpg - 3840x2160 - CC BY - BEST VIEW. Valve = metal box with grey label, white nipple on TOP and one on the SIDE. Side port carries a black ribbed cap on two of the valves shown. Hose slips over the white sleeve. T-piece in the hose line; compressor outlet is a short grey ribbed nipple, plugs red and green on its face. Shot may come from the 9V factory (no board visible); the pneumatics look the same as in the 24V pictures.
- XkQF_4m43.0s.jpg - same area from above.
- robot-arm_robot-arm.jpg (bottom left): 24V label is readable: FISCHERTECHNIK / ITS-V029 / 24VDC; valve is glued on with a foam pad.

## G. Video list (24V unless noted)

| Video | Useful times |
|---|---|
| sM57mpzq9pY Fischertechnik Model Factory 24v, 3:49 | 0:03-0:15 crane outside; 0:33-0:52 oven back; 0:53-1:08 oven side; 1:13-1:25 VGR wiring; 1:33-1:53 crane; 2:00-3:18 all from the back |
| XkQF14c--Xs official, German, 5:57 (English: pfOQQBFJTTs, not checked) | 0:55-1:20 boards, Pi, PLC; 1:35-1:48 TXT; 2:03-2:08 router and ribbon; 4:41-4:42 valves; most other shots are 9V |
| 9xesaatX6uc SL Automation, 5:04 | 0:35-0:53 walk-around; 1:53; 2:43-3:18 crane, labels |
| DAqPumNu8-w, 1:54 | 0:20; 0:33-0:41; 1:03-1:08 plan view; 1:15-1:31 |
| 6GGwXYAHWuE CubeServ, 1:14 (older type) | 0:13-0:23; 0:53-1:03 |
| 3Fk6_dwTO6w Chemnitz, 1:31 (older type) | 0:15-0:24; 1:03-1:08 |
| l_csUAXw9Aw, 1:41 | one fixed view; youtube-l_csUAXw9Aw/thumbnail.jpg (1280x720) shows the five boards and valves with rainbow cables. The stream answered 403 part-way, so only 0:00-1:38 was seen |
| 9V, ignore: xJRsPOKCNEw (SCAI), w1D6W9ZNiGo (OWL), EXbOM-MQ-xI, QBmBd2WdGkg | |
| H_2ZylVqCiU (Fraunhofer IAO) | 0:55, 1:08: 24V-like, blurred; nothing kept |

## Not found

1. The NEW carrier at eye level, straight from the side, and any dimension. Height and foot of the handle can only be estimated by perspective (known sizes nearby: ET 200SP, 1000 mm board).
2. All five ribbons separately. Pictures show the stack; which layer goes to which station is visible only for the top one and for HBW.
3. The NEW carrier unit from the back left. For the oven end of the ribbons use the austro-tec picture (OLD carrier).
4. A walk-around video of a complete 560840 with Siemens PLC and handle.
5. University pages, theses or Siemens SCE pages with useful high-resolution 24V photos: searches gave mostly vendor pages. HSLU, Paderborn, Fraunhofer IPT and Moldova PDFs were opened; nothing useful. The Bergamo PDF did not download.
6. Shops that refused automated access and were left alone: studica.com product pages, fischertechnik.biz (403), etchkshop.com (429).
