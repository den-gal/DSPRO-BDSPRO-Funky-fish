// @ts-check
// The value of a timeline track. Apart from the player, so that it runs without three.js.

/** @import { Key } from './formats.js' */

/** @param {number} u */
function eased(u) { return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2; }

/** Value of a track [[t, value, "ease"?], ...] at time t: the first value before it, the last after it.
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
  const [t1, v1, ease] = track[high];
  const u = (t - t0) / (t1 - t0);
  return v0 + (v1 - v0) * (ease === 'ease' ? eased(u) : u);
}
