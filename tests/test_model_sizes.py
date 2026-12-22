"""The parts of the factory model have the sizes of their data sheets (assets/factory_24v/verify/sizes.json)."""

import importlib.util
import json
import sys

import pytest

from settings import REPO_ROOT

FACTORY = REPO_ROOT / "assets" / "factory_24v"
PARTS = REPO_ROOT / "factory_models" / "factory_24v" / "parts"
ENTRIES = json.loads((FACTORY / "verify" / "sizes.json").read_text())["sizes"]


def is_fetched() -> bool:
    """False if Git LFS left its pointers instead of the part files."""
    return (PARTS / "base.glb").is_file() and (PARTS / "base.glb").read_bytes()[:4] == b"glTF"


@pytest.fixture(scope="module")
def rows() -> dict:
    if not is_fetched():
        pytest.skip("the part files are not fetched (just fetch-models)")
    spec = importlib.util.spec_from_file_location("model_sizes", FACTORY / "verify" / "sizes.py")
    assert spec and spec.loader
    sizes = importlib.util.module_from_spec(spec)
    before = list(sys.path)
    spec.loader.exec_module(sizes)
    model = sizes.Model(PARTS, json.loads((FACTORY / "joints.json").read_text())["joints"])
    sys.path[:] = before
    return {entry["what"]: (size, fits) for entry, size, fits in sizes.compare(model)}


@pytest.mark.parametrize("entry", ENTRIES, ids=lambda entry: entry["what"])
def test_a_part_has_the_size_of_its_data_sheet(entry: dict, rows: dict) -> None:
    size, fits = rows[entry["what"]]
    assert fits, f"{entry['what']}: {[round(value, 1) for value in size]} mm, the data sheet says {entry['size']}"
