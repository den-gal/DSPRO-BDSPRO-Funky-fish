// @ts-check
// The shadows of the crane and of the gripper on what stands still. At rest they lie in the traced light. Once one of the
// two leaves its place, the page takes that shadow away and draws a new one: a picture of the depth as each section of the
// strip lamp sees it, read softly along the lamp (surface.js).
import * as THREE from 'three';

/** Its middle, the way it runs, and half its length; metres. @typedef {{ at: THREE.Vector3, along: THREE.Vector3, half: number }} Section */
/** @typedef {{ root: THREE.Object3D | undefined, layer: number, nodes: THREE.Object3D[], rest: THREE.Matrix4[] }} Mover */

// Of the picture of one section; four of them lie in one texture.
const MAP_PX = 1024;
// Layers of three.js for the crane and the gripper; the stations have the low ones (stations.js).
const FIRST_LAYER = 20;
// Between these two distances from its place the traced shadow gives way to the drawn one; metres.
const LEAVES_M = [0.002, 0.03];
// A turn counts at this distance from the axis.
const ARM_M = 0.15;

export class MovingShadows {
  constructor() {
    /** @type {Mover[]} */
    this.movers = [];
    this.material = new THREE.MeshBasicMaterial({ side: THREE.DoubleSide, colorWrite: false });
    this.eyes = Array.from({ length: 4 }, () => new THREE.PerspectiveCamera());
    this.map = new THREE.WebGLRenderTarget(2 * MAP_PX, 2 * MAP_PX, { depthTexture: new THREE.DepthTexture(2 * MAP_PX, 2 * MAP_PX, THREE.FloatType) });
    /** For the shader. */
    this.uniforms = {
      lampDepth: { value: this.map.depthTexture },
      lampSees: { value: this.eyes.map(() => new THREE.Matrix4()) },
      // Near, far, half the opening as a slope.
      lampLens: { value: this.eyes.map(() => new THREE.Vector3(1, 2, 1)) },
      lampHalf: { value: this.eyes.map(() => 0) },
      // What crane and gripper cover of each picture: low and high corner. Outside of it nobody needs to look.
      lampReach: { value: this.eyes.map(() => new THREE.Vector4(0, 0, 1, 1)) },
      /** How far each mover has left its shadow, 0 to 1. */
      away: { value: new THREE.Vector2(0, 0) },
      moverLow: { value: [new THREE.Vector3(), new THREE.Vector3()] },
      moverHigh: { value: [new THREE.Vector3(), new THREE.Vector3()] },
    };
  }

  /** Call when all parts are there and stand as they did when the light was traced.
   * @param {THREE.Object3D} root @param {Section[]} sections four @param {string[]} movers names of the nodes that carry crane and gripper */
  follow(root, sections, movers) {
    root.updateMatrixWorld(true);
    const sphere = new THREE.Box3().setFromObject(root).getBoundingSphere(new THREE.Sphere());
    sections.forEach(({ at, along, half }, i) => {
      const eye = this.eyes[i];
      eye.position.copy(at);
      // The lamp runs from left to right in the picture.
      eye.up.crossVectors(at.clone().sub(sphere.center), along);
      const far = eye.position.distanceTo(sphere.center);
      eye.fov = 2 * THREE.MathUtils.radToDeg(Math.asin(Math.min(0.95, sphere.radius / far)));
      [eye.near, eye.far] = [Math.max(0.1, far - sphere.radius), far + sphere.radius];
      eye.lookAt(sphere.center);
      eye.updateMatrixWorld(true);
      eye.updateProjectionMatrix();
      this.uniforms.lampSees.value[i].multiplyMatrices(eye.projectionMatrix, eye.matrixWorldInverse);
      this.uniforms.lampLens.value[i].set(eye.near, eye.far, Math.tan(THREE.MathUtils.degToRad(eye.fov / 2)));
      this.uniforms.lampHalf.value[i] = half;
    });
    this.movers = movers.map((name, i) => {
      /** @type {THREE.Object3D[]} */
      const nodes = [];
      const node = root.getObjectByName(name);
      node?.traverse((child) => { if (child instanceof THREE.Mesh) child.layers.enable(FIRST_LAYER + i); else nodes.push(child); });
      const box = node ? new THREE.Box3().setFromObject(node) : new THREE.Box3(new THREE.Vector3(9, 9, 9), new THREE.Vector3(9, 9, 9));
      this.uniforms.moverLow.value[i].copy(box.min);
      this.uniforms.moverHigh.value[i].copy(box.max);
      return { root: node, layer: FIRST_LAYER + i, nodes, rest: nodes.map((child) => child.matrixWorld.clone()) };
    });
  }

  /** How far this mover has left its shadow. @param {Mover} mover */
  static away({ nodes, rest }) {
    let most = 0;
    nodes.forEach((node, i) => {
      const [now, then] = [node.matrixWorld.elements, rest[i].elements];
      const path = Math.hypot(now[12] - then[12], now[13] - then[13], now[14] - then[14]);
      const turn = Math.hypot(now[0] - then[0], now[1] - then[1], now[2] - then[2]);
      most = Math.max(most, path + ARM_M * turn);
    });
    return THREE.MathUtils.smoothstep(most, LEAVES_M[0], LEAVES_M[1]);
  }

  /** Call when the model moved. @param {THREE.WebGLRenderer} renderer @param {THREE.Scene} scene */
  update(renderer, scene) {
    scene.updateMatrixWorld();
    const away = this.movers.map(MovingShadows.away);
    this.uniforms.away.value.set(away[0] ?? 0, away[1] ?? 0);
    if (!away.some((share) => share > 0)) return;
    const boxes = this.movers.flatMap(({ root }, k) => (root && away[k] > 0 ? [new THREE.Box3().setFromObject(root)] : []));
    const { background, overrideMaterial } = scene;
    scene.background = null;
    scene.overrideMaterial = this.material;
    this.eyes.forEach((eye, i) => {
      reachOf(boxes, this.uniforms.lampSees.value[i], this.uniforms.lampReach.value[i]);
      eye.layers.disableAll();
      this.movers.forEach(({ layer }, k) => { if (away[k] > 0) eye.layers.enable(layer); });
      this.map.viewport.set((i & 1) * MAP_PX, (i >> 1) * MAP_PX, MAP_PX, MAP_PX);
      this.map.scissor.copy(this.map.viewport);
      this.map.scissorTest = true;
      renderer.setRenderTarget(this.map);
      renderer.render(scene, eye);
    });
    renderer.setRenderTarget(null);
    scene.background = background;
    scene.overrideMaterial = overrideMaterial;
  }
}

/** The part of a picture, 0 to 1 each way, that these boxes cover. @param {THREE.Box3[]} boxes @param {THREE.Matrix4} sees @param {THREE.Vector4} reach is changed */
export function reachOf(boxes, sees, reach) {
  reach.set(1, 1, 0, 0);
  const corner = new THREE.Vector3();
  for (const { min, max } of boxes) {
    for (let i = 0; i < 8; i++) {
      corner.set(i & 1 ? max.x : min.x, i & 2 ? max.y : min.y, i & 4 ? max.z : min.z).applyMatrix4(sees);
      const [u, v] = [0.5 * corner.x + 0.5, 0.5 * corner.y + 0.5];
      reach.set(Math.min(reach.x, u), Math.min(reach.y, v), Math.max(reach.z, u), Math.max(reach.w, v));
    }
  }
}
