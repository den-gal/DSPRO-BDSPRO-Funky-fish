# Pistons of the pneumatic cylinders

The cylinders have clear barrels. Inside, a black piston with a red seal, a red rod and its spring show in photos 1
and 3 (gripper of the oven, ejectors of the sorting line). The CAD draws all of this, but as one body with the barrel.

| | |
|---|---|
| Done by | `assets/factory_24v/stations/cylinders.py`, called once by `stations/__init__.py` |
| Part file | none of its own; the rods are in `sld.glb` and `mpo.glb` |

`rods_apart()` makes two parts of each cylinder that drives a joint: the barrel with its end caps stays at its station,
rod, piston and spring go to the node that moves:

| cylinder | node of the rod | joint |
|---|---|---|
| three ejectors of the sorting line | `SLDPistonWhiteRod`, `SLDPistonRedRod`, `SLDPistonBlueRod` | `sld_eject_*` |
| pusher on the turntable | `FeederPistonRod` | `mpo_eject` |
| the two cylinders of the oven door | `MPOOvenDoorRod` | `mpo_oven_door` |
| cylinder that lowers the cup of the oven crane | `MPOVerticalCrane` | `mpo_crane_lower` |

The guide axle above the rod of an ejector ends before its bearing in a pin 3 mm across (photo 3, `SLDPiston<colour>GuidePin`,
`stations/sld.py`); the CAD has a thick snap end there.

A piece belongs to the rod if it is red, or if it is a black disc as wide as the bore (13 mm) and shorter than 5 mm.
The CAD draws every rod in, which is how the photos show ours at rest.

The spring is a helix of 0.4 mm wire with 2.14 mm per turn, drawn by `stations/cad.py` in place of the one of the CAD, which
has up to 17 000 triangles. The barrel is fully clear, and the wall of its bore is turned to the
axis (`stations.md`).

## What is simplified or uncertain

- The return spring is drawn at rest length and does not shorten.
- The two vacuum cylinder pairs (gripper robot, oven) do not move: the model has no joint for them.
