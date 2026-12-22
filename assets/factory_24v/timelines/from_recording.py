"""Write a timeline that follows a recorded order: the cycle of make_demo.py at the times of the recording.

A recording has no positions of the axes. It has the state of each station
(f/i/state/NAME: code, active, target), the stock of the warehouse, the
order state, the NFC reader and the position of the camera. So the moves are
those of make_demo.py, and the recording says when:

- Each station has a clock of its own. A clock maps the time of the demo to
  the time of the recording, in straight pieces between the moments both
  have (MOMENTS below). Between two moments a station moves faster or slower
  than in the demo; where the recording shows it idle, it stands still.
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
import json
import sys
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_demo
from glb import JOINTS_FILE, PARTS_DIR, Model

# i/ptu/pos gives pan and tilt in units of the pan-tilt unit (factory_io/camera/ptu_position.py).
PTU_UNITS_PER_DEGREE = 0.0112

Event = tuple[float, str, dict]

# The moments of each station's clock, in the order they happen. A name that the recording does
# not give is placed after the one before it, as far behind as in the demo. A name of
# TRACK_MOMENTS is left out instead.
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


# Moments that make_demo.py does not mark: where a joint starts or stops for the first time
# after a marked moment, as (joint, moment, "starts" or "stops").
TRACK_MOMENTS: dict[str, tuple[str, str, str]] = {
    "belt_starts": ("hbw_belt", "container_out", "starts"),
    "vgr_leaves_hbw": ("vgr_rotate", "puck_taken", "starts"),
    "vgr_over_oven": ("vgr_rotate", "puck_taken", "stops"),
    "vgr_leaves_oven": ("vgr_rotate", "puck_in_oven", "starts"),
    "vgr_over_bin": ("vgr_rotate", "vgr_to_bin", "stops"),
    "vgr_leaves_bin": ("vgr_rotate", "puck_from_bin", "starts"),
    "vgr_over_nfc": ("vgr_rotate", "puck_from_bin", "stops"),
    "puck_leaves_nfc": ("vgr_lift", "puck_at_nfc", "starts"),
    "vgr_leaves_nfc": ("vgr_rotate", "puck_at_nfc", "starts"),
    "vgr_over_output": ("vgr_rotate", "puck_at_nfc", "stops"),
    "crane_at_oven": ("mpo_crane_travel", "puck_in_oven", "stops"),
    "crane_leaves_oven": ("mpo_crane_travel", "crane_at_oven", "starts"),
}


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


def demo_moments(timeline: make_demo.Timeline) -> dict[str, float]:
    """The marks of the demo, and the TRACK_MOMENTS read from its keys."""
    marks = dict(timeline.marks)
    for name, (joint, after, edge) in TRACK_MOMENTS.items():
        track = timeline.tracks[joint]
        moves = [(a[0], b[0]) for a, b in zip(track, track[1:]) if a[1] != b[1] and a[0] >= marks[after] - 1e-6]
        if not moves:
            raise ValueError(f"the demo does not move {joint} after {after}")
        marks[name] = moves[0][0 if edge == "starts" else 1]
    return marks


def place_moments(demo: dict[str, float], recorded: dict[str, float]) -> dict[str, float]:
    """A recording time for every moment of MOMENTS: the recorded one, or the demo's distance to a neighbour."""
    placed = dict(recorded)
    # The gripper waits for the container and goes down when it is there.
    placed.setdefault("vgr_lowers", placed["container_at_gripper"])
    # Moments that begin what the recording only shows the end of: as long before it as in the demo.
    for name, later in (
        ("mpo_eject", "on_sld_belt"),
        ("sld_eject", "puck_in_bin"),
        ("oven_opens", "puck_in_oven"),
        ("puck_at_nfc", "puck_leaves_nfc"),
    ):
        placed.setdefault(name, placed[later] - (demo[later] - demo[name]))

    def chain(names: tuple[str, ...]) -> None:
        names = tuple(name for name in names if name in placed or name not in TRACK_MOMENTS)
        for before, name in zip(names, names[1:]):
            placed.setdefault(name, placed[before] + demo[name] - demo[before])

    # The container waits on the belt until the gripper has the puck, so that moment of the
    # warehouse hangs on the gripper's clock.
    chain(MOMENTS["VGR"])
    placed.setdefault("container_leaves", placed["puck_taken"] + demo["container_leaves"] - demo["puck_taken"])
    for names in MOMENTS.values():
        chain(names)
    for station, names in MOMENTS.items():
        times = {name: placed[name] for name in names if name in placed}
        if list(times.values()) != sorted(times.values()):
            raise ValueError(f"{station}: the moments are not in order: {times}")
    return placed


