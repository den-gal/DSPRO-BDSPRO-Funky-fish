"""Compare Haiku's frame labels with what the factory itself reported.

    uv run python -m harness.experiments.order_run.compare RUN_DIR

Ground truth comes from the recording: which stations were active at the time
of each frame (f/i/state/*) and which colour was ordered (run.json).
"""

import argparse
import bisect
import json
from pathlib import Path

from harness.frame_labels import read_jsonl


def active_stations_timeline(run_dir: Path) -> list[tuple[str, frozenset[str]]]:
    """(ts, stations active from ts on), in time order."""
    active: set[str] = set()
    timeline: list[tuple[str, frozenset[str]]] = []
    for state in read_jsonl(run_dir / "factory_station_state.jsonl"):
        station = str(state["station"])
        if state.get("active"):
            active.add(station)
        else:
            active.discard(station)
        timeline.append((str(state["ts"]), frozenset(active)))
    # Timestamps are same-format UTC ISO strings, so they sort as text.
    timeline.sort(key=lambda entry: entry[0])
    return timeline


def compare(run_dir: Path) -> None:
    ordered_colour = json.loads((run_dir / "run.json").read_text())["colour"]
    timeline = active_stations_timeline(run_dir)
    times = [ts for ts, _ in timeline]

    station_checked = station_agreed = 0
    colour_checked = colour_agreed = 0
    disagreements: list[str] = []

    for label in read_jsonl(run_dir / "labels.jsonl"):
        ts = str(label["ts"])
        position = bisect.bisect_right(times, ts) - 1
        active = timeline[position][1] if position >= 0 else frozenset()

        # Only frames taken while something was active have a station to check.
        if active:
            station_checked += 1
            if label["station"] in active:
                station_agreed += 1
            else:
                disagreements.append(f"{ts}  station: haiku={label['station']} factory={sorted(active)}")

        if label["workpiece_visible"]:
            colour_checked += 1
            if label["workpiece_colour"] == ordered_colour:
                colour_agreed += 1
            else:
                disagreements.append(
                    f"{ts}  colour: haiku={label['workpiece_colour']} ordered={ordered_colour}"
                )

    def rate(agreed: int, checked: int) -> str:
        return f"{agreed}/{checked}" + (f" ({agreed / checked:.0%})" if checked else "")

    print(f"station agreement (frames with an active station): {rate(station_agreed, station_checked)}")
    print(f"colour agreement (frames with a visible workpiece): {rate(colour_agreed, colour_checked)}")
    print(f"{len(disagreements)} disagreements:")
    for line in disagreements:
        print("  " + line)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("run_dir", type=Path)
    args = parser.parse_args()
    compare(args.run_dir)


if __name__ == "__main__":
    main()
