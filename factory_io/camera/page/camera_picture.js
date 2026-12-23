// @ts-check
// The picture of the camera of the station, for a virtual camera that publishes it as i/cam
// (factory_io/camera/model_view.py). The virtual camera says when, so its frames come at its own rate.
import { LENS } from './camera_lens.js';

/** @typedef {'draw' | 'wait' | 'replaced' | 'none'} Answer what the virtual camera says, see model_view.py */

const PATH = '/camera_picture';
/** On every request to the server: which page asks. Two open pages can be two factories; only the one opened last
 * gives the picture. */
export const PAGE_HEADERS = { 'X-Factory-Page': String(Math.random()) };
const RETRY_MS = 2000;
const JPEG_QUALITY = 0.85;

/**
 * Draws a picture each time one is wanted, until nobody wants any from this page.
 * @template T
 * @param {{ ask: (picture: T | null) => Promise<Answer>, draw: () => Promise<T>, pause: () => Promise<void> }} page
 * ask hands over a picture, if there is one, and waits until the next is wanted
 * @returns {Promise<'replaced' | 'none'>}
 */
export async function answerPictures({ ask, draw, pause }) {
  /** @type {T | null} */
  let picture = null;
  for (;;) {
    /** @type {Answer} */
    let answer;
    try {
      answer = await ask(picture);
    } catch {
      // The virtual camera is off. It may come back, and this picture is old by then.
      picture = null;
      await pause();
      continue;
    }
    picture = null;
    if (answer === 'draw') picture = await draw();
    else if (answer !== 'wait') return answer;
  }
}

/** @param {string | null} picture @returns {Promise<Answer>} */
export async function askVirtualCamera(picture) {
  const response = await fetch(PATH, { method: 'POST', headers: PAGE_HEADERS, body: picture });
  // A page without a server (pack_page.py) and an older server know no pictures.
  return response.ok ? /** @type {Answer} */ (await response.text()) : 'none';
}

/** @returns {Promise<void>} */
export function pauseBeforeRetry() { return new Promise((resolve) => { setTimeout(resolve, RETRY_MS); }); }

/** WebGL reads a picture from its lowest row up; here the uppermost comes first. @param {Uint8Array} pixels RGBA @param {number} width px */
export function upright(pixels, width) {
  const turned = new Uint8ClampedArray(pixels.length);
  const row = 4 * width;
  for (let from = 0; from < pixels.length; from += row) turned.set(pixels.subarray(from, from + row), pixels.length - row - from);
  return turned;
}

/** A picture as the real camera sends it. @param {Uint8Array} pixels rows from the bottom up, as WebGL reads them
 * @returns {string} a JPEG as data URI, what an i/cam message carries */
export function jpegOf(pixels) {
  const { width, height } = LENS;
  const image = new ImageData(upright(pixels, width), width, height);
  const canvas = document.createElement('canvas');
  [canvas.width, canvas.height] = [width, height];
  const context = canvas.getContext('2d');
  if (!context) throw new Error('no 2D canvas');
  context.putImageData(image, 0, 0);
  // Not toBlob() or convertToBlob(): those wait until the page has nothing to do, a second and more during an order.
  return canvas.toDataURL('image/jpeg', JPEG_QUALITY);
}
