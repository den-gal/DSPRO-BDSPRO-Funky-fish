"""The camera frames of i/cam run through a model inside NES.

Needs the NES build of this repository (DECODE_JPEG is our patch), a model
folder in CAM_MODEL_PATH and OpenVINO's ovc. The dev shell has all three;
without them the test is skipped.
"""

import base64
import json
import os
import shutil
import struct
import time
from pathlib import Path

import paho.mqtt.client as mqtt
import pytest

from factory_io.camera.cam_frame import CAM_TOPIC
from factory_io.sim.mock_broker import MockBroker
from nes.render import render
from nes.worker import NesReplSession, NesWorker
from settings import REPO_ROOT, mock_factory_broker

QUERY = REPO_ROOT / "nes/queries/dev/cam_classify.sql"
POSE_FRAMES = REPO_ROOT / "datasets/camera/poses/poses.jsonl"
LOGIT_COUNT = 1001
BROKEN_FRAME = "data:image/jpeg;base64,AAAA"
# NES converts the model and compiles the query before it reads the topic, and it says
# nowhere when it is ready. The frames are therefore sent again and again for this long.
PUBLISH_ROUNDS = 12
ROUND_PAUSE_S = 3.0


def missing_requirement() -> str | None:
    for name in ("NES_REPL_PATH", "NES_SINGLE_NODE_WORKER_PATH", "CAM_MODEL_PATH"):
        value = os.environ.get(name)
        if not value or not Path(value).exists():
            return f"{name} is not set or does not exist"
    if shutil.which("mosquitto") is None:
        return "mosquitto is not on PATH (enter the dev shell)"
    if shutil.which("ovc") is None:
        return "ovc (OpenVINO model converter) is not on PATH (enter the dev shell)"
    return None


def logits_of(row: dict[str, str]) -> tuple[float, ...]:
    raw = base64.b64decode(row["logits"])
    return struct.unpack(f"<{len(raw) // 4}f", raw)


@pytest.mark.skipif(missing_requirement() is not None, reason=str(missing_requirement()))
def test_every_frame_gets_the_output_of_the_model(tmp_path: Path) -> None:
    host, port = mock_factory_broker()
    recorded = [
        json.loads(line)["data"] for line in POSE_FRAMES.read_text().splitlines()[:2]
    ]
    frames = {"first": recorded[0], "second": recorded[1], "broken": BROKEN_FRAME}
    query = render(
        QUERY.read_text(),
        {
            "FACTORY_BROKER_URI": f"tcp://{host}:{port}",
            "CAM_MODEL_PATH": os.environ["CAM_MODEL_PATH"],
            "NES_SINK_DIR": str(tmp_path),
        },
    )

    with (
        MockBroker(host, port, tmp_path / "broker.log"),
        NesWorker(tmp_path, tmp_path / "worker.log"),
        NesReplSession(tmp_path / "repl.log") as repl,
    ):
        repl.submit(query)
        publisher = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        publisher.connect(host, port)
        publisher.loop_start()
        for _ in range(PUBLISH_ROUNDS):
            for name, data in frames.items():
                payload = json.dumps({"ts": name, "data": data})
                publisher.publish(CAM_TOPIC, payload, qos=2).wait_for_publish(timeout=10)
            time.sleep(ROUND_PAUSE_S)
        publisher.loop_stop()
        publisher.disconnect()

    sink = tmp_path / "cam_classify.jsonl"
    assert sink.exists(), (tmp_path / "repl.log").read_text()[-2000:]
    # The first line of a NES file sink is the schema, not a record.
    rows = [json.loads(line) for line in sink.read_text().splitlines() if line.startswith("{")]
    outputs: dict[str, set[tuple[float, ...]]] = {}
    for row in rows:
        outputs.setdefault(row["ts"], set()).add(logits_of(row))

    assert set(outputs) == set(frames)
    for name, seen in outputs.items():
        assert len(seen) == 1, f"the same picture gave different outputs for {name}"
        assert len(next(iter(seen))) == LOGIT_COUNT
    first, second, broken = (next(iter(outputs[name])) for name in ("first", "second", "broken"))
    assert first != second
    # A frame that is no picture still gives a row: the model sees a black picture.
    assert broken not in (first, second)
