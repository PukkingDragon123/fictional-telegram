// [v33 steam] Trophy badges: one hand-composed pixel-art medallion per achievement
// (src/data/achievements.js). The game's own icon sprite sits on an enamel disc in a
// bevelled metal ring (bronze / silver / gold / grand, from the reward), on a pleated prize
// rosette with two ribbon tails in the trophy's category colour. Grand trophies get a star
// finial and gems. Locked badges are the same art in greyscale, darkened.
//
//   badgeCanvas(id, { locked, scale })   40x40 art px (x scale), cached
//   badgeURL(id, { locked, scale })      data URL, cached
//   badgeImg(id, { locked, scale, cls }) <img> html (pixelated)
//   steamIconCanvas(id, locked)          256x256 Steam achievement icon (badge at 6x on a velvet plate)
//
// Used by: the Encyclopedia's trophy chapter, Chez Reynard's trophy list, the trophy toast,
// and tools/steam-achievements.mjs (exports the Steam icons).
import { ACHIEVEMENTS } from '../data/achievements.js';
import { hasSprite, spriteCanvas } from './sprites.js';
import { FACE3D } from './faceHook.js'; // [v33 steam2] character emblems are the real 3D rigs (faces3d.js)

export const BADGE = 40;
const BY_ID = new Map(ACHIEVEMENTS.map((a) => [a.id, a]));

const hex = (h) => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];
const ramp = (...h) => h.map(hex);
// enamel (dark -> light) and ribbon (dark, mid, light) per category
export const CATS = {
  fish: { en: ramp('#0b3644', '#125a6e', '#1f8298', '#48b4c8', '#9ae4ec'), rb: ramp('#0d4a58', '#1b7a8c', '#56c2d0') },
  gold: { en: ramp('#5a2c06', '#8e5208', '#c8860e', '#f0b628', '#ffe68a'), rb: ramp('#7a1a22', '#b8303a', '#ea6a5e') },
  bears: { en: ramp('#4a0c12', '#7c1620', '#b02a30', '#de5a48', '#ffa088'), rb: ramp('#1a3a7a', '#2c5cb0', '#62a0e8') },
  lab: { en: ramp('#2a1448', '#44227a', '#6638aa', '#9a68d8', '#d2b0ff'), rb: ramp('#1c5a3a', '#2c8a52', '#6ac888') },
  build: { en: ramp('#3a1c08', '#623210', '#8e4e1c', '#c0763a', '#eaae72'), rb: ramp('#1c4a2a', '#2e7440', '#5eae6a') },
  water: { en: ramp('#0a204e', '#123c80', '#1e60b4', '#4a94e0', '#a4d4ff'), rb: ramp('#0c4a60', '#167890', '#4ec0d8') },
  money: { en: ramp('#0a3018', '#14562a', '#22803e', '#4cb260', '#a4e8a0'), rb: ramp('#6a4a08', '#a6760e', '#e6b432') },
  time: { en: ramp('#16203e', '#26365e', '#3a5288', '#6684b8', '#b0c8ec'), rb: ramp('#7a2a12', '#b04a1a', '#e88a3a') },
  night: { en: ramp('#120a2e', '#22145a', '#3a2490', '#6a50c8', '#b8a4f4'), rb: ramp('#0e1e4a', '#1c3a80', '#4c78c8') },
  danger: { en: ramp('#2a0608', '#520c10', '#861818', '#c03420', '#f07a3a'), rb: ramp('#1a1a1e', '#34343c', '#5c5c66') },
  dig: { en: ramp('#3e2a0e', '#6a4a18', '#98702a', '#c8a050', '#f0d898'), rb: ramp('#5a2a10', '#8e4a1c', '#c8803a') },
  industry: { en: ramp('#1a2026', '#2e3844', '#46566a', '#6e8298', '#b0c0d0'), rb: ramp('#7a3a08', '#b85e10', '#f09430') },
  resort: { en: ramp('#5a1838', '#8a2a58', '#c04a80', '#ec7eaa', '#ffc4da'), rb: ramp('#0e5a5a', '#188a86', '#52c8be') },
  winter: { en: ramp('#1c3a5a', '#2e5c84', '#4a8ab4', '#80c0e0', '#dcf4ff'), rb: ramp('#5a6a80', '#8a9ab0', '#d0dcea') },
  secret: { en: ramp('#0e2a1e', '#163e2e', '#205a40', '#3a8a5e', '#86d8a0'), rb: ramp('#4a1650', '#742884', '#b45cc4') },
};
const METALS = {
  bronze: ramp('#3a1a08', '#6a3618', '#9a5a2a', '#c8823e', '#e8aa6a', '#fbd8a8'),
  silver: ramp('#2c303a', '#545a6a', '#868ea0', '#b6bece', '#e0e6f0', '#ffffff'),
  gold: ramp('#4a2806', '#80480c', '#b8801a', '#e2ae2c', '#ffd85a', '#fff4b8'),
};
const INK = hex('#1a0e10');
const TIER_METAL = ['bronze', 'silver', 'gold', 'gold'];
export const badgeTier = (reward) => (reward <= 40 ? 0 : reward <= 150 ? 1 : reward <= 500 ? 2 : 3);

