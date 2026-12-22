// @ts-check
// What the page plays: the orders that somebody clicked together, or one timeline alone. It decides what a click
// and Reset do to the motion. No three.js and no page in this file: tests/js/ runs it in node.

import { joinOrders, waitingTimeline } from './orders.js';

/** @import { JointsFile, OrderBook, Timeline } from './formats.js' */
/** @import { Player } from '../joint_player.js' */
/** @import { Motion } from './motion.js' */
/** @import { Order, Wish } from './orders.js' */

export class OrderQueue {
  /**
   * @param {JointsFile} file
   * @param {OrderBook | null} book
   * @param {Motion} motion
   * @param {(timeline: Timeline) => Player} makePlayer
   * @param {(timeline: Timeline, player: Player) => void} onChange hears of every timeline that is shown
   */
  constructor(file, book, motion, makePlayer, onChange) {
    this.file = file;
    this.book = book;
    this.motion = motion;
    this.makePlayer = makePlayer;
    this.onChange = onChange;
    /** In the order of the clicks; empty while no order or another timeline is shown. @type {Order[]} */
    this.orders = [];
  }

  /** One timeline alone, from its start. It takes the place of the orders. @param {Timeline} timeline */
  play(timeline) {
    this.show(timeline, [], 0);
    this.motion.play();
  }

  /** One more order, and it plays, whatever the page did before: a queue goes on from the time it shows, the first
   * order starts at once. Throws and changes nothing if this order is not possible.
   * @param {string} slot @param {string} colour */
  add(slot, colour) {
    if (!this.book) throw new Error('timelines/orders.json is missing');
    const { timeline, orders } = joinOrders([...this.orders, { slot, colour }], this.file.joints, this.book);
    this.show(timeline, orders, this.orders.length ? this.motion.time : 0);
    this.motion.play();
  }

  /** The orders of a factory that runs elsewhere, each with its start; it also has the time (Motion.follow).
   * @param {Wish[]} wishes */
  follow(wishes) {
    if (!this.book) return;
    const { timeline, orders } = joinOrders(wishes, this.file.joints, this.book);
    this.show(wishes.length ? timeline : waitingTimeline(this.file), orders, this.motion.time);
  }

  /** No orders, a full rack, and the factory waits. */
  reset() {
    this.show(waitingTimeline(this.file), [], 0);
    this.motion.pause();
    this.motion.seek(0);
  }

  /** @param {Timeline} timeline @param {Order[]} orders @param {number} time */
  show(timeline, orders, time) {
    const player = this.makePlayer(timeline);
    this.orders = orders;
    this.motion.setPlayer(player, time);
    this.onChange(timeline, player);
  }
}
