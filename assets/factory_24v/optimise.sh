#!/usr/bin/env bash
# Make the web parts of the factory model: fewer triangles, few meshes, and the light of the room traced into them.
#
#   assets/factory_24v/optimise.sh [--draft] [--keep-light] [--threads N] [--out DIR]          (run from the repo root)
#
# Reads factory_models/factory_24v/parts/*.glb and writes the same names and light.glb to factory_models/factory_24v/parts_web/,
# which the page loads (docs/factory_model/light.md says what happens and why). It takes 1.5 hours, a draft ten minutes;
# a second run does only what has changed (work files in OPTIMISE_CACHE/bake). A new colour changes all light, so after a small
# change use --keep-light: it takes the light of the last run, and a few minutes.
#
# Needs Blender 5 (BLENDER, or blender on the PATH, or nix) and node (or nix). The node packages are pinned and are kept
# outside the repository (OPTIMISE_CACHE, default ~/.cache/factory_24v_optimise).
set -euo pipefail
LIGHT=assets/factory_24v/light
[ -d "$LIGHT" ] || { echo "run from the repo root ($LIGHT not found)" >&2; exit 1; }
CACHE=${OPTIMISE_CACHE:-${XDG_CACHE_HOME:-$HOME/.cache}/factory_24v_optimise}
# in_shell PACKAGE PROGRAM COMMAND..: as it is if the program is here, else in a shell with that nix package.
in_shell() { local package=$1 program=$2; shift 2; if command -v "$program" > /dev/null; then "$@"; else nix shell "nixpkgs#$package" -c "$@"; fi; }

mkdir -p "$CACHE"
if ! cmp -s "$LIGHT/package.json" "$CACHE/package.json" || [ ! -d "$CACHE/node_modules/three" ]; then
  cp "$LIGHT/package.json" "$CACHE/package.json"
  # Without the list the next run tries again, and does not take the old packages for the new ones.
  (cd "$CACHE" && in_shell nodejs npm npm install --no-audit --no-fund --loglevel=error) || { rm "$CACHE/package.json"; echo "no node packages" >&2; exit 1; }
fi
BLENDER=${BLENDER:-$(in_shell blender blender which blender)}
in_shell nodejs node env nice -n 10 uv run --group model python "$LIGHT/light.py" --blender "$BLENDER" --node "$CACHE" --work "$CACHE/bake" "$@"