def oven_and_saw(demo: dict[str, float], placed: dict[str, float]) -> tuple[float, float]:
    """How many seconds longer than in the demo the oven bakes and the saw runs."""

    def spare(first: str, last: str) -> float:
        return max((placed[last] - placed[first]) - (demo[last] - demo[first]), 0.0)

    if "crane_at_oven" in placed and "crane_leaves_oven" in placed:
        return spare("puck_in_oven", "crane_at_oven"), spare("crane_leaves_oven", "mpo_eject")
    # Nothing says how the time is shared.
    both = spare("puck_in_oven", "mpo_eject")
    return both * 0.6, both * 0.4


def clock(demo_times: list[float], recorded_times: list[float]) -> Callable[[float], float]:
    """Demo time to recording time: straight between the moments, at the speed of the demo outside them."""

    def at(time: float) -> float:
        if time <= demo_times[0]:
            return recorded_times[0] + time - demo_times[0]
        if time >= demo_times[-1]:
            return recorded_times[-1] + time - demo_times[-1]
        for i in range(len(demo_times) - 1):
            if time <= demo_times[i + 1]:
                span = demo_times[i + 1] - demo_times[i]
                share = (time - demo_times[i]) / span if span else 0.0
                return recorded_times[i] + share * (recorded_times[i + 1] - recorded_times[i])
        raise AssertionError("unreachable")

    return at


def camera_tracks(events: list[Event], joints: dict, end: float) -> dict[str, list[list]]:
    """Pan and tilt as recorded on i/ptu/pos, in degrees, inside the range of the joints."""
    ranges = {joint["name"]: joint["range"] for joint in joints["joints"] if joint["name"] in ("pan", "tilt")}
    tracks: dict[str, list[list]] = {"pan": [], "tilt": []}
    for time, topic, payload in events:
        if topic != "i/ptu/pos" or time > end:
            continue
        for name, track in tracks.items():
            low, high = ranges[name]
            value = round(min(max(payload[name] / PTU_UNITS_PER_DEGREE, low), high), 1)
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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("dataset", type=Path, help="a recorded set with all_topics.jsonl")
    parser.add_argument(
        "--slot", default="A1", help="the slot the order took its workpiece from (default: %(default)s)"
    )
    parser.add_argument(
        "--observed", type=Path, help="moments read from the frames; default: observed/NAME.json, if there is one"
    )
    parser.add_argument("--parts-dir", type=Path, default=PARTS_DIR, help="part files with the joint nodes")
    parser.add_argument("--joints", type=Path, default=JOINTS_FILE, help="joints.json of the same build")
    parser.add_argument("--out", type=Path, help="default: NAME.json beside this script, NAME the folder of the set")
    args = parser.parse_args()
    out = args.out or make_demo.TIMELINES_DIR / f"{args.dataset.name}.json"

    joints = json.loads(args.joints.read_text())
    model = Model(args.parts_dir, joints["joints"])
    events = read_events(args.dataset)
    recorded = recorded_moments(events, args.slot)
    observed_file = args.observed or make_demo.TIMELINES_DIR / "observed" / f"{args.dataset.name}.json"
    # A file that was asked for must be there; the default one is optional.
    observed = read_observed(observed_file) if args.observed or observed_file.exists() else {}
    known = recorded | {name: seen["t"] for name, seen in observed.items()}

    # First the demo as it is, to see how long the multi-processing station needs without waiting.
    plain = make_demo.demo(model, joints, slot=args.slot)
    plain_marks = demo_moments(plain)
    bake_more, saw_more = oven_and_saw(plain_marks, place_moments(plain_marks, known))
    bake_s, saw_s = 4.0 + bake_more, 2.0 + saw_more
    timeline = make_demo.demo(model, joints, slot=args.slot, bake_s=bake_s, saw_s=saw_s)
    marks = demo_moments(timeline)
    placed = place_moments(marks, known)

    stations = {station: [name for name in names if name in placed] for station, names in MOMENTS.items()}
    clocks = {
        station: clock([marks[name] for name in names], [placed[name] for name in names])
        for station, names in stations.items()
    }
    timeline.retime(clocks)
    end = max(placed.values()) + 2.0
    # The camera of the demo looks where the demo is; here it does what the recording says.
    for name in ("pan", "tilt"):
        timeline.tracks.pop(name, None)
    timeline.tracks.update(camera_tracks(events, joints, end))

    note = (
        f"The order of {args.dataset.name}, made by from_recording.py: the moves of make_demo.py, "
        f"timed by the station states {'and the camera frames ' if observed else ''}of the recording. The positions between two recorded moments are not measured."
    )
    document = timeline.to_json(out.stem, note)
    document["duration"] = round(end, 3)
    document["recorded"] = {
        "dataset": str(args.dataset),
        "slot": args.slot,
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
    }
    out.write_text(json.dumps(document, indent=1) + "\n")
    print(f"{out}: {end:.1f} s, {len(timeline.tracks)} joints, {len(timeline.attach)} hand-overs")
    for station, names in stations.items():
        for before, name in zip(names, names[1:]):
            demo_span = marks[name] - marks[before]
            span = placed[name] - placed[before]
            print(f"  {station} {before} -> {name}: demo {demo_span:5.1f} s, recording {span:5.1f} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
