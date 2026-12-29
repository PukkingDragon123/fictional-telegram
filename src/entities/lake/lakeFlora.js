// [v37 lake] The plants of the iso lake view (game/dive/LakeView.js), replacing the voxel "pine tree"
// kelp and the agave-like voxel eelgrass:
//   (a) tape-grass clumps (Vallisneria): 5-9 flat twisted ribbons per clump, painted texel by texel
//       (an 8x64 atlas, 3 variants), all leaning down the one current (LW.uCur) with a travelling wave
//       and a surge that rolls across every ~9 s; leaves that reach the surface lie flat under it and
//       trail downstream; they part around the cursor (UW.uPush)
//   (b) tall pondweed rosettes along the back ridge: a crossed-ribbon stem with painted leaf cards
//       spiralling at the golden angle, bronze at the top, the top two lying flat on the surface
//   (c) algae fuzz: short one-texel strands on stone and log tops, beards under the logs and the barge
//   + coontail: the old voxel bush one ramp step darker, half as many, in irregular clusters
// Every texel is 0.05 world units; everything gets LAKE_WATER (depth bands + caustics).
//
//   const F = buildLakeFlora({ bedH, obstacles, logs, barge, UW, SURF, X0, X1, Z0, Z1, DEEP_X, uwMat, inst });
//   F.group, F.update(dt, t), F.dispose()
import * as THREE from 'three';
import { LAKE_FRAG_HEAD, glc, LW } from './lakeWater.js';
import { pixTex } from '../critterKit.js';

const { sin, cos, floor, max, min, abs, hypot, PI, sqrt } = Math;
const TAU = PI * 2;
function rnd(seed) { let s = seed >>> 0 || 1; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }
const hex = (h) => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];

// ------------------------------------------------------------------ shared vertex bend (ribbons + pondweed)
// world-space: the current lean (s^2, stronger in the surge), a travelling wave across it, the cursor
// parting, and anything that would poke out of the water lies flat just under it, trailing downstream
const BEND_GLSL = /* glsl */ `
uniform float uTime;
uniform float uSurf;
uniform vec2 uCur;
uniform vec4 uPush;
vec3 lwBend(vec3 wp, vec3 base, float s, float len, float ph, float stiff, out float isFlat) {
  vec2 cd = normalize(uCur);
  vec2 cr = vec2(-cd.y, cd.x);
  float surge = pow(0.5 + 0.5 * sin(uTime * 0.7 - base.x * 0.25), 3.0);
  float lean = s * s * len * (0.28 + 0.32 * surge) * stiff;
  float wave = sin(uTime * 1.6 - s * 5.5 + ph) * s * 0.18 * stiff;
  wp.xz += cd * lean + cr * wave;
  wp.y -= lean * 0.35;
  // [v38 lake] (r3) turned so the current runs toward or away from the camera, a blade leaning with it foreshortens into
  // a stub: then it also leans across the screen, so it still reads as a long flowing blade from any turn
  {
    vec3 Vc = vec3(viewMatrix[0][2], viewMatrix[1][2], viewMatrix[2][2]);
    vec2 vh = normalize(Vc.xz + vec2(1e-4, 0.0));
    float fore = clamp((abs(dot(cd, vh)) - 0.4) / 0.6, 0.0, 1.0);
    vec2 side = vec2(-vh.y, vh.x);
    float sg = dot(side, cd) + dot(side, cr) * 0.3;
    if (sg < 0.0) side = -side;
    wp.xz += side * lean * 0.9 * fore;
  }
  // [v37 lake] (fixer) the hand parts the meadow: a wider, stronger bow (eased), whatever the blade's height
  // [v38 lake] the whole blade bows by one direction and one strength, taken from its root (per-vertex directions
  // flipped across the cursor and crumpled the blade into kinks); the bow grows smoothly up the blade
  vec3 dd = base - uPush.xyz;
  float near = clamp(1.0 - length(dd.xz) / uPush.w, 0.0, 1.0) * step(abs(dd.y), 7.0);
  near = near * (2.0 - near);
  wp.xz += normalize(dd.xz + vec2(1e-4, 0.0)) * near * s * (0.35 + 0.65 * s) * 1.25;
  float top = uSurf - 0.05;
  isFlat = 0.0;
  if (wp.y > top) {
    // [v37 lake] (fixer) a leaf lying under the surface trails off at its own angle and meanders, never a ruler
    float over = wp.y - top; wp.y = top;
    float a = (fract(ph * 0.1591) - 0.5) * 1.0;
    vec2 d2 = vec2(cd.x * cos(a) - cd.y * sin(a), cd.x * sin(a) + cd.y * cos(a));
    wp.xz += d2 * over + vec2(-d2.y, d2.x) * sin(over * 2.4 + ph + uTime * 0.7) * 0.26 * min(1.0, over * 1.6);
    isFlat = 1.0;
  }
  return wp;
}
`;

// ------------------------------------------------------------------ (a) tape grass
const RIB_W = 8, RIB_H = 64, RIB_V = 3, RIB_BODY = 56; // the atlas: 3 variants of 8 x 64 texels
function ribbonAtlas() {
  const c = document.createElement('canvas');
  c.width = RIB_W * RIB_V; c.height = RIB_H;
  const x = c.getContext('2d');
  const R = rnd(77);
  const VAR = [
    { dk: '#1f3d2a', b0: '#2f5e34', b1: '#4a8a3e', lit: '#a6d466', fleck: '#6eaa4c' },
    { dk: '#223e22', b0: '#38642e', b1: '#5a9440', lit: '#b6dc6c', fleck: '#7ab452' },
    { dk: '#1c3826', b0: '#2a5636', b1: '#3f7c40', lit: '#94c862', fleck: '#5e9c4c' },
  ];
  const tone = (h, k) => { const [r, g, b] = hex(h); return `rgb(${min(255, round(r * k))},${min(255, round(g * k))},${min(255, round(b * k))})`; };
  const round = Math.round;
  // [v37 lake] (fix2) painted FLAT: one body tone right across the blade, a 1-texel lighter midrib, a darker edge on
  // one side only (a lit edge on one side and a dark one on the other, with two body tones between, shaded the
  // blade like a round tube); cross-veins, flecks; the tip tapers to a point off-centre and frays (a notch or two),
  // yellowing to brown
  VAR.forEach((V, vi) => {
    const ox = vi * RIB_W;
    const TIP0 = RIB_BODY - 4; // the taper starts a little before the yellowed tip rows
    for (let j = 0; j < RIB_H; j++) {
      const tip = j >= RIB_BODY;
      const tk = j >= TIP0 ? (j - TIP0) / (RIB_H - TIP0) : 0; // 0..1 over the taper
      // the taper: the dark-edge side goes first, so the point sits off-centre like a real blade
      const cutR = floor(tk * 5.2), cutL = floor(tk * 2.6);
      const fray = tk > 0.3 && ((j * 7 + vi * 3) % 5 === 0);
      for (let i = 0; i < RIB_W; i++) {
        if (i < cutL || i > RIB_W - 1 - cutR) continue;
        if (fray && (i === cutL || i === RIB_W - 1 - cutR)) continue;
        const vein = !tip && j % 7 === 0;
        let col = V.b0;
        if (i === RIB_W - 1 - cutR) col = V.dk; // the dark edge (one side)
        else if (i === 3) col = tone(V.b1, 1.18); // the midrib, a tone lighter
        else if (vein) col = tone(V.b0, 0.86);
        if (!tip && i !== 3 && i !== RIB_W - 1 - cutR && R() < 0.07) col = V.fleck;
        if (tip) {
          // the tip yellows and browns
          const k = (j - RIB_BODY) / (RIB_H - RIB_BODY) + (R() - 0.5) * 0.3;
          if (i === RIB_W - 1 - cutR) col = '#7a6a38';
          else if (k > 0.55) col = i === 3 ? '#e8d47c' : '#a88c48';
          else if (k > 0.15) col = i === 3 ? '#f0dc84' : '#c8b45e';
        }
        x.fillStyle = col;
        x.fillRect(ox + i, j, 1, 1);
      }
    }
  });
  return c;
}

