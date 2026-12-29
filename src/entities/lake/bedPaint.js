// [v37 lake] The lake bed of the iso lake view, painted once onto a canvas texel by texel
// (0.025 world units a texel, X0..X1 x Z0..Z1) and sampled texel-centred by the bed shader
// (entities/diveScene.js lakeBedMaterial). Integer stamps only, hand-picked ramps, no smooth blends:
//   sand      a warm 5-tone ramp; [v38 lake] ripples are short crescents across the current: a 2-texel
//             lit crest on the sun side and a 1-texel shadow in its lee, horns trailing downstream,
//             broken into arcs with gaps (continuous dark hairlines read as a contour map)
//   zones     golden ripple sand in the shallows, olive silt patches in the middle ([v38 lake] fewer,
//             each with a crisp dark edge, a lighter inner rim, worm casts and detritus), and the
//             Deep Hole's warm umber silt in soft mounds with lit lips and shadowed lees
//   chara     [v38 lake] stonewort as distinct whorled sprigs on a dark olive bed (not a dither field)
//   litter    [v38 lake] the Deep Hole: sunken oak, birch and willow leaves (outlined, midrib, veins,
//             a lit curl, a cast shadow), waterlogged twigs, half-buried clams, a sunken bottle and a
//             lost spoon lure
//   life      [v38 lake] the open sand: pebble scatters, snails at the ends of their tracks, crayfish
//             burrow chimneys, half-buried mussels, sculpins resting on the sand, quillwort rosettes,
//             a lost bobber with its line, blown-in leaves and twigs
//   clams     ~12 trails: a furrow with a lit lip on the sun side, ending in a little clam
//   scour     round every rock, log and the barge: a dark contact ring and shadow, gravel, a light
//             drift up-current and a dark scoop down-current
// Texel space: i runs with +x, j with +z (toward the camera). The sun is up-left of the bed (-x, +z):
// a lit side is (-1, +1) in texels, a shadow falls (+1, -1).
//
//   const tex = paintLakeBed({ bedH, obstacles, logs, rocks, X0, X1, Z0, Z1, SURF, DEEP_X });
import * as THREE from 'three';
import { pixTex } from '../critterKit.js';
import { LW, curDir } from './lakeWater.js';

const { floor, sin, cos, abs, max, min, hypot, sqrt, PI, round, ceil, pow } = Math;
const TX = 0.025; // [v37 lake] (fixer) one texel = one low-res pixel at every zoom (was 0.05: a chunky mosaic under fine blades)
let CACHE = null; // [v37 lake] the painting is the same every visit: painted once a session
function rnd(seed) { let s = seed >>> 0 || 1; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }
function ih(x, y, s = 0) { let h = (x * 374761393 + y * 668265263 + s * 2147483647) | 0; h = (h ^ (h >>> 13)) * 1274126177; h ^= h >>> 16; return (h >>> 0) / 4294967296; }
function vn(x, y, s) {
  const xi = floor(x), yi = floor(y), xf = x - xi, yf = y - yi;
  const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
  return (ih(xi, yi, s) * (1 - u) + ih(xi + 1, yi, s) * u) * (1 - v) + (ih(xi, yi + 1, s) * (1 - u) + ih(xi + 1, yi + 1, s) * u) * v;
}
const fbm = (x, y, s) => vn(x, y, s) * 0.55 + vn(x * 2.03, y * 2.03, s + 1) * 0.3 + vn(x * 4.1, y * 4.1, s + 2) * 0.15;
const rgb = (h) => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];

const SAND = ['#f6e7b4', '#e7cf92', '#cfb276', '#ad9060', '#86704e'].map(rgb);
const SHADE = rgb('#6e6a5a');
const SANDHI = rgb('#fff4cc'); // [v38 lake] a ripple crest on the palest sand
const OLIVE = ['#a6a26a', '#8a8a58', '#6e7046', '#565a3a', '#44482e'].map(rgb); // [v38 lake] + a crisp edge tone
// [v38 lake] the Deep Hole's silt: warm umber (the band grade keeps it warm down there), light to dark
// [v38 lake] (r3) the floor's silt is cool slate-teal (deep water over mud: deeper = bluer); the umber mud is only
// small 2-tone patches (MUD) and the litter on it, so the hole never reads as a dirt road
const DSILT = ['#86a8b4', '#6a8ca0', '#54748c', '#435f78', '#344c66'].map(rgb); // [v38 lake] (r3) cool silt ramp
const MUD = ['#9a8058', '#7a6244', '#5e4a34'].map(rgb); // [v38 lake] (r3) umber mud patches (lit lip, body, lee)
const SILTC = rgb('#a4d4d8'); // [v38 lake] (r3) a faint cyan silt drift
const SHELL = rgb('#d8ccb0');
const CHARA = ['#d4e894', '#6e9a48', '#3e6a36', '#22402a'].map(rgb);
const CHBED = ['#9a9c66', '#8c905c', '#6e7448'].map(rgb); // [v38 lake] the silt under a stonewort bed
const GROOVE = rgb('#8a7650');
const GRAVEL = ['#e8dcc0', '#cfc0a0', '#a8987a', '#7e7258', '#5a5040'].map(rgb);
// [v38 lake] leaf palettes: o outline, b body, l lit curl, m midrib, v vein
const LEAVES = [
  { o: '#3a1e0e', b: '#94542a', l: '#d08a44', m: '#5a2e14', v: '#7a4420' }, // oak brown
  { o: '#4a3410', b: '#b48a34', l: '#e6c05a', m: '#6e5220', v: '#9a762c' }, // birch, yellowed
  { o: '#2e2010', b: '#6e5232', l: '#a07a4a', m: '#42301c', v: '#5e4628' }, // old and dark
  { o: '#4a180c', b: '#a8442a', l: '#e07444', m: '#5e2414', v: '#8a3820' }, // rusty red
].map((p) => Object.fromEntries(Object.entries(p).map(([k, h]) => [k, rgb(h)])));
const BARK = { d: rgb('#3a2a1a'), m: rgb('#5a4430'), l: rgb('#8a6a48') };

