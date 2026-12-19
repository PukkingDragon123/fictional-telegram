// [v36 ui-hudbits] Hand-painted pixel art skins for the small HUD bits the player sees every minute:
//   brass nameplate      the hotbar / camera pad name tooltip (.hb-label)
//   pinned paper tag     the hover tips (#tip, .toolhint) and the food shelf's nameplate (.fp-tag)
//   stamped ticket       the toasts (.toast): a cream ticket stub with a rubber stamp that slaps down
//   clipboard memo       Reynard's tutorial / dialogue panel (#fox .say) + a nailed wooden plank button
//   clapperboard slate   the creature-cam follow chip (.trackchip)
//   postmark ring        the delivery tags' moose window (.dt-ico)
//
// Each skin is painted at 1 art px for the element's own size (2 CSS px per art px, the toolbar's scale),
// so nothing is a stretched 9-slice: deckled edges, fibres and nails land where a hand would put them.
// A ResizeObserver repaints when the content changes size. Widths / heights are nudged to even CSS px so a
// centred (-50%) piece never sits on a half pixel.
//
//   installHudBits(ui)   once (from the Hotbar)
import './hudbits.css';

const S = 2; // CSS px per art px
const INK = '#2a1a14';
const SHADOW = 'rgba(30, 16, 8, 0.42)';
const BRASS = { hi: '#fffbe0', lt: '#fff3a3', base: '#ffd23f', mid: '#f0c040', sh: '#e5a320', dk: '#b0661a', ol: '#7a4a12' };
const WOOD = { hi: '#e2b074', lt: '#c98f55', base: '#a86d38', sh: '#8b5a2b', dk: '#6b4220', deep: '#4a2c14', grain: '#946035' };

const devK = () => {
  const r = (typeof window !== 'undefined' && window.devicePixelRatio) || 1, k = Math.round(r);
  return k >= 2 && k <= 4 && Math.abs(r - k) < 0.01 ? k : 1;
};
const hash = (x, y, s = 0) => {
  let h = (x * 374761393 + y * 668265263 + s * 982451653) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
};

// ------------------------------------------------------------------ a tiny pixel grid
class Px {
  constructor(w, h) { this.w = w; this.h = h; this.p = new Array(w * h).fill(null); }
  set(x, y, c) { if (c && x >= 0 && y >= 0 && x < this.w && y < this.h) this.p[y * this.w + x] = c; }
  get(x, y) { return x < 0 || y < 0 || x >= this.w || y >= this.h ? null : this.p[y * this.w + x]; }
  rect(x, y, w, h, c) { for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) this.set(x + i, y + j, c); }
  rows(x, y, rows, pal) { rows.forEach((r, j) => [...r].forEach((ch, i) => { if (pal[ch]) this.set(x + i, y + j, pal[ch]); })); }
  // fill a mask shape: col(x, y, d) where d = distance (in px rings) to the edge; ink outline; hard offset shadow
  shape(inside, col, { ink = INK, shadow = [1, 1], bounds } = {}) {
    const [x0, y0, x1, y1] = bounds || [0, 0, this.w - 1, this.h - 1];
    const m = (x, y) => x >= x0 && y >= y0 && x <= x1 && y <= y1 && inside(x, y);
    if (shadow) for (let y = y0; y <= y1 + shadow[1]; y++) for (let x = x0; x <= x1 + shadow[0]; x++) if (!m(x, y) && m(x - shadow[0], y - shadow[1])) this.set(x, y, SHADOW);
    for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
      if (!m(x, y)) continue;
      let d = 0;
      while (d < 6 && m(x - d - 1, y) && m(x + d + 1, y) && m(x, y - d - 1) && m(x, y + d + 1)) d++;
      // which side lights it: top / left
      const lit = !m(x, y - d - 1) || !m(x - d - 1, y) ? 1 : -1;
      this.set(x, y, d === 0 && ink ? ink : col(x, y, d, lit));
    }
  }
  url(scale = S) {
    const k = scale * devK(), c = document.createElement('canvas');
    c.width = this.w * k; c.height = this.h * k;
    const g = c.getContext('2d');
    for (let y = 0; y < this.h; y++) for (let x = 0; x < this.w; x++) {
      const v = this.p[y * this.w + x];
      if (v) { g.fillStyle = v; g.fillRect(x * k, y * k, k, k); }
    }
    return c.toDataURL('image/png');
  }
}

