"""BASE: the tray the factory stands on, its frame, the plates of the control parts and the stickers.

The tray is the lower part of the fischertechnik transport case (Art. 560840
ships in it): an aluminium case-maker profile around hard foam, with the
grey laminated board of the factory lying on the foam. Photos 1, 2 and 5
show the black foam between board and profile.
"""

import math
from typing import Sequence

import bmesh
import bpy
from mathutils import Vector

import kit
from kit import FROM_PHOTOS, MM, TRAY_TOP

# The board: 1140 x 740 mm, "Dim. (LxWxH) 1.140 x 740 x 340" in the
# fischertechnik industry solutions guide 2025 for 560840. Its position
# comes from photo 1 by a homography of the board corners: the TXT front
# edge and the front of the warehouse plate put the front edge at -367
# +- 10, the back of the multi-processing station puts the back edge at
# +370 +- 15, the sorting line plate puts the right edge at +464 +- 15.
TRAY_X = (-675.0, 465.0)
TRAY_Y = (-367.0, 373.0)
# Photo 5, front right corner: the vertical board edge is 35 px long, which its solved camera makes 16 to 17 mm.
BOARD_THICKNESS = 16.0

# Case: 1190 x 790 mm outside (product sheet of the transport case for
# the 24 V factory); its lower part is 30 mm high (case data sheet). The
# 25 mm on every side are 10 mm of profile and 15 mm of foam: in photo 1
# (front edge) 20 px to 29 px, in photo 2 (right edge) 95 to 140. The rise
# of the lip is read off the photos.
CASE_OUTSIDE = (1190.0, 790.0)
CASE_HEIGHT = 30.0
PROFILE_WIDTH = 10.0
LIP_RISE = 4.0
CASE_CORNER_RADIUS = 2.5
CASE_TOP = TRAY_TOP + LIP_RISE
CASE_BOTTOM = CASE_TOP - CASE_HEIGHT
SHEET = 1.5
# Photo 5, front edge: 10 px of board edge stand out of the foam, 5 mm.
FOAM_TOP = TRAY_TOP - 5.0
# The foam strips stop short of the corners of the board, and the inside of the case shows there (photos 1
# and 5; 28 to 30 mm at both front corners, measured on photo 1).
FOAM_CORNER_GAP = 29.0
# Lowest point of BASE in the frame of the factory; build.py stands the model on it.
UNDERSIDE_Z = CASE_BOTTOM

