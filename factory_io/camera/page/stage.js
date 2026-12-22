// @ts-check
// The scene, its lights, the eye, and when a picture is drawn. One scene: the picture of the station's
// camera is a second camera on it, and any other view would be one more.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { LENS } from './camera_lens.js';

/** @typedef {{ position: THREE.Vector3, target: THREE.Vector3 }} View */

const FRAME_ASPECT = LENS.width / LENS.height;
// Where the eye stands for the first view, as seen from the target: in front of
// the tray at the height of a standing person, like photo 1 of
// assets/factory_24v/studio.py ("front"), in glTF axes.
const FRONT_DIRECTION = new THREE.Vector3(-0.02, 1.0, 1.28).normalize();
const FLIGHT_S = 0.9;
// Below this frame rate while moving, ambient occlusion waits until the view stands still.
const SLOW_FRAME_MS = 34;
// Background and the fog that hides where the floor ends: one colour, so the floor has no horizon.
const STUDIO = new THREE.Color(0xcdd0d4);
// High from the left and a little from the back: the shadows fall towards the
// person at the front of the tray, where they can be seen, and the fronts still get light.
const KEY_DIRECTION = new THREE.Vector3(-0.8, 1.6, -0.25).normalize();
// The room of assets/factory_24v/studio.py (ROOM, CEILING_FROM and _lights()): radiance of ceiling, walls and desk.
const ROOM = { ceiling: 0.72, right: 1.17, left: 0.86, front: 0.45, back: 0.17, floor: 0.13 };
const CEILING_FROM = [0.35, 0.75];
// The two ceiling panels that the key light does not stand for: place in metres and radiance.
const PANELS = [{ x: -0.3, z: 0.4, radiance: 10.4 }, { x: 1.5, z: 0.6, radiance: 11.6 }];
const PANEL_SIZE = 0.62;
const PANEL_HEIGHT = 1.9;
// Lines drawn over the model go on layer 1: the eye sees them, the camera of the station does not.
const OVERLAY_LAYER = 1;

/** The office around the factory as a scene, for the environment map: the same light as in the studio renders. */
function officeRoom() {
  const room = new THREE.Scene();
  const walls = new THREE.SphereGeometry(10, 64, 48);
  const { position } = walls.attributes;
  const light = new Float32Array(position.count * 3);
  const at = new THREE.Vector3();
  for (let i = 0; i < position.count; i++) {
    at.fromBufferAttribute(position, i).normalize();
    // The squares of the two add up to one all around, so a corner of the room is neither a line nor a bright spot.
    const across = at.x ** 2 / Math.max(1e-6, at.x ** 2 + at.z ** 2);
    const wall = across * (at.x > 0 ? ROOM.right : ROOM.left) + (1 - across) * (at.z > 0 ? ROOM.front : ROOM.back);
    const radiance = at.y > 0 ? THREE.MathUtils.lerp(wall, ROOM.ceiling, THREE.MathUtils.smoothstep(at.y, CEILING_FROM[0], CEILING_FROM[1])) : ROOM.floor;
    light.fill(radiance, 3 * i, 3 * i + 3);
  }
  walls.setAttribute('color', new THREE.BufferAttribute(light, 3));
  room.add(new THREE.Mesh(walls, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide })));
  for (const { x, z, radiance } of PANELS) {
    const panel = new THREE.Mesh(
      new THREE.PlaneGeometry(PANEL_SIZE, PANEL_SIZE),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(1, 0.96, 0.9).multiplyScalar(radiance) }),
    );
    panel.position.set(x, PANEL_HEIGHT, z);
    panel.rotation.x = Math.PI / 2;
    room.add(panel);
  }
  return room;
}

