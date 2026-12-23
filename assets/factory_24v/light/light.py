"""Puts the light of the room on the model: from the part files of build.py to the web parts that the page loads.

    assets/factory_24v/optimise.sh [--draft] [--keep-light]          (finds Blender and the node packages, then runs this)

The page cannot trace light while somebody turns the factory. Here Cycles does it once, with shadows, bounces and all,
and every corner of the model remembers how much arrives. What each step does is in docs/factory_model/light.md:

1. The CAD parts lose the triangles that no screen shows (simplify.mjs). Everything that moves together becomes one mesh
   (soup.py), and what no eye can reach is left out.
2. Large faces are cut finer where the light bends, until straight lines between the corners follow it.
3. Cycles traces the light at points on all faces (bake.py), and the corners take what fits these points best (fit.py).
4. Two grids say what light a moving thing meets on its way (probes) and what a glossy face mirrors (near.py).
5. web.py and pack.mjs write the files, and check.mjs loads them as the page does.
"""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bricks
import charts
import edges
import fit
import near
import probes
import soup as soups
import strip
import web

HERE = Path(__file__).resolve().parent
JOINTS = HERE.parent / "joints.json"
MODEL = HERE.parents[2] / "factory_models" / "factory_24v"
# How far a surface of these may move to save triangles, in metres: a third of a pixel when a station fills the picture. The
# other parts are drawn by scripts and lean already, and their thin tubes would suffer first.
MAY_MOVE = dict.fromkeys(("dps", "hbw", "mpo", "sld", "ssc", "vgr"), 0.0001)
# No edge is longer than this before the light is known (m), and none becomes shorter than this for its sake.
FIRST_EDGE, LAST_EDGE = 0.030, 0.0022
# How much of itself the light at a point is off after one ray; it shrinks with the root of their number.
NOISE = 0.75
# What the page's grid of neighbours is too coarse to see, in metres: this much of the mirror light is hidden in the corners.
CLOSE = 0.008
# Share of white that a corner may be off, as a screen shows it; and how sure that must be, in standard deviations.
VISIBLE, SURE = 0.010, 3.0
# The ground that the page draws takes light and shadow, but what comes back from below is what lay around the real factory
# (the faces ground_* of light.json, just under it): so all other rays go through.
FLOOR = {"colour": [0.0, 0.0, 0.0], "metallic": 0.0, "roughness": 0.9, "emissive": [0, 0, 0], "emission": 1.0, "transmission": 1.0}
FLOOR_HALF, FLOOR_LOW = 3.0, -0.0005
# What is no higher than this above the ground stands on it; and how far from its sides the ground has a line of corners (m).
FOOT = 0.03
FROM_CASE = np.array([0, 0.006, 0.013, 0.022, 0.035, 0.055, 0.09, 0.15, 0.25, 0.4, 0.65, 1.0, 1.6])
# Triangles smaller than this (m2) may be missed by all rays although they can be seen.
SMALL = 2e-6
# So little light of a section of the lamp says nothing about how much of it can be seen.
DIM = 0.004
# Prints and films lie a hair above what they are printed on. Its corners under them would get no light, and a dark seam would show
# around each print: so light goes through these colours.
THIN = ("print_", "logo_", "sticker_", "case_label", "plc_print", "board_print", "patch_print", "ribbon_print", "screen_ink")
# The lamps of the light barriers light the bricks near them (photos 1 and 3). Their colour, and its radiance in the bake: compared by
# eye with photo 3, a factor of two shows. What is farther from them than this (metres) gets nothing.
BEAM, BEAM_RADIANCE, BEAM_REACH = "led_white", 800.0, 0.2
# What has edges that show as thin lights in photos 1 to 3. Cables, boards, connectors, foam and white housings show none, and between
# the ribs of the belts and the steps of the case lines would lie side by side.
LINED, NOT_LINED = ("ft_", "aluminium_profile", "steel", "plc_", "pi_plastic", "compressor", "valve_frame"), ("ft_black_belt",)
# The crane of the warehouse and the gripper: large enough that the page moves their shadows.
BIG = ("hbw_travel", "vgr_rotate")
# What Blender runs, and what it asks of each colour. The rest is only what the page mirrors, or what glows there.
IN_BLENDER = ("bake.py", "charts.py", "rig.py", "strip.py")
LIT_BY = ("colour", "metallic", "roughness", "transmission")


