# DSPRO-BDSPRO-Funky-fish
Team B ("Funky fish") project repozitory for Digital Twin Project  of  DSPRO/BDSPRO course in TU Berlin Ws2026-27

## Setup

The repo ships a Nix flake that provides `uv`, the Python environment and
the two NebulaStream binaries (`nes-repl`, `nes-single-node-worker`), built
from the commit pinned in `flake.nix`. Enter it in one of two ways:

```bash
nix develop .      # a shell with everything, until you exit it
```

or

```bash
direnv allow .     # once; the environment then loads whenever you cd in
```

Then copy `.env.example` to `.env` and set the broker addresses.

## Layout

Directories are named by what they do, not by work package. Most have their own
README.

```
.
|-- datasets/         given and recorded factory datasets, index in datasets/README.md
|-- experiments/      one directory per question, run on the factory or on a simulation (WP1, WP4)
|-- docs/             findings about the factory (pan-tilt unit), diagrams in docs/diagrams/
|-- factory_io/       everything that talks MQTT to the factory or stands in for it (WP4):
|                     camera/ (pan-tilt control, frames), record/, sim/ (virtual factory and camera, replay, local broker)
|-- factory_state/    state of the stations, the rack and the camera, and how an order changes it; no MQTT.
|                     The virtual factory runs on it
|-- factory_twin/     digital twin model of the factory units (WP2/WP3)
|-- nes/              NebulaStream queries: twin topics, analytics (WP1), per-topic capture (WP4)
|-- runs/             local run history; only each run's run.json is tracked
|-- settings.py       reads .env: broker and NES addresses
|-- .env.example      copy to .env (gitignored) and adjust
|-- AGENTS.md         rules for AI-assisted contributions
`-- pyproject.toml    dependencies; Python runs from the repo root with uv
```

Python runs from the repo root as modules, for example
`uv run python -m factory_io.sim.replay datasets/given/Idle --dry-run`.
