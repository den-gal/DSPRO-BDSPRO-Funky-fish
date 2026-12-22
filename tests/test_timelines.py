"""Every timeline of assets/factory_24v/timelines/ fits the joints and the scene it moves."""

import ast
import json
from pathlib import Path

import pytest

from settings import REPO_ROOT

FACTORY = REPO_ROOT / "assets" / "factory_24v"
TIMELINES = sorted((FACTORY / "timelines").glob("*.json"))


def joints() -> dict:
    return json.loads((FACTORY / "joints.json").read_text())


def stock() -> dict[str, str]:
    """STOCK of parts/workpieces.py, read without Blender: slot -> colour of its puck."""
    tree = ast.parse((FACTORY / "parts" / "workpieces.py").read_text())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "STOCK"
            for target in node.targets
        ):
            found: dict[str, str] = ast.literal_eval(node.value)
            return found
    raise AssertionError("parts/workpieces.py has no STOCK")


def scene_nodes() -> set[str]:
    """Nodes a hand-over may name: parts, joint nodes, containers and pucks."""
    parts = json.loads((FACTORY / "assembly.json").read_text())["parts"]
    names = {part["name"] for part in parts}
    names |= {joint["node"] for joint in joints()["joints"]}
    # The part of parts/workpieces.py; assembly.json lists it only after a build into factory_models/.
    names.add("WORKPIECES")
    for slot, colour in stock().items():
        names |= {f"container_{slot}", f"workpiece_{slot}_{colour}"}
    return names


def test_there_is_a_timeline() -> None:
    assert TIMELINES


@pytest.mark.parametrize("path", TIMELINES, ids=lambda path: path.stem)
def test_every_track_moves_a_joint_inside_its_range(path: Path) -> None:
    timeline = json.loads(path.read_text())
    by_name = {joint["name"]: joint for joint in joints()["joints"]}
    duration = timeline["duration"]
    for name, keys in timeline["tracks"].items():
        assert name in by_name, f"{path.name}: no joint {name}"
        times = [key[0] for key in keys]
        assert times == sorted(times) and len(set(times)) == len(times), (
            f"{path.name}: times of {name} do not increase"
        )
        assert 0 <= times[0] and times[-1] <= duration, (
            f"{path.name}: {name} outside 0 .. {duration}"
        )
        for key in keys:
            assert len(key) == 2 or key[2:] == ["ease"], f"{path.name}: {name} {key}"
        low, high = by_name[name]["range"] or (float("-inf"), float("inf"))
        for _, value, *_ in keys:
            assert low <= value <= high, (
                f"{path.name}: {name} = {value} outside {low} .. {high}"
            )


@pytest.mark.parametrize("path", TIMELINES, ids=lambda path: path.stem)
def test_every_hand_over_names_nodes_of_the_scene(path: Path) -> None:
    timeline = json.loads(path.read_text())
    known = scene_nodes()
    times = []
    for event in timeline.get("attach", []):
        time, node, parent, *at = event
        times.append(time)
        assert 0 <= time <= timeline["duration"]
        assert node in known, f"{path.name}: no node {node}"
        assert parent in known, f"{path.name}: no node {parent}"
        # Optional: the point the node goes to, then the seconds it takes to slide there.
        assert len(at) <= 2, f"{path.name}: {event}"
        assert at == [] or len(at[0]) == 3, f"{path.name}: {event}"
        assert len(at) < 2 or at[1] > 0, f"{path.name}: {event}"
    assert times == sorted(times), f"{path.name}: hand-overs are not in time order"
