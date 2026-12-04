"""Replay recorded FischerTechnik Learning Factory datasets to an MQTT broker.

Reads the CSV captures in a dataset folder (datasets/given/<Dataset>/factory_*.csv),
converts every row back into the JSON payload shape the factory publishes and
sends the messages to an MQTT broker in their original timestamp order, with
the original pauses between them (optionally sped up).

Payloads mimic the live factory (verified against a recording of the real broker
on 2026-11-02): "ts" is an ISO-8601 UTC string such as "2026-11-02T11:22:03.121Z",
empty text fields are "" and nested objects follow the team's NES MQTT queries
(nes/queries/capture/*.sql). Topic mapping lives in
TOPIC_SPECS. Use --ts-format epoch-ms to send numeric timestamps instead.

Example:
    uv run python -m harness.replay datasets/given/TwoOrdersComplete --speed 10
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from settings import factory_broker, real_factory_broker_host

JsonValue = Any  # str | int | float | bool | None | dict | list
Payload = dict[str, JsonValue]

NULL_MARKERS: frozenset[str] = frozenset({"", "NULL"})


@dataclass(frozen=True)
class Column:
    """One CSV column, parsed from a header cell such as ``ts:UINT64:NOT_NULLABLE``."""

    name: str
    nes_type: str
    nullable: bool


@dataclass(frozen=True)
class Message:
    """One MQTT message scheduled at ``ts`` (epoch milliseconds)."""

    ts: int
    topic: str
    payload: Payload
    order: int  # position in the input, keeps the sort stable across files


@dataclass(frozen=True)
class TopicSpec:
    """How the rows of one CSV file become MQTT messages."""

    topic: Callable[[Payload], str]
    shape: Callable[[Payload], Payload]


def _flat(row: Payload) -> Payload:
    return row


def _workpiece(row: Payload) -> Payload:
    """``workpiece_id`` -> ``{"workpiece": {"id": ...}}`` (factory_nfc_ds*)."""
    out: Payload = {}
    workpiece: Payload = {}
    for key, value in row.items():
        if key.startswith("workpiece_"):
            workpiece[key.removeprefix("workpiece_")] = value
        else:
            out[key] = value
    out["workpiece"] = workpiece
    return out


_SLOT_FIELD = re.compile(r"^slot(\d+)_(location|workpiece_(id|type|state))$")


def _stock(row: Payload) -> Payload:
    """``slotN_location`` / ``slotN_workpiece_id`` -> ``stockItems[N]`` (factory_stock)."""
    out: Payload = {}
    items: dict[int, Payload] = {}
    for key, value in row.items():
        match = _SLOT_FIELD.match(key)
        if match is None:
            out[key] = value
            continue
        item = items.setdefault(int(match.group(1)), {"workpiece": {}})
        if match.group(3) is None:
            item["location"] = value
        else:
            item["workpiece"][match.group(3)] = value
    out["stockItems"] = [items[index] for index in sorted(items)]
    return out


def _fixed(topic: str) -> Callable[[Payload], str]:
    return lambda _row: topic


TOPIC_SPECS: dict[str, TopicSpec] = {
    "factory_bme680": TopicSpec(_fixed("i/bme680"), _flat),
    "factory_broadcast": TopicSpec(_fixed("f/i/broadcast"), _flat),
    "factory_ldr": TopicSpec(_fixed("i/ldr"), _flat),
    "factory_nfc_ds_local": TopicSpec(_fixed("fl/i/nfc/ds"), _workpiece),
    "factory_order": TopicSpec(_fixed("f/i/order"), _flat),
    "factory_ptu_pos": TopicSpec(_fixed("i/ptu/pos"), _flat),
    "factory_station_state": TopicSpec(lambda row: f"f/i/state/{row['station']}", _flat),
    "factory_stock": TopicSpec(_fixed("f/i/stock"), _stock),
}

# f/i/nfc/ds carries no timestamp, so its rows cannot be placed on the replay timeline.
UNTIMED_FILES: frozenset[str] = frozenset({"factory_nfc_ds"})


def parse_header(header: Sequence[str]) -> list[Column]:
    columns: list[Column] = []
    for cell in header:
        parts = cell.split(":")
        if len(parts) != 3:
            raise ValueError(f"unexpected header cell {cell!r}, expected name:TYPE:NULLABILITY")
        name, nes_type, nullability = parts
        columns.append(Column(name, nes_type, nullability == "IS_NULLABLE"))
    return columns


def convert(raw: str, column: Column) -> JsonValue:
    """Convert one CSV cell to a JSON value according to its NES type."""
    if raw in NULL_MARKERS:
        # The live factory sends empty text fields as "", never as null.
        return "" if column.nes_type == "VARSIZED" else None
    if column.nes_type in {"UINT8", "UINT16", "UINT32", "UINT64", "INT8", "INT16", "INT32", "INT64"}:
        return int(raw)
    if column.nes_type in {"FLOAT32", "FLOAT64"}:
        return float(raw)
    if column.nes_type == "BOOLEAN":
        if raw not in {"true", "false"}:
            raise ValueError(f"column {column.name}: invalid boolean {raw!r}")
        return raw == "true"
    return raw  # VARSIZED and anything else stays a string


def epoch_ms_to_iso(epoch_ms: int) -> str:
    """1790771809225 -> '2026-09-30T...225Z', the timestamp format of the live factory."""
    moment = datetime.fromtimestamp(epoch_ms / 1000, tz=UTC)
    return moment.strftime("%Y-%m-%dT%H:%M:%S.") + f"{epoch_ms % 1000:03d}Z"


def read_messages(csv_path: Path, spec: TopicSpec, start_order: int, iso_ts: bool) -> list[Message]:
    with csv_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        header = next(reader, None)
        if header is None:
            return []
        columns = parse_header(header)
        if columns[0].name != "ts":
            raise ValueError(f"{csv_path.name}: first column must be 'ts', got {columns[0].name!r}")
        messages: list[Message] = []
        for line_no, cells in enumerate(reader, start=2):
            if not cells:
                continue
            if len(cells) != len(columns):
                raise ValueError(
                    f"{csv_path.name}:{line_no}: expected {len(columns)} fields, got {len(cells)}"
                )
            row: Payload = {col.name: convert(cell, col) for col, cell in zip(columns, cells)}
            ts = row["ts"]
            if not isinstance(ts, int):
                raise ValueError(f"{csv_path.name}:{line_no}: missing timestamp")  # noqa: TRY004 - main() reports ValueError as a bad dataset
            if iso_ts:
                row["ts"] = epoch_ms_to_iso(ts)
            messages.append(
                Message(ts, spec.topic(row), spec.shape(row), start_order + len(messages))
            )
    return messages


def load_dataset(dataset_dir: Path, only: frozenset[str] | None, iso_ts: bool = True) -> list[Message]:
    if not dataset_dir.is_dir():
        raise FileNotFoundError(f"dataset directory not found: {dataset_dir}")
    messages: list[Message] = []
    for csv_path in sorted(dataset_dir.glob("factory_*.csv")):
        name = csv_path.stem
        if only is not None and name not in only:
            continue
        if name in UNTIMED_FILES:
            print(f"skip   {csv_path.name}: topic has no timestamp", file=sys.stderr)
            continue
        spec = TOPIC_SPECS.get(name)
        if spec is None:
            print(f"skip   {csv_path.name}: no topic mapping", file=sys.stderr)
            continue
        loaded = read_messages(csv_path, spec, len(messages), iso_ts)
        print(f"load   {csv_path.name}: {len(loaded)} messages", file=sys.stderr)
        messages.extend(loaded)
    messages.sort(key=lambda message: (message.ts, message.order))
    return messages


def schedule(messages: Sequence[Message], speed: float) -> Iterator[Message]:
    """Yield messages at the moment they are due, relative to the first timestamp."""
    if not messages:
        return
    first_ts = messages[0].ts
    started = time.monotonic()
    for message in messages:
        due = started + (message.ts - first_ts) / 1000.0 / speed
        delay = due - time.monotonic()
        if delay > 0:
            time.sleep(delay)
        yield message


class Publisher:
    """Thin wrapper around paho-mqtt (2.x) so the rest of the script stays testable."""

    def __init__(self, host: str, port: int, qos: int) -> None:
        import paho.mqtt.client as mqtt  # imported lazily so --dry-run works without paho

        self._qos = qos
        self._client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="factory-replay")
        self._client.connect(host, port)
        self._client.loop_start()

    def publish(self, topic: str, payload: str) -> None:
        info = self._client.publish(topic, payload, qos=self._qos)
        info.wait_for_publish(timeout=10)
        if not info.is_published():
            raise RuntimeError(f"publish to {topic} did not complete")

    def close(self) -> None:
        self._client.loop_stop()
        self._client.disconnect()


def positive_float(text: str) -> float:
    value = float(text)
    if value <= 0:
        raise argparse.ArgumentTypeError("must be > 0")
    return value


def resolve_broker(host: str | None, port: int | None) -> tuple[str, int]:
    """Broker to replay onto: the arguments, else FACTORY_BROKER_URI from .env."""
    if host is None or port is None:
        env_host, env_port = factory_broker()
        host, port = host or env_host, port or env_port
    # Replayed messages are indistinguishable from live ones, so on the real
    # broker they would corrupt what every other subscriber sees.
    if host == real_factory_broker_host():
        raise ValueError(
            f"refusing to replay onto the real factory broker {host}; "
            "pass --host for a local broker or change FACTORY_BROKER_URI in .env"
        )
    return host, port


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("dataset", type=Path, help="folder with factory_*.csv, e.g. datasets/given/Idle")
    parser.add_argument("--host", help="MQTT broker host (default: from FACTORY_BROKER_URI in .env)")
    parser.add_argument("--port", type=int, help="MQTT broker port (default: from FACTORY_BROKER_URI in .env)")
    parser.add_argument("--qos", type=int, choices=(0, 1, 2), default=0, help="MQTT QoS (default: 0)")
    parser.add_argument("--speed", type=positive_float, default=1.0, help="replay speed factor (default: 1 = real time)")
    parser.add_argument("--only", nargs="+", metavar="FILE", help="replay only these files, e.g. factory_order")
    parser.add_argument(
        "--ts-format",
        choices=("iso", "epoch-ms"),
        default="iso",
        help="'iso' like the live factory (default) or numeric epoch milliseconds",
    )
    parser.add_argument("--dry-run", action="store_true", help="print messages instead of publishing")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    only = frozenset(args.only) if args.only else None
    try:
        messages = load_dataset(args.dataset, only, iso_ts=args.ts_format == "iso")
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    if not messages:
        print("nothing to replay", file=sys.stderr)
        return 0

    span_s = (messages[-1].ts - messages[0].ts) / 1000.0
    print(f"replay {len(messages)} messages, {span_s:.0f} s of data, ~{span_s / args.speed:.0f} s at speed {args.speed}", file=sys.stderr)

    publisher: Publisher | None = None
    if not args.dry_run:
        try:
            host, port = resolve_broker(args.host, args.port)
        except (RuntimeError, ValueError) as error:
            print(f"error: {error}", file=sys.stderr)
            return 1
        try:
            publisher = Publisher(host, port, args.qos)
        except (OSError, ImportError) as error:
            print(f"error: cannot connect to {host}:{port}: {error}", file=sys.stderr)
            return 1

    sent = 0
    try:
        for message in schedule(messages, args.speed):
            payload = json.dumps(message.payload, separators=(",", ":"))
            if publisher is None:
                print(f"{message.topic} {payload}")
            else:
                publisher.publish(message.topic, payload)
            sent += 1
            if sent % 100 == 0:
                print(f"sent   {sent}/{len(messages)}", file=sys.stderr)
    except KeyboardInterrupt:
        print(f"\ninterrupted after {sent}/{len(messages)} messages", file=sys.stderr)
        return 130
    finally:
        if publisher is not None:
            publisher.close()
    print(f"done   {sent} messages", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