const cache = new Map();
function once(key, make) {
  if (!cache.has(key)) { if (cache.size > 160) cache.delete(cache.keys().next().value); cache.set(key, make()); }
  return cache.get(key);
}

// paper fill: a warm sheet with fibres, a lit top row, a shaded bottom lip
function paperCol(P, seed) {
  return (x, y, d, lit) => {
    if (d === 1 && lit > 0) return P.hi;
    if (d === 1) return P.lip;
    if (d === 2 && lit < 0) return P.sh;
    const r = hash(x, y, seed);
    if (r > 0.955) return P.fib;
    if (r < 0.03 && hash(x + 1, y, seed) > 0.5) return P.fib2;
    if (hash(x >> 2, y, seed + 3) > 0.93) return P.fib; // short horizontal fibre streaks
    return P.base;
  };
}
const PAPER = {
  cream: { hi: '#fffaf0', base: '#f8ecd0', sh: '#eddcb6', lip: '#d9c296', fib: '#e8d5ac', fib2: '#fffdf6' },
  white: { hi: '#ffffff', base: '#fbf6e8', sh: '#efe6cf', lip: '#d8c9a4', fib: '#ece0c2', fib2: '#ffffff' },
  gold: { hi: '#fffbe0', base: '#fff0b8', sh: '#f4dc90', lip: '#d9b860', fib: '#f2dd98', fib2: '#fffbe8' },
};

// ------------------------------------------------------------------ 1. brass nameplate (hotbar / camera pad tooltip)
// a brushed brass plate on a walnut backing, two slotted screws, an engraved rule, a notch pointing at the slot
const NOTCH = 3;
export function plateArt(W, H) {
  return once(`plate${W}x${H}`, () => {
    const g = new Px(W, H);
    const bx1 = W - 2, by1 = H - 2 - NOTCH;
    // the notch under the plate (walnut, ink edged)
    const cx = Math.floor((W - 1) / 2);
    for (let j = 0; j < NOTCH; j++) for (let i = -(NOTCH - j); i <= NOTCH - j; i++) {
      const edge = Math.abs(i) === NOTCH - j || j === NOTCH - 1;
      g.set(cx + i, by1 + 1 + j, edge ? INK : j === 0 ? BRASS.dk : BRASS.sh);
      g.set(cx + i + 1, by1 + 2 + j, g.get(cx + i + 1, by1 + 2 + j) || SHADOW);
    }
    const inside = (x, y) => !((x === 0 || x === bx1) && (y === 0 || y === by1));
    g.shape(inside, (x, y, d, lit) => {
      if (d === 1) return lit > 0 ? WOOD.lt : WOOD.deep; // walnut backing
      if (d === 2) return lit > 0 ? BRASS.lt : BRASS.dk;
      if (d === 3) return lit > 0 ? BRASS.base : BRASS.sh;
      if (d === 4) return lit > 0 ? BRASS.dk : BRASS.lt; // engraved line: shadow on the lit side
      const r = hash(x >> 1, y, 7);
      return r > 0.86 ? BRASS.lt : r < 0.1 ? BRASS.sh : BRASS.base; // brushed streaks
    }, { bounds: [0, 0, bx1, by1] });
    // glints on the top-left bevel
    g.set(3, 2, BRASS.hi); g.set(4, 2, BRASS.hi); g.set(2, 3, BRASS.hi);
    // slotted screws, middle of each end
    const sy = Math.floor(by1 / 2) - 1;
    for (const sx of [5, bx1 - 7]) {
      g.rows(sx, sy, ['.ooo.', 'ohlmo', 'oskmo', 'ommdo', '.ooo.'], { o: BRASS.ol, h: BRASS.hi, l: BRASS.lt, m: BRASS.sh, s: '#5a3410', k: '#3b2008', d: BRASS.dk });
    }
    return { url: g.url(), w: W * S, h: H * S };
  });
}

