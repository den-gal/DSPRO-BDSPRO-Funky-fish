"""BASE: the tray the factory stands on, its frame, the plate of the control parts and the stickers.

The tray is the lower part of the fischertechnik transport case (Art. 560840 ships in it): an aluminium case-maker
profile around hard foam, with the grey laminated board of the factory lying on the foam (photos 1, 2 and 3).
"""

import itertools
import math
import random
from collections.abc import Iterator, Sequence

import bmesh
import bpy
import kit
import layout
from kit import FROM_PHOTOS
from mathutils import Matrix, Vector, noise
from mathutils.geometry import interpolate_bezier, tessellate_polygon

# The board: 1140 x 740 mm, "Dim. (LxWxH) 1.140 x 740 x 340" in the fischertechnik industry solutions guide 2025.
BOARD_X, BOARD_Y, BOARD_TOP = layout.BOARD_X, layout.BOARD_Y, layout.BOARD_TOP
# 35 px of vertical board edge at the front right corner of photo 5 are 16 to 17 mm.
BOARD_THICKNESS = 16.0

# Case: 1190 x 790 mm outside, its lower part 30 mm high (product sheet and data sheet of the transport case). Place, crest and foam: the
# brightness across the bars in photos 1 to 3, unrolled with their cameras and measured from the edge of the board. Two views of one bar,
# from above and from the side, give height and place at once; those of three bars agree within 0.5 mm.
CASE_X, CASE_Y = (-696.9, 493.1), (-390.6, 399.4)
CASE_BOTTOM = layout.CASE_UNDERSIDE
CASE_TOP = CASE_BOTTOM + 30.0
# Case and board lie a little turned under the stations, the left end to the back: the front and back edge of the board fall by
# 2.4 mm (video) to 5 mm (photo 1) over 1 m to the right, its left edge by 3 mm over 0.74 m. +-0.07.
CASE_TURN_DEG = -0.21

# Cross-section of the frame as (inset from the outside, height above the 30 mm of the data sheet), from the outer foot over the
# top to the flange below the foam. Its top falls to the inside, so that it shines on all sides. The outer edge is 5.4 mm higher than the
# 30 mm (the lid probably goes over that much of it), the lip at the foam 1.8 mm. +-0.5.
FLUTE = ((0.0, -0.6), (0.4, -0.35), (0.5, 0.0), (0.4, 0.35), (0.0, 0.6))
FLUTES_OUTSIDE = (-26.0, -21.0)
FRAME_CREST = (
    # A step in the outer wall, a light line at z 50 on the front bar.
    (0.0, -17.4), (0.1, -17.1), (0.6, -16.9),
    # The outer edge, and behind a step a flat band. Flat is what is dull in photo 1, which looks down on it; each edge shows as a light line.
    (0.6, 3.1), (0.7, 4.1), (0.95, 4.8), (1.3, 5.25), (1.6, 5.4), (2.1, 5.35), (2.4, 5.1), (2.55, 4.55), (2.75, 4.4), (3.85, 4.35), (4.05, 4.2),
    # A shallow groove, and a second band.
    (4.15, 3.85), (4.3, 3.7), (4.95, 3.7), (5.1, 3.85), (5.3, 4.0), (6.2, 3.95), (6.45, 3.75), (6.55, 3.4),
    # A groove, grey at its flat bottom, with a line along it.
    (6.65, 1.8), (6.85, 1.45), (7.6, 1.4), (7.77, 1.6), (7.95, 1.4), (8.5, 1.4), (8.65, 1.5),
    # The lip.
    (8.75, 1.7), (8.95, 1.85), (9.95, 1.8), (10.35, 1.6), (10.5, 1.2), (10.4, 0.2),
    # A slot under it, dark by its depth.
    (9.0, 0.0), (8.9, -0.3), (8.9, -3.8), (10.1, -4.2),
    # The wall below lies free at the corners and in the gap for the hand (photos 1 and 3). It is a little hollow, so that it gets
    # brighter downwards, and ends in a rib, which shows as a bright line.
    (10.2, -7.0), (10.4, -10.5), (10.8, -13.0), (11.4, -14.3), (12.3, -14.8), (12.5, -15.0), (12.4, -15.4), (9.6, -15.6), (9.5, -18.6), (11.0, -19.0), (11.2, -28.2), (11.8, -28.8),
)  # fmt: skip
# How far the flange at the foot of the wall reaches in: the light plate in the corners of photo 1.
FLANGE = 21.8
FLANGE_THICKNESS = 1.2
# Insets of the groove, which is dull in photos 1 and 2, where the rest of the frame shines.
GROOVE = (6.65, 8.65)
# The corners are mitred, and the joint shows as a dark hair line in photo 1.
MITRE_GAP = 0.15

