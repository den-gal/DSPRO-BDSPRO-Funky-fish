# Order Sweep Recording Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One command records a complete factory scenario (an order, later a raw material delivery) through NES while the camera sweeps a fixed list of poses, producing a dataset for offline analysis and NES inference.

**Architecture:** Extend the existing `harness/experiments/order_run/run_order.py` instead of adding a second experiment: it already checks stock, places the order, and ends when the stations go idle. It gains a `sweep` camera mode (pure schedule in its own module), a `delivery` scenario that places no order, and a second recorder: NES capture as a context manager extracted from `harness/nes_capture.py`. The Python capture keeps running beside NES into `raw/`, because NES capture drops payload fields and cannot store the nested command topics.

**Tech Stack:** Python 3.14, uv, paho-mqtt, pytest (new, dev only), NES binaries from `.env`, local mosquitto not needed.

**Spec:** the "Requirements" section below (taken from the request of 2026-12-04; there is no separate spec file).

## Requirements

1. Record with the NES capture path (`harness.nes_capture`), camera frames included.
2. Sequence: camera to home, start an order, pan the camera over a fixed precomputed list of poses while the order runs, stop when the order is done.
3. Run it for one or two orders now; the same script must later record a RawMaterialDelivery, which a person triggers by hand.
4. The recording should hold the topics visible on the broker: `f/i/nfc/ds`, `f/i/order`, `f/i/state/+`, `f/i/stock`, `f/o/state/ack`, `fl/i/nfc/ds`, `fl/o/nfc/ds`, `i/bme680`, `i/cam`, `i/ldr`, `i/ptu/pos`, `o/ptu`, `wp4/active_station` (plus `f/o/order`).
5. Result is a dataset under `datasets/recorded/` for offline analysis and later NES ML inference.

## Global Constraints

- Run everything from the repo root as modules: `uv run python -m ...`.
- ASCII only in all files. Comments explain why, never what.
- No address literals in code or queries: `settings.py` and `${...}` placeholders only.
- Capture queries use the current NES keys: `MQTT_SOURCE.*`, `FILE_SINK.FILE_PATH`, `OUTPUT_FORMATTER.TYPE`, and start with `CREATE WORKER '${NES_WORKER_GRPC}' SET ('${NES_WORKER_DATA}' AS DATA);`.
- Code under `harness/experiments/` may import `harness/`, never the reverse.
- Anything that moves the camera or places an order needs the user's explicit go in that turn, runs in the foreground, and is never left running (Task 6).
- Commits: no `Signed-off-by`, no `Co-Authored-By`, no session trailer. Nothing is pushed.
- `uv run ruff check camera_control harness nes settings.py` and `uv run mypy camera_control harness nes settings.py` pass after every task.

## Review Focus

1. `o/ptu` messages for `home` have no `degree` field: the NES query must still record them (Task 3 declares `degree` nullable; Task 6 step 3 compares the NES row count with the raw capture).
2. NES rejects a query or fails to start: the run must abort before the order is placed, not record an order with half the topics missing (Task 5 test `test_nes_errors_abort_before_order`).
3. Someone else moves the camera, or a command is lost, mid-sweep: the next move must start from the reported position, not from where we think the camera is (Task 2 test `test_dwell_outlasts_position_feed_lag`; Task 5 resyncs before each move).
4. Ctrl-C during a run: no further camera command is sent, the NES session is closed before the worker, and `main()` still writes `run.json` (Task 5 test `test_interrupt_closes_nes_and_sends_no_home`).
5. A sweep waypoint outside the axis limits is refused silently by the unit: every waypoint must be reachable (Task 2 test `test_waypoints_are_reachable`).

## File Structure

| File | Responsibility |
| --- | --- |
| `harness/experiments/order_run/camera_sweep.py` (new) | The fixed waypoint list and the schedule that says which waypoint is due; no MQTT |
| `harness/nes_capture.py` (modify) | `NesCapture` context manager; CLI becomes a thin user of it |
| `harness/capture.py` (modify) | Record the remaining broker topics; everything lands in `all_topics.jsonl` |
| `nes/queries/capture/{ptu_cmd,order_cmd,state_ack}.sql` (new) | Capture queries for the flat command topics |
| `harness/replay.py` (modify) | Never replay the new command files |
| `harness/experiments/order_run/run_order.py` (modify) | `sweep` camera mode, `delivery` scenario, `--recorder`, home first |
| `tests/` (new) | pytest for the pure logic above |