// ------------------------------------------------------------------ 2. pinned paper tag (hover tips, food nameplate)
// cream paper with a deckled bottom edge, fibres, a dog-eared corner and a red push pin at the top
const PIN_T = 4;
export function tagArt(W, H, { seed = 1, pin = true, paper = 'cream' } = {}) {
  return once(`tag${W}x${H}s${seed}p${pin ? 1 : 0}${paper}`, () => {
    const g = new Px(W, H);
    const P = PAPER[paper] || PAPER.cream;
    const top = pin ? PIN_T : 0, bx1 = W - 2, by1 = H - 2;
    const tear = (x) => (hash(x >> 1, 9, seed) > 0.55 ? 1 : 0) + (hash(x, 3, seed) > 0.9 ? 1 : 0);
    const ear = 4; // dog-ear at the bottom right
    const inside = (x, y) => {
      if (y < top || x < 0 || x > bx1) return false;
      if (y > by1 - tear(x)) return false;
      if ((x === 0 || x === bx1) && y === top) return false;
      if (x - (bx1 - ear) + y - (by1 - ear) > ear) return false;
      return true;
    };
    g.shape(inside, paperCol(P, seed), { bounds: [0, 0, bx1, by1] });
    // the folded-up corner: the paper's back side as a triangle along the cut, ink edged
    for (let y = by1 - ear; y <= by1; y++) for (let x = bx1 - ear; x <= bx1; x++) {
      const t = (x - (bx1 - ear)) + (y - (by1 - ear));
      if (t > ear) continue;
      const edge = x === bx1 - ear || y === by1 - ear || t === ear;
      g.set(x, y, edge ? INK : t === ear - 1 ? P.hi : P.lip);
    }
    if (pin) {
      const cx = Math.floor((W - 1) / 2) - 2;
      g.rows(cx - 1, 0, ['.kkkkk.', 'krrhhrk', 'krrrhrk', 'kdrrrrk', '.kdddk.', '..kkk..', '...k...'], { k: INK, r: '#d8433a', h: '#ffb39a', d: '#8e2220' });
      for (const [x, y] of [[cx + 6, 3], [cx + 6, 4], [cx + 5, 5], [cx + 4, 6]]) g.set(x, y, SHADOW);
    }
    return { url: g.url(), w: W * S, h: H * S };
  });
}

// ------------------------------------------------------------------ 3. stamped ticket (toasts)
// a ticket stub: zig-zag torn ends with a round punch notch, a perforated stub line, and a worn rubber stamp
const STAMP_INK = { good: '#2f7a3a', bad: '#b3342b', gold: '#c07a10', info: '#8a4a1e' };
const STUB = 25;
const STAR = ['...k...', '..kkk..', 'kkkkkkk', '.kkkkk.', '..kkk..', '.kk.kk.', 'kk...kk'];
const TICK = ['......kk', '.....kkk', 'kk..kkk.', 'kkkkkk..', '.kkkk...', '..kk....'];
const CROSS = ['kk...kk', 'kkk.kkk', '.kkkkk.', '..kkk..', '.kkkkk.', 'kkk.kkk', 'kk...kk'];
const BANG = ['.kk.', 'kkkk', 'kkkk', '.kk.', '.kk.', '....', '.kk.', '.kk.'];
function paintStamp(g, cx, cy, kind, inside = () => true) {
  const ink = STAMP_INK[kind] || STAMP_INK.info;
  const sym = kind === 'good' ? TICK : kind === 'bad' ? CROSS : kind === 'gold' ? STAR : BANG;
  const a = 0, cs = Math.cos(a), sn = Math.sin(a); // upright: a tilted 7 px symbol turns to mush
  const sw = sym[0].length, sh = sym.length;
  for (let y = cy - 10; y <= cy + 10; y++) for (let x = cx - 10; x <= cx + 10; x++) {
    const dx = x - cx, dy = y - cy, r = Math.hypot(dx, dy);
    const ux = dx * cs + dy * sn, uy = -dx * sn + dy * cs; // sample the unrotated stamp: a painted tilt
    let on = (r > 8.0 && r < 9.8) || (r > 6.3 && r < 7.0);
    const sx = Math.round(ux + sw / 2 - 0.5), sy = Math.round(uy + sh / 2 - 0.5);
    if (sx >= 0 && sy >= 0 && sx < sw && sy < sh && sym[sy][sx] === 'k') on = true;
    if (!on || !inside(x, y)) continue;
    if (hash(x, y, 21) > 0.9) continue; // worn ink
    g.set(x, y, ink);
  }
}
// a lone rubber stamp (21x21 art px), e.g. the delivery tag's "delivered" mark
export function stampArt(kind = 'good') {
  return once('st' + kind, () => { const g = new Px(21, 21); paintStamp(g, 10, 10, kind); return g.url(1); });
}
export function ticketArt(W, H, kind = 'info') {
  return once(`tk${W}x${H}${kind}`, () => {
    const g = new Px(W, H);
    const P = kind === 'gold' ? PAPER.gold : PAPER.cream;
    const bx1 = W - 2, by1 = H - 2, my = by1 / 2;
    const inside = (x, y) => {
      if (x < 0 || y < 0 || x > bx1 || y > by1) return false;
      if ((x === 0 || x === bx1) && (y & 1)) return false; // torn zig-zag ends
      for (const nx of [0, bx1]) if ((x - nx) ** 2 + (y - my) ** 2 < 9.5) return false; // punch notches
      return true;
    };
    g.shape(inside, paperCol(P, 11), { bounds: [0, 0, bx1, by1] });
    // the stub: a touch darker, split off by a perforation
    for (let y = 2; y < by1 - 1; y++) for (let x = 2; x < STUB; x++) if (inside(x, y) && g.get(x, y) === P.base) g.set(x, y, P.sh);
    for (let y = 2; y < by1 - 1; y += 2) { g.set(STUB, y, '#a88a5c'); g.set(STUB + 1, y, P.hi); }
    paintStamp(g, 13, Math.round(my) + (kind === 'bad' ? 1 : 0), kind, inside); // a hand never stamps dead centre
    return { url: g.url(), w: W * S, h: H * S };
  });
}

