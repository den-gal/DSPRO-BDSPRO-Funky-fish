// @ts-check
// The page of the whole factory: puts the stage, the parts, the motion and the panels together.
import * as THREE from 'three';
import { applyPose, findJoints, followFrames, followPose, showPoseNumbers, showState } from '../station_pose.js';
import { Hoses, Joints, Player } from '../joint_player.js';
import { element } from './dom.js';
import { Motion } from './motion.js';
import { OrderStatus } from './order_status.js';
import { joinOrders, rackAt, waitingTimeline } from './orders.js';
import { Parts } from './parts.js';
import { Rack } from './rack.js';
import { Stage } from './stage.js';
import { CAMERA_STATION, STATIONS } from './station_names.js';
import { Stations } from './stations.js';
import { Widgets } from './widgets.js';

/** @import { JointsFile, OrderBook, Part, Timeline } from './formats.js' */
/** @import { Homes } from '../joint_player.js' */
/** @import { Order } from './orders.js' */

// The buttons of "Try a move": the label and the name of a move (moves.js).
const TRY_MOVES = [
  ['Gripper: warehouse', 'gripper hbw'],
  ['Gripper: oven', 'gripper mpo'],
  ['Gripper: sorting', 'gripper sld_red'],
  ['Gripper: delivery', 'gripper dps_out'],
  ['Crane: A1', 'crane slot_A1'],
  ['Crane: C3', 'crane slot_C3'],
  ['Oven: open', 'oven open'],
  ['Oven: close', 'oven close'],
  ['Belt: run', 'belt run'],
  ['Belt: stop', 'belt stop'],
];
const TRAY_PART = 'BASE';
// A page packed into one file (pack_page.py) has no address with options, so it brings its own.
const query = new URLSearchParams(document.body.dataset.options ?? '');
for (const [name, value] of new URLSearchParams(location.search)) query.set(name, value);

const stage = new Stage(element('side', HTMLElement), element('widgets', HTMLElement), element('lens', HTMLElement));
const parts = new Parts(stage);
const pose = followPose(showPoseNumbers);
const frames = followFrames(element('frame', HTMLImageElement));
const poseIsLive = () => pose.lastEventAt !== null || pose.fixedFromAddress;

/** @type {Motion | null} */
let motion = null;
/** @type {Hoses | null} */
let hoses = null;
const order = new OrderStatus();
/** @type {Rack | null} */
let rack = null;
/** @type {Widgets | null} */
let widgets = null;
/** The camera joints without joints.json. @type {ReturnType<typeof findJoints>} */
let cameraOnly = null;

// --- The panels --------------------------------------------------------------

const lensToggle = element('show-lens', HTMLInputElement);
const occlusionToggle = element('ao', HTMLInputElement);
const shadowToggle = element('shadows', HTMLInputElement);
const exposure = element('exposure', HTMLInputElement);
const lensBlock = element('lens-block', HTMLElement);
const panelsButton = element('panels', HTMLButtonElement);
if (query.get('ao') === '0') occlusionToggle.checked = false;
if (query.get('lens') === '0') lensToggle.checked = false;
exposure.value = query.get('exposure') ?? exposure.value;
stage.setExposure(Number(exposure.value));
stage.setOcclusion(occlusionToggle.checked);
lensBlock.hidden = true;

function showLens() {
  const wanted = lensToggle.checked && stage.overlay !== null;
  lensBlock.hidden = !wanted;
  // Without the panels there is no box to draw into.
  stage.showLens(wanted && !document.body.classList.contains('bare'));
}
lensToggle.addEventListener('change', showLens);
occlusionToggle.addEventListener('change', () => stage.setOcclusion(occlusionToggle.checked));
shadowToggle.addEventListener('change', () => stage.setShadows(shadowToggle.checked));
exposure.addEventListener('input', () => stage.setExposure(Number(exposure.value)));
element('lens', HTMLElement).addEventListener('click', () => {
  element('camera', HTMLElement).classList.toggle('large');
  stage.invalidate();
});

for (const { part: name, label, title } of STATIONS) {
  const button = document.createElement('button');
  button.textContent = label;
  button.title = `${title} (${name})`;
  button.dataset.part = name;
  button.disabled = true;
  button.addEventListener('click', () => {
    const box = parts.boxOf([name]);
    if (box.isEmpty()) return;
    widgets?.focus(null);
    stage.lookAtStation(box);
  });
  element('stations', HTMLElement).appendChild(button);
}
element('overview', HTMLElement).addEventListener('click', () => {
  widgets?.focus(null);
  stage.lookAtWhole(parts.boxOf([TRAY_PART]), true);
});

