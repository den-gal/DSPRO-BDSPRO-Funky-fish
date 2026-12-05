# Harness

The rig around the factory: it records streams and replays them, and it
holds the experiments that use that machinery.

| Path | Role |
|---|---|
| `capture.py` | Record all factory MQTT topics to JSONL, without NES |
| `nes_capture.py` | Record the same topics through NES into a dated run directory (see `nes/README.md`) |
| `replay.py` | Replay a dataset folder (CSV or JSONL, with camera frames where recorded) onto an MQTT broker in the live factory format, in real time or faster |
| `log_to_csv.py` | Convert a raw `mosquitto_sub` recording into `factory_*.csv` in the format of the given datasets |
| `runs.py` | Where a run writes its output; the `run.json` manifest |
| `frame_labels.py` | Label camera frames with Claude Haiku (shared by experiments) |
| `experiments/` | One directory per question |

One rule: code under `experiments/` may import the machinery beside it, never
the other way round.

Planned here, not written yet: a data generator that fabricates streams
instead of replaying them, and the dummy camera on MQTT.

Everything runs from the repo root as a module, for example
`uv run python -m harness.capture OUT_DIR`.

## Replay and convert

```bash
uv run python -m harness.replay datasets/given/TwoOrdersComplete --speed 10
uv run python -m harness.log_to_csv recording.log --template datasets/given/TwoOrdersComplete --out <dataset folder>
```

- `replay` reads every set under `datasets/`. Messages keep their recorded
  timestamps and are sent at their original offsets from the first one.
  Not replayed: `f/i/nfc/ds` (no timestamp), recorded commands (`o/ptu`,
  `f/o/order`), and files in which every message carries a placeholder date.
  The NES-captured JSONL sets only contain the fields their capture query
  kept (for example no `rt`, `rh`, `gr` on `i/bme680`), so a consumer that
  requires the full factory payload will not accept them.
- `replay` options: `--only factory_stock` replays a single file, `--dry-run` prints
  instead of publishing. The broker is `FACTORY_BROKER_URI` from `.env`
  unless `--host` / `--port` are given, and the real factory broker is
  refused: replayed messages would be indistinguishable from live ones.
- `log_to_csv` reads a log written by
  `mosquitto_sub -h 192.168.0.10 -t 'f/i/#' -t 'fl/i/#' -t 'i/bme680' -t 'i/ldr' -F '%I %t %p'`.
  This is a second way to record next to `capture.py`: it yields CSV in the
  given format without camera frames, while `capture.py` keeps the payloads
  whole as JSONL with frames.

## Run output

Each run writes to `runs/<experiment>/<YYYYMMDD_HHMMSS>_<label>_<live|sim>/`.

- `runs/` is local history. Git ignores everything in it except each run's
  `run.json`, so the repo keeps a log of what was run without the data.
- Ignored data is unprotected: a disk failure or `git clean -fdx` removes it,
  and factory recordings cannot be re-created. Set `FACTORY_RUNS_DIR` to keep
  the history on a backed-up path.
- To keep a recording, promote it: move it into `datasets/` (see
  `datasets/README.md`), commit it there, and add a `promoted_to` field to
  its `run.json`.

## Before running an experiment

- **`.env`** at the repo root (copy `.env.example`). `FACTORY_BROKER_URI`
  decides whether capture, camera commands and orders go to the real factory
  or to a local broker.
- **Factory network** for the recording steps (broker `192.168.0.10:1883`).
  They move real hardware, print what they will do and wait for Enter;
  Ctrl-C stops them and nothing further is sent.
- **API key** for the labelling steps: `ANTHROPIC_API_KEY` in the
  environment. Frames are sent to the Claude API, so whatever the camera sees
  leaves the network.

**The Haiku labelling steps have never run against the API.** `classify`,
`build_map`, `compare` and `frame_labels.py` pass lint and type checks, and
the code path was exercised up to the API call, but no label has ever come
back. Treat the prompt and the output handling as unvalidated.

## experiments/station_map

At which pan/tilt is each station in view?

```bash
uv run python -m harness.experiments.station_map.collect --tilt-min -45 --tilt-max 15 --tilt-step 15
uv run python -m harness.experiments.station_map.classify runs/station_map/<run>/poses.jsonl
uv run python -m harness.experiments.station_map.build_map runs/station_map/<run>/poses.jsonl runs/station_map/<run>/labels.jsonl
```

- `collect` (factory) moves the camera over a pan/tilt grid, about 7 s per
  pose, and writes `poses.jsonl`: one frame per pose with the pan/tilt the
  position feed reported.
