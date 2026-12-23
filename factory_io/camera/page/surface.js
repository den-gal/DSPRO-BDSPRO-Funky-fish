// @ts-check
// How every surface of the factory looks. The light on it was traced by Blender and lies in the corners of the model
// (docs/factory_model/light.md); what depends on the eye is worked out here: the mirror picture of the room and of the
// neighbours in glossy plastic and metal.
import * as THREE from 'three';
import { BEAMS, MIRROR_AT, ROUGHER, SMOOTHEST } from './room_light.js';
import { SHADOW_LAYER } from './still_shadows.js';

/** Name, colour, metallic, roughness, light of its own, scratches, waves, brushed, haze, shine, fades, grain: a row of the list of colours that
 * a material of the parts carries. Scratches: how wide they spread the mirror picture; above 0 they run along the bar, below 0 around it.
 * Waves: how far soft dents lean the surface. Brushed: how much more of the lamp one line of its brushing shows than the next. Grain: how much lighter it is at one speck than at the next.
 * Haze: the share of the mirror picture that fine scratches spread wide. Shine: how much more it mirrors than usual plastic.
 * Fades: 1 for a liquid crystal screen, which is pale from the side.
 * @typedef {[string, number, number, number, number, number, number, number, number, number, number, number, number, number, number, number]} Colour */
/** @typedef {Record<string, { value: any }>} Uniforms */

// Brightest light in the corners of the model (web.py).
const BRIGHTEST = 2.5;
// What a corner without traced light gets, for a hose that is drawn while it moves: all the light of its surroundings.
const OWN_LIGHT = [Math.sqrt(1 / BRIGHTEST), Math.sqrt(1 / BRIGHTEST), Math.sqrt(1 / BRIGHTEST), 0.85];
const UNTRACED = { _light: OWN_LIGHT, _more: [0, 0, 0.8, 1], _lamp: [1, 1, 1, 1] };

// Steps of a mirror ray through the grid of neighbours; most rays leave the factory after ten.
const MIRROR_STEPS = 20;
// Radius of the edges of a moulded brick, in metres.
const ROUNDING = 0.0003;
// The ground runs into the background between these distances from the middle (metres), so it has no horizon. Its colour is grey.
const GROUND_ENDS_M = [0.9, 2.6];
const GROUND = 0.375;
// How rough plastic is where fine scratches cross it (photos 1 to 3, article by article).
const HAZY = 0.65;
// The block of unevenness: so many cells each way, and how many times its usual height its bytes reach from end to end.
const GRAIN_CELLS = 64;
const GRAIN_SPREAD = 7;
// How often it repeats over a metre as the dents of a base plate, of which only the coarse bumps count, from so many cells.
const [DENTS, DENT_CELLS] = [25, 8];
// As grain, with specks from 0.4 mm; and as the brushing of the board. Along that it repeats less often, by this share.
const SPECKS = 40;
const [BRUSHED, BRUSHED_ALONG] = [150, 0.05];
// By how much bricks of one wall lean against each other, in radians, and how far apart the dullest and the shiniest are (as a power of e).
const LEANS = 0.02;
const DULLER = 0.4;
// Share of the light of a place in the open that comes from the lamp.
const FROM_LAMP = 0.65;
// What a liquid crystal screen shows from the side, whatever is on it: the light in photo 3, which sees the controller at a cosine of 0.65.
// Photo 1 sees it at 0.95 in its full colours.
const PALE = [0.18, 0.3, 0.72];
const [IN_COLOUR, IN_PALE] = [0.95, 0.6];
// From behind and low it is nearly dark: photo 5 and the frames of the pan-tilt camera see it from there, at a cosine of 0.44.
const FROM_BEHIND = [0.055, 0.07, 0.08];
// The lamp that says that the factory is online, and all that glows in its light, have names that begin with this (stations/ssc.py). Of the
// lit bulb one sees a streak 3 mm wide that burns out, and the red plastic full of light around it (photo 1): their light, and how
// far each reaches, in millimetres. The bulb is as long as this share of the cap.
const ONLINE = 'lamp_online';
const [GLOW_OF_CAP, GLOW_OF_BULB] = [[0.9, 0.05, 0.03], [6.0, 2.4, 0.8]];
const GLOW_MM = [3.5, 1.3];
const BULB_LONG = 0.75;
// Steps on the way up to the lamp, as high as the factory is, and the places in its part to which a glossy thing looks: only few drawings
// show it their part of the lamp.
const STILL_STEPS = 8;
const STILL_PLACES = 8;

// The depth of a picture is drawn first (picture.js), and only what has the same depth to the last digit is seen.
const VERTEX = `
invariant gl_Position;
attribute vec4 _light;
attribute vec4 _more;
attribute vec4 _lamp;
varying vec3 vWorld;
varying vec3 vPlace;
// At a place inside the triangle, not in the middle of the pixel: beyond the edge of a sliver the light of its corners goes on to
// a thousand times white.
centroid varying vec3 vFacing;
centroid varying vec4 vLight;
// How much of each section of the lamp this place sees; on a moving thing: how its light from the lamp differs from that around it.
centroid varying vec4 vLamp;
// What crane and gripper leave at rest: of all light, and of the light that does not come straight from the lamp.
centroid varying vec2 vShade;
flat varying ivec2 vColour;
flat varying vec3 vAlong;
#ifdef EDGES
attribute vec3 _other;
varying vec3 vOther;
uniform float pixel;
#endif
void main() {
  vec4 world = modelMatrix * vec4(position, 1.0);
  vWorld = world.xyz;
  #ifdef EDGES
  vOther = mat3(modelMatrix) * _other;
  // A line lies in two faces at once. It must win against both of them, also at the pixels beside the edge.
  vec3 toEye = cameraPosition - world.xyz;
  world.xyz += toEye * max(0.0002 / length(toEye), 1.2 * pixel);
  #endif
  // Scratches and grain stay on a thing that moves; meshes are scaled to their size.
  vPlace = position * length(modelMatrix[0].xyz);
  vFacing = mat3(modelMatrix) * normal;
  // Straight lines between the corners were fitted to the light itself, not to its root.
  vLight = vec4(_light.rgb * _light.rgb * ${BRIGHTEST.toFixed(1)}, _light.a);
  #ifdef MOVES
  vLamp = _lamp * _lamp * ${BRIGHTEST.toFixed(1)};
  #else
  vLamp = _lamp;
  #endif
  vShade = vec2(_more.z * 1.25, _more.w);
  vColour = ivec2(_more.xy * 255.0 + 0.5);
  vAlong = normalize(modelMatrix[min(vColour.y & 3, 2)].xyz);
  gl_Position = projectionMatrix * viewMatrix * world;
}`;

