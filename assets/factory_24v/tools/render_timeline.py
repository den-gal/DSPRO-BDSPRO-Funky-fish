"""Render a timeline of the factory model to an MP4 without a GPU.

One command does everything: it starts the Blender processes, writes the
captions and encodes the video. Run it from the repo root:

    uv run --no-project --with pillow python assets/factory_24v/tools/render_timeline.py \
        --blender blender --ffmpeg ffmpeg \
        --model-dir factory_models/factory_24v \
        --assembly assets/factory_24v/assembly.json \
        --joints assets/factory_24v/joints.json \
        --timeline assets/factory_24v/timelines/order_white_20261130.json \
        --out OUT

Neither program is in the dev shell; nixpkgs has both. A frame takes about
2.3 s on 24 cores.

It writes OUT/raw (Blender), OUT/captioned and OUT/NAME.mp4 (NAME of the
timeline). It always renders all frames again, because old frames may show an
older model. --stills 0,40,90 makes only the captioned images of these factory
times. --resume keeps the frames that are there: only after an interrupted run
with the same input.

The parts must be the uncompressed ones of build.py: Blender cannot read the
meshopt compression of the web parts.

timelines/playback.py says where everything is, as on the page. Blender has other
axes: glTF (x, y, z) is Blender (x, -z, y).

The same file runs in Blender as the worker (the driver starts it with
blender -b -P). --check in the worker compares the joints with
timelines/playback.py; --dump writes the world matrices for other checks.
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

try:
    import bpy
    from mathutils import Matrix, Quaternion, Vector
except ImportError:
    # Outside Blender this file is the driver, which needs none of it.
    bpy = None

HERE = Path(__file__).resolve().parent
ASSET_DIR = HERE.parent
REPO_ROOT = ASSET_DIR.parents[1]
sys.path[:0] = [str(ASSET_DIR), str(ASSET_DIR / "timelines")]
import glb
from playback import Playback

MM = 0.001
# From the front like FRONT_DIRECTION of factory.html, but higher and from the left: from straight ahead the
# gripper hides the oven, and the open side of the warehouse rack (it is on the left) is not seen.
VIEW_DIRECTION = (-0.45, -1.0, 1.5)
VIEW_TARGET = (-0.12, -0.01, 0.07)
VIEW_DISTANCE_M = 2.15
VIEW_LENS_MM = 45.0

STATIONS = (("hbw", "Warehouse"), ("vgr", "Gripper"), ("mpo", "Oven and saw"), ("sld", "Sorting line"), ("dsi", "Delivery in"), ("dso", "Delivery out"))
MODEL_NOTE = "States and times are recorded; the moves between them are a model."


# --- The scene in Blender -------------------------------------------------------


def from_gltf(v) -> Vector:
    return Vector((v[0], -v[2], v[1]))


def matrix_from_gltf(m: list[list[float]]) -> Matrix:
    """A transform between two frames in glTF axes as one between the same frames in Blender axes."""
    axes = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    return axes @ Matrix(m) @ axes.transposed()


class Scene:
    """The imported parts. Playback says where joints and workpieces are; belt links and hoses are bent here.

    World matrices are worked out in Playback and not by the dependency graph: pieces that change their
    parent would make Blender rebuild its graph.
    """

    def __init__(self, nodes: dict, playback: Playback) -> None:
        self.nodes = nodes
        self.playback = playback
        self.duration = playback.duration
        self.problems: list[str] = []
        self.joints = {name: joint for name, joint in playback.model.joints.items() if name in nodes}
        self.problems += [f"no joint node {name}" for name in playback.model.joints if name not in nodes]
        self.chains = {name: chain for name, joint in self.joints.items() if joint.get("links") for chain in [self._chain(joint["links"])] if chain}
        self.hoses = [hose for node in nodes.values() if node.get("flex_points") for hose in [self._hose(node)] if hose]
        for piece in playback.home:
            nodes[piece].parent = None

    def world(self, name: str) -> Matrix:
        return matrix_from_gltf(self.playback.world(name))

    def _chain(self, group_name: str) -> dict | None:
        group = self.nodes.get(group_name)
        links = [] if group is None else [node for node in self.nodes.values() if node.parent == group]
        if len(links) < 3:
            self.problems.append(f"no belt links {group_name}")
            return None
        links.sort(key=lambda node: int((re.search(r"(\d+)$", node.name) or [0, 0])[1]))
        rest = [node.matrix_basis.decompose() for node in links]
        return {"links": links, "rest": rest, "pitch": (rest[0][0] - rest[1][0]).length}

    def _run_chain(self, joint: dict, chain: dict) -> None:
        """Every link goes along the loop to where the links ahead of it are at rest."""
        turned = self.playback.values.get(joint["name"], joint["rest"]) - joint["rest"]
        steps = turned * joint["belt_mm_per_deg"] * MM / chain["pitch"]
        whole, rest = math.floor(steps), chain["rest"]
        share = steps - whole
        for i, node in enumerate(chain["links"]):
            here, turn, scale = rest[(i + whole) % len(rest)]
            there, next_turn, _ = rest[(i + whole + 1) % len(rest)]
            put(node, Matrix.LocRotScale(here.lerp(there, share), turn.slerp(next_turn, share), scale))

    def _hose(self, node) -> dict | None:
        anchors = []
        for point in node["flex_points"]:
            holder = self.nodes.get(point["node"])
            if holder is None:
                self.problems.append(f"{node.name}: no node {point['node']}")
                return None
            anchors.append((point["node"], Vector(point["mm"]) * MM))
        family = [node, *node.children_recursive]
        materials = [m for item in family if item.type == "MESH" for m in item.data.materials]
        for item in family:
            item.hide_render = True
        rings = max(16, 12 * len(anchors)) + 1
        mesh = bpy.data.meshes.new(node.name + "_flex")
        faces = [
            (r * TUBE_SIDES + s, r * TUBE_SIDES + (s + 1) % TUBE_SIDES, (r + 1) * TUBE_SIDES + (s + 1) % TUBE_SIDES, (r + 1) * TUBE_SIDES + s)
            for r in range(rings - 1)
            for s in range(TUBE_SIDES)
        ]
        mesh.from_pydata([(0.0, 0.0, 0.0)] * (rings * TUBE_SIDES), [], faces)
        mesh.polygons.foreach_set("use_smooth", [True] * len(faces))
        for material in materials[:1]:
            mesh.materials.append(material)
        tube = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(tube)
        return {"mesh": mesh, "anchors": anchors, "rings": rings, "radius": node.get("flex_radius_mm", 2.0) * MM, "points": None}

    def _bend_hoses(self) -> None:
        for hose in self.hoses:
            points = [self.world(holder) @ local for holder, local in hose["anchors"]]
            if hose["points"] and all((a - b).length < 1e-6 for a, b in zip(points, hose["points"])):
                continue
            hose["points"] = points
            flat = [c for v in tube_vertices(points, hose["rings"], hose["radius"]) for c in v]
            hose["mesh"].vertices.foreach_set("co", flat)
            hose["mesh"].update()

    def set_state(self, t: float) -> None:
        self.playback.at(t)
        for name in self.joints:
            put(self.nodes[name], matrix_from_gltf(self.playback.local(name)))
        for name, chain in self.chains.items():
            self._run_chain(self.joints[name], chain)
        for piece in self.playback.home:
            put(self.nodes[piece], self.world(piece))
        self._bend_hoses()


def put(node, matrix: Matrix) -> None:
    # An unchanged matrix is not written, so that the renderer has less to update.
    if node.matrix_basis != matrix:
        node.matrix_basis = matrix


TUBE_SIDES = 10


def curve_points(points: list, count: int) -> list:
    """count points at equal distances on the centripetal Catmull-Rom curve of three.js through points."""
    ends = [points[0] * 2 - points[1], *points, points[-1] * 2 - points[-2]]
    fine = [points[0].copy()]
    for p0, p1, p2, p3 in zip(ends, ends[1:], ends[2:], ends[3:]):
        d0, d1, d2 = (math.sqrt((b - a).length) for a, b in ((p0, p1), (p1, p2), (p2, p3)))
        # The same guards as three.js against control points that are repeated.
        d1 = d1 if d1 >= 1e-4 else 1.0
        d0 = d0 if d0 >= 1e-4 else d1
        d2 = d2 if d2 >= 1e-4 else d1
        m1 = ((p1 - p0) / d0 - (p2 - p0) / (d0 + d1) + (p2 - p1) / d1) * d1
        m2 = ((p2 - p1) / d1 - (p3 - p1) / (d1 + d2) + (p3 - p2) / d2) * d1
        for i in range(1, 41):
            u = i / 40
            fine.append(p1 + m1 * u + (p2 * 3 - p1 * 3 - m1 * 2 - m2) * u**2 + (p1 * 2 - p2 * 2 + m1 + m2) * u**3)
    along = [0.0]
    for a, b in itertools.pairwise(fine):
        along.append(along[-1] + (b - a).length)
    found, k = [], 0
    for i in range(count):
        want = along[-1] * i / (count - 1)
        while k < len(along) - 2 and along[k + 1] < want:
            k += 1
        found.append(fine[k].lerp(fine[k + 1], (want - along[k]) / max(along[k + 1] - along[k], 1e-12)))
    return found


def tube_vertices(points: list, rings: int, radius: float) -> list:
    centres = curve_points(points, rings)
    tangents = [(centres[min(i + 1, rings - 1)] - centres[max(i - 1, 0)]).normalized() for i in range(rings)]
    side = tangents[0].orthogonal().normalized()
    found = []
    for i, (centre, tangent) in enumerate(zip(centres, tangents)):
        if i:
            # Carried along the curve without twist, so that the tube does not wring itself.
            side = (tangents[i - 1].rotation_difference(tangent) @ side).normalized()
        other = tangent.cross(side)
        for k in range(TUBE_SIDES):
            angle = 2 * math.pi * k / TUBE_SIDES
            found.append(centre + (side * math.cos(angle) + other * math.sin(angle)) * radius)
    return found


# --- In Blender ----------------------------------------------------------------


def placement(part: dict) -> Matrix:
    x, y, z, w = part.get("rotation", (0.0, 0.0, 0.0, 1.0))
    return Matrix.LocRotScale(from_gltf(part.get("translation", (0.0, 0.0, 0.0))), Quaternion((w, x, -z, y)), None)


def import_parts(assembly: dict, model_dir: Path) -> dict:
    """All nodes by the names they have in the part files."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    nodes: dict = {}
    for part in assembly["parts"]:
        path = model_dir / part["file"]
        if not path.is_file():
            # The page also leaves out a part that is not there.
            print(f"MISSING {path}", flush=True)
            continue
        known = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(path))
        data = path.read_bytes()
        names = {node.get("name") for node in json.loads(data[20 : 20 + int.from_bytes(data[12:16], "little")])["nodes"]}
        for node in set(bpy.data.objects) - known:
            # Blender adds a number to a name that an earlier part has taken.
            name = node.name if node.name in names else re.sub(r"\.\d{3}$", "", node.name)
            nodes.setdefault(name, node)
            node.rotation_mode = "QUATERNION"
            if node.parent is None:
                node.matrix_basis = placement(part) @ node.matrix_basis
            else:
                node.matrix_basis = node.matrix_parent_inverse @ node.matrix_basis
                node.matrix_parent_inverse.identity()
    return nodes


