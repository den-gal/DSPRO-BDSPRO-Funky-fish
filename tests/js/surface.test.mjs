// What the page draws instead of the materials of the web parts (factory_io/camera/page/surface.js).
// Run by tests/test_factory_page.py, or: node --test tests/js/surface.test.mjs
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { load, withoutThree } from './with_three.mjs';

const skip = withoutThree;
const RED = ['ft_red', 0.33, 0.02, 0.01, 0, 0.17, 0, 0, 0, 0, 0.25, 0.5, 0.6, 1.5, 0, 0.02];
const PROFILE = ['aluminium_profile', 0.5, 0.5, 0.5, 1, 0.4, 0, 0, 0, 0.3, 0, 0, 0, 1, 1, 0];
/** @type {import('../../factory_io/camera/page/room_light.js').Room} */
const ROOM = {
  high: 1.7, half: 4, ceiling: 0.3, lamp: { ends: [[-1.8, 0.8], [3.9, 0.5]], wide: 0.07, radiance: 60, cuts: [0.2, 0.32, 0.44] },
  faces: [{ name: 'ground', corners: [[-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0]], colour: [1, 0.5, 0.5], radiance: 0.4 }], movers: ['crane', 'gripper'],
};

/** A material as the loader makes it from a web part. */
const exported = (THREE, name, extras) => Object.assign(new THREE.MeshStandardMaterial({ name }), { userData: extras });

test('every mesh of a part gets its surface, and a shared material stays shared', { skip }, async () => {
  const { THREE, Surfaces } = await load('page/surface.js');
  const surfaces = new Surfaces({});
  const plain = exported(THREE, 'plain', { colours: [RED, PROFILE], moves: false });
  const other = new THREE.MeshBasicMaterial();
  const root = new THREE.Group();
  const [first, second, third] = [plain, plain, other].map((material) => new THREE.Mesh(new THREE.BufferGeometry(), material));
  root.add(first, second, third);
  surfaces.cover(root);
  // Not assert.equal: it would print two whole materials.
  assert.ok(first.material !== plain && first.material === second.material);
  assert.ok(third.material === other);
  // A part that comes later may ask for the same surface again.
  assert.ok(surfaces.of(plain) === first.material);
});

test('the list of colours reaches the shader with all it says', { skip }, async () => {
  const { THREE, Surfaces } = await load('page/surface.js');
  const { image } = new Surfaces({}).of(exported(THREE, 'plain', { colours: [RED, PROFILE] })).uniforms.colours.value;
  assert.deepEqual([image.width, image.height], [2, 4]);
  const read = (x, y) => [...image.data.slice(4 * (y * 2 + x), 4 * (y * 2 + x) + 4)].map((v) => Math.round(v * 1000) / 1000);
  assert.deepEqual(read(0, 0), [0.33, 0.02, 0.01, 0.17]);
  assert.deepEqual(read(1, 1), [0, 0, 0, 1]);
  assert.deepEqual(read(0, 2), [0, 0.25, 0.5, 0.6]);
  assert.deepEqual(read(1, 2), [0.3, 0, 0, 0]);
  assert.deepEqual([read(0, 3), read(1, 3)], [[1.5, 0, 0.02, 0], [1, 1, 0, 0]]);
});

test('a part file from before a value was added gives a plain surface, not a black one', { skip }, async () => {
  const { THREE, Surfaces } = await load('page/surface.js');
  const { data } = new Surfaces({}).of(exported(THREE, 'plain', { colours: [RED.slice(0, 9)] })).uniforms.colours.value.image;
  assert.deepEqual([...data.slice(8, 15)], [0, 0, 0, 0, 1, 0, 0]);
});

