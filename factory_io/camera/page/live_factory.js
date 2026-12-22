// @ts-check
// A factory that runs elsewhere, in factory_io/sim/mock_factory.py. It decides which orders run and since when; the
// page only shows it and passes on what somebody clicks. No three.js and no page in this file: tests/js/ runs it in node.

import { PAGE_HEADERS } from './camera_picture.js';

/** @import { FactoryView } from './formats.js' */

// A message of the factory comes 20 times a second, some a little late. Following each at once would make the
// model tremble, so the time goes on by itself and leans towards them; only after a real jump it jumps too.
const LEAN = 0.05;
const JUMP_S = 0.3;
// Without messages the factory is gone, and with it what the model would have to show.
const LONGEST_WAIT_S = 1;

export class LiveFactory {
  /** @param {() => number} clock milliseconds */
  constructor(clock = () => performance.now()) {
    this.clock = clock;
    /** @type {FactoryView | null} */
    this.view = null;
    this.takenAt = 0;
    /** The time of the factory minus that of the page, s. */
    this.ahead = 0;
    this.changed = { orders: false, states: false };
    this.shown = { orders: '', states: '' };
  }

  /** Whether the page is the view of such a factory. */
  get on() { return this.view !== null; }

  /** @param {FactoryView} view the latest message */
  take(view) {
    const here = this.clock() / 1000;
    const ahead = view.now - here;
    const restarted = view.run !== this.view?.run;
    this.ahead = restarted || Math.abs(ahead - this.ahead) > JUMP_S ? ahead : this.ahead + LEAN * (ahead - this.ahead);
    this.view = view;
    this.takenAt = here;
    const now = { orders: JSON.stringify([view.run, view.orders, view.rack]), states: JSON.stringify(view.states) };
    if (now.orders !== this.shown.orders) this.changed.orders = true;
    if (now.states !== this.shown.states) this.changed.states = true;
    this.shown = now;
  }

  /** What changed since the last call. */
  changes() {
    const { changed } = this;
    this.changed = { orders: false, states: false };
    return changed;
  }

  /** The time of the factory now, s. */
  time() {
    const here = this.clock() / 1000;
    return Math.min(here, this.takenAt + LONGEST_WAIT_S) + this.ahead;
  }
}

/** Asks the factory for what somebody clicked; the answer is why it cannot, or ''.
 * @param {{ do: 'order', slot: string, colour: string } | { do: 'reset' }} request @returns {Promise<string>} */
export async function askFactory(request) {
  const response = await fetch('/request', { method: 'POST', headers: PAGE_HEADERS, body: JSON.stringify(request) });
  return response.ok ? response.text() : 'the factory does not answer';
}
