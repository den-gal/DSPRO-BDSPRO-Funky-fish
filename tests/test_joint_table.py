"""joints.json is what assets/factory_24v/joints.py says; build.py writes it."""

import importlib.util
import json
import sys

from settings import REPO_ROOT

FACTORY = REPO_ROOT / "assets" / "factory_24v"


def test_the_committed_table_is_that_of_the_script() -> None:
    before = list(sys.path)
    sys.path.insert(0, str(FACTORY))
    spec = importlib.util.spec_from_file_location("joints", FACTORY / "joints.py")
    assert spec and spec.loader
    joints = importlib.util.module_from_spec(spec)
    # A dataclass looks its module up by name.
    sys.modules["joints"] = joints
    spec.loader.exec_module(joints)
    sys.path[:] = before
    committed = json.loads((FACTORY / "joints.json").read_text())
    assert json.loads(json.dumps(joints.table())) == committed, "run build.py"
