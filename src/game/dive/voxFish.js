// [v37 lake] Fish seen from above: real 3D voxel fish (entities/fishModels.js fishVoxels) for the iso lake
// view, in place of the camera-facing sprite billboards (which read as side profiles from up here).
// From above you see the back, the dorsal fin, the pectorals and the tail sweeping as the body wiggles;
// a turning school banks and flashes its flank. Same API as life.js FishPack, so DiveLife, picking and
// hover names don't change:
//   const P = new VoxFishPack(parent, id, n, { len, golden });  P.set(i, x, y, z, heading, pitch, phase, amp)
//   P.flush()  P.dispose()  P.ok  P.len  P.mesh  (P.dt = frame dt, for the bank roll)
import * as THREE from 'three';
import { VOXEL, VoxelModel } from '../../core/voxel.js';
import { SPECIES_BY_ID } from '../../data/species.js';
import { LAKE_UNIFORM_DECL, LAKE_FUNCS, lakeUniforms } from '../../entities/lake/lakeWater.js';

// [v37 lake] (fix2) fish built to be read FROM ABOVE, rebuilt again: the fixer's fish read as frogs, crabs and
// beetles (dangling pectorals, round lumps, muddy olive backs). Now every fish is a pointed, tapering body on a
// narrow tail stalk with a big flared tail fan in a contrasting fin colour, NO pectorals, a pale rim all round
// its outline (the flank seen past the back, so it pops off the jade bed), a 1-voxel lit ridge along the spine
// and the dorsal fin, eyes on both sides of the head, and a bright species signature on the back:
//   perch: gold with dark bars, an orange tail;  bluegill: olive-blue, an orange belly edge, a black ear tab;
//   cisco: steel-blue back, silver flanks, a white rim;  pumpkinseed: olive with orange and blue specks, a red
//   ear spot;  bass: green with a dark blotched stripe;  pike: green with pale beans;  sturgeon: warm slate
//   with three rows of pale scutes and a spade snout;  catfish: olive-slate with black spots and whiskers.
// Voxels: x tail -> snout, y up, z across. Lengths are in voxels at ~1.5 low-res px a voxel at the default zoom.
const TOP = {
  cisco: { L: 22, W: 6, H: 5, body: 'fusi', tail: 'fork', T: 6, dorsal: [0.42, 0.56], spine: 1 },
  perch: { L: 21, W: 7, H: 6, body: 'fusi', tail: 'fork', T: 6, dorsal: [0.3, 0.74], spiny: 1, pat: 'bars', n: 6 },
  bluegill: { L: 16, W: 9, H: 8, body: 'round', tail: 'fan', T: 4, dorsal: [0.24, 0.74], pat: 'bars', n: 5, faint: 1, ear: 1 },
  pumpkinseed: { L: 15, W: 9, H: 8, body: 'round', tail: 'fan', T: 4, dorsal: [0.24, 0.74], pat: 'speck', ear: 1 },
  whitefish: { L: 22, W: 6, H: 6, body: 'fusi', tail: 'fork', T: 6, dorsal: [0.42, 0.56], spine: 1 },
  pike: { L: 40, W: 6, H: 5, body: 'long', tail: 'fork', T: 7, dorsal: [0.1, 0.22], pat: 'beans', snout: 'duck', spine: 1, head: 1 }, // [v38 lake] (r2) dark back stripe + a head
  sturgeon: { L: 46, W: 8, H: 6, body: 'sturg', tail: 'fork', T: 9, dorsal: [0.12, 0.18], pat: 'scutes', snout: 'spade', barbels: 2, spine: 1, head: 1 }, // [v38 lake] (r2)
  catfish: { L: 30, W: 9, H: 6, body: 'cat', tail: 'fork', T: 6, dorsal: [0.6, 0.68], pat: 'spots', barbels: 4, head: 1 },
  bass: { L: 24, W: 8, H: 7, body: 'fusi', tail: 'fan', T: 5, dorsal: [0.3, 0.74], spiny: 1, pat: 'stripe' },
};
// back, spine (dark line), flank, rim (the pale outline), pattern, fin, fin rim, dorsal
const PAL = {
  cisco: { back: 0x3e70aa, spine: 0x24467a, flank: 0x9cc0dc, rim: 0xf0f6fa, pat: 0x2a5288, fin: 0xb4c8d8, finR: 0x5a7894, dors: 0x6a90b8 },
  perch: { back: 0xd6a62a, spine: 0x6a5014, flank: 0xf0ca4e, rim: 0xfbeaa6, pat: 0x34280e, fin: 0xec7a2c, finR: 0x9a3a16, dors: 0x4a3816 },
  bluegill: { back: 0x3a6278, spine: 0x22394a, flank: 0x6a8e92, rim: 0xf2902e, pat: 0x23394a, fin: 0x4e7a92, finR: 0x1e3446, dors: 0x2c4a60, ear: 0x0c1218 },
  pumpkinseed: { back: 0x7a7a36, spine: 0x4a4a20, flank: 0xa49a48, rim: 0xf4a232, pat: 0xec8a2e, pat2: 0x4aa6c8, fin: 0x8a8a44, finR: 0x4a4a22, dors: 0x5a5a28, ear: 0x0c1218, earSpot: 0xe02a1e },
  whitefish: { back: 0x667a6e, spine: 0x3e4c44, flank: 0xb4c2b8, rim: 0xf2f4ec, pat: 0x4a5a50, fin: 0xa4b0a6, finR: 0x5a665e, dors: 0x7a8a80 },
  pike: { back: 0x4a6c2a, spine: 0x2e461a, flank: 0x7a9a3e, rim: 0xe0dc98, pat: 0xe4e098, fin: 0x5e7e34, finR: 0x2e461a, dors: 0x3e5a22 },
  sturgeon: { back: 0x6c604c, spine: 0x4a4034, flank: 0x948670, rim: 0xd4c098, pat: 0xece0bc, fin: 0x5c5240, finR: 0x342c22, dors: 0x544a3a },
  catfish: { back: 0x5c5c44, spine: 0x3a3a2a, flank: 0x86846a, rim: 0xdcd4b0, pat: 0x1c1c16, fin: 0x4c4c38, finR: 0x26261c, dors: 0x3e3e2e },
  bass: { back: 0x5a7c30, spine: 0x34481c, flank: 0x8eaa4e, rim: 0xeae6b2, pat: 0x24321a, fin: 0x6a8a3a, finR: 0x2c3c1a, dors: 0x3c5422 },
  golden: { back: 0xc88a18, spine: 0x8a5a10, flank: 0xf2c43a, rim: 0xfff2a8, pat: 0x8a5a10, fin: 0xe8b02a, finR: 0x8a5a10, dors: 0xa06a12 },
};
const mixc = (a, b, k) => {
  const r = ((a >> 16) & 255) + ((((b >> 16) & 255) - ((a >> 16) & 255)) * k), g = ((a >> 8) & 255) + ((((b >> 8) & 255) - ((a >> 8) & 255)) * k), bl = (a & 255) + (((b & 255) - (a & 255)) * k);
  return (Math.round(r) << 16) | (Math.round(g) << 8) | Math.round(bl);
};
const hsh = (x, y, z) => { const s = Math.sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453; return s - Math.floor(s); };
/** half-width and half-height (0..1 of the max) along the body, t 0 (tail stalk) .. 1 (snout): pointed at both ends */
function profile(body, t) {
  const S = Math.sin, C = Math.cos, P = Math.PI, pw = Math.pow;
  if (body === 'round') { const a = pw(S(P * (0.04 + 0.92 * t)), 0.55); return [Math.max(0.18, a), Math.max(0.2, a)]; }
  if (body === 'long') { const a = t < 0.12 ? 0.25 + t / 0.12 * 0.6 : t > 0.8 ? 0.85 - (t - 0.8) / 0.2 * 0.55 : 0.85 + 0.15 * S(P * (t - 0.12) / 0.68); return [a, a]; }
  if (body === 'cat') { const a = t < 0.82 ? 0.2 + 0.8 * pw(S((t / 0.82) * P / 2), 0.9) : 1 - (t - 0.82) / 0.18 * 0.3; return [a * (1 - t * 0.2), a]; }
  if (body === 'sturg') { const a = t < 0.55 ? 0.16 + 0.84 * pw(S((t / 0.55) * P / 2), 0.9) : 0.25 + 0.75 * pw(C(((t - 0.55) / 0.45) * P / 2), 0.7); return [a * 0.85, a]; }
  // fusiform: widest at 60%, a narrow tail stalk, a pointed snout
  const a = t < 0.6 ? 0.2 + 0.8 * pw(S((t / 0.6) * P / 2), 0.85) : 0.22 + 0.78 * pw(C(((t - 0.6) / 0.4) * P / 2), 0.7);
  return [a, a];
}
function topFishVoxels(id, S, golden) {
  const v = new VoxelModel();
  const C = golden ? PAL.golden : (PAL[id] || PAL.whitefish);
  const { L, H, W } = S;
  const hhOf = (x) => Math.max(0.6, (H / 2) * profile(S.body, x / (L - 1))[0]);
  const wwOf = (x) => Math.max(0.6, (W / 2) * profile(S.body, x / (L - 1))[1]);
  // the body: back above, a paler belly below
  for (let x = 0; x < L; x++) {
    const hh = hhOf(x), ww = wwOf(x);
    for (let y = -Math.ceil(hh); y <= Math.ceil(hh); y++) for (let z = -Math.ceil(ww); z <= Math.ceil(ww); z++) {
      const ny = y / hh, nz = z / ww;
      if (ny * ny + nz * nz > 1.08) continue;
      v.set(x, y, z, ny > 0.15 ? C.back : ny < -0.4 ? C.rim : C.flank);
    }
  }
  const topY = (x, z) => { for (let y = 9; y >= -9; y--) if (v.has(x, y, z)) return y; return null; };
  const zMax = (x) => { let m = 0; for (let z = 0; z <= 9; z++) if (topY(x, z) != null) m = z; return m; };
  // the top view: rim (the outline), flank, back; the pattern; the dark spine or the lit ridge
  for (let x = 0; x < L; x++) {
    const t = x / (L - 1), zm = zMax(x);
    for (let z = -zm; z <= zm; z++) {
      const y = topY(x, z);
      if (y == null) continue;
      const az = Math.abs(z);
      let col = az >= zm ? C.rim : (az >= zm - 1 && zm > 2) ? C.flank : C.back;
      const inner = az < zm;
      const pat = S.pat;
      if (pat === 'bars' && inner && t > 0.14 && t < 0.86 && ((t - 0.14) / (0.72 / S.n)) % 1 < 0.4) col = S.faint ? mixc(col, C.pat, 0.55) : C.pat;
      else if (pat === 'speck' && inner && t < 0.86 && t > 0.1) { const h = hsh(x, z, 3); if (h < 0.16) col = C.pat; else if (h < 0.24) col = C.pat2; }
      else if (pat === 'beans' && inner && t < 0.86 && t > 0.06 && hsh(x >> 1, z, 5) < 0.22 && az > 0) col = C.pat;
      else if (pat === 'spots' && inner && t < 0.82 && hsh(x, z, 9) < 0.1) col = C.pat;
      else if (pat === 'stripe' && az === zm - 1 && zm > 2 && t > 0.12 && t < 0.9 && hsh(x >> 1, z, 4) > 0.2) col = C.pat;
      else if (pat === 'scutes' && t > 0.1 && t < 0.84 && x % 5 === 0 && az === Math.max(1, zm - 2)) col = C.pat; // [v38 lake] (r2) one lit scute per segment (the checker read as a log)
      if (z === 0 && t > 0.06 && t < 0.9 && col === C.back) col = S.spine ? C.spine : mixc(C.back, 0xffffff, 0.3); // the spine: dark line or lit ridge
      // [v38 lake] (r2) big fish get a head: a darker cap past a pale gill line, so the front end reads at a glance
      if (S.head && inner) { const xg = Math.round((L - 1) * (S.body === 'cat' ? 0.8 : 0.78)); if (x === xg && az > 0) col = C.rim; else if (x > xg && col !== C.rim) col = mixc(col, C.spine, 0.35); }
      v.set(x, y, z, col);
      // the bars and the pale rim wrap down the flanks too (seen past the back as the fish rolls)
      if (az >= zm - 1) for (let yy = y - 1; yy >= y - 3; yy--) if (v.has(x, yy, z)) v.set(x, yy, z, col === C.pat ? C.pat : C.rim);
    }
  }
  // eyes: a dark voxel each side of the head with a glint in front of it
  const xe = Math.round((L - 1) * (S.body === 'long' ? 0.88 : S.body === 'cat' ? 0.9 : S.body === 'round' ? 0.82 : 0.86));
  const zE = Math.max(1, zMax(xe) - 1);
  for (const s of [1, -1]) {
    const y0 = topY(xe, zE * s);
    if (y0 != null) v.set(xe, y0, zE * s, 0x0c1014);
    if (S.head && y0 != null) { const y1 = topY(xe - 1, zE * s); if (y1 != null) v.set(xe - 1, y1, zE * s, 0x0c1014); } // [v38 lake] (r2) a 2-voxel eye
    const yg = topY(xe + 1, zE * s);
    if (yg != null) v.set(xe + 1, yg, zE * s, golden ? 0xfff6d8 : 0xf8f6ea);
    // sunfish ear tabs: a black flap behind the eye on the rim (a red spot on the pumpkinseed's)
    if (S.ear) { const xo = Math.round((L - 1) * 0.66), zo = zMax(xo); for (let k = 0; k < 2; k++) { const yy = topY(xo - k, zo * s); if (yy != null) v.set(xo - k, yy, zo * s, k === 0 && C.earSpot ? C.earSpot : C.ear); } }
  }
  // the dorsal fin: a crest along the spine, its top voxel lit (perch and bass: spiny, dark and light)
  const [d0, d1] = S.dorsal || [0.4, 0.6];
  for (let x = Math.round(d0 * (L - 1)); x <= Math.round(d1 * (L - 1)); x++) {
    const y = topY(x, 0);
    if (y == null) continue;
    const spike = S.spiny && x % 2 === 0;
    v.set(x, y + 1, 0, spike ? C.dors : mixc(C.dors, C.fin, 0.5));
    if (spike) v.set(x, y + 2, 0, mixc(C.fin, 0xffffff, 0.35));
    else if (!S.spiny) v.set(x, y + 2, 0, mixc(C.dors, 0xffffff, 0.4));
  }
  // [v38 lake] the tail: a peduncle in the body's own colours (2 voxels long, 3 wide, 2 high) runs out of the body
  // and the fin hangs off it as one filled, forked fan 2 voxels thick: a translucent fin tone with darker rays, its
  // rim a dark fin colour (the old 1-voxel fan off a pale 1-voxel stalk floated free of the body as a squiggle)
  const T = S.T, half = W / 2;
  for (let x = -2; x <= 1; x++) for (let z = -1; z <= 1; z++) for (let y = 0; y <= 1; y++) {
    if (y === 1 && z !== 0 && x < 0) continue;
    if (x >= 0 && v.has(x, y, z)) continue;
    v.set(x, y, z, y === 1 ? C.back : z === 0 ? C.back : C.flank);
  }
  const finL = mixc(C.fin, 0xffffff, 0.22), finD = mixc(C.fin, C.finR, 0.45);
  for (let d = 1; d <= T; d++) {
    const k = d / T, x = -2 - d;
    const sp = 1.1 + k * half * 1.35;
    // [v38 lake] (r1b) a shallow V (a deep fork left two thin prongs: twigs), light fin with darker rays every third
    // voxel, the dark rim only along the trailing edge
    const notch = S.tail === 'fork' ? (k > 0.62 ? ((k - 0.62) / 0.38) * sp * 0.42 : -1) : (d === T ? sp * 0.3 : -1);
    for (let z = -Math.ceil(sp); z <= Math.ceil(sp); z++) {
      const az = Math.abs(z);
      if (az > sp || az < notch) continue;
      const rim = d === T && az > notch + 0.5;
      const col = rim ? C.finR : az >= Math.floor(sp) && k > 0.3 ? finD : (az % 3 === 1 ? finD : finL);
      v.set(x, 0, z, col);
      if (k < 0.75 && !rim) v.set(x, 1, z, col); // 2 thick toward the root
    }
  }
  // snouts
  if (S.snout === 'duck') for (let k = 0; k < 4; k++) for (let z = -1; z <= 1; z++) { if (k === 3 && z) continue; v.set(L + k, 0, z, z === 0 ? C.back : C.rim); }
  if (S.snout === 'spade') for (let k = 0; k < 6; k++) for (let z = -2; z <= 2; z++) { if (Math.abs(z) > 2 - (k >> 1)) continue; v.set(L + k, 0, z, k > 3 ? C.rim : C.back); }
  // barbels (whiskers): thin lines splayed out from the snout
  if (S.barbels) {
    const xs = L - 1 + (S.snout === 'spade' ? 3 : 0);
    for (const s of [1, -1]) for (let b = 0; b < S.barbels; b++) {
      const a = 0.35 + b * 0.38, len = b === 0 ? 7 : 4 + (b & 1);
      for (let k = 1; k <= len; k++) v.set(xs + Math.round(Math.cos(a) * k * 0.9), b === 0 ? 0 : -1, s * Math.round(1 + Math.sin(a) * k), b === 0 ? (golden ? 0xfff0a0 : 0xe0d4b0) : (golden ? 0xc88a18 : 0x3a342c));
    }
  }
  return v;
}