class Baker:
    """Runs bake.py, and keeps what it found: a run that failed later, or that changed only the last steps, traces nothing twice."""

    def __init__(self, blender: str | None, work: Path, materials: dict, threads: int) -> None:
        """blender: None to trace nothing, only to give what a run before has found."""
        self.blender, self.work, self.materials, self.threads = blender, work, materials, threads

    def __call__(self, name: str, ask: str, samples: int, soup: soups.Soup, size: np.ndarray, sections: list[int] | None = None, reach: float | None = None, beams: dict[str, list[float]] | None = None, **more: np.ndarray) -> np.ndarray:
        """One row for each point of the triangles that are there, in the order of charts.py. sections: only these of the lamp
        and no bounces. reach: how far "close" looks. beams: only the light of what has these colours, and their radiance."""
        given, job, out, known = (self.work / f"{name}{end}" for end in (".npz", ".json", ".npy", ".key"))
        limit = {key: value for key, value in (("reach", reach), ("beams", beams)) if value is not None}
        # Without bounces no colour matters, and what hides a point has nothing to do with the room: a new colour or lamp must not
        # cost those rays again.
        matters = self.materials if ask == "light" and sections is None else {name: look["transmission"] for name, look in self.materials.items()}
        code = [(HERE / file).read_text() for file in IN_BLENDER]
        wanted = json.dumps({"ask": ask, "samples": samples, "sections": sections, "materials": matters, "room": room_for(ask, sections, beams), "code": code, **limit})
        arrays = {**soup.arrays(), "size": size.astype(np.uint8), **more}
        key = hashlib.sha256(wanted.encode())
        for array in arrays.values():
            key.update(np.ascontiguousarray(array))
        if not (out.exists() and known.exists() and known.read_text() == key.hexdigest()):
            if self.blender is None:
                raise SystemExit(f"light: --keep-light traces nothing, and the last run has left no light that fits here ({name}). It broke off, or more than colours has changed")
            known.unlink(missing_ok=True)
            np.savez(given, **arrays, names=json.dumps([soup.colours, soup.meshes]))
            job.write_text(json.dumps({"soup": str(given), "out": str(out), "ask": ask, "samples": samples, "threads": self.threads, "sections": sections, "materials": self.materials, **limit}))
            began = time.time()
            run = subprocess.run([self.blender, "-b", "-P", str(HERE / "bake.py"), "--", str(job)], capture_output=True, text=True, check=False)
            if "BAKE done" not in run.stdout:
                raise RuntimeError(f"{name}: Blender gave no light\n{run.stdout[-3000:]}\n{run.stderr[-3000:]}")
            known.write_text(key.hexdigest())
            given.unlink()
            print(f"  {name}: {ask}, {samples} rays on {(size > 0).sum()} triangles, {time.time() - began:.0f} s", flush=True)
        return np.load(out).astype(np.float32)


def room_for(ask: str, sections: list[int] | None, beams: dict | None) -> dict:
    """What of light.json these rays can meet. A new wall must not cost the light of the lamp again, nor a new word in "about" any."""
    if ask != "light" or beams:
        return {}
    room = strip.read()
    return {key: value for key, value in room.items() if (key != "about" if sections is None else key in ("high", "lamp"))}


def for_light(materials: dict) -> dict:
    return {name: {key: look[key] for key in LIT_BY} for name, look in materials.items()}


def shows(part: Path) -> tuple[str, dict]:
    """What there is to see of a part file: a number for its shapes, and its colours. Not its bytes: another gloss, or another version of
    Blender that lists the same triangles in another order, changes no light."""
    nodes, colours = soups.read_part(part)
    shapes = hashlib.sha256()
    for node in nodes.values():
        shapes.update(json.dumps([node.name, node.parent, node.local.tolist(), node.extras], sort_keys=True).encode())
        for colour, points, normals, faces in node.primitives:
            # The page draws clear plastic in another way, so what becomes clear has more than a new colour.
            shapes.update(f"{colour} {colours[colour]['transmission'] > 0} {len(faces)}".encode())
            shapes.update(np.unique(np.column_stack([points, normals]), axis=0).tobytes())
    return shapes.hexdigest(), colours


