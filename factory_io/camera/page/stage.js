// @ts-check
// The scene, the eye, and when a picture is drawn. One scene: the picture of the station's camera is a second
// camera on it, and any other view would be one more. The light is not here: it was traced before (surface.js).
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { LENS } from './camera_lens.js';
import { upright } from './camera_picture.js';
import { Detail } from './coarse.js';
import { Saving, WHOLE } from './effort.js';
import { SAMPLE, exposureFrom, sampleOf } from './frame_exposure.js';
import { MovingShadows } from './moving_shadows.js';
import { DRAWINGS, Picture } from './picture.js';
import { StillShadows } from './still_shadows.js';
import { Surfaces } from './surface.js';
import { undeveloped } from './tone.js';

/** @import { Effort, Quality } from './effort.js' */
/** @import { lightOf } from './room_light.js' */
/** @typedef {{ position: THREE.Vector3, target: THREE.Vector3 }} View */

const FRAME_ASPECT = LENS.width / LENS.height;
// Where the eye stands for the first view, as seen from the target: in front of
// the tray at the height of a standing person, like photo 1 of
// assets/factory_24v/studio.py ("front"), in glTF axes.
const FRONT_DIRECTION = new THREE.Vector3(-0.02, 1.0, 1.28).normalize();
const FLIGHT_S = 0.9;
const STUDIO = undeveloped(new THREE.Color(0xcdd0d4));
// Lines drawn over the model go on layer 1: the eye sees them, the camera of the station does not.
const OVERLAY_LAYER = 1;
// How often the view of the model takes over the exposure of the real camera, at most.
const MATCH_EVERY_MS = 500;

export class Stage {
  /**
   * @param {HTMLElement} side the panel at the left, which takes room from the picture
   * @param {HTMLElement} top the strip at the top, which does so too
   * @param {HTMLElement} views the views of the camera at the right, which do so too
   * @param {HTMLElement} lensBox the empty box over which the view of the station's camera is drawn
   */
  constructor(side, top, views, lensBox) {
    this.side = side;
    this.top = top;
    this.views = views;
    this.lensBox = lensBox;
    /** Between the panels, px. */
    this.freeWidth = 0;
    this.lensShown = false;
    /** How much the page leaves out while something moves. */
    this.saving = new Saving();
    this.detail = new Detail();
    /** Whether the red lamp of the camera station burns that says that the factory is online. */
    this.online = true;
    /** What lensPicture() draws into, one for each size. @type {Map<string, THREE.WebGLRenderTarget>} */
    this.films = new Map();
    /** The exposure of the last frame of the real camera, for the view of the model beside it. */
    this.frameExposure = 1;
    this.matching = false;
    this.matchedAt = -Infinity;
    /** Everything of the factory hangs here. */
    this.loaded = new THREE.Group();

    // Pictures are drawn as light into textures first (picture.js), so the canvas needs neither smooth edges nor a depth.
    const renderer = new THREE.WebGLRenderer({ antialias: false, depth: false });
    this.renderer = renderer;
    document.body.appendChild(renderer.domElement);
    this.picture = new Picture(renderer);

    const scene = new THREE.Scene();
    this.scene = scene;
    scene.background = STUDIO;
    scene.add(this.loaded);
    // Only for part files without traced light (those of build.py, before optimise.sh ran): better flat than black.
    scene.add(new THREE.HemisphereLight(0xffffff, 0x808080, 3));
    /** How the parts look; null until light.glb is there. @type {Surfaces | null} */
    this.surfaces = null;
    // For every camera on the scene: the big picture, the station views, the camera of the factory.
    scene.onBeforeRender = (_renderer, _scene, camera) => this.surfaces?.setEye(camera, renderer.getCurrentViewport(new THREE.Vector4()).w);
    this.shadows = new MovingShadows();
    /** Crane or gripper may have moved, or gone, since their shadows were drawn. */
    this.shadowsOld = false;
    this.still = new StillShadows(DRAWINGS);
    /** @type {ReturnType<typeof lightOf> | null} */
    this.light = null;
    /** What needs drawing before the big picture; it may use the canvas. @type {(() => void) | null} */
    this.beforeDraw = null;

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

    /** @type {{ from: View, to: View, elapsed: number } | null} */
    this.flight = null;
    this.dirty = true;
    this.lastMotionAt = 0;
    /** What the last picture showed. @type {Effort} */
    this.drawn = WHOLE;
    window.addEventListener('resize', () => this.resize());
    this.resize();
  }