// ------------------------------------------------------------------ 4. Reynard's clipboard memo + plank button
const CLIP_T = 4;
export function clipboardArt(W, H) {
  return once(`cb${W}x${H}`, () => {
    const g = new Px(W, H);
    const bx1 = W - 2, by1 = H - 2;
    const insideBoard = (x, y) => {
      if (y < CLIP_T || x < 0 || x > bx1 || y > by1) return false;
      const cx = x < 2 ? 2 - x : x > bx1 - 2 ? x - (bx1 - 2) : 0, cy = y < CLIP_T + 2 ? CLIP_T + 2 - y : y > by1 - 2 ? y - (by1 - 2) : 0;
      return cx + cy <= 2;
    };
    // oak board: bevel + wavy grain rows
    g.shape(insideBoard, (x, y, d, lit) => {
      if (d === 1) return lit > 0 ? WOOD.hi : WOOD.dk;
      if (d === 2) return lit > 0 ? WOOD.lt : WOOD.sh;
      const wave = Math.round(Math.sin(x * 0.11 + y * 0.7) * 1.2);
      if ((y + wave) % 5 === 0 && hash(x >> 2, y, 4) > 0.25) return WOOD.grain;
      if (hash(x, y, 5) > 0.97) return WOOD.sh;
      return WOOD.base;
    }, { bounds: [0, 0, bx1, by1] });
    // a knot in the wood, bottom left
    g.rows(5, by1 - 5, ['.gg.', 'gddg', '.gg.'], { g: WOOD.grain, d: WOOD.dk });
    // the memo sheet (shadow on the board, fibres, an orange letterhead rule)
    const px0 = 4, py0 = CLIP_T + 5, px1 = bx1 - 4, py1 = by1 - 5;
    for (let y = py0 + 1; y <= py1 + 1; y++) g.set(px1 + 1, y, WOOD.deep);
    for (let x = px0 + 1; x <= px1 + 1; x++) g.set(x, py1 + 1, WOOD.deep);
    const P = PAPER.white;
    const fill = paperCol(P, 17);
    for (let y = py0; y <= py1; y++) for (let x = px0; x <= px1; x++) {
      const edge = x === px0 || x === px1 || y === py0 || y === py1;
      g.set(x, y, edge ? (x === px0 || y === py0 ? '#c9b48a' : '#b09a70') : fill(x, y, 3, 1));
    }
    // curl at the paper's bottom-right corner
    g.set(px1, py1, WOOD.deep); g.set(px1 - 1, py1, '#d8c9a4'); g.set(px1, py1 - 1, '#d8c9a4');
    // letterhead: double orange rule under the name
    const ly = py0 + 12;
    for (let x = px0 + 3; x <= px1 - 3; x++) { g.set(x, ly, '#e07a3a'); if (x % 2 === 0) g.set(x, ly + 2, '#f0b080'); }
    // the steel clip over the top edge
    const cx = Math.floor((W - 1) / 2), half = 15;
    const ST = { hi: '#f2f4fa', lt: '#cdd2de', base: '#a8aec0', sh: '#7c8296', dk: '#545a6c' };
    for (let y = 0; y <= CLIP_T + 7; y++) for (let x = cx - half; x <= cx + half; x++) {
      const dx = Math.abs(x - cx);
      let col = null;
      if (y >= CLIP_T - 1) { // the plate
        if (dx > half - (y === CLIP_T - 1 ? 2 : y === CLIP_T + 7 ? 1 : 0)) continue;
        if (dx === half - (y === CLIP_T - 1 ? 2 : y === CLIP_T + 7 ? 1 : 0) || y === CLIP_T - 1 || y === CLIP_T + 7) col = INK;
        else if (y === CLIP_T) col = ST.hi;
        else if (y === CLIP_T + 6) col = ST.dk;
        else if (y === CLIP_T + 1) col = ST.lt;
        else col = (x + y) % 7 === 0 ? ST.lt : ST.base;
      } else { // the bent steel lever on top: a 2 px wire arch with a lit top
        if (dx > 9) continue;
        if (dx >= 8 || y <= 1) col = dx === 9 || y === 0 ? INK : (y === 1 && dx < 8 ? ST.hi : dx === 8 ? ST.sh : ST.lt);
        else continue;
        if (dx === 9 && y === 0) continue;
      }
      g.set(x, y, col);
    }
    // rivets
    for (const rx of [cx - half + 3, cx + half - 4]) g.rows(rx, CLIP_T + 2, ['hl', 'ld'], { h: ST.hi, l: ST.sh, d: INK });
    return { url: g.url(), w: W * S, h: H * S };
  });
}

