// @ts-check
// The light that Blender traced for the page (docs/factory_model/light.md), as textures for the shader in surface.js:
// what the room looks like in a mirror, what is near each place in the factory, and how much light a moving thing gets.
import * as THREE from 'three';
import { RectAreaLightTexturesLib } from 'three/addons/lights/RectAreaLightTexturesLib.js';

/** @import { GLTF } from 'three/addons/loaders/GLTFLoader.js' */
/** @typedef {[number, number, number]} Three */
/** What glows in the room (light.json): the ceiling, a square from -half to half; the strip lamp on it; and other faces.
 * @typedef {{ high: number, half: number, ceiling: number, lamp: { ends: [number, number][], wide: number, radiance: number, cuts: Three },
 *   faces: { corners: Three[], colour: Three, radiance: number, name: string }[], movers: string[],
 *   beams?: { radiance: Three, lamps: number[][] } }} Room */

// Room in the shader for the small lamps of the light barriers.
export const BEAMS = 16;
// The mirror picture of the room is taken here, in the middle of the factory.
export const MIRROR_AT = new THREE.Vector3(0, 0.1, 0);
const MIRROR_PX = 256;
// The first level of the picture is for the smoothest surface, each next one for a rougher one by this factor.
export const SMOOTHEST = 0.08;
export const ROUGHER = 1.52;

const PREFILTER_VERTEX = `
varying vec2 vAt;
void main() { vAt = position.xy; gl_Position = vec4(position.xy, 0.0, 1.0); }`;
// The mean of the room over the lobe of the surface (GGX, seen along the normal), from a picture of the room with mipmaps:
// a direction that stands for a wide part of the lobe reads a blurred level, so few directions give no noise.
const PREFILTER_FRAGMENT = `
uniform samplerCube room;
uniform mat3 side;
uniform float rough;
varying vec2 vAt;
const int COUNT = 96;
float reversed(uint bits) {
  bits = (bits << 16u) | (bits >> 16u);
  bits = ((bits & 0x55555555u) << 1u) | ((bits & 0xAAAAAAAAu) >> 1u);
  bits = ((bits & 0x33333333u) << 2u) | ((bits & 0xCCCCCCCCu) >> 2u);
  bits = ((bits & 0x0F0F0F0Fu) << 4u) | ((bits & 0xF0F0F0F0u) >> 4u);
  bits = ((bits & 0x00FF00FFu) << 8u) | ((bits & 0xFF00FF00u) >> 8u);
  return float(bits) * 2.3283064365386963e-10;
}
void main() {
  vec3 n = normalize(side * vec3(vAt, 1.0));
  vec3 across = normalize(cross(abs(n.y) < 0.99 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0), n));
  vec3 up = cross(n, across);
  float a = rough * rough;
  vec3 sum = vec3(0.0);
  float all = 0.0;
  for (int i = 0; i < COUNT; i++) {
    float u = (float(i) + 0.5) / float(COUNT);
    float turn = 6.2831853 * reversed(uint(i));
    float c = sqrt((1.0 - u) / (1.0 + (a * a - 1.0) * u));
    float s = sqrt(1.0 - c * c);
    vec3 h = across * s * cos(turn) + up * s * sin(turn) + n * c;
    vec3 l = 2.0 * dot(n, h) * h - n;
    float share = dot(n, l);
    if (share <= 0.0) continue;
    float d = c * c * (a * a - 1.0) + 1.0;
    float density = a * a / (12.5663706 * d * d);
    float solid = 1.0 / (float(COUNT) * density + 1e-6);
    float texel = 12.5663706 / (6.0 * 512.0 * 512.0);
    sum += textureLod(room, l, max(0.0, 0.5 * log2(solid / texel) + 0.5)).rgb * share;
    all += share;
  }
  gl_FragColor = vec4(sum / all, 1.0);
}`;
// Which way each side of a cube map looks: its right, its down and its middle, as the columns of a matrix.
const SIDES = [
  [0, 0, -1, 0, -1, 0, 1, 0, 0], [0, 0, 1, 0, -1, 0, -1, 0, 0], [1, 0, 0, 0, 0, 1, 0, 1, 0],
  [1, 0, 0, 0, 0, -1, 0, -1, 0], [1, 0, 0, 0, -1, 0, 0, 0, 1], [-1, 0, 0, 0, -1, 0, 0, 0, -1],
];

