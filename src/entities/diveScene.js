// [v32 dive] Under Loon Lake: the whole underwater diorama the dive mode renders
// (src/game/dive/DiveMode.js swaps it in through game.overrideScene, like the homes).
//
// Side-on view of a slice of the lake, ~58 units wide: the sandy shallows under Chief's dock
// on the left (x < -14), the weedy middle where the farms go, the Deep Hole on the right
// (x > 11) with the old barge, a ridge of rock and kelp at the back, the surface seen from
// below as a shimmering band across the top. Everything soft is quantised and ordered-
// dithered on the low-res pixel grid (gl_FragCoord), never smooth:
//   - caustics: a rippling light net on every up-facing surface (3 dithered steps)
//   - depth: the deeper, the bluer and darker (4 dithered steps); far things fade into the
//     water through a dithered fog (THREE.Fog with a NEGATIVE near = "dither me", see FOG_PATCH)
//   - light shafts from the surface: additive, 3 dithered steps, slow flicker
//   - the surface from below: Snell's window, ripple lines, glints, lily pads in silhouette
//   - the backdrop: a dithered gradient into the deep with far kelp and rock silhouettes
// Plants sway in the current (per-vertex `sway` attribute) and bend away from the diver.
//
//   const S = buildDiveScene({ wreck: 'old' | 'restored' });
//   S.scene, S.bedH(x, z), S.update(dt, t, diver), S.dispose(), S.anchors, S.obstacles, S.SURF
import * as THREE from 'three';
import { VS, hash3 } from './critterKit.js';
import { VoxelModel } from '../core/voxel.js';
import {
  diveGeo, rockModel, logModel, kelpModel, grassModel, coontailModel, lilyStemModel, lilyPadModel, reedModel,
  bargeModel,
} from './diveModels.js';
import { LAKE_UNIFORM_DECL, LAKE_FUNCS, lakeUniforms, glc } from './lake/lakeWater.js'; // [v37 lake] (fix2) glc
import { buildLakeFlora } from './lake/lakeFlora.js'; // [v37 lake]
import { buildLakeStones } from './lake/lakeStones.js'; // [v37 lake]
import { paintLakeBed } from './lake/bedPaint.js'; // [v37 lake]
import { buildLakeBarge } from './lake/lakeBarge.js'; // [v37 lake] (fixer)

export const SURF = 6.0; // water surface (world y)
export const X0 = -29, X1 = 31, Z0 = -13, Z1 = 16;
export const SURF_FRONT = -0.6; // the surface band ends here (toward the camera): the play layer sits in front of it
export const DEEP_X = 11; // the Deep Hole starts here
export const FARM_AREA = { x0: -12.5, x1: 9.5, z0: -4.6, z1: 2.4 };
const { abs, floor, sin, PI } = Math;
const smooth = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

// ------------------------------------------------------------------ dithered fog for every material
// THREE's fog chunk with one addition: when fogNear is NEGATIVE the factor is quantised into
// 5 steps with the same 4x4 ordered dither the pixel renderer uses. The main world never uses
// a negative near (weather fog is 1e5), so it renders exactly as before.
const FOG_PATCH = `#ifdef USE_FOG
	#ifdef FOG_EXP2
		float fogFactor = 1.0 - exp( - fogDensity * fogDensity * vFogDepth * vFogDepth );
	#else
		float fogFactor = smoothstep( abs( fogNear ), fogFar, vFogDepth );
		if ( fogNear < 0.0 ) {
			vec2 fq = floor( gl_FragCoord.xy );
			vec2 fh = floor( fq * 0.5 );
			float fb = fract( fh.x * 0.5 + fh.y * fh.y * 0.75 ) * 0.25 + fract( fq.x * 0.5 + fq.y * fq.y * 0.75 );
			fogFactor = floor( fogFactor * 5.0 + fb * 0.94 ) / 5.0;
		}
	#endif
	gl_FragColor.rgb = mix( gl_FragColor.rgb, fogColor, fogFactor );
#endif`;
if (!THREE.ShaderChunk.fog_fragment.includes('fogNear < 0.0')) THREE.ShaderChunk.fog_fragment = FOG_PATCH;

// ------------------------------------------------------------------ shared uniforms
export const UW = {
  uTime: { value: 0 },
  uSurf: { value: SURF },
  uPush: { value: new THREE.Vector4(0, -99, 0, 1.2) }, // diver (x, y, z, radius): plants bend away
  uCaus: { value: 1 },
  uDeep: { value: 0 }, // [v36 lake] extra water depth for the lighting (the iso view looks down through all of it)
  uFogR: { value: new THREE.Vector2(31.5, 47) }, // [v36 lake] the fish billboards' fog range (view depth); the iso lake view moves it
};
const GLSL_COMMON = /* glsl */ `
uniform float uTime;
uniform float uSurf;
uniform float uCaus;
uniform float uDeep; // [v36 lake]
varying vec3 vUwPos;
varying vec3 vUwNor;
float uwB(vec2 a) { a = floor(a); return fract(a.x * 0.5 + a.y * a.y * 0.75); }
float uwBay(vec2 a) { return uwB(0.5 * a) * 0.25 + uwB(a); }
float uwHash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float uwNoise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(uwHash(i), uwHash(i + vec2(1, 0)), f.x), mix(uwHash(i + vec2(0, 1)), uwHash(i + vec2(1, 1)), f.x), f.y); }
float uwCaus(vec2 p, float t) {
  vec2 q = p * 0.95;
  float a = sin(q.x * 2.3 + sin(q.y * 1.9 + t * 0.8) * 1.3 + t * 0.6);
  float b = sin(q.y * 2.1 - sin(q.x * 1.7 - t * 0.7) * 1.4 - t * 0.5);
  float c = sin((q.x + q.y) * 1.6 + t * 0.9);
  return clamp(1.0 - abs(a + b + c * 0.6) / 1.35, 0.0, 1.0);
}
`;
const GLSL_LIGHT = /* glsl */ `
{
  float bay = uwBay(gl_FragCoord.xy);
  float depthK = clamp((uSurf - vUwPos.y) / 8.5 + uDeep, 0.0, 1.0);
  float up = clamp(vUwNor.y * 0.85 + 0.25, 0.0, 1.0);
  float cz = uwCaus(vUwPos.xz + vec2(vUwPos.y * 0.35, 0.0), uTime);
  cz = cz * cz * cz * cz * cz;
  float cq = floor(cz * 3.0 + bay * 0.92) / 3.0;
  outgoingLight += vec3(0.55, 0.9, 0.95) * cq * up * (1.0 - depthK * 0.75) * 0.42 * uCaus;
  float dk = floor(depthK * 4.0 + bay) / 4.0;
  outgoingLight *= mix(vec3(1.0), vec3(0.28, 0.46, 0.62), dk * 0.85);
}
`;
// [v37 lake] the lake view's light (entities/lake/lakeWater.js): depth bands + the caustic net, only under LAKE
const GLSL_LAKE_LIGHT = /* glsl */ `
#ifdef LAKE
outgoingLight = lakeWater(outgoingLight, vUwPos, normalize(vUwNor));
#endif
`;
const GLSL_VERT_PRE = /* glsl */ `
uniform float uTime;
uniform vec4 uPush;
uniform float uSwayAmp;
varying vec3 vUwPos;
varying vec3 vUwNor;
#ifdef UW_SWAY
attribute float sway;
#endif
`;
const GLSL_SWAY = /* glsl */ `
#ifdef UW_SWAY
{
  vec3 wo = (modelMatrix * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
  #ifdef USE_INSTANCING
  wo += instanceMatrix[3].xyz;
  #endif
  float ph = wo.x * 0.7 + wo.z * 1.3;
  float s = sway * sway;
  transformed.x += (sin(uTime * 1.05 + ph + position.y * 0.9) * 0.6 + sin(uTime * 0.55 + ph * 0.5) * 0.4) * s * uSwayAmp;
  transformed.z += cos(uTime * 0.85 + ph + position.y * 0.7) * s * uSwayAmp * 0.35;
  vec3 wp = wo + transformed;
  vec2 dd = wp.xy - uPush.xy;
  float near = max(0.0, 1.0 - length(vec2(dd.x, (wp.z - uPush.z) * 0.6)) / uPush.w) * step(abs(dd.y), uPush.w * 1.6);
  transformed.x += sign(dd.x) * near * s * 0.7;
}
#endif
`;
const GLSL_WORLD = /* glsl */ `
{
  vec4 uwWp = vec4(transformed, 1.0);
  #ifdef USE_INSTANCING
  uwWp = instanceMatrix * uwWp;
  #endif
  uwWp = modelMatrix * uwWp;
  vUwPos = uwWp.xyz;
  vec3 uwN = objectNormal;
  #ifdef USE_INSTANCING
  uwN = mat3(instanceMatrix) * uwN;
  #endif
  vUwNor = normalize(mat3(modelMatrix) * uwN);
}
`;

const matCache = new Map();
/**
 * Underwater voxel material: Lambert + vertex colours + per-voxel grain (aligned like critterKit's
 * matFor) + caustics + depth tint; `sway` (amplitude, world units) makes it a swaying plant.
 */
