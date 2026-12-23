// @ts-check
// The joints of the factory model and the timelines that move them
// (docs/factory_model/joints.md, docs/factory_model/animation.md).
//
// One clock drives everything: setState(t) puts every joint and every
// workpiece where it is at time t, computed from t alone. Scrubbing back
// therefore gives the same picture as playing up to there, and a live source
// can later set joints through the same setJoint().
import * as THREE from 'three';
import { valueAt } from './page/track.js';
import { takeColour } from './page/surface.js';
import { Tube } from './page/tube.js';

/** @import { JointSpec, JointsFile, Key, Timeline } from './page/formats.js' */
/** @typedef {{ position: THREE.Vector3, quaternion: THREE.Quaternion }} Place */
/** @typedef {{ links: THREE.Object3D[], rest: Place[], pitch: number }} Chain */
/** @typedef {JointSpec & { object: THREE.Object3D, axis: THREE.Vector3, restPosition: THREE.Vector3, restQuaternion: THREE.Quaternion, value: number, chain: Chain | null }} Joint */
/** A hand-over; what is null at first is worked out by prepare().
 * @typedef {{ time: number, node: THREE.Object3D, parent: THREE.Object3D, belt: string | null, atMm?: [number, number, number], slide: number,
 *   local: THREE.Matrix4 | null, slideFrom: THREE.Vector3, beltAt: number, beltStep: THREE.Vector3 }} Event */
/** Where each piece is before its first hand-over. @typedef {Map<THREE.Object3D, { parent: THREE.Object3D, matrix: THREE.Matrix4 }>} Homes */
/** @typedef {{ holder: THREE.Object3D, local: THREE.Vector3 }} Anchor */
/** @typedef {{ node: THREE.Object3D, mesh: THREE.Mesh, tube: Tube, anchors: Anchor[], points: THREE.Vector3[] | null }} Hose */

const AXES = {
  '+X': new THREE.Vector3(1, 0, 0), '-X': new THREE.Vector3(-1, 0, 0),
  '+Y': new THREE.Vector3(0, 1, 0), '-Y': new THREE.Vector3(0, -1, 0),
  '+Z': new THREE.Vector3(0, 0, 1), '-Z': new THREE.Vector3(0, 0, -1),
};
const UP = new THREE.Vector3(0, 1, 0);
const MM = 0.001;

// The links of a belt in the order of the loop (their names end in their number), and where each is at rest.
/** @param {THREE.Object3D | undefined} group @returns {Chain | null} */
function chainOf(group) {
  if (!group || group.children.length < 3) return null;
  const number = (/** @type {THREE.Object3D} */ node) => Number(/(\d+)$/.exec(node.name)?.[1] ?? 0);
  const links = [...group.children].sort((a, b) => number(a) - number(b));
  const rest = links.map((node) => ({ position: node.position.clone(), quaternion: node.quaternion.clone() }));
  return { links, rest, pitch: rest[0].position.distanceTo(rest[1].position) };
}

// Moves every link along the loop: it goes to where the links ahead of it are at rest.
/** @param {Chain} chain @param {number} metres */
function runChain({ links, rest, pitch }, metres) {
  const count = links.length;
  const steps = metres / pitch;
  const whole = Math.floor(steps);
  const share = steps - whole;
  links.forEach((node, i) => {
    const from = rest[(((i + whole) % count) + count) % count];
    const to = rest[(((i + whole + 1) % count) + count) % count];
    node.position.lerpVectors(from.position, to.position, share);
    node.quaternion.slerpQuaternions(from.quaternion, to.quaternion, share);
  });
}