// 4x4 ordered dither
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
const bay = (x, y) => (BAYER[(y & 3) * 4 + (x & 3)] + 0.5) / 16;
const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
/** dithered quantise of v (0..n-1, fractional) onto an n-step ramp */
const dq = (v, x, y, n) => clamp(Math.floor(v + bay(x, y) - 0.5 + 0.5), 0, n - 1);

class Px {
  constructor(w, h) { this.w = w; this.h = h; this.d = new Uint8ClampedArray(w * h * 4); }
  set(x, y, c, a = 255) { x |= 0; y |= 0; if (x < 0 || y < 0 || x >= this.w || y >= this.h || !c) return; const i = (y * this.w + x) * 4; this.d[i] = c[0]; this.d[i + 1] = c[1]; this.d[i + 2] = c[2]; this.d[i + 3] = a; }
  a(x, y) { return x < 0 || y < 0 || x >= this.w || y >= this.h ? 0 : this.d[(y * this.w + x) * 4 + 3]; }
}

function paint(a) {
  const W = BADGE, p = new Px(W, W), cx = 19.5, cy = 18.5;
  const tier = badgeTier(a.reward), M = METALS[TIER_METAL[tier]], C = CATS[a.cat] || CATS.gold;
  const RB = C.rb;

  // 1. ribbon tails behind the rosette (notched ends), the left one leaning left
  for (const s of [-1, 1]) {
    for (let y = 26; y < 39; y++) {
      const t = y - 26, x0 = cx + s * (3 + t * 0.42) - 3;
      for (let k = 0; k < 7; k++) {
        const x = Math.round(x0 + k);
        // the V notch at the end
        const fromMid = Math.abs(k - 3);
        if (y >= 37 && fromMid <= 38 - y + 1) continue;
        const c = k === 0 || k === 6 ? RB[0] : (k === 2 ? RB[2] : RB[1]);
        p.set(x, y, c);
      }
    }
  }
  // 2. the pleated rosette: 18 pleats, each lit on its upper-left side
  const P = 18;
  for (let y = 0; y < W; y++) for (let x = 0; x < W; x++) {
    const dx = x - cx, dy = y - cy, d = Math.hypot(dx, dy);
    if (d < 15.5) continue;
    const ang = Math.atan2(dy, dx), ph = ((ang / (Math.PI * 2)) * P + 100) % 1;
    const R = 17.2 + Math.cos(ph * Math.PI * 2) * 1.3;
    if (d > R) continue;
    const lit = -(dx / d) * 0.6 - (dy / d) * 0.8; // facing the top-left light
    let v = 1 + lit * 0.8 + (ph < 0.5 ? 0.45 : -0.35);
    if (d > R - 1) v -= 0.6;
    p.set(x, y, RB[dq(v, x, y, 3)]);
  }
  // 3. the bevelled metal ring, 4. the enamel disc
  const RO = 15.5, RI = 11.8;
  for (let y = 0; y < W; y++) for (let x = 0; x < W; x++) {
    const dx = x - cx, dy = y - cy, d = Math.hypot(dx, dy);
    if (d > RO) continue;
    const nx = dx / (d || 1), ny = dy / (d || 1);
    if (d > RO - 0.9) { p.set(x, y, INK); continue; } // ring outline
    if (d > RI + 0.9) {
      // ring: outer bevel faces out, inner bevel faces in, the flat band takes a soft reflection
      let v;
      if (d > RO - 2.2) v = 2.6 + (-nx * 0.7 - ny * 0.9) * 2.2;
      else if (d < RI + 2.1) v = 2.4 + (nx * 0.7 + ny * 0.9) * 2.0;
      else v = 3.0 + (-nx * 0.5 - ny * 0.7) * 1.3 + (Math.abs(nx + ny) < 0.25 ? -1 : 0); // dark horizon band = chrome
      p.set(x, y, M[dq(v, x, y, 6)]);
      continue;
    }
    if (d > RI) { p.set(x, y, INK); continue; } // the ring's inner lip
    // enamel: recessed, so the top edge is in shadow and the lower right catches light
    let v = 2.5 + (-nx * 0.35 - ny * 0.45) * (d / RI) * 1.1;
    if (d > RI - 1.6 && ny < 0.2) v -= 1.2; // the lip's cast shadow along the top
    p.set(x, y, C.en[dq(v, x, y, 5)]);
  }
  // little studs round the ring (gold and up), and a highlight glint top-left
  if (tier >= 2) {
    for (let k = 0; k < 8; k++) {
      const an = (k / 8) * Math.PI * 2 + Math.PI / 8, r = (RO + RI) / 2;
      const x = Math.round(cx + Math.cos(an) * r), y = Math.round(cy + Math.sin(an) * r);
      p.set(x, y, M[5]); p.set(x + 1, y + 1, M[1]);
    }
  }
  for (const [x, y] of [[9, 9], [10, 8], [8, 10]]) p.set(x, y, M[5]);
  // 5. the emblem: the game's own icon, with a hard 1 px drop shadow on the enamel
  const name = a.icon && hasSprite(a.icon) ? a.icon : 'trophy';
  // [v33 steam2] a character emblem (a.face: a faces3d spec) is a render of the 3D rig, not a 2D sprite
  const f3 = a.face && FACE3D.canvas ? FACE3D.canvas(a.face, 21, 21) : null;
  const ic = f3 || spriteCanvas(name, 1);
  const iw = ic.width, ih = ic.height;
  const id = ic.getContext('2d', { willReadFrequently: true }).getImageData(0, 0, iw, ih).data;
  const ox = Math.round(cx - iw / 2), oy = Math.round(cy - ih / 2);
  const sh = C.en[0];
  for (let y = 0; y < ih; y++) for (let x = 0; x < iw; x++) {
    if (id[(y * iw + x) * 4 + 3] < 128) continue;
    const sx = ox + x + 1, sy = oy + y + 1, dd = Math.hypot(sx - cx, sy - cy);
    if (dd < RI && !(x + 1 < iw && y + 1 < ih && id[((y + 1) * iw + x + 1) * 4 + 3] >= 128)) p.set(sx, sy, sh);
  }
  for (let y = 0; y < ih; y++) for (let x = 0; x < iw; x++) {
    const i = (y * iw + x) * 4;
    if (id[i + 3] < 128) continue;
    if (f3 && Math.hypot(ox + x - cx, oy + y - cy) > RI - 0.4) continue; // [v33 steam2] the 3D head stays inside the enamel
    p.set(ox + x, oy + y, [id[i], id[i + 1], id[i + 2]]);
  }
  // 6. grand trophies: a star finial on top and two gems on the ring
  if (tier === 3) {
    const st = [[0, -2], [0, -1], [-1, 0], [0, 0], [1, 0], [-2, 0], [2, 0], [0, 1], [-1, 2], [1, 2]];
    for (const [dx, dy] of st) p.set(Math.round(cx) + dx, 2 + dy, dy < 0 || dx < 0 ? M[5] : M[3]);
    p.set(Math.round(cx), 2, M[4]);
    for (const [gx, gc] of [[-1, ['#e83a4a', '#ff9aa0']], [1, ['#3a8ae8', '#a8d8ff']]]) {
      const x = Math.round(cx + gx * 13.6), y = Math.round(cy + 3);
      p.set(x, y, hex(gc[0])); p.set(x, y + 1, hex(gc[0])); p.set(x + gx, y, hex(gc[0])); p.set(x + gx, y + 1, hex(gc[0])); p.set(Math.min(x, x + gx), y, hex(gc[1]));
    }
  }
  // 7. one ink outline round the whole silhouette
  const solid = new Uint8Array(W * W);
  for (let i = 0; i < W * W; i++) solid[i] = p.d[i * 4 + 3] ? 1 : 0;
  for (let y = 0; y < W; y++) for (let x = 0; x < W; x++) {
    if (solid[y * W + x]) continue;
    const n = (xx, yy) => xx >= 0 && yy >= 0 && xx < W && yy < W && solid[yy * W + xx];
    if (n(x - 1, y) || n(x + 1, y) || n(x, y - 1) || n(x, y + 1)) p.set(x, y, INK);
  }
  // 8. a twinkle for the shiny ones
  if (tier >= 2) for (const [dx, dy, c] of [[0, 0, '#ffffff'], [-1, 0, '#fff0b0'], [1, 0, '#fff0b0'], [0, -1, '#fff0b0'], [0, 1, '#fff0b0']]) p.set(33 + dx, 6 + dy, hex(c));
  return p;
}

