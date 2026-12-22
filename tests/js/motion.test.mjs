// The motion of the factory page without the page: targets, station moves, and the way between a timeline
// and targets. Run by tests/test_factory_page.py, or: node --test tests/js/motion.test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { numberIn } from '../../factory_io/camera/page/dom.js';
import { Drive } from '../../factory_io/camera/page/drive.js';
import { Movers, idleMoves, idlePose, movesOf } from '../../factory_io/camera/page/moves.js';
import { Motion } from '../../factory_io/camera/page/motion.js';
import { valueAt } from '../../factory_io/camera/page/track.js';
import { FakeJoints, fakePlayer } from './fakes.mjs';

const FILE = JSON.parse(readFileSync(new URL('../../assets/factory_24v/joints.json', import.meta.url)));
// What Motion makes of the file: a joint that follows another one is no axis.
const AXES = { ...FILE, joints: FILE.joints.filter((joint) => !joint.follows) };
const LIMITS = Object.fromEntries(FILE.joints.map((joint) => [joint.name, joint]));
const FRAME = 1 / 60;

/** Steps until done() and checks that no joint ever jumps; returns the seconds. */
function runUntil(motion, done, limit = 60, look = () => {}) {
  const before = new Map(motion.joints.values);
  let seconds = 0;
  while (!done()) {
    assert.ok(seconds < limit, 'did not get there in ' + limit + ' s');
    motion.step(FRAME);
    seconds += FRAME;
    for (const spec of FILE.joints) {
      if (spec.kind === 'continuous') continue;
      const value = motion.joints.value(spec.name);
      const way = Math.abs(value - before.get(spec.name));
      const top = LIMITS[spec.name].speed * 2.01 * FRAME;
      assert.ok(way <= top, `${spec.name} jumps by ${way}`);
      assert.ok(value >= spec.range[0] && value <= spec.range[1], `${spec.name} = ${value} is out of range`);
      before.set(spec.name, value);
    }
    look();
  }
  return seconds;
}

test('a joint reaches its target exactly, without passing it, at any frame time', () => {
  for (const frame of [1 / 144, 1 / 60, 0.1]) {
    const drive = new Drive(AXES.joints);
    drive.aim({ vgr_rotate: 177.2 });
    let last = 0;
    for (let t = 0; t < 20 && !drive.settled(['vgr_rotate']); t += frame) {
      drive.step(frame);
      assert.ok(drive.value('vgr_rotate') >= last && drive.value('vgr_rotate') <= 177.2 + 0.05);
      last = Math.min(drive.value('vgr_rotate'), 177.2);
    }
    assert.equal(drive.value('vgr_rotate'), 177.2);
  }
});

test('a new target on the way changes the speed smoothly', () => {
  const drive = new Drive(AXES.joints);
  drive.aim({ hbw_travel: 300 });
  for (let i = 0; i < 120; i++) drive.step(FRAME);
  const { speed, acceleration } = LIMITS.hbw_travel;
  assert.ok(drive.axis('hbw_travel').velocity > speed * 0.99);
  drive.aim({ hbw_travel: 0 });
  let velocity = drive.axis('hbw_travel').velocity;
  while (!drive.settled(['hbw_travel'])) {
    drive.step(FRAME);
    const now = drive.axis('hbw_travel').velocity;
    assert.ok(Math.abs(now - velocity) <= acceleration * FRAME * 1.5, 'the speed jumps');
    velocity = now;
  }
  assert.equal(drive.value('hbw_travel'), 0);
});

test('targets stay in range, and a mistake is an error', () => {
  const drive = new Drive(AXES.joints);
  drive.aim({ vgr_lift: 999 });
  assert.equal(drive.axis('vgr_lift').target, 120);
  assert.throws(() => drive.aim({ vgr_lfit: 1 }), /no joint/);
  assert.throws(() => drive.aim({ vgr_lift: NaN }), /no target/);
  assert.throws(() => drive.aim({ sld_belt: 1 }), /spin/);
  assert.throws(() => drive.spin('vgr_lift', 1), /aim/);
});

test('a belt runs up, runs on and runs down', () => {
  const drive = new Drive(AXES.joints);
  drive.spin('sld_belt', 150);
  for (let i = 0; i < 120; i++) drive.step(FRAME);
  assert.ok(Math.abs(drive.axis('sld_belt').velocity - 150) < 1e-6);
  drive.hold('sld_belt');
  for (let i = 0; i < 120; i++) drive.step(FRAME);
  assert.deepEqual(drive.step(FRAME), []);
});

