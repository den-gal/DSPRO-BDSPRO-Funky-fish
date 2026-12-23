// The shadows of the crane and of the gripper once they move (factory_io/camera/page/moving_shadows.js).
// Run by tests/test_factory_page.py, or: node --test tests/js/moving_shadows.test.mjs
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { load, withoutThree } from './with_three.mjs';

test('the page knows which part of a shadow picture crane and gripper cover', { skip: withoutThree }, async () => {
  const { THREE, reachOf } = await load('page/moving_shadows.js');
  // Straight above, 1 m over the floor, and 1 m of the floor in the picture.
  const eye = new THREE.PerspectiveCamera(2 * THREE.MathUtils.radToDeg(Math.atan(0.5)), 1, 0.1, 2);
  eye.position.set(0, 1, 0);
  eye.up.set(0, 0, -1);
  eye.lookAt(0, 0, 0);
  eye.updateMatrixWorld(true);
  const sees = new THREE.Matrix4().multiplyMatrices(eye.projectionMatrix, eye.matrixWorldInverse);
  const box = (/** @type {number[]} */ low, /** @type {number[]} */ high) => new THREE.Box3(new THREE.Vector3(...low), new THREE.Vector3(...high));
  const reach = new THREE.Vector4();
  const round = () => reach.toArray().map((value) => Math.round(1000 * value) / 1000 + 0);
  reachOf([box([0, 0, 0], [0.25, 0, 0.25])], sees, reach);
  assert.deepEqual(round(), [0.5, 0.25, 0.75, 0.5]);
  // What stands higher covers more of the floor behind it.
  reachOf([box([0, 0, 0], [0.25, 0.5, 0.25]), box([-0.5, 0, 0], [-0.4, 0, 0.1])], sees, reach);
  assert.deepEqual(round(), [0, 0, 1, 0.5]);
  reachOf([], sees, reach);
  assert.ok(reach.x > reach.z, 'nothing is covered');
});
