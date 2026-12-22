"""Compares the part files with the data sheets (sizes.json).

    uv run python assets/factory_24v/verify/sizes.py [--parts DIR] [--joints FILE]

Plain Python, so that the tests can run it everywhere.
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from glb import JOINTS_FILE, PARTS_DIR, Model, inverse_rigid, multiply, transform  # noqa: E402

TABLE = Path(__file__).with_name("sizes.json")


def node_of(model: Model, entry: dict) -> str:
    """The node of an entry. Blender numbers a name that it has twice (housing.001), so "part" says which one is meant."""
    wanted, part = entry["node"], entry.get("part")
    names = model.subtree(part.upper()) if part else [*model.children]
    found = [name for name in names if name == wanted or name.rpartition(".")[0] == wanted]
    if len(found) != 1:
        raise ValueError(f"{entry['what']}: {len(found)} nodes are called {wanted}")
    return found[0]


def measure(model: Model, entry: dict) -> list[float]:
    """Size of the meshes of a node and below it, mm, along the axes of the frame of the entry."""
    top, without = node_of(model, entry), entry.get("without", "\n")
    into = inverse_rigid(model.world(entry["frame"], {})) if "frame" in entry else None
    points = []
    for node in model.subtree(top):
        if node in model.corners and not node.startswith(without):
            place = model.world(node, {}) if into is None else multiply(into, model.world(node, {}))
            points += [transform(place, corner) for corner in model.corners[node]]
    if not points:
        # Blender leaves an empty mesh out of the file with no more than a warning.
        return [0.0, 0.0, 0.0]
    return [1000 * (max(p[axis] for p in points) - min(p[axis] for p in points)) for axis in range(3)]


def compare(model: Model) -> list[tuple[dict, list[float], bool]]:
    """Every entry of the table with its size in the model, and whether that is inside the tolerance."""
    rows = []
    for entry in json.loads(TABLE.read_text())["sizes"]:
        size = measure(model, entry)
        fits = all(wanted is None or abs(wanted - is_) <= entry["within"] for wanted, is_ in zip(entry["size"], size))
        rows.append((entry, size, fits))
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--parts", type=Path, default=PARTS_DIR)
    parser.add_argument("--joints", type=Path, default=JOINTS_FILE)
    args = parser.parse_args()
    rows = compare(Model(args.parts, json.loads(args.joints.read_text())["joints"]))
    for entry, size, fits in rows:
        wanted = " x ".join("-" if value is None else f"{value:g}" for value in entry["size"])
        print(f"{'ok ' if fits else 'OFF'} {entry['what']:28} data sheet {wanted:18} model {' x '.join(f'{value:.1f}' for value in size)}")
    return 0 if all(fits for _, _, fits in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
