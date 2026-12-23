# factory_io

Everything that talks MQTT to the factory, or stands in for it.

| Path | Role |
|---|---|
| `camera/` | The pan-tilt camera: commands, positions, frame decoding (see `camera/README.md`) |
| `record/capture.py` | Record all factory MQTT topics to JSONL, without NES |
| `record/nes_capture.py` | Record the same topics through NES into a dated run directory (see `nes/README.md`) |
| `record/log_to_csv.py` | Convert a raw `mosquitto_sub` recording into `factory_*.csv` in the format of the given datasets |
| `record/runs.py` | Where a run writes its output; the `run.json` manifest |
| `sim/local_broker.py` | A local MQTT broker (mosquitto on loopback) that stands in for the factory's broker at home |
| `sim/replay.py` | Replay a dataset folder (CSV or JSONL, with camera frames where recorded) onto an MQTT broker in the live factory format, in real time or faster |
| `sim/virtual_factory.py` | The virtual factory, on the local broker: takes an order from `f/o/order` and sends the station states, the stock, the order and the tag as the real one does, late as there. The virtual camera is part of it. Serves the 3D model, which shows the order that runs. What the stations do is in `factory_state/` |
| `sim/broker_loop.py` | The connection of the virtual factory and the virtual camera to the local broker; refuses the real one |
| `sim/virtual_camera.py` | The camera of that factory alone, a virtual pan-tilt camera on the local broker: `o/ptu` moves it, `i/ptu/pos` reports it. With `--frames datasets/camera/poses/poses.jsonl` it also publishes on `i/cam` the recorded frame nearest to its pose; with `--room-view` a drawn room instead, and with `--model-view` the 3D model seen by its own camera. With `--viewer` it serves the 3D model itself, turned from its own state, so the model also shows the camera on its way |
| `sim/room_view.py` | The picture behind `virtual_camera --room-view`: an empty room with a marker where each station is seen, drawn for the pose the camera points at, also in the middle of a move. It needs no browser, unlike `--model-view` |
| `camera/model_view.py` | The picture behind `virtual_camera --model-view`: asks the open page `/factory` for it, frame by frame |
| `camera/viewer.py` | A local page with the 3D model of the camera station, turned to the position on `i/ptu/pos`, and the latest frame of `i/cam` beside it. At `/factory` the same for the whole factory, from the parts in `assets/factory_24v/assembly.json`, with the view of the station's camera beside its picture; `?timeline=demo` plays a timeline of `assets/factory_24v/timelines/` (`docs/factory_model/animation.md`). Serves the web-weight parts of `parts_web/` where they exist, gzipped. Read-only |

One rule: `experiments/` at the repo root may import from here, never the
other way round.


Planned here, not written yet: a data generator that fabricates streams
instead of replaying them.

Everything runs from the repo root as a module, for example
`uv run python -m factory_io.record.capture OUT_DIR`.

## The factory at home

The **virtual factory** takes the place of the real one: Python objects with a
state (`factory_state/`), which send the same messages. It is not the
**digital twin**. The twin watches a factory, real or virtual, and works out
its state from the messages; it must never read the state of the virtual
factory, or it would know the answer. The 3D model only draws.

The at-home setup is a broker of our own, something that feeds it, and a
viewer. Either the virtual factory feeds it, which takes orders and commands:

```bash
uv run python -m factory_io.sim.local_broker       # 1: the broker
uv run python -m factory_io.sim.virtual_factory    # 2: stations and camera; then open http://localhost:8137/factory
mosquitto_pub -t f/o/order -m '{"type": "WHITE", "ts": "2026-12-22T10:00:00.000Z"}'   # or click a slot on the page
```

or a replay of a recording, with a virtual camera that answers commands. All of it runs on
`LOCAL_BROKER_URI` from `.env`, wherever `FACTORY_BROKER_URI` points.