def lean(parts: Path, out: Path, node: Path) -> dict:
    """Puts copies of the parts with fewer triangles into out; one whose source has the shapes and colours of last time stays. Returns the
    colours with all that the page wants to know about them."""
    out.mkdir(parents=True, exist_ok=True)
    sources, all_colours = sorted(parts.glob("*.glb")), {}
    for file in out.iterdir():
        if file.stem not in {source.stem for source in sources}:
            file.unlink()
    way = hashlib.sha256(b"".join((HERE / file).read_bytes() for file in ("simplify.mjs", "package.json"))).hexdigest()
    for source in sources:
        made, known, by = out / source.name, out / f"{source.stem}.json", MAY_MOVE.get(source.stem)
        shapes, colours = shows(source)
        all_colours |= colours
        key = json.dumps({"shapes": shapes, "colours": for_light(colours), "simplified": by and [by, way]})
        if made.exists() and known.exists() and known.read_text() == key:
            continue
        known.unlink(missing_ok=True)
        if by is None:
            shutil.copyfile(source, made)
        else:
            print(f"  {source.stem}: {run_node(node, 'simplify.mjs', source.resolve(), made.resolve(), by).strip()}", flush=True)
        known.write_text(key)
    return all_colours


def new_colours(parts: Path, copies: Path) -> dict:
    """The colours of the parts, if nothing else has changed since the last run, whose copies and light stay (--keep-light)."""
    last = {file.stem: json.loads(file.read_text())["shapes"] for file in copies.glob("*.json")}
    if not last:
        raise SystemExit("light: --keep-light keeps the light of a whole run, and there was none yet")
    now = {file.stem: shows(file) for file in parts.glob("*.glb")}
    other = sorted(name for name in last.keys() | now.keys() if name not in now or last.get(name) != now[name][0])
    if other:
        raise SystemExit(f"light: --keep-light is for new colours, but these parts have other shapes than in the last run: {', '.join(other)}")
    return {name: look for _, colours in now.values() for name, look in colours.items()}


def run_node(folder: Path, script: str, *words: object) -> str:
    """Node looks for packages beside the script, so it runs a copy that lies there."""
    beside = folder / script
    beside.write_text((HERE / script).read_text())
    run = subprocess.run(["node", str(beside), *map(str, words)], capture_output=True, text=True, check=False)
    if run.returncode:
        raise RuntimeError(f"{script}: {run.stdout}\n{run.stderr}")
    return run.stdout


def points_for(longest: np.ndarray, steps: tuple[tuple[float, int], ...], most: int) -> np.ndarray:
    return np.select([longest < edge for edge, _ in steps], [n for _, n in steps], most)


def carriers(soup: soups.Soup, nodes: dict[str, soups.Node], moving: set[str]) -> list[str]:
    """For each mesh the nearest node of these that carries it, or "still"."""

    def carrier(name: str | None) -> str:
        while name is not None and name not in moving:
            name = nodes[name].parent if name in nodes else None
        return name or "still"

    return [carrier(mesh["holder"]) for mesh in soup.meshes]


def with_floor(soup: soups.Soup) -> soups.Soup:
    """The ground, as a net whose lines run along the sides of the case and lie close together there. Under the edge the light goes from
    dark to bright within a few centimetres, and corners of any other net would show as a row of dark spots."""
    foot = soup.points[soup.points[:, 1] < soup.points[:, 1].min() + FOOT]
    lines = []
    for axis in (0, 2):
        low, high = foot[:, axis].min(), foot[:, axis].max()
        inside = FROM_CASE[FROM_CASE < (high - low) / 2]
        lines.append(np.unique(np.concatenate([[-FLOOR_HALF, FLOOR_HALF], low - FROM_CASE, high + FROM_CASE, low + inside, high - inside]).clip(-FLOOR_HALF, FLOOR_HALF)))
    x, z = lines
    corners = np.stack([np.repeat(x, len(z)), np.full(len(x) * len(z), FLOOR_LOW), np.tile(z, len(x))], 1)
    first = (np.arange(len(x) - 1)[:, None] * len(z) + np.arange(len(z) - 1)).reshape(-1)
    beside, count, added = first + len(z), len(soup.points), len(corners)
    net = np.concatenate([np.stack([first, first + 1, beside + 1], 1), np.stack([first, beside + 1, beside], 1)])
    return soups.Soup(
        np.concatenate([soup.points, corners]), np.concatenate([soup.normals, np.tile([[0.0, 1.0, 0.0]], (added, 1))]),
        np.concatenate([soup.colour, np.full(added, len(soup.colours))]), np.concatenate([soup.mesh, np.full(added, len(soup.meshes))]),
        np.concatenate([soup.faces, count + net]), [*soup.colours, "floor"],
        [*soup.meshes, {"holder": "FLOOR", "part": "floor", "station": None, "kind": "plain"}])


