// [v35 ui-hud] Painted pixel art for the small HUD objects around the toolbar: the camera pad's brass keys
// on their wooden strip, the creature-cam slate, the food shelf's cubby, the quest slip's torn edge, the
// blueprint sheet's tape. Every piece is painted at 1 art px, then blown up with nearest-neighbour sampling
// to 2 CSS px per art px (the toolbar's own scale) times the device ratio when that is a whole number
// (the frames.js [v28 crisp] rule), so the browser never resamples it.
//
//   artURL(canvas, scale = 2)       -> data: URL at scale * devK
//   camKeyURL(state)                -> 'n' | 'h' | 'd' (normal / hover / down): a 22x24 art px brass key
//   camStripCSS()                   -> border-image CSS for the camera pad's wooden strip (8 CSS px edge)
//   slateCSS()                      -> border-image CSS for the creature-cam slate (dark wood, brass corners)
//   tornEdgeURL(paper)              -> a 3x8 art px tile: a torn paper edge (repeat-y on the right of a slip)
//   tapeURL(w, h, seed)             -> a strip of crinkled masking tape
//   glyphURL(name, scale)           -> small cream glyph icons painted here ('home', 'close', 'rec')

import { GOOFY_SMALL, GOOFY_BIG, goofyBitmap } from '../goofyFont.js';

const GOOFY = { small: GOOFY_SMALL, big: GOOFY_BIG };
const INK = '#2a1a14';
const GOLD = { ol: '#7a4a12', hi: '#fffbe0', lt: '#fff3a3', base: '#ffd23f', sh: '#e5a320', dk: '#b0661a' };
const WOOD = { hi: '#c98f55', lt: '#a86d38', base: '#8b5a2b', sh: '#6b4220', dk: '#55331a', deep: '#3b2414', grain: '#7a4d24' };

export const devK = () => {
  const r = (typeof window !== 'undefined' && window.devicePixelRatio) || 1, k = Math.round(r);
  return k >= 2 && k <= 4 && Math.abs(r - k) < 0.01 ? k : 1;
};

function cv(w, h) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  return c;
}
function painter(c) {
  const g = c.getContext('2d');
  return (x, y, col, w = 1, h = 1) => { if (!col) return; g.fillStyle = col; g.fillRect(x, y, w, h); };
}
const cache = new Map();
function once(key, make) {
  if (!cache.has(key)) cache.set(key, make());
  return cache.get(key);
}

export function artURL(c, scale = 2) {
  const k = scale * devK();
  const o = cv(c.width * k, c.height * k);
  const g = o.getContext('2d');
  g.imageSmoothingEnabled = false;
  g.drawImage(c, 0, 0, o.width, o.height);
  return o.toDataURL('image/png');
}

// a cheap stable hash noise for grain / fibres
const hash = (x, y, s = 0) => {
  let h = (x * 374761393 + y * 668265263 + s * 982451653) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
};

// distance to the edge of a rect with 2 px cut corners, plus which side lights it (top / left lit)
function edge(x, y, W, H) {
  const dl = x, dr = W - 1 - x, dt = y, db = H - 1 - y;
  const d = Math.min(dl, dr, dt, db);
  const lit = (dt === d && dr !== d) || (dl === d && db !== d) || (dt === d && dl === d) ? 1 : -1;
  return { d, lit };
}
const cut = (x, y, W, H, r = 2) => {
  const cx = x < r ? r - x : x > W - 1 - r ? x - (W - 1 - r) : 0;
  const cy = y < r ? r - y : y > H - 1 - r ? y - (H - 1 - r) : 0;
  return cx + cy > r; // outside the rounded corner
};

