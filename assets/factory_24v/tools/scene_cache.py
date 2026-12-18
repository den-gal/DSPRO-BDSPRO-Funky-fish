"""Blender: build every part but cables, cache triangles (factory frame, mm), component boxes and a height map.

blender -b -P scene_cache.py
"""
import re
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, "./assets/factory_24v")
import build  # noqa: E402
import kit  # noqa: E402

OUT = "/dev/shm/factory_24v_work/cables/scene.npz"
others = tuple(p for p in build.PARTS if p != "cables")
factory, _ = build.build(build.SOURCE, build.CAMERA_STATION, others)
bpy.context.view_layer.update()
to_factory = factory.matrix_world.inverted()

PATTERN = re.compile(
    r"(MiniMotor|EncoderMotor|MiniSwitch|LightBarriersLED|PhotoTransistor|OpticalColorSensor|EnvironmentalSensor|PhotoResistor|Blinker|LEDGreen|LEDOrange|LEDRed|SmartController|SawMotor)"
)
verts_all, tris_all, owners, starts = [], [], [], []
offset = 0
boxes = []
for obj in factory.children_recursive:
    base_name = obj.name.split(".")[0]
    if PATTERN.search(base_name) and "Gear" not in base_name:
        parent = obj.parent
        nested = False
        while parent is not None:
            if PATTERN.search(parent.name.split(".")[0]) and "Gear" not in parent.name:
                nested = True
            parent = parent.parent
        if not nested:
            pts = []
            for o in (obj, *obj.children_recursive):
                if o.type == "MESH" and len(o.data.vertices):
                    co = np.empty(len(o.data.vertices) * 3)
                    o.data.vertices.foreach_get("co", co)
                    co = co.reshape(-1, 3)
                    m = np.array(to_factory @ o.matrix_world)
                    pts.append((co @ m[:3, :3].T + m[:3, 3]) / kit.MM)
            if pts:
                p = np.concatenate(pts)
                boxes.append((obj.name, *p.min(0), *p.max(0)))
    if obj.type != "MESH" or not len(obj.data.polygons):
        continue
    mesh = obj.data
    co = np.empty(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    m = np.array(to_factory @ obj.matrix_world)
    co = (co @ m[:3, :3].T + m[:3, 3]) / kit.MM
    mesh.calc_loop_triangles()
    tri = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int64)
    mesh.loop_triangles.foreach_get("vertices", tri)
    tri = tri.reshape(-1, 3) + offset
    starts.append(sum(len(t) for t in tris_all))
    owners.append(obj.name)
    verts_all.append(co)
    tris_all.append(tri)
    offset += len(co)
verts = np.concatenate(verts_all)
tris = np.concatenate(tris_all)
tree = BVHTree.FromPolygons(verts.tolist(), tris.tolist(), all_triangles=True)
STEP = 3.0
xs = np.arange(-675.0, 465.0, STEP)
ys = np.arange(-367.0, 373.0, STEP)
h = np.zeros((len(ys), len(xs)), dtype=np.float32)
for j, y in enumerate(ys):
    for i, x in enumerate(xs):
        hit = tree.ray_cast(Vector((x, y, 700.0)), Vector((0, 0, -1)))
        h[j, i] = hit[0].z if hit[0] is not None else 0.0
np.savez(
    OUT,
    verts=verts,
    tris=tris,
    owners=np.array(owners, dtype=object),
    starts=np.array(starts),
    boxes=np.array(boxes, dtype=object),
    height=h,
    axes=np.array([xs[0], ys[0], STEP]),
)
for b in boxes:
    print("BOX", b[0], [round(float(v)) for v in b[1:]])
print("CACHE DONE", len(tris), "tris", len(boxes), "components")
