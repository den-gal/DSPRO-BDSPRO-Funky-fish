"""VALVES_24V: the 24 V 3/2-way solenoid valves (art. 77622) in place of the valves of the 9 V CAD.

The 9 V CAD draws its valves as a grey block with a blue coil. Ours (photos
03 and 05, occupancy plan p5) are a bent steel frame round a dark coil with
white bobbin and white nipples; the VGR valve carries a white label. Eight
valves: VGR 1, MPO 4 (oven door, crane 1 and 2, feeder), SLD 3.

Each valve is placed by its two nipples, so the hoses of parts/pneumatics.py
still end on them: the top nipple sits on the axis of the coil, the side
nipple leaves the frame at right angles to it (fischertechnik drawing of
77622). Port positions are imported from parts/pneumatics.py, never copied.

The CAD valves are fused into the meshes of the pneumatic circuits. This
module cuts them out (remove_cad_valves). That is a deliberate exception to
the rule that only stations.py and joints.py touch the CAD, asked for by the
coordinator of the model; it is the only place here that does it.
"""

import bmesh
import bpy
from mathutils import Matrix, Vector

import kit
from kit import MM, Point
from parts import pneumatics as pn

# --- Shape of the valve ---------------------------------------------------
# Frame of a valve: origin at the tip of the top nipple; Z along the top nipple (out of the valve), X along
# the side nipple, Y = X cross Z. Sizes keep the outline of the 9 V valve of the CAD (body 30.5 x 18 x 32.5 mm
# with nipples, SLDCompressorCircuitWhite), which matches photos 03 and 05 to a millimetre or two; the inner
# split of coil, bobbin and frame is read off photo 05 and the 77622 drawing (estimate).
BOTTOM_BELOW_SIDE_NIPPLE = 18.7  # CAD: underside z 70.6, side nipple axis z 89.3
FRAME_HEIGHT = 27.5
FRAME_X = (-12.0, 12.0)
FRAME_Y = (-9.0, 9.0)
SHEET = 1.0  # steel strip of the frame (estimate)
COIL_RADIUS = 7.0
FLANGE_RADIUS = 8.0
FLANGE_THICKNESS = 1.2
# The white valve head sits under the top plate, between the coil and the plate; the side nipple leaves it.
HEAD_HALF = 6.0
# The hose (4 x 1 mm) slides over the nipple and hides it; outside the hose the nipple only needs to read as thin.
NIPPLE_RADIUS = 1.7
NIPPLE_BOSS_RADIUS = 3.0
NIPPLE_LENGTH = 6.0
TOP_COLLAR_RADIUS = 4.2
TOP_COLLAR_HEIGHT = 2.0
LABEL_MARGIN = 2.0
SEGMENTS = 16


def _frame_matrix(top: pn.Port, side: pn.Port) -> Matrix:
    up = Vector(top.out).normalized()
    across = Vector(side.out).normalized()
    depth = across.cross(up)
    turn = Matrix((across, depth, up)).transposed().to_4x4()
    return Matrix.Translation(Vector(top.tip) * MM) @ turn


