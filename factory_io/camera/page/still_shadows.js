// @ts-check
// The shadows of a picture that stands still. The traced light lies in the corners of the triangles, too far apart for the
// edge of a shadow. So each of the drawings that add up to a still picture (picture.js) takes one place of the strip lamp and
// a picture of the depth as seen from there, and lights the factory from this place alone (surface.js). Their mean is the
// light of the whole lamp, with shadows that are sharp at the foot of a brick and soft far from it.
import * as THREE from 'three';

/** @typedef {{ ends: THREE.Vector3[], side: THREE.Vector3 }} Lamp */

const MAP_PX = 4096;
/** All that throws a shadow is on this layer of three.js: no lines, no clear plastic. */
export const SHADOW_LAYER = 22;
// What moves leaves the box that the factory fills at rest by no more than this, in metres.
const ROOM_M = 0.12;

// So many parts of the lamp to each side share a shadow in the mirror picture of a curved thing.
const PIECE = 6;

/** The numbers 0 to count - 1 in an order in which any run of them is spread evenly (bits reversed). @param {number} number @param {number} count a power of two */
export function spread(number, count) {
  let [found, left] = [0, number % count];
  for (let bit = count / 2; bit >= 1; bit /= 2) {
    if (left % 2) found += bit;
    left = Math.floor(left / 2);
  }
  return found;
}

/** Where to cut the lamp so that each part gives the same light on a level place: shares of its length.
 * @param {Lamp} lamp @param {THREE.Vector3} at @param {number[]} shares of the light, 0 to 1 */
export function cutsOf({ ends: [one, other] }, at, shares) {
  const along = other.clone().sub(one);
  const length = along.length();
  along.divideScalar(length);
  const start = one.clone().sub(at).dot(along);
  const nearest = one.clone().sub(at).addScaledVector(along, -start);
  const d2 = nearest.lengthSq();
  const d = Math.sqrt(d2);
  // The light from the foot up to s along the lamp: both cosines are height over distance.
  const until = (/** @type {number} */ s) => s / (2 * d2 * (d2 + s * s)) + Math.atan(s / d) / (2 * d2 * d);
  const [first, last] = [until(start), until(start + length)];
  return shares.map((share) => {
    let [low, high] = [start, start + length];
    for (let i = 0; i < 40; i++) {
      const middle = (low + high) / 2;
      if (until(middle) < first + share * (last - first)) low = middle; else high = middle;
    }
    return (low - start) / length;
  });
}

/** The corners of what a camera sees of a box: each side of the box, cut off at the planes of the view.
 * @param {THREE.Box3} box @param {THREE.Camera} camera @returns {THREE.Vector3[]} */
export function seenOf(box, camera) {
  const { planes } = new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
  const found = [];
  const eye = new THREE.Vector3().setFromMatrixPosition(camera.matrixWorld);
  if (box.containsPoint(eye)) found.push(eye);
  for (let side = 0; side < 6; side++) {
    const [axis, end] = [side >> 1, side & 1 ? box.max : box.min];
    let corners = [[0, 0], [1, 0], [1, 1], [0, 1]].map(([u, v]) => {
      const corner = new THREE.Vector3().setComponent(axis, end.getComponent(axis));
      for (const [other, high] of [[(axis + 1) % 3, u], [(axis + 2) % 3, v]]) corner.setComponent(other, (high ? box.max : box.min).getComponent(other));
      return corner;
    });
    for (const plane of planes) {
      corners = corners.flatMap((corner, i) => {
        const next = corners[(i + 1) % corners.length];
        const [here, there] = [plane.distanceToPoint(corner), plane.distanceToPoint(next)];
        const kept = here >= 0 ? [corner] : [];
        if (here >= 0 !== there >= 0) kept.push(corner.clone().lerp(next, here / (here - there)));
        return kept;
      });
    }
    found.push(...corners);
  }
  return found;
}

export class StillShadows {
  /** @param {number} count of the drawings that make one picture, a power of two */
  constructor(count) {
    this.count = count;
    /** Begin, end and place of each part of the lamp, as shares of its length. @type {THREE.Vector3[]} */
    this.parts = [];
    /** Begin and end of a longer piece around each part, and which share of its light belongs to the part. @type {THREE.Vector3[]} */
    this.pieces = [];
    /** @type {Lamp | null} */
    this.lamp = null;
    this.box = new THREE.Box3();
    this.material = new THREE.MeshBasicMaterial({ side: THREE.DoubleSide, colorWrite: false });
    this.eye = new THREE.Camera();
    this.eye.layers.set(SHADOW_LAYER);
    this.map = new THREE.WebGLRenderTarget(MAP_PX, MAP_PX, { depthTexture: new THREE.DepthTexture(MAP_PX, MAP_PX, THREE.FloatType) });
    /** For the shader. */
    this.uniforms = {
      /** In how many parts the lamp is cut; 0 while the shadows are those of the corners. */
      still: { value: 0 },
      stillDepth: { value: this.map.depthTexture },
      stillSees: { value: new THREE.Matrix4() },
      // Near, far, and how wide a pixel of the depth is at a distance of one metre.
      stillLens: { value: new THREE.Vector3(1, 2, 0.001) },
      // How high the factory is.
      stillTop: { value: 0.5 },
      stillPart: { value: new THREE.Vector3(0, 1, 0.5) },
      stillPiece: { value: new THREE.Vector3(0, 1, 1) },
      stillAt: { value: new THREE.Vector3() },
    };
  }

