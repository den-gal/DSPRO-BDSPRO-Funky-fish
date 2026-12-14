# WP1 Analytics

NebulaStream (NES) queries that read the FischerTechnik factory's MQTT messages and publish results for the
Digital Twin as JSON on MQTT topics `twin/...`, plus Python tools to replay recorded factory data at home.

```
factory or replay_factory.py ──MQTT──► NES (queries/) ──MQTT──► twin/...  ──► Digital Twin (WP2/WP3)
```

## Contents

| Path | What it is |
| --- | --- |
| `queries/twin_all.sql` | All live twin queries in one file (home: broker on the Mac) |
| `queries/twin_all_FACTORY.sql` | Same, reading the live factory broker `192.168.0.10`; results still go to the local broker |
| `queries/twin/` | The live queries one by one: `factory_status.sql`, `stock.sql`, `environment.sql`, `devices.sql`; after a change run `python queries/make_twin_all.py` |
| `queries/analytics/` | Windowed analytics: `environment_trends.sql`, `station_utilization.sql` |
| `queries/dev/` | Earlier steps, debug and experiments, kept for reference |
| `data_generator/replay_factory.py` | Replays a dataset folder (`factory_*.csv`) to an MQTT broker, with the original pauses or faster |
| `data_generator/log_to_csv.py` | Converts a raw `mosquitto_sub` recording into `factory_*.csv` in the format of the given datasets |
| `data_generator/verify_twin_output.py` | Checks the NES `twin/...` output of a replay against the replayed data |

## Output topics

The live topics use the **dataset format** that the WP2 twin model expects (`tests_datasets/TestDatasets/dataset_description.txt`):
topic `twin/<dataset name>`, the same field names as the `factory_*.csv` files and `ts` as **Unix epoch milliseconds**.
The WP2 topic parsers use `<dataset name>` (without `twin/`) as the signal's `topic_name`.
One MQTT message can hold several JSON lines: split the payload by lines before `json.loads`.

| Topic | Query | Example |
| --- | --- | --- |
| `twin/factory_station_state` | `twin/factory_status.sql` | `{"ts":1796037824002,"station":"vgr","code":2,"description":"","active":true,"target":"mpo"}` |
| `twin/factory_order` | `twin/factory_status.sql` | `{"ts":...,"state":"IN_PROCESS","type":"RED"}` |
| `twin/factory_stock` | `twin/stock.sql` | `{"ts":...,"slot0_location":"A1","slot0_workpiece_id":"04bb7a3ae41290","slot0_workpiece_type":"WHITE","slot0_workpiece_state":"RAW",...}` (empty slot: id `"0"`, type/state `""`; workpiece being moved: `null`) |
| `twin/factory_bme680` | `twin/environment.sql` | `{"ts":...,"t":23.7,"rt":0.0,"h":29.5,"rh":0.0,"p":1024.6,"iaq":33.0,"aq":3,"gr":0.0,"t_status":"Good","h_status":"Moderate","iaq_status":"Good"}` |
| `twin/factory_ldr` | `twin/environment.sql` | `{"ts":...,"br":98.4,"ldr":1060.0}` |
| `twin/factory_broadcast` | `twin/devices.sql` | `{"ts":...,"hardwareId":"...","hardwareModel":"...","softwareName":"...","softwareVersion":"...","message":"..."}` |
| `twin/factory_nfc_ds` | `twin/devices.sql` | from `fl/i/nfc/ds`: `{"ts":...,"workpiece_id":"0488991ace1290","workpiece_type":"BLUE","workpiece_state":"PROCESSED"}` |
| `twin/factory_ptu_pos` | `twin/devices.sql` | `{"ts":...,"pan":0.98,"tilt":-0.37}` |
| `twin/analytics/environment` | `analytics/environment_trends.sql` | per 1-min window: `{"start_ms":...,"end_ms":...,"t_avg":25.8,"t_min":...,"samples":2}` |
| `twin/analytics/brightness` | `analytics/environment_trends.sql` | per 1-min window: `{"start_ms":...,"end_ms":...,"br_avg":98.3,...}` |
| `twin/analytics/utilization` | `analytics/station_utilization.sql` | per 1-min window and station: `{"start_ms":...,"station":"mpo","active_pct":56.67,"samples":30}` |

