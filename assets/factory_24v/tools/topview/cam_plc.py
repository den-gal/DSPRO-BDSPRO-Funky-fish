"""Camera of official_560840_plc_1302x968.jpg from the 4 outer corners of the case. Writes cam_plc.json."""
import json
import cv2, numpy as np
W, H = 1302, 968
obj = np.array([[-700, 398, 67], [490, 398, 67], [490, -392, 67], [-700, -392, 67]], float)
img = np.array([[123, 132], [1192, 131], [1243, 859], [77, 859]], float)
# image right = +X, image up = +Y, view along -Z
R0 = np.array([[1.0, 0, 0], [0, -1.0, 0], [0, 0, -1.0]]); eye0 = np.array([-100.0, -100, 1200.0])
best = None
for f in range(600, 2001, 25):
    K = np.array([[f, 0, W / 2], [0, f, H / 2], [0, 0, 1.0]])
    ok, rv, tv = cv2.solvePnP(obj, img, K, None, cv2.Rodrigues(R0)[0], (-R0 @ eye0 * f / 1000).reshape(3, 1), True, cv2.SOLVEPNP_ITERATIVE)
    e = np.linalg.norm(cv2.projectPoints(obj, rv, tv, K, None)[0].reshape(-1, 2) - img, axis=1)
    R = cv2.Rodrigues(rv)[0]; eye = (-R.T @ tv).ravel()
    if f % 200 == 0: print(f, "eye", eye.round(0), "res", e.round(1))
    if best is None or e.mean() < best[0]: best = (e.mean(), f, R, tv, eye)
m, f, R, tv, eye = best; print("best f", f, "mean res", round(m, 2), "eye", eye.round(0))
json.dump({"f": float(f), "w": W, "h": H, "R": R.tolist(), "t": tv.ravel().tolist(), "eye": eye.tolist()}, open("cam_plc.json", "w"))