test('the lamp "online" and what glows in its light go off and on, and nothing else does', { skip }, async () => {
  const { THREE, Surfaces } = await load('page/surface.js');
  const surfaces = new Surfaces({});
  const dome = ['lamp_online_dome', 0.4, 0.02, 0.01, 0, 0.2, 0.5, 0.25, 0.125];
  const green = ['lamp_green_mid', 0.2, 0.7, 0.3, 0, 0.2, 0.125, 0.5, 0.25];
  const { data } = surfaces.of(exported(THREE, 'plain', { colours: [dome, green] })).uniforms.colours.value.image;
  const light = () => [0, 1].map((i) => [...data.slice(4 * (2 + i), 4 * (2 + i) + 3)]);
  surfaces.setOnline(false);
  assert.deepEqual([light(), surfaces.glow.visible], [[[0, 0, 0], [0.125, 0.5, 0.25]], false]);
  surfaces.setOnline(true);
  assert.deepEqual([light(), surfaces.glow.visible], [[[0.5, 0.25, 0.125], [0.125, 0.5, 0.25]], true]);
});

test('the glow of the bulb lies over its cap, and the order of the walls of the cap does not matter', { skip }, async () => {
  const { THREE, Surfaces } = await load('page/surface.js');
  const surfaces = new Surfaces({});
  // The bulb lies from front to back in the middle of the cap.
  const cap = new THREE.Mesh(new THREE.BoxGeometry(0.015, 0.012, 0.016), exported(THREE, 'glass_lamp_online', { colours: [RED], tint: [0.1, 0, 0] }));
  cap.position.set(1, 2, 3);
  surfaces.cover(cap);
  surfaces.findBulb(cap);
  const [glow, ...more] = cap.children;
  assert.deepEqual([more.length, glow.geometry === cap.geometry, glow.material], [0, true, surfaces.glow]);
  // Of two walls the brighter value counts, and none hides another. Drawn as a part of the glass, a wall that came later dimmed the glow.
  assert.deepEqual([glow.material.blendEquation, glow.material.depthWrite], [THREE.MaxEquation, false]);
  const [front, back] = surfaces.glow.uniforms.bulb.value;
  assert.ok(Math.abs(front.x - 1) < 1e-9 && Math.abs(front.y - 2) < 1e-9 && Math.abs(front.z + back.z - 6) < 1e-9);
  assert.ok(back.z - front.z > 0.01 && back.z - front.z < 0.016);
});

test('glass tints what is behind it twice, once for each of its walls', { skip }, async () => {
  const { THREE, Surfaces } = await load('page/surface.js');
  const tint = [0.38, 0.017, 0.01];
  const glass = new Surfaces({}).of(exported(THREE, 'glass_lamp_red', { colours: [RED], tint }));
  assert.equal(glass.blending, THREE.CustomBlending);
  assert.equal(glass.blendSrc, THREE.OneFactor);
  assert.equal(glass.blendDst, THREE.ConstantColorFactor);
  glass.blendColor.toArray().forEach((value, k) => assert.ok(Math.abs(value - tint[k] ** 2) < 1e-9));
  assert.equal(glass.transparent, true);
  // Both sides of a transparent thing would be drawn in two passes.
  assert.equal(glass.side, THREE.FrontSide);
});

test('a hose that the page draws keeps the colour of the exported one', { skip }, async () => {
  const { THREE, takeColour } = await load('page/surface.js');
  const from = new THREE.BufferGeometry();
  from.setAttribute('_more', new THREE.BufferAttribute(new Uint8Array([7, 82, 204, 0, 7, 82, 204, 0]), 4, true));
  const drawn = new THREE.BufferGeometry();
  drawn.setAttribute('position', new THREE.BufferAttribute(new Float32Array(9), 3));
  takeColour(drawn, from);
  // Crane and gripper take no light from it: 255 stands for all of it.
  assert.deepEqual([...drawn.getAttribute('_more').array], [7, 82, 204, 255, 7, 82, 204, 255, 7, 82, 204, 255]);
});