def draw_valve(name: str, parent: bpy.types.Object, top: pn.Port, side: pn.Port, label: bool = False) -> None:
    node = kit.group(name, parent, "art. 77622, placed by its nipples (parts/pneumatics.py ports)")
    node.matrix_basis = _frame_matrix(top, side)
    offset = Vector(side.tip) - Vector(top.tip)
    side_z = offset.dot(Vector(top.out).normalized())
    side_x = offset.dot(Vector(side.out).normalized())
    bottom = side_z - BOTTOM_BELOW_SIDE_NIPPLE
    top_plate = bottom + FRAME_HEIGHT
    (x0, x1), (y0, y1) = FRAME_X, FRAME_Y

    # 77622 drawing: the steel frame is closed at the top, the bottom, the side away from the side nipple and
    # the back; the side nipple leaves through the open side, the coil shows through the open front.
    kit.box(f"{name}_frame_top", node, (x0, y0, top_plate - SHEET), (x1, y1, top_plate), "valve_frame", bevel=0.3)
    kit.box(f"{name}_frame_bottom", node, (x0, y0, bottom), (x1, y1, bottom + SHEET), "valve_frame", bevel=0.3)
    kit.box(f"{name}_frame_side", node, (x0, y0, bottom), (x0 + SHEET, y1, top_plate), "valve_frame", bevel=0.3)
    kit.box(f"{name}_frame_back", node, (x0, y1 - SHEET, bottom), (x1, y1, top_plate), "valve_frame", bevel=0.3)
    if label:
        # Photos 03 and 05: the VGR valve shows a white type label on the back of the frame, which faces up there.
        kit.box(
            f"{name}_label",
            node,
            (x0 + LABEL_MARGIN, y1, bottom + LABEL_MARGIN),
            (x1 - LABEL_MARGIN, y1 + 0.15, top_plate - LABEL_MARGIN),
            "print_white",
        )

    head_low = side_z - HEAD_HALF
    coil_centre = ((x0 + x1) / 2 + SHEET / 2, 0.0)
    kit.cylinder(f"{name}_coil", node, (*coil_centre, bottom + SHEET + FLANGE_THICKNESS), (*coil_centre, head_low - FLANGE_THICKNESS), COIL_RADIUS, "ft_black", SEGMENTS)
    for end, low in (("low", bottom + SHEET), ("high", head_low - FLANGE_THICKNESS)):
        kit.cylinder(f"{name}_bobbin_{end}", node, (*coil_centre, low), (*coil_centre, low + FLANGE_THICKNESS), FLANGE_RADIUS, "ft_white", SEGMENTS)
    kit.box(f"{name}_head", node, (-HEAD_HALF, -HEAD_HALF, head_low), (HEAD_HALF, HEAD_HALF, top_plate - SHEET), "ft_white", bevel=0.4)

    # Side nipple: boss from the head to the open side of the frame, then the thin nipple out to the port.
    boss_end = side_x - NIPPLE_LENGTH
    kit.cylinder(f"{name}_side_boss", node, (HEAD_HALF, 0.0, side_z), (boss_end, 0.0, side_z), NIPPLE_BOSS_RADIUS, "ft_white", SEGMENTS)
    kit.cylinder(f"{name}_side_nipple", node, (boss_end, 0.0, side_z), (side_x, 0.0, side_z), NIPPLE_RADIUS, "ft_white", SEGMENTS)
    # Top nipple: collar on the plate, boss, nipple up to the port (tip at the origin).
    collar_top = top_plate + TOP_COLLAR_HEIGHT
    kit.cylinder(f"{name}_top_collar", node, (0.0, 0.0, top_plate), (0.0, 0.0, collar_top), TOP_COLLAR_RADIUS, "ft_white", SEGMENTS)
    kit.cylinder(f"{name}_top_boss", node, (0.0, 0.0, collar_top), (0.0, 0.0, -NIPPLE_LENGTH), NIPPLE_BOSS_RADIUS, "ft_white", SEGMENTS)
    kit.cylinder(f"{name}_top_nipple", node, (0.0, 0.0, -NIPPLE_LENGTH), (0.0, 0.0, 0.0), NIPPLE_RADIUS, "ft_white", SEGMENTS)


# The side nipple of the feeder valve wears a black elbow in the CAD (kept); pneumatics.py's port is the end of the
# elbow, so the nipple itself is taken from the CAD: MPOFeederCompressorCircuit, nipple x[322.2,328.2] y[262.2,275.1].
MPO_FEEDER_SIDE = pn.Port((325.2, 262.2, 89.4), pn.MINUS_Y)