# The PLC stands on two stacked black plates (photo 2): a wide lower one
# and a bevelled upper one set back from the outer edge and from the
# inner edge, which leaves ledges. Together they are 12 mm; plc.py stands
# on PLC_PLATE_TOP, the power board of electronics.py on PLC_LOWER_TOP.
# The carry handle at the outer edge is drawn by plc.py.
PLC_LOWER_TOP = TRAY_TOP + 6.0
PLC_PLATE_TOP = TRAY_TOP + 12.0
# Measured on photos 1 and 2 with cameras solved on the stations
# (measurements/from_photos.md): the black area under the PLC ends at
# x -480 and runs from y -117 to about +340 (+-5 mm in y, +-15 mm near the
# left edge of the board). The seam between the two plates cannot be seen;
# the upper plate is fitted around the screws below and the PLC carrier
# (y -135 .. +200, inner edge x -484).
PLC_LOWER = ((-669.0, -126.0), (-480.0, 340.0))
PLC_UPPER = ((-655.0, -126.0), (-508.0, 212.0))
# Screw heads seen in photo 2 (upper plate, x -573) and photo 1 (inner ledge of the lower plate, x -496), +-5 mm.
PLC_UPPER_SCREWS = ((-573.0, 196.0), (-573.0, 39.0), (-573.0, -118.0))
PLC_LOWER_SCREWS = ((-496.0, 227.0), (-496.0, 70.0))
# Photos 1 and 2: x -675 .. -400, y -278 .. -117, +-5 mm. Its right end runs
# under the warehouse base plate of the CAD (which starts further left
# than on our factory) and its back end butts the PLC plates; black on black,
# so neither overlap shows.
SPARE_PLATE = ((-669.0, -278.0), (-400.0, -120.0))
SPARE_PLATE_TOP = TRAY_TOP + 3.0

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

    Photos 1, 2 and 5: a wide rounded ridge outside, a narrow groove, a second rounded ridge and a small
    step down to the foam. The ridges are what gives the frame its bright lines.
    """

    def ridge(middle: float, half: float, foot: float, crest: float) -> list[tuple[float, float]]:
        angles = [math.radians(180.0 - 22.5 * step) for step in range(9)]
        return [(middle + half * math.cos(angle), foot + (crest - foot) * math.sin(angle)) for angle in angles]

    outer = ridge(2.6, 2.6, CASE_TOP - 2.2, CASE_TOP)
    inner = ridge(7.1, 1.5, CASE_TOP - 2.0, CASE_TOP - 0.6)
    step = [(8.8, CASE_TOP - 2.6), (PROFILE_WIDTH, CASE_TOP - 2.8), (PROFILE_WIDTH, CASE_BOTTOM), (0.0, CASE_BOTTOM)]
    return outer + inner + step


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


def _screw(name: str, parent: bpy.types.Object, x: float, y: float, z: float, colour: str, radius: float = 3.5) -> None:
    kit.cylinder(name, parent, (x, y, z), (x, y, z + 1.0), radius, colour, segments=12, end_radius=radius * 0.8)


def _dome(name: str, parent: bpy.types.Object, x: float, y: float, z: float) -> None:
    """Black cap over a screw of the front plate: about 15 mm wide (photo 1: 27 px where the 270 mm plate has 465)."""
    built = bmesh.new()
    bmesh.ops.create_uvsphere(built, u_segments=20, v_segments=10, radius=1.0)
    bmesh.ops.delete(built, geom=[vert for vert in built.verts if vert.co.z < -0.01], context="VERTS")
    bmesh.ops.scale(built, vec=(7.5, 7.5, 3.0), verts=built.verts)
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
    plates = kit.group("plates", base, FROM_PHOTOS + "; outlines from photo 1 (homography of the board) and photo 2")
    (lx0, ly0), (lx1, ly1) = PLC_LOWER
    kit.box("plc_plate_lower", plates, (lx0, ly0, TRAY_TOP), (lx1, ly1, PLC_LOWER_TOP), "black_plate", bevel=1.0)
    (ux0, uy0), (ux1, uy1) = PLC_UPPER
    outline = [(ux0, uy0), (ux1, uy0), (ux1, uy1), (ux0, uy1)]
    _slab("plc_plate_upper", plates, outline, PLC_LOWER_TOP, PLC_PLATE_TOP, "black_plate", bevel=2.0)
    for index, (x, y) in enumerate(PLC_UPPER_SCREWS):
        _screw(f"plc_plate_upper_screw_{index + 1}", plates, x, y, PLC_PLATE_TOP, "steel")
    for index, (x, y) in enumerate(PLC_LOWER_SCREWS):
        _screw(f"plc_plate_lower_screw_{index + 1}", plates, x, y, PLC_LOWER_TOP, "steel")

    (sx0, sy0), (sx1, sy1) = SPARE_PLATE
    kit.box("front_plate", plates, (sx0, sy0, TRAY_TOP), (sx1, sy1, SPARE_PLATE_TOP), "black_plate", bevel=0.8)
    for index, (x, y) in enumerate(((sx0 + 12.0, sy0 + 12.0), (sx1 - 12.0, sy0 + 12.0), (sx1 - 12.0, sy1 - 22.0), (sx0 + 12.0, sy1 - 22.0))):
        _dome(f"front_plate_screw_{index + 1}", plates, x, y, SPARE_PLATE_TOP)


def _fish_logo(name: str, parent: bpy.types.Object, centre: Sequence[float], width: float, z: float) -> None:
    """The fischer fish of photos 1 and 2: two arcs that cross at the tail, white with a red line inside, the word in it."""
    height = width * 0.5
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
    # Logo sticker in front of the warehouse. Top-down video (2026-12-19): lettering from x -625 to -427,
    # centred on y -333. Photo 1 had it 18 mm further left and 12 mm further in (distortion at its edge).
    # The lettering alone is 160 mm long in the video, hence the size.
    end = _brand("logo", stickers, (-626.0, -333.0), 17.7, z + STICKER_FILM)
    _fish_logo("logo_fish", stickers, (end + 18.0, -333.0), 30.0, z + STICKER_FILM)
    film = kit.box("logo_film", stickers, (-634.0, -349.0, z), (end + 42.0, -317.0, z + STICKER_FILM), "sticker_film")
    film["text"] = "fischertechnik"

    # Type label at the front right corner (photos 1 and 5), read from photo 5.
    label = kit.group("type_label", stickers, FROM_PHOTOS, (428.0, -346.0, z))
    label["text"] = "Art.: 560840  Rev. M3.10 / Training Factory 4.0 24V / with PLC S7-1500 / Made in Germany / fischertechnik"
    kit.box("paper", label, (-31.0, -16.0, 0.0), (31.0, 16.0, STICKER_FILM), "print_white")
    lines = ("Art.: 560840    Rev. M3.10", "Training Factory 4.0 24V", "with PLC S7-1500", "Made in Germany")
    for index, line in enumerate(lines):
        _lettering(f"line_{index + 1}", label, line, (-26.0, 11.8 - 5.6 * index, STICKER_FILM), 3.2, "print_black")
    brand_end = _brand("brand", label, (-16.0, -11.6), 4.0, STICKER_FILM)
    _fish_logo("fish", label, (brand_end + 5.0, -11.6), 7.0, STICKER_FILM)


def build(factory: bpy.types.Object) -> None:
    base = kit.group("BASE", factory, FROM_PHOTOS + "; outer sizes from fischertechnik data sheets")
    build_case(base)
    build_plates(base)
    build_stickers(base)
