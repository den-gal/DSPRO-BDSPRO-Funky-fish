"""Write a timeline that follows a recorded order: the moves of order.py at the times of the recording.

A recording has no positions of the axes. It has the state of each station
(f/i/state/NAME: code, active, target), the stock of the warehouse, the
order state, the NFC reader and the position of the camera. So the moves are
those of order.py, and the recording says when:

- Each station has a clock of its own. A clock maps the time of the order to
  the time of the recording, in straight pieces between the moments both
  have (MOMENTS below). Between two moments a station moves faster or slower
  than in the order; where the recording shows it idle, it stands still.
- The oven and the saw report nothing. Their times are set so that the
  multi-processing station needs what the recording gave it.
- The camera is not planned: pan and tilt are the recorded positions.
- The stations report their state every 2 s, and the message comes up to
  1.5 s later. Moments read from the camera frames are more exact. They
  are in observed/NAME.json, NAME the folder of the set, and replace the
  moments of the messages. Without that file the messages are used alone.

Only the Python JSONL format (all_topics.jsonl, datasets/README.md) is read.

    uv run python assets/factory_24v/timelines/from_recording.py \
        datasets/recorded/order_white_20261130 [--slot A1] [--observed FILE] \
        [--parts-dir factory_models/factory_24v/parts] [--joints assets/factory_24v/joints.json]
"""

import argparse
import itertools
import json
import sys
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from glb import JOINTS_FILE, PARTS_DIR, REPO_ROOT, Model, digest
from order import BAKE_S, SAW_S, order
from timeline import TIMELINES_DIR

sys.path.insert(0, str(REPO_ROOT))
from factory_io.camera.ptu_position import PtuPosition, real_angles

Event = tuple[float, str, dict]

# The moments of each station's clock, in the order they happen. A name that the recording does
# not give is placed after the one before it, as far behind as in the order. A name of
# ONLY_IN_FRAMES is left out instead.
MOMENTS: dict[str, tuple[str, ...]] = {
    "HBW": (
        "hbw_start",
        "container_out",
        "belt_starts",
        "container_at_gripper",
        "container_leaves",
        "container_back",
        "hbw_parked",
    ),
    "VGR": (
        "vgr_start",
        "vgr_ready",
        "vgr_lowers",
        "puck_taken",
        "vgr_leaves_hbw",
        "vgr_over_oven",
        "puck_in_oven",
        "vgr_leaves_oven",
        "vgr_parked_1",
        "vgr_to_bin",
        "vgr_over_bin",
        "puck_from_bin",
        "vgr_leaves_bin",
        "vgr_over_nfc",
        "puck_at_nfc",
        "puck_leaves_nfc",
        "vgr_leaves_nfc",
        "vgr_over_output",
        "puck_delivered",
        "vgr_parked_2",
    ),
    "MPO": ("oven_opens", "puck_in_oven", "crane_at_oven", "crane_leaves_oven", "mpo_eject", "on_sld_belt"),
    "SLD": ("on_sld_belt", "sld_eject", "puck_in_bin"),
}


# Moments that only the camera frames can show. Without them the clock of the station runs on evenly.
ONLY_IN_FRAMES = frozenset(
    (
        "belt_starts",
        "vgr_leaves_hbw",
        "vgr_over_oven",
        "vgr_leaves_oven",
        "vgr_over_bin",
        "vgr_leaves_bin",
        "vgr_over_nfc",
        "vgr_leaves_nfc",
        "vgr_over_output",
        "crane_at_oven",
        "crane_leaves_oven",
    )
)


def seconds(stamp: str) -> float:
    return datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()


def read_events(dataset: Path) -> list[Event]:
    """Every message as (seconds after the order command, topic, payload)."""
    rows = [json.loads(line) for line in (dataset / "all_topics.jsonl").read_text().splitlines() if line]
    ordered = next((row for row in rows if row["topic"] == "f/o/order"), None)
    if ordered is None:
        raise ValueError(f"{dataset}: no order command (f/o/order) in all_topics.jsonl")
    start = seconds(ordered["recv_ts"])
    return [(seconds(row["recv_ts"]) - start, row["topic"], row["payload"]) for row in rows]


