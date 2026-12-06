"""Convert a raw MQTT recording of the Learning Factory into per-topic CSV files.

Input: a log written by
    mosquitto_sub -h 192.168.0.10 -t '#' -F '%I %t %p' > factory_<date>.log
where every line is "<receive time> <topic> <json payload>".

Output: one factory_*.csv per topic, with exactly the same columns and header
format (name:TYPE:NULLABILITY) as the professor's test datasets, so the files
can be replayed with factory_io.sim.replay or pasted into NES system tests.
The column layout is copied from an existing dataset folder (--template).

The factory sends "ts" as an ISO-8601 string ("2026-11-02T12:22:45.861Z");
it is converted to Unix epoch milliseconds like in the test datasets.
Camera frames (i/cam) and command topics (f/o/..., fl/o/...) are not converted.

Example:
    uv run python -m factory_io.record.log_to_csv recordings/factory_20261102_1322.log \
        --template datasets/given/TwoOrdersComplete
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter
from collections.abc import Iterable, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

# CSV file name (without .csv) for every input topic that has a test-dataset equivalent.
TOPIC_TO_FILE: dict[str, str] = {
    "i/bme680": "factory_bme680",
    "f/i/broadcast": "factory_broadcast",
    "i/ldr": "factory_ldr",
    "f/i/nfc/ds": "factory_nfc_ds",
    "fl/i/nfc/ds": "factory_nfc_ds_local",
    "f/i/order": "factory_order",
    "i/ptu/pos": "factory_ptu_pos",
    "f/i/stock": "factory_stock",
}
STATION_STATE_PREFIX = "f/i/state/"
STATION_STATE_FILE = "factory_station_state"

_STOCK_ITEM = re.compile(r"^stockItems_(\d+)_")


def file_for_topic(topic: str) -> str | None:
    if topic.startswith(STATION_STATE_PREFIX):
        return STATION_STATE_FILE
    return TOPIC_TO_FILE.get(topic)


def iso_to_epoch_ms(text: str) -> int:
    """'2026-11-02T12:22:45.861Z' -> 1793622165861 (works on Python 3.10+)."""
    normalized = text[:-1] + "+00:00" if text.endswith("Z") else text
    return round(datetime.fromisoformat(normalized).timestamp() * 1000)


def flatten(value: Any, prefix: str = "") -> dict[str, Any]:
    """{"workpiece": {"id": 1}} -> {"workpiece_id": 1}; lists use their index."""
    if isinstance(value, dict):
        items: Iterable[tuple[str, Any]] = value.items()
    elif isinstance(value, list):
        items = ((str(index), item) for index, item in enumerate(value))
    else:
        return {prefix: value}
    flat: dict[str, Any] = {}
    for key, item in items:
        flat.update(flatten(item, f"{prefix}_{key}" if prefix else key))
    return flat


def to_columns(payload: dict[str, Any]) -> dict[str, Any]:
    """Flatten a payload and rename stock fields to the dataset names (slotN_...)."""
    flat = flatten(payload)
    return {_STOCK_ITEM.sub(lambda m: f"slot{m.group(1)}_", key): value for key, value in flat.items()}


def format_cell(value: Any, nes_type: str) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if nes_type in {"FLOAT32", "FLOAT64"}:
        return repr(float(value))
    return str(value)


def read_template(template_dir: Path, file_name: str) -> list[str]:
    path = template_dir / f"{file_name}.csv"
    with path.open(newline="", encoding="utf-8") as handle:
        header = next(csv.reader(handle), None)
    if not header:
        raise ValueError(f"template {path} has no header")
    return header


def convert(log_path: Path, template_dir: Path, out_dir: Path) -> int:
    rows: dict[str, list[list[str]]] = {}
    headers: dict[str, list[str]] = {}
    skipped: Counter[str] = Counter()
    problems: Counter[str] = Counter()

    with log_path.open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            parts = line.rstrip("\n").split(" ", 2)
            if len(parts) != 3:
                problems["malformed line"] += 1
                continue
            _received, topic, raw_payload = parts
            file_name = file_for_topic(topic)
            if file_name is None:
                skipped[topic] += 1
                continue
            try:
                payload = json.loads(raw_payload)
            except json.JSONDecodeError:
                problems[f"invalid JSON on {topic}"] += 1
                continue
            if not isinstance(payload, dict):
                problems[f"non-object JSON on {topic}"] += 1
                continue

            header = headers.get(file_name)
            if header is None:
                header = headers[file_name] = read_template(template_dir, file_name)
            columns = to_columns(payload)

            cells: list[str] = []
            for cell_spec in header:
                name, nes_type, nullability = cell_spec.split(":")
                value = columns.get(name)
                if name == "ts" and isinstance(value, str):
                    try:
                        value = iso_to_epoch_ms(value)
                    except ValueError:
                        problems[f"bad ts on {topic} (line {line_no})"] += 1
                        value = None
                if value is None and nullability == "NOT_NULLABLE" and nes_type != "VARSIZED":
                    problems[f"missing {name} on {topic}"] += 1
                cells.append(format_cell(value, nes_type))
            rows.setdefault(file_name, []).append(cells)

    if not rows:
        print("no convertible messages found", file=sys.stderr)
        return 1

    out_dir.mkdir(parents=True, exist_ok=True)
    for file_name, file_rows in sorted(rows.items()):
        if headers[file_name][0].startswith("ts:"):
            # factory_nfc_ds has no "ts" column; keep its rows in arrival order
            file_rows.sort(key=lambda cells: int(cells[0]) if cells[0] else 0)
        with (out_dir / f"{file_name}.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(headers[file_name])
            writer.writerows(file_rows)
        print(f"wrote  {file_name}.csv: {len(file_rows)} rows", file=sys.stderr)
    for topic, count in sorted(skipped.items()):
        print(f"skip   {topic}: {count} messages (no dataset equivalent)", file=sys.stderr)
    for problem, count in sorted(problems.items()):
        print(f"warn   {problem}: {count}x", file=sys.stderr)
    return 0


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("log", type=Path, help="recording written by mosquitto_sub -F '%%I %%t %%p'")
    parser.add_argument("--template", type=Path, required=True, help="dataset folder whose CSV headers are reused")
    parser.add_argument("--out", type=Path, help="output folder (default: next to the log, named after it)")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    out_dir: Path = args.out or args.log.with_suffix("")
    try:
        return convert(args.log, args.template, out_dir)
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
