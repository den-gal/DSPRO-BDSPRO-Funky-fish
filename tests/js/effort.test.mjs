// What the page leaves out while something moves (factory_io/camera/page/effort.js, coarse.js).
// Run by tests/test_factory_page.py, or: node --test tests/js/effort.test.mjs
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { Saving, WHOLE } from '../../factory_io/camera/page/effort.js';
import { load, withoutThree } from './with_three.mjs';

const frames = (saving, count, ms) => { for (let i = 0; i < count; i++) saving.judge(ms); };

test('a picture that stands still is whole, whatever the computer', () => {
  const saving = new Saving();
  frames(saving, 100, 200);
  assert.equal(saving.effort(false), WHOLE);
  assert.ok(saving.effort(true).size < 1);
});

test('one frame that takes long is no reason to leave anything out', () => {
  const saving = new Saving();
  const first = saving.effort(true);
  for (let i = 0; i < 20; i++) { frames(saving, 3, 200); frames(saving, 1, 20); }
  assert.equal(saving.effort(true), first);
  assert.ok(first.size === 1 && first.neighbours);
});

test('the page takes back what it left out when the computer has time again, and does not swing between two pictures', () => {
  const saving = new Saving();
  frames(saving, 8, 60);
  const less = saving.effort(true);
  assert.ok(less.size < 1);
  // Fast enough now, but not for the picture before.
  frames(saving, 1000, 45);
  assert.equal(saving.effort(true), less);
  frames(saving, 1000, 20);
  assert.equal(saving.effort(true).size, 1);
});

test('full leaves nothing out, fast leaves much out at once', () => {
  const saving = new Saving();
  saving.choose('full');
  frames(saving, 100, 500);
  assert.equal(saving.effort(true), WHOLE);
  saving.choose('fast');
  assert.ok(saving.effort(true).size < 1 && !saving.effort(false).neighbours);
});

test('a thing has its coarse triangles and only its long lines from afar, and all of them from near', { skip: withoutThree }, async () => {
  const { THREE, Detail } = await load('page/coarse.js');
  const geometry = new THREE.BoxGeometry(0.2, 0.2, 0.2);
  geometry.userData = { whole: 30 };
  const lines = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(-0.1, 0, 0), new THREE.Vector3(0.1, 0, 0)]);
  lines.userData = { longer: [90, 50, 10], than: [0.001, 0.002, 0.02] };
  const root = new THREE.Group().add(new THREE.Mesh(geometry), new THREE.LineSegments(lines));
  root.position.x = 5;
  root.updateMatrixWorld(true);
  const detail = new Detail();
  detail.follow(root);
  const eye = new THREE.PerspectiveCamera(35);
  const from = (/** @type {number} */ distance) => {
    eye.position.set(5, 0, distance);
    eye.updateMatrixWorld(true);
    detail.showFrom(eye, 1000);
    return [geometry.drawRange.start, geometry.drawRange.count, lines.drawRange.count];
  };
  // A pixel at one metre is 0.63 mm wide: the near side of the box counts for the triangles, the line itself for the lines.
  assert.deepEqual(from(0.3), [0, 30, Infinity]);
  assert.deepEqual(from(1.4), [30, Infinity, 100]);
  detail.showAll();
  assert.deepEqual([geometry.drawRange.start, geometry.drawRange.count, lines.drawRange.count], [0, 30, Infinity]);
});
