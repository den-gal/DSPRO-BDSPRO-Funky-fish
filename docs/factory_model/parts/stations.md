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
| compressors | `compressor` (dark blue) instead of the CAD light blue | photo 05 |
| lit lamps | green lamp and red front lamp of the camera station | photos 01, 02, 04 |
| environment sensor housing | muted mid green (`sensor_green`, #5a9a3a), yellow photoresistor block on top | photo 03 (#406929 in shade) |

Material mapping: `COLOURS` in `stations/cad.py` by the colour code of the CAD, `BY_ARTICLE` where the article says
more, and `paint` of a station module where one station differs. The dark grey of the CAD (`666666`) is black everywhere.
Clear cylinder barrels have an index of refraction of 1.1, so that the thin tube does not smear the piston behind it.

Every material uses only inputs that glTF knows: base colour, metallic,
roughness, emission, transmission and IOR. Checked by re-importing the exported
`hbw.glb`, `mpo.glb`, `sld.glb` and `ssc.glb`: transmission and the emission
of the LEDs and lamps come back unchanged. No station mesh reaches below
Z = 63.09 mm (the base plates on the tray). A CAD material without a mapping
stops the build.

## Left out: only the 9 V factory has it

`node` is `null` in `stations/nodes.json`:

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
| belt of the conveyor | two rubber cords, `HBWConveyorCableLeft` and `...Right`, over red wheels and a black drum | P2, web stills |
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
| motor, gear box and saw | 17.5 mm to +X of the CAD, spindle at (249.1, 249.5) | photos 1 and 3 and the video: saw +15, block +17, motor +19; +-2 |
| block and clip of the ejector valve | a quarter turn round, block at x 286.2 .. 301.2, y 294 .. 309 | photos 1 and 3: clip at (307.3, 300.7, 98), 2 mm from the model |
| mast of the crane | leans 2.9 degrees to the back, pivot at z 130 | photos 1 and 3: 7.5 mm at z 277, 2.3 mm at z 187; photo 2 agrees |
| ribbon clamp on the compressor | two red bars on two posts, x 66 .. 81, the ribbon passes at z 129.8 | photo 2: top 132 +-2; web still austro-tec |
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
| ferrite | 12.4 mm across, 34 mm long, behind the holder on the tilt motor |
| bridge | black and red bricks behind the two posts, z 304 .. 319; the round bricks that the CAD puts on top of the posts are its corners (web still austro-tec; height from photos 1 and 3) |
| grey cylinder on the motor leads | 14 mm across, 24 mm long |
| strip on the side of the tilt motor | two black blocks, z 262.5 .. 293.5; four plugs in front and four behind, green, red, green, red from the top, z 290, 280, 275, 265 |
| plugs of the motors and the tilt switch | green, blue and red low on the front of both motors; red over green in the switch |
| leads | eleven that turn with `pan`: from the grey cylinder to motor and strip (`m2_lead_*`) |
| plugs of the lamps | red behind green, on the side away from the warehouse |
| red loop under the lens | lead of the end switch of the tilt axis |
| lamps | clear caps with a small bulb inside; green lit, amber and red dark, red front lamp lit |

`pan`, `tilt` and `optical_centre` stand where the CAD puts them; the frames of the real camera confirm them.

The CAD has a bearing, a pin and a brick where our strip of plugs is; they are left out. Where the leads to the back plugs of the
strip end is an estimate (press picture of 2020). The leads of the lamps do not turn; they belong to the cables.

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
| VGR: terminal strips, plugs, wiring, a block at the front of the arm | drawn by `detail_vgr.py` (`vgr_detail.md`) | camera frames, photos |
| SLD: light barriers across the belt | lamp on the +X side, sensor on the -X side: both turned by 180 degrees about the middle of the belt | photos 1 and 3 |
| SLD: lamps of these barriers | light 4 across in a mirror 7 across, on the side of the housing that faces the belt | photos 1 and 3 |
| SLD: elbows of the two T-pieces | point to each other, front and back; in the CAD both point up | photo 3: the hose between them runs straight at z 105 |
| SLD: front left foot of the belt | half a black block on top (x 315 .. 330, y -321 .. -314, z 116 .. 131), no red plate behind it | photo 3, +-1 |
| SLD: guide axle of an ejector | moves with the rod, its end cap too; the cap stops after 28, which is the range of `sld_eject_*` | CAD |
| DPS: row of blocks below the output bay | ends at x 226 with a red plate; the red foot stands 15 further to -X | photo 3, +-1 |
| DPS: window over the colour sensor | mirrors in place of two red plates; the colour is an estimate | photos 1 and 3 |

## Head of the gripper tower

At rest the arm presses the plunger of `VGRMiniSwitchVertical`. The body of the switch would stop it 0.3 mm higher. The
plunger does not move in the model, so the arm covers it at the top. The arm cuts into the column profiles and the worm
at every height; that is how the CAD draws the guides.

## What is simplified or uncertain

- The CAD colours are codes, not measured colours; the kind of part behind a grey was read off renders.
- Much of the `#cccccc` geometry sits inside valves and is never seen.
- Lamp states are those of the photos, not of a running factory.

## Open points

- Oven window: photos 01 and 04 show none (opaque red front panel, open bay below), so nothing is drawn.

- Red under the studio lights: flat tops show pinkish highlights where the photos show a deeper red; `ft_red` (shared) could take a higher roughness (about 0.4).

- About 2.9 million triangles; hidden valve internals could be removed.
