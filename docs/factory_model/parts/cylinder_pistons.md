# CYLINDER_PISTONS: pistons inside the clear pneumatic cylinders

The pneumatic cylinders of the sorting line ejectors and of the pusher on the
multi-processing turntable have clear barrels. Photos 03 and 05 show the red
piston and the black piston rod through them. The 9 V CAD has the barrels but
nothing inside, so the model adds a red disc and the rod.

| | |
|---|---|
| Drawn by | `assets/factory_24v/parts/detail_mpo_sld.py` |
| Part file | none with the CAD: the pistons hang on the rod nodes and go into `sld.glb` and `mpo.glb`; `parts/cylinder_pistons.glb` only in a build without the CAD |
| Nodes | `SLDPistonWhite_piston`, `SLDPistonWhite_rod`, the same for `Red` and `Blue`; `FeederPiston_piston`, `FeederPiston_rod` |

Each piston is a child of the rod node that `stations.split_rods()` cuts out of
the CAD (`SLDPistonWhiteRod`, `SLDPistonRedRod`, `SLDPistonBlueRod`,
`FeederPistonRod`, see `stations.md`). It moves with the ejector joints that
move those nodes. In a build without the CAD (`--no-cad`) the pistons hang on
the group `CYLINDER_PISTONS`, at the same place.

## Dimensions and sources

| item | value | source |
|---|---|---|
| barrel, SLD ejectors | x 395..439 on the axis (y -156 / -216 / -276, z 123.1) | 9 V CAD |
| barrel, MPO pusher | y 184..230 on the axis (x 243, z 143.1) | 9 V CAD |
| back face of the push plate | SLD x 381, pusher y 166 | 9 V CAD |
| stroke | 30 mm | ft:pedia 2012-2 and 2026-1 (`measurements/ft_parts.md`) |
| piston | red disc, diameter 11.6 mm, 4 mm long, centre 30 mm behind the barrel front | estimate; rest position at the rear (spring return), photo 05 |
| piston rod | black, diameter 4 mm, from the push plate to the piston | estimate, photos 03 and 05 |

## What is simplified or uncertain

- The piston size is an estimate: no ft source gives the barrel bore.
- Inside the barrels the CAD has its own return spring and end caps; they show through with the piston.
- The VGR foot cylinders (inside `VGRCompressorCircuit`) are clear too, but get no piston: their piston is not seen in the photos.

## Not drawn

- Oven window: photos 01 and 04 show the oven front as an opaque red panel with
  the station sign and an open bay below it, with no pane and no lit lamp. So
  nothing is drawn there.

## Open points

- None.
