"""The scripts of the factory page that need no browser."""

import os
import shutil
import subprocess

import pytest

from settings import REPO_ROOT

# The dev shell has node and names three.js; there a missing one is a mistake and not a reason to skip.
IN_DEV_SHELL = "THREE_JS_DIR" in os.environ


@pytest.mark.skipif(
    shutil.which("node") is None and not IN_DEV_SHELL, reason="needs node (dev shell)"
)
@pytest.mark.parametrize(
    "name",
    [
        "camera_lens",
        "camera_picture",
        "effort",
        "frame_exposure",
        "hoses",
        "live_factory",
        "motion",
        "moving_shadows",
        "order_queue",
        "orders",
        "picture",
        "stations",
        "still_shadows",
        "surface",
        "tube",
    ],
)
def test_the_scripts_of_the_page(name: str) -> None:
    result = subprocess.run(
        ["node", "--test", f"tests/js/{name}.test.mjs"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