// ------------------------------------------------------------------ camera pad key
// A raised brass key: ink outline, a two-step gold bevel, a gold inner line and a recessed walnut face
// with a little grain. 'n' sits on a 2 px lip, 'h' is brighter, 'd' is pushed down onto the lip.
export function camKeyURL(state = 'n') {
  return once('key' + state + devK(), () => {
    const W = 25, BH = 25, H = 27; // [v40 hud] bigger keys (were 22x24) for the bigger icons
    const c = cv(W, H), put = painter(c);
    const top = state === 'd' ? 2 : 0;
    const G = state === 'h' ? { ...GOLD, lt: GOLD.hi, base: GOLD.lt, sh: GOLD.base } : GOLD;
    const field = state === 'h' ? '#8b5a2b' : state === 'd' ? '#5e3a1c' : '#7a4c26';
    const grain = state === 'h' ? '#7a4d24' : state === 'd' ? '#4e3018' : '#6b4220';
    // the lip under the key (its side): gold shade over ink
    if (state !== 'd') {
      for (let x = 1; x < W - 1; x++) { put(x, BH, x < 2 || x > W - 3 ? INK : GOLD.dk); put(x, BH + 1, INK); }
      put(0, BH - 1, INK); put(W - 1, BH - 1, INK);
    }
    for (let y = 0; y < BH; y++) for (let x = 0; x < W; x++) {
      if (cut(x, y, W, BH)) continue;
      const { d, lit } = edge(x, y, W, BH);
      const onEdge = cut(x - 1, y, W, BH) || cut(x + 1, y, W, BH) || cut(x, y - 1, W, BH) || cut(x, y + 1, W, BH);
      let col;
      if (d === 0 || onEdge) col = INK;
      else if (d === 1) col = lit > 0 ? G.lt : G.sh;
      else if (d === 2) col = lit > 0 ? G.base : GOLD.dk;
      else if (d === 3) col = GOLD.ol;
      else if (d === 4) col = state === 'd' ? WOOD.deep : lit > 0 ? WOOD.deep : '#a86d38';
      else if (state === 'd' && d === 5 && lit > 0) col = '#3e2614';
      else col = (y % 4 === 2 && hash(x >> 1, y, 3) > 0.35) ? grain : field;
      put(x, y + top, col);
    }
    // a glint on the top-left of the rim
    if (state !== 'd') { put(3, 1 + top, GOLD.hi); put(2, 2 + top, GOLD.hi); put(4, 1 + top, GOLD.hi); }
    return artURL(c, 2);
  });
}

// ------------------------------------------------------------------ 9-slice helpers
function sliceCSS(url, slice, scale = 2, fill = true, repeat = 'stretch') {
  const k = devK();
  const [t, r, b, l] = slice.map((v) => v * scale), [st, sr, sb, sl] = slice.map((v) => v * scale * k);
  return [
    'border-style:solid', `border-width:${t}px ${r}px ${b}px ${l}px`, `border-image-source:url("${url}")`,
    `border-image-slice:${st} ${sr} ${sb} ${sl}${fill ? ' fill' : ''}`, `border-image-width:${t}px ${r}px ${b}px ${l}px`,
    `border-image-repeat:${repeat}`, 'image-rendering:pixelated', 'background:none',
  ].join(';');
}

// the camera pad's wooden strip: a 4 art px plank edge with iron bolts, a dark recessed bed
export function camStripCSS() {
  return once('strip' + devK(), () => {
    const W = 16, H = 16, c = cv(W, H), put = painter(c);
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      if (cut(x, y, W, H, 1)) continue;
      const { d, lit } = edge(x, y, W, H);
      const horiz = Math.min(y, H - 1 - y) <= Math.min(x, W - 1 - x);
      const t = horiz ? x : y;
      let col;
      if (d === 0 || cut(x - 1, y, W, H, 1) || cut(x + 1, y, W, H, 1)) col = INK;
      else if (d === 1) col = lit > 0 ? WOOD.hi : WOOD.sh;
      else if (d === 2) col = (t + (horiz ? y : x) * 3) % 5 === 0 ? WOOD.grain : WOOD.lt;
      else if (d === 3) col = lit > 0 ? WOOD.base : WOOD.sh;
      else if (d === 4) col = lit > 0 ? WOOD.deep : WOOD.dk;
      else col = WOOD.dk;
      put(x, y, col);
    }
    // mitre joints and iron bolts in the corners
    for (const [x, y] of [[1, 1], [2, 2], [W - 2, 1], [W - 3, 2], [1, H - 2], [2, H - 3], [W - 2, H - 2], [W - 3, H - 3]]) put(x, y, WOOD.sh);
    for (const [x, y] of [[1, 1], [W - 3, 1], [1, H - 3], [W - 3, H - 3]]) { put(x, y, '#d0d4dc'); put(x + 1, y, '#8a8e9c'); put(x, y + 1, '#8a8e9c'); put(x + 1, y + 1, '#4a4858'); }
    return sliceCSS(artURL(c, 2), [5, 5, 5, 5], 2, true, 'stretch');
  });
}