def check_joints(scene: Scene, times: list[float]) -> None:
    """Compare where Blender has the joint nodes with where Playback has them: does the change of axes hold?"""
    for t in times:
        scene.set_state(t)
        bpy.context.view_layer.update()
        worst = (0.0, "")
        for name in scene.joints:
            # A point 100 mm off the origin of the node also shows a wrong turn.
            wanted = from_gltf(glb.transform(scene.playback.world(name), (0.1, 0.1, 0.1)))
            found = scene.nodes[name].matrix_world @ from_gltf((0.1, 0.1, 0.1))
            worst = max(worst, ((found - wanted).length * 1000, name))
        print(f"CHECK t={t:.2f} worst joint {worst[1]} {worst[0]:.5f} mm", flush=True)
        if worst[0] > 0.01:
            sys.exit("render_timeline: the joints are not where playback.py has them")


def dump(scene: Scene, path: Path, times: list[float]) -> None:
    found = []
    for t in times:
        scene.set_state(t)
        # Blender's own matrices, so that this also checks what the renderer gets.
        bpy.context.view_layer.update()
        found.append(
            {
                "t": t,
                "nodes": {name: [list(row) for row in node.matrix_world] for name, node in scene.nodes.items()},
                "hoses": {hose["mesh"].name: [list(v.co) for v in hose["mesh"].vertices] for hose in scene.hoses},
            }
        )
    path.write_text(json.dumps(found))


