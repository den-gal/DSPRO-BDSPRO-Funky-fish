// @ts-check
// The surface of a hose that hangs between things that move. Several hoses move in every frame of an order, so
// a tube is made once and then only rewritten: a new three.js TubeGeometry for each of them took a third of the
// script time of a frame. No three.js in this file.

/** @typedef {{ x: number, y: number, z: number }} Point */

export const SIDES = 10;
const RINGS_PER_POINT = 12;
const LEAST_RINGS = 16;
// Enough to spread the rings evenly: the curve bends little between two of its points.
const LENGTHS_PER_SPAN = 16;
// Below this (square root of metres) two points are one, the same rule as in three.js.
const SAME_POINT = 1e-4;
const COS = Array.from({ length: SIDES }, (_, side) => Math.cos(2 * Math.PI * side / SIDES));
const SIN = Array.from({ length: SIDES }, (_, side) => Math.sin(2 * Math.PI * side / SIDES));

/** @param {Point} a @param {Point} b */
const knot = (a, b) => Math.sqrt(Math.hypot(b.x - a.x, b.y - a.y, b.z - a.z));
/** The point as far behind end as next is before it. @param {Point} end @param {Point} next @returns {Point} */
const beyond = (end, next) => ({ x: 2 * end.x - next.x, y: 2 * end.y - next.y, z: 2 * end.z - next.z });

export class Tube {
  /** @param {number} points how many points the hose goes through @param {number} radius */
  constructor(points, radius) {
    this.radius = radius;
    this.rings = Math.max(LEAST_RINGS, points * RINGS_PER_POINT) + 1;
    this.positions = new Float32Array(3 * this.rings * SIDES);
    this.normals = new Float32Array(3 * this.rings * SIDES);
    this.index = new Uint16Array(6 * (this.rings - 1) * SIDES);
    /** Around the whole tube. */
    this.sphere = { x: 0, y: 0, z: 0, radius: 0 };
    /** For each span four coefficients of its cubic for x, then for y and z. */
    this.cubics = new Float64Array(12 * (points - 1));
    /** The length of the curve up to each sample. */
    this.lengths = new Float64Array((points - 1) * LENGTHS_PER_SPAN + 1);
    let i = 0;
    for (let ring = 0; ring + 1 < this.rings; ring++) {
      for (let side = 0; side < SIDES; side++) {
        const [a, b] = [ring * SIDES + side, ring * SIDES + (side + 1) % SIDES];
        for (const vertex of [a, b, a + SIDES, b, b + SIDES, a + SIDES]) this.index[i++] = vertex;
      }
    }
  }

  // The centripetal Catmull-Rom curve of three.js: the exported mesh is drawn along that one.
  /** @param {Point[]} points */
  fitCurve(points) {
    const last = points.length - 1;
    for (let span = 0; span < last; span++) {
      const [p1, p2] = [points[span], points[span + 1]];
      const p0 = span > 0 ? points[span - 1] : beyond(p1, p2);
      const p3 = span + 1 < last ? points[span + 2] : beyond(p2, p1);
      let [d0, d1, d2] = [knot(p0, p1), knot(p1, p2), knot(p2, p3)];
      if (d1 < SAME_POINT) d1 = 1;
      if (d0 < SAME_POINT) d0 = d1;
      if (d2 < SAME_POINT) d2 = d1;
      this.fitSpan(12 * span, p0.x, p1.x, p2.x, p3.x, d0, d1, d2);
      this.fitSpan(12 * span + 4, p0.y, p1.y, p2.y, p3.y, d0, d1, d2);
      this.fitSpan(12 * span + 8, p0.z, p1.z, p2.z, p3.z, d0, d1, d2);
    }
  }

  /** @param {number} at @param {number} x0 @param {number} x1 @param {number} x2 @param {number} x3
   * @param {number} d0 @param {number} d1 @param {number} d2 */
  fitSpan(at, x0, x1, x2, x3, d0, d1, d2) {
    const from = d1 * ((x1 - x0) / d0 - (x2 - x0) / (d0 + d1) + (x2 - x1) / d1);
    const to = d1 * ((x2 - x1) / d1 - (x3 - x1) / (d1 + d2) + (x3 - x2) / d2);
    this.cubics[at] = x1;
    this.cubics[at + 1] = from;
    this.cubics[at + 2] = 3 * (x2 - x1) - 2 * from - to;
    this.cubics[at + 3] = 2 * (x1 - x2) + from + to;
  }

