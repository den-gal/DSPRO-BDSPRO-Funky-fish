# Datasets

Curated recordings of the fischertechnik factory, committed to the repo.
Raw run output lives in `runs/` (gitignored); a run is promoted into here by
moving it and committing it.

- `given/`: datasets we received. Never edited.
- `recorded/`: datasets we recorded ourselves, by scenario.
- `camera/`: camera calibration data that is not a factory scenario.

| Dataset | Scenario | Date | Duration | Capture | Format | Camera frames |
|---|---|---|---|---|---|---|
| `given/Idle` | factory idle | 2026-09-30 | 3 min 29 s | NES | CSV | no |
| `given/RawMaterialDelivery` | two raw workpieces stocked | 2026-09-30 | 5 min 53 s | NES | CSV | no |
| `given/TwoOrdersComplete` | RED and WHITE order, back to back | 2026-09-30 | 10 min 18 s | NES | CSV | no |
| `recorded/idle_long_20261026` | factory idle | 2026-10-26 | 24 min 40 s | NES | JSONL | no |
| `recorded/order_white_20261130` | one WHITE order, camera following | 2026-11-30 | 3 min | Python | JSONL | 622 |
| `recorded/order_blue_20261130` | one BLUE order, complete | 2026-11-30 | 3 min 35 s | mosquitto_sub | CSV | no |
| `recorded/order_blue_dropped_20261102` | one BLUE order, workpiece dropped | 2026-11-02 | 4 min 5 s | mosquitto_sub | CSV | no |
| `recorded/errors/empty_buck_white` | error during a run | 2026-11-23 | 1 min 30 s | NES | JSONL | 176 |
| `recorded/errors/no_bucket_white` | error during a run | 2026-11-23 | 1 min 9 s | NES | JSONL | 135 |
| `recorded/errors/sorting_line_error` | error during a run | 2026-11-23 | 9 min 11 s | NES | JSONL | 1045 |
| `recorded/errors/sorting_line_issue` | error during a run | 2026-11-23 | 2 min 26 s | NES | JSONL | 281 |
| `recorded/errors/color_recognition_failure` | error during a run | 2026-11-23 | 3 min 41 s | NES | JSONL | 425 |
| `camera/poses` | camera sweep, factory idle | 2026-11-30 | 49 poses | Python | JSONL | 49 |

Durations of the recorded sets are from the first to the last station-state
message. 2026-11-30 has two orders from different people: BLUE at 11:36 UTC
(no camera) and WHITE at 13:03 UTC (with camera).

## Archives that are not in git

Photos, video, manuals, data sheets and the CAD that no script reads are
too large for git, and some must not be public (faces, the manufacturer's
copyright). They are tar files on a
password-protected Nextcloud share. [external.json](external.json) lists
them with size and SHA-256; `fetch.py` downloads them, checks the sum and
unpacks them into `datasets/external/NAME/` (not in git):

```
uv run python -m datasets.fetch --list
uv run python -m datasets.fetch
```

On the share they are in folders by purpose: `factory_model/` (reference for
the 3D model), `mqtt_recordings/` (MQTT messages from the factory, one folder per session date) and `derived/`
(built by script, can be rebuilt; `factory_model_2026-12-22/` has the offline
page of the 3D model and the pictures that compare it with the real factory).

It needs `NEXT_CLOUD_SHARE_URL` and `NEXT_CLOUD_PW` in `.env`. An archive on
the share is never replaced: a changed set is a new file with a new entry.

## Formats

All sets use one file per topic with the same base names
(`factory_station_state`, `factory_stock`, ...). They differ in how a
message is stored:

- **NES CSV** (`given/`): flattened columns, Unix epoch milliseconds. Column
  list in `given/dataset_description.txt`.
- **mosquitto_sub CSV** (`order_blue*`): same columns and header as the NES
  CSV sets, so they replay the same way. Recorded as a raw `mosquitto_sub`
  log and converted with `factory_io/record/log_to_csv.py`; camera frames and command
  topics are not converted.
- **NES JSONL** (`idle_long`, `errors/`): first line is a schema header
  (`"name":TYPE:NULLABILITY`), then one flat JSON object per message with
  the projected fields. `f/i/stock` is flattened to `slotN_*` columns. The
  queries that produced them are in `nes/queries/capture/`.
- **Python JSONL** (`order_white`, `camera/poses`): no header line, the MQTT
  payload kept whole. Also has `all_topics.jsonl`, every message in arrival
  order as `{"recv_ts", "topic", "payload"}`, and the command topics
  (`factory_ptu_cmd.jsonl`, `factory_order_cmd.jsonl`). Written by
  `factory_io/record/capture.py`.

Camera frames are the `data` field of `factory_cam.jsonl` or `poses.jsonl`: a
`data:image/jpeg;base64,...` URI, 320x240. Export them as JPEGs with:

    uv run python -m factory_io.camera.cam_frame datasets/recorded/order_white_20261130/factory_cam.jsonl OUT_DIR

Every set can be replayed onto a broker
(`uv run python -m factory_io.sim.replay datasets/given/Idle --host localhost`);
limits are listed in `factory_io/README.md`.

## Open points

- `recorded/errors/sorting_line_issue` (13:08 to 13:10) lies entirely inside
  the time window of `recorded/errors/sorting_line_error` (13:01 to 13:10) on
  the same day. Whether they are two incidents or one recorded twice is not
  settled.
- The error sets have no written description of what went wrong in each.