panelsButton.addEventListener('click', () => {
  const bare = document.body.classList.toggle('bare');
  panelsButton.textContent = bare ? 'Show controls' : 'Hide controls';
  // Without focus, so that the space bar goes on to play and pause.
  panelsButton.blur();
  showLens();
  // The side panel takes room from the picture only while it is there.
  stage.resize();
});
window.addEventListener('keydown', (event) => {
  if (event.ctrlKey || event.metaKey || event.altKey || event.repeat) return;
  if (event.key.toLowerCase() === 'h') panelsButton.click();
  if (event.key === 'Escape' && widgets?.focused) element('overview', HTMLElement).click();
  // A focused button or box takes the space bar itself.
  const focused = event.target instanceof Element && event.target.closest('button, summary, select, input:not([type=range])');
  if (event.key === ' ' && !focused) {
    playButton.click();
    event.preventDefault();
  }
});

// --- Playing and moving --------------------------------------------------------

const playButton = element('play', HTMLButtonElement);
const scrub = element('scrub', HTMLInputElement);
const speed = element('speed', HTMLSelectElement);
const loop = element('loop', HTMLInputElement);
playButton.addEventListener('click', () => {
  if (motion?.playing) motion.pause(); else motion?.play();
});
scrub.addEventListener('input', () => motion?.seek(Number(scrub.value)));

function showTransport() {
  if (!motion?.player) return;
  playButton.textContent = motion.playing ? 'Pause' : 'Play';
  scrub.value = String(motion.time);
  element('clock', HTMLElement).textContent = motion.time.toFixed(1) + ' / ' + motion.duration.toFixed(1) + ' s';
  order.show(motion.time, motion.mode !== 'timeline');
  rack?.show(rackAt(queue, motion.time));
}

/** @param {Motion} started */
function listMoves(started) {
  const list = element('moves', HTMLElement);
  /** @param {string} label @param {() => void} run */
  const add = (label, run) => {
    const button = document.createElement('button');
    button.textContent = label;
    button.addEventListener('click', run);
    list.appendChild(button);
    return button;
  };
  add('Everything idle', () => started.idle({ speed: Number(speed.value) })).className = 'wide';
  for (const [label, name] of TRY_MOVES) {
    if (started.moves[name]) add(label, () => started.run(name, { speed: Number(speed.value) }));
  }
  element('moves-block', HTMLElement).hidden = false;
}

// --- Loading -------------------------------------------------------------------

/** @param {Part} part */
function onPart(part) {
  if (part.name === CAMERA_STATION && part.object) {
    cameraOnly = findJoints(part.object);
    const mount = part.object.getObjectByName('optical_centre');
    if (mount) stage.mountLens(mount);
    showLens();
  }
  /** @type {HTMLButtonElement | null} */
  const button = document.querySelector(`#stations button[data-part="${part.name}"]`);
  if (button) button.disabled = false;
  if (part.name === TRAY_PART && !stage.userMoved) stage.lookAtWhole(parts.boxOf([TRAY_PART]), false);
  stage.fitShadow(parts.boxOf(parts.byName.keys()));
}

/** Joints once every part is loaded, then what the address asks for; what is missing for them.
 * @returns {Promise<string[]>} */
async function startMotion() {
  const response = await fetch('/factory/joints.json');
  if (!response.ok) {
    // Only here: Joints below takes the pose of the file as the rest pose.
    applyPose(cameraOnly, pose.shown);
    return [];
  }
  /** @type {JointsFile} */
  const file = await response.json();
  /** @type {string[]} */
  const problems = [];
  const joints = new Joints(file, stage.loaded);
  if (joints.missing.length) problems.push('joints not in the model: ' + joints.missing.join(', '));
  hoses = new Hoses(stage.loaded);
  problems.push(...hoses.problems);
  motion = new Motion(file, joints, null);
  widgets = new Widgets(stage, new Stations(parts, stage.loaded, stage.lights), motion, order);
  if (joints.byName.size) listMoves(motion);
  problems.push(...await startOrders(file, joints, motion));
  return problems;
}

/** The orders in the order of the clicks; empty while no order or another timeline is shown. @type {Order[]} */
let queue = [];

/** The timeline or the orders of the address, and the panel that makes orders; what is missing.
 * @param {JointsFile} file @param {Joints} joints @param {Motion} started @returns {Promise<string[]>} */
