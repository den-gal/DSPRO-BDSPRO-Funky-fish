// Orders put one after the other, and the rack at a time. Run by tests/test_factory_page.py, or:
// node --test tests/js/orders.test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { joinOrders, rackAt, waitingTimeline } from '../../factory_io/camera/page/orders.js';
import { valueAt } from '../../factory_io/camera/page/track.js';

const read = (name) => JSON.parse(readFileSync(new URL('../../assets/factory_24v/' + name, import.meta.url)));
const JOINTS = read('joints.json');
const SPECS = JOINTS.joints;
const BOOK = read('timelines/orders.json');
const WISHES = [{ slot: 'B2', colour: 'red' }, { slot: 'A1', colour: 'white' }, { slot: 'C3', colour: 'white' }];
const join = (wishes, book = BOOK) => joinOrders(wishes, SPECS, book);
const changed = (change) => { const book = structuredClone(BOOK); change(book); return book; };

test('no joint jumps at a seam, and belts go on from where they are', () => {
  const { timeline, orders } = join(WISHES);
  for (const { name } of SPECS) {
    const track = timeline.tracks[name];
    if (!track) continue;
    for (const { start } of orders.slice(1)) {
      assert.ok(Math.abs(valueAt(track, start - 0.001) - valueAt(track, start + 0.001)) < 1e-6, `${name} jumps at ${start}`);
    }
    for (let i = 1; i < track.length; i++) assert.ok(track[i][0] > track[i - 1][0], `${name}: times do not rise`);
  }
  const one = BOOK.orders.B2.red.tracks.sld_belt.at(-1)[1];
  assert.ok(timeline.tracks.sld_belt.at(-1)[1] > 2.5 * one);
});

test('an order whose first pose is not the last pose of the one before is refused', () => {
  const moved = changed((book) => { book.orders.A1.white.tracks.mpo_turntable[0][1] = 90; });
  assert.throws(() => join(WISHES, moved), /A1 white begins with mpo_turntable at 90/);
  assert.throws(() => join([WISHES[0], WISHES[0]]), /ordered twice/);
  assert.throws(() => join([{ slot: 'D1', colour: 'red' }]), /no order/);
});

test('every order can follow every other one, up to a whole rack', () => {
  const slots = Object.keys(BOOK.orders);
  const colours = ['white', 'red', 'blue'];
  for (let shift = 0; shift < 3; shift++) {
    const { timeline, orders } = join(slots.map((slot, i) => ({ slot, colour: colours[(i + shift) % 3] })));
    assert.equal(orders.length, 9);
    // Each delivered puck but the last goes to a place of its own.
    const places = timeline.attach.filter(([, , holder]) => holder === BOOK.shelf.holder).map(([, , , place]) => place.join());
    assert.equal(new Set(places).size, 8);
  }
});

test('one more order changes nothing before it', () => {
  const two = join(WISHES.slice(0, 2)).timeline;
  const three = join(WISHES).timeline;
  assert.deepEqual(three.attach.slice(0, two.attach.length), two.attach);
  for (const [name, track] of Object.entries(two.tracks)) assert.deepEqual(three.tracks[name].slice(0, track.length), track);
  assert.deepEqual(join(WISHES), join(WISHES));
});

test('the rack at a time, forwards and backwards', () => {
  const { orders } = join(WISHES);
  const [first, second] = orders;
  const at = (time) => ['B2', 'A1', 'C3'].map((slot) => { const { state, place, delivered } = rackAt(orders, time).get(slot); return state + (place || '') + (delivered ? '!' : ''); });
  const moments = [
    [first.start, ['out', 'queued1', 'queued2']],
    [first.changes.at(-1)[0], ['empty', 'queued1', 'queued2']],
    [first.delivered, ['empty!', 'queued1', 'queued2']],
    [second.start, ['empty!', 'out', 'queued1']],
    [orders[2].end, ['empty!', 'empty!', 'empty!']],
  ];
  for (const [time, wanted] of [...moments, ...moments.toReversed()]) assert.deepEqual(at(time), wanted, 'at ' + time);
  assert.equal(rackAt(orders, 0).has('A2'), false);
  assert.equal(rackAt([], 5).size, 0);
  // Not from the hand-overs, but as the file says it: an order may do something else with a slot.
  const other = changed((book) => { book.orders.B2.red.slot_changes = [[3, 'B2', 'full'], [4, 'A3', 'empty']]; });
  const rack = rackAt(join([WISHES[0]], other).orders, 5);
  assert.equal(rack.get('B2').state + rack.get('A3').state, 'fullempty');
});

test('the factory waits where the orders begin', () => {
  const waiting = waitingTimeline(JOINTS);
  for (const { name, rest, kind } of SPECS) {
    if (kind === 'continuous') continue;
    const track = BOOK.orders.A1.white.tracks[name];
    if (track) assert.equal(waiting.tracks[name]?.[0][1] ?? rest, track[0][1], name);
  }
});