# (name, top nipple, side nipple, label). The top nipple is on the coil axis, the side nipple 25.4 mm out from it and
# about 21 mm lower. The VGR valve lies on its side; its body (VGRCompressorCircuit, x[119.2,151.7] y[-115.4,-84.9])
# fits the outline of the standing SLD valve exactly only with the -X nipple (pneumatics.VGR_VALVE_SIDE) as the
# top nipple and the +Y nipple (VGR_VALVE_END) as the side nipple, so that is how it is drawn.
VALVES: tuple[tuple[str, pn.Port, pn.Port, bool], ...] = (
    ("valve_vgr", pn.VGR_VALVE_SIDE, pn.VGR_VALVE_END, True),
    ("valve_mpo_door", pn.MPO_DOOR_VALVE_TOP, pn.MPO_DOOR_VALVE_SIDE, False),
    ("valve_mpo_crane_1", pn.MPO_CRANE_VALVE1_TOP, pn.MPO_CRANE_VALVE1_SIDE, False),
    ("valve_mpo_crane_2", pn.MPO_CRANE_VALVE2_TOP, pn.MPO_CRANE_VALVE2_SIDE, False),
    ("valve_mpo_feeder", pn.MPO_FEEDER_VALVE_TOP, MPO_FEEDER_SIDE, False),
    ("valve_sld_white", pn.SLD_VALVE_WHITE_TOP, pn.SLD_VALVE_WHITE_SIDE, False),
    ("valve_sld_red", pn.SLD_VALVE_RED_TOP, pn.SLD_VALVE_RED_SIDE, False),
    ("valve_sld_blue", pn.SLD_VALVE_BLUE_TOP, pn.SLD_VALVE_BLUE_SIDE, False),
)

# --- The 9 V valves of the CAD ------------------------------------------------
# Bounding boxes (factory frame, mm) of the loose pieces of each CAD valve: body, side nipple, top nipple. Measured
# by splitting the named CAD mesh into loose parts (/dev/shm/factory_24v_work/pneumatics/loose_parts.py, 2026-12-18).
Box = tuple[Point, Point]
CAD_VALVES: dict[str, tuple[Box, ...]] = {
    "VGRCompressorCircuit": (
        ((119.2, -115.4, 72.6), (151.7, -84.9, 90.6)),
        ((111.3, -106.4, 78.6), (124.2, -100.4, 84.6)),
        ((130.0, -90.9, 78.6), (136.0, -78.0, 84.6)),
    ),
    "MPOOvenDoorCompressorCircuit": (
        ((100.7, 201.1, 70.6), (131.2, 219.1, 103.1)),
        ((109.7, 207.1, 97.1), (115.7, 213.1, 110.0)),
        ((125.2, 207.1, 86.4), (138.1, 213.0, 92.4)),
    ),
    "MPOCraneCompressorCircuit": (
        ((121.2, 215.6, 70.6), (139.2, 246.1, 103.1)),
        ((127.2, 224.6, 97.1), (133.2, 230.6, 110.0)),
        ((127.2, 240.1, 86.3), (133.2, 253.0, 92.3)),
        ((90.7, 234.1, 70.6), (121.2, 252.1, 103.1)),
        ((83.8, 240.1, 86.3), (96.7, 246.1, 92.3)),
        ((106.2, 240.1, 97.1), (112.2, 246.1, 110.0)),
    ),
    "MPOFeederCompressorCircuit": (
        ((316.2, 269.1, 70.6), (334.2, 299.6, 103.1)),
        ((322.2, 262.2, 86.4), (328.2, 275.1, 92.4)),
        ((322.2, 284.6, 97.1), (328.2, 290.6, 110.0)),
    ),
    "SLDCompressorCircuitWhite": (
        ((400.7, -55.9, 70.6), (431.2, -37.9, 103.1)),
        ((409.7, -50.0, 98.1), (415.7, -44.0, 111.0)),
        ((425.2, -49.9, 86.3), (438.1, -43.9, 92.3)),
    ),
    "SLDCompressorCircuitRed": (
        ((415.7, -100.9, 70.6), (446.2, -82.9, 103.1)),
        ((424.7, -95.0, 98.1), (430.7, -89.0, 111.0)),
        ((440.2, -94.9, 86.3), (453.1, -88.9, 92.3)),
    ),
    "SLDCompressorCircuitBlue": (
        ((385.7, -115.9, 70.6), (416.2, -97.9, 103.1)),
        ((394.7, -110.0, 98.1), (400.7, -104.0, 111.0)),
        ((410.2, -109.9, 86.3), (423.1, -103.9, 92.3)),
    ),
}
# A piece goes when it lies wholly inside one of the boxes grown by this much; the boxes are the pieces' own,
# so only rounding needs room, and the red holders under the valves (which reach below the boxes) stay.
INSIDE_TOLERANCE = 0.3
# Colours of the CAD valves once stations.py has mapped them (grey frame, clear body, blue coil, white nipples). A
# piece in any other colour inside a box belongs to a neighbour and stays: the red block beside the VGR valve
# (its -Y face at y -85.9) and the dark elbow on the side nipple of the feeder valve (its end face at y 266.1).
VALVE_COLOURS = {"steel", "clear_plastic", "ft_blue", "ft_white"}
# Pieces of other parts that reach into a valve box and stay: the end of the steel axle beside the VGR valve
# (VGRCompressorCircuit, axle x[141.7,145.7] y[-87.9,2.1] z[81.1,85.1]; its end cap lies inside the valve body's box).
KEEP: tuple[Box, ...] = (((141.7, -87.9, 81.1), (145.7, 2.1, 85.1)),)


