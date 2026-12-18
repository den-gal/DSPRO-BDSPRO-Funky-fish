"""Measure a point of the real factory from photo pixels with the solved cameras (cam_pN.json).

  plane:  measure.py N u v Z            ray of pixel (u, v) in photo N meets the plane z = Z (mm)
  tri:    measure.py N1 u1 v1 N2 u2 v2  closest point of two rays (photo N1 and N2)
  multi:  measure.py N1 u1 v1 N2 u2 v2 N3 u3 v3 ...  least-squares point of 3+ rays
Prints x, y, z in mm (factory frame) and the spread from a +-SIGMA px pixel error
(and for tri: the gap between the rays, a direct check of the two cameras).
"""
import itertools
import sys

import numpy as np

import camlib

SIGMA = 3.0  # px: how well a point can be clicked in a 2212 px photo


def plane_point(n, uv, z):
    C, d = camlib.ray(camlib.load(f"p{n}"), [uv])
    d = d[0]
    t = (z - C[2]) / d[2]
    return C + t * d


def rays_point(obs):
    A = np.zeros((3, 3)); b = np.zeros(3); gaps = []
    rays = []
    for n, uv in obs:
        C, d = camlib.ray(camlib.load(f"p{n}"), [uv]); d = d[0]
        P = np.eye(3) - np.outer(d, d)
        A += P; b += P @ C; rays.append((C, d))
    X = np.linalg.solve(A, b)
    for C, d in rays:
        gaps.append(np.linalg.norm((np.eye(3) - np.outer(d, d)) @ (X - C)))
    return X, max(gaps)


def spread(fn, obs):
    """Largest move of the result when any one pixel moves by SIGMA in u or v."""
    X0 = fn(obs)
    worst = np.zeros(3)
    for i in range(len(obs)):
        for du, dv in ((SIGMA, 0), (-SIGMA, 0), (0, SIGMA), (0, -SIGMA)):
            o = [list(x) for x in obs]
            o[i] = (o[i][0], (o[i][1][0] + du, o[i][1][1] + dv))
            worst = np.maximum(worst, np.abs(fn(o) - X0))
    return worst


args = sys.argv[1:]
if len(args) == 4:
    n, u, v, z = args[0], float(args[1]), float(args[2]), float(args[3])
    obs = [(n, (u, v))]
    f = lambda o: plane_point(o[0][0], o[0][1], z)
    X = f(obs)
    print("x=%.1f y=%.1f z=%.1f  (+-%.1f, %.1f, %.1f at %.0f px)" % (*X, *spread(f, obs), SIGMA))
else:
    obs = [(args[i], (float(args[i + 1]), float(args[i + 2]))) for i in range(0, len(args), 3)]
    f = lambda o: rays_point(o)[0]
    X, gap = rays_point(obs)
    print("x=%.1f y=%.1f z=%.1f  ray gap %.1f mm  (+-%.1f, %.1f, %.1f at %.0f px)" % (*X, gap, *spread(f, obs), SIGMA))
