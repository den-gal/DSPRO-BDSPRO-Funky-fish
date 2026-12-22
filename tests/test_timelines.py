"""The timelines of assets/factory_24v/timelines/ fit the joints and the parts, and the page plays them as Python does."""

import ast
import hashlib
import itertools
import json
import math
import os
import subprocess
import sys
from functools import cache
from pathlib import Path

import pytest

from settings import REPO_ROOT

FACTORY = REPO_ROOT / "assets" / "factory_24v"
sys.path[:0] = [str(FACTORY), str(FACTORY / "timelines")]
import glb
from playback import Playback, place_of

FILES = sorted((FACTORY / "timelines").glob("*.json"))
BOOK = json.loads((FACTORY / "timelines" / "orders.json").read_text())
ORDERS = {
    (slot, colour): order
    for slot, colours in BOOK["orders"].items()
    for colour, order in colours.items()
}
TIMELINES = {
    file.stem: json.loads(file.read_text())
    for file in FILES
    if file.name != "orders.json"
} | {f"{slot}_{colour}": order for (slot, colour), order in ORDERS.items()}
JOINTS = json.loads((FACTORY / "joints.json").read_text())
BY_NAME = {joint["name"]: joint for joint in JOINTS["joints"]}
REGENERATE = "run: uv run python assets/factory_24v/timelines/make_orders.py"

needs_parts = pytest.mark.skipif(
    (glb.PARTS_DIR / "hbw.glb").read_bytes()[:4] != b"glTF",
    reason="the parts are Git LFS pointers (just fetch-models)",
)


@cache
def model() -> glb.Model:
    return glb.Model(glb.PARTS_DIR, JOINTS["joints"])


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
    names |= {joint["node"] for joint in JOINTS["joints"]}
    for slot, colour in stock().items():
        names |= {f"container_{slot}", f"workpiece_{slot}_{colour}"}
    return names


@needs_parts
def test_the_scripts_still_make_the_generated_files(tmp_path: Path) -> None:
    """The digest below knows the parts and the joints, but not the scripts."""
    script = FACTORY / "timelines" / "make_orders.py"
    subprocess.run([sys.executable, script, "--out", tmp_path], check=True, timeout=120)
    assert {file.name for file in tmp_path.iterdir()} == {file.name for file in FILES}
    for file in FILES:
        # Not one comparison of the texts: pytest would work long on the difference.
        same = file.read_text() == (tmp_path / file.name).read_text()
        assert same, f"{file.name} is old; {REGENERATE}"


@pytest.mark.parametrize("file", FILES, ids=lambda file: file.stem)
def test_a_generated_file_is_of_this_build(file: Path) -> None:
    assert json.loads(file.read_text())["made_from"] == glb.digest(), REGENERATE


def test_the_digest_of_a_pointer_is_that_of_its_file(tmp_path: Path) -> None:
    joints, real, pointers = tmp_path / "j.json", tmp_path / "a", tmp_path / "b"
    joints.write_text("{}")
    real.mkdir()
    pointers.mkdir()
    (real / "x.glb").write_bytes(b"glTF part")
    oid = hashlib.sha256(b"glTF part").hexdigest()
    (pointers / "x.glb").write_text(
        f"version https://git-lfs.github.com/spec/v1\noid sha256:{oid}\nsize 9\n"
    )
    assert glb.digest(real, joints) == glb.digest(pointers, joints)
    (real / "x.glb").write_bytes(b"glTF other")
    assert glb.digest(real, joints) != glb.digest(pointers, joints)


@pytest.mark.parametrize("name", TIMELINES)
def test_every_track_moves_a_joint_inside_its_range(name: str) -> None:
    timeline = TIMELINES[name]
    for joint, keys in timeline["tracks"].items():
        assert joint in BY_NAME, f"no joint {joint}"
        assert "follows" not in BY_NAME[joint], f"{joint} is turned by another joint"
        times = [key[0] for key in keys]
        assert times == sorted(set(times)), f"times of {joint} do not increase"
        assert 0 <= times[0] and times[-1] <= timeline["duration"]
        low, high = BY_NAME[joint]["range"] or (-math.inf, math.inf)
        for _, value, *ramp in keys:
            assert low <= value <= high, f"{joint} = {value} outside {low} .. {high}"
            assert ramp == [] or (len(ramp) == 1 and ramp[0] > 0), f"{joint}: {ramp}"


@pytest.mark.parametrize("name", TIMELINES)
def test_every_hand_over_names_nodes_of_the_scene(name: str) -> None:
    timeline, known = TIMELINES[name], scene_nodes()
    times = [event[0] for event in timeline["attach"]]
    assert times == sorted(times)
    assert 0 <= times[0] and times[-1] <= timeline["duration"]
    for _, node, parent, *to in timeline["attach"]:
        assert node in known and parent in known, f"no node {node} or {parent}"
        # Optional: the point the node goes to, then the seconds it takes to slide there.
        assert to == [] or len(to[0]) == 3
        assert len(to) < 2 or to[1] > 0


