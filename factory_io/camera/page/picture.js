// @ts-check
// The picture on the canvas. While something moves each frame is one drawing with smoothed edges, on a slow graphics card
// with fewer pixels than the canvas. While nothing moves the drawings add up, each shifted by a part of a pixel and each with
// the shadows of another place of the lamp (still_shadows.js), until every wire has clean edges and every shadow is soft.
import * as THREE from 'three';
import { SHADOW_LAYER } from './still_shadows.js';
import { DEPTH } from './surface.js';
import { DEVELOPED, FILMED } from './tone.js';

const QUAD_VERTEX = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
// The drawing may fill only a part of its texture: the lower left one, up to its last whole pixel.
const COPY_FRAGMENT = `
uniform sampler2D picture; uniform vec2 filled; varying vec2 vUv;
void main() { gl_FragColor = vec4(texture2D(picture, min(vUv * filled, filled - 0.5 / vec2(textureSize(picture, 0)))).rgb, 1.0); }`;
// The lens of a phone spreads a little of each light around it. One sees it only where something is a hundred times brighter than white
// paper: round the small lamps of the light barriers (photo 3). First the picture gets a quarter as wide and high, then blurred.
const GLOW = 0.0012;
const GLOW_WIDE = 0.003;
const SHRUNK = 4;
const SHRINK_FRAGMENT = `
uniform sampler2D picture; uniform vec2 filled; varying vec2 vUv;
void main() {
  vec2 pixel = 1.0 / vec2(textureSize(picture, 0));
  vec3 sum = vec3(0.0);
  for (float x = -1.0; x < 2.0; x += 2.0) for (float y = -1.0; y < 2.0; y += 2.0) sum += texture2D(picture, min(vUv * filled + vec2(x, y) * pixel, filled - 0.5 * pixel)).rgb;
  gl_FragColor = vec4(sum / 4.0, 1.0);
}`;
const BLUR_FRAGMENT = `
uniform sampler2D picture; varying vec2 vUv;
void main() {
  vec2 size = vec2(textureSize(picture, 0));
  vec2 step = 0.9 * ${GLOW_WIDE} * size.y / size;
  vec4 sum = vec4(0.0);
  for (float x = -2.0; x < 3.0; x++) for (float y = -2.0; y < 3.0; y++) sum += exp(-0.405 * (x * x + y * y)) * vec4(texture2D(picture, vUv + vec2(x, y) * step).rgb, 1.0);
  gl_FragColor = vec4(sum.rgb / sum.a, 1.0);
}`;
// Colours of the screen, crisp as a phone makes its photos (docs/factory_model/look.md): what differs from the pixels around it
// differs more. Never far beyond the brightest and the darkest of them, or thin wires would get halos.
// The noise is half a step of a byte: without it the soft light on the board shows its steps.
const SHOW_FRAGMENT = `
uniform sampler2D picture; uniform sampler2D before; uniform sampler2D glow; uniform float share; uniform vec2 filled; uniform vec2 crisp; uniform float exposure; uniform bool station;
varying vec2 vUv;
${DEVELOPED}
${FILMED}
vec3 around;
vec3 at(vec2 step) {
  vec2 pixel = 1.0 / vec2(textureSize(picture, 0));
  vec3 light = texture2D(picture, min(vUv * filled + step * pixel, filled - 0.5 * pixel)).rgb;
  if (share < 1.0) light = mix(texture2D(before, vUv + step * pixel).rgb, light, share);
  return station ? filmed((light + around) * exposure) : screen(developed(light + around, exposure));
}
/** The drawing has fewer pixels than the canvas: from one to the next runs a smooth curve (Catmull and Rom), or they would show as
 * blocks. Five places where the card mixes four pixels stand for sixteen of them. */
vec3 between() {
  vec2 size = vec2(textureSize(picture, 0));
  vec2 place = vUv * filled * size;
  vec2 middle = floor(place - 0.5) + 0.5;
  vec2 f = place - middle;
  vec2 first = f * (-0.5 + f * (1.0 - 0.5 * f)), last = f * f * (-0.5 + 0.5 * f);
  vec2 second = 1.0 + f * f * (-2.5 + 1.5 * f), third = f * (0.5 + f * (2.0 - 1.5 * f));
  vec2 inner = second + third;
  vec2 low = middle - 1.0 - place, both = middle + third / inner - place, high = middle + 2.0 - place;
  vec4 share = vec4(inner.x * first.y, first.x * inner.y, last.x * inner.y, inner.x * last.y);
  float most = inner.x * inner.y;
  return (most * at(both) + share.x * at(vec2(both.x, low.y)) + share.y * at(vec2(low.x, both.y)) + share.z * at(vec2(high.x, both.y))
    + share.w * at(vec2(both.x, high.y))) / (most + share.x + share.y + share.z + share.w);
}
void main() {
  around = ${GLOW} * texture2D(glow, vUv).rgb;
  vec3 own = filled.x < 1.0 ? between() : at(vec2(0.0));
  if (filled.x == 1.0 && crisp.x + crisp.y > 0.0) {
    vec3 a = at(vec2(1.0, 0.0)), b = at(vec2(-1.0, 0.0)), c = at(vec2(0.0, 1.0)), d = at(vec2(0.0, -1.0));
    // Between two pixels, so that each of these is the mean of four.
    vec3 far = (at(vec2(2.5, 1.5)) + at(vec2(-1.5, 2.5)) + at(vec2(-2.5, -1.5)) + at(vec2(1.5, -2.5))) / 4.0;
    vec3 near = (a + b + c + d) / 4.0;
    vec3 low = min(own, min(min(a, b), min(c, d))), high = max(own, max(max(a, b), max(c, d)));
    own = clamp(own + crisp.x * (own - near) + crisp.y * (near - far), low - 0.06, high + 0.06);
  }
  own += (fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) - 0.5) / 255.0;
  gl_FragColor = vec4(own, 1.0);
}`;
/** How much crisper than drawn: details of one pixel, and those of a few. */
const CRISP = new THREE.Vector2(0.45, 0.25);
/** So many drawings make a still picture. A power of two: the places on the lamp are halved again and again. */
export const DRAWINGS = 64;
// The first drawings of a still picture have the shadows of a few places of the lamp only, side by side. So the last picture
// of the motion gives way to them step by step.
const BLENDED = 12;

