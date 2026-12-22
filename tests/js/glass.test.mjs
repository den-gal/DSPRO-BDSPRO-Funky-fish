// Clear plastic without refraction: what the page draws instead of the glass of the part files.
// Run by tests/test_factory_page.py, or: node --test tests/js/glass.test.mjs
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { load, withoutThree } from './with_three.mjs';

const skip = withoutThree;
// Linear colours as in the part files (stations/cad.py, stations/ssc.py).
const CLEAR = { transmission: 0.95, colour: [0.776, 0.791, 0.807], glow: [0, 0, 0] };
const LIT_LAMP = { transmission: 0.8, colour: [0.479, 0.021, 0.013], glow: [0.058, 0.003, 0.002] };
const LIGHT = 0.7;

function made(THREE, { transmission, colour, glow }) {
  return new THREE.MeshPhysicalMaterial({
    transmission, color: new THREE.Color(...colour), emissive: new THREE.Color(...glow), side: THREE.DoubleSide,
  });
}
/** What three.js computes for one face of a glass that does not bend: a tinted share of what is behind it, and its own surface. */
const throughFace = ({ transmission, colour, glow }, behind) => colour.map((c, k) => transmission * c * behind[k] + (1 - transmission) * c * LIGHT + glow[k]);
/** A wall has a face at the back and one at the front, and three.js draws both. */
const throughGlass = (glass, behind) => throughFace(glass, throughFace(glass, behind));
/** What the graphics card makes of the material, by its blending factors. */
function blended(THREE, material, behind) {
  assert.equal(material.blending, THREE.CustomBlending);
  assert.equal(material.blendSrc, THREE.OneFactor);
  assert.equal(material.blendDst, THREE.ConstantColorFactor);
  const [own, glow, tint] = [material.color, material.emissive, material.blendColor].map((colour) => colour.toArray());
  return own.map((c, k) => c * LIGHT + glow[k] + tint[k] * behind[k]);
}

test('it looks like the glass in front of anything', { skip }, async () => {
  const { THREE, drawPlain } = await load('page/glass.js');
  for (const glass of [CLEAR, LIT_LAMP]) {
    const material = made(THREE, glass);
    drawPlain(material);
    // Darkness, a white part, a blue hose, and the bulb in the lamp.
    for (const behind of [[0, 0, 0], [0.9, 0.9, 0.9], [0.05, 0.1, 0.5], [25, 22, 17]]) {
      blended(THREE, material, behind).forEach((value, k) => assert.ok(Math.abs(value - throughGlass(glass, behind)[k]) < 1e-6));
    }
  }
});

test('three.js draws nothing twice for it', { skip }, async () => {
  const { THREE, drawPlain } = await load('page/glass.js');
  const material = made(THREE, CLEAR);
  drawPlain(material);
  // Transmission asks for a second picture of the scene, two sides of a transparent thing for a second pass.
  assert.equal(material.transmission, 0);
  assert.equal(material.transparent, true);
  assert.ok(material.side !== THREE.DoubleSide || material.forceSinglePass);
});
