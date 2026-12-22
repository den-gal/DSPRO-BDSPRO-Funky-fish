// @ts-check
// The round widgets: each is a small camera on one station of the moving factory, with its state. A click makes
// that station the big picture, alone; another click brings the factory back.
import * as THREE from 'three';
import { element } from './dom.js';
import { STATION_LAYERS } from './stations.js';

/** @import { Motion } from './motion.js' */
/** @import { OrderStatus } from './order_status.js' */
/** @import { Stage } from './stage.js' */
/** @import { Stations } from './stations.js' */
/** @typedef {{ station: string, camera: THREE.PerspectiveCamera, canvas: HTMLCanvasElement, button: HTMLButtonElement, word: HTMLElement, shown: string | null, drawnAt: number }} Widget */

/** Station, label, name in f/i/state/NAME. @type {[string, string, string][]} */
const WIDGETS = [
  ['HBW', 'Warehouse', 'hbw'],
  ['VGR', 'Gripper', 'vgr'],
  ['MPO', 'Oven, saw', 'mpo'],
  ['SLD', 'Sorting', 'sld'],
  ['DPS', 'Delivery', 'dso'],
];
const SIZE_PX = 92;
// From the front, high enough to look into a station.
const DIRECTION = new THREE.Vector3(-0.35, 0.85, 1);
// Small pictures need no full frame rate, and one per frame keeps the big one smooth.
const PAUSE_MS = 60;

export class Widgets {
  /** @param {Stage} stage @param {Stations} stations @param {Motion} motion @param {OrderStatus | null} order */
  constructor(stage, stations, motion, order) {
    this.stage = stage;
    this.stations = stations;
    this.motion = motion;
    this.order = order;
    /** The station that is the big picture. @type {string | null} */
    this.focused = null;
    /** @type {Widget[]} */
    this.all = [];
    const strip = element('widgets', HTMLElement);
    for (const [station, label] of WIDGETS) {
      const box = stations.boxes.get(station);
      if (!box) continue;
      const button = document.createElement('button');
      button.title = 'Show only this station';
      const canvas = document.createElement('canvas');
      const pixels = Math.round(SIZE_PX * stage.renderer.getPixelRatio());
      canvas.width = canvas.height = pixels;
      const name = document.createElement('span');
      name.textContent = label;
      const word = document.createElement('small');
      button.append(canvas, name, word);
      button.addEventListener('click', () => { this.focus(this.focused === station ? null : station); button.blur(); });
      strip.appendChild(button);

      const camera = new THREE.PerspectiveCamera(30, 1, 0.02, 10);
      const sphere = box.getBoundingSphere(new THREE.Sphere());
      // Inside the sphere: the corners of the box are empty at most stations, and more so round the gripper.
      const distance = (station === 'VGR' ? 0.62 : 0.74) * sphere.radius / Math.sin(THREE.MathUtils.degToRad(camera.fov / 2));
      camera.position.copy(sphere.center).addScaledVector(DIRECTION.clone().normalize(), distance);
      camera.lookAt(sphere.center);
      camera.layers.set(STATION_LAYERS[station]);
      camera.updateMatrixWorld();
      this.all.push({ station, camera, canvas, button, word, shown: null, drawnAt: 0 });
    }
    strip.hidden = this.all.length === 0;
    const toggle = element('show-widgets', HTMLInputElement);
    element('widgets-toggle', HTMLElement).hidden = strip.hidden;
    toggle.addEventListener('change', () => { strip.hidden = !toggle.checked; stage.resize(); });
    this.strip = strip;
    stage.beforeDraw = () => this.draw();
    // The strip takes room from the picture.
    stage.resize();
  }

  /** @param {string | null} station */
  focus(station) {
    this.focused = station;
    for (const widget of this.all) widget.button.classList.toggle('focused', widget.station === station);
    const box = station === null ? undefined : this.stations.boxes.get(station);
    this.stage.isolate(station === null || !box ? null : STATION_LAYERS[station]);
    if (box) this.stage.lookAtStation(box);
  }

  /** Call when the model moved. */
  update() {
    this.stations.sortPieces();
    this.showStates();
  }

  showStates() {
    const handMoved = this.motion.mode !== 'timeline';
    for (const [station, , topic] of WIDGETS) {
      const widget = this.all.find((other) => other.station === station);
      if (!widget) continue;
      // The recorded state while the recorded order is shown; else what the model does.
      const code = (handMoved ? undefined : this.order?.codeOf(topic, this.motion.time)) ?? (this.motion.isBusy(station) ? 2 : 1);
      const word = code === 2 ? 'Busy' : code === 0 ? 'Occupied' : 'Idle';
      if (widget.word.textContent === word) continue;
      widget.word.textContent = word;
      widget.button.dataset.state = word.toLowerCase();
    }
  }

  /** What a station looks like now, as a text to compare. @param {string} station */
  stateOf(station) {
    const joints = (this.motion.movers.jointsOf.get(station) ?? []).map((name) => this.motion.joints.value(name).toFixed(2));
    const layer = STATION_LAYERS[station];
    const place = new THREE.Vector3();
    for (const piece of this.stations.pieces) {
      let here = false;
      piece.traverse((node) => { here ||= node instanceof THREE.Mesh && node.layers.isEnabled(layer); });
      if (here) joints.push(...piece.getWorldPosition(place).toArray().map((value) => value.toFixed(4)));
    }
    return joints.join();
  }

  /** Draws the widget that waits longest among those that changed. The stage calls it before the big picture,
   * which then covers the corner of the canvas that this uses. */
  draw() {
    if (this.strip.hidden || document.body.classList.contains('bare')) return;
    const now = performance.now();
    for (const widget of [...this.all].sort((a, b) => a.drawnAt - b.drawnAt)) {
      if (now - widget.drawnAt < PAUSE_MS && widget.drawnAt) continue;
      const state = this.stateOf(widget.station);
      if (state === widget.shown) continue;
      this.stage.drawInto(widget.canvas, widget.camera, SIZE_PX);
      widget.shown = state;
      widget.drawnAt = now;
      // The others get their turn in the next frames, also if nothing moves any more.
      this.stage.invalidateNext();
      return;
    }
  }

  /** The pictures are old: a colour or a shown part changed. */
  redraw() {
    for (const widget of this.all) widget.shown = null;
    this.stage.invalidate();
  }
}
