#!/usr/bin/env bash
# Make web-weight copies of the parts of the factory model for the three.js page.
#
#   assets/factory_24v/optimise.sh [OUT_DIR]          (run from the repo root)
#
# Reads factory_models/factory_24v/parts/*.glb, writes OUT_DIR/<same name>.glb
# (default factory_models/factory_24v/parts_web/). The sources are never changed.
# Environment:
#   OPTIMISE_COMPRESS=0  write quantized but uncompressed files. Blender cannot
#                        import EXT_meshopt_compression, so fidelity renders
#                        are made from this output; the geometry is identical.
#   OPTIMISE_CACHE=DIR   where the pinned npm tools are installed
#                        (default ~/.cache/factory_24v_optimise).
#
# The page must register the meshopt decoder, or the files do not load:
#   import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
#   loader.setMeshoptDecoder(MeshoptDecoder);
# KHR_mesh_quantization needs nothing more: three.js supports it natively.
#
# Pipeline per part, and why:
#  1. weld + simplify (Node, gltf-transform + meshoptimizer), only for parts
#     with a simplification error > 0 in the table below. The CAD stations are
#     tessellated far finer than a screen can show (flat faces cut into
#     slivers), which is most of their 2.9 M triangles. The error is ABSOLUTE
#     (metres, meshopt ErrorAbsolute), not the gltfpack -se error relative to
#     the mesh: in these files one mesh may hold a 4 mm pin or a 500 mm base
#     plate, so a relative bound gave 100x different errors from mesh to mesh
#     and rounded the small gears first. Attribute seams (hard edges, split
#     normals) are kept by meshopt, so flat shading and silhouettes survive.
#     No 'Prune' flag: it deletes small disconnected pieces (pins, LEDs).
#  2. gltfpack: quantize (KHR_mesh_quantization), reorder for the vertex cache,
#     merge identical materials (CAD parts only), meshopt compression (-cc).
#     -kn keeps every named node with its transform and its mesh, -ke keeps
#     extras. All nodes in these files are named, so the node hierarchy is the
#     same as the source; that also means gltfpack cannot instance or merge
#     meshes across nodes (it says so), which is what we want: the twin may
#     move any named node, e.g. one chain link of a conveyor.
#     Integer positions put the dequantization scale on a new unnamed child
#     node that holds the mesh, under the named node. Named nodes keep their
#     transforms, so animating them works; code that needs the THREE.Mesh of
#     a named node must traverse() its children (it must anyway: a glTF mesh
#     with several materials loads as a Group of Meshes).
#  3. Check: every named node survives with its parent, transform and extras,
#     and every file loads with three.js GLTFLoader + MeshoptDecoder.
#
# Tried and not used (numbers in the report of 2026-12-18):
#  - gltfpack -se (relative error): see step 1; at the same file size it
#    visibly lost thin edges on HBW that the absolute bound keeps.
#  - EXT_mesh_gpu_instancing (-mi): needs dropping -kn; SLD would fall from
#    368 to 26 draw calls, but every node name and extra would be lost. The
#    repeats inside a mesh (bricks, pins) were joined by the CAD export and
#    cannot be found again by dedup or instancing.
#  - -cz: about 12 % smaller, but writes KHR_meshopt_compression, which
#    three.js 0.170 does not load. Switch when the page's three.js does.
#  - Draco: about 40 % smaller raw (11 % after gzip), but a 300 kB decoder and
#    decoding that is an order of magnitude slower than meshopt (published
#    figures, not measured here); on a LAN the download is not the bottleneck.
#  - Float positions (-vpf): no extra child nodes, but 20 % larger files.
set -euo pipefail

SRC_DIR=factory_models/factory_24v/parts
OUT_DIR=${1:-factory_models/factory_24v/parts_web}
COMPRESS=${OPTIMISE_COMPRESS:-1}
CACHE=${OPTIMISE_CACHE:-${XDG_CACHE_HOME:-$HOME/.cache}/factory_24v_optimise}