/** What glows softly, seen from the middle of the factory: all but the lamp, which each pixel works out for itself (surface.js).
 * @param {Room} room */
export function glowing({ high, half, ceiling, faces }) {
  /** @type {number[]} */
  const points = [];
  /** @type {number[]} */
  const colours = [];
  /** @type {number[]} */
  const index = [];
  /** @type {Three[]} */
  const above = [[-half, -half, high], [-half, half, high], [half, half, high], [half, -half, high]];
  for (const { corners, colour, radiance } of [{ corners: above, colour: [1, 1, 1], radiance: ceiling }, ...faces]) {
    const first = points.length / 3;
    for (const [x, y, z] of corners) {
      // light.json has Z up, the page Y.
      points.push(x - MIRROR_AT.x, z - MIRROR_AT.y, -y - MIRROR_AT.z);
      colours.push(...colour.map((share) => share * radiance));
    }
    index.push(first, first + 1, first + 2, first, first + 2, first + 3);
  }
  return new THREE.BufferGeometry().setIndex(index)
    .setAttribute('position', new THREE.Float32BufferAttribute(points, 3))
    .setAttribute('color', new THREE.Float32BufferAttribute(colours, 3));
}

/** The strip lamp as the shader wants it, and its sections for the moving shadows. @param {Room} room */
export function stripLamp({ high, lamp }) {
  const [one, other] = lamp.ends.map(([x, y]) => new THREE.Vector3(x, high, -y));
  const along = other.clone().sub(one).normalize();
  const places = [0, ...lamp.cuts, 1];
  return {
    ends: [one, other],
    side: new THREE.Vector3(-along.z, 0, along.x).multiplyScalar(lamp.wide / 2),
    sections: places.slice(1).map((to, i) => ({
      at: one.clone().lerp(other, (places[i] + to) / 2), along, half: ((to - places[i]) * one.distanceTo(other)) / 2,
    })),
  };
}

/** The small lamps of the light barriers for the shader: where each stands, and the way it looks times its area. Places in the list
 * that no lamp needs give no light. @param {Room} room */
export function smallLamps({ beams }) {
  const lamps = beams?.lamps ?? [];
  if (lamps.length > BEAMS) throw new Error(`${lamps.length} small lamps, the shader has room for ${BEAMS}`);
  const all = Array.from({ length: BEAMS }, (_, i) => lamps[i] ?? [0, -9, 0, 0, 0, 0]);
  return {
    beamAt: { value: all.map(([x, y, z]) => new THREE.Vector3(x, y, z)) },
    beamWay: { value: all.map(([, , , x, y, z]) => new THREE.Vector3(x, y, z)) },
    beamRadiance: { value: new THREE.Vector3(...(beams?.radiance ?? [0, 0, 0])) },
  };
}

/** The room as a cube map whose levels are what ever rougher surfaces show of it.
 * @param {THREE.WebGLRenderer} renderer @param {Room} room */
function roomMirror(renderer, room) {
  const scene = new THREE.Scene();
  const light = new THREE.Mesh(glowing(room), new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide }));
  scene.add(light);
  const sharp = new THREE.WebGLCubeRenderTarget(512, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
  const toneMapping = renderer.toneMapping;
  renderer.toneMapping = THREE.NoToneMapping;
  new THREE.CubeCamera(0.05, 20, sharp).update(renderer, scene);

  const target = new THREE.WebGLCubeRenderTarget(MIRROR_PX, { type: THREE.HalfFloatType, generateMipmaps: false, minFilter: THREE.LinearMipmapLinearFilter, depthBuffer: false });
  const levels = Math.log2(MIRROR_PX) + 1;
  // Only their number counts: three.js then makes room for each level, to be drawn one by one.
  target.texture.mipmaps = Array.from({ length: levels }, (_, level) => /** @type {any} */ ({ width: MIRROR_PX >> level, height: MIRROR_PX >> level }));
  const material = new THREE.ShaderMaterial({
    vertexShader: PREFILTER_VERTEX, fragmentShader: PREFILTER_FRAGMENT, depthTest: false, depthWrite: false,
    uniforms: { room: { value: sharp.texture }, side: { value: new THREE.Matrix3() }, rough: { value: 0 } },
  });
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), material);
  quad.frustumCulled = false;
  const camera = new THREE.Camera();
  for (let level = 0; level < levels; level++) {
    material.uniforms.rough.value = Math.min(1, SMOOTHEST * ROUGHER ** level);
    // three.js would draw into a smaller level as if it had the size of the first.
    target.viewport.set(0, 0, MIRROR_PX >> level, MIRROR_PX >> level);
    SIDES.forEach((side, i) => {
      material.uniforms.side.value.fromArray(side);
      renderer.setRenderTarget(target, i, level);
      renderer.render(quad, camera);
    });
  }
  renderer.setRenderTarget(null);
  renderer.toneMapping = toneMapping;
  sharp.dispose();
  material.dispose();
  light.geometry.dispose();
  light.material.dispose();
  return target.texture;
}

