"""VALVES_24V: the eight 3/2-way solenoid valves 24 V (art. 77622).

VGR 1, MPO 4 (oven door, crane, vacuum, ejector), SLD 3. The CAD has the valve of the 9 V factory; stations/nodes.json
leaves it out. Its white hose adapters (35328) are the same on ours and stay with the stations.

A valve hangs on its two nipples, whose ports are in parts/pneumatics.py: the first on the axis of the coil, the
second square to it.
"""

import bpy
import kit
import layout
from kit import MM
from mathutils import Matrix, Vector
from parts import pneumatics as pn

# Frame of a valve: Z along the axis of the coil towards the first nipple, X towards the second one, the label on the
# side of -Y; origin on the axis, on the top plate. Data sheet: 36 x 30 x 20 with stubs. Without them the body of the CAD is
# 26.5 x 24.5 x 18, which the web still DAqP 1:04 confirms to 1 mm.
WIDTH, HEIGHT, DEPTH = 24.5, 26.5, 18.0
# From the top plate to the tip of the hose adapter on the first nipple, and to the axis of the second one (CAD).
ADAPTER_TIP, SECOND_AXIS = 12.9, 7.8
SHEET = 1.2  # estimate; the bent edges in the web still sM57 0:45 are about as thick as the wall of an adapter
STUB_RADIUS, STUB_LENGTH = 3.0, 6.0
COIL_RADIUS, FLANGE_RADIUS, FLANGE = 7.5, 8.6, 1.4  # estimate, photo 3 (valve of the gripper robot)
HEAD = 7.0  # half size of the white valve head round the second nipple; web still sM57 0:45
LABEL = ("FISCHERTECHNIK", "ITS-V029", "24VDC")  # web still sM57 0:45 and photo 3

# Red plate 15 x 30 between the ejector valve and the block that carries it (web still DAqP 1:04), on the side of the
# block that the CAD has at x 316.2.
_BLOCK_BACK = layout.MPO_VALVE_BLOCK(316.2, 294.0, 70.6)
EJECTOR_PLATE = (_BLOCK_BACK, (_BLOCK_BACK[0] + 15.0, _BLOCK_BACK[1] + layout.MPO_VALVE_PLATE - 0.05, 100.6))

VALVES: dict[str, tuple[pn.Port, pn.Port]] = {
    "valve_vgr": (pn.VGR_VALVE_TOP, pn.VGR_VALVE_SIDE),
    "valve_mpo_door": (pn.MPO_DOOR_VALVE_TOP, pn.MPO_DOOR_VALVE_SIDE),
    "valve_mpo_lower": (pn.MPO_LOWER_VALVE_TOP, pn.MPO_LOWER_VALVE_SIDE),
    "valve_mpo_vacuum": (pn.MPO_VACUUM_VALVE_TOP, pn.MPO_VACUUM_VALVE_SIDE),
    "valve_mpo_ejector": (pn.MPO_EJECTOR_VALVE_TOP, pn.MPO_EJECTOR_VALVE_SIDE),
    "valve_sld_white": (pn.SLD_VALVE_WHITE_TOP, pn.SLD_VALVE_WHITE_SIDE),
    "valve_sld_red": (pn.SLD_VALVE_RED_TOP, pn.SLD_VALVE_RED_SIDE),
    "valve_sld_blue": (pn.SLD_VALVE_BLUE_TOP, pn.SLD_VALVE_BLUE_SIDE),
}


def draw_valve(name: str, parent: bpy.types.Object, first: pn.Port, second: pn.Port) -> None:
    up, across = Vector(first.out), Vector(second.out)
    node = kit.group(name, parent, "art. 77622; placed by its nipples")
    top = Vector(first.tip) - ADAPTER_TIP * up
    node.matrix_basis = Matrix.Translation(top * MM) @ Matrix((across, up.cross(across), up)).transposed().to_4x4()
    x, y = WIDTH / 2, DEPTH / 2

    # One steel strip, bent three times: top, label side, bottom. The coil shows on the other three sides.
    kit.box(f"{name}_top", node, (-x, -y, -SHEET), (x, y, 0.0), "valve_frame", bevel=0.4)
    kit.box(f"{name}_back", node, (-x, -y, -HEIGHT), (x, SHEET - y, 0.0), "valve_frame", bevel=0.4)
    kit.box(f"{name}_bottom", node, (-x, -y, -HEIGHT), (x, y, SHEET - HEIGHT), "valve_frame", bevel=0.4)
    kit.box(f"{name}_label", node, (2.0 - x, -y - 0.1, 1.5 - HEIGHT), (x - 2.0, -y, -1.5), "print_white")
    for line, words in enumerate(LABEL):
        # The lettering runs along the coil.
        kit.text(
            f"{name}_print_{line}",
            node,
            words,
            (4.5 * line - 4.5, -y - 0.12, -HEIGHT / 2),
            1.9,
            "print_black",
            turn_deg=(90.0, -90.0, 0.0),
            depth=0.05,
        )

    head_low = -SECOND_AXIS - HEAD + 1.0
    kit.box(f"{name}_head", node, (-HEAD, -HEAD, head_low), (HEAD, HEAD, -SHEET), "ft_white", bevel=0.5)
    for end, low in (("low", SHEET - HEIGHT), ("high", head_low - FLANGE)):
        kit.cylinder(f"{name}_flange_{end}", node, (0.0, 0.0, low), (0.0, 0.0, low + FLANGE), FLANGE_RADIUS, "ft_white", segments=20)
    kit.cylinder(f"{name}_coil", node, (0.0, 0.0, SHEET - HEIGHT + FLANGE), (0.0, 0.0, head_low - FLANGE), COIL_RADIUS, "ft_black", segments=20)
    # The stubs end inside the hose adapters.
    kit.cylinder(f"{name}_first_stub", node, (0.0, 0.0, 0.0), (0.0, 0.0, STUB_LENGTH), STUB_RADIUS, "ft_white", segments=16)
    kit.cylinder(f"{name}_second_stub", node, (HEAD, 0.0, -SECOND_AXIS), (x + STUB_LENGTH, 0.0, -SECOND_AXIS), STUB_RADIUS, "ft_white", segments=16)


def build(factory: bpy.types.Object) -> None:
    valves = kit.group(
        "VALVES_24V",
        factory,
        "3/2-way solenoid valve 24 V, art. 77622: size from the data sheet, shape from photo 3 and web stills; placed on the nipples of the CAD",
    )
    for name, (first, second) in VALVES.items():
        draw_valve(name, valves, first, second)
    kit.box("valve_mpo_ejector_plate", valves, *EJECTOR_PLATE, "ft_red", bevel=0.4)
