"""Where a run writes its output, and the run.json manifest that describes it.

Runs are local history: everything under the runs directory is gitignored
except run.json. A recording worth keeping is promoted by moving it into
datasets/ and committing it there.
"""

import json
import os
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Literal

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
MANIFEST_NAME = "run.json"

# "live" talked to the real factory, "sim" to a local replay.
RunTarget = Literal["live", "sim"]


def runs_root() -> Path:
    """Base directory for run output.

    FACTORY_RUNS_DIR lets the history live on a backed-up path. Manifests
    written outside the repo are then not tracked by git.
    """
    return Path(os.environ.get("FACTORY_RUNS_DIR", REPO_ROOT / "runs"))


def new_run_dir(experiment: str, label: str, target: RunTarget) -> Path:
    """Return <runs>/<experiment>/<YYYYMMDD_HHMMSS>_<label>_<target>, created."""
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = runs_root() / experiment / f"{stamp}_{label}_{target}"
    run_dir.mkdir(parents=True, exist_ok=True)
    return run_dir


def current_commit() -> str | None:
    result = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout.strip() or None


def write_manifest(
    run_dir: Path, experiment: str, target: RunTarget, details: dict[str, object]
) -> Path:
    """Write run.json: what was run, against what, and how it ended."""
    manifest = {
        "experiment": experiment,
        "target": target,
        "commit": current_commit(),
        **details,
    }
    run_dir.mkdir(parents=True, exist_ok=True)
    path = run_dir / MANIFEST_NAME
    path.write_text(json.dumps(manifest, indent=2) + "\n")
    return path