# Strips of black foam at the inside of the frame, 2.8 mm higher than the board. They fill the slot under the lip: no photo shows a gap
# there. Between them and the board stays a black gap of 2 mm, at the back none. From the side the wall of the foam shows as a black band.
FOAM_INSET, FOAM_WIDTH, FOAM_TOP, FOAM_RISE = 9.0, 15.1, BOARD_TOP + 2.8, 1.5
# The foam is cut by hand: lumps on it and ragged edges, as (size, how far they stand out), read by eye from photos 1 and 2. A
# point every FOAM_STEP mm along the strip.
FOAM_LUMPS, FOAM_STEP = ((23.0, 0.2), (6.0, 0.4)), 3.0
# Without it Blender takes the clock, and with other lumps in each build all light would have to be traced again (light.md).
FOAM_SEED = 1798004404
# The strips stop short of the corners of the board, and the inside of the case shows there (28 to 30 mm at both front corners
# of photo 1). Those at the left and right leave room for a hand (photo 1: y -97 to 100 right, -91 left).
FOAM_CORNER_GAP = 29.0
HAND_Y = (-94.0, 100.0)

# Dust on the black plate, how much, its length and its width: short dark threads all over (photo 2), wider than real ones, so that a
# pixel of the page does not miss them, and white specks between the carrier and the edge, in heaps at the foot of the carrier and
# round the caps, where nobody wipes.
THREADS, THREAD_LENGTH, THREAD_WIDTH = 3500, (0.2, 0.9), (0.1, 0.2)
SPECKS, HEAPS, SPECK_LENGTH, SPECK_WIDTH = 90, 20, (0.15, 0.5), (0.15, 0.4)
# Foot of the outer wall of the carrier (parts/plc.py, OVERHANG).
CARRIER_FOOT_X = layout.CARRIER_LID_X[0] + 3.0

# Black caps over the screws of the control plate: 24 px of the 415 px front edge (258 mm) in photo 1.
CAP_RADIUS = 7.3
# Half cross-section of a cap as (radius, height): flat on top, round to the edge (photo 2, +-0.3).
CAP_SECTION = ((CAP_RADIUS, 0.0), (7.25, 0.5), (6.95, 1.0), (6.2, 1.5), (5.0, 1.95), (3.4, 2.3), (1.6, 2.48))
# Corners: photos 1 and 2 and the video agree to 2 mm. The four beside the carrier, +-3: photo 2 for the outer two, photo 1 and
# the video for those between carrier and warehouse.
CAPS = ((-640.5, -245.0), (-414.3, -245.0), (-639.0, 338.0), (-412.0, 331.0), (-641.3, 143.5), (-641.8, -51.0), (-412.5, 140.0), (-412.5, -53.0))
# The plate has a tongue under the carry handle of plc.py (knobloch/sps-01, a unit with the same carrier). It is a
# little larger than the handle on every side; its width there is read by eye.
HANDLE_TONGUE_X, HANDLE_TONGUE_Y = -670.5, (-49.0, 98.0)