# Per-part simplification error in millimetres; 0 = lossless only.
# 0.1 mm is a third of a pixel when one station fills a 1600 px wide view
# (about 0.3 mm per pixel) and renders at the Cycles noise floor; 0.2 mm
# starts to facet worm gears and axles when looked at closely.
# Parts not listed (drawn by hand, already lean, and future parts such as
# cables, pneumatics, plc with thin 8-sided tubes) get DEFAULT_ERROR_MM = 0:
# nothing to win there and thin geometry is where simplification hurts first.
declare -A ERROR_MM=(
  [dps]=0.1 [hbw]=0.1 [mpo]=0.1 [sld]=0.1 [ssc]=0.1 [vgr]=0.1
)
DEFAULT_ERROR_MM=0
# Material names in the CAD parts are export leftovers (mat_1, mat_2.005);
# merging equal ones cuts draw calls. Drawn parts name materials after the
# PALETTE, which the page may look up, so they keep them (-km).
declare -A MERGE_MATERIALS=(
  [dps]=1 [hbw]=1 [mpo]=1 [sld]=1 [ssc]=1 [vgr]=1
)

[ -d "$SRC_DIR" ] || { echo "run from the repo root ($SRC_DIR not found)" >&2; exit 1; }
mkdir -p "$OUT_DIR"
OUT_DIR=$(cd "$OUT_DIR" && pwd)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

# Pinned so a rerun gives the same files; meshoptimizer matches gltfpack 1.3.
mkdir -p "$CACHE"
cat > "$TMP/package.json" <<'EOF'
{ "private": true, "type": "module",
  "dependencies": { "@gltf-transform/core": "4.5.1", "@gltf-transform/extensions": "4.5.1",
                    "@gltf-transform/functions": "4.5.1", "meshoptimizer": "1.3.0", "three": "0.170.0" } }
EOF

cat > "$CACHE/simplify.mjs" <<'EOF'
// node simplify.mjs IN OUT ERROR_M : weld, then simplify every triangle
// primitive with an absolute error bound in metres of the world frame.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { weld, compactPrimitive } from '@gltf-transform/functions';
import { MeshoptSimplifier } from 'meshoptimizer';

const [src, dst, errorArg] = process.argv.slice(2);
const errorWorld = Number(errorArg);
await MeshoptSimplifier.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const doc = await io.read(src);
// Bitwise-equal vertices only: vertices split for hard edges stay split.
await doc.transform(weld());

// The bound is in mesh-local units; a mesh used under a scaled node must be
// held to error / scale. The largest scale among its users is the safe one.
const largestScale = (m) => Math.max(...[0, 4, 8].map((o) => Math.hypot(m[o], m[o + 1], m[o + 2])));
const scaleOfMesh = new Map();
for (const node of doc.getRoot().listNodes()) {
  const mesh = node.getMesh();
  if (mesh) scaleOfMesh.set(mesh, Math.max(scaleOfMesh.get(mesh) ?? 0, largestScale(node.getWorldMatrix())));
}
let before = 0, after = 0;
for (const [mesh, scale] of scaleOfMesh) {
  for (const prim of mesh.listPrimitives()) {
    const indexAccessor = prim.getIndices();
    if (prim.getMode() !== 4 || !indexAccessor) continue;
    const indices = new Uint32Array(indexAccessor.getArray());
    const position = prim.getAttribute('POSITION');
    const positions = Float32Array.from(position.getArray());
    const [kept] = MeshoptSimplifier.simplify(indices, positions, 3, 0, errorWorld / scale, ['ErrorAbsolute']);
    before += indices.length / 3;
    after += kept.length / 3;
    if (kept.length === indices.length) continue;
    indexAccessor.setArray(position.getCount() <= 65535 ? new Uint16Array(kept) : new Uint32Array(kept));
    compactPrimitive(prim);
  }
}
console.log(`  simplified ${before} -> ${after} triangles (${errorWorld * 1000} mm)`);
await io.write(dst, doc);
EOF

cat > "$CACHE/check.mjs" <<'EOF'
// node check.mjs SRC_DIR OUT_DIR NAME... : named nodes keep parent, transform
// and extras; the output loads in three.js the way the page loads it.
import fs from 'node:fs';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