// The joints of joints.json that are in the scene below root, each able to take a value.
export class Joints {
  /** @param {JointsFile} spec @param {THREE.Object3D} root */
  constructor(spec, root) {
    /** @type {Map<string, Joint>} */
    this.byName = new Map();
    /** @type {string[]} */
    this.missing = [];
    for (const joint of spec.joints) {
      const node = root.getObjectByName(joint.node);
      if (!node) { this.missing.push(joint.name); continue; }
      // The file says in which pose it was exported; joints.json may be of a newer build.
      const rest = node.userData.rest ?? joint.rest;
      this.byName.set(joint.name, {
        ...joint, object: node, rest,
        axis: AXES[joint.axis_gltf],
        restPosition: node.position.clone(),
        restQuaternion: node.quaternion.clone(),
        value: rest,
        chain: joint.links ? chainOf(root.getObjectByName(joint.links)) : null,
      });
    }
    /** Which joints a joint turns with it. @type {Map<string, { name: string, ratio: number }[]>} */
    this.followers = new Map();
    for (const { name, follows } of this.byName.values()) {
      if (follows) this.followers.set(follows.joint, [...(this.followers.get(follows.joint) ?? []), { name, ratio: follows.ratio }]);
    }
  }

  /** @param {string} name */
  has(name) { return this.byName.has(name); }

  /** @param {string} name */
  value(name) { return this.byName.get(name)?.value ?? 0; }

  // The joint rule of joints.md: from the exported transform, in the node's own frame. True if it moved.
  /** @param {string} name @param {number} value */
  setJoint(name, value) {
    const joint = this.byName.get(name);
    if (!joint || joint.value === value) return false;
    joint.value = value;
    const delta = value - joint.rest;
    if (joint.kind === 'prismatic') {
      joint.object.position.copy(joint.axis).applyQuaternion(joint.restQuaternion).multiplyScalar(delta * MM).add(joint.restPosition);
    } else {
      joint.object.quaternion.copy(joint.restQuaternion).multiply(new THREE.Quaternion().setFromAxisAngle(joint.axis, THREE.MathUtils.degToRad(delta)));
    }
    if (joint.chain) runChain(joint.chain, delta * (joint.belt_mm_per_deg ?? 0) * MM);
    for (const follower of this.followers.get(name) ?? []) {
      this.setJoint(follower.name, (this.byName.get(follower.name)?.rest ?? 0) + follower.ratio * delta);
    }
    return true;
  }

  // Where the top of a belt goes in the world when its roller turns by one degree, in metres.
  /** @param {string} name */
  beltStep(name) {
    const joint = this.byName.get(name);
    if (!joint?.belt_mm_per_deg) return null;
    const axis = joint.axis.clone().applyQuaternion(joint.object.getWorldQuaternion(new THREE.Quaternion()));
    return axis.cross(UP).normalize().multiplyScalar(joint.belt_mm_per_deg * MM);
  }
}

// A timeline on the joints and the workpieces below root. carrier is where
// a piece on a belt hangs while the belt carries it (the factory's root).
// Players that follow each other on one scene share homes: the pieces are not
// at home any more when the second one starts.
export class Player {
  /** @param {Timeline} timeline @param {Joints} joints @param {THREE.Object3D} root @param {THREE.Object3D} carrier @param {Homes} homes */
  constructor(timeline, joints, root, carrier, homes = new Map()) {
    this.timeline = timeline;
    this.joints = joints;
    this.duration = timeline.duration;
    /** @type {string[]} */
    this.problems = [];
    for (const name of Object.keys(timeline.tracks)) if (!joints.has(name)) this.problems.push('no joint ' + name);
    /** One for every joint, so that no joint stays where something else left it. A joint that the timeline does not
     * name rests; one that follows another has no track. @type {[string, Key[]][]} */
    this.tracks = [...joints.byName.values()].filter(({ follows }) => !follows)
      .map(({ name, rest }) => [name, timeline.tracks[name] ?? [[0, rest]]]);
    this.carrier = carrier;
    /** @type {Event[]} */
    this.events = [];
    for (const [time, nodeName, parentName, atMm, slide] of timeline.attach ?? []) {
      const node = root.getObjectByName(nodeName);
      const belt = joints.beltStep(parentName) ? parentName : null;
      const parent = belt ? carrier : root.getObjectByName(parentName);
      if (!node || !parent) {
        this.problems.push(`hand-over at ${time} s: no ${node ? parentName : nodeName}`);
        continue;
      }
      this.events.push({
        time, node, parent, belt, atMm, slide: atMm && slide ? Math.max(slide, 0) : 0,
        local: null, slideFrom: new THREE.Vector3(), beltAt: 0, beltStep: new THREE.Vector3(),
      });
    }
    this.events.sort((a, b) => a.time - b.time);
    for (const { node } of this.events) {
      if (!homes.has(node) && node.parent) homes.set(node, { parent: node.parent, matrix: node.matrix.clone() });
    }
    // Also those that only an earlier player moved.
    this.pieces = homes;
    this.prepare();
  }