export class Stage {
  /**
   * @param {HTMLElement} side the panel at the left, which takes room from the picture
   * @param {HTMLElement} top the strip at the top, which does so too
   * @param {HTMLElement} lensBox the empty box over which the view of the station's camera is drawn
   */
  constructor(side, top, lensBox) {
    this.side = side;
    this.top = top;
    this.lensBox = lensBox;
    this.lensShown = false;
    this.occlusion = true;
    /** Everything of the factory hangs here. */
    this.loaded = new THREE.Group();

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    this.renderer = renderer;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    // The colours and the light are fitted on photos without a tone curve (docs/factory_model/look.md). Khronos
    // PBR Neutral would make the red purer and crush the black; ACES pushes the red towards orange, AgX towards pink.
    renderer.toneMapping = THREE.LinearToneMapping;
    renderer.toneMappingExposure = 1;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    // Drawing the shadow map is a second pass over the whole model; it only changes when something moves.
    renderer.shadowMap.autoUpdate = false;
    document.body.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    this.scene = scene;
    scene.background = STUDIO;
    scene.fog = new THREE.Fog(STUDIO, 4, 12);
    const pmrem = new THREE.PMREMGenerator(renderer);
    scene.environment = pmrem.fromScene(officeRoom(), 0, 0.1, 20).texture;
    // Below 1, because here the light of the room also reaches corners that the parts shade in a render. This and
    // the key light were set by measurement: the page against photos 1, 2 and 3 (docs/factory_model/look.md).
    scene.environmentIntensity = 0.85;
    scene.add(this.loaded);

    // Stands for the other two ceiling panels, the ones that give the shape and the shadows.
    const key = new THREE.DirectionalLight(0xfff8ee, 0.9);
    this.key = key;
    key.castShadow = true;
    key.shadow.mapSize.set(4096, 4096);
    key.shadow.bias = -0.0002;
    key.shadow.normalBias = 0.0008;
    scene.add(key, key.target);
    const floor = new THREE.Mesh(
      new THREE.PlaneGeometry(40, 40),
      new THREE.MeshStandardMaterial({ color: 0xbfc2c6, roughness: 0.92 }),
    );
    floor.rotation.x = -Math.PI / 2;
    // Just under Y = 0, where the model stands, so that the tray does not flicker into the floor.
    floor.position.y = -0.0005;
    floor.receiveShadow = true;
    scene.add(floor);
    this.floor = floor;
    /** What needs drawing before the big picture; it may use the canvas. @type {(() => void) | null} */
    this.beforeDraw = null;
    /** @type {number | null} */
    this.isolated = null;
    this.lights = [key];

    const eye = new THREE.PerspectiveCamera(35, 1, 0.02, 30);
    this.eye = eye;
    eye.layers.enable(OVERLAY_LAYER);
    eye.position.set(-0.12, 1.05, 1.3);
    const controls = new OrbitControls(eye, renderer.domElement);
    this.controls = controls;
    controls.target.set(-0.1, 0.05, 0.02);
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;
    controls.screenSpacePanning = true;
    controls.zoomToCursor = true;
    controls.minDistance = 0.08;
    controls.maxDistance = 6;
    // Under the floor there is nothing to see.
    controls.maxPolarAngle = THREE.MathUtils.degToRad(88);
    controls.update();
    /** Whether the user has taken the eye; until then the page may frame the factory. */
    this.userMoved = false;
    controls.addEventListener('start', () => { this.userMoved = true; this.flight = null; });

    this.lens = new THREE.PerspectiveCamera(
      THREE.MathUtils.radToDeg(2 * Math.atan(LENS.height / 2 / LENS.focal)),
      FRAME_ASPECT, 0.01, 20,
    );
    /** @type {THREE.LineSegments | null} */
    this.overlay = null;
    /** What lensPicture() draws with; made for the first picture. @type {{ light: THREE.WebGLRenderTarget, picture: THREE.WebGLRenderTarget, output: OutputPass } | null} */
    this.film = null;

    // Multisampled, because the composer's targets do not get the antialiasing of the canvas.
    const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: 4 }));
    this.composer = composer;
    composer.addPass(new RenderPass(scene, eye));
    const gtao = new GTAOPass(scene, eye, 1, 1);
    this.gtao = gtao;
    // Metres: the gaps between fischertechnik blocks are a few millimetres, a station some centimetres.
    gtao.updateGtaoMaterial({ radius: 0.035, distanceExponent: 1.5, thickness: 0.02, scale: 1.1, samples: 16 });
    gtao.updatePdMaterial({ radius: 6, samples: 16 });
    gtao.blendIntensity = 0.9;
    composer.addPass(gtao);
    composer.addPass(new OutputPass());

    /** @type {{ from: View, to: View, elapsed: number } | null} */
    this.flight = null;
    this.dirty = true;
    this.lastMotionAt = 0;
    this.occlusionDrawn = false;
    this.occlusionWhileMoving = true;
    this.slowFrames = 0;
    window.addEventListener('resize', () => this.resize());
    this.resize();
  }

  resize() {
    const { innerWidth: width, innerHeight: height } = window;
    this.renderer.setSize(width, height);
    this.composer.setPixelRatio(this.renderer.getPixelRatio());
    this.composer.setSize(width, height);
    this.eye.aspect = width / height;
    // The middle of the picture is the middle of the free space, not of the window.
    const right = this.side.getBoundingClientRect().right / 2;
    const down = this.top.getBoundingClientRect().bottom / 4;
    this.eye.setViewOffset(width, height, -right, -down, width, height);
    this.eye.updateProjectionMatrix();
    this.invalidate();
  }

  /** The next frame draws, although nothing moves. */
  invalidate() { this.dirty = true; }

  /** Draw once more after the frame that is drawn now. */
  invalidateNext() { requestAnimationFrame(() => this.invalidate()); }

  /** The big picture shows only what is on this layer; null shows everything. @param {number | null} layer */
  isolate(layer) {
    this.isolated = layer;
    this.eye.layers.set(layer ?? 0);
    if (layer === null) this.eye.layers.enable(OVERLAY_LAYER);
    // The shadow map is drawn with the layers of the eye, so a hidden station casts none.
    this.shadowsChanged();
  }

  shadowsChanged() {
    this.renderer.shadowMap.needsUpdate = true;
    this.invalidate();
  }

  /** The key light's shadow covers exactly this box, so its texels stay as small as they can. @param {THREE.Box3} box */
  fitShadow(box) {
    if (box.isEmpty()) return;
    const sphere = box.getBoundingSphere(new THREE.Sphere());
    this.key.target.position.copy(sphere.center);
    this.key.position.copy(sphere.center).addScaledVector(KEY_DIRECTION, sphere.radius * 3);
    const camera = this.key.shadow.camera;
    camera.left = camera.bottom = -sphere.radius;
    camera.right = camera.top = sphere.radius;
    camera.near = sphere.radius;
    camera.far = sphere.radius * 5;
    camera.updateProjectionMatrix();
    this.shadowsChanged();
  }

  /** @param {boolean} on */
  setOcclusion(on) {
    this.occlusion = on;
    // Give it a new chance on a page that was too slow before.
    this.occlusionWhileMoving = true;
    this.slowFrames = 0;
    this.invalidate();
  }

  /** @param {boolean} on */
  setShadows(on) { this.key.castShadow = on; this.shadowsChanged(); }

  /** @param {number} value */
  setExposure(value) { this.renderer.toneMappingExposure = value; this.invalidate(); }

  // --- The camera of the station ---

  /** Puts the second camera where the lens of the station is. @param {THREE.Object3D} mount */
  mountLens(mount) {
    mount.add(this.lens);
    // Short: a long pyramid crosses half the factory and hides more than it shows.
    const far = 0.12;
    const halfWidth = far * LENS.width / 2 / LENS.focal;
    const halfHeight = halfWidth / FRAME_ASPECT;
    const corners = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([x, y]) => new THREE.Vector3(x * halfWidth, y * halfHeight, -far));
    /** @type {THREE.Vector3[]} */
    const points = [];
    corners.forEach((corner, i) => points.push(new THREE.Vector3(), corner, corner, corners[(i + 1) % 4]));
    // The optical axis goes on to show where the camera points.
    points.push(new THREE.Vector3(), new THREE.Vector3(0, 0, -0.5));
    this.overlay = new THREE.LineSegments(
      new THREE.BufferGeometry().setFromPoints(points),
      new THREE.LineBasicMaterial({ color: 0x1565c0, toneMapped: false, fog: false }),
    );
    this.overlay.layers.set(OVERLAY_LAYER);
    mount.add(this.overlay);
  }

  /** @param {boolean} on */
  showLens(on) {
    this.lensShown = on;
    if (this.overlay) this.overlay.visible = on;
    this.invalidate();
  }

  /** What the camera of the station takes: a frame in its own size, whatever the window shows.
   * @returns {Promise<Uint8Array>} RGBA, rows from the bottom up */
  async lensPicture() {
    const { renderer } = this;
    const { width, height } = LENS;
    // Like the big picture: light is added up in linear colours, then turned into those of a screen.
    this.film ??= {
      light: new THREE.WebGLRenderTarget(width, height, { type: THREE.HalfFloatType, samples: 4 }),
      picture: new THREE.WebGLRenderTarget(width, height, { depthBuffer: false }),
      output: new OutputPass(),
    };
    const { light, picture, output } = this.film;
    output.renderToScreen = false;
    // The shadow map may be that of a single station; this camera sees them all.
    if (this.isolated !== null) renderer.shadowMap.needsUpdate = true;
    renderer.setRenderTarget(light);
    renderer.render(this.scene, this.lens);
    if (this.isolated !== null) renderer.shadowMap.needsUpdate = true;
    output.render(renderer, picture, light, 0, false);
    renderer.setRenderTarget(null);
    const pixels = new Uint8Array(4 * width * height);
    // Waiting for the graphics card would make the big picture stumble. A hidden page has none, and its timers sleep.
    if (document.hidden) renderer.readRenderTargetPixels(picture, 0, 0, width, height, pixels);
    else await renderer.readRenderTargetPixelsAsync(picture, 0, 0, width, height, pixels);
    return pixels;
  }

  // --- Moving the eye ---

  /** Eye and target that show box whole, looked at from direction.
   * @param {THREE.Box3} box @param {THREE.Vector3} direction @param {number} margin @returns {View} */
  viewOfBox(box, direction, margin = 1.1) {
    const sphere = box.getBoundingSphere(new THREE.Sphere());
    const halfFov = THREE.MathUtils.degToRad(this.eye.fov / 2);
    const fitFov = Math.min(halfFov, Math.atan(Math.tan(halfFov) * this.eye.aspect));
    const distance = Math.max(this.controls.minDistance * 2, margin * sphere.radius / Math.sin(fitFov));
    return { target: sphere.center.clone(), position: sphere.center.clone().addScaledVector(direction.clone().normalize(), distance) };
  }

  /** @param {THREE.Box3} box @param {boolean} animated */
  lookAtWhole(box, animated) {
    if (box.isEmpty()) return;
    // A tray is wide and flat: its bounding sphere is much higher than it, so less margin than for a station.
    this.flyTo(this.viewOfBox(box, FRONT_DIRECTION, 0.7), animated);
  }

  /** A station is seen from where the eye is now, but from above enough to look into it.
   * @param {THREE.Box3} box @param {boolean} animated */
  lookAtStation(box, animated = true) {
    const direction = this.eye.position.clone().sub(this.controls.target).normalize();
    const elevation = THREE.MathUtils.clamp(Math.asin(direction.y), THREE.MathUtils.degToRad(25), THREE.MathUtils.degToRad(60));
    const flat = new THREE.Vector3(direction.x, 0, direction.z);
    if (flat.lengthSq() < 1e-6) flat.set(0, 0, 1);
    flat.normalize().multiplyScalar(Math.cos(elevation));
    this.flyTo(this.viewOfBox(box, flat.setY(Math.sin(elevation))), animated);
  }

  /** @param {View} view @param {boolean} animated */
  flyTo(view, animated = true) {
    if (!animated) {
      this.eye.position.copy(view.position);
      this.controls.target.copy(view.target);
      this.controls.update();
      this.flight = null;
      this.invalidate();
      return;
    }
    this.flight = { from: { position: this.eye.position.clone(), target: this.controls.target.clone() }, to: view, elapsed: 0 };
  }

  /** @param {number} seconds */
  stepFlight(seconds) {
    const flight = this.flight;
    if (!flight) return false;
    flight.elapsed += seconds;
    const t = Math.min(1, flight.elapsed / FLIGHT_S);
    const eased = t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
    this.eye.position.lerpVectors(flight.from.position, flight.to.position, eased);
    this.controls.target.lerpVectors(flight.from.target, flight.to.target, eased);
    if (t === 1) this.flight = null;
    return true;
  }

  // --- Drawing ---

  /** A picture of the scene by another camera into a canvas of the page. @param {HTMLCanvasElement} canvas
   * @param {THREE.Camera} camera @param {number} size of the picture on the page, px */
  drawInto(canvas, camera, size) {
    const { renderer } = this;
    // The shadow map belongs to the big picture: a camera that sees one station would draw it with that alone.
    const waiting = renderer.shadowMap.needsUpdate;
    renderer.shadowMap.needsUpdate = false;
    renderer.setScissorTest(true);
    renderer.setScissor(0, 0, size, size);
    renderer.setViewport(0, 0, size, size);
    renderer.render(this.scene, camera);
    renderer.setScissorTest(false);
    renderer.setViewport(0, 0, window.innerWidth, window.innerHeight);
    renderer.shadowMap.needsUpdate = waiting;
    const pixels = Math.round(size * renderer.getPixelRatio());
    const from = renderer.domElement;
    // The viewport counts from the bottom of the canvas, drawImage from the top.
    canvas.getContext('2d')?.drawImage(from, 0, from.height - pixels, pixels, pixels, 0, 0, canvas.width, canvas.height);
  }

  /** @param {boolean} withOcclusion */
  draw(withOcclusion) {
    this.beforeDraw?.();
    this.gtao.enabled = withOcclusion;
    this.composer.render();
    if (!this.lensShown || !this.overlay) return;
    // The view of the station's camera goes into the canvas where the empty box lies over it.
    const { renderer, lensBox } = this;
    const box = lensBox.getBoundingClientRect();
    const left = box.left + lensBox.clientLeft;
    const bottom = window.innerHeight - (box.top + lensBox.clientTop + lensBox.clientHeight);
    renderer.setScissorTest(true);
    renderer.setScissor(left, bottom, lensBox.clientWidth, lensBox.clientHeight);
    renderer.setViewport(left, bottom, lensBox.clientWidth, lensBox.clientHeight);
    renderer.render(this.scene, this.lens);
    renderer.setScissorTest(false);
    renderer.setViewport(0, 0, window.innerWidth, window.innerHeight);
  }

  /** One frame: moves the eye, and draws if there is something new. @param {number} seconds @param {boolean} modelMoved */
  frame(seconds, modelMoved) {
    let moving = this.stepFlight(seconds);
    // update() is true while the damping still carries the eye along.
    moving = this.controls.update() || moving || modelMoved;
    // The eye moving leaves the shadows as they are; the model moving does not.
    if (modelMoved) this.renderer.shadowMap.needsUpdate = true;
    const now = performance.now();
    if (moving) {
      // Judged on frames that had occlusion; once too slow, it waits for the eye to stop.
      if (this.occlusion && this.occlusionWhileMoving && now - this.lastMotionAt < 100) {
        this.slowFrames = seconds * 1000 > SLOW_FRAME_MS ? this.slowFrames + 1 : 0;
        if (this.slowFrames > 10) this.occlusionWhileMoving = false;
      }
      this.lastMotionAt = now;
      this.occlusionDrawn = this.occlusion && this.occlusionWhileMoving;
    } else if (this.dirty || (this.occlusion && !this.occlusionDrawn && now - this.lastMotionAt > 250)) {
      this.occlusionDrawn = this.occlusion;
    } else {
      return;
    }
    // First, so that something asked for while drawing is not lost.
    this.dirty = false;
    this.draw(this.occlusionDrawn);
  }
}
