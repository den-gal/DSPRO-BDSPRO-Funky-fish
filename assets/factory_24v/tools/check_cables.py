"""Blender: check every cable route of parts/cables.py against the cached scene (scene.npz of scene_cache.py).

Prints per route the stretches that come closer to a mesh than the cable's half size (collisions), and for flat
cables the stretches that float more than FLOAT mm above what is below them.
"""
import bisect
import sys

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, "./assets/factory_24v")
from parts import cables  # noqa: E402

WORK = "/dev/shm/factory_24v_work/cables/"
data = np.load(WORK + "scene.npz", allow_pickle=True)
owners, starts = list(data["owners"]), list(data["starts"])
tree = BVHTree.FromPolygons(data["verts"].tolist(), data["tris"].tolist(), all_triangles=True)
only = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv and len(sys.argv) > sys.argv.index("--") + 1 else ""
FLOAT = 8.0
END_SKIP = 10.0


def owner(face):
    return owners[bisect.bisect_right(starts, face) - 1]


total_hits = 0
bad_routes = []
for route, line in cables.layout(None):
    if only and only not in route.name:
        continue
    flat = route.kind == "ribbon"
    half = 0.5 * cables.RIBBON_THICKNESS if flat else 2.0 * route.size if route.kind == "pair" else route.size
    s = [0.0]
    for a, b in zip(line, line[1:]):
        s.append(s[-1] + (b - a).length)
    hits, floats = [], []
    for p, at in zip(line, s):
        if at < END_SKIP or at > s[-1] - END_SKIP:
            continue
        found = tree.find_nearest(p, half - 0.15)
        if found[0] is not None:
            hits.append((at, owner(found[2]), tuple(round(c) for c in p)))
        if flat:
            down = tree.ray_cast(p, Vector((0, 0, -1)))
            ground = down[0].z if down[0] is not None else 0.0
            gap = p.z - half - max(ground, cables.support(p.x, p.y) if False else ground)
            if gap > FLOAT:
                floats.append((at, round(gap), tuple(round(c) for c in p)))

    def groups(items):
        out, cur = [], []
        for item in items:
            if cur and item[0] - cur[-1][0] > 3.0:
                out.append(cur)
                cur = []
            cur.append(item)
        if cur:
            out.append(cur)
        return out

    if hits or floats:
        bad_routes.append(route.name)
        print(f"ROUTE {route.name} len {s[-1]:.0f}: hits {len(hits)} floats {len(floats)}")
        for g in groups(hits):
            print(f"   HIT {g[0][0]:.0f}..{g[-1][0]:.0f} at {g[len(g)//2][2]} {sorted({x[1] for x in g})[:3]}")
        for g in groups(floats):
            print(f"   FLOAT {g[0][0]:.0f}..{g[-1][0]:.0f} at {g[len(g)//2][2]} gap {max(x[1] for x in g)}")
    total_hits += len(hits)
print("TOTAL hit samples", total_hits, "bad routes", len(bad_routes))
