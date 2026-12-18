"""ASCII free-space maps from the cached scene. blender -b -P probe.py -- x0 x1 y0 y1 cell z1 [z2 ...]
'#' = a CAD/part surface within 3 mm of the cell centre, '.' = free. Rows from +Y (top) to -Y."""
import sys

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

args = [float(a) for a in sys.argv[sys.argv.index("--") + 1 :]]
x0, x1, y0, y1, cell, *zs = args
data = np.load("/dev/shm/factory_24v_work/pneumatics/scene_cache.npz", allow_pickle=True)
tree = BVHTree.FromPolygons(data["verts"].tolist(), data["polys"].tolist(), all_triangles=True)
xs = np.arange(x0, x1 + 0.1, cell)
ys = np.arange(y1, y0 - 0.1, -cell)
for z in zs:
    print(f"MAP z={z:.0f}  x {x0:.0f}..{x1:.0f} (cols every {cell:.0f}), y {y1:.0f} (top) .. {y0:.0f}")
    print("MAP       " + "".join(str(int(abs(x)) // 10 % 10) if int(x) % 50 == 0 else " " for x in xs))
    for y in ys:
        row = "".join("#" if tree.find_nearest(Vector((x, y, z)), 3.0)[0] is not None else "." for x in xs)
        print(f"MAP {y:6.0f} {row}")
