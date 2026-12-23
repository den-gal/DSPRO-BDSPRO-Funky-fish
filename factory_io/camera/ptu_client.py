import json
import time
from datetime import UTC, datetime

import paho.mqtt.publish as mqtt_publish
import paho.mqtt.subscribe as mqtt_subscribe

from factory_io.camera.ptu_position import PtuPosition, relative_moves_between
from settings import factory_broker

PTU_COMMAND_TOPIC = "o/ptu"
PTU_POSITION_TOPIC = "i/ptu/pos"

# i/ptu/pos is polled from the PLC about every 2 s, so a move can take a few
# seconds to show up there.
POSITION_CHANGE_TIMEOUT_S = 8.0

# Two commands a few milliseconds apart race in the Node-RED to PLC bridge:
# in the order run of 2026-11-30, 3 of 4 pan+tilt pairs sent 5 to 9 ms apart
# lost the pan move. With 1.5 s between them, all 44 command groups of
# 2026-12-04 arrived, and so did the one group sent 0.37 s apart. The
# smallest safe gap is not measured; 0.5 s stays above the one that worked.
COMMAND_GAP_S = 0.5

RELATIVE_MOVE_BY_DIRECTION = {
    "up": "relmove_up",
    "down": "relmove_down",
    "left": "relmove_left",
    "right": "relmove_right",
}
RELATIVE_MOVES = tuple(RELATIVE_MOVE_BY_DIRECTION.values())
PLAIN_COMMANDS = ("home", "stop", "start_pan", "end_pan", "start_tilt", "end_tilt")


def generate_ts() -> str:
    """Return the current UTC time as the dashboard formats it."""
    # The PLC stores ts in a DateTime field, so it has to be a fresh UTC
    # ISO-8601 stamp with millisecond precision.
    return datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def validate_ptu_command(cmd: str, degree: int | None) -> None:
    """Raise ValueError unless cmd and degree form a command the unit accepts."""
    if cmd in RELATIVE_MOVES:
        if degree is None or degree < 1:
            raise ValueError(f"{cmd} needs a positive whole degree, got {degree!r}")
    elif cmd in PLAIN_COMMANDS:
        if degree is not None:
            raise ValueError(f"{cmd} takes no degree, got {degree!r}")
    else:
        raise ValueError(f"unknown pan-tilt command: {cmd!r}")


def send_ptu(cmd: str, degree: int | None) -> str:
    """Publish one raw pan-tilt command and return the payload that was sent.

    cmd is the wire-level command name (one of RELATIVE_MOVES or
    PLAIN_COMMANDS). degree is required for RELATIVE_MOVES and must be None
    for PLAIN_COMMANDS.

    Degrees:
    - Whole positive numbers only; the PLC stores the value as an Int16.
    - 2, 5, 10 and 25 were tested on pan, and 5, 10 and 25 on tilt. Both
      scale linearly; see ptu_position for the conversion to the raw
      i/ptu/pos values. 10 is what the dashboard buttons send.
    - Untested: 1 and anything above 25.
    - An outward move that would overshoot an axis limit is ignored.

    Fire-and-forget: QoS 0 only confirms the broker took the message, not that
    the camera moved.
    """
    validate_ptu_command(cmd, degree)
    command: dict[str, str | int] = {"cmd": cmd}
    if degree is not None:
        command["degree"] = degree
    command["ts"] = generate_ts()

    payload = json.dumps(command)
    host, port = factory_broker()
    mqtt_publish.single(PTU_COMMAND_TOPIC, payload, hostname=host, port=port)
    return payload


def move_camera(direction: str, degree: int) -> str:
    """Move the camera by degree towards "up", "down", "left" or "right".

    See send_ptu for which degree values are known to work.
    """
    if direction not in RELATIVE_MOVE_BY_DIRECTION:
        raise ValueError(
            f"unknown direction: {direction!r}, "
            f"expected one of {sorted(RELATIVE_MOVE_BY_DIRECTION)}"
        )
    return send_ptu(RELATIVE_MOVE_BY_DIRECTION[direction], degree)



def read_topic_json(topic: str) -> dict[str, object]:
    """Block until the next message on topic and return its JSON payload."""
    host, port = factory_broker()
    message = mqtt_subscribe.simple(topic, hostname=host, port=port)
    payload: dict[str, object] = json.loads(message.payload)
    return payload


def read_ptu_position() -> PtuPosition:
    """Return the position from the next i/ptu/pos message (up to ~2 s wait)."""
    reading = read_topic_json(PTU_POSITION_TOPIC)
    return PtuPosition.from_units(float(str(reading["pan"])), float(str(reading["tilt"])))


def send_ptu_and_settle(cmd: str, degree: int | None) -> PtuPosition:
    """Send one command and return the position once the feed stops changing.

    Slow by design (several seconds): use it when the reported pose matters,
    not for reacting quickly.
    """
    before = read_ptu_position()
    send_ptu(cmd, degree)
    current = before
    deadline = time.monotonic() + POSITION_CHANGE_TIMEOUT_S
    while current == before and time.monotonic() < deadline:
        current = read_ptu_position()
    while True:
        following = read_ptu_position()
        if following == current:
            return current
        current = following


def move_camera_to(target: PtuPosition, current: PtuPosition) -> list[str]:
    """Send the relative moves that take the camera from current to target.

    Does not wait for the position feed, but pauses COMMAND_GAP_S between the
    pan and the tilt command. Returns the payloads that were sent. current
    must be a fresh reading, since other dashboard users can move the camera.
    """
    payloads: list[str] = []
    for cmd, degree in relative_moves_between(current, target):
        if payloads:
            time.sleep(COMMAND_GAP_S)
        payloads.append(send_ptu(cmd, degree))
    return payloads


if __name__ == "__main__":
    print(move_camera("left", 10))