const FRAGMENT = `
precision highp sampler3D;
uniform sampler2D colours;
uniform samplerCube room;
uniform vec3 roomLow;
uniform vec3 roomHigh;
uniform sampler2D lobes;
uniform vec3 lampEnds[2];
uniform vec3 lampSide;
uniform float lampRadiance;
uniform vec3 lampCuts;
#ifdef MOVES
uniform vec3 beamAt[${BEAMS}];
uniform vec3 beamWay[${BEAMS}];
uniform vec3 beamRadiance;
#endif
uniform sampler3D nearLight;
uniform sampler3D nearFree;
uniform vec3 nearLow;
uniform vec3 nearSize;
uniform float nearCell;
uniform float nearFarthest;
uniform int mirrorSteps;
uniform sampler3D probes;
uniform vec3 probesLow;
uniform vec3 probesSize;
uniform float probesStep;
uniform sampler3D grain;
uniform float drawing;
// While nothing moves each drawing takes its shadows from one place of the lamp (still_shadows.js). 0: they are those of the
// corners. Else in how many parts the lamp is cut, and this part: its begin, its end and the place, as shares of the lamp.
uniform float still;
uniform vec3 stillPart;
// A longer piece around it, and the share of a part in it.
uniform vec3 stillPiece;
uniform vec3 stillAt;
uniform highp sampler2D stillDepth;
uniform mat4 stillSees;
uniform vec3 stillLens;
uniform float stillTop;
#ifdef GLASS
uniform vec3 tint;
#endif
varying vec3 vWorld;
varying vec3 vPlace;
centroid varying vec3 vFacing;
centroid varying vec4 vLight;
centroid varying vec4 vLamp;
centroid varying vec2 vShade;
flat varying ivec2 vColour;
flat varying vec3 vAlong;

const vec3 MIRROR_AT = vec3(${MIRROR_AT.toArray().map((v) => v.toFixed(3)).join(', ')});

// The block of unevenness lies askew to all bricks: a plate that cut it along one of its sides would show it again and again.
const mat3 ASKEW = mat3(0.7702, 0.4207, -0.4794, -0.2260, 0.8828, 0.4117, 0.5965, -0.2087, 0.7750);

/** Three numbers from 0 to 1 that belong to a brick. The middle ones for what is none: number 0 (bricks.py). */
vec3 chance(int number) { return number == 0 ? vec3(0.5) : fract(sin(float(number) * vec3(12.9898, 78.233, 37.719)) * 43758.5453); }

/** A number from 0 to 1 that differs between neighbours, or from one drawing of a still picture to the next. */
float shuffled() {
  return fract((still > 0.0 ? 0.0 : 52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) + 0.618034 * drawing);
}

/** What an edge of a shape adds to the light on the ground under it; the shape hangs over a unit sphere (Hill and Heitz, 2016). */
float underEdge(vec3 from, vec3 to) {
  float x = dot(from, to);
  float y = abs(x);
  float v = (0.8543985 + (0.4965155 + 0.0145206 * y) * y) / (3.4175940 + (4.1616724 + y) * y);
  return cross(from, to).z * (x > 0.0 ? v : 0.5 * inversesqrt(max(1.0 - x * x, 1e-7)) - v);
}

/** The lamp, or the part of it between two shares of its length, in a surface of this roughness: which share of the mirror lobe it
 * fills, and how far along the lamp the middle of that is. A strip is too thin for the picture of the room: there it would be
 * blurred, and from the edge of the factory in a wrong place. */
vec2 lampIn(vec3 at, vec3 eye, vec3 facing, float across, float rough, vec2 part) {
  vec4 lobe = textureLod(lobes, vec2(rough, sqrt(max(1.0 - across, 0.0))) * (63.0 / 64.0) + 0.5 / 64.0, 0.0);
  vec3 right = normalize(eye - facing * dot(eye, facing) + vec3(1e-5, 0.0, 0.0));
  // In this space the lobe is a plain cosine.
  mat3 turn = mat3(lobe.x, 0.0, lobe.y, 0.0, 1.0, 0.0, lobe.z, 0.0, lobe.w) * transpose(mat3(right, cross(facing, right), facing));
  vec3 a = turn * (mix(lampEnds[0], lampEnds[1], part.x) - at);
  vec3 b = turn * (mix(lampEnds[0], lampEnds[1], part.y) - at);
  vec3 side = turn * lampSide;
  vec3 way = b - a;
  // Only what is above the surface.
  float deep = a.z - abs(side.z) - 1e-4;
  float level = -deep / (abs(way.z) < 1e-6 ? 1e-6 : way.z);
  float low = deep < 0.0 ? level : 0.0;
  float high = deep + way.z < 0.0 ? level : 1.0;
  if (low >= high || max(deep, deep + way.z) <= 0.0) return vec2(0.0, 0.5 * (part.x + part.y));
  float most = clamp((a.z * dot(a, way) - way.z * dot(a, a)) / min(way.z * dot(a, way) - a.z * dot(way, way), -1e-9), low, high);
  // Cut at its brightest place: an edge that spans nearly half a circle has too few digits.
  vec3 one = a + low * way;
  vec3 middle = a + most * way;
  vec3 other = a + high * way;
  vec3 p = normalize(one - side), q = normalize(middle - side), r = normalize(other - side);
  vec3 s = normalize(other + side), t = normalize(middle + side), u = normalize(one + side);
  return vec2(abs(underEdge(p, q) + underEdge(q, r) + underEdge(r, s) + underEdge(s, t) + underEdge(t, u) + underEdge(u, p)), mix(part.x, part.y, most));
}

/** The value at this place along the lamp, from one value for each of its sections. */
float alongLamp(vec4 sections, float place) {
  vec4 middle = 0.5 * (vec4(0.0, lampCuts) + vec4(lampCuts, 1.0));
  vec3 share = clamp((place - middle.xyz) / (middle.yzw - middle.xyz), 0.0, 1.0);
  return mix(mix(mix(sections.x, sections.y, share.x), sections.z, share.y), sections.w, share.z);
}

/** Light of a section of the lamp on a place that sees all of it: the integral over its length (strip.py has the same). */
float sectionLight(float from, float to, vec3 at, vec3 facing) {
  vec3 along = normalize(lampEnds[1] - lampEnds[0]);
  float whole = distance(lampEnds[0], lampEnds[1]);
  float start = dot(lampEnds[0] - at, along);
  vec3 nearest = lampEnds[0] - at - start * along;
  float d2 = dot(nearest, nearest);
  float a = dot(nearest, facing);
  float b = dot(along, facing);
  vec2 ends = start + whole * vec2(from, to);
  float turn = -a / (abs(b) < 1e-6 ? 1e-6 : b);
  if (b > 1e-6) ends.x = max(ends.x, turn);
  if (b < -1e-6) ends.y = min(ends.y, turn);
  if (ends.x >= ends.y) return 0.0;
  vec2 r2 = d2 + ends * ends;
  vec2 until = a * (ends / (2.0 * d2 * r2) + atan(ends / sqrt(d2)) / (2.0 * d2 * sqrt(d2))) - b / (2.0 * r2);
  return max(0.0, 2.0 * length(lampSide) / 3.1415927 * lampRadiance * nearest.y * (until.y - until.x));
}

/** How far a place lies behind what the lamp sees in its direction, in the picture of the depth. Below 0 it lies before it. */
float stillBehind(vec4 clip) {
  return clip.w - stillLens.x * stillLens.y / (stillLens.y - textureLod(stillDepth, clip.xy / clip.w * 0.5 + 0.5, 0.0).r * (stillLens.y - stillLens.x));
}

/** Which share of the part of the lamp that this drawing takes sees this place, from so many places in it. traced: what the corners say.
 * It counts beyond the picture of the depth, on the ground around the factory. */
float seesStillPart(vec3 at, vec3 facing, float traced, int places) {
  vec3 way = stillAt - at;
  float far = length(way);
  float towards = max(dot(facing, way) / far, 0.1);
  // Off the surface by about a pixel of the picture of the depth, and more where that looks along the surface: else the
  // surface would throw a shadow on itself, in stripes.
  float wide = stillLens.z * far;
  vec3 from = at + facing * (0.0003 + wide);
  vec4 low = stillSees * vec4(from, 1.0);
  // Beyond its far end too, where the empty picture would count as something in the way.
  if (max(max(abs(low.x), abs(low.y)), low.z) > low.w) return traced;
  float atFoot = stillBehind(low) - 0.0003 - 0.7 * wide * sqrt(1.0 - towards * towards) / towards;
  // The picture of the depth has only the first thing on each way. Deep inside, a way around that ends at walls which it does not have.
  if (atFoot > 0.0 && traced < 0.05) return 0.0;
  // From one place for each drawing, the shadow of a thing high above would lie there as often as there are drawings, a step beside
  // each other. So every pixel looks to places of its own. What the way up to them passes through hides them: there it comes out
  // from behind what the picture of the depth shows. Where it only leaves the shadow at its side, that is far in front of it.
  float shift = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))) + 0.618034 * drawing);
  float seen = 0.0;
  for (int i = 0; i < places; i++) {
    // Anywhere across the lamp: that moves a shadow as much as the length of the part does.
    vec3 to = mix(lampEnds[0], lampEnds[1], mix(stillPart.x, stillPart.y, (float(i) + shift) / float(places))) + (2.0 * fract(shift * 7.0 + 0.754878 * float(i)) - 1.0) * lampSide;
    vec4 up = (stillSees * vec4(to, 1.0) - low) * clamp((stillTop - from.y) / (to.y - from.y), 0.0, 1.0) / ${STILL_STEPS.toFixed(1)};
    float behind = atFoot;
    bool passes = true;
    // Each way has its steps at other heights: a way that is behind something for less than a step is noticed now and then.
    float begin = fract(shift * 13.0 + 0.618034 * float(i));
    vec4 last = low;
    for (int j = 0; j <= ${STILL_STEPS} && passes; j++) {
      vec4 here = low + min(float(j) + begin, ${STILL_STEPS.toFixed(1)}) * up;
      float now = stillBehind(here) - 0.0005;
      if (behind > 0.0 && now <= 0.0) {
        vec4 part = 0.5 * (here - last);
        for (int k = 0; k < 4; k++) {
          float middle = stillBehind(last + part) - 0.0005;
          if (middle > 0.0) { last += part; behind = middle; }
          part *= 0.5;
        }
        passes = behind > 0.003 - 0.35 * up.w;
      }
      behind = now;
      last = here;
    }
    seen += passes ? 1.0 : 0.0;
  }
  return seen / float(places);
}

#ifndef MOVES
// The depth as each section of the lamp sees it, side by side.
uniform highp sampler2D lampDepth;
uniform mat4 lampSees[4];
// Near, far, half the opening as a slope.
uniform vec3 lampLens[4];
uniform float lampHalf[4];
uniform vec4 lampReach[4];
uniform vec2 away;
uniform vec3 moverLow[2];
uniform vec3 moverHigh[2];

/** How far the mover that rests nearer to this place, whose traced shadow lies here, has left it. */
float leftAlone(vec3 at) {
  float first = distance(at, clamp(at, moverLow[0], moverHigh[0]));
  float second = distance(at, clamp(at, moverLow[1], moverHigh[1]));
  return dot(away, vec2(second, first)) / max(first + second, 1e-4);
}

/** Share of a section of the lamp that crane and gripper leave free at this place. The section is long and thin, so the edge of a
 * shadow is as wide along it as what throws it is high above it, and sharp across it. */
float sectionPasses(int section, vec3 at, float shift) {
  vec4 clip = lampSees[section] * vec4(at, 1.0);
  vec3 lens = lampLens[section];
  float reach = lampHalf[section];
  vec2 middle = clip.xy / clip.w * 0.5 + 0.5;
  vec2 corner = vec2(float(section & 1), float(section >> 1));
  // From half the section over a height of 30 cm, on the picture of the section.
  float search = reach * 0.3 / clip.w / ((clip.w - 0.3) * lens.z) * 0.5;
  vec4 covered = lampReach[section];
  if (middle.x + search < covered.x || middle.x - search > covered.z || middle.y < covered.y || middle.y > covered.w) return 1.0;
  // Where the picture is empty it holds its far end, and the ground may lie beyond that.
  float hides = min(clip.w, lens.y - 0.001) - 0.004;
  float sum = 0.0;
  float found = 0.0;
  for (int i = 0; i < 8; i++) {
    vec2 place = middle + vec2((float(i) + shift) / 4.0 - 1.0, 0.0) * search;
    float d = lens.x * lens.y / (lens.y - texture(lampDepth, 0.5 * (clamp(place, 0.001, 0.999) + corner)).r * (lens.y - lens.x));
    if (d < hides) { sum += d; found += 1.0; }
  }
  if (found == 0.0) return 1.0;
  float above = clip.w - sum / found;
  vec2 wide = max(vec2(reach, length(lampSide)) * above / clip.w / ((clip.w - above) * lens.z) * 0.5, 0.0008);
  float free = 0.0;
  for (int i = 0; i < 10; i++) {
    vec2 place = middle + vec2((float(i) + shift) / 5.0 - 1.0, 2.0 * fract(float(i) * 0.618034 + shift) - 1.0) * wide;
    float d = lens.x * lens.y / (lens.y - texture(lampDepth, 0.5 * (clamp(place, 0.001, 0.999) + corner)).r * (lens.y - lens.x));
    free += d < hides ? 0.0 : 0.1;
  }
  return free;
}

/** What crane and gripper take from the light here. Changes sees, the share of each section of the lamp that this place sees, and
 * returns what is left of all light. While they rest that is the traced share. */
float shadowOfMovers(vec3 at, vec3 facing, float light, float atRest, inout vec4 sees) {
  vec4 from = vec4(0.0, lampCuts);
  vec4 to = vec4(lampCuts, 1.0);
  vec4 direct;
  for (int i = 0; i < 4; i++) direct[i] = sees[i] * sectionLight(from[i], to[i], at, facing);
  float all = max(direct.x + direct.y + direct.z + direct.w, 1e-4);
  // What they take they take from the lamp.
  float lampAtRest = clamp(1.0 - (1.0 - atRest) * light / all, 0.0, 1.0);
  if (max(away.x, away.y) <= 0.0) {
    sees *= lampAtRest;
    return atRest;
  }
  float left = leftAlone(at);
  float gone = max(away.x, away.y);
  vec4 passes;
  for (int i = 0; i < 4; i++) passes[i] = direct[i] > 0.0 ? sectionPasses(i, at + facing * 0.002, shuffled()) : 1.0;
  float drawn = max(0.0, 1.0 - dot(direct, 1.0 - passes) / max(light, 1e-3));
  sees *= mix(lampAtRest, 1.0, left) * mix(vec4(1.0), passes, gone);
  return mix(atRest, 1.0, left) * mix(1.0, drawn, gone);
}
#endif

/** Light on a moving thing from the grid of small cubes (probes.py): the three sides it faces, by the squares of its normal. What
 * comes straight from the lamp is the fourth number. */
vec4 lightAround(vec3 at, vec3 facing) {
  vec3 cell = clamp((at - probesLow) / probesStep, vec3(0.0), probesSize - 1.0) + 0.5;
  vec3 share = facing * facing;
  vec4 sum = vec4(0.0);
  for (int axis = 0; axis < 3; axis++) {
    float side = float(2 * axis) + (facing[axis] > 0.0 ? 0.0 : 1.0);
    vec4 root = texture(probes, vec3(cell.x / probesSize.x, (cell.y + side * probesSize.y) / (6.0 * probesSize.y), cell.z / probesSize.z));
    sum += share[axis] * root * root;
  }
  return sum * ${BRIGHTEST.toFixed(1)};
}

/** The light on this place. sees: the share of each section of the lamp that shines on it, for its mirror picture. more: by how much
 * more of the lamp's part of this drawing it sees than that says. */
vec3 lightHere(vec3 facing, int places, out vec4 sees, out float more) {
  more = 0.0;
  #ifdef MOVES
  vec4 around = lightAround(vWorld, facing);
  float straight = max(vLamp.x, 0.0) * around.a;
  vec3 light = max(vLight.rgb, 0.0) * around.rgb + straight;
  sees = vec4(1.0);
  if (still <= 0.0) return light;
  sees = vec4(min(straight / max(sectionLight(0.0, 1.0, vWorld, facing), 1e-3), 1.0));
  #else
  sees = clamp(vLamp, 0.0, 1.0);
  vec3 light = max(vLight.rgb, 0.0);
  if (still <= 0.0) return light * shadowOfMovers(vWorld, facing, dot(light, vec3(0.3333)), vShade.x, sees);
  if (vShade.y < 0.995) {
    // Crane and gripper also take light that does not come straight from the lamp, and no drawing shows that.
    vec4 from = vec4(0.0, lampCuts), to = vec4(lampCuts, 1.0);
    float straight = 0.0;
    for (int i = 0; i < 4; i++) straight += sees[i] * sectionLight(from[i], to[i], vWorld, facing);
    vec3 other = max(light - straight, 0.0);
    light -= other * (1.0 - mix(vShade.y, 1.0, leftAlone(vWorld)));
  }
  #endif
  // The mean over all parts is the light with the shadows of this moment.
  float traced = alongLamp(sees, stillPart.z);
  more = still * (seesStillPart(vWorld, facing, traced, places) - traced);
  return light + more * sectionLight(stillPart.x, stillPart.y, vWorld, facing);
}

/** The share of the mirror lobe of such a surface that shows the lamp, without what hides it. wide: the drawings share what they
 * see of the lamp with their neighbours. Where a pixel holds many normals, as on a thin rod or in scratches, hardly one drawing
 * meets the normal that mirrors its own part of the lamp, and the few that do would show as dots. */
float lampShown(vec3 at, vec3 eye, vec3 facing, float across, float rough, vec4 sees, float more, bool wide) {
  vec2 lamp = lampIn(at, eye, facing, across, rough, vec2(0.0, 1.0));
  float shown = lamp.x * alongLamp(sees, lamp.y);
  if (more == 0.0) return shown;
  vec3 part = wide ? stillPiece : vec3(stillPart.xy, 1.0);
  // Below nothing where another drawing makes up for it: only the mean counts.
  return shown + more * part.z * lampIn(at, eye, facing, across, rough, part.xy).x;
}

/** What the room shows in this direction from here: its walls are near, so it matters from where one looks. */
vec3 roomSeen(vec3 at, vec3 ray, float rough) {
  vec3 far = max((roomHigh - at) / ray, (roomLow - at) / ray);
  vec3 hit = at + ray * min(far.x, min(far.y, far.z)) - MIRROR_AT;
  return textureLod(room, hit, max(0.0, log2(rough / ${SMOOTHEST}) / log2(${ROUGHER}))).rgb;
}

/** The room (xyz) and the lamp (w) in metal with fine scratches: they spread both across them into a streak. */
vec4 seenInScratches(vec3 at, vec3 eye, vec3 facing, vec3 spread, float rough, vec4 sees, float more) {
  vec4 sum = vec4(0.0);
  float shift = shuffled();
  for (int i = 0; i < 8; i++) {
    float u = (float(i) + shift) / 4.0 - 1.0;
    float steep = 1.0 / max(1.0 - u * u, 0.05);
    vec3 turned = normalize(facing + spread * u * sqrt(steep));
    float across = dot(turned, eye);
    if (across <= 0.01) continue;
    // Wide enough that the lamp in one of the eight mirrors touches the lamp in the next one; the outer ones are far apart.
    float touching = pow(min(pow(rough, 4.0) + 0.012 * dot(spread, spread) * steep * steep * steep, 1.0), 0.25);
    sum += vec4(roomSeen(at, reflect(-eye, turned), rough), lampShown(at, eye, turned, across, touching, sees, more, true));
  }
  return sum / 8.0;
}

/** The neighbours in the mirror: walks along the ray through the grid of distances (near.py). Returns their light and how
 * much of the lobe passes all of them. */
vec4 neighbours(vec3 at, vec3 facing, vec3 ray, float rough) {
  // Along a flat ray half of the lobe would lie in the surface itself, which hides nothing.
  float wide = clamp(0.9 * rough * rough + 0.06 * rough, 0.04, max(2.0 * dot(facing, ray), 0.04));
  // Neighbouring pixels step to other places: else a line shows wherever the walk takes one step more.
  float shift = shuffled();
  float along = (0.9 + 0.6 * shift) * nearCell;
  vec3 from = (at + facing * nearCell - nearLow) / nearSize;
  vec3 way = ray / nearSize;
  float closest = 0.0;
  float open = 1.0;
  for (int i = 0; i < mirrorSteps; i++) {
    vec3 cell = from + way * along;
    if (any(greaterThan(abs(cell - 0.5), vec3(0.5)))) break;
    float free = textureLod(nearFree, cell, 0.0).r * nearFarthest - 0.45 * nearCell;
    // Never sharper than a cell: the grid knows no finer outlines, and its steps would show.
    float passes = clamp(free / max(wide * along, nearCell) + 0.5, 0.0, 1.0);
    if (passes < open) { open = passes; closest = along; }
    if (open <= 0.0) break;
    along += (0.75 + 0.25 * shift) * max(free, max(0.45 * nearCell, 0.6 * wide * along));
  }
  if (open >= 1.0) return vec4(0.0, 0.0, 0.0, 1.0);
  vec3 root = textureLod(nearLight, from + way * closest, 0.0).rgb;
  return vec4(root * root, open);
}

/** Share of the mirror picture that comes back, for a surface that mirrors f0 seen from the front (Karis' curve for GGX). */
vec3 mirrored(vec3 f0, float across, float rough) {
  vec4 r = rough * vec4(-1.0, -0.0275, -0.572, 0.022) + vec4(1.0, 0.0425, 1.04, -0.04);
  float a = min(r.x * r.x, exp2(-9.28 * across)) * r.x + r.y;
  return f0 * (-1.04 * a + r.z) + 1.04 * a + r.w;
}

#ifdef MOVES
/** What the small lamps of the light barriers add on a thing that moves: the light on it, and how much of them it mirrors where a
 * surface gives back 1. On what stands still that light was traced; here nobody asks what stands between. */
vec3 fromBeams(vec3 at, vec3 facing, vec3 eye, float rough, out vec3 glare) {
  float a2 = pow(rough, 4.0);
  float light = 0.0;
  float mirror = 0.0;
  for (int i = 0; i < ${BEAMS}; i++) {
    vec3 way = beamAt[i] - at;
    float far2 = dot(way, way);
    // The bake takes no more either (light.py, BEAM_REACH).
    if (far2 > 0.04) continue;
    way *= inversesqrt(far2);
    float arrives = max(-dot(way, beamWay[i]), 0.0) * max(dot(facing, way), 0.0) / max(far2, 1e-5);
    if (arrives <= 0.0) continue;
    light += arrives / 3.1415927;
    float towards = max(dot(facing, normalize(way + eye)), 0.0);
    float bend = towards * towards * (a2 - 1.0) + 1.0;
    mirror += arrives * a2 / (3.1415927 * bend * bend) * 0.25;
  }
  glare = mirror * beamRadiance;
  return light * beamRadiance;
}
#endif

#ifdef EDGES
varying vec3 vOther;
uniform float pixel;

/** A line along an edge (edges.py). It is as wide as a pixel, so it covers as much of that as the rounding would. */
void main() {
  vec4 matt = texelFetch(colours, ivec2(vColour.x, 0), 0);
  float metal = texelFetch(colours, ivec2(vColour.x, 1), 0).a;
  vec3 toEye = cameraPosition - vWorld;
  float wide = ${ROUNDING.toFixed(5)} / (pixel * length(toEye));
  vec3 eye = normalize(toEye);
  vec3 one = normalize(vFacing);
  vec4 sees;
  float moreSeen;
  vec3 light = lightHere(one, 1, sees, moreSeen);
  vec3 body = matt.rgb * (1.0 - metal) * light;
  float cover;
  vec3 result;
  if (dot(vOther, vOther) < 0.1) {
    // Between two bricks: two roundings, and hardly any light at the bottom. Half of the bricks touch so well that nothing is seen
    // (photos 1 to 3).
    cover = min(0.85, 0.6 * wide * max(dot(one, eye), 0.0));
    result = 0.1 * body;
  } else {
    vec3 other = normalize(vOther);
    vec3 f0 = mix(vec3(0.042), matt.rgb, metal);
    // As blurred as the steps over the rounding are wide, so that no lamp falls between two of them.
    float rough = max(mix(matt.a, ${HAZY}, texelFetch(colours, ivec2(vColour.x, 2), 0).a), 0.42);
    vec3 sum = vec3(0.0);
    float turned = 0.0;
    for (int i = 0; i < 5; i++) {
      vec3 facing = normalize(mix(one, other, (float(i) + 0.5) / 5.0));
      float across = dot(facing, eye);
      if (across <= 0.02) continue;
      vec3 seen = roomSeen(vWorld, reflect(-eye, facing), rough) + lampRadiance * lampShown(vWorld, eye, facing, across, rough, sees, moreSeen, true);
      sum += across * seen * mirrored(f0, across, rough);
      turned += across;
    }
    if (turned == 0.0) discard;
    vec3 middle = normalize(one + other);
    float open = neighbours(vWorld, middle, reflect(-eye, middle), 0.5).a * clamp(1.5 * vLight.a, 0.0, 1.0);
    cover = min(1.0, turned / 5.0 * acos(clamp(dot(one, other), -1.0, 1.0)) * wide);
    result = body + open * sum / turned;
  }
  gl_FragColor = vec4(result, cover);
}
#elif defined(GROUND)
uniform vec3 studio;

void main() {
  vec4 sees;
  float moreSeen;
  vec3 light = lightHere(vec3(0.0, 1.0, 0.0), 1, sees, moreSeen);
  gl_FragColor = vec4(mix(vec3(${GROUND}) * light, studio, smoothstep(${GROUND_ENDS_M[0].toFixed(1)}, ${GROUND_ENDS_M[1].toFixed(1)}, length(vWorld.xz))), 1.0);
}
#else

void main() {
  vec4 matt = texelFetch(colours, ivec2(vColour.x, 0), 0);
  vec4 more = texelFetch(colours, ivec2(vColour.x, 1), 0);
  float metal = more.a;
  float rough = matt.a;
  vec4 form = texelFetch(colours, ivec2(vColour.x, 2), 0);
  vec3 kind = texelFetch(colours, ivec2(vColour.x, 3), 0).rgb;
  float scratches = form.r;
  vec3 eye = normalize(cameraPosition - vWorld);
  vec3 smoothFacing = normalize(vFacing);
  vec3 own = chance(vColour.y >> 2);

  vec4 sees;
  float moreSeen;
  vec3 light = lightHere(smoothFacing, rough < 0.7 ? ${STILL_PLACES} : 2, sees, moreSeen);

  // Fine scratches spread a part of the mirror picture wide: a lamp shows also beside its mirror image, and less of it in the
  // middle.
  float haze = clamp(form.a * (0.85 + 0.3 * own.y), 0.0, 1.0);
  // No two bricks lie in quite the same plane, and none is quite even. A still picture looks closer than its pixels: the drawings share
  // out what lies in one.
  float closer = still > 0.0 ? -1.0 : 0.0;
  vec3 facing = smoothFacing + (own - 0.5) * ${LEANS};
  if (form.g > 0.0) {
    // Dents: only the coarse bumps of the block, and round ones, not straight lines from cell to cell.
    vec3 cell = ASKEW * vPlace * ${(DENTS * DENT_CELLS).toFixed(1)} + own * ${DENT_CELLS.toFixed(1)};
    vec3 share = fract(cell);
    vec3 rounded = floor(cell) + share * share * (3.0 - 2.0 * share) + 0.5;
    facing += form.g * ${(1.7 * GRAIN_SPREAD).toFixed(1)} * (textureLod(grain, rounded / ${DENT_CELLS.toFixed(1)}, ${Math.log2(GRAIN_CELLS / DENT_CELLS).toFixed(1)}).rgb - 0.5);
  }
  // The board is brushed across its long side: one line shows more of the lamp than the next. Where the lamp is not seen there are no
  // lines (photo 3, and photo 1 from above).
  float lines = 1.0;
  if (form.b > 0.0) {
    vec3 lined = ${BRUSHED.toFixed(1)} * vPlace * mix(vec3(${BRUSHED_ALONG}), vec3(1.0), vec3(equal(ivec3(0, 1, 2), ivec3(vColour.y & 3))));
    lines = max(1.0 + form.b * ${GRAIN_SPREAD.toFixed(1)} * (texture(grain, ASKEW * lined + own, closer).a - 0.5), 0.0);
  }
  facing = normalize(facing);
  // What faces the lamp more gets more of its light. Of a long lamp the nearest place counts most.
  vec3 along = lampEnds[1] - lampEnds[0];
  vec3 lampward = normalize(lampEnds[0] + clamp(dot(vWorld - lampEnds[0], along) / dot(along, along), 0.0, 1.0) * along - vWorld);
  float faced = dot(smoothFacing, lampward);
  light *= 1.0 + ${FROM_LAMP} * dot(sees, vec4(0.25)) * smoothstep(0.0, 0.2, faced) * (clamp(dot(facing, lampward) / max(faced, 0.1), 0.2, 2.0) - 1.0);
  rough = clamp(rough * exp(${DULLER} * (own.x - 0.5)), ${SMOOTHEST}, 1.0);
  // A pixel of a thin wire holds all of its sides, so it mirrors as widely as they face (Tokuyoshi and Kaplanyan, 2019). turns: by
  // how much the normal differs from one pixel to the next, squared.
  vec3 right = dFdx(smoothFacing), up = dFdy(smoothFacing);
  float turns = dot(right, right) + dot(up, up);
  rough = pow(pow(rough, 4.0) + min(0.5 * turns, 0.18), 0.25);

  float across = max(dot(facing, eye), 0.02);
  vec3 ray = reflect(-eye, facing);
  // Seen from the side a rough surface mirrors more towards its normal.
  ray = normalize(mix(ray, facing, rough * rough * 0.5));
  vec4 close = neighbours(vWorld, smoothFacing, ray, rough);
  // The grid does not see what is closer than a cell or two; the traced openness at that range says how much of the lobe it hides.
  // At the edge of a triangle the card may continue its corners to outside of them, so below nothing.
  float free = clamp(vLight.a, 0.0, 1.0);
  float gap = clamp(pow(across + free, exp2(-16.0 * rough - 1.0)) - 1.0 + free, 0.0, 1.0);
  // Not made to length one: the cut end of a bar has no scratches.
  vec3 spread = scratches > 0.0 ? cross(vAlong, facing) : vAlong - facing * dot(vAlong, facing);
  #ifdef MOVES
  if (still <= 0.0) {
    // Nobody traced what stands between it and the lamp where it is now.
    vec2 most = lampIn(vWorld, eye, facing, across, max(rough, ${HAZY} * step(0.5, haze)), vec2(0.0, 1.0));
    sees = vec4(most.x > 1e-4 ? neighbours(vWorld, smoothFacing, normalize(mix(lampEnds[0], lampEnds[1], most.y) - vWorld), 0.15).a * gap : 1.0);
  }
  #endif
  vec4 far = scratches == 0.0
    ? vec4(roomSeen(vWorld, ray, rough), lampShown(vWorld, eye, facing, across, rough, sees, moreSeen, turns > 0.0012))
    : seenInScratches(vWorld, eye, facing, spread * abs(scratches), rough, sees, moreSeen);
  if (haze > 0.0) far = mix(far, vec4(roomSeen(vWorld, ray, ${HAZY}), lampShown(vWorld, eye, facing, across, ${HAZY}, sees, moreSeen, true)), haze);
  vec3 seen = mix(close.rgb, far.rgb, close.a) * gap + lines * lampRadiance * far.a;

  vec3 f0 = mix(vec3(0.042), matt.rgb, metal);
  vec3 back = min(kind.r * mix(mirrored(f0, across, rough), mirrored(f0, across, ${HAZY}), haze), 1.0);
  #ifdef MOVES
  vec3 glare;
  light += fromBeams(vWorld, facing, eye, max(rough, 0.2), glare);
  seen += min(glare, 20.0);
  #endif
  vec3 shine = seen * back;
  #ifdef GLASS
  // The wall in front, and the one behind it through the first.
  vec3 result = (matt.rgb * light + more.rgb) * (1.0 + tint) + shine * (1.0 + tint * tint);
  #else
  vec3 body = matt.rgb * (1.0 - metal) * light + more.rgb;
  vec3 pale = mix(vec3(${PALE.join(', ')}), vec3(${FROM_BEHIND.join(', ')}), smoothstep(-0.5, 0.1, -eye.z) * (1.0 - smoothstep(0.5, 0.7, across)));
  vec3 result = mix(body, pale, kind.g * clamp((${IN_COLOUR} - across) / ${(IN_COLOUR - IN_PALE).toFixed(2)}, 0.0, 1.0)) + shine;
  if (kind.b > 0.0) result *= max(1.0 + kind.b * ${GRAIN_SPREAD.toFixed(1)} * (texture(grain, ASKEW * vPlace * ${SPECKS.toFixed(1)} + own, closer).a - 0.5), 0.0);
  #endif
  gl_FragColor = vec4(result, 1.0);
}
#endif`;

