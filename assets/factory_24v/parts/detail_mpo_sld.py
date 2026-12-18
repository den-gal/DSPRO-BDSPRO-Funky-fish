"""CYLINDER_PISTONS: the red pistons inside the clear pneumatic cylinders, which the 9 V CAD lacks.

Photos 03 and 05 show a red piston and the black piston rod through the
clear barrels of the three sorting line ejectors and of the pusher on the
multi-processing turntable. The CAD has the barrels (stations.py makes them
clear) but nothing inside, so they look empty.

Each piston hangs on the rod node that stations.split_rods() cut out of the
CAD (<CADNode>Rod), so it moves with the ejector joints. Those nodes have
their origin on the cylinder axis at the front end of the barrel and the
axes of the factory; the numbers below are in that frame, mm. In a build
without the CAD (--no-cad) the pistons hang on the group, at the same place.

The oven window the brief asked for is not drawn: photos 01 and 04 show the
oven front as an opaque red panel with the sign and an open bay below it,
no pane and no lit lamp.
"""

import bpy
from mathutils import Vector

import kit

# Rod node -> (where its origin is in the factory frame, unit vector from the barrel front to its rear end,
# where the back face of the push plate is, mm from the origin against that vector). Measured on the CAD:
# SLD barrels x 395..439 on the axis (y, 123.1), push plates end at x 381; the pusher barrel y 184..230 on
# x 243, z 143.1, its push plate ends at y 166.
CYLINDERS: dict[str, tuple[tuple[float, float, float], tuple[float, float, float], float]] = {
    "SLDPistonWhiteRod": ((395.0, -156.0, 123.1), (1.0, 0.0, 0.0), 14.0),
    "SLDPistonRedRod": ((395.0, -216.0, 123.1), (1.0, 0.0, 0.0), 14.0),
    "SLDPistonBlueRod": ((395.0, -276.0, 123.1), (1.0, 0.0, 0.0), 14.0),
    "FeederPistonRod": ((243.0, 184.0, 143.1), (0.0, 1.0, 0.0), 18.0),
}
# Retracted, a spring-return piston sits at the rear of the barrel (photo 05: near the hose end). The barrels
# are 44 to 46 mm long and the ft cylinders have a 30 mm stroke (ft:pedia 2012-2, 2026-1), which fits.
PISTON_CENTRE = 30.0
PISTON_LENGTH = 4.0
# The barrel of the CAD is 15 mm across with a wall of about 1.5 mm: estimate.
PISTON_RADIUS = 5.8
ROD_RADIUS = 2.0


def piston(name: str, parent: bpy.types.Object, along: Vector, plate_back: float) -> None:
    """A red disc and the black rod from the push plate to it, in a frame with its origin at the barrel front."""
    kit.cylinder(
        f"{name}_piston",
        parent,
        tuple(along * (PISTON_CENTRE - PISTON_LENGTH / 2)),
        tuple(along * (PISTON_CENTRE + PISTON_LENGTH / 2)),
        PISTON_RADIUS,
        "ft_red",
        segments=20,
    )
    kit.cylinder(
        f"{name}_rod",
        parent,
        tuple(along * -plate_back),
        tuple(along * (PISTON_CENTRE - PISTON_LENGTH / 2)),
        ROD_RADIUS,
        "ft_black",
        segments=10,
    )


def build(factory: bpy.types.Object) -> None:
    pistons = kit.group(
        "CYLINDER_PISTONS",
        factory,
        "pistons seen through the clear barrels in photos 03 and 05; barrel, axis and push plate measured on the "
        "9 V CAD; piston size estimated, rest position from photo 05, 30 mm stroke from ft:pedia",
    )
    for rod_name, (origin, rear, plate_back) in CYLINDERS.items():
        rod = bpy.data.objects.get(rod_name)
        if rod is None:
            parent = kit.group(rod_name + "_place", pistons, kit.FROM_CAD, origin)
        else:
            parent = rod
        piston(rod_name.removesuffix("Rod"), parent, Vector(rear), plate_back)
