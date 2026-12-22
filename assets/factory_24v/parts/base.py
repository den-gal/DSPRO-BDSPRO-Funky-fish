"""BASE: the tray the factory stands on, its frame, the plate of the control parts and the stickers.

The tray is the lower part of the fischertechnik transport case (Art. 560840 ships in it): an aluminium case-maker
profile around hard foam, with the grey laminated board of the factory lying on the foam (photos 1, 2 and 3).
"""

import math
from typing import Sequence

import bmesh
import bpy
from mathutils import Vector

import kit
import layout
from kit import FROM_PHOTOS, MM, TRAY_TOP

# The board: 1140 x 740 mm, "Dim. (LxWxH) 1.140 x 740 x 340" in the fischertechnik industry solutions guide 2025.
TRAY_X, TRAY_Y = layout.BOARD_X, layout.BOARD_Y
# 35 px of vertical board edge at the front right corner of photo 5 are 16 to 17 mm.
BOARD_THICKNESS = 16.0

# Case: 1190 x 790 mm outside (product sheet of the transport case), its lower part 30 mm high (case data sheet).
CASE_OUTSIDE = (1190.0, 790.0)
CASE_HEIGHT = 30.0
CASE_TOP = layout.CASE_UNDERSIDE + CASE_HEIGHT
CASE_BOTTOM = layout.CASE_UNDERSIDE
CASE_CORNER_RADIUS = 2.5
SHEET = 1.5
# The 25 mm between board and outside are 10 mm of profile and 15 mm of foam: 130 px and 190 px across the left edge
# of photo 2. Across the profile the same place shows 65 px of bright ridge, 45 px of dark groove, 20 px of thin
# bright ridge.
PROFILE_WIDTH = 10.0
OUTER_RIDGE, GROOVE = 5.0, 3.4
# The groove is black in photo 2 where the lamp stands behind it: deeper than wide (estimate).
GROOVE_DEPTH = 4.0
# 10 px of board edge stand out of the foam at the front edge of photo 5, 5 mm.
FOAM_TOP = TRAY_TOP - 5.0
# The foam strips stop short of the corners of the board, and the inside of the case shows there (28 to 30 mm at
# both front corners of photo 1).
FOAM_CORNER_GAP = 29.0
# Lowest point of BASE in the frame of the factory; build.py stands the model on it.
UNDERSIDE_Z = CASE_BOTTOM

# Black caps over the screws of the control plate: 24 px of the 415 px front edge (258 mm) in photo 1.
CAP_RADIUS, CAP_HEIGHT = 7.3, 2.5
# Corners: photos 1 and 2 and the video agree to 2 mm. The two on the outer side of the carrier: photo 2, +-3; the
# one between carrier and warehouse: photo 1, +-3.
CAPS = ((-640.5, -245.0), (-414.3, -245.0), (-639.0, 338.0), (-412.0, 331.0), (-628.5, 142.0), (-628.5, -52.0), (-414.0, 143.0))
# The plate has a tongue under the carry handle of plc.py (knobloch/sps-01, a unit with the same carrier). It is a
# little larger than the handle on every side; its width there is read by eye.
HANDLE_TONGUE_X, HANDLE_TONGUE_Y = -667.0, (-49.0, 98.0)

# cables.py still reads these names.
PLC_LOWER_TOP = PLC_PLATE_TOP = layout.CONTROL_PLATE_TOP
PLC_LOWER = ((layout.CONTROL_PLATE_X[0], layout.CONTROL_PLATE_Y[0]), (layout.CONTROL_PLATE_X[1], layout.CONTROL_PLATE_Y[1]))
PLC_UPPER = ((layout.CARRIER_LID_X[0], layout.CARRIER_LID_Y[0]), (layout.CARRIER_LID_X[1], layout.CARRIER_LID_Y[1]))

STICKER_FILM = 0.2


def _rounded_rectangle(low: Sequence[float], high: Sequence[float], radius: float, steps: int = 4) -> list[Vector]:
    """Counter-clockwise outline; every corner has steps + 1 points, so two outlines with equal steps pair up."""
    centres = (
        (high[0] - radius, low[1] + radius, -90.0),
        (high[0] - radius, high[1] - radius, 0.0),
        (low[0] + radius, high[1] - radius, 90.0),
        (low[0] + radius, low[1] + radius, 180.0),
    )
    return [
        Vector((x + radius * math.cos(math.radians(start + 90.0 * step / steps)), y + radius * math.sin(math.radians(start + 90.0 * step / steps))))
        for x, y, start in centres
        for step in range(steps + 1)
    ]