// What one sees of the lit bulb in a clear cap: a core that burns out, and the plastic around it that is full of its light. Not painted on the
// cap, so that it is right from every side: it depends only on how far the line of sight passes the bulb.
const GLOW_FRAGMENT = `
uniform vec3 bulb[2];
varying vec3 vWorld;
void main() {
  vec3 way = normalize(vWorld - cameraPosition);
  vec3 along = bulb[1] - bulb[0];
  vec3 to = bulb[0] - vWorld;
  // Where on the bulb the line of sight comes closest to it.
  float b = dot(along, way);
  float place = clamp((b * dot(to, way) - dot(to, along)) / max(dot(along, along) - b * b, 1e-9), 0.0, 1.0);
  vec3 closest = to + place * along;
  float miss = 1000.0 * length(closest - dot(closest, way) * way);
  gl_FragColor = vec4(vec3(${GLOW_OF_CAP.join(', ')}) * exp(-miss / ${GLOW_MM[0].toFixed(1)}) + vec3(${GLOW_OF_BULB.join(', ')}) * exp(-miss * miss / ${(GLOW_MM[1] ** 2).toFixed(2)}), 1.0);
}`;

/** Only the depth of a surface. */
export const DEPTH = new THREE.ShaderMaterial({
  name: 'depth',
  vertexShader: 'invariant gl_Position; void main() { vec4 world = modelMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * viewMatrix * world; }',
  fragmentShader: 'void main() { gl_FragColor = vec4(0.0); }',
  colorWrite: false,
});

