"""Build a model of our factory (Training Factory 4.0 24V with PLC, Art. 560840).

This is a Blender script, not a module of the project:

    blender -b -P assets/factory_24v/build.py -- [--renders DIRECTORY]

The model is a set of parts. Every top node is one part and goes into a
file of its own, factory_models/factory_24v/parts/NAME.glb: the stations
of the kickoff slides (HBW, VGR, DPS, MPO, SLD, SSC, ENV) and what is not
a station, named after its role (BASE, PLC, TXT, IOT_GATEWAY,
ADAPTER_BOARDS, CABLES, WORKPIECES and so on). assembly.json beside this
script lists the parts; assemble.py puts them together into
factory_models/factory_24v/factory_24v.glb. A part file may come from any
tool as long as it is in the frame of the model; a part marked "locked" in
assembly.json was changed by hand and is not written again.

No CAD of the 24 V factory is public, so the model has two kinds of parts:

- The stations come from fischertechnik's CAD of the 9 V factory
  (stations/).
- What only the 24 V factory has is drawn by the modules in parts/, from
  photos of our factory and the data sheets of the parts. Every such node
  carries a "source" property that says so.

The frame of the factory is the frame of the CAD: X runs to the sorting
line, Y to the back, Z up; the tray top is at Z = 63 mm. Parts are drawn in
millimetres (kit.py); the model is metres and stands on Z = 0.

To look at one part while working on it, leave the stations out:

    blender -b -P assets/factory_24v/build.py -- --no-cad --no-export \
        --parts plc,base --renders /tmp/look --views plc_side
"""

import argparse
import importlib
import json
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import joint_nodes
import joints
import kit
import layout
import stations
import studio
from stations import cad

MODELS = kit.REPO_ROOT / "factory_models"
PARTS_DIR = MODELS / "factory_24v" / "parts"
ASSEMBLY = Path(__file__).resolve().with_name("assembly.json")

# Every module of parts/ draws one part or a few and has build(factory). The base comes first because the
# others stand on it; the rest do not depend on each other, so a new module needs no entry here.
PARTS = ("base", *sorted(path.stem for path in (Path(__file__).resolve().parent / "parts").glob("*.py") if path.stem != "base"))


def _fingerprints(factory: bpy.types.Object) -> dict[str, tuple]:
    """What every top node looks like now, coarsely: enough to see that a module changed it."""

    def look(obj: bpy.types.Object) -> tuple:
        place = tuple(round(value, 6) for row in obj.matrix_world for value in row)
        if obj.type != "MESH":
            return (obj.name, place)
        return (obj.name, place, len(obj.data.vertices), tuple(slot.name for slot in obj.material_slots))

    return {node.name: tuple(sorted(look(obj) for obj in (node, *node.children_recursive))) for node in factory.children}


