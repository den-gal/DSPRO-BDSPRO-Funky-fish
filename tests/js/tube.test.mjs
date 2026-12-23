// The tube of a moving hose: the right curve, the right shape, and nothing made anew when it moves.
// Run by tests/test_factory_page.py, or: node --test tests/js/tube.test.mjs
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { pathToFileURL } from 'node:url';
import { SIDES, Tube } from '../../factory_io/camera/page/tube.js';

const RADIUS = 0.002;
const point = (x, y, z) => ({ x, y, z });
// Metres. Short and long spans in one hose, as where a hose leaves its clip and hangs over to the crane.
const REST = [point(0, 0, 0), point(0, 0.02, 0), point(0.01, 0.05, 0), point(0.16, 0.12, 0.04), point(0.2, 0.06, 0.05), point(0.2, 0.03, 0.05)];
const MOVED = REST.map(({ x, y, z }, i) => point(x + (i > 2 ? 0.07 : 0), y, z - (i > 2 ? 0.03 : 0)));

const ringsOf = (tube) => tube.positions.length / 3 / SIDES;
const vertex = (array, i) => [array[3 * i], array[3 * i + 1], array[3 * i + 2]];
const distance = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
function centre(tube, ring) {
  const sum = [0, 0, 0];
  for (let side = 0; side < SIDES; side++) vertex(tube.positions, ring * SIDES + side).forEach((v, k) => { sum[k] += v / SIDES; });
  return sum;
}
const centres = (tube) => Array.from({ length: ringsOf(tube) }, (_, ring) => centre(tube, ring));
function toLine(p, line) {
  let best = Infinity;
  for (let i = 1; i < line.length; i++) {
    const [a, b] = [line[i - 1], line[i]];
    const along = b.map((v, k) => v - a[k]);
    const length2 = along.reduce((sum, v) => sum + v * v, 0) || 1;
    const u = Math.min(1, Math.max(0, along.reduce((sum, v, k) => sum + v * (p[k] - a[k]), 0) / length2));
    best = Math.min(best, distance(p, a.map((v, k) => v + u * along[k])));
  }
  return best;
}
function tubeAt(points) {
  const tube = new Tube(points.length, RADIUS);
  tube.follow(points);
  return tube;
}

test('the tube goes from the first point to the last and through all between', () => {
  const tube = tubeAt(REST);
  const line = centres(tube);
  const array = ({ x, y, z }) => [x, y, z];
  assert.ok(distance(line[0], array(REST[0])) < 1e-6);
  assert.ok(distance(line.at(-1), array(REST.at(-1))) < 1e-6);
  for (const p of REST) assert.ok(toLine(array(p), line) < 1e-4);
});

test('it is as thick as the hose, and its normals point outwards', () => {
  const tube = tubeAt(REST);
  centres(tube).forEach((middle, ring) => {
    for (let side = 0; side < SIDES; side++) {
      const at = vertex(tube.positions, ring * SIDES + side);
      const normal = vertex(tube.normals, ring * SIDES + side);
      assert.ok(Math.abs(distance(at, middle) - RADIUS) < 1e-6);
      assert.ok(distance(at, middle.map((v, k) => v + RADIUS * normal[k])) < 1e-6);
    }
  });
});

test('its faces look outwards', () => {
  const tube = tubeAt(REST);
  for (let i = 0; i < tube.index.length; i += 3) {
    const [a, b, c] = [0, 1, 2].map((k) => vertex(tube.positions, tube.index[i + k]));
    const [u, v] = [b.map((x, k) => x - a[k]), c.map((x, k) => x - a[k])];
    const face = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
    const normal = vertex(tube.normals, tube.index[i]);
    assert.ok(face.reduce((sum, x, k) => sum + x * normal[k], 0) > 0);
  }
});

test('long spans get more rings than short ones, so no bend shows corners', () => {
  const line = centres(tubeAt(REST));
  const steps = line.slice(1).map((p, i) => distance(p, line[i]));
  assert.ok(Math.max(...steps) < 1.1 * Math.min(...steps));
});

test('it does not twist from ring to ring', () => {
  const tube = tubeAt(REST);
  for (let ring = 1; ring < ringsOf(tube); ring++) {
    const [a, b] = [vertex(tube.normals, (ring - 1) * SIDES), vertex(tube.normals, ring * SIDES)];
    assert.ok(a.reduce((sum, v, k) => sum + v * b[k], 0) > 0.95);
  }
});

test('its triangles show their front to the outside: the page does not draw backs', () => {
  const tube = tubeAt(REST);
  for (let i = 0; i < tube.index.length; i += 3) {
    const [a, b, c] = [0, 1, 2].map((k) => vertex(tube.positions, tube.index[i + k]));
    const [u, v] = [b.map((x, k) => x - a[k]), c.map((x, k) => x - a[k])];
    const front = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
    assert.ok(vertex(tube.normals, tube.index[i]).reduce((sum, n, k) => sum + n * front[k], 0) > 0);
  }
});

test('a hose that moved is the hose that was built there, in the same memory', () => {
  const tube = tubeAt(REST);
  const { positions, normals, index } = tube;
  tube.follow(MOVED);
  assert.deepEqual(tube.positions, tubeAt(MOVED).positions);
  assert.deepEqual(tube.normals, tubeAt(MOVED).normals);
  assert.ok(tube.positions === positions && tube.normals === normals && tube.index === index);
  assert.notDeepEqual(tube.positions, tubeAt(REST).positions);
});

test('its sphere holds every vertex, so it is drawn wherever it can be seen', () => {
  const tube = tubeAt(REST);
  tube.follow(MOVED);
  const { x, y, z, radius } = tube.sphere;
  for (let i = 0; i < tube.positions.length / 3; i++) assert.ok(distance(vertex(tube.positions, i), [x, y, z]) <= radius + 1e-9);
  assert.ok(radius < 0.3);
});

test('straight up, straight along and points that lie on each other give a tube too', () => {
  for (const points of [
    [point(0, 0, 0), point(0, 0.1, 0)],
    [point(0, 0, 0), point(0, 0, 0.1), point(0, 0, 0.2)],
    [point(0, 0, 0), point(0.05, 0, 0), point(0.05, 0, 0), point(0.1, 0.02, 0)],
  ]) {
    const tube = tubeAt(points);
    assert.ok(tube.positions.every(Number.isFinite) && tube.normals.every(Number.isFinite));
    centres(tube).forEach((middle, ring) => assert.ok(Math.abs(distance(vertex(tube.positions, ring * SIDES), middle) - RADIUS) < 1e-6));
  }
});

// The meshes in the part files are drawn along the curve of three.js, so the hose would jump when it starts to move.
test('it is the curve of three.js', { skip: !process.env.THREE_JS_DIR && 'needs THREE_JS_DIR (dev shell)' }, async () => {
  const { CatmullRomCurve3, Vector3 } = await import(pathToFileURL(process.env.THREE_JS_DIR + '/build/three.module.js').href);
  for (const points of [REST, MOVED]) {
    const curve = new CatmullRomCurve3(points.map(({ x, y, z }) => new Vector3(x, y, z)), false, 'centripetal');
    const exact = curve.getPoints(4000).map((p) => p.toArray());
    for (const p of centres(tubeAt(points))) assert.ok(toLine(p, exact) < 1e-6);
  }
});