def seen(soup: soups.Soup, riders: list[str], bake: Baker, samples: int) -> tuple[np.ndarray, np.ndarray]:
    """Which triangles somebody outside can see in some pose, from the front and from behind: some of the CAD is wound the
    wrong way round, and films and ribbons are open sheets. Each carrier is looked at alone, because the others move away."""
    names = ["still", *sorted(set(riders) - {"still"})]
    if len(names) > 512:
        raise RuntimeError("more carriers than places to put them")
    # Side by side with room between them, and near enough to the origin for single precision.
    places = np.stack(np.meshgrid(*[np.arange(8) * 3.0] * 3, indexing="ij"), -1).reshape(-1, 3)
    shift = places[[names.index(rider) for rider in riders]][soup.mesh]
    size = points_for(soups.longest_edge(soup), ((0.004, 1), (0.012, 2)), 3)
    behind = soups.Soup(soup.points, -soup.normals, soup.colour, soup.mesh, soup.faces[:, ::-1], soup.colours, soup.meshes)
    owner, _ = charts.points(size)
    front, back = (without_holes(soup, np.bincount(owner, bake(name, "open", samples, side, size, shift=shift.astype(np.float32))[:, 0], len(size)) > 0)
                   for name, side in (("seen", soup), ("behind", behind)))
    return front, back


def without_holes(soup: soups.Soup, seen: np.ndarray) -> np.ndarray:
    """No ray may have found a small triangle that can be seen, and then the background shines through. So one between others
    that were seen counts too."""
    known = np.zeros(len(soup.points), bool)
    known[soup.faces[seen]] = True
    a, b, c = (soup.points[soup.faces[:, i]] for i in range(3))
    small = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2 < SMALL
    beside = known[soup.faces].sum(1)
    return seen | (beside == 3) | (small & (beside == 2))


def without_lines(soup: soups.Soup, materials: dict) -> np.ndarray:
    """The vertices whose edges get no line (edges.py): all but the bricks, bars and housings, and what glows of these."""
    plain = [name.startswith(LINED) and not name.startswith(NOT_LINED) and materials[name]["transmission"] == 0 and max(materials[name]["emissive"]) == 0 for name in soup.colours]
    return ~np.array(plain)[soup.colour]


def shown(soup: soups.Soup, materials: dict, owner: np.ndarray, light: np.ndarray) -> np.ndarray:
    """About what a screen shows at each point, 0 to 1. A place that gets little light also mirrors little of the room."""
    grey = np.array([np.mean(materials[name]["colour"]) * (1 - materials[name]["metallic"]) for name in soup.colours])
    mirror = np.array([0.04 + 0.6 * materials[name]["metallic"] for name in soup.colours])
    return np.sqrt(np.clip((grey + mirror)[soup.colour[soup.faces[owner, 0]]] * light.mean(1), 0, 1))


def refine(soup: soups.Soup, bake: Baker, rounds: int, samples: int) -> soups.Soup:
    """Cuts triangles in which the light bends more than one can see."""
    fresh = np.ones(len(soup.faces), bool)
    for turn in range(rounds):
        longest = soups.longest_edge(soup)
        size = np.where(fresh & (longest > 2 * LAST_EDGE), points_for(longest, ((0.010, 4), (0.020, 5)), 6), 0)
        if not size.any():
            break
        light = bake(f"bend{turn}", "light", samples, soup, size)
        owner, weights = charts.points(size)
        off, noise = fit.bend(size, shown(soup, bake.materials, owner, light), weights, light.mean(1) > 1e-3)
        cut = ((off > VISIBLE) & (off > SURE * noise)).any(1)
        print(f"  round {turn + 1}: light bends in {cut.sum()} of {(size > 0).sum()} triangles", flush=True)
        soup, origin = soups.split(soup, np.where(cut, np.maximum(longest / 2, LAST_EDGE), np.inf))
        fresh = np.bincount(origin, minlength=len(longest))[origin] > 1
    return soup