---

### Task 0: Park the unfinished inference work

The working tree holds an uncommitted, not yet working NES inference attempt (`models/`, `harness/cam_inference.py`, `nes/queries/inference/`, edits to `nes/render.py`, `nes/worker.py`, `settings.py`, `.env.example`, `.gitignore`, `pyproject.toml`, `uv.lock`) and four `runs/nes_capture/*inference*` directories.

- [ ] **Step 1: Move it to its own branch**

```bash
rm -rf runs/nes_capture/*inference*
git switch -c wp4_inference_wip
git add -A && git commit -m "WIP(inference): MobileNetV3 through NES; query does not start live yet"
git switch wp4_wip
```

- [ ] **Step 2: Verify**

Run: `git status -s && uv sync -q && uv run ruff check camera_control harness nes settings.py`
Expected: empty status, "All checks passed!"

---

### Task 1: Test setup

**Files:**
- Modify: `pyproject.toml`
- Create: `tests/__init__.py` (empty), `tests/test_smoke.py`

- [ ] **Step 1: Add pytest**

Run: `uv add --dev pytest`. Add to `pyproject.toml`:

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
```

- [ ] **Step 2: Smoke test in `tests/test_smoke.py`**

```python
from camera_control.ptu_position import named_position


def test_named_position_home():
    assert named_position("home").pan_deg == 9.0
```

- [ ] **Step 3: Run**

Run: `uv run pytest -q`
Expected: `1 passed`

- [ ] **Step 4: Commit**

```bash
git add pyproject.toml uv.lock tests && git commit -m "Chore(tests): add pytest"
```

---

### Task 2: Camera sweep schedule

**Files:**
- Create: `harness/experiments/order_run/camera_sweep.py`
- Test: `tests/test_camera_sweep.py`

**Interfaces:**
- Consumes: `NAMED_POSITIONS`, `named_position(name) -> PtuPosition`, `PtuPosition.is_reachable()` from `camera_control/ptu_position.py`.
- Produces:
  - `SWEEP_WAYPOINTS: tuple[str, ...] = ("mpo", "sld", "vgr", "dso", "hbw")` (ordered by pan, left to right)
  - `SWEEP_DWELL_S: float = 8.0`
  - `class CameraSweep(waypoints: Sequence[str] = SWEEP_WAYPOINTS, dwell_s: float = SWEEP_DWELL_S)` with `due(now: float) -> str | None`: the waypoint to move to at monotonic time `now`, or `None` while the current one is still being dwelt on. The first call returns the first waypoint. Order is back and forth (`mpo sld vgr dso hbw dso vgr sld mpo sld ...`) so no move spans the whole pan range.

- [ ] **Step 1: Write the failing tests**

```python
from camera_control.ptu_position import named_position
from harness.experiments.order_run.camera_sweep import SWEEP_DWELL_S, SWEEP_WAYPOINTS, CameraSweep
from harness.experiments.order_run.run_order import POSITION_FEED_LAG_S


def test_first_call_is_first_waypoint_then_waits():
    sweep = CameraSweep(("a", "b", "c"), dwell_s=8.0)
    assert sweep.due(100.0) == "a"
    assert sweep.due(107.9) is None
    assert sweep.due(108.0) == "b"


def test_order_is_back_and_forth():
    sweep = CameraSweep(("a", "b", "c"), dwell_s=1.0)
    assert [sweep.due(float(t)) for t in range(7)] == ["a", "b", "c", "b", "a", "b", "c"]


def test_single_waypoint_repeats_nothing():
    sweep = CameraSweep(("a",), dwell_s=1.0)
    assert sweep.due(0.0) == "a"
    assert sweep.due(5.0) is None


def test_waypoints_are_reachable():
    assert all(named_position(name).is_reachable() for name in SWEEP_WAYPOINTS)


def test_dwell_outlasts_position_feed_lag():
    # Each move starts from the reported position; that is only current
    # once the feed has caught up with the previous move.
    assert SWEEP_DWELL_S > POSITION_FEED_LAG_S
