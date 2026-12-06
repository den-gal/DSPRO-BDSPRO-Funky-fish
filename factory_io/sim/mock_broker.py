"""A local MQTT broker that stands in for the factory's broker at home.

MockBroker runs mosquitto for the length of a with-block. It only relays:
something else has to publish, usually factory_io.sim.replay with a dataset. The
topics are the factory's, so mqttui and the NES queries see the same tree
as on site.

It listens on loopback only and refuses any other address, so it can never
be mistaken for, or take the place of, the real factory broker.

Run it in the foreground on the address of MOCK_FACTORY_BROKER_URI:
    uv run python -m factory_io.sim.mock_broker
"""

import ipaddress
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from types import TracebackType
from typing import IO, Self

from settings import mock_factory_broker

BROKER_START_TIMEOUT_S = 10.0
BROKER_STOP_TIMEOUT_S = 5.0
LOOPBACK_BIND_ADDRESS = "127.0.0.1"


def is_loopback(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def mosquitto_major_version(binary: str) -> int:
    banner = subprocess.run(
        [binary, "-h"], capture_output=True, text=True, check=False
    ).stdout
    match = re.search(r"mosquitto version (\d+)\.", banner)
    if match is None:
        raise RuntimeError(f"could not read the version of {binary}")
    return int(match.group(1))


class MockBroker:
    """mosquitto on a loopback port, started on enter and stopped on exit.

    It runs without a configuration file. From version 2 on mosquitto then
    starts in local only mode: loopback, open to anonymous clients, nothing
    kept on disk, so retained messages of one replay cannot leak into the
    next. A configuration file is avoided on purpose, because the AppArmor
    profile of a distribution's mosquitto forbids reading one from a
    temporary or home directory.
    """

    def __init__(self, host: str, port: int, log_path: Path) -> None:
        if not is_loopback(host):
            raise ValueError(
                f"the mock broker only runs on a loopback address, not {host}; "
                "set MOCK_FACTORY_BROKER_URI to tcp://localhost:1883"
            )
        self.host = host
        self.port = port
        self.log_path = log_path
        self.process: subprocess.Popen[bytes] | None = None
        self.log: IO[bytes] | None = None

    def __enter__(self) -> Self:
        if self.port_accepts_connections():
            # Reusing a foreign broker would bring its retained messages and settings into the simulation.
            raise RuntimeError(
                f"a broker is already listening on {self.host}:{self.port}; "
                "stop it first (a system service: sudo systemctl stop mosquitto)"
            )
        binary = shutil.which("mosquitto")
        if binary is None:
            raise RuntimeError(
                "mosquitto is not on PATH; enter the dev shell or install it"
            )
        if mosquitto_major_version(binary) < 2:
            # Older versions listen on every interface when started without a configuration.
            raise RuntimeError(
                f"{binary} is older than mosquitto 2, which the mock broker needs"
            )
        self.log = self.log_path.open("ab")
        self.process = subprocess.Popen(
            [binary, "-p", str(self.port)],
            stdout=self.log,
            stderr=subprocess.STDOUT,
        )
        try:
            self.wait_until_listening()
        except BaseException:
            self.stop()
            raise
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.stop()

    def port_accepts_connections(self) -> bool:
        try:
            socket.create_connection(
                (LOOPBACK_BIND_ADDRESS, self.port), timeout=1
            ).close()
        except OSError:
            return False
        return True

    def wait_until_listening(self) -> None:
        assert self.process is not None
        deadline = time.monotonic() + BROKER_START_TIMEOUT_S
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                raise RuntimeError(
                    f"mosquitto exited with code {self.process.returncode}; see {self.log_path}"
                )
            if self.port_accepts_connections():
                return
            time.sleep(0.1)
        raise RuntimeError(
            f"mosquitto did not listen on {self.host}:{self.port} within {BROKER_START_TIMEOUT_S:.0f} s"
        )

    def stop(self) -> None:
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=BROKER_STOP_TIMEOUT_S)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        if self.log is not None:
            self.log.close()
            self.log = None


def raise_keyboard_interrupt(signum: int, frame: object) -> None:
    raise KeyboardInterrupt


def main() -> int:
    host, port = mock_factory_broker()
    # A plain kill would end Python without leaving the with-block, and mosquitto would keep the port.
    signal.signal(signal.SIGTERM, raise_keyboard_interrupt)
    with tempfile.TemporaryDirectory(prefix="mock_broker_log_") as log_dir:
        log_path = Path(log_dir) / "mosquitto.log"
        try:
            with MockBroker(host, port, log_path) as broker:
                print(f"mock broker on {host}:{port}, Ctrl-C to stop", flush=True)
                print(f"watch it with: mqttui -b mqtt://{host}:{port}", flush=True)
                assert broker.process is not None
                try:
                    broker.process.wait()
                except KeyboardInterrupt:
                    return 0
                print(log_path.read_text(errors="replace"), file=sys.stderr)
                return broker.process.returncode or 1
        except (ValueError, RuntimeError) as error:
            print(f"mock broker: {error}", file=sys.stderr)
            return 1


if __name__ == "__main__":
    sys.exit(main())
