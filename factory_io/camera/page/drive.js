// @ts-check
// Where each joint should be, and how it gets there. Whatever moves the model by hand or live (a button,
// a message) only sets targets here; step() brings the joints towards them. A joint always goes on from
// where it is at the speed it has, so a new target can come at any time without a jump.
// No three.js and no page in this file: tests/js/ runs it in node.

/** @import { JointSpec, Values } from './formats.js' */
/** @typedef {{ speed: number, acceleration: number }} Limits */

// Encoder motor 24 V: 200 rpm (data sheet 144643), 9.42 mm per turn on a worm (joints.py): 31 mm/s. The same
// motor turns the gripper tower by 41 deg/s without load; the camera frames of the recorded order look slower,
// so 30. Cylinders, oven and turntable are estimates.
/** @type {Limits} */
const WORM = { speed: 31, acceleration: 90 };
/** @type {Limits} */
const CYLINDER = { speed: 80, acceleration: 500 };
/** @type {Record<string, Limits>} */
export const LIMITS = {
  hbw_travel: WORM, hbw_lift: WORM, hbw_fork: WORM,
  vgr_lift: WORM, vgr_extend: WORM, vgr_rotate: { speed: 30, acceleration: 60 },
  mpo_crane_travel: { speed: 60, acceleration: 200 }, mpo_crane_lower: CYLINDER, mpo_eject: CYLINDER,
  mpo_oven_door: CYLINDER, mpo_oven_feeder: { speed: 40, acceleration: 150 },
  mpo_turntable: { speed: 60, acceleration: 180 },
  sld_eject_white: CYLINDER, sld_eject_red: CYLINDER, sld_eject_blue: CYLINDER,
  // The position feed of the camera jumps from pose to pose; this makes a jump read as a movement.
  pan: { speed: 90, acceleration: 720 }, tilt: { speed: 90, acceleration: 720 },
};
/** @type {Limits} */
const DEFAULT_LIMITS = { speed: 40, acceleration: 120 };
/** Belts and the saw: degrees per second. @type {Limits} */
const SPIN_LIMITS = { speed: 900, acceleration: 900 };

// The control below is stable only for short steps; a slow page has frames of 100 ms.
const LONGEST_STEP_S = 1 / 120;
const SETTLED = 1e-3;

/** @typedef {{ value: number, velocity: number, target: number, spin: number | null, pace: number, limits: Limits, range: [number, number] | null }} Axis */

export class Drive {
  /**
   * @param {JointSpec[]} specs
   * @param {Record<string, Limits>} limits
   */
  constructor(specs, limits = LIMITS) {
    /** @type {Map<string, Axis>} */
    this.axes = new Map(specs.map((spec) => [spec.name, {
      value: spec.rest, velocity: 0, target: spec.rest, pace: 1,
      // A continuous joint has no place to be, only a speed.
      spin: spec.kind === 'continuous' ? 0 : null,
      limits: limits[spec.name] ?? (spec.kind === 'continuous' ? SPIN_LIMITS : DEFAULT_LIMITS),
      range: spec.range,
    }]));
  }

  /** @param {string} name */
  axis(name) {
    const axis = this.axes.get(name);
    if (!axis) throw new Error('no joint ' + name);
    return axis;
  }

  /** @param {string} name */
  value(name) { return this.axis(name).value; }

  /** The joint is here now, moving at velocity: taken over from another source, not a movement.
   * @param {string} name @param {number} value @param {number} velocity */
  place(name, value, velocity = 0) {
    const axis = this.axis(name);
    axis.value = axis.target = value;
    const top = axis.limits.speed;
    axis.velocity = Math.min(Math.max(velocity, -top), top);
    if (axis.spin !== null) axis.spin = axis.velocity;
  }

  /** Go there. pace 2 is twice as fast, for a display that is behind.
   * @param {Values} targets @param {number} pace */
  aim(targets, pace = 1) {
    for (const [name, target] of Object.entries(targets)) {
      const axis = this.axis(name);
      if (axis.spin !== null) throw new Error(name + ' turns without end; use spin()');
      if (!Number.isFinite(target)) throw new Error(`${name}: ${target} is no target`);
      axis.target = clamp(target, axis.range);
      axis.pace = pace;
    }
  }

  /** Turn a belt or the saw at this many degrees per second; 0 runs it down.
   * @param {string} name @param {number} speed */
  spin(name, speed) {
    const axis = this.axis(name);
    if (axis.spin === null) throw new Error(name + ' does not turn without end; use aim()');
    axis.spin = speed;
  }

  /** Stop as soon as the joint can, without a jolt. @param {string} name */
  hold(name) {
    const axis = this.axis(name);
    if (axis.spin !== null) { axis.spin = 0; return; }
    const way = axis.velocity * Math.abs(axis.velocity) / (2 * axis.limits.acceleration * axis.pace);
    axis.target = clamp(axis.value + way, axis.range);
  }

  /** @param {Iterable<string>} names */
  settled(names) {
    for (const name of names) {
      const { value, target, velocity, spin } = this.axis(name);
      if (spin !== null ? Math.abs(velocity - spin) > SETTLED : value !== target || velocity !== 0) return false;
    }
    return true;
  }

  /** Moves everything on by this time; the names of the joints that moved. @param {number} seconds */
  step(seconds) {
    /** @type {string[]} */
    const moved = [];
    const count = Math.max(1, Math.ceil(seconds / LONGEST_STEP_S - 1e-9));
    for (const [name, axis] of this.axes) {
      const before = axis.value;
      if (axis.spin === null && axis.value === axis.target && axis.velocity === 0) continue;
      for (let i = 0; i < count; i++) stepAxis(axis, seconds / count);
      if (axis.value !== before) moved.push(name);
    }
    return moved;
  }
}

/** @param {number} value @param {[number, number] | null} range */
function clamp(value, range) {
  return range ? Math.min(Math.max(value, range[0]), range[1]) : value;
}

/** @param {Axis} axis @param {number} seconds */
function stepAxis(axis, seconds) {
  if (seconds <= 0) return;
  const acceleration = axis.limits.acceleration * axis.pace;
  const change = acceleration * seconds;
  const way = axis.target - axis.value;
  // The highest speed from which the joint can still stop at the target after this step: v * dt + v^2 / 2a = way.
  const braking = acceleration * (Math.sqrt(seconds * seconds + 2 * Math.abs(way) / acceleration) - seconds);
  const wanted = axis.spin ?? Math.sign(way) * Math.min(axis.limits.speed * axis.pace, braking);
  axis.velocity += Math.min(Math.max(wanted - axis.velocity, -change), change);
  axis.value += axis.velocity * seconds;
  if (axis.spin !== null) return;
  if (Math.abs(axis.target - axis.value) < SETTLED && Math.abs(axis.velocity) <= change) {
    axis.value = axis.target;
    axis.velocity = 0;
  }
  const inside = clamp(axis.value, axis.range);
  // The end stop.
  if (inside !== axis.value) { axis.value = inside; axis.velocity = 0; }
}
