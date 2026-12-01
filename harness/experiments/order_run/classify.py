"""Label the camera frames of a recorded order run with Haiku.

Needs no factory network, only the recording and API credentials:

    uv run python -m harness.experiments.order_run.classify RUN_DIR [--every N]

Safe to rerun: frames that already have a label are skipped.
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
    "Which station is this frame mainly showing, and is a workpiece (a small "
    "round puck) visible? If one is, what colour is it? Only report a "
    "workpiece you can actually see, not one you assume is there."
)


class OrderFrameLabel(BaseModel):
    station: StationName | Literal["none"] = Field(description="The station the frame is mainly of.")
    workpiece_visible: bool
    workpiece_colour: Literal["WHITE", "RED", "BLUE", "none"] = Field(
        description="Colour of the visible workpiece; none if no workpiece is visible."
    )
    note: str = Field(description="One short sentence on what is happening in the frame.")


def classify(run_dir: Path, every: int) -> None:
    client = anthropic.Anthropic()
    labels_path = run_dir / "labels.jsonl"
    done = labelled_keys(labels_path, "ts")
    with labels_path.open("a") as out:
        for frame_number, frame in enumerate(read_jsonl(run_dir / "factory_cam.jsonl")):
            if frame_number % every or frame["ts"] in done:
                continue
            try:
                label = label_frame(client, str(frame["data"]), QUESTION, OrderFrameLabel)
            except LabelRefused as refusal:
                print(f"{frame['ts']}: {refusal}")
                continue
            out.write(json.dumps({"ts": frame["ts"], **label.model_dump()}) + "\n")
            out.flush()
            print(
                f"{frame['ts']}  {label.station:<5} "
                f"{label.workpiece_colour if label.workpiece_visible else '-':<6} {label.note}"
            )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("run_dir", type=Path)
    # i/cam publishes several frames per second; one every couple of seconds
    # is plenty for following a workpiece through the factory.
    parser.add_argument("--every", type=int, default=8, help="label every Nth frame")
    args = parser.parse_args()
    classify(args.run_dir, args.every)


if __name__ == "__main__":
    main()
