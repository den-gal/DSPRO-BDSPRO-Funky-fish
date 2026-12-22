// @ts-check
// Which colour lies in which slot of the warehouse. Only the material of a puck changes: its node keeps its
// name, because timelines address it. The puck that the timeline moves keeps its colour, which decides its bin.
import * as THREE from 'three';
import { element } from './dom.js';

const PUCK_NAME = /^workpiece_([A-C][1-3])_(white|red|blue)$/;
/** @type {Record<string, string>} */
const PUCK_COLOURS = { white: '#f4f4f1', red: '#c4231f', blue: '#1f57b5' };

/**
 * @param {THREE.Object3D} root
 * @param {Set<string>} moving names of the nodes that a timeline moves
 * @param {() => void} onChange
 */
export function startRack(root, moving, onChange) {
  /** @type {Record<string, THREE.Material | THREE.Material[]>} */
  const materials = {};
  /** @type {Map<string, { meshes: THREE.Mesh[], colour: string, first: string, locked: boolean, button: HTMLButtonElement }>} */
  const rack = new Map();
  /** @type {string | null} */
  let picked = null;

  root.traverse((node) => {
    const [, slot, colour] = PUCK_NAME.exec(node.name) ?? [];
    if (!slot) return;
    /** @type {THREE.Mesh[]} */
    const meshes = [];
    node.traverse((child) => { if (child instanceof THREE.Mesh) meshes.push(child); });
    if (meshes.length) materials[colour] ??= meshes[0].material;
    rack.set(slot, { meshes, colour, first: colour, locked: moving.has(node.name), button: document.createElement('button') });
  });
  element('rack-block', HTMLElement).hidden = rack.size === 0;

  function show() {
    for (const [slot, place] of rack) {
      for (const mesh of place.meshes) mesh.material = materials[place.colour];
      /** @type {HTMLElement} */ (place.button.querySelector('i')).style.background = PUCK_COLOURS[place.colour];
      place.button.classList.toggle('picked', slot === picked);
    }
    onChange();
  }

  for (const [slot, place] of [...rack].sort(([a], [b]) => a.localeCompare(b))) {
    const { button } = place;
    button.innerHTML = '<i></i><span></span>';
    /** @type {HTMLElement} */ (button.querySelector('span')).textContent = slot;
    button.disabled = place.locked;
    button.title = place.locked ? 'The order takes this one, so it stays' : 'Swap with another place';
    button.addEventListener('click', () => {
      const other = picked === null ? undefined : rack.get(picked);
      if (!other) {
        picked = slot;
      } else {
        // The same place twice swaps nothing and lets go.
        [other.colour, place.colour] = [place.colour, other.colour];
        picked = null;
      }
      show();
    });
    element('rack', HTMLElement).appendChild(button);
  }
  element('rack-shuffle', HTMLElement).addEventListener('click', () => {
    const free = [...rack.values()].filter((place) => !place.locked);
    // Fisher-Yates over the colours that are there, so it stays three of each.
    for (let i = free.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [free[i].colour, free[j].colour] = [free[j].colour, free[i].colour];
    }
    picked = null;
    show();
  });
  element('rack-reset', HTMLElement).addEventListener('click', () => {
    for (const place of rack.values()) place.colour = place.first;
    picked = null;
    show();
  });
  show();
}