export function uwMat(geo, { sway = 0, grain = 0.09, emissive = 0, lake = false } = {}) {
  const sc = geo.userData.scale || VS, off = geo.userData.grain || [0, 0, 0];
  const key = `${sc}|${off.join(',')}|${sway}|${grain}|${emissive}${lake ? '|L' : ''}`; // [v37 lake] lake materials never shared with the lab tank
  let m = matCache.get(key);
  if (m) return m;
  m = new THREE.MeshLambertMaterial({ vertexColors: true, emissive });
  if (lake) m.defines = sway ? { LAKE: 1, LW_NOCAUS: 1 } : { LAKE: 1 }; // [v37 lake] thin swaying stems: no caustic specks (they read as rain)
  const o = new THREE.Vector3(...off);
  const freq = (1 / sc).toFixed(2);
  m.onBeforeCompile = (shader) => {
    shader.uniforms.uTime = UW.uTime; shader.uniforms.uSurf = UW.uSurf; shader.uniforms.uPush = UW.uPush; shader.uniforms.uCaus = UW.uCaus; shader.uniforms.uDeep = UW.uDeep;
    shader.uniforms.uSwayAmp = { value: sway };
    shader.uniforms.uGrainOff = { value: o };
    if (sway) shader.defines = { ...(shader.defines || {}), UW_SWAY: 1 };
    if (lake) lakeUniforms(shader.uniforms, UW); // [v37 lake]
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\n' + GLSL_VERT_PRE + 'varying vec3 vGrPos;\nvarying vec3 vGrNor;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvGrPos = position;\nvGrNor = normal;\n' + GLSL_SWAY)
      .replace('#include <project_vertex>', '#include <project_vertex>\n' + GLSL_WORLD);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\n' + GLSL_COMMON + (lake ? LAKE_UNIFORM_DECL + LAKE_FUNCS : '') + 'uniform vec3 uGrainOff;\nvarying vec3 vGrPos;\nvarying vec3 vGrNor;')
      .replace('#include <color_fragment>', `#include <color_fragment>
{
  vec3 an = abs(vGrNor);
  vec3 g = vGrPos * ${freq} + uGrainOff;
  vec2 cell = an.y > 0.5 ? g.xz : (an.x > 0.5 ? g.zy : g.xy);
  diffuseColor.rgb *= 1.0 + (uwHash(floor(cell + 0.001)) - 0.5) * ${grain.toFixed(3)};
}`)
      .replace('#include <opaque_fragment>', (lake ? GLSL_LAKE_LIGHT : GLSL_LIGHT) + '#include <opaque_fragment>'); // [v37 lake]
  };
  m.customProgramCacheKey = () => 'uwvox' + freq + (sway ? 's' : '') + grain + (lake ? 'L' : '');
  matCache.set(key, m);
  return m;
}

// ------------------------------------------------------------------ the lake bed
function bedNoise(x, z) {
  return (hash3(floor(x * 0.18), 0, floor(z * 0.18)) * 0.5 + hash3(floor(x * 0.5 + 7), 3, floor(z * 0.5)) * 0.3) - 0.4;
}
function vn2(x, z, s) {
  const xi = floor(x), zi = floor(z), xf = x - xi, zf = z - zi;
  const u = xf * xf * (3 - 2 * xf), v = zf * zf * (3 - 2 * zf);
  const h = (a, b) => hash3(a, s, b);
  return (h(xi, zi) * (1 - u) + h(xi + 1, zi) * u) * (1 - v) + (h(xi, zi + 1) * (1 - u) + h(xi + 1, zi + 1) * u) * v;
}
/** Raw lake-bed height (world y) at (x, z), before terracing. */
export function bedRaw(x, z) {
  let h = 0.3 + (vn2(x * 0.16, z * 0.16, 1) - 0.5) * 1.0 + (vn2(x * 0.5, z * 0.5, 2) - 0.5) * 0.25 + sin(x * 0.33) * 0.12;
  h += smooth(-13, -28, x) * 4.0 * (1 - smooth(5, 13, z) * 0.75); // the shallows under the dock
  const deep = smooth(DEEP_X - 2, DEEP_X + 4, x) * (1 - smooth(26, 31, x));
  h -= deep * (4.3 - smooth(3.5, 9, abs(z + 2)) * 2.6); // the Deep Hole
  h += smooth(-5.5, -12, z) * 2.8; // the back ridge
  h += smooth(3.5, 8, z) * 0.45 - smooth(9, 16, z) * 0.35; // the near sand
  return h;
}
/** Lake-bed height (world y) at (x, z). */
export const bedH = (x, z) => Math.round(bedRaw(x, z) * 100) / 100;
// [v37 lake] (fixer) the iso lake view's bed: the same lake, but the Deep Hole is a natural hole, not a quarry:
// its outline is warped into lobes, the near side has slumped into a gentler slope, and its depth varies
// (a shelf here, a pocket there), so the depth bands wander instead of ringing it like terraces
export function lakeBedRaw(x, z) {
  let h = 0.3 + (vn2(x * 0.16, z * 0.16, 1) - 0.5) * 1.0 + (vn2(x * 0.5, z * 0.5, 2) - 0.5) * 0.25 + sin(x * 0.33) * 0.12;
  h += smooth(-13, -28, x) * 4.0 * (1 - smooth(5, 13, z) * 0.75);
  const wx = x + (vn2(x * 0.21, z * 0.21, 7) - 0.5) * 4.2 + sin(z * 0.47 + 1.3) * 1.1;
  const wz = z + (vn2(x * 0.24 + 3, z * 0.24, 8) - 0.5) * 3.2 + sin(x * 0.39) * 0.7;
  const deep = smooth(DEEP_X - 2.5, DEEP_X + 4.5, wx) * (1 - smooth(25.5, 31, wx));
  const slump = smooth(0, 5, wz) * 0.9; // the near side caved in: a long gentle slope
  const fl = 0.82 + vn2(x * 0.42, z * 0.42, 9) * 0.36;
  const smz = smooth(3.5 - slump, 9 + slump * 2, abs(wz + 2));
  h -= deep * (4.3 - smz * 2.6) * fl;
  // [v38 lake] the hole's walls are lumpy, not a smooth bowl: knobs and hollows where the wall is steepest (a smooth
  // wall under stepped light drew contour terraces and big flat triangle facets)
  const wall = Math.max(deep * (1 - deep), deep * smz * (1 - smz)) * 4;
  h += wall * ((vn2(x * 1.3, z * 1.3, 23) - 0.5) * 0.42 + (vn2(x * 3.2, z * 3.2, 24) - 0.5) * 0.12);
  h += smooth(-5.5, -12, z) * 2.8;
  h += smooth(3.5, 8, z) * 0.45 - smooth(9, 16, z) * 0.35;
  return h;
}
export const lakeBedH = (x, z) => Math.round(lakeBedRaw(x, z) * 100) / 100;

