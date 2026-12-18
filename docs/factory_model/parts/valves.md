# VALVES_24V: the 24 V solenoid valves

Our factory has eight 3/2-way solenoid valves 24 V (art. 77622): 1 on the gripper robot, 4 on the multi-processing station, 3 on the sorting line.
Each one is a bent steel frame around a dark coil, with a white bobbin and white nipples (photos 03 and 05).
The 9 V CAD draws the valves as a grey block with a blue coil. The model cuts those out and draws the 24 V valve in their place.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/valves.py` |
| Part file | `factory_models/factory_24v/parts/valves_24v.glb` |
| Nodes | `VALVES_24V`; one group per valve: `valve_vgr`, `valve_mpo_door`, `valve_mpo_crane_1`, `valve_mpo_crane_2`, `valve_mpo_feeder`, `valve_sld_white`, `valve_sld_red`, `valve_sld_blue` |

## Dimensions and sources

| item | value | source |
|---|---|---|
| Position of each valve | set by its two nipple tips, the `*_VALVE_*` ports of `parts/pneumatics.py` (imported, not copied) | 9 V CAD, measured by the pneumatics part |
| Feeder valve side nipple | tip (325.2, 262.2, 89.4), points -Y; the CAD elbow on it stays | CAD `MPOFeederCompressorCircuit` |
| Outline | 24 x 18 mm frame; underside 18.7 mm below the side nipple axis; frame 27.5 mm high | outline of the 9 V valve in the CAD (`SLDCompressorCircuitWhite`), which matches photos 03 and 05 |
| Frame | steel strip, 1 mm; closed at the top, the bottom, the side away from the side nipple, and the back | fischertechnik 77622 drawing; thickness is an estimate |
| Coil | radius 7 mm, dark; white bobbin flanges with radius 8 mm | photo 05; sizes are an estimate |
| Nipples | white; radius 1.7 mm, 6 mm long, on a boss with radius 3 mm | photo 05; sizes are an estimate |
| Label | white plate on the back of the VGR valve | photos 03 and 05 |
| Frame colour | `valve_frame`, light satin silver | photo 05 |

## Removed from the CAD

`remove_cad_valves()` splits each named CAD mesh into loose pieces. It deletes a piece when the piece:

- lies completely inside the box of a valve body or a valve nipple (`CAD_VALVES`, measured with `loose_parts.py`), and
- has only the colours of a valve (steel, clear, blue, white).

Red holders, the black elbow of the feeder valve and the end of the VGR axle stay. In every node, each valve removes 6507 vertices.
The nodes are `VGRCompressorCircuit`, `MPOOvenDoorCompressorCircuit`, `MPOCraneCompressorCircuit` (2 valves), `MPOFeederCompressorCircuit` and `SLDCompressorCircuitWhite`, `Red` and `Blue`.
The group property `cad_valves_removed` lists the nodes and the vertices removed from each.
`docs/factory_model/AGENTS.md` says that only `stations.py` and `joints.py` change the CAD. This is a deliberate exception, asked for by the coordinator of the model. It is kept in this one function.
If the CAD is loaded but a valve is not found, the build stops with an error. Without the CAD (`--no-cad`), nothing is removed.

## What is simplified or uncertain

- The coil is drawn dark, as in photo 05. The coordinator described a copper coil; the photos do not show copper.
- The VGR valve lies on its side. Its CAD body fits only if the -X nipple (`VGR_VALVE_SIDE` in `pneumatics.py`) is the top nipple on the coil axis. It is drawn that way.
- The open front of the frame faces -Y on the SLD valves and +Z on the VGR valve. No photo shows the open front of the SLD valves.
- Type print on the label is not drawn.

## Open points

- The two pneumatic cylinders behind the VGR valve (the vacuum generator) stay. Photo 05 shows them at the back end of the VGR plate as clear cylinders, and factory components p3 describes them. The CAD draws them white; their colour belongs to `stations.py`.
