# VALVES_24V: the solenoid valves

Eight 3/2-way solenoid valves 24 V (art. 77622): 1 on the gripper robot, 4 on the multi-processing station, 3 on the
sorting line.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/valves.py` |
| Part file | `factory_models/factory_24v/parts/valves_24v.glb` |
| Nodes | `VALVES_24V`; one group per valve: `valve_vgr`, `valve_mpo_door`, `valve_mpo_lower`, `valve_mpo_vacuum`, `valve_mpo_ejector`, `valve_sld_white`, `valve_sld_red`, `valve_sld_blue`; `valve_mpo_ejector_plate` |

The CAD has the 9 V valve. `stations/nodes.json` leaves it out (`ventil*`, node null). The white hose adapters (35328)
are the same on ours and come from the CAD with the stations.

## Dimensions and sources

| item | value | source |
|---|---|---|
| position | from the two nipples of the valve, the `*_VALVE_*` ports of `parts/pneumatics.py` | CAD; photo 3 and frame 17 confirm the valve of the gripper to 5 mm |
| ejector valve | behind the post of the saw tower, a quarter turn from the CAD, 3.75 mm red plate between block and valve | hose clip triangulated in photos 1 and 3 (2 mm from the model); web still DAqP 1:04 |
| body | 24.5 x 26.5 x 18 mm; with stubs 36 x 30 x 20 | CAD; data sheet; DAqP 1:04 gives a top plate of 17.5 x 18 |
| frame | one steel strip: top, label side, bottom; 1.2 mm | photo 3, web still sM57 0:45; thickness is an estimate |
| label | FISCHERTECHNIK / ITS-V029 / 24VDC, white, along the coil | web still sM57 0:45 |
| coil, bobbin, white head | radius 7.5, flanges 8.6, head 14 mm | photo 3 and web stills, estimate |

## What is simplified or uncertain

- The wires of the coil belong to the cables.
- The blue print on the side of some coils (web still XkQF 4:41) is not drawn; no photo of ours shows it.
