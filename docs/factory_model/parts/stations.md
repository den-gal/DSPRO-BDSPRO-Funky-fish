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

Source files: `factory_models/imt_atlantique/training_factory_industry_simplified.glb`
(the 9 V CAD as glTF by IMT Atlantique) and `factory_models/camera_station/camera_station.glb`
(the camera station cut out of it with its joints by `assets/camera_station/from_cad.py`).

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
| environment sensor housing | lime green (`sensor_lime`) | photo 03 |

Material mapping (`CAD_MATERIALS` and `BY_PART` in `stations.py`), by CAD colour:

- `#3f3f3f`, `#000000`: black plastic. `#fe0000`, `#bf0000`: red plastic.
- `#999999`, `#808080`: slotted aluminium profiles (`aluminium_profile`); `#999999` on motors and gear boxes: black motor body.
- `#666666`: small dark grey parts; on mini motors: black.
- `#cccccc`, `#bfbfbf`, `#cad1ee`, `#a49e96`, `#00fefe`: steel (axles, rods, couplings).
- `#fefefe`: white plastic; lens of a light barrier: lit white LED.
- `#fdddc1`: barrels of the pneumatic cylinders: clear plastic with transmission.
- `#0099fe`, `#3266cc`: compressor blue. `#0000fe`, `#0000bf`: valve coils, `ft_blue`.
- `#feed19`, `#fefe00`: yellow. `#329932`, `#00fe00`: green. `#e87006`, `#fe7e00`: orange cable.

Every material uses only inputs that glTF knows: base colour, metallic,
roughness, emission, transmission and IOR. A CAD material without a mapping
stops the build.

## Removed as 9 V only

- `Console`: the 9 V TXT controller beside the delivery station (ours is a TXT 4.0, node `TXT`).
- `FactoryBasePlate`: the 9 V base plate (ours is the larger tray, node `BASE`).
- `HBWRouter`: the 9 V router at x -208..-151, y 185..203, z 88..145 mm (ours is node `ROUTER`).

Kept on purpose: `DPSBTSmartController` is, despite its name, the red NFC
reader housing of the delivery station, which our factory has (photo 03).
`HBWSensorPole` (node `ENV`) is the environment sensor in front of the warehouse
conveyor, also in photo 03.

## What is simplified or uncertain

- The CAD colours are codes, not measured colours; the kind of part behind a grey was read off renders.
- Much of the `#cccccc` geometry sits inside valves and is never seen.
- Lamp states are those of the photos, not of a running factory.

## Open points

- Signs: our signs have a yellow frame around the white plate; the CAD plate is one piece.
- Sign text: the CAD says "Vakuum Gripper Robot", ours "Vacuum Gripper Robot".
- Oven windows are not smoked glass in the CAD.
- About 2.9 million triangles; hidden valve internals could be removed.