// the creature-cam slate: dark walnut with a brass corner on each side and a stitched inner line
export function slateCSS() {
  return once('slate' + devK(), () => {
    const W = 16, H = 16, c = cv(W, H), put = painter(c);
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      if (cut(x, y, W, H, 1)) continue;
      const { d, lit } = edge(x, y, W, H);
      let col;
      if (d === 0 || cut(x - 1, y, W, H, 1) || cut(x + 1, y, W, H, 1)) col = INK;
      else if (d === 1) col = lit > 0 ? '#6b4220' : '#2e1b10';
      else if (d === 2) col = ((x + y) % 2 === 0 && (x === 2 || y === 2 || x === W - 3 || y === H - 3)) ? '#8b5a2b' : '#3b2414';
      else col = '#4a2f1d';
      put(x, y, col);
    }
    for (const [x, y, a, b] of [[1, 1, 1, 1], [W - 4, 1, -1, 1], [1, H - 4, 1, -1], [W - 4, H - 4, -1, -1]]) {
      // brass corner caps
      const px = a > 0 ? x : x + 2, py = b > 0 ? y : y + 2;
      put(px, py, GOLD.lt); put(px + a, py, GOLD.base); put(px, py + b, GOLD.base); put(px + a * 2, py, GOLD.sh); put(px, py + b * 2, GOLD.sh); put(px + a, py + b, GOLD.dk);
    }
    return sliceCSS(artURL(c, 2), [5, 5, 5, 5], 2, true, 'stretch');
  });
}

// ------------------------------------------------------------------ paper bits
// a torn edge tile (3 art px wide, repeat-y): paper teeth reaching right, with a darker fibre line
export function tornEdgeURL(paper = '#fbf4e2', fibre = '#e0d0aa') {
  return once('torn' + paper + devK(), () => {
    const W = 3, H = 8, c = cv(W, H), put = painter(c);
    const reach = [3, 2, 1, 2, 3, 1, 2, 0];
    for (let y = 0; y < H; y++) for (let x = 0; x < reach[y]; x++) put(x, y, x === reach[y] - 1 ? fibre : paper);
    return artURL(c, 2);
  });
}

// crinkled masking tape (cream, a darker crease, ragged ends): opaque, no smooth alpha
export function tapeURL(w = 22, h = 7, seed = 1, scale = 2) { // [v35 ui-hud] scale: 1 for callers that scale it by their own art px
  return once(`tape${w}x${h}s${seed}k${scale}` + devK(), () => {
    const c = cv(w, h), put = painter(c);
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const endL = x < 2 && hash(x, y, seed) < (x === 0 ? 0.6 : 0.25), endR = x > w - 3 && hash(x, y, seed + 5) < (x === w - 1 ? 0.6 : 0.25);
      if (endL || endR) continue;
      let col = y === 0 ? '#fff4cc' : y === h - 1 ? '#c9b07a' : '#f0dca0';
      if ((x * 5 + seed * 3) % 9 === 0 && y > 0 && y < h - 1) col = '#dcc488'; // crease
      if (hash(x, y, seed + 9) > 0.9 && y > 0 && y < h - 1) col = '#f8e8b8';
      put(x, y, col);
    }
    return artURL(c, scale);
  });
}