def recorded_moments(events: list[Event], slot: str) -> dict[str, float]:
    """The moments of the cycle that the recording shows, in seconds after the order command."""

    def first(topic: str, test: Callable[[dict], bool], after: float = 0.0) -> float:
        for time, name, payload in events:
            if name == topic and time >= after and isinstance(payload, dict) and test(payload):
                return time
        raise ValueError(f"the recording has no {topic} message for a moment after {after:.1f} s")

    def slot_listed(stock: dict) -> bool:
        return any(item.get("location") == slot for item in stock.get("stockItems", []))

    found: dict[str, float] = {}
    # Code 2 is "busy". "Active" is not "moves": it says that the station has the workpiece of the
    # order. The sorting line stays active while the puck lies in the bin, and the gripper is
    # inactive on its way home.
    found["hbw_start"] = first("f/i/state/hbw", lambda state: state["code"] == 2)
    found["vgr_start"] = first("f/i/state/vgr", lambda state: state["code"] == 2)
    # The stock drops the slot while its container is out, and lists it empty when it is back.
    found["container_out"] = first("f/i/stock", lambda stock: not slot_listed(stock))
    found["container_at_gripper"] = first("f/i/state/hbw", lambda state: state["code"] == 1, found["container_out"])
    found["puck_taken"] = first("f/i/state/hbw", lambda state: not state["active"], found["container_at_gripper"])
    found["container_back"] = first("f/i/stock", slot_listed, found["container_out"])
    found["puck_in_oven"] = first("f/i/state/mpo", lambda state: state["active"])
    found["hbw_parked"] = first(
        "f/i/state/hbw", lambda state: state["code"] == 1 and not state["active"], found["container_back"]
    )
    found["vgr_parked_1"] = first("f/i/state/vgr", lambda state: state["code"] == 1, found["puck_in_oven"])
    found["on_sld_belt"] = first("f/i/state/sld", lambda state: state["active"])
    found["puck_in_bin"] = first("f/i/state/sld", lambda state: state["code"] == 1, found["on_sld_belt"])
    found["vgr_to_bin"] = first("f/i/state/vgr", lambda state: state["code"] == 2, found["vgr_parked_1"])
    found["puck_from_bin"] = first("f/i/state/sld", lambda state: not state["active"], found["puck_in_bin"])
    # The reader reports when it has written the tag, which is the end of the stay on the reader.
    found["puck_leaves_nfc"] = first("f/i/nfc/ds", lambda _: True, found["puck_from_bin"])
    found["puck_delivered"] = first("f/i/order", lambda order: order.get("state") == "SHIPPED")
    found["vgr_parked_2"] = first("f/i/state/vgr", lambda state: state["code"] == 1, found["puck_delivered"])
    return found


def read_observed(path: Path) -> dict[str, dict]:
    """The moments somebody read from the camera frames, by name: t, between, frames, evidence."""
    moments = json.loads(path.read_text())["moments"]
    known = {name for names in MOMENTS.values() for name in names}
    for name, seen in moments.items():
        if name not in known:
            raise ValueError(f"{path}: {name} is not a moment of any station")
        low, high = seen["between"]
        if not low <= seen["t"] <= high:
            raise ValueError(f"{path}: {name}: t is not between the two frames")
    return moments


def place_moments(planned: dict[str, float], recorded: dict[str, float]) -> dict[str, float]:
    """A recording time for every moment of MOMENTS: the recorded one, or the distance to a neighbour in the order."""
    placed = dict(recorded)
    # The gripper waits for the container and goes down when it is there.
    placed.setdefault("vgr_lowers", placed["container_at_gripper"])
    # Moments that begin what the recording only shows the end of: as long before it as in the order.
    for name, later in (
        ("mpo_eject", "on_sld_belt"),
        ("sld_eject", "puck_in_bin"),
        ("oven_opens", "puck_in_oven"),
        ("puck_at_nfc", "puck_leaves_nfc"),
    ):
        placed.setdefault(name, placed[later] - (planned[later] - planned[name]))

    def chain(names: tuple[str, ...]) -> None:
        names = tuple(name for name in names if name in placed or name not in ONLY_IN_FRAMES)
        for before, name in itertools.pairwise(names):
            placed.setdefault(name, placed[before] + planned[name] - planned[before])

    # The container waits on the belt until the gripper has the puck, so that moment of the
    # warehouse hangs on the gripper's clock.
    chain(MOMENTS["VGR"])
    placed.setdefault("container_leaves", placed["puck_taken"] + planned["container_leaves"] - planned["puck_taken"])
    for names in MOMENTS.values():
        chain(names)
    for station, names in MOMENTS.items():
        times = {name: placed[name] for name in names if name in placed}
        if list(times.values()) != sorted(times.values()):
            raise ValueError(f"{station}: the moments are not in order: {times}")
    return placed


