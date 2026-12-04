# NES queries

NebulaStream (NES) queries that read the factory's MQTT topics. Two kinds:

```
factory or harness.replay --MQTT--> NES (queries/) --MQTT--> twin/...   --> Digital Twin
factory                   --MQTT--> NES (queries/capture/) --> ${NES_SINK_DIR}/*.jsonl
```

| Path | What it is |
| --- | --- |
| `queries/twin_all.sql` | All live twin queries in one file |
| `queries/twin/` | The live queries one by one: `factory_status.sql`, `stock.sql`, `environment.sql` |
| `queries/analytics/` | Windowed analytics: `environment_trends.sql`, `station_utilization.sql` |
| `queries/dev/` | Earlier steps, debug and experiments, kept for reference |
| `render.py` | Fills the address placeholders of a query from `.env` |
| `worker.py` | Python wrappers around `nes-single-node-worker` and `nes-repl` |
| `queries/capture/` | One projection query per factory topic, writing JSONL files. Their output from 2026-10-26 is `datasets/recorded/idle_long_20261026/` |

The tools around the queries (replay a dataset, convert a recording, check
the twin output) are in `harness/`; see `harness/README.md`.

## Addresses come from `.env`

NES gets a query as plain text, so the queries hold placeholders instead of
addresses, and `nes.render` fills them before submission:

| Placeholder | Used for |
| --- | --- |
| `${FACTORY_BROKER_URI}` | every MQTT source |
| `${TWIN_BROKER_URI}` | every MQTT sink (`twin/...`) |
| `${NES_WORKER_GRPC}`, `${NES_WORKER_DATA}` | worker addresses in the capture queries |
| `${NES_SINK_DIR}` | directory the capture queries write to; not in `.env`, set per run by `harness.nes_capture` or `--sink-dir` |

Copy `.env.example` to `.env` once. Reading the live factory or a local
replay is then a matter of `FACTORY_BROKER_URI`; there are no separate
`_FACTORY` query files any more. A variable set in the shell wins over
`.env`, and an unset one makes `nes.render` fail instead of submitting a
half-filled query.

```bash
uv run python -m nes.render nes/queries/twin_all.sql            # print the filled query
uv run python -m nes.render nes/queries/capture/*.sql           # several files, concatenated
```

## Twin output topics

Every message carries `ts` (factory time as sent, ISO string) and `ts_ms`
(the same time in Unix milliseconds). One MQTT message can hold several JSON
lines: split the payload by lines before `json.loads`.

| Topic | Query | Example |
| --- | --- | --- |
| `twin/stations` | `twin/factory_status.sql` | `{"ts":"...","ts_ms":...,"station":"vgr","code":2,"active":true,"target":"mpo"}` |
| `twin/order` | `twin/factory_status.sql` | `{"ts":"...","ts_ms":...,"state":"IN_PROCESS","type":"RED"}` |
| `twin/stock` | `twin/stock.sql` | `{"ts":"...","ts_ms":...,"slot0_location":"A1","slot0_type":"WHITE",...}` (`""` empty, `null` moving) |
| `twin/environment/bme680` | `twin/environment.sql` | `{"ts":"...","ts_ms":...,"t":23.7,"h":29.5,"p":1024.6,"iaq":33.0,"aq":3,"t_status":"Good",...}` |
| `twin/environment/ldr` | `twin/environment.sql` | `{"ts":"...","ts_ms":...,"br":98.4,"ldr":1060.0}` |
| `twin/analytics/environment` | `analytics/environment_trends.sql` | per 1-min window: `{"start_ms":...,"end_ms":...,"t_avg":25.8,"t_min":...,"samples":2}` |
| `twin/analytics/brightness` | `analytics/environment_trends.sql` | per 1-min window: `{"start_ms":...,"end_ms":...,"br_avg":98.3,...}` |
| `twin/analytics/utilization` | `analytics/station_utilization.sql` | per 1-min window and station: `{"start_ms":...,"station":"mpo","active_pct":56.67,"samples":30}` |

Messages with the placeholder time `1601-01-01T00:00:00.000Z` (sent by a
station during a failure) are dropped, because NES cannot convert times
before 1970.

## Run the twin queries at home (Docker)

Needs Docker, the NES build from the course setup
(`~/CLionProjects/nebulastream-public`, image
`nebulastream/nes-development:local`) and `uv`.

