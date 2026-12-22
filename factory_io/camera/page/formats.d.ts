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
  belt_mm_per_deg?: number;
  links?: string;
}

/** Joint name to value, in the unit of the joint. */
export type Values = Record<string, number>;

export interface JointsFile {
  joints: JointSpec[];
  /** Station, pose name, values. */
  poses?: Record<string, Record<string, Values>>;
}

/** [seconds, value] or [seconds, value, "ease"]. */
export type Key = [number, number] | [number, number, 'ease'];
/** [seconds, node, new holder, the place it goes to in mm, seconds it slides there]. */
export type HandOver = [number, string, string, [number, number, number]?, number?];
/** [seconds, station, code, active, target] or [seconds, "order", state, type]. */
export type StateChange = [number, string, ...unknown[]];

/** A timeline (docs/factory_model/animation.md). */
export interface Timeline {
  name?: string;
  duration: number;
  tracks: Record<string, Key[]>;
  attach?: HandOver[];
  recorded?: { dataset: string; states?: StateChange[] };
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
