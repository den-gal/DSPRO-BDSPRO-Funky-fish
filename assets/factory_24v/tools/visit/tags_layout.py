"""Where the tags go: factory frame, mm. z is the surface a tag lies on. Writes layout.json."""
import json
PITCH = 95.0
tags = []
def strip(first, x, ys, where): tags.extend({"id": first + k, "size": 60, "x": x, "y": y, "z": 37.0, "where": where} for k, y in enumerate(ys))
def sheet(first, cx, cy, where):
    for k in range(6):
        tags.append({"id": first + k, "size": 60, "x": cx + (1 - k // 2) * 90.0, "y": cy + (0.5 - k % 2) * PITCH, "z": 37.0, "where": where})
strip(0, 550, (-200, -105, -10), "table, behind the factory")
strip(3, 550, (150, 245, 340), "table, behind the factory")
strip(6, -765, (340, 245, 150), "table, in front, left of the handle")
strip(9, -765, (-150, -245, -340), "table, in front, right of the handle")
sheet(12, 250, 640, "neighbour table, whole sheet")
sheet(18, -350, 640, "neighbour table, whole sheet")
small = [(30, -450, -170, 66, "front plate"), (31, -610, -200, 66, "front plate"), (32, -250, -335, 63, "tray, beside the white disc"),
         (33, 430, 300, 63, "tray, back left corner"), (34, 430, 170, 63, "tray, back left corner"),
         (35, -90, -120, 63, "tray, between gripper and warehouse"), (36, -90, 70, 63, "tray, between gripper and warehouse")]
tags.extend({"id": i, "size": 35, "x": x, "y": y, "z": z, "where": w} for i, x, y, z, w in small)
json.dump({"ids": [t["id"] for t in tags], "tags": tags}, open("layout.json", "w"), indent=1)