/** A repeating block of numbers, twice as fine along one axis: between two old ones lies their mean.
 * @param {Float32Array} old @param {number} count along this axis @param {number} step from one to the next */
function doubled(old, count, step) {
  const made = new Float32Array(2 * old.length);
  for (let row = 0; row < old.length; row += count * step) for (let i = 0; i < count; i++) for (let j = 0; j < step; j++) {
    const here = old[row + i * step + j];
    const to = 2 * (row + i * step) + j;
    made[to] = here;
    made[to + step] = (here + old[row + ((i + 1) % count) * step + j]) / 2;
  }
  return made;
}

/** A block of numbers that repeats and has no edges in it: three fields with bumps of every size from a cell to half the block, all as
 * strong, and a fourth that has only the finest. Grain and brushing have no large bumps: those would look like clouds. */
function grainTexture() {
  // Always the same numbers (mulberry32), so that two pictures of the page can be compared.
  let state = 9;
  const random = () => {
    state = (state + 0x6d2b79f5) | 0;
    let t = Math.imul(state ^ (state >>> 15), 1 | state);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  let size = 2;
  /** @param {number} i */
  const counts = (i) => i % 4 < 3 || size > GRAIN_CELLS / 4;
  let field = Float32Array.from({ length: 4 * size ** 3 }, (_, i) => (counts(i) ? 2 * random() - 1 : 0));
  while (size < GRAIN_CELLS) {
    field = doubled(doubled(doubled(field, size, 4), size, 8 * size), size, 16 * size * size);
    size *= 2;
    // New bumps on top, half as wide. The means have made the old ones flatter, so the last ones count less.
    const strength = size < GRAIN_CELLS ? 1 : 0.65;
    for (let i = 0; i < field.length; i++) if (counts(i)) field[i] += strength * (2 * random() - 1);
  }
  const data = new Uint8ClampedArray(field.length);
  for (let channel = 0; channel < 4; channel++) {
    let [sum, squares] = [0, 0];
    for (let i = channel; i < field.length; i += 4) { sum += field[i]; squares += field[i] * field[i]; }
    const middle = 4 * sum / field.length;
    const steps = 255 / GRAIN_SPREAD / Math.sqrt(4 * squares / field.length - middle * middle);
    for (let i = channel; i < field.length; i += 4) data[i] = 127.5 + steps * (field[i] - middle);
  }
  const texture = new THREE.Data3DTexture(new Uint8Array(data.buffer), size, size, size);
  texture.wrapS = texture.wrapT = texture.wrapR = THREE.RepeatWrapping;
  texture.minFilter = THREE.LinearMipmapLinearFilter;
  texture.magFilter = THREE.LinearFilter;
  texture.generateMipmaps = true;
  texture.needsUpdate = true;
  return texture;
}

/** @param {Colour[]} rows */
function colourTexture(rows) {
  const data = new Float32Array(16 * rows.length);
  // A part file from before a value was added has shorter rows.
  rows.forEach(([, red, green, blue, metal, rough, r, g, b, scratches = 0, waves = 0, brushed = 0, haze = 0, shine = 1, fades = 0, grain = 0], i) => {
    data.set([red, green, blue, rough], 4 * i);
    data.set([r, g, b, metal], 4 * (rows.length + i));
    data.set([scratches, waves, brushed, haze], 4 * (2 * rows.length + i));
    data.set([shine, fades, grain], 4 * (3 * rows.length + i));
  });
  const texture = new THREE.DataTexture(data, rows.length, 4, THREE.RGBAFormat, THREE.FloatType);
  texture.needsUpdate = true;
  return texture;
}

/** Gives a mesh that the page draws itself, while it moves, the colour of the exported one. @param {THREE.BufferGeometry} geometry @param {THREE.BufferGeometry} exported */
export function takeColour(geometry, exported) {
  const from = exported.getAttribute('_more');
  if (!from) return;
  const { count } = geometry.getAttribute('position');
  const all = new Uint8Array(4 * count);
  for (let i = 0; i < count; i++) all.set([255 * from.getX(0), 255 * from.getY(0), 204, 255], 4 * i);
  geometry.setAttribute('_more', new THREE.BufferAttribute(all, 4, true));
}

export class Surfaces {
  /** @param {Uniforms} light of lightOf() in room_light.js, of MovingShadows and of StillShadows */
  constructor(light) {
    /** The same for every material, so a change of one value reaches all. @type {Uniforms} */
    this.shared = { ...light, grain: { value: grainTexture() }, mirrorSteps: { value: MIRROR_STEPS }, drawing: { value: 0 }, pixel: { value: 0.001 } };
    /** One for each material of the part files. @type {Map<THREE.Material, THREE.Material>} */
    this.made = new Map();
    // A drawing of its own on the cap. In that of the plastic each wall that is drawn later would dim it, and their order is that of the
    // file. Here all walls on one line of sight have the same light, and the brighter value counts: so their order does not matter.
    this.glow = new THREE.ShaderMaterial({
      name: 'glow of the bulb', uniforms: { bulb: { value: [new THREE.Vector3(), new THREE.Vector3()] } }, fragmentShader: GLOW_FRAGMENT,
      vertexShader: 'varying vec3 vWorld; void main() { vec4 world = modelMatrix * vec4(position, 1.0); vWorld = world.xyz; gl_Position = projectionMatrix * viewMatrix * world; }',
      transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendEquation: THREE.MaxEquation,
    });
  }

  /** @param {boolean} on whether glossy things show their neighbours; without it they show only the room */
  showNeighbours(on) { this.shared.mirrorSteps.value = on ? MIRROR_STEPS : 0; }

  /** Which drawing of a still picture this is: each takes other samples, and their mean has no noise. @param {number} number */
  setDrawing(number) { this.shared.drawing.value = number; }

  /** For whom the next picture is: lines are as wide as its pixels. @param {THREE.Camera} camera @param {number} height of the picture, px */
  setEye(camera, height) { this.shared.pixel.value = 2 / (camera.projectionMatrix.elements[5] * height); }

  /** Where the bulb of the lamp "online" is: it lies from front to back in the middle of its cap. @param {THREE.Object3D} root */
  findBulb(root) {
    root.updateWorldMatrix(true, true);
    root.traverse((node) => {
      if (!(node instanceof THREE.Mesh) || node.material !== this.glow) return;
      const { min, max } = new THREE.Box3().setFromObject(node);
      const [middle, deep] = [min.clone().lerp(max, 0.5), BULB_LONG * (max.z - min.z) / 2];
      this.glow.uniforms.bulb.value.forEach((/** @type {THREE.Vector3} */ end, /** @type {number} */ i) => end.copy(middle).setZ(middle.z + (i ? deep : -deep)));
    });
  }

  /** Lights that lamp, and all that glows in its light. @param {boolean} on */
  setOnline(on) {
    this.glow.visible = on;
    for (const [exported, { uniforms }] of /** @type {Iterable<[THREE.Material, THREE.ShaderMaterial]>} */ (this.made)) {
      const { value } = uniforms.colours;
      /** @type {Colour[]} */ (exported.userData.colours).forEach(([name, , , , , , red, green, blue], i, { length }) => {
        if (!name.startsWith(ONLINE)) return;
        value.image.data.set(on ? [red, green, blue] : [0, 0, 0], 4 * (length + i));
        value.needsUpdate = true;
      });
    }
  }

  /** Puts these surfaces on all meshes and lines below root. @param {THREE.Object3D} root */
  cover(root) {
    root.traverse((node) => {
      const edges = node instanceof THREE.LineSegments;
      if (!(edges || node instanceof THREE.Mesh) || !node.material.userData.colours) return;
      // Clear plastic lets the light through.
      if (!edges && !node.material.userData.tint) node.layers.enable(SHADOW_LAYER);
      node.material = this.of(node.material, edges);
      // At the same place, so it is drawn right after the cap, and what is clear and nearer to the eye tints it.
      if (node.material.name === `glass_${ONLINE}`) node.add(new THREE.Mesh(node.geometry, this.glow));
      // Before the clear things, which tint all that is behind them.
      if (edges) node.renderOrder = -1;
    });
  }

  /** The ground under the factory, with the light that was traced on it. @param {THREE.Object3D} floor @param {THREE.Color} studio the light behind it */
  ground(floor, studio) {
    const uniforms = { ...this.shared, colours: { value: null }, studio: { value: new THREE.Vector3(studio.r, studio.g, studio.b) } };
    const made = new THREE.ShaderMaterial({ name: 'ground', vertexShader: VERTEX, fragmentShader: FRAGMENT, defines: { GROUND: '' }, uniforms });
    Object.assign(made.defaultAttributeValues, UNTRACED);
    floor.traverse((node) => { if (node instanceof THREE.Mesh) node.material = made; });
  }

  /** The material that the page draws instead of one of a part file. @param {THREE.Material} exported @param {boolean} edges it is for lines */
  of(exported, edges = false) {
    const known = this.made.get(exported);
    if (known) return known;
    const { colours, moves, tint } = exported.userData;
    /** @type {Record<string, string | number>} */
    const defines = {};
    /** @type {Uniforms} */
    const uniforms = { ...this.shared, colours: { value: colourTexture(colours) } };
    if (moves) defines.MOVES = '';
    if (edges) defines.EDGES = '';
    if (tint) {
      defines.GLASS = '';
      uniforms.tint = { value: new THREE.Vector3(...tint) };
    }
    // Only fronts: an open sheet has a second one for its back, with a light of its own (soup.py).
    const made = new THREE.ShaderMaterial({ name: exported.name, vertexShader: VERTEX, fragmentShader: FRAGMENT, defines, uniforms });
    Object.assign(made.defaultAttributeValues, { ...UNTRACED, _lamp: moves ? OWN_LIGHT : [1, 1, 1, 1] });
    if (edges) {
      made.transparent = true;
      made.depthWrite = false;
    }
    if (tint) {
      // Glass is its own surface plus what is behind it times its tint. An opacity takes the same share of each colour, so the
      // bulb in a red cap would be white. The front of a wall stands for its back too: hence the square.
      made.transparent = true;
      // The walls of a tube lie in one mesh in any order, and one that is behind another must still be drawn.
      made.depthWrite = false;
      made.blending = THREE.CustomBlending;
      made.blendSrc = THREE.OneFactor;
      made.blendDst = THREE.ConstantColorFactor;
      made.blendColor = new THREE.Color(...tint).multiply(new THREE.Color(...tint));
    }
    this.made.set(exported, made);
    return made;
  }
}
