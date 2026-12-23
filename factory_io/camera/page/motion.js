// @ts-check
// Who moves the joints: the timeline, at exact times, or targets set by hand or by a stream (drive.js).
// The page and any later source only call the methods of Motion. No page and no scene in this file.

/** @import { JointsFile, Values } from './formats.js' */
/** @import { Joints, Player } from '../joint_player.js' */
/** @import { Move } from './moves.js' */
import { Drive } from './drive.js';
import { Movers, idleMoves, movesOf, wayTo } from './moves.js';
import { valueAt } from './track.js';

const CAMERA_JOINTS = new Set(['pan', 'tilt']);
// Two values of a joint that nobody can tell apart, mm or degrees.
const SAME = 0.5;

export class Motion {
  /** @param {JointsFile} file @param {Joints} joints @param {Player | null} player */
  constructor(file, joints, player) {
    // A joint that follows another one is no axis: Joints turns it with its leader.
    const specs = file.joints.filter((spec) => joints.has(spec.name) && !spec.follows);
    this.file = { ...file, joints: specs };
    this.joints = joints;
    this.player = player;
    this.specs = specs;
    this.drive = new Drive(specs);
    this.movers = new Movers(this.drive, specs);
    this.moves = movesOf(this.file);
    /** timeline: the player sets the joints. targets: the drive does. returning: the drive brings them
     * back to where the timeline has them. @type {'timeline' | 'targets' | 'returning'} */
    this.mode = player ? 'timeline' : 'targets';
    this.playing = false;
    this.loop = true;
    this.time = 0;
    /** @type {number | null} */
    this.shownTime = null;
    // The real camera drives pan and tilt while there is a position from it, in every mode.
    this.cameraIsLive = false;
    for (const spec of specs) this.drive.place(spec.name, joints.value(spec.name));
  }

  get duration() { return this.player?.duration ?? 0; }

  // --- The timeline ---

  /** Another timeline on the same scene, at the time and in the mode the page is in. Making a player moves the
   * whole scene, so everything is put back. @param {Player} player @param {number} time */
  setPlayer(player, time = this.time) {
    this.player = player;
    this.time = Math.min(time, this.duration);
    player.setState(this.time);
    for (const { name } of this.specs) {
      const byTimeline = this.mode === 'timeline' && !(this.cameraIsLive && CAMERA_JOINTS.has(name));
      if (!byTimeline) this.joints.setJoint(name, this.drive.value(name));
    }
    this.shownTime = null;
  }

  play() {
    if (!this.player) return;
    if (this.time >= this.duration) this.time = 0;
    this.playing = true;
    if (this.mode === 'targets') this.returnToTimeline();
  }

  pause() { this.playing = false; }

  /** The timeline at this time, at once, from any mode. @param {number} time */
  seek(time) {
    if (!this.player || !Number.isFinite(time)) return;
    this.time = Math.min(Math.max(time, 0), this.duration);
    this.mode = 'timeline';
    this.movers.stopAll();
    this.shownTime = null;
  }

  /** The timeline at the time of another clock, in every frame anew: the page has none of its own then.
   * @param {number} time */
  follow(time) {
    this.playing = false;
    this.mode = 'timeline';
    this.time = Math.min(Math.max(time, 0), this.duration);
  }

  /** @param {number} time @returns {Values} */
  timelineValues(time) {
    return Object.fromEntries((this.player?.tracks ?? []).map(([name, track]) => [name, valueAt(track, time)]));
  }

  returnToTimeline() {
    this.mode = 'returning';
    this.movers.stopAll();
    const values = this.timelineValues(this.time);
    for (const station of this.movers.jointsOf.keys()) {
      const to = this.stationValues(station, values);
      if (Object.entries(to).some(([name, value]) => Math.abs(value - this.drive.value(name)) > SAME)) {
        this.movers.run({ station, steps: wayTo(this.file, station, to) });
      }
    }
  }

