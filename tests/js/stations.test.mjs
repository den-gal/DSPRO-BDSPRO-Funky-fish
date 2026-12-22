// Which station a node belongs to, by its name. The names come from the part scripts of the model.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { stationOf } from '../../factory_io/camera/page/station_names.js';

test('the last station in a name is the one it belongs to', () => {
  for (const [name, station] of [
    ['hose_vgr_vacuum', 'VGR'], ['hose_vgr_vacuum_flex', 'VGR'], ['HOSES_SLD', 'SLD'], ['valve_mpo_door', 'MPO'],
    ['wire_HBW_HBWConveyorMiniMotor_011_plug', 'HBW'], ['adapter_board_SSC', 'SSC'], ['sign_dps', 'DPS'], ['HBW', 'HBW'],
    ['HBW_DETAIL', 'HBW'],
    ['ribbon_grey_PLC_VGR', null], ['ModulePhysicalLinks', null], ['BASE', null], ['VGRRotor', null], ['tray_laminate', null],
  ]) assert.equal(stationOf(name), station, name);
});
