"""What the mock camera sees: a drawn look into an empty room with a marker per station.

A stand-in for a real picture, not a likeness of the factory. It shows which
station is in view at a pose and nothing about how a station looks.

    uv run python -m factory_io.sim.mock_camera --room-view

room_view_frame is a FrameSource of the mock camera. A renderer of a real
view or of a factory model replaces that one function; the mock camera and
everything that reads i/cam stay as they are.

The markers stand on the directions of NAMED_POSITIONS. The recorded frames
give a direction per station, not a distance, and a camera that only turns
sees a direction at the same pixel whatever the distance. So every marker is
one metre away and its size says nothing.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass

from PIL import Image, ImageDraw

from factory_io.camera.cam_frame import encode_cam_frame
from factory_io.camera.ptu_position import NAMED_POSITIONS, PtuPosition

FRAME_SIZE = (320, 240)
# A placeholder, not a calibration: no document gives the field of view of the lens
# (docs/camera/model.md, open point 3). The frames of datasets/camera/poses can give it.
HORIZONTAL_FOV_DEG = 60.0

# World axes in metres, camera at the origin: x to the right of pan 0, y forward along pan 0, z up.
Vector = tuple[float, float, float]

# A point closer than this in front of the camera is treated as behind it.
NEAR_M = 0.05

ROOM_X_M = (-2.5, 2.5)
ROOM_Y_M = (-1.5, 3.5)
FLOOR_Z_M = -0.5
CEILING_Z_M = 2.0
FLOOR_GRID_M = 0.5

BACKGROUND = (232, 234, 238)
FLOOR_LINE = (165, 170, 180)
WALL_LINE = (110, 115, 125)
TEXT = (50, 52, 56)

MARKER_RADIUS_PX = 14
# No colour of the room is among these, so a marker can be told from the room by its colour alone.
MARKER_COLOURS = (
    (31, 119, 180),
    (255, 127, 14),
    (44, 160, 44),
    (214, 39, 40),
    (148, 103, 189),
    (140, 86, 75),
)

# Not a station: where the unit settles after the "home" command.
HOME = "home"


@dataclass(frozen=True)
class Marker:
    label: str
    pose: PtuPosition
    colour: tuple[int, int, int]


def direction(position: PtuPosition) -> Vector:
    """The unit vector the camera looks along at a pose."""
    pan, tilt = math.radians(position.pan_deg), math.radians(position.tilt_deg)
    return (
        math.sin(pan) * math.cos(tilt),
        math.cos(pan) * math.cos(tilt),
        math.sin(tilt),
    )


def seen_from(point: Vector, camera: PtuPosition) -> Vector:
    """A world point in the axes of the camera: to its right, up, and depth along its view."""
    pan, tilt = math.radians(camera.pan_deg), math.radians(camera.tilt_deg)
    # Written out, not taken from a cross product with the vertical, which vanishes at tilt +/-90.
    right = (math.cos(pan), -math.sin(pan), 0.0)
    up = (
        -math.sin(pan) * math.sin(tilt),
        -math.cos(pan) * math.sin(tilt),
        math.cos(tilt),
    )
    forward = direction(camera)
    x, y, z = point
    return (
        x * right[0] + y * right[1] + z * right[2],
        x * up[0] + y * up[1] + z * up[2],
        x * forward[0] + y * forward[1] + z * forward[2],
    )


def focal_length_px() -> float:
    return (FRAME_SIZE[0] / 2) / math.tan(math.radians(HORIZONTAL_FOV_DEG) / 2)


def on_the_sensor(seen: Vector) -> tuple[float, float]:
    right, up, depth = seen
    focal = focal_length_px()
    return (
        FRAME_SIZE[0] / 2 + focal * right / depth,
        FRAME_SIZE[1] / 2 - focal * up / depth,
    )


def pixel_of(point: Vector, camera: PtuPosition) -> tuple[float, float] | None:
    """Where a world point lands in the frame; None if it is not in front of the camera.

    The pixel may lie outside the frame: the point is then in front of the
    camera but not in its field of view.
    """
    seen = seen_from(point, camera)
    if seen[2] < NEAR_M:
        return None
    return on_the_sensor(seen)


def station_markers() -> list[Marker]:
    """One marker per pose a station is seen at; stations that share a pose share a marker."""
    stations_at: dict[PtuPosition, list[str]] = {}
    for name, pose in NAMED_POSITIONS.items():
        if name != HOME:
            stations_at.setdefault(pose, []).append(name)
    return [
        Marker("/".join(names), pose, MARKER_COLOURS[number % len(MARKER_COLOURS)])
        for number, (pose, names) in enumerate(stations_at.items())
    ]


def room_lines() -> list[tuple[Vector, Vector, tuple[int, int, int]]]:
    (left, right), (back, front) = ROOM_X_M, ROOM_Y_M
    lines: list[tuple[Vector, Vector, tuple[int, int, int]]] = []
    for step in range(round((right - left) / FLOOR_GRID_M) + 1):
        x = left + step * FLOOR_GRID_M
        lines.append(((x, back, FLOOR_Z_M), (x, front, FLOOR_Z_M), FLOOR_LINE))
    for step in range(round((front - back) / FLOOR_GRID_M) + 1):
        y = back + step * FLOOR_GRID_M
        lines.append(((left, y, FLOOR_Z_M), (right, y, FLOOR_Z_M), FLOOR_LINE))
    corners = [(left, back), (right, back), (right, front), (left, front)]
    for number, (x, y) in enumerate(corners):
        next_x, next_y = corners[(number + 1) % len(corners)]
        lines.append(((x, y, FLOOR_Z_M), (x, y, CEILING_Z_M), WALL_LINE))
        lines.append(((x, y, CEILING_Z_M), (next_x, next_y, CEILING_Z_M), WALL_LINE))
        lines.append(((x, y, FLOOR_Z_M), (next_x, next_y, FLOOR_Z_M), WALL_LINE))
    return lines


ROOM_LINES = room_lines()


def visible_part(
    start: Vector, end: Vector, camera: PtuPosition
) -> tuple[tuple[float, float], tuple[float, float]] | None:
    """The pixels of the part of a line in front of the camera; None if no part is.

    A line that crosses behind the camera must be cut there first: projected
    whole, its far end comes out mirrored and the line runs across the frame.
    """
    a, b = seen_from(start, camera), seen_from(end, camera)
    if a[2] < NEAR_M and b[2] < NEAR_M:
        return None
    if a[2] < NEAR_M:
        a, b = b, a
    if b[2] < NEAR_M:
        share = (a[2] - NEAR_M) / (a[2] - b[2])
        b = (a[0] + share * (b[0] - a[0]), a[1] + share * (b[1] - a[1]), NEAR_M)
    return on_the_sensor(a), on_the_sensor(b)


def render_room(
    camera: PtuPosition, markers: Sequence[Marker] | None = None
) -> Image.Image:
    """Draw the room and the markers as the camera sees them at a pose."""
    shown = station_markers() if markers is None else markers
    frame = Image.new("RGB", FRAME_SIZE, BACKGROUND)
    draw = ImageDraw.Draw(frame)
    for start, end, colour in ROOM_LINES:
        pixels = visible_part(start, end, camera)
        if pixels is not None:
            draw.line(pixels, fill=colour)
    draw.text((4, 2), f"pan {camera.pan_deg:.1f} tilt {camera.tilt_deg:.1f}", fill=TEXT)
    centres = [(marker, pixel_of(direction(marker.pose), camera)) for marker in shown]
    for marker, centre in centres:
        if centre is not None:
            draw.text(
                (centre[0] + MARKER_RADIUS_PX + 3, centre[1] - 5),
                marker.label,
                fill=TEXT,
            )
    # Discs last: nothing may cover the colour a marker is recognised by.
    for marker, centre in centres:
        if centre is not None:
            draw.ellipse(
                (
                    centre[0] - MARKER_RADIUS_PX,
                    centre[1] - MARKER_RADIUS_PX,
                    centre[0] + MARKER_RADIUS_PX,
                    centre[1] + MARKER_RADIUS_PX,
                ),
                fill=marker.colour,
            )
    return frame


def room_view_frame(position: PtuPosition) -> str:
    """The room at a pose as the data URI of an i/cam message."""
    return encode_cam_frame(render_room(position))