def beams_of(soup: soups.Soup, still: np.ndarray) -> np.ndarray:
    """The small lamps that stand still, one row for each: the middle, the way it looks times its area (m2)."""
    of = soup.faces[(soup.colour[soup.faces[:, 0]] == soup.colours.index(BEAM)) & still]
    a, b, c = (soup.points[of[:, i]] for i in range(3))
    middle, way, found = (a + b + c) / 3, np.cross(b - a, c - a) / 2, []
    left = np.ones(len(of), bool)
    while left.any():
        # A lamp is a disc 4 mm across, and the next one is centimetres away.
        one = left & (np.linalg.norm(middle - middle[np.argmax(left)], axis=1) < 0.005)
        found.append(np.concatenate([np.average(middle[one], 0, np.linalg.norm(way[one], axis=1)), way[one].sum(0)]))
        left &= ~one
    return np.array(found)


def from_beams(soup: soups.Soup, beams: np.ndarray) -> np.ndarray:
    """How far each triangle is from the nearest small lamp that looks at it (metres)."""
    middle, nearest = soup.points[soup.faces].mean(1), np.full(len(soup.faces), np.inf)
    for beam in beams:
        way = middle - beam[:3]
        nearest = np.where(way @ beam[3:] > 0, np.minimum(nearest, np.linalg.norm(way, axis=1)), nearest)
    return nearest


def seen_of_lamp(room: dict, soup: soups.Soup, owner: np.ndarray, weights: np.ndarray, open_share: np.ndarray, lamp: list[np.ndarray]) -> np.ndarray:
    """The share of each section of the lamp that each point sees: the light it gets from there over what it would get if
    nothing stood in the way."""
    of = soup.faces[owner]
    points, normals = (np.einsum("nk,nkd->nd", weights, each[of]) for each in (soup.points, soup.normals))
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)
    # glTF (x, y, z) is (x, -z, y) in light.json.
    points, normals = (np.stack([each[:, 0], -each[:, 2], each[:, 1]], 1) for each in (points, normals))
    whole = np.stack([strip.light(room, i, points, normals) for i in range(len(lamp))], 1)
    # A face that looks away from the lamp gets nothing in any case. It takes the open share of its sky, so that no edge
    # appears where a round thing turns away.
    return (np.stack(lamp, 1) + DIM * open_share[:, None]) / (whole + DIM)


def sent_out(soup: soups.Soup, materials: dict, light: np.ndarray) -> np.ndarray:
    """The light that each vertex sends back into the room, for the mirror pictures of its neighbours."""
    looks = [materials[name] for name in soup.colours]
    matt = np.array([np.array(look["colour"]) * (1 - look["metallic"]) + 0.04 for look in looks])
    metal = np.array([np.array(look["colour"]) * look["metallic"] * 0.6 for look in looks])
    glow = np.array([np.array(look["emissive"]) * look["emission"] for look in looks])
    return (matt + metal)[soup.colour] * light + glow[soup.colour]


@dataclass
class Riders:
    """For each mesh: does it stand still, does crane or gripper carry it, is it a container or a puck, and does the page move or redraw it."""

    still: np.ndarray
    big: np.ndarray
    piece: np.ndarray
    moves: np.ndarray


def riders_of(soup: soups.Soup, nodes: dict[str, soups.Node], moving: set[str], pieces: set[str]) -> Riders:
    still = np.array([rider == "still" for rider in carriers(soup, nodes, moving)])
    big, piece = (np.array([rider != "still" for rider in carriers(soup, nodes, set(these))]) for these in (BIG, pieces))
    # The page draws the hoses anew while their ends move, so they count as moving from the start.
    redrawn = np.array(["flex_points" in nodes[mesh["holder"]].extras if mesh["holder"] in nodes else False for mesh in soup.meshes])
    return Riders(still, big, piece, ~still | redrawn)


