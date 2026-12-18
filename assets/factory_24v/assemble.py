"""Put the parts of the factory model together into one glTF file.

This is a Blender script, not a module of the project:

    blender -b -P assets/factory_24v/assemble.py -- [--renders DIRECTORY]

It reads assembly.json beside this script, loads every part file it lists
from factory_models/factory_24v/ and writes factory_24v.glb there. The part
files come from build.py or from any other tool; this script does not care.
A page can also load the parts one by one from the same list and skip the
merged file.
"""

import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit  # noqa: E402
import studio  # noqa: E402

MODEL_DIR = kit.REPO_ROOT / "factory_models" / "factory_24v"
ASSEMBLY = Path(__file__).resolve().with_name("assembly.json")

# glTF has Y up and Blender Z up; the importer turns a file by this, so a move given in glTF axes is turned the same way.
GLTF_TO_BLENDER = Matrix(((1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 1.0, 0.0)))


def placement(part: dict) -> Matrix:
    x, y, z, w = part.get("rotation", (0.0, 0.0, 0.0, 1.0))
    turn = GLTF_TO_BLENDER @ Quaternion((w, x, y, z)).to_matrix() @ GLTF_TO_BLENDER.transposed()
    move = GLTF_TO_BLENDER @ Vector(part.get("translation", (0.0, 0.0, 0.0)))
    return Matrix.Translation(move) @ turn.to_4x4()


def assemble(assembly: dict, model_dir: Path) -> bpy.types.Object:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    factory = kit.from_cad.empty(assembly["name"], None, Vector((0.0, 0.0, 0.0)))
    factory["variant"] = "Training Factory Industry 4.0 24V with PLC S7-1500, Art. 560840"
    for part in assembly["parts"]:
        path = model_dir / part["file"]
        if not path.is_file():
            sys.exit(f"assemble: {path} is missing; build.py writes it")
        known = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(path))
        roots = [obj for obj in bpy.data.objects if obj not in known and obj.parent is None]
        bpy.context.view_layer.update()
        for root in roots:
            root.matrix_world = placement(part) @ root.matrix_world
            bpy.context.view_layer.update()
            kit.from_cad.adopt(root, factory)
        print(f"PART {part['name']}: {path.name}")
    return factory


def main() -> None:
    arguments = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--assembly", type=Path, default=ASSEMBLY)
    parser.add_argument("--model-dir", type=Path, default=MODEL_DIR, help="where the part files are (default: %(default)s)")
    parser.add_argument("--out", type=Path, help="merged file (default: factory_24v.glb in the model directory)")
    parser.add_argument("--no-export", action="store_true", help="write no merged file")
    parser.add_argument("--renders", type=Path, help="directory for preview images (default: none)")
    parser.add_argument("--views", default="front,plc_side,delivery,right_side,top", help=f"views of studio.py to render, of {', '.join(studio.VIEWS)}")
    parser.add_argument("--samples", type=int, default=48)
    parser.add_argument("--size", default="1600x1200")
    args = parser.parse_args(arguments)

    assemble(json.loads(args.assembly.read_text()), args.model_dir)
    if not args.no_export:
        bpy.ops.object.select_all(action="SELECT")
        bpy.ops.export_scene.gltf(
            filepath=str(args.out or args.model_dir / "factory_24v.glb"),
            export_format="GLB",
            use_selection=True,
            export_apply=True,
            export_extras=True,
            export_yup=True,
        )
    if args.renders is not None:
        args.renders.mkdir(parents=True, exist_ok=True)
        width, height = (int(value) for value in args.size.split("x"))
        studio.setup(args.samples, width, height)
        for name in (name for name in args.views.split(",") if name):
            studio.render(args.renders / f"factory_24v_{name}.png", *studio.VIEWS[name])


if __name__ == "__main__":
    main()