@pytest.mark.parametrize("order", ORDERS, ids=lambda order: "_".join(order))
def test_no_axis_is_faster_than_its_limit(order: tuple[str, str]) -> None:
    for name, keys in ORDERS[order]["tracks"].items():
        for (t0, v0, *_), (t1, v1, *ramp) in itertools.pairwise(keys):
            full_speed_s = t1 - t0 - (min(ramp[0], (t1 - t0) / 2) if ramp else 0)
            # Times are rounded to the millisecond.
            top = abs(v1 - v0) / (full_speed_s + 0.002)
            assert top <= BY_NAME[name]["speed"] * 1.01, f"{name} at {t0} s: {top:.1f}"


def test_a_near_slot_is_faster_than_a_far_one() -> None:
    near, middle, far = (
        ORDERS[slot, "white"]["duration"] for slot in ("A1", "A2", "A3")
    )
    # The recorded runs: 26 s to the gripper for A1, 46 s for B3 (the speeds in joints.json say where they come from).
    assert near + 8 < middle < far - 8


@needs_parts
def test_each_slot_pose_puts_the_fork_under_its_own_container() -> None:
    poses = JOINTS["poses"]["HBW"]
    assert poses["slot_A1"]["hbw_travel"] == 110.5
    slots = [row + column for row in "ABC" for column in "123"]
    places = {slot: model().point(f"container_{slot}", {}) for slot in slots}
    belt = model().box("HBWConveyorAxeWheelStartLeft", {})[0]
    assert min(slots, key=lambda slot: abs(places[slot][2] - belt[2]))[1] == "1"
    fork_out = BY_NAME["hbw_fork"]["range"][1]
    for slot in slots:
        x, underside, z = places[slot]
        pose = dict(poses[f"slot_{slot}"], hbw_fork=fork_out)
        # Fails if the plate is not below the middle of the container. The rows are 53 mm apart.
        assert abs(model().top(["hbw_fork"], pose, x, z) - underside) < 0.015, slot


@needs_parts
@pytest.mark.parametrize("order", ORDERS, ids=lambda order: "_".join(order))
def test_an_order_takes_its_container_and_delivers_its_puck(
    order: tuple[str, str],
) -> None:
    slot, colour = order
    container, puck = f"container_{slot}", f"workpiece_{slot}_{stock()[slot]}"
    playback = Playback(model(), ORDERS[order])
    events = ORDERS[order]["attach"]
    assert {event[1] for event in events} == {container, puck}
    assert f"sld_eject_{colour}" in [event[2] for event in events if event[1] == puck]

    # In the bin when the gripper comes: straight in front of the ejector of its colour.
    taken = [event[0] for event in events if event[2] == "vgr_extend"][1]
    playback.at(taken)
    low, high = model().box(f"sld_eject_{colour}", {})
    assert low[2] < place_of(playback.world(puck))[2] < high[2]

    back = next(event[0] for event in events if event[2] == "WORKPIECES")
    assert ORDERS[order]["slot_changes"] == [[0.0, slot, "out"], [back, slot, "empty"]]
    assert ORDERS[order]["output"] == [events[-1][0], puck]

    playback.at(ORDERS[order]["duration"])
    assert playback.held[container][0] == "WORKPIECES"
    assert playback.held[puck][0] == "DPS"
    home = model().point(container, {})
    assert math.dist(place_of(playback.world(container)), home) < 1e-5
    x, _, z = place_of(playback.world(puck))
    low, high = model().box("DPS", {})
    assert low[0] < x < high[0] and low[2] < z < high[2]


@needs_parts
@pytest.mark.skipif(
    # Without node, but with THREE_JS_DIR, it is the dev shell and a mistake.
    "THREE_JS_DIR" not in os.environ,
    reason="needs THREE_JS_DIR (dev shell)",
)
def test_the_page_plays_a_queue_as_python_does() -> None:
    m = model()
    wishes = [{"slot": "B2", "colour": "red"}, {"slot": "C3", "colour": "white"}]
    events, start = [], 0.0
    for wish in wishes:
        order = ORDERS[wish["slot"], wish["colour"]]
        events += [start + event[0] for event in order["attach"]]
        start += order["duration"]
    # At each hand-over, shortly after it (slides), and between it and the next one.
    times = [
        t
        for a, b in zip(events, [*events[1:], start])
        for t in (a, a + 0.05, (a + b) / 2)
    ]
    times += [start * i / 40 for i in range(41)]
    nodes = [
        {
            "name": name,
            "parent": parent,
            "matrix": m.local[name],
            "rest": m.joints[name]["rest"] if name in m.joints else None,
        }
        for name, parent in m.parent.items()
    ]
    result = subprocess.run(
        ["node", "tests/js/play_queue.mjs"],
        input=json.dumps(
            {
                "nodes": nodes,
                "wishes": wishes,
                "specs": JOINTS["joints"],
                "book": BOOK,
                "times": times,
            }
        ),
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    page = json.loads(result.stdout)
    assert page["problems"] == []
    playback = Playback(m, page["timeline"])
    for t, places in zip(times, page["found"]):
        playback.at(t)
        for name, place in places.items():
            here = glb.transform(playback.world(name), (0.1, 0.1, 0.1))
            off = math.dist(place, here) * 1000
            assert off < 0.01, f"{name} at {t:.3f} s is {off:.3f} mm off"
    # At the end: the puck of the first order was taken away when the second one began.
    assert playback.held["workpiece_B2_red"][0] == BOOK["shelf"]["holder"]
    assert playback.held["workpiece_C3_blue"][0] == "DPS"