def shaped(soup: soups.Soup, nodes: dict[str, soups.Node], moving: set[str], materials: dict, bake: Baker, rays: dict[str, int]) -> tuple[soups.Soup, edges.Edges, np.ndarray, np.ndarray]:
    """The model on its ground, without what nobody can see, cut as fine as the light on it needs. Also its edges, the small lamps, and for
    each triangle whether one of them is near."""
    soup, _ = soups.split(soups.rounder(soup), np.full(len(soup.faces), FIRST_EDGE))
    front, back = seen(soup, carriers(soup, nodes, moving), bake, rays["seen"])
    print(f"{(front | back).sum()} of {len(soup.faces)} triangles can be seen, {(back & ~front).sum()} only from behind, {(front & back).sum()} from both sides", flush=True)
    lines = edges.find(soup, front, back, without_lines(soup, materials))
    soup, where = soups.two_sided(soup, front, back)
    # From here on vertices are only added, so the lines keep theirs.
    lines = lines.moved(where)
    print(f"{(~lines.groove).sum()} edges and {lines.groove.sum()} grooves between bricks", flush=True)
    soup = with_floor(soup)
    soup, _ = soups.split(soup, np.full(len(soup.faces), 0.12))
    soup = refine(soup, bake, rays["rounds"], rays["bend"])
    # Near a small lamp the light changes over less than its distance.
    beams = beams_of(soup, np.array([rider == "still" for rider in carriers(soup, nodes, moving)])[soup.mesh[soup.faces[:, 0]]])
    away = from_beams(soup, beams)
    soup, origin = soups.split(soup, np.where(away < BEAM_REACH, np.maximum(away / 4, LAST_EDGE), np.inf))
    return soup, lines, beams, away[origin] < BEAM_REACH


@dataclass
class Light:
    """What the vertices get, traced and drawn to each other. free_...: without crane and gripper, and only where nothing moves."""

    all: np.ndarray
    close: np.ndarray  # how open it is within CLOSE
    direct: np.ndarray  # what of all comes straight from the lamp
    free: np.ndarray
    free_direct: np.ndarray
    sees: np.ndarray  # the share of each section of the lamp
    beam: np.ndarray  # from the small lamps


def traced(soup: soups.Soup, riders: Riders, near_beam: np.ndarray, bake: Baker, rays: dict[str, int]) -> Light:
    of = soup.mesh[soup.faces[:, 0]]
    size = points_for(soups.longest_edge(soup), ((0.0035, 1), (0.008, 2), (0.018, 3)), 4)
    owner, weights = charts.points(size)
    open_share = bake("open", "open", rays["open"], soup, size)[:, 0]
    close = bake("close", "close", rays["open"], soup, size, reach=CLOSE)[:, 0]
    light = bake("light", "light", rays["light"], soup, size)
    # What of it comes straight from the lamp: the page finds that out better while nothing moves.
    room = strip.read()
    sections = list(range(len(strip.ends(room))))
    direct = bake("direct", "light", 2 * rays["lamp"], soup, size, sections=sections).mean(1)
    # The same without crane and gripper, only where nothing moves: the page puts their shadow on it.
    calm, there, at_rest = np.where(riders.still[of], size, 0), ~riders.big[of], riders.still[of][owner]
    free = bake("free", "light", rays["light"], soup, calm, there=there)
    lamp = [bake(f"lamp{i}", "light", rays["lamp"], soup, calm, sections=[i], there=there).mean(1) for i in sections]
    sees = seen_of_lamp(room, soup, owner[at_rest], weights[at_rest], open_share[at_rest], lamp)
    lit = np.where(near_beam, calm, 0)
    beam = np.zeros((at_rest.sum(), 3), np.float32)
    beam[lit[owner[at_rest]] > 0] = bake("beams", "light", rays["light"], soup, lit, beams={BEAM: beam_radiance(bake.materials)}, there=there)
    noise = NOISE / rays["light"] ** 0.5
    corners = fit.corners_from_points(soup.points, soup.faces, owner, weights, open_share, np.column_stack([light, close, direct]), noise)
    calm_corners = fit.corners_from_points(soup.points, soup.faces, owner[at_rest], weights[at_rest], open_share[at_rest], np.column_stack([free, sum(lamp), sees, beam]), noise)
    return Light(
        np.maximum(corners[:, :3], 0), np.clip(corners[:, 3], 0, 1), np.maximum(corners[:, 4], 0),
        np.maximum(calm_corners[:, :3], 1e-4), np.maximum(calm_corners[:, 3], 0), np.clip(calm_corners[:, 4:8], 0, 1), np.maximum(calm_corners[:, 8:], 0))


def beam_radiance(materials: dict) -> list[float]:
    return [channel * BEAM_RADIANCE for channel in materials[BEAM]["colour"]]


