// What stands in for the scene in the tests of the page.
import { valueAt } from '../../factory_io/camera/page/track.js';

/** Joints without a scene. */
export class FakeJoints {
  constructor(file) {
    this.rest = new Map(file.joints.filter((joint) => !joint.follows).map((joint) => [joint.name, joint.rest]));
    this.values = new Map(this.rest);
  }
  has(name) { return this.values.has(name); }
  value(name) { return this.values.get(name); }
  setJoint(name, value) {
    if (this.values.get(name) === value) return false;
    this.values.set(name, value);
    return true;
  }
}
/** Like the player of the page, a joint without a track rests. */
export function fakePlayer(joints, tracks, duration) {
  const all = { ...Object.fromEntries([...joints.rest].map(([name, rest]) => [name, [[0, rest]]])), ...tracks };
  return {
    duration, tracks: Object.entries(all), problems: [],
    setState(t, skip) { for (const [name, track] of Object.entries(all)) if (!skip?.has(name)) joints.setJoint(name, valueAt(track, t)); },
  };
}
