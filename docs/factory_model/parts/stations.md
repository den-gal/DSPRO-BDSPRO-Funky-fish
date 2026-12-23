# Stations: HBW, VGR, DPS, MPO, SLD, SSC, ENV and the plate links

The mechanics of the five stations, the camera station and the environment
sensor. They come from fischertechnik's CAD of the 9 V factory, because no CAD
of the 24 V factory is public; the mechanics are the same as far as our photos
show.

| | |
|---|---|
| Made by | `assets/factory_24v/stations/`, one module per station |
| Part file | `factory_models/factory_24v/parts/<node>.glb`, one per node below |
| Nodes | `HBW`, `VGR`, `DPS`, `MPO`, `SLD`, `SSC` (with `pan`, `tilt`, `optical_centre`), `ENV`, `PLATE_LINKS` |

Source file: `factory_models/sources/base/modular_gui/Gesamtmodell_5_18_09.fbx` (the 9 V CAD with one object per
piece). `stations/cad.py` reads it; `stations/nodes.json` says to which node each piece belongs.
`stations/camera_station.py` gives the camera station its joints and the extras of ours (`docs/camera/model.md`).

## Dimensions and sources

| item | value | source |
|---|---|---|
| geometry and positions of all stations | as in the CAD | 9 V CAD |
| CAD materials | 55 flat colour codes, all marked as metal | 9 V CAD |
| plastic red, black, white, yellow | `ft_red`, `ft_black`, `ft_white`, `ft_yellow` of `kit.PALETTE` | photos 01-05 |
| fischertechnik red | about RAL 3020 | fischertechnik |
| motors | black cylinder in a red housing | photos 02, 04 |
| base plates with slots | `ft_plate`, lighter than the black bricks: they dip around every slot and show the lamps from everywhere | photos 01-03 |
| compressors | `compressor` (dark blue) instead of the CAD light blue | photo 05 |
| lit lamps | green lamp and red front lamp of the camera station | photos 01, 02, 04 |
| environment sensor housing | muted mid green (`sensor_green`, #5a9a3a), yellow photoresistor block on top | photo 03 (#406929 in shade) |

Material mapping: `COLOURS` in `stations/cad.py` by the colour code of the CAD, `BY_ARTICLE` where the article says
more, and `paint` of a station module where one station differs. The dark grey of the CAD (`666666`) is black everywhere.
Clear cylinder barrels let all light pass that they do not mirror, and have the index of real plastic, 1.5. The page does not
bend the light, so the piston stays in its place; a path tracer needs the true index for the white streaks of photos 1 and 3.

Every material uses only inputs that glTF knows: base colour, metallic,
roughness, emission, transmission and IOR. Checked by re-importing the exported
`hbw.glb`, `mpo.glb`, `sld.glb` and `ssc.glb`: transmission and the emission
of the LEDs and lamps come back unchanged. No station mesh reaches below
Z = 63.09 mm (the base plates on the tray). A CAD material without a mapping
stops the build.

## What `stations/cad.py` changes on every piece

The CAD is made for assembly, not for looking at. Four things stood out beside the photos:

| what | in the CAD | here |
|---|---|---|
| edges of the bricks | sharp, so bricks side by side look like one block | edges of 4 mm and more are broken by 0.3 mm (estimate). The big faces keep their flat normals, so the light changes only at the edge |
| worms | thin separate discs | one thread of module 1.5 over all pieces of a worm (photos 1 and 2) |
| springs | up to 17 000 triangles each | a helix of the same size: wire 0.7 mm, 3 mm per turn; in the cylinders 0.4 and 2.14 |
| bore of the pneumatic cylinders | its wall looks outwards, like the tube round it | it looks at the axis, so one sees its far side, which mirrors the lamps a second time below the rod (photo 3) |

A piece keeps its sharp edges where they are holes, pegs or slots, or where the rounding would change its volume by more than
4 percent. The broken edges cost 112 000 triangles in all, 5 to 13 percent of each part file. Sockets for plugs: silver rings in the black lamps, dark holes in the yellow sensors.

`stations/fittings.py` draws what more than one station has and the CAD lacks or draws otherwise:

| part | value | source |
|---|---|---|
| light of the lamps of all light barriers, `<name>_light`, `<name>_mirror`, `<name>_glow` | white spot, 3.8 across and 1.2 behind the front of the black cap, in a hole that glows blue; so one sees the spot in the upper half of the hole from above | photo 1, lamps of both belts, +-0.4; the hole is that of the CAD |
| front of the cap opposite, `<sensor>_lit` | silver: the lamp shines at it | photos 1 and 3 |
| line of light between cap and holder, `*_leak` | 1 wide, 9 long at the input of the delivery station; 4 long at the start of the warehouse conveyor | photo 3 |
| suction cups | cream silicone (`silicone_cup`), one fold above the lip, 12 across | photo 3, +-0.4 |
| gears with 20 teeth (robot, oven station) | teeth of module 1.5, full, with round tips and narrow gaps; the CAD has the thin points of a chain wheel. They keep the angle of the CAD, so two wheels still mesh | photo 1, gears of the robot |
| covers of the belts (oven station, sorting line) | flat top with two grooves, 0.75 wide, between slants on all four sides; the CAD has three low ridges | photo 3, cover on the front drum of the sorting line, 0.32 mm per pixel, +-0.2 |
| screws of the base plates, `<station>Screw<n>` | head 5.6 across with a cross; only those that a photo shows | photos 1 and 3, +-2 to 3 |

All barriers are drawn lit, as in the photos.

## Left out: only the 9 V factory has it

`node` is `null` in `stations/nodes.json`. So it is for six pieces that the CAD holds two or three times in the same place (upper half of
the turntable of the robot, two bricks of the sorting line, a strip of the delivery station): two faces in one plane flicker, and each hides the
other from the light. The others:

- `Console`: the 9 V TXT controller beside the delivery station (ours is a TXT 4.0, node `TXT`).
- `FactoryBasePlate`: the 9 V base plate (ours is the larger tray, node `BASE`).
- `HBWRouter`: the 9 V router at x -208..-151, y 185..203, z 88..145 mm (ours is node `ROUTER`).

Kept on purpose: `DPSBTSmartController` is, despite its name, the red NFC
reader housing of the delivery station, which our factory has (photo 03).
`HBWSensorPole` (node `ENV`) is the environment sensor. The CAD has it behind the
warehouse; ours stands in front of the conveyor (photo 01).

## High-bay warehouse, environment sensor and struts

`stations/hbw.py` says what differs from the CAD. Positions in mm. P1, P2, P3 are photos 01 to 03.

| part | ours | source |
|---|---|---|
| shelves | as in the CAD: containers at z 273.6, 220.1, 160.1 | P2: mean of each row within 0.6 |
| head of the crane mast | 4 lower than in the CAD | P1 with P2: 3.2 to 4.6 |
| limit switches of the fork | 3.5 and 2.5 lower | P2, +-1.5 |
| back of the conveyor | red plate 30 x 45, x -208.8 to -178.8, z 160.6 to 205.6, in place of a black socket of the CAD | frames 37 and 38, +-2; the same plate on another unit (web, github-virtual-factory) |
| rods of the rail | 11.9 further to the front, tips at y -272.7 | P1 and P2, +-0.3 |
| axle of the worm of the arm | silver, ends in its brick; the CAD has it black and 5.5 longer | P2 |
| terminal strip of the lift motor | lies across the motor, not along it: the CAD pieces are left out, `cables.py` draws it with its plugs | P1 |
| claw with a sleeve at the foot of the mast | left out: the flat cable to the lift motor runs there | P1, P3 |
| screws of the base plate | `HBWScrew1` to `HBWScrew5` | P1 and P3, +-3; 4 and 5: photos 3 and 4, +-1 |
| belt of the conveyor | two rubber cords, `HBWConveyorCableLeft` and `...Right`, over red wheels and a dull black drum, 33 across and 22.3 wide, with seven grooves | P2 (grooves +-0.5), web stills |
| ends of the conveyor | a red plate lies across the bricks beside the wheels, `HBWConveyorEndPlateFront` and `...Back`: x to -108.8, y -200.8 to -185.8 and -140.8 to -125.8, top z 177.8 | P1 and P3, +-1 |
| lamp at the outer end | 2 higher than in the CAD | P3: the beam before it hides its light |
| environment sensor | x -238.8 to -193.8, front face y -261, top z 160.6 | P1, cut at the height of the CAD, +-1.2 |
| front strut | y -126 to -111, 30 further to the front than in the CAD | P1 with P3, +-2.2 |
| back strut | place of the CAD, girders turned, open to the front | P1, P3 |
| strut along the aisle | x -59 to -44, y -126 to 114, z 85.6 to 100.6, on top of the two others; open to the top | P1 with P3, +-2 |

Photos 1 and 2 show the crane at the same place, against its switches. With the zeros of `joints.py` this place reads
travel -4 +-1, lift 8 +-1, and the fork stands 36 behind its place in the CAD. The mast of ours leans about 1 degree to
the back; the model does not.

## Cylinder rods

`stations/cylinders.py` takes the rods out of the barrels (`cylinder_pistons.md`). Origins of the nodes, mm:

| node | origin | stroke direction | free stroke |
|---|---|---|---|
| `SLDPistonWhiteRod`, `SLDPistonRedRod`, `SLDPistonBlueRod` | (395, -156 / -216 / -276, 123.1) | -X (across the belt) | plate at x 358, 24 mm to the edge of the chute at x 334; the cap of the guide axle (x 427) stops at its bearing (x 399) after 28 mm |
| `FeederPistonRod` | (243, 184, 143.1) | -Y at turntable 0 | plate at y 151, edge of the turntable at y 120: about 31 mm |
| `MPOOvenDoorRod` | (-6, 167, 131), both rods in one node | +Z (lifts the door) | not measured |

## Multi-processing station (MPO)

Drawn by `stations/mpo.py`. The mechanics are those of the CAD. The adapter boards took the place of the 9 V
controllers, so on our factory some parts stand elsewhere:

| part | place on ours | source |
|---|---|---|
| compressor | x 61.2 .. 91.2, y 288.6 .. 354, turned half round, nipple to the oven | photo 2: back end x 60 +-3, y 352 +-3, top 105 +-2; plate pitch 15 mm |
| saw tower | post x 271.2 .. 286.2, red plate x 241.2 .. 271.2, y 264 .. 294: the CAD mirrored in x 241.2 | photos 1 and 3: plate x 240 .. 270, y 262 .. 293, post up to x 284; +-2 |
| motor, gear box and saw | 17.5 mm to +X of the CAD, spindle at (249.1, 249.5); the motor half a turn about its shaft, its flat side to the oven | photos 1 and 3 and the video: saw +15, block +17, motor +19; +-2 |
| turntable | looks straight to the front at rest; the CAD draws it 6.3 degrees further clockwise. A silver disc, 14.4 across, in the middle of its platform | photos 1 and 3: front left corner (224.4, 126.9), 0.2 from the model |
| chute over the belt | 7.5 higher, 2 further to the front, 1.2 to +X; a red brick more below its feet (`MPOChuteFoot`), and a red wall between the plates and the slanted roof (`MPOChuteWall`), behind which the puck slides through | photos 1 and 3, both ends, +-1; the wall: photo 3 |
| clamp of the crane on its rail | a sleeve of 7.5 between two red ears, no bush beside it | photo 3 |
| lamp across the belt | 2.6 to +X, 1.2 to the back | photos 1 and 3, +-0.7 |
| block and clip of the ejector valve | a quarter turn round, block at x 286.2 .. 301.2, y 294 .. 309 | photos 1 and 3: clip at (307.3, 300.7, 98), 2 mm from the model |
| mast of the crane | leans 2.9 degrees to the back, pivot at z 130 | photos 1 and 3: 7.5 mm at z 277, 2.3 mm at z 187; photo 2 agrees |
| ribbon clamp on the compressor | two red bars on two posts, x 66 .. 81, the ribbon passes at z 129.8 | photo 2: top 132 +-2; web still austro-tec |
| sign on the oven beam | `MPOOvenSign`: a white sticker 56.8 x 13.1 with round corners, x 17.4 .. 74.2, z 169.8 .. 182.9, print 53.6 wide; the plate of the CAD is 60 x 15 | photo 1, +-0.4 |
| racks | teeth of module 0.5 instead of 2.4 mm pitch | photo 3: pitch 1.57 mm; web still DAqP 1:04: 1.54 |

The dark grey of the CAD is black on ours, the hose adapters are white. Of the parts without a node, one red angle
block at the motor of the turntable now belongs to `MPOFeederStructure`. The others are holders of the 9 V controllers.

Not settled: the exact place of the saw motor in its groove (+-2 mm); the wire that hangs from the crane (cables).

## Camera station (SSC)

`stations/ssc.py` has the colours, `stations/camera_station.py` the joints and what the CAD lacks. Points of cables and
wires were triangulated in photos 1, 2 and 3 (+-3 mm). There the camera stands at pan 35, tilt -18 (+-3, fitted to its
corners), not in its home pose:

| part | value |
|---|---|
| USB cable | 4 mm, from the back of the camera in an arc (top z 356) to the ferrite; it crosses the tilt joint, so it has `flex_points` like a hose |
| ferrite | 14 mm across, 25 mm long, with two slots across its shell, behind the holder on the tilt motor (photos 1 and 3) |
| bridge | black and red bricks behind the two posts, z 304 .. 319; the round bricks that the CAD puts on top of the posts are its corners (web still austro-tec; height from photos 1 and 3) |
| grey cylinder on the motor leads | 14 mm across, 24 mm long; the end of its cable tie stands off to the back, with the lock |
| strip on the side of the tilt motor | two black blocks, z 262.5 .. 293.5; four plugs in front and four behind, green, red, green, red from the top, z 290, 280, 275, 265 |
| plugs of the motors and the tilt switch | green, blue and red low on the front of both motors; red over green in the switch |
| leads | thirteen that turn with `pan`: from the grey cylinder to motor and strip (`m2_lead_*`) |
| plugs of the lamps | red behind green, on the side away from the warehouse; silver holes on the other side (photo 2) |
| leads of the lamps, `lamp_lead_*` | six in a bundle past the plugs and down in front of them to the front lamp; two are white and seen from afar (photos 1 and 3, gaps up to 2.5); two more go from the plugs of the front lamp in a loop back to the bundle |
| red loop under the lens | lead of the end switch of the tilt axis |
| lamps | clear caps with a small bulb inside; green lit, amber and red dark. What one sees of the green light lies as flat ellipses on the faces of the cap, from the dim edge to the burnt out middle: `MPOLEDGreen_glow_*` and `_core` |
| dark lamps | their bulb shows through, the top has five ribs, the edges catch the light (photo 2): `MPOLEDOrange_*`, `MPOLEDRed_*` |
| red front lamp, "online" | dark in the part, with ribs and edges as the others. The page lights it: it works out for each pixel how close the view passes by the bulb (`GLOW_FRAGMENT` in `surface.js`), and switches on all colours that begin with `lamp_online` |
| front of the tray motor | glows red, because it stands 13 mm before the red front lamp: a dome of 6.3 in a round recess of 7.8, with a hot spot (`MPOMotorFront_*`; photos 1 and 3, +-0.7) |
| "24V" | on the holders of both red lamps, 3.4 high (`MPOLEDRed_24v`, `MPOLEDRedFront_24v`) |
| lens of the camera | dull black tube, dark glass with one ring (photo 3) |

`pan`, `tilt` and `optical_centre` stand where the CAD puts them; the frames of the real camera confirm them.

The CAD has a bearing, a pin and a brick where our strip of plugs is; they are left out. Where the leads to the back plugs of the
strip end is an estimate (press picture of 2020).

## Gripper robot, sorting line and delivery station

`stations/vgr.py`, `sld.py` and `dps.py` say what differs from the CAD. Positions in mm. The dark grey (`666666`) of the
CAD is black on all three. In the overlays on photos 1 and 3 the edges of the bricks lie about 1 to 2 pixels from the
model, except for:

| part | ours | source |
|---|---|---|
| VGR: pose at rest | against the CAD: arm 47 higher and 5 (+-1) further out, tower turned by 2.9 degrees; all three joints read 0 there | fit on photos 1 to 3 and camera frames (`vgr_detail.md`) |
| VGR: direction of the arm | the CAD draws it 1.67 degrees off the axis of the factory; it moves along itself, so the node `vgr_extend` is turned | aluminium profiles of the CAD |
| VGR: sleeves of the worms, shafts of the pinions | red; black | photos 1 to 3 |
| VGR: red plate on the front end of the arm | not there | photos 1 to 3 |
| VGR: turntable, guide rods of the arm, bar across the gripper | black, both halves; dark steel; black | photos 1 to 3 |
| VGR: carriage on the worm of the arm (plate, nut, bricks) | 12.4 further back than in the CAD, so that it touches the limit switch at rest | photo 2, +-0.7 |
| VGR: limit switches | that of the arm 3.4 to +X and 2.9 back with its plate and brick, that of the lift 6 to +X | photos 1, 2 and 3, +-0.7 |
| VGR: clips on the arm motor | 5 and 9 further back | photos 1 and 2, +-1 |
| VGR: front left clip on the plate | one hole (15) further back, so that the screw before it is free | photos 1, 3 and 4 |
| VGR: ends of the worms | the thread goes on to the sleeve; the CAD draws the clamping pieces there as discs | photo 2 |
| VGR: more than in the CAD | a black strut 84 long on top of the arm, the red strip of the block at its front end, a third black brick in the head of the tower | photos 1, 2 and 3 |
| VGR: front of the gripper; sleeves on its head | one smooth face; a pale ring round a round hole | photo 3 |
| VGR: profiles of the tower | end 2.4 below the head | photo 2 |
| VGR: brick and red plate at the front of the turntable, left | a quarter turn round | photo 3 |
| VGR: terminal strips, plugs, wiring, a block at the front of the arm | drawn by `detail_vgr.py` (`vgr_detail.md`) | camera frames, photos |
| SLD: light barriers across the belt | lamp on the +X side, sensor on the -X side: both turned by 180 degrees about the middle of the belt | photos 1 and 3 |
| VGR: shaft of the motor that lifts the arm | silver, ends 0.6 above its gear; the CAD has 2 | photos 1 and 3 |
| SLD: lamps across the belt | that at the entry 2.2 to +X and 1.2 back, the second 2.8 to -X | photos 1 and 3, +-0.7 |
| SLD: compressor | 8.7 further back, 4 to +X, 1.5 lower; its nipple keeps its front end, where the hose begins | three corners in photos 1 and 3, +-1.5 |
| SLD: tunnel over the colour sensor | one plate on the left side instead of 15, five on the right; the lid is smooth beside its raised strip, dull elsewhere, and cut back in the middle of its front edge (`SLDTunnel*`) | photos 1 and 3 show no other seam; the right side is seen in photo 5 only |
| SLD, MPO: red plates before the lamps of the two light barriers | closed; the CAD has a square hole in them (`SLDLampPlate`, `MPOLampPlate`) | photo 5 |
| MPO: clip on the motor of the feeder | left out; `cables.py` draws one along the ribbon | photo 5 |
| SLD: floors of the bins | white, red, blue like the workpieces; in the CAD all red | photos 1 and 3 |
| SLD: divider before the last bin | ends with a red plate 15 x 15 like the two others, `SLDFrontDividerPlate` | photos 1 and 3 |
| SLD: elbows of the two T-pieces | point to each other, front and back; in the CAD both point up | photo 3: the hose between them runs straight at z 105 |
| SLD: front left foot of the belt | two black bricks 15 x 15 x 5 on top, one behind the other (x 314.5 .. 329.5, y -321 .. -316 and -312 .. -307, z 116 .. 131), a red pin with a hole in the second; their ends are pale, with a round hole and two ring shaped pits (`SLDFrontBlockEnd*`); no red plate behind them; the black brick below the foot has its groove upright | photo 3, +-1 |
| SLD: red bricks at the top of both front feet | a quarter turn round, the groove of their side to the front | photo 3 |
| SLD: guide axle of an ejector | moves with the rod, its end cap too; the cap stops after 28, which is the range of `sld_eject_*`. In front it ends in a pin 3 across, not in the thick snap end of the CAD | CAD; photo 3 |
| DPS: row of blocks below the output bay | ends at x 226 with a red plate; the red foot and the bar above it stand 15 further to -X | photo 3, +-1 |
| DPS: window over the colour sensor | the two plates carry the bent gold mirrors of `dps_detail.md`; their edges are dull and brownish | photos 1 and 3 |
| DPS: bricks at both ends of that bay, on the side of the input | stand upright, the end without a peg on top | photos 1 and 3 |
| DPS: bricks beside the TXT | two more upright bricks at (3.6, -336) and (3.6, -291), top at z 85.6, each with a red pin (`dps_detail.md`) in the groove towards the TXT | corners in photos 1 and 3, gaps up to 0.4 |
| DPS: red strips along the front edge of the plate; front of the input bay | 3.5 and 2 further to -X in their grooves | photos 1 and 3, +-0.7 |
| DPS: outer bricks on both sides of the input bay | no groove on top (`DPSInputBay_grooves`) | photos 1 and 3 |
| DPS: NFC reader | all red, its front closed but for two slots 5 x 0.7 (`DPSReaderFront`, `DPSReaderSlots`) | photo 3, +-0.5 |

## Head of the gripper tower

At rest the arm presses the plunger of `VGRMiniSwitchVertical`. The body of the switch would stop it 0.3 mm higher. The
plunger does not move in the model, so the arm covers it at the top. The arm cuts into the column profiles and the worm
at every height; that is how the CAD draws the guides.

## What is simplified or uncertain

- The CAD colours are codes, not measured colours; the kind of part behind a grey was read off renders.
- Much of the `#cccccc` geometry sits inside valves and is never seen.
- Lamp states are those of the photos, not of a running factory.

## Open points

- Head of the last post of the warehouse rack, with its sign: photo 3 shows it 3.5 mm further to +X than the model, photo 1 2.2 mm
  and 2.3 mm higher, photo 2 2 to 3 mm lower. No single move fits all three, so it stands as in the CAD. The base of the rack fits.

- Oven window: photos 01 and 04 show none (opaque red front panel, open bay below), so nothing is drawn.

- The white streaks on the clear barrels are mirror pictures of a lamp. Traced back from photos 1 and 3 to a ceiling at 1.59 m,
  it covers at least x 1.05 to 1.9 and y 0.4 to 0.9 m. Where the renderer has no lamp there, the streaks are short or missing.

- About 1.6 million triangles; hidden valve internals could be removed.
