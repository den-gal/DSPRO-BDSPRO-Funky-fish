# Mock Camera Room View Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `mock_camera --room-view` publishes on `i/cam` a drawn look into an empty virtual room with one marker per station, turned to the pose the mock camera reports.

**Architecture:** A new module `factory_io/sim/room_view.py` holds a pinhole projection for a camera that only rotates, a wireframe room, and station markers placed on the directions of `NAMED_POSITIONS`. It exposes one function with the signature of `FrameSource` (`PtuPosition -> str | None`), the seam `MockCamera` already has. A real-view or model-view renderer later replaces that one function; nothing else changes.

**Tech Stack:** Python 3.14, Pillow (already a dependency), pytest. No numpy, no Blender, no GPU.

**Spec:** none written. The design was settled in conversation on 2026-12-06 and is summarised here.

## Design summary

- This is a stand-in, not a likeness of the factory. It answers "which station is in view at this pose", nothing about how a station looks.
- Marker directions come from `NAMED_POSITIONS` in `factory_io/camera/ptu_position.py`. That table was retuned from the frames of the 2026-12-04 runs, which exist only under `runs/` on one machine.
- The frames give a direction per station, not a distance. A camera that only rotates sees a direction at the same pixel whatever the distance, so every marker sits at an assumed 1 m and its size is a guess.
- The field of view of the lens is unknown (`docs/camera/model.md`, open point 3). The value here is a placeholder.

## Global Constraints

- Frame size 320x240, JPEG, as a `data:image/jpeg;base64,` URI: the format of a real `i/cam` message.
- `HORIZONTAL_FOV_DEG = 60.0`, marked in code as a placeholder that is not a calibration.
- Conventions of `PtuPosition`: pan grows to the right, tilt grows upwards, degrees.
- `room_view.py` must not import `mock_camera.py` (the import goes the other way).
- No new dependency. ASCII only. Comments explain why, not what.
- `--room-view` and `--frames` exclude each other. Without either, no frames (unchanged).
- The mock camera runs on the mock broker only; nothing here may publish to `FACTORY_BROKER_URI`.
- No commits: the working tree holds an unfinished refactor, the user commits.

## Review Focus

1. A pose at a tilt limit (near -89 or +88 degrees): must draw a frame, not divide by zero. Test in Task 1.
2. A station behind or far outside the view: must be left out, not drawn mirrored. Test in Task 1.
3. A marker half out of the frame: must be drawn clipped, without an exception. Test in Task 2.
4. A pose outside the reachable range (the mock camera never reports one, another caller may pass one): must still return a frame. Test in Task 2.
5. Both `--room-view` and `--frames` given: must be refused at the command line. Test in Task 3.

---

### Task 1: Projection

**Files:**
- Create: `factory_io/sim/room_view.py`
- Test: `tests/test_room_view.py`

**Interfaces:**
- Produces:
  - `FRAME_SIZE: tuple[int, int] = (320, 240)`, `HORIZONTAL_FOV_DEG = 60.0`
  - `Vector = tuple[float, float, float]`; world axes: x to the right of pan 0, y forward along pan 0, z up
  - `direction(position: PtuPosition) -> Vector`: unit vector the camera looks along at that pose
  - `pixel_of(point: Vector, camera: PtuPosition) -> tuple[float, float] | None`: where a world point lands in the frame, `None` if it is not in front of the camera

- [x] **Step 1: Write the failing tests**

```python
def test_what_the_camera_points_at_is_in_the_middle_of_the_frame():
    pose = PtuPosition(pan_deg=25.0, tilt_deg=-27.0)
    assert pixel_of(direction(pose), pose) == pytest.approx((160.0, 120.0))

def test_a_point_further_right_and_up_lands_right_and_up():
    x, y = pixel_of(direction(PtuPosition(10.0, 10.0)), PtuPosition(0.0, 0.0))
    assert x > 160 and y < 120

def test_half_the_field_of_view_to_the_right_is_the_right_edge():
    x, y = pixel_of(direction(PtuPosition(HORIZONTAL_FOV_DEG / 2, 0.0)), PtuPosition(0.0, 0.0))
    assert (x, y) == pytest.approx((320.0, 120.0))

def test_a_point_behind_the_camera_is_not_in_the_frame():
    assert pixel_of(direction(PtuPosition(-80.0, 0.0)), PtuPosition(80.0, 0.0)) is None

@pytest.mark.parametrize("tilt", [-89.0, 88.4, -90.0, 90.0])
def test_the_tilt_limits_still_project(tilt):
    pose = PtuPosition(0.0, tilt)
    assert pixel_of(direction(pose), pose) == pytest.approx((160.0, 120.0))
```

- [x] **Step 2: Run** `uv run pytest tests/test_room_view.py -q`. Expected: import error.

- [x] **Step 3: Implement.** For pan `p` and tilt `t`: forward `(sin p cos t, cos p cos t, sin t)`, right `(cos p, -sin p, 0)`, up `(-sin p sin t, -cos p sin t, cos t)`. These are written out, not derived by a cross product, so they stay defined at tilt +/-90. Focal length in pixels is `(width / 2) / tan(fov / 2)`; a point with depth below a small positive bound gives `None`.

- [x] **Step 4: Run** the same command. Expected: all pass.

### Task 2: Room, markers and the frame