async function startOrders(file, joints, started) {
  /** @type {string[]} */
  const problems = [];
  /** @type {Homes} */
  const homes = new Map();
  /** @param {string} name */
  const read = async (name) => {
    const answer = await fetch('/timelines/' + encodeURIComponent(name) + '.json');
    return answer.ok ? answer.json() : null;
  };

  /** @param {Timeline} timeline @param {Order[]} orders */
  const show = (timeline, orders) => {
    const player = new Player(timeline, joints, stage.loaded, stage.loaded, homes);
    problems.push(...player.problems);
    queue = orders;
    started.setPlayer(player);
    order.follow(timeline.recorded?.states ?? []);
    rack?.follow(timeline);
    scrub.max = String(player.duration);
    element('transport', HTMLElement).hidden = player.duration === 0;
    // Starting again would fill the rack.
    element('loop-toggle', HTMLElement).hidden = orders.length > 0;
    hoses?.update();
    widgets?.update();
    stage.shadowsChanged();
  };

  /** @type {OrderBook | null} */
  const book = await read('orders');
  /** @param {string} slot */
  const addOrder = (slot) => {
    if (!book || !rack || queue.some((other) => other.slot === slot)) return;
    const { timeline, orders } = joinOrders([...queue, { slot, colour: rack.colourOf(slot) }], file.joints, book);
    const first = queue.length === 0;
    // Somebody who paused the queue, or went back in it, goes on from there.
    const waiting = started.mode !== 'timeline' || started.time >= started.duration;
    show(timeline, orders);
    if (first) started.seek(0);
    if (first || waiting) started.play();
  };
  rack = new Rack(stage.loaded, {
    onOrder: addOrder,
    onReset: () => { show(waitingTimeline(file), []); started.pause(); started.seek(0); },
    onPaint: () => widgets?.redraw(),
  });
  rack.canOrder = book !== null;

  const name = query.get('timeline');
  const wishes = (query.get('orders') ?? '').toUpperCase().split(',').map((slot) => slot.trim()).filter(Boolean);
  /** @type {Timeline | null} */
  const timeline = name && !wishes.length ? await read(name) : null;
  if (name && !wishes.length && !timeline) problems.push('no timeline ' + name);
  show(timeline ?? waitingTimeline(file), []);
  for (const slot of wishes) {
    if (book?.orders[slot] && !queue.some((other) => other.slot === slot)) addOrder(slot);
    else problems.push('no order ' + slot);
  }
  started.seek(Number(query.get('t') ?? 0));
  started.playing = query.get('play') !== '0' && started.duration > 0;
  return problems;
}

async function start() {
  const absent = await parts.load(onPart);
  if (absent === null) return;
  const notice = element('notice', HTMLElement);
  notice.textContent = absent.length ? 'Not shown: ' + absent.join(', ') : '';
  if (!stage.userMoved) stage.lookAtWhole(parts.boxOf([TRAY_PART]), false);
  const station = query.get('station');
  if (station && !parts.boxOf([station]).isEmpty()) stage.lookAtStation(parts.boxOf([station]), false);
  const problems = await startMotion();
  if (problems.length) notice.textContent = (notice.textContent ? notice.textContent + '. ' : '') + problems.join(', ');
  if (!absent.length || motion?.player) setTimeout(() => element('loading', HTMLElement).classList.add('done'), 1500);
  // For a headless browser that takes a screenshot: everything that will be drawn is there.
  document.body.dataset.loaded = 'true';
}

// --- Every frame -----------------------------------------------------------------

/** The real camera, if there is a position from it; true if the model moved. @param {number} seconds */
function followCamera(seconds) {
  const shownMoved = pose.step(seconds);
  if (!poseIsLive()) return false;
  if (!motion) {
    if (shownMoved) applyPose(cameraOnly, pose.shown);
    return shownMoved;
  }
  return motion.followCamera(pose.target);
}

const clock = new THREE.Clock();
stage.renderer.setAnimationLoop(() => {
  const seconds = Math.min(clock.getDelta(), 0.1);
  let modelMoved = followCamera(seconds);
  if (motion) {
    motion.loop = loop.checked && queue.length === 0;
    modelMoved = motion.step(seconds, Number(speed.value)) || modelMoved;
    if (modelMoved) {
      hoses?.update();
      widgets?.update();
    }
    showTransport();
  }
  showState(element('state', HTMLElement), pose.state());
  showState(element('frame-state', HTMLElement), frames.state());
  stage.frame(seconds, modelMoved);
});

start().catch((error) => {
  console.error(error);
  element('loading-text', HTMLElement).textContent = 'Loading failed: ' + error.message;
});