function lockPx(p) {
  const q = new Px(p.w, p.h);
  q.d.set(p.d);
  for (let i = 0; i < q.d.length; i += 4) {
    const l = 0.3 * q.d[i] + 0.59 * q.d[i + 1] + 0.11 * q.d[i + 2];
    // greyscale, darkened and squashed toward a cool slate so locked ones recede
    const v = Math.round((l * 0.62 + 22) / 8) * 8; // quantised: no smooth ramps
    q.d[i] = v; q.d[i + 1] = v + 2; q.d[i + 2] = v + 8;
  }
  return q;
}

const PX = new Map();
function px(id, locked) {
  const k = `${id}:${locked ? 1 : 0}`;
  if (PX.has(k)) return PX.get(k);
  const a = BY_ID.get(id) || { id, reward: 0, cat: 'gold', icon: 'trophy' };
  const base = locked ? lockPx(px(id, false)) : paint(a);
  if (a.face && !FACE3D.canvas) return base; // [v33 steam2] the 3D face isn't ready yet: don't cache the 2D stand-in
  PX.set(k, base);
  return base;
}
function toCanvas(p, s = 1) {
  const cv = document.createElement('canvas');
  cv.width = p.w * s; cv.height = p.h * s;
  const g = cv.getContext('2d');
  if (s === 1) { g.putImageData(new ImageData(new Uint8ClampedArray(p.d), p.w, p.h), 0, 0); return cv; }
  const b = toCanvas(p, 1);
  g.imageSmoothingEnabled = false;
  g.drawImage(b, 0, 0, cv.width, cv.height);
  return cv;
}