- `classify` (offline, untested) adds `labels.jsonl`: the stations Haiku sees
  per pose, the primary one and how well it is centred.
- `build_map` (offline, untested) writes `station_map.json`, `stations.png`
  and `sweep.png`, and prints entries for `NAMED_POSITIONS` in
  `camera_control/ptu_position.py`.

Tilt below about -45 degrees only shows the camera's own mount and the base
plate (see `datasets/camera/poses/`), so the default grid skips it.

## experiments/order_run

What does a full order, or a raw material delivery, look like on MQTT and on
camera?

```bash
uv run python -m harness.experiments.order_run.run_order WHITE
uv run python -m harness.experiments.order_run.run_order delivery
uv run python -m harness.experiments.order_run.classify runs/order_run/<run>
uv run python -m harness.experiments.order_run.compare runs/order_run/<run>
```

- `run_order` (factory) records one scenario per call: `WHITE`, `RED`,
  `BLUE` or `delivery`. It starts the recorders, aborts if NES rejected a
  query or no raw workpiece of that colour is in stock, waits for Enter,
  sends the camera home, places **one** order on `f/o/order` like the
  dashboard button does, and stops once no station has been active for 20 s
  (or after `--max-minutes`). For `delivery` it orders nothing: insert the
  raw material after pressing Enter. The camera goes home at the end, except
  after Ctrl-C or an abort.
  - `--camera track` (default): keep the workpiece in view. Starts at the
    rack, then moves to each station as it turns active (`piece_tracker.py`),
    and is at the output before the gripper arrives.
  - `--camera sweep`: step through `SWEEP_WAYPOINTS` in
    `camera_sweep.py` (mpo, sld, vgr, dso, hbw and back), 12 s per pose,
    independent of what the factory does.
  - `--camera follow`: the older variant of track; stays home until the
    first station turns active.
  - `--camera fixed:<name>`: stay on one named position.
  - `--recorder both` (default): NES sink files (`factory_*.jsonl`, with
    header line) in the run directory, raw payloads from `harness.capture`
    in `raw/`. `nes` or `python` record with one of them only.
  - `--dry-run`: everything except the order and the camera commands.
  - `run.json` has why the run ended, every camera move (`camera_moves`:
    time, target pose, pose it started from), NES errors and line counts.
- `classify` (offline, untested) adds `labels.jsonl`: the stations Haiku sees
  per pose, the primary one and how well it is centred.
- `build_map` (offline, untested) writes `station_map.json`, `stations.png`
  and `sweep.png`, and prints entries for `NAMED_POSITIONS` in
  `camera_control/ptu_position.py`.

Tilt below about -45 degrees only shows the camera's own mount and the base
plate (see `datasets/camera/poses/`), so the default grid skips it.

## experiments/order_run

What does a full order look like on MQTT and on camera?

```bash
uv run python -m harness.experiments.order_run.run_order WHITE --camera follow
uv run python -m harness.experiments.order_run.classify runs/order_run/<run>
uv run python -m harness.experiments.order_run.compare runs/order_run/<run>
```

- `run_order` (factory) records all topics, checks that a raw workpiece of
  that colour is in stock, places **one** order on `f/o/order` like the
  dashboard button does, and stops once no station has been active for 20 s
  (or after `--max-minutes`). `run.json` records why it ended.
  - `--camera follow`: point at each station when it turns active, using the
    station ids in `NAMED_POSITIONS`.
  - `--camera fixed:<name>`: stay on one named position.
  - `--dry-run`: everything except the order and the camera commands.
- `classify` (offline, untested) labels every Nth frame: station in view,
  workpiece visible, workpiece colour.
- `compare` (offline, untested) checks those labels against the recording
  itself: the stations active at each frame's timestamp, and the ordered
  colour.

Each order uses up one stocked workpiece and leaves a finished part at the
output that a person has to put back.

Disagreement in `compare` is not automatically a Haiku error: the camera
points at one active station while others may be active too, the workpiece is
often hidden inside a station, and the camera lags a station change by the
time it takes to turn.

## experiments/twin_output

Do the NES twin queries publish what was replayed into them?

```bash
mosquitto_sub -h localhost -t 'twin/#' -F '%I %t %p' > twin.log     # while replaying
uv run python -m harness.experiments.twin_output.verify <replayed dataset folder> twin.log
```

It covers `twin/stations`, `twin/order`, `twin/stock` and
`twin/environment/*` (queries in `nes/queries/twin/`). On
`datasets/recorded/order_blue_20261130` all 1072 of 1072 messages matched
(run by WP1 before the files moved here; not rerun since).
