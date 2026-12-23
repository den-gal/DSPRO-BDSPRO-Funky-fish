// @ts-check
// The pose of the camera station, shared by the page of the station alone
// (viewer.html) and the page of the whole factory (factory.html): the joint
// contract of the model, the stream of poses, the address that fixes a pose,
// and the stream of frames. The scene, the lights and the layout stay with each page.
import * as THREE from 'three';
import { realAngles } from './page/camera_lens.js';
import { numberIn } from './page/dom.js';

/** @import { FactoryView } from './page/formats.js' */
/** What /events sends. factory: only from a virtual factory.
 * @typedef {{ pan_deg: number, tilt_deg: number, pan?: number, tilt?: number, ts?: string, source?: string, factory?: FactoryView }} PoseEvent */
/** @typedef {{ node: THREE.Object3D, rest: THREE.Quaternion }} CameraJoint */
/** @typedef {{ pan: CameraJoint, tilt: CameraJoint }} CameraJoints */
/** @typedef {{ text: string, stale: boolean }} FeedState */

// The position feed jumps from one pose to the next and never shows the way
// between. The model turns at this speed so that a jump reads as a movement;
// the numbers always show what was reported.
export const DISPLAY_SPEED_DEG_PER_S = 90;
// The position comes about every 2 s, frames several times a second. Well past that, what is shown is old.
export const STALE_AFTER_MS = 8000;

// The contract of the model (docs/camera/model.md): pan p turns the node
// "pan" by -p about +Y, tilt t turns the node "tilt" by +t about +X.
const PAN_AXIS = new THREE.Vector3(0, -1, 0);
const TILT_AXIS = new THREE.Vector3(1, 0, 0);

// The file stores a joint at the angle of its extras "rest" (degrees), not at 0: the factory is drawn
// with the camera turned the way ours stands. This is the rotation of the node at angle 0.
/** @param {THREE.Object3D} node @param {THREE.Vector3} axis */
function atZero(node, axis) {
  const rest = node.userData.rest ?? 0;
  return node.quaternion.clone().multiply(new THREE.Quaternion().setFromAxisAngle(axis, THREE.MathUtils.degToRad(-rest)));
}

// The two joints below root, with the rotation they have at pan 0 and tilt 0; null if root has no camera station.
/** @param {THREE.Object3D} root @returns {CameraJoints | null} */
export function findJoints(root) {
  const pan = root.getObjectByName('pan');
  const tilt = root.getObjectByName('tilt');
  if (!pan || !tilt) return null;
  return {
    pan: { node: pan, rest: atZero(pan, PAN_AXIS) },
    tilt: { node: tilt, rest: atZero(tilt, TILT_AXIS) },
  };
}

const turn = new THREE.Quaternion();

/** @param {CameraJoints | null} joints @param {{ pan: number, tilt: number }} pose */
export function applyPose(joints, pose) {
  if (!joints) return;
  joints.pan.node.quaternion.copy(joints.pan.rest).multiply(turn.setFromAxisAngle(PAN_AXIS, THREE.MathUtils.degToRad(pose.pan)));
  joints.tilt.node.quaternion.copy(joints.tilt.rest).multiply(turn.setFromAxisAngle(TILT_AXIS, THREE.MathUtils.degToRad(pose.tilt)));
}

/** @param {number} current @param {number} goal @param {number} maxStep */
function approach(current, goal, maxStep) {
  const delta = goal - current;
  return Math.abs(delta) <= maxStep ? goal : current + Math.sign(delta) * maxStep;
}

