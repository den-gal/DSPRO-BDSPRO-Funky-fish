// @ts-check
// The parts of the factory: the list in the side panel, and loading them one after the other.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { element } from './dom.js';
import { lightOf } from './room_light.js';

/** @import { Part } from './formats.js' */
/** @import { Stage } from './stage.js' */
/** @import { GLTF } from 'three/addons/loaders/GLTFLoader.js' */

/** @param {number} bytes */
function megabytes(bytes) { return bytes < 1e6 ? Math.ceil(bytes / 1e3) + ' kB' : (bytes / 1e6).toFixed(1) + ' MB'; }

/** @param {HTMLElement} row @returns {HTMLInputElement} */
function boxIn(row) { return /** @type {HTMLInputElement} */ (row.querySelector('input')); }

export class Parts {
  /** @param {Stage} stage */
  constructor(stage) {
    this.stage = stage;
    /** @type {Map<string, Part>} */
    this.byName = new Map();
    this.everyPart = element('every-part', HTMLInputElement);
    this.everyPart.addEventListener('change', () => {
      for (const part of this.byName.values()) {
        boxIn(part.row).checked = this.everyPart.checked;
        if (part.object) part.object.visible = this.everyPart.checked;
      }
      stage.invalidate();
    });
  }

  /** The box around these parts, as far as they are loaded. @param {Iterable<string>} names */
  boxOf(names) {
    const box = new THREE.Box3();
    for (const name of names) {
      const part = this.byName.get(name);
      if (part?.box) box.union(part.box);
    }
    return box;
  }

  /** @param {Part} part */
  list(part) {
    const { row } = part;
    row.innerHTML = '<input type="checkbox" checked disabled><span></span><span class="size"></span>';
    /** @type {HTMLElement} */ (row.querySelector('span')).textContent = part.name;
    row.title = part.file + (part.drawn_by ? ', drawn by ' + part.drawn_by : '');
    boxIn(row).addEventListener('change', () => {
      if (part.object) part.object.visible = boxIn(row).checked;
      // The box above the list: ticked, empty, or neither when only some parts are shown.
      const shown = [...this.byName.values()].filter((other) => boxIn(other.row).checked).length;
      this.everyPart.checked = shown > 0;
      this.everyPart.indeterminate = shown > 0 && shown < this.byName.size;
      this.stage.invalidate();
    });
    element('parts', HTMLElement).appendChild(row);
  }

  /** @param {Part} part @param {string} text */
  showState(part, text, className = '') {
    const size = /** @type {HTMLElement} */ (part.row.querySelector('.size'));
    size.textContent = text;
    size.className = 'size ' + className;
  }

  /** @param {Part} part @param {GLTF} gltf */
  place(part, gltf) {
    const object = new THREE.Group();
    // Not the part's name: that belongs to the root node in its file, which hand-overs and hoses address.
    object.name = 'part ' + part.name;
    object.position.fromArray(part.translation ?? [0, 0, 0]);
    object.quaternion.fromArray(part.rotation ?? [0, 0, 0, 1]);
    object.add(gltf.scene);
    this.stage.surfaces?.cover(object);
    this.stage.detail.follow(object);
    object.visible = boxIn(part.row).checked;
    this.stage.loaded.add(object);
    object.updateMatrixWorld(true);
    part.object = object;
    part.box = new THREE.Box3().setFromObject(object);
    // Else it would only take its share in a still picture that has begun without it.
    this.stage.invalidate();
  }

  /**
   * Loads every part of assembly.json, light ones first. onPart hears of each part that is in the scene.
   * @param {(part: Part) => void} onPart
   * @returns {Promise<string[] | null>} what is not shown; null without a list of parts
   */
  async load(onPart) {
    const text = element('loading-text', HTMLElement);
    const bar = /** @type {HTMLElement} */ (document.querySelector('#bar div'));
    const response = await fetch('/factory/assembly.json');
    if (!response.ok) {
      text.textContent = 'No list of parts: assets/factory_24v/assembly.json is missing';
      return null;
    }
    for (const entry of (await response.json()).parts) {
      /** @type {Part} */
      const part = { ...entry, url: '/factory/' + entry.file, bytes: null, row: document.createElement('label') };
      this.byName.set(part.name, part);
      this.list(part);
    }

    // The sizes first, so that the light parts appear at once and the heavy stations last.
    const all = [...this.byName.values()];
    await Promise.all(all.map(async (part) => {
      const head = await fetch(part.url, { method: 'HEAD' }).catch(() => null);
      if (head?.ok) part.bytes = Number(head.headers.get('Content-Length'));
    }));
    const missing = all.filter((part) => part.bytes === null);
    for (const part of missing) this.showState(part, 'missing', 'missing');
    const queue = all.flatMap((part) => (part.bytes === null ? [] : [{ part, bytes: part.bytes }])).sort((a, b) => a.bytes - b.bytes);
    const total = queue.reduce((sum, { bytes }) => sum + bytes, 0);
    for (const { part, bytes } of queue) this.showState(part, megabytes(bytes));

    // The server sends the parts with traced light of optimise.sh where they exist; those are meshopt-compressed.
    const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
    /** @type {string[]} */
    const without = [];
    try {
      this.stage.takeLight(lightOf(this.stage.renderer, await loader.loadAsync('/factory/parts/light.glb')));
    } catch (error) {
      // The colours lie beside the light, so without it everything is grey.
      console.warn('Without traced light', error);
      without.push('light and colours (light.glb)');
    }
    let done = 0;
    /** @type {Part[]} */
    const failed = [];
    for (const [index, { part, bytes }] of queue.entries()) {
      text.textContent = `Loading ${part.name} (${index + 1} of ${queue.length}), ${megabytes(done)} of ${megabytes(total)}`;
      this.showState(part, '0 %', 'loading');
      try {
        const gltf = await loader.loadAsync(part.url, (progress) => {
          bar.style.width = (100 * (done + progress.loaded) / total).toFixed(1) + '%';
          this.showState(part, Math.round(100 * progress.loaded / bytes) + ' %', 'loading');
        });
        this.place(part, gltf);
        this.showState(part, megabytes(bytes));
        boxIn(part.row).disabled = false;
        onPart(part);
      } catch (error) {
        console.error(part.name, error);
        failed.push(part);
        this.showState(part, 'failed', 'missing');
      }
      done += bytes;
      bar.style.width = (100 * done / total).toFixed(1) + '%';
      // Parsing a station blocks the page for a moment; let it draw what is there before the next one.
      await new Promise((resolve) => requestAnimationFrame(resolve));
    }
    const absent = [...without, ...missing.map((part) => `${part.name} (${part.file} missing)`), ...failed.map((part) => `${part.name} (${part.file} unreadable)`)];
    text.textContent = `${queue.length - failed.length} of ${all.length} parts, ${megabytes(total)}` + (absent.length ? `; ${absent.length} not shown` : '');
    return absent;
  }
}