def set_camera(direction: tuple[float, ...], distance: float) -> None:
    camera = bpy.data.objects.new("video", bpy.data.cameras.new("video"))
    bpy.context.scene.collection.objects.link(camera)
    direction = Vector(direction).normalized()
    camera.location = Vector(VIEW_TARGET) + direction * distance
    camera.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()
    camera.data.lens = VIEW_LENS_MM
    camera.data.clip_start = 0.01
    camera.data.clip_end = 50.0
    bpy.context.scene.camera = camera


def set_up_render(args: argparse.Namespace) -> None:
    import studio

    if not args.fine_surfaces:
        # Rounded edges cost extra rays at every hit and are less than a pixel wide in this view.
        studio._finish_surfaces = lambda: None
    width, height = (int(v) for v in args.size.split("x"))
    studio.setup(args.samples, width, height)
    scene = bpy.context.scene
    scene.cycles.adaptive_min_samples = min(8, args.samples)
    # The same noise in every frame: what stands still then does not flicker after the denoiser.
    scene.cycles.seed = 0
    scene.cycles.use_animated_seed = False
    # Two levels, so that a moved part does not cause a new tree over all triangles.
    scene.cycles.debug_bvh_type = "DYNAMIC_BVH"
    scene.cycles.denoising_prefilter = "FAST"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 15
    set_camera([float(v) for v in args.direction.split(",")], args.distance)


