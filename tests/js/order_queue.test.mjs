// What a click on a slot and Reset do, whatever the page did before. Run by tests/test_factory_page.py, or:
// node --test tests/js/order_queue.test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { Motion } from '../../factory_io/camera/page/motion.js';
import { OrderQueue } from '../../factory_io/camera/page/order_queue.js';
import { FakeJoints, fakePlayer } from './fakes.mjs';

const read = (name) => JSON.parse(readFileSync(new URL('../../assets/factory_24v/' + name, import.meta.url)));
const FILE = read('joints.json');
const BOOK = read('timelines/orders.json');

function page() {
  const joints = new FakeJoints(FILE);
  const motion = new Motion(FILE, joints, null);
  motion.loop = false;
  const queue = new OrderQueue(FILE, BOOK, motion, (timeline) => fakePlayer(joints, timeline.tracks, timeline.duration), () => {});
  queue.reset();
  const run = (seconds) => { for (let t = 0; t < seconds; t += 0.05) motion.step(0.05); };
  run(0.1);
  return { joints, motion, queue, run, slots: () => queue.orders.map(({ slot }) => slot).join() };
}

test('the first click starts at once, and the next ones wait their turn', () => {
  const { motion, queue, run, slots } = page();
  queue.add('B2', 'red');
  run(3);
  queue.add('A1', 'white');
  assert.ok(motion.playing && Math.abs(motion.time - 3) < 0.2, 'the running order goes on');
  assert.equal(slots(), 'B2,A1');
});

test('a click plays also while paused, after the end and after going back', () => {
  const { motion, queue, run } = page();
  queue.add('B2', 'red');
  run(3);
  motion.pause();
  queue.add('A1', 'white');
  assert.ok(motion.playing && Math.abs(motion.time - 3) < 0.2, 'paused');
  motion.seek(motion.duration);
  const end = motion.time;
  run(0.2);
  assert.ok(!motion.playing);
  queue.add('C3', 'blue');
  assert.ok(motion.playing && motion.time === end, 'after the end the new order comes next');
  motion.seek(motion.duration);
  run(0.2);
  motion.seek(60);
  queue.add('C1', 'red');
  assert.ok(motion.playing && motion.time === 60, 'after going back');
});

test('after moves by hand the joints go to the start of the order without a jump', () => {
  const { joints, motion, queue, run } = page();
  motion.run('oven open');
  run(8);
  assert.equal(joints.value('mpo_oven_door'), 30);
  queue.add('B2', 'red');
  assert.equal(motion.mode, 'returning');
  motion.step(0.05);
  assert.ok(joints.value('mpo_oven_door') > 20, 'no jump');
  run(20);
  assert.equal(motion.mode, 'timeline');
  assert.equal(joints.value('mpo_oven_door'), 0);
});

test('Reset brings back every joint, from an order and from moves by hand', () => {
  const { joints, motion, queue, run, slots } = page();
  const fresh = [...joints.values];
  for (const busy of [() => queue.add('B2', 'red'), () => motion.run('oven open'), () => motion.run('gripper mpo')]) {
    busy();
    run(9);
    queue.reset();
    run(0.1);
    assert.deepEqual([...joints.values], fresh);
    assert.equal(slots(), '');
    assert.ok(!motion.playing);
  }
});

test('an order that is not possible changes nothing', () => {
  const { motion, queue, run, slots } = page();
  queue.add('B2', 'red');
  run(3);
  motion.pause();
  const { time, player } = motion;
  assert.throws(() => queue.add('B2', 'red'), /ordered twice/);
  assert.throws(() => queue.add('B1', 'green'), /no order/);
  assert.ok(motion.time === time && motion.player === player && !motion.playing);
  assert.equal(slots(), 'B2');
});

test('one timeline alone takes the place of the orders, and the next order that of the timeline', () => {
  const { motion, queue, run, slots } = page();
  queue.add('B2', 'red');
  queue.play({ duration: 20, tracks: {}, attach: [] });
  assert.ok(slots() === '' && motion.duration === 20 && motion.time === 0);
  run(5);
  queue.add('A1', 'white');
  assert.ok(slots() === 'A1' && motion.time === 0 && motion.playing);
});
