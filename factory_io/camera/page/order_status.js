// @ts-check
// The small box with the order and the stations, for a timeline made from a recording or a factory in Python.
import { element } from './dom.js';
import { STATIONS } from './station_names.js';

/** @import { StateChange } from './formats.js' */

/** @type {Record<string, string>} */
const ORDER_WORDS = { ORDERED: 'Ordered', IN_PROCESS: 'In production', SHIPPED: 'Shipped', WAITING_FOR_ORDER: 'Waiting for an order' };
const TOPICS = STATIONS.flatMap(({ topics }) => topics);
// Code 0 comes from the two delivery stations only, around when a piece lies there.
/** @type {Record<string, [string, string]>} */
const CODES = { 0: ['occupied', '#2f7de0'], 1: ['ready', '#2e9e55'], 2: ['busy', '#e0a100'] };

export class OrderStatus {
  constructor() {
    /** @type {StateChange[]} */
    this.states = [];
    this.shown = '';
    this.toggle = element('show-order', HTMLInputElement);
    this.toggle.addEventListener('change', () => this.showBox());
    element('order-close', HTMLElement).addEventListener('click', () => this.toggle.click());
  }

  /** The states of the timeline that is shown now; none for one that was not recorded.
   * @param {StateChange[]} states @param {string} note where they come from */
  follow(states, note = 'States are recorded. The moves between them are a model.') {
    this.states = states;
    element('order-note', HTMLElement).textContent = note;
    this.shown = '';
    this.showBox();
  }

  showBox() {
    const recorded = this.states.length > 0;
    element('order-toggle', HTMLElement).hidden = !recorded;
    element('order', HTMLElement).hidden = !recorded || !this.toggle.checked;
  }

  /** The recorded state code of a station at this time. @param {string} name @param {number} time @returns {number | undefined} */
  codeOf(name, time) {
    const last = this.states.findLast(([at, other]) => at <= time && other === name);
    return last && typeof last[2] === 'number' ? last[2] : undefined;
  }

  /** @param {number} time @param {boolean} byHand the model no longer shows the order */
  show(time, byHand) {
    if (!this.states.length) return;
    /** @type {Record<string, unknown[]>} */
    const now = {};
    if (!byHand) for (const [at, name, ...value] of this.states) { if (at <= time) now[name] = value; }
    const key = JSON.stringify([byHand, now]);
    if (key === this.shown) return;
    this.shown = key;
    const holder = TOPICS.find(([name]) => now[name]?.[1])?.[1];
    element('order-now', HTMLElement).textContent = byHand
      ? 'Moved by hand'
      : (ORDER_WORDS[String(now.order?.[0])] ?? 'No order yet') + (holder ? ': ' + holder : '');
    element('order-stations', HTMLElement).replaceChildren(...TOPICS.map(([name, label]) => {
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