1. Local MQTT broker (once: `docker run -d --name mqtt-broker -p 1883:1883 eclipse-mosquitto:2 mosquitto -c /mosquitto-no-auth.conf`):
   ```bash
   docker start mqtt-broker
   ```
2. NES with a rendered query file (wait for one `query_id` per query). NES
   runs in a container and the broker on the host, so the queries need
   `host.docker.internal` while Python on the host keeps using `localhost`
   from `.env`; the override applies to this command only. Note `-i`, not
   `-it`: the query arrives on stdin through the pipe.
   ```bash
   FACTORY_BROKER_URI=tcp://host.docker.internal:1883 TWIN_BROKER_URI=tcp://host.docker.internal:1883 \
     uv run python -m nes.render nes/queries/twin_all.sql |
   docker run --rm -i --entrypoint= \
     -v ~/CLionProjects/nebulastream-public:/tmp/nebulastream-public \
     -w /tmp/nebulastream-public \
     nebulastream/nes-development:local \
     cmake-build-debug-docker/nes-frontend/apps/nes-repl-embedded -f JSON --on-exit WAIT_FOR_QUERY_TERMINATION
   ```
3. Replay a dataset from the repo root (here 10x faster than real time).
   With `FACTORY_BROKER_URI=tcp://localhost:1883` in `.env` no `--host` is
   needed; the replayer refuses to publish to the real factory broker.
   ```bash
   uv run python -m harness.replay datasets/given/TwoOrdersComplete --speed 10
   ```
4. Watch the results in MQTT Explorer (host `localhost`, port `1883`), topic `twin`.

## Run the twin queries at the factory

Connect to the factory Wi-Fi, start the local broker, then submit
`queries/twin_all.sql` as above with
`FACTORY_BROKER_URI=tcp://192.168.0.10:1883` and `TWIN_BROKER_URI` still on
the local broker. No replay is needed. Nothing is published to the factory
broker.

## Run the capture queries (native build)

One command starts a local worker, submits all ten capture queries and
records until the duration is over or Ctrl-C:

```bash
uv run python -m harness.nes_capture --label idle --duration 60
```

Output goes to `runs/nes_capture/<YYYYMMDD_HHMMSS>_<label>_<live|sim>/`:
one `factory_*.jsonl` per topic, `nes_repl.log`, the worker logs and a
`run.json` with the line count per file. The directory is created first,
because NES fails on a missing sink directory. A recording worth keeping is
moved into `datasets/`.

It uses the binaries of the Nix dev shell (`NES_REPL_PATH`,
`NES_SINGLE_NODE_WORKER_PATH`) through `nes/worker.py`. Two things that
wrapper does on purpose:

- All queries go through **one** `nes-repl` session. With one `nes-repl`
  call per query, every call was accepted but only the first query wrote
  any output.
- The session is closed before the worker is stopped, so the queries are
  stopped (`--on-exit STOP_QUERIES`) and the file sinks flush. Killing the
  worker first lost almost all records.

By hand, the same steps are:

```bash
set -a; source .env; set +a
"$NES_SINGLE_NODE_WORKER_PATH" -- --grpc="$NES_WORKER_GRPC" --data_address="$NES_WORKER_DATA"
mkdir -p /tmp/sink && uv run python -m nes.render --sink-dir /tmp/sink nes/queries/capture/bme680.sql | "$NES_REPL_PATH"
```

When NES runs on a server that cannot reach the factory network, forward the
broker and set `FACTORY_BROKER_URI=tcp://localhost:11883` there:

```
ssh -N -R 11883:192.168.0.10:1883 <server-id>
```

## Known limits

- Counting colours inside NES (27 conditions in one expression) did not
  finish compiling in the Debug build; `twin/stock` therefore sends the slots
  and the twin counts.
- Window results appear when the first message after the window's end
  arrives (event time).
- **Two NES dialects.** `queries/capture/` uses the configuration keys of
  the current NES build (`"MQTT_SOURCE"."SERVER_URI"`,
  `"FILE_SINK"."FILE_PATH"`, `"OUTPUT_FORMATTER"."TYPE"`) and was run with
  it on 2026-12-04. `queries/twin/`, `analytics/` and `dev/` still use the
  older keys (`"SOURCE"."SERVER_URI"`, `"SINK"."OUTPUT_FORMAT"`) of the
  Docker image they were verified on, and are rejected by the current
  build. The new key names for MQTT sinks have not been looked up yet.