def grids_of(soup: soups.Soup, riders: Riders, light: Light, materials: dict, bake: Baker, samples: int) -> tuple[tuple, tuple]:
    """What light a moving thing meets on its way, and what a glossy face mirrors: (probes.py, near.py)."""
    of = soup.mesh[soup.faces[:, 0]]
    model = of != len(soup.meshes) - 1
    low, high = soup.points[np.unique(soup.faces[model])].min(0), soup.points[np.unique(soup.faces[model])].max(0)
    cube = probes.bake(bake, soup, ~riders.big[of] & ~riders.piece[of], low, high, samples, list(range(len(strip.ends(strip.read())))))
    # A barrel of clear plastic is a block in cells of this size, but a mirror ray passes through it.
    clear = np.array([materials[name]["transmission"] > 0 for name in soup.colours])[soup.colour[soup.faces[:, 0]]]
    return cube, near.grid(soup.points, soup.faces[model & ~clear], sent_out(soup, materials, light.all + np.where(riders.still[soup.mesh][:, None], light.beam, 0)))


def bytes_of(soup: soups.Soup, moves: np.ndarray, light: Light, cube: tuple) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """What the page reads in each vertex, _LIGHT, the last two of _MORE, and _LAMP. moves: per vertex.

    What stands still keeps the light without crane and gripper, how much of the lamp it sees then, and what these two leave at rest: of
    all light, and of the light that does not come straight from the lamp. What moves keeps how its light differs from that of the probes
    around it, by itself for the lamp."""
    around = np.maximum(probes.light_at(*cube, soup.points, soup.normals), 0.02)
    kept = np.where(moves[:, None], np.maximum(light.all - light.direct[:, None], 0) / around[:, :3], light.free + light.beam)
    from_lamp, close = light.direct / around[:, 3], light.close.copy()
    # A puck lies between the walls of its container while the light is traced. It leaves them, and their shadow must not go with it.
    puck = np.array([mesh["holder"].startswith("workpiece_") for mesh in soup.meshes])[soup.mesh]
    kept[puck], from_lamp[puck], close[puck] = 1.0, 1.0, 1.0
    shade = np.where(moves, 1.0, light.all.mean(1) / light.free.mean(1))
    # A quotient of two small differences: only where the shadow is more than their noise.
    shade_of_other = (light.all.mean(1) - light.direct) / np.maximum(light.free.mean(1) - light.free_direct, 0.01)
    shade_of_other = 1 + (np.clip(shade_of_other, 0, 1) - 1) * np.clip((1 - shade) / 0.08 - 0.25, 0, 1)
    return (np.column_stack([web.root_byte(kept), web.byte(close)]), web.byte(shade / 1.25), web.byte(shade_of_other),
            np.where(moves[:, None], web.root_byte(np.tile(from_lamp[:, None], 4)), web.byte(light.sees)))


