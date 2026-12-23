"""VALVES_24V: the eight 3/2-way solenoid valves 24 V (art. 77622) with their two white hose adapters each (35328).

VGR 1, MPO 4 (oven door, crane, vacuum, ejector), SLD 3. The CAD has the valve of the 9 V factory, whose nipples sit
elsewhere; stations/nodes.json leaves it out with its adapters.

A valve hangs on its two nipples, whose ports are in parts/pneumatics.py: the first on the axis of the coil, the
second square to it.
"""

from itertools import pairwise

import bpy
import kit
import layout
from kit import MM
from mathutils import Matrix, Vector
from parts import pneumatics as pn

# Frame of a valve: Z along the axis of the coil towards the first nipple, X towards the second one, the label on the
# side of -Y; origin on the axis, on the top plate. Photo 3 (gripper robot) gives a label side of 17 x 21.3, +-0.7, and the web
# still DAqP 1:04 a top plate of 17.5 x 18. Data sheet with the stubs: 30 x 36 x 20.
WIDTH, HEIGHT, DEPTH = 17.5, 21.4, 18.0
SHEET = 1.0  # estimate; web still sM57 0:45
# Along the first nipple, from the top plate: cone (radius below and above, end), adapter (start, end). Photo 3: adapter 7.0 to 13.8.
CONE, CONE_END = (3.8, 2.0), 5.0
FIRST_ADAPTER = (7.0, 13.8)
# Along the second one, from the axis of the coil: the white head as a plate in a notch of the top plate, a neck, the adapter. Web
# still sM57 0:45.
HEAD, SECOND_ADAPTER = 1.3, (16.0, 23.4)
NECK_RADIUS, ADAPTER_RADIUS, NIPPLE_RADIUS = 1.95, 3.0, 1.4
COIL_RADIUS, FLANGE = 7.4, 1.2  # estimate, photo 3
LABEL = ("FISCHERTECHNIK", "ITS-V029", "24VDC")  # web still sM57 0:45 and photo 3
# The steel shows round the label (photo 3): beside it, at its upper and at its lower end.
LABEL_RIM, LABEL_TOP, LABEL_LOW = 2.0, 1.2, 1.9
# Photo 3: a steel tab bent over the coil on each side, and the cream end of the coil former with its solder lugs behind the
# bottom plate. (width, length), way from the top plate, thickness; +-0.5
TAB, TAB_AT, FORMER = (3.2, 3.4), 14.7, 2.4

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


def _adapter(name: str, parent: bpy.types.Object, axis: Vector, base: Vector, start: float, end: float) -> None:
    """Hose adapter 35328: a barrel with broken ends and the nipple that the hose hides."""
    barrel = [(start, 0.8), (start + 0.6, 1.0), (end - 1.2, 1.0), (end, 0.7)]
    for index, ((low, narrow), (high, wide)) in enumerate(pairwise(barrel)):
        ends = tuple(base + low * axis), tuple(base + high * axis)
        kit.cylinder(f"{name}_{index}", parent, *ends, narrow * ADAPTER_RADIUS, "strand_white", segments=20, end_radius=wide * ADAPTER_RADIUS)
    kit.cylinder(f"{name}_nipple", parent, tuple(base + end * axis), tuple(base + (end + pn.NIPPLE) * axis), NIPPLE_RADIUS, "strand_white", segments=12)


