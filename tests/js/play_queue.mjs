// Plays a queue of orders with the player of the page, for tests/test_timelines.py to compare with playback.py.
// Reads {nodes: [{name, parent, matrix, rest, links}], wishes, specs, book, times} from stdin and writes the joined timeline and
// the world position of a point of every piece and joint (metres) at each time. Needs THREE_JS_DIR.
import { registerHooks } from 'node:module';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { text } from 'node:stream/consumers';

const THREE_FILE = pathToFileURL(join(process.env.THREE_JS_DIR, 'build', 'three.module.js')).href;
registerHooks({ resolve: (name, context, next) => (name === 'three' ? { url: THREE_FILE, format: 'module', shortCircuit: true } : next(name, context)) });
const THREE = await import('three');
const { Joints, Player } = await import('../../factory_io/camera/joint_player.js');
const { joinOrders } = await import('../../factory_io/camera/page/orders.js');

const { nodes, wishes, specs, book, times } = JSON.parse(await text(process.stdin));
const root = new THREE.Group();
const objects = new Map(nodes.map(({ name, matrix, rest }) => {
  const node = new THREE.Object3D();
  node.name = name;
  if (rest !== null) node.userData.rest = rest;
  new THREE.Matrix4().set(...matrix.flat()).decompose(node.position, node.quaternion, node.scale);
  node.updateMatrix();
  return [name, node];
}));
for (const { name, parent } of nodes) (objects.get(parent) ?? root).add(objects.get(name));

const joints = new Joints({ joints: specs }, root);
const homes = new Map();
// As on the page: the queue grows, and each player takes over a scene that the one before has moved.
let timeline;
let player;
for (let count = 1; count <= wishes.length; count++) {
  timeline = joinOrders(wishes.slice(0, count), specs, book).timeline;
  player = new Player(timeline, joints, root, root, homes);
}
const watched = [...homes.keys()].map((node) => node.name).concat(specs.map((spec) => spec.node));
const place = new THREE.Vector3();
const found = times.map((time) => {
  player.setState(time);
  root.updateMatrixWorld(true);
  // A point beside the origin also shows a wrong turn.
  return Object.fromEntries(watched.map((name) => [name, place.set(0.1, 0.1, 0.1).applyMatrix4(objects.get(name).matrixWorld).toArray()]));
});
console.log(JSON.stringify({ timeline, problems: player.problems, found }));