def work(args: argparse.Namespace) -> None:
    started = time.monotonic()
    nodes = import_parts(json.loads(args.assembly.read_text()), args.model_dir)
    model = glb.Model(args.model_dir / "parts", json.loads(args.joints.read_text())["joints"])
    scene = Scene(nodes, Playback(model, json.loads(args.timeline.read_text())))
    for problem in scene.problems:
        print(f"PROBLEM {problem}", flush=True)
    print(f"LOADED {len(nodes)} nodes in {time.monotonic() - started:.0f} s", flush=True)
    jobs = [(int(number), float(t)) for number, t in (job.split(":") for job in args.jobs.split(",") if job)]
    if args.check:
        check_joints(scene, [scene.duration * i / 11 for i in range(12)])
    if args.dump:
        dump(scene, args.dump, [t for _, t in jobs])
        return
    set_up_render(args)
    for number, t in jobs:
        started = time.monotonic()
        scene.set_state(t)
        target = args.out / "raw" / f"{number:05d}.png"
        # Renamed when complete, so that --resume never keeps half a file.
        partial = target.with_name(f"part_{number:05d}.png")
        bpy.context.scene.render.filepath = str(partial)
        bpy.ops.render.render(write_still=True)
        partial.replace(target)
        print(f"FRAME {number} t={t:.2f} {time.monotonic() - started:.2f} s", flush=True)


# --- The driver ------------------------------------------------------------------


def caption(source: Path, target: Path, t: float, recorded: dict | None, speed: float | None) -> None:
    from PIL import Image, ImageDraw, ImageFont

    image = Image.open(source).convert("RGB")
    unit = image.height / 720
    small, large = ImageFont.load_default(15 * unit), ImageFont.load_default(26 * unit)
    draw = ImageDraw.Draw(image, "RGBA")
    left, top, line = 16 * unit, 14 * unit, 21 * unit
    rows = []
    if recorded:
        latest = {name: code for at, name, code, *_ in recorded["states"] if at <= t}
        rows = [(label, latest.get(name)) for name, label in STATIONS]
    height = 44 * unit + line * len(rows)
    draw.rounded_rectangle((left - 8 * unit, top - 6 * unit, left + 196 * unit, top + height), 6 * unit, fill=(20, 24, 28, 190))
    draw.text((left, top), f"{int(t // 60)}:{t % 60:04.1f}", font=large, fill="white")
    if speed:
        draw.text((left + 150 * unit, top + 8 * unit), f"{speed:g}x", font=small, fill=(200, 205, 210))
    for i, (label, code) in enumerate(rows):
        y = top + 38 * unit + line * i
        word, colour = {1: ("ready", (120, 205, 130)), 2: ("busy", (255, 180, 60)), 0: ("occupied", (90, 160, 255))}.get(code, ("-" if code is None else f"code {code}", (170, 175, 180)))
        draw.ellipse((left, y + 5 * unit, left + 9 * unit, y + 14 * unit), fill=colour)
        draw.text((left + 18 * unit, y), label, font=small, fill="white")
        draw.text((left + 134 * unit, y), word, font=small, fill=colour)
    if recorded:
        # At the right, where the view is empty floor.
        right, bottom = image.width - 16 * unit, image.height - 34 * unit
        start = right - draw.textlength(MODEL_NOTE, font=small)
        draw.rounded_rectangle((start - 8 * unit, bottom - 5 * unit, right + 8 * unit, bottom + 23 * unit), 6 * unit, fill=(20, 24, 28, 190))
        draw.text((start, bottom), MODEL_NOTE, font=small, fill="white")
    image.save(target)


