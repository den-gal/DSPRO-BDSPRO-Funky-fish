// @ts-check
// Cables, hoses, valves, boards and signs are parts of their own; their nodes name the station, for example
// hose_vgr_vacuum or ribbon_grey_PLC_VGR. The last name counts: it is the end the thing goes to.
const STATION_IN_NAME = /(?:^|_)(hbw|vgr|mpo|sld|dps|ssc|plc)(?=_|$)/gi;
// The grey ribbons cross half the factory; without it they hang in the air.
export const BETWEEN_STATIONS = /^ribbon_grey_/;

/** @param {string} name */
export function stationOf(name) {
  if (BETWEEN_STATIONS.test(name)) return null;
  const last = [...name.matchAll(STATION_IN_NAME)].at(-1);
  return last ? last[1].toUpperCase() : null;
}