// Follows /events. onPose gets every reported pose for the numbers on the
// page; target and shown are the real angles, which the joints of the model take. step(seconds) moves the shown pose towards it and says whether it moved.
// ?pan=30&tilt=-20, in reported degrees too, starts at a fixed pose without a feed, for a look at the model alone.
/** @param {(pose: PoseEvent) => void} onPose */
export function followPose(onPose) {
  const follower = {
    target: { pan: 0, tilt: 0 },
    shown: { pan: 0, tilt: 0 },
    // What the pose comes from; the virtual camera can feed the page without the broker.
    source: 'i/ptu/pos',
    /** @type {number | null} */
    lastEventAt: null,
    fixedFromAddress: false,
    /** @param {number} seconds */
    step(seconds) {
      const maxStep = DISPLAY_SPEED_DEG_PER_S * seconds;
      const before = follower.shown.pan + ',' + follower.shown.tilt;
      follower.shown.pan = approach(follower.shown.pan, follower.target.pan, maxStep);
      follower.shown.tilt = approach(follower.shown.tilt, follower.target.tilt, maxStep);
      return follower.shown.pan + ',' + follower.shown.tilt !== before;
    },
    // What the page says about the feed; null until the first event or a fixed pose.
    /** @returns {FeedState | null} */
    state() {
      if (follower.lastEventAt === null) return follower.fixedFromAddress ? { text: 'Fixed pose from the address', stale: false } : null;
      const age = performance.now() - follower.lastEventAt;
      return age > STALE_AFTER_MS
        ? { text: 'No position for ' + Math.round(age / 1000) + ' s', stale: true }
        : { text: 'Following ' + follower.source, stale: false };
    },
  };

  /** @param {PoseEvent} pose */
  function take(pose) {
    if (pose.source) follower.source = pose.source;
    follower.target = realAngles({ pan: pose.pan_deg, tilt: pose.tilt_deg });
    onPose(pose);
  }

  const query = new URLSearchParams(location.search);
  const [pan, tilt] = [numberIn(query, 'pan'), numberIn(query, 'tilt')];
  if (pan !== null || tilt !== null) {
    take({ pan_deg: pan ?? 0, tilt_deg: tilt ?? 0 });
    Object.assign(follower.shown, follower.target);
    follower.fixedFromAddress = true;
  }

  new EventSource('/events').onmessage = (message) => {
    const first = follower.lastEventAt === null;
    take(JSON.parse(message.data));
    follower.lastEventAt = performance.now();
    // Nothing moved to get here; start at the reported pose.
    if (first) Object.assign(follower.shown, follower.target);
  };
  return follower;
}

// Follows /frames into the <img> image; state() says how old the latest frame is.
/** @param {HTMLImageElement} image */
export function followFrames(image) {
  /** @type {number | null} */
  let lastFrameAt = null;
  /** @type {string | null} */
  let lastFrameTs = null;
  new EventSource('/frames').onmessage = (message) => {
    const frame = JSON.parse(message.data);
    image.src = frame.image;
    lastFrameAt = performance.now();
    lastFrameTs = frame.ts ? String(frame.ts).slice(11, 23) : null;
  };
  return {
    /** @returns {FeedState | null} */
    state() {
      if (lastFrameAt === null) return null;
      const age = performance.now() - lastFrameAt;
      return age > STALE_AFTER_MS
        ? { text: 'No frame for ' + Math.round(age / 1000) + ' s', stale: true }
        : { text: 'i/cam' + (lastFrameTs ? ' at ' + lastFrameTs : ''), stale: false };
    },
  };
}

// The numbers of one reported pose, for the elements with these ids that a page has.
/** @param {PoseEvent} pose */
export function showPoseNumbers(pose) {
  const show = (/** @type {string} */ id, /** @type {string} */ text) => { const element = document.getElementById(id); if (element) element.textContent = text; };
  show('pan', pose.pan_deg.toFixed(1) + ' deg');
  show('tilt', pose.tilt_deg.toFixed(1) + ' deg');
  show('raw-pan', pose.pan === undefined ? '-' : pose.pan.toFixed(4));
  show('raw-tilt', pose.tilt === undefined ? '-' : pose.tilt.toFixed(4));
  show('ts', pose.ts ? String(pose.ts).slice(11, 23) : '-');
}

// Writes a state() result into element; leaves it alone while there is nothing to say.
/** @param {HTMLElement} element @param {FeedState | null} state */
export function showState(element, state) {
  if (!state) return;
  element.classList.toggle('stale', state.stale);
  element.textContent = state.text;
}
