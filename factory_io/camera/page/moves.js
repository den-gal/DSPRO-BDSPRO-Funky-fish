// @ts-check
// What a station does, as short lists of steps, and who does which list. A step gives joints their targets
// and is over when all of them are there. The order of the steps keeps the arms out of the way: up, in,
// turn, out, down. A new list may start from any position, so a station can be interrupted at any time.
// No three.js and no page in this file: tests/js/ runs it in node.

import { CAMERA_STATION } from './station_names.js';

/** @import { JointSpec, JointsFile, Values } from './formats.js' */
/** @import { Drive } from './drive.js' */
/** @typedef {{ aim?: Values, spin?: Values }} Step */
/** @typedef {{ station: string, steps: Step[] }} Move */

// A move shows where the gripper goes and takes nothing, so the cup stops short of the surface.
const GRIPPER_CLEARANCE_MM = 10;

/** The lift at which the arm of the gripper may turn. @param {JointsFile} file */
const travelLift = (file) => file.joints.find((joint) => joint.name === 'vgr_lift')?.travel ?? 0;

/** The gripper to these values from anywhere. @param {JointsFile} file @param {Values} to @returns {Step[]} */
export function gripperSteps(file, to) {
  return [
    { aim: { vgr_lift: travelLift(file) } },
    { aim: { vgr_extend: 0 } },
    { aim: { vgr_rotate: to.vgr_rotate } },
    { aim: { vgr_extend: to.vgr_extend } },
    { aim: { vgr_lift: to.vgr_lift } },
  ];
}

/** The crane of the warehouse; the fork must be in before it travels. @param {JointsFile} _ @param {Values} to @returns {Step[]} */
export function craneSteps(_, to) {
  return [
    { aim: { hbw_fork: 0 } },
    { aim: { hbw_travel: to.hbw_travel, hbw_lift: to.hbw_lift } },
    { aim: { hbw_fork: to.hbw_fork ?? 0 } },
  ];
}

/** @param {JointsFile} _ @param {Values} to @returns {Step[]} */
export function ovenSteps(_, to) {
  const { mpo_crane_lower = 0, mpo_eject = 0, mpo_oven_door = 0, mpo_oven_feeder = 0, ...rest } = to;
  const open = mpo_oven_feeder > 0;
  return [
    { aim: { mpo_crane_lower: 0, mpo_eject: 0 } },
    // The feeder passes the door: open it first, close it last.
    ...(open ? [{ aim: { mpo_oven_door } }] : []),
    { aim: { ...rest, mpo_oven_feeder } },
    { aim: { mpo_oven_door, mpo_crane_lower, mpo_eject } },
  ];
}

/** The way of each station to a set of values; a station without a rule goes straight there. */
/** @type {Record<string, (file: JointsFile, to: Values) => Step[]>} */
const WAYS = { VGR: gripperSteps, HBW: craneSteps, MPO: ovenSteps };

/** @param {JointsFile} file @param {string} station @param {Values} to @returns {Step[]} */
export function wayTo(file, station, to) { return WAYS[station]?.(file, to) ?? [{ aim: to }]; }

/** Named moves for a page or a stream, made from the poses of joints.json. @param {JointsFile} file */
export function movesOf(file) {
  const poses = file.poses ?? {};
  /** @type {Record<string, Move>} */
  const moves = {};
  for (const [name, pose] of Object.entries(poses.VGR ?? {})) {
    const lift = name === 'park' || name === 'idle' ? pose.vgr_lift : Math.max(travelLift(file), pose.vgr_lift - GRIPPER_CLEARANCE_MM);
    moves['gripper ' + name] = { station: 'VGR', steps: gripperSteps(file, { ...pose, vgr_lift: lift }) };
  }
  for (const [name, pose] of Object.entries(poses.HBW ?? {})) {
    moves['crane ' + name] = { station: 'HBW', steps: craneSteps(file, pose) };
  }
  if (poses.MPO?.oven_open) {
    const still = { ...idlePose(file, 'MPO'), mpo_turntable: 0 };
    moves['oven open'] = { station: 'MPO', steps: ovenSteps(file, { ...still, ...poses.MPO.oven_open }) };
    moves['oven close'] = { station: 'MPO', steps: ovenSteps(file, still) };
  }
  const belt = file.joints.find((joint) => joint.name === 'sld_belt');
  if (belt) {
    moves['belt run'] = { station: 'SLD', steps: [{ spin: { sld_belt: belt.speed } }] };
    moves['belt stop'] = { station: 'SLD', steps: [{ spin: { sld_belt: 0 } }] };
  }
  return moves;
}

