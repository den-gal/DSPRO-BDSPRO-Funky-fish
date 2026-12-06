"""Record factory topics through NES into a dated run directory.

Starts a local NES worker, submits the capture queries through one nes-repl
session with their file sinks pointed at
runs/nes_capture/<stamp>_<label>_<target>/, and stops queries and worker
after --duration seconds or on Ctrl-C. NES fails on a missing sink
directory, so the run directory is created before anything is submitted.

    uv run python -m factory_io.record.nes_capture --label idle --duration 60

This only subscribes to the broker in FACTORY_BROKER_URI; it publishes
nothing. The same recording without NES: factory_io.record.capture.
"""

import argparse
import sys
import time
from collections.abc import Sequence
from contextlib import ExitStack
from pathlib import Path
from types import TracebackType
from typing import Self

from factory_io.record.runs import REPO_ROOT, RunTarget, new_run_dir, write_manifest
from nes.render import SINK_DIR_PLACEHOLDER, render
from nes.worker import NesReplSession, NesWorker
from settings import factory_broker, real_factory_broker_host, setting

EXPERIMENT = "nes_capture"
CAPTURE_QUERIES_DIR = REPO_ROOT / "nes" / "queries" / "capture"
WORKER_LOG_NAME = "nes_worker.log"
REPL_LOG_NAME = "nes_repl.log"


def capture_target() -> RunTarget:
    return "live" if factory_broker()[0] == real_factory_broker_host() else "sim"


def sink_line_counts(run_dir: Path) -> dict[str, int]:
    """Lines per sink file; the first line of each is the NES schema header."""
    return {
        path.name: sum(1 for _ in path.open())
        for path in sorted(run_dir.glob("factory_*.jsonl"))
    }


def one_session_query(query: str, *, first: bool) -> str:
    """Drop CREATE WORKER from every query but the first.

    Each capture file declares the worker so it can be submitted alone; in
    one session the second declaration is an error.
    """
    if first:
        return query
    return "\n".join(
        line for line in query.splitlines() if not line.startswith("CREATE WORKER")
    )


def repl_errors(repl_log: Path) -> list[str]:
    """Error lines nes-repl printed; it reports them inline, not by exit code."""
    if not repl_log.exists():
        return []
    return [
        line.strip()
        for line in repl_log.read_text().splitlines()
        if "Error encountered" in line or "failed to process" in line
    ]


class NesCapture:
    """A worker recording query_paths into run_dir for as long as it is entered.

    run_dir must exist: NES fails on a missing sink directory. Raises
    RuntimeError on entry if the worker does not come up. Rejected queries
    do not raise; nes-repl reports them in its log, see errors().
    """

    def __init__(self, run_dir: Path, query_paths: Sequence[Path] | None = None) -> None:
        self.run_dir = run_dir
        self.query_paths = list(query_paths or sorted(CAPTURE_QUERIES_DIR.glob("*.sql")))
        self.repl_log = run_dir / REPL_LOG_NAME
        self.stack = ExitStack()
        self.worker: NesWorker | None = None
        self.worker_failure: str | None = None

    def __enter__(self) -> Self:
        values = {SINK_DIR_PLACEHOLDER: str(self.run_dir)}
        with ExitStack() as stack:
            self.worker = stack.enter_context(NesWorker(self.run_dir, self.run_dir / WORKER_LOG_NAME))
            # Entered after the worker, so it is closed before it: sinks
            # only flush when the session stops its queries first.
            repl = stack.enter_context(NesReplSession(self.repl_log))
            for position, path in enumerate(self.query_paths):
                repl.submit(one_session_query(render(path.read_text(), values), first=position == 0))
            self.stack = stack.pop_all()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        # Checked now, because after the stop below every worker has exited.
        self.check_worker()
        self.worker = None
        self.stack.close()

    def check_worker(self) -> None:
        if self.worker is None or self.worker.process is None:
            return
        exit_code = self.worker.process.poll()
        if exit_code is not None:
            self.worker_failure = f"NES worker exited with code {exit_code}"

    def errors(self) -> list[str]:
        """Rejected queries and a worker that died; empty while all is well."""
        self.check_worker()
        failures = [self.worker_failure] if self.worker_failure else []
        return failures + repl_errors(self.repl_log)

    def line_counts(self) -> dict[str, int]:
        return sink_line_counts(self.run_dir)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--label", default="capture", help="short name that goes into the run directory")
    parser.add_argument("--duration", type=float, help="seconds to record (default: until Ctrl-C)")
    parser.add_argument(
        "--queries",
        nargs="+",
        type=Path,
        help="query files to submit (default: every file in nes/queries/capture)",
    )
    args = parser.parse_args()

    target = capture_target()
    run_dir = new_run_dir(EXPERIMENT, args.label, target)
    capture = NesCapture(run_dir, args.queries)
    ended_by = "duration"
    started = time.time()
    print(f"run directory: {run_dir}", file=sys.stderr)

    try:
        with capture:
            print(f"submitted {len(capture.query_paths)} queries, recording", file=sys.stderr)
            try:
                if args.duration is None:
                    while True:
                        time.sleep(3600)
                else:
                    time.sleep(args.duration)
            except KeyboardInterrupt:
                ended_by = "interrupt"
    except RuntimeError as error:
        print(f"error: {error}", file=sys.stderr)
        ended_by = f"error: {error}"

    counts = capture.line_counts()
    errors = capture.errors()
    write_manifest(
        run_dir,
        EXPERIMENT,
        target,
        {
            "label": args.label,
            "broker": setting("FACTORY_BROKER_URI"),
            "seconds": round(time.time() - started, 1),
            "ended_by": ended_by,
            "queries": [path.name for path in capture.query_paths],
            "repl_errors": errors,
            "sink_line_counts": counts,
        },
    )
    for name, count in counts.items():
        print(f"{count:7d} lines  {name}", file=sys.stderr)
    for repl_error in errors:
        print(f"nes-repl: {repl_error}", file=sys.stderr)
    return 1 if errors or ended_by.startswith("error") else 0


if __name__ == "__main__":
    sys.exit(main())