test('the lamp hangs on the ceiling, and its sections fill it', { skip }, async () => {
  const { stripLamp } = await load('page/room_light.js');
  const { ends, side, sections } = stripLamp(ROOM);
  // light.json has Z up and Y to the back, the page Y up and Z to the front.
  assert.deepEqual(ends.map((end) => end.toArray()), [[-1.8, 1.7, -0.8], [3.9, 1.7, -0.5]]);
  const along = ends[1].clone().sub(ends[0]);
  assert.ok(Math.abs(side.dot(along)) < 1e-9 && Math.abs(side.length() - 0.035) < 1e-9);
  assert.equal(sections.length, 4);
  assert.ok(Math.abs(sections.reduce((sum, { half }) => sum + 2 * half, 0) - along.length()) < 1e-9);
  sections.slice(1).forEach(({ at, half }, i) => assert.ok(Math.abs(at.distanceTo(sections[i].at) - half - sections[i].half) < 1e-9));
});

test('the picture of the room for mirrors holds all but the lamp', { skip }, async () => {
  const { glowing } = await load('page/room_light.js');
  const shape = glowing(ROOM);
  const [light, at] = [shape.getAttribute('color'), shape.getAttribute('position')];
  assert.equal(light.count, 8);
  const seen = [0, 4].map((i) => [light.getX(i), light.getY(i), light.getZ(i)].map((v) => Math.round(v * 1000) / 1000));
  assert.deepEqual(seen, [[0.3, 0.3, 0.3], [0.4, 0.2, 0.2]]);
  // Seen from the middle of the factory, 10 cm above the ground.
  assert.ok(Math.abs(at.getY(0) - 1.6) < 1e-6 && Math.abs(at.getY(4) + 0.1) < 1e-6);
});

test('the unevenness of the surfaces is the same on every page, repeats without a seam, and has bumps of every size, the grain only fine ones', { skip }, async () => {
  const { Surfaces } = await load('page/surface.js');
  const { image } = new Surfaces({}).shared.grain.value;
  const { data, width: size } = image;
  assert.deepEqual(data, new Surfaces({}).shared.grain.value.image.data);
  const at = (/** @type {number} */ x, /** @type {number} */ y, /** @type {number} */ z, field = 0) => data[4 * ((z % size) * size * size + (y % size) * size + (x % size)) + field];
  /** The mean step between two places so many cells apart, over the whole block. */
  const step = (/** @type {number} */ far, from = 0, field = 0) => {
    let sum = 0;
    for (let z = 0; z < size; z += 3) for (let y = 0; y < size; y += 3) for (let x = from; x < (from ? from + 1 : size); x++) sum += (at(x, y, z, field) - at(x + far, y, z, field)) ** 2;
    return Math.sqrt(sum / (Math.ceil(size / 3) ** 2 * (from ? 1 : size)));
  };
  const near = step(1);
  // From the last cell to the first one it is no further than between two others.
  assert.ok(Math.abs(step(1, size - 1) / near - 1) < 0.15, String(step(1, size - 1) / near));
  // Over each doubling of the distance something new is added, so no size is missing.
  const steps = [2, 4, 8, 16].map((far) => step(far));
  steps.reduce((last, now) => { assert.ok(now > 1.05 * last, String(steps)); return now; }, near);
  // Grain and brushing have none of the large ones, which would look like clouds.
  const fine = [4, 8, 16].map((far) => step(far, 0, 3));
  assert.ok(Math.max(...fine) < 1.03 * Math.min(...fine), String(fine));
});

test('the shader gets every small lamp, and lamps without light for the rest of its list', { skip }, async () => {
  const { BEAMS, smallLamps } = await load('page/room_light.js');
  const lamp = [0.36, 0.09, 0.13, -1.2e-5, 0, 0];
  const { beamAt, beamWay, beamRadiance } = smallLamps({ ...ROOM, beams: { radiance: [400, 450, 500], lamps: [lamp] } });
  assert.deepEqual([...beamAt.value[0].toArray(), ...beamWay.value[0].toArray()], lamp);
  assert.deepEqual(beamRadiance.value.toArray(), [400, 450, 500]);
  assert.ok(beamAt.value.length === BEAMS && beamWay.value.slice(1).every((way) => way.length() === 0));
  assert.throws(() => smallLamps({ ...ROOM, beams: { radiance: [1, 1, 1], lamps: Array(BEAMS + 1).fill(lamp) } }));
  // A bake from before 2026-12-23 has none.
  assert.equal(smallLamps(ROOM).beamRadiance.value.length(), 0);
});
