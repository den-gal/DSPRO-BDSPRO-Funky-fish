// The page has the same camera as Python and as the solved one. Run by tests/test_factory_page.py.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { LENS, realAngles } from '../../factory_io/camera/page/camera_lens.js';

const SOLVED = JSON.parse(readFileSync(new URL('../../assets/factory_24v/verify/cameras/pan_tilt.json', import.meta.url)));

test('the page turns the camera to the solved angles, and sees as much', () => {
  for (const reported of [-88, 0, 88]) {
    const { pan, tilt } = realAngles({ pan: reported, tilt: reported });
    assert.ok(Math.abs(pan - (SOLVED.pan_scale * reported + SOLVED.pan_zero)) < 0.02);
    assert.ok(Math.abs(tilt - (SOLVED.tilt_scale * reported + SOLVED.tilt_zero)) < 0.02);
  }
  assert.ok(Math.abs(LENS.focal - SOLVED.fx) < 0.05);
  assert.deepEqual([LENS.width, LENS.height], [SOLVED.W, SOLVED.H]);
});
