# Pose-labelled camera frames (2026-11-30)

49 frames, each taken after the camera settled at a known pan/tilt, with the
factory idle. One JSON object per line in `poses.jsonl`:

| Field | Meaning |
|---|---|
| `index` | 0 to 48 |
| `ts` | timestamp of the camera frame |
| `pan`, `tilt` | raw values from `i/ptu/pos` (about -1 to 1) |
| `pan_deg`, `tilt_deg` | the same in degrees |
| `source` | which sweep the frame came from |
| `data` | the frame, `data:image/jpeg;base64,...`, 320x240 |

Two sweeps were merged:

- `partial_sweep` (31 frames): tilt about -89, -59 and -29 degrees, pan from
  limit to limit in 20 degree steps. Stopped part-way.
- `quick_sweep` (18 frames): tilt -15 and 0 degrees, pan -80 to 80 in
  20 degree steps.

What the rows show: at tilt -89 the camera's own mount, at -59 mostly the
base plate, from -29 to -15 the stations, at 0 mostly the room behind the
factory. The station poses in `factory_io/camera/ptu_position.py` were picked
from these frames by eye.
