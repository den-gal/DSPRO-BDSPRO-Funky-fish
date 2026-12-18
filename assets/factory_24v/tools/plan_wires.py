"""Plan the single wires: from a plug on each part, down past the part to the plate, along free plate to the end of
the station's colour cable. Uses scene.npz of scene_cache.py. Writes wire_plan.txt (Python data for cables.py).

blender -b -P plan_wires.py      (Blender only for mathutils BVH)
"""
import heapq
import math
import random
import sys

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, "./assets/factory_24v")
WORK = "/dev/shm/factory_24v_work/cables/"
data = np.load(WORK + "scene.npz", allow_pickle=True)
tree = BVHTree.FromPolygons(data["verts"].tolist(), data["tris"].tolist(), all_triangles=True)
H = data["height"]
X0, Y0, STEP = data["axes"]
NY, NX = H.shape
R = 0.75

# Where the colour cable of each station ends (cables.py STATION_ENDS); wires go there.
from parts import cables  # noqa: E402

ENDS = cables.STATION_ENDS


def station_of(name, box):
    if name.startswith("MPO") and box[5] > 200 and box[0] < 130:
        return "SSC"
    for tag in ("HBW", "VGR", "DPS", "MPO", "SLD"):
        if name.startswith(tag):
            return tag
    return None


def cell(x, y):
    return int(round((x - X0) / STEP)), int(round((y - Y0) / STEP))


def height(x, y):
    i, j = cell(x, y)
    if 0 <= i < NX and 0 <= j < NY:
        return float(H[j, i])
    return 1e9


# Cost of a cell to lie on: flat plate or tray (and the boards) cheap, low rails dear, anything taller no.
cost = np.full(H.shape, np.inf)
cost[H <= 72.6] = 1.0
cost[(H > 72.6) & (H <= 93.0)] = 8.0
# Wires keep to the station plates; the bare tray between them only where they must cross.
# Plates have holes; a cell belongs to a plate when something within 6 mm is at plate height.
MX = np.zeros_like(H)
for dj in (-2, -1, 0, 1, 2):
    for di in (-2, -1, 0, 1, 2):
        MX = np.maximum(MX, np.roll(np.roll(H, dj, 0), di, 1))
# Third pass rule: no wire on the bare tray.
cost[MX < 66.0] = np.inf
# Keep a wire a cell away from walls: a free cell next to a blocked one costs more.
blocked = ~np.isfinite(cost)
near = np.zeros_like(blocked)
for dj in (-1, 0, 1):
    for di in (-1, 0, 1):
        near |= np.roll(np.roll(blocked, dj, 0), di, 1)
cost[near & np.isfinite(cost)] *= 2.5


def clear_polyline(points, radius=R + 2.2, skip_start=4.0, skip_end=2.0, hug=None):
    """No mesh closer than radius; with hug, every sample also within hug mm of a mesh (the wire follows a frame)."""
    total = sum((b - a).length for a, b in zip(points, points[1:]))
    at = 0.0
    for a, b in zip(points, points[1:]):
        seg = (b - a).length
        n = max(1, int(seg / 1.5))
        for k in range(n + 1):
            p = a.lerp(b, k / n)
            s = at + seg * k / n
            if s < skip_start or s > total - skip_end:
                continue
            if tree.find_nearest(p, radius)[0] is not None:
                return False
            if hug is not None and tree.find_nearest(p, hug)[0] is None:
                return False
        at += seg
    return True


_fields = {}


def field(goals):
    """Dijkstra from the goal cells: cost to a goal from every cell, and the next cell towards it."""
    key = tuple(goals)
    if key in _fields:
        return _fields[key]
    dist = np.full(H.shape, np.inf)
    nxt = {}
    heap = []
    for gi, gj in goals:
        dist[gj, gi] = 0.0
        heap.append((0.0, (gi, gj)))
    heapq.heapify(heap)
    while heap:
        d, (ci, cj) = heapq.heappop(heap)
        if d > dist[cj, ci]:
            continue
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            ni, nj = ci + di, cj + dj
            if not (0 <= ni < NX and 0 <= nj < NY):
                continue
            c = cost[nj, ni]
            if not np.isfinite(c):
                continue
            nd = d + c * math.hypot(di, dj)
            if nd < dist[nj, ni]:
                dist[nj, ni] = nd
                nxt[(ni, nj)] = (ci, cj)
                heapq.heappush(heap, (nd, (ni, nj)))
    _fields[key] = (dist, nxt)
    return _fields[key]


