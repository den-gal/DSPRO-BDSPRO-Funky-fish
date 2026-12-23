// @ts-check
// The stations of the factory: what the page calls them, and which one a node belongs to. No three.js in this file.

/** part: its part in assembly.json. topics: its names in f/i/state/NAME, each with a label. widget: it has a
 * small view of its own. @typedef {{ part: string, label: string, title: string, topics: [string, string][], widget: boolean }} Station */

/** @type {Station[]} */
export const STATIONS = [
  { part: 'HBW', label: 'Warehouse', title: 'High-bay warehouse', topics: [['hbw', 'Warehouse']], widget: true },
  { part: 'VGR', label: 'Gripper', title: 'Vacuum gripper robot', topics: [['vgr', 'Gripper']], widget: true },
  { part: 'MPO', label: 'Oven, saw', title: 'Multi-processing station with oven', topics: [['mpo', 'Oven, saw']], widget: true },
  { part: 'SLD', label: 'Sorting', title: 'Sorting line with colour detection', topics: [['sld', 'Sorting']], widget: true },
  // The last topic is the one that says whether the station is busy: an order ends at the output.
  { part: 'DPS', label: 'Delivery', title: 'Delivery and pickup station', topics: [['dsi', 'Delivery in'], ['dso', 'Delivery out']], widget: true },
  { part: 'SSC', label: 'Camera', title: 'Sensor station with the camera', topics: [], widget: false },
  { part: 'PLC', label: 'PLC', title: 'Controller', topics: [], widget: false },
];
// It holds the nodes pan, tilt and optical_centre (docs/camera/model.md), and is no machine of the order.
export const CAMERA_STATION = 'SSC';

// Cables, hoses, valves, boards and signs are parts of their own; their nodes name the station, for example
// hose_vgr_vacuum or ribbon_grey_PLC_VGR. The last name counts: it is the end the thing goes to.
const STATION_IN_NAME = new RegExp(`(?:^|_)(${STATIONS.map(({ part }) => part).join('|')})(?=_|$)`, 'gi');
// The grey ribbons cross half the factory; without it they hang in the air.
export const BETWEEN_STATIONS = /^ribbon_grey_/;

/** @param {string} name */
export function stationOf(name) {
  if (BETWEEN_STATIONS.test(name)) return null;
  const last = [...name.matchAll(STATION_IN_NAME)].at(-1);
  return last ? last[1].toUpperCase() : null;
}