const RIB_VERT = /* glsl */ `
attribute float aS;
attribute float aLen;
attribute float aRib;
attribute float aSide;
attribute float aHW;
attribute float aTw;
${BEND_GLSL}
varying vec2 vUv;
varying vec3 vWp;
varying vec3 vN;
varying float vRib;
varying float vLen;
varying float vFlat;
varying float vBack;
varying float vTurn;
void main() {
  // [v37 lake] (fixer) the blade turns its face to the camera round its own bent axis (a twist of +-43 deg on
  // top, so the light still flips along it): from any of the eight turns it reads as a ribbon, never a stick
  mat4 M = modelMatrix * instanceMatrix;
  vec3 base = (M * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
  float sy = length(instanceMatrix[1].xyz);
  float len = aLen * sy;
  float fl, fl2;
  float ph = aRib * 6.2831 + base.x * 0.7 + base.z * 1.3;
  vec3 rp = (M * vec4(position, 1.0)).xyz;
  vec3 c = lwBend(rp, base, aS, len, ph, 1.0, fl);
  float ds = 0.04;
  vec3 q = lwBend(rp + vec3(0.0, ds * len, 0.0), base, min(1.0, aS + ds), len, ph, 1.0, fl2);
  vec3 T = normalize(q - c + vec3(0.0, 1e-4, 0.0));
  vec3 V = normalize(vec3(viewMatrix[0][2], viewMatrix[1][2], viewMatrix[2][2])); // toward the camera
  // [v37 lake] (fix2) a stable width: where the blade points at the camera (after a turn the current runs toward
  // it) cross(T, V) collapses and flipped from segment to segment, which knotted the blades into cactus stubs;
  // there the width eases to the across-current direction, always on the same side
  vec2 cdr = normalize(uCur);
  vec3 Wf = normalize(vec3(-cdr.y, 0.0, cdr.x));
  vec3 cxv = cross(T, V);
  float cl = length(cxv);
  vec3 Wd = cl > 1e-4 ? cxv / cl : Wf;
  if (dot(Wd, Wf) < 0.0) Wd = -Wd;
  Wd = normalize(mix(Wf - V * dot(Wf, V), Wd, smoothstep(0.2, 0.55, cl)) + vec3(1e-5));
  vec3 Nf = normalize(cross(Wd, T));
  float tw = sin(aTw) * 0.75;
  vec3 W2 = Wd * cos(tw) + Nf * sin(tw);
  vec3 N = normalize(cross(W2, T));
  float hw = aHW;
  if (fl > 0.5) {
    // lying flat under the surface: face up, a little wider (its width is foreshortened from up here)
    W2 = normalize(vec3(-T.z, 0.0, T.x) + vec3(1e-4, 0.0, 0.0));
    N = vec3(0.0, 1.0, 0.0);
    hw *= 1.45;
  }
  if (dot(N, V) < 0.0) N = -N;
  vec3 wp = c + W2 * aSide * hw;
  vWp = wp;
  vN = N;
  vFlat = fl;
  vBack = step(0.0, -cos(aTw)); // half the twist shows the leaf's back (a tone lighter: the sun through it)
  vTurn = cos(aTw); // [v37 lake] (fix2) ~0 where the blade turns over
  vUv = uv;
  vRib = aRib;
  vLen = len;
  gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0);
}`;
const RIB_FRAG = /* glsl */ `
${LAKE_FRAG_HEAD}
uniform sampler2D uMap;
varying vec2 vUv;
varying vec3 vWp;
varying vec3 vN;
varying float vRib;
varying float vLen;
varying float vFlat;
varying float vBack;
varying float vTurn;
void main() {
  float var = floor(vRib * 3.0);
  float col = clamp(floor(vUv.x * 8.0), 0.0, 7.0);
  float row;
  float sl = vUv.y * vLen; // world units along the leaf
  // [v37 lake] (fix2) the taper and the yellowed tip take the last 16% (the old 10% capped the blade round)
  if (vUv.y < 0.84) row = mod(floor(sl / 0.025), ${RIB_BODY - 4}.0); // [v37 lake] (fixer) one texel = one pixel along the blade too
  else row = ${RIB_BODY - 4}.0 + min(11.0, floor((vUv.y - 0.84) / 0.16 * 12.0));
  vec4 t = texture2D(uMap, vec2((var * 8.0 + col + 0.5) / 24.0, 1.0 - (row + 0.5) / 64.0));
  if (t.a < 0.5) discard;
  vec3 N = vN;
  if (vFlat > 0.5) N = vec3(0.0, 1.0, 0.0);
  // thin leaves under water: lit through from either side, never black
  float nl = max(abs(dot(N, LW_SUN)), 0.3);
  nl = floor(nl * 3.0 + 0.5) / 3.0; // [v37 lake] (fix2) whole steps along the blade, no dither across it
  vec3 Nh = vec3(N.x, abs(N.y), N.z);
  vec3 c = t.rgb * lwIrr(Nh, nl) * 1.15;
  if (vBack > 0.5 && vFlat < 0.5) c *= 1.2; // the sun through the leaf: the back a tone lighter
  if (vFlat < 0.5 && abs(vTurn) < 0.09 && vUv.y > 0.08 && vUv.y < 0.84) c = c * 1.32 + ${glc('#2a3a10')}; // [v37 lake] (fix2) the half-twist: a bright band where the blade turns over
  if (vFlat > 0.5 && col < 0.5) c = mix(c, ${glc('#d8f0a0')} * lwIrr(vec3(0.0, 1.0, 0.0), 1.0), 0.55); // a floating leaf's lit top edge
  c = lakeWater(c, vWp, N);
  gl_FragColor = vec4(c, 1.0);
  #include <colorspace_fragment>
}`;

