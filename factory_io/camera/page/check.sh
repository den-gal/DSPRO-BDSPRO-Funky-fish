#!/usr/bin/env bash
# Check the types of the factory page. The page itself has no build step: the browser gets these files as they are.
#
#   factory_io/camera/page/check.sh
#
# TypeScript and the types of three.js are pinned and kept outside the repository
# (PAGE_CHECK_CACHE, default ~/.cache/factory_page_check). three.js is the version of flake.nix.
set -euo pipefail
PAGE=$(cd "$(dirname "$0")" && pwd)
CACHE=${PAGE_CHECK_CACHE:-${XDG_CACHE_HOME:-$HOME/.cache}/factory_page_check}
WANTED='{ "private": true, "dependencies": { "typescript": "5.9.3", "@types/three": "0.170.0" } }'
run_node() { if command -v node > /dev/null; then "$@"; else nix shell nixpkgs#nodejs -c "$@"; fi; }

mkdir -p "$CACHE"
if [ "$(cat "$CACHE/package.json" 2> /dev/null)" != "$WANTED" ] || [ ! -d "$CACHE/node_modules/typescript" ]; then
  echo "$WANTED" > "$CACHE/package.json"
  (cd "$CACHE" && run_node npm install --no-audit --no-fund --loglevel=error)
fi
# The types are not beside the sources, so the compiler is told where they are.
CONFIG="$CACHE/tsconfig.json"
cat > "$CONFIG" <<EOF
{ "extends": "$PAGE/tsconfig.json",
  "compilerOptions": { "skipLibCheck": true, "paths": {
    "three": ["$CACHE/node_modules/@types/three/index.d.ts"],
    "three/addons/*": ["$CACHE/node_modules/@types/three/examples/jsm/*"] } },
  "include": ["$PAGE/*.js", "$PAGE/*.d.ts"] }
EOF
run_node node "$CACHE/node_modules/typescript/lib/tsc.js" -p "$CONFIG"
echo "types ok"
