// node simplify.mjs IN.glb OUT.glb ERROR_M : fewer triangles, each surface at most this far from where it was (metres).
// The CAD cuts flat faces into slivers far finer than a screen shows. The bound is absolute: in these files one mesh holds
// a pin of 4 mm or a plate of 500 mm, and a bound relative to the mesh rounds the small gears first.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { compactPrimitive, weld } from '@gltf-transform/functions';
import { MeshoptSimplifier } from 'meshoptimizer';

const [from, to, errorArg] = process.argv.slice(2);
const error = Number(errorArg);
await MeshoptSimplifier.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const doc = await io.read(from);
// Only vertices that are equal in everything: those of a hard edge stay two.
await doc.transform(weld());

// A mesh has its own units. The largest scale among its nodes is the safe one.
/** @param {number[]} m */
const largestScale = (m) => Math.max(...[0, 4, 8].map((o) => Math.hypot(m[o], m[o + 1], m[o + 2])));
const scales = new Map();
for (const node of doc.getRoot().listNodes()) {
  const mesh = node.getMesh();
  if (mesh) scales.set(mesh, Math.max(scales.get(mesh) ?? 0, largestScale(node.getWorldMatrix())));
}
let [before, after] = [0, 0];
for (const [mesh, scale] of scales) {
  for (const primitive of mesh.listPrimitives()) {
    const index = primitive.getIndices();
    if (primitive.getMode() !== 4 || !index) continue;
    const indices = new Uint32Array(index.getArray());
    const position = primitive.getAttribute('POSITION');
    // Without 'Prune', which deletes small loose pieces such as pins and LEDs.
    const [kept] = MeshoptSimplifier.simplify(indices, Float32Array.from(position.getArray()), 3, 0, error / scale, ['ErrorAbsolute']);
    before += indices.length / 3;
    after += kept.length / 3;
    if (kept.length === indices.length) continue;
    index.setArray(position.getCount() <= 65535 ? new Uint16Array(kept) : new Uint32Array(kept));
    compactPrimitive(primitive);
  }
}
await io.write(to, doc);
console.log(`${before} -> ${after} triangles`);
