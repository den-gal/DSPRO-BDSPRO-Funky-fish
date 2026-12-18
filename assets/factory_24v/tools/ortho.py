"""Top-down orthophoto of a photo on the plane z=Z (factory mm), with a labelled mm grid.
Points on that plane land at their true x, y; anything higher leans away from the camera.
usage: ortho.py N Z out.png [x0 x1 y0 y1 mm_per_px grid_mm]"""
import sys

import cv2
import numpy as np

import camlib

n, Z, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
x0, x1, y0, y1, res, g = (list(map(float, sys.argv[4:10])) + [None] * 6)[:6] if len(sys.argv) > 4 else (-800, 700, -520, 520, 1, 50)
cam = camlib.load(f"p{n}")
xs = np.arange(x0, x1, res); ys = np.arange(y1, y0, -res)
X, Y = np.meshgrid(xs, ys)
P = np.stack([X.ravel(), Y.ravel(), np.full(X.size, Z)], 1)
uv = camlib.project(cam, P).reshape(len(ys), len(xs), 2).astype(np.float32)
img = cv2.imread(f"/dev/shm/factory_24v_work/ref/photo_0{n}.jpg")
o = cv2.remap(img, uv[..., 0], uv[..., 1], cv2.INTER_LINEAR, borderValue=(40, 0, 40))
s = 1.0 / res
for x in np.arange(np.ceil(x0 / g) * g, x1, g):
    c = int((x - x0) * s); cv2.line(o, (c, 0), (c, o.shape[0]), (255, 255, 0) if x % (4 * g) else (0, 0, 255), 1)
    cv2.putText(o, str(int(x)), (c + 2, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 255, 255), 1)
for y in np.arange(np.ceil(y0 / g) * g, y1, g):
    r = int((y1 - y) * s); cv2.line(o, (0, r), (o.shape[1], r), (255, 255, 0) if y % (4 * g) else (0, 0, 255), 1)
    cv2.putText(o, str(int(y)), (2, r - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 255, 255), 1)
cv2.imwrite(out, o)