def astar(start, goals):
    dist, nxt = field(goals)
    i, j = start
    if not np.isfinite(dist[j, i]):
        return None, None
    path = [start]
    while path[-1] in nxt:
        path.append(nxt[path[-1]])
    return path, float(dist[j, i])


def simplify(cells):
    """Keep turning points; drop cells on straight runs whose every cell is as free as its ends.

    Cells above the plates (rails, low parts) are all kept, with their height, so the wire lies over them.
    """
    pts = [Vector((X0 + i * STEP, Y0 + j * STEP)) for i, j in cells]
    high = [cost[j, i] > 3.0 for i, j in cells]
    out = [pts[0]]
    anchor = 0
    for k in range(1, len(pts)):
        if high[k]:
            if k % 2 == 0 or not high[k - 1]:
                h = height(pts[k].x, pts[k].y)
                out.append(Vector((pts[k].x, pts[k].y, h + R + 1.0)))
            anchor = k
            continue
        if k - anchor < 2:
            continue
        a, b = pts[anchor], pts[k]
        ok = True
        n = int((b - a).length / (STEP / 2)) + 1
        for t in range(n + 1):
            p = a.lerp(b, t / n)
            i, j = cell(p.x, p.y)
            if not np.isfinite(cost[j, i]) or cost[j, i] > 1.0:
                ok = False
                break
        if not ok or (b - a).length > 40.0:
            out.append(pts[k - 1])
            anchor = k - 1
    out.append(pts[-1])
    return out


