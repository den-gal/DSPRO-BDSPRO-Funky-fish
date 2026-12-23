// @ts-check
// How much of a picture the page draws. While nothing moves always all of it. While something moves a slow graphics card may leave
// something out, but only once the frames stumble: how the factory looks comes first.

/** neighbours: glossy surfaces show what is near them. size: of the drawing as a share of the canvas, each way. coarse: fewer triangles
 * for what is far away (coarse.js). @typedef {{ neighbours: boolean, size: number, coarse: boolean }} Effort */
/** auto: the whole picture, less while something moves if this computer is too slow for it. full: always the whole one, to the last
 * triangle. fast: always less. @typedef {'auto' | 'full' | 'fast'} Quality */

/** @type {Effort} */
export const WHOLE = { neighbours: true, size: 1, coarse: false };
/** Step by step, with the share of the time of the first step that each takes. Pixels go first: without its neighbours a black brick
 * shows only the ceiling, and that is another picture. @type {(Effort & { takes: number })[]} */
const WHILE_MOVING = [
  { neighbours: true, size: 1, coarse: true, takes: 1 },
  { neighbours: true, size: 0.8, coarse: true, takes: 0.75 },
  { neighbours: true, size: 0.65, coarse: true, takes: 0.6 },
  { neighbours: false, size: 0.65, coarse: true, takes: 0.45 },
];
/** What the fastest quality shows while nothing moves. @type {Effort} */
const PLAIN = { neighbours: false, size: 1, coarse: true };
// Fewer than 20 frames in a second count as slow; so many of them in a row are no accident.
const SLOW_FRAME_MS = 50;
const SLOW_FRAMES = 8;
// So many frames in a row must be fast enough for the step before, by this margin, until the page goes back to it.
const FAST_FRAMES = 90;
const MARGIN = 0.7;

export class Saving {
  constructor() {
    /** @type {Quality} */
    this.quality = 'auto';
    this.step = 0;
    this.slow = 0;
    this.fast = 0;
  }

  /** Also a new chance on a page that was too slow before. @param {Quality} quality */
  choose(quality) {
    this.quality = quality;
    this.step = this.slow = this.fast = 0;
  }

  /** @param {boolean} moving @returns {Effort} */
  effort(moving) {
    if (this.quality === 'fast') return moving ? WHILE_MOVING[WHILE_MOVING.length - 1] : PLAIN;
    return moving && this.quality === 'auto' ? WHILE_MOVING[this.step] : WHOLE;
  }

  /** One frame while something moved took this long. @param {number} ms */
  judge(ms) {
    this.slow = ms > SLOW_FRAME_MS ? this.slow + 1 : 0;
    const before = WHILE_MOVING[this.step - 1];
    this.fast = before && ms * before.takes / WHILE_MOVING[this.step].takes < MARGIN * SLOW_FRAME_MS ? this.fast + 1 : 0;
    if (this.slow >= SLOW_FRAMES && this.step < WHILE_MOVING.length - 1) this.step += 1;
    else if (this.fast >= FAST_FRAMES) this.step -= 1;
    else return;
    this.slow = this.fast = 0;
  }
}