  /** @param {number} t @param {Set<string>} [skip] */
  setJoints(t, skip) {
    let moved = false;
    for (const [name, track] of this.tracks) {
      if (!skip?.has(name)) moved = this.joints.setJoint(name, valueAt(track, t)) || moved;
    }
    return moved;
  }

  // Each hand-over keeps the piece where it is at that moment (or puts it at
  // atMm) and remembers it relative to its new holder. Done once, in time
  // order, so that the state at a time depends on that time only.
  prepare() {
    for (const [node, piece] of this.pieces) this.place(node, piece.parent, piece.matrix);
    const world = new THREE.Matrix4();
    for (const event of this.events) {
      this.setJoints(event.time);
      for (const [node] of this.pieces) this.show(node, event.time);
      this.carrier.updateMatrixWorld(true);
      event.node.updateWorldMatrix(true, false);
      world.copy(event.node.matrixWorld);
      event.parent.updateWorldMatrix(true, false);
      const toHolder = event.parent.matrixWorld.clone().invert();
      // Where the slide starts, as seen from the holder: the place the piece has at the hand-over.
      if (event.slide) event.slideFrom = new THREE.Vector3().setFromMatrixPosition(toHolder.clone().multiply(world));
      if (event.atMm) world.setPosition(event.atMm[0] * MM, event.atMm[1] * MM, event.atMm[2] * MM);
      event.local = toHolder.multiply(world);
      if (event.belt) {
        event.beltAt = valueAt(this.timeline.tracks[event.belt] ?? [[0, 0]], event.time);
        event.beltStep = this.joints.beltStep(event.belt) ?? event.beltStep;
      }
    }
  }

  /** @param {THREE.Object3D} node @param {THREE.Object3D} parent @param {THREE.Matrix4} matrix */
  place(node, parent, matrix) {
    if (node.parent !== parent) parent.add(node);
    node.matrix.copy(matrix);
    node.matrix.decompose(node.position, node.quaternion, node.scale);
  }

  // The piece where its last hand-over up to t put it.
  /** @param {THREE.Object3D} node @param {number} t */
  show(node, t) {
    /** @type {Event | null} */
    let holder = null;
    for (const event of this.events) {
      if (event.time > t) break;
      // A hand-over without local is the one prepare() is working out right now.
      if (event.node === node && event.local) holder = event;
    }
    if (!holder?.local) {
      const piece = this.pieces.get(node);
      if (piece) this.place(node, piece.parent, piece.matrix);
      return;
    }
    const sliding = holder.slide && t < holder.time + holder.slide;
    if (!holder.belt && !sliding) {
      this.place(node, holder.parent, holder.local);
      return;
    }
    const position = new THREE.Vector3().setFromMatrixPosition(holder.local);
    if (sliding) {
      // A piece that slides down a chute starts slowly and gains speed.
      const u = (t - holder.time) / holder.slide;
      position.lerpVectors(holder.slideFrom, position, u * u);
    }
    if (holder.belt) position.addScaledVector(holder.beltStep, valueAt(this.timeline.tracks[holder.belt], t) - holder.beltAt);
    const carried = holder.local.clone();
    carried.setPosition(position);
    this.place(node, holder.parent, carried);
  }

  // Everything where it is at time t. skip: joints that another source drives (the live camera pose).
  /** @param {number} t @param {Set<string>} [skip] */
  setState(t, skip) {
    t = Math.min(Math.max(t, 0), this.duration);
    this.setJoints(t, skip);
    for (const [node] of this.pieces) this.show(node, t);
  }
}