// a wooden plank button: grain, two nails, a dark front lip that vanishes when pressed.
// One sheet of three states stacked (normal / hover / down) so the button's text can change freely.
function plankState(g, W, H, oy, state) {
  const lip = state === 'd' ? 0 : 2, top = state === 'd' ? 2 : 0;
  const bx1 = W - 2, by1 = H - 2, bot = by1 - lip;
  const P = state === 'h' ? { hi: '#f0c890', base: WOOD.lt, grain: WOOD.base } : { hi: WOOD.hi, base: WOOD.base, grain: WOOD.grain };
  const sub = new Px(W, H);
  sub.shape((x, y) => x >= 0 && x <= bx1 && y >= top && y <= bot && !((x === 0 || x === bx1) && (y === top || y === bot)), (x, y, d, l) => {
    if (d === 1) return l > 0 ? P.hi : WOOD.dk;
    const wave = Math.round(Math.sin(x * 0.3) * 0.8);
    if ((y + wave) % 4 === 1 && hash(x >> 1, y, 8) > 0.3) return P.grain;
    return P.base;
  }, { bounds: [0, 0, bx1, by1], shadow: null });
  // the plank's front edge (lip) under it, then a hard shadow
  if (lip) {
    for (let y = bot + 1; y <= by1; y++) for (let x = 1; x < bx1; x++) sub.set(x, y, y === by1 ? INK : WOOD.deep);
    sub.set(0, bot, INK); sub.set(bx1, bot, INK);
    for (let y = 2; y <= by1 + 1; y++) sub.set(bx1 + 1, y, SHADOW);
    for (let x = 2; x <= bx1; x++) sub.set(x, by1 + 1, SHADOW);
  }
  const ny = top + Math.floor((bot - top) / 2) - 1;
  for (const nx of [3, bx1 - 4]) sub.rows(nx, ny, ['hl', 'ld'], { h: '#e8ecf4', l: '#8a8e9c', d: '#3a3848' });
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) g.set(x, oy + y, sub.get(x, y));
}
export function plankArt(W, H, state = 'n') {
  return once(`pk${W}x${H}${state}`, () => {
    const g = new Px(W, H);
    plankState(g, W, H, 0, state);
    return { url: g.url(), w: W * S, h: H * S };
  });
}