// By how much of a pixel each drawing is shifted further than the last one (Roberts' R2 sequence): spread evenly however many
// there are, and in no step with the order of the places on the lamp, which halves and halves again. In step with it a thin
// bright strand would show dots.
const SHIFTS = [0.7548776662, 0.569840291];

/** A texture to draw light into, with smoothed edges. @param {number} width @param {number} height */
const drawingOf = (width, height) => new THREE.WebGLRenderTarget(width, height, { type: THREE.HalfFloatType, samples: 4 });

export class Picture {
  /** @param {THREE.WebGLRenderer} renderer */
  constructor(renderer) {
    this.renderer = renderer;
    // Not the canvas: what it holds is no light and cannot be added up.
    this.drawing = drawingOf(1, 1);
    /** The last picture of the motion, and the mean of the drawings since then. */
    this.before = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, depthBuffer: false });
    this.sum = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, depthBuffer: false });
    this.shrunk = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, depthBuffer: false });
    this.glow = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, depthBuffer: false });
    /** @param {string} fragmentShader @param {Record<string, THREE.IUniform>} uniforms @param {Partial<THREE.ShaderMaterialParameters>} more */
    const material = (fragmentShader, uniforms, more = {}) => new THREE.ShaderMaterial({
      vertexShader: QUAD_VERTEX, fragmentShader, uniforms, depthTest: false, depthWrite: false, toneMapped: false, ...more,
    });
    this.adding = material(COPY_FRAGMENT, { picture: { value: this.drawing.texture }, filled: { value: new THREE.Vector2(1, 1) } }, {
      transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.ConstantAlphaFactor, blendDst: THREE.OneMinusConstantAlphaFactor,
    });
    this.shrinking = material(SHRINK_FRAGMENT, { picture: { value: null }, filled: { value: new THREE.Vector2(1, 1) } });
    this.blurring = material(BLUR_FRAGMENT, { picture: { value: this.shrunk.texture } });
    this.showing = material(SHOW_FRAGMENT, {
      picture: { value: null }, before: { value: this.before.texture }, glow: { value: this.glow.texture }, share: { value: 1 }, filled: { value: new THREE.Vector2(1, 1) },
      crisp: { value: CRISP }, exposure: { value: 1 }, station: { value: false },
    });
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.showing);
    this.quad.frustumCulled = false;
    this.camera = new THREE.Camera();
    /** For the small pictures, one for each size. @type {Map<string, THREE.WebGLRenderTarget>} */
    this.small = new Map();
    /** How many drawings are in the still picture; 0 while something moves. */
    this.drawings = 0;
    /** The brightness that the user has set, for all pictures. */
    this.exposure = 1;
    /** Whether the big picture looks like a frame of the pan-tilt camera and not like a photo of the phone: only to compare it with one. */
    this.station = false;
  }

  /** @param {number} width px of the canvas @param {number} height */
  resize(width, height) {
    for (const target of [this.drawing, this.before, this.sum]) target.setSize(width, height);
    for (const target of [this.shrunk, this.glow]) target.setSize(Math.ceil(width / SHRUNK), Math.ceil(height / SHRUNK));
    // The small ones follow the size of the window too, and each size has a texture of its own.
    for (const target of this.small.values()) target.dispose();
    this.small.clear();
    this.drawings = 0;
  }

  /** @param {THREE.ShaderMaterial} material @param {THREE.WebGLRenderTarget | null} target */
  fill(material, target) {
    const { renderer, quad } = this;
    quad.material = material;
    renderer.setRenderTarget(target);
    renderer.autoClear = false;
    renderer.render(quad, this.camera);
    renderer.autoClear = true;
    renderer.setRenderTarget(null);
  }

  /** Draws the light of the whole factory into the texture that is set. First comes only the depth of all that is solid: then the
   * card works out what a pixel shows, and not also all that lies behind it. @param {THREE.Scene} scene @param {THREE.Camera} camera */
  light(scene, camera) {
    const { renderer } = this;
    const { mask } = camera.layers;
    // Else it is one station alone, and what is solid of it is not on a layer of its own.
    if (mask & 1) {
      const { background } = scene;
      camera.layers.set(SHADOW_LAYER);
      scene.overrideMaterial = DEPTH;
      scene.background = null;
      renderer.render(scene, camera);
      scene.background = background;
      scene.overrideMaterial = null;
      camera.layers.mask = mask;
      renderer.autoClearDepth = false;
    }
    renderer.render(scene, camera);
    renderer.autoClearDepth = true;
  }

  /** Turns light into a picture for the eye. @param {THREE.WebGLRenderTarget} light @param {THREE.WebGLRenderTarget | null} target null: the canvas
   * @param {{ share?: number, crisp?: THREE.Vector2, filled?: THREE.Vector2, station?: boolean, exposure?: number }} how */
  show(light, target, { share = 1, crisp = CRISP, filled = new THREE.Vector2(1, 1), station = this.station, exposure = this.exposure } = {}) {
    const { uniforms } = this.showing;
    this.shrinking.uniforms.picture.value = light.texture;
    this.shrinking.uniforms.filled.value = filled;
    this.fill(this.shrinking, this.shrunk);
    this.fill(this.blurring, this.glow);
    uniforms.picture.value = light.texture;
    uniforms.share.value = share;
    uniforms.crisp.value = crisp;
    uniforms.station.value = station;
    uniforms.exposure.value = exposure;
    uniforms.filled.value = filled;
    this.fill(this.showing, target);
  }

  /** One frame while something moves. @param {THREE.Scene} scene @param {THREE.Camera} camera
   * @param {number} size of the drawing as a share of the canvas, each way */
  draw(scene, camera, size = 1) {
    const { renderer, drawing } = this;
    const [width, height] = [Math.ceil(drawing.width * size), Math.ceil(drawing.height * size)];
    drawing.viewport.set(0, 0, width, height);
    this.adding.uniforms.filled.value.set(width / drawing.width, height / drawing.height);
    this.drawings = 0;
    renderer.setRenderTarget(drawing);
    this.light(scene, camera);
    this.show(drawing, null, { filled: this.adding.uniforms.filled.value });
  }

  /** One more drawing of what has not moved since the last one. @param {THREE.Scene} scene
   * @param {THREE.PerspectiveCamera} camera with a view offset */
  add(scene, camera) {
    const { renderer, drawing, before, sum, adding } = this;
    if (this.drawings === 0) {
      adding.blendAlpha = 1;
      this.fill(adding, before);
      drawing.viewport.set(0, 0, drawing.width, drawing.height);
      adding.uniforms.filled.value.set(1, 1);
    }
    const view = /** @type {NonNullable<typeof camera.view>} */ (camera.view);
    const [x, y, ratio] = [view.offsetX, view.offsetY, renderer.getPixelRatio()];
    view.offsetX += ((this.drawings * SHIFTS[0] + 0.5) % 1 - 0.5) / ratio;
    view.offsetY += ((this.drawings * SHIFTS[1] + 0.5) % 1 - 0.5) / ratio;
    camera.updateProjectionMatrix();
    renderer.setRenderTarget(drawing);
    this.light(scene, camera);
    [view.offsetX, view.offsetY] = [x, y];
    camera.updateProjectionMatrix();
    this.drawings += 1;
    // The mean of all drawings: each new one takes its share of it.
    adding.blendAlpha = 1 / this.drawings;
    this.fill(adding, sum);
    this.show(sum, null, { share: Math.min(1, this.drawings / BLENDED) });
  }

  /** Another picture of the scene, for a part of the canvas or for a texture. Between two resize() its size in pixels must be one of a few.
   * @param {THREE.Scene} scene @param {THREE.Camera} camera @param {number} width @param {number} height
   * @param {{ target?: THREE.WebGLRenderTarget | null, station?: boolean, exposure?: number }} how station: with the look of the pan-tilt camera */
  drawSmall(scene, camera, width, height, { target = null, station = false, exposure = this.exposure } = {}) {
    const { renderer, small } = this;
    const name = `${width}x${height}`;
    const light = small.get(name) ?? drawingOf(width, height);
    small.set(name, light);
    renderer.setRenderTarget(light);
    renderer.render(scene, camera);
    this.show(light, target, { crisp: NOT_CRISP, station, exposure });
  }
}
const NOT_CRISP = new THREE.Vector2(0, 0);
