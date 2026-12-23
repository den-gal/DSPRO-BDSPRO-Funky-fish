// The exposure of a frame of the pan-tilt camera (factory_io/camera/page/frame_exposure.js).
// Run by tests/test_factory_page.py, or: node --test tests/js/frame_exposure.test.mjs
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { load, withoutThree } from './with_three.mjs';

const skip = withoutThree;
const { SAMPLE, exposureFrom } = skip ? { SAMPLE: { width: 0, height: 0 }, exposureFrom: () => null } : await load('page/frame_exposure.js');
const { lightOfFilm } = skip ? { lightOfFilm: () => 0 } : await load('page/tone.js');
const PLACES = SAMPLE.width * SAMPLE.height;

/** The brightness, 0 to 255, that the camera gives to this much light: lightOfFilm() searched backwards. @param {number} light */
function shownFor(light) {
  let [low, high] = [0, 1];
  for (let step = 0; step < 30; step++) { const middle = (low + high) / 2; if (lightOfFilm(middle) < light) low = middle; else high = middle; }
  return Math.round(255 * low);
}

/** A grey picture. @param {(place: number) => number} light of each place */
const picture = (light) => Uint8ClampedArray.from({ length: 4 * PLACES }, (_, i) => (i % 4 === 3 ? 255 : shownFor(light(Math.floor(i / 4)))));
/** Light of the factory, dark to bright. @param {number} place */
const factory = (place) => 0.15 + 1.2 * ((place * 37) % 101) / 101;

for (const exposure of [0.6, 1, 1.7]) {
  test(`a frame that has taken ${exposure} times the light says so`, { skip }, () => {
    const found = exposureFrom(picture((place) => exposure * factory(place)), picture(factory));
    assert.ok(found !== null && Math.abs(found / exposure - 1) < 0.03, `${found}`);
  });
}

test('what stands before the camera or behind the factory does not count', { skip }, () => {
  // In the frame a third of the places shows somebody in a dark coat. Another fifth is the room, where the model is white.
  const frame = picture((place) => (place % 3 === 0 ? 0.2 : place % 5 === 0 ? 0.5 : 1.4 * factory(place)));
  const model = picture((place) => (place % 5 === 0 ? 40 : factory(place)));
  const found = exposureFrom(frame, model);
  assert.ok(found !== null && Math.abs(found / 1.4 - 1) < 0.2, `${found}`);
});

test('a frame without the factory changes nothing, and a black one does not either', { skip }, () => {
  assert.equal(exposureFrom(picture(factory), picture(() => 40)), null);
  assert.equal(exposureFrom(picture(() => 0), picture(factory)), null);
});
