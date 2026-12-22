"""SLD: the sorting line."""

import bpy

from stations.cad import Cad, Part

# The cylinder of each ejector and the place where its rod leaves the barrel, mm. Rod, clevis and push plate
# move with the joint; the rear cap of the rod guide starts at x = 427 and stays.
EJECTORS = {"SLDPistonWhite": -156.0, "SLDPistonRed": -216.0, "SLDPistonBlue": -276.0}
ROD_X, ROD_Z = 395.0, 123.1


def _node_of(part: Part) -> str | None:
    if part.node in EJECTORS and part.low.x < 420.0:
        return part.node + "Rod"
    return part.node


def build(factory: bpy.types.Object, cad: Cad) -> None:
    rods = {f"{name}Rod": (cad.nodes[name]["parent"], (ROD_X, y, ROD_Z)) for name, y in EJECTORS.items()}
    cad.station("SLD", factory, node_of=_node_of, new_nodes=rods)
