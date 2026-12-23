"""Thin wrappers around the two NES binaries named in .env.

NesWorker runs nes-single-node-worker for the length of a with-block;
NesReplSession keeps one nes-repl open and feeds it statements. Neither
knows about runs or datasets.
"""

import socket
import subprocess
import time
from pathlib import Path
from types import TracebackType
from typing import IO, Self

from settings import broker_host_port, setting

WORKER_START_TIMEOUT_S = 30.0
WORKER_STOP_TIMEOUT_S = 10.0
REPL_STOP_TIMEOUT_S = 60.0


class NesWorker:
    """A local single-node worker, started on enter and stopped on exit.

    Queries die with the worker, so leaving the block ends every capture
    that was submitted to it.
    """

    def __init__(self, working_dir: Path, log_path: Path) -> None:
        self.working_dir = working_dir
        self.log_path = log_path
        self.grpc = setting("NES_WORKER_GRPC")
        self.data_address = setting("NES_WORKER_DATA")
        self.process: subprocess.Popen[bytes] | None = None
        self.log: IO[bytes] | None = None

    def __enter__(self) -> Self:
        self.log = self.log_path.open("ab")
        self.process = subprocess.Popen(
            [
                setting("NES_SINGLE_NODE_WORKER_PATH"),
                "--",
                f"--grpc={self.grpc}",
                f"--data_address={self.data_address}",
            ],
            cwd=self.working_dir,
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

    def wait_until_listening(self) -> None:
        """Block until the gRPC port accepts connections.

        Submitting earlier makes nes-repl fail with a connection error that
        looks like a broken query.
        """
        assert self.process is not None
        address = broker_host_port(f"tcp://{self.grpc}")
        deadline = time.monotonic() + WORKER_START_TIMEOUT_S
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                raise RuntimeError(
                    f"NES worker exited with code {self.process.returncode}; see {self.log_path}"
                )
            try:
                socket.create_connection(address, timeout=1).close()
            except OSError:
                time.sleep(0.2)
            else:
                return
        raise RuntimeError(f"NES worker did not listen on {self.grpc} within {WORKER_START_TIMEOUT_S:.0f} s")

    def stop(self) -> None:
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=WORKER_STOP_TIMEOUT_S)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        if self.log is not None:
            self.log.close()
            self.log = None


class NesReplSession:
    """One nes-repl process that stays open while its queries run.

    All queries of a run go through a single session: separate nes-repl
    calls each start with an empty catalog, and on the build this was
    written against only the first call's query produced output. Closing
    the session stops the queries (--on-exit STOP_QUERIES), which is what
    makes the file sinks flush; killing the worker first loses buffered
    records.
    """

    def __init__(self, log_path: Path) -> None:
        self.log_path = log_path
        self.process: subprocess.Popen[str] | None = None
        self.log: IO[str] | None = None

    def __enter__(self) -> Self:
        self.log = self.log_path.open("a")
        self.process = subprocess.Popen(
            [setting("NES_REPL_PATH"), "-f", "JSON", "--on-exit", "STOP_QUERIES"],
            stdin=subprocess.PIPE,
            stdout=self.log,
            stderr=subprocess.STDOUT,
            text=True,
        )
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()

    def submit(self, statements: str) -> None:
        """Send already rendered statements; results appear in the log."""
        assert self.process is not None and self.process.stdin is not None
        self.process.stdin.write(statements.rstrip() + "\n")
        self.process.stdin.flush()

    def close(self) -> None:
        if self.process is not None and self.process.poll() is None:
            assert self.process.stdin is not None
            self.process.stdin.close()
            try:
                self.process.wait(timeout=REPL_STOP_TIMEOUT_S)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        if self.log is not None:
            self.log.close()
            self.log = None