// ------------------------------------------------------------------ 5. clapperboard slate (creature cam chip)
const BAR_H = 6;
export function slateArt(W, H) {
  return once(`sl${W}x${H}`, () => {
    const g = new Px(W, H);
    const bx1 = W - 2, by1 = H - 2, top = BAR_H;
    g.shape((x, y) => y >= top && x <= bx1 && y <= by1 && !((x === 0 || x === bx1) && (y === top || y === by1)), (x, y, d, lit) => {
      if (d === 1) return lit > 0 ? '#4a4a52' : '#16161a';
      if (d === 3 && (x + y) % 2 === 0) return '#b8b6a8'; // dotted chalk border
      const r = hash(x, y, 31);
      return r > 0.93 ? '#3e3e46' : r < 0.04 ? '#4a4a50' : '#2a2a30'; // chalk dust
    }, { bounds: [0, 0, bx1, by1] });
    return { url: g.url(), w: W * S, h: H * S };
  });
}
export function clapperArt(W) {
  return once(`cl${W}`, () => {
    const H = BAR_H + 1, g = new Px(W, H);
    const bx1 = W - 2, by1 = BAR_H - 1;
    g.shape((x, y) => x <= bx1 && y <= by1 && !((x === bx1) && (y === 0)), (x, y, d) => {
      if (d === 1 && y === 1) return '#ffffff';
      return ((x + (by1 - y)) % 8) < 4 ? '#f2efe2' : '#1c1c22';
    }, { bounds: [0, 0, bx1, by1] });
    // hinge
    g.rows(1, 1, ['kkk', 'kgk', 'kkk'], { k: INK, g: '#a8aec0' });
    return { url: g.url(), w: W * S, h: H * S };
  });
}

// ------------------------------------------------------------------ 5b. the camera pad's board
// a walnut board under the brass keys: mitred oak rim, wavy grain and a knot in the bed, iron bolts
export function padArt(W, H) {
  return once(`pad${W}x${H}`, () => {
    const g = new Px(W, H);
    const bx1 = W - 2, by1 = H - 2;
    g.shape((x, y) => x <= bx1 && y <= by1 && !((x === 0 || x === bx1) && (y === 0 || y === by1)), (x, y, d, lit) => {
      if (d === 1) return lit > 0 ? WOOD.hi : WOOD.dk;
      if (d === 2 || d === 3) {
        const horiz = Math.min(y, by1 - y) <= Math.min(x, bx1 - x);
        const t = horiz ? x : y;
        if ((t + (horiz ? y : x) * 3) % 6 === 0) return WOOD.grain;
        return d === 2 ? WOOD.lt : WOOD.base;
      }
      if (d === 4) return lit > 0 ? WOOD.deep : WOOD.sh; // the rim's inner step down into the bed
      const wave = Math.round(Math.sin(x * 0.17 + y) * 1.3);
      if ((y + wave) % 4 === 0 && hash(x >> 2, y, 12) > 0.3) return '#4e2f17';
      return hash(x, y, 13) > 0.96 ? '#6b4220' : '#5a3719';
    }, { bounds: [0, 0, bx1, by1] });
    // mitre joints
    for (const [x, y, dx, dy] of [[1, 1, 1, 1], [bx1 - 1, 1, -1, 1], [1, by1 - 1, 1, -1], [bx1 - 1, by1 - 1, -1, -1]]) { g.set(x + dx, y + dy, WOOD.sh); g.set(x + dx * 2, y + dy * 2, WOOD.sh); }
    // iron bolts
    for (const [x, y] of [[1, 1], [bx1 - 3, 1], [1, by1 - 3], [bx1 - 3, by1 - 3]]) g.rows(x, y, ['hl', 'ld'], { h: '#e0e4ec', l: '#8a8e9c', d: '#3a3848' });
    return { url: g.url(), w: W * S, h: H * S };
  });
}

