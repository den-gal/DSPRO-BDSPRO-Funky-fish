// @ts-check
// The value of a timeline track, the same rule as in assets/factory_24v/timelines/playback.py. Apart from the player, so that it runs without three.js.

/** @import { Key } from './formats.js' */

/** The share of the way after so many seconds: speeding up for ramp seconds, constant, braking for as long.
 * @param {number} seconds @param {number} duration @param {number} ramp @returns {number} */
function progress(seconds, duration, ramp) {
  ramp = Math.min(ramp, duration / 2);
  if (ramp <= 0) return seconds / duration;
  if (seconds > duration / 2) return 1 - progress(duration - seconds, duration, ramp);
  if (seconds < ramp) return seconds * seconds / (2 * ramp * (duration - ramp));
  return (seconds - ramp / 2) / (duration - ramp);
}

/** Value of a track [[t, value, ramp?], ...] at time t: the first value before it, the last after it.
 * @param {Key[]} track @param {number} t @returns {number} */
export function valueAt(track, t) {
  if (t <= track[0][0]) return track[0][1];
  const last = track[track.length - 1];
  if (t >= last[0]) return last[1];
  let low = 0;
  let high = track.length - 1;
  while (high - low > 1) {
    const middle = (low + high) >> 1;
    if (track[middle][0] <= t) low = middle; else high = middle;
  }
  const [t0, v0] = track[low];
  const [t1, v1, ramp = 0] = track[high];
  return v0 + (v1 - v0) * progress(t - t0, t1 - t0, ramp);
}