```

- [ ] **Step 2: Run to see them fail**

Run: `uv run pytest tests/test_camera_sweep.py -q`
Expected: FAIL, `ModuleNotFoundError: ... camera_sweep`

- [ ] **Step 3: Implement `camera_sweep.py`** with the constants and class above. Constructor raises `ValueError` on an empty waypoint list.

- [ ] **Step 4: Run**

Run: `uv run pytest tests/test_camera_sweep.py -q`
Expected: `5 passed`

- [ ] **Step 5: Commit**

```bash
git add harness/experiments/order_run/camera_sweep.py tests/test_camera_sweep.py
git commit -m "Feat(order_run): fixed back-and-forth camera sweep schedule"
```

---

### Task 3: Record the remaining broker topics

**Files:**
- Create: `nes/queries/capture/ptu_cmd.sql`, `nes/queries/capture/order_cmd.sql`, `nes/queries/capture/state_ack.sql`
- Modify: `harness/capture.py` (`FILE_BY_SUBSCRIPTION`, `on_connect`, `on_message`), `harness/replay.py` (`COMMAND_FILES`)
- Test: `tests/test_capture.py`

**Interfaces:**
- Produces:
  - NES sink files `factory_ptu_cmd.jsonl`, `factory_order_cmd.jsonl`, `factory_state_ack.jsonl` in `${NES_SINK_DIR}`.
  - `harness.capture.files_for_topic(topic: str) -> list[str]`: the per-topic file names a message on `topic` is written to (empty for topics that only go to `all_topics.jsonl`).
  - `MqttCapture` subscribes to `#`, so every topic on the broker reaches `all_topics.jsonl`.

Topic shapes (from the live broker, 2026-12-04):

| Topic | Payload | NES schema |
| --- | --- | --- |
| `o/ptu` | `{"cmd":"relmove_down","degree":10,"ts":"..."}`; `home` has no `degree` | `"ts" VARSIZED NOT NULL, "cmd" VARSIZED NOT NULL, "degree" INT64` |
| `f/o/order` | `{"type":"WHITE","ts":"..."}` | `"ts" VARSIZED NOT NULL, "type" VARSIZED NOT NULL` |
| `f/o/state/ack` | `{"ts":"..."}` | `"ts" VARSIZED NOT NULL` |
| `fl/o/nfc/ds` | nested, variable-length `history` array | not capturable in NES; Python capture only |
| `wp4/active_station` | unknown publisher, empty payload seen | `all_topics.jsonl` only |

- [ ] **Step 1: Write the failing tests in `tests/test_capture.py`**

```python
from harness.capture import files_for_topic
from harness.replay import COMMAND_FILES


def test_station_state_wildcard():
    assert files_for_topic("f/i/state/hbw") == ["factory_station_state.jsonl"]


def test_new_command_topics_have_files():
    assert files_for_topic("f/o/state/ack") == ["factory_state_ack.jsonl"]
    assert files_for_topic("fl/o/nfc/ds") == ["factory_nfc_ds_cmd.jsonl"]


def test_unknown_topic_goes_to_all_topics_only():
    assert files_for_topic("wp4/active_station") == []


def test_commands_are_never_replayed():
    assert {"factory_ptu_cmd", "factory_order_cmd", "factory_state_ack", "factory_nfc_ds_cmd"} <= COMMAND_FILES
```

- [ ] **Step 2: Run to see them fail**

Run: `uv run pytest tests/test_capture.py -q`
Expected: FAIL, `ImportError: cannot import name 'files_for_topic'`

- [ ] **Step 3: Implement in `harness/capture.py`**: add the two entries to `FILE_BY_SUBSCRIPTION`; add `files_for_topic` (uses `mqtt.topic_matches_sub`) and use it in `on_message`; `on_connect` subscribes to `#` only. `include_cam=False` must still keep `i/cam` out of both the per-topic file and `all_topics.jsonl`. Extend `COMMAND_FILES` in `harness/replay.py`.

- [ ] **Step 4: Write the three queries**, each modelled on `nes/queries/capture/ptu_pos.sql` (same statement order, same keys), with the schemas from the table. One comment line at the top saying what the topic is.

- [ ] **Step 5: Run tests and render check**