def _profile_section() -> list[tuple[float, float]]:
    """Cross-section of the case profile as (inset from the outside of the case, Z), closed.

    A wide rounded ridge outside, a deep groove, a thin ridge at the foam. The ridges give the frame its bright lines
    and the groove the dark one between them.
    """

    def ridge(start: float, end: float, foot: float, crest: float) -> list[tuple[float, float]]:
        middle, half = (start + end) / 2, (end - start) / 2
        angles = [math.radians(180.0 - 22.5 * step) for step in range(9)]
        return [(middle + half * math.cos(angle), foot + (crest - foot) * math.sin(angle)) for angle in angles]

    outer = ridge(0.0, OUTER_RIDGE, CASE_TOP - 2.0, CASE_TOP)
    groove = [(OUTER_RIDGE + 0.2, CASE_TOP - GROOVE_DEPTH), (OUTER_RIDGE + GROOVE - 0.2, CASE_TOP - GROOVE_DEPTH)]
    inner = ridge(OUTER_RIDGE + GROOVE, PROFILE_WIDTH, CASE_TOP - 1.4, CASE_TOP - 0.6)
    return outer + groove + inner + [(PROFILE_WIDTH, CASE_BOTTOM), (0.0, CASE_BOTTOM)]


def _frame(name: str, parent: bpy.types.Object, section: Sequence[tuple[float, float]], colour: str) -> bpy.types.Object:
    """A cross-section swept once round the case, with mitred corners."""
    (x_low, x_high), (y_low, y_high) = _case_outline()
    built = bmesh.new()
    loops = []
    for inset, z in section:
        outline = _rounded_rectangle((x_low + inset, y_low + inset), (x_high - inset, y_high - inset), max(CASE_CORNER_RADIUS - inset, 0.3))
        loops.append([built.verts.new((point.x, point.y, z)) for point in outline])
    for loop, next_loop in zip(loops, loops[1:] + loops[:1]):
        for index in range(len(loop)):
            following = (index + 1) % len(loop)
            built.faces.new((loop[index], loop[following], next_loop[following], next_loop[index]))
    bmesh.ops.recalc_face_normals(built, faces=built.faces[:])
    return kit.add(name, parent, kit.from_bmesh(name, built, smooth=True), colour)


def _case_outline() -> tuple[tuple[float, float], tuple[float, float]]:
    """The case is centred on the board; photo 1 shows the same foam width left and right."""
    centre_x, centre_y = sum(TRAY_X) / 2, sum(TRAY_Y) / 2
    half_x, half_y = CASE_OUTSIDE[0] / 2, CASE_OUTSIDE[1] / 2
    return (centre_x - half_x, centre_x + half_x), (centre_y - half_y, centre_y + half_y)


def _slab(
    name: str,
    parent: bpy.types.Object,
    outline: Sequence[Sequence[float]],
    z_low: float,
    z_high: float,
    colour: str,
    bevel: float,
) -> bpy.types.Object:
    """A plate cut to an outline (counter-clockwise) with its edges bevelled, as a milled plastic plate."""
    built = bmesh.new()
    face = built.faces.new([built.verts.new((x, y, z_low)) for x, y in outline])
    pulled = bmesh.ops.extrude_face_region(built, geom=[face])
    bmesh.ops.translate(
        built,
        vec=(0.0, 0.0, z_high - z_low),
        verts=[item for item in pulled["geom"] if isinstance(item, bmesh.types.BMVert)],
    )
    bmesh.ops.recalc_face_normals(built, faces=built.faces[:])
    bmesh.ops.bevel(built, geom=built.edges[:], offset=bevel, segments=2, affect="EDGES", profile=0.5)
    return kit.add(name, parent, kit.from_bmesh(name, built, smooth=True), colour)