  resize() {
    const { innerWidth: width, innerHeight: height } = window;
    // It changes when the user zooms the page or takes the window to another screen.
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.setSize(width, height);
    const pixels = this.renderer.getDrawingBufferSize(new THREE.Vector2());
    this.picture.resize(pixels.x, pixels.y);
    this.eye.aspect = width / height;
    // The middle of the picture is the middle of the free space, not of the window. A panel that is folded away has no size.
    const views = this.views.getBoundingClientRect();
    let [from, to] = [this.side.getBoundingClientRect().right, views.width > 0 ? views.left : width];
    // On a phone the panels cover nearly everything. Then the picture lies behind them, whole.
    if (to - from < width / 3) [from, to] = [0, width];
    this.freeWidth = to - from;
    const down = this.top.getBoundingClientRect().bottom / 4;
    this.eye.setViewOffset(width, height, (width - from - to) / 2, -down, width, height);
    this.eye.updateProjectionMatrix();
    this.invalidate();
  }

  /** The next frame draws, although nothing moves. */
  invalidate() {
    this.dirty = true;
    this.shadowsOld = true;
  }

  /** Draw once more after the frame that is drawn now. */
  invalidateNext() { requestAnimationFrame(() => this.invalidate()); }

  /** The big picture shows only what is on this layer; null shows everything. @param {number | null} layer */
  isolate(layer) {
    this.eye.layers.set(layer ?? 0);
    if (layer === null) this.eye.layers.enable(OVERLAY_LAYER);
    this.invalidate();
  }

  /** The traced light and the floor under the factory. @param {ReturnType<typeof lightOf>} light */
  takeLight(light) {
    const { uniforms, floor } = light;
    this.light = light;
    this.surfaces = new Surfaces({ ...uniforms, ...this.shadows.uniforms, ...this.still.uniforms });
    this.surfaces.ground(floor, STUDIO);
    this.scene.add(floor);
    this.detail.follow(floor);
    this.invalidate();
  }

  /** Call when all parts are there, before anything moves. */
  partsAreThere() {
    if (!this.light) return;
    this.shadows.follow(this.loaded, this.light.sections, this.light.movers);
    const { lampEnds, lampSide } = this.light.uniforms;
    this.still.follow(this.loaded, { ends: lampEnds.value, side: lampSide.value });
    this.surfaces?.findBulb(this.loaded);
    this.setOnline(this.online);
  }

  /** @param {boolean} on */
  setOnline(on) {
    this.online = on;
    this.surfaces?.setOnline(on);
    this.invalidate();
  }

  /** @param {Quality} quality */
  setQuality(quality) {
    this.saving.choose(quality);
    this.invalidate();
  }

  /** @param {number} value */
  setExposure(value) { this.picture.exposure = value; this.invalidate(); }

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
   * @param {{ width: number, height: number }} size px @param {number} [exposure]
   * @returns {Promise<Uint8Array>} RGBA, rows from the bottom up */
  async lensPicture({ width, height } = LENS, exposure) {
    const { renderer, films } = this;
    const name = `${width}x${height}`;
    this.freshShadows();
    const film = films.get(name) ?? new THREE.WebGLRenderTarget(width, height, { depthBuffer: false });
    films.set(name, film);
    this.picture.drawSmall(this.scene, this.lens, width, height, { target: film, station: true, exposure });
    const pixels = new Uint8Array(4 * width * height);
    // Waiting for the graphics card would make the big picture stumble. A hidden page has none, and its timers sleep.
    if (document.hidden) renderer.readRenderTargetPixels(film, 0, 0, width, height, pixels);
    else await renderer.readRenderTargetPixelsAsync(film, 0, 0, width, height, pixels);
    return pixels;
  }

  /** The real camera has taken a frame from where the lens of the model is. From now on the view of the model is as bright as that frame.
   * @param {CanvasImageSource} frame */
  async matchFrame(frame) {
    // Each time the factory is drawn once more, and the exposure changes slowly.
    if (this.matching || !this.lensShown || !this.overlay || performance.now() - this.matchedAt < MATCH_EVERY_MS) return;
    this.matching = true;
    this.matchedAt = performance.now();
    try {
      const real = sampleOf(frame);
      const exposure = exposureFrom(real, upright(await this.lensPicture(SAMPLE, 1), SAMPLE.width));
      if (exposure === null) return;
      this.frameExposure = exposure;
      this.invalidate();
    } finally {
      this.matching = false;
    }
  }

  // --- Moving the eye ---