def draw_valve(name: str, parent: bpy.types.Object, first: pn.Port, second: pn.Port) -> None:
    up, across = Vector(first.out), Vector(second.out)
    node = kit.group(name, parent, "art. 77622; placed by its nipples")
    top = Vector(first.tip) - pn.VALVE_FIRST * up
    node.matrix_basis = Matrix.Translation(top * MM) @ Matrix((across, up.cross(across), up)).transposed().to_4x4()
    x, y = WIDTH / 2, DEPTH / 2

    # One steel strip, bent twice: top, label side, bottom. The coil shows on the other three sides.
    kit.box(f"{name}_top", node, (-x, -y, -SHEET), (x, y, 0.0), "valve_frame", bevel=0.4)
    kit.box(f"{name}_back", node, (-x, -y, -HEIGHT), (x, SHEET - y, 0.0), "valve_frame", bevel=0.4)
    kit.box(f"{name}_bottom", node, (-x, -y, -HEIGHT), (x, y, SHEET - HEIGHT), "valve_frame", bevel=0.4)
    kit.box(f"{name}_label", node, (LABEL_RIM - x, -y - 0.1, LABEL_LOW - HEIGHT), (x - LABEL_RIM, -y, -LABEL_TOP), "print_white")
    low, high = -TAB_AT - TAB[0] / 2, -TAB_AT + TAB[0] / 2
    kit.boxes(f"{name}_tabs", node, [((side * x - 0.35, -y, low), (side * x + 0.35, TAB[1] - y, high)) for side in (-1.0, 1.0)], "valve_frame")
    kit.box(f"{name}_former", node, (1.5 - x, 0.8 - y, -HEIGHT - FORMER), (x - 1.5, y - 0.8, -HEIGHT), "silicone", bevel=0.5)
    lugs = [((at - 0.5, -y - 0.6, -HEIGHT - 1.6), (at + 0.5, 0.8 - y, -HEIGHT - 0.8)) for at in (-5.0, 0.0, 5.0)]
    kit.boxes(f"{name}_lugs", node, lugs, "solder_pad")
    for line, words in enumerate(LABEL):
        # The lettering runs along the coil and begins at its lower end.
        at = (3.7 * line - 3.7, -y - 0.12, LABEL_LOW + 1.0 - HEIGHT)
        kit.text(f"{name}_print_{line}", node, words, at, 1.5, "print_black", turn_deg=(90.0, -90.0, 0.0), align="LEFT", depth=0.05, bold=0.04)

    for end, below in (("low", SHEET - HEIGHT), ("high", -SHEET - FLANGE)):
        kit.cylinder(f"{name}_flange_{end}", node, (0.0, 0.0, below), (0.0, 0.0, below + FLANGE), DEPTH / 2 - SHEET, "ft_black", segments=32)
    kit.cylinder(f"{name}_coil", node, (0.0, 0.0, SHEET + FLANGE - HEIGHT), (0.0, 0.0, -SHEET - FLANGE), COIL_RADIUS, "ft_black", segments=32)
    kit.cylinder(f"{name}_first_stub", node, (0.0, 0.0, 0.0), (0.0, 0.0, CONE_END), CONE[0], "strand_white", segments=24, end_radius=CONE[1])
    kit.cylinder(f"{name}_first_neck", node, (0.0, 0.0, CONE_END), (0.0, 0.0, FIRST_ADAPTER[0]), CONE[1], "strand_white", segments=16)
    _adapter(f"{name}_first", node, Vector((0.0, 0.0, 1.0)), Vector(), *FIRST_ADAPTER)
    side = Vector((0.0, 0.0, -pn.VALVE_SECOND_DOWN))
    kit.box(f"{name}_head", node, (x - 0.2, -3.8, side.z - 4.0), (x + HEAD, 3.8, 0.8), "strand_white", bevel=0.4)
    kit.cylinder(f"{name}_second_stub", node, (x + HEAD, 0.0, side.z), (SECOND_ADAPTER[0], 0.0, side.z), NECK_RADIUS, "strand_white", segments=16)
    _adapter(f"{name}_second", node, Vector((1.0, 0.0, 0.0)), side, *SECOND_ADAPTER)


def build(factory: bpy.types.Object) -> None:
    valves = kit.group(
        "VALVES_24V",
        factory,
        "3/2-way solenoid valve 24 V, art. 77622: size from photo 3 and web stills; placed on the holders of the CAD",
    )
    for name, (first, second) in VALVES.items():
        draw_valve(name, valves, first, second)
    kit.box("valve_mpo_ejector_plate", valves, *EJECTOR_PLATE, "ft_red_plate", bevel=0.4)