const GEO = new Map();
function fishGeo(id, golden) {
  const key = id + (golden ? '|g' : '');
  let G = GEO.get(key);
  if (G !== undefined) return G;
  G = null;
  const sp = SPECIES_BY_ID[id];
  if (sp) {
    const vm = topFishVoxels(id, TOP[id] || TOP.whitefish, golden); // [v37 lake] (fix2) the lake's own palettes
    const cx = (vm.minX + vm.maxX + 1) / 2;
    const geo = vm.build({ pivot: [cx, 0.5, 0.5], scale: VOXEL });
    const pos = geo.attributes.position;
    const headX = (vm.maxX + 1 - cx) * VOXEL, tailX = (vm.minX - cx) * VOXEL, len = headX - tailX;
    const bend = new Float32Array(pos.count);
    for (let i = 0; i < pos.count; i++) { const k = Math.min(1, Math.max(0, (headX - pos.getX(i)) / len - 0.3) / 0.7); bend[i] = k * k; }
    geo.setAttribute('bend', new THREE.BufferAttribute(bend, 1));
    G = { geo, len };
  }
  GEO.set(key, G);
  return G;
}
/** [v37 lake] the lake camera (LakeView sets it each frame): every fish rolls its back toward it by k */
export const FISH_CAM = { yaw: 0, pitch: 0.77, k: 0.78 };

