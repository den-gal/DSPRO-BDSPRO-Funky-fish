"""3D line seen as an image line in two photos: intersect the two back-projected planes.
usage: line3d.py N1 u1 v1 u2 v2  N2 u1 v1 u2 v2  [y0 y1]   prints the line at y=y0 and y=y1 (factory mm)."""
import sys

import numpy as np

import camlib


def plane(n, a, b):
    cam = camlib.load(f"p{n}")
    C, d = camlib.ray(cam, [a, b])
    nrm = np.cross(d[0], d[1]); nrm /= np.linalg.norm(nrm)
    return nrm, nrm @ C


v = sys.argv[1:]
n1, p1 = v[0], [float(t) for t in v[1:5]]
n2, p2 = v[5], [float(t) for t in v[6:10]]
ys = [float(t) for t in v[10:12]] if len(v) > 10 else [0.0, 100.0]
A1, b1 = plane(n1, p1[:2], p1[2:])
A2, b2 = plane(n2, p2[:2], p2[2:])
for y in ys:
    # solve n1.x = b1, n2.x = b2 with x[1] = y
    M = np.array([[A1[0], A1[2]], [A2[0], A2[2]]]); r = np.array([b1 - A1[1] * y, b2 - A2[1] * y])
    x, z = np.linalg.solve(M, r)
    print(f"y={y:7.1f}  x={x:7.1f}  z={z:6.1f}")
print("angle between planes %.1f deg (small = weak)" % np.degrees(np.arccos(abs(A1 @ A2))))