# A print is a layer above what it is printed on: enough for the depth buffer of the page, too little to be seen.
LAYER = 0.06
# The fischertechnik logo as closed outlines (M move, L line, C curve of Bezier), from the vector logo on page 1 of the TXT 4.0
# manual (ft_TXT40_controller_operating_manual_EN.pdf). Its unit: a small x is 170 high, the base line is 0.
GLYPHS = {
    "f": "M117 235 L117 190 L104 190 C94 190 88 186 88 177 L88 170 L117 170 L117 122 L88 122 L88 0 L23 0 L23 122 L0 122 L0 170 L23 170 L23 178 C23 217 45 236 92 236",
    "i": "M0 0 L65 0 L65 170 L0 170 M65 235 L0 235 L0 190 L65 190",
    "s": "M164 120 L105 120 C103 132 92 136 82 136 C73 136 64 134 64 126 C64 119 72 116 83 114 L116 108 C151 101 171 83 171 55 C171 14 132 -5 88 -5 C43 -5 2 10 0 57 L61 57 C62 43 74 36 87 36 C98 36 106 41 106 48 C106 56 97 60 86 62 L53 68 C21 75 2 89 2 119 C2 149 30 175 85 175 C132 175 161 159 164 120",
    "c": "M0 85 C0 131 36 175 94 175 C136 175 175 151 180 106 L119 106 C116 118 107 127 94 127 C71 127 66 104 66 85 C66 66 71 42 94 42 C107 42 118 52 120 70 L180 70 C179 19 136 -5 94 -5 C36 -5 0 39 0 85",
    "h": "M65 235 L65 154 C78 167 98 175 117 175 C149 175 179 156 179 114 L179 0 L113 0 L113 92 C113 108 109 121 92 121 C75 121 65 108 65 92 L65 0 L0 0 L0 235",
    "e": "M94 129 C110 129 121 118 121 105 L65 105 C66 118 77 129 94 129 M96 41 C79 41 66 53 64 70 L187 70 C188 133 149 175 91 175 C41 175 0 137 0 87 C0 32 42 -5 97 -5 C130 -5 174 15 185 54 L122 54 C116 45 108 41 96 41",
    "r": "M116 115 L116 172 L109 172 C93 172 76 163 64 148 L64 170 L0 170 L0 0 L65 0 L65 75 C65 100 80 115 109 115",
    "t": "M26 55 L26 122 L0 122 L0 170 L26 170 L26 221 L91 221 L91 170 L122 170 L122 122 L91 122 L91 55 C91 47 96 42 106 42 L120 42 L120 -3 L94 -4 C48 -4 26 15 26 55",
    "n": "M65 170 L65 154 C78 167 98 175 117 175 C149 175 179 156 179 114 L179 0 L113 0 L113 92 C113 108 109 121 92 121 C75 121 65 108 65 92 L65 0 L0 0 L0 170",
    "k": "M190 0 L112 0 L78 59 L65 47 L65 0 L0 0 L0 235 L65 235 L65 120 L109 170 L186 170 L121 103",
}  # fmt: skip
# Where each letter starts; the word is 2215 long.
FISCHER = (("f", 0), ("i", 126), ("s", 198), ("c", 371), ("h", 558), ("e", 743), ("r", 937))
TECHNIK = (("t", 1062), ("e", 1183), ("c", 1376), ("h", 1563), ("n", 1754), ("i", 1945), ("k", 2025))
WORD_LENGTH = 2215.0
# The badge behind the word: a black box with the fischer fish, white, red and white on top of each other.
FISH = {
    "": ("M2281 0 L2706 0 L2706 170 L2281 170", "logo_black"),
    "_body_1": ("M2628 100 C2581 129 2531 145 2476 145 C2417 145 2354 125 2303 85 C2352 45 2414 24 2476 24 C2529 24 2583 40 2628 70", "logo_white"),
    "_tail_1": ("M2628 70 C2643 60 2665 43 2680 28 L2680 62 C2671 70 2660 79 2651 85 L2628 85", "logo_white"),
    "_tail_2": ("M2628 85 L2651 85 C2659 91 2670 99 2680 108 L2680 142 C2661 124 2646 112 2628 100", "logo_white"),
    "_body_2": ("M2671 122 L2671 111 C2660 101 2645 90 2637 85 C2647 78 2661 68 2672 59 L2672 48 C2658 59 2640 72 2628 79 C2605 64 2550 32 2476 32 C2391 32 2333 73 2318 85 C2345 106 2403 136 2476 136 C2556 136 2609 103 2628 91 C2639 98 2658 110 2671 122", "logo_red"),
    "_body_3": ("M2476 127 C2406 127 2354 100 2333 85 C2356 70 2404 41 2476 41 C2545 41 2594 69 2619 85 C2606 93 2557 127 2476 127", "logo_white"),
}  # fmt: skip