Run: `uv run pytest -q && uv run python -m nes.render --sink-dir /tmp nes/queries/capture/*.sql | rg -c 'CREATE SINK'`
Expected: all tests pass; `13`

- [ ] **Step 6: Live check, listen only (factory Wi-Fi)**

Run: `uv run python -m harness.nes_capture --label topics_check --duration 15`
Expected: exit code 0, no `nes-repl:` error lines, 13 `factory_*.jsonl` files listed. Then `rm -rf runs/nes_capture/*topics_check*`.

- [ ] **Step 7: Commit**

```bash
git add nes/queries/capture harness/capture.py harness/replay.py tests/test_capture.py
git commit -m "Feat(capture): record the command topics and every topic in all_topics"
```

---

### Task 4: NES capture as a context manager

**Files:**
- Modify: `harness/nes_capture.py`
- Test: `tests/test_nes_capture.py`

**Interfaces:**
- Consumes: `NesWorker`, `NesReplSession` from `nes/worker.py`; `render`, `SINK_DIR_PLACEHOLDER` from `nes/render.py`.
- Produces, in `harness/nes_capture.py`:
  - `class NesCapture(run_dir: Path, query_paths: Sequence[Path] | None = None)`; `None` means every file in `nes/queries/capture/`.
  - `__enter__` starts the worker, opens the repl session and submits all queries; `__exit__` closes the session, then the worker.
  - `errors() -> list[str]`: the error lines nes-repl has printed so far.
  - `line_counts() -> dict[str, int]`: lines per `factory_*.jsonl` in `run_dir`.
  - Existing `one_session_query` and `repl_errors` stay as module functions.

- [ ] **Step 1: Write the failing tests**

```python
from pathlib import Path

from harness.nes_capture import NesCapture, one_session_query, repl_errors


def test_only_first_query_keeps_create_worker():
    query = "CREATE WORKER 'a' SET ('b' AS DATA);\nSELECT 1;"
    assert one_session_query(query, first=True) == query
    assert one_session_query(query, first=False) == "SELECT 1;"


def test_repl_errors_ignores_null_error_fields(tmp_path: Path):
    log = tmp_path / "nes_repl.log"
    log.write_text('  "error": null,\nError encountered: invalid config parameter\n')
    assert repl_errors(log) == ["Error encountered: invalid config parameter"]


def test_default_queries_are_the_capture_directory(tmp_path: Path):
    capture = NesCapture(tmp_path)
    assert {path.name for path in capture.query_paths} >= {"cam.sql", "ptu_cmd.sql", "station_state.sql"}
```

- [ ] **Step 2: Run to see the third fail**

Run: `uv run pytest tests/test_nes_capture.py -q`
Expected: FAIL, `ImportError: cannot import name 'NesCapture'`

- [ ] **Step 3: Implement `NesCapture`** by moving the worker/session/submit code out of `main()`; `main()` keeps argument parsing, the wait and the manifest, and uses `with NesCapture(run_dir, args.queries) as capture:`. Behaviour of the CLI does not change.

- [ ] **Step 4: Run tests, then the live listen-only check**

Run: `uv run pytest -q && uv run python -m harness.nes_capture --label refactor_check --duration 15`
Expected: tests pass; exit code 0; `factory_station_state.jsonl` has more than 1 line. Then `rm -rf runs/nes_capture/*refactor_check*`.

- [ ] **Step 5: Commit**

```bash
git add harness/nes_capture.py tests/test_nes_capture.py
git commit -m "Refactor(nes_capture): NesCapture context manager for use by experiments"
```

---

### Task 5: Sweep mode, delivery scenario and NES recording in `run_order`

**Files:**
- Modify: `harness/experiments/order_run/run_order.py`, `harness/README.md` (the `experiments/order_run` section)
- Test: `tests/test_run_order.py`

**Interfaces:**
- Consumes: `CameraSweep` (Task 2), `NesCapture` (Task 4), existing `MqttCapture`, `move_camera_to`, `send_ptu`, `place_order`, `raw_stock_slot`.
- Produces the CLI:

```
uv run python -m harness.experiments.order_run.run_order SCENARIO
    [--camera sweep|follow|fixed:<name>]   default: sweep
    [--recorder both|nes|python]           default: both
    [--max-minutes N] [--dry-run] [--yes]
SCENARIO: WHITE | RED | BLUE | delivery
```