function readJson(path) {
  const b = fs.readFileSync(path);
  return JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString('utf8'));
}
// Key: name plus occurrence index, since CAD names may repeat.
function namedNodes(gltf) {
  const parent = new Map();
  gltf.nodes.forEach((n, i) => (n.children ?? []).forEach((c) => parent.set(c, i)));
  const out = new Map();
  const round = (a) => a && a.map((v) => Math.round(v * 1e6) / 1e6);
  gltf.nodes.forEach((n, i) => {
    if (!n.name) return;
    let p = parent.get(i);
    while (p !== undefined && !gltf.nodes[p].name) p = parent.get(p);
    let key = n.name, k = 1;
    while (out.has(key)) key = `${n.name}#${k++}`;
    out.set(key, JSON.stringify([p === undefined ? null : gltf.nodes[p].name,
      round(n.translation ?? [0, 0, 0]), round(n.rotation ?? [0, 0, 0, 1]), round(n.scale ?? [1, 1, 1]),
      round(n.matrix ?? []), n.extras ?? null]));
  });
  return out;
}

const [srcDir, outDir, ...names] = process.argv.slice(2);
const loader = new GLTFLoader();
loader.setMeshoptDecoder(MeshoptDecoder);
let failed = 0;
for (const name of names) {
  const src = namedNodes(readJson(`${srcDir}/${name}.glb`));
  const out = namedNodes(readJson(`${outDir}/${name}.glb`));
  const bad = [...src].filter(([k, v]) => out.get(k) !== v).map(([k]) => k);
  const buf = fs.readFileSync(`${outDir}/${name}.glb`);
  let loaded = '';
  try {
    const gltf = await new Promise((res, rej) =>
      loader.parse(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength), '', res, rej));
    let triangles = 0, draws = 0;
    gltf.scene.traverse((o) => {
      if (!o.isMesh) return;
      draws++;
      const g = o.geometry;
      triangles += (o.isInstancedMesh ? o.count : 1) * (g.index ? g.index.count : g.attributes.position.count) / 3;
    });
    loaded = `three.js ok, ${triangles} triangles, ${draws} draw calls`;
  } catch (e) {
    loaded = `three.js FAILED: ${e}`;
    failed++;
  }
  if (bad.length) failed++;
  console.log(`  ${name}: ${loaded}; named nodes ${bad.length ? 'CHANGED: ' + bad.slice(0, 5).join(', ') : 'unchanged (' + src.size + ')'}`);
}
process.exit(failed ? 1 : 0);
EOF

run_node() { nix shell nixpkgs#nodejs -c "$@"; }
if ! cmp -s "$TMP/package.json" "$CACHE/package.json" || [ ! -d "$CACHE/node_modules/three" ]; then
  cp "$TMP/package.json" "$CACHE/package.json"
  (cd "$CACHE" && run_node npm install --no-audit --no-fund --loglevel=error)
fi

names=()
for src in "$SRC_DIR"/*.glb; do
  name=$(basename "$src" .glb)
  names+=("$name")
  error_mm=${ERROR_MM[$name]:-$DEFAULT_ERROR_MM}
  echo "$name (error $error_mm mm)"
  input=$src
  if awk -v e="$error_mm" 'BEGIN { exit !(e > 0) }'; then
    error_m=$(awk -v e="$error_mm" 'BEGIN { printf "%.6g", e / 1000 }')
    run_node node "$CACHE/simplify.mjs" "$src" "$TMP/$name.glb" "$error_m"
    input=$TMP/$name.glb
  fi
  pack=(-kn -ke)
  [ "${MERGE_MATERIALS[$name]:-0}" = 1 ] || pack+=(-km)
  if [ "$COMPRESS" = 1 ]; then pack+=(-cc); fi
  # Written beside and moved, so a failed run never leaves a stale file that looks fresh.
  nix shell nixpkgs#meshoptimizer -c gltfpack -i "$input" -o "$TMP/packed_$name.glb" "${pack[@]}"
  mv "$TMP/packed_$name.glb" "$OUT_DIR/$name.glb"
  echo "  $(du -k "$src" | cut -f1) kB -> $(du -k "$OUT_DIR/$name.glb" | cut -f1) kB"
done

echo "check"
run_node node "$CACHE/check.mjs" "$PWD/$SRC_DIR" "$OUT_DIR" "${names[@]}"