def _frame_section() -> list[tuple[float, float]]:
    """Cross-section of the frame as (inset from the outside of the case, Z), closed."""
    outside = [(inset, middle + z) for middle in FLUTES_OUTSIDE for inset, z in FLUTE]
    foot = [(FLANGE, FLANGE_THICKNESS), (FLANGE, 0.0), (0.0, 0.0)]
    return [(inset, CASE_TOP + z) for inset, z in (*outside, *FRAME_CREST)] + [(inset, CASE_BOTTOM + z) for inset, z in foot]


def _frame(name: str, parent: bpy.types.Object) -> bpy.types.Object:
    """Four bars with mitred ends, each a body of its own: a bar has its lines and scratches along itself."""
    section = _frame_section()
    # Colour of each corner of the section: the groove, and what lies below the lip.
    part = [2 if inset > GROOVE[1] and z < CASE_TOP + 0.3 else 1 if GROOVE[0] <= inset <= GROOVE[1] and z > CASE_TOP - 1.0 else 0 for inset, z in section]
    built = bmesh.new()
    for low, high, place in (
        (CASE_X[0], CASE_X[1], lambda along, inset: (along, CASE_Y[0] + inset)),
        (CASE_X[0], CASE_X[1], lambda along, inset: (along, CASE_Y[1] - inset)),
        (CASE_Y[0], CASE_Y[1], lambda along, inset: (CASE_X[0] + inset, along)),
        (CASE_Y[0], CASE_Y[1], lambda along, inset: (CASE_X[1] - inset, along)),
    ):
        start = [built.verts.new((*place(low + inset + MITRE_GAP, inset), z)) for inset, z in section]
        end = [built.verts.new((*place(high - inset - MITRE_GAP, inset), z)) for inset, z in section]
        for index in range(len(section)):
            face = built.faces.new((start[index - 1], start[index], end[index], end[index - 1]))
            face.material_index = part[index] if part[index - 1] == part[index] else 0
        built.faces.new(start)
        built.faces.new(end)
    bmesh.ops.recalc_face_normals(built, faces=built.faces[:])
    return kit.add(name, parent, kit.from_bmesh(name, built, smooth=True), ("case_profile", "case_groove", "case_channel"))


def _bevel(built: bmesh.types.BMesh, width: float) -> None:
    bmesh.ops.bevel(built, geom=built.edges[:], offset=width, segments=2, affect="EDGES", profile=0.5)


def _strip(name: str, parent: bpy.types.Object, at_frame: float, inwards: float, along: int, pieces: Sequence[tuple[float, float]]) -> None:
    """Foam between frame and board. at_frame: its outer side; inwards: 1 or -1; along: the axis of the strip, 0 or 1; pieces: their ends."""
    foot = CASE_BOTTOM + FLANGE_THICKNESS
    # From the frame to the board, falling to it, with a round edge there.
    over = [(FOAM_WIDTH * part, FOAM_TOP + FOAM_RISE * (1.0 - part)) for part in (0.0, 0.12, 0.3, 0.45, 0.6, 0.75, 0.88)]
    section = [(0.0, foot), *over, (FOAM_WIDTH - 0.4, FOAM_TOP - 0.2), (FOAM_WIDTH, FOAM_TOP - 1.0), (FOAM_WIDTH, foot)]
    built = bmesh.new()
    for low, high in pieces:
        steps = round((high - low) / FOAM_STEP)
        rows = []
        for step in range(steps + 1):
            row = []
            for inset, z in section:
                point = Vector((0.0, 0.0, z))
                point[along], point[1 - along] = low + (high - low) * step / steps, at_frame + inwards * inset
                if z > foot:
                    point += sum((noise.noise_vector(point / size) * height for size, height in FOAM_LUMPS), Vector())
                row.append(built.verts.new(point))
            rows.append(row)
        for before, after in itertools.pairwise(rows):
            for index in range(len(before) - 1):
                built.faces.new((before[index], before[index + 1], after[index + 1], after[index]))
        built.faces.new(rows[0])
        built.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(built, faces=built.faces[:])
    kit.add(name, parent, kit.from_bmesh(name, built, smooth=True, sharp_above_deg=kit.SMOOTH_BEVEL_DEG), "case_foam")


