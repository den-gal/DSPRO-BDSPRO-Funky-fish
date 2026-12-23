"""The virtual factory: an order on f/o/order, and the messages that the real factory would send."""

import itertools
import json
import shutil
import socket
import threading
import time
from datetime import datetime
from pathlib import Path

import paho.mqtt.client as mqtt
import pytest

from factory_io.sim.local_broker import LocalBroker
from factory_io.sim.virtual_camera import VirtualCamera
from factory_io.sim.virtual_factory import VirtualFactory
from factory_state.order_plan import load_plans
from settings import REPO_ROOT

PLANS = load_plans()
RECORDING = REPO_ROOT / "datasets/recorded/order_white_20261130/all_topics.jsonl"
CAMERA_TOPICS = {"i/cam", "i/ptu/pos", "o/ptu"}
# The room and the light: they do not follow the order.
SENSOR_TOPICS = {"i/bme680", "i/ldr"}


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port: int = probe.getsockname()[1]
        return port


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


Sent = tuple[float, str, dict[str, object]]


def run_order(
    colour: str = "WHITE", seconds: float = 180.0
) -> tuple[list[Sent], VirtualFactory]:
    """All messages of one order that is placed at 0, without a broker and without waiting."""
    clock = FakeClock()
    factory = VirtualFactory(PLANS, clock=clock, seed=1)
    sent: list[Sent] = []
    begin = clock.now
    assert factory.handle_order(json.dumps({"type": colour, "ts": "x"}).encode())
    while clock.now < begin + seconds:
        for topic, payload in factory.messages():
            sent.append((clock.now - begin, topic, json.loads(payload)))
        clock.now += 0.1
    return sent, factory


def steps(messages: list[tuple[str, dict[str, object]]]) -> dict[str, list[str]]:
    """Topic -> its payloads without the time, without repeats."""
    found: dict[str, list[str]] = {}
    for topic, payload in messages:
        # Ids and times are not those of the recording.
        text = json.dumps({k: v for k, v in payload.items() if k != "ts"})
        if found.setdefault(topic, [""])[-1] != text:
            found[topic].append(text)
    return {topic: texts[1:] for topic, texts in found.items()}


def recorded() -> list[tuple[str, dict[str, object]]]:
    rows = [json.loads(line) for line in RECORDING.read_text().splitlines()]
    return [(row["topic"], row["payload"]) for row in rows]


def test_it_sends_the_topics_of_the_real_factory() -> None:
    sent, _ = run_order()
    real = {topic for topic, _ in recorded()} - CAMERA_TOPICS - SENSOR_TOPICS
    # The order itself comes from outside.
    assert {topic for _, topic, _ in sent} == real - {"f/o/order"}


def test_the_states_and_the_order_are_those_of_the_recording() -> None:
    sent, _ = run_order()
    ours, real = steps([(topic, p) for _, topic, p in sent]), steps(recorded())
    for topic in real:
        if topic.startswith("f/i/state/") or topic == "f/i/order":
            assert sorted(json.loads(ours[topic][-1])) == sorted(
                json.loads(real[topic][-1])
            )
            assert [json.loads(text) for text in ours[topic]] == [
                json.loads(text) for text in real[topic]
            ]


def test_the_stock_has_the_form_of_the_recording() -> None:
    sent, _ = run_order()

    def forms(messages: list[tuple[str, dict[str, object]]]) -> list[object]:
        """What the message says about A1, without the ids."""
        found: list[object] = []
        for topic, payload in messages:
            if topic != "f/i/stock":
                continue
            items = payload["stockItems"]
            assert isinstance(items, list) and len(items) == 9
            piece = {k: v for k, v in items[0]["workpiece"].items() if k != "id"}
            form = (items[0]["location"], piece)
            if not found or found[-1] != form:
                found.append(form)
        return found

    assert forms([(topic, p) for _, topic, p in sent]) == forms(recorded())


def test_the_tag_has_the_form_of_the_recording() -> None:
    sent, _ = run_order()
    ours = [(topic, p) for _, topic, p in sent if topic.endswith("nfc/ds")]
    real = [(topic, p) for topic, p in recorded() if topic.endswith("nfc/ds")]
    assert [topic for topic, _ in ours] == [topic for topic, _ in real]
    for (_, mine), (_, theirs) in zip(ours, real):
        assert sorted(mine) == sorted(theirs)
        history, real_history = mine["history"], theirs["history"]
        assert isinstance(history, list) and isinstance(real_history, list)
        assert [entry["code"] for entry in history] == [
            entry["code"] for entry in real_history
        ]
        times = [datetime.fromisoformat(entry["ts"]) for entry in history]
        assert times == sorted(times)
        assert isinstance(mine["workpiece"], dict)
        assert mine["workpiece"]["type"] == "WHITE"
        assert mine["workpiece"]["state"] == "PROCESSED"


