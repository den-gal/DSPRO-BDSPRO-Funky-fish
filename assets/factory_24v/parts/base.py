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
BOARD_THICKNESS = 5.0

# Case: 1190 x 790 mm outside (product sheet of the transport case for
# the 24 V factory); its lower part is 30 mm high (case data sheet). The
# 25 mm on every side split into profile and visible foam as in photos 1
# and 5; the split and the rise of the lip are read off the photos.
CASE_OUTSIDE = (1190.0, 790.0)
CASE_HEIGHT = 30.0
PROFILE_WIDTH = 13.0
LIP_RISE = 4.0
CASE_CORNER_RADIUS = 7.0
CASE_TOP = TRAY_TOP + LIP_RISE
CASE_BOTTOM = CASE_TOP - CASE_HEIGHT
FOAM_TOP = TRAY_TOP - BOARD_THICKNESS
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


def _ring(name: str, parent: bpy.types.Object, outer_inset: float, inner_inset: float, z_low: float, z_high: float) -> bpy.types.Object:
    """A band of the case profile between two insets from the outside of the case, all the way round."""
    (x_low, x_high), (y_low, y_high) = _case_outline()
    loops = [
        _rounded_rectangle((x_low + inset, y_low + inset), (x_high - inset, y_high - inset), max(CASE_CORNER_RADIUS - inset, 0.5))
        for inset in (outer_inset, inner_inset)
    ]
    built = bmesh.new()
    outer_low, outer_high, inner_low, inner_high = (
        [built.verts.new((point.x, point.y, z)) for point in outline] for outline, z in (
            (loops[0], z_low), (loops[0], z_high), (loops[1], z_low), (loops[1], z_high)
        )
    )
    count = len(loops[0])
    for index in range(count):
        following = (index + 1) % count
        for quad in (
            (outer_low[index], outer_low[following], outer_high[following], outer_high[index]),
            (inner_low[following], inner_low[index], inner_high[index], inner_high[following]),
            (outer_high[index], outer_high[following], inner_high[following], inner_high[index]),
            (outer_low[following], outer_low[index], inner_low[index], inner_low[following]),
        ):
            built.faces.new(quad)
    return kit.add(name, parent, kit.from_bmesh(name, built, smooth=False), "aluminium")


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


def build_case(base: bpy.types.Object) -> None:
    case = kit.group("case", base, "transport case 560840, lower part: size from the fischertechnik product sheet, profile from photos")
    (x_low, x_high), (y_low, y_high) = _case_outline()
    inner = PROFILE_WIDTH
    # Profile, outside in: outer wall, outer ridge, groove, inner ridge, inner wall down to the foam (photos 1 and 5).
    _ring("profile_outer_wall", case, 0.0, 1.6, CASE_BOTTOM, CASE_TOP - 0.5)
    _ring("profile_outer_ridge", case, 0.0, 3.5, CASE_TOP - 3.0, CASE_TOP)
    _ring("profile_groove", case, 3.5, inner - 3.5, CASE_TOP - 3.0, CASE_TOP - 1.4)
    _ring("profile_inner_ridge", case, inner - 3.5, inner, CASE_TOP - 3.0, CASE_TOP)
    _ring("profile_inner_wall", case, inner - 1.6, inner, FOAM_TOP, CASE_TOP - 0.5)
    _ring("profile_bottom_flange", case, 0.0, inner, CASE_BOTTOM, CASE_BOTTOM + 1.5)
    # Mitre seams: the profile runs are cut at 45 degrees and butt at the corners (photo 1, front left).
    for index, (corner_x, corner_y, out_x, out_y) in enumerate(((x_low, y_low, -1, -1), (x_high, y_low, 1, -1), (x_high, y_high, 1, 1), (x_low, y_high, -1, 1))):
        reach = inner - 0.5
        start = Vector((corner_x - out_x * 2.0, corner_y - out_y * 2.0))
        end = Vector((corner_x - out_x * reach, corner_y - out_y * reach))
        across = Vector((-(end - start).y, (end - start).x)).normalized() * 0.3
        seam = [start - across, end - across, end + across, start + across]
        kit.prism(f"profile_mitre_{index + 1}", case, [(p.x, p.y) for p in seam], CASE_TOP - 3.2, CASE_TOP + 0.05, "rubber")
    kit.box("foam", case, (x_low + inner - 1.0, y_low + inner - 1.0, CASE_BOTTOM + 1.0), (x_high - inner + 1.0, y_high - inner + 1.0, FOAM_TOP), "rubber")
    kit.box("board", case, (TRAY_X[0], TRAY_Y[0], FOAM_TOP), (TRAY_X[1], TRAY_Y[1], TRAY_TOP), "tray_laminate", bevel=0.6)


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
        _screw(f"front_plate_screw_{index + 1}", plates, x, y, SPARE_PLATE_TOP, "ft_black", radius=4.5)


def _fish_logo(name: str, parent: bpy.types.Object, centre: Sequence[float], width: float, z: float) -> None:
    """The fischer fish: a white fish outline with the red word on a dark plate, reduced to its shapes."""
    height = width * 0.48
    x, y = centre
    kit.box(name, parent, (x - width / 2, y - height / 2, z), (x + width / 2, y + height / 2, z + STICKER_FILM), "print_black")
    body = [
        (x - 0.42 * width + 0.36 * width * (1 + math.cos(math.radians(a))), y + 0.3 * height * math.sin(math.radians(a)))
        for a in range(180, -180, -30)
    ]
    kit.prism(f"{name}_fish", parent, list(reversed(body)), z + STICKER_FILM, z + 2 * STICKER_FILM, "print_white")
    tail = [(x + 0.28 * width, y), (x + 0.44 * width, y - 0.32 * height), (x + 0.44 * width, y + 0.32 * height)]
    kit.prism(f"{name}_tail", parent, tail, z + STICKER_FILM, z + 2 * STICKER_FILM, "print_white")
    kit.box(f"{name}_word", parent, (x - 0.26 * width, y - 0.05 * height, z + 2 * STICKER_FILM), (x + 0.12 * width, y + 0.07 * height, z + 3 * STICKER_FILM), "logo_red")


def _brand(name: str, parent: bpy.types.Object, start: Sequence[float], size: float, z: float) -> float:
    """fischertechnik in its colours, bold italic. Returns the x where the word ends."""
    fischer = _lettering(f"{name}_fischer", parent, "fischer", (start[0], start[1], z), size, "logo_red", shear=0.25, bold=size * 0.045)
    bpy.context.view_layer.update()
    split = start[0] + fischer.dimensions.x / MM + size * 0.04
    technik = _lettering(f"{name}_technik", parent, "technik", (split, start[1], z), size, "logo_blue", shear=0.25, bold=size * 0.045)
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
        _lettering(f"line_{index + 1}", label, line, (-27.0, 11.0 - 5.0 * index, STICKER_FILM), 2.6, "print_black")
    brand_end = _brand("brand", label, (-12.0, -10.5), 3.6, STICKER_FILM)
    _fish_logo("fish", label, (brand_end + 5.0, -10.5), 7.0, STICKER_FILM)


def build(factory: bpy.types.Object) -> None:
    base = kit.group("BASE", factory, FROM_PHOTOS + "; outer sizes from fischertechnik data sheets")
    build_case(base)
    build_plates(base)
    build_stickers(base)