// ------------------------------------------------------------------ painted tilt
// [v35 ui-hud] A lean painted into the art instead of a CSS rotate (which smears pixel edges): Paeth's three
// shears with whole-pixel shifts per row / column, so every pixel moves intact (no doubled or dropped
// pixels, rows of tiny text stay whole) and the edges step like hand-placed pixels. deg > 0 = clockwise.
export function tiltCanvas(src, deg) {
  if (!src || !deg) return src;
  const a = (deg * Math.PI) / 180, t = -Math.tan(a / 2), sn = Math.sin(a);
  const w = src.width, h = src.height;
  const sd = src.getContext('2d').getImageData(0, 0, w, h).data;
  const cx = (w - 1) / 2, cy = (h - 1) / 2;
  const X = [], Y = [], I = [];
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const i = (y * w + x) * 4;
    if (!sd[i + 3]) continue;
    let px = x - cx, py = y - cy;
    px += Math.round(t * py);
    py += Math.round(sn * px);
    px += Math.round(t * py);
    X.push(px); Y.push(py); I.push(i);
    if (px < x0) x0 = px; if (px > x1) x1 = px; if (py < y0) y0 = py; if (py > y1) y1 = py;
  }
  if (!I.length) return src;
  const W = Math.round(x1 - x0) + 1, H = Math.round(y1 - y0) + 1;
  const out = cv(W, H), g = out.getContext('2d'), img = g.createImageData(W, H), d = img.data;
  for (let n = 0; n < I.length; n++) {
    const o = (Math.round(Y[n] - y0) * W + Math.round(X[n] - x0)) * 4, i = I[n];
    d[o] = sd[i]; d[o + 1] = sd[i + 1]; d[o + 2] = sd[i + 2]; d[o + 3] = sd[i + 3];
  }
  g.putImageData(img, 0, 0);
  if (src.className) out.className = src.className; // keeps e.g. the title's .tm-px (image-rendering: pixelated)
  return out;
}

// ------------------------------------------------------------------ shelf labels (crisp bitmap digits)
// A little label clipped to the shelf edge under each item: the count in TBME Goofy's bitmap digits.
//   style 'paper' (cream card, ink digits), 'zero' (cream card, red digits), 'brass' (the hero's plate,
//   GOOFY_BIG digits), 'lock' (a padlock, not in stock), 'cart' (an e-Buy basket, hover on a locked slot)
const LOCK = ['.kkk.', '.k.k.', 'kkkkk', 'kyyyk', 'kykyk', 'kkkkk'];
const CART = ['..kkk..', '.k...k.', 'kkkkkkk', 'kwkwkwk', '.kwkwk.', '..kkk..'];
export function plateURL(text, style = 'paper', font = null) {
  return once(`plate:${style}:${text}` + devK(), () => {
    const brass = style === 'brass';
    const F = font || (brass ? GOOFY.big : GOOFY.small);
    let rows;
    if (style === 'lock' || style === 'cart') {
      rows = (style === 'lock' ? LOCK : CART).map((r) => r.padEnd(style === 'lock' ? 5 : 7, '.'));
    } else {
      const bm = goofyBitmap(F, String(text));
      rows = bm.rows;
    }
    const tw = rows[0].length, th = rows.length;
    const padX = brass ? 3 : 2, padY = 0;
    const W = tw + padX * 2 + 2, H = th + padY * 2 + 2;
    const c = cv(W, H), put = painter(c);
    const P = brass
      ? { ol: '#5a3410', top: '#fff3a3', body: '#ffd23f', bot: '#e5a320', ink: '#5a3410', nail: '#b0661a' }
      : { ol: '#3b2414', top: '#fffbea', body: '#fbf0d0', bot: '#e2c992', ink: style === 'zero' ? '#c8382e' : '#3b2414' };
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      const corner = (x === 0 || x === W - 1) && (y === 0 || y === H - 1);
      if (corner) continue;
      const e = x === 0 || y === 0 || x === W - 1 || y === H - 1;
      put(x, y, e ? P.ol : y === 1 ? P.top : y === H - 2 ? P.bot : P.body);
    }
    if (brass) { put(1, (H >> 1), P.nail); put(W - 2, (H >> 1), P.nail); }
    const ox = 1 + padX, oy = 1 + padY;
    const pal = { k: P.ol, y: '#ffd23f', w: '#e5a320' };
    rows.forEach((r, y) => [...r].forEach((ch, x) => {
      if (ch === '#') put(ox + x, oy + y, P.ink);
      else if (pal[ch]) put(ox + x, oy + y, pal[ch]);
    }));
    return { url: artURL(c, 2), w: W * 2, h: H * 2 };
  });
}
export const plateImg = (text, style = 'paper', cls = '') => {
  const p = plateURL(text, style);
  return `<img class="px ${cls}" src="${p.url}" width="${p.w}" height="${p.h}" alt="" draggable="false">`;
};

