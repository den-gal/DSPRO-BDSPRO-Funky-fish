// node check.mjs WEB_DIR NODES.json : does every web part load as the page loads it, is each node that the page or a timeline
// addresses where it was in the part of build.py, and is light.glb whole? NODES.json: { part: { node: [parent, 16 numbers of its place] } }
import fs from 'node:fs';
import path from 'node:path';
import * as THREE from 'three';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const [folder, nodesFile] = process.argv.slice(2);
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
/** The loader leaves dots out of the names. @param {string} name */
const loaded = (name) => THREE.PropertyBinding.sanitizeNodeName(name);
/** @param {string} part */
const open = async (part) => {
  const file = fs.readFileSync(path.join(folder, part + '.glb'));
  return (await loader.parseAsync(file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength), '')).scene;
};
let [bad, triangles, meshes, lines] = [0, 0, 0, 0];
for (const [part, nodes] of Object.entries(JSON.parse(fs.readFileSync(nodesFile, 'utf8')))) {
  const scene = await open(part);
  scene.updateMatrixWorld(true);
  for (const [name, [parent, place]] of Object.entries(nodes)) {
    const node = scene.getObjectByName(loaded(name));
    const off = node ? Math.max(...node.matrixWorld.elements.map((value, i) => Math.abs(value - place[i]))) : Infinity;
    if (off < 1e-5 && (parent === null || node?.parent?.name === loaded(parent))) continue;
    console.log(`${part}: ${name} ${node ? `is ${off} off, below ${node.parent?.name}` : 'is missing'}`);
    bad++;
  }
  scene.traverse((node) => {
    if (node instanceof THREE.Mesh) [meshes, triangles] = [meshes + 1, triangles + (node.geometry.userData.whole ?? node.geometry.index.count) / 3];
    else if (node instanceof THREE.LineSegments) lines += node.geometry.index.count / 2;
    else return;
    if (!node.material.userData.colours || !node.geometry.getAttribute('_light')) { console.log(`${part}: ${node.name} has no light`); bad++; }
  });
}
// What room_light.js takes from it.
const light = await open('light');
const { room, floor, near, probes } = Object.fromEntries(['room', 'floor', 'near', 'probes'].map((name) => [name, light.getObjectByName(name)]));
/** @param {any} node @param {number} sides how many times its grid lies in it */
const isFull = (node, sides) => node?.geometry?.getAttribute('_cell')?.count === sides * node?.userData.size?.reduce((all, n) => all * n, 1);
for (const [what, good] of Object.entries({
  'the room': room?.userData.lamp?.ends.length === 2,
  'the ground with its light': !!floor?.geometry?.getAttribute('_light'),
  'the grid of neighbours': isFull(near, 1),
  'the probes': isFull(probes, 6),
  // BEAMS in room_light.js: the page refuses more.
  'at most 16 small lamps': (room?.userData.beams?.lamps.length ?? 99) <= 16,
})) if (!good) { console.log(`light: not found: ${what}`); bad++; }
console.log(`${meshes} meshes, ${triangles} triangles, ${lines} lines, ${bad ? bad + ' faults' : 'every node in its place'}`);
process.exit(bad ? 1 : 0);
