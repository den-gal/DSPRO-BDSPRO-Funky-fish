// The files the page reads, as types for the check (check.sh). Nothing here runs.

/** One joint of assets/factory_24v/joints.json (docs/factory_model/joints.md). */
export interface JointSpec {
  name: string;
  node: string;
  station: string;
  kind: 'prismatic' | 'revolute' | 'continuous';
  axis_gltf: '+X' | '-X' | '+Y' | '-Y' | '+Z' | '-Z';
  unit: 'mm' | 'deg';
  /** null for a continuous joint. */
  range: [number, number] | null;
  rest: number;
  /** In units per second, and per second squared. */
  speed: number;
  acceleration: number;
  /** Of vgr_lift: the lift at which the arm may turn and extend. */
  travel?: number;
  belt_mm_per_deg?: number;
  links?: string;
  /** Turned by another joint, ratio times as far; nobody sets it. */
  follows?: { joint: string; ratio: number };
}

/** Joint name to value, in the unit of the joint. */
export type Values = Record<string, number>;

export interface JointsFile {
  joints: JointSpec[];
  /** Station, pose name, values. */
  poses?: Record<string, Record<string, Values>>;
}

/** [seconds, value, seconds of speeding up and of braking on the way to it]; without the last one the speed is constant. */
export type Key = [number, number, number?];
/** [seconds, node, new holder, the place it goes to in mm, seconds it slides there]. */
export type HandOver = [number, string, string, [number, number, number]?, number?];
/** [seconds, slot of the warehouse, what it is from then on: out, empty]. */
export type SlotChange = [number, string, string];
/** [seconds, station, code, active, target] or [seconds, "order", state, type]. */
export type StateChange = [number, string, ...unknown[]];

/** A timeline (docs/factory_model/animation.md). */
export interface Timeline {
  name?: string;
  duration: number;
  tracks: Record<string, Key[]>;
  attach?: HandOver[];
  slot_changes?: SlotChange[];
  /** [seconds, node]: from then on this piece stands at the output, until the next order begins. */
  output?: [number, string] | null;
  recorded?: { dataset: string; states?: StateChange[] };
}

/** Slot, colour, the timeline of that order: assets/factory_24v/timelines/orders.json. */
export interface OrderBook {
  /** Where the delivered pucks go when the next order begins. */
  shelf: { holder: string; places_mm: [number, number, number][] };
  orders: Record<string, Record<string, Timeline>>;
}

/** What a factory in Python does now: view() of factory_io/sim/virtual_factory.py. */
export interface FactoryView {
  /** Another one is a new factory. */
  run: string;
  /** Where the movement is: seconds of all orders in a row, without the time between them. */
  at: number;
  /** How fast that goes on: 1 is the speed of the timelines, 0 stands still. */
  rate: number;
  orders: { slot: string; colour: string }[];
  /** Slot, colour of its puck at the beginning. */
  rack: Record<string, string>;
  /** [station, code, active, target], and ["order", state, type]. */
  states: [string, ...unknown[]][];
}

/** One entry of assembly.json, and what the page adds to it. */
export interface Part {
  name: string;
  file: string;
  drawn_by?: string;
  translation?: [number, number, number];
  rotation?: [number, number, number, number];
  url: string;
  bytes: number | null;
  row: HTMLElement;
  object?: import('three').Group;
  box?: import('three').Box3;
}
