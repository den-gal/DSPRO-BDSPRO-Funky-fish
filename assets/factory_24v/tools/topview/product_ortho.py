"""Board plane of the product photo as a top view, 1 px = 1 mm, with the model's plates drawn in.
Only what lies ON the board is true to place; anything higher is smeared away from the camera (toward +X, +Y)."""

import json, sys
import cv2, numpy as np

im = cv2.imread("/dev/shm/factory_24v_work/ref/product_560841/560841_model.jpg")
X0, X1, Y0, Y1 = -675.0, 465.0, -367.0, 373.0
left, near, right = (6.0, 720.0), (865.5, 1480.5), (1913.75, 444.4)
for tag, slope in (("a", 0.30), ("b", 0.37)):
    # far corner: back-left edge (slope -0.468 through the left corner) cut with the back-right edge
    x = (720.0 + 0.468 * 6.0 - right[1] + slope * right[0]) / (slope + 0.468)
    far = (x, 720.0 - 0.468 * (x - 6.0))
    M = 40  # margin, mm

    def to_px(wx, wy):
        return (
            Y1 - wy + M,
            X1 - wx + M,
        )  # image right = -Y, image down = -X, as in the video pictures

    H = cv2.getPerspectiveTransform(
        np.float32([left, near, right, far]),
        np.float32([to_px(X0, Y1), to_px(X0, Y0), to_px(X1, Y0), to_px(X1, Y1)]),
    )
    out = cv2.warpPerspective(
        im,
        H,
        (int(Y1 - Y0 + 2 * M), int(X1 - X0 + 2 * M)),
        flags=cv2.INTER_CUBIC,
        borderValue=(255, 255, 255),
    )
    clean = out.copy()
    for gx in range(-650, 451, 50):
        p, q = to_px(gx, Y1), to_px(gx, Y0)
        cv2.line(out, (int(p[0]), int(p[1])), (int(q[0]), int(q[1])), (0, 200, 0), 1)
        cv2.putText(out, str(gx), (2, int(p[1]) + 4), 0, 0.4, (0, 120, 0), 1)
    for gy in range(-350, 351, 50):
        p, q = to_px(X1, gy), to_px(X0, gy)
        cv2.line(out, (int(p[0]), int(p[1])), (int(q[0]), int(q[1])), (0, 200, 0), 1)
        cv2.putText(out, str(gy), (int(p[0]) - 12, 12), 0, 0.4, (0, 120, 0), 1)
    for b in json.load(open(__file__.rsplit("/", 1)[0] + "/boxes.json")):
        p, q = to_px(b["x"][1], b["y"][1]), to_px(b["x"][0], b["y"][0])
        cv2.rectangle(
            out,
            (int(p[0]), int(p[1])),
            (int(q[0]), int(q[1])),
            tuple(b.get("colour", [255, 0, 0])),
            2,
        )
        cv2.putText(
            out,
            b["name"],
            (int(p[0]) + 4, int(p[1]) + 16),
            0,
            0.5,
            tuple(b.get("colour", [255, 0, 0])),
            1,
        )
    cv2.imwrite(f"ortho_{tag}.jpg", out)
    cv2.imwrite(f"ortho_{tag}_clean.png", clean)
    print(tag, "far corner", np.round(far, 1))