// ------------------------------------------------------------------ 6. small round pieces
// a rubber postmark ring for the delivery tags' moose window (pixel ring, worn ink, no CSS circles)
export function postmarkArt(d = 27) {
  return once('pm' + d, () => {
    const g = new Px(d, d), c = (d - 1) / 2;
    for (let y = 0; y < d; y++) for (let x = 0; x < d; x++) {
      const r = Math.hypot(x - c, y - c);
      if (r > c - 0.4 || r < c - 2.2) continue;
      if (hash(x, y, 41) > 0.72) continue;
      g.set(x, y, '#b89a6a');
    }
    // a few wavy cancel lines leaving the ring on the right
    for (let x = Math.round(c + 4); x < d; x++) for (const yy of [c - 4, c, c + 4]) { const y = Math.round(yy + Math.sin(x * 0.9)); if (hash(x, y, 43) < 0.7) g.set(x, y, '#d8c39c'); }
    return g.url(1);
  });
}
// a little brass knob for the chip's close key
export function knobArt() {
  return once('knob', () => {
    const g = new Px(11, 12);
    g.rows(0, 0, [
      '..kkkkkkk..',
      '.khhllllmk.',
      'khllbbbbmsk',
      'klbbbbbbbsk',
      'klbbbbbbbsk',
      'klbbbbbbbsk',
      'klbbbbbbbsk',
      'kmbbbbbbssk',
      '.kmsssssdk.',
      '..kkkkkkk..',
      '..ddddddd..',
      '...........'], { k: INK, h: BRASS.hi, l: BRASS.lt, b: BRASS.base, m: BRASS.sh, s: BRASS.dk, d: SHADOW });
    return { url: g.url(), w: 22, h: 24 };
  });
}

// ------------------------------------------------------------------ skinning live elements
// paint(el, wArt, hArt) -> { url, w, h }: repainted whenever el's box changes; even-px nudge via --hb-ox / --hb-oy
const skinned = new WeakMap();
let ro = null;
function evenNudge(el, w, h) {
  const st = skinned.get(el);
  const ox = st.ox || 0, oy = st.oy || 0;
  const nx = (w - ox) % 2, ny = (h - oy) % 2;
  if (nx !== ox || ny !== oy) {
    st.ox = nx; st.oy = ny;
    el.style.setProperty('--hb-ox', nx + 'px');
    el.style.setProperty('--hb-oy', ny + 'px');
    return true;
  }
  return false;
}
function repaint(el) {
  const st = skinned.get(el);
  if (!st) return;
  const w = el.offsetWidth, h = el.offsetHeight;
  if (!w || !h) return;
  if (st.even && evenNudge(el, w, h)) { if ((st.depth = (st.depth || 0) + 1) < 3) repaint(el); st.depth = 0; return; } // re-measure at the nudged size
  const key = w + 'x' + h;
  if (key === st.key) return;
  st.key = key;
  try {
    const a = st.paint(Math.ceil(w / S), Math.ceil(h / S), el);
    if (!a) return;
    el.style.setProperty(st.prop, `url("${a.url}")`);
    el.style.setProperty(st.prop + '-size', `${a.w}px ${a.h}px`);
  } catch (e) { console.warn('hudbits paint', e); }
}
export function skin(el, paint, { prop = '--hb-art', even = true } = {}) {
  if (!el || skinned.has(el)) return;
  skinned.set(el, { paint, prop, even, key: '' });
  el.classList.add('hbk');
  if (!ro && typeof ResizeObserver === 'function') ro = new ResizeObserver((es) => es.forEach((e) => repaint(e.target)));
  ro?.observe(el, { box: 'border-box' });
  repaint(el);
}
export const restyle = (el) => { const st = skinned.get(el); if (st) { st.key = ''; repaint(el); } };

