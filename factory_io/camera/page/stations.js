// @ts-check
// Which station each thing of the scene belongs to, so that a camera can see one station alone. The factory is
// there once: a station is a layer of three.js, and a camera draws the layers it has. Layer 0 is everything.
import * as THREE from 'three';
import { BETWEEN_STATIONS, STATIONS, stationOf } from './station_names.js';

/** @import { Parts } from './parts.js' */

/** Layer 1 has the lines drawn over the model (stage.js). @type {Record<string, number>} */
export const STATION_LAYERS = Object.fromEntries(STATIONS.map(({ part }, i) => [part, i + 2]));
const PIECE = /^(workpiece|container)_/;
// How far outside its box a station still has a piece: on its edge or held above it.
const NEAR_M = 0.03;

/** @param {THREE.Object3D} node */
const isDrawn = (node) => node instanceof THREE.Mesh || node instanceof THREE.LineSegments;

export class Stations {
  /**
   * Call when every part and every hose is in the scene.
   * @param {Parts} parts @param {THREE.Object3D} root
   */
  constructor(parts, root) {
    /** The containers and pucks: they change the station. @type {THREE.Object3D[]} */
    this.pieces = [];
    /** What each station fills while it works. @type {Map<string, THREE.Box3>} */
    this.boxes = new Map();

    /** @param {THREE.Object3D} node @param {string | null} station */
    const assign = (node, station) => {
      if (BETWEEN_STATIONS.test(node.name)) return;
      if (PIECE.test(node.name)) { this.pieces.push(node); }
      const own = stationOf(node.name) ?? station;
      if (isDrawn(node) && own && !PIECE.test(node.name)) node.layers.enable(STATION_LAYERS[own]);
      for (const child of node.children) assign(child, own);
    };
    for (const part of parts.byName.values()) {
      if (part.object) assign(part.object, null);
      if (part.box && part.name in STATION_LAYERS) this.boxes.set(part.name, part.box.clone());
    }
    this.addReach(root);
    this.sortPieces();
  }

  /** The gripper turns: its box goes all round the tower, as far as the arm is long. @param {THREE.Object3D} root */
  addReach(root) {
    const box = this.boxes.get('VGR');
    const tower = root.getObjectByName('vgr_rotate');
    if (!box || !tower) return;
    const axis = tower.getWorldPosition(new THREE.Vector3());
    const reach = Math.max(axis.x - box.min.x, box.max.x - axis.x, axis.z - box.min.z, box.max.z - axis.z);
    box.min.x = Math.min(box.min.x, axis.x - reach);
    box.max.x = Math.max(box.max.x, axis.x + reach);
    box.min.z = Math.min(box.min.z, axis.z - reach);
    box.max.z = Math.max(box.max.z, axis.z + reach);
  }

  /** Each piece is seen at the stations it is at now. */
  sortPieces() {
    const place = new THREE.Vector3();
    for (const piece of this.pieces) {
      piece.getWorldPosition(place);
      /** @type {number[]} */
      const at = [];
      for (const [station, box] of this.boxes) {
        if (box.distanceToPoint(place) <= NEAR_M) at.push(STATION_LAYERS[station]);
      }
      /** @param {THREE.Object3D} node */
      const show = (node) => {
        // Other layers say who throws a shadow.
        if (isDrawn(node)) for (const layer of Object.values(STATION_LAYERS)) node.layers[at.includes(layer) ? 'enable' : 'disable'](layer);
        // A puck in its container is a piece of its own.
        for (const child of node.children) if (!PIECE.test(child.name)) show(child);
      };
      show(piece);
    }
  }
}