  /** Call when all parts are there. @param {THREE.Object3D} root @param {Lamp} lamp */
  follow(root, lamp) {
    root.updateMatrixWorld(true);
    this.lamp = lamp;
    this.box.setFromObject(root).expandByScalar(ROOM_M);
    this.uniforms.stillTop.value = this.box.max.y;
    const middle = this.box.getCenter(new THREE.Vector3());
    const { count } = this;
    const cuts = cutsOf(lamp, middle, Array.from({ length: count + 1 }, (_, i) => i / count));
    const places = cutsOf(lamp, middle, Array.from({ length: count }, (_, i) => (i + 0.5) / count));
    this.parts = places.map((place, i) => new THREE.Vector3(cuts[i], cuts[i + 1], place));
    this.pieces = places.map((_, i) => {
      const [from, to] = [Math.max(0, i - PIECE), Math.min(count, i + PIECE + 1)];
      return new THREE.Vector3(cuts[from], cuts[to], 1 / (2 * PIECE + 1));
    });
  }

  /** The next drawing is this one of a still picture. @param {THREE.WebGLRenderer} renderer @param {THREE.Scene} scene
   * @param {THREE.Camera} camera that draws it @param {number} number */
  take(renderer, scene, camera, number) {
    const { lamp, eye, uniforms, map } = this;
    if (!lamp) return;
    const index = spread(number, this.count);
    const part = this.parts[index];
    // Across the lamp each drawing takes another place too: that makes the edges along it soft.
    const across = 2 * ((number * 0.6180339887 + 0.5) % 1) - 1;
    const at = uniforms.stillAt.value.copy(lamp.ends[0]).lerp(lamp.ends[1], part.z).addScaledVector(lamp.side, across);
    if (!this.aim(at, camera)) return this.leave();
    uniforms.still.value = this.count;
    uniforms.stillPart.value.copy(part);
    uniforms.stillPiece.value.copy(this.pieces[index]);
    const { background, overrideMaterial } = scene;
    scene.background = null;
    scene.overrideMaterial = this.material;
    renderer.setRenderTarget(map);
    renderer.render(scene, eye);
    renderer.setRenderTarget(null);
    scene.background = background;
    scene.overrideMaterial = overrideMaterial;
  }

  /** Back to the shadows of the corners. */
  leave() { this.uniforms.still.value = 0; }

  /** Turns the eye at a place of the lamp to what the camera sees of the factory, with a picture that just holds that: whatever
   * throws a shadow there is in it too. Returns false if the camera looks elsewhere. @param {THREE.Vector3} at @param {THREE.Camera} camera */
  aim(at, camera) {
    const { eye, box, uniforms } = this;
    const seen = seenOf(box, camera);
    if (seen.length < 3) return false;
    eye.position.copy(at);
    eye.up.set(0, 0, -1);
    // lookAt() of a camera that is not one of the two kinds of three.js looks the other way.
    const middle = seen.reduce((sum, corner) => sum.add(corner), new THREE.Vector3()).divideScalar(seen.length);
    eye.quaternion.setFromRotationMatrix(new THREE.Matrix4().lookAt(at, middle, eye.up));
    eye.updateMatrixWorld(true);
    eye.matrixWorldInverse.copy(eye.matrixWorld).invert();
    const bounds = new THREE.Box3();
    let far = 0;
    for (const corner of seen) {
      corner.applyMatrix4(eye.matrixWorldInverse);
      far = Math.max(far, -corner.z);
      bounds.expandByPoint(corner.set(corner.x / -corner.z, corner.y / -corner.z, 0));
    }
    // The places next to the edge of the picture need their neighbours in it.
    bounds.expandByScalar(0.004 * Math.max(bounds.max.x - bounds.min.x, bounds.max.y - bounds.min.y));
    // What throws the shadows may hang far above what the camera sees.
    let near = far;
    for (let i = 0; i < 8; i++) {
      const corner = new THREE.Vector3(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z);
      near = Math.min(near, -corner.applyMatrix4(eye.matrixWorldInverse).z);
    }
    near = Math.max(near, 0.05);
    far += 0.01;
    const { min, max } = bounds;
    eye.projectionMatrix.makePerspective(min.x * near, max.x * near, max.y * near, min.y * near, near, far);
    eye.projectionMatrixInverse.copy(eye.projectionMatrix).invert();
    uniforms.stillSees.value.multiplyMatrices(eye.projectionMatrix, eye.matrixWorldInverse);
    uniforms.stillLens.value.set(near, far, Math.max(max.x - min.x, max.y - min.y) / MAP_PX);
    return true;
  }
}
