# NES queries

NebulaStream (NES) queries that read the factory's MQTT topics.

```
factory or factory_io.sim.replay --MQTT--> NES --MQTT--> twin/...                (queries/twin, analytics)
factory                   --MQTT--> NES --> runs/nes_capture/<run>/*.jsonl (queries/capture)
```

| Path | What it is |
| --- | --- |
| `queries/twin_all.sql` | All live twin queries in one file |
| `queries/twin/` | The live queries one by one: `factory_status.sql`, `stock.sql`, `environment.sql` |
| `queries/analytics/` | 1-minute windows: `environment_trends.sql`, `station_utilization.sql` |
| `queries/capture/` | One projection query per factory topic, writing JSONL files |
| `queries/camera_control/` | Queries that publish `o/ptu` commands and so move the camera: `follow_active_station.sql` |
| `queries/dev/` | Earlier steps, debug and experiments, kept for reference |
| `render.py` | Fills the `${...}` placeholders of a query |
| `worker.py` | Python wrappers around `nes-single-node-worker` and `nes-repl` |

## Setup

You need the two NES binaries, `nes-repl` and `nes-single-node-worker`. The
Nix dev shell provides them: with direnv, `direnv allow` once at the repo
root; without it, `nix develop`. The shell builds exactly these two in
Release from the nebulastream commit pinned in `flake.nix`, puts them on
`PATH` and sets `NES_REPL_PATH` and `NES_SINGLE_NODE_WORKER_PATH`, which
override `.env`. It also provides `uv` and activates `.venv`.

The first entry compiles NES and takes a while; later ones are cached. To
watch the build, or to limit the parallel jobs when memory is short, run
`nix build -L --cores 6` once before entering. To move to a newer NES,
change the rev and the `cargoDeps` hash in `flake.nix` together.
`aarch64-linux` is declared there but untested.

Without Nix, take the binaries from a local build or the Docker image and
set the two paths in `.env`.

Copy `.env.example` to `.env` and set the broker addresses there. Nothing
else is configured anywhere: the queries hold placeholders, not addresses.

| Placeholder | Filled from |
| --- | --- |
| `${FACTORY_BROKER_URI}` | `.env`; every MQTT source |
| `${TWIN_BROKER_URI}` | `.env`; every MQTT sink of the twin and analytics queries |
| `${CAMERA_CONTROL_BROKER_URI}` | `.env`; the `o/ptu` sinks of `queries/camera_control/`. On the factory address the camera moves |
| `${NES_WORKER_GRPC}`, `${NES_WORKER_DATA}` | `.env`; the worker the query runs on |
| `${NES_SINK_DIR}` | per run; directory for file sinks |
| `${CAM_MODEL_PATH}` | dev shell, or `.env`; model of `queries/dev/cam_classify.sql` |

## Run

```bash
uv run python -m factory_io.record.nes_capture --label idle --duration 60
uv run python -m factory_io.record.nes_capture --label twin --queries nes/queries/twin_all.sql
```

This starts a worker, submits the queries (default: all of
`queries/capture/`), runs until the duration is over or Ctrl-C, and leaves
logs, any file sink output and a `run.json` in
`runs/nes_capture/<YYYYMMDD_HHMMSS>_<label>_<live|sim>/`.

To submit by hand to a worker that is already running:

```bash
uv run python -m nes.render nes/queries/twin_all.sql | "$NES_REPL_PATH" --on-exit STOP_QUERIES
```

Add `--sink-dir <existing directory>` for queries with a file sink. Submit
all queries of a run through one `nes-repl` session and end that session
before stopping the worker: with one call per query only the first query
produced output, and killing the worker first loses buffered records.

## Models on camera frames

`queries/dev/cam_classify.sql` runs an image model on every frame of
`i/cam` with the NES operator `MODEL_INFERENCE` and writes the model output
to a file sink.

NES itself cannot read a picture. `flake.nix` therefore builds NES with
`patches/decode-jpeg-function.patch`, which adds one function:

```sql
DECODE_JPEG("data", 224, 224)
```

It takes the `data` field of `i/cam` as it is (data URI, bare base64 or raw
JPEG bytes), resizes the picture to the given width and height (stretched,
bilinear) and returns width * height * 3 float32 values in 0..1, rows first,
RGB. A value that is no picture gives a black picture of the same size, not
an error: the model operator copies the bytes without checking their number.
A NES build without the patch rejects the query.