// Pneumatic hoses from a fixed port to a moving one. A hose node with the
// extras flex_points ([{node, mm: [x, y, z]}, ...], each point in mm in the
// local frame of the named node, in Blender axes) and flex_radius_mm is drawn
// as a tube through where those points are now, instead of its exported mesh,
// which would tear when the axes move (docs/factory_model/parts/pneumatics.md).
// At the exported pose the tube is the exported mesh: both are the same curve.
export class Hoses {
  /** @param {THREE.Object3D} root */
  constructor(root) {
    /** @type {THREE.Object3D[]} */
    const nodes = [];
    /** @type {string[]} */
    this.problems = [];
    root.traverse((node) => {
      const points = node.userData.flex_points;
      if (Array.isArray(points) && points.length >= 2) nodes.push(node);
    });
    /** @type {Hose[]} */
    this.hoses = nodes.flatMap((node) => this.flexible(node, root) ?? []);
  }

  /** @param {THREE.Object3D} node @param {THREE.Object3D} root @returns {Hose | null} */
  flexible(node, root) {
    /** @type {Anchor[]} */
    const anchors = [];
    for (const point of node.userData.flex_points) {
      const holder = root.getObjectByName(point.node);
      if (!holder || point.mm?.length !== 3) {
        this.problems.push(`${node.name}: no node ${point.node}`);
        return null;
      }
      const [x, y, z] = point.mm;
      // Blender (x, y, z) is glTF (x, z, -y).
      anchors.push({ holder, local: new THREE.Vector3(x, z, -y).multiplyScalar(MM) });
    }
    /** @type {THREE.Mesh[]} */
    const meshes = [];
    node.traverse((child) => { if (child instanceof THREE.Mesh) meshes.push(child); });
    const tube = new Tube(anchors.length, (node.userData.flex_radius_mm ?? 2) * MM);
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.BufferAttribute(tube.positions, 3).setUsage(THREE.DynamicDrawUsage));
    geometry.setAttribute('normal', new THREE.BufferAttribute(tube.normals, 3).setUsage(THREE.DynamicDrawUsage));
    geometry.setIndex(new THREE.BufferAttribute(tube.index, 1));
    geometry.boundingSphere = new THREE.Sphere();
    if (meshes[0]) takeColour(geometry, meshes[0].geometry);
    const mesh = new THREE.Mesh(geometry, meshes[0]?.material ?? new THREE.MeshStandardMaterial({ color: 0x1e5aa8 }));
    mesh.name = node.name + '_flex';
    // It is seen, and throws shadows, where the exported one did.
    if (meshes[0]) mesh.layers.mask = meshes[0].layers.mask;
    // The tube is built in world coordinates, so it hangs where the world is.
    mesh.matrixAutoUpdate = false;
    (node.parent ?? root).add(mesh);
    node.visible = false;
    return { node, mesh, tube, anchors, points: null };
  }

  // Draws the hoses anew whose points moved; true if any did.
  update() {
    let moved = false;
    for (const hose of this.hoses) {
      const points = hose.anchors.map(({ holder, local }) => {
        holder.updateWorldMatrix(true, false);
        return local.clone().applyMatrix4(holder.matrixWorld);
      });
      const before = hose.points;
      const same = before && points.every((point, i) => point.distanceToSquared(before[i]) < 1e-12);
      if (same) continue;
      hose.points = points;
      // The tube's parent may sit anywhere; its own matrix undoes that so the points stay world points.
      const { mesh, tube } = hose;
      const holder = mesh.parent;
      if (!holder) continue;
      holder.updateWorldMatrix(true, false);
      mesh.matrix.copy(holder.matrixWorld).invert();
      mesh.matrixWorldNeedsUpdate = true;
      tube.follow(points);
      const { geometry } = mesh;
      geometry.attributes.position.needsUpdate = true;
      geometry.attributes.normal.needsUpdate = true;
      const { x, y, z, radius } = tube.sphere;
      geometry.boundingSphere?.set(new THREE.Vector3(x, y, z), radius);
      moved = true;
    }
    return moved;
  }
}
