"""Cameras of the top-down video frames.
Reference frame 43: the 4 outer corners of the case (data sheet 1190 x 790, model frame, top Z = 67) give
the pose by PnP; f comes from the vanishing points of the case edges.  Every other frame is registered to
frame 43 by an ORB homography and its pose recovered from the plane homography with the same K.
usage: vcam.py [frames...]   writes cams.json {frame: {f, R, t}}"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

FR = Path("/dev/shm/factory_24v_work/ref/video/frames")
W, H = 576, 1024
CASE_TOP = 67.0
CASE = {"TL": (490.0, 398.0), "TR": (490.0, -392.0), "BR": (-700.0, -392.0), "BL": (-700.0, 398.0)}
REF = 43
REF_PX = {"TL": (68, 226), "TR": (513, 139), "BR": (536, 910), "BL": (90, 843)}
F = float(sys.argv[sys.argv.index("--f") + 1]) if "--f" in sys.argv else 596.0


def K(f):
    return np.array([[f, 0, W / 2], [0, f, H / 2], [0, 0, 1.0]])


def ref_pose():
    obj = np.array([[*CASE[k], CASE_TOP] for k in CASE])
    img = np.array([REF_PX[k] for k in CASE], float)
    ok, rv, tv = cv2.solvePnP(obj, img, K(F), None, flags=cv2.SOLVEPNP_IPPE)
    return cv2.Rodrigues(rv)[0], tv.ravel()


def plane_h(R, t, z):
    """homography from plane z (x, y, 1) to image"""
    return K(F) @ np.column_stack([R[:, 0], R[:, 1], R[:, 2] * z + t])


def pose_from_h(G, z):
    A = np.linalg.inv(K(F)) @ G
    s = 2.0 / (np.linalg.norm(A[:, 0]) + np.linalg.norm(A[:, 1]))
    if A[2, 2] * s < 0: s = -s
    r1, r2 = A[:, 0] * s, A[:, 1] * s
    r3 = np.cross(r1, r2)
    U, _, Vt = np.linalg.svd(np.column_stack([r1, r2, r3]))
    R = U @ Vt
    t = A[:, 2] * s - R[:, 2] * z
    return R, t


if __name__ == "__main__":
    frames = [int(a) for a in sys.argv[1:] if a.isdigit()] or list(range(1, 248))
    R0, t0 = ref_pose()
    G0 = plane_h(R0, t0, 63.0)
    ref = cv2.imread(str(FR / f"f_{REF:04d}.jpg"), 0)
    orb = cv2.ORB_create(4000)
    k0, d0 = orb.detectAndCompute(ref, None)
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    out = {}
    for n in frames:
        img = cv2.imread(str(FR / f"f_{n:04d}.jpg"), 0)
        if n == REF:
            R, t, inl = R0, t0, -1
        else:
            k1, d1 = orb.detectAndCompute(img, None)
            m = bf.match(d1, d0)
            if len(m) < 30: continue
            a = np.float32([k1[x.queryIdx].pt for x in m]); b = np.float32([k0[x.trainIdx].pt for x in m])
            Hk, mask = cv2.findHomography(b, a, cv2.RANSAC, 2.0)  # ref -> frame
            if Hk is None: continue
            inl = int(mask.sum())
            R, t = pose_from_h(Hk @ G0, 63.0)
        C = -R.T @ t
        out[n] = {"f": F, "R": R.tolist(), "t": t.tolist(), "inliers": inl, "eye": C.round(0).tolist()}
    json.dump(out, open("cams.json", "w"), indent=0)
    for n, c in out.items():
        print(n, c["inliers"], c["eye"])
