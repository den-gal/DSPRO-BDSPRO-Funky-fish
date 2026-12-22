"""The scripts of the factory page that need no browser."""

import shutil
import subprocess

import pytest

from settings import REPO_ROOT


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not in the dev shell")
@pytest.mark.parametrize("name", ["motion", "stations"])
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
