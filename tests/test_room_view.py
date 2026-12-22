import math

import pytest

from factory_io.camera.cam_frame import FOCAL_LENGTH_PX, FRAME_SIZE, decode_cam_frame
from factory_io.camera.ptu_position import (
    REAL_PAN_AT_ZERO_DEG,
    REAL_PAN_PER_REPORTED,
    REAL_TILT_AT_ZERO_DEG,
    REAL_TILT_PER_REPORTED,
    PtuPosition,
    named_position,
)
from factory_io.sim.room_view import (
    Marker,
    direction,
    pixel_of,
    render_room,
    room_view_frame,
    station_markers,
)

# Half the width of the picture, in true degrees.
HALF_VIEW_DEG = math.degrees(math.atan(FRAME_SIZE[0] / 2 / FOCAL_LENGTH_PX))


def looking_at(real_pan_deg: float, real_tilt_deg: float) -> PtuPosition:
    """What the unit reports when the camera looks there."""
    return PtuPosition(
        (real_pan_deg - REAL_PAN_AT_ZERO_DEG) / REAL_PAN_PER_REPORTED,
        (real_tilt_deg - REAL_TILT_AT_ZERO_DEG) / REAL_TILT_PER_REPORTED,
    )


def test_what_the_camera_points_at_is_in_the_middle_of_the_frame() -> None:
    pose = PtuPosition(pan_deg=25.0, tilt_deg=-27.0)
    assert pixel_of(direction(pose), pose) == pytest.approx((160.0, 120.0))


def test_a_point_further_right_and_up_lands_right_and_up() -> None:
    pixel = pixel_of(direction(PtuPosition(10.0, 10.0)), PtuPosition(0.0, 0.0))
    assert pixel is not None
    assert pixel[0] > 160 and pixel[1] < 120


def test_half_the_field_of_view_to_the_right_is_the_right_edge() -> None:
    edge = looking_at(HALF_VIEW_DEG, 0.0)
    assert pixel_of(direction(edge), looking_at(0.0, 0.0)) == pytest.approx(
        (320.0, 120.0)
    )


def test_a_point_behind_the_camera_is_not_in_the_frame() -> None:
    assert pixel_of(direction(PtuPosition(-80.0, 0.0)), PtuPosition(80.0, 0.0)) is None


@pytest.mark.parametrize("tilt", [-89.0, 88.4, -90.0, 90.0])
def test_the_tilt_limits_still_project(tilt: float) -> None:
    pose = PtuPosition(0.0, tilt)
    assert pixel_of(direction(pose), pose) == pytest.approx((160.0, 120.0))


def test_every_station_has_a_marker_and_shared_poses_share_one() -> None:
    labels = [marker.label for marker in station_markers()]
    assert sorted(labels) == ["dsi/dso", "hbw", "mpo", "sld", "vgr"]


def test_the_marker_of_a_station_is_in_the_middle_when_the_camera_is_at_its_pose() -> (
    None
):
    for marker in station_markers():
        assert render_room(marker.pose).getpixel((160, 120)) == marker.colour


def test_no_marker_shows_where_no_station_is() -> None:
    marker_colours = {marker.colour for marker in station_markers()}
    frame = render_room(PtuPosition(-80.0, 60.0))
    colours = frame.getcolors(maxcolors=FRAME_SIZE[0] * FRAME_SIZE[1])
    assert colours is not None
    assert not marker_colours & {colour for _, colour in colours}


def test_a_marker_at_the_edge_is_drawn_clipped() -> None:
    # Level with the camera, half the field of view to the right: its centre is on the right edge.
    marker = Marker("edge", looking_at(HALF_VIEW_DEG, 0.0), (255, 0, 255))
    frame = render_room(looking_at(0.0, 0.0), [marker])
    assert frame.size == FRAME_SIZE
    assert frame.getpixel((FRAME_SIZE[0] - 1, 120)) == marker.colour


def test_a_pose_outside_the_reach_of_the_unit_still_gives_a_frame() -> None:
    assert render_room(PtuPosition(170.0, -120.0)).size == FRAME_SIZE


def test_the_frame_is_what_an_i_cam_message_carries() -> None:
    data = room_view_frame(named_position("home"))
    assert data.startswith("data:image/jpeg;base64,")
    image = decode_cam_frame(data)
    assert image.format == "JPEG"
    assert image.size == FRAME_SIZE


def test_the_picture_changes_with_the_pose() -> None:
    assert room_view_frame(PtuPosition(0.0, 0.0)) != room_view_frame(
        PtuPosition(30.0, -20.0)
    )
