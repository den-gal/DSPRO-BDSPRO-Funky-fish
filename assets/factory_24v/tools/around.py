"""Crops around the projection of a 3D guess in several photos, with a pixel grid, to pick the same
feature in each for triangulation.  usage: around.py x,y,z photos(1,2,3) [half_px=70] [out=around.png]"""
import sys

import numpy as np
from PIL import Image, ImageDraw

import camlib

X = [float(v) for v in sys.argv[1].split(",")]
photos = sys.argv[2].split(",")
h = int(sys.argv[3]) if len(sys.argv) > 3 else 70
out = sys.argv[4] if len(sys.argv) > 4 else "around.png"
S = 500 / (2 * h)
tiles = []
for n in photos:
    u, v = camlib.project(camlib.load(f"p{n}"), [X])[0]
    x0, y0 = int(u) - h, int(v) - h
    im = Image.open(f"/dev/shm/factory_24v_work/ref/photo_0{n}.jpg").convert("RGB").crop((x0, y0, x0 + 2 * h, y0 + 2 * h)).resize((500, 500), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    step = 10 if h <= 80 else 20
    for g in range((x0 // step + 1) * step, x0 + 2 * h, step):
        d.line([((g - x0) * S, 0), ((g - x0) * S, 500)], fill=(0, 200, 200) if g % 50 else (255, 0, 0))
        if g % (2 * step) == 0: d.text(((g - x0) * S + 1, 1), str(g), fill=(255, 255, 0))
    for g in range((y0 // step + 1) * step, y0 + 2 * h, step):
        d.line([(0, (g - y0) * S), (500, (g - y0) * S)], fill=(0, 200, 200) if g % 50 else (255, 0, 0))
        if g % (2 * step) == 0: d.text((1, (g - y0) * S + 1), str(g), fill=(255, 255, 0))
    d.ellipse([(u - x0) * S - 5, (v - y0) * S - 5, (u - x0) * S + 5, (v - y0) * S + 5], outline=(255, 0, 255), width=2)
    d.text((440, 485), f"p{n}", fill=(255, 0, 255))
    tiles.append(im)
M = Image.new("RGB", (505 * len(tiles), 500), "white")
for i, t in enumerate(tiles):
    M.paste(t, (i * 505, 0))
M.save(out)
