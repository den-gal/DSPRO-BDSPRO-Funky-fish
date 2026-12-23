## AI-assisted contributions

- Mark AI-assisted work with an `Assisted-by` trailer in the commit message, following the Linux kernel convention:
  `Assisted-by: AGENT_NAME:MODEL_VERSION`
  e.g. `Assisted-by: Claude:claude-sonnet-5-5`
- AI agents must not add `Signed-off-by`; only the human contributor can certify the change.
- Never add `Co-Authored-By` with an AI agent as co-author; agents are assistants, not authors.

## Project structure

Directories are named by role, not by work package. Python runs from the
repo root as modules (`uv run python -m factory_io.sim.replay ...`).

```
datasets/         given/, recorded/, camera/; index in datasets/README.md
docs/             findings about the factory; diagrams in docs/diagrams/
experiments/      one directory per question; may import factory_io and nes, never the reverse
factory_io/       talks MQTT to the factory or stands in for it
  camera/         pan-tilt camera over MQTT, frame decoding, dummy camera
  record/         capture (Python and NES), log_to_csv, run directories
  sim/            virtual factory and camera, replay, local broker
factory_state/    what the stations, the rack and the camera are doing, and how an order changes it; no MQTT
factory_twin/     digital twin model of the factory units
nes/              render.py, worker.py (wraps the NES binaries), queries/{twin,analytics,capture,camera_control,dev}
runs/             local run output; only run.json is tracked
settings.py       reads .env (broker and NES addresses); no defaults
```

- Work on the 3D model of the factory (`assets/factory_24v/`, `factory_models/`):
  read `docs/factory_model/AGENTS.md` first.

- Addresses never go into code or queries: use `settings.py` in Python and
  `${FACTORY_BROKER_URI}` / `${TWIN_BROKER_URI}` placeholders in `.sql`,
  filled by `nes.render`.
- `FACTORY_BROKER_URI` may point at the real factory (`REAL_FACTORY_BROKER_URI`); anything that
  publishes there moves real hardware.
