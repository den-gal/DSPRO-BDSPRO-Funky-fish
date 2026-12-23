// The shadows of a picture that stands still (factory_io/camera/page/still_shadows.js) and the curve of a phone (tone.js).
// Run by tests/test_factory_page.py, or: node --test tests/js/still_shadows.test.mjs
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { load, withoutThree } from './with_three.mjs';

const skip = withoutThree;

test('each drawing takes another part of the lamp, and any few of them are spread over all of it', { skip }, async () => {
  const { spread } = await load('page/still_shadows.js');
  const order = Array.from({ length: 64 }, (_, i) => spread(i, 64));
  assert.deepEqual([...order].sort((a, b) => a - b), Array.from({ length: 64 }, (_, i) => i));
  // One in each eighth of the lamp, whichever eight drawings follow each other.
  for (let from = 0; from < 64; from += 8) assert.equal(new Set(order.slice(from, from + 8).map((part) => part >> 3)).size, 8);
});

test('the parts of the lamp give the same light', { skip }, async () => {
  const { THREE, cutsOf } = await load('page/still_shadows.js');
  const lamp = { ends: [new THREE.Vector3(-1.8, 1.67, -0.8), new THREE.Vector3(3.9, 1.67, -0.5)], side: new THREE.Vector3(0, 0, 0.035) };
  const at = new THREE.Vector3(0.1, 0.1, 0);
  const shares = [0, 0.25, 0.5, 0.75, 1];
  const cuts = cutsOf(lamp, at, shares);
  assert.ok(Math.abs(cuts[0]) < 1e-9 && Math.abs(cuts[4] - 1) < 1e-9);
  // The light of short pieces of the lamp: both cosines are height over distance.
  const light = (from, to) => {
    let sum = 0;
    for (let i = 0; i < 2000; i++) {
      const way = lamp.ends[0].clone().lerp(lamp.ends[1], from + ((i + 0.5) / 2000) * (to - from)).sub(at);
      sum += (to - from) * way.y ** 2 / way.lengthSq() ** 2;
    }
    return sum;
  };
  const parts = shares.slice(1).map((_, i) => light(cuts[i], cuts[i + 1]));
  parts.forEach((part) => assert.ok(Math.abs(part / parts[0] - 1) < 1e-4, String(parts)));
});

test('the picture of the depth holds what the camera sees of the factory, no more', { skip }, async () => {
  const { THREE, seenOf } = await load('page/still_shadows.js');
  const box = new THREE.Box3(new THREE.Vector3(-0.5, 0, -0.4), new THREE.Vector3(0.5, 0.4, 0.4));
  const camera = (position, target, fov) => {
    const made = new THREE.PerspectiveCamera(fov, 1, 0.01, 50);
    made.position.set(...position);
    made.lookAt(...target);
    made.updateMatrixWorld(true);
    made.matrixWorldInverse.copy(made.matrixWorld).invert();
    return made;
  };
  const bounds = (corners) => new THREE.Box3().setFromPoints(corners);
  const same = (one, other) => one.min.distanceTo(other.min) < 1e-6 && one.max.distanceTo(other.max) < 1e-6;
  assert.ok(same(bounds(seenOf(box, camera([0, 2, 3], [0, 0.2, 0], 60))), box));
  // From close above: a small square of the board.
  const near = bounds(seenOf(box, camera([0.2, 1.4, 0.001], [0.2, 0, 0], 10)));
  assert.ok(near.min.x > 0 && near.max.x < 0.4 && near.min.y === 0 && near.max.y === 0.4, JSON.stringify(near));
  assert.deepEqual(seenOf(box, camera([0, 1, 3], [0, 1, 6], 40)), []);
  // From inside: its own place is a corner too.
  const inside = camera([0, 0.2, 0], [1, 0.2, 0], 40);
  assert.ok(seenOf(box, inside).some((corner) => corner.distanceTo(inside.position) < 1e-9));
});

test('a colour of the page is the light that the curve turns into it', { skip }, async () => {
  const { THREE, undeveloped } = await load('page/tone.js');
  const light = undeveloped(new THREE.Color(0, 0.2, 0.75));
  assert.ok(light.r < 1e-6 && light.g > 0.1 && light.g < 0.3 && light.b > light.g);
  // Up to the bend and above it, computed by hand: 1.4 times the light, then the curve.
  const curve = (x) => (x < 0.617 ? x * (1 - 0.38 * Math.exp(-x / 0.14)) : 1 - 0.383 * Math.exp(-(x - 0.617) / 1.1));
  assert.ok(Math.abs(curve(1.4 * light.g) - 0.2) < 1e-6 && Math.abs(curve(1.4 * light.b) - 0.75) < 1e-6);
});