def _lettering(
    name: str,
    parent: bpy.types.Object,
    body: str,
    at: Sequence[float],
    size: float,
    colour: str,
    turn_deg: float = 0.0,
    align: str = "LEFT",
    shear: float = 0.0,
    bold: float = 0.0,
) -> bpy.types.Object:
    """Flat print on a sticker. kit.text has no weight; bold thickens the strokes by that many mm."""
    curve = bpy.data.curves.new(name, "FONT")
    curve.body = body
    curve.size = size / 0.72 * MM
    curve.align_x = align
    curve.align_y = "CENTER"
    curve.extrude = STICKER_FILM * MM / 2
    curve.shear = shear
    curve.offset = bold * MM
    # Thickened strokes would run into each other; the gap between letters grows with them.
    curve.space_character = 1.0 + 2.5 * bold / size
    drawn = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(drawn)
    mesh = bpy.data.meshes.new_from_object(drawn.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(drawn)
    bpy.data.curves.remove(curve)
    mesh.materials.clear()
    obj = kit.add(name, parent, mesh, colour)
    obj.location = Vector(at) * MM
    obj.rotation_euler = (0.0, 0.0, math.radians(turn_deg))
    return obj


def _cap(name: str, parent: bpy.types.Object, x: float, y: float, z: float) -> None:
    """Black cap over a screw: a flat dome."""
    built = bmesh.new()
    bmesh.ops.create_uvsphere(built, u_segments=20, v_segments=10, radius=1.0)
    bmesh.ops.delete(built, geom=[vert for vert in built.verts if vert.co.z < -0.01], context="VERTS")
    bmesh.ops.scale(built, vec=(CAP_RADIUS, CAP_RADIUS, CAP_HEIGHT), verts=built.verts)
    bmesh.ops.translate(built, vec=(x, y, z), verts=built.verts)
    kit.add(name, parent, kit.from_bmesh(name, built, smooth=True), "ft_black")


def build_case(base: bpy.types.Object) -> None:
    case = kit.group("case", base, "transport case 560840, lower part: size from the fischertechnik product sheet, profile from photos")
    (x_low, x_high), (y_low, y_high) = _case_outline()
    _frame("profile", case, _profile_section(), "aluminium_profile")
    inner = PROFILE_WIDTH - 0.5
    kit.box("case_floor", case, (x_low + inner, y_low + inner, CASE_BOTTOM), (x_high - inner, y_high - inner, CASE_BOTTOM + SHEET), "aluminium")
    (bx0, bx1), (by0, by1) = TRAY_X, TRAY_Y
    # The foam under the board is set back, so that the board overhangs it at the open corners (photo 1).
    kit.box("foam", case, (bx0 + 10.0, by0 + 10.0, CASE_BOTTOM + SHEET), (bx1 - 10.0, by1 - 10.0, TRAY_TOP - BOARD_THICKNESS), "case_foam")
    # Strips between board and profile, 1 mm off the board: photos 1 and 2 show a black line there.
    gap, wall = 1.0, PROFILE_WIDTH - 0.1
    for side, low, high in (
        ("front", (bx0 + FOAM_CORNER_GAP, y_low + wall), (bx1 - FOAM_CORNER_GAP, by0 - gap)),
        ("back", (bx0 + FOAM_CORNER_GAP, by1 + gap), (bx1 - FOAM_CORNER_GAP, y_high - wall)),
        ("left", (x_low + wall, by0 + FOAM_CORNER_GAP), (bx0 - gap, by1 - FOAM_CORNER_GAP)),
        ("right", (bx1 + gap, by0 + FOAM_CORNER_GAP), (x_high - wall, by1 - FOAM_CORNER_GAP)),
    ):
        kit.box(f"foam_{side}", case, (*low, CASE_BOTTOM + SHEET), (*high, FOAM_TOP), "case_foam", bevel=0.6)
    kit.box("board", case, (bx0, by0, TRAY_TOP - BOARD_THICKNESS), (bx1, by1, TRAY_TOP), "tray_laminate", bevel=0.8)


def build_plates(base: bpy.types.Object) -> None:
    plates = kit.group("plates", base, FROM_PHOTOS + "; outline and caps from photos 1 and 2 and the top-down video")
    (x0, x1), (y0, y1) = layout.CONTROL_PLATE_X, layout.CONTROL_PLATE_Y
    tongue0, tongue1 = HANDLE_TONGUE_Y
    outline = [
        (x0, y0), (x1, y0), (x1, y1), (x0, y1),
        # The sides of the tongue slope a little, as the milled corners of the vendor picture do.
        (x0, tongue1 + 6.0), (HANDLE_TONGUE_X, tongue1), (HANDLE_TONGUE_X, tongue0), (x0, tongue0 - 6.0),
    ]  # fmt: skip
    _slab("control_plate", plates, outline, TRAY_TOP, layout.CONTROL_PLATE_TOP, "black_plate", bevel=0.8)
    for index, (x, y) in enumerate(CAPS):
        _cap(f"control_plate_cap_{index + 1}", plates, x, y, layout.CONTROL_PLATE_TOP)


def _fish_logo(name: str, parent: bpy.types.Object, centre: Sequence[float], width: float, z: float) -> None:
    """The fischer fish of photos 1 and 2: two arcs that cross at the tail, white with a red line inside, the word in it."""
    # 29.5 x 12.3 mm on the logo sticker (photos 1 and 2).
    height = width * 0.42
    x, y = centre
    kit.box(name, parent, (x - width / 2, y - height / 2, z), (x + width / 2, y + height / 2, z + STICKER_FILM), "print_black")

    def lens(scale: float) -> list[tuple[float, float]]:
        half_l, half_h, middle = 0.38 * width * scale, 0.3 * height * scale, x - 0.05 * width
        run = [step / 8 for step in range(9)]
        lower = [(middle + half_l * (2 * t - 1), y - half_h * 4 * t * (1 - t)) for t in run]
        upper = [(middle + half_l * (1 - 2 * t), y + half_h * 4 * t * (1 - t)) for t in run]
        return lower[:-1] + upper[:-1]

    for level, (scale, colour) in enumerate(((1.0, "print_white"), (0.88, "logo_red"), (0.76, "print_white")), start=1):
        kit.prism(f"{name}_body_{level}", parent, lens(scale), z + level * STICKER_FILM, z + (level + 1) * STICKER_FILM, colour)
    root = x + 0.29 * width
    for side in (-1, 1):
        stroke = [(root, y - side * 0.06 * height), (x + 0.46 * width, y + side * 0.28 * height), (x + 0.46 * width, y + side * 0.4 * height), (root, y + side * 0.06 * height)]
        kit.prism(f"{name}_tail_{(side + 3) // 2}", parent, stroke if side > 0 else stroke[::-1], z + STICKER_FILM, z + 2 * STICKER_FILM, "print_white")
    _lettering(f"{name}_word", parent, "fischer", (x - 0.05 * width, y, z + 4 * STICKER_FILM), 0.17 * height, "print_black", align="CENTER", bold=0.004 * width)


def _brand(name: str, parent: bpy.types.Object, start: Sequence[float], size: float, z: float) -> float:
    """fischertechnik in its colours, bold italic. Returns the x where the word ends."""
    fischer = _lettering(f"{name}_fischer", parent, "fischer", (start[0], start[1], z), size, "logo_red", shear=0.2, bold=size * 0.06)
    bpy.context.view_layer.update()
    split = start[0] + fischer.dimensions.x / MM + size * 0.04
    technik = _lettering(f"{name}_technik", parent, "technik", (split, start[1], z), size, "logo_blue", shear=0.2, bold=size * 0.06)
    bpy.context.view_layer.update()
    return split + technik.dimensions.x / MM


def build_stickers(base: bpy.types.Object) -> None:
    stickers = kit.group("stickers", base, FROM_PHOTOS + "; lettering in Blender's font, not the brand typeface")
    z = TRAY_TOP
    # Logo sticker in front of the warehouse, from photos 1 and 2 (mean of both, +-4): the word from x -609 to -458
    # with its base line at y -322, the black box with the fish from x -450 to -421, y -325 to -313.
    _brand("logo", stickers, (-609.0, -314.0), 16.7, z + STICKER_FILM)
    _fish_logo("logo_fish", stickers, (-435.5, -319.5), 29.5, z + STICKER_FILM)
    film = kit.box("logo_film", stickers, (-628.0, -332.0, z), (-411.0, -300.0, z + STICKER_FILM), "sticker_film")
    film["text"] = "fischertechnik"

    # Type label at the front right corner: four corners in photo 1, +-2; the text is read from the photos.
    label = kit.group("type_label", stickers, FROM_PHOTOS, (434.7, -344.5, z))
    label["text"] = "Art.: 560840  Rev. M3.10 / Training Factory 4.0 24V / with PLC S7-1500 / Made in Germany / fischertechnik"
    kit.box("paper", label, (-25.5, -14.5, 0.0), (25.5, 14.5, STICKER_FILM), "print_white")
    lines = ("Art.: 560840    Rev. M3.10", "Training Factory 4.0 24V", "with PLC S7-1500", "Made in Germany")
    for index, line in enumerate(lines):
        _lettering(f"line_{index + 1}", label, line, (-21.5, 10.6 - 5.0 * index, STICKER_FILM), 2.6, "print_black")
    brand_end = _brand("brand", label, (-13.0, -10.6), 3.3, STICKER_FILM)
    _fish_logo("fish", label, (brand_end + 4.0, -10.6), 5.5, STICKER_FILM)


def build(factory: bpy.types.Object) -> None:
    base = kit.group("BASE", factory, FROM_PHOTOS + "; outer sizes from fischertechnik data sheets")
    build_case(base)
    build_plates(base)
    build_stickers(base)