Decisions the implementer cannot derive:

- **Output layout:** `runs/order_run/<stamp>_<scenario>_live/` holds the NES files (`factory_*.jsonl`, NES format, logs) and `run.json`; the Python capture writes to `raw/` inside it. With `--recorder python` the Python capture writes to the run directory itself, as today.
- **`OrderRun.__init__` gains** `scenario: str`, `recorder: str`, and for tests `place_order_fn`, `send_ptu_fn`, `move_camera_fn`, `nes_capture_factory` defaulting to the real ones. `colour` is `None` for `delivery`.
- **Start sequence:** start recorders; if NES is used, wait 3 s and return `"aborted: NES rejected a query: <first error>"` when `NesCapture.errors()` is non-empty; wait for startup state; stock check (orders only); confirmation prompt; in `sweep` mode send `home` and wait `POSITION_FEED_LAG_S`; place the order (orders only).
- **`delivery`:** no stock check and no order. The prompt reads `Press Enter, then insert the raw material: `. It ends by the same idle rule, so recording continues until the first station activity has come and gone.
- **Sweep in the main loop:** each iteration asks `sweep.due(time.monotonic())`; for a waypoint it calls `point_camera_at(name)`. In sweep mode `point_camera_at` must not skip a repeated name, and it moves from `self.camera_position`, which `handle()` refreshes from `i/ptu/pos` once `POSITION_FEED_LAG_S` has passed since the last command.
- **`camera_moves` entries:** `{"ts", "to", "from_pan_deg", "from_tilt_deg"}`, so offline analysis can label frames by commanded pose and see lost moves.
- **Manifest additions:** `scenario`, `recorder`, `sweep_waypoints`, `sweep_dwell_s`, `nes_errors`, `nes_line_counts`, and `raw_message_counts` (was `message_counts`).
- **End:** unchanged rules. `home` is sent afterwards except after Ctrl-C or an abort.

- [ ] **Step 1: Write the failing tests in `tests/test_run_order.py`**

Build `OrderRun` with fakes: a `nes_capture_factory` returning an object with `__enter__/__exit__`, `errors()`, `line_counts()`; recording lists for `place_order_fn`, `send_ptu_fn`, `move_camera_fn`; `recorder="nes"`; `dry_run=False`; `assume_yes=True`. Feed startup state by calling `run.inbox.put(...)` before `run.run(...)`: one `f/i/stock` message with a RAW WHITE item at `A1`, one `i/ptu/pos` message, then an active and an inactive `f/i/state/hbw` message. Patch `IDLE_AFTER_ACTIVITY_S` and `POSITION_FEED_LAG_S` to `0.0` with `monkeypatch`.

```python
def test_order_is_placed_after_home(order_run_with_fakes):
    run, calls = order_run_with_fakes(scenario="WHITE", camera="sweep")
    assert run.run(max_minutes=1, assume_yes=True).startswith("all stations idle")
    assert calls.ptu[0] == ("home", None)
    assert calls.orders == ["WHITE"]


def test_delivery_places_no_order(order_run_with_fakes):
    run, calls = order_run_with_fakes(scenario="delivery", camera="sweep")
    run.run(max_minutes=1, assume_yes=True)
    assert calls.orders == []


def test_nes_errors_abort_before_order(order_run_with_fakes):
    run, calls = order_run_with_fakes(scenario="WHITE", camera="sweep", nes_errors=["Error encountered: x"])
    assert run.run(max_minutes=1, assume_yes=True).startswith("aborted: NES rejected a query")
    assert calls.orders == [] and calls.ptu == []


def test_no_raw_workpiece_aborts(order_run_with_fakes):
    run, calls = order_run_with_fakes(scenario="RED", camera="sweep")
    assert run.run(max_minutes=1, assume_yes=True) == "aborted: no RAW RED workpiece in stock"
    assert calls.orders == []


def test_sweep_moves_are_logged_with_origin(order_run_with_fakes):
    run, calls = order_run_with_fakes(scenario="WHITE", camera="sweep")
    run.run(max_minutes=1, assume_yes=True)
    assert run.camera_moves[0]["to"] == "mpo"
    assert {"ts", "to", "from_pan_deg", "from_tilt_deg"} <= run.camera_moves[0].keys()


def test_interrupt_closes_nes_and_sends_no_home(order_run_with_fakes, tmp_path):
    run, calls = order_run_with_fakes(scenario="WHITE", camera="sweep", interrupt_on_order=True)
    assert run.run(max_minutes=1, assume_yes=True) == "stopped by Ctrl-C"
    assert calls.nes_exited
    assert calls.ptu == [("home", None)]  # the one before the order, none after
```