def _slab(name: str, parent: bpy.types.Object, outline: Sequence[Sequence[float]], z_low: float, z_high: float, colour: str) -> bpy.types.Object:
    """A plate cut to an outline (counter-clockwise) with its edges bevelled."""
    built = bmesh.new()
    face = built.faces.new([built.verts.new((x, y, z_low)) for x, y in outline])
    pulled = bmesh.ops.extrude_face_region(built, geom=[face])
    bmesh.ops.translate(
        built,
        vec=(0.0, 0.0, z_high - z_low),
        verts=[item for item in pulled["geom"] if isinstance(item, bmesh.types.BMVert)],
    )
    bmesh.ops.recalc_face_normals(built, faces=built.faces[:])
    _bevel(built, 0.8)
    return kit.add(name, parent, kit.from_bmesh(name, built, smooth=True, sharp_above_deg=kit.SMOOTH_BEVEL_DEG), colour)


def _dust(parent: bpy.types.Object) -> None:
    """Dust on the control plate, but not below the box under the PLC, where nobody sees it."""
    (x0, x1), (y0, y1), box_x, box_y = layout.CONTROL_PLATE_X, layout.CONTROL_PLATE_Y, layout.CARRIER_LID_X, layout.CARRIER_LID_Y
    # The same dust in every build.
    chance = random.Random(560840)
    places = [(chance.uniform(x0 + 1.0, CARRIER_FOOT_X), chance.uniform(*box_y)) for _ in range(SPECKS)]
    for _ in range(HEAPS):
        heap = CARRIER_FOOT_X - 0.3, chance.uniform(*box_y)
        if chance.random() < 0.3:
            (x, y), angle = chance.choice([cap for cap in CAPS if cap[0] < CARRIER_FOOT_X]), chance.uniform(0.0, math.tau)
            heap = x + (CAP_RADIUS + 0.4) * math.cos(angle), y + (CAP_RADIUS + 0.4) * math.sin(angle)
        places += [(heap[0] - chance.expovariate(1.5), heap[1] + chance.gauss(0.0, 1.0)) for _ in range(chance.randint(2, 8))]
    specks = [(x, y, chance.uniform(*SPECK_LENGTH), chance.uniform(*SPECK_WIDTH), 1) for x, y in places]
    threads = [(chance.uniform(x0 + 3.0, x1 - 3.0), chance.uniform(y0 + 3.0, y1 - 3.0), chance.uniform(*THREAD_LENGTH), chance.uniform(*THREAD_WIDTH), 0) for _ in range(THREADS)]
    built = bmesh.new()
    for x, y, length, width, colour in threads + specks:
        turn = chance.uniform(0.0, math.pi)
        if CARRIER_FOOT_X < x < box_x[1] and box_y[0] < y < box_y[1]:
            continue
        middle = Vector((x, y, layout.CONTROL_PLATE_TOP + LAYER / 2))
        along, across = (Vector((math.cos(angle), math.sin(angle), 0.0)) * size / 2 for angle, size in ((turn, length), (turn + math.pi / 2, width)))
        face = built.faces.new([built.verts.new(middle + corner) for corner in (-along - across, along - across, along + across, across - along)])
        face.material_index = colour
    kit.add("control_plate_dust", parent, kit.from_bmesh("control_plate_dust", built), ("case_dust", "case_speck"))


def _closed_lines(outline: str) -> Iterator[list[Vector]]:
    """The closed lines of an outline in the notation of GLYPHS."""
    for part in outline.split("M")[1:]:
        points: list[Vector] = []
        for step in part.replace("L", ";L").replace("C", ";C").split(";"):
            values = [float(value) for value in step.lstrip("LC").split()]
            ends = [Vector((x, y, 0.0)) for x, y in zip(values[::2], values[1::2])]
            # 5 pieces of a quarter of a circle are 0.05 mm off it on the largest letter.
            points += interpolate_bezier(points[-1], *ends, 6)[1:] if step.startswith("C") else ends
        yield points if (points[0] - points[-1]).length > 1.0 else points[:-1]


