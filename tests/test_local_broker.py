import os
import shutil
import signal
import socket
import subprocess
import sys
import threading
from pathlib import Path

import paho.mqtt.client as mqtt
import pytest

import settings
from factory_io.sim.local_broker import LocalBroker


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def test_an_env_file_with_the_old_name_is_told_what_to_change(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("LOCAL_BROKER_URI", raising=False)
    monkeypatch.setenv("MOCK_FACTORY_BROKER_URI", "tcp://localhost:1883")
    with pytest.raises(
        RuntimeError, match="MOCK_FACTORY_BROKER_URI is now LOCAL_BROKER_URI"
    ):
        settings.local_broker()


def test_refuses_an_address_that_is_not_loopback(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="loopback"):
        LocalBroker("192.168.0.10", 1883, tmp_path / "broker.log")


def test_fails_when_the_port_is_already_taken(tmp_path: Path) -> None:
    with socket.socket() as occupant:
        occupant.bind(("127.0.0.1", 0))
        occupant.listen()
        port = int(occupant.getsockname()[1])
        with (
            pytest.raises(RuntimeError, match="already"),
            LocalBroker("localhost", port, tmp_path / "broker.log"),
        ):
            pass


@pytest.mark.skipif(
    shutil.which("mosquitto") is None,
    reason="mosquitto is not on PATH (enter the dev shell)",
)
def test_a_published_message_reaches_a_subscriber(tmp_path: Path) -> None:
    port = free_port()
    received = threading.Event()
    payloads: list[bytes] = []
    log_path = tmp_path / "broker.log"

    def on_message(
        client: mqtt.Client, userdata: object, message: mqtt.MQTTMessage
    ) -> None:
        payloads.append(bytes(message.payload))
        received.set()

    with LocalBroker("localhost", port, log_path):
        subscriber = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        subscriber.on_message = on_message
        subscriber.connect("127.0.0.1", port)
        subscriber.subscribe("f/i/order", qos=1)
        subscriber.loop_start()
        try:
            publisher = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
            publisher.connect("127.0.0.1", port)
            publisher.loop_start()
            # Retained, so the test does not depend on the subscription being acknowledged first.
            publisher.publish(
                "f/i/order", b'{"state":"ORDERED"}', qos=1, retain=True
            ).wait_for_publish(5)
            publisher.loop_stop()
            publisher.disconnect()
            assert received.wait(5)
        finally:
            subscriber.loop_stop()
            subscriber.disconnect()

    assert payloads == [b'{"state":"ORDERED"}']
    assert "local only mode" in log_path.read_text()
    with pytest.raises(OSError):
        socket.create_connection(("127.0.0.1", port), timeout=1).close()


@pytest.mark.skipif(
    shutil.which("mosquitto") is None,
    reason="mosquitto is not on PATH (enter the dev shell)",
)
def test_terminating_the_command_stops_mosquitto_too() -> None:
    port = free_port()
    command = subprocess.Popen(
        [sys.executable, "-m", "factory_io.sim.local_broker"],
        env={
            **os.environ,
            "LOCAL_BROKER_URI": f"tcp://localhost:{port}",
            "FACTORY_BROKER_URI": "tcp://192.168.0.10:1883",
        },
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        assert command.stdout is not None
        assert "local broker on" in command.stdout.readline()
        command.send_signal(signal.SIGTERM)
        command.wait(timeout=10)
    finally:
        command.kill()
        command.wait()
    with pytest.raises(OSError):
        socket.create_connection(("127.0.0.1", port), timeout=1).close()