**Files:**
- Modify: `factory_io/sim/room_view.py`
- Modify: `factory_io/camera/cam_frame.py` (add `encode_cam_frame`)
- Test: `tests/test_room_view.py`

**Interfaces:**
- Consumes: `direction`, `pixel_of`, `FRAME_SIZE` from Task 1; `NAMED_POSITIONS`; `decode_cam_frame`
- Produces:
  - `encode_cam_frame(image: Image.Image) -> str` in `cam_frame.py`: the inverse of `decode_cam_frame`
  - `@dataclass(frozen=True) class Marker`: `label: str`, `pose: PtuPosition`, `colour: tuple[int, int, int]`
  - `station_markers() -> list[Marker]`: one marker per distinct pose among the stations `hbw, vgr, mpo, sld, dsi, dso`; stations that share a pose share a marker whose label joins their names with `/`
  - `render_room(camera: PtuPosition, markers: Sequence[Marker] | None = None) -> Image.Image`: RGB, `FRAME_SIZE`
  - `room_view_frame(position: PtuPosition) -> str`: `render_room` as an `i/cam` data URI; this is the `FrameSource`

- [x] **Step 1: Write the failing tests**

```python
def test_every_station_has_a_marker_and_shared_poses_share_one():
    labels = [marker.label for marker in station_markers()]
    assert sorted(labels) == ["dsi/dso", "hbw", "mpo", "sld", "vgr"]

def test_the_marker_of_a_station_is_in_the_middle_when_the_camera_is_at_its_pose():
    for marker in station_markers():
        assert render_room(marker.pose).getpixel((160, 120)) == marker.colour

def test_no_marker_shows_where_no_station_is():
    colours = {marker.colour for marker in station_markers()}
    frame = render_room(PtuPosition(-80.0, 60.0))
    assert not colours & set(frame.getdata())

def test_a_marker_at_the_edge_is_drawn_clipped():
    hbw = named_position("hbw")
    frame = render_room(PtuPosition(hbw.pan_deg - HORIZONTAL_FOV_DEG / 2, hbw.tilt_deg))
    assert frame.size == FRAME_SIZE

def test_a_pose_outside_the_reach_of_the_unit_still_gives_a_frame():
    assert render_room(PtuPosition(170.0, -120.0)).size == FRAME_SIZE

def test_the_frame_is_what_an_i_cam_message_carries():
    data = room_view_frame(named_position("home"))
    assert data.startswith("data:image/jpeg;base64,")
    image = decode_cam_frame(data)
    assert image.format == "JPEG" and image.size == FRAME_SIZE

def test_the_picture_changes_with_the_pose():
    assert room_view_frame(PtuPosition(0.0, 0.0)) != room_view_frame(PtuPosition(30.0, -20.0))
```

Marker colours are compared on the image before JPEG encoding, so they are exact.

- [x] **Step 2: Run** `uv run pytest tests/test_room_view.py -q`. Expected: the new tests fail on import.

- [x] **Step 3: Implement.**
  - Room: a box around the camera, in metres, drawn as lines: a floor grid every 0.5 m and the wall and ceiling edges. A line is clipped to the part in front of the camera before it is projected, otherwise a line that crosses behind the camera is drawn across the whole frame.
  - Marker: a filled disc at `direction(marker.pose)` (1 m away) with a fixed radius in pixels, the label beside it. Draw markers after the room so the middle pixel is the marker's colour.
  - A small line of text with the pan and tilt of the frame, so a frame read alone says where it was taken.
  - Marker colours must not occur in the room (background, lines, text).

- [x] **Step 4: Run** `uv run pytest tests/test_room_view.py -q`. Expected: all pass.

### Task 3: The switch on the mock camera

**Files:**
- Modify: `factory_io/sim/mock_camera.py` (argument parser, `frames_from_arguments`, the line `main` prints, module docstring)
- Modify: `factory_io/README.md` (row of `sim/mock_camera.py`, a row for `sim/room_view.py`)
- Test: `tests/test_mock_camera.py`

**Interfaces:**
- Consumes: `room_view_frame` from Task 2
- Produces: `--room-view`; `frames_from_arguments` keeps returning `(FrameSource | None, float)`

- [x] **Step 1: Write the failing tests**

```python
def test_room_view_option_serves_the_drawn_room() -> None:
    frames, interval_s = frames_from_arguments(["--room-view"])
    assert interval_s == FRAME_INTERVAL_S
    assert frames is not None
    assert decode_cam_frame(frames(named_position("home"))).size == (320, 240)

def test_room_view_and_recorded_frames_exclude_each_other() -> None:
    with pytest.raises(SystemExit):
        frames_from_arguments(["--room-view", "--frames", str(POSE_FRAMES)])
```

- [x] **Step 2: Run** `uv run pytest tests/test_mock_camera.py -q -k room_view`. Expected: both fail.

- [x] **Step 3: Implement.** `--frames` and `--room-view` go into one mutually exclusive group. `main` prints which source is in use instead of always "nearest recorded pose".

- [x] **Step 4: Run** `just check`. Expected: format, ruff, mypy and all tests pass.

- [x] **Step 5: See it.** On the mock broker only (`FACTORY_BROKER_URI=tcp://localhost:1884`): start the broker, `mock_camera --room-view --instant`, the viewer; command a move and look at the page. Stop all three afterwards.