def _print(name: str, parent: bpy.types.Object, outlines: Sequence[tuple[str, float]], at: Sequence[float], scale: float, colour: str) -> bpy.types.Object:
    """Flat print from outlines, each moved along X by its own distance. at: base line and start, in the frame of parent."""
    built = bmesh.new()
    for outline, start in outlines:
        lines = [[Vector((at[0] + scale * (point.x + start), at[1] + scale * point.y, at[2])) for point in line] for line in _closed_lines(outline)]
        corners = [built.verts.new(point) for line in lines for point in line]
        for triangle in tessellate_polygon(lines):
            face = built.faces.new([corners[index] for index in triangle])
            face.normal_update()
            if face.normal.z < 0.0:
                face.normal_flip()
    return kit.add(name, parent, kit.from_bmesh(name, built), colour)


def _cap(name: str, parent: bpy.types.Object, x: float, y: float, z: float) -> None:
    """Black cap over a screw: a flat dome, dark at its steep edge."""
    built = bmesh.new()
    angles = [math.tau * step / 28 for step in range(28)]
    rings = [[built.verts.new((x + radius * math.cos(angle), y + radius * math.sin(angle), z + height)) for angle in angles] for radius, height in CAP_SECTION]
    for low, high in itertools.pairwise(rings):
        for index in range(len(angles)):
            built.faces.new((low[index - 1], low[index], high[index], high[index - 1]))
    built.faces.new(rings[-1])
    kit.add(name, parent, kit.from_bmesh(name, built, smooth=True), "case_cap")


def build_case(base: bpy.types.Object) -> None:
    middle = Vector((sum(CASE_X) / 2, sum(CASE_Y) / 2, 0.0))
    turned = Matrix.Rotation(math.radians(CASE_TURN_DEG), 3, "Z") @ middle
    case = kit.group("case", base, "transport case 560840, lower part: size from the fischertechnik product sheet, profile from photos", middle - turned, CASE_TURN_DEG)
    _frame("profile", case)
    (x_low, x_high), (y_low, y_high) = CASE_X, CASE_Y
    kit.box("case_floor", case, (x_low + FLANGE, y_low + FLANGE, CASE_BOTTOM), (x_high - FLANGE, y_high - FLANGE, CASE_BOTTOM + 0.5), "hole_black")
    (bx0, bx1), (by0, by1) = BOARD_X, BOARD_Y
    # The foam under the board is set back, so that the board overhangs it at the open corners (photo 1).
    kit.box("foam", case, (bx0 + 10.0, by0 + 10.0, CASE_BOTTOM + 0.5), (bx1 - 10.0, by1 - 10.0, BOARD_TOP - BOARD_THICKNESS), "rubber")
    along_x, along_y = (bx0 + FOAM_CORNER_GAP, bx1 - FOAM_CORNER_GAP), (by0 + FOAM_CORNER_GAP, by1 - FOAM_CORNER_GAP)
    halves = ((along_y[0], HAND_Y[0]), (HAND_Y[1], along_y[1]))
    noise.seed_set(FOAM_SEED)
    _strip("foam_front", case, y_low + FOAM_INSET, 1.0, 0, [along_x])
    _strip("foam_back", case, y_high - FOAM_INSET, -1.0, 0, [along_x])
    _strip("foam_left", case, x_low + FOAM_INSET, 1.0, 1, halves)
    _strip("foam_right", case, x_high - FOAM_INSET, -1.0, 1, halves)
    _slab("board", case, [(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)], BOARD_TOP - BOARD_THICKNESS, BOARD_TOP, "tray_laminate")


def build_plates(base: bpy.types.Object) -> None:
    plates = kit.group("plates", base, FROM_PHOTOS + "; outline and caps from photos 1 and 2 and the top-down video")
    (x0, x1), (y0, y1) = layout.CONTROL_PLATE_X, layout.CONTROL_PLATE_Y
    tongue0, tongue1 = HANDLE_TONGUE_Y
    outline = [
        (x0, y0), (x1, y0), (x1, y1), (x0, y1),
        # The sides of the tongue slope a little, as the milled corners of the vendor picture do.
        (x0, tongue1 + 6.0), (HANDLE_TONGUE_X, tongue1), (HANDLE_TONGUE_X, tongue0), (x0, tongue0 - 6.0),
    ]  # fmt: skip
    _slab("control_plate", plates, outline, BOARD_TOP, layout.CONTROL_PLATE_TOP, "black_plate")
    for index, (x, y) in enumerate(CAPS):
        _cap(f"control_plate_cap_{index + 1}", plates, x, y, layout.CONTROL_PLATE_TOP)
    _dust(plates)


