"""Zoomed top-down crop of a frame on plane Z with a 10 mm grid and the model boxes of boxes.json.
crop.py CAM.json Z OUT.png X0 X1 Y0 Y1 [S=4] [frame=43]"""

import json, sys
import cv2
import numpy as np

cam = json.load(open(sys.argv[1]))
Z = float(sys.argv[2])
out = sys.argv[3]
X0, X1, Y0, Y1 = map(float, sys.argv[4:8])
S = float(sys.argv[8]) if len(sys.argv) > 8 else 4.0
n = int(sys.argv[9]) if len(sys.argv) > 9 else 43
import os

img = cv2.imread(
    os.environ.get("IMG") or f"/dev/shm/factory_24v_work/ref/video/frames/f_{n:04d}.jpg"
)
Q = float(os.environ.get("IMG_SCALE", 1))
f = cam["f"]
R = np.array(cam["R"])
t = np.array(cam["t"])
rows, cols = int((X1 - X0) * S), int((Y1 - Y0) * S)
r, c = np.mgrid[0:rows, 0:cols]
P = np.stack([X1 - r / S, Y1 - c / S, np.full(r.shape, Z)], -1) @ R.T + t
u = ((P[..., 0] / P[..., 2] * f + cam["w"] / 2) * Q).astype(np.float32)
v = ((P[..., 1] / P[..., 2] * f + cam["h"] / 2) * Q).astype(np.float32)
o = cv2.remap(img, u, v, cv2.INTER_LANCZOS4)
px = lambda x, y: (int(round((Y1 - y) * S)), int(round((X1 - x) * S)))
for g in range(int(np.ceil(X0 / 10) * 10), int(X1) + 1, 10):
    big = g % 50 == 0
    cv2.line(o, px(g, Y0), px(g, Y1), (255, 255, 255) if big else (150, 150, 150), 1)
    if big:
        cv2.putText(
            o,
            f"x{g}",
            (2, px(g, 0)[1] - 3),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (0, 255, 255),
            2,
        )
for g in range(int(np.ceil(Y0 / 10) * 10), int(Y1) + 1, 10):
    big = g % 50 == 0
    cv2.line(o, px(X0, g), px(X1, g), (255, 255, 255) if big else (150, 150, 150), 1)
    if big:
        cv2.putText(
            o,
            f"y{g}",
            (px(0, g)[0] + 3, 14),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (0, 255, 255),
            2,
        )
for b in json.load(open("boxes.json")):
    if abs(b.get("z", Z) - Z) > float(b.get("ztol", 8)):
        continue
    col = tuple(b.get("colour", (0, 255, 0)))
    cv2.rectangle(o, px(b["x"][1], b["y"][1]), px(b["x"][0], b["y"][0]), col, 2)
    cv2.putText(
        o,
        b["name"],
        (
            max(px(b["x"][1], b["y"][1])[0] + 4, 4),
            max(px(b["x"][1], b["y"][1])[1] + 18, 30),
        ),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        col,
        2,
    )
cv2.imwrite(out, o)
