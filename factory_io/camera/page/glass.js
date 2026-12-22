// @ts-check
// Clear plastic on the page. The part files say "glass that bends light" (KHR_materials_transmission), for the
// pictures of Blender. For that three.js draws everything opaque once more in every picture, only to have something
// to bend; nobody sees the bend on a cylinder of 1 cm.
import * as THREE from 'three';

const WHITE = new THREE.Color(1, 1, 1);

/**
 * Makes a glass plain transparent: its own surface plus what is behind it times its tint. That is what the glass
 * shows too, without the bend. An opacity could not do it: it takes the same share of each colour, and the bulb in
 * a red cap would be white.
 * @param {THREE.MeshPhysicalMaterial} glass
 */
export function drawPlain(glass) {
  const tint = glass.color.clone().multiplyScalar(glass.transmission);
  // Only the front of a wall is drawn, once, and stands for its back too: that is tinted by the front.
  const both = tint.clone().add(WHITE);
  glass.color.multiplyScalar(1 - glass.transmission).multiply(both);
  glass.emissive.multiply(both);
  glass.blendColor.copy(tint).multiply(tint);
  glass.side = THREE.FrontSide;
  glass.transmission = 0;
  glass.blending = THREE.CustomBlending;
  glass.blendSrc = THREE.OneFactor;
  glass.blendDst = THREE.ConstantColorFactor;
  // Puts it after the opaque things, so that they are there to be tinted.
  glass.transparent = true;
}