// a dithered pool of light (Bayer 4x4, three steps): the shelf's spotlight, never a smooth gradient
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
export function glowURL(w = 48, h = 60, col = [255, 240, 170]) {
  return once(`glow${w}x${h}:${col}` + devK(), () => {
    const c = cv(w, h), g = c.getContext('2d');
    const img = g.createImageData(w, h);
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const dx = (x + 0.5 - w / 2) / (w / 2), dy = (y + 0.5 - h) / h;
      const e = Math.hypot(dx, dy * 1.15);
      const dens = e < 0.42 ? 0.75 : e < 0.66 ? 0.45 : e < 0.9 ? 0.18 : 0;
      if (BAYER[(y & 3) * 4 + (x & 3)] / 16 >= dens) continue;
      const i = (y * w + x) * 4;
      img.data[i] = col[0]; img.data[i + 1] = col[1]; img.data[i + 2] = col[2]; img.data[i + 3] = e < 0.42 ? 120 : 90;
    }
    g.putImageData(img, 0, 0);
    return artURL(c, 2);
  });
}

// a hard-edged pixel ring (27x27 art px, shown at 54 css px) to mask the press-and-hold progress ring,
// in place of a border-radius circle with a smooth radial mask
export function ringMaskURL(d = 27, rOut = 13.2, rIn = 8.6) {
  return once(`ring${d}:${rOut}:${rIn}` + devK(), () => {
    const c = cv(d, d), put = painter(c), m = (d - 1) / 2;
    for (let y = 0; y < d; y++) for (let x = 0; x < d; x++) {
      const r = Math.hypot(x - m, y - m);
      if (r <= rOut && r >= rIn) put(x, y, '#000');
    }
    return artURL(c, 2);
  });
}

// an item you don't have yet, standing unlit on the shelf: its own art mapped onto four dark browns by
// brightness (the details still read, the colour is gone), full alpha, the outline kept in ink
const UNLIT = [[42, 26, 20], [59, 36, 20], [85, 51, 26], [110, 72, 40]];
export function silhouette(src) {
  const w = src.width, h = src.height;
  const c = cv(w, h), g = c.getContext('2d');
  g.drawImage(src, 0, 0);
  const d = g.getImageData(0, 0, w, h), p = d.data;
  for (let i = 0; i < p.length; i += 4) {
    if (p[i + 3] < 40) { p[i + 3] = 0; continue; }
    const L = (p[i] * 0.3 + p[i + 1] * 0.59 + p[i + 2] * 0.11) / 255;
    const col = UNLIT[L < 0.22 ? 0 : L < 0.45 ? 1 : L < 0.7 ? 2 : 3];
    p[i] = col[0]; p[i + 1] = col[1]; p[i + 2] = col[2]; p[i + 3] = 255;
  }
  g.putImageData(d, 0, 0);
  return c;
}

// ------------------------------------------------------------------ glyphs
const GLYPHS = {
  // a little cabin with a red roof and a lit window: "back to the pond"
  home: [['......k.kk.....', '.....kRk.kk....', '....kRRRkwk....', '...kRRRRRkk....', '..kRRRRRRRk....', '.kRRRRRRRRRk...', 'kRRRRRRRRRRRk..', 'kkkkkkkkkkkkk..', '.kwwwwwwwwwk...', '.kwkkkwwyykk...', '.kwkDkwwyykk...', '.kwkDkwwwwwk...', '.kwkDkwwwwwk...', 'kkkkkkkkkkkkk..'],
    { k: INK, R: '#e0563c', w: '#fdf4d8', y: '#ffd23f', D: '#a86d38' }],
  close: [['kk...kk', 'kRk.kRk', '.kRkRk.', '..kRk..', '.kRkRk.', 'kRk.kRk', 'kk...kk'], { k: INK, R: '#ff7a5a' }],
  rec: [['.kkk.', 'kRRrk', 'kRrrk', 'krrrk', '.kkk.'], { k: INK, R: '#ffb0a0', r: '#e03c2c' }],
};
export function glyphURL(name, scale = 2) {
  return once(`g:${name}@${scale}` + devK(), () => {
    const [rows, pal] = GLYPHS[name];
    const c = cv(rows[0].length, rows.length), put = painter(c);
    rows.forEach((r, y) => [...r].forEach((ch, x) => put(x, y, pal[ch])));
    return { url: artURL(c, scale), w: c.width * scale, h: c.height * scale };
  });
}
export const glyphImg = (name, scale = 2, cls = '') => {
  const g = glyphURL(name, scale);
  return `<img class="px ${cls}" src="${g.url}" width="${g.w}" height="${g.h}" alt="" draggable="false">`;
};