def oven_and_saw(planned: dict[str, float], placed: dict[str, float]) -> tuple[float, float]:
    """How many seconds longer than planned the oven bakes and the saw runs."""

    def spare(first: str, last: str) -> float:
        return max((placed[last] - placed[first]) - (planned[last] - planned[first]), 0.0)

    if "crane_at_oven" in placed and "crane_leaves_oven" in placed:
        return spare("puck_in_oven", "crane_at_oven"), spare("crane_leaves_oven", "mpo_eject")
    # Nothing says how the time is shared.
    both = spare("puck_in_oven", "mpo_eject")
    return both * 0.6, both * 0.4


def clock(planned_times: list[float], recorded_times: list[float]) -> Callable[[float], float]:
    """Planned time to recording time: straight between the moments, at the planned speed outside them."""

    def at(time: float) -> float:
        if time <= planned_times[0]:
            return recorded_times[0] + time - planned_times[0]
        if time >= planned_times[-1]:
            return recorded_times[-1] + time - planned_times[-1]
        for i in range(len(planned_times) - 1):
            if time <= planned_times[i + 1]:
                span = planned_times[i + 1] - planned_times[i]
                share = (time - planned_times[i]) / span if span else 0.0
                return recorded_times[i] + share * (recorded_times[i + 1] - recorded_times[i])
        raise AssertionError("unreachable")

    return at


def camera_joints(payload: dict) -> dict[str, float]:
    """The joints pan and tilt for one message of i/ptu/pos."""
    looks = real_angles(PtuPosition.from_units(payload["pan"], payload["tilt"]))
    return {"pan": looks.real_pan_deg, "tilt": looks.real_tilt_deg}


def camera_tracks(events: list[Event], joints: dict, end: float) -> dict[str, list[list]]:
    """Where the camera looked by i/ptu/pos, in true degrees, inside the range of the joints."""
    ranges = {joint["name"]: joint["range"] for joint in joints["joints"] if joint["name"] in ("pan", "tilt")}
    tracks: dict[str, list[list]] = {"pan": [], "tilt": []}
    for time, topic, payload in events:
        if topic != "i/ptu/pos" or time > end:
            continue
        pose = camera_joints(payload)
        for name, track in tracks.items():
            low, high = ranges[name]
            value = round(min(max(pose[name], low), high), 1)
            key = [round(max(time, 0.0), 3), value]
            if track and track[-1][0] == key[0]:
                # Messages from before the order all fall on 0; the last of them is the pose at the start.
                track[-1] = key
            elif len(track) >= 2 and track[-1][1] == value == track[-2][1]:
                # While the camera stands still, one key at each end of the rest is enough.
                track[-1] = key
            else:
                track.append(key)
    return {name: track for name, track in tracks.items() if track}


def state_changes(events: list[Event], end: float) -> list[list]:
    """What each station and the order reported, at each change: [seconds, name, code, active, target]."""
    last: dict[str, tuple] = {}
    changes: list[list] = []
    for time, topic, payload in events:
        if time > end or not isinstance(payload, dict):
            continue
        if topic.startswith("f/i/state/"):
            name = topic.rsplit("/", 1)[1]
            value: tuple = (payload["code"], bool(payload["active"]), payload.get("target") or "")
        elif topic == "f/i/order":
            name, value = "order", (payload.get("state", ""), payload.get("type", ""))
        else:
            continue
        if last.get(name) != value:
            last[name] = value
            changes.append([round(max(time, 0.0), 3), name, *value])
    return changes


def colour_ordered(events: list[Event]) -> str:
    return next(payload["type"].lower() for _, topic, payload in events if topic == "f/o/order")


