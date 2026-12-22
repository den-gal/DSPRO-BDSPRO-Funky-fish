// @ts-check
// The panel of the warehouse: a click on a slot orders the puck in it. With the switch "Swap colours" a click
// paints pucks instead. Only the material of a puck changes then: its node keeps its name, because timelines
// address it, and the order is told the colour that is shown.
import * as THREE from 'three';
import { element } from './dom.js';

/** @import { Slot } from './orders.js' */
/** @import { OrderBook, Timeline } from './formats.js' */
/** @typedef {{ meshes: THREE.Mesh[], colour: string, first: string, locked: boolean, button: HTMLButtonElement }} Place */

/** The slot and the colour in the name of a puck. */
const PUCK_NAME = /^workpiece_([^_]+)_([^_]+)$/;
/** @type {Record<string, string>} */
const PUCK_COLOURS = { white: '#f4f4f1', red: '#c4231f', blue: '#1f57b5' };
// The rack as somebody sees it who stands at the crane, looking at the open side of the rack.
const SLOTS_FROM_THE_CRANE = ['A3', 'A2', 'A1', 'B3', 'B2', 'B1', 'C3', 'C2', 'C1'];
/** @type {Slot} */
const UNTOUCHED = { state: 'full', place: 0, delivered: false };

export class Rack {
  /**
   * @param {THREE.Object3D} root
   * @param {OrderBook} book says which slots and colours there are
   * @param {{ onOrder: (slot: string, colour: string) => void, onReset: () => void, onPaint: () => void }} listeners
   */
  constructor(root, book, { onOrder, onReset, onPaint }) {
    this.onPaint = onPaint;
    /** @type {Record<string, THREE.Material | THREE.Material[]>} */
    this.materials = {};
    /** @type {Map<string, Place>} */
    this.places = new Map();
    /** The first of two places to swap. @type {string | null} */
    this.picked = null;
    /** @type {Map<string, Slot>} */
    this.slots = new Map();
    this.swap = element('rack-swap', HTMLInputElement);
    this.original = element('rack-original', HTMLButtonElement);

    root.traverse((node) => {
      const [, slot, colour] = PUCK_NAME.exec(node.name) ?? [];
      if (!book.orders[slot]?.[colour]) return;
      /** @type {THREE.Mesh[]} */
      const meshes = [];
      node.traverse((child) => { if (child instanceof THREE.Mesh) meshes.push(child); });
      if (meshes.length) this.materials[colour] ??= meshes[0].material;
      this.places.set(slot, { meshes, colour, first: colour, locked: false, button: document.createElement('button') });
    });
    element('rack-block', HTMLElement).hidden = this.places.size === 0;
    for (const slot of SLOTS_FROM_THE_CRANE) {
      const place = this.places.get(slot);
      if (!place) continue;
      const { button } = place;
      button.dataset.slot = slot;
      button.innerHTML = '<i></i><span></span><small></small>';
      /** @type {HTMLElement} */ (button.querySelector('span')).textContent = slot;
      button.addEventListener('click', () => {
        // Without focus, so that the space bar goes on to play and pause.
        button.blur();
        if (this.swap.checked) this.pick(slot, place); else onOrder(slot, place.colour);
      });
      element('rack', HTMLElement).appendChild(button);
    }
    this.swap.addEventListener('change', () => { this.picked = null; this.draw(); });
    element('rack-shuffle', HTMLElement).addEventListener('click', () => this.shuffle());
    this.original.addEventListener('click', () => this.paintAsItWas());
    element('rack-reset', HTMLElement).addEventListener('click', onReset);
    this.draw();
  }

  /** @param {string} slot */
  colourOf(slot) { return this.places.get(slot)?.colour ?? ''; }

  /** Another timeline: the pucks that it moves keep their colour, which decides their bin. @param {Timeline} timeline */
  follow(timeline) {
    const moved = new Set((timeline.slot_changes ?? []).map(([, slot]) => slot));
    for (const [slot, place] of this.places) place.locked = moved.has(slot);
    this.picked = null;
    this.draw();
  }

  /** What is in the slots now. @param {Map<string, Slot>} slots */
  show(slots) {
    const same = slots.size === this.slots.size && [...slots].every(([slot, now]) => {
      const before = this.slots.get(slot);
      return before?.state === now.state && before.place === now.place && before.delivered === now.delivered;
    });
    this.slots = slots;
    if (!same) this.draw();
  }

  /** @param {string} slot @param {Place} place */
  pick(slot, place) {
    const other = this.picked === null ? undefined : this.places.get(this.picked);
    this.picked = other ? null : slot;
    // The same place twice swaps nothing and lets go.
    if (other) [other.colour, place.colour] = [place.colour, other.colour];
    this.repaint();
  }

  /** The pucks of a factory that runs elsewhere. @param {Record<string, string>} colours */
  paint(colours) {
    for (const [slot, place] of this.places) if (this.materials[colours[slot]]) place.colour = colours[slot];
    this.repaint();
  }

  shuffle() {
    const free = [...this.places.values()].filter((place) => !place.locked);
    // Fisher-Yates over the colours that are there, so it stays three of each.
    for (let i = free.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [free[i].colour, free[j].colour] = [free[j].colour, free[i].colour];
    }
    this.picked = null;
    this.repaint();
  }

  /** Only for all of them together: with one puck left out, there would be more of one colour and less of another. */
  paintAsItWas() {
    if (this.someLocked) return;
    for (const place of this.places.values()) place.colour = place.first;
    this.picked = null;
    this.repaint();
  }

  get someLocked() { return [...this.places.values()].some((place) => place.locked); }

  repaint() {
    for (const place of this.places.values()) for (const mesh of place.meshes) mesh.material = this.materials[place.colour];
    this.draw();
    this.onPaint();
  }

  draw() {
    const swapping = this.swap.checked;
    element('rack-actions', HTMLElement).hidden = !swapping;
    this.original.disabled = this.someLocked;
    this.original.title = this.someLocked ? 'Not while an order has a puck; Reset ends the orders' : '';
    let delivered = 0;
    let waiting = 0;
    for (const [slot, { button, colour, locked }] of this.places) {
      const now = this.slots.get(slot) ?? UNTOUCHED;
      if (now.delivered) delivered += 1;
      if (now.state === 'queued') waiting += 1;
      const word = now.state === 'queued' ? 'No. ' + now.place : now.delivered ? 'delivered' : now.state === 'full' ? colour : now.state;
      button.dataset.state = now.state;
      button.classList.toggle('picked', slot === this.picked);
      button.disabled = swapping ? locked : now.state !== 'full';
      button.title = swapping
        ? (locked ? 'An order takes this one, so it stays' : 'Swap with another place')
        : now.state === 'full' ? `Order the ${colour} workpiece of ${slot}` : '';
      const inside = now.state === 'full' || now.state === 'queued';
      const dot = /** @type {HTMLElement} */ (button.querySelector('i'));
      dot.style.background = inside ? PUCK_COLOURS[colour] : 'none';
      // A white ring would not be seen on the panel.
      dot.style.borderColor = inside || colour === 'white' ? '' : PUCK_COLOURS[colour];
      /** @type {HTMLElement} */ (button.querySelector('small')).textContent = word;
    }
    element('rack-count', HTMLElement).textContent = this.slots.size ? `${waiting} waiting, ${delivered} done` : '';
    element('rack-note', HTMLElement).textContent = swapping ? 'Click two places to swap them.'
      : 'Click a slot to order its workpiece. More clicks make a queue. The rack is seen from the crane.';
  }
}
