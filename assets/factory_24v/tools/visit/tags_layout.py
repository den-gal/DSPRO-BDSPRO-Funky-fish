"""Where the tags go: factory frame, mm. z is the surface a tag lies on. Writes layout.json, with the camera of the
pan-tilt unit at the poses of POSES, for tags_mock.py (Blender has no OpenCV).
uv run --group model python tags_layout.py, in a scratch folder"""
import json
import sys
from pathlib import Path

MODEL = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(MODEL), str(MODEL / "verify")]
import cameras
import layout

BOARD, PLATE = layout.BOARD_TOP, layout.CONTROL_PLATE_TOP
# Reported degrees (i/ptu/pos) at which the camera can read tag 35. At home (9, -6) it sees no tag.
POSES = {"tags_camera": (35, -35)}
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
# On free places of the model. Stations and cables hide the tray from the pan-tilt camera: 35 lies at the one
# place where it can read a tag (render shrunk to 320 x 240 and given to the detector of OpenCV).
small = [(30, -450, -230, PLATE, "plate under the PLC"), (31, -620, -180, PLATE, "plate under the PLC"), (32, -250, -335, BOARD, "tray, beside the white disc"),
         (33, 430, 300, BOARD, "tray, back left corner"), (34, 430, 170, BOARD, "tray, back left corner"),
         (35, -90, -80, BOARD, "tray, between gripper and warehouse"), (36, -60, -180, BOARD, "tray, between gripper and warehouse")]
tags.extend({"id": i, "size": 35, "x": x, "y": y, "z": z, "where": w} for i, x, y, z, w in small)
rig = cameras.load(cameras.RIG)
views = {}
for name, (pan, tilt) in POSES.items():
    camera = cameras.at(rig, pan, tilt)
    views[name] = {"eye": cameras.eye(camera).tolist(), "rotation": cameras.rotation(camera).tolist(), "fx": camera["fx"], "size": [camera["W"], camera["H"]]}
Path("layout.json").write_text(json.dumps({"ids": [t["id"] for t in tags], "tags": tags, "views": views}, indent=1))