/** The four bytes of each cell of a grid. @param {THREE.Object3D} node */
function cellsOf(node) {
  /** @type {any} */
  let cells = null;
  node.traverse((child) => { if (child instanceof THREE.Points) cells = child.geometry.getAttribute('_cell').array; });
  if (!cells) throw new Error('light.glb has no ' + node.name);
  return new Uint8Array(cells);
}

/** @param {Uint8Array<ArrayBuffer>} cells @param {[number, number, number]} size @param {THREE.PixelFormat} format */
function grid(cells, [x, y, z], format = THREE.RGBAFormat) {
  const texture = new THREE.Data3DTexture(cells, x, y, z);
  texture.format = format;
  texture.unpackAlignment = 1;
  texture.minFilter = texture.magFilter = THREE.LinearFilter;
  texture.needsUpdate = true;
  return texture;
}

/** All that the shader wants to know about the room. @param {THREE.WebGLRenderer} renderer @param {GLTF} gltf light.glb */
export function lightOf(renderer, gltf) {
  /** @param {string} name */
  const node = (name) => {
    const found = gltf.scene.getObjectByName(name);
    if (!found) throw new Error('light.glb has no ' + name);
    return found;
  };
  const near = node('near');
  const probes = node('probes');
  const { size, cell, low, farthest } = near.userData;
  const [px, py, pz] = probes.userData.size;
  const room = /** @type {Room} */ (/** @type {any} */ (node('room').userData));
  const cells = cellsOf(near);
  const lamp = stripLamp(room);
  return {
    floor: node('floor'),
    /** The parts of the lamp that throw the shadows of these nodes, once they move. */
    sections: lamp.sections,
    movers: room.movers,
    uniforms: {
      room: { value: roomMirror(renderer, room) },
      roomLow: { value: new THREE.Vector3(-room.half, 0, -room.half) },
      roomHigh: { value: new THREE.Vector3(room.half, room.high, room.half) },
      lampEnds: { value: lamp.ends },
      lampSide: { value: lamp.side },
      lampRadiance: { value: room.lamp.radiance },
      lampCuts: { value: new THREE.Vector3(...room.lamp.cuts) },
      ...smallLamps(room),
      // How the lobe of GGX is bent for each roughness and angle, measured by Heitz et al. (2016).
      lobes: { value: RectAreaLightTexturesLib.init().LTC_HALF_1 },
      nearLight: { value: grid(cells, size) },
      // By itself: a mirror ray reads it at each step and the light only once.
      nearFree: { value: grid(cells.filter((_, i) => i % 4 === 3), size, THREE.RedFormat) },
      nearLow: { value: new THREE.Vector3(...low) },
      nearSize: { value: new THREE.Vector3(...size).multiplyScalar(cell) },
      nearCell: { value: cell },
      nearFarthest: { value: farthest },
      // Six grids on top of each other, one for each side of a small cube.
      probes: { value: grid(cellsOf(probes), [px, 6 * py, pz]) },
      probesLow: { value: new THREE.Vector3(...probes.userData.low) },
      probesSize: { value: new THREE.Vector3(px, py, pz) },
      probesStep: { value: probes.userData.step },
    },
  };
}
