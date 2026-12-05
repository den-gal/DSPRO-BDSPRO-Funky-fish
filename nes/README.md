# NES queries

NebulaStream (NES) queries that read the factory's MQTT topics.

```
factory or harness.replay --MQTT--> NES --MQTT--> twin/...                (queries/twin, analytics)
factory                   --MQTT--> NES --> runs/nes_capture/<run>/*.jsonl (queries/capture)
```

| Path | What it is |
| --- | --- |
| `queries/twin_all.sql` | All live twin queries in one file |
| `queries/twin/` | The live queries one by one: `factory_status.sql`, `stock.sql`, `environment.sql` |
| `queries/analytics/` | 1-minute windows: `environment_trends.sql`, `station_utilization.sql` |
| `queries/capture/` | One projection query per factory topic, writing JSONL files |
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
| `${TWIN_BROKER_URI}` | `.env`; every MQTT sink |
| `${NES_WORKER_GRPC}`, `${NES_WORKER_DATA}` | `.env`; the worker the query runs on |
| `${NES_SINK_DIR}` | per run; directory for file sinks |

## Run

```bash
uv run python -m harness.nes_capture --label idle --duration 60
uv run python -m harness.nes_capture --label twin --queries nes/queries/twin_all.sql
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
  `harness/experiments/twin_output` check has not been rerun.
- Counting colours inside NES (27 conditions in one expression) did not
  finish compiling in the Debug build; `twin/stock` therefore sends the
  slots and the twin counts.
- Window results appear when the first message after the window's end
  arrives (event time).
