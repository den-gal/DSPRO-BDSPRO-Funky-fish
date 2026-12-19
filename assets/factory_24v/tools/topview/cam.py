"""Camera of video frame 43 from the 4 outer corners of the case (data sheet 1190 x 790, top Z = 67).
Writes cam43.json {f, R, t, eye}: X_cam = R X_factory_mm + t, OpenCV axes."""

import json
import cv2
import numpy as np

W, H, F = 576, 1024, 596.0
CASE = {
    "TL": (490.0, 398.0),
    "TR": (490.0, -392.0),
    "BR": (-700.0, -392.0),
    "BL": (-700.0, 398.0),
}
PX = {"TL": (68, 226), "TR": (513, 139), "BR": (536, 910), "BL": (90, 843)}
K = np.array([[F, 0, W / 2], [0, F, H / 2], [0, 0, 1.0]])
obj = np.array([[*CASE[k], 67.0] for k in CASE])
img = np.array([PX[k] for k in CASE], float)
# Start straight above the middle: image right = -Y, image down = -X, view along -Z.
R0 = np.array([[0, -1.0, 0], [-1.0, 0, 0], [0, 0, -1.0]])
eye0 = np.array([-100.0, 0, 1100.0])
rv0 = cv2.Rodrigues(R0)[0]
tv0 = (-R0 @ eye0).reshape(3, 1)
ok, rv, tv = cv2.solvePnP(
    obj, img, K, None, rv0, tv0, useExtrinsicGuess=True, flags=cv2.SOLVEPNP_ITERATIVE
)
R = cv2.Rodrigues(rv)[0]
eye = (-R.T @ tv).ravel()
proj = cv2.projectPoints(obj, rv, tv, K, None)[0].reshape(-1, 2)
print("eye", eye.round(0), "residuals px", np.linalg.norm(proj - img, axis=1).round(2))
json.dump(
    {
        "f": F,
        "w": W,
        "h": H,
        "R": R.tolist(),
        "t": tv.ravel().tolist(),
        "eye": eye.tolist(),
    },
    open("cam43.json", "w"),
)
