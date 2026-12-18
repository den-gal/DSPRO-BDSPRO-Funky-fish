"""Collision and bend check of the hoses of parts/pneumatics.py against the CAD stations.

blender -b -P check_hoses.py [-- ROUTE_SUBSTRING]
Prints, per route: the stretches where the hose centre line comes closer than CLEAR mm to a CAD mesh
(with the CAD object), and the smallest bend radius.
"""
import bisect
import importlib
import math
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

REPO = "."
sys.path.insert(0, REPO + "/assets/factory_24v")
import build  # noqa: E402
import kit  # noqa: E402

pn = importlib.import_module("parts.pneumatics")
args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
only = next((a for a in args if not a.startswith("--")), "")
CLEAR = pn.HOSE_RADIUS + 0.3
END_SKIP = 14.0  # mm at each end where the hose sits on its nipple and touches its part by design

import os
CACHE = "/dev/shm/factory_24v_work/pneumatics/scene_cache.npz"
if os.path.exists(CACHE) and "--rebuild" not in args:
    data = np.load(CACHE, allow_pickle=True)
    verts, polys, owners, starts = data["verts"], data["polys"], list(data["owners"]), list(data["starts"])
else:
    others = tuple(p for p in build.PARTS if p != "pneumatics")
    factory, _ = build.build(build.SOURCE, build.CAMERA_STATION, others, 0.0)
    bpy.context.view_layer.update()
    to_factory = factory.matrix_world.inverted()

    def _ancestors(obj):
        while obj is not None:
            yield obj
            obj = obj.parent


    verts_all, polys_all, owners, starts = [], [], [], []
    offset = 0
    for obj in factory.children_recursive:
        if any(a.name == "PNEUMATICS" for a in _ancestors(obj)):
            continue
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
        starts.append(sum(len(p) for p in polys_all))
        owners.append(obj.name)
        verts_all.append(co)
        polys_all.append(tri)
        offset += len(co)
    verts = np.concatenate(verts_all)
    polys = np.concatenate(polys_all)
    np.savez(CACHE, verts=verts, polys=polys, owners=np.array(owners, dtype=object), starts=np.array(starts))
print(f"BVH over {len(polys)} triangles of {len(owners)} objects")
tree = BVHTree.FromPolygons(verts.tolist(), polys.tolist(), all_triangles=True)


def owner(face: int) -> str:
    return owners[bisect.bisect_right(starts, face) - 1]


def length_along(path):
    acc = [0.0]
    for a, b in zip(path, path[1:]):
        acc.append(acc[-1] + (b - a).length)
    return acc


bad_total = 0
for route in pn.ROUTES:
    if only and only not in route.name:
        continue
    path = pn.centre_line(route)
    s = length_along(path)
    total = s[-1]
    hits = []
    for p, at in zip(path, s):
        if at < END_SKIP or at > total - END_SKIP:
            continue
        found = tree.find_nearest(p, CLEAR)
        if found[0] is not None:
            hits.append((at, found[3], owner(found[2]), tuple(round(c) for c in p)))
    rmin, rat = 1e9, 0.0
    for i in range(3, len(path) - 3):
        a, b, c = path[i - 2], path[i], path[i + 2]
        ab, bc, ca = (b - a).length, (c - b).length, (a - c).length
        area2 = (b - a).cross(c - a).length
        if area2 > 1e-9 and END_SKIP < s[i] < total - END_SKIP:
            r = ab * bc * ca / (2 * area2)
            if r < rmin:
                rmin, rat = r, s[i]
    print(f"ROUTE {route.name}: length {total:.0f} mm, min bend R {rmin:.1f} at {rat:.0f}, collisions {len(hits)}")
    # Group hits into stretches
    group = []
    for h in hits + [None]:
        if h is not None and group and h[0] - group[-1][0] <= 2.0:
            group.append(h)
            continue
        if group:
            objs = sorted({g[2] for g in group})
            print(f"   HIT s={group[0][0]:.0f}..{group[-1][0]:.0f} at {group[len(group)//2][3]} min d {min(g[1] for g in group):.1f} objs {objs[:4]}")
        group = [h] if h is not None else []
    bad_total += len(hits)
print(f"TOTAL collision samples {bad_total}")
