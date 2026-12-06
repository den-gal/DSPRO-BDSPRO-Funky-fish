from factory_io.camera.ptu_position import named_position


def test_named_position_home() -> None:
    assert named_position("home").pan_deg == 9.0
