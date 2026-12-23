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
