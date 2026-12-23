// The hoses of the page on real three.js objects: they follow what they hang on, and cost nothing while it stands.
// Run by tests/test_factory_page.py, or: node --test tests/js/hoses.test.mjs
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { load, withoutThree } from './with_three.mjs';

const skip = withoutThree;

/** A plate, a crane beside it, and a hose from one to the other below a turned part. */
async function scene() {
  const { THREE, Hoses } = await load('joint_player.js');
  const root = new THREE.Group();
  const [plate, crane, part, hose] = ['plate', 'crane', 'part', 'hose'].map((name) => Object.assign(new THREE.Object3D(), { name }));
  root.add(plate, crane, part);
  part.position.set(0.3, 0, 0);
  part.rotation.y = 1;
  part.add(hose);
  hose.add(new THREE.Mesh(new THREE.BufferGeometry(), new THREE.MeshStandardMaterial()));
  crane.position.set(0.1, 0, 0);
  hose.userData = { flex_radius_mm: 2, flex_points: [
    { node: 'plate', mm: [0, 0, 0] }, { node: 'plate', mm: [0, 0, 50] }, { node: 'crane', mm: [0, 0, 50] }, { node: 'crane', mm: [0, 0, 0] },
  ] };
  root.updateMatrixWorld(true);
  const hoses = new Hoses(root);
  assert.deepEqual(hoses.problems, []);
  hoses.update();
  const mesh = part.children.find((child) => child.name === 'hose_flex');
  /** The end of the hose in the world, the middle of its last ring. */
  const end = () => {
    root.updateMatrixWorld(true);
    const box = new THREE.Box3();
    const { position } = mesh.geometry.attributes;
    for (let i = position.count - 10; i < position.count; i++) box.expandByPoint(new THREE.Vector3().fromBufferAttribute(position, i).applyMatrix4(mesh.matrixWorld));
    return box.getCenter(new THREE.Vector3());
  };
  return { THREE, hoses, crane, mesh, end };
}

test('the end of a hose goes where the crane goes', { skip }, async () => {
  const { THREE, hoses, crane, mesh, end } = await scene();
  assert.ok(end().distanceTo(new THREE.Vector3(0.1, 0, 0)) < 1e-4);
  const before = mesh.geometry.attributes.position.version;
  crane.position.x = 0.4;
  assert.equal(hoses.update(), true);
  assert.ok(end().distanceTo(new THREE.Vector3(0.4, 0, 0)) < 1e-4);
  assert.ok(mesh.geometry.attributes.position.version > before);
  // Else the hose vanishes as soon as the place where it was is out of the picture.
  assert.ok(mesh.geometry.boundingSphere.containsPoint(new THREE.Vector3(0.4, 0, 0)));
});

test('a moving hose keeps its geometry, a standing one is left alone', { skip }, async () => {
  const { hoses, crane, mesh } = await scene();
  const { geometry } = mesh;
  crane.position.x = 0.2;
  hoses.update();
  assert.equal(mesh.geometry, geometry);
  const { version } = geometry.attributes.position;
  assert.equal(hoses.update(), false);
  assert.equal(geometry.attributes.position.version, version);
});
