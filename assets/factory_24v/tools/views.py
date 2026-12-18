"""Render-view strings (studio.py --view NAME=EX,EY,EZ/TX,TY,TZ/LENS) for the solved cameras.
Eye and target in metres, world Z = (factory Z - 37 mm) / 1000; lens in mm for a 36 mm wide sensor.
The target is 1 m along the optical axis; roll is what Blender's track-to (no roll) cannot reproduce."""
import cv2
import numpy as np

import camlib

for n in "12345":
    c = camlib.load(f"p{n}")
    R, _ = cv2.Rodrigues(np.array(c["rvec"], float))
    eye = camlib.centre(c)
    fwd = R.T @ np.array([0, 0, 1.0]); down = R.T @ np.array([0, 1.0, 0])
    tgt = eye + 1000 * fwd
    # roll: angle between the camera's image-down and the down-vector a no-roll camera would have
    right0 = np.cross(fwd, [0, 0, 1.0]); right0 /= np.linalg.norm(right0)
    down0 = np.cross(fwd, right0)
    roll = np.degrees(np.arctan2(np.dot(np.cross(down0, down), fwd), np.dot(down0, down)))
    lens = c["fx"] * 36 / c["W"]
    m = lambda p: (p[0] / 1000, p[1] / 1000, (p[2] - camlib.FLOOR_MM) / 1000)
    e, t = m(eye), m(tgt)
    print(f"photo_0{n}=" + ",".join(f"{v:.3f}" for v in e) + "/" + ",".join(f"{v:.3f}" for v in t) + f"/{lens:.1f}"
          f"   # f={c['fx']:.0f}px roll={roll:+.1f}deg k1={c['k1']:.3f} cx-W/2={c['cx']-c['W']/2:+.0f} cy-H/2={c['cy']-c['H']/2:+.0f}")