def build(parts: tuple[str, ...], with_stations: bool = True) -> tuple[bpy.types.Object, dict[str, list[str]]]:
    """Build the factory. Returns its root and, for every top node, the modules that drew or changed it, the first one first."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    factory = kit.empty("factory_24v", None, (0.0, 0.0, 0.0))
    factory["variant"] = "Training Factory Industry 4.0 24V with PLC S7-1500, Art. 560840"
    factory["source"] = "stations: " + kit.FROM_CAD + "; control parts and base: " + kit.FROM_PHOTOS
    made_by: dict[str, list[str]] = {}
    seen: dict[str, tuple] = {}

    def claim(module: str) -> None:
        bpy.context.view_layer.update()
        now = _fingerprints(factory)
        for name, look in now.items():
            if seen.get(name) != look:
                made_by.setdefault(name, []).append(module)
        seen.clear()
        seen.update(now)

    if with_stations:
        stations.build(factory)
        # Before the parts: a part may hang its geometry on a joint node, so that it moves with the axis.
        joint_nodes.apply(factory)
        claim("stations")
    for name in parts:
        importlib.import_module(f"parts.{name}").build(factory)
        claim(f"parts/{name}")
    bpy.context.view_layer.update()

    # The model stands on Z = 0 with the underside of the case. The height is a constant and not
    # the lowest point of the scene: a cable that hangs over the edge must not lift the factory, and a build
    # of some parts must put them where a build of all parts does.
    factory.location.z -= layout.CASE_UNDERSIDE * kit.MM
    bpy.context.view_layer.update()
    return factory, made_by


def read_assembly(path: Path) -> dict:
    if path.is_file():
        return json.loads(path.read_text())
    return {
        "name": "factory_24v",
        "note": "Parts of the model. file is relative to factory_models/factory_24v/. "
        "translation (metres) and rotation (quaternion x, y, z, w) are in glTF axes (Y up) and move the part "
        "on top of what its file says. locked: the file was changed by hand, build.py does not write it again.",
        "parts": [],
    }


def export_parts(factory: bpy.types.Object, made_by: dict[str, list[str]], modules: set[str], parts_dir: Path, assembly_path: Path) -> None:
    """One glTF file for every top node that one of modules drew or changed, and its entry in the assembly if it has none."""
    assembly = read_assembly(assembly_path)
    assembly.pop("floor_mm", None)
    listed = {part["name"]: part for part in assembly["parts"]}
    parts_dir.mkdir(parents=True, exist_ok=True)
    for node in sorted(factory.children, key=lambda node: node.name):
        if not modules & set(made_by[node.name]):
            continue
        entry = listed.get(node.name)
        if entry is None:
            entry = {
                "name": node.name,
                "file": f"parts/{node.name.lower()}.glb",
                "drawn_by": made_by[node.name][0],
                "translation": [0.0, 0.0, 0.0],
                "rotation": [0.0, 0.0, 0.0, 1.0],
                "locked": False,
            }
            assembly["parts"].append(entry)
        if entry["locked"]:
            print(f"PART {node.name}: locked, file kept")
            continue
        members = [node, *node.children_recursive]
        meshes = [member for member in members if member.type == "MESH"]
        # The exporter leaves a mesh without faces out of the file with no more than a warning.
        empty = [mesh.name for mesh in meshes if not mesh.data.polygons]
        if empty or not meshes:
            raise RuntimeError(f"part {node.name} is not drawn: {', '.join(empty) or 'no mesh at all'}")
        bpy.ops.object.select_all(action="DESELECT")
        for member in members:
            member.select_set(True)
        bpy.ops.export_scene.gltf(
            filepath=str(parts_dir / Path(entry["file"]).name),
            export_format="GLB",
            use_selection=True,
            export_apply=True,
            export_extras=True,
            export_yup=True,
        )
        print(f"PART {node.name}: {entry['file']}")
    assembly["parts"].sort(key=lambda part: part["name"])
    assembly_path.write_text(json.dumps(assembly, indent=2) + "\n")


def parse_view(text: str) -> tuple[str, tuple]:
    """NAME=EX,EY,EZ/TX,TY,TZ/LENS, metres and millimetres of focal length."""
    name, _, numbers = text.partition("=")
    eye, target, lens = numbers.split("/")
    return name, (
        tuple(float(value) for value in eye.split(",")),
        tuple(float(value) for value in target.split(",")),
        float(lens),
    )


def main() -> None:
    arguments = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--parts-dir", type=Path, default=PARTS_DIR, help="where the part files go (default: %(default)s)")
    parser.add_argument("--assembly", type=Path, default=ASSEMBLY, help="list of the parts (default: %(default)s)")
    parser.add_argument("--no-export", action="store_true", help="write no glTF files")
    parser.add_argument("--no-cad", action="store_true", help="leave the stations out, for a quick look at one part; writes no glTF files, because some parts change the stations")
    parser.add_argument("--parts", default=",".join(("stations", *PARTS)), help="modules of parts/ whose files are written, and stations; every module still runs, because they change each other (default: all)")
    parser.add_argument("--renders", type=Path, help="directory for preview images (default: none)")
    parser.add_argument("--views", default="front,plc_side,delivery,right_side,top", help=f"views of studio.py to render, of {', '.join(studio.VIEWS)}")
    parser.add_argument("--view", action="append", default=[], type=parse_view, help="one more view: NAME=EX,EY,EZ/TX,TY,TZ/LENS in metres")
    parser.add_argument("--samples", type=int, default=48)
    parser.add_argument("--size", default="1600x1200", help="size of the images in pixels (default: %(default)s)")
    args = parser.parse_args(arguments)
    if not args.no_cad and not cad.SOURCE.is_file():
        sys.exit(f"factory_24v: {cad.SOURCE} is missing (factory_models/README.md says where the CAD comes from)")

    wanted = tuple(name for name in args.parts.split(",") if name)
    unknown = set(wanted) - {"stations", *PARTS}
    if unknown:
        parser.error(f"no such parts: {', '.join(sorted(unknown))}")
    if args.no_cad:
        factory, made_by = build(tuple(name for name in PARTS if name in wanted), with_stations=False)
    else:
        factory, made_by = build(PARTS)
    for node in sorted(factory.children, key=lambda node: node.name):
        print(f"NODE {node.name}: {sum(1 for part in node.children_recursive if part.type == 'MESH')} meshes")
    if not args.no_export and not args.no_cad:
        # The table first: a mistake in it must not leave new parts beside an old table.
        joints.write_table(args.assembly.with_name("joints.json"))
        modules = {name if name == "stations" else f"parts/{name}" for name in wanted}
        export_parts(factory, made_by, modules, args.parts_dir, args.assembly)
    else:
        print("NO FILES: --no-cad and --no-export write no part files and no joints.json")
    if args.renders is not None:
        args.renders.mkdir(parents=True, exist_ok=True)
        width, height = (int(value) for value in args.size.split("x"))
        studio.setup(args.samples, width, height)
        views = [(name, studio.VIEWS[name]) for name in args.views.split(",") if name] + args.view
        for name, (eye, target, lens) in views:
            studio.render(args.renders / f"factory_24v_{name}.png", eye, target, lens)


if __name__ == "__main__":
    main()