chance = random.Random(560840)
plan = []
skipped = []
counts = {}
for name, *bb in data["boxes"]:
    bb = [float(v) for v in bb]
    station = station_of(name, bb)
    # Parts on the warehouse crane carriage move (joints.py); their cables hang in a chain we do not draw.
    if station is None or any(tag in name for tag in ("CraneArm", "CranArm", "CraneVertical")):
        continue
    lo, hi = Vector(bb[:3]), Vector(bb[3:])
    centre = (lo + hi) / 2
    # Plug candidates: on top and on the four sides of the part's box, 3.5 mm out (half a plug).
    candidates = [(Vector((centre.x, centre.y, hi.z + 3.0)), Vector((0, 0, 1)))]
    for normal in (Vector((1, 0, 0)), Vector((-1, 0, 0)), Vector((0, 1, 0)), Vector((0, -1, 0))):
        half = Vector(((hi.x - lo.x) / 2, (hi.y - lo.y) / 2, 0))
        p = centre + Vector((normal.x * (half.x + 3.0), normal.y * (half.y + 3.0), (hi.z - lo.z) * 0.2))
        candidates.append((p, normal))
    ends = ENDS[station]
    goal_cells = []
    for end in ends:
        ei, ej = cell(end[0], end[1])
        goal_cells.append((ei, ej))
    best = None
    for plug, normal in candidates:
        out_dir = normal if normal.z == 0 else None
        for radius in (8.0, 12.0, 16.0, 22.0, 30.0, 42.0, 56.0, 72.0):
            for k in range(16):
                ang = 2 * math.pi * k / 16
                d = Vector((plug.x + radius * math.cos(ang), plug.y + radius * math.sin(ang)))
                h = height(d.x, d.y)
                i, j = cell(d.x, d.y)
                if not (0 <= i < NX and 0 <= j < NY) or cost[j, i] > 3.0:
                    continue
                ground = Vector((d.x, d.y, max(h, float(MX[j, i]) if MX[j, i] <= 72.6 else h) + R + 0.8))
                first = plug + (out_dir * 7.0 if out_dir is not None else Vector((0, 0, 6.0)))
                over = Vector((d.x, d.y, max(first.z, ground.z + 10.0)))
                poly = [plug, first, over, ground]
                if not clear_polyline(poly, hug=18.0):
                    continue
                path, g = astar((i, j), goal_cells)
                if path is None:
                    continue
                score = sum((b - a).length for a, b in zip(poly, poly[1:])) + g * STEP
                if best is None or score < best[0]:
                    best = (score, poly, path)
            if best is not None and best[0] < 2.5 * radius + 400:
                break
        # first plug face that works is good enough when it is short
        if best is not None and best[0] < 300:
            break
    direct = min((Vector(e[:2]) - centre.xy).length for e in ends)
    if best is None or best[0] > 1.6 * direct + 120.0:
        # Third pass rule: a wire without a short supported route is dropped, not flown.
        skipped.append(name)
        continue
    if False:
        # No short way along the plate: the wire hangs from the part to the end of the colour cable.
        air = None
        for plug, normal in candidates:
            first = plug + (normal * 7.0 if normal.z == 0 else Vector((0, 0, 6.0)))
            for end in sorted(ends, key=lambda e: (Vector(e[:2]) - centre.xy).length):
                e = Vector(end) + Vector((0, 0, 3.0))
                for drop in (0.0, 15.0, 30.0, -15.0, -40.0, 60.0):
                    for bow in (0.0, 25.0, -25.0, 50.0, -50.0, 80.0, -80.0):
                        run = e - first
                        side = Vector((-run.y, run.x, 0.0))
                        side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
                        pts = [plug, first]
                        for k in range(1, 6):
                            t = k / 6
                            bend = 4 * t * (1 - t)
                            pts.append(first + run * t - Vector((0, 0, drop * bend)) + side * bow * bend)
                        pts.append(e)
                        if all(p.z > height(p.x, p.y) + R for p in pts[2:-1]) and clear_polyline(pts, radius=R + 0.1, skip_start=6.0, skip_end=8.0):
                            air = pts
                            break
                    if air:
                        break
                if air:
                    break
            if air:
                break
        if air is None:
            skipped.append(name)
            continue
        copies = 2 if ("Encoder" in name or "SmartController" in name or "MiniMotor" in name or station in ("VGR", "DPS", "SSC")) else 1
        for copy in range(copies):
            jitter = Vector((chance.uniform(-1.5, 1.5), chance.uniform(-1.5, 1.5), 0.0)) if copy else Vector()
            pts = [tuple(round(c, 1) for c in (p + jitter)) for p in air]
            counts[station] = counts.get(station, 0) + 1
            plan.append((station, name.split(".")[0] + ("_b" if copy else ""), name, pts))
        continue
    _, poly, path = best
    ground = simplify(path)
    end = ends[goal_cells.index(path[-1])]
    # Encoder motors and the NFC reader have two cables (motor and signal), the rest one.
    copies = 2 if ("Encoder" in name or "SmartController" in name or "MiniMotor" in name or station in ("VGR", "DPS", "SSC")) else 1
    for copy in range(copies):
        jitter = Vector((chance.uniform(-1.5, 1.5), chance.uniform(-1.5, 1.5), 0.0)) if copy else Vector()
        dense = [poly[0]]
        for a, b in zip(poly, poly[1:]):
            n = max(1, int((b - a).length / 10.0))
            dense += [a.lerp(b, k / n) for k in range(1, n + 1)]
        pts = [tuple(round(c, 1) for c in (p + jitter)) for p in dense]
        pts += [tuple(round(c, 1) for c in ((q + jitter) if len(q) == 3 else (q + jitter.xy))) for q in ground[1:-1]]
        pts.append(tuple(round(float(c), 1) for c in end))
        counts[station] = counts.get(station, 0) + 1
        plan.append((station, name.split(".")[0] + ("_b" if copy else ""), name, pts))
with open(WORK + "wire_plan.txt", "w") as f:
    for station, label, cad, pts in plan:
        f.write(f"    ({station!r}, {label!r}, {cad!r}, {pts!r}),\n")
print("PLAN", counts, "skipped", skipped)
