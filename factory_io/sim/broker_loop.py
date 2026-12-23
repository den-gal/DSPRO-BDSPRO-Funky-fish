"""The one connection of the virtual factory or camera to the local broker: messages in, messages out on timers."""

import sys
import threading
import time
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass

import paho.mqtt.client as mqtt

from settings import real_factory_broker_host

# Topic and payload.
Message = tuple[str, str]
# Takes a payload; False if it could make nothing of it.
Handler = Callable[[bytes], bool]


@dataclass(frozen=True)
class Timer:
    interval_s: float
    # What to publish now. All timers run on one thread, so none may take long.
    messages: Callable[[], Iterable[Message]]


def serve(
    host: str,
    port: int,
    stop: threading.Event,
    handlers: Mapping[str, Handler],
    timers: list[Timer],
) -> None:
    """Hand every message to its handler and publish what the timers give, until stop is set."""
    # A fabricated message on the real broker would mislead every subscriber there.
    if host == real_factory_broker_host():
        raise ValueError(
            f"refusing to run anything virtual on the real factory broker {host}"
        )

    def on_connect(
        client: mqtt.Client,
        userdata: object,
        flags: mqtt.ConnectFlags,
        reason_code: mqtt.ReasonCode,
        properties: mqtt.Properties | None,
    ) -> None:
        # Subscribing here, not once after connect(), restores the subscription after a reconnect.
        client.subscribe([(topic, 0) for topic in handlers])

    def on_message(
        client: mqtt.Client, userdata: object, message: mqtt.MQTTMessage
    ) -> None:
        if not handlers[message.topic](bytes(message.payload)):
            print(
                f"ignored on {message.topic}: {message.payload!r}",
                file=sys.stderr,
                flush=True,
            )

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(host, port)
    client.loop_start()
    try:
        # time.monotonic and not the clock of the factory or camera, which a test may hold still.
        due = [time.monotonic()] * len(timers)
        while not stop.is_set():
            for i, timer in enumerate(timers):
                now = time.monotonic()
                if now < due[i]:
                    continue
                for topic, payload in timer.messages():
                    client.publish(topic, payload)
                due[i] = now + timer.interval_s
            stop.wait(max(0.0, min(due) - time.monotonic()))
    finally:
        client.loop_stop()
        client.disconnect()