Messages with the placeholder time `1601-01-01T00:00:00.000Z` (sent by a station during a failure) are dropped,
because NES cannot convert times before 1970.

## Run at home

Needs Docker, a NebulaStream checkout at `~/CLionProjects/nebulastream-public` (main of 11.12.2026 or newer:
the queries use the source/sink configuration keys `MQTT_SOURCE.*`, `MQTT_SINK.*`, `OUTPUT_FORMATTER."TYPE"`)
and Python 3.10+. Build NES once, from the NES checkout:
```bash
./scripts/install-local-docker-environment.sh -y --libcxx --no-sanitizer --name dec
docker run --rm --workdir "$PWD" -v "$PWD":"$PWD" nebulastream/nes-development:local-dec cmake -B build-release -DCMAKE_BUILD_TYPE=Release
docker run --rm --workdir "$PWD" -v "$PWD":"$PWD" nebulastream/nes-development:local-dec cmake --build build-release -j 2 --target nes-repl-embedded
```

1. Local MQTT broker (once: `docker run -d --name mqtt-broker -p 1883:1883 eclipse-mosquitto:2 mosquitto -c /mosquitto-no-auth.conf`):
   ```bash
   docker start mqtt-broker
   ```
2. NES with a query file (wait for one `query_id` per query):
   ```bash
   docker run --rm -it --entrypoint= \
     -v ~/CLionProjects/nebulastream-public:$HOME/CLionProjects/nebulastream-public \
     -v ~/PROGA/DSPRO/DSPRO-BDSPRO-Funky-fish:/work \
     -w $HOME/CLionProjects/nebulastream-public \
     nebulastream/nes-development:local-dec \
     bash -c "build-release/nes-frontend/repl/nes-repl-embedded -f JSON --on-exit WAIT_FOR_QUERY_TERMINATION < /work/wp1_analytics/queries/twin_all.sql"
   ```
   Adjust the two `-v` paths to where NES and this repository are on your machine.
3. Replay a dataset (here 10x faster than real time):
   ```bash
   cd wp1_analytics/data_generator
   python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt   # first time only
   python replay_factory.py ../../tests_datasets/TestDatasets/TwoOrdersComplete --speed 10
   ```
   `--only factory_stock` replays a single file, `--dry-run` prints instead of publishing.
4. Watch the results in MQTT Explorer (host `localhost`, port `1883`), topic `twin`.

## Run at the factory

Connect to the factory Wi-Fi, start the local broker, then run NES with `queries/twin_all_FACTORY.sql`. No
replay is needed. Nothing is published to the factory broker.

Record the factory without camera frames (keeps the file small) and convert it to a dataset:
```bash
docker run --rm eclipse-mosquitto:2 mosquitto_sub -h 192.168.0.10 -t 'f/i/#' -t 'fl/i/#' -t 'i/bme680' -t 'i/ldr' -F '%I %t %p' > recording.log
python log_to_csv.py recording.log --template ../../tests_datasets/TestDatasets/TwoOrdersComplete --out <dataset folder>
```

## Check the output

Record `twin/#` while replaying, then compare:
```bash
docker run --rm eclipse-mosquitto:2 mosquitto_sub -h host.docker.internal -t 'twin/#' -F '%I %t %p' > twin.log
python verify_twin_output.py <replayed dataset folder> twin.log
```
It covers the live topics (`twin/factory_*`). On the live BLUE order
of 30.11 (`tests_datasets/LiveRecordings/2026-11-30_order_BLUE_complete`) all 1072 of 1072 messages matched.

## Known limits

- Counting colours inside NES (27 conditions in one expression) did not finish compiling in the Debug build;
  `twin/factory_stock` therefore sends the slots and the twin counts.
- Window results appear when the first message after the window's end arrives (event time).