  /** Where the joints of a station are in values, or now if values does not name them.
   * @param {string} station @param {Values} values */
  stationValues(station, values) {
    /** @type {Values} */
    const to = {};
    for (const spec of this.specs) {
      if (spec.station !== station || spec.kind === 'continuous') continue;
      if (this.cameraIsLive && CAMERA_JOINTS.has(spec.name)) continue;
      to[spec.name] = values[spec.name] ?? this.drive.value(spec.name);
    }
    return to;
  }

  // --- Targets ---

  /** From the timeline to targets, without a jump: the joints go on from the speed they have. @param {number} speed */
  takeOver(speed = 1) {
    if (this.mode !== 'timeline') { this.mode = 'targets'; this.playing = false; return; }
    const before = Math.max(this.time - 0.05, 0);
    const [now, then] = [this.timelineValues(this.time), this.timelineValues(before)];
    for (const spec of this.specs) {
      if (this.cameraIsLive && CAMERA_JOINTS.has(spec.name)) continue;
      const moving = this.playing && this.time > before && spec.name in now;
      const velocity = moving ? (now[spec.name] - then[spec.name]) / (this.time - before) * speed : 0;
      this.drive.place(spec.name, this.joints.value(spec.name), velocity);
      this.drive.hold(spec.name);
    }
    this.mode = 'targets';
    this.playing = false;
  }

  /** @param {Move | string} move a move, or the name of one of moves @param {{ wait?: boolean, speed?: number }} options */
  run(move, { wait = false, speed = 1 } = {}) {
    const found = typeof move === 'string' ? this.moves[move] : move;
    if (!found) throw new Error('no move ' + move);
    this.movers.check(found);
    this.takeOver(speed);
    this.movers.run(found, { wait });
  }

  /** Every station, or one, stops what it does and goes to its rest.
   * @param {{ station?: string, speed?: number }} options */
  idle({ station, speed = 1 } = {}) {
    this.takeOver(speed);
    for (const move of idleMoves(this.file)) {
      if (!station || move.station === station) this.movers.run(move);
    }
  }

  /** The position the real camera reports. The first one is where it is, not a movement to there.
   * @param {{ pan: number, tilt: number }} pose @returns {boolean} true if the camera was put there */
  followCamera({ pan, tilt }) {
    const first = !this.cameraIsLive;
    for (const [name, value] of Object.entries({ pan, tilt })) {
      if (!this.joints.has(name)) continue;
      if (first) {
        this.drive.place(name, value);
        this.joints.setJoint(name, value);
      }
      this.drive.aim({ [name]: value });
    }
    this.cameraIsLive = true;
    return first;
  }

  /** Whether a station is doing something now. @param {string} station */
  isBusy(station) {
    if (this.mode !== 'timeline') return this.movers.queues.has(station);
    const names = this.movers.jointsOf.get(station) ?? [];
    const [before, after] = [this.timelineValues(this.time - 0.2), this.timelineValues(this.time + 0.2)];
    return names.some((name) => before[name] !== after[name]);
  }

  // --- Time ---

  /** Moves on by this time, speed times as fast; true if a joint moved. The camera keeps real time.
   * @param {number} seconds @param {number} speed */
  step(seconds, speed = 1) {
    let moved = false;
    if (this.mode === 'timeline') {
      if (this.playing) {
        this.time += seconds * speed;
        if (this.time >= this.duration) {
          if (this.loop && this.duration > 0) this.time %= this.duration;
          else { this.time = this.duration; this.playing = false; }
        }
      }
      if (this.time !== this.shownTime) {
        this.player?.setState(this.time, this.cameraIsLive ? CAMERA_JOINTS : undefined);
        this.shownTime = this.time;
        moved = true;
      }
    }
    // In timeline mode only the live camera can have a way to go: everything else rests in the drive.
    const live = this.mode === 'timeline' ? seconds : seconds * speed;
    for (const name of this.drive.step(live)) {
      if (this.mode === 'timeline' && !(this.cameraIsLive && CAMERA_JOINTS.has(name))) continue;
      moved = this.joints.setJoint(name, this.drive.value(name)) || moved;
    }
    if (this.mode !== 'timeline') this.movers.advance();
    if (this.mode === 'returning' && !this.movers.busy) {
      this.mode = 'timeline';
      this.shownTime = null;
    }
    return moved;
  }
}
