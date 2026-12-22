// The page as a view of a factory that runs in Python. Run by tests/test_factory_page.py, or:
// node --test tests/js/live_factory.test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { LiveFactory } from '../../factory_io/camera/page/live_factory.js';
import { Motion } from '../../factory_io/camera/page/motion.js';
import { OrderQueue } from '../../factory_io/camera/page/order_queue.js';
import { joinOrders, rackAt } from '../../factory_io/camera/page/orders.js';
import { valueAt } from '../../factory_io/camera/page/track.js';
import { FakeJoints, fakePlayer } from './fakes.mjs';

const read = (name) => JSON.parse(readFileSync(new URL('../../assets/factory_24v/' + name, import.meta.url)));
const FILE = read('joints.json');
const BOOK = read('timelines/orders.json');
const RACK = { A1: 'white', B2: 'red' };
const view = (now, orders = [], run = 'first', states = [['hbw', 1, false, ''], ['order', 'WAITING_FOR_ORDER', '']]) => ({ run, now, orders, rack: RACK, states });
const WHITE = { slot: 'A1', colour: 'white', start: 30 };
const RED = { slot: 'B2', colour: 'red', start: 400 };

function clocked() {
  const clock = { ms: 5000 };
  return { clock, live: new LiveFactory(() => clock.ms) };
}

test('its time goes on between two messages and does not tremble with them', () => {
  const { clock, live } = clocked();
  assert.equal(live.on, false);
  live.take(view(100));
  assert.equal(live.on, true);
  let last = live.time();
  assert.equal(last, 100);
  // Messages every 50 ms, each up to 20 ms late.
  for (let i = 1; i < 200; i++) {
    clock.ms = 5000 + 50 * i;
    live.take(view(100 + 0.05 * i - 0.02 * ((i * 7) % 5) / 5));
    assert.ok(live.time() > last, 'never back');
    assert.ok(Math.abs(live.time() - (100 + 0.05 * i)) < 0.03);
    last = live.time();
  }
});

test('it stands still when the factory is gone, and follows one that starts again', () => {
  const { clock, live } = clocked();
  live.take(view(100, [WHITE]));
  clock.ms += 60000;
  assert.ok(live.time() <= 101);
  live.changes();
  live.take(view(0.1, [], 'second'));
  assert.ok(Math.abs(live.time() - 0.1) < 1e-9);
  assert.equal(live.changes().orders, true);
});

test('it says once what changed', () => {
  const { live } = clocked();
  live.take(view(1));
  assert.deepEqual(live.changes(), { orders: true, states: true });
  live.take(view(2));
  assert.deepEqual(live.changes(), { orders: false, states: false });
  live.take(view(3, [WHITE]));
  live.take(view(4, [WHITE]));
  assert.deepEqual(live.changes(), { orders: true, states: false });
  live.take(view(5, [WHITE], 'first', [['hbw', 2, false, '']]));
  assert.deepEqual(live.changes(), { orders: false, states: true });
});

test('orders start when the factory says so, and between them nothing moves', () => {
  const { timeline, orders } = joinOrders([WHITE, RED], FILE.joints, BOOK);
  assert.deepEqual(orders.map(({ start }) => start), [30, 400]);
  assert.ok(orders[0].end < 400);
  for (const [name, track] of Object.entries(timeline.tracks)) {
    assert.equal(valueAt(track, orders[0].end), valueAt(track, 399.9), name);
    for (let i = 1; i < track.length; i++) assert.ok(track[i][0] > track[i - 1][0], `${name}: times do not rise`);
  }
  assert.equal(rackAt(orders, 29).get('A1').state, 'queued');
  assert.equal(rackAt(orders, 31).get('A1').state, 'out');
});

test('the page shows the orders of the factory at the time of the factory', () => {
  const joints = new FakeJoints(FILE);
  const motion = new Motion(FILE, joints, null);
  const queue = new OrderQueue(FILE, BOOK, motion, (timeline) => fakePlayer(joints, timeline.tracks, timeline.duration), () => {});
  queue.reset();
  queue.follow([WHITE]);
  motion.follow(60);
  assert.equal(motion.step(0.016), true);
  const expected = valueAt(BOOK.orders.A1.white.tracks.vgr_rotate, 30);
  assert.ok(Math.abs(joints.value('vgr_rotate') - expected) < 1e-9);
  // The page has no time of its own.
  assert.equal(motion.step(5), false);
  // One more order does not disturb the one that runs.
  queue.follow([WHITE, RED]);
  motion.follow(60.1);
  motion.step(0.016);
  assert.ok(Math.abs(joints.value('vgr_rotate') - valueAt(BOOK.orders.A1.white.tracks.vgr_rotate, 30.1)) < 1e-9);
  queue.follow([]);
  motion.follow(61);
  motion.step(0.016);
  assert.equal(queue.orders.length, 0);
});
