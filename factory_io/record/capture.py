"""Record factory MQTT traffic to JSONL files, without NebulaStream.

Run from the repo root:

    uv run python -m factory_io.record.capture OUT_DIR [--duration S] [--no-cam]

Writes one file per known topic, named like the NES sinks in
datasets/recorded/idle_long_20261026, plus all_topics.jsonl with every
message on the broker in arrival order, known topic or not.

Differences from the NES sinks, on purpose:
- no schema header line;
- payloads are kept whole (compact JSON), not flattened or projected, so
  f/i/stock stays nested;
- all_topics.jsonl references camera frames by their "ts" only; the image
  itself is in factory_cam.jsonl.
"""

import argparse
import json
import time
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import IO, Any

import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion

from factory_io.camera.cam_frame import CAM_TOPIC
from factory_io.camera.ptu_client import generate_ts
from settings import factory_broker

FILE_BY_SUBSCRIPTION = {
    "i/cam": "factory_cam.jsonl",
    "i/ptu/pos": "factory_ptu_pos.jsonl",
    "f/i/state/+": "factory_station_state.jsonl",
    "f/i/stock": "factory_stock.jsonl",
    "f/i/order": "factory_order.jsonl",
    "f/i/nfc/ds": "factory_nfc_ds.jsonl",
    "fl/i/nfc/ds": "factory_nfc_ds_local.jsonl",
    "i/bme680": "factory_bme680.jsonl",
    "i/ldr": "factory_ldr.jsonl",
    "f/i/broadcast": "factory_broadcast.jsonl",
    # Commands, so a recording shows what was asked of the factory and when.
    "o/ptu": "factory_ptu_cmd.jsonl",
    "f/o/order": "factory_order_cmd.jsonl",
    "f/o/state/ack": "factory_state_ack.jsonl",
    "fl/o/nfc/ds": "factory_nfc_ds_cmd.jsonl",
}
ALL_TOPICS_FILE = "all_topics.jsonl"

# Everything, so topics nobody listed (other teams' topics, new firmware)
# still end up in all_topics.jsonl.
EVERY_TOPIC = "#"

MessageListener = Callable[[str, Any], None]


def files_for_topic(topic: str) -> list[str]:
    """The per-topic files a message on topic is written to."""
    return [
        file_name
        for subscription, file_name in FILE_BY_SUBSCRIPTION.items()
        if mqtt.topic_matches_sub(subscription, topic)
    ]


class MqttCapture:
    """Writes every message on the broker to out_dir until stopped.

    message_counts is keyed by topic. With out_dir None nothing is written:
    the capture only counts and calls the listener.

    listener, if given, is called with (topic, decoded payload) for every
    message, on the MQTT network thread: keep it quick and do not publish
    from inside it.
    """

    def __init__(
        self,
        out_dir: Path | None,
        include_cam: bool = True,
        listener: MessageListener | None = None,
    ) -> None:
        self.out_dir = out_dir
        self.listener = listener
        self.message_counts: Counter[str] = Counter()
        self.include_cam = include_cam
        self.files: dict[str, IO[str]] = {}
        self.all_topics: IO[str] | None = None
        self.client = mqtt.Client(CallbackAPIVersion.VERSION2)
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message

    def open_files(self) -> None:
        if self.out_dir is None:
            return
        self.out_dir.mkdir(parents=True, exist_ok=True)
        for subscription, file_name in FILE_BY_SUBSCRIPTION.items():
            if self.include_cam or subscription != CAM_TOPIC:
                self.files[file_name] = (self.out_dir / file_name).open("a")
        self.all_topics = (self.out_dir / ALL_TOPICS_FILE).open("a")

    def close_files(self) -> None:
        for file in self.files.values():
            file.close()
        if self.all_topics is not None:
            self.all_topics.close()

    def start(self) -> None:
        self.open_files()
        self.client.connect(*factory_broker())
        self.client.loop_start()

    def stop(self) -> None:
        self.client.loop_stop()
        self.client.disconnect()
        self.close_files()

    def on_connect(
        self,
        client: mqtt.Client,
        userdata: Any,
        flags: Any,
        reason_code: Any,
        properties: Any,
    ) -> None:
        # Subscribing here renews the subscription after a reconnect.
        client.subscribe(EVERY_TOPIC)

    def on_message(self, client: mqtt.Client, userdata: Any, msg: mqtt.MQTTMessage) -> None:
        if msg.topic == CAM_TOPIC and not self.include_cam:
            return
        text = msg.payload.decode("utf-8", errors="replace")
        try:
            payload: Any = json.loads(text)
        except json.JSONDecodeError:
            payload = text

        self.message_counts[msg.topic] += 1
        for file_name in files_for_topic(msg.topic) if self.files else ():
            file = self.files[file_name]
            file.write(json.dumps(payload, separators=(",", ":")) + "\n")
            file.flush()

        logged_payload = payload
        if msg.topic == CAM_TOPIC and isinstance(payload, dict):
            logged_payload = {"ts": payload.get("ts")}
        if self.all_topics is not None:
            record = {"recv_ts": generate_ts(), "topic": msg.topic, "payload": logged_payload}
            self.all_topics.write(json.dumps(record, separators=(",", ":")) + "\n")
            self.all_topics.flush()

        if self.listener is not None:
            self.listener(msg.topic, payload)


def main() -> None:
    parser = argparse.ArgumentParser(description="Record factory MQTT topics to JSONL.")
    parser.add_argument("out_dir", type=Path)
    parser.add_argument("--duration", type=float, help="seconds to record; default until Ctrl-C")
    parser.add_argument("--no-cam", action="store_true", help="skip camera frames (i/cam)")
    args = parser.parse_args()

    capture = MqttCapture(args.out_dir, include_cam=not args.no_cam)
    capture.start()
    print(f"recording to {args.out_dir}, Ctrl-C to stop")
    try:
        if args.duration is None:
            while True:
                time.sleep(1)
        else:
            time.sleep(args.duration)
    except KeyboardInterrupt:
        pass
    finally:
        capture.stop()
    for topic, count in sorted(capture.message_counts.items()):
        print(f"{count:>7}  {topic}")


if __name__ == "__main__":
    main()
