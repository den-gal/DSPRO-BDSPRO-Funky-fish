// The joints of the factory model and the timelines that move them
// (docs/factory_model/joints.md, docs/factory_model/animation.md).
//
// One clock drives everything: setState(t) puts every joint and every
// workpiece where it is at time t, computed from t alone. Scrubbing back
// therefore gives the same picture as playing up to there, and a live source
// can later set joints through the same setJoint().
import * as THREE from 'three';

const AXES = {
  '+X': new THREE.Vector3(1, 0, 0), '-X': new THREE.Vector3(-1, 0, 0),
  '+Y': new THREE.Vector3(0, 1, 0), '-Y': new THREE.Vector3(0, -1, 0),
  '+Z': new THREE.Vector3(0, 0, 1), '-Z': new THREE.Vector3(0, 0, -1),
};
const UP = new THREE.Vector3(0, 1, 0);
const MM = 0.001;

// The joints of joints.json that are in the scene below root, each able to take a value.
export class Joints {
  constructor(spec, root) {
    this.byName = new Map();
    this.missing = [];
    for (const joint of spec.joints) {
      const node = root.getObjectByName(joint.node);
      if (!node) { this.missing.push(joint.name); continue; }
      // The file says in which pose it was exported; joints.json may be of a newer build.
      const rest = node.userData.rest ?? joint.rest;
      this.byName.set(joint.name, {
        ...joint, node, rest,
        axis: AXES[joint.axis_gltf],
        restPosition: node.position.clone(),
        restQuaternion: node.quaternion.clone(),
        value: rest,
      });
    }
  }

  has(name) { return this.byName.has(name); }

  // The joint rule of joints.md: from the exported transform, in the node's own frame. True if it moved.
  setJoint(name, value) {
    const joint = this.byName.get(name);
    if (!joint || joint.value === value) return false;
    joint.value = value;
    const delta = value - joint.rest;
    if (joint.kind === 'prismatic') {
      joint.node.position.copy(joint.axis).applyQuaternion(joint.restQuaternion).multiplyScalar(delta * MM).add(joint.restPosition);
    } else {
      joint.node.quaternion.copy(joint.restQuaternion).multiply(new THREE.Quaternion().setFromAxisAngle(joint.axis, THREE.MathUtils.degToRad(delta)));
    }
    return true;
  }

  // Where the top of a belt goes in the world when its roller turns by one degree, in metres.
  beltStep(name) {
    const joint = this.byName.get(name);
    if (!joint?.belt_mm_per_deg) return null;
    const axis = joint.axis.clone().applyQuaternion(joint.node.getWorldQuaternion(new THREE.Quaternion()));
    return axis.cross(UP).normalize().multiplyScalar(joint.belt_mm_per_deg * MM);
  }
}

function eased(u) { return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2; }

// Value of a track [[t, value, "ease"?], ...] at time t: the first value before it, the last after it.
export function valueAt(track, t) {
  if (t <= track[0][0]) return track[0][1];
  const last = track[track.length - 1];
  if (t >= last[0]) return last[1];
  let low = 0;
  let high = track.length - 1;
  while (high - low > 1) {
    const middle = (low + high) >> 1;
    if (track[middle][0] <= t) low = middle; else high = middle;
  }
  const [t0, v0] = track[low];
  const [t1, v1, ease] = track[high];
  const u = (t - t0) / (t1 - t0);
  return v0 + (v1 - v0) * (ease === 'ease' ? eased(u) : u);
}