export function paintLakeBed(o) {
  const key = `${o.X0},${o.X1},${o.Z0},${o.Z1},${o.rocks?.length},${o.logs?.length},${o.tag || ''}`;
  if (!CACHE || CACHE.key !== key) CACHE = { key, cv: paint(o) };
  const tex = pixTex(CACHE.cv);
  tex.flipY = false;
  tex.needsUpdate = true;
  tex.userData = { W: CACHE.cv.width, H: CACHE.cv.height };
  return tex;
}
function paint({ bedH, obstacles = [], logs = [], rocks = [], X0, X1, Z0, Z1, SURF = 6, DEEP_X = 11 }) {
  const W = Math.round((X1 - X0) / TX), H = Math.round((Z1 - Z0) / TX);
  const cv = document.createElement('canvas');
  cv.width = W; cv.height = H;
  const ctx = cv.getContext('2d');
  const img = ctx.createImageData(W, H);
  const D = img.data;
  const R = rnd(4242);
  const cd = curDir();
  const sun = LW.uSun.value; // light travels +x -z: the lit side of a bump faces -x +z
  const sl = hypot(sun.x, sun.y) || 1, tsx = -sun.x / sl, tsz = -sun.y / sl; // toward the sun (world xz)
  const wx = (i) => X0 + (i + 0.5) * TX, wz = (j) => Z0 + (j + 0.5) * TX;
  const ti = (x) => floor((x - X0) / TX), tj = (z) => floor((z - Z0) / TX);
  const inb = (i, j) => i >= 0 && j >= 0 && i < W && j < H;
  const put = (i, j, c) => { if (!inb(i, j)) return; const k = (j * W + i) * 4; D[k] = c[0]; D[k + 1] = c[1]; D[k + 2] = c[2]; D[k + 3] = 255; };
  const get = (i, j) => { const k = (j * W + i) * 4; return [D[k], D[k + 1], D[k + 2]]; };
  const mul = (i, j, f) => { if (!inb(i, j)) return; const k = (j * W + i) * 4; D[k] = D[k] * f; D[k + 1] = D[k + 1] * f; D[k + 2] = D[k + 2] * f; };
  const zone = new Uint8Array(W * H); // 0 sand, 1 shallows, 2 olive, 3 mud, 4 chara, 5 a prop sits here
  const zAt = (i, j) => (inb(i, j) ? zone[j * W + i] : 255);

  // ---------------------------------------------------------------- sand + zones
  // heights on a coarse grid (bedH is not free): bilinear from a 0.25 grid
  const GW = Math.ceil((X1 - X0) / 0.25) + 2, GH = Math.ceil((Z1 - Z0) / 0.25) + 2;
  const hg = new Float32Array(GW * GH);
  for (let b = 0; b < GH; b++) for (let a = 0; a < GW; a++) hg[b * GW + a] = bedH(X0 + a * 0.25, Z0 + b * 0.25);
  const hAt = (x, z) => {
    const fx = (x - X0) / 0.25, fz = (z - Z0) / 0.25;
    const a = min(GW - 2, max(0, floor(fx))), b = min(GH - 2, max(0, floor(fz)));
    const u = fx - a, v = fz - b;
    return (hg[b * GW + a] * (1 - u) + hg[b * GW + a + 1] * u) * (1 - v) + (hg[(b + 1) * GW + a] * (1 - u) + hg[(b + 1) * GW + a + 1] * u) * v;
  };
  // [v37 lake] (fixer) the slow fields on a 0.1 grid, read bilinearly per texel (the bed is 2400 x 1160 texels now)
  const CG = 0.1, CW = Math.ceil((X1 - X0) / CG) + 2, CH = Math.ceil((Z1 - Z0) / CG) + 2;
  const NF = 11, fld = new Float32Array(CW * CH * NF);
  const rk = [...rocks.map((r) => ({ x: r.x, z: r.z, r: r.size * 0.05 * 0.5 })), ...logs.map((L) => ({ x: L.x, z: L.z, r: L.len * 0.4 }))];
  const mound = (x, z) => fbm(x * 0.95 + 31, z * 0.95, 51);
  for (let b = 0; b < CH; b++) for (let a = 0; a < CW; a++) {
    const x = X0 + a * CG, z = Z0 + b * CG, k = (b * CW + a) * NF;
    fld[k] = fbm(x * 0.18, z * 0.18, 3);
    fld[k + 1] = fbm(x * 0.9, z * 0.9, 9);
    fld[k + 2] = fbm(x * 0.5, z * 0.5, 5);
    fld[k + 3] = fbm(x * 0.33 + 4, z * 0.33, 7);
    fld[k + 4] = fbm(x * 0.55, z * 0.55, 11);
    fld[k + 5] = fbm(x * 1.4, z * 1.4, 13);
    fld[k + 6] = fbm(x * 0.21 + 9, z * 0.21, 15); // the ripple spacing wanders
    // the ripples bend round the rocks and logs (their crests curl about the obstacle)
    let wr = 0;
    for (const o of rk) { const d = hypot(x - o.x, z - o.z) - o.r; if (d < 2.2) wr += (2.2 - max(0, d)) * 0.9; }
    fld[k + 7] = wr;
    // [v38 lake] the Deep Hole's silt mounds and their slope toward the sun (lit lips, shadowed lees)
    if (x > DEEP_X - 7) {
      fld[k + 8] = mound(x, z);
      fld[k + 9] = (mound(x + tsx * 0.06, z + tsz * 0.06) - mound(x - tsx * 0.06, z - tsz * 0.06)) / 0.12;
    }
    fld[k + 10] = vn(x * 2.6, z * 2.6, 67); // [v38 lake] a slow clump noise (texture without per-texel salt)
  }
  const F = new Float32Array(NF);
  const fAt = (x, z) => {
    const fx = (x - X0) / CG, fz = (z - Z0) / CG;
    const a = min(CW - 2, max(0, floor(fx))), b = min(CH - 2, max(0, floor(fz)));
    const u = fx - a, v = fz - b;
    const k00 = (b * CW + a) * NF, k10 = k00 + NF, k01 = k00 + CW * NF, k11 = k01 + NF;
    for (let q = 0; q < NF; q++) F[q] = (fld[k00 + q] * (1 - u) + fld[k10 + q] * u) * (1 - v) + (fld[k01 + q] * (1 - u) + fld[k11 + q] * u) * v;
  };
  const PT = TX / 0.75; // one texel in ripple phase [v38 lake] (r2) wavelength 0.75 (half the crescents)
  for (let j = 0; j < H; j++) {
    const z = wz(j);
    for (let i = 0; i < W; i++) {
      const x = wx(i);
      const h = hAt(x, z);
      fAt(x, z);
      const n1 = ih(i, j, 1), big = F[0], clump = F[10];
      // which zone: the Deep Hole by depth (dithered edge), the shallows by x (a ragged edge)
      const deepK = (x > DEEP_X - 2 ? (-h - 0.15) / 1.1 : (-h - 1.1) / 1.4) + (clump - 0.5) * 0.3 + (F[1] - 0.5) * 0.4; // [v38 lake] (r1b) the silt reaches up the hole's lower slopes (it was sand there)
      const shalK = (-14 - x) / 2.2 + (F[2] - 0.5) * 1.4 + (clump - 0.5) * 0.25 + (F[5] - 0.5) * 1.1 + (vn(x * 3.1, z * 3.1, 181) - 0.5) * 0.45; // [v38 lake] (r3) a ragged, lobed fringe (it ran as one long straight diagonal)
      // [v38 lake] fewer olive patches, each with a hand-drawn wobble on its edge [v39 lake] fewer again (threshold up), and
      // they are moss mats now: a dark bed with no outline rim, the sprigs (painted below) making the ragged edge
      const olive = F[3] + (vn(x * 2.2, z * 2.2, 69) - 0.5) * 0.035;
      const oThr = 0.667 + max(0, (-12 - x) / 2.5) * 0.4 + max(0, (x - DEEP_X + 0.5) / 2) * 0.4;
      let c, zn = 0;
      if (deepK > 0.5) {
        zn = 3;
        // [v38 lake] warm umber silt heaped in soft mounds: a lit lip on the sun side, a dark lee and the shadow it throws
        const M = F[8] + (clump - 0.5) * 0.03, gs = F[9];
        // [v38 lake] (r1b) one calm mid tone with the mounds drawn on it: a lit crown and a 1-2 texel lit lip on the
        // sun side, a lee one step darker (never a black-navy blob: the split tone turns darks navy), shallow
        // hollows a half step down in small clumps
        c = DSILT[2];
        if (M > 0.6) {
          if (M < 0.616 && gs < -0.012) c = DSILT[0]; // the lit lip on the sun side only
          else if (M < 0.628 && gs < -0.03) c = DSILT[1];
          else if (M > 0.69 && clump > 0.62) c = DSILT[1]; // a little crown
        } else if (M > 0.565 && gs > 0.05) c = DSILT[3]; // the lee
        else if (M < 0.32 && clump > 0.6) c = DSILT[3];
        // [v38 lake] (r3) umber mud in small hand-edged patches: a crisp 1-texel dark rim on the lee side, a lit
        // lip toward the sun, flat body (2 tones), never a big flat lump
        const mp = vn(x * 2.1 + 7, z * 2.1, 171) * 0.7 + vn(x * 5.3, z * 5.3, 173) * 0.3;
        const mpS = vn((x + tsx * 0.05) * 2.1 + 7, (z + tsz * 0.05) * 2.1, 171) * 0.7 + vn((x + tsx * 0.05) * 5.3, (z + tsz * 0.05) * 5.3, 173) * 0.3;
        if (mp > 0.7) c = mp < 0.715 ? (mpS > mp ? MUD[0] : MUD[2]) : clump > 0.55 ? MUD[1] : MUD[2];
        // [v38 lake] (r3) a darker ring at the wall's foot (deep water pooled where the wall eases onto the floor)
        const sl = hypot(hAt(x + 0.12, z) - hAt(x - 0.12, z), hAt(x, z + 0.12) - hAt(x, z - 0.12)) / 0.24;
        if (mp <= 0.7 && sl > 0.42 + (clump - 0.5) * 0.25) c = sl > 0.62 + (n1 - 0.5) * 0.1 ? DSILT[4] : DSILT[3];
        // [v38 lake] (r3) faint cyan silt drifts along the current: broken 1-texel streaks, 6-14 long, in clumps
        {
          const u = (x * cd.x + z * cd.z) / TX, v = (x * -cd.z + z * cd.x) / TX;
          const cu = floor(u / 30), cv2 = floor(v / 9), hh = ih(cu, cv2, 175);
          if (hh > 0.62 && mp <= 0.7) {
            const u0 = cu * 30 + ih(cu, cv2, 176) * 12, L = 6 + ih(cu, cv2, 177) * 8, v0 = cv2 * 9 + 2 + floor(ih(cu, cv2, 178) * 5) + floor(sin((u - u0) * 0.35 + hh * 9) * 0.9 + 0.5);
            if (u > u0 && u < u0 + L && abs(floor(v) - v0) < 0.5 && ih(i, j, 179) > 0.18) c = (u < u0 + 1.5 || u > u0 + L - 1.5) ? DSILT[0] : SILTC;
          }
        }
        // pits and worm casts (sparse): a dark dot with a lit lower lip
        if (n1 > 0.9985) c = SHELL;
      } else {
        // ripples across the current. [v38 lake] crescents, not contour lines: each crest breaks into arcs whose
        // horns trail downstream; on each arc a 2-texel lit crest faces the sun (upstream) and a 1-texel shadow lies
        // in its lee. Between them the sand is plain.
        const along = (x * -cd.z + z * cd.x);
        // [v38 lake] (r1b) short crescents (0.55-1.15 long) in staggered rows, drawn as relief: a lit stoss face up to
        // 3 texels wide toward the sun, a 1-texel bright crest, a lee shadow 1-3 texels wide (darkest next to the
        // crest), all tapering to the horns, which trail downstream. Ripple fields come and go: between them the sand
        // lies calm (that is where the small life sits), so the bed is never one wood-grain of lines.
        const ph = (x * cd.x + z * cd.z) / 0.75 + (F[6] - 0.5) * 3.2 + F[4] * 1.1 + F[7] * 0.6 + sin(along * 2.1 + F[4] * 4) * 0.3;
        const kc = floor(ph), f = ph - kc;
        const segL = 0.6 + ih(kc, 3, 71) * 0.5 + vn(along * 0.4, kc * 0.37, 123) * 0.7; // [v38 lake] (r1b) lengths vary (equal ones tiled like scales)
        const sa = along / segL + ih(kc, 5, 73) * 7, si = floor(sa), q = sa - si;
        const g0 = 0.03 + ih(kc, si, 77) * 0.12, g1 = 0.97 - ih(kc, si, 79) * 0.12;
        const rfield = vn(x * 0.32 + 5, z * 0.32, 121) * 0.75 + F[5] * 0.25;
        const arcOn = ih(kc, si, 75) > 0.2 && q > g0 && q < g1 && rfield > 0.5 + (clump - 0.5) * 0.04; // [v38 lake] (r2) ripple patches with calm sand between
        let rip = 0; // 2 the crest, 1 the lit stoss, -1 the lee, -2 the lee's dark edge
        if (arcOn) {
          const qq = ((q - g0) / (g1 - g0)) * 2 - 1, bulge = 1 - qq * qq;
          const df = (f - (0.5 + 0.24 * qq * qq)) / PT; // texels from the crest: < 0 the stoss side, > 0 the lee
          const leeW = 1 + round(bulge * 1.7), stW = round(bulge * 3.2);
          if (df > -1 && df <= 0) rip = bulge > 0.12 ? 2 : 1;
          else if (df > -1 - stW && df <= -1) rip = 1;
          else if (df > 0 && df <= leeW) rip = df <= 1 && bulge > 0.35 ? -2 : -1;
        }
        if (shalK > 0.5) {
          zn = 1;
          const t = big * 0.8 + (clump - 0.5) * 0.22;
          const ti0 = t > 0.6 ? 0 : t > 0.3 ? 1 : 2;
          c = SAND[ti0];
          if (rip === 2) c = ti0 === 0 ? SANDHI : SAND[ti0 - 1];
          else if (rip === 1) c = ti0 === 0 ? SAND[0] : SAND[ti0 - 1];
          else if (rip === -2) c = SAND[ti0 + 2];
          else if (rip === -1) c = SAND[ti0 + 1];
        } else if (olive > oThr + 0.01) {
          zn = 2;
          // [v39 lake] the mat's bed between the sprigs: dark mossy olive in two clumped tones, no rim
          c = clump > 0.55 ? OLIVE[2] : OLIVE[1];
        } else {
          const t = big * 0.9 + (clump - 0.5) * 0.16 + (n1 - 0.5) * 0.03;
          const ti0 = t > 0.7 ? 0 : t > 0.24 ? 1 : 2; // [v38 lake] (r3) 3 tones, the darkest gone (it read as translucent dark blotches)
          c = SAND[ti0];
          if (rip === 2) c = ti0 <= 1 ? SANDHI : SAND[ti0 - 2];
          else if (rip === 1) c = SAND[max(0, ti0 - 1)];
          else if (rip === -2) c = SAND[min(4, ti0 + 2)];
          else if (rip === -1) c = SAND[min(4, ti0 + 1)];
          if (n1 > 0.996) c = SAND[4];
          if (olive > oThr) zn = 2; // [v39 lake] the mat's fringe: sand under, sprigs spill onto it
        }
        // the sand darkens toward the Deep Hole's lip (two steps of violet shade, in ragged clumps)
        // [v38 lake] by a darker step of the same texture (a flat violet slab read as an empty hole in the bed)
        const lip = deepK + (vn(x * 4.5, z * 4.5, 43) - 0.5) * 0.3;
        if (lip > 0.24) c = [c[0] * 0.72, c[1] * 0.72, c[2] * 0.74];
        else if (lip > 0.12) c = [c[0] * 0.86, c[1] * 0.86, c[2] * 0.87];
      }
      zone[j * W + i] = zn;
      put(i, j, c);
    }
  }

  // ---------------------------------------------------------------- stamp helpers
  // rows of characters, row 0 at the top of the screen (smallest j); '.' is empty. Shadow first (+1, -1).
  const stamp = (i0, j0, rows, pal, { shadow = 0.66, flip = false } = {}) => {
    const h = rows.length, w = rows[0].length;
    const at = (x, y) => (x >= 0 && y >= 0 && x < w && y < h ? rows[y][flip ? w - 1 - x : x] : '.');
    if (shadow) for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (at(x, y) !== '.' && at(x + 1, y - 1) === '.') mul(i0 + x + 1, j0 + y - 1, shadow);
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const ch = at(x, y); if (ch !== '.' && pal[ch]) put(i0 + x, j0 + y, pal[ch]); }
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (at(x, y) !== '.' && inb(i0 + x, j0 + y)) zone[(j0 + y) * W + i0 + x] = 5;
  };
  // a texel set drawn with its cast shadow: pts = [[i, j, colour], ...]
  const drawSet = (pts, shadow = 0.64) => {
    const S = new Set(pts.map(([i, j]) => i * 65536 + j));
    for (const [i, j] of pts) if (!S.has((i + 1) * 65536 + j - 1)) mul(i + 1, j - 1, shadow);
    for (const [i, j, c] of pts) { put(i, j, c); if (inb(i, j)) zone[j * W + i] = 5; }
  };
  const free = (i, j, r, ok = (z) => z <= 4) => { for (let y = -r; y <= r; y += 2) for (let x = -r; x <= r; x += 2) if (!ok(zAt(i + x, j + y))) return false; return true; };

  // a fallen leaf: 0 oak (lobed), 1 birch (ovate, toothed, pointed), 2 willow (narrow); outlined, a midrib,
  // veins running to the tip, a lit curl on the sun side, a few skeleton holes in old ones, its cast shadow
  const WF = [
    (u) => pow(sin(PI * u), 0.7) * (0.66 + 0.34 * abs(sin(u * PI * 3.5 + 0.35))),
    (u) => (u < 0.38 ? pow(sin((u / 0.38) * PI / 2), 0.8) : pow((1 - u) / 0.62, 1.1)),
    (u) => pow(sin(PI * u), 0.9),
  ];
  const leaf = (cx, cy, ang, L, Wd, kind, P, holes = false) => {
    const ca = cos(ang), sa = sin(ang), Rr = ceil(L * 0.65) + 2, wf = WF[kind];
    const cls = (i, j) => {
      const dx = i - cx, dy = j - cy, lu = dx * ca + dy * sa, lv = -dx * sa + dy * ca;
      const u = lu / L + 0.5;
      if (u < -0.16 || u > 1.0) return 0;
      if (u < 0.03) return abs(lv) < 0.5 ? 2 : 0;
      let w = wf(u) * Wd * 0.5;
      if (kind === 1 && ((floor(lu + 50) & 1) === 0) && u > 0.15 && u < 0.85) w -= 0.45; // the teeth
      return abs(lv) <= w + 0.2 ? 1 : 0;
    };
    const ci = round(cx), cj = round(cy);
    for (let j = cj - Rr; j <= cj + Rr; j++) for (let i = ci - Rr; i <= ci + Rr; i++) if (cls(i, j) && !cls(i + 1, j - 1)) mul(i + 1, j - 1, 0.66);
    for (let j = cj - Rr; j <= cj + Rr; j++) for (let i = ci - Rr; i <= ci + Rr; i++) {
      const k = cls(i, j);
      if (!k || !inb(i, j)) continue;
      zone[j * W + i] = 5;
      if (k === 2) { put(i, j, P.m); continue; }
      const dx = i - cx, dy = j - cy, lu = dx * ca + dy * sa, lv = -dx * sa + dy * ca, u = lu / L + 0.5;
      const edge = !cls(i - 1, j) || !cls(i + 1, j) || !cls(i, j - 1) || !cls(i, j + 1);
      let col = P.b;
      if (edge) col = !cls(i - 1, j + 1) ? P.l : P.o;
      else if (abs(lv) < 0.5 && u < 0.88) col = P.m;
      else if (kind !== 2 && L >= 9 && ((lu - abs(lv) * 1.25 + 60) % 3) < 0.75) col = P.v;
      else if (holes && ih(i, j, 91) < 0.07) continue;
      put(i, j, col);
    }
  };
  // a waterlogged twig: bark with a lit side and a shadow, sometimes a side shoot
  const twig = (x0, y0, a, L, thin = false) => {
    const pts = [];
    let x = x0, y = y0;
    const line = [];
    for (let k = 0; k < L; k++) { a += (R() - 0.5) * 0.3; x += cos(a); y += sin(a); line.push([round(x), round(y)]); }
    if (L > 8 && R() < 0.55) {
      const s = line[(L * (0.3 + R() * 0.4)) | 0];
      let bx = s[0], by = s[1], ba = a + (R() < 0.5 ? 0.75 : -0.75);
      for (let k = 0, n = 3 + ((R() * 4) | 0); k < n; k++) { bx += cos(ba); by += sin(ba); line.push([round(bx), round(by)]); }
    }
    const S = new Set(line.map(([i, j]) => i * 65536 + j));
    for (const [i, j] of line) {
      pts.push([i, j, BARK.m]);
      if (!thin && !S.has((i - 1) * 65536 + j + 1)) pts.push([i - 1, j + 1, BARK.l]);
    }
    for (const [i, j] of line) if (!S.has((i + 1) * 65536 + j - 1)) pts.push([i + 1, j - 1, BARK.d]);
    drawSet(pts, 0.62);
  };
  // a pebble: 2-4 texels, an irregular outline, lit corner (bottom-left), dark corner (top-right), its shadow
  const PEB = [GRAVEL, ['#c8a07a', '#a8805a', '#8a6444', '#6a4a32', '#4a3424'].map(rgb), ['#c8c8c0', '#a8a8a0', '#8a8a84', '#6a6a66', '#4a4a48'].map(rgb)];
  // [v38 lake] an outlined stone (a dark rim on the shadow side), a lit face toward the sun, a highlight texel
  const pebble = (i0, j0, sz, pal, tone) => {
    const w = sz + (sz > 2 ? 1 : 0), cells = [];
    for (let y = 0; y < sz; y++) for (let x = 0; x < w; x++) {
      const cx = x === 0 || x === w - 1, cy = y === 0 || y === sz - 1;
      if (cx && cy && sz > 2) continue;
      cells.push([x, y]);
    }
    const S = new Set(cells.map(([x, y]) => x * 64 + y));
    const pts = cells.map(([x, y]) => {
      let t = tone;
      const rimDark = !S.has((x + 1) * 64 + y) || !S.has(x * 64 + y - 1);
      const rimLit = !S.has((x - 1) * 64 + y) || !S.has(x * 64 + y + 1);
      if (rimDark && !rimLit) t = min(4, tone + 2);
      else if (rimLit && !rimDark) t = max(0, tone - 1);
      if (sz > 2 && x === 1 && y === sz - 2) t = 0;
      return [i0 + x, j0 + y, pal[t]];
    });
    drawSet(pts, 0.62);
  };

  // ---------------------------------------------------------------- chara (the middle)
  // [v38 lake] a stonewort bed: the silt under it is a flat dark olive (in clumps, with a one-texel darker edge),
  // and on it stand distinct whorled sprigs on a jittered grid: a dark node, 5-7 arms in two greens, lit tips on
  // the sun side, a stem to a second whorl on some, each throwing its little shadow
  const carAt = (x, z) => fbm(x * 0.4 + 20, z * 0.4, 17);
  const carB = (x) => max(0, (-11.5 - x) / 2) * 0.2 + max(0, (x - DEEP_X + 1.5) / 1.5) * 0.2;
  for (let j = 1; j < H - 1; j++) for (let i = 1; i < W - 1; i++) {
    const x = wx(i), z = wz(j);
    if (x < -16 || x > DEEP_X + 2) continue;
    const zi = zone[j * W + i];
    if (zi === 3) continue;
    const car = carAt(x, z) + (vn(x * 2.4, z * 2.4, 47) - 0.5) * 0.04 - carB(x);
    if (car > 0.682) { put(i, j, vn(x * 3.3, z * 3.3, 87) > 0.55 ? CHBED[1] : CHBED[0]); zone[j * W + i] = 4; }
    else if (car > 0.676) { put(i, j, CHBED[2]); zone[j * W + i] = 4; }
  }
  const sprigs = [];
  for (let j = 5; j < H - 5; j += 10) for (let i = 5; i < W - 5; i += 10) {
    const ox = i + floor(ih(i, j, 23) * 7) - 3, oy = j + floor(ih(i, j, 29) * 7) - 3;
    const x = wx(ox), z = wz(oy);
    if (x < -16.5 || x > DEEP_X + 2.5) continue;
    const zo = zAt(ox, oy);
    if (zo === 3 || zo === 5) continue;
    const car = carAt(x, z) - carB(x);
    if (car < 0.63) continue;
    if (ih(i, j, 37) > min(0.92, (car - 0.63) * 10)) continue;
    sprigs.push([ox, oy, ih(i, j, 31), ih(i, j, 33)]);
  }
  const whorl = (ox, oy, h1, h2, pts) => {
    const arms = 5 + ((h1 * 3) | 0), a0 = h2 * PI * 2;
    pts.push([ox, oy, CHARA[3]]);
    for (let a = 0; a < arms; a++) {
      const ang = a0 + (a / arms) * PI * 2 + (ih(ox + a, oy, 35) - 0.5) * 0.5;
      const L = 3 + (ih(ox, oy + a, 39) > 0.7 ? 1 : 0);
      for (let k = 1; k <= L; k++) {
        const bend = k > 2 ? 0.35 : 0; // the arm curls a little at its end
        const px = ox + round(cos(ang + bend) * k), py = oy + round(sin(ang + bend) * k);
        const sunny = -cos(ang) + sin(ang) > 0.0; // the arm points toward the sun (-i, +j)
        pts.push([px, py, k === L ? (sunny ? CHARA[0] : CHARA[1]) : k === 1 ? CHARA[3] : CHARA[2]]);
      }
    }
  };
  for (const [ox, oy, h1, h2] of sprigs) {
    const pts = [];
    whorl(ox, oy, h1, h2, pts);
    if (h1 > 0.62) {
      const sa = h2 * 9.1, nx = ox + round(cos(sa) * 6), ny = oy + round(sin(sa) * 6);
      for (let k = 1; k < 6; k++) pts.push([ox + round(cos(sa) * k), oy + round(sin(sa) * k), CHARA[2]]);
      whorl(nx, ny, 1 - h1, h1 * 0.7, pts);
    }
    drawSet(pts, 0.72);
  }

  // ---------------------------------------------------------------- olive patches: moss mats
  // [v39 lake] a dense mat of distinct sprigs (a dark foot, a stem of 2-3 texels, a lit tip on the sun side, a side
  // twig on some), thinning out over the fringe so the mat's edge is made of sprigs, never an outlined stain
  {
    const MOSS = ['#c4dc7a', '#86ac4a', '#5a8236', '#36552a'].map(rgb);
    let placed = 0;
    for (let j0 = 4; j0 < H - 4; j0 += 3) for (let i0 = 4; i0 < W - 4; i0 += 3) {
      const i = i0 + ((R() * 3) | 0) - 1, j = j0 + ((R() * 3) | 0) - 1;
      if (zone[j * W + i] !== 2) continue;
      const inner = zAt(i - 3, j) === 2 && zAt(i + 3, j) === 2 && zAt(i, j - 3) === 2 && zAt(i, j + 3) === 2;
      if (R() < (inner ? 0.12 : 0.6)) continue; // dense inside, sparse over the fringe
      const L = 2 + (R() < 0.45 ? 1 : 0), lean = R() < 0.3 ? -1 : R() < 0.5 ? 1 : 0;
      const pts = [[i, j, MOSS[3]]];
      for (let k = 1; k <= L; k++) pts.push([i + (k === L ? lean : 0), j - k, k === L ? (lean <= 0 ? MOSS[0] : MOSS[1]) : MOSS[2]]);
      if (R() < 0.4) { const sd = R() < 0.5 ? -1 : 1; pts.push([i + sd, j - 1, MOSS[2]], [i + sd * 2, j - 2, MOSS[1]]); }
      const S = new Set(pts.map(([a, b2]) => a * 65536 + b2));
      for (const [a, b2] of pts) if (!S.has((a + 1) * 65536 + b2 + 1) && zAt(a + 1, b2 + 1) !== 5) mul(a + 1, b2 + 1, 0.72);
      for (const [a, b2, c] of pts) put(a, b2, c);
      placed++;
    }
    for (let n = 0; n < 2500; n++) { // a scrap of old leaf caught in a mat now and then
      const i = 2 + ((R() * (W - 4)) | 0), j = 2 + ((R() * (H - 4)) | 0);
      if (zone[j * W + i] !== 2 || R() > 0.08) continue;
      stamp(i, j, ['bl'], { b: rgb('#5a4a30'), l: rgb('#8a7448') }, { shadow: 0.8 });
    }
  }

  // ---------------------------------------------------------------- the Deep Hole's litter
  // a sunken bottle (half buried, green glass, a faded label, its cork still in) and a lost spoon lure on its line
  const nearZone = (x, z, want, r = 1.5) => {
    let i = ti(x), j = tj(z);
    for (let t = 0; t < 200; t++) {
      if (free(i, j, 12, (zz) => zz === want)) return [i, j];
      i = ti(x + (R() - 0.5) * 2 * r); j = tj(z + (R() - 0.5) * 2 * r);
    }
    return null;
  };
  const bottle = (i0, j0) => {
    const HWc = (c) => (c < 1 ? 2 : c < 15 ? 3 : c < 16 ? 2.6 : c < 18 ? 2 : c < 22 ? 1 : c < 23 ? 2 : c < 25 ? 1 : -1);
    const pts = [];
    const ins = (c, r) => abs(r) <= HWc(c);
    for (let c = 0; c < 25; c++) for (let r = -3; r <= 3; r++) {
      if (!ins(c, r)) continue;
      const hwc = HWc(c);
      const edge = !ins(c - 1, r) || !ins(c + 1, r) || !ins(c, r - 1) || !ins(c, r + 1);
      let col;
      if (c >= 23) col = edge ? rgb('#5a4028') : rgb('#b08a5a'); // the cork
      else if (edge) col = rgb('#1c3626');
      else if (r === hwc - 1 && c > 1 && c < 14 && c !== 7 && c !== 8) col = rgb('#b8e8c0'); // the glint along the lit side
      else if (r <= -hwc + 1) col = rgb('#2a5a3c');
      else if (c >= 4 && c <= 9 && abs(r) <= 1 && ih(i0 + c, j0 + r, 97) > 0.12) col = r === 0 ? rgb('#8a7a50') : rgb('#b8a878'); // the label
      else if (c === 22) col = rgb('#5ea070');
      else col = ih(i0 + c, j0 + r, 95) > 0.85 ? rgb('#5ea070') : rgb('#3e7a52');
      pts.push([i0 + c, j0 + r, col]);
    }
    drawSet(pts, 0.58);
    // silt drifted over its far side (the top of the screen) in a lumpy line
    for (let c = 2; c < 20; c++) {
      const d = 1 + (ih(c, 3, 99) > 0.5 ? 1 : 0) - (c > 16 ? 1 : 0);
      for (let r = 0; r < d; r++) put(i0 + c, j0 - 3 + r, r === d - 1 ? DSILT[0] : DSILT[1]);
    }
  };
  const lure = (i0, j0) => {
    // the line first: a slack curl off the eye, broken in places
    let lx = i0 + 10, ly = j0 + 2, la = -0.3;
    for (let k = 0; k < 46; k++) { la += sin(k * 0.21) * 0.12; lx += cos(la); ly += sin(la) * 0.8; if (k % 9 !== 4) put(round(lx), round(ly), rgb('#9aa6a2')); }
    stamp(i0, j0, [
      'h.h.......',
      '.hrkkkkk..',
      'h.kWWRRwk.',
      '..klwRRoke',
      '...kkkkk..',
    ], { h: rgb('#5a5a62'), r: rgb('#7a7a82'), k: rgb('#2e2e36'), o: rgb('#8a5a3a'), W: rgb('#e8ecf0'), w: rgb('#a8acb4'), R: rgb('#c0342a'), l: rgb('#f8f8f8'), e: rgb('#7a7a82') });
  };
  { const p = nearZone(22.6, 0.9, 3); if (p) bottle(p[0], p[1]); }
  { const p = nearZone(15.0, -6.6, 3); if (p) lure(p[0], p[1]); }
  { const p = nearZone(24.5, -4.6, 3, 2); if (p) bottle(p[0], p[1]); }
  // [v38 lake] (r2) bigger anchored junk on the deep floor right of the wreck (it was a flat dead slate): an old tyre
  // half full of silt with weed growing out of it, a lost oar half buried, a tangle of old mooring rope
  const tyre = (i0, j0) => {
    const pts = [];
    const RO = 9, RI = 4.6, AS = 0.72; // the ring is seen at a slant: squashed across the screen's height
    for (let y = -RO; y <= RO; y++) for (let x = -RO - 1; x <= RO + 1; x++) {
      const yy = y / AS, r = Math.hypot(x, yy) + (ih(i0 + x, j0 + y, 151) - 0.5) * 0.5;
      if (r > RO + 0.5 * AS || (y / AS) * (y / AS) + x * x > (RO + 0.6) * (RO + 0.6)) continue;
      const a = Math.atan2(yy, x);
      let col;
      if (r < RI) { // silt inside the rim, a darker lee under the near lip
        col = yy < -RI * 0.35 ? DSILT[3] : ih(i0 + x, j0 + y, 153) > 0.93 ? DSILT[0] : DSILT[2];
      } else if (r < RI + 1) col = rgb('#26262c'); // the inner lip
      else if (r > RO - 0.6) col = rgb('#2a2a30'); // the outline
      else {
        const lit = Math.cos(a - 2.4); // toward the sun (up-left)
        const tread = ((a * 18 / PI) % 2 + 2) % 2 < 1 && r > RO - 2.4;
        col = lit > 0.55 ? (tread ? rgb('#7a7a84') : rgb('#a4a4ac')) : lit > -0.2 ? (tread ? rgb('#4e4e58') : rgb('#6a6a74')) : (tread ? rgb('#383840') : rgb('#46464e'));
      }
      pts.push([i0 + x, j0 + y, col]);
    }
    drawSet(pts, 0.56);
    // weed out of the silt in the middle: 4 blades, a dark outline side, a lit tip
    for (let b = 0; b < 4; b++) {
      let x = i0 + (b - 1.5) * 1.6, y = j0 + 1, a = -PI / 2 + (b - 1.5) * 0.45;
      const L = 9 + ((ih(b, 3, 155) * 7) | 0);
      for (let k = 0; k < L; k++) {
        a += sin(k * 0.5 + b) * 0.09;
        x += cos(a) * 0.9; y += sin(a) * 0.9;
        put(round(x), round(y), k > L - 3 ? rgb('#a8c860') : rgb('#5e8a34'));
        put(round(x) + 1, round(y), rgb('#2e4a1c'));
      }
    }
    // silt drifted against its up-current side
    for (let x = -RO + 2; x < RO - 2; x++) { const d = 1 + (ih(x, 1, 157) > 0.5 ? 1 : 0); for (let r = 0; r < d; r++) put(i0 + x, j0 - Math.round(RO * AS) - 1 + r, r === d - 1 ? DSILT[0] : DSILT[1]); }
  };
  const oar = (i0, j0, a) => {
    const pts = [], ca = cos(a), sa = sin(a);
    const L = 46, BL = 15;
    for (let u = 0; u < L + BL; u++) {
      const blade = u >= L;
      const hw = blade ? (u < L + 3 ? 1.5 + (u - L) * 0.8 : u > L + BL - 2 ? 2.6 : 3.4) : u < 4 ? 1.5 : 1.0; // a grip knob, the loom, the blade
      for (let v = -Math.ceil(hw); v <= Math.ceil(hw); v++) {
        if (Math.abs(v) > hw) continue;
        if (!blade && u > 18 && u < 27 && ih(u, 0, 159) < 0.8) continue; // buried under the silt here
        const edge = Math.abs(v) > hw - 0.9;
        const col = edge ? (v < 0 ? rgb('#c49a62') : rgb('#3a2414')) : blade && Math.abs(v) < 0.5 ? rgb('#7a5430') : (u % 9 === 0 ? rgb('#6a4628') : rgb('#9a7244'));
        pts.push([round(i0 + ca * u - sa * v), round(j0 + sa * u + ca * v), col]);
      }
    }
    drawSet(pts, 0.6);
    for (let u = 18; u < 27; u++) put(round(i0 + ca * u), round(j0 + sa * u) - 1, DSILT[0]); // the silt bar over the buried bit
  };
  const rope = (i0, j0) => {
    const pts = new Map();
    for (let k = 0; k < 520; k++) {
      const t = k / 520 * PI * 2 * 2.2;
      const x = i0 + 12 * sin(t) + 5 * sin(t * 2.3 + 1), y = j0 + 7 * cos(t * 1.3) + 3 * sin(t * 3.1);
      for (const [dx, dy] of [[0, 0], [1, 0]]) {
        const i = round(x) + dx, j = round(y) + dy;
        const ply = ((k >> 3) + dx) % 2 === 0;
        pts.set(i * 65536 + j, [i, j, dx ? rgb('#4a3a20') : ply ? rgb('#c8b07a') : rgb('#8e7646')]);
      }
    }
    // a frayed end
    for (let q = 0; q < 4; q++) put(i0 + 13 + q, j0 + (q & 1) - 1, rgb('#b8a070'));
    drawSet([...pts.values()], 0.62);
  };
  { const p = nearZone(24.2, -5.3, 3, 1.0); if (p) tyre(p[0], p[1]); }
  { const p = nearZone(21.6, -6.2, 3, 1.0); if (p) oar(p[0], p[1], -0.3); }
  { const p = nearZone(25.4, -3.9, 3, 1.0); if (p) rope(p[0], p[1]); }
  // [v38 lake] (r1b) sunken branches: a waterlogged limb 3 texels thick (an outline, a lit upper edge, bark ticks),
  // forked side twigs, a stub where a twig snapped off; leaves have caught against its up-current side
  const branch = (i0, j0, a, L) => {
    const line = [];
    let x = i0, y = j0;
    for (let k = 0; k < L; k++) { a += (R() - 0.5) * 0.16; x += cos(a); y += sin(a); line.push([x, y, a]); }
    const pts = new Map();
    const set = (i, j, c, pr) => { const kk = i * 65536 + j; const o = pts.get(kk); if (!o || o[1] < pr) pts.set(kk, [c, pr]); };
    const limb = (seg, wdt) => {
      for (const [lx, ly, la] of seg) {
        const nx = -sin(la), ny = cos(la);
        for (let q = -wdt - 1; q <= wdt + 1; q++) {
          const i = round(lx + nx * q * 0.5), j = round(ly + ny * q * 0.5);
          const lit = (ny - nx) * q; // > 0: the side toward the sun (-i, +j)
          if (abs(q) > wdt) set(i, j, rgb('#20160c'), 1);
          else set(i, j, abs(q) < 0.5 ? (ih(i, j, 113) > 0.8 ? BARK.d : BARK.m) : lit > 0 ? BARK.l : BARK.d, 2);
        }
      }
    };
    limb(line, 2);
    for (let b = 0; b < 3; b++) {
      const s0 = line[(L * (0.2 + b * 0.25 + R() * 0.1)) | 0];
      const ba = s0[2] + (R() < 0.5 ? 0.7 : -0.7), seg = [];
      let bx = s0[0], by = s0[1];
      for (let k = 0, n = 8 + ((R() * 12) | 0); k < n; k++) { bx += cos(ba + (R() - 0.5) * 0.3); by += sin(ba); seg.push([bx, by, ba]); }
      limb(seg, 1);
    }
    drawSet([...pts].map(([kk, [cc]]) => [floor(kk / 65536), kk % 65536, cc]), 0.56);
  };
  for (const [x, z] of [[17.2, 2.6], [23.4, -7.4], [13.4, -1.2]]) { const p = nearZone(x, z, 3, 2); if (p) branch(p[0] - 20, p[1], R() * PI * 2, 42 + ((R() * 24) | 0)); }

  const deepPick = (tries = 40) => {
    for (let t = 0; t < tries; t++) {
      const i = (R() * W) | 0, j = (R() * H) | 0;
      if (zone[j * W + i] === 3) return [i, j];
    }
    return null;
  };
  // [v38 lake] (r1b) fewer, bigger leaves gathered in drifts (the hollows and the lee of the mounds, where the silt
  // settles them), not confetti spread evenly over the floor
  const drift = (i, j) => { const x = wx(i), z = wz(j); fAt(x, z); return (0.62 - F[8]) * 2.2 + (F[10] - 0.5) * 0.8; };
  for (let n = 0; n < 1400; n++) {
    const p = deepPick();
    if (!p) continue;
    const [i, j] = p, kind = R();
    if (R() > drift(i, j)) continue;
    if (kind < 0.62) {
      const lk = R() < 0.45 ? 0 : R() < 0.6 ? 1 : 2;
      const L = lk === 2 ? 14 + R() * 5 : 11 + R() * 6;
      const Wd = lk === 0 ? L * 0.62 : lk === 1 ? L * 0.6 : 3;
      const pal = LEAVES[lk === 1 ? (R() < 0.6 ? 1 : 2) : R() < 0.2 ? 3 : R() < 0.5 ? 2 : 0];
      leaf(i, j, R() * PI * 2, L, Wd, lk, pal, R() < 0.4);
    } else if (kind < 0.86) twig(i, j, R() * PI * 2, 8 + ((R() * 14) | 0), R() < 0.3);
    else if (kind < 0.96) {
      // a half-buried clam: ridged valve, a dark hinge line, silt drifted over its lower lip
      stamp(i, j, ['..ooo..', '.oWwWo.', 'oWwWwbo', 'lWlWlbo', '.sSSSs.'], { o: rgb('#4a3a2a'), W: rgb('#e8dcc0'), w: rgb('#b8a888'), b: rgb('#8a7650'), l: rgb('#f4ead2'), s: DSILT[1], S: DSILT[0] });
    } else stamp(i, j, ['.k.', 'kWk', '.k.'], { k: rgb('#6a5a44'), W: SHELL }, { shadow: 0.7 }); // a shell crumb
  }
  // ---------------------------------------------------------------- clam trails
  // [v37 lake] (fix2) a furrow, not a wire: two grooves either side of a ploughed-up middle, a lit lip on the sun
  // side, and the mussel that made it sitting at the end (a ridged shell with its own shadow)
  for (let n = 0, made = 0; n < 90 && made < 12; n++) {
    let i = (R() * W) | 0, j = (R() * H) | 0;
    const z0 = zone[j * W + i];
    if (z0 !== 0 && z0 !== 1 && z0 !== 2) continue;
    made++;
    const L = 60 + ((R() * 160) | 0);
    let a = R() * PI * 2, lx = i, ly = j;
    const mid = SAND[1], lip = SAND[0];
    for (let k = 0; k < L; k++) {
      a += (R() - 0.5) * 0.4;
      const fx = lx + cos(a), fy = ly + sin(a);
      lx = fx; ly = fy;
      i = round(fx); j = round(fy);
      if (i < 4 || j < 4 || i >= W - 4 || j >= H - 4) break;
      const px = -sin(a), py = cos(a);
      put(i, j, mid);
      put(round(fx + px * 1.5), round(fy + py * 1.5), GROOVE);
      put(round(fx - px * 1.5), round(fy - py * 1.5), GROOVE);
      const side = (px * -sun.x + py * -sun.y) > 0 ? 1 : -1;
      const ox = round(fx + px * 2.6 * side), oy = round(fy + py * 2.6 * side);
      const lc = get(ox, oy);
      if (lc[0] !== GROOVE[0] || lc[1] !== GROOVE[1]) put(ox, oy, lip);
    }
    const CL = ['..kkkk..', '.kWWWwk.', 'kWwwwwbk', 'kwbwbwbk', '.kkkkkk.'];
    const P = { k: rgb('#3e3024'), W: rgb('#f4ecd4'), w: rgb('#cbbb92'), b: rgb('#8a7650') };
    for (let y = 0; y < 5; y++) for (let x = 0; x < 8; x++) if (CL[y][x] !== '.') mul(i + x - 3, j + y - 3, 0.62);
    for (let y = 0; y < 5; y++) for (let x = 0; x < 8; x++) { const ch = CL[y][x]; if (ch !== '.') put(i + x - 4, j + y - 2, P[ch]); }
  }

  // ---------------------------------------------------------------- [v38 lake] life on the open sand
  const sandPick = (r = 6, tries = 40, ok = (z) => z <= 2) => {
    for (let t = 0; t < tries; t++) {
      const i = 8 + ((R() * (W - 16)) | 0), j = 8 + ((R() * (H - 16)) | 0);
      if (ok(zone[j * W + i]) && free(i, j, r, ok)) return [i, j];
    }
    return null;
  };
  const onSand = (z) => z <= 2;
  // [v38 lake] cobble beds: a few big flat stones (7-9 texels) with small ones packed round them, so the open sand
  // has mid-sized things to read at the far zoom, not only specks
  for (let n = 0; n < 80; n++) { // [v38 lake] (r1b) more cobble beds
    const p = sandPick(10, 60);
    if (!p) continue;
    const pal = PEB[R() < 0.6 ? 0 : 1]; // (warm darker stone: the pale grey sank into the lit sand)
    const big = 1 + ((R() * 2.2) | 0);
    for (let q = 0; q < big; q++) pebble(p[0] + q * 8 - 4 + ((R() * 3) | 0), p[1] + ((R() * 5) | 0) - 2, 6 + ((R() * 3) | 0), pal, 2);
    for (let q = 0; q < 5; q++) { const a = R() * PI * 2, d = 7 + R() * 6; pebble(p[0] + round(cos(a) * d), p[1] + round(sin(a) * d * 0.8), R() < 0.5 ? 3 : 2, pal, 1 + ((R() * 2) | 0)); }
  }
  // pebble scatters: 3-8 stones, a mix of sizes and three kinds of stone
  for (let n = 0; n < 300; n++) {
    const p = sandPick(7);
    if (!p) continue;
    const pal = PEB[R() < 0.55 ? 0 : R() < 0.5 ? 1 : 2], cnt = 2 + ((R() * 5) | 0);
    for (let q = 0; q < cnt; q++) {
      const a = R() * PI * 2, d = q === 0 ? 0 : 4 + R() * 7;
      pebble(p[0] + round(cos(a) * d), p[1] + round(sin(a) * d * 0.8), q === 0 ? 4 + ((R() * 2) | 0) : R() < 0.5 ? 3 : 2, pal, 1 + ((R() * 2) | 0));
    }
  }
  // snails at the ends of their tracks (a faint groove with a smoothed middle)
  // [v38 lake] (r1b) a ramshorn snail, big enough to read: a flat coiled shell (outline, lit whorls, the dark
  // spiral groove, a glint) with its foot and feelers out in front
  const SNAIL = ['..ooooo..', '.oLHLllo.', 'oLLkkkllo', 'oLkLLlkbo', 'oLkLskbbo', 'olkllkbbo', '.olkkkbo.', '..ooooo..'];
  const SNP = { o: rgb('#2e2012'), L: rgb('#d0a868'), H: rgb('#f4dca0'), l: rgb('#a8804a'), b: rgb('#7a5a34'), k: rgb('#4a3220'), s: rgb('#5a4228') };
  for (let n = 0; n < 44; n++) {
    const p = sandPick(14);
    if (!p) continue;
    let [i, j] = p, a = R() * PI * 2, fx = i, fy = j;
    const L = 24 + ((R() * 40) | 0);
    for (let k = 0; k < L; k++) {
      a += (R() - 0.5) * 0.5;
      fx += cos(a); fy += sin(a);
      const ci = round(fx), cj = round(fy);
      if (!onSand(zAt(ci, cj))) break;
      mul(ci, cj, 0.86);
      if ((k & 3) !== 3) { const lx = round(fx - 0.7), ly = round(fy + 0.7); if (lx !== ci || ly !== cj) { const c0 = get(lx, ly); put(lx, ly, [min(255, c0[0] * 1.08 + 8), min(255, c0[1] * 1.08 + 8), min(255, c0[2] * 1.05 + 5)]); } }
      i = ci; j = cj;
    }
    // its foot and feelers, out in front (drawn first, the shell sits over the foot's root)
    for (let k = 3; k <= 6; k++) put(i + round(cos(a) * k), j + round(sin(a) * k), k === 6 ? rgb('#8a8670') : rgb('#b4ae92'));
    for (const da of [0.55, -0.55]) for (let k = 1; k <= 2; k++) put(i + round(cos(a) * 6 + cos(a + da) * k), j + round(sin(a) * 6 + sin(a + da) * k), rgb('#4a4838'));
    stamp(i - 4, j - 4, SNAIL, SNP, { flip: cos(a) < 0 });
  }
  // crayfish burrow chimneys: a ring of mud pellets round a dark hole, lit on the sun side
  for (let n = 0; n < 48; n++) { // [v38 lake] (r3) more burrows
    const p = sandPick(9);
    if (!p) continue;
    const [ci, cj] = p;
    for (let y = -8; y <= 8; y++) for (let x = -8; x <= 8; x++) {
      const d = hypot(x, y * 1.15), dot = (-x + y) / (d || 1) / 1.414; // > 0: toward the sun
      if (d < 7.2 && d > 5.4 && dot < -0.2) mul(ci + x, cj + y, 0.74); // the lee shadow
    }
    for (let y = -6; y <= 6; y++) for (let x = -6; x <= 6; x++) {
      const d = hypot(x, y * 1.15) + (ih(ci + x, cj + y, 101) - 0.5) * 0.6, dot = (-x + y) / (hypot(x, y) || 1) / 1.414;
      const i = ci + x, j = cj + y;
      if (d < 2.1) put(i, j, rgb('#4a301c')); // [v38 lake] a red-brown dark (the shallows' blue lift turned near-black navy)
      else if (d < 2.9) put(i, j, dot < 0 ? rgb('#a08a68') : rgb('#5a3e26')); // the inner wall: lit across from the sun
      else if (d < 5.6) {
        const pel = ih(floor((i + 40) / 2), floor((j + 40) / 2), 103);
        if (pel > 0.3) put(i, j, ((i & 1) === 0 && (j & 1) === 1) ? (dot > 0 ? rgb('#c0aa82') : rgb('#9a8462')) : dot > 0 ? rgb('#9a8462') : rgb('#7a6648'));
        else put(i, j, rgb('#6a5840'));
      } else continue;
      if (inb(i, j)) zone[j * W + i] = 5;
    }
  }
  // half-buried mussels in little groups
  const MUS = { o: rgb('#3e2a18'), b: rgb('#5a4226'), s: rgb('#6a5a3c'), l: rgb('#c8b890'), S: SAND[1] }; // [v38 lake] brown-black freshwater mussels
  // [v38 lake] (r1b) bigger: a ridged valve with a lit lip and its growth lines, silt drifted over one end
  const MUSR = [['..ooooo.', '.olbsbbo', 'olbbsbbo', 'olbsbbso', '.SSSSSS.'], ['.ooo.', 'olbbo', 'olsbo', 'olbbo', 'olbso', '.SSS.']];
  for (let n = 0; n < 60; n++) {
    const p = sandPick(8);
    if (!p) continue;
    for (let q = 0, c = 1 + ((R() * 4) | 0); q < c; q++) stamp(p[0] + ((R() * 8) | 0) - 4, p[1] + ((R() * 6) | 0) - 3, MUSR[(R() * 2) | 0], MUS, { flip: R() < 0.5 });
  }
  // sculpins resting on the sand: wide flat head, big fanned pectorals, saddles, eyes on top
  const sculpin = (cx, cy, ang, L) => {
    const ca = cos(ang), sa = sin(ang), Rr = ceil(L * 0.7);
    const hwf = (u) => (u < 0.12 ? 1.0 + (0.12 - u) * 12 : u < 0.2 ? 0.9 : u < 0.6 ? 0.9 + ((u - 0.2) / 0.4) * 1.7 : u < 0.97 ? 2.6 * sqrt(max(0, 1 - pow((u - 0.6) / 0.38, 2))) + 0.4 : -1);
    const fin = (u) => (u > 0.5 && u < 0.72 ? 4.6 * sin(((u - 0.5) / 0.22) * PI) : 0);
    const cls = (i, j) => {
      const dx = i - cx, dy = j - cy, lu = dx * ca + dy * sa, lv = -dx * sa + dy * ca, u = lu / L + 0.5;
      if (u < 0 || u > 1) return 0;
      const w = hwf(u);
      if (abs(lv) <= w) return 1;
      if (abs(lv) <= max(w, fin(u))) return 2;
      return 0;
    };
    const pts = [];
    const ci = round(cx), cj = round(cy);
    for (let j = cj - Rr; j <= cj + Rr; j++) for (let i = ci - Rr; i <= ci + Rr; i++) {
      const k = cls(i, j);
      if (!k) continue;
      const dx = i - cx, dy = j - cy, lu = dx * ca + dy * sa, lv = -dx * sa + dy * ca, u = lu / L + 0.5;
      const edge = !cls(i - 1, j) || !cls(i + 1, j) || !cls(i, j - 1) || !cls(i, j + 1);
      let col;
      if (edge) col = rgb('#2a2014');
      else if (k === 2) col = (floor(lu + 40) & 1) ? rgb('#8a7656') : rgb('#5e4c36');
      else if (u > 0.8 && u < 0.88 && abs(abs(lv) - 1.2) < 0.7) col = abs(lv) > 1.2 ? rgb('#e8d890') : rgb('#1a140e');
      else if ((u > 0.26 && u < 0.33) || (u > 0.45 && u < 0.51) || (u > 0.63 && u < 0.68 && abs(lv) > 0.8)) col = rgb('#4a3a28');
      else col = vn(i * 0.6, j * 0.6, 105) > 0.62 ? rgb('#a89070') : vn(i * 0.5, j * 0.5, 107) < 0.3 ? rgb('#5e4a34') : rgb('#7a6448');
      if (u < 0.12 && !edge) col = (floor(lv + 40) & 1) ? rgb('#8a7656') : rgb('#6a5640');
      pts.push([i, j, col]);
    }
    drawSet(pts, 0.62);
  };
  for (let n = 0; n < 7; n++) { const p = sandPick(16); if (p) sculpin(p[0], p[1], R() * PI * 2, 17 + R() * 4); }
  // quillwort: rosettes of short stiff spikes in little colonies
  const rosette = (ci, cj, n, Lm) => {
    const pts = [];
    for (let a = 0; a < n; a++) {
      const ang = (a / n) * PI * 2 + (ih(ci, cj + a, 109) - 0.5) * 0.5, L = max(2, round(Lm * (0.6 + ih(ci + a, cj, 111) * 0.4)));
      const sunny = -cos(ang) + sin(ang) > 0.2;
      for (let k = 1; k <= L; k++) pts.push([ci + round(cos(ang) * k), cj + round(sin(ang) * k), k === L ? (sunny ? rgb('#b4d468') : rgb('#6e9a40')) : k === 1 ? rgb('#2a4a24') : rgb('#4e7a34')]);
    }
    pts.push([ci, cj, rgb('#1e3018')]);
    drawSet(pts, 0.7);
  };
  for (let n = 0; n < 28; n++) {
    const p = sandPick(10);
    if (!p) continue;
    for (let q = 0, c = 3 + ((R() * 6) | 0); q < c; q++) {
      const a = R() * PI * 2, d = 4 + R() * 12;
      const i = p[0] + round(cos(a) * d), j = p[1] + round(sin(a) * d);
      if (onSand(zAt(i, j))) rosette(i, j, 10 + ((R() * 6) | 0), 4 + R() * 4); // [v38 lake] (r1b) bigger rosettes
    }
  }
  // blown-in leaves and twigs, shell bits ([v38 lake] twice as many)
  for (let n = 0; n < 140; n++) {
    const p = sandPick(7);
    if (!p) continue;
    const k = R();
    if (k < 0.5) { const lk = R() < 0.5 ? 0 : 1, L = 8 + R() * 4; leaf(p[0], p[1], R() * PI * 2, L, L * 0.6, lk, LEAVES[lk === 1 ? 1 : R() < 0.5 ? 0 : 3]); }
    else if (k < 0.8) twig(p[0], p[1], R() * PI * 2, 7 + ((R() * 10) | 0), R() < 0.4);
    else stamp(p[0], p[1], ['.oo.', 'oWwo', '.bb.'], { o: rgb('#6a5a44'), W: rgb('#f4ecd8'), w: rgb('#cbbb92'), b: rgb('#9a8a68') });
  }
  // [v38 lake] (r3) sprouting tape-grass and pondweed tufts: 4-9 short blades fanned down-current from a dark root,
  // two greens and a lit tip, each with its shadow; colonies along the gold/green fringe and scattered over the sand
  const tuftAt = (ci, cj, n, Lm) => {
    const pts = [], base = Math.atan2(cd.z, cd.x);
    for (let b = 0; b < n; b++) {
      let a = base + (b / max(1, n - 1) - 0.5) * 1.5 + (ih(ci + b, cj, 183) - 0.5) * 0.4, x = ci, y = cj;
      const L = max(3, round(Lm * (0.55 + ih(ci, cj + b, 185) * 0.45))), bend = (ih(ci + b, cj + b, 187) - 0.5) * 0.12;
      for (let k = 0; k < L; k++) {
        a += bend; x += cos(a); y += sin(a);
        pts.push([round(x), round(y), k >= L - 1 ? rgb('#b8d86a') : k < 1 ? rgb('#2a4a20') : (b & 1) ? rgb('#5e9238') : rgb('#467a2c')]);
      }
    }
    pts.push([ci, cj, rgb('#1e3018')], [ci + 1, cj, rgb('#2a4a20')]);
    drawSet(pts, 0.66);
  };
  const fringe = (i, j) => { const z0 = zAt(i, j); return z0 <= 2 && [[14, 0], [-14, 0], [0, 14], [0, -14]].some(([a, b]) => { const z1 = zAt(i + a, j + b); return z1 <= 2 && (z1 === 1) !== (z0 === 1); }); };
  for (let n = 0, made = 0; n < 9000 && made < 140; n++) {
    const p = sandPick(6, 20);
    if (!p || !fringe(p[0], p[1])) continue;
    made++;
    for (let q = 0, c = 2 + ((R() * 4) | 0); q < c; q++) { const i = p[0] + ((R() * 18) | 0) - 9, j = p[1] + ((R() * 12) | 0) - 6; if (onSand(zAt(i, j))) tuftAt(i, j, 5 + ((R() * 5) | 0), 9 + R() * 8); }
  }
  for (let n = 0; n < 90; n++) {
    const p = sandPick(10);
    if (!p) continue;
    for (let q = 0, c = 1 + ((R() * 3) | 0); q < c; q++) { const i = p[0] + ((R() * 14) | 0) - 7, j = p[1] + ((R() * 10) | 0) - 5; if (onSand(zAt(i, j))) tuftAt(i, j, 4 + ((R() * 5) | 0), 7 + R() * 8); }
  }
  // [v38 lake] (r3) sunken branches (30-60 texels, 3 wide: a lit top edge, bark, a dark under edge) with side twigs
  // and a silt drift on their up-current side: mid-sized shapes that still read at the far zoom
  const sunkBranch = (i0, j0, a, L) => {
    const pts = [], line = [];
    let x = i0, y = j0;
    for (let k = 0; k < L; k++) { a += (R() - 0.5) * 0.16; x += cos(a); y += sin(a); line.push([round(x), round(y), a]); }
    const S = new Set();
    for (const [i, j] of line) for (const [dx, dy] of [[0, 0], [0, 1], [1, 0], [1, 1]]) S.add((i + dx) * 65536 + j + dy);
    for (const k of S) {
      const i = floor(k / 65536), j = k % 65536;
      const lit = !S.has((i - 1) * 65536 + j + 1), dark = !S.has((i + 1) * 65536 + j - 1);
      pts.push([i, j, lit ? BARK.l : dark ? BARK.d : (ih(i, j, 189) > 0.8 ? BARK.d : BARK.m)]);
    }
    drawSet(pts, 0.6);
    for (let q = 0, n = 2 + ((R() * 3) | 0); q < n; q++) { const s0 = line[(L * (0.2 + R() * 0.6)) | 0]; twig(s0[0], s0[1], s0[2] + (R() < 0.5 ? 0.9 : -0.9), 6 + ((R() * 10) | 0), R() < 0.5); }
  };
  for (let n = 0; n < 30; n++) { const p = sandPick(24, 60); if (p) sunkBranch(p[0], p[1], R() * PI * 2, 30 + ((R() * 30) | 0)); }
  // [v38 lake] (r3) mussel beds: a dense bank of 10-22 mussels packed together, silt between them
  for (let n = 0; n < 26; n++) {
    const p = sandPick(14);
    if (!p) continue;
    for (let q = 0, c = 10 + ((R() * 12) | 0); q < c; q++) { const a = R() * PI * 2, d = R() * 13; stamp(p[0] + round(cos(a) * d * 1.3), p[1] + round(sin(a) * d * 0.8), MUSR[(R() * 2) | 0], MUS, { flip: R() < 0.5 }); }
  }
  // [v38 lake] (r3) more blown-in leaves and twigs in drifts (2-5 together, caught in the same eddy)
  for (let n = 0; n < 90; n++) {
    const p = sandPick(9);
    if (!p) continue;
    for (let q = 0, c = 2 + ((R() * 4) | 0); q < c; q++) {
      const i = p[0] + ((R() * 20) | 0) - 10, j = p[1] + ((R() * 12) | 0) - 6;
      if (!onSand(zAt(i, j))) continue;
      if (R() < 0.65) { const lk = R() < 0.5 ? 0 : 1, L = 8 + R() * 4; leaf(i, j, R() * PI * 2, L, L * 0.6, lk, LEAVES[lk === 1 ? 1 : R() < 0.5 ? 0 : 3]); }
      else twig(i, j, R() * PI * 2, 7 + ((R() * 10) | 0), R() < 0.4);
    }
  }
  // a lost bobber, its line trailing off across the sand
  const bobber = (i0, j0) => {
    let lx = i0 + 2, ly = j0, la = -1.9 + R() * 0.6;
    for (let k = 0; k < 64; k++) { la += sin(k * 0.17 + 1) * 0.09; lx += cos(la); ly += sin(la); if (k % 11 !== 6) put(round(lx), round(ly), rgb('#e0e6de')); }
    stamp(i0, j0, ['..s..', '.kkk.', 'kRHRk', 'kRRrk', 'kWWwk', 'lWWwk', '.kkk.'], { s: rgb('#efe4c4'), k: rgb('#3a1a14'), R: rgb('#d0402c'), H: rgb('#ff9a74'), r: rgb('#8e241a'), W: rgb('#f2eee0'), w: rgb('#b8b2a0'), l: rgb('#fffaf0') }, { shadow: 0.6 });
  };
  for (const [x, z] of [[-9.4, 3.2], [-19.2, -2.6], [2.8, 4.6]]) { const p = nearZone(x, z, 0, 2.5) || nearZone(x, z, 1, 2.5); if (p) bobber(p[0], p[1]); }

  // ---------------------------------------------------------------- scour round rocks, logs and the barge
  const scour = (cx, cz, r, distFn) => {
    // distFn(x, z) -> signed distance to the obstacle's footprint edge (world units)
    const pad = 0.7;
    const i0 = ti(cx - r - pad), i1 = ti(cx + r + pad), j0 = tj(cz - r - pad), j1 = tj(cz + r + pad);
    for (let j = max(0, j0); j <= min(H - 1, j1); j++) for (let i = max(0, i0); i <= min(W - 1, i1); i++) {
      const x = wx(i), z = wz(j);
      const d = distFn(x, z);
      const n1 = ih(i, j, 41);
      // the contact: dark under and just round the foot, stretched down-sun
      const ds = distFn(x - sun.x * 0.18, z - sun.y * 0.18);
      if (d < 0.06 + (n1 - 0.5) * 0.04 || ds < 0.0) { mul(i, j, 0.55); continue; }
      if (d < 0.11 && n1 > 0.4) { mul(i, j, 0.75); continue; }
      // up-current drift (light) and down-current scoop (dark): which side of the obstacle
      const vx = x - cx, vz = z - cz, vl = hypot(vx, vz) || 1;
      const along = (vx * cd.x + vz * cd.z) / vl;
      if (d < 0.5) {
        const k = (0.5 - d) / 0.5 + (n1 - 0.5) * 0.4;
        // [v38 lake] (r1b) in the Deep Hole the drift is the hole's own silt, one step up, in clumps (pale sand there
        // was lifted with the floor into a tan slab with a hard edge behind the wreck)
        if (along < -0.45 && k > 0.45) {
          if (zone[j * W + i] === 3 || cx > DEEP_X) { if (n1 > 0.35 && vn(i * 0.2, j * 0.2, 141) > 0.45) put(i, j, k > 0.8 ? DSILT[1] : DSILT[2]); }
          else if (n1 > 0.35) put(i, j, k > 0.8 ? SAND[0] : SAND[1]);
        }
        else if (along > 0.5 && k > 0.5) mul(i, j, k > 0.8 ? 0.7 : 0.84);
      }
    }
    // gravel within 0.45 of the edge: 3-5 texel stones, lit top-left, dark bottom-right, a shadow
    const deepG = cx > DEEP_X - 1; // [v37 lake] in the Deep Hole the gravel is fewer and darker (no sparkle under navy water)
    const nG = floor((r * 40 + 9) * (deepG ? 0.45 : 1)); // [v37 lake] (fixer) more, finer gravel
    for (let g = 0; g < nG; g++) {
      const a = R() * PI * 2;
      let t = 0;
      for (; t < r + 1; t += 0.04) if (distFn(cx + cos(a) * t, cz + sin(a) * t) > 0) break;
      const rr = t + 0.04 + R() * 0.41;
      const gi = ti(cx + cos(a) * rr), gj = tj(cz + sin(a) * rr);
      const sz = 2 + ((R() * 3) | 0), tone = deepG ? 2 + ((R() * 3) | 0) % 3 : 1 + ((R() * 3) | 0);
      for (let y = 0; y < sz; y++) for (let x = 0; x < sz + 1; x++) mul(gi + x + 1, gj + y - 1, 0.66);
      for (let y = 0; y < sz; y++) for (let x = 0; x < sz + 1; x++) {
        if ((x === 0 || x === sz) && (y === 0 || y === sz - 1) && sz > 1 && R() < 0.5) continue;
        put(gi + x, gj + y, GRAVEL[tone]);
      }
      put(gi, gj + sz - 1, GRAVEL[tone - 1]); // lit corner (toward the sun: -x, +z)
      put(gi + sz, gj, GRAVEL[min(4, tone + 1)]); // dark corner
    }
  };
  for (const r of rocks) {
    const sc = r.size * 0.05 * 0.5 * 1.05;
    scour(r.x, r.z, sc, (x, z) => hypot(x - r.x, z - r.z) - sc);
  }
  for (const L of logs) {
    const dx = cos(L.ry), dz = -sin(L.ry), half = L.len * 0.5, rad = L.r * 1.05;
    scour(L.x, L.z, half + rad, (x, z) => {
      const px = x - L.x, pz = z - L.z;
      const u = max(-half, min(half, px * dx + pz * dz));
      return hypot(px - dx * u, pz - dz * u) - rad;
    });
  }
  for (const o of obstacles) if (o.r > 3) scour(o.x, o.z, o.r * 0.8, (x, z) => hypot((x - o.x) * 0.8, (z - o.z) * 1.3) - o.r * 0.62);

  ctx.putImageData(img, 0, 0);
  void SURF; void THREE;
  return cv;
}