def _pieces(built: bmesh.types.BMesh) -> list[list[bmesh.types.BMVert]]:
    """Groups of vertices joined by edges."""
    seen: set[int] = set()
    groups = []
    for start in built.verts:
        if start.index in seen:
            continue
        seen.add(start.index)
        stack, group = [start], []
        while stack:
            vert = stack.pop()
            group.append(vert)
            for edge in vert.link_edges:
                other = edge.other_vert(vert)
                if other.index not in seen:
                    seen.add(other.index)
                    stack.append(other)
        groups.append(group)
    return groups


def _inside(points: list[Vector], boxes: tuple[Box, ...]) -> bool:
    low = [min(point[axis] for point in points) for axis in range(3)]
    high = [max(point[axis] for point in points) for axis in range(3)]
    return any(
        all(box_low[axis] - INSIDE_TOLERANCE <= low[axis] and high[axis] <= box_high[axis] + INSIDE_TOLERANCE for axis in range(3))
        for box_low, box_high in boxes
    )


def remove_cad_valves(factory: bpy.types.Object) -> list[str]:
    """Cut the 9 V valves out of the CAD meshes. Returns what was cut; nothing without the CAD (--no-cad)."""
    to_factory = factory.matrix_world.inverted()
    removed = []
    for name, boxes in CAD_VALVES.items():
        obj = bpy.data.objects.get(name)
        if obj is None or obj.type != "MESH":
            continue
        # glTF meshes may be shared between objects; cutting must not reach the other users.
        if obj.data.users > 1:
            obj.data = obj.data.copy()
        to_mm = to_factory @ obj.matrix_world
        built = bmesh.new()
        built.from_mesh(obj.data)
        built.verts.index_update()
        doomed = []
        colours = [slot.material.name if slot.material else "" for slot in obj.material_slots]
        for piece in _pieces(built):
            faces = {face for vert in piece for face in vert.link_faces}
            if any(face.material_index >= len(colours) or colours[face.material_index] not in VALVE_COLOURS for face in faces):
                continue
            points = [to_mm @ vert.co / MM for vert in piece]
            if _inside(points, boxes) and not _inside(points, KEEP):
                doomed.extend(piece)
        if not doomed:
            # The CAD is there but its valve was not found: the boxes or colours above no longer fit the CAD.
            raise RuntimeError(f"valves: no 9 V valve found in {name}")
        bmesh.ops.delete(built, geom=doomed, context="VERTS")
        built.to_mesh(obj.data)
        built.free()
        obj.data.update()
        removed.append(f"{name}: {len(doomed)} vertices")
    return removed


def build(factory: bpy.types.Object) -> None:
    removed = remove_cad_valves(factory)
    valves = kit.group(
        "VALVES_24V",
        factory,
        "3/2-way solenoid valve 24 V, art. 77622: shape from the fischertechnik drawing and photos 03 and 05, "
        "outline of the 9 V CAD valve; placed on the nipple ports of parts/pneumatics.py",
    )
    valves["cad_valves_removed"] = "; ".join(removed) if removed else "none (built without the CAD)"
    for name, top, side, label in VALVES:
        draw_valve(name, valves, top, side, label)
