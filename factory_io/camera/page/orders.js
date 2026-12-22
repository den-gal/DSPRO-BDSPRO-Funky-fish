// @ts-check
// A queue of orders as one timeline, and what the rack looks like at a time of it. Each order comes ready from
// orders.json (assets/factory_24v/timelines/make_orders.py); here they are only put one after the other.
// No three.js and no page in this file: tests/js/ runs it in node.

import { idlePose } from './moves.js';

/** @import { HandOver, JointSpec, JointsFile, Key, OrderBook, SlotChange, Timeline } from './formats.js' */
/** start: not before this time, s; without it as soon as the order before is over. @typedef {{ slot: string, colour: string, start?: number }} Wish */
/** An order in the queue. changes: what it does to the slots. delivered: its piece stands at the output. All in
 * seconds of the joined timeline. @typedef {Wish & { start: number, end: number, changes: SlotChange[], delivered: number }} Order */
/** queued: its order has not begun, and place is its number in the queue; every other state comes from the orders.
 * @typedef {{ state: string, place: number, delivered: boolean }} Slot */

/** @param {number} seconds */
const toMillisecond = (seconds) => Math.round(seconds * 1000) / 1000;
/** Values of a joint that are the same: the files have three decimals. */
const SAME = 1e-6;

/**
 * One order after the other as one timeline. Adding an order at the end changes nothing before it, so a page may
 * do it while the queue runs. Throws if an order does not begin as the one before it ended.
 * @param {Wish[]} wishes
 * @param {JointSpec[]} specs
 * @param {OrderBook} book
 * @returns {{ timeline: Timeline, orders: Order[] }}
 */
export function joinOrders(wishes, specs, book) {
  /** @type {Order[]} */
  const orders = [];
  /** @type {Record<string, Key[]>} */
  const tracks = {};
  /** @type {HandOver[]} */
  const attach = [];
  /** Where each joint is at the seam. @type {Map<string, number>} */
  const at = new Map(specs.map((spec) => [spec.name, spec.rest]));
  let start = 0;
  /** What the order before left at the output. */
  let atOutput = '';

  for (const { slot, colour, start: notBefore = 0 } of wishes) {
    start = Math.max(start, notBefore);
    const order = book.orders[slot]?.[colour];
    if (!order) throw new Error(`no order for ${slot} ${colour}`);
    if (orders.some((other) => other.slot === slot)) throw new Error(`${slot} is ordered twice, but its puck is gone`);
    if (atOutput) {
      // Every order sets its puck down at the same spot, so somebody has to take the last one away.
      const place = book.shelf.places_mm[orders.length - 1];
      if (!place) throw new Error(`no place for ${orders.length} delivered pucks`);
      attach.push([start, atOutput, book.shelf.holder, place]);
    }
    for (const { name, kind } of specs) {
      const track = order.tracks[name];
      const now = at.get(name) ?? 0;
      // The first order says where the factory waits. A joint without a track rests.
      const begins = track?.[0][1] ?? specs.find((spec) => spec.name === name)?.rest ?? 0;
      const turned = kind === 'continuous' ? now - begins : 0;
      if (kind !== 'continuous' && orders.length && Math.abs(begins - now) > SAME) {
        throw new Error(`${slot} ${colour} begins with ${name} at ${begins}, but the order before it ended at ${now}`);
      }
      if (!track) continue;
      tracks[name] = [...(tracks[name] ?? []), ...track.map(([time, value, ...ramp]) => /** @type {Key} */ ([toMillisecond(start + time), value + turned, ...ramp]))];
      at.set(name, track[track.length - 1][1] + turned);
    }
    /** @param {number} time */
    const joined = (time) => toMillisecond(start + time);
    for (const [time, ...event] of order.attach ?? []) attach.push([joined(time), ...event]);
    const changes = (order.slot_changes ?? []).map(([time, name, state]) => /** @type {SlotChange} */ ([joined(time), name, state]));
    const [deliveredAt, piece] = order.output ?? [order.duration, ''];
    atOutput = piece;
    orders.push({ slot, colour, start, end: joined(order.duration), changes, delivered: joined(deliveredAt) });
    start = joined(order.duration);
  }
  return { timeline: { duration: start, tracks, attach, slot_changes: orders.flatMap(({ changes }) => changes) }, orders };
}

/** The factory while it waits for an order. @param {JointsFile} file @returns {Timeline} */
export function waitingTimeline(file) {
  const idle = Object.keys(file.poses ?? {}).flatMap((station) => Object.entries(idlePose(file, station)));
  return { duration: 0, tracks: Object.fromEntries(idle.map(([name, value]) => [name, [[0, value]]])), attach: [] };
}

/** The slots that the orders change, at a time; every other slot is full.
 * Computed and not stored, so a move of the time slider backwards fills the rack again.
 * @param {Order[]} orders @param {number} time @returns {Map<string, Slot>} */
export function rackAt(orders, time) {
  /** @type {Map<string, Slot>} */
  const rack = new Map();
  let place = 0;
  for (const { slot, start, changes, delivered } of orders) {
    if (time < start) {
      place += 1;
      rack.set(slot, { state: 'queued', place, delivered: false });
      continue;
    }
    for (const [at, name, state] of changes) if (at <= time) rack.set(name, { state, place: 0, delivered: time >= delivered });
  }
  return rack;
}