```bash
uv run python -m factory_io.sim.local_broker        # 1: the broker
uv run python -m factory_io.sim.replay datasets/given/TwoOrdersComplete --speed 10 --exclude factory_ptu_pos   # 2: the factory's messages
uv run python -m factory_io.sim.virtual_camera   # 3: o/ptu moves a virtual camera, i/ptu/pos reports it (--instant: without delay)
uv run python -m factory_io.camera.viewer   # 4: http://localhost:8137 shows the camera move and its picture (reads FACTORY_BROKER_URI); /factory the whole factory
mqttui -b mqtt://localhost:1883             # 4: watch the topics
```

To let NES, a capture or an experiment consume the simulation, set
`FACTORY_BROKER_URI` to the same address as `LOCAL_BROKER_URI`.

- Recorded datasets contain camera positions. Leave them out with
  `--exclude factory_ptu_pos` while the virtual camera runs, or two sources
  publish `i/ptu/pos`.
- To see a recorded run again, camera included, let the virtual camera go
  through the moves of the run. It starts where the run started, the replay
  sends the recorded camera commands and leaves the recorded positions out,
  and the viewer shows the recorded frames beside the model:

  ```sh
  uv run python -m factory_io.sim.virtual_camera --start-from datasets/recorded/order_white_20261130
  uv run python -m factory_io.sim.replay datasets/recorded/order_white_20261130 --drive-virtual-camera
  ```

  Model and picture agree as long as the real camera did what it was told.
  In `order_white_20261130` it did not: three pan moves were lost
  (`docs/camera/pan_tilt_unit.md`), and the virtual camera does not lose them.
  During a move the model is ahead of the picture, because the virtual camera
  is faster than the real one.
- With a replay only the camera reacts. An order published to the local broker
  reaches nobody: the stations are a recording.
- The virtual factory makes normal orders only, one after the other. It does not
  send `i/bme680` and `i/ldr`. Its step times, and how much they vary, are measured
  on twelve recordings (`factory_state/pace.py`). Do not run it beside a replay:
  both send the states.

- With `--model-view` the virtual camera sends what the camera of the 3D model sees:

  ```sh
  uv run python -m factory_io.sim.virtual_camera --model-view   # then open http://localhost:8137/factory
  ```

  The page draws the pictures, so i/cam is silent until it is open. Commands
  on `o/ptu` turn the camera, and what moves on the page, an order from the
  rack for example, moves in the frames. A page in the background goes on. Without a graphics
  card keep it in the background: its own big picture would leave no time for the frames. Of two open pages
  only the one opened last gives pictures. The pictures are cleaner than
  those of the real camera: no blur, no bent lines, no room behind the factory.
- The local broker only listens on loopback and refuses any other address,
  so it cannot stand in for the real factory broker by accident.
- It refuses to start when something already listens on the port (often a
  mosquitto system service: `sudo systemctl stop mosquitto`). Reusing a
  foreign broker would bring its retained messages into the simulation.
- It keeps nothing on disk: every start is an empty broker.

## Replay and convert

```bash
uv run python -m factory_io.sim.replay datasets/given/TwoOrdersComplete --speed 10
uv run python -m factory_io.record.log_to_csv recording.log --template datasets/given/TwoOrdersComplete --out <dataset folder>
```

- `replay` reads every set under `datasets/`. Messages keep their recorded
  timestamps and are sent at their original offsets from the first one.
  Not replayed: files recorded without a `ts` column (`factory_nfc_ds` in
  `datasets/given/` and in the NES captures made before the query kept it;
  the topic itself carries one), recorded commands (`o/ptu`, `f/o/order`),
  and files in which every message carries a placeholder date.
  The NES-captured JSONL sets only contain the fields their capture query
  kept (for example no `rt`, `rh`, `gr` on `i/bme680`), so a consumer that
  requires the full factory payload will not accept them.
- `replay` options: `--only factory_stock` replays a single file, `--dry-run` prints
  instead of publishing. The broker is `LOCAL_BROKER_URI` from `.env`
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
- A session on the real factory goes to the share as well: `datasets/README.md`.
- To keep a recording, promote it: move it into `datasets/` (see
  `datasets/README.md`), commit it there, and add a `promoted_to` field to
  its `run.json`.
