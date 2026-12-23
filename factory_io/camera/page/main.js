// @ts-check
// The page of the whole factory: puts the stage, the parts, the motion and the panels together.
import * as THREE from 'three';
import { applyPose, findJoints, followFrames, followPose, showPoseNumbers, showState } from '../station_pose.js';
import { Hoses, Joints, Player } from '../joint_player.js';
import { answerPictures, askVirtualCamera, jpegOf, pauseBeforeRetry } from './camera_picture.js';
import { element, numberIn } from './dom.js';
import { LiveFactory, askFactory } from './live_factory.js';
import { Motion } from './motion.js';
import { OrderStatus } from './order_status.js';
import { OrderQueue } from './order_queue.js';
import { rackAt } from './orders.js';
import { Parts } from './parts.js';
import { Rack } from './rack.js';
import { Stage } from './stage.js';
import { CAMERA_STATION, STATIONS } from './station_names.js';
import { Stations } from './stations.js';
import { Widgets } from './widgets.js';

/** @import { JointsFile, OrderBook, Part, Timeline } from './formats.js' */
/** @import { Homes } from '../joint_player.js' */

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
// Between two pictures of the virtual camera while the page is hidden.
const LONGEST_HIDDEN_STEP_S = 1;
// A page packed into one file (pack_page.py) has no address with options, so it brings its own.
const query = new URLSearchParams(document.body.dataset.options ?? '');
for (const [name, value] of new URLSearchParams(location.search)) query.set(name, value);

const stage = new Stage(element('side', HTMLElement), element('widgets', HTMLElement), element('camera', HTMLElement), element('lens', HTMLElement));
const parts = new Parts(stage);
/** The factory in Python that this page shows, if there is one. */
const live = new LiveFactory();
const pose = followPose((event) => {
  showPoseNumbers(event);
  if (event.factory) live.take(event.factory);
});
const frameImage = element('frame', HTMLImageElement);
const frames = followFrames(frameImage);
frameImage.addEventListener('load', () => { if (!document.hidden) stage.matchFrame(frameImage).catch(console.error); });
const poseIsLive = () => pose.lastEventAt !== null || pose.fixedFromAddress;

/** @type {Motion | null} */
let motion = null;
/** @type {Hoses | null} */
let hoses = null;
const order = new OrderStatus();
/** @type {OrderQueue | null} */
let queue = null;
/** @type {Rack | null} */
let rack = null;
/** @type {Widgets | null} */
let widgets = null;
/** The camera joints without joints.json. @type {ReturnType<typeof findJoints>} */
let cameraOnly = null;

// --- The panels --------------------------------------------------------------

const lensToggle = element('show-lens', HTMLInputElement);
const quality = element('quality', HTMLSelectElement);
const exposure = element('exposure', HTMLInputElement);
const lensBlock = element('lens-block', HTMLElement);
const panelsButton = element('panels', HTMLButtonElement);
quality.value = query.get('quality') ?? quality.value;
if (query.get('lens') === '0') lensToggle.checked = false;
exposure.value = query.get('exposure') ?? exposure.value;
stage.setExposure(Number(exposure.value));
const setQuality = () => stage.setQuality(/** @type {import('./effort.js').Quality} */ (quality.value));
setQuality();
lensBlock.hidden = true;