// the lake's own fish material: Lambert + voxel colours, the swim wiggle copied from fishMaterial
// (fishModels.js), then LAKE_WATER (depth bands, caustics on the backs)
let MAT = null;
function lakeFishMaterial(UW) {
  if (MAT) return MAT;
  const m = new THREE.MeshLambertMaterial({ vertexColors: true });
  m.defines = { LAKE: 1, LW_FISH: 1 }; // [v37 lake] (fix2) LW_FISH: the species colours survive the band hue
  m.onBeforeCompile = (shader) => {
    lakeUniforms(shader.uniforms, UW);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>
attribute float bend;
attribute float iPhase;
attribute float iAmp;
varying vec3 vLkPos;
varying vec3 vLkNor;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
transformed.z += sin(iPhase - position.x * 4.0) * iAmp * bend; // [v37 lake] one calm S along the body
{
  mat4 lkM = modelMatrix;
  #ifdef USE_INSTANCING
  lkM = modelMatrix * instanceMatrix;
  #endif
  vLkPos = (lkM * vec4(transformed, 1.0)).xyz;
  vLkNor = normalize(mat3(lkM) * objectNormal);
}`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
uniform float uTime;
uniform float uSurf;
${LAKE_UNIFORM_DECL}
${LAKE_FUNCS}
varying vec3 vLkPos;
varying vec3 vLkNor;`)
      .replace('#include <opaque_fragment>', `
#ifdef LAKE
outgoingLight = lakeWater(outgoingLight, vLkPos, normalize(vLkNor));
#endif
#include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => 'lakefishL2';
  MAT = m;
  return m;
}

const _q = new THREE.Quaternion(), _e = new THREE.Euler(0, 0, 0, 'YZX'), _p = new THREE.Vector3(), _s = new THREE.Vector3(), _m = new THREE.Matrix4();
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));

export class VoxFishPack {
  constructor(parent, id, n, { len = 0.6, golden = false, UW } = {}) {
    const G = fishGeo(id, golden);
    this.ok = !!G && !!UW;
    this.n = n;
    this.id = id;
    if (!this.ok) return;
    this.k = len / G.len; // the instance scale
    this.len = len;
    const geo = new THREE.BufferGeometry();
    for (const a in G.geo.attributes) geo.setAttribute(a, G.geo.attributes[a]);
    if (G.geo.index) geo.setIndex(G.geo.index);
    this.iPhase = new THREE.InstancedBufferAttribute(new Float32Array(n), 1);
    this.iAmp = new THREE.InstancedBufferAttribute(new Float32Array(n), 1);
    geo.setAttribute('iPhase', this.iPhase);
    geo.setAttribute('iAmp', this.iAmp);
    this.geo = geo;
    this.mesh = new THREE.InstancedMesh(geo, lakeFishMaterial(UW), n);
    this.mesh.frustumCulled = false;
    parent.add(this.mesh);
    this.prevH = new Float32Array(n).fill(NaN);
    this.roll = new Float32Array(n);
    this.heads = new Float32Array(n);
    this.dt = 1 / 30;
  }
  set(i, x, y, z, heading, pitch = 0, phase = 0, amp = 0.035) {
    if (!this.ok) return;
    // bank into the turn: roll = turn rate x 0.6 (max 0.5 rad), eased
    const ph = this.prevH[i];
    const rate = Number.isNaN(ph) ? 0 : wrap(heading - ph) / Math.max(1e-3, this.dt);
    this.prevH[i] = heading;
    const want = Math.max(-0.5, Math.min(0.5, rate * 0.6));
    this.roll[i] += (want - this.roll[i]) * Math.min(1, this.dt * 6);
    this.heads[i] = heading;
    // [v37 lake] and roll the back toward the camera, so from up here you see backs, not side profiles
    const C = FISH_CAM, cp = Math.cos(C.pitch);
    const rc = Math.atan2(cp * Math.cos(heading + C.yaw), Math.sin(C.pitch)) * C.k;
    _e.set(this.roll[i] + rc, -heading, pitch || 0, 'YZX');
    _q.setFromEuler(_e);
    _m.compose(_p.set(x, y, z), _q, _s.setScalar(this.k));
    this.mesh.setMatrixAt(i, _m);
    this.iPhase.array[i] = phase;
    this.iAmp.array[i] = amp * 3; // the body is small on screen: a bigger sweep reads as swimming
  }
  flush() { if (!this.ok) return; this.mesh.instanceMatrix.needsUpdate = true; this.iPhase.needsUpdate = true; this.iAmp.needsUpdate = true; }
  dispose() { this.mesh?.removeFromParent(); this.geo?.dispose?.(); this.mesh?.dispose?.(); }
}
