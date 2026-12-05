## AI-assisted contributions

- Mark AI-assisted work with an `Assisted-by` trailer in the commit message, following the Linux kernel convention:
  `Assisted-by: AGENT_NAME:MODEL_VERSION`
  e.g. `Assisted-by: Claude:claude-sonnet-5-5`
- AI agents must not add `Signed-off-by`; only the human contributor can certify the change.
- Never add `Co-Authored-By` with an AI agent as co-author; agents are assistants, not authors.

## Project structure

Directories are named by role, not by work package. Python runs from the
repo root as modules (`uv run python -m harness.replay ...`).

```
camera_control/   pan-tilt camera over MQTT, frame decoding, dummy camera
datasets/         given/, recorded/, camera/; index in datasets/README.md
docs/             findings about the factory; diagrams in docs/diagrams/
factory_twin/     digital twin model of the factory units
harness/          capture (Python and NES), replay, log_to_csv, run directories
  experiments/    one directory per question; may import harness, never the reverse
nes/              render.py, worker.py (wraps the NES binaries), queries/{twin,analytics,capture,dev}
runs/             local run output; only run.json is tracked
settings.py       reads .env (broker and NES addresses); no defaults
```

- Addresses never go into code or queries: use `settings.py` in Python and
  `${FACTORY_BROKER_URI}` / `${TWIN_BROKER_URI}` placeholders in `.sql`,
  filled by `nes.render`.
- `FACTORY_BROKER_URI` may point at the real factory (`REAL_FACTORY_BROKER_URI`); anything that
  publishes there moves real hardware.
