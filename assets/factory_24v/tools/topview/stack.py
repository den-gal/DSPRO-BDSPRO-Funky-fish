"""Median of video frames registered to frame 43 (ORB homography), at 2x: moving cranes and noise drop out.
Writes frames/f_9043.jpg-like file stack43.png (1152 x 2048) and mean-sharp stack."""

import cv2, numpy as np

FR = "/dev/shm/factory_24v_work/ref/video/frames/f_%04d.jpg"
ref = cv2.imread(FR % 43)
g0 = cv2.cvtColor(ref, cv2.COLOR_BGR2GRAY)
orb = cv2.ORB_create(6000)
k0, d0 = orb.detectAndCompute(g0, None)
bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
U = np.diag([2.0, 2.0, 1.0])
acc = []
for n in range(1, 248, 3):
    img = cv2.imread(FR % n)
    if img is None:
        continue
    k1, d1 = orb.detectAndCompute(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), None)
    m = bf.match(d1, d0)
    a = np.float32([k1[x.queryIdx].pt for x in m])
    b = np.float32([k0[x.trainIdx].pt for x in m])
    H, mask = cv2.findHomography(a, b, cv2.RANSAC, 1.5)
    if H is None or mask.sum() < 400:
        print(n, "skip", 0 if mask is None else int(mask.sum()))
        continue
    acc.append(cv2.warpPerspective(img, U @ H, (1152, 2048), flags=cv2.INTER_LANCZOS4))
print(len(acc), "frames")
s = np.stack(acc)
cv2.imwrite("stack43.png", np.median(s, 0).astype(np.uint8))
