# VALVES_24V: the solenoid valves

Eight 3/2-way solenoid valves 24 V (art. 77622): 1 on the gripper robot, 4 on the multi-processing station, 3 on the
sorting line.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/valves.py` |
| Part file | `factory_models/factory_24v/parts/valves_24v.glb` |
| Nodes | `VALVES_24V`; one group per valve: `valve_vgr`, `valve_mpo_door`, `valve_mpo_lower`, `valve_mpo_vacuum`, `valve_mpo_ejector`, `valve_sld_white`, `valve_sld_red`, `valve_sld_blue`; `valve_mpo_ejector_plate` |

The CAD has the 9 V valve, which is bigger and has its nipples elsewhere. `stations/nodes.json` leaves it out (`ventil*`, node
null), and its two white hose adapters (35328) with it. Only the place of its holder comes from the CAD.

## Dimensions and sources

Along the coil, z counts from the top plate (the plate with the first nipple).

| item | value | source |
|---|---|---|
| position | middle of the top plate, given to `_valve()` in `parts/pneumatics.py` | CAD; the valve of the gripper: photo 3, +-0.7 |
| ejector valve | behind the post of the saw tower, a quarter turn from the CAD, 3.75 mm red plate between block and valve | hose clip triangulated in photos 1 and 3 (2 mm from the model); web still DAqP 1:04 |
| body | 17.5 x 21.4 x 18 mm; with stubs 30 x 36 x 20 | photo 3: label side 17 x 21.3, +-0.7; web still DAqP 1:04: top plate 17.5 x 18; data sheet |
| frame | one steel strip: top, label side, bottom; 1.0 mm; a bent tab on each side | photo 3, web still sM57 0:45; thickness is an estimate |
| label | FISCHERTECHNIK / ITS-V029 / 24VDC, white, along the coil, 1.2 to 2 mm of steel round it | web still sM57 0:45, photo 3 |
| first nipple | cone 7.6 to 4 mm across, adapter from 7.0 to 13.8 above the top plate | photo 3, +-0.7; web still sM57 0:45 |
| second nipple | axis 1.8 below the top plate; adapter from 16.0 to 23.4 beside the axis of the coil | photo 3, +-0.7; web still sM57 0:45 |
| hose adapter | barrel 6 mm across, whiter than the white bricks | photo 3 and web still |
| coil, end of the coil former with its lugs | radius 7.4; cream, 2.4 mm thick behind the bottom plate | photo 3, estimate |

## What is simplified or uncertain

- The wires of the coil belong to the cables.
- The blue print on the side of some coils (web still XkQF 4:41) is not drawn; no photo of ours shows it.