// A timeline on the joints and the workpieces below root. carrier is where
// a piece on a belt hangs while the belt carries it (the factory's root).
export class Player {
  constructor(timeline, joints, root, carrier) {
    this.timeline = timeline;
    this.joints = joints;
    this.duration = timeline.duration;
    this.problems = [];
    this.tracks = Object.entries(timeline.tracks).filter(([name]) => {
      if (joints.has(name)) return true;
      this.problems.push('no joint ' + name);
      return false;
    });
    this.carrier = carrier;
    this.events = [];
    for (const [time, nodeName, parentName, atMm] of timeline.attach ?? []) {
      const node = root.getObjectByName(nodeName);
      const belt = joints.beltStep(parentName) ? parentName : null;
      const parent = belt ? carrier : root.getObjectByName(parentName);
      if (!node || !parent) {
        this.problems.push(`hand-over at ${time} s: no ${node ? parentName : nodeName}`);
        continue;
      }
      this.events.push({ time, node, parent, belt, atMm });
    }
    this.events.sort((a, b) => a.time - b.time);
    this.pieces = new Map();
    for (const event of this.events) {
      if (!this.pieces.has(event.node)) {
        this.pieces.set(event.node, { parent: event.node.parent, matrix: event.node.matrix.clone(), shown: null });
      }
    }
    this.prepare();
  }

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
      if (event.atMm) world.setPosition(event.atMm[0] * MM, event.atMm[1] * MM, event.atMm[2] * MM);
      event.parent.updateWorldMatrix(true, false);
      event.local = event.parent.matrixWorld.clone().invert().multiply(world);
      if (event.belt) {
        event.beltAt = valueAt(this.timeline.tracks[event.belt] ?? [[0, 0]], event.time);
        event.beltStep = this.joints.beltStep(event.belt);
      }
    }
  }

  place(node, parent, matrix) {
    if (node.parent !== parent) parent.add(node);
    node.matrix.copy(matrix);
    node.matrix.decompose(node.position, node.quaternion, node.scale);
  }

  // The piece where its last hand-over up to t put it.
  show(node, t) {
    let holder = null;
    for (const event of this.events) {
      if (event.time > t) break;
      // A hand-over without local is the one prepare() is working out right now.
      if (event.node === node && event.local) holder = event;
    }
    if (!holder) {
      const piece = this.pieces.get(node);
      this.place(node, piece.parent, piece.matrix);
      return;
    }
    if (!holder.belt) {
      this.place(node, holder.parent, holder.local);
      return;
    }
    const turned = valueAt(this.timeline.tracks[holder.belt], t) - holder.beltAt;
    const carried = holder.local.clone();
    carried.setPosition(new THREE.Vector3().setFromMatrixPosition(holder.local).addScaledVector(holder.beltStep, turned));
    this.place(node, holder.parent, carried);
  }

  // Everything where it is at time t. skip: joints that another source drives (the live camera pose).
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
  constructor(root) {
    this.hoses = [];
    this.problems = [];
    root.traverse((node) => {
      const points = node.userData.flex_points;
      if (Array.isArray(points) && points.length >= 2) this.hoses.push(node);
    });
    this.hoses = this.hoses.map((node) => this.flexible(node, root)).filter(Boolean);
  }

  flexible(node, root) {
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
    let material = null;
    node.traverse((child) => { if (!material && child.isMesh) material = child.material; });
    const tube = new THREE.Mesh(new THREE.BufferGeometry(), material ?? new THREE.MeshStandardMaterial({ color: 0x1e5aa8 }));
    tube.name = node.name + '_flex';
    tube.castShadow = true;
    tube.receiveShadow = true;
    // The tube is built in world coordinates, so it hangs where the world is.
    tube.matrixAutoUpdate = false;
    node.parent.add(tube);
    node.visible = false;
    return { node, tube, anchors, radius: (node.userData.flex_radius_mm ?? 2) * MM, points: null };
  }

  // Rebuilds the tubes whose points moved; true if any did.
  update() {
    let rebuilt = false;
    for (const hose of this.hoses) {
      const points = hose.anchors.map(({ holder, local }) => {
        holder.updateWorldMatrix(true, false);
        return local.clone().applyMatrix4(holder.matrixWorld);
      });
      const same = hose.points && points.every((point, i) => point.distanceToSquared(hose.points[i]) < 1e-12);
      if (same) continue;
      hose.points = points;
      // The tube's parent may sit anywhere; its own matrix undoes that so the points stay world points.
      hose.tube.parent.updateWorldMatrix(true, false);
      hose.tube.matrix.copy(hose.tube.parent.matrixWorld).invert();
      hose.tube.matrixWorldNeedsUpdate = true;
      const curve = new THREE.CatmullRomCurve3(points, false, 'centripetal');
      hose.tube.geometry.dispose();
      hose.tube.geometry = new THREE.TubeGeometry(curve, Math.max(16, points.length * 12), hose.radius, 10, false);
      rebuilt = true;
    }
    return rebuilt;
  }
}