  /** Eye and target that show box whole between the panels, looked at from direction.
   * @param {THREE.Box3} box @param {THREE.Vector3} direction @param {number} margin around its bounding sphere
   * @param {number} sideways the same to the left and right @returns {View} */
  viewOfBox(box, direction, margin = 1.1, sideways = margin) {
    const sphere = box.getBoundingSphere(new THREE.Sphere());
    const half = Math.tan(THREE.MathUtils.degToRad(this.eye.fov / 2));
    const fits = Math.min(Math.sin(Math.atan(half)) / margin, Math.sin(Math.atan(half * this.freeWidth / window.innerHeight)) / sideways);
    const distance = Math.max(this.controls.minDistance * 2, sphere.radius / fits);
    return { target: sphere.center.clone(), position: sphere.center.clone().addScaledVector(direction.clone().normalize(), distance) };
  }

  /** @param {THREE.Box3} box @param {boolean} animated */
  lookAtWhole(box, animated) {
    if (box.isEmpty()) return;
    // A tray is wide and flat: its bounding sphere is much higher than it, and a little wider.
    this.flyTo(this.viewOfBox(box, FRONT_DIRECTION, 0.7, 0.95), animated);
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
    const pixels = Math.round(size * renderer.getPixelRatio());
    renderer.setViewport(0, 0, size, size);
    this.picture.drawSmall(this.scene, camera, pixels, pixels);
    renderer.setViewport(0, 0, window.innerWidth, window.innerHeight);
    const from = renderer.domElement;
    // The viewport counts from the bottom of the canvas, drawImage from the top.
    canvas.getContext('2d')?.drawImage(from, 0, from.height - pixels, pixels, pixels, 0, 0, canvas.width, canvas.height);
  }

  /** The shadows of crane and gripper where these are now. */
  freshShadows() {
    if (this.shadowsOld) this.shadows.update(this.renderer, this.scene);
    this.shadowsOld = false;
  }

  /** @param {Effort} effort @param {boolean} more nothing moved since the last drawing: this one adds to it */
  draw(effort = WHOLE, more = false) {
    this.freshShadows();
    this.beforeDraw?.();
    this.surfaces?.showNeighbours(effort.neighbours);
    if (effort.coarse) this.detail.showFrom(this.eye, this.picture.drawing.height * effort.size); else this.detail.showAll();
    if (more) {
      const number = this.picture.drawings;
      this.surfaces?.setDrawing(number);
      this.still.take(this.renderer, this.scene, this.eye, number);
      this.picture.add(this.scene, this.eye);
      this.still.leave();
      // The small pictures below are single drawings: another noise in each would flicker.
      this.surfaces?.setDrawing(0);
    } else {
      this.surfaces?.setDrawing(0);
      this.picture.draw(this.scene, this.eye, effort.size);
    }
    this.drawn = effort;
    if (!this.lensShown || !this.overlay) return;
    // The view of the station's camera goes into the canvas where the empty box lies over it.
    const { renderer, lensBox } = this;
    const box = lensBox.getBoundingClientRect();
    const left = box.left + lensBox.clientLeft;
    const bottom = window.innerHeight - (box.top + lensBox.clientTop + lensBox.clientHeight);
    const ratio = renderer.getPixelRatio();
    renderer.setViewport(left, bottom, lensBox.clientWidth, lensBox.clientHeight);
    this.picture.drawSmall(this.scene, this.lens, Math.round(lensBox.clientWidth * ratio), Math.round(lensBox.clientHeight * ratio),
      { station: true, exposure: this.picture.exposure * this.frameExposure });
    renderer.setViewport(0, 0, window.innerWidth, window.innerHeight);
  }

  /** One frame: moves the eye, and draws if there is something new. @param {number} seconds @param {boolean} modelMoved */
  frame(seconds, modelMoved) {
    let moving = this.stepFlight(seconds);
    // update() is true while the damping still carries the eye along.
    moving = this.controls.update() || moving || modelMoved;
    if (modelMoved) this.shadowsOld = true;
    const now = performance.now();
    if (moving) {
      // The first frame after a rest says nothing: it holds the time of the rest.
      if (now - this.lastMotionAt < 250) this.saving.judge(seconds * 1000);
      this.lastMotionAt = now;
      this.dirty = false;
      this.draw(this.saving.effort(true), false);
    } else if (this.dirty || this.drawn !== this.saving.effort(false)) {
      // First, so that something asked for while drawing is not lost.
      this.dirty = false;
      this.draw(this.saving.effort(false), false);
    } else if (this.picture.drawings < DRAWINGS) {
      this.draw(this.saving.effort(false), true);
    }
  }
}
