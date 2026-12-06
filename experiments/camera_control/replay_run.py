"""Does an NES query alone keep the camera on the active station? Tried on the mock camera with a recording.

The factory data comes from a recording, replayed onto the mock broker and
shifted to the present. The camera is the mock camera: its position and its
frames are the only live data. Every o/ptu command of the run is published
by nes/queries/camera_control/follow_active_station.sql; this script sends
one "home" before the query starts and nothing after.

Start the simulation first, each in its own terminal:

    uv run python -m factory_io.sim.mock_broker
    uv run python -m factory_io.sim.mock_camera --room-view
    uv run python -m factory_io.camera.viewer          # optional, to watch

    uv run python -m experiments.camera_control.replay_run runs/order_run/20261204_182542_red_live/raw

Output: runs/camera_control/<stamp>_<label>_sim/ with events.jsonl (station
states, positions and commands as they arrived), the NES logs and run.json.
The table printed at the end says, for each stretch in which one station was
the one to look at, how long the camera took to get there.
"""

import argparse
import json
import subprocess
import sys
import threading
import time
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import paho.mqtt.client as mqtt
import paho.mqtt.publish as mqtt_publish

from factory_io.camera.ptu_client import PTU_COMMAND_TOPIC, PTU_POSITION_TOPIC
from factory_io.camera.ptu_position import NAMED_POSITIONS, PtuPosition
from factory_io.record.runs import REPO_ROOT, new_run_dir, write_manifest
from nes.render import render
from nes.worker import NesReplSession, NesWorker
from settings import mock_factory_broker, real_factory_broker_host

QUERY = REPO_ROOT / "nes" / "queries" / "camera_control" / "follow_active_station.sql"
STATE_TOPICS = "f/i/state/+"

# Which station the camera should show when several are active. The same numbers are in the query;
# tests/test_camera_control_query.py checks that they agree.
STATION_PRIORITY = {"dso": 6, "dsi": 6, "sld": 5, "mpo": 4, "hbw": 3, "vgr": 1}

# The unit only takes whole degrees and the poses are picked by eye: closer than this is "there".
ON_TARGET_DEG = 2.0
# The recorded camera is replaced by the mock camera, so its recorded position and frames stay out.
RECORDED_CAMERA_FILES = ("factory_ptu_pos", "factory_cam")

CAMERA_WAIT_S = 6.0
HOME_SETTLE_S = 5.0
# nes-repl returns before the sources have subscribed; a recording started earlier loses its first messages.
QUERY_START_S = 6.0
# The query acts up to 6 s after the last message, and the move takes a few seconds more.
TAIL_S = 12.0

Event = tuple[float, str, dict[str, Any]]


@dataclass
class Stretch:
    """One stretch of time in which the same station was the one to look at."""

    station: str
    start_s: float
    end_s: float | None = None
    reached_s: float | None = None
    on_target_at_end: bool = False

    @property
    def reaction_s(self) -> float | None:
        return None if self.reached_s is None else self.reached_s - self.start_s


def wanted_station(active: set[str]) -> str | None:
    """The active station with the highest priority; None if none is active."""
    known = [station for station in active if station in STATION_PRIORITY]
    return max(known, key=lambda station: STATION_PRIORITY[station], default=None)


def on_target(pose: PtuPosition | None, station: str) -> bool:
    if pose is None:
        return False
    target = NAMED_POSITIONS[station]
    return (
        abs(pose.pan_deg - target.pan_deg) <= ON_TARGET_DEG
        and abs(pose.tilt_deg - target.tilt_deg) <= ON_TARGET_DEG
    )


def stretches(events: Sequence[Event]) -> list[Stretch]:
    """Cut a run into stretches by wanted station, and note when the camera got to each."""
    active: set[str] = set()
    pose: PtuPosition | None = None
    current: Stretch | None = None
    found: list[Stretch] = []
    for at_s, topic, payload in sorted(events, key=lambda event: event[0]):
        if topic == PTU_POSITION_TOPIC:
            pose = PtuPosition.from_units(payload["pan"], payload["tilt"])
            if (
                current is not None
                and current.reached_s is None
                and on_target(pose, current.station)
            ):
                current.reached_s = at_s
        elif topic.startswith(STATE_TOPICS.removesuffix("+")):
            (active.add if payload.get("active") else active.discard)(
                payload["station"]
            )
            wanted = wanted_station(active)
            if current is not None and wanted != current.station:
                current.end_s = at_s
                current.on_target_at_end = on_target(pose, current.station)
                current = None
            if current is None and wanted is not None:
                current = Stretch(wanted, at_s)
                # The camera may already be there, for example on the way back from another station.
                if on_target(pose, wanted):
                    current.reached_s = at_s
                found.append(current)
    return found


