#!/usr/bin/env python3
"""Check the NebulaStream twin/* output against the dataset that was replayed into the broker.

Workflow (home, local Mosquitto):
  1. start NES with wp1_analytics/queries/twin_all.sql (the WP2 / dataset format)
  2. record the NES output:
       docker run --rm eclipse-mosquitto:2 mosquitto_sub -h host.docker.internal -t 'twin/#' -F '%I %t %p' > twin.log
  3. replay a dataset with replay_factory.py (same folder as this script)
  4. stop the recording and run:
       python verify_twin_output.py <dataset folder> twin.log

The expected output is derived from exactly the payloads replay_factory.py publishes (load_dataset), so the
check covers what the queries do: field selection and renaming into the dataset format, ISO ts -> Unix ms,
status labels and the 1601 placeholder filter. For every twin topic the script compares expected and received
records as multisets (order does not matter, NES may batch several JSON lines into one MQTT message).
Topics outside TWIN_FIELDS (e.g. twin/analytics/...) are only counted.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from replay_factory import Message, load_dataset

PLACEHOLDER_TS = "1601-01-01T00:00:00.000Z"
FLOAT_DIGITS = 6
MAX_EXAMPLES = 3

Record = tuple[Any, ...]

# Status thresholds, identical to wp1_analytics/queries/twin/environment.sql: (good_low, good_high, moderate_low, moderate_high)
T_RANGES = (18.0, 26.0, 15.0, 30.0)
H_RANGES = (30.0, 60.0, 20.0, 70.0)
IAQ_LIMITS = (100.0, 200.0)

SLOT_KINDS: tuple[str, ...] = ("location", "workpiece_id", "workpiece_type", "workpiece_state")
WORKPIECE_KINDS: tuple[str, ...] = ("id", "type", "state")

# Output fields per twin topic, in the order the queries select them (the dataset format, "ts" in Unix ms).
TWIN_FIELDS: dict[str, tuple[str, ...]] = {
    "twin/factory_station_state": ("ts", "station", "code", "description", "active", "target"),
    "twin/factory_order": ("ts", "state", "type"),
    "twin/factory_stock": ("ts", *(f"slot{i}_{kind}" for i in range(9) for kind in SLOT_KINDS)),
    "twin/factory_bme680": ("ts", "t", "rt", "h", "rh", "p", "iaq", "aq", "gr", "t_status", "h_status", "iaq_status"),
    "twin/factory_ldr": ("ts", "br", "ldr"),
    "twin/factory_broadcast": ("ts", "hardwareId", "hardwareModel", "softwareName", "softwareVersion", "message"),
    "twin/factory_nfc_ds": ("ts", "workpiece_id", "workpiece_type", "workpiece_state"),
    "twin/factory_ptu_pos": ("ts", "pan", "tilt"),
}


def iso_to_ms(timestamp: str) -> int:
    """'2026-11-30T11:36:13.395Z' -> Unix epoch milliseconds (Python 3.10+)."""
    normalized = timestamp[:-1] + "+00:00" if timestamp.endswith("Z") else timestamp
    return round(datetime.fromisoformat(normalized).timestamp() * 1000)


def normalize(value: Any) -> Any:
    if isinstance(value, bool) or value is None or isinstance(value, str):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return round(value, FLOAT_DIGITS)
    raise TypeError(f"unexpected JSON value {value!r}")


def range_status(value: float, ranges: tuple[float, float, float, float]) -> str:
    good_low, good_high, moderate_low, moderate_high = ranges
    if good_low <= value <= good_high:
        return "Good"
    if moderate_low <= value <= moderate_high:
        return "Moderate"
    return "Warning"


def iaq_status(value: float) -> str:
    good_max, moderate_max = IAQ_LIMITS
    if value <= good_max:
        return "Good"
    if value <= moderate_max:
        return "Moderate"
    return "Warning"


def expected_twin_record(message: Message) -> tuple[str, dict[str, Any]] | None:
    """Map one replayed factory message to the twin topic and record the queries should produce."""
    payload = message.payload
    base: dict[str, Any] = {"ts": iso_to_ms(payload["ts"])}
    topic = message.topic

    def pick(*keys: str) -> dict[str, Any]:
        return {key: payload[key] for key in keys}

    if topic.startswith("f/i/state/"):
        return "twin/factory_station_state", base | pick("station", "code", "description", "active", "target")
    if topic == "f/i/order":
        return "twin/factory_order", base | pick("state", "type")
    if topic == "f/i/stock":
        slots: dict[str, Any] = {}
        for index, item in enumerate(payload["stockItems"]):
            workpiece = item.get("workpiece") or {}
            slots[f"slot{index}_location"] = item.get("location")
            for kind in WORKPIECE_KINDS:
                slots[f"slot{index}_workpiece_{kind}"] = workpiece.get(kind)
        return "twin/factory_stock", base | slots
    if topic == "i/bme680":
        values = pick("t", "rt", "h", "rh", "p", "iaq", "aq", "gr")
        labels = {
            "t_status": range_status(values["t"], T_RANGES),
            "h_status": range_status(values["h"], H_RANGES),
            "iaq_status": iaq_status(values["iaq"]),
        }
        return "twin/factory_bme680", base | values | labels
    if topic == "i/ldr":
        return "twin/factory_ldr", base | {"br": payload["br"], "ldr": float(payload["ldr"])}
    if topic == "f/i/broadcast":
        return "twin/factory_broadcast", base | pick("hardwareId", "hardwareModel", "softwareName", "softwareVersion", "message")
    if topic == "fl/i/nfc/ds":
        workpiece = payload.get("workpiece") or {}
        return "twin/factory_nfc_ds", base | {f"workpiece_{kind}": workpiece.get(kind) for kind in WORKPIECE_KINDS}
    if topic == "i/ptu/pos":
        return "twin/factory_ptu_pos", base | {"pan": float(payload["pan"]), "tilt": float(payload["tilt"])}
    return None


def to_record(twin_topic: str, data: dict[str, Any]) -> Record:
    return tuple(normalize(data[name]) for name in TWIN_FIELDS[twin_topic])


def expected_records(dataset: Path) -> dict[str, Counter[Record]]:
    expected: dict[str, Counter[Record]] = {topic: Counter() for topic in TWIN_FIELDS}
    for message in load_dataset(dataset, only=None):
        if message.payload.get("ts") == PLACEHOLDER_TS:
            continue
        mapped = expected_twin_record(message)
        if mapped is not None:
            twin_topic, data = mapped
            expected[twin_topic][to_record(twin_topic, data)] += 1
    return expected


_LOG_LINE = re.compile(r"^\S+ (\S+) (.*)$")


def read_twin_log(log_path: Path) -> Iterator[tuple[str, str]]:
    """Yield (topic, json_line) pairs; payload lines after the first one of a message have no prefix."""
    current_topic: str | None = None
    with log_path.open(encoding="utf-8") as handle:
        for raw in handle:
            line = raw.rstrip("\n")
            if not line.strip():
                continue
            if line.lstrip().startswith("{"):
                if current_topic is not None:
                    yield current_topic, line.strip()
                continue
            match = _LOG_LINE.match(line)
            if match is None:
                continue
            current_topic, payload = match.group(1), match.group(2)
            for part in payload.splitlines():
                if part.strip():
                    yield current_topic, part.strip()


@dataclass
class Received:
    records: dict[str, Counter[Record]] = field(default_factory=lambda: {topic: Counter() for topic in TWIN_FIELDS})
    malformed: Counter[str] = field(default_factory=Counter)
    ts_not_ms: Counter[str] = field(default_factory=Counter)
    unknown_topics: Counter[str] = field(default_factory=Counter)


def received_records(log_path: Path) -> Received:
    received = Received()
    for topic, line in read_twin_log(log_path):
        if topic not in TWIN_FIELDS:
            received.unknown_topics[topic] += 1
            continue
        try:
            data = json.loads(line)
            record = to_record(topic, data)
        except (json.JSONDecodeError, KeyError, TypeError):
            received.malformed[topic] += 1
            continue
        if not isinstance(data["ts"], int) or isinstance(data["ts"], bool):
            received.ts_not_ms[topic] += 1
        received.records[topic][record] += 1
    return received


def describe(record: Record, fields: Sequence[str]) -> str:
    return ", ".join(f"{name}={value!r}" for name, value in zip(fields, record))


def report(expected: dict[str, Counter[Record]], received: Received, show: Callable[[str], None]) -> bool:
    all_ok = True
    for topic, fields in TWIN_FIELDS.items():
        want, got = expected[topic], received.records[topic]
        matched = sum((want & got).values())
        missing, extra = want - got, got - want
        n_want, n_got = sum(want.values()), sum(got.values())
        ok = not missing and not extra and not received.malformed[topic] and not received.ts_not_ms[topic]
        all_ok &= ok
        show(f"{'OK  ' if ok else 'FAIL'} {topic:28} expected {n_want:5}  received {n_got:5}  matched {matched:5}"
             f"  missing {sum(missing.values()):4}  unexpected {sum(extra.values()):4}"
             f"  malformed {received.malformed[topic]:3}  ts not ms {received.ts_not_ms[topic]:3}")
        for label, bucket in (("missing", missing), ("unexpected", extra)):
            for record in list(bucket)[:MAX_EXAMPLES]:
                show(f"       {label}: {describe(record, fields)}")
    for topic, count in received.unknown_topics.items():
        show(f"note: {count} messages on unexpected topic {topic}")
    return all_ok


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("dataset", type=Path, help="dataset folder that was replayed (factory_*.csv)")
    parser.add_argument("twin_log", type=Path, help="recording of twin/# written by mosquitto_sub -F '%%I %%t %%p'")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        expected = expected_records(args.dataset)
        received = received_records(args.twin_log)
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    all_ok = report(expected, received, print)
    print("\nRESULT:", "all twin outputs match the replayed data" if all_ok else "differences found (see above)")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
