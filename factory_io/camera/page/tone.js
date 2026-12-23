// @ts-check
// What a phone makes of the light, fitted to its photos of the factory (docs/factory_model/light.md): deep shadows, and the
// brightest places run softly into white instead of being cut off. Everything in the scene is plain light; the curve comes
// last, over the finished picture, because light adds up and what a screen shows of it does not.
import * as THREE from 'three';

// How bright the phone makes the light of light.json.
const EXPOSURE = 1.4;
// Below this it is a photo's shadow, above it runs into white; both parts meet here with the same slope.
const BEND = 0.617;
const [DEEP, DEPTH] = [0.38, 0.14];
const [ROOM, SOFT] = [0.383, 1.1];

/** The curve for a shader, as developed(light, exposure), and light as the bytes of a screen, as screen(light). */
export const DEVELOPED = `
vec3 developed(vec3 light, float exposure) {
  light = max(light, 0.0) * exposure * ${EXPOSURE.toFixed(2)};
  vec3 dark = light * (1.0 - ${DEEP} * exp(-light / ${DEPTH}));
  vec3 bright = 1.0 - ${ROOM} * exp(-(light - ${BEND}) / ${SOFT.toFixed(1)});
  return mix(dark, bright, step(${BEND}, light));
}
vec3 screen(vec3 light) { return mix(12.92 * light, 1.055 * pow(max(light, 1e-6), vec3(1.0 / 2.4)) - 0.055, step(0.0031308, light)); }`;

// What the pan-tilt camera makes of the light, fitted to 19 of its frames (docs/factory_model/look.md): shadows sink into black, and reds are
// strong. Its colour matrix leaves white alone: each row adds up to one. The camera sets its exposure anew for each frame, by up to a
// factor of two; no rule for that was found, so this is the one that suits all of them best.
const MATRIX = [[1.4, -0.5, 0.1], [0.05, 1.0, -0.05], [0.05, 0.2, 0.75]];
const [GAIN, TOP, BLACK] = [7.4, 1.25, 0.055];

/** The same for that camera, as the bytes of a screen: filmed(light). */
export const FILMED = `
vec3 filmed(vec3 light) {
  vec3 own = vec3(${MATRIX.map((row) => `dot(light, vec3(${row.map((share) => share.toFixed(2)).join(', ')}))`).join(', ')});
  vec3 x = max(own, 0.0) * ${GAIN.toFixed(1)};
  return clamp(${TOP.toFixed(2)} * x / (x + 1.0) - ${BLACK}, 0.0, 1.0);
}`;

/** How much light that camera has taken for a grey of this brightness (0 to 1), in a measure of its own: filmed() the other way round.
 * @param {number} shown */
export const lightOfFilm = (shown) => (shown + BLACK) / (TOP - shown - BLACK);

/** @param {number} light */
function developed(light) {
  const x = light * EXPOSURE;
  return x < BEND ? x * (1 - DEEP * Math.exp(-x / DEPTH)) : 1 - ROOM * Math.exp(-(x - BEND) / SOFT);
}

/** The light that shows as this colour. @param {THREE.Color} colour */
export function undeveloped(colour) {
  const channel = (/** @type {number} */ wanted) => {
    let [low, high] = [0, 8];
    for (let i = 0; i < 40; i++) {
      const middle = (low + high) / 2;
      if (developed(middle) < wanted) low = middle; else high = middle;
    }
    return low;
  };
  return new THREE.Color(channel(colour.r), channel(colour.g), channel(colour.b));
}