def from_recording(model: Model, joints: dict, dataset: Path, observed_file: Path | None, slot: str | None = None) -> dict:
    """The timeline of a recorded set. slot: where the container came from, if observed_file does not say it. Prints how long each move takes in order() and in the recording."""
    events = read_events(dataset)
    colour = colour_ordered(events)
    observed = read_observed(observed_file) if observed_file else {}
    slot = slot or (json.loads(observed_file.read_text())["slot"] if observed_file else None)
    if slot is None:
        raise ValueError(f"{dataset.name}: no file in observed/ names the slot; give it with --slot")
    recorded = recorded_moments(events, slot)
    known = recorded | {name: seen["t"] for name, seen in observed.items()}

    # First the order as it is, to see how long the multi-processing station needs without waiting.
    plain = order(model, joints, slot, colour).marks
    bake_more, saw_more = oven_and_saw(plain, place_moments(plain, known))
    bake_s, saw_s = BAKE_S + bake_more, SAW_S + saw_more
    timeline = order(model, joints, slot, colour, bake_s, saw_s)
    marks = timeline.marks
    placed = place_moments(marks, known)

    stations = {station: [name for name in names if name in placed] for station, names in MOMENTS.items()}
    clocks = {
        station: clock([marks[name] for name in names], [placed[name] for name in names])
        for station, names in stations.items()
    }
    timeline.retime(clocks)
    end = max(placed.values()) + 2.0
    # The camera of order() looks where the puck is; here it does what the recording says.
    for name in ("pan", "tilt"):
        timeline.tracks.pop(name, None)
    timeline.tracks.update(camera_tracks(events, joints, end))

    print(f"{dataset.name}: {end:.1f} s, {len(timeline.tracks)} joints, {len(timeline.attach)} hand-overs")
    for station, names in stations.items():
        for before, name in itertools.pairwise(names):
            planned, span = marks[name] - marks[before], placed[name] - placed[before]
            print(f"  {station} {before} -> {name}: order {planned:5.1f} s, recording {span:5.1f} s")
    return {
        "name": dataset.name,
        "note": f"The order of {dataset.name}, made by from_recording.py: the moves of order.py, "
        f"timed by the station states {'and the camera frames ' if observed else ''}of the recording. "
        "The positions between two recorded moments are not measured.",
        **timeline.scene(),
        "duration": round(end, 3),
        "recorded": {
            "dataset": str(dataset.resolve().relative_to(REPO_ROOT)),
            "slot": slot,
            "moments": {name: round(time, 2) for name, time in sorted(placed.items(), key=lambda item: item[1])},
            "from_recording": sorted(recorded.keys() - observed.keys()),
            "from_frames": {
                name: {"between": seen["between"], "frames": seen["frames"]}
                # What the messages alone would have said, to see how far they are off.
                | ({"messages_say": round(recorded[name], 2)} if name in recorded else {})
                for name, seen in observed.items()
            },
            "bake_s": round(bake_s, 1),
            "saw_s": round(saw_s, 1),
            "states": state_changes(events, end),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("dataset", type=Path, help="a recorded set with all_topics.jsonl")
    parser.add_argument(
        "--slot", help="the slot the order took its workpiece from (default: slot in the file of --observed)"
    )
    parser.add_argument(
        "--observed", type=Path, help="moments read from the frames; default: observed/NAME.json, if there is one"
    )
    parser.add_argument("--parts-dir", type=Path, default=PARTS_DIR, help="part files with the joint nodes")
    parser.add_argument("--joints", type=Path, default=JOINTS_FILE, help="joints.json of the same build")
    parser.add_argument("--out", type=Path, help="default: NAME.json beside this script, NAME the folder of the set")
    args = parser.parse_args()

    joints = json.loads(args.joints.read_text())
    # A file that was asked for must be there; the default one is optional.
    default = TIMELINES_DIR / "observed" / f"{args.dataset.name}.json"
    observed = args.observed or (default if default.exists() else None)
    model = Model(args.parts_dir, joints["joints"])
    document = from_recording(model, joints, args.dataset, observed, args.slot)
    document["made_from"] = digest(args.parts_dir, args.joints)
    out = args.out or TIMELINES_DIR / f"{args.dataset.name}.json"
    out.write_text(json.dumps(document, indent=1) + "\n")
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
