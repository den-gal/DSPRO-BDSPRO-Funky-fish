"""Frame | model | blend | part outlines on the frame.  compose.py PREFIX [frame=43]"""

import json, sys
import cv2
import numpy as np

p = sys.argv[1]
n = int(sys.argv[2]) if len(sys.argv) > 2 else 43
fr = cv2.imread(f"/dev/shm/factory_24v_work/ref/video/frames/f_{n:04d}.jpg")
b = cv2.imread(p + "_beauty.png", cv2.IMREAD_UNCHANGED)
ids = cv2.imread(p + "_ids.png", cv2.IMREAD_UNCHANGED)
h, w = b.shape[:2]
fr = cv2.resize(fr, (w, h), interpolation=cv2.INTER_CUBIC)
a = b[:, :, 3:4] / 255.0
model = (b[:, :, :3] * a + 40 * (1 - a)).astype(np.uint8)
blend = (fr * (1 - 0.5 * a) + b[:, :, :3] * 0.5 * a).astype(np.uint8)
out = fr.copy()
legend = json.load(open(p + "_ids.json"))
for name, (r, g, bl) in legend.items():
    m = (np.abs(ids[:, :, :3].astype(int) - np.array([bl, g, r])).sum(2) < 60) & (
        ids[:, :, 3] > 128
    )
    if m.sum() < 50:
        continue
    cs, _ = cv2.findContours(
        m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )
    cv2.drawContours(out, cs, -1, (bl, g, r), 2)
    ys, xs = np.nonzero(m)
    cv2.putText(
        out,
        name,
        (int(xs.mean()) - 30, int(ys.mean())),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (0, 0, 0),
        4,
    )
    cv2.putText(
        out,
        name,
        (int(xs.mean()) - 30, int(ys.mean())),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (bl, g, r),
        2,
    )
cv2.imwrite(p + "_blend.png", blend)
cv2.imwrite(p + "_outline.png", out)
cv2.imwrite(p + "_model.png", model)
cv2.imwrite(
    p + "_sbs.jpg", np.hstack([fr, model, blend]), [cv2.IMWRITE_JPEG_QUALITY, 88]
)
