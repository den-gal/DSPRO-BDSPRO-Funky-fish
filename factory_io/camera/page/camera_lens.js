// @ts-check
// Where the camera of the station looks and how much it sees. The same numbers as in factory_io/camera/ptu_position.py
// and cam_frame.py; tests/js/camera_lens.test.mjs compares them with assets/factory_24v/verify/cameras/pan_tilt.json.
// No three.js in this file.

/** The joints pan and tilt of the model for a position that the unit reports: its degrees are not degrees.
 * @param {{ pan: number, tilt: number }} reported degrees of i/ptu/pos
 * @returns {{ pan: number, tilt: number }} true degrees; pan 0 is the front of the factory, tilt 0 is level */
export function realAngles({ pan, tilt }) {
  return { pan: 0.7756 * pan - 19.27, tilt: 0.8112 * tilt - 5.11 };
}

/** A frame of i/cam and the focal length of the lens, in pixels. The lens also bends straight lines a little, which
 * the view of the model does not show. */
export const LENS = { width: 320, height: 240, focal: 347.3 };
