"""One PNG per tag of layout.json (AprilTag 36h11, white border), for tags_mock.py. Run in the folder of layout.json."""
import json

import cv2

d = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)
for i in json.load(open("layout.json"))["ids"]:
    cv2.imwrite(f"tag_{i}.png", cv2.copyMakeBorder(cv2.aruco.generateImageMarker(d, i, 8 * 40), 40, 40, 40, 40, cv2.BORDER_CONSTANT, value=255))