const CV = new Map(), URLS = new Map();
export function badgeCanvas(id, { locked = false, scale = 1 } = {}) {
  const s = Math.max(1, Math.floor(scale)), k = `${id}:${locked ? 1 : 0}:${s}`;
  if (CV.has(k)) return CV.get(k);
  const cv = toCanvas(px(id, locked), s);
  if (!BY_ID.get(id)?.face || FACE3D.canvas) CV.set(k, cv); // [v33 steam2] (see px)
  return cv;
}
export function badgeURL(id, opts = {}) {
  const k = `${id}:${opts.locked ? 1 : 0}:${opts.scale || 1}`;
  if (URLS.has(k)) return URLS.get(k);
  const u = badgeCanvas(id, opts).toDataURL('image/png');
  if (!BY_ID.get(id)?.face || FACE3D.canvas) URLS.set(k, u); // [v33 steam2] (see px)
  return u;
}
export function badgeImg(id, { locked = false, scale = 1, cls = '' } = {}) {
  const s = Math.max(1, Math.floor(scale));
  return `<img class="ach-badge ${cls}" src="${badgeURL(id, { locked, scale: s })}" width="${BADGE * s}" height="${BADGE * s}" alt="" draggable="false" style="image-rendering:pixelated">`;
}

/** 256x256 Steam icon: the badge at 6x on a dithered velvet plate (greyscale when locked). */
export function steamIconCanvas(id, locked = false) {
  const N = 42, p = new Px(N, N), b = px(id, false);
  const VEL = ramp('#1c0c14', '#2c1220', '#3e1a2c', '#52223a');
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const d = Math.hypot(x - 20.5, y - 19.5) / 26;
    p.set(x, y, VEL[dq(3.2 - d * 3.4, x, y, 4)]);
  }
  for (let y = 0; y < BADGE; y++) for (let x = 0; x < BADGE; x++) {
    const i = (y * BADGE + x) * 4;
    if (b.d[i + 3]) p.set(x + 1, y + 1, [b.d[i], b.d[i + 1], b.d[i + 2]]);
  }
  const fin = locked ? lockPx(p) : p;
  const cv = document.createElement('canvas');
  cv.width = cv.height = 256;
  const g = cv.getContext('2d');
  g.imageSmoothingEnabled = false;
  const c0 = fin.d;
  g.fillStyle = `rgb(${c0[0]},${c0[1]},${c0[2]})`;
  g.fillRect(0, 0, 256, 256);
  g.drawImage(toCanvas(fin, 1), 2, 2, N * 6, N * 6); // 42 x 6 = 252, centred
  return cv;
}