def written(folder: Path, soup: soups.Soup, lines: edges.Edges, nodes: dict[str, soups.Node], places: dict[str, np.ndarray], materials: dict,
            riders: Riders, light: Light, cube: tuple, grid: tuple, beams: np.ndarray) -> None:
    """The files that pack.mjs reads: one for each part, and one for the ground with its light, the grids and the room."""
    lit, shade, shade_of_other, lamp = bytes_of(soup, riders.moves[soup.mesh], light, cube)
    number = bricks.bricks(soup)
    of_brick = 4 * bricks.chances(soup, number) + bricks.grain(soup, number, places)
    model = soup.mesh[soup.faces[:, 0]] != len(soup.meshes) - 1
    # Not before the light was fitted: across a joint it goes on as if there were none.
    soup, was = soups.apart(soup, of_brick)
    mark = np.zeros(len(soup.points), np.uint8)
    mark[soup.faces] = of_brick[:, None]
    attributes = {"_LIGHT": lit[was], "_MORE": np.column_stack([soup.colour.astype(np.uint8), mark, shade[was], shade_of_other[was]]), "_LAMP": lamp[was]}
    for old in folder.glob("*"):
        old.unlink()
    for part in sorted({mesh["part"] for mesh in soup.meshes} - {"floor"}):
        web.write_part(folder, part, soup, nodes, places, materials, riders.moves, attributes, lines)
    room = strip.read()
    used, triangles = np.unique(soup.faces[~model], return_inverse=True)
    ground = {"_LIGHT": np.column_stack([web.root_byte(light.free[was[used]]), np.full(len(used), 255, np.uint8)]), "_LAMP": web.byte(light.sees[was[used]])}
    web.write_light(folder, (soup.points[used], triangles, ground),
                    grid, near.CELL, near.FARTHEST, cube, probes.STEP,
                    {**{key: room[key] for key in ("high", "half", "ceiling", "lamp", "faces")}, "movers": BIG, "beams": {"radiance": beam_radiance(materials), "lamps": beams.tolist()}})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--blender", required=True)
    parser.add_argument("--parts", type=Path, default=MODEL / "parts", help="the parts of build.py")
    parser.add_argument("--work", type=Path, required=True, help="for files between the steps, so that a second run is short")
    parser.add_argument("--out", type=Path, default=MODEL / "parts_web", help="where the web parts go")
    parser.add_argument("--node", type=Path, required=True, help="folder with the node packages (package.json)")
    parser.add_argument("--draft", action="store_true", help="few rays: to look at a shape, not at the light")
    parser.add_argument("--keep-light", action="store_true", help="after a small change of colours: keep the light of the last run")
    parser.add_argument("--threads", type=int, default=8)
    args = parser.parse_args()
    rays = {"seen": 128, "bend": 32, "light": 128, "lamp": 32, "open": 96, "probe": 512, "rounds": 3}
    if args.draft:
        rays = {"seen": 32, "bend": 16, "light": 24, "lamp": 12, "open": 32, "probe": 128, "rounds": 1}
        # Not over the light of a whole run, which took two hours.
        args.work = args.work / "draft"
    args.work.mkdir(parents=True, exist_ok=True)

    began = time.time()
    joints = json.loads(JOINTS.read_text())
    idle = {name: value for poses in joints["poses"].values() for name, value in poses.get("idle", {}).items()}
    copies = args.work / "parts"
    colours = new_colours(args.parts, copies) if args.keep_light else lean(args.parts, copies, args.node)
    soup, nodes, places, materials = soups.read_model(copies, JOINTS, idle)
    materials["floor"] = FLOOR
    print(f"{len(soup.faces)} triangles in {len(soup.meshes)} meshes", flush=True)
    links = {joint["links"] for joint in joints["joints"] if joint.get("links")}
    pieces = {name for name in nodes if name.startswith(("workpiece_", "container_"))}
    moving = {joint["node"] for joint in joints["joints"]} | {n.name for n in nodes.values() if n.parent in links} | pieces
    looks = {name: look | ({"transmission": 1.0} if name.startswith(THIN) else {}) for name, look in for_light(materials).items()}
    bake = Baker(None if args.keep_light else args.blender, args.work, looks, args.threads)
    # The copies have the colours that this light was traced for, the page gets those of now.
    materials |= colours

    soup, lines, beams, near_beam = shaped(soup, nodes, moving, materials, bake, rays)
    print(f"{len(beams)} small lamps; {len(soup.faces)} triangles, {len(soup.points)} corners, {time.time() - began:.0f} s", flush=True)
    riders = riders_of(soup, nodes, moving, pieces)
    light = traced(soup, riders, near_beam, bake, rays)
    cube, grid = grids_of(soup, riders, light, materials, bake, rays["probe"])
    print(f"grids: {cube[1]} probes, {grid[1]} cells, {time.time() - began:.0f} s", flush=True)
    described, made, addressed = args.work / "web", args.work / "made", args.work / "nodes.json"
    written(described, soup, lines, nodes, places, materials, riders, light, cube, grid, beams)
    shutil.rmtree(made, ignore_errors=True)
    print(run_node(args.node, "pack.mjs", described, made), end="")
    addressed.write_text(json.dumps(web.addressed(nodes, places)))
    print(run_node(args.node, "check.mjs", made, addressed), end="")
    # Only a whole set that passed: a part without its light, or the light of another set, would look broken.
    args.out.mkdir(parents=True, exist_ok=True)
    for old in args.out.glob("*.glb"):
        old.unlink()
    for file in made.glob("*.glb"):
        shutil.copyfile(file, args.out / file.name)
    print(f"done, {time.time() - began:.0f} s", flush=True)


if __name__ == "__main__":
    main()