test('the gripper turns only when it is up and in', () => {
  const joints = new FakeJoints(FILE);
  const motion = new Motion(FILE, joints, null);
  const turnsClear = () => {
    if (Math.abs(motion.drive.axis('vgr_rotate').velocity) > 0.01) {
      assert.ok(joints.value('vgr_lift') <= 5.01 && joints.value('vgr_extend') <= 0.01);
    }
  };
  for (const name of ['gripper mpo', 'gripper hbw', 'gripper dps_out']) {
    motion.run(name);
    runUntil(motion, () => !motion.movers.busy, 60, turnsClear);
  }
  assert.equal(joints.value('vgr_rotate'), FILE.poses.VGR.dps_out.vgr_rotate);
});

test('idle can interrupt every named move at any moment and ends at rest', () => {
  for (const name of Object.keys(movesOf(FILE))) {
    for (const after of [0.3, 1.7, 5]) {
      const joints = new FakeJoints(FILE);
      const motion = new Motion(FILE, joints, null);
      motion.run(name);
      for (let t = 0; t < after; t += FRAME) motion.step(FRAME);
      motion.idle();
      runUntil(motion, () => !motion.movers.busy);
      runUntil(motion, () => motion.drive.settled(AXES.joints.filter((joint) => joint.station !== 'SSC').map((joint) => joint.name)));
      for (const [joint, value] of Object.entries(FILE.poses.VGR.idle)) assert.equal(joints.value(joint), value);
      for (const [joint, value] of Object.entries(idlePose(FILE, 'HBW'))) assert.equal(joints.value(joint), value);
      assert.equal(joints.value('mpo_crane_travel'), FILE.poses.MPO.idle.mpo_crane_travel);
      assert.equal(joints.value('mpo_oven_door'), 0);
    }
  }
});

test('the oven door is open while the feeder is out', () => {
  const joints = new FakeJoints(FILE);
  const motion = new Motion(FILE, joints, null);
  const clear = () => assert.ok(joints.value('mpo_oven_feeder') === 0 || joints.value('mpo_oven_door') === 30);
  motion.run('oven open');
  runUntil(motion, () => !motion.movers.busy, 60, clear);
  motion.idle();
  runUntil(motion, () => !motion.movers.busy, 60, clear);
});

test('stations work at the same time, and waiting moves run faster', () => {
  const slow = new Motion(FILE, new FakeJoints(FILE), null);
  slow.run('crane slot_A1');
  slow.run('gripper mpo');
  slow.step(FRAME);
  assert.deepEqual([...slow.movers.queues.keys()], ['HBW', 'VGR']);
  const alone = runUntil(slow, () => slow.movers.queues.get('HBW') === undefined);
  slow.run('crane slot_C3');
  const both = alone + runUntil(slow, () => !slow.movers.busy);
  const behind = new Motion(FILE, new FakeJoints(FILE), null);
  // Steps begun after the second move is known are at twice the pace.
  behind.run('crane slot_A1');
  behind.run('crane slot_C3', { wait: true });
  behind.run('crane slot_A1');
  behind.run('crane slot_C3', { wait: true });
  assert.ok(runUntil(behind, () => !behind.movers.busy) < both);
});

test('from the timeline to targets and back without a jump', () => {
  const joints = new FakeJoints(FILE);
  const tracks = { vgr_rotate: [[0, 0], [10, 150]], hbw_travel: [[0, 23.1], [10, 170, 2]], sld_belt: [[0, 0], [10, 1000]] };
  const motion = new Motion(FILE, joints, fakePlayer(joints, tracks, 20));
  motion.playing = true;
  for (let t = 0; t < 4; t += FRAME) motion.step(FRAME);
  const at = motion.time;
  motion.idle();
  assert.equal(motion.mode, 'targets');
  assert.ok(motion.drive.axis('vgr_rotate').velocity > 0, 'it goes on from the speed it had');
  runUntil(motion, () => !motion.movers.busy);
  assert.equal(motion.time, at, 'the timeline waits');
  motion.play();
  assert.equal(motion.mode, 'returning');
  runUntil(motion, () => motion.mode === 'timeline');
  assert.ok(Math.abs(joints.value('vgr_rotate') - valueAt(tracks.vgr_rotate, at)) < 0.6);
  motion.step(FRAME);
  assert.ok(motion.time > at);
  motion.idle();
  motion.seek(10);
  motion.step(FRAME);
  assert.equal(joints.value('vgr_rotate'), 150);
});

