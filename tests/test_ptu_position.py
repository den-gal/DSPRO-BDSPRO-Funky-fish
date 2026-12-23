"""The degrees of the pan-tilt unit and the angles that the camera really looks at."""

import json

import pytest

from factory_io.camera.cam_frame import FOCAL_LENGTH_PX, FRAME_SIZE
from factory_io.camera.ptu_position import (
    PAN_MAX_DEG,
    PAN_MIN_DEG,
    TILT_MAX_DEG,
    TILT_MIN_DEG,
    PtuPosition,
    named_position,
    real_angles,
)
from settings import REPO_ROOT

FACTORY = REPO_ROOT / "assets" / "factory_24v"
SOLVED = json.loads((FACTORY / "verify" / "cameras" / "pan_tilt.json").read_text())


def test_the_real_angles_are_those_of_the_solved_camera() -> None:
    for pan in (PAN_MIN_DEG, 0.0, PAN_MAX_DEG):
        for tilt in (TILT_MIN_DEG, 0.0, TILT_MAX_DEG):
            looks = real_angles(PtuPosition(pan, tilt))
            assert looks.real_pan_deg == pytest.approx(
                SOLVED["pan_scale"] * pan + SOLVED["pan_zero"], abs=0.02
            )
            assert looks.real_tilt_deg == pytest.approx(
                SOLVED["tilt_scale"] * tilt + SOLVED["tilt_zero"], abs=0.02
            )


def test_the_lens_is_that_of_the_solved_camera() -> None:
    assert FRAME_SIZE == (SOLVED["W"], SOLVED["H"])
    assert FOCAL_LENGTH_PX == pytest.approx(SOLVED["fx"], abs=0.05)


def test_the_joints_of_the_model_have_the_real_limits_and_rest_at_home() -> None:
    joints = json.loads((FACTORY / "joints.json").read_text())["joints"]
    pan, tilt = (
        next(joint for joint in joints if joint["name"] == name)
        for name in ("pan", "tilt")
    )
    low = real_angles(PtuPosition(PAN_MIN_DEG, TILT_MIN_DEG))
    high = real_angles(PtuPosition(PAN_MAX_DEG, TILT_MAX_DEG))
    home = real_angles(named_position("home"))
    assert pan["range"] == pytest.approx(
        [low.real_pan_deg, high.real_pan_deg], abs=0.06
    )
    assert tilt["range"] == pytest.approx(
        [low.real_tilt_deg, high.real_tilt_deg], abs=0.06
    )
    assert (pan["rest"], tilt["rest"]) == pytest.approx(
        (home.real_pan_deg, home.real_tilt_deg), abs=0.06
    )