`order_run_with_fakes` is a fixture in the same file; `interrupt_on_order=True` makes the fake `place_order_fn` raise `KeyboardInterrupt`.

- [ ] **Step 2: Run to see them fail**

Run: `uv run pytest tests/test_run_order.py -q`
Expected: FAIL, `TypeError: OrderRun.__init__() got an unexpected keyword argument 'scenario'`

- [ ] **Step 3: Implement the changes** listed under "Decisions" in `run_order.py`. Update the module docstring and the `experiments/order_run` section of `harness/README.md` to the new CLI and output layout.

- [ ] **Step 4: Run tests and checks**

Run: `uv run pytest -q && uv run ruff check camera_control harness nes settings.py && uv run mypy camera_control harness nes settings.py`
Expected: all pass.

- [ ] **Step 5: Dry run on the factory network (sends no order and no camera command)**

Run: `uv run python -m harness.experiments.order_run.run_order WHITE --dry-run --yes`
Expected: prints `[dry run] camera -> mpo` and one more waypoint, ends with `ended: dry run finished`; the run directory holds NES `factory_*.jsonl` files and `raw/all_topics.jsonl`; `run.json` has empty `nes_errors`.

- [ ] **Step 6: Commit**

```bash
git add harness/experiments/order_run/run_order.py harness/README.md tests/test_run_order.py
git commit -m "Feat(order_run): camera sweep, delivery scenario and NES recording"
```

---

### Task 6: Record the datasets (factory hardware; each step needs the user's go)

No code. Every command here moves the camera and, for orders, starts a production run that uses up one stocked workpiece. Run in the foreground, one at a time.

- [ ] **Step 1: Check stock and that the camera responds**

Run: `timeout 5 mosquitto_sub -h 192.168.0.10 -t f/i/stock -C 1` and note which colours have a `RAW` workpiece. Ask the user which colour to order.

- [ ] **Step 2: First order**

Run: `uv run python -m harness.experiments.order_run.run_order <COLOUR>`
Expected: `order state:` lines through `SHIPPED`, `ended: all stations idle for 20 s`.

- [ ] **Step 3: Inspect before recording more**

For the new run directory report: lines per NES file; frames in `factory_cam.jsonl`; `nes_errors` empty; rows in NES `factory_ptu_cmd.jsonl` against lines in `raw/factory_ptu_cmd.jsonl` (Review Focus 1: they must match, including the `home` commands); for each entry of `camera_moves`, whether `i/ptu/pos` reached the waypoint within 1 degree before the next move (lost moves). Export 10 evenly spaced frames with `uv run python -m camera_control.cam_frame` and look at them: do the waypoints show the stations? Stop and report if any of this is off.

- [ ] **Step 4: Second order** (different colour if stock allows), same command and the same inspection.

- [ ] **Step 5: Promote and commit**

Move each run directory to `datasets/recorded/order_<colour>_sweep_20261204/`, add a `promoted_to` field to a `run.json` left behind in `runs/order_run/<run>/`, write a short README per dataset (scenario, duration, frame count, waypoints, known limits found in Step 3), add one row per dataset to `datasets/README.md` with capture method "NES + Python".

```bash
git add datasets runs && git commit -m "Chore(data_collection): add sweep recordings of two orders"
```

- [ ] **Step 6 (later, when the user is ready to insert material): delivery**

Run: `uv run python -m harness.experiments.order_run.run_order delivery`, then the inspection of Step 3 and the promotion of Step 5 as `datasets/recorded/delivery_sweep_<date>/`.

## Out of scope

- Any analysis of the recordings and the NES inference query (parked on `wp4_inference_wip`).
- Verifying or correcting the `mpo`, `sld`, `dso` poses; Step 3 of Task 6 will show whether they need it.
- Capturing `fl/o/nfc/ds` through NES.
