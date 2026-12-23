"""Whole runs of assets/factory_24v/light/light.py on a factory of three bricks, with a stand-in for Blender: what is traced
again after a change, and what reaches the page. A real run traces for one and a half hours."""

import json
import os
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy", reason="needs numpy: uv sync --group model")

LIGHT = Path(__file__).resolve().parents[1] / "assets" / "factory_24v" / "light"
sys.path[:0] = [str(LIGHT), str(LIGHT.parent)]

pytest.importorskip("scipy", reason="needs scipy: uv sync --group model")
import charts
import light
import soup as soups
import strip

PACKAGES = Path(os.environ.get("OPTIMISE_CACHE", Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "factory_24v_optimise")) / "node_modules"
RED, LAMP = {"colour": [0.4, 0.05, 0.03]}, {"colour": [0.8, 0.85, 0.9], "emission": 1500.0}
JOINTS = {
    "joints": [{"name": name, "node": node, "kind": "prismatic", "axis_gltf": "+X", "rest": 0.0} for name, node in (("travel", "hbw_travel"), ("rotate", "vgr_rotate"))],
    "poses": {},
}  # fmt: skip


def brick(x: float, long: float = 0.05) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Points, normals and faces of a box on the ground: four corners for each side."""
    low, high = np.array([x, 0, 0]), np.array([x + long, 0.03, 0.05])
    points, normals, faces = [], [], []
    for axis in range(3):
        for end in (0, 1):
            corners = np.array([low] * 4)
            corners[:, axis] = (low, high)[end][axis]
            corners[[1, 2], (axis + 1) % 3] = high[(axis + 1) % 3]
            corners[[2, 3], (axis + 2) % 3] = high[(axis + 2) % 3]
            order = [[0, 1, 2], [0, 2, 3]] if end else [[0, 2, 1], [0, 3, 2]]
            faces += [[4 * len(points) + corner for corner in three] for three in order]
            points.append(corners)
            normals.append(np.tile(np.eye(3)[axis] * (1 if end else -1), (4, 1)))
    return np.concatenate(points), np.concatenate(normals), np.array(faces)


def part_file(path: Path, nodes: dict[str, tuple[str | None, dict[str, tuple]]], looks: dict[str, dict]) -> None:
    """A part as build.py writes it. nodes: name -> (parent, {colour: (points, normals, faces)})."""
    binary, views, accessors, meshes, made = b"", [], [], [], []

    def add(array: np.ndarray, kind: int, shape: str) -> int:
        nonlocal binary
        views.append({"buffer": 0, "byteOffset": len(binary), "byteLength": array.nbytes})
        accessors.append({"bufferView": len(views) - 1, "componentType": kind, "count": len(array), "type": shape, "min": array.reshape(len(array), -1).min(0).tolist(), "max": array.reshape(len(array), -1).max(0).tolist()})
        binary += array.tobytes()
        return len(accessors) - 1

    for name, (_, drawn) in nodes.items():
        children = [i for i, (parent, _) in enumerate(nodes.values()) if parent == name]
        node = {"name": name, **({"children": children} if children else {})}
        if drawn:
            node["mesh"] = len(meshes)
            meshes.append({"primitives": [
                {"attributes": {"POSITION": add(np.float32(points), 5126, "VEC3"), "NORMAL": add(np.float32(normals), 5126, "VEC3")},
                 "indices": add(np.uint32(faces).ravel(), 5125, "SCALAR"), "material": list(looks).index(colour)}
                for colour, (points, normals, faces) in drawn.items()]})  # fmt: skip
        made.append(node)
    materials = [
        {"name": name, "pbrMetallicRoughness": {"baseColorFactor": [*look["colour"], 1], "metallicFactor": 0, "roughnessFactor": 0.5},
         "emissiveFactor": look["colour"] if "emission" in look else [0, 0, 0],
         "extensions": {"KHR_materials_emissive_strength": {"emissiveStrength": look.get("emission", 1.0)},
                        "KHR_materials_transmission": {"transmissionFactor": look.get("transmission", 0.0)}},
         "extras": {"shine": look.get("shine", 1.0)}}
        for name, look in looks.items()]  # fmt: skip
    text = json.dumps({"asset": {"version": "2.0"}, "scenes": [{"nodes": [i for i, (parent, _) in enumerate(nodes.values()) if parent is None]}], "nodes": made,
                       "meshes": meshes, "materials": materials, "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(binary)}],
                       "extensionsUsed": ["KHR_materials_emissive_strength", "KHR_materials_transmission"]}).encode()  # fmt: skip
    text += b" " * (-len(text) % 4)
    path.write_bytes(struct.pack("<4sIIII", b"glTF", 2, 28 + len(text) + len(binary), len(text), 0x4E4F534A) + text + struct.pack("<II", len(binary), 0x004E4942) + binary)


class Factory:
    """The three bricks, the folders of a run, and what the stand-in for Blender was asked."""

    def __init__(self, folder: Path) -> None:
        self.parts, self.work, self.out, self.node = (folder / name for name in ("parts", "work", "out", "node"))
        for path in (self.parts, self.node):
            path.mkdir(exist_ok=True)
        if not (self.node / "node_modules").exists():
            (self.node / "node_modules").symlink_to(PACKAGES)
        self.traced: list[str] = []
        self.breaks_at = ""
        self.draw()

    def draw(self, long: float = 0.05, **red: object) -> None:
        looks = {"ft_red": {**RED, **red}, light.BEAM: LAMP}
        points = np.array([[0.02, 0.05, 0.1], [0.02, 0.05, 0.103], [0.023, 0.05, 0.103]])
        lamp = points, np.tile([[0.0, -1.0, 0.0]], (3, 1)), np.array([[0, 2, 1]])
        part_file(self.parts / "txt.glb", {"TXT": (None, {"ft_red": brick(0.0, long), light.BEAM: lamp}), "optical_centre": ("TXT", {})}, looks)
        for part, node, x in (("hbw", "hbw_travel", 0.3), ("vgr", "vgr_rotate", -0.2)):
            part_file(self.parts / f"{part}.glb", {part.upper(): (None, {}), node: (part.upper(), {"ft_red": brick(x)})}, {"ft_red": looks["ft_red"]})

    def blender(self, job_file: str) -> str:
        """Even light, brighter the more red there is; from behind nothing can be seen."""
        job = json.loads(Path(job_file).read_text())
        name = Path(job["out"]).stem
        self.traced.append(name)
        if name == self.breaks_at:
            return "broken off"
        data = np.load(job["soup"])
        size = data["size"][data["there"]] if "there" in data else data["size"]
        found = 0.0 if name == "behind" else 1.0 if job["ask"] != "light" else 0.2 + 0.5 * job["materials"]["ft_red"]["colour"][0]
        np.save(job["out"], np.full((len(charts.points(size)[0]), 3), found, np.float16))
        return "BAKE done"

    def run(self, *options: str) -> set[str]:
        """One run of light.py. Returns what was traced for it."""
        self.traced.clear()
        sys.argv = ["light.py", "--blender", "BLENDER", "--node", str(self.node), "--work", str(self.work), "--parts", str(self.parts), "--out", str(self.out), *options]
        light.main()
        return set(self.traced)

    def on_page(self) -> list[float]:
        """The row of the red in the web part: colour, metallic, roughness, own light, scratches, waves, brushed, haze, shine, ..."""
        data = (self.out / "txt.glb").read_bytes()
        gltf = json.loads(data[20 : 20 + struct.unpack_from("<I", data, 12)[0]])
        return next(row[1:] for material in gltf["materials"] for row in material["extras"]["colours"] if row[0] == "ft_red")


def in_folder(folder: Path, monkeypatch: pytest.MonkeyPatch) -> Factory:
    made, real = Factory(folder), subprocess.run

    def run(command: list[str], **how: object) -> subprocess.CompletedProcess:
        return subprocess.CompletedProcess(command, 0, made.blender(command[-1]), "") if command[0] == "BLENDER" else real(command, **how)

    joints, room = folder / "joints.json", folder / "light.json"
    joints.write_text(json.dumps(JOINTS))
    shutil.copyfile(strip.FILE, room)
    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setattr(light, "JOINTS", joints)
    monkeypatch.setattr(strip, "FILE", room)
    # Three metres of ground on each side would take most of the time.
    monkeypatch.setattr(light, "FLOOR_HALF", 0.6)
    monkeypatch.setattr(sys, "argv", [])
    return made


@pytest.fixture
def empty(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Factory:
    """Before the first run."""
    if not (PACKAGES / "three").is_dir() or shutil.which("node") is None:
        pytest.skip("needs node and the packages that assets/factory_24v/optimise.sh installs")
    return in_folder(tmp_path, monkeypatch)


@pytest.fixture(scope="module")
def after_one_run(tmp_path_factory: pytest.TempPathFactory) -> Path:
    folder = tmp_path_factory.mktemp("first")
    with pytest.MonkeyPatch.context() as monkeypatch:
        first = in_folder(folder, monkeypatch).run()
    (folder / "traced.json").write_text(json.dumps(sorted(first)))
    return folder


@pytest.fixture
def factory(empty: Factory, tmp_path: Path, after_one_run: Path) -> Factory:
    """After a whole run."""
    for folder in ("work", "out"):
        shutil.copytree(after_one_run / folder, tmp_path / folder)
    return empty


# What depends on the colours of all things, because light goes from one to the next.
BOUNCED = {"bend0", "light", "free", "beams", "probes"}


def test_only_what_a_change_can_alter_is_traced_again(factory: Factory, after_one_run: Path) -> None:
    everything = set(json.loads((after_one_run / "traced.json").read_text()))
    assert {"seen", "behind", "open", "close", "direct", "lamp0", "lamp3", "probes_lamp"} | BOUNCED == everything - {"lamp1", "lamp2"}
    assert factory.run() == set()
    # Another gloss lights nothing, but the page must know.
    factory.draw(shine=1.5)
    assert factory.run() == set() and factory.on_page()[12] == 1.5
    # A new colour throws other light on its neighbours. What hides a place from the lamp has not changed.
    factory.draw(colour=[0.6, 0.05, 0.03])
    assert factory.run() == BOUNCED and factory.on_page()[0] == pytest.approx(0.6)
    factory.draw(long=0.06, colour=[0.6, 0.05, 0.03])
    assert factory.run() == everything


def test_of_the_room_too_only_what_matters_counts(factory: Factory, monkeypatch: pytest.MonkeyPatch) -> None:
    room = json.loads(strip.FILE.read_text())
    strip.FILE.write_text(json.dumps({**room, "about": "other words"}))
    assert factory.run() == set()
    strip.FILE.write_text(json.dumps({**room, "ceiling": 0.5}))
    # The small lamps shine as before, and so does the strip lamp.
    assert factory.run() == BOUNCED - {"beams"}
    # But another script in Blender may give any light.
    monkeypatch.setattr(light, "IN_BLENDER", ("bake.py",))
    assert {"seen", "open", "lamp0", "light"} <= factory.run()


def test_new_colours_can_keep_the_light(factory: Factory) -> None:
    factory.draw(colour=[0.6, 0.05, 0.03])
    assert factory.run("--keep-light") == set() and factory.on_page()[0] == pytest.approx(0.6)
    # The copies still say which colours the light was traced for, so it stays a small step from there, not from the last one.
    assert soups.read_part(factory.work / "parts" / "txt.glb")[1]["ft_red"]["colour"][0] == pytest.approx(0.4)
    factory.draw(long=0.06)
    with pytest.raises(SystemExit, match="other shapes than in the last run: txt"):
        factory.run("--keep-light")
    # Clear plastic is drawn in another way.
    factory.draw(transmission=0.5)
    with pytest.raises(SystemExit, match="other shapes"):
        factory.run("--keep-light")


def test_before_the_first_run_there_is_no_light_to_keep(empty: Factory) -> None:
    with pytest.raises(SystemExit, match="there was none yet"):
        empty.run("--keep-light")


def test_no_light_is_kept_that_does_not_fit(factory: Factory) -> None:
    # A run for a new colour breaks off. Its first passes are there, the others are still for the old colour.
    factory.draw(colour=[0.6, 0.05, 0.03])
    factory.breaks_at = "light"
    with pytest.raises(RuntimeError, match="broken off"):
        factory.run()
    with pytest.raises(SystemExit, match="traces nothing"):
        factory.run("--keep-light")
    assert not factory.traced
    factory.breaks_at = ""
    # It goes on where it was.
    assert factory.run() == BOUNCED - {"bend0"}


def test_a_draft_leaves_the_light_of_a_whole_run_alone(factory: Factory) -> None:
    assert BOUNCED <= factory.run("--draft")
    assert factory.run() == set()


def test_a_copy_is_made_again_only_for_other_shapes_or_colours(tmp_path: Path) -> None:
    parts, out = tmp_path / "parts", tmp_path / "copies"
    parts.mkdir()
    points, normals, faces = brick(0.0)

    def draw(part: str = "txt", faces: np.ndarray = faces, normals: np.ndarray = normals, **look: object) -> None:
        part_file(parts / f"{part}.glb", {part: (None, {"ft_red": (points, normals, faces)})}, {"ft_red": {**RED, **look}})

    draw()
    draw("old")
    light.lean(parts, out, tmp_path)
    first = (out / "txt.glb").read_bytes()
    # The same triangles in another order, as another version of Blender might list them. And what shines more lights nothing.
    draw(faces=faces[::-1], shine=1.5)
    (parts / "old.glb").unlink()
    assert light.lean(parts, out, tmp_path)["ft_red"]["shine"] == 1.5
    assert (out / "txt.glb").read_bytes() == first and {file.stem for file in out.iterdir()} == {"txt"}
    # The same points, but their normals lean: the edges look rounder.
    draw(normals=(normals + 0.1) / np.linalg.norm(normals + 0.1, axis=1, keepdims=True))
    light.lean(parts, out, tmp_path)
    assert (out / "txt.glb").read_bytes() == (parts / "txt.glb").read_bytes() != first