def _brand(word: str, badge: str, parent: bpy.types.Object, start: Sequence[float], length: float) -> None:
    """The logo: fischertechnik in its colours and the badge with the fish. length: of the word; start: on its base line."""
    scale, (x, y, z) = length / WORD_LENGTH, start
    for part, letters, colour in (("fischer", FISCHER, "logo_red"), ("technik", TECHNIK, "logo_blue")):
        _print(f"{word}_{part}", parent, [(GLYPHS[letter], at) for letter, at in letters], start, scale, colour)
    for part, (outline, colour) in FISH.items():
        level = {"": 0, "_body_2": 2, "_body_3": 3}.get(part, 1)
        _print(f"{badge}{part}", parent, [(outline, 0.0)], (x, y, z + level * LAYER), scale, colour)
    kit.text(f"{badge}_word", parent, "fischer", (x + 2478.0 * scale, y + 87.0 * scale, z + 4 * LAYER), 48.0 * scale, "logo_black", depth=0.0, shear=0.3, bold=2.1 * scale)


def build_stickers(base: bpy.types.Object) -> None:
    stickers = kit.group("stickers", base, FROM_PHOTOS + "; logo from the vector logo in the TXT 4.0 manual")
    z = BOARD_TOP
    # Logo sticker in front of the warehouse, from photo 1 and the video, which agree to 1 mm; photo 2 shows it in its corner, where
    # its camera is up to 14 mm off. The film shows only by its edges (photo 1).
    film = kit.box("logo_film", stickers, (-625.0, -333.0, z), (-417.5, -302.0, z + LAYER), "sticker_film")
    film["text"] = "fischertechnik"
    _brand("logo", "logo_fish", stickers, (-619.3, -327.0, z + 2 * LAYER), 160.3)

    # Type label at the front right corner: four corners in photo 1, +-2; the text is read from the photos.
    label = kit.group("type_label", stickers, FROM_PHOTOS, (434.7, -344.5, z))
    label["text"] = "Art.: 560840  Rev: M3.10 / Training Factory 4.0 24V / with PLC S7-1500 / Made in Germany / fischertechnik"
    kit.box("paper", label, (-25.5, -14.5, 0.0), (25.5, 14.5, LAYER), "case_label")
    lines = ("Art.: 560840    Rev: M3.10", "Training Factory 4.0 24V", "with PLC S7-1500", "Made in Germany")
    for index, line in enumerate(lines):
        # Bold: in photo 1 the strokes are nearly as wide as a pixel, 0.4 mm.
        kit.text(f"line_{index + 1}", label, line, (-22.0, 9.3 - 5.1 * index, 2 * LAYER), 2.5, "print_black", align="LEFT", depth=0.0, bold=0.08)
    _brand("brand", "fish", label, (-21.8, -13.0, 2 * LAYER), 37.0)

    # Label at the back, to be read from there: edges and word from photo 2 and the video, +-1. The adapter board of the
    # warehouse hides what is before y 321 in both; the label is drawn as deep as the one at the front.
    simatic = kit.group("simatic_label", stickers, FROM_PHOTOS, (-196.0, 325.0, z), 180.0)
    kit.box("simatic_paper", simatic, (-24.0, -14.5, 0.0), (24.0, 14.5, LAYER), "case_label")
    kit.text("simatic_word", simatic, "SIMATIC", (-12.5, -0.6, 2 * LAYER), 5.1, "print_black", align="LEFT", depth=0.0, bold=0.1)


def build(factory: bpy.types.Object) -> None:
    base = kit.group("BASE", factory, FROM_PHOTOS + "; outer sizes from fischertechnik data sheets")
    build_case(base)
    build_plates(base)
    build_stickers(base)