// a smooth heightfield: the pixel look comes from the sand drawn texel by texel in the shader
function bedGeometry(cell = 0.25, raw = bedRaw, fine = null) { // [v37 lake] raw: the lake view's own bed
  // [v38 lake] fine: { x0, z0, z1, cell }: a finer grid over the Deep Hole (one regular grid, the columns and rows
  // just closer together there, so no T-junction cracks), so no wall facet spans more than a few pixels
  const xs = [], zs = [];
  if (fine) {
    for (let x = X0; x < fine.x0 - 1e-6; x += cell) xs.push(x);
    for (let x = fine.x0; x <= X1 + 1e-6; x += fine.cell) xs.push(x);
    for (let z = Z0; z < fine.z0 - 1e-6; z += cell) zs.push(z);
    for (let z = fine.z0; z < fine.z1 - 1e-6; z += fine.cell) zs.push(z);
    for (let z = fine.z1; z <= Z1 + 1e-6; z += cell) zs.push(z);
  } else {
    for (let i = 0, n = Math.round((X1 - X0) / cell); i <= n; i++) xs.push(X0 + i * cell);
    for (let k = 0, n = Math.round((Z1 - Z0) / cell); k <= n; k++) zs.push(Z0 + k * cell);
  }
  const nx = xs.length - 1, nz = zs.length - 1;
  const pos = new Float32Array((nx + 1) * (nz + 1) * 3);
  let k3 = 0;
  for (let k = 0; k <= nz; k++) for (let i = 0; i <= nx; i++) { const x = xs[i], z = zs[k]; pos[k3++] = x; pos[k3++] = raw(x, z); pos[k3++] = z; }
  const idx = [];
  for (let k = 0; k < nz; k++) for (let i = 0; i < nx; i++) {
    const a = k * (nx + 1) + i, b = a + 1, c = a + nx + 1, d = c + 1;
    idx.push(a, c, b, b, c, d);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}
function bedMaterial() {
  const m = new THREE.MeshLambertMaterial({ color: 0xffffff });
  m.onBeforeCompile = (shader) => {
    shader.uniforms.uTime = UW.uTime; shader.uniforms.uSurf = UW.uSurf; shader.uniforms.uPush = UW.uPush; shader.uniforms.uCaus = UW.uCaus; shader.uniforms.uDeep = UW.uDeep;
    shader.uniforms.uSwayAmp = { value: 0 };
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\n' + GLSL_VERT_PRE)
      .replace('#include <project_vertex>', '#include <project_vertex>\n' + GLSL_WORLD);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\n' + GLSL_COMMON)
      .replace('#include <color_fragment>', /* glsl */ `#include <color_fragment>
{
  // sand, drawn texel by texel (0.05 units = one voxel): ripples, dunes, silt, pebbles, weed
  vec2 P = vUwPos.xz;
  vec2 cell = floor(P / 0.05);
  float n1 = uwHash(cell);
  float big = uwNoise(P * 0.22) * 0.65 + uwNoise(P * 0.61 + 7.0) * 0.35;
  float rp = sin(P.x * 6.6 + sin(P.y * 1.7) * 1.7 + sin(P.y * 4.3 + P.x * 0.4) * 0.45);
  float t = 0.5 + rp * 0.22 + (big - 0.5) * 0.5 + (n1 - 0.5) * 0.12;
  vec3 s0 = vec3(0.42, 0.34, 0.22), s1 = vec3(0.56, 0.46, 0.30), s2 = vec3(0.69, 0.58, 0.39), s3 = vec3(0.80, 0.70, 0.49), s4 = vec3(0.88, 0.80, 0.60);
  vec3 c = t < 0.28 ? s0 : t < 0.45 ? s1 : t < 0.62 ? s2 : t < 0.78 ? s3 : s4;
  // the ripple crests catch a lighter line, the troughs a darker one
  if (rp > 0.86 && n1 > 0.25) c = s4;
  if (rp < -0.9) c = s1;
  // silt and weed patches
  float silt = uwNoise(P * 0.35 + 3.0);
  if (silt > 0.66) c = mix(c, n1 > 0.5 ? vec3(0.36, 0.38, 0.24) : vec3(0.30, 0.33, 0.21), 0.85);
  else if (silt > 0.6 && n1 > 0.55) c = vec3(0.34, 0.40, 0.24);
  // pebbles: little two-tone clusters
  float pb = uwHash(floor(P / 0.15));
  if (pb > 0.955) { vec2 f = fract(P / 0.15); c = f.y > 0.5 ? (f.x < 0.5 ? vec3(0.62, 0.62, 0.62) : vec3(0.5, 0.5, 0.52)) : vec3(0.36, 0.36, 0.38); }
  // steps and slopes: dark silt-rock, the deep: mud
  // steep slopes: darker silt and rock showing through
  if (vUwNor.y < 0.72) c = mix(c, n1 > 0.5 ? vec3(0.38, 0.34, 0.27) : vec3(0.30, 0.28, 0.24), 0.75);
  float deep = clamp((-vUwPos.y - 0.6) / 2.4, 0.0, 1.0);
  float dq = floor(deep * 3.0 + uwBay(gl_FragCoord.xy)) / 3.0;
  c = mix(c, mix(vec3(0.20, 0.22, 0.20), vec3(0.26, 0.28, 0.24), step(0.6, n1)), dq * 0.85);
  diffuseColor.rgb = c;
}`)
      .replace('#include <opaque_fragment>', GLSL_LIGHT + '#include <opaque_fragment>');
  };
  m.customProgramCacheKey = () => 'uwbed';
  return m;
}

// [v37 lake] the lake view's bed: the painted bed texture (entities/lake/bedPaint.js, 0.05 units a
// texel, sampled texel-centred) or, without one, the procedural sand minus the old blue-grey pebbles;
// steep faces are layered clay; the light is quantised into 5 dithered steps; LAKE_WATER on top.
function lakeBedMaterial(uBed) {
  const m = new THREE.MeshLambertMaterial({ color: 0xffffff });
  m.defines = { LAKE: 1, LW_BED: 1 }; // [v37 lake] (fixer) LW_BED: the band seams wander more on steep walls
  m.onBeforeCompile = (shader) => {
    shader.uniforms.uPush = UW.uPush; shader.uniforms.uCaus = UW.uCaus; shader.uniforms.uDeep = UW.uDeep;
    shader.uniforms.uSwayAmp = { value: 0 };
    lakeUniforms(shader.uniforms, UW);
    shader.uniforms.uBed = uBed;
    shader.uniforms.uBedR = { value: new THREE.Vector4(X0, Z0, X1 - X0, Z1 - Z0) };
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\n' + GLSL_VERT_PRE)
      .replace('#include <project_vertex>', '#include <project_vertex>\n' + GLSL_WORLD);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\n' + GLSL_COMMON + LAKE_UNIFORM_DECL + LAKE_FUNCS + 'uniform sampler2D uBed;\nuniform vec4 uBedR;')
      .replace('#include <color_fragment>', /* glsl */ `#include <color_fragment>
{
  vec2 P = vUwPos.xz;
  vec2 cell = floor(P / 0.025); // [v37 lake] (fixer) the bed texel is 0.025: one low-res pixel at every zoom
  float n1 = uwHash(cell);
  vec3 c;
  ivec2 tsz = textureSize(uBed, 0);
  if (tsz.x > 4) {
    vec2 tc = floor((P - uBedR.xy) / 0.025) + 0.5;
    c = texture2D(uBed, tc / vec2(tsz)).rgb;
  } else {
    float big = uwNoise(P * 0.22) * 0.65 + uwNoise(P * 0.61 + 7.0) * 0.35;
    float rp = sin(dot(P, normalize(uCur)) * 6.6 + sin(P.y * 1.7) * 1.7);
    float t = 0.5 + rp * 0.22 + (big - 0.5) * 0.5 + (n1 - 0.5) * 0.12;
    vec3 s0 = vec3(0.42, 0.34, 0.22), s1 = vec3(0.56, 0.46, 0.30), s2 = vec3(0.69, 0.58, 0.39), s3 = vec3(0.80, 0.70, 0.49), s4 = vec3(0.88, 0.80, 0.60);
    c = t < 0.28 ? s0 : t < 0.45 ? s1 : t < 0.62 ? s2 : t < 0.78 ? s3 : s4;
  }
  // [v38 lake] steep faces: a bank of clay ledges, not contour stripes or smooth facets. The wall is cut into shelves
  // 0.34 high (their rows wander and pinch with world-space noise); where a shelf juts out it has a silt-dusted lit
  // lip, a dark undercut under it and roots hanging off it; between the shelves silt has slumped down the face; there
  // are burrow mouths, pebbles caught in the clay, and algae on the upper lips. The depth bands change at a lip
  // (gLwY: the band is cut at the shelf's top), so a seam reads as a stratum, not a contour line.
  gLwY = vUwPos.y;
  gLwWall = 0.0;
  // [v38 lake] (r1b) a calm bank, not a stamp pattern: the face is soft silt-clay in big mottles that run along the
  // wall; a few long strata ledges (a lit lip, a dark undercut, a lighter scree fan below) come and go in long runs;
  // burrow mouths, root tangles and algae sit ON those ledges only (rare, so each one reads), and fallen cobbles
  // gather at the wall's foot. Everything is laid out along the hole's rim (an angle round its middle), so a
  // ledge follows the wall instead of a world axis.
  float wGate = 0.8 + 0.1 * clamp((vUwPos.x - 10.5 + (uwNoise(P * 0.8) - 0.5) * 4.0) / 3.0, 0.0, 1.0) * clamp((uSurf - vUwPos.y - 5.6) / 0.8, 0.0, 1.0); // [v38 lake] (r3) a ramp with a ragged edge (x > 13 cut a straight vertical seam) // [v38 lake] (r1c) low ledges in the hole are wall too (a flat ledge read as a pasted brown slab)
  if (vUwNor.y < wGate) {
    float steep = clamp((wGate - vUwNor.y) / 0.22, 0.0, 1.0);
    vec2 dh = P - vec2(19.5, -2.2);
    float al = atan(dh.x, -dh.y) * 7.5; // units along the rim [v39 lake] the atan seam turned to the near slumped slope (it cut a seam down the east wall)
    float ac = al / 0.025;
    float warp = (uwNoise(vec2(al * 0.35, vUwPos.y * 0.4)) - 0.5) * 0.9 + (uwNoise(vec2(al * 1.6, vUwPos.y) + 3.0) - 0.5) * 0.16;
    float yy = vUwPos.y + length(dh) * 0.7 * (1.0 - steep * 0.6) + warp; // [v39 lake] slope-aligned: distance down the fall line (height plus run), so the lumps don't stretch on the gentler faces
    float vt = floor(yy / 0.025);
    float wd0 = uSurf - vUwPos.y;
    // [v38 lake] (r2) the face is a clay bank of clumped lumps and a few stone cobbles (6-10 texels), each with a lit
    // top-left lip, a dark under-lip and a dark crevice between them; patches of smooth slumped silt between the lump
    // fields; short root tangles poking out of crevices. No streak runs down the fall line (that read as a texture
    // stretched over a low-poly cone) and nothing is longer than ~8 texels in one tone.
    vec2 q2 = vec2(floor(ac), vt);
    // [v38 lake] (r3) two scales, not one even cobble field: big slumped clay shelves (about 22x13 texels, squashed
    // differently each) and, inside some of them, smaller broken lumps. Only the UNDER side of a lump is dark (an
    // overhang shadow), the top runs into the clay above with a lit lip: no outline all round (that drew cobbles and
    // contour lines). Gravel sits only in the crevices.
    float f1 = 99.0, f2 = 99.0; vec2 dd = vec2(0.0), gi = vec2(0.0);
    {
      vec2 B = vec2(22.0, 13.0);
      vec2 gb = floor(q2 / B);
      float b1 = 99.0, b2 = 99.0; vec2 bd = vec2(0.0), bg = vec2(0.0);
      for (int ix = -1; ix <= 1; ix++) for (int iy = -1; iy <= 1; iy++) {
        vec2 g = gb + vec2(float(ix), float(iy));
        vec2 cc = g * B + vec2(uwHash(g + 301.0), uwHash(g + 303.0)) * (B - 4.0) + 2.0;
        vec2 sq = vec2(0.7 + uwHash(g + 305.0) * 0.8, 0.7 + uwHash(g + 307.0) * 0.6);
        vec2 d = (q2 + 0.5 - cc) / (vec2(13.0, 7.5) * sq);
        float r = length(d) + (uwNoise(q2 * 0.21 + g) - 0.5) * 0.18;
        if (r < b1) { b2 = b1; b1 = r; bd = d; bg = g; } else if (r < b2) b2 = r;
      }
      f1 = b1; f2 = b2; dd = bd; gi = bg;
      if (uwHash(bg + 309.0) < 0.42) { // this shelf has broken up into smaller lumps
        vec2 S = vec2(8.0, 6.0);
        vec2 g0 = floor(q2 / S);
        float s1 = 99.0, s2 = 99.0; vec2 sd = vec2(0.0), sgi = vec2(0.0);
        for (int ix = -1; ix <= 1; ix++) for (int iy = -1; iy <= 1; iy++) {
          vec2 g = g0 + vec2(float(ix), float(iy));
          vec2 cc = g * S + vec2(uwHash(g + 201.0), uwHash(g + 203.0)) * (S - 2.0) + 1.0;
          float sq = 0.6 + uwHash(g + 207.0) * 0.9;
          vec2 d = (q2 + 0.5 - cc) / vec2(4.8 * sq, 3.4 * sq);
          float r = length(d);
          if (r < s1) { s2 = s1; s1 = r; sd = d; sgi = g; } else if (r < s2) s2 = r;
        }
        if (min(b2 - b1, 1.0) > 0.12) { f1 = s1; f2 = s2; dd = sd; gi = sgi + 1000.0; }
      }
    }
    float lh = uwHash(gi + 211.0) * 0.6 + uwNoise(vec2(al * 0.3, yy * 0.35) + 41.0) * 0.55 - 0.08; // regional clay colour
    float siltP = uwNoise(vec2(al * 0.8, yy * 0.9) + 31.0); // smooth slumped silt between the lump fields
    bool stone = uwHash(gi + 213.0) > 0.93 && gi.x > 900.0;
    vec3 w = lh > 0.66 ? ${glc('#6c5e44')} : lh < 0.3 ? ${glc('#544834')} : ${glc('#605340')};
    if (stone) w = lh > 0.5 ? ${glc('#7a7462')} : ${glc('#686252')};
    if (siltP > 0.6 && !stone) {
      w = ${glc('#665a42')};
      if (uwHash(q2 + 17.0) > 0.97) w = ${glc('#7c6e52')}; // a fleck of shell grit
    } else {
      float lip = dd.y - dd.x * 0.45; // > 0: the top-left of the lump
      float edgeD = f2 - f1;
      bool merge = uwHash(gi + 223.0) < 0.3 && f1 < 1.15; // some lumps run together into one clod
      float under = -dd.y; // > 0: the lump's lower side (toward the camera, down the wall)
      if (edgeD < 0.12 && !merge && under > 0.1) w = uwHash(q2 + 29.0) > 0.78 ? ${glc('#8a7c60')} : ${glc('#2a2218')}; // the crevice under a lump (a pebble caught in it)
      else if (edgeD < 0.26 && under > 0.25) w = w * 0.7; // the overhang shadow
      else if (edgeD < 0.1 && !merge) w = w * 0.86; // the top seam: just a step, no outline
      else if (f1 > 0.45 && lip > 0.4) w = stone ? w * 1.34 : w * 1.18; // the lit lip
      else if (stone && f1 < 0.3 && lip > 0.0 && uwHash(gi + 217.0) > 0.5) w = w * 1.5; // a glint on a cobble
      // a short root tangle out of a crevice: 3-6 texels, dark with a pale tip
      float rh = uwHash(gi + 221.0);
      if (rh > 0.9 && wd0 < 7.5) {
        float rx = (q2.x + 0.5 - (gi.x * 8.0 + 4.0)) - floor(sin(q2.y * 0.9 + gi.x) * 1.2 + 0.5);
        float ry = gi.y * 7.0 + 1.0 - q2.y;
        float rl = 3.0 + floor(rh * 30.0) - 27.0;
        if (abs(rx) < 0.5 && ry >= 0.0 && ry < rl + 3.0) w = ry > rl + 1.5 ? ${glc('#a89a78')} : ${glc('#2a2016')};
      }
    }
    // strata ledges: about one every 0.7 up the wall, each wandering up and down on its own (so two ledges are never
    // parallel contour lines) and running for a while before it fades back into the silt
    const float SP = 0.7;
    float row = floor(yy / SP);
    float tx = 99.0, run = -1.0;
    for (int q = -1; q <= 1; q++) {
      float r = row + float(q);
      float lipY = (r + 1.0) * SP + (uwNoise(vec2(al * 0.5, r * 7.1)) - 0.5) * SP * 0.9 + (uwNoise(vec2(al * 1.7, r * 3.3)) - 0.5) * 0.08;
      float d = (lipY - yy) / 0.025;
      float rn = uwNoise(vec2(al * 0.34 + r * 5.3, r * 2.9)) - 0.6;
      float sgn = floor(ac / 34.0 + uwNoise(vec2(al * 0.9, r)) * 1.5); // [v38 lake] (r3) runs break into short overhangs
      if (uwHash(vec2(sgn, r) + 331.0) < 0.62 || uwHash(vec2(sgn - 1.0, r) + 331.0) >= 0.62 && mod(sgn, 2.0) < 0.5) rn = -1.0; // never two runs end to end
      if (d >= 0.0 && d < tx && rn > 0.0) { tx = d; run = rn; row = r; }
    }
    bool ledge = run > 0.0 && tx < 14.0;
    float th = clamp(floor(run * 30.0) + 2.0, 2.0, 3.0); // [v38 lake] (r2) a real shelf: 2-texel lit top, 2-3 texel undercut // the undercut thickens mid-run, thins to nothing at its ends
    float lipW = 2.0;
    if (ledge) {
      if (tx < lipW) w = wd0 < 6.6 && uwNoise(vec2(ac * 0.11, row)) > 0.55 ? (n1 > 0.4 ? ${glc('#6e9a3c')} : ${glc('#8ab44a')}) : w * 1.3; // [v38 lake] (r3) the lip is the clay a step lit (a fixed pale tan drew contour lines)
      else if (tx < lipW + th) w = tx < lipW + 1.0 ? ${glc('#2c2419')} : w * 0.72; // [v38 lake] (r3) a 1-texel dark undercut, then a step (a 2-3 texel near-black band drew contour lines)
      else if (tx < lipW + th + 5.0 && uwNoise(vec2(ac * 0.09, row * 3.0)) > 0.58) w = ${glc('#8a7a5a')}; // scree off the ledge
      // [v38 lake] (r3) weed hanging off an upper overhang: strands 2-7 texels, two greens and a lit tip
      if (wd0 < 6.9 && tx >= lipW && tx < lipW + 8.0) {
        float wc = floor(ac);
        float wh = uwHash(vec2(wc, row) + 341.0), wl = 2.0 + floor(uwHash(vec2(wc, row) + 343.0) * 6.0);
        if (wh > 0.58 && uwNoise(vec2(ac * 0.07, row * 2.0) + 9.0) > 0.45 && tx < lipW + wl) w = tx > lipW + wl - 1.5 ? ${glc('#9ac25a')} : (wh > 0.8 ? ${glc('#4e7a30')} : ${glc('#3a5e26')});
      }
    }
    // burrow mouths under a ledge: a dark oval, a shadowed brow, a lit lower lip with spoil below
    float bx = floor(ac / 30.0);
    if (ledge && th > 1.5 && uwHash(vec2(bx, row) + 41.0) > 0.8) {
      float ca = bx * 30.0 + 8.0 + floor(uwHash(vec2(bx, row) + 43.0) * 14.0);
      vec2 d = vec2((ac - ca) / 3.2, (tx - lipW - th - 2.4) / 2.0);
      float r = length(d);
      if (r < 1.0) w = d.y < -0.3 ? ${glc('#0c0a08')} : ${glc('#16120c')};
      else if (r < 1.5 && d.y > 0.25) w = ${glc('#a89670')};
      else if (r < 2.3 && d.y > 0.9 && abs(d.x) < 0.8) w = ${glc('#8a7a5a')};
    }
    // root tangles off the upper ledges: a few dark threads that wander down and fork, pale growing tips
    if (ledge && wd0 < 6.2) {
      float rg = floor(ac / 18.0);
      if (uwHash(vec2(rg, row) + 61.0) > 0.62) {
        for (int q = 0; q < 3; q++) {
          float cx0 = rg * 18.0 + 4.0 + float(q) * 4.0 + floor(uwHash(vec2(rg, row + float(q)) + 63.0) * 3.0);
          float rl = lipW + th + 5.0 + floor(uwHash(vec2(rg + float(q), row) + 67.0) * 11.0);
          float xr = cx0 + floor(sin(tx * 0.45 + cx0) * 1.4 + 0.5) + floor(tx * 0.12 * (float(q) - 1.0) + 0.5);
          if (tx > lipW - 0.5 && tx < rl && abs(floor(ac) - xr) < 0.5) w = tx > rl - 1.5 ? ${glc('#a89a78')} : ${glc('#2a2016')};
        }
      }
    }
    // cobbles fallen to the wall's foot (and a few caught in the face): an outline, a lit top-left, a shadow below
    {
      float foot = clamp((0.72 - vUwNor.y) * -6.0 + 1.0, 0.0, 1.0); // 1 where the wall eases out onto the floor
      vec2 q = vec2(floor(ac), vt);
      vec2 cg = floor(q / 10.0);
      float chh = uwHash(cg + 71.0);
      if (chh > 0.985 - foot * 0.07 && vUwNor.y > 0.5) {
        vec2 cc = cg * 10.0 + 3.0 + floor(vec2(uwHash(cg + 73.0), uwHash(cg + 79.0)) * 4.0);
        float rw = 3.2 + floor(uwHash(cg + 83.0) * 1.99), rv = 2.4 + floor(uwHash(cg + 87.0) * 1.99); // [v38 lake] (r1b) bigger: small ones read as dark dots
        vec2 d = (q + 0.5 - cc) / vec2(rw, rv);
        float r = length(d) + (uwHash(q) - 0.5) * 0.1;
        vec3 st = chh > 0.99 ? ${glc('#a49c88')} : ${glc('#9a8a68')};
        if (r < 0.8) w = (d.x - d.y < -0.4) ? st * 1.32 : (d.x - d.y > 0.55 ? st * 0.74 : st);
        else if (r < 1.02) w = d.x - d.y < -0.3 ? st * 1.1 : ${glc('#241c14')}; // the rim: lit toward the sun, dark away
        else if (r < 1.55 && d.y < -0.35 && abs(d.x) < 0.9) w = w * 0.62;
      }
    }
    // [v39 lake] the wall sinks into the hole: three hard dithered steps toward navy as it falls (a drop-off, not a lit
    // hillside), and a hard 2-tone lip where the shelf breaks over the edge (pale lit sand, a dark undercut under it)
    {
      float fall = (wd0 - 6.2 + (uwNoise(vec2(al * 0.5, 7.0)) - 0.5) * 0.6) / 0.6;
      float dz = mod(vt + floor(ac), 2.0);
      float stepN = floor(clamp(fall, 0.0, 3.0) + (fract(clamp(fall, 0.0, 3.0)) > 0.8 && dz < 0.5 ? 1.0 : 0.0));
      w = mix(w, ${glc('#14283a')}, min(stepN, 3.0) * 0.2);
      float lipN = (uwNoise(vec2(al * 2.2, 3.0)) - 0.5) * 0.12;
      if (wd0 < 7.2 && steep < 0.34 + lipN) w = ${glc('#b8a47c')};
      else if (wd0 < 7.2 && steep < 0.42 + lipN) w = ${glc('#2a2218')};
    }
    // the band seam on a wall wanders in big ragged loops, not along a ledge line
    float seamN = (uwNoise(vec2(al * 0.6, vUwPos.y * 0.5) + 11.0) - 0.5) * 0.55 + (uwHash(cell + 5.0) - 0.5) * 0.12; // [v38 lake] (r1b) smaller loops (big ones drew camouflage)
    // where the wall meets the floor the switch is ragged (clumps), never a straight seam
    if (steep > 0.15 + (uwNoise(P * 3.0) - 0.5) * 0.25) { c = w; gLwWall = 1.0; gLwY = vUwPos.y + seamN; }
  }
  diffuseColor.rgb = c;
}`)
      .replace('#include <opaque_fragment>', /* glsl */ `
{
  // the light in 5 hard dithered steps (the heightfield is smooth: no soft shading slopes)
  vec3 alb = max(diffuseColor.rgb, vec3(0.002));
  vec3 irr = outgoingLight / alb;
  float li = max(dot(irr, vec3(0.3333)), 0.001);
  float stp = 1.0 + 1.4 * clamp((0.85 - vUwNor.y) / 0.35, 0.0, 1.0); // [v37 lake] (fix2) ragged light steps on the walls (smooth curved walls drew contour bands)
  float jit = (lwVN(floor(vUwPos.xz / 0.025) * 0.2) - 0.5) * 0.4 * stp + (uwHash(floor(vUwPos.xz / 0.025)) - 0.5) * 0.12;
  float liq = li;
  // [v38 lake] on the walls the painted shelves carry the shading: the mesh's own light is squeezed toward its middle
  // and stepped along big ragged world-space clumps (stepped smooth walls drew contour bands and triangle facets)
  if (gLwWall > 0.5) { liq = 0.5 + (li - 0.5) * 0.3; jit = (uwNoise(vUwPos.xz * 1.4 + vUwPos.y * 0.7) - 0.5) * 0.6; } // [v38 lake] (r2) calmer: the lumps carry the shading
  float lq = max(floor(liq * 5.0 + 0.5 + jit) / 5.0, 0.2); // [v37 lake] (fixer) hard steps
  outgoingLight = alb * irr * (lq / li);
}
#ifdef LAKE
outgoingLight = lakeWater(outgoingLight, vec3(vUwPos.x, gLwY, vUwPos.z), normalize(vUwNor)); // [v38 lake] the bands cut at the shelves
#endif
` + '#include <opaque_fragment>');
  };
  m.customProgramCacheKey = () => 'uwbedL';
  return m;
}
const CLAY = ['#625846', '#524a38', '#443e31'].map((h) => { const c = new THREE.Color(h); return `vec3(${c.r.toFixed(4)}, ${c.g.toFixed(4)}, ${c.b.toFixed(4)})`; }); // [v37 lake] (fixer) closer tones: layers, not stripes

// ------------------------------------------------------------------ the surface from below
function surfaceMaterial() {
  return new THREE.ShaderMaterial({
    uniforms: { uTime: UW.uTime },
    side: THREE.DoubleSide,
    vertexShader: /* glsl */ `varying vec3 vWp; void main() { vec4 w = modelMatrix * vec4(position, 1.0); vWp = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: /* glsl */ `
      uniform float uTime; varying vec3 vWp;
      float uwB(vec2 a) { a = floor(a); return fract(a.x * 0.5 + a.y * a.y * 0.75); }
      float bay4(vec2 a) { return uwB(0.5 * a) * 0.25 + uwB(a); }
      float hs(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
      float rip(vec2 q, float t) {
        float a = sin(q.x * 2.6 + sin(q.y * 2.2 + t * 1.1) * 1.4 + t * 0.9);
        float b = sin(q.y * 2.4 - sin(q.x * 1.9 - t * 0.9) * 1.5 - t * 0.7);
        return clamp(1.0 - abs(a + b) / 1.2, 0.0, 1.0);
      }
      void main() {
        float bay = bay4(gl_FragCoord.xy);
        vec2 p = vWp.xz;
        // Snell's window: bright overhead (front), the back mirrors the dark lake (total internal reflection)
        float win = clamp((vWp.z + 17.0) / 15.0, 0.0, 1.0);
        float r = rip(p * 0.75, uTime);
        float r2 = rip(p * 1.6 + 3.0, uTime * 1.3);
        float t = win * 0.78 + r * r * 0.32 + r2 * 0.08 - 0.06;
        float q = floor(clamp(t, 0.0, 1.0) * 5.0 + bay * 0.95) / 5.0;
        vec3 c0 = vec3(0.10, 0.30, 0.36), c1 = vec3(0.16, 0.44, 0.50), c2 = vec3(0.32, 0.64, 0.70), c3 = vec3(0.58, 0.85, 0.86), c4 = vec3(0.86, 0.98, 0.94), c5 = vec3(1.0, 1.0, 0.94);
        vec3 c = q < 0.1 ? c0 : q < 0.3 ? c1 : q < 0.5 ? c2 : q < 0.7 ? c3 : q < 0.9 ? c4 : c5;
        // sun glints dancing on the ripples
        if (r > 0.93 && hs(floor(p / 0.06) + floor(uTime * 3.0)) > 0.8 && win > 0.35) c = c5;
        gl_FragColor = vec4(c, 1.0);
      }`,
  });
}

// ------------------------------------------------------------------ light shafts
function shaftMaterial(seed, strength = 1) {
  return new THREE.ShaderMaterial({
    uniforms: { uTime: UW.uTime, uSeed: { value: seed }, uK: { value: strength } },
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: /* glsl */ `varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
    fragmentShader: /* glsl */ `
      uniform float uTime; uniform float uSeed; uniform float uK; varying vec2 vUv;
      float uwB(vec2 a) { a = floor(a); return fract(a.x * 0.5 + a.y * a.y * 0.75); }
      float bay4(vec2 a) { return uwB(0.5 * a) * 0.25 + uwB(a); }
      void main() {
        float edge = smoothstep(0.0, 0.3, vUv.x) * smoothstep(1.0, 0.7, vUv.x);
        float streak = 0.55 + 0.45 * sin(vUv.x * 16.0 + sin(vUv.y * 3.0 + uTime * 0.4 + uSeed) * 1.2 + uSeed * 5.0);
        float flick = 0.62 + 0.38 * sin(uTime * 0.7 + uSeed * 3.1) * sin(uTime * 0.43 + uSeed);
        float a = edge * streak * flick * pow(vUv.y, 1.3) * uK;
        float q = floor(a * 3.2 + bay4(gl_FragCoord.xy) * 0.96) / 3.0;
        if (q <= 0.0) discard;
        gl_FragColor = vec4(vec3(0.36, 0.62, 0.6) * q * 0.7, 1.0);
      }`,
  });
}

// ------------------------------------------------------------------ the backdrop into the deep
function backdropMaterial() {
  return new THREE.ShaderMaterial({
    uniforms: { uTime: UW.uTime },
    vertexShader: /* glsl */ `varying vec3 vWp; void main() { vec4 w = modelMatrix * vec4(position, 1.0); vWp = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: /* glsl */ `
      uniform float uTime; varying vec3 vWp;
      float uwB(vec2 a) { a = floor(a); return fract(a.x * 0.5 + a.y * a.y * 0.75); }
      float bay4(vec2 a) { return uwB(0.5 * a) * 0.25 + uwB(a); }
      float hs(float x) { return fract(sin(x * 127.1) * 43758.5453); }
      void main() {
        float bay = bay4(gl_FragCoord.xy);
        float y = vWp.y, x = vWp.x;
        // gradient: lit near the surface, deep blue-black at the bottom (6 dithered steps)
        float t = clamp((y + 5.0) / 12.5, 0.0, 1.0);
        float shafts = 0.07 * max(0.0, sin(x * 0.45 + 0.6 * sin(uTime * 0.2)) * sin(x * 0.17 + 1.0)) * t;
        float q = floor((t * 0.92 + shafts) * 6.0 + bay * 0.95) / 6.0;
        vec3 deep = vec3(0.03, 0.10, 0.15), mid = vec3(0.09, 0.27, 0.33), hi = vec3(0.26, 0.55, 0.60);
        vec3 c = q < 0.5 ? mix(deep, mid, q * 2.0) : mix(mid, hi, (q - 0.5) * 2.0);
        // far kelp: dark wavy columns rising from the far bed
        float col = floor(x / 0.9);
        float has = step(0.55, hs(col));
        float h = 3.0 + hs(col + 3.0) * 6.0;
        float sw = sin(y * 0.8 + uTime * 0.7 + col) * 0.18 * clamp((y + 3.0) / 8.0, 0.0, 1.0);
        float fx = abs(fract(x / 0.9) - 0.5 - sw) * 0.9;
        float leaf = step(fx, 0.06 + 0.07 * step(0.5, fract(y * 1.3 + col * 0.37)));
        if (has * leaf > 0.5 && y < -2.5 + h) c = mix(c, vec3(0.05, 0.17, 0.18), 0.75);
        // far rocks along the bottom
        float ridge = -3.2 + sin(x * 0.31) * 0.9 + sin(x * 0.87 + 1.3) * 0.4 + floor(hs(floor(x / 0.6)) * 2.0) * 0.15;
        if (y < ridge) c = vec3(0.04, 0.12, 0.15) + step(ridge - 0.25, y) * vec3(0.03, 0.06, 0.06);
        gl_FragColor = vec4(c, 1.0);
      }`,
  });
}

// ------------------------------------------------------------------ helpers
function inst(geo, mat, list, { shadow = false } = {}) {
  const m = new THREE.InstancedMesh(geo, mat, list.length);
  const o = new THREE.Object3D();
  list.forEach((p, i) => {
    o.position.set(p.x, p.y, p.z);
    o.rotation.set(0, p.ry || 0, 0);
    o.scale.setScalar(p.s || 1);
    o.updateMatrix();
    m.setMatrixAt(i, o.matrix);
  });
  m.instanceMatrix.needsUpdate = true;
  m.castShadow = shadow; m.receiveShadow = false;
  m.frustumCulled = false;
  return m;
}
function rnd(seed) { let s = seed >>> 0 || 1; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }
const _o = new THREE.Object3D(); // [v37 lake]

// [v37 lake] zebra mussels crusting the barge's lower planks: clusters of striped shells (dark brown and
// cream bands) on the outward faces of the bottom six rows, some standing a voxel proud of the hull
function musselCrust(v) {
  const out = [];
  for (const [k, c] of v.vox) {
    const x = (k & 1023) - 512, y = ((k >> 10) & 1023) - 512, z = ((k >> 20) & 1023) - 512;
    if (y > 6) continue;
    const sz = z > 0 ? 1 : -1;
    if (v.has(x, y, z + sz)) continue;
    const cl = hash3(Math.floor(x / 4), Math.floor(y / 3), sz * 7);
    if (cl > 0.42 - y * 0.03) continue;
    out.push([x, y, z, sz, cl]);
  }
  for (const [x, y, z, sz, cl] of out) {
    const band = (x + y * 2) % 3 === 0;
    v.set(x, y, z, band ? 0xcbbd98 : hash3(x, y, z) < 0.5 ? 0x2e2a26 : 0x433a2e);
    if (hash3(x, y + 3, z) < 0.45 + cl) v.set(x, y, z + sz, (x + y) % 2 ? 0x2a2622 : 0xb8aa84);
  }
  return v;
}
// [v37 lake] a twisted rope (two voxels thick, the strands' diagonal stripes) bowing downstream as it rises,
// and a cork float: a barrel of cork with a red band and a pale weathered cap, its top at the surface
function anchorRopeModel(dx, dy, dz) {
  const v = new VoxelModel();
  const RP = [0x8a6a40, 0xb8955e, 0x6a5030];
  const n = Math.ceil(Math.hypot(dx, dy, dz) / VS) + 4;
  for (let i = 0; i <= n; i++) {
    const u = i / n, sag = Math.sin(u * Math.PI);
    const x = (dx * u + sag * 0.9) / VS, y = (dy * u) / VS, z = (dz * u + sag * 0.35) / VS;
    for (let a = 0; a < 2; a++) for (let b = 0; b < 2; b++) {
      const t = (i + a * 2 + b) % 4;
      v.set(x + a, y, z + b, t < 2 ? RP[1] : t === 2 ? RP[0] : RP[2]);
    }
  }
  const tx = Math.round((dx + 0) / VS), ty = Math.round(dy / VS), tz = Math.round(dz / VS);
  for (let y = -6; y <= 1; y++) for (let x = -4; x <= 5; x++) for (let z = -4; z <= 5; z++) {
    const r = Math.hypot(x - 0.5, z - 0.5);
    if (r > 4.4 - (y === -6 || y === 1 ? 0.9 : 0)) continue;
    let c = hash3(x, y, z) < 0.5 ? 0xb88a52 : 0xa07440;
    if (r > 3.4) c = 0x8a6036;
    if (y === -3 || y === -2) c = (x + z) % 5 === 0 ? 0x8e2e24 : 0xc0503a;
    if (y === 1) c = r < 2.2 ? 0xe2c48c : 0xcca46a;
    v.set(tx + x, ty + y, tz + z, c);
  }
  return v;
}

// ------------------------------------------------------------------ build
export function buildDiveScene({ wreck = 'old', lake = false } = {}) {
  // [v37 lake] lake: true = the iso lake view (LakeView): no fog, no rim light, LAKE_WATER materials,
  // ribbon weeds instead of the voxel kelp, stones, a painted bed. Without it nothing changes (lab tank).
  const LK = lake ? { lake: true } : {};
  const BH = lake ? lakeBedH : bedH; // [v37 lake] (fixer) the lake view's bed (an irregular Deep Hole); the lab tank keeps its own
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(lake ? 0x0a1c2a : 0x0b2630);
  scene.fog = lake ? null : new THREE.Fog(0x174652, -31.5, 47); // negative near: dithered fog (see FOG_PATCH)
  const root = new THREE.Group();
  scene.add(root);
  const disposables = [];
  const obstacles = []; // { x, z, r } on the bed: no farms there
  const anchors = {};

  // lights: a cool sky from above, a warm-ish sun slanting in from the upper left, the deep below
  let sun;
  if (lake) {
    // [v37 lake] sunlight through clear water: a pale jade sky over a dark lake floor, a warm sun, no rim
    scene.add(new THREE.HemisphereLight(0xd2f0e6, 0x1c3a44, 1.0));
    sun = new THREE.DirectionalLight(0xfff1cc, 1.7);
    sun.position.set(-6, 14, 7);
    scene.add(sun);
  } else {
    scene.add(new THREE.HemisphereLight(0xc8f4ff, 0x1a3442, 1.25));
    sun = new THREE.DirectionalLight(0xfff4d8, 1.7);
    sun.position.set(-6, 14, 7);
    scene.add(sun);
    const rim = new THREE.DirectionalLight(0x6ad0e0, 0.55);
    rim.position.set(6, 3, -8);
    scene.add(rim);
  }

  // the bed
  const bg = bedGeometry(0.25, lake ? lakeBedRaw : bedRaw, lake ? { x0: 7, z0: -11, z1: 6, cell: 0.125 } : null); // [v37 lake] [v38 lake] fine over the Deep Hole
  disposables.push(bg);
  const uBed = { value: null }; // [v37 lake] the painted bed, filled in once the obstacles are known
  const bed = new THREE.Mesh(bg, lake ? lakeBedMaterial(uBed) : bedMaterial());
  bed.receiveShadow = false;
  root.add(bed);

  // backdrop + surface
  const bdg = new THREE.PlaneGeometry(150, 34);
  disposables.push(bdg);
  const back = new THREE.Mesh(bdg, backdropMaterial());
  back.position.set(1, 1.5, Z0 - 2);
  root.add(back);
  const sfg = new THREE.PlaneGeometry(150, 30);
  sfg.rotateX(-PI / 2);
  disposables.push(sfg);
  const surf = new THREE.Mesh(sfg, surfaceMaterial());
  surf.position.set(1, SURF, SURF_FRONT - 15);
  root.add(surf);

  // light shafts, slanting down from the upper left
  const shafts = new THREE.Group();
  const R = rnd(42);
  for (let i = 0; i < (lake ? 0 : 16); i++) { // [v37 lake] no light shafts of any kind in the lake view
    const x = X0 + 3 + i * 3.7 + R() * 2.2, z = -1.5 - R() * 8;
    const h = SURF - BH(x, z) + 0.6;
    const w = 0.6 + R() * 1.5;
    const g = new THREE.PlaneGeometry(w, h);
    g.translate(0, -h / 2, 0);
    disposables.push(g);
    const m = new THREE.Mesh(g, shaftMaterial(i * 1.37, 0.65 + R() * 0.55));
    m.position.set(x, SURF + 0.02, z);
    m.rotation.z = 0.28 + R() * 0.08;
    m.renderOrder = 5;
    shafts.add(m);
  }
  root.add(shafts);

  // ---------------------------------------------------------------- rocks
  const rockList = [];
  const addRock = (x, z, size, seed, opt = {}) => {
    const y = BH(x, z) - size * VS * 0.12;
    rockList.push({ x, y, z, size, seed, ...opt });
    obstacles.push({ x, z, r: size * VS * 0.55 });
  };
  const RR = rnd(7);
  // the back ridge: big boulders
  for (let i = 0; i < 13; i++) { const x = X0 + 3 + i * 4.6 + RR() * 2.2; addRock(x, -7.4 - RR() * 2.2, 26 + floor(RR() * 22), 100 + i, { warm: RR() < 0.35 }); }
  // the middle: scattered rocks
  for (const [x, z, s] of [[-17.5, -1.2, 22], [-10.4, -5.6, 30], [-6.2, 2.8, 16], [-2.4, -5.9, 26], [3.6, 3.0, 14], [7.8, -5.2, 24], [9.8, 1.6, 20], [-21.5, -4.0, 26], [-24.5, 1.0, 18]]) addRock(x, z, s, floor(x * 7 + z * 13 + 500));
  // the Deep Hole's walls
  for (const [x, z, s] of [[12.2, -5.8, 40], [13.4, 1.6, 30], [22.6, -6.5, 44], [26.4, -1.0, 36], [16.0, 3.4, 22], [24.0, 3.0, 26], [11.4, -2.2, 28], [27.6, -3.8, 34], [14.6, -0.4, 16], [21.6, 1.4, 18]]) addRock(x, z, s, floor(x * 11 + z * 3 + 900), { warm: false, moss: 0.4 });
  const rockGroup = new THREE.Group();
  const stones = lake ? buildLakeStones(rockList, UW, BH) : null; // [v37 lake] water-worn stones, not voxel blobs
  if (stones) rockGroup.add(stones.group);
  else for (const r of rockList) {
    const g = diveGeo(`rock_${r.seed}_${r.size}_${r.warm ? 1 : 0}`, () => rockModel(r.seed, r.size, { warm: r.warm, moss: r.moss ?? 1 }));
    const m = new THREE.Mesh(g, uwMat(g, LK));
    m.position.set(r.x, r.y, r.z);
    m.rotation.y = (r.seed * 0.73) % (PI * 2);
    rockGroup.add(m);
  }
  root.add(rockGroup);

  // ---------------------------------------------------------------- logs
  const logs = []; // [v37 lake]
  for (const [x, z, len, ry, seed] of [[-13.6, 0.6, 74, 0.25, 3], [5.6, -3.4, 90, -0.4, 5], [18.6, 1.8, 64, 0.9, 8]]) {
    const g = diveGeo(`log_${seed}_${len}`, () => logModel(seed, len, 7 + (seed % 2)));
    const m = new THREE.Mesh(g, uwMat(g, LK));
    logs.push({ x, z, len: len * VS, ry, y: BH(x, z) - 0.12, r: (7 + (seed % 2)) * VS });
    m.position.set(x, BH(x, z) - 0.12, z);
    m.rotation.set(0.04, ry, 0.03);
    root.add(m);
    obstacles.push({ x, z, r: 1.9 });
    if (seed === 3) anchors.log = { x: x + 1.6, y: BH(x, z), z: z + 0.4 };
  }

  // ---------------------------------------------------------------- the barge in the Deep Hole
  const bx = 19.4, bz = -3.0;
  // [v37 lake] the lake's barge has a crust of zebra mussels along its lower planks (own memo key: the lab keeps its hull)
  // [v37 lake] (fixer) the lake's barge is a lofted, painted hull (entities/lake/lakeBarge.js): the voxel wreck read as a block pile
  let barge, lakeBarge = null;
  if (lake) {
    lakeBarge = buildLakeBarge(UW, { restored: wreck === 'restored' });
    barge = lakeBarge.mesh;
    disposables.push(lakeBarge);
  } else {
    const bargeGeo = diveGeo((wreck === 'restored' ? 'barge_r' : 'barge_o') + (lake ? 'L' : ''), () => (lake ? musselCrust(bargeModel(wreck === 'restored')) : bargeModel(wreck === 'restored')), { scale: 0.12 });
    barge = new THREE.Mesh(bargeGeo, uwMat(bargeGeo, { emissive: wreck === 'restored' ? 0x221a08 : 0, ...LK }));
  }
  barge.position.set(bx, BH(bx, bz) - 0.1, bz);
  barge.rotation.set(0.04, -0.12, 0.22);
  barge.userData.barge = true;
  root.add(barge);
  if (lakeBarge) lakeBarge.addBeards(root);
  anchors.barge = { x: bx, y: BH(bx, bz) + 1.4, z: bz + 1.2 };
  obstacles.push({ x: bx, z: bz, r: 3.4 });
  if (lake) {
    // [v37 lake] the barge's anchor rope, still tied at the bow, rising slack to a cork float on the surface
    // [v37 lake] (fixer) tied at the painted hull's bow (its stem head, local 3.76, 1.86, 0.1)
    barge.updateMatrix();
    const bw = new THREE.Vector3(3.76, 1.86, 0.1).applyMatrix4(barge.matrix);
    const bow = { x: bw.x, y: bw.y, z: bw.z };
    const top = { x: bow.x + 2.2, y: SURF - 0.1, z: bow.z + 1.5 };
    const rg = diveGeo('anchorrope', () => anchorRopeModel(top.x - bow.x, top.y - bow.y, top.z - bow.z), { sway: true });
    const rope = new THREE.Mesh(rg, uwMat(rg, { sway: 0.1, ...LK }));
    rope.position.set(bow.x, bow.y, bow.z);
    root.add(rope);
    anchors.cork = { x: top.x, y: SURF, z: top.z };
  }

  // ---------------------------------------------------------------- plants
  const plants = new THREE.Group();
  const Kr = rnd(11);
  const kelp = [[], [], [], []];
  const KH = [92, 108, 80, 118];
  const kelpAt = (x, z, k) => { const y = BH(x, z) - 0.05; kelp[k].push({ x, y, z, ry: Kr() < 0.5 ? 0 : PI, s: Math.min(0.85 + Kr() * 0.3, (SURF - 0.25 - y) / (KH[k] * VS)) }); };
  // a kelp forest along the back ridge and two groves in the middle (the farm area stays open)
  for (let i = 0; i < 74; i++) kelpAt(X0 + 1 + i * 0.82 + Kr() * 0.9, -5.6 - Kr() * 4.2, floor(Kr() * 4));
  for (let i = 0; i < 16; i++) kelpAt(X0 + 2 + Kr() * (X1 - X0 - 4), -4.2 - Kr() * 1.2, floor(Kr() * 4));
  for (let i = 0; i < 9; i++) kelpAt(-20 + Kr() * 5, -2 + Kr() * 3.4, floor(Kr() * 4));
  for (let i = 0; i < 8; i++) kelpAt(10.5 + Kr() * 3, -1 + Kr() * 3, floor(Kr() * 4));
  for (let i = 0; i < 6; i++) kelpAt(-4.6 + Kr() * 3, -5.4 + Kr() * 0.8, floor(Kr() * 4));
  const kh = KH;
  for (let k = 0; k < 4 && !lake; k++) { // [v37 lake] no voxel kelp in the lake view: it read as pine trees
    const g = diveGeo('kelp' + k, () => kelpModel(k + 1, kh[k], { yellow: k === 2 }), { sway: true });
    plants.add(inst(g, uwMat(g, { sway: 0.42 }), kelp[k]));
  }
  // eelgrass meadows on the sand
  const grass = [[], [], []];
  for (let i = 0; i < 160; i++) {
    const x = X0 + 2 + Kr() * (X1 - X0 - 4), z = -5 + Kr() * 8.6;
    if (x > DEEP_X + 1 && x < 27) continue;
    if (Kr() < 0.35 && x > FARM_AREA.x0 && x < FARM_AREA.x1 && z > FARM_AREA.z0 && z < FARM_AREA.z1) continue;
    grass[floor(Kr() * 3)].push({ x, y: BH(x, z) - 0.03, z, ry: Kr() * PI * 2, s: 0.7 + Kr() * 0.6 });
  }
  for (let i = 0; i < 70; i++) { const x = X0 + 2 + Kr() * (X1 - X0 - 4), z = 4 + Kr() * 7; if (x > DEEP_X + 1 && x < 27) continue; grass[floor(Kr() * 3)].push({ x, y: BH(x, z) - 0.03, z, ry: Kr() * PI * 2, s: 0.5 + Kr() * 0.4 }); }
  for (let k = 0; k < 3 && !lake; k++) { // [v37 lake] the ribbon meadows replace the voxel eelgrass
    const g = diveGeo('grass' + k, () => grassModel(k + 4, 20 + k * 6), { sway: true });
    plants.add(inst(g, uwMat(g, { sway: 0.12 }), grass[k]));
  }
  // coontail bushes
  const coon = [];
  for (let i = 0; i < 26; i++) { const x = X0 + 3 + Kr() * (X1 - X0 - 6), z = -6 + Kr() * 9; if (x > DEEP_X && x < 26) continue; coon.push({ x, y: BH(x, z) - 0.03, z, ry: Kr() * 6, s: 0.8 + Kr() * 0.5 }); }
  if (!lake) { const g = diveGeo('coon', () => coontailModel(3), { sway: true }); plants.add(inst(g, uwMat(g, { sway: 0.1 }), coon)); }
  // lilies: long stems from the bed up to pads floating on the surface (seen from below)
  const stems = [], pads = [[], []];
  const lilyX = [-23.5, -22, -19.8, -18.6, -9.6, -8.4, -7.6, 1.6, 2.6, 7.4, 8.2, 9.4, 28.2, 29.4];
  for (const x0 of lilyX) {
    const x = x0 + Kr() * 0.6, z = -4.6 + Kr() * 3.4;
    const by = BH(x, z);
    stems.push({ x, y: by, z, s: (SURF - by) / (110 * VS) });
    pads[Kr() < 0.3 ? 1 : 0].push({ x: x + 0.12, y: SURF + 0.03, z, ry: Kr() * 6, s: 0.9 + Kr() * 0.4 });
  }
  if (!lake) { const g = diveGeo('lilystem', () => lilyStemModel(1, 110), { sway: true }); plants.add(inst(g, uwMat(g, { sway: 0.08, ...LK }), stems)); } // [v37 lake] (fixer) the lake's stalks are painted cards (lakeFlora)
  const padMeshes = []; // [v37 lake]
  if (!lake) for (let k = 0; k < 2; k++) { const g = diveGeo('lilypad' + k, () => lilyPadModel(2 + k, k === 1), { scale: VS }); const m = inst(g, uwMat(g, LK), pads[k]); m.renderOrder = 2; plants.add(m); padMeshes.push(m); }
  const lily = []; // [v37 lake] every pad: { k, i, x, y, z, ry, s } (the lake view taps them, they cast shadows)
  pads.forEach((list, k) => list.forEach((p, i) => lily.push({ k, i, x: p.x, y: p.y, z: p.z, ry: p.ry, s: p.s, dip: 0, v: 0 })));
  // reeds piercing the surface in the shallows
  const reeds = [];
  for (let i = 0; i < 12; i++) { const x = X0 + 0.5 + Kr() * 6, z = -4 + Kr() * 8; const by = BH(x, z); reeds.push({ x, y: by, z, s: (SURF - by + 1.2) / (60 * VS * 0.9), ry: Kr() * 6 }); }
  if (!lake) { const g = diveGeo('reeds_uw', () => reedModel(5, 60), { sway: true }); plants.add(inst(g, uwMat(g, { sway: 0.06, ...LK }), reeds)); } // [v37 lake] (fixer) the lake's reeds are stem cards
  root.add(plants);

  // ---------------------------------------------------------------- the dock pilings in the shallows (up through the surface)
  const dockX = -21.5;
  for (const [x, z] of (lake ? [] : [[dockX - 1.4, -4.4], [dockX + 1.4, -4.4], [dockX - 1.4, -1.2], [dockX + 1.4, -1.2]])) { // [v37 lake] (fixer) no pilings in the lake view: from above they read as navy glitch posts
    const by = BH(x, z);
    const h = SURF - by + 0.7;
    const g = diveGeo('piling' + Math.round(h * 10), () => {
      const v = new VoxelModel();
      const n = Math.round(h / VS);
      for (let y = 0; y < n; y++) for (let a = -2; a <= 1; a++) for (let b = -2; b <= 1; b++) {
        if (abs(a + 0.5) + abs(b + 0.5) > 3) continue;
        let c = y < n * 0.75 ? (hash3(a, y, b) < 0.45 ? 0x3e5a2e : 0x4a3a28) : (a < 0 ? 0x8a6a4a : 0x6a4c34);
        if ((y + 40) % 13 === 0 && y < n * 0.7) c = 0xd8d0c0; // zebra mussels band
        v.set(a, y, b, c);
      }
      return v;
    });
    const m = new THREE.Mesh(g, uwMat(g, LK));
    m.position.set(x, by, z);
    root.add(m);
  }
  anchors.entry = { x: dockX + 0.8, y: SURF - 0.6, z: 0.4 };
  anchors.ladder = { x: dockX, y: SURF - 0.3, z: 2.0 };

  // ---------------------------------------------------------------- bubbling vents in the sand
  anchors.vents = [[-15.2, -2.2], [-3.6, -4.4], [4.4, 1.2], [15.2, -1.0], [23.4, 0.4]].map(([x, z]) => ({ x, y: BH(x, z), z }));

  // ---------------------------------------------------------------- [v37 lake] ribbon meadows, pondweed, fuzz, the painted bed
  let flora = null;
  if (lake) {
    flora = buildLakeFlora({ bedH: BH, obstacles, logs, barge: { x: bx, z: bz, y: BH(bx, bz) }, UW, SURF, X0, X1, Z0, Z1, DEEP_X, uwMat, inst, diveGeo, coontailModel, stoneTops: stones?.tops || [], reeds, lilyStems: stems, pads });
    root.add(flora.group);
    padMeshes.push(...(flora.padMeshes || [])); // [v37 lake] (fixer)
    try { uBed.value = paintLakeBed({ bedH: BH, obstacles, logs, rocks: rockList, X0, X1, Z0, Z1, SURF, DEEP_X }); } catch (e) { console.warn('[lake] bed paint', e); }
  }

  // ---------------------------------------------------------------- update
  const t0 = { t: 0 };
  function update(dt, t, diver) {
    t0.t = t;
    UW.uTime.value = t;
    if (diver) UW.uPush.value.set(diver.x, diver.y, diver.z, 1.1);
    sun.position.x = -6 + sin(t * 0.13) * 1.5;
    if (lake) { // [v37 lake] tapped lily pads dip and bob on a damped spring
      flora?.update?.(dt, t);
      let dirty = false;
      for (const p of lily) {
        if (!p.dip && !p.v) continue;
        p.v += (-p.dip * 60 - p.v * 7) * dt; p.dip += p.v * dt;
        if (Math.abs(p.dip) < 0.0005 && Math.abs(p.v) < 0.005) { p.dip = 0; p.v = 0; }
        _o.position.set(p.x, p.y + p.dip, p.z); _o.rotation.set(0, p.ry || 0, 0); _o.scale.setScalar(p.s || 1); _o.updateMatrix();
        padMeshes[p.k].setMatrixAt(p.i, _o.matrix); dirty = true;
      }
      if (dirty) for (const m of padMeshes) m.instanceMatrix.needsUpdate = true;
    }
  }
  function dispose() {
    scene.traverse((o) => { if (o.isInstancedMesh) o.dispose?.(); });
    for (const d of disposables) d.dispose?.();
    for (const m of [bed.material, surf.material, back.material]) m.dispose?.();
    for (const s of shafts.children) s.material.dispose?.();
    try { flora?.dispose(); } catch { /* ignore */ } // [v37 lake]
    try { stones?.dispose(); } catch { /* ignore */ }
    try { uBed.value?.dispose?.(); } catch { /* ignore */ }
  }
  return { scene, root, bedH: BH, update, dispose, anchors, obstacles, SURF, sun, parts: { bed, back, surf, shafts, plants }, lily, logs, flora, stones, lake }; // [v36 lake] parts: the iso view hides the side-view backdrop; [v37 lake] lily, logs, flora, stones
}

