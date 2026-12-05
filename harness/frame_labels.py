"""Label camera frames with Claude Haiku. Shared by the experiments."""

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Literal

import anthropic
from anthropic.types import ImageBlockParam, MessageParam
from pydantic import BaseModel

LABEL_MODEL = "claude-haiku-5-5"

StationName = Literal["hbw", "vgr", "mpo", "sld", "dsi", "dso"]
STATIONS: tuple[StationName, ...] = ("hbw", "vgr", "mpo", "sld", "dsi", "dso")

# Haiku has no prior for what these stations look like, so the prompt has to
# describe them. Station ids match the f/i/state/<id> MQTT topics.
STATION_GUIDE = """\
You are looking at one frame from a pan-tilt camera mounted on a
fischertechnik "Training Factory Industry 4.0" model. The model is built from
small black, red and yellow plastic construction parts on grey base plates.
The workpieces are small round pucks, coloured white, red or blue.

The factory has these stations. Use exactly these ids:

- hbw: high-bay warehouse. A tall rack with a 3 by 3 grid of compartments
  holding small open containers, with a stacker crane on a rail in front.
- vgr: vacuum gripper robot. A three-axis robot on a rotating tower with a
  long horizontal arm ending in a suction cup. It carries pucks between the
  other stations.
- mpo: multi-processing station. A small kiln (oven) with a sliding door and
  a lamp, a rotating table with a milling head, and a short conveyor leaving
  it.
- sld: sorting line. A conveyor belt that passes through a covered colour
  sensor and ends in three ejectors pushing pucks into three chutes or bins.
- dsi: delivery station input. A small tray with a light barrier where new
  pucks are placed by hand.
- dso: delivery station output. A small tray where finished pucks are put
  down for pickup, next to an NFC reader.

The camera sits on the delivery station, so dsi and dso appear close to the
camera, seen from above. Parts of a station at the frame edge count as
visible but not as the primary subject.
"""

class LabelRefused(RuntimeError):
    pass


def image_block(data_uri: str) -> ImageBlockParam:
    """Turn the "data" field of an i/cam message into an API image block."""
    return {
        "type": "image",
        "source": {
            "type": "base64",
            "media_type": "image/jpeg",
            "data": data_uri.split(",", 1)[-1],
        },
    }


def label_frame[LabelModel: BaseModel](
    client: anthropic.Anthropic,
    data_uri: str,
    question: str,
    label_model: type[LabelModel],
) -> LabelModel:
    """Ask Haiku one question about one frame and return the parsed answer."""
    message: MessageParam = {
        "role": "user",
        "content": [image_block(data_uri), {"type": "text", "text": question}],
    }
    response = client.messages.parse(
        model=LABEL_MODEL,
        max_tokens=2000,
        system=STATION_GUIDE,
        messages=[message],
        output_format=label_model,
    )
    if response.stop_reason == "refusal" or response.parsed_output is None:
        raise LabelRefused(f"no label returned (stop_reason={response.stop_reason})")
    return response.parsed_output


def read_jsonl(path: Path) -> Iterator[dict[str, object]]:
    with path.open() as lines:
        for line in lines:
            if line.strip():
                record: dict[str, object] = json.loads(line)
                yield record


def labelled_keys(labels_path: Path, key: str) -> set[object]:
    """Keys already present in a labels file, so a rerun can skip them."""
    if not labels_path.exists():
        return set()
    return {record[key] for record in read_jsonl(labels_path)}