What a model must look like: one float32 input of exactly that layout, one
float32 output, and a file that OpenVINO's `ovc` can convert. Names given in
`CREATE MODEL ... INPUT (...) OUTPUT (...)` are upper case inside NES, so
refer to them without quotes.

The dev shell brings both things the query needs besides NES:

- `CAM_MODEL_PATH` points at MobileNetV3-small, fetched by `flake.nix` at a
  fixed revision from Hugging Face. It is an ImageNet classifier and only
  shows that the pipeline works. To try another model, set `CAM_MODEL_PATH`
  in the environment of the command.
- `ovc`, the OpenVINO model converter that NES calls when it reads
  `CREATE MODEL`. It has to be the converter of the OpenVINO version NES
  links (2025.3), which has no wheel for Python 3.14, so the `ovc` of the
  shell is a wrapper that lets uv run it with a Python of its own. The first
  call downloads it and needs Internet.

```bash
uv run python -m factory_io.record.nes_capture --label classify \
    --queries nes/queries/dev/cam_classify.sql
```

`tests/test_cam_classify.py` runs recorded frames through the query; outside
the dev shell it is skipped.

To change the function: edit it in a nebulastream checkout at the pinned
commit, then `git add -N nes-plugins && git diff > nes/patches/decode-jpeg-function.patch`.

## Twin output topics

Every message carries `ts` (factory time as sent, ISO string) and `ts_ms`
(the same in Unix milliseconds). One MQTT message can hold several JSON
lines: split the payload by lines before `json.loads`.

| Topic | Query | Example |
| --- | --- | --- |
| `twin/stations` | `twin/factory_status.sql` | `{"ts":"...","ts_ms":...,"station":"vgr","code":2,"active":true,"target":"mpo"}` |
| `twin/order` | `twin/factory_status.sql` | `{"ts":"...","ts_ms":...,"state":"IN_PROCESS","type":"RED"}` |
| `twin/stock` | `twin/stock.sql` | `{"ts":"...","ts_ms":...,"slot0_location":"A1","slot0_type":"WHITE",...}` (`""` empty, `null` moving) |
| `twin/environment/bme680` | `twin/environment.sql` | `{"ts":"...","ts_ms":...,"t":23.7,"h":29.5,"p":1024.6,"iaq":33.0,"aq":3,"t_status":"Good",...}` |
| `twin/environment/ldr` | `twin/environment.sql` | `{"ts":"...","ts_ms":...,"br":98.4,"ldr":1060.0}` |
| `twin/analytics/environment` | `analytics/environment_trends.sql` | `{"start_ms":...,"end_ms":...,"t_avg":25.8,"t_min":...,"samples":2}` |
| `twin/analytics/brightness` | `analytics/environment_trends.sql` | `{"start_ms":...,"end_ms":...,"br_avg":98.3,...}` |
| `twin/analytics/utilization` | `analytics/station_utilization.sql` | `{"start_ms":...,"station":"mpo","active_pct":56.67,"samples":30}` |

Messages with the placeholder time `1601-01-01T00:00:00.000Z` (sent by a
station during a failure) are dropped, because NES cannot convert times
before 1970.

## Known limits

- The queries use the configuration keys of the current NES build
  (`MQTT_SOURCE.*`, `MQTT_SINK.*`, `FILE_SINK.FILE_PATH`,
  `OUTPUT_FORMATTER.TYPE`) and name their worker, so they need
  `nes-repl` plus a worker; older builds and `nes-repl-embedded` reject
  them.
- State on 2026-12-04, live factory, idle: every query file is accepted
  without error. Output was seen on `twin/stations`, `twin/stock`,
  `twin/environment/bme680` and `twin/environment/ldr`. Not seen:
  `twin/order` (the idle factory published no `f/i/order` message) and all
  three `twin/analytics/*` topics (nothing within 170 s). The
  `experiments/twin_output` check has not been rerun.
- Counting colours inside NES (27 conditions in one expression) did not
  finish compiling in the Debug build; `twin/stock` therefore sends the
  slots and the twin counts.
- Window results appear when the first message after the window's end
  arrives (event time).