// ------------------------------------------------------------------ install
let installed = false;
export function installHudBits(ui) {
  if (installed || typeof document === 'undefined') return;
  installed = true;
  const sfx = (n, o) => { try { ui?.game?.audio?.play(n, o); } catch { /* optional */ } };
  document.documentElement.style.setProperty('--hb-knob', `url("${knobArt().url}")`);
  document.documentElement.style.setProperty('--hb-postmark', `url("${postmarkArt()}")`);
  document.documentElement.style.setProperty('--hb-dtstamp', `url("${stampArt('good')}")`);

  // 1. the hotbar's name tooltip
  const lbl = document.querySelector('.hb-fx .hb-label');
  if (lbl) skin(lbl, (w, h) => plateArt(w, h));

  // 1b. the camera pad's board
  const pad = ui?.campad || document.querySelector('#ui .campad');
  if (pad) skin(pad, (w, h) => padArt(w, h), { even: false });

  // 2. hover tips
  const tip = document.getElementById('tip'), hint = document.getElementById('toolhint');
  if (tip) skin(tip, (w, h) => tagArt(w, h, { seed: 3, pin: true }));
  if (hint) skin(hint, (w, h) => tagArt(w, h, { seed: 5, pin: true }));

  // 3. toasts: each new ticket is skinned, stamped and slapped down
  const toasts = document.getElementById('toasts');
  if (toasts && typeof MutationObserver === 'function') {
    new MutationObserver((ms) => {
      for (const m of ms) for (const n of m.addedNodes) {
        if (!(n instanceof HTMLElement) || !n.classList.contains('toast')) continue;
        const kind = n.classList.contains('bad') ? 'bad' : n.classList.contains('good') ? 'good' : n.classList.contains('gold') ? 'gold' : 'info';
        n.classList.add('hb-ticket');
        skin(n, (w, h) => ticketArt(w, h, kind));
        sfx('stamp', { volume: 0.32, pitch: 1.1 + Math.random() * 0.1 });
      }
    }).observe(toasts, { childList: true });
  }

  // 4. Reynard's memo on a clipboard, with a plank OK button
  const say = document.querySelector('#fox .say'), ok = document.getElementById('fox-ok');
  if (say) {
    say.classList.add('hb-memo');
    skin(say, (w, h) => clipboardArt(w, h));
  }
  if (ok) {
    ok.classList.add('hb-plank');
    skin(ok, (w, h, el) => {
      el.style.setProperty('--hb-art-h', `url("${plankArt(w, h, 'h').url}")`);
      el.style.setProperty('--hb-art-d', `url("${plankArt(w, h, 'd').url}")`);
      return plankArt(w, h, 'n');
    });
    ok.addEventListener('pointerenter', (e) => { if (e.pointerType !== 'touch') sfx('hover', { volume: 0.12 }); });
    ok.addEventListener('pointerdown', () => sfx('feast_click', { volume: 0.3 }));
  }

  // 5. food shelf nameplate: watch for the tag being (re)rendered
  const fpWatch = () => {
    const plate = document.querySelector('.fp .fp-plate');
    if (!plate) return false;
    const dress = () => plate.querySelectorAll('.fp-tag').forEach((t) => skin(t, (w, h) => tagArt(w, h, { seed: 7, pin: false })));
    dress();
    new MutationObserver(dress).observe(plate, { childList: true });
    return true;
  };
  if (!fpWatch()) { let n = 0; const iv = setInterval(() => { if (fpWatch() || ++n > 120) clearInterval(iv); }, 1000); }

  // 6. creature-cam chip: skinned once it exists (UI.trackEntity creates it lazily)
  const chipWatch = () => {
    const c = document.querySelector('#ui .trackchip');
    if (!c) return false;
    c.classList.add('hb-slate');
    skin(c, (w, h, el) => {
      el.style.setProperty('--hb-bar', `url("${clapperArt(w).url}")`);
      el.style.setProperty('--hb-bar-w', `${w * S}px`);
      return slateArt(w, h);
    });
    new MutationObserver(() => { if (c.classList.contains('on') && !c.classList.contains('hb-clap')) { c.classList.add('hb-clap'); sfx('rs_ticket', { volume: 0.25 }); } if (!c.classList.contains('on')) c.classList.remove('hb-clap'); })
      .observe(c, { attributes: true, attributeFilter: ['class'] });
    return true;
  };
  if (!chipWatch()) {
    const mo = new MutationObserver(() => { if (chipWatch()) mo.disconnect(); });
    mo.observe(ui?.root || document.getElementById('ui') || document.body, { childList: true });
  }
}