class Recorder:
    """Keeps every station state, camera position and camera command of the run, with its arrival time."""

    def __init__(self, host: str, port: int, log_path: Path) -> None:
        self.events: list[Event] = []
        self.first_position = threading.Event()
        self._started = time.monotonic()
        self._log = log_path.open("w")
        self._client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self._client.on_connect = lambda client, *_: client.subscribe(
            [(STATE_TOPICS, 0), (PTU_POSITION_TOPIC, 0), (PTU_COMMAND_TOPIC, 0)]
        )
        self._client.on_message = self._on_message
        self._client.connect(host, port)
        self._client.loop_start()

    def _on_message(
        self, client: mqtt.Client, userdata: object, message: mqtt.MQTTMessage
    ) -> None:
        try:
            payload = json.loads(message.payload)
        except ValueError:
            return
        if not isinstance(payload, dict):
            return
        at_s = round(time.monotonic() - self._started, 3)
        self.events.append((at_s, message.topic, payload))
        self._log.write(
            json.dumps({"at_s": at_s, "topic": message.topic, "payload": payload})
            + "\n"
        )
        if message.topic == PTU_POSITION_TOPIC:
            self.first_position.set()

    def close(self) -> None:
        self._client.loop_stop()
        self._client.disconnect()
        self._log.close()


def report(found: Sequence[Stretch], commands: Sequence[Event]) -> str:
    lines = ["station  from   to     camera there after  there at the end"]
    for stretch in found:
        end = f"{stretch.end_s:6.1f}" if stretch.end_s is not None else "   end"
        reaction = (
            f"{stretch.reaction_s:5.1f} s"
            if stretch.reaction_s is not None
            else "  never"
        )
        lines.append(
            f"{stretch.station:7s} {stretch.start_s:6.1f} {end}  {reaction:>18s}  {'yes' if stretch.on_target_at_end else 'no'}"
        )
    lines.append(f"{len(commands)} commands on {PTU_COMMAND_TOPIC}:")
    lines.extend(
        f"  {at_s:6.1f}  {payload.get('cmd')} {payload.get('degree', '')}"
        for at_s, _, payload in commands
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "dataset", type=Path, help="recording to replay, e.g. runs/order_run/<run>/raw"
    )
    parser.add_argument(
        "--label", default="follow_active_station", help="name of the run directory"
    )
    args = parser.parse_args()

    host, port = mock_factory_broker()
    if host == real_factory_broker_host():
        print(
            "camera control replay: MOCK_FACTORY_BROKER_URI is the real factory broker; refusing",
            file=sys.stderr,
        )
        return 1
    broker_uri = f"tcp://{host}:{port}"
    run_dir = new_run_dir("camera_control", args.label, "sim")
    try:
        recorder = Recorder(host, port, run_dir / "events.jsonl")
    except OSError as error:
        print(
            f"camera control replay: no broker on {host}:{port} ({error}); start factory_io.sim.mock_broker",
            file=sys.stderr,
        )
        return 1
    try:
        if not recorder.first_position.wait(CAMERA_WAIT_S):
            print(
                f"camera control replay: nothing on {PTU_POSITION_TOPIC}; start factory_io.sim.mock_camera",
                file=sys.stderr,
            )
            return 1
        # Setup, not control: every run starts from the same pose. All later commands are the query's.
        mqtt_publish.single(
            PTU_COMMAND_TOPIC, json.dumps({"cmd": "home"}), hostname=host, port=port
        )
        time.sleep(HOME_SETTLE_S)
        setup_end_s = recorder.events[-1][0] if recorder.events else 0.0

        # Both placeholders are given here, so the query cannot pick up the factory address from .env.
        statements = render(
            QUERY.read_text(),
            {"FACTORY_BROKER_URI": broker_uri, "CAMERA_CONTROL_BROKER_URI": broker_uri},
        )
        with (
            NesWorker(run_dir, run_dir / "nes_worker.log"),
            NesReplSession(run_dir / "nes_repl.log") as repl,
        ):
            repl.submit(statements)
            time.sleep(QUERY_START_S)
            print(
                f"replaying {args.dataset} onto {broker_uri}; output in {run_dir}",
                flush=True,
            )
            replay = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "factory_io.sim.replay",
                    str(args.dataset),
                    "--restamp",
                    "--host",
                    host,
                    "--port",
                    str(port),
                    "--exclude",
                    *RECORDED_CAMERA_FILES,
                ],
                cwd=REPO_ROOT,
                check=False,
            )
            time.sleep(TAIL_S)
    finally:
        recorder.close()

    found = stretches(recorder.events)
    commands = [
        event
        for event in recorder.events
        if event[1] == PTU_COMMAND_TOPIC and event[0] > setup_end_s
    ]
    print(report(found, commands))
    write_manifest(
        run_dir,
        "camera_control",
        "sim",
        {
            "query": str(QUERY.relative_to(REPO_ROOT)),
            "dataset": str(args.dataset),
            "replay_exit_code": replay.returncode,
            "commands": [{"at_s": at_s, **payload} for at_s, _, payload in commands],
            "stretches": [
                {**asdict(stretch), "reaction_s": stretch.reaction_s}
                for stretch in found
            ],
        },
    )
    return replay.returncode


if __name__ == "__main__":
    sys.exit(main())