/** Where a station waits, by its pose "idle"; {} if it waits as the parts are exported.
 * @param {JointsFile} file @param {string} station @returns {Values} */
export function idlePose(file, station) { return file.poses?.[station]?.idle ?? {}; }

/** What each station does when it goes idle: everything in, then to its rest. @param {JointsFile} file */
export function idleMoves(file) {
  /** @type {Move[]} */
  const idle = [];
  for (const station of new Set(file.joints.map((joint) => joint.station))) {
    const joints = file.joints.filter((joint) => joint.station === station);
    // The camera is no machine of the order; it follows its own source.
    if (station === CAMERA_STATION) continue;
    const spin = Object.fromEntries(joints.filter((joint) => joint.kind === 'continuous').map((joint) => [joint.name, 0]));
    const rest = Object.fromEntries(joints.filter((joint) => joint.kind !== 'continuous').map((joint) => [joint.name, joint.rest]));
    const to = { ...rest, ...idlePose(file, station) };
    const steps = wayTo(file, station, to);
    idle.push({ station, steps: [{ ...steps[0], spin }, ...steps.slice(1)] });
  }
  return idle;
}

/** Each station works through its own steps; several stations at a time. */
export class Movers {
  /** @param {Drive} drive @param {JointSpec[]} specs */
  constructor(drive, specs) {
    this.drive = drive;
    /** @type {Map<string, string[]>} */
    this.jointsOf = new Map();
    for (const spec of specs) this.jointsOf.set(spec.station, [...(this.jointsOf.get(spec.station) ?? []), spec.name]);
    /** Station to the moves it still has to do; the first is the one it is at. @type {Map<string, Step[][]>} */
    this.queues = new Map();
  }

  /** Throws if a step names a joint that this station does not have, or asks for what the joint cannot do. A move may
   * come from a stream, and an error halfway through it would come back in every frame. @param {Move} move */
  check({ station, steps }) {
    const own = this.jointsOf.get(station);
    if (!own) throw new Error('no station ' + station);
    if (!Array.isArray(steps) || !steps.length) throw new Error(`a move of ${station} without steps`);
    for (const step of steps) {
      for (const [values, turns] of /** @type {[Values, boolean][]} */ ([[step.aim ?? {}, false], [step.spin ?? {}, true]])) {
        for (const [name, value] of Object.entries(values)) {
          if (!own.includes(name)) throw new Error(`${station} has no joint ${name}`);
          if ((this.drive.axis(name).spin !== null) !== turns) throw new Error(`${name} ${turns ? 'goes to a value' : 'turns without end'}`);
          if (!Number.isFinite(value)) throw new Error(`${name}: ${value} is no number`);
        }
      }
    }
  }

  /** Do this move now and forget what the station was doing; with wait, do it after that.
   * @param {Move} move @param {{ wait?: boolean }} options */
  run({ station, steps }, { wait = false } = {}) {
    const queue = this.queues.get(station);
    if (wait && queue?.length) { queue.push([...steps]); return; }
    this.stop(station);
    this.queues.set(station, [[...steps]]);
    this.begin(station);
  }

  /** @param {string} station */
  stop(station) {
    this.queues.delete(station);
    for (const name of this.jointsOf.get(station) ?? []) this.drive.hold(name);
  }

  stopAll() { for (const station of this.jointsOf.keys()) this.stop(station); }

  get busy() { return this.queues.size > 0; }

  /** @param {string} station */
  begin(station) {
    const queue = this.queues.get(station);
    const step = queue?.[0]?.[0];
    if (!queue || !step) return;
    // Moves that wait mean that the display is behind what it shows, so it hurries.
    this.drive.aim(step.aim ?? {}, queue.length);
    for (const [name, speed] of Object.entries(step.spin ?? {})) this.drive.spin(name, speed);
  }

  /** Call after each step of the drive: starts what comes next where a step is done. */
  advance() {
    for (const [station, queue] of [...this.queues]) {
      while (queue.length) {
        const step = queue[0][0];
        if (step && !this.drive.settled(Object.keys(step.aim ?? {}))) break;
        queue[0].shift();
        if (!queue[0].length) queue.shift();
        this.begin(station);
      }
      if (!queue.length) this.queues.delete(station);
    }
  }
}
