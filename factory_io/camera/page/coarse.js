// @ts-check
// Fewer triangles and lines for what is far away while something moves. The triangles of a brick's edge are smaller than a pixel
// there, and the graphics card would spend most of its time on them. The part files hold both sets in one list (light/pack.mjs):
// first all triangles, then the coarse ones; and the lines sorted by length.
import * as THREE from 'three';

// By how much the coarse triangles are off, in metres (COARSE in pack.mjs). They are drawn where a pixel is larger than this.
const COARSE_M = 0.0005;
// Lines shorter than so many pixels are left out.
const SHORTEST_PX = 3;

/** How wide a pixel is at a distance of one metre. @param {THREE.PerspectiveCamera} eye @param {number} height of the picture, px */
const pixelAt = (eye, height) => 2 / (eye.projectionMatrix.elements[5] * height);

export class Detail {
  constructor() {
    /** What has two sets. @type {THREE.Mesh[]} */
    this.meshes = [];
    /** @type {THREE.LineSegments[]} */
    this.lines = [];
    this.near = new THREE.Vector3();
  }

  /** From now on also for what hangs below root. @param {THREE.Object3D} root */
  follow(root) {
    root.traverse((node) => {
      if (node instanceof THREE.LineSegments) {
        if (node.geometry.userData.longer) this.lines.push(node);
      } else if (node instanceof THREE.Mesh && node.geometry.userData.whole) this.meshes.push(node);
    });
    this.showAll();
  }

  showAll() {
    for (const { geometry } of this.meshes) geometry.setDrawRange(0, geometry.userData.whole);
    for (const { geometry } of this.lines) geometry.setDrawRange(0, Infinity);
  }

  /** Leaves out what this eye cannot see in a picture of this height (px). @param {THREE.PerspectiveCamera} eye @param {number} height */
  showFrom(eye, height) {
    const pixel = pixelAt(eye, height);
    for (const mesh of this.meshes) {
      const { geometry } = mesh;
      const { whole } = geometry.userData;
      if (pixel * this.distance(mesh, eye) > COARSE_M) geometry.setDrawRange(whole, Infinity); else geometry.setDrawRange(0, whole);
    }
    for (const lines of this.lines) {
      const { longer, than } = lines.geometry.userData;
      const shortest = SHORTEST_PX * pixel * this.distance(lines, eye);
      const row = than.findLastIndex((/** @type {number} */ limit) => limit <= shortest);
      lines.geometry.setDrawRange(0, row < 0 ? Infinity : 2 * longer[row]);
    }
  }

  /** From the eye to the nearest place where the thing may be, metres. @param {THREE.Mesh | THREE.LineSegments} thing @param {THREE.Camera} eye */
  distance(thing, eye) {
    const { geometry, matrixWorld } = thing;
    if (!geometry.boundingBox) geometry.computeBoundingBox();
    const box = /** @type {THREE.Box3} */ (geometry.boundingBox);
    // In the frame of the thing, where its box is as small as can be. All its axes have the same scale.
    const inside = this.near.setFromMatrixPosition(eye.matrixWorld).applyMatrix4(INVERSE.copy(matrixWorld).invert());
    return box.distanceToPoint(inside) * matrixWorld.getMaxScaleOnAxis();
  }
}
const INVERSE = new THREE.Matrix4();
