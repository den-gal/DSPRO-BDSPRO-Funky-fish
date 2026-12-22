// @ts-check
// The small box with the order and the stations, for a timeline made from a recording.
import { element } from './dom.js';

/** @import { StateChange } from './formats.js' */

/** @type {Record<string, string>} */
const ORDER_WORDS = { ORDERED: 'Ordered', IN_PROCESS: 'In production', SHIPPED: 'Shipped', WAITING_FOR_ORDER: 'Waiting for an order' };
const STATIONS = { hbw: 'Warehouse', vgr: 'Gripper', mpo: 'Oven, saw', sld: 'Sorting', dsi: 'Delivery in', dso: 'Delivery out' };
// Code 0 comes from the two delivery stations only, around when a piece lies there.
/** @type {Record<string, [string, string]>} */
const CODES = { 0: ['occupied', '#2f7de0'], 1: ['ready', '#2e9e55'], 2: ['busy', '#e0a100'] };

export class OrderStatus {
  /** @param {StateChange[]} states */
  constructor(states) {
    this.states = states;
    this.shown = '';
    const box = element('order', HTMLElement);
    const toggle = element('show-order', HTMLInputElement);
    box.hidden = false;
    element('order-toggle', HTMLElement).hidden = false;
    toggle.addEventListener('change', () => { box.hidden = !toggle.checked; });
    element('order-close', HTMLElement).addEventListener('click', () => toggle.click());
  }

  /** The recorded state code of a station at this time. @param {string} name @param {number} time @returns {number | undefined} */
  codeOf(name, time) {
    const last = this.states.findLast(([at, other]) => at <= time && other === name);
    return last && typeof last[2] === 'number' ? last[2] : undefined;
  }

  /** @param {number} time @param {boolean} byHand the model no longer shows the order */
  show(time, byHand) {
    /** @type {Record<string, unknown[]>} */
    const now = {};
    if (!byHand) for (const [at, name, ...value] of this.states) { if (at <= time) now[name] = value; }
    const key = JSON.stringify([byHand, now]);
    if (key === this.shown) return;
    this.shown = key;
    const holder = Object.entries(STATIONS).find(([name]) => now[name]?.[1])?.[1];
    element('order-now', HTMLElement).textContent = byHand
      ? 'Moved by hand'
      : (ORDER_WORDS[String(now.order?.[0])] ?? 'No order yet') + (holder ? ': ' + holder : '');
    element('order-stations', HTMLElement).replaceChildren(...Object.entries(STATIONS).map(([name, label]) => {
      const [word, colour] = CODES[String(now[name]?.[0])] ?? ['-', '#a9afb5'];
      const row = document.createElement('div');
      row.innerHTML = '<i></i><span></span><span></span>';
      const [dot, name_, state] = /** @type {HTMLElement[]} */ ([...row.children]);
      dot.style.background = colour;
      name_.textContent = label;
      state.textContent = word;
      return row;
    }));
  }
}
