// How the page draws a picture (factory_io/camera/page/picture.js), as far as that needs no graphics card.
// Run by tests/test_factory_page.py, or: node --test tests/js/picture.test.mjs
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { load, withoutThree } from './with_three.mjs';

const skip = withoutThree;

test('for each new size of the window the small pictures get new textures and the old ones go', { skip }, async () => {
  const { Picture } = await load('page/picture.js');
  const picture = new Picture(/** @type {any} */ ({ capabilities: { isWebGL2: true }, getDrawingBufferSize: (/** @type {any} */ size) => size.set(800, 600) }));
  let gone = 0;
  picture.small.set('200x150', /** @type {any} */ ({ dispose: () => { gone += 1; } }));
  picture.resize(1000, 700);
  assert.deepEqual([gone, picture.small.size], [1, 0]);
});
