# Stations: HBW, VGR, DPS, MPO, SLD, SSC, ENV and the plate links

The mechanics of the five stations, the camera station and the environment
sensor. They come from fischertechnik's CAD of the 9 V factory, because no CAD
of the 24 V factory is public; the mechanics are the same as far as our photos
show.

| | |
|---|---|
| Drawn by | `assets/factory_24v/stations.py` |
| Part file | `factory_models/factory_24v/parts/<node>.glb`, one per node below |
| Nodes | `HBW`, `VGR`, `DPS`, `MPO`, `SLD`, `SSC` (with `pan`, `tilt`, `optical_centre`), `ENV`, `PLATE_LINKS` |

Source file: `factory_models/sources/base/imt_atlantique/training_factory_industry_simplified.glb`
(the 9 V CAD as glTF by IMT Atlantique). `assets/factory_24v/camera_station.py` gives the camera
station of that file its joints and the extras of our station (`docs/camera/model.md`).

## Dimensions and sources

| item | value | source |
|---|---|---|
| geometry and positions of all stations | as in the CAD | 9 V CAD |
| CAD materials | 55 flat colour codes, all marked as metal | 9 V CAD |
| plastic red, black, white, yellow | `ft_red`, `ft_black`, `ft_white`, `ft_yellow` of `kit.PALETTE` | photos 01-05 |
| fischertechnik red | about RAL 3020 | fischertechnik |
| motors | black cylinder in a red housing | photos 02, 04 |
| compressors | `compressor` (dark blue) instead of the CAD light blue | photo 05 |
| lit lamps | white LEDs of the light barriers; green lamp and red front lamp of the camera station | photos 01, 02, 04 |
| signs | white plate, black text | photos 01, 03, 04 |
| environment sensor housing | muted mid green (`sensor_green`, #5a9a3a), yellow photoresistor block on top | photo 03 (#406929 in shade) |

Material mapping (`CAD_MATERIALS` and `BY_PART` in `stations.py`), by CAD colour:

- `#3f3f3f`, `#000000`: black plastic. `#fe0000`, `#bf0000`: red plastic.
- `#999999`, `#808080`: slotted aluminium profiles (`aluminium_profile`); `#999999` on motors and gear boxes: black motor body.
- `#666666`: small dark grey parts; on mini motors: black.
- `#cccccc`, `#bfbfbf`, `#cad1ee`, `#a49e96`, `#00fefe`: steel (axles, rods, couplings).
- `#fefefe`: white plastic; lens of a light barrier: lit white LED.
- `#fdddc1`, and `#fefefe` on compressor circuits and the MPO turntable: barrels of the pneumatic cylinders (SLD ejectors, MPO pusher, the two VGR foot cylinders, oven door), clear plastic: transmission 0.95, IOR 1.1 so the thin tube does not smear the piston behind it. Piston rods (`#666666` on `*Piston`): black.
- Materials that already carry a palette name (the camera station file) are kept; a copy `NAME.001` made by the importer is folded back onto `NAME`.
- `#0099fe`, `#3266cc`: compressor blue. `#0000fe`, `#0000bf`: valve coils, `ft_blue`.
- `#feed19`, `#fefe00`: yellow. `#329932`, `#00fe00`: green. `#e87006`, `#fe7e00`: orange cable.

Every material uses only inputs that glTF knows: base colour, metallic,
roughness, emission, transmission and IOR. Checked by re-importing the exported
`hbw.glb`, `mpo.glb`, `sld.glb` and `ssc.glb`: transmission 0.85 and the emission
of the LEDs and lamps come back unchanged. No station mesh reaches below
Z = 63.09 mm (the base plates on the tray). A CAD material without a mapping
stops the build.

## Removed as 9 V only

- `Console`: the 9 V TXT controller beside the delivery station (ours is a TXT 4.0, node `TXT`).
- `FactoryBasePlate`: the 9 V base plate (ours is the larger tray, node `BASE`).
- `HBWRouter`: the 9 V router at x -208..-151, y 185..203, z 88..145 mm (ours is node `ROUTER`).

Kept on purpose: `DPSBTSmartController` is, despite its name, the red NFC
reader housing of the delivery station, which our factory has (photo 03).
`HBWSensorPole` (node `ENV`) is the environment sensor in front of the warehouse
conveyor, also in photo 03.

## Cylinder rods

In the CAD, rod and push plate are one mesh with the barrel holder. `split_rods()` cuts each moving rod
into its own node, a sibling of the CAD node, before `joints.apply()` runs. Origin: on the cylinder
axis at the front end of the barrel; axes as the CAD node. Measured in the factory frame, mm:

| node | cut from | origin | stroke direction | free stroke |
|---|---|---|---|---|
| `SLDPistonWhiteRod`, `SLDPistonRedRod`, `SLDPistonBlueRod` | `SLDPistonWhite`, `...Red`, `...Blue` | (395, -156 / -216 / -276, 123.1) | -X (across the belt) | rest pose is retracted (plate at x 358); 24 mm to the chute edge at x 334; the rod guide (x 361..432) allows at most 37 mm |
| `FeederPistonRod` | `FeederPiston` (turns with `MPOFeederRotor`) | (243, 184, 143.1) | -Y in the turntable pose of the CAD | plate at y 151, turntable edge at y 120: about 31 mm |
| `MPOOvenDoorRod` | `MPOOvenDoorCompressorCircuit` | (-6, 167, 131), both rod tips in one node | +Z (lifts the door) | the CAD shows only the 6 mm tips above the caps; stroke not measurable, the rods are hidden in the barrels |

The return spring of the pusher stays with `FeederPiston`, the rear guide caps of the SLD rods with `SLDPiston*`.

## Head of the gripper tower (VGR)

The CAD head already has the layout of the 24 V tower, so `stations.py` moves nothing there. Heights are mm
in the factory frame. Checked against the official picture of the 24 V gripper robot and photo 05:

| part | CAD, z | pictures |
|---|---|---|
| frame of the head | 335.6..350.6 | reference for the other rows |
| gears | on top of the frame | on top of the frame |
| `VGREncoderMotorVertical` | x 105.7..138.8, top at the frame top | outside the columns, top at the frame top |
| `VGRMiniSwitchVertical` | body 315.6..330.6, plunger down to 312.6, below a 5 mm red plate | the same stack: red plate, switch body, red plunger |

The arm meets the head only at the switch. In the CAD pose the profile top of `VGRVerticalArm` is at z 268.3.
It touches the plunger when it is 44.3 mm higher and the switch body when it is 47.3 mm higher. Photo 05 shows
the arm about 48 mm (+-1.5) higher than the CAD, so it rests with the plunger pressed. The head allows a CAD
pose (`cad` of `vgr_lift` in `joints.py`) of 47.3 mm at most; with 49 the arm cuts 1.7 mm into the switch body
and the red block beside it at the top. The plunger does not move in the model, so the arm covers it at the
top. Gears and motor are never touched: only the box of the arm with its sign overlaps theirs. Do not move the
switch up to make room: the red plate is there.
The arm cuts into the column profiles and the worm at every height; that is how the CAD draws the guides.

## What is simplified or uncertain

- The CAD colours are codes, not measured colours; the kind of part behind a grey was read off renders.
- Much of the `#cccccc` geometry sits inside valves and is never seen.
- Lamp states are those of the photos, not of a running factory.

## Open points

- Pistons inside the barrels are drawn by `parts/detail_mpo_sld.py` (`cylinder_pistons.md`).
- Oven window: photos 01 and 04 show none (opaque red front panel, open bay below), so nothing is drawn.

- Red under the studio lights: flat tops show pinkish highlights where the photos show a deeper red; `ft_red` (shared) could take a higher roughness (about 0.4).

- Signs: our signs have a yellow frame around the white plate; the CAD plate is one piece.
- Sign text: the CAD says "Vakuum Gripper Robot", ours "Vacuum Gripper Robot".
- About 2.9 million triangles; hidden valve internals could be removed.
