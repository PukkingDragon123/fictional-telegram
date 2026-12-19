// [v37 lake] The lake bed of the iso lake view, painted once onto a canvas texel by texel
// (0.05 world units a texel, X0..X1 x Z0..Z1) and sampled texel-centred by the bed shader
// (entities/diveScene.js lakeBedMaterial). Integer stamps only, hand-picked ramps, no smooth blends:
//   sand      a warm 5-tone ramp; ripples run across the current with a 1-texel lit crest and a
//             1-texel trough that break and fork
//   zones     golden ripple sand in the shallows, olive silt patches in the middle, dark mud in the
//             Deep Hole with pale shell flecks, maple-leaf litter and twigs
//   chara     plus-shaped stonewort whorls in carpets with ragged edges (the middle)
//   clams     ~10 trails: a groove with a lit lip on the sun side, ending in a little clam
//   scour     round every rock, log and the barge: a dark contact ring and shadow, gravel, a light
//             drift up-current and a dark scoop down-current
//
//   const tex = paintLakeBed({ bedH, obstacles, logs, rocks, X0, X1, Z0, Z1, SURF, DEEP_X });
import * as THREE from 'three';
import { pixTex } from '../critterKit.js';
import { LW, curDir } from './lakeWater.js';

const { floor, sin, cos, abs, max, min, hypot, sqrt, PI, round } = Math;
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
const OLIVE = ['#a6a26a', '#8a8a58', '#6e7046', '#565a3a'].map(rgb);
const MUD = ['#5e5644', '#4e4838', '#36352c', '#2a2a24'].map(rgb);
const SHELL = rgb('#d8ccb0');
const LEAF = ['#6a3a22', '#8a5a2a', '#a87838'].map(rgb);
const TWIG = rgb('#4a3420');
const CHARA = ['#c2d48a', '#8aa860', '#5a7a48', '#344a38'].map(rgb);
const GROOVE = rgb('#8a7650');
const GRAVEL = ['#e8dcc0', '#cfc0a0', '#a8987a', '#7e7258', '#5a5040'].map(rgb);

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
  const wx = (i) => X0 + (i + 0.5) * TX, wz = (j) => Z0 + (j + 0.5) * TX;
  const put = (i, j, c) => { if (i < 0 || j < 0 || i >= W || j >= H) return; const k = (j * W + i) * 4; D[k] = c[0]; D[k + 1] = c[1]; D[k + 2] = c[2]; D[k + 3] = 255; };
  const get = (i, j) => { const k = (j * W + i) * 4; return [D[k], D[k + 1], D[k + 2]]; };
  const mul = (i, j, f) => { if (i < 0 || j < 0 || i >= W || j >= H) return; const k = (j * W + i) * 4; D[k] = D[k] * f; D[k + 1] = D[k + 1] * f; D[k + 2] = D[k + 2] * f; };
  const zone = new Uint8Array(W * H); // 0 sand, 1 shallows, 2 olive, 3 mud, 4 chara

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
  const NF = 8, fld = new Float32Array(CW * CH * NF);
  const rk = [...rocks.map((r) => ({ x: r.x, z: r.z, r: r.size * 0.05 * 0.5 })), ...logs.map((L) => ({ x: L.x, z: L.z, r: L.len * 0.4 }))];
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
  }
  const F = new Float32Array(NF);
  const fAt = (x, z) => {
    const fx = (x - X0) / CG, fz = (z - Z0) / CG;
    const a = min(CW - 2, max(0, floor(fx))), b = min(CH - 2, max(0, floor(fz)));
    const u = fx - a, v = fz - b;
    const k00 = (b * CW + a) * NF, k10 = k00 + NF, k01 = k00 + CW * NF, k11 = k01 + NF;
    for (let q = 0; q < NF; q++) F[q] = (fld[k00 + q] * (1 - u) + fld[k10 + q] * u) * (1 - v) + (fld[k01 + q] * (1 - u) + fld[k11 + q] * u) * v;
  };
  for (let j = 0; j < H; j++) {
    const z = wz(j);
    for (let i = 0; i < W; i++) {
      const x = wx(i);
      const h = hAt(x, z);
      fAt(x, z);
      const n1 = ih(i, j, 1), big = F[0];
      // which zone: the Deep Hole by depth (dithered edge), the shallows by x (a ragged edge)
      const deepK = (-h - 1.1) / 1.4 + (n1 - 0.5) * 0.35 + (F[1] - 0.5) * 0.6;
      const shalK = (-14 - x) / 2.2 + (F[2] - 0.5) * 1.4 + (n1 - 0.5) * 0.25;
      const olive = F[3];
      let c, zn = 0;
      // ripples across the current: a lit crest, a dark trough; they break and fork. [v37 lake] (fixer) the
      // spacing wanders (0.3..0.5), they curl round the rocks, and they break into crescents of uneven length
      const along = (x * -cd.z + z * cd.x);
      // the spacing wander is an added phase (dividing the across-current distance by a varying spacing curled
      // the crests into closed whorls far from the origin: a contour map, not sand)
      const ph = (x * cd.x + z * cd.z) / 0.38 + (F[6] - 0.5) * 3.2 + F[4] * 1.1 + F[7] * 0.6 + sin(along * 2.1 + F[4] * 4) * 0.3;
      const f = ph - floor(ph);
      const seg = vn(along * 1.7 + floor(ph) * 3.1, floor(ph) * 0.7, 17);
      const brk = F[5] * 0.55 + seg * 0.6 - 0.05;
      if (deepK > 0.5) {
        zn = 3;
        const m = big + (n1 - 0.5) * 0.25;
        c = MUD[m > 0.62 ? 0 : m > 0.42 ? 1 : m > 0.25 ? 2 : 3];
        if (n1 > 0.994) c = SHELL;
      } else {
        if (shalK > 0.5) {
          zn = 1;
          const t = big * 0.8 + (n1 - 0.5) * 0.15;
          c = SAND[t > 0.6 ? 0 : t > 0.3 ? 1 : 2];
          // [v37 lake] (fix2) softer troughs (a mid tone, the dark one only in bits): dark brown every crest read as cracked dry mud
          if (brk > 0.38) { if (f < 0.07) c = SAND[0]; else if (f > 0.5 && f < 0.56) c = SAND[n1 > 0.74 ? 3 : 2]; }
        } else if (olive > 0.6 + max(0, (-12 - x) / 2.5) * 0.4 + max(0, (x - DEEP_X + 0.5) / 2) * 0.4) { // [v37 lake] (fixer) fades out at its ends (a hard x cut drew a straight wall edge)
          zn = 2;
          const t = (olive - 0.6) * 4 + (n1 - 0.5) * 0.4;
          c = OLIVE[t > 0.85 ? 3 : t > 0.5 ? 2 : t > 0.2 ? 1 : 0];
          if (olive < 0.64 && vn(x * 6, z * 6, 41) > 0.5) c = SAND[2]; // [v37 lake] (fixer) a ragged edge in clumps, not salt
        } else {
          const t = big * 0.9 + (n1 - 0.5) * 0.18;
          c = SAND[t > 0.66 ? 0 : t > 0.42 ? 1 : t > 0.2 ? 2 : 3];
          // [v37 lake] (fix2) a tone lighter in the troughs, and the darkest only on the far side of the slope
          if (brk > 0.5) { if (f < 0.065) c = SAND[0]; else if (f > 0.5 && f < 0.565) c = SAND[t > 0.42 || x < -8 ? 2 : 3]; }
          if (n1 > 0.993) c = SAND[4];
        }
        // the sand darkens toward the Deep Hole's lip (two dithered steps of violet shade)
        // [v37 lake] (fixer) in ragged clumps (a slow noise), not per-texel salt: it read as screen-door camo
        const lip = deepK + (vn(x * 4.5, z * 4.5, 43) - 0.5) * 0.3;
        if (lip > 0.24) c = SHADE;
        else if (lip > 0.12) c = SAND[4];
      }
      zone[j * W + i] = zn;
      put(i, j, c);
    }
  }

  // ---------------------------------------------------------------- chara carpets (the middle)
  // [v37 lake] (fixer) a carpet, not confetti: where the stonewort is thick the bed under it is filled in a
  // mid green, and on top sit whorls (a dark knot, 4-6 arms of 2-3 texels, lit tips) packed close; at the
  // carpet's edge the whorls thin out and stand alone. (Isolated plus-stamps every 4 texels read as camo.)
  const carAt = (x, z) => fbm(x * 0.4 + 20, z * 0.4, 17);
  // the carpet thins out toward the shallows and the Deep Hole (a bias on the threshold, never a straight cut)
  const carB = (x) => max(0, (-11.5 - x) / 2) * 0.2 + max(0, (x - DEEP_X + 1.5) / 1.5) * 0.2;
  for (let j = 1; j < H - 1; j++) for (let i = 1; i < W - 1; i++) {
    const x = wx(i), z = wz(j);
    if (x < -16 || x > DEEP_X + 2) continue;
    if (zone[j * W + i] === 3) continue;
    const car = carAt(x, z) + (vn(x * 5, z * 5, 47) - 0.5) * 0.06 - carB(x);
    if (car > 0.69) put(i, j, car > 0.75 ? CHARA[3] : CHARA[2]);
    else if (car > 0.665 && vn(x * 7, z * 7, 49) > 0.55) put(i, j, CHARA[2]);
  }
  for (let j = 2; j < H - 2; j += 3) for (let i = 2; i < W - 2; i += 3) {
    const x = wx(i), z = wz(j);
    if (x < -16 || x > DEEP_X + 2) continue;
    const car = carAt(x, z) + (ih(i, j, 19) - 0.5) * 0.08 - carB(x);
    if (car < 0.64) continue;
    if (zone[j * W + i] === 3) continue;
    if (car < 0.69 && ih(i, j, 37) > (car - 0.64) * 14) continue; // the edge: sparse
    const ox = i + ((ih(i, j, 23) * 3) | 0) - 1, oy = j + ((ih(i, j, 29) * 3) | 0) - 1;
    const arms = 4 + ((ih(i, j, 31) * 3) | 0), a0 = ih(i, j, 33) * PI * 2;
    put(ox, oy, CHARA[3]);
    for (let a = 0; a < arms; a++) {
      const ang = a0 + (a / arms) * PI * 2 + (ih(i + a, j, 35) - 0.5) * 0.6;
      const L = 2 + ((ih(i, j + a, 39) * 2) | 0);
      for (let k = 1; k <= L; k++) {
        const px = ox + round(cos(ang) * k), py = oy + round(sin(ang) * k);
        put(px, py, k === L ? CHARA[(sin(ang) < 0) ? 0 : 1] : CHARA[k === 1 ? 2 : 1]);
        zone[py * W + px] = 4;
      }
    }
    zone[oy * W + ox] = 4;
  }

  // ---------------------------------------------------------------- maple leaf litter + twigs (the Deep Hole)
  const LEAF_ROWS = ['..a..', '.aba.', 'aabaa', '.aba.', 'a.b.a', '..b..', '..b..'];
  for (let n = 0; n < 2600; n++) { // [v37 lake] (fixer) the finer texel: more, smaller leaves
    const i = (R() * W) | 0, j = (R() * H) | 0;
    if (zone[j * W + i] !== 3) continue;
    const kind = R();
    if (kind < 0.7) {
      const pal = LEAF[(R() * 3) | 0], dark = LEAF[0];
      const rot = (R() * 4) | 0;
      for (let y = 0; y < 7; y++) for (let x = 0; x < 5; x++) {
        const ch = LEAF_ROWS[y][x];
        if (ch === '.') continue;
        let px = x - 2, py = y - 3;
        for (let r = 0; r < rot; r++) { const t = px; px = -py; py = t; }
        put(i + px, j + py, ch === 'b' ? dark : pal);
      }
      // the stamp's shadow, down-sun
      put(i + 3, j - 3, MUD[3]);
    } else {
      // a twig: a 1-texel line, 4-9 texels
      const a = R() * PI, L = 6 + ((R() * 10) | 0);
      for (let k = 0; k < L; k++) put(i + round(cos(a) * k), j + round(sin(a) * k), TWIG);
    }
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
      // the lip: the outer edge on the sun's side (light from -x, +z)
      const side = (px * -sun.x + py * -sun.y) > 0 ? 1 : -1;
      const ox = round(fx + px * 2.6 * side), oy = round(fy + py * 2.6 * side);
      const lc = get(ox, oy);
      if (lc[0] !== GROOVE[0] || lc[1] !== GROOVE[1]) put(ox, oy, lip);
    }
    // the shell at the end: 8 x 5, growth ridges, a dark hinge line, a shadow down-sun
    const CL = ['..kkkk..', '.kWWWwk.', 'kWwwwwbk', 'kwbwbwbk', '.kkkkkk.'];
    const P = { k: rgb('#3e3024'), W: rgb('#f4ecd4'), w: rgb('#cbbb92'), b: rgb('#8a7650') };
    for (let y = 0; y < 5; y++) for (let x = 0; x < 8; x++) if (CL[y][x] !== '.') mul(i + x - 3, j + y - 3, 0.62);
    for (let y = 0; y < 5; y++) for (let x = 0; x < 8; x++) { const ch = CL[y][x]; if (ch !== '.') put(i + x - 4, j + y - 2, P[ch]); }
  }

  // ---------------------------------------------------------------- scour round rocks, logs and the barge
  const ti = (x) => floor((x - X0) / TX), tj = (z) => floor((z - Z0) / TX);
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
        if (along < -0.45 && k > 0.45) { if (n1 > 0.35) put(i, j, k > 0.8 ? SAND[0] : SAND[1]); }
        else if (along > 0.5 && k > 0.5) mul(i, j, k > 0.8 ? 0.7 : 0.84);
      }
    }
    // gravel within 0.45 of the edge: 3-5 texel stones, lit top-left, dark bottom-right, a shadow
    const deepG = cx > DEEP_X - 1; // [v37 lake] in the Deep Hole the gravel is fewer and darker (no sparkle under navy water)
    const nG = floor((r * 40 + 9) * (deepG ? 0.45 : 1)); // [v37 lake] (fixer) more, finer gravel
    for (let g = 0; g < nG; g++) {
      const a = R() * PI * 2;
      // find the edge along this direction
      let t = 0;
      for (; t < r + 1; t += 0.04) if (distFn(cx + cos(a) * t, cz + sin(a) * t) > 0) break;
      const rr = t + 0.04 + R() * 0.41;
      const gi = ti(cx + cos(a) * rr), gj = tj(cz + sin(a) * rr);
      const sz = 2 + ((R() * 3) | 0), tone = deepG ? 2 + ((R() * 3) | 0) % 3 : 1 + ((R() * 3) | 0);
      // the shadow first (down-sun: +x, -z)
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
  void sqrt; void abs; void sin; void SURF; void THREE;
  return cv;
}
