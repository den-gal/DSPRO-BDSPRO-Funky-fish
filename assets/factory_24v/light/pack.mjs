// node pack.mjs IN_DIR OUT_DIR : the web parts from what light.py wrote (DESCRIPTION.json and one file of numbers for each
// part): nodes as they are, one mesh for all that moves together, the light in attributes of its own, compressed.
import fs from 'node:fs';
import path from 'node:path';
import { Document, NodeIO, Primitive } from '@gltf-transform/core';
import { EXTMeshoptCompression, KHRMeshQuantization } from '@gltf-transform/extensions';
import { compactPrimitive, reorder } from '@gltf-transform/functions';
import { MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';

// The light needed small triangles while it was traced, wherever it might bend. Now that it is known, those go that nobody would
// miss: a surface may move by this (metres), the root of its light change by this, and its normal by this.
const LEAN = { moves: 0.00004, light: 0.004, normal: 0.05, options: ['ErrorAbsolute'] };
// The page draws a coarser mesh while something moves and is so far away that a pixel is larger than this (coarse.js). It may also
// lose the smallest things. But a normal that is off by more than this puts streaks of light on a flat face.
const COARSE = { moves: 0.0005, light: 0.01, normal: 0.02, options: ['ErrorAbsolute', 'Permissive', 'Prune'] };
// A mesh with fewer triangles than this has no coarse one, and neither has one that would lose less than a fifth.
const WORTH_IT = 400;
// The lines are sorted by length, so that the page can leave out the short ones: how many are longer than each of these (metres).
const LONGER_THAN = [0.0015, 0.003, 0.006, 0.012, 0.024];

await MeshoptEncoder.ready;
await MeshoptSimplifier.ready;
const [from, to] = process.argv.slice(2);
fs.mkdirSync(to, { recursive: true });
const kinds = { i1: Int8Array, u1: Uint8Array, i2: Int16Array, u2: Uint16Array, u4: Uint32Array, f4: Float32Array };

/** All numbers of an attribute as fractions. @param {import('@gltf-transform/core').Accessor} attribute */
function fractions(attribute) {
  const most = { 5120: 127, 5121: 255, 5122: 32767, 5123: 65535 }[attribute.getComponentType()] ?? 1;
  return Float32Array.from(attribute.getArray(), (value) => value / most);
}

// Corners that share a place count as one, unless their faces meet at more than this (cosine) or have different colours.
const FLAT = 0.94;

/** Which corners must stay a hard edge or a border between colours. @param {Float32Array} at @param {Float32Array} looks @param {number} width */
function edges(at, looks, width) {
  const count = at.length / 3, protect = new Uint8Array(count);
  /** @type {Map<string, number>} */
  const first = new Map();
  const hard = new Set();
  for (let i = 0; i < count; i++) {
    const place = `${at[3 * i]},${at[3 * i + 1]},${at[3 * i + 2]}`;
    const other = first.get(place);
    if (other === undefined) { first.set(place, i); continue; }
    const [a, b] = [width * i, width * other];
    if (looks[a] * looks[b] + looks[a + 1] * looks[b + 1] + looks[a + 2] * looks[b + 2] < FLAT || looks[a + 13] !== looks[b + 13]) hard.add(place);
  }
  // 2 is meshopt_SimplifyVertex_Protect.
  for (let i = 0; i < count; i++) if (hard.has(`${at[3 * i]},${at[3 * i + 1]},${at[3 * i + 2]}`)) protect[i] = 2;
  return protect;
}

/** The triangles of a mesh that are enough: indices of the same corners. @param {Primitive} primitive @param {number} scale of its node, metres */
function enough(primitive, scale, { moves, light, normal, options }) {
  const at = fractions(primitive.getAttribute('POSITION')).map((value) => value * scale);
  const [facing, lit, lamp, more] = ['NORMAL', '_LIGHT', '_LAMP', '_MORE'].map((name) => fractions(primitive.getAttribute(name)));
  const count = at.length / 3, width = 14;
  const looks = new Float32Array(count * width);
  for (let i = 0; i < count; i++) {
    looks.set(facing.subarray(3 * i, 3 * i + 3), width * i);
    looks.set(lit.subarray(4 * i, 4 * i + 4), width * i + 3);
    looks.set(lamp.subarray(4 * i, 4 * i + 4), width * i + 7);
    // The last one is the row in the list of colours: no corner may take that of another colour.
    looks.set([more[4 * i + 2], more[4 * i + 3], 255 * more[4 * i]], width * i + 11);
  }
  // meshoptimizer adds up the squares of all differences as shares of the size of the mesh. With these weights each of them alone
  // may reach its limit.
  let [low, high] = [[Infinity, Infinity, Infinity], [-Infinity, -Infinity, -Infinity]];
  at.forEach((value, i) => { low[i % 3] = Math.min(low[i % 3], value); high[i % 3] = Math.max(high[i % 3], value); });
  const unit = moves / Math.max(...high.map((value, axis) => value - low[axis]));
  const weights = [...Array(3).fill(unit / normal), ...Array(3).fill(unit / light), unit / (4 * light), ...Array(4).fill(unit / (4 * light)), ...Array(2).fill(unit / (2 * light)), 5 * unit];
  const [kept] = MeshoptSimplifier.simplifyWithAttributes(new Uint32Array(primitive.getIndices().getArray()), at, 3, looks, width, weights, options.includes('Permissive') ? edges(at, looks, width) : null, 0, moves, options);
  return kept;
}

/** The same triangles in an order that the graphics card likes. @param {Uint32Array} indices @param {number} corners */
function ordered(indices, corners) {
  const again = indices.slice();
  // This numbers the corners anew too, which must stay as they are.
  const [renamed] = MeshoptEncoder.reorderMesh(again, true, false);
  const before = new Uint32Array(corners);
  renamed.forEach((now, old) => { if (now !== 0xffffffff) before[now] = old; });
  return again.map((corner) => before[corner]);
}

/** Longest lines first. @param {Primitive} lines @param {number} scale @returns {number[]} how many are longer than each of LONGER_THAN */
function byLength(lines, scale) {
  const at = fractions(lines.getAttribute('POSITION')), index = lines.getIndices();
  const ends = index.getArray(), count = ends.length / 2;
  const length = Float32Array.from({ length: count }, (_, i) => scale * Math.hypot(...[0, 1, 2].map((axis) => at[3 * ends[2 * i] + axis] - at[3 * ends[2 * i + 1] + axis])));
  const order = Uint32Array.from({ length: count }, (_, i) => i).sort((a, b) => length[b] - length[a] || a - b);
  index.setArray(new ends.constructor(2 * count).map((_, i) => ends[2 * order[i >> 1] + (i & 1)]));
  return LONGER_THAN.map((limit) => length.reduce((sum, value) => sum + (value > limit ? 1 : 0), 0));
}

for (const file of fs.readdirSync(from).filter((name) => name.endsWith('.json')).sort()) {
  const part = JSON.parse(fs.readFileSync(path.join(from, file), 'utf8'));
  const numbers = fs.readFileSync(path.join(from, part.numbers));
  const doc = new Document();
  const buffer = doc.createBuffer();
  doc.createExtension(KHRMeshQuantization).setRequired(true);
  const scene = doc.createScene(part.name);
  const materials = part.materials.map(({ name, colour, metallic, roughness, extras }) =>
    doc.createMaterial(name).setBaseColorFactor([...colour, 1]).setMetallicFactor(metallic).setRoughnessFactor(roughness).setExtras(extras));
  const accessor = ({ kind, width, start, count, normalized }) => {
    const bytes = numbers.subarray(start, start + count * width * kinds[kind].BYTES_PER_ELEMENT);
    const array = new kinds[kind](bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength));
    return doc.createAccessor().setBuffer(buffer).setType(width === 1 ? 'SCALAR' : `VEC${width}`).setArray(array).setNormalized(normalized);
  };
  const nodes = new Map();
  /** @type {[Primitive, number][]} */
  const drawn = [];
  for (const { name, parent, translation, rotation, scale, extras, mesh } of part.nodes) {
    const node = doc.createNode(name).setTranslation(translation).setRotation(rotation).setScale(scale).setExtras(extras);
    if (mesh) {
      const primitive = doc.createPrimitive().setMaterial(materials[mesh.material]);
      // Without triangles it is a grid (light.glb), of which the order counts: points are left as they are.
      if (mesh.indices) primitive.setIndices(accessor(mesh.indices)); else primitive.setMode(Primitive.Mode.POINTS);
      if (mesh.lines) primitive.setMode(Primitive.Mode.LINES);
      for (const [semantic, numbersOf] of Object.entries(mesh.attributes)) primitive.setAttribute(semantic, accessor(numbersOf));
      node.setMesh(doc.createMesh(name).addPrimitive(primitive));
      // The ground (light.glb) has no normals. It is small, and on its wide empty faces every crease in the light shows.
      if (mesh.attributes.NORMAL) drawn.push([primitive, scale[0]]);
      if (mesh.attributes.NORMAL && !mesh.lines) {
        primitive.getIndices().setArray(enough(primitive, scale[0], LEAN));
        compactPrimitive(primitive);
      }
    }
    nodes.set(name, node);
    if (parent) nodes.get(parent).addChild(node); else scene.addChild(node);
  }
  await doc.transform(reorder({ encoder: MeshoptEncoder, target: 'size' }));
  let [triangles, coarse] = [0, 0];
  for (const [primitive, scale] of drawn) {
    if (primitive.getMode() === Primitive.Mode.LINES) {
      primitive.setExtras({ longer: byLength(primitive, scale), than: LONGER_THAN });
      continue;
    }
    const index = primitive.getIndices(), all = index.getArray();
    triangles += all.length / 3;
    const few = all.length / 3 < WORTH_IT ? all : enough(primitive, scale, COARSE);
    if (few.length > 0.8 * all.length) { coarse += all.length / 3; continue; }
    coarse += few.length / 3;
    // One list for both: the page draws its first part or its second.
    const both = new all.constructor(all.length + few.length);
    both.set(all);
    both.set(ordered(new Uint32Array(few), primitive.getAttribute('POSITION').getCount()), all.length);
    index.setArray(both);
    primitive.setExtras({ whole: all.length });
  }
  doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
  const io = new NodeIO().registerExtensions([EXTMeshoptCompression, KHRMeshQuantization]).registerDependencies({ 'meshopt.encoder': MeshoptEncoder });
  // Beside it and then moved, so that a failed run never leaves a file that looks whole.
  const out = path.join(to, part.name + '.glb');
  fs.writeFileSync(out + '.part', await io.writeBinary(doc));
  fs.renameSync(out + '.part', out);
  const fewer = drawn.length ? ` -> ${triangles} triangles, ${coarse} from afar` : ' triangles';
  console.log(`${part.name}: ${part.triangles}${fewer}, ${(fs.statSync(out).size / 1e6).toFixed(2)} MB`);
}
