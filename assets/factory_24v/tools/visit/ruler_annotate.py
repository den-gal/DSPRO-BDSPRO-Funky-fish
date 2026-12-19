"""Draw the measurement plan over the renders of ruler_mock.py. usage: ruler_annotate.py DIR FONT.ttf"""
import json, math, sys
from PIL import Image, ImageDraw, ImageFont
d, fontfile = sys.argv[1:3]
P = json.load(open(f"{d}/points.json"))
COL = {"case": (255, 0, 200), "board": (150, 60, 255), "x": (0, 190, 255), "y": (255, 150, 0), "h": (0, 220, 90)}
def length(m): return math.dist(m["p0"], m["p1"])
def font(s): return ImageFont.truetype(fontfile, s)
def label(dr, xy, text, col, f, anchor="mm"):
    b = dr.textbbox(xy, text, font=f, anchor=anchor)
    dr.rectangle((b[0] - 4, b[1] - 3, b[2] + 4, b[3] + 3), fill=(20, 20, 20), outline=col, width=2)
    dr.text(xy, text, font=f, fill=(255, 255, 255), anchor=anchor)
def dim(dr, a, b, col, w=4, cap=11):
    dr.line((*a, *b), fill=col, width=w)
    n = (-(b[1] - a[1]), b[0] - a[0]); L = math.hypot(*n) or 1; n = (n[0] / L * cap, n[1] / L * cap)
    for p in (a, b): dr.line((p[0] - n[0], p[1] - n[1], p[0] + n[0], p[1] + n[1]), fill=col, width=w)

# 1 plan from above
im = Image.open(f"{d}/top.png").convert("RGB"); dr = ImageDraw.Draw(im); V = P["views"]["top"]; f = font(22); fs = font(20)
for k, q in V["_boxes"].items():
    if k not in ("board", "case"): dr.polygon([tuple(p) for p in q], outline=(255, 255, 255), width=2)
# where a label would cover something or collide: shift in px
SHIFT = {"X2": (-34, 30), "X8": (0, 34), "X10": (-10, -34), "X11": (62, 0), "X6": (0, -30), "X7": (0, -30), "Y3": (62, 0), "Y4": (66, 0), "Y6": (-70, 0), "Y9": (70, 0)}
for m in P["measure"]:
    if m["kind"] == "h": continue
    a, b = V[m["id"]]; col = COL[m["kind"]]
    if "off" in m:  # dimension line beside the case, with witness lines
        s = 2000 / 1420.0; o = (m["off"][0] * s, -m["off"][1] * s)
        a2, b2 = (a[0] + o[0], a[1] + o[1]), (b[0] + o[0], b[1] + o[1])
        for p, q in ((a, a2), (b, b2)): dr.line((*p, *q), fill=col, width=2)
        a, b = a2, b2
    dim(dr, a, b, col)
    c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); txt = f"{m['id']}  {length(m):.0f}" if "off" in m else f"{m['id']} {length(m):.1f}"
    dx, dy = SHIFT.get(m["id"], (0, -28) if abs(a[1] - b[1]) < 2 else (58, 0))
    if "off" in m: dx, dy = {"C1": (-170, 0), "B1": (170, 0), "C2": (0, -170), "B2": (0, 170)}[m["id"]]
    label(dr, (c[0] + dx, c[1] + dy), txt, col, f if "off" in m else fs)
big = Image.new("RGB", (im.width, im.height + 150), (20, 20, 20)); big.paste(im, (0, 150)); im = big; dr = ImageDraw.Draw(im)
dr.text((20, 14), "Plan: what to read with the ruler (numbers = what the model has now, mm)", font=font(30), fill=(255, 255, 255))
x = 20
for k, t in (("case", "C  case outside, 1 m ruler on the frame"), ("board", "B  board inside the frame"), ("x", "X  gap along the long side, 300 mm ruler"), ("y", "Y  gap along the short side, 300 mm ruler")):
    dr.rectangle((x, 72, x + 26, 98), fill=COL[k]); dr.text((x + 36, 72), t, font=fs, fill=(255, 255, 255)); x += 36 + dr.textlength(t, font=fs) + 40
dr.text((20, 112), "White outlines: plate edges in the model. Read every gap twice, near both ends of the plate, to catch a turned plate.", font=fs, fill=(200, 200, 200))
im.save(f"{d}/1_plan_top.jpg", quality=90)

# 2 case
im = Image.open(f"{d}/case.png").convert("RGB"); dr = ImageDraw.Draw(im); V = P["views"]["case"]; f = font(24)
for i, txt in (("C1", "C1 case length: 1 m ruler on the frame from the outer corner, mark 1000, lay the 300 mm ruler on from the mark (model 1190)"), ("C2", "C2 case width: same ruler along the short side (model 790)")):
    a, b = V[i]; dim(dr, a, b, COL["case"], 3)
label(dr, (20, 20), "C1 length: 1 m ruler on the frame from the outer corner, mark at 1000,", COL["case"], f, "la")
label(dr, (20, 56), "    then the 300 mm ruler from the mark. Model: 1190, thesis: 1160", COL["case"], f, "la")
label(dr, (20, 100), "C2 width: same ruler along the short side. Model: 790, thesis: 770", COL["case"], f, "la")
a, b = V["C1"]; label(dr, ((a[0] + b[0]) / 2 + 60, (a[1] + b[1]) / 2 + 50), "C1", COL["case"], f)
a, b = V["C2"]; label(dr, ((a[0] + b[0]) / 2 - 60, (a[1] + b[1]) / 2 - 10), "C2", COL["case"], f)
im.save(f"{d}/2_case.jpg", quality=90)

# 3 gap
im = Image.open(f"{d}/gap.png").convert("RGB"); dr = ImageDraw.Draw(im); V = P["views"]["gap"]; f = font(26)
a, b = V["Y1"]; dim(dr, a, b, COL["y"], 4, 16)
label(dr, (b[0] + 150, b[1] - 6), "read here: plate edge (model 102.8)", COL["y"], f, "lm")
label(dr, (1580, a[1] + 60), "zero end against the inner wall of the frame", COL["y"], f, "rm")
label(dr, (20, 20), "Y1: 300 mm ruler flat on the board, square to the frame, eye straight above the edge", (255, 255, 255), f, "la")
im.save(f"{d}/3_gap.jpg", quality=90)

# 4 height
im = Image.open(f"{d}/height.png").convert("RGB"); dr = ImageDraw.Draw(im); V = P["views"]["height"]; f = font(26)
for i, txt, dy in (("H1", "H1 plate top (model 7.6)", 0), ("H2", "H2 belt top (model 51.5)", 0)):
    a, b = V[i]; dr.line((b[0] - 60, b[1], b[0] + 110, b[1]), fill=COL["h"], width=4)
    label(dr, (b[0] + 120, b[1] + dy), txt, COL["h"], f, "lm")
label(dr, (20, 20), "Heights: ruler standing on the board, zero on the board, eye level with the edge you read", (255, 255, 255), f, "la")
label(dr, (20, 62), "Same way: rack shelves, warehouse conveyor, suction cup at rest, oven and saw table", (255, 255, 255), f, "la")
im.save(f"{d}/4_height.jpg", quality=90)
