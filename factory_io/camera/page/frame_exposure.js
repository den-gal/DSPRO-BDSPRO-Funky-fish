// @ts-check
// How much light a frame of the pan-tilt camera has taken. The camera sets its exposure anew for each frame, by up to a factor of two, and
// no rule for that was found (docs/factory_model/look.md). So the view of the model beside a frame is made as bright as that frame.
import { lightOfFilm } from './tone.js';

/** The size in which a frame and the view of the model are compared: a place of 4 x 4 pixels each, so that both need not lie quite on
 * each other. */
export const SAMPLE = { width: 80, height: 60 };
// Only what the model shows neither black nor white says anything: behind the factory the real camera sees a room that the model does not have,
// and there the model is nearly white. What the camera has crushed or burnt out says nothing either.
const [DARKEST, BRIGHTEST] = [0.08, 0.75];
const [CRUSHED, BURNT] = [0.04, 0.96];
// With fewer places than this the frame shows hardly any of the factory.
const FEWEST = 150;
const LARGEST = 2.5;

/** The exposure of the model at which it is as bright as the frame, 1 being that of the look itself. One value of all places, the middle one: so
 * a person before the camera, or a workpiece that is elsewhere, does not count.
 * @param {ArrayLike<number>} frame RGBA of the real camera @param {ArrayLike<number>} model the same places of the model, taken at exposure 1
 * @returns {number | null} null if too little can be compared */
export function exposureFrom(frame, model) {
  const ratios = [];
  for (let i = 0; i < frame.length; i += 4) {
    const real = (frame[i] + frame[i + 1] + frame[i + 2]) / 765;
    const own = (model[i] + model[i + 1] + model[i + 2]) / 765;
    if (own < DARKEST || own > BRIGHTEST || real < CRUSHED || real > BURNT) continue;
    ratios.push(Math.log(lightOfFilm(real) / lightOfFilm(own)));
  }
  if (ratios.length < FEWEST) return null;
  ratios.sort((a, b) => a - b);
  return Math.min(LARGEST, Math.max(1 / LARGEST, Math.exp(ratios[ratios.length >> 1])));
}

/** A picture in the size of SAMPLE, RGBA, rows from the top. @param {CanvasImageSource} picture
 * @param {[number, number, number, number]} [part] x, y, width and height of the part to take, px @returns {Uint8ClampedArray} */
export function sampleOf(picture, part) {
  const { width, height } = SAMPLE;
  const canvas = document.createElement('canvas');
  [canvas.width, canvas.height] = [width, height];
  const context = canvas.getContext('2d', { willReadFrequently: true });
  if (!context) throw new Error('no 2D canvas');
  context.imageSmoothingQuality = 'high';
  if (part) context.drawImage(picture, ...part, 0, 0, width, height); else context.drawImage(picture, 0, 0, width, height);
  return context.getImageData(0, 0, width, height).data;
}