  /** @param {number} at @param {number} u */
  valueOf(at, u) {
    const c = this.cubics;
    return c[at] + u * (c[at + 1] + u * (c[at + 2] + u * c[at + 3]));
  }

  /** @param {number} at @param {number} u */
  slopeOf(at, u) {
    const c = this.cubics;
    return c[at + 1] + u * (2 * c[at + 2] + u * 3 * c[at + 3]);
  }

  measureCurve() {
    let [x, y, z] = [this.cubics[0], this.cubics[4], this.cubics[8]];
    for (let i = 1; i < this.lengths.length; i++) {
      const span = Math.floor((i - 1) / LENGTHS_PER_SPAN);
      const u = i / LENGTHS_PER_SPAN - span;
      const [nextX, nextY, nextZ] = [this.valueOf(12 * span, u), this.valueOf(12 * span + 4, u), this.valueOf(12 * span + 8, u)];
      this.lengths[i] = this.lengths[i - 1] + Math.hypot(nextX - x, nextY - y, nextZ - z);
      [x, y, z] = [nextX, nextY, nextZ];
    }
  }

  /** Puts the tube through these points; as many as it was made for. @param {Point[]} points */
  follow(points) {
    this.fitCurve(points);
    this.measureCurve();
    const { lengths, positions, normals, radius, rings } = this;
    const total = lengths[lengths.length - 1];
    const low = [Infinity, Infinity, Infinity];
    const high = [-Infinity, -Infinity, -Infinity];
    let sample = 1;
    // Direction of the curve, and a normal that is carried along it without turning about it.
    let [tx, ty, tz] = [0, 0, 1];
    let [nx, ny, nz] = [0, 0, 0];
    for (let ring = 0, i = 0; ring < rings; ring++) {
      const wanted = total * ring / (rings - 1);
      while (sample < lengths.length - 1 && lengths[sample] < wanted) sample++;
      const step = lengths[sample] - lengths[sample - 1];
      const share = step > 0 ? Math.min(1, (wanted - lengths[sample - 1]) / step) : 0;
      const span = Math.floor((sample - 1) / LENGTHS_PER_SPAN);
      const u = (sample - 1 + share) / LENGTHS_PER_SPAN - span;
      const at = 12 * span;
      const [x, y, z] = [this.valueOf(at, u), this.valueOf(at + 4, u), this.valueOf(at + 8, u)];

      const [dx, dy, dz] = [this.slopeOf(at, u), this.slopeOf(at + 4, u), this.slopeOf(at + 8, u)];
      const speed = Math.hypot(dx, dy, dz);
      // Between two points in one place the curve has no direction and keeps the last one.
      if (speed > 1e-9) [tx, ty, tz] = [dx / speed, dy / speed, dz / speed];
      if (ring === 0) {
        // The axis that is most across the curve.
        const [ax, ay, az] = [Math.abs(tx), Math.abs(ty), Math.abs(tz)];
        if (ax <= ay && ax <= az) nx = 1; else if (ay <= az) ny = 1; else nz = 1;
      }
      const along = nx * tx + ny * ty + nz * tz;
      [nx, ny, nz] = [nx - along * tx, ny - along * ty, nz - along * tz];
      const size = Math.hypot(nx, ny, nz);
      [nx, ny, nz] = [nx / size, ny / size, nz / size];
      const [bx, by, bz] = [ty * nz - tz * ny, tz * nx - tx * nz, tx * ny - ty * nx];

      for (let side = 0; side < SIDES; side++, i += 3) {
        const [cos, sin] = [COS[side], SIN[side]];
        normals[i] = cos * nx + sin * bx;
        normals[i + 1] = cos * ny + sin * by;
        normals[i + 2] = cos * nz + sin * bz;
        positions[i] = x + radius * normals[i];
        positions[i + 1] = y + radius * normals[i + 1];
        positions[i + 2] = z + radius * normals[i + 2];
      }
      low[0] = Math.min(low[0], x); low[1] = Math.min(low[1], y); low[2] = Math.min(low[2], z);
      high[0] = Math.max(high[0], x); high[1] = Math.max(high[1], y); high[2] = Math.max(high[2], z);
    }
    this.sphere.x = (low[0] + high[0]) / 2;
    this.sphere.y = (low[1] + high[1]) / 2;
    this.sphere.z = (low[2] + high[2]) / 2;
    // A little more, because the vertices are kept in single precision.
    this.sphere.radius = 1.0001 * (Math.hypot(high[0] - low[0], high[1] - low[1], high[2] - low[2]) / 2 + radius);
  }
}