function showLens() {
  const wanted = lensToggle.checked && stage.overlay !== null;
  lensBlock.hidden = !wanted;
  // Without the panels there is no box to draw into.
  stage.showLens(wanted && !document.body.classList.contains('bare'));
}
lensToggle.addEventListener('change', showLens);
quality.addEventListener('change', setQuality);
exposure.addEventListener('input', () => stage.setExposure(Number(exposure.value)));
const online = element('online', HTMLInputElement);
if (query.get('online') === '0') online.checked = false;
stage.setOnline(online.checked);
online.addEventListener('change', () => stage.setOnline(online.checked));
element('lens', HTMLElement).addEventListener('click', () => {
  element('camera', HTMLElement).classList.toggle('large');
  stage.resize();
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
  // The panels take room from the picture only while they are there.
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
  rack?.show(rackAt(queue?.orders ?? [], motion.time));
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
  widgets = new Widgets(stage, new Stations(parts, stage.loaded), motion, order);
  if (joints.byName.size) listMoves(motion);
  problems.push(...await startOrders(file, joints, motion));
  return problems;
}

/** The timeline or the orders of the address, and the panel that makes orders; what is missing.
 * @param {JointsFile} file @param {Joints} joints @param {Motion} started @returns {Promise<string[]>} */
async function startOrders(file, joints, started) {
  /** @type {string[]} */
  const problems = [];
  /** @param {string} name */
  const read = async (name) => {
    const answer = await fetch('/timelines/' + encodeURIComponent(name) + '.json');
    return answer.ok ? answer.json() : null;
  };
  /** @type {OrderBook | null} */
  const book = await read('orders');
  if (!book) problems.push('timelines/orders.json is missing, so nothing can be ordered');
  /** @type {Homes} */
  const homes = new Map();
  const orders = new OrderQueue(file, book, started, (timeline) => new Player(timeline, joints, stage.loaded, stage.loaded, homes), (timeline, player) => {
    problems.push(...player.problems);
    order.follow(timeline.recorded?.states ?? []);
    rack?.follow(timeline);
    scrub.max = String(player.duration);
    element('transport', HTMLElement).hidden = player.duration === 0;
    // Starting again would fill the rack.
    element('loop-toggle', HTMLElement).hidden = orders.orders.length > 0;
    hoses?.update();
    widgets?.update();
    stage.invalidate();
  });
  queue = orders;
  rack = book && new Rack(stage.loaded, book, {
    onOrder: (slot, colour) => {
      if (live.on) return ask({ do: 'order', slot, colour });
      try {
        orders.add(slot, colour);
        showNotice('');
      } catch (error) {
        showNotice(`${slot} cannot be ordered: ${error instanceof Error ? error.message : error}`);
      }
    },
    onReset: () => {
      if (live.on) return ask({ do: 'reset' });
      orders.reset();
      showNotice('');
    },
    onPaint: () => widgets?.redraw(),
  });

  orders.reset();
  // The factory in Python says what runs, not the address.
  if (live.on) return problems;
  const name = query.get('timeline');
  const wishes = (query.get('orders') ?? '').toUpperCase().split(',').map((slot) => slot.trim()).filter(Boolean);
  if (wishes.length) {
    for (const slot of wishes) {
      try { orders.add(slot, rack?.colourOf(slot) ?? ''); } catch (error) { problems.push(String(error)); }
    }
  } else if (name) {
    /** @type {Timeline | null} */
    const timeline = await read(name);
    if (timeline) orders.play(timeline); else problems.push('no timeline ' + name);
  }
  started.seek(numberIn(query, 't') ?? 0);
  if (query.get('play') === '0') started.pause();
  return problems;
}

/** @param {Parameters<typeof askFactory>[0]} request */
function ask(request) {
  askFactory(request).then(showNotice, () => showNotice('The factory is not there.'));
}

/** @param {string} text what the page could not do; '' if there is nothing to say */
function showNotice(text) { element('notice', HTMLElement).textContent = text; }

async function start() {
  const absent = await parts.load(onPart);
  if (absent === null) return;
  stage.partsAreThere();
  const missing = absent.length ? ['Not shown: ' + absent.join(', ')] : [];
  showNotice(missing.join());
  if (!stage.userMoved) stage.lookAtWhole(parts.boxOf([TRAY_PART]), false);
  const station = query.get('station');
  if (station && !parts.boxOf([station]).isEmpty()) stage.lookAtStation(parts.boxOf([station]), false);
  const problems = await startMotion();
  showNotice([...missing, ...problems].join('. '));
  if (!absent.length || motion?.player) setTimeout(() => element('loading', HTMLElement).classList.add('done'), 1500);
  // For a headless browser that takes a screenshot: everything that will be drawn is there.
  document.body.dataset.loaded = 'true';
  sendPictures().catch((error) => {
    console.error(error);
    showNotice('The virtual camera gets no picture: ' + error.message);
  });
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

/** Shows the factory in Python as it is now. The page decides nothing here. */
function followFactory() {
  if (!motion || !queue || !live.view) return;
  const changed = live.changes();
  if (changed.orders) {
    document.body.classList.add('live');
    rack?.paint(live.view.rack);
    queue.follow(live.view.orders);
  }
  if (changed.orders || changed.states) {
    order.follow(live.view.states.map((state) => /** @type {const} */ ([0, ...state])), 'States as the virtual factory has them now. Its messages tell them later.');
    widgets?.showStates();
  }
  motion.follow(live.time());
}

/** Moves the model on by this time; true if it moved. @param {number} seconds */
function advance(seconds) {
  followFactory();
  let modelMoved = followCamera(seconds);
  if (motion) {
    motion.loop = loop.checked && !queue?.orders.length;
    modelMoved = motion.step(seconds, Number(speed.value)) || modelMoved;
    if (modelMoved) {
      hoses?.update();
      widgets?.update();
    }
    showTransport();
  }
  return modelMoved;
}

const clock = new THREE.Clock();

/** The pictures of a virtual camera that asks for them, as long as the page is open. */
async function sendPictures() {
  const draw = async () => {
    // A hidden page has no frames, but its factory must go on: the virtual camera still sees it.
    if (document.hidden && advance(Math.min(clock.getDelta(), LONGEST_HIDDEN_STEP_S))) stage.invalidate();
    return jpegOf(await stage.lensPicture());
  };
  if (await answerPictures({ ask: askVirtualCamera, draw, pause: pauseBeforeRetry }) === 'replaced') {
    showNotice('Another page gives the virtual camera its picture now. Reload this one to take over.');
  }
}

stage.renderer.setAnimationLoop(() => {
  const seconds = Math.min(clock.getDelta(), 0.1);
  const modelMoved = advance(seconds);
  showState(element('state', HTMLElement), pose.state());
  showState(element('frame-state', HTMLElement), frames.state());
  stage.frame(seconds, modelMoved);
});

start().catch((error) => {
  console.error(error);
  element('loading-text', HTMLElement).textContent = 'Loading failed: ' + error.message;
});
