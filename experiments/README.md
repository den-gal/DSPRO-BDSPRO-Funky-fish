# Experiments

One directory per question. They use `factory_io` and `nes`; nothing imports
them back. `frame_labels.py` labels camera frames with Claude Haiku and is
shared by the experiments.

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

## experiments/step_times

How long does each part of an order take on the real factory, and how much
does that vary?

```bash
uv run python -m experiments.step_times.measure
```

Offline. Reads the station states of all recorded orders and prints each leg
beside the limits that the virtual factory uses (`factory_state/pace.py`). Runs in
`runs/` count only on a machine that has them.

## experiments/station_map

At which pan/tilt is each station in view?

```bash
uv run python -m experiments.station_map.collect --tilt-min -45 --tilt-max 15 --tilt-step 15
uv run python -m experiments.station_map.classify runs/station_map/<run>/poses.jsonl
uv run python -m experiments.station_map.build_map runs/station_map/<run>/poses.jsonl runs/station_map/<run>/labels.jsonl
```

- `collect` (factory) moves the camera over a pan/tilt grid, about 7 s per
  pose, and writes `poses.jsonl`: one frame per pose with the pan/tilt the
  position feed reported.
- `classify` (offline, untested) adds `labels.jsonl`: the stations Haiku sees
  per pose, the primary one and how well it is centred.
- `build_map` (offline, untested) writes `station_map.json`, `stations.png`
  and `sweep.png`, and prints entries for `NAMED_POSITIONS` in
  `factory_io/camera/ptu_position.py`.

Tilt below about -45 degrees only shows the camera's own mount and the base
plate (see `datasets/camera/poses/`), so the default grid skips it.

## experiments/order_run

What does a full order, or a raw material delivery, look like on MQTT and on
camera?

```bash
uv run python -m experiments.order_run.run_order WHITE
uv run python -m experiments.order_run.run_order delivery
uv run python -m experiments.order_run.classify runs/order_run/<run>
uv run python -m experiments.order_run.compare runs/order_run/<run>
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
    header line) in the run directory, raw payloads from `factory_io.record.capture`
    in `raw/`. `nes` or `python` record with one of them only.
  - `--dry-run`: everything except the order and the camera commands.
  - `run.json` has why the run ended, every camera move (`camera_moves`:
    time, target pose, pose it started from), NES errors and line counts.
- `classify` (offline, untested) adds `labels.jsonl`: the stations Haiku sees
  per pose, the primary one and how well it is centred.
- `build_map` (offline, untested) writes `station_map.json`, `stations.png`
  and `sweep.png`, and prints entries for `NAMED_POSITIONS` in
  `factory_io/camera/ptu_position.py`.

Tilt below about -45 degrees only shows the camera's own mount and the base
plate (see `datasets/camera/poses/`), so the default grid skips it.

## experiments/order_run

What does a full order look like on MQTT and on camera?

```bash
uv run python -m experiments.order_run.run_order WHITE --camera follow
uv run python -m experiments.order_run.classify runs/order_run/<run>
uv run python -m experiments.order_run.compare runs/order_run/<run>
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
uv run python -m experiments.twin_output.verify <replayed dataset folder> twin.log
```

It covers `twin/stations`, `twin/order`, `twin/stock` and
`twin/environment/*` (queries in `nes/queries/twin/`). On
`datasets/recorded/order_blue_20261130` all 1072 of 1072 messages matched
(run by WP1 before the files moved here; not rerun since).