test('the real camera keeps pan and tilt in every mode', () => {
  const joints = new FakeJoints(FILE);
  const motion = new Motion(FILE, joints, fakePlayer(joints, { pan: [[0, 0], [10, 80]] }, 10));
  motion.followCamera({ pan: 10, tilt: -20 });
  motion.playing = true;
  motion.step(FRAME);
  assert.equal(joints.value('pan'), 10);
  motion.followCamera({ pan: 40, tilt: -20 });
  runUntil(motion, () => joints.value('pan') === 40);
  motion.idle();
  motion.followCamera({ pan: -30, tilt: -20 });
  runUntil(motion, () => joints.value('pan') === -30 && !motion.movers.busy);
});

test('a move with a mistake in any step is refused before anything moves', () => {
  const joints = new FakeJoints(FILE);
  const motion = new Motion(FILE, joints, fakePlayer(joints, {}, 10));
  motion.playing = true;
  const good = { aim: { vgr_lift: 20 } };
  for (const [move, message] of [
    [{ station: 'VGR', steps: [good, { aim: { vgr_lfit: 1 } }] }, /no joint vgr_lfit/],
    [{ station: 'VGR', steps: [good, { aim: { hbw_lift: 1 } }] }, /VGR has no joint hbw_lift/],
    [{ station: 'VGR', steps: [good, { aim: { vgr_lift: NaN } }] }, /no number/],
    [{ station: 'SLD', steps: [{ aim: { sld_belt: 5 } }] }, /turns without end/],
    [{ station: 'VGR', steps: [good, { spin: { vgr_lift: 5 } }] }, /goes to a value/],
    [{ station: 'XYZ', steps: [good] }, /no station XYZ/],
    [{ station: 'VGR', steps: [] }, /without steps/],
    ['gripper moon', /no move/],
  ]) assert.throws(() => motion.run(move), message);
  assert.equal(motion.mode, 'timeline');
  assert.ok(motion.playing && !motion.movers.busy);
  for (const move of Object.values(motion.moves)) motion.movers.check(move);
});

test('a time that is no number is ignored', () => {
  const joints = new FakeJoints(FILE);
  const motion = new Motion(FILE, joints, fakePlayer(joints, { vgr_rotate: [[0, 0], [10, 150]] }, 10));
  motion.seek(5);
  motion.seek(Number('abc'));
  motion.step(FRAME);
  assert.equal(joints.value('vgr_rotate'), 75);
  const query = new URLSearchParams('t=abc&pan=&tilt=-20&a=Infinity');
  assert.deepEqual(['t', 'pan', 'tilt', 'a', 'b'].map((name) => numberIn(query, name)), [null, null, -20, null, null]);
});

test('another timeline takes over at the same time, and by hand nothing moves', () => {
  const joints = new FakeJoints(FILE);
  const motion = new Motion(FILE, joints, null);
  const short = fakePlayer(joints, { vgr_rotate: [[0, 0], [10, 150]] }, 10);
  const longer = fakePlayer(joints, { vgr_rotate: [[0, 0], [10, 150], [20, 0]], hbw_travel: [[10, 23.1], [20, 200]] }, 20);
  motion.setPlayer(short);
  motion.seek(4);
  motion.play();
  motion.step(FRAME);
  const before = joints.value('vgr_rotate');
  motion.setPlayer(longer);
  assert.equal(joints.value('vgr_rotate'), before);
  assert.equal(motion.duration, 20);
  assert.ok(motion.playing);
  motion.idle();
  motion.step(FRAME);
  const byHand = joints.value('vgr_rotate');
  motion.setPlayer(short);
  assert.equal(joints.value('vgr_rotate'), byHand);
});

test('a wheel that a belt turns is no axis', () => {
  const file = { ...FILE, joints: [...AXES.joints, { ...LIMITS.hbw_belt, name: 'wheel', node: 'wheel', follows: { joint: 'hbw_belt', ratio: 1.4 } }] };
  const motion = new Motion(file, new FakeJoints(file), null);
  assert.ok(!motion.drive.axes.has('wheel'));
  assert.ok(!motion.movers.jointsOf.get('HBW').includes('wheel'));
  motion.idle();
  motion.step(FRAME);
});

test('every idle move names joints of its own station', () => {
  const movers = new Movers(new Drive(AXES.joints), AXES.joints);
  for (const { station, steps } of idleMoves(AXES)) {
    for (const step of steps) {
      for (const name of Object.keys({ ...step.aim, ...step.spin })) assert.ok(movers.jointsOf.get(station).includes(name), `${station} ${name}`);
    }
  }
});
