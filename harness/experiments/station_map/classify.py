"""Label every recorded pose with the stations Haiku sees in its frame.

Needs no factory network, only the recording and API credentials:

    uv run python -m harness.experiments.station_map.classify POSES_JSONL [--out LABELS_JSONL]

Safe to rerun: poses that already have a label are skipped.
"""

import argparse
import json
from pathlib import Path
from typing import Literal

import anthropic
from pydantic import BaseModel, Field

from harness.frame_labels import (
    LabelRefused,
    StationName,
    label_frame,
    labelled_keys,
    read_jsonl,
)

QUESTION = (
    "Which stations are visible in this frame, and which single station is the "
    "main subject? Answer 'none' for primary if the frame mostly shows the "
    "table, floor, wall, ceiling or nothing recognisable."
)


class StationMapLabel(BaseModel):
    visible: list[StationName] = Field(description="Every station at least partly in the frame.")
    primary: StationName | Literal["none"] = Field(description="The station the frame is mainly of.")
    centred: float = Field(
        description="0 to 1: how well the primary station is centred and fully in frame. "
        "0 if primary is none."
    )
    note: str = Field(description="One short sentence on what the frame shows.")


def classify(poses_path: Path, labels_path: Path) -> None:
    client = anthropic.Anthropic()
    done = labelled_keys(labels_path, "index")
    with labels_path.open("a") as out:
        for line_number, pose in enumerate(read_jsonl(poses_path)):
            # Fall back to the line number for recordings without an index field.
            index = pose.get("index", line_number)
            if index in done:
                continue
            try:
                label = label_frame(client, str(pose["data"]), QUESTION, StationMapLabel)
            except LabelRefused as refusal:
                print(f"{index}: {refusal}")
                continue
            record = {
                "index": index,
                "pan_deg": pose["pan_deg"],
                "tilt_deg": pose["tilt_deg"],
                **label.model_dump(),
            }
            out.write(json.dumps(record) + "\n")
            out.flush()
            print(
                f"{index:>3}  pan {pose['pan_deg']:+7.1f} tilt {pose['tilt_deg']:+7.1f}  "
                f"{label.primary:<5} {label.centred:.1f}  {label.note}"
            )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("poses", type=Path)
    parser.add_argument("--out", type=Path, help="default: labels.jsonl next to the poses file")
    args = parser.parse_args()
    classify(args.poses, args.out or args.poses.with_name("labels.jsonl"))


if __name__ == "__main__":
    main()
