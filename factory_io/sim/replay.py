"""Replay recorded FischerTechnik Learning Factory datasets to an MQTT broker.

Reads a dataset folder with factory_*.csv or factory_*.jsonl files (any set
under datasets/, including camera frames where recorded), converts every row
back into the JSON payload shape the factory publishes and
sends the messages to an MQTT broker in their original timestamp order, with
the original pauses between them (optionally sped up).

Payloads mimic the live factory (verified against a recording of the real broker
on 2026-11-02): "ts" is an ISO-8601 UTC string such as "2026-11-02T11:22:03.121Z",
empty text fields are "" and nested objects follow the team's NES MQTT queries
(nes/queries/capture/*.sql). Topic mapping lives in
TOPIC_SPECS. Use --ts-format epoch-ms to send numeric timestamps instead.

Example:
    uv run python -m factory_io.sim.replay datasets/given/TwoOrdersComplete --speed 10
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from settings import mock_factory_broker, real_factory_broker_host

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


def _command(row: Payload) -> Payload:
    # NES records the missing degree of "home" as null; the unit takes such a command only without the field.
    return {key: value for key, value in row.items() if value is not None}


def _fixed(topic: str) -> Callable[[Payload], str]:
    return lambda _row: topic


TOPIC_SPECS: dict[str, TopicSpec] = {
    "factory_bme680": TopicSpec(_fixed("i/bme680"), _flat),
    "factory_broadcast": TopicSpec(_fixed("f/i/broadcast"), _flat),
    "factory_cam": TopicSpec(_fixed("i/cam"), _flat),
    "factory_ldr": TopicSpec(_fixed("i/ldr"), _flat),
    "factory_nfc_ds": TopicSpec(_fixed("f/i/nfc/ds"), _workpiece),
    "factory_nfc_ds_local": TopicSpec(_fixed("fl/i/nfc/ds"), _workpiece),
    "factory_order": TopicSpec(_fixed("f/i/order"), _flat),
    "factory_ptu_pos": TopicSpec(_fixed("i/ptu/pos"), _flat),
    "factory_station_state": TopicSpec(
        lambda row: f"f/i/state/{row['station']}", _flat
    ),
    "factory_stock": TopicSpec(_fixed("f/i/stock"), _stock),
}


class UntimedFileError(ValueError):
    """The file has no ts column, so its rows cannot be placed on the replay timeline.

    This is a property of the recording, not of the topic: the first NES
    queries for f/i/nfc/ds left the timestamp out, although the factory
    sends one.
    """


# Recorded commands (o/ptu, f/o/order). Replaying them would not reproduce
# what the factory sent, it would issue the commands again.
# The camera commands are the exception when asked for: with them the mock
# camera goes through the moves of the recording.
CAMERA_COMMANDS = "factory_ptu_cmd"
CAMERA_COMMAND_SPEC = TopicSpec(_fixed("o/ptu"), _command)
CAMERA_POSITIONS = "factory_ptu_pos"
COMMAND_FILES: frozenset[str] = frozenset(
    {"factory_ptu_cmd", "factory_order_cmd", "factory_state_ack", "factory_nfc_ds_cmd"}
)

# The factory stamps some messages with placeholder dates (1601 during a
# failure, 1990 while waiting for an order). Anything before this is one.
EARLIEST_REAL_TS_MS = 946_684_800_000  # 2000-01-01


def parse_header(header: Sequence[str]) -> list[Column]:
    columns: list[Column] = []
    for cell in header:
        parts = cell.split(":")
        if len(parts) != 3:
            raise ValueError(
                f"unexpected header cell {cell!r}, expected name:TYPE:NULLABILITY"
            )
        name, nes_type, nullability = parts
        columns.append(Column(name, nes_type, nullability == "IS_NULLABLE"))
    return columns


def convert(raw: str, column: Column) -> JsonValue:
    """Convert one CSV cell to a JSON value according to its NES type."""
    if raw in NULL_MARKERS:
        # The live factory sends empty text fields as "", never as null.
        return "" if column.nes_type == "VARSIZED" else None
    if column.nes_type in {
        "UINT8",
        "UINT16",
        "UINT32",
        "UINT64",
        "INT8",
        "INT16",
        "INT32",
        "INT64",
    }:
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


def read_messages(
    csv_path: Path, spec: TopicSpec, start_order: int, iso_ts: bool
) -> list[Message]:
    with csv_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        header = next(reader, None)
        if header is None:
            return []
        columns = parse_header(header)
        if all(column.name != "ts" for column in columns):
            raise UntimedFileError(csv_path.name)
        if columns[0].name != "ts":
            raise ValueError(
                f"{csv_path.name}: first column must be 'ts', got {columns[0].name!r}"
            )
        messages: list[Message] = []
        for line_no, cells in enumerate(reader, start=2):
            if not cells:
                continue
            if len(cells) != len(columns):
                raise ValueError(
                    f"{csv_path.name}:{line_no}: expected {len(columns)} fields, got {len(cells)}"
                )
            row: Payload = {
                col.name: convert(cell, col) for col, cell in zip(columns, cells)
            }
            ts = row["ts"]
            if not isinstance(ts, int):
                raise ValueError(f"{csv_path.name}:{line_no}: missing timestamp")  # noqa: TRY004 - main() reports ValueError as a bad dataset
            if iso_ts:
                row["ts"] = epoch_ms_to_iso(ts)
            messages.append(
                Message(
                    ts, spec.topic(row), spec.shape(row), start_order + len(messages)
                )
            )
    return messages


def iso_to_epoch_ms(text: str) -> int:
    """'2026-09-30T13:05:40.420Z' -> epoch milliseconds."""
    normalized = text[:-1] + "+00:00" if text.endswith("Z") else text
    return round(datetime.fromisoformat(normalized).timestamp() * 1000)


def read_jsonl_messages(
    jsonl_path: Path, spec: TopicSpec, start_order: int, iso_ts: bool
) -> list[Message]:
    """Read one factory_*.jsonl file of either capture method.

    NES captures start with a schema header line and hold flattened rows,
    which get the same reshaping as CSV rows. Python captures (factory_io.record.capture)
    have no header and hold the payload as the factory sent it, so it is
    published unchanged.
    """
    with jsonl_path.open(encoding="utf-8") as handle:
        lines = [line for line in handle if line.strip()]
    if not lines:
        return []
    flattened = not lines[0].lstrip().startswith("{")
    if flattened:
        # NES writes the names quoted: "ts":VARSIZED:IS_NULLABLE,...
        header = next(csv.reader([lines[0].strip()]))
        if all(column.name != "ts" for column in parse_header(header)):
            raise UntimedFileError(jsonl_path.name)
        lines = lines[1:]

    rows: list[tuple[int | None, Payload]] = []
    for line_no, line in enumerate(lines, start=2 if flattened else 1):
        row: Payload = json.loads(line)
        ts = row.get("ts")
        if not isinstance(ts, str):
            raise ValueError(f"{jsonl_path.name}:{line_no}: missing timestamp")  # noqa: TRY004 - main() reports ValueError as a bad dataset
        ts_ms = iso_to_epoch_ms(ts)
        if not iso_ts:
            row["ts"] = ts_ms
        rows.append((ts_ms if ts_ms >= EARLIEST_REAL_TS_MS else None, row))

    # A placeholder date says nothing about when the message was sent, but
    # file order is arrival order: such a message takes the position of its
    # nearest dated neighbour, and its payload keeps the placeholder.
    known = [real_ts for real_ts, _ in rows if real_ts is not None]
    if not known:
        print(
            f"skip   {jsonl_path.name}: no message with a real timestamp",
            file=sys.stderr,
        )
        return []
    messages: list[Message] = []
    position: int = known[0]
    for real_ts, row in rows:
        if real_ts is not None:
            position = real_ts
        payload = spec.shape(row) if flattened else row
        messages.append(
            Message(position, spec.topic(row), payload, start_order + len(messages))
        )
    return messages


READERS = {".csv": read_messages, ".jsonl": read_jsonl_messages}


def load_dataset(
    dataset_dir: Path,
    only: frozenset[str] | None,
    iso_ts: bool = True,
    exclude: frozenset[str] = frozenset(),
    drive_mock_camera: bool = False,
) -> list[Message]:
    """The messages of a dataset in the order they were recorded.

    drive_mock_camera sends the recorded camera commands and leaves the
    recorded camera positions out: the mock camera then reports the
    positions, as an answer to the commands.
    """
    if drive_mock_camera:
        exclude = exclude | {CAMERA_POSITIONS}
    if not dataset_dir.is_dir():
        raise FileNotFoundError(f"dataset directory not found: {dataset_dir}")
    messages: list[Message] = []
    paths = sorted(
        path for path in dataset_dir.glob("factory_*") if path.suffix in READERS
    )
    for path in paths:
        name = path.stem
        if (only is not None and name not in only) or name in exclude:
            continue
        spec = TOPIC_SPECS.get(name)
        if name == CAMERA_COMMANDS and drive_mock_camera:
            spec = CAMERA_COMMAND_SPEC
        elif name in COMMAND_FILES:
            print(
                f"skip   {path.name}: recorded commands are not replayed",
                file=sys.stderr,
            )
            continue
        if spec is None:
            print(f"skip   {path.name}: no topic mapping", file=sys.stderr)
            continue
        try:
            loaded = READERS[path.suffix](path, spec, len(messages), iso_ts)
        except UntimedFileError:
            print(f"skip   {path.name}: recorded without a timestamp", file=sys.stderr)
            continue
        print(f"load   {path.name}: {len(loaded)} messages", file=sys.stderr)
        messages.extend(loaded)
    messages.sort(key=lambda message: (message.ts, message.order))
    return messages


def restamped(messages: Sequence[Message], start_ms: int) -> list[Message]:
    """The same messages, shifted in time so that the first one is at start_ms.

    A recording keeps the time it was made. Whatever is combined with it live
    (the mock camera, a windowed query) stamps the present, and the two only
    meet in one window when the recording is moved to the present too. A
    placeholder date in a payload stays what it is.
    """
    if not messages:
        return []
    shift_ms = start_ms - messages[0].ts
    shifted: list[Message] = []
    for message in messages:
        payload = dict(message.payload)
        ts = payload.get("ts")
        if isinstance(ts, str) and iso_to_epoch_ms(ts) == message.ts:
            payload["ts"] = epoch_ms_to_iso(message.ts + shift_ms)
        elif isinstance(ts, int) and not isinstance(ts, bool) and ts == message.ts:
            payload["ts"] = message.ts + shift_ms
        shifted.append(replace(message, ts=message.ts + shift_ms, payload=payload))
    return shifted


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
        self._client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2, client_id="factory-replay"
        )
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
    """Broker to replay onto: the arguments, else MOCK_FACTORY_BROKER_URI from .env."""
    if host is None or port is None:
        env_host, env_port = mock_factory_broker()
        host, port = host or env_host, port or env_port
    # Replayed messages are indistinguishable from live ones, so on the real
    # broker they would corrupt what every other subscriber sees.
    if host == real_factory_broker_host():
        raise ValueError(
            f"refusing to replay onto the real factory broker {host}; "
            "pass --host for a local broker or change MOCK_FACTORY_BROKER_URI in .env"
        )
    return host, port


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "dataset",
        type=Path,
        help="folder with factory_*.csv or factory_*.jsonl, e.g. datasets/given/Idle",
    )
    parser.add_argument(
        "--host",
        help="MQTT broker host (default: from MOCK_FACTORY_BROKER_URI in .env)",
    )
    parser.add_argument(
        "--port",
        type=int,
        help="MQTT broker port (default: from MOCK_FACTORY_BROKER_URI in .env)",
    )
    parser.add_argument(
        "--qos", type=int, choices=(0, 1, 2), default=0, help="MQTT QoS (default: 0)"
    )
    parser.add_argument(
        "--speed",
        type=positive_float,
        default=1.0,
        help="replay speed factor (default: 1 = real time)",
    )
    parser.add_argument(
        "--only",
        nargs="+",
        metavar="FILE",
        help="replay only these files, e.g. factory_order",
    )
    parser.add_argument(
        "--exclude",
        nargs="+",
        metavar="FILE",
        help="leave these files out, e.g. factory_ptu_pos factory_cam while the mock camera runs",
    )
    parser.add_argument(
        "--ts-format",
        choices=("iso", "epoch-ms"),
        default="iso",
        help="'iso' like the live factory (default) or numeric epoch milliseconds",
    )
    parser.add_argument(
        "--drive-mock-camera",
        action="store_true",
        help="send the recorded camera commands and leave out the recorded positions, so that the mock camera goes through the moves of the run",
    )
    parser.add_argument(
        "--restamp",
        action="store_true",
        help="shift every timestamp so that the recording starts now; needed when a windowed query combines it with something live such as the mock camera (use with speed 1)",
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="print messages instead of publishing"
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    only = frozenset(args.only) if args.only else None
    exclude = frozenset(args.exclude or ())
    try:
        messages = load_dataset(
            args.dataset,
            only,
            iso_ts=args.ts_format == "iso",
            exclude=exclude,
            drive_mock_camera=args.drive_mock_camera,
        )
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    if not messages:
        print("nothing to replay", file=sys.stderr)
        return 0

    if args.restamp:
        messages = restamped(messages, round(time.time() * 1000))
    span_s = (messages[-1].ts - messages[0].ts) / 1000.0
    print(
        f"replay {len(messages)} messages, {span_s:.0f} s of data, ~{span_s / args.speed:.0f} s at speed {args.speed}",
        file=sys.stderr,
    )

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
