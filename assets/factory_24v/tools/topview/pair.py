"""Real | model, both cut through the same camera and plane, same grid.  pair.py PREFIX Z OUT X0 X1 Y0 Y1 [S]"""

import subprocess, sys, os
import cv2, numpy as np

p, Z, out, *reg = sys.argv[1:]
S = reg[4] if len(reg) > 4 else "3"
reg = reg[:4]
b = cv2.imread(p + "_beauty.png", cv2.IMREAD_UNCHANGED)
a = b[:, :, 3:4] / 255.0
cv2.imwrite("tmp_model_flat.png", (b[:, :, :3] * a + 190 * (1 - a)).astype(np.uint8))
for img, name in (("stack43.png", "tmp_a.png"), ("tmp_model_flat.png", "tmp_b.png")):
    subprocess.run(
        [sys.executable, "crop.py", "cam43.json", Z, name, *reg, S],
        env={**os.environ, "IMG": img, "IMG_SCALE": "2"},
        check=True,
    )
A, B = cv2.imread("tmp_a.png"), cv2.imread("tmp_b.png")
cv2.imwrite(
    out,
    np.hstack([A, np.full((A.shape[0], 12, 3), 255, np.uint8), B]),
    [cv2.IMWRITE_JPEG_QUALITY, 90],
)