def drive(args: argparse.Namespace) -> None:
    timeline = json.loads(args.timeline.read_text())
    if args.stills:
        jobs = [(round(t * 100), t) for t in (float(v) for v in args.stills.split(","))]
    else:
        step = args.speed / args.fps
        jobs = [(i, i * step) for i in range(math.floor(timeline["duration"] / step) + 1)]
    out = args.out / "stills" if args.stills else args.out
    raw, captioned = out / "raw", out / "captioned"
    for directory in (raw, captioned):
        if not args.resume:
            shutil.rmtree(directory, ignore_errors=True)
        directory.mkdir(parents=True, exist_ok=True)

    started = time.monotonic()
    todo = [job for job in jobs if not (raw / f"{job[0]:05d}.png").is_file()]
    workers, logs = [], []
    for i in range(min(args.processes, len(todo))):
        # Every n-th frame, so that all processes have the same mix of moving and still scenes.
        mine = ",".join(f"{number}:{t:.6f}" for number, t in todo[i :: args.processes])
        command = ["nice", "-n", "15", args.blender, "-b", "-noaudio", "-t", str(args.threads), "--python-exit-code", "1", "-P", __file__, "--"]
        for name in ("model_dir", "assembly", "joints", "timeline"):
            command += ["--" + name.replace("_", "-"), str(getattr(args, name).resolve())]
        command += ["--out", str(out.resolve()), "--size", args.size, "--samples", str(args.samples), "--jobs", mine]
        command += [f"--direction={args.direction}", "--distance", str(args.distance)]
        command += ["--fine-surfaces"] if args.fine_surfaces else []
        # One process checks; they all load the same files.
        command += ["--check"] if i == 0 and not args.stills else []
        logs.append(out / f"worker_{i}.log")
        workers.append(subprocess.Popen(command, stdout=logs[-1].open("w"), stderr=subprocess.STDOUT))
    try:
        while any(worker.poll() is None for worker in workers):
            time.sleep(2)
            if any(worker.poll() for worker in workers):
                break
    finally:
        for worker in workers:
            if worker.poll() is None:
                worker.terminate()
    for worker, log in zip(workers, logs):
        text = log.read_text(errors="replace")
        for line in text.splitlines():
            if line.startswith(("PROBLEM", "MISSING", "CHECK")) and log == logs[0]:
                print(line)
        if worker.wait():
            sys.exit(f"render_timeline: a Blender process failed, see {log}\n{text[-1500:]}")
    missing = [number for number, _ in jobs if not (raw / f"{number:05d}.png").is_file()]
    if missing:
        sys.exit(f"render_timeline: {len(missing)} frames are missing, first {missing[0]}")
    spent = time.monotonic() - started
    print(f"{len(todo)} frames in {spent:.0f} s with loading, {spent / max(len(todo), 1):.2f} s per frame")

    for number, t in jobs:
        caption(raw / f"{number:05d}.png", captioned / f"{number:05d}.png", t, timeline.get("recorded"), None if args.stills else args.speed)
    if args.stills:
        print(captioned)
        return
    video = out / f"{timeline['name']}.mp4"
    # fmt: off
    subprocess.run([args.ffmpeg, "-y", "-loglevel", "error", "-framerate", str(args.fps), "-i", str(captioned / "%05d.png"),
                    "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p", "-threads", "8", "-movflags", "+faststart", str(video)], check=True)
    # fmt: on
    print(video)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model-dir", type=Path, default=REPO_ROOT / "factory_models" / "factory_24v", help="the files of assembly.json are relative to it")
    parser.add_argument("--assembly", type=Path, default=ASSET_DIR / "assembly.json")
    parser.add_argument("--joints", type=Path, default=ASSET_DIR / "joints.json")
    parser.add_argument("--timeline", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="directory for the frames and the video")
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--direction", default=",".join(str(v) for v in VIEW_DIRECTION), help="to the eye, x,y,z in Blender axes (default: %(default)s)")
    parser.add_argument("--distance", type=float, default=VIEW_DISTANCE_M, help="of the eye from the middle of the factory, m")
    parser.add_argument("--samples", type=int, default=8)
    parser.add_argument("--fine-surfaces", action="store_true", help="rounded edges and grain of studio.py; slower")
    parser.add_argument("--blender", default="blender")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--speed", type=float, default=4.0, help="factory seconds per second of video")
    parser.add_argument("--fps", type=int, default=12)
    parser.add_argument("--processes", type=int, default=3)
    parser.add_argument("--threads", type=int, default=8, help="for each process")
    parser.add_argument("--stills", help="factory times, separated by commas")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--jobs", default="", help="worker only: NUMBER:SECONDS,...")
    parser.add_argument("--check", action="store_true", help="worker only")
    parser.add_argument("--dump", type=Path, help="worker only: world matrices at the times of --jobs")
    if bpy is None:
        drive(parser.parse_args())
    else:
        work(parser.parse_args(sys.argv[sys.argv.index("--") + 1 :]))


if __name__ == "__main__":
    main()