def test_a_state_comes_late_as_from_the_real_factory() -> None:
    sent, _ = run_order()
    # The gripper starts after half a second; it is asked every 2 s and the answer needs more than a second.
    first_busy = next(
        t for t, topic, p in sent if topic == "f/i/state/vgr" and p["code"] == 2
    )
    assert 1.5 < first_busy < 5
    times = [t for t, topic, _ in sent if topic == "f/i/state/vgr"]
    gaps = [b - a for a, b in itertools.pairwise(times)]
    assert 1.8 < sum(gaps) / len(gaps) < 2.2


@pytest.mark.parametrize(
    "payload", [b"", b"[]", b"{}", b'{"type": "GREEN"}', b'{"type": 3}', b"\xff"]
)
def test_what_is_no_order_changes_nothing(payload: bytes) -> None:
    factory = VirtualFactory(PLANS)
    assert not factory.handle_order(payload)
    assert factory.state.orders == []


def test_an_order_from_the_page_goes_over_the_broker_like_any_other() -> None:
    clock = FakeClock()
    factory = VirtualFactory(PLANS, clock=clock)
    assert factory.handle_page({"do": "order", "slot": "C3", "colour": "blue"}) == ""
    commands = [p for topic, p in factory.messages() if topic == "f/o/order"]
    assert len(commands) == 1
    # As the dashboard sends it, without the slot. Whoever records the topic sees the order.
    assert sorted(json.loads(commands[0])) == ["ts", "type"]
    assert factory.state.orders == []
    assert factory.handle_order(commands[0].encode())
    assert [order.plan.slot for order in factory.state.orders] == ["C3"]


def test_the_page_hears_why_an_order_is_not_possible() -> None:
    factory = VirtualFactory(PLANS)
    assert "A1" in factory.handle_page({"do": "order", "slot": "A1", "colour": "red"})
    assert "dance" in factory.handle_page({"do": "dance"})
    assert [topic for topic, _ in factory.messages() if topic == "f/o/order"] == []


def test_the_page_is_told_what_to_show() -> None:
    _, factory = run_order(seconds=60)
    view = factory.view()
    assert view["orders"] == [{"slot": "A1", "colour": "white"}]
    # The place in the movement and not the time: the factory is slower than the model.
    order = factory.state.orders[0]
    assert view["at"] == pytest.approx(order.pace.plan(60), abs=0.3)
    assert view["rate"] == pytest.approx(order.pace.rate(60), abs=0.001)
    assert view["rack"]["A1"] == "white" and len(view["rack"]) == 9
    assert ["mpo", 2, True, ""] in view["states"]
    assert ["order", "IN_PROCESS", "WHITE"] in view["states"]
    before = view["run"]
    assert factory.handle_page({"do": "reset"}) == ""
    assert factory.view()["run"] != before
    assert factory.view()["orders"] == []


@pytest.mark.skipif(
    shutil.which("mosquitto") is None,
    reason="mosquitto is not on PATH (enter the dev shell)",
)
def test_stations_and_camera_answer_over_one_connection(tmp_path: Path) -> None:
    port = free_port()
    seen: dict[str, list[dict[str, object]]] = {}
    changed = threading.Condition()

    def on_message(
        client: mqtt.Client, userdata: object, message: mqtt.MQTTMessage
    ) -> None:
        with changed:
            seen.setdefault(message.topic, []).append(json.loads(message.payload))
            changed.notify_all()

    def arrives(topic: str, key: str, value: object) -> bool:
        with changed:
            return changed.wait_for(
                lambda: any(p.get(key) == value for p in seen.get(topic, [])), 10
            )

    stop = threading.Event()
    with LocalBroker("localhost", port, tmp_path / "broker.log"):
        factory = VirtualFactory(PLANS, camera=VirtualCamera(position_interval_s=0.1))
        thread = threading.Thread(target=factory.run, args=("localhost", port, stop))
        watcher = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        watcher.on_message = on_message
        watcher.connect("127.0.0.1", port)
        watcher.subscribe([("f/i/#", 0), ("i/ptu/pos", 0)])
        watcher.loop_start()
        thread.start()
        try:
            assert arrives("f/i/state/hbw", "code", 1)
            watcher.publish(
                "f/o/order", '{"type": "BLUE", "ts": "2026-12-22T10:00:00.000Z"}'
            )
            watcher.publish(
                "o/ptu", '{"cmd": "end_pan", "ts": "2026-12-22T10:00:00.000Z"}'
            )
            assert arrives("f/i/order", "state", "ORDERED")
            assert arrives("f/i/state/hbw", "code", 2)
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                pan = seen["i/ptu/pos"][-1]["pan"]
                if isinstance(pan, float) and pan > 0.9:
                    break
                time.sleep(0.05)
            else:
                pytest.fail("the camera did not turn")
        finally:
            stop.set()
            thread.join(timeout=5)
            watcher.loop_stop()
            watcher.disconnect()
    assert not thread.is_alive()