/** one clump variant: 5-9 ribbons, unit height (the instance's y scale is the tallest leaf's length).
 * [v37 lake] (fixer) stored as the blade's centre line + a side (+-1) and half width: the shader turns the
 * width to face the camera */
function clumpGeometry(seed) {
  const R = rnd(seed * 97 + 13);
  const n = 5 + floor(R() * 5);
  const pos = [], uv = [], aS = [], aLen = [], aRib = [], aSide = [], aHW = [], aTw = [], idx = [];
  const tallest = floor(R() * n);
  for (let r = 0; r < n; r++) {
    const lr = r === tallest ? 1 : 0.32 + R() * 0.62;
    const segs = max(6, Math.round(36 * lr));
    const w = 0.12 + R() * 0.04;
    const ba = R() * TAU, br = R() * 0.13;
    const bx = cos(ba) * br, bz = sin(ba) * br;
    const splay = (5 + R() * 10) * PI / 180, az = R() * TAU;
    const ax = sin(splay) * cos(az) * 0.22, az2 = sin(splay) * sin(az) * 0.22, ay = cos(splay);
    const twist = (1.5 + R() * 1.5) * (R() < 0.5 ? -1 : 1), tw0 = R() * TAU;
    const rib = R();
    const b0 = pos.length / 3;
    for (let k = 0; k <= segs; k++) {
      const s = k / segs;
      const cx = bx + ax * s * lr, cy = ay * s * lr, cz = bz + az2 * s * lr;
      const hw = w * 0.5 * (s > 0.8 ? 1 - ((s - 0.8) / 0.2) * 0.55 : 1); // [v37 lake] (fix2) a long taper (the atlas cuts the point)
      for (const side of [-1, 1]) { pos.push(cx, cy, cz); aSide.push(side); aHW.push(hw); aTw.push(tw0 + twist * s); }
      uv.push(0, s, 1, s);
      aS.push(s, s); aLen.push(lr, lr); aRib.push(rib, rib);
      if (k < segs) { const a0 = b0 + k * 2; idx.push(a0, a0 + 1, a0 + 2, a0 + 1, a0 + 3, a0 + 2); }
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setAttribute('aS', new THREE.Float32BufferAttribute(aS, 1));
  g.setAttribute('aLen', new THREE.Float32BufferAttribute(aLen, 1));
  g.setAttribute('aRib', new THREE.Float32BufferAttribute(aRib, 1));
  g.setAttribute('aSide', new THREE.Float32BufferAttribute(aSide, 1));
  g.setAttribute('aHW', new THREE.Float32BufferAttribute(aHW, 1));
  g.setAttribute('aTw', new THREE.Float32BufferAttribute(aTw, 1));
  g.setIndex(idx);
  return g;
}

/** dart-throwing placement: n points in a box, at least `gap` apart and clear of the obstacles */
function scatter(R, n, box, gap, ok, tries = 40) {
  const out = [];
  for (let i = 0; i < n * tries && out.length < n; i++) {
    const x = box.x0 + R() * (box.x1 - box.x0), z = box.z0 + R() * (box.z1 - box.z0);
    if (!ok(x, z)) continue;
    let fine = true;
    for (const p of out) if (hypot(p.x - x, p.z - z) < gap) { fine = false; break; }
    if (fine) out.push({ x, z });
  }
  return out;
}

// ------------------------------------------------------------------ (b) pondweed rosettes
const LEAF_W = 9, LEAF_H = 18; // [v38 lake] a 1-texel margin round the 7 x 16 leaf (the floating leaf's meniscus)
function leafAtlas() {
  // two leaves: green and the floating top leaf, 7 x 16 texels each: outline, midrib, two vein pairs, three tones
  // [v38 lake] the top leaf is a calm olive-bronze (#8a7a3a / #a8823a), not orange: it was the loudest colour in the
  // scene and read as autumn leaves; it lies flat on the surface with a pale 1-texel meniscus ring round it
  const c = document.createElement('canvas');
  c.width = LEAF_W * 2; c.height = LEAF_H;
  const x = c.getContext('2d');
  const G = ['#2a4a22', '#3e6a2a', '#5e8c34', '#8ab44a', '#b4d06a'];
  const B = ['#2a3818', '#4e6a2a', '#7a8238', '#94903e', '#b4b462']; // [v38 lake] (r3) olive-bronze with a green midrib (brown read as dead autumn leaves)
  // half-widths down the leaf (from the stem end to the tip): a lanceolate blade
  const HW = [0.6, 1.2, 1.8, 2.3, 2.7, 3.0, 3.1, 3.1, 3.0, 2.8, 2.5, 2.1, 1.7, 1.2, 0.8, 0.4];
  [G, B].forEach((P, li) => {
    const ox = li * LEAF_W;
    for (let jj = 0; jj < LEAF_H; jj++) {
      const j = jj - 1;
      const hw = j >= 0 && j < 16 ? HW[j] : -1;
      for (let ii = 0; ii < LEAF_W; ii++) {
        const dx = ii - 4;
        if (abs(dx) > hw + 0.25) {
          // the meniscus: the water's skin pulled up round the floating leaf (a pale ring, broken here and there)
          if (li === 1) {
            const near = [-1, 0, 1].some((o) => { const jn = j + o; const h2 = jn >= 0 && jn < 16 ? HW[jn] : -1; return h2 >= 0 && abs(dx) <= h2 + 1.25; });
            if (near && dx < 0 && ((ii * 7 + jj * 3) % 3) !== 0) { x.fillStyle = '#2e4a2a'; x.fillRect(ox + ii, jj, 1, 1); } // [v39 lake] a dark skin-shadow on the down-sun side only (the pale ring read as a halo)
          }
          continue;
        }
        let col;
        const edge = abs(dx) > hw - 0.9;
        if (edge) col = P[0];
        else if (dx === 0) col = P[1]; // midrib
        else {
          // two vein pairs, angled toward the tip
          const vein = (j === 5 + abs(dx)) || (j === 10 + abs(dx));
          col = vein ? P[1] : dx < 0 ? P[3] : P[2]; // lit on the left half
          if (dx < 0 && abs(dx) === 1 && (j & 3) === 1) col = P[4];
        }
        x.fillStyle = col;
        x.fillRect(ox + ii, jj, 1, 1);
      }
    }
  });
  return c;
}
const WEED_VERT = /* glsl */ `
attribute float aS;
attribute float aLen;
attribute float aPh;
attribute vec3 aBase;
attribute float aLeaf;
${BEND_GLSL}
varying vec2 vUv;
varying vec3 vWp;
varying vec3 vN;
varying float vLeaf;
varying float vFlat;
void main() {
  // stem points bend at their own height; a leaf card follows its attachment point rigidly
  vec3 rest = (modelMatrix * vec4(position, 1.0)).xyz;
  float fl;
  vec3 anchor = aBase + vec3(0.0, aS * aLen, 0.0);
  vec3 moved = lwBend(anchor, aBase, aS, aLen, aPh, 0.7, fl);
  vec3 wp = rest + (moved - anchor);
  float fl2 = 0.0;
  float top = uSurf - 0.04;
  if (wp.y > top) { wp.y = top; fl2 = 1.0; }
  vWp = wp;
  vN = normalize(mat3(modelMatrix) * normal);
  vFlat = max(fl, fl2) * step(0.5, aLeaf);
  vUv = uv;
  vLeaf = aLeaf;
  gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0);
}`;
const WEED_FRAG = /* glsl */ `
${LAKE_FRAG_HEAD}
uniform sampler2D uLeaf;
varying vec2 vUv;
varying vec3 vWp;
varying vec3 vN;
varying float vLeaf;
varying float vFlat;
void main() {
  vec3 base;
  vec3 N = gl_FrontFacing ? vN : -vN;
  if (vLeaf < 0.5) {
    // the stem: a 1-texel olive strip, darker on one side
    base = vUv.x < 0.5 ? ${glc('#3e6a2a')} : ${glc('#2a4a22')};
    if (mod(floor(vUv.y * 40.0), 9.0) < 0.5) base = ${glc('#5e8c34')}; // a node
  } else {
    float lv = vLeaf > 1.5 ? 1.0 : 0.0; // 1 = bronze
    vec2 tc = vec2((lv * ${LEAF_W}.0 + clamp(floor(vUv.x * ${LEAF_W}.0), 0.0, ${LEAF_W - 1}.0) + 0.5) / ${LEAF_W * 2}.0, 1.0 - (clamp(floor(vUv.y * ${LEAF_H}.0), 0.0, ${LEAF_H - 1}.0) + 0.5) / ${LEAF_H}.0);
    vec4 t = texture2D(uLeaf, tc);
    if (t.a < 0.5) discard;
    base = t.rgb;
  }
  if (vFlat > 0.5) N = vec3(0.0, 1.0, 0.0);
  float nl = max(abs(dot(N, LW_SUN)), 0.3); // [v37 lake] thin leaves: lit through, never black
  nl = floor(nl * 3.0 + lwBay(gl_FragCoord.xy) * 0.8) / 3.0;
  vec3 c = base * lwIrr(vec3(N.x, abs(N.y), N.z), nl) * 1.1;
  if (!gl_FrontFacing) c *= 1.15;
  c = lakeWater(c, vWp, N);
  gl_FragColor = vec4(c, 1.0);
  #include <colorspace_fragment>
}`;

function pondweedGeometry(plants, R, SURF) {
  const pos = [], nor = [], uv = [], aS = [], aLen = [], aPh = [], aBase = [], aLeaf = [], idx = [];
  const push = (p, n, u, s, len, ph, b, leaf) => { pos.push(...p); nor.push(...n); uv.push(...u); aS.push(s); aLen.push(len); aPh.push(ph); aBase.push(b.x, b.y, b.z); aLeaf.push(leaf); };
  const quad = (a, b, c, d) => { idx.push(a, b, c, a, c, d); };
  for (const P of plants) {
    const b = { x: P.x, y: P.y, z: P.z };
    const H = P.h, ph = R() * TAU;
    // the stem: two crossed ribbons 0.05 wide, one vertex pair every 0.2 units
    const segs = max(8, Math.round(H / 0.2));
    for (const ang of [0, PI / 2]) {
      const wx = cos(ang) * 0.025, wz = sin(ang) * 0.025;
      const v0 = pos.length / 3;
      for (let k = 0; k <= segs; k++) {
        const s = k / segs, y = b.y + s * H;
        push([b.x - wx, y, b.z - wz], [-wz, 0, wx], [0, s], s, H, ph, b, 0);
        push([b.x + wx, y, b.z + wz], [-wz, 0, wx], [1, s], s, H, ph, b, 0);
        if (k < segs) { const a = v0 + k * 2; quad(a, a + 1, a + 3, a + 2); }
      }
    }
    // leaf cards at the golden angle, climbing the stem; the top ones bronze, the top two flat on the surface
    const nL = 10 + floor(R() * 7);
    let a = R() * TAU;
    for (let i = 0; i < nL; i++) {
      a += 137.5 * PI / 180;
      const s = 0.16 + (i / (nL - 1)) * 0.84;
      const top = i >= nL - 2, bronze = top; // [v38 lake] only the floating top leaves are bronze
      const L = LEAF_H * 0.05 * (top ? 1.15 : 0.8 + R() * 0.3), W = LEAF_W * 0.05;
      const tilt = top ? 0.02 : 0.35 + R() * 0.35; // radians up from horizontal
      const dx = cos(a), dz = sin(a);
      const ay = b.y + s * H;
      // the card: from the stem outward along (dx, dz), rising by the tilt
      const ox = dx * cos(tilt), oy = sin(tilt), oz = dz * cos(tilt);
      const px = -dz * W * 0.5, pz = dx * W * 0.5; // half width, across
      const nx = -ox * oy, ny = cos(tilt), nz = -oz * oy;
      const v0 = pos.length / 3;
      const leaf = bronze ? 2 : 1;
      const yb = top ? SURF - 0.04 : ay;
      push([b.x + px, yb, b.z + pz], [nx, ny, nz], [0, 0], s, H, ph, b, leaf);
      push([b.x - px, yb, b.z - pz], [nx, ny, nz], [1, 0], s, H, ph, b, leaf);
      push([b.x - px + ox * L, yb + oy * L, b.z - pz + oz * L], [nx, ny, nz], [1, 1], s, H, ph, b, leaf);
      push([b.x + px + ox * L, yb + oy * L, b.z + pz + oz * L], [nx, ny, nz], [0, 1], s, H, ph, b, leaf);
      quad(v0, v0 + 1, v0 + 2, v0 + 3);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setAttribute('aS', new THREE.Float32BufferAttribute(aS, 1));
  g.setAttribute('aLen', new THREE.Float32BufferAttribute(aLen, 1));
  g.setAttribute('aPh', new THREE.Float32BufferAttribute(aPh, 1));
  g.setAttribute('aBase', new THREE.Float32BufferAttribute(aBase, 3));
  g.setAttribute('aLeaf', new THREE.Float32BufferAttribute(aLeaf, 1));
  g.setIndex(idx);
  return g;
}

// ------------------------------------------------------------------ (c) algae fuzz
const FUZZ_VERT = /* glsl */ `
attribute float aS;
attribute float aTone;
attribute float aPh;
uniform float uTime;
uniform vec2 uCur;
varying vec3 vWp;
varying float vTone;
void main() {
  vec3 wp = (modelMatrix * vec4(position, 1.0)).xyz;
  vec2 cd = normalize(uCur);
  wp.xz += cd * aS * (0.05 + 0.03 * sin(uTime * 1.3 + aPh));
  vWp = wp;
  vTone = aTone;
  gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0);
}`;
const FUZZ_FRAG = /* glsl */ `
${LAKE_FRAG_HEAD}
varying vec3 vWp;
varying float vTone;
void main() {
  vec3 c = vTone < 0.25 ? ${glc('#24462a')} : vTone < 0.5 ? ${glc('#4a7a34')} : vTone < 0.75 ? ${glc('#86b04e')} : ${glc('#c4e07a')};
  c *= lwIrr(vec3(0.0, 1.0, 0.0), 0.8);
  c = lakeWater(c, vWp, vec3(0.0, 0.0, 1.0));
  gl_FragColor = vec4(c, 1.0);
  #include <colorspace_fragment>
}`;

// ------------------------------------------------------------------ [v37 lake] (fixer) stems: reeds and lily stalks
// Thin painted cards turned to the camera round their own axis (no stair-stepped voxel posts): reeds are stiff
// green stems with nodes and a lit side, cut off where they leave the water (their brown heads are above the
// surface, out of sight from down here) with a bright 1-texel ring at the waterline; lily stalks are supple
// olive-red stems curving up to their pads.
const STEM_VERT = /* glsl */ `
attribute float aS;
attribute float aLen;
attribute float aSide;
attribute float aHW;
attribute float aKind;
attribute float aPh;
attribute vec2 aBend;
uniform float uTime;
uniform vec2 uCur;
varying vec3 vWp;
varying vec3 vN;
varying vec2 vUv;
varying float vKind;
vec3 stemAt(vec3 p, float s) {
  vec2 cd = normalize(uCur);
  float k = aKind > 0.5 ? 0.22 : 0.07;
  p.xz += cd * k * s * s * (0.7 + 0.3 * sin(uTime * 0.8 + aPh));
  p.xz += vec2(-cd.y, cd.x) * sin(uTime * 1.2 + aPh + s * 2.5) * 0.035 * s;
  p.xz += aBend * sin(s * 3.14159);
  if (aKind > 0.5) p.xz += vec2(-cd.y, cd.x) * 0.16 * sin(s * 5.5 + aPh) * s + cd * 0.1 * sin(s * 4.0 + aPh * 1.7); // [v38 lake] (r3) a lily stalk wanders in an S (straight ones read as strings)
  return p;
}
void main() {
  vec3 c = stemAt(position, aS);
  vec3 q = stemAt(position + vec3(0.0, 0.05 * aLen, 0.0), min(1.0, aS + 0.05));
  vec3 T = normalize(q - c + vec3(0.0, 1e-4, 0.0));
  vec3 V = normalize(vec3(viewMatrix[0][2], viewMatrix[1][2], viewMatrix[2][2]));
  vec3 W = cross(T, V);
  W = length(W) > 1e-3 ? normalize(W) : vec3(1.0, 0.0, 0.0);
  vec3 wp = c + W * aSide * aHW;
  vWp = wp;
  vN = normalize(cross(W, T));
  vUv = vec2(aSide * 0.5 + 0.5, aS * aLen);
  vKind = aKind;
  gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0);
}`;
const STEM_FRAG = /* glsl */ `
#define LW_NOCAUS 1
${LAKE_FRAG_HEAD}
varying vec3 vWp;
varying vec3 vN;
varying vec2 vUv;
varying float vKind;
void main() {
  if (vWp.y > uSurf) discard;
  float u = vUv.x;
  vec3 c;
  if (vKind < 0.5) {
    c = u < 0.34 ? ${glc('#a2c45a')} : u < 0.67 ? ${glc('#5e8a34')} : ${glc('#34502a')};
    if (mod(floor(vUv.y / 0.025), 26.0) < 1.0) c = ${glc('#2e4422')}; // a node
    else if (mod(floor(vUv.y / 0.025), 26.0) < 2.0 && u < 0.67) c = ${glc('#c8dc7a')};
    if (uSurf - vWp.y < 0.05) c = ${glc('#e8fff4')}; // the waterline
  } else {
    // [v38 lake] (r3) green-olive with a 1-texel lit side, and it dissolves into the water toward the bed (a hard dark
    // line hundreds of pixels long read as a pole)
    c = u < 0.3 ? ${glc('#b4c068')} : u < 0.7 ? ${glc('#74883e')} : ${glc('#4e6030')};
    if (lwBay(gl_FragCoord.xy) * 0.9 > (vUv.y - 0.15) / 1.1) discard;
  }
  vec3 N = normalize(vN);
  float nl = max(abs(dot(N, LW_SUN)), 0.35);
  c *= lwIrr(vec3(N.x, abs(N.y), N.z), floor(nl * 3.0 + 0.5) / 3.0) * 1.15;
  c = lakeWater(c, vWp, N);
  gl_FragColor = vec4(c, 1.0);
  #include <colorspace_fragment>
}`;
function stemGeometry(list) {
  const pos = [], aS = [], aLen = [], aSide = [], aHW = [], aKind = [], aPh = [], aBend = [], idx = [];
  for (const st of list) {
    const len = st.top - st.y, segs = max(4, Math.round(len / 0.15));
    const b0 = pos.length / 3;
    for (let k = 0; k <= segs; k++) {
      const s = k / segs;
      for (const side of [-1, 1]) { pos.push(st.x, st.y + s * len, st.z); aS.push(s); aLen.push(len); aSide.push(side); aHW.push(st.hw * (st.kind ? 1 : 1 - s * 0.25)); aKind.push(st.kind); aPh.push(st.ph); aBend.push(st.bx || 0, st.bz || 0); }
      if (k < segs) { const a = b0 + k * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('aS', new THREE.Float32BufferAttribute(aS, 1));
  g.setAttribute('aLen', new THREE.Float32BufferAttribute(aLen, 1));
  g.setAttribute('aSide', new THREE.Float32BufferAttribute(aSide, 1));
  g.setAttribute('aHW', new THREE.Float32BufferAttribute(aHW, 1));
  g.setAttribute('aKind', new THREE.Float32BufferAttribute(aKind, 1));
  g.setAttribute('aPh', new THREE.Float32BufferAttribute(aPh, 1));
  g.setAttribute('aBend', new THREE.Float32BufferAttribute(aBend, 2));
  g.setIndex(idx);
  return g;
}

// ------------------------------------------------------------------ [v37 lake] (fixer) lily pads: painted discs
// 44 x 44 texels (0.025 a texel): a notched, slightly wavy disc, a dark rim and a lit edge toward the sun,
// veins fanning from the stalk, a few yellowing spots; the second kind carries a water lily.
const PAD_N = 44;
function padAtlas() {
  const c = document.createElement('canvas');
  c.width = PAD_N * 2; c.height = PAD_N;
  const x = c.getContext('2d');
  const R = rnd(31);
  const G = ['#2a4a1e', '#3e6e2a', '#52883a', '#6aa244', '#86ba52', '#a8d468'];
  for (let k = 0; k < 2; k++) {
    const ox = k * PAD_N, cx = PAD_N / 2 - 0.5, cy = PAD_N / 2 - 0.5;
    const notch = k ? 2.2 : 5.1;
    const wob = Array.from({ length: 12 }, () => (R() - 0.5) * 1.1);
    for (let j = 0; j < PAD_N; j++) for (let i = 0; i < PAD_N; i++) {
      const dx = i - cx, dy = j - cy, d = hypot(dx, dy), a = Math.atan2(dy, dx);
      const rr = 20.2 + wob[floor(((a + PI) / TAU) * 12) % 12];
      if (d > rr) continue;
      let da = abs(((a - notch + PI) % TAU + TAU) % TAU - PI);
      if (da < 0.19 + 0.6 / max(1, d) && d > 1.5) continue;
      let col;
      const ring = d > rr - 1.2;
      if (ring) col = G[0];
      else if (d > rr - 2.4) col = G[3];
      else {
        const t = 0.55 + (R() - 0.5) * 0.14 + (d < 9 ? 0.08 : 0);
        col = t > 0.68 ? G[4] : t > 0.45 ? G[3] : G[2];
        // veins fanning from the stalk
        const va = (a - notch) * 11 / TAU;
        if (abs(va - Math.round(va)) < 0.07 * (20 / max(4, d)) && d > 2.5) col = G[1];
        if (d < 1.6) col = G[1];
        if (R() < 0.012 && d > 8) col = '#c8b048';
      }
      x.fillStyle = col;
      x.fillRect(ox + i, j, 1, 1);
    }
    // a few yellowed, nibbled spots near the rim
    for (let n = 0; n < 3; n++) {
      const a = R() * TAU, d = 14 + R() * 4, px = Math.round(cx + cos(a) * d), py = Math.round(cy + sin(a) * d);
      x.fillStyle = '#b8a848'; x.fillRect(ox + px, py, 2, 2);
      x.fillStyle = '#7a6a30'; x.fillRect(ox + px + 1, py + 1, 1, 1);
    }
    if (k) {
      // a water lily: eight white petals with pink tips round a yellow heart, a shadow down-sun
      const fx = cx + 3, fy = cy + 2;
      x.fillStyle = '#3e6e2a';
      for (let a = 0; a < 8; a++) { const ang = a / 8 * TAU + 0.2; x.fillRect(ox + Math.round(fx + 2 + cos(ang) * 6), Math.round(fy + 2 + sin(ang) * 6), 2, 2); }
      for (let a = 0; a < 8; a++) {
        const ang = a / 8 * TAU + 0.2;
        for (let r = 1; r <= 6; r++) {
          const px = Math.round(fx + cos(ang) * r), py = Math.round(fy + sin(ang) * r);
          x.fillStyle = r >= 6 ? '#f8b8cc' : r >= 5 ? '#fde0ea' : (cos(ang) + sin(ang) < -0.3 ? '#ffffff' : '#ece2ea');
          x.fillRect(ox + px, py, 2, 2);
        }
      }
      x.fillStyle = '#e8a020'; x.fillRect(ox + Math.round(fx) - 1, Math.round(fy) - 1, 3, 3);
      x.fillStyle = '#ffe060'; x.fillRect(ox + Math.round(fx) - 1, Math.round(fy) - 1, 2, 2);
    }
  }
  return c;
}
const PAD_VERT = /* glsl */ `
varying vec2 vUv;
varying vec3 vWp;
varying vec3 vC;
varying float vR;
void main() {
  vUv = uv;
  vec4 w = modelMatrix * instanceMatrix * vec4(position, 1.0);
  vWp = w.xyz;
  vC = (modelMatrix * instanceMatrix * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
  vR = length(instanceMatrix[0].xyz) * ${(PAD_N * 0.025 / 2).toFixed(4)};
  gl_Position = projectionMatrix * viewMatrix * w;
}`;
const PAD_FRAG = /* glsl */ `
${LAKE_FRAG_HEAD}
uniform sampler2D uMap;
uniform float uK;
varying vec2 vUv;
varying vec3 vWp;
varying vec3 vC;
varying float vR;
void main() {
  vec2 t = (floor(vUv * ${PAD_N}.0) + 0.5) / ${PAD_N}.0;
  vec4 c = texture2D(uMap, vec2((t.x + uK) * 0.5, t.y));
  if (c.a < 0.5) discard;
  // the lit edge faces the sun however the pad has turned; the far edge a tone darker
  vec2 dv = vWp.xz - vC.xz;
  float d = length(dv) / vR;
  float lit = dot(dv / max(1e-4, length(dv)), vec2(-0.65, 0.76));
  vec3 base = c.rgb;
  if (d > 0.8 && dot(base, vec3(0.33)) > 0.06) base = lit > 0.35 ? ${glc('#a8d468')} : lit < -0.45 ? ${glc('#3e6e2a')} : base;
  vec3 col = base * lwIrr(vec3(0.0, 1.0, 0.0), max(LW_SUN.y, 0.0)) * 1.05;
  gl_FragColor = vec4(col, 1.0);
  #include <colorspace_fragment>
}`;

// ------------------------------------------------------------------ build
export function buildLakeFlora({ bedH, obstacles, logs = [], barge = null, UW, SURF, X0, X1, Z0, Z1, DEEP_X, uwMat, inst, diveGeo, coontailModel, stoneTops = [], reeds = [], lilyStems = [], pads = [] }) {
  const group = new THREE.Group();
  const disp = [];
  // ---- [v37 lake] (fixer) reeds and lily stalks as painted cards, lily pads as painted discs
  const padMeshes = [];
  {
    const R2 = rnd(808);
    const list = [];
    for (const r of reeds) {
      // each voxel reed clump becomes 2-4 stems round its spot
      const n = 2 + floor(R2() * 3);
      for (let i = 0; i < n; i++) { const x = r.x + (R2() - 0.5) * 0.4, z = r.z + (R2() - 0.5) * 0.4; const y = bedH(x, z) - 0.03; list.push({ x, y, z, top: SURF + 0.3, hw: 0.028 + R2() * 0.008, kind: 0, ph: R2() * TAU }); }
    }
    for (const l of lilyStems) list.push({ x: l.x, y: l.y - 0.03, z: l.z, top: SURF - 0.02, hw: 0.02, kind: 1, ph: R2() * TAU, bx: (R2() - 0.5) * 0.5, bz: (R2() - 0.5) * 0.3 });
    if (list.length) {
      const g = stemGeometry(list);
      const m = new THREE.ShaderMaterial({ vertexShader: STEM_VERT, fragmentShader: STEM_FRAG, side: THREE.DoubleSide, uniforms: { uTime: UW.uTime, uSurf: UW.uSurf, uCur: LW.uCur, uSun: LW.uSun } });
      disp.push(g, m);
      const mesh = new THREE.Mesh(g, m);
      mesh.frustumCulled = false;
      group.add(mesh);
    }
    if (pads.length) {
      const tex = pixTex(padAtlas());
      tex.flipY = false; tex.needsUpdate = true;
      disp.push(tex);
      const pg = new THREE.PlaneGeometry(PAD_N * 0.025, PAD_N * 0.025);
      pg.rotateX(-PI / 2);
      disp.push(pg);
      const o = new THREE.Object3D();
      pads.forEach((list, k) => {
        const m = new THREE.ShaderMaterial({ vertexShader: PAD_VERT, fragmentShader: PAD_FRAG, uniforms: { uTime: UW.uTime, uSurf: UW.uSurf, uCur: LW.uCur, uSun: LW.uSun, uMap: { value: tex }, uK: { value: k } } });
        disp.push(m);
        const im = new THREE.InstancedMesh(pg, m, Math.max(1, list.length));
        im.count = list.length;
        list.forEach((p, i) => { o.position.set(p.x, p.y, p.z); o.rotation.set(0, p.ry || 0, 0); o.scale.setScalar(p.s || 1); o.updateMatrix(); im.setMatrixAt(i, o.matrix); });
        im.instanceMatrix.needsUpdate = true;
        im.frustumCulled = false;
        im.renderOrder = 2;
        group.add(im);
        padMeshes.push(im);
      });
    }
  }
  const R = rnd(2024);
  const clear = (x, z, pad = 0.35) => obstacles.every((o) => hypot(o.x - x, o.z - z) > o.r + pad);

  // ---- (a) tape grass
  const atlasTex = pixTex(ribbonAtlas());
  atlasTex.flipY = true; atlasTex.needsUpdate = true;
  disp.push(atlasTex);
  const ribMat = new THREE.ShaderMaterial({
    vertexShader: RIB_VERT, fragmentShader: RIB_FRAG, side: THREE.DoubleSide,
    uniforms: { uTime: UW.uTime, uSurf: UW.uSurf, uPush: UW.uPush, uCur: LW.uCur, uSun: LW.uSun, uMap: { value: atlasTex } },
  });
  disp.push(ribMat);
  const VAR = 12;
  const clumps = Array.from({ length: VAR }, (_, i) => clumpGeometry(i + 1));
  clumps.forEach((g) => disp.push(g));
  const place = [];
  const add = (pts, tallK) => pts.forEach((p) => {
    const y = bedH(p.x, p.z);
    const depth = SURF - y;
    const reach = R() < tallK;
    const sy = reach ? depth * 1.3 + 0.7 + R() * 0.6 : 1.2 + R() * max(0.2, min(4.6, depth * 0.72) - 1.2);
    place.push({ x: p.x, y: y - 0.03, z: p.z, ry: R() * TAU, sy, v: floor(R() * VAR) });
  });
  add(scatter(R, 60, { x0: -12, x1: 9, z0: -4, z1: 2 }, 0.75, (x, z) => clear(x, z)), 0.25);
  add(scatter(R, 30, { x0: -17, x1: -12.4, z0: -5, z1: 4.5 }, 0.7, (x, z) => clear(x, z)), 0.12);
  add(scatter(R, 15, { x0: X0 + 3, x1: X1 - 3, z0: 4.2, z1: Z1 - 3 }, 1.6, (x, z) => clear(x, z) && !(x > DEEP_X && x < 27)), 0);
  // [v39 lake] the Deep Hole's drop-off has life: tape-grass curtains along the lip (leaning out over the hole in the
  // current) and short clumps standing proud of the upper walls, so the rim is a cliff edge, not an empty slab
  {
    const slope = (x, z) => { const e = 0.2; return Math.hypot(bedH(x + e, z) - bedH(x - e, z), bedH(x, z + e) - bedH(x, z - e)) / (2 * e); };
    const rim = scatter(R, 70, { x0: DEEP_X - 1.5, x1: 29, z0: -10, z1: 7 }, 0.5, (x, z) => { const y = bedH(x, z), g = slope(x, z); return clear(x, z, 0.3) && g > 0.35 && g < 1.6 && y > -1.5; });
    for (const p of rim) { const y = bedH(p.x, p.z); place.push({ x: p.x, y: y - 0.03, z: p.z, ry: R() * TAU, sy: 0.9 + R() * min(2.2, (SURF - y) * 0.4), v: floor(R() * VAR) }); }
    const face = scatter(R, 36, { x0: DEEP_X, x1: 28, z0: -9, z1: 6 }, 0.7, (x, z) => { const y = bedH(x, z), g = slope(x, z); return clear(x, z, 0.3) && g > 0.6 && y < -1.2 && y > -3.2; });
    for (const p of face) { const y = bedH(p.x, p.z); place.push({ x: p.x, y: y - 0.05, z: p.z, ry: R() * TAU, sy: 0.45 + R() * 0.5, v: floor(R() * VAR) }); }
  }
  const byVar = Array.from({ length: VAR }, () => []);
  for (const p of place) byVar[p.v].push(p);
  const o = new THREE.Object3D();
  byVar.forEach((list, k) => {
    if (!list.length) return;
    const m = new THREE.InstancedMesh(clumps[k], ribMat, list.length);
    list.forEach((p, i) => { o.position.set(p.x, p.y, p.z); o.rotation.set(0, p.ry, 0); o.scale.set(1, p.sy, 1); o.updateMatrix(); m.setMatrixAt(i, o.matrix); });
    m.instanceMatrix.needsUpdate = true;
    m.frustumCulled = false;
    group.add(m);
  });

  // ---- [v37 lake] (fixer) no coontail: the voxel bushes read as little conifers from the land world. Their
  // spots go to low pondweed rosettes (below), so the middle keeps its clusters.
  const midWeed = [];
  {
    const centres = scatter(R, 6, { x0: X0 + 4, x1: DEEP_X - 1, z0: -6, z1: 3 }, 6, (x, z) => clear(x, z, 0.6));
    for (const c of centres) for (const p of scatter(R, 2 + floor(R() * 3), { x0: c.x - 1.2, x1: c.x + 1.2, z0: c.z - 0.9, z1: c.z + 0.9 }, 0.7, (x, z) => clear(x, z, 0.3))) midWeed.push(p);
  }

  // ---- (b) pondweed rosettes along the back ridge
  let weed = null;
  {
    const pts = scatter(R, 50, { x0: X0 + 1.5, x1: X1 - 1.5, z0: -10.2, z1: -5.3 }, 0.9, (x, z) => clear(x, z, 0.25));
    const plants = pts.map((p) => {
      const y = bedH(p.x, p.z) - 0.02;
      const h = min(SURF - y - 0.05, 3 + R() * 3);
      return { x: p.x, y, z: p.z, h: max(1.2, h) };
    });
    for (const p of midWeed) { const y = bedH(p.x, p.z) - 0.02; plants.push({ x: p.x, y, z: p.z, h: max(1.1, min(SURF - y - 0.6, 1.4 + R() * 1.8)) }); } // [v37 lake] (fixer)
    const leafTex = pixTex(leafAtlas());
    leafTex.flipY = true; leafTex.needsUpdate = true;
    disp.push(leafTex);
    const g = pondweedGeometry(plants, R, SURF);
    disp.push(g);
    const mat = new THREE.ShaderMaterial({
      vertexShader: WEED_VERT, fragmentShader: WEED_FRAG, side: THREE.DoubleSide,
      uniforms: { uTime: UW.uTime, uSurf: UW.uSurf, uPush: UW.uPush, uCur: LW.uCur, uSun: LW.uSun, uLeaf: { value: leafTex } },
    });
    disp.push(mat);
    weed = new THREE.Mesh(g, mat);
    weed.frustumCulled = false;
    group.add(weed);
  }

  // ---- (c) algae fuzz: strands on stone and log tops, beards under the logs and the barge
  {
    const pos = [], aS = [], aTone = [], aPh = [], idx = [];
    const strand = (x, y, z, h, dirY, tone) => {
      // two segments, one texel wide, facing a random way (crossed: two quads)
      const ph = R() * TAU;
      for (const ang of [R() * PI, R() * PI + PI / 2]) {
        const wx = cos(ang) * 0.025, wz = sin(ang) * 0.025;
        const v0 = pos.length / 3;
        for (let k = 0; k <= 2; k++) {
          const s = k / 2, yy = y + dirY * h * s;
          pos.push(x - wx, yy, z - wz, x + wx, yy, z + wz);
          aS.push(s, s); aTone.push(tone + s * 0.25, tone + s * 0.25); aPh.push(ph, ph);
        }
        idx.push(v0, v0 + 1, v0 + 3, v0, v0 + 3, v0 + 2, v0 + 2, v0 + 3, v0 + 5, v0 + 2, v0 + 5, v0 + 4);
      }
    };
    let n = 0;
    for (const t of stoneTops) {
      const k = Math.round(6 + t.r * 10);
      for (let i = 0; i < k && n < 520; i++, n++) {
        const a = R() * TAU, rr = sqrt(R()) * t.r * 0.7;
        const x = t.x + cos(a) * rr, z = t.z + sin(a) * rr;
        strand(x, t.top(x, z) - 0.02, z, 0.08 + R() * 0.1, 1, R() * 0.5);
      }
    }
    for (const L of logs) {
      const dx = cos(L.ry), dz = -sin(L.ry);
      for (let i = 0; i < 40; i++) {
        const u = (R() - 0.5) * L.len * 0.9;
        const x = L.x + dx * u + (R() - 0.5) * 0.1, z = L.z + dz * u + (R() - 0.5) * 0.1;
        strand(x, L.y + L.r * 2 - 0.03, z, 0.08 + R() * 0.12, 1, R() * 0.6);
        if (i % 3 === 0) strand(x + (R() - 0.5) * L.r, L.y + L.r * 0.6, z + (R() - 0.5) * L.r, 0.12 + R() * 0.16, -1, R() * 0.3);
      }
    }
    if (barge) for (let i = 0; i < 60; i++) strand(barge.x + (R() - 0.5) * 5, barge.y + 0.3 + R() * 0.6, barge.z + (R() - 0.5) * 2.2, 0.15 + R() * 0.2, -1, R() * 0.4);
    if (pos.length) {
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
      g.setAttribute('aS', new THREE.Float32BufferAttribute(aS, 1));
      g.setAttribute('aTone', new THREE.Float32BufferAttribute(aTone, 1));
      g.setAttribute('aPh', new THREE.Float32BufferAttribute(aPh, 1));
      g.setIndex(idx);
      const mat = new THREE.ShaderMaterial({ vertexShader: FUZZ_VERT, fragmentShader: FUZZ_FRAG, side: THREE.DoubleSide, uniforms: { uTime: UW.uTime, uSurf: UW.uSurf, uCur: LW.uCur, uSun: LW.uSun } });
      disp.push(g, mat);
      const m = new THREE.Mesh(g, mat);
      m.frustumCulled = false;
      group.add(m);
    }
  }

  return {
    group,
    padMeshes, // [v37 lake] (fixer)
    clumps: place,
    update() { /* everything moves in the shaders */ },
    dispose() {
      group.traverse((m) => { if (m.isInstancedMesh) m.dispose?.(); });
      group.removeFromParent();
      for (const d of disp) d.dispose?.();
    },
  };
}
