// [v34 build] Pixel art for the free-build toolbox (Palette.js): hand-placed 16 x 16 tool icons,
// roof-style and wall-kind icons, material / floor / shingle swatches, the wooden toolbox tray
// with brass corners and dividers, and the blueprint drawer card with tape. Everything is a Pix
// at art resolution (1 canvas px = 1 art px), shown at whole CSS px per art px.
import { Pix, hexc, ramp, bay, noise, fbm, rng, clamp } from '../physical/pix.js';
import { WALL_MATS, FLOOR_MATS, ROOF_COLS } from '../../data/construct.js';

const C = {
  k: '#2a180c', d: '#6b4220', w: '#a86d38', W: '#dcae74', r: '#c8443a', R: '#8e2a26', o: '#e0664a',
  s: '#8a867e', S: '#c8c4b8', y: '#ffe08a', Y: '#fff6c8', c: '#f4ead3', C: '#d8c8a0', b: '#dcbd72',
  B: '#8d6c32', i: '#4a4858', I: '#8a8698', g: '#4f8a44', G: '#8ac86a', l: '#5a8ac8', L: '#a8ccec',
  p: '#e07a9a', P: '#b84a6a', x: '#d84a3a', n: '#3e7a44', m: '#2f6f4a', e: '#3a2a20',
};
const CC = Object.fromEntries(Object.entries(C).map(([k, v]) => [k, hexc(v)]));

export function grid(rows) {
  const h = rows.length, w = rows[0].length;
  const p = new Pix(w, h);
  rows.forEach((row, y) => { for (let x = 0; x < w; x++) { const c = row[x]; if (c !== '.' && CC[c]) p.set(x, y, CC[c]); } });
  return p;
}

// ---------------------------------------------------------------- tool icons (16 x 16)
const ICONS = {
  room: [
    '................',
    '.......kk.......',
    '......kook......',
    '.....koorrk.....',
    '....kooorrrk....',
    '...koooorrrRk...',
    '..kRRRRRRRRRRk..',
    '...kWWWWWWWWk...',
    '...kWkkkkkkkk...',
    '...kWkdkkyYkk...',
    '...kWkdkkYykk...',
    '...kWkbkkkkkk...',
    '...kWkdkwwwwk...',
    '..GkkkkkkkkkkG..',
    '..gG........Gg..',
    '................',
  ],
  wall: [
    '................',
    '.kkkk......kkkk.',
    '.kWdkkkkkkkkWdk.',
    '.kWdkWWWWWWkWdk.',
    '.kWdkwwwwwwkWdk.',
    '.kWdkddddddkWdk.',
    '.kWdkWWWWWWkWdk.',
    '.kWdkwwiwwwkWdk.',
    '.kWdkddddddkWdk.',
    '.kWdkWWWWWWkWdk.',
    '.kWdkwwwwiwkWdk.',
    '.kWdkddddddkWdk.',
    '.kWdkWWWWWWkWdk.',
    '.kWdkwwwwwwkWdk.',
    '.kkkkkkkkkkkkkk.',
    '................',
  ],
  door: [
    '................',
    '.kkkk......kkkk.',
    '.kWdkkkkkkkkWdk.',
    '.kWdkWkkkkWkWdk.',
    '.kWdkkxxxxkkWdk.',
    '.kWdkkxRRxkkWdk.',
    '.kWdkkxxxxkkWdk.',
    '.kWdkkxRRxkkWdk.',
    '.kWdkkxxxbkkWdk.',
    '.kWdkkxRRxkkWdk.',
    '.kWdkkxxxxkkWdk.',
    '.kWdkkxRRxkkWdk.',
    '.kWdkkxxxxkkWdk.',
    '.kWdkSSSSSSkWdk.',
    '.kkkkkkkkkkkkkk.',
    '................',
  ],
  window: [
    '................',
    '.kkkk......kkkk.',
    '.kWdkkkkkkkkWdk.',
    '.kWdkWWWWWWkWdk.',
    '.kWdkwkkkkwkWdk.',
    '.kWdnkLkLLknWdk.',
    '.kWdnkLLkLknWdk.',
    '.kWdnkkkkkknWdk.',
    '.kWdnkLkLLknWdk.',
    '.kWdnkLLLkknWdk.',
    '.kWdkkkkkkkkWdk.',
    '.kWdkpGpGpGkWdk.',
    '.kWdkddddddkWdk.',
    '.kWdkwwwwwwkWdk.',
    '.kkkkkkkkkkkkkk.',
    '................',
  ],
  floor: [
    '................',
    '................',
    '................',
    '......kkkkkkkkkk',
    '......kccxxccxxk',
    '.....kccxxccxxk.',
    '.....kxxccxxcck.',
    '....kxxccxxcck..',
    '....kccxxccxxk..',
    '...kccxxccxxk...',
    '...kxxccxxcck...',
    '..kxxccxxcck....',
    '..kddddddddk....',
    '..kkkkkkkkkk....',
    '................',
    '................',
  ],
  roof: [
    '...........cc...',
    '..........cC....',
    '..........kkk...',
    '.......kk.kxk...',
    '......kookkxk...',
    '.....koorrkxk...',
    '....kooorrrRk...',
    '...koRoorrRrRk..',
    '..koooRoorRrrRk.',
    '.kRRRRRRRRRRRRRk',
    '..kWWWWWWWWWWWk.',
    '..kwwwwwwwwwwwk.',
    '..kkkkkkkkkkkkk.',
    '................',
    '................',
    '................',
  ],
  paint: [
    '............kk..',
    '...........kWk..',
    '..........kWdk..',
    '.........kWdk...',
    '........kWdk....',
    '.......kbBk.....',
    '......kbBk......',
    '.....kroRk......',
    '....kroRk.......',
    '...kroRk........',
    '...kork.........',
    '....kk..........',
    '.....r..........',
    '....ror.........',
    '..rroooRr.......',
    '...RRRR.........',
  ],
  furniture: [
    '................',
    '....kkkkkkkk....',
    '...kppppppppk...',
    '...kpPppppPpk...',
    '...kppppppppk...',
    '.kkkpppPpppPkkk.',
    'kPPkppppppppkPPk',
    'kPPkkkkkkkkkkPPk',
    'kPPkcccccccckPPk',
    'kPPkCCCCCCCCkPPk',
    'kkkkkkkkkkkkkkkk',
    '.kddddddddddddk.',
    '.kdk........kdk.',
    '.kbk........kbk.',
    '................',
    '................',
  ],
  facility: [
    '................',
    '.....kkkkkk.....',
    '....kooooook....',
    '...koyyyyyyok...',
    '...koyYYYYyok...',
    '...koyYkkYyok...',
    '...koyyyyyyok...',
    '...kkkkkkkkkk...',
    '...kdbdbdbdbk...',
    '...kbdbdbdbdk...',
    '...kdbdbdbdbk...',
    '...kWwwwwwwdk...',
    '...kWwwwwwwdk...',
    '...kkkkkkkkkk...',
    '................',
    '................',
  ],
  back: [
    '................',
    '................',
    '......kk........',
    '.....kbk........',
    '....kbbkkkkkkk..',
    '...kbbbbbbbbbbk.',
    '..kbbbbbbbbbbbk.',
    '...kBBBBBBBBBBk.',
    '....kBBkkkkkkk..',
    '.....kBk........',
    '......kk........',
    '................',
    '................',
    '................',
    '................',
    '................',
  ],
};
// roof styles (16 x 12)
const STYLE_ICONS = {
  gable: [
    '................',
    '.......kk.......',
    '......kook......',
    '.....koorrk.....',
    '....koRorRrk....',
    '...kooRorrRrk...',
    '..kRRRRRRRRRRk..',
    '...kWWWWWWWWk...',
    '...kwwwwwwwwk...',
    '...kwwwwwwwwk...',
    '...kkkkkkkkkk...',
    '................',
  ],
  hip: [
    '................',
    '................',
    '.....kkkkkk.....',
    '....koooorrk....',
    '...koRoorrRrk...',
    '..koooRorRrrRk..',
    '.kRRRRRRRRRRRRk.',
    '..kWWWWWWWWWWk..',
    '..kwwwwwwwwwwk..',
    '..kwwwwwwwwwwk..',
    '..kkkkkkkkkkkk..',
    '................',
  ],
  flat: [
    '................',
    '................',
    '...........kk...',
    '...........kI...',
    '.kkkkkkkkkkkkkk.',
    '.kSSSSSSSSSSSSk.',
    '.ksssssssGsssk..',
    '..kWWWWWWWWWWk..',
    '..kwwwwwwwwwwk..',
    '..kwwwwwwwwwwk..',
    '..kkkkkkkkkkkk..',
    '................',
  ],
  none: [
    '................',
    '..xx........xx..',
    '...xx......xx...',
    '....xx....xx....',
    '.....xx..xx.....',
    '..kkkkxxxxkkkk..',
    '..kWWWWxxWWWWk..',
    '..kwwwxxxxwwwk..',
    '..kwwxx..xxwwk..',
    '..kwxx....xxwk..',
    '..kkkkkkkkkkkk..',
    '................',
  ],
};

const iconCache = new Map();
export function iconPix(name) {
  if (iconCache.has(name)) return iconCache.get(name);
  const rows = ICONS[name] || STYLE_ICONS[name];
  const p = rows ? grid(rows) : null;
  iconCache.set(name, p);
  return p;
}
export const TOOL_ICON_NAMES = Object.keys(ICONS);

// ---------------------------------------------------------------- swatches (14 x 14 + outline)
const S = 14;
function frame(p, light = '#f6e6ac', dark = '#2a180c') {
  const L = hexc(light), D = hexc(dark);
  for (let i = 0; i < S; i++) { p.set(i, 0, D); p.set(i, S - 1, D); p.set(0, i, D); p.set(S - 1, i, D); }
  // a lit inner bevel top-left
  for (let i = 1; i < S - 1; i++) { if (i < S - 2) p.over(i, 1, L, 70); p.over(1, i, L, 50); }
  return p;
}
function rampPick(R, v) { return R[clamp(Math.floor(v), 0, R.length - 1)]; }

export function wallSwatch(mat) {
  const M = WALL_MATS[mat] || WALL_MATS.planks;
  const R = ramp(M.ramp.map((n) => '#' + n.toString(16).padStart(6, '0')));
  const p = new Pix(S, S);
  for (let y = 1; y < S - 1; y++) for (let x = 1; x < S - 1; x++) {
    let c;
    const n = noise(x, y, 7);
    if (M.plaster) {
      c = rampPick(R, 3 + (n < 0.12 ? -1 : n > 0.9 ? 1 : 0));
      // half-timber studs + brace
      if (x === 4 || x === 10) c = hexc('#6a4424');
      if (y === 7) c = hexc('#6a4424');
      if (x > 4 && x < 10 && y < 7 && x - 4 === 7 - y) c = hexc('#6a4424');
    } else if (mat === 'logs') {
      const r = (y - 1) % 4;
      c = r === 0 ? hexc('#d2c8b0') : rampPick(R, r === 1 ? 1.5 : r === 3 ? 3.2 : 2.6 + bay(x, y) * 0.6);
      if (x === 1 || x === S - 2) c = r === 0 ? c : hexc('#d8a868');
    } else if (mat === 'stone') {
      const row = Math.floor((y - 1) / 4), off = row % 2 ? 2 : 0;
      const col = Math.floor((x - 1 + off) / 5);
      const edge = (y - 1) % 4 === 3 || (x - 1 + off) % 5 === 4;
      c = edge ? hexc('#d2c8b0') : rampPick(R, 2 + noise(col, row, 3) * 2.4 + (bay(x, y) - 0.5) * 0.8);
      if (!edge && noise(x, y, 11) < 0.05) c = hexc('#6a8a4a');
    } else if (mat === 'brick') {
      const row = Math.floor((y - 1) / 3), off = row % 2 ? 3 : 0;
      const edge = (y - 1) % 3 === 2 || (x - 1 + off) % 6 === 5;
      c = edge ? hexc('#d8c8b0') : rampPick(R, 2.2 + noise(Math.floor((x + off) / 6), row, 5) * 1.6);
    } else if (mat === 'birch') {
      c = rampPick(R, 3 + (bay(x, y) > 0.8 ? 1 : 0));
      if ((x % 5 === 0) && y % 3 !== 1) c = rampPick(R, 1.4);
      if (noise(x, y, 4) < 0.1) c = hexc('#2a2a2a');
    } else {
      // planks: horizontal boards, seams, board ends, a nail
      const r = (y - 1) % 3;
      const board = Math.floor((y - 1) / 3);
      const end = (x + board * 5) % 9 === 0;
      c = r === 2 || end ? rampPick(R, 0.5) : rampPick(R, 2.4 + noise(x >> 1, board, 2) * 1.6 + (r === 0 ? 0.7 : 0));
      if (r === 1 && (x + board * 5) % 9 === 2) c = hexc('#4a4858');
    }
    p.set(x, y, c);
  }
  return frame(p);
}

export function floorSwatch(mat) {
  const p = new Pix(S, S);
  for (let y = 1; y < S - 1; y++) for (let x = 1; x < S - 1; x++) {
    let c;
    const n = noise(x, y, 3);
    switch (mat) {
      case 'walnut': { // herringbone
        const u = (x + y) % 8, v = (x - y + 64) % 8;
        const a = Math.floor((x + y) / 4) % 2 === 0;
        c = hexc(a ? (u === 0 ? '#4a2a14' : n < 0.3 ? '#7a4a28' : '#8a5a32') : v === 0 ? '#4a2a14' : n < 0.3 ? '#9a6a3e' : '#a87a48');
        break;
      }
      case 'flags': {
        const cell = (Math.floor((x - 1) / 6) + Math.floor((y - 1) / 6) * 3);
        const edge = (x - 1) % 6 === 5 || (y - 1 + (Math.floor((x - 1) / 6) % 2) * 3) % 6 === 5;
        c = edge ? hexc('#6a665e') : hexc(['#a8a296', '#b8b2a4', '#9a958a', '#c4bfb2'][Math.floor(noise(cell, 1, 9) * 4)]);
        if (!edge && n < 0.08) c = hexc('#8a857a');
        break;
      }
      case 'checker': c = hexc(((Math.floor((x - 1) / 3) + Math.floor((y - 1) / 3)) & 1) ? '#d84a3a' : '#f4ead3'); if (n < 0.06) c = hexc('#b8a890'); break;
      case 'straw': c = hexc(((x + (y >> 1)) % 3 === 0) ? '#b8983e' : (y % 2 ? '#e0c87a' : '#eed894')); break;
      case 'moss': {
        const edge = noise(Math.floor(x / 3), Math.floor(y / 3), 5) < 0.5 ? (x % 3 === 0 || y % 3 === 0) : false;
        c = edge ? hexc('#4a6a34') : hexc(n < 0.4 ? '#7a9a5a' : n < 0.7 ? '#8a8578' : '#9ab46a');
        break;
      }
      default: { // planks running across
        const r = (x - 1) % 4, board = Math.floor((x - 1) / 4);
        const end = (y + board * 4) % 10 === 0;
        c = r === 3 || end ? hexc('#6a4424') : hexc(n < 0.25 ? '#b48452' : r === 0 ? '#d4a46a' : '#c0905a');
      }
    }
    p.set(x, y, c);
  }
  return frame(p);
}

export function shingleSwatch(col) {
  const R = (ROOF_COLS[col] || ROOF_COLS.red).ramp.map((n) => hexc('#' + n.toString(16).padStart(6, '0')));
  const p = new Pix(S, S);
  for (let y = 1; y < S - 1; y++) for (let x = 1; x < S - 1; x++) {
    const row = Math.floor((y - 1) / 3), r = (y - 1) % 3;
    const off = row % 2 ? 2 : 0;
    const seam = (x + off) % 4 === 0;
    let c = r === 2 ? R[1] : seam ? R[1] : r === 0 ? R[2] : R[0];
    if (col === 'thatch') c = ((x + y * 3) % 4 === 0) ? R[1] : r === 0 ? R[2] : R[0];
    if (noise(x, y, 8) < 0.05) c = R[3];
    p.set(x, y, c);
  }
  return frame(p);
}

// ---------------------------------------------------------------- the toolbox tray
const WOOD = ramp(['#2a180c', '#3b2414', '#55331a', '#6b4220', '#7a4d24', '#8b5a2b', '#a86d38', '#c98f55', '#dcae74']);
const BRASS = ramp(['#3a2610', '#5c4219', '#8d6c32', '#b8924c', '#dcbd72', '#f6e6ac']);
const INK = hexc('#21160f');

/** wooden tray w x h with n slots of slot px (left pad lp) -> Pix */
export function paintTray(w, h, slots, { seed = 5 } = {}) {
  const p = new Pix(w, h + 3);
  // hard dithered drop shadow
  for (let y = 3; y < h + 3; y++) for (let x = 2; x < w; x++) if (((x + y) & 1) === 0) p.set(x, y, hexc('#120a06'), 140);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    // planks: two long boards, grain streaks
    const board = y < h / 2 ? 0 : 1;
    const g = fbm(x * 0.35, y * 2.2 + board * 40, 9, seed + board) - 0.5;
    let v = 5.2 + g * 3 + (noise(x >> 2, y, seed) - 0.5) * 0.6;
    if (Math.abs(y - Math.floor(h / 2)) < 1) v = 2.2; // the seam between the boards
    if (y === 1) v += 1.6;
    if (y >= h - 2) v -= 1.6;
    let c = WOOD[clamp(Math.floor(v + bay(x, y) * 0.8 - 0.4), 0, 8)];
    if (x === 0 || y === 0 || x === w - 1 || y === h - 1) c = INK;
    else if (x === 1) c = WOOD[7];
    else if (x === w - 2) c = WOOD[2];
    p.set(x, y, c);
  }
  // knots
  const r = rng(seed);
  for (let k = 0; k < Math.max(2, w / 70); k++) {
    const kx = 8 + Math.floor(r() * (w - 16)), ky = 3 + Math.floor(r() * (h - 6));
    p.set(kx, ky, WOOD[1]); p.set(kx + 1, ky, WOOD[2]); p.set(kx - 1, ky, WOOD[3]); p.set(kx, ky - 1, WOOD[7]);
  }
  // sunken slots (dark recess with a lit bottom lip)
  for (const s of slots) {
    for (let y = s.y; y < s.y + s.h; y++) for (let x = s.x; x < s.x + s.w; x++) {
      const e = Math.min(x - s.x, y - s.y, s.x + s.w - 1 - x, s.y + s.h - 1 - y);
      let c = WOOD[clamp(Math.floor(2.4 + (fbm(x, y, 5, 3) - 0.5) * 1.5 + bay(x, y) * 0.6), 0, 8)];
      if (e === 0) c = y === s.y + s.h - 1 ? WOOD[7] : x === s.x + s.w - 1 ? WOOD[5] : WOOD[0];
      else if (y === s.y + 1) c = WOOD[1];
      p.set(x, y, c);
    }
  }
  // brass corner brackets with rivets
  const corner = (cx, cy, fx, fy) => {
    for (let j = 0; j < 7; j++) for (let i = 0; i < 7; i++) {
      if (i + j > 8) continue;
      const x = fx ? cx - i : cx + i, y = fy ? cy - j : cy + j;
      const edge = i === 0 || j === 0 || i + j === 8;
      p.set(x, y, edge ? BRASS[1] : BRASS[clamp(Math.floor(3.2 + (j < 2 ? 1 : 0) - (i + j) * 0.12 + bay(x, y) * 0.5), 0, 5)]);
    }
    const rx = fx ? cx - 2 : cx + 2, ry = fy ? cy - 2 : cy + 2;
    p.set(rx, ry, BRASS[5]); p.set(rx + 1, ry + 1, BRASS[1]);
  };
  corner(0, 0, false, false); corner(w - 1, 0, true, false); corner(0, h - 1, false, true); corner(w - 1, h - 1, true, true);
  // nails along the top rail
  for (let x = 12; x < w - 10; x += 34) { p.set(x, 2, hexc('#4a4858')); p.set(x, 3, hexc('#8a8698')); }
  return p;
}

// ---------------------------------------------------------------- the blueprint drawer card
const BLUE = ramp(['#173a6a', '#1f4f8a', '#2a5f9e', '#3a70b0', '#5d8cc4', '#a8c8ec', '#e8f2ff']);
export function paintCard(w, h, { seed = 9 } = {}) {
  const p = new Pix(w, h + 2);
  for (let y = 2; y < h + 2; y++) for (let x = 2; x < w; x++) if (((x + y) & 1) === 0) p.set(x, y, hexc('#0a1020'), 120);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    // a slightly wobbly torn top edge
    if (y < 2 && noise(x >> 1, 1, seed) < (y === 0 ? 0.55 : 0.18)) continue;
    let v = 2 + (fbm(x, y, 18, seed) - 0.5) * 1.6 + (bay(x, y) - 0.5) * 0.7;
    let c = BLUE[clamp(Math.floor(v), 0, 6)];
    if ((x % 8 === 0 || y % 8 === 0) && noise(x, y, 3) > 0.2) c = BLUE[3];
    if ((x % 32 === 0 || y % 32 === 0)) c = BLUE[4];
    if (x === 0 || x === w - 1 || y === h - 1) c = BLUE[0];
    p.set(x, y, c);
  }
  // fold crease
  const fx = Math.floor(w * 0.62);
  for (let y = 2; y < h - 1; y++) { p.set(fx, y, BLUE[1]); if (y % 3) p.set(fx + 1, y, BLUE[4]); }
  // masking tape strips at the top corners
  const tape = (tx, ty, ang) => {
    for (let j = 0; j < 6; j++) for (let i = 0; i < 16; i++) {
      const x = tx + i + Math.round(j * ang), y = ty + j + Math.round(i * -ang * 0.3);
      const torn = (i === 0 || i === 15) && noise(i, j, 4) < 0.5;
      if (torn) continue;
      const t = j === 0 ? '#fff6dc' : j === 5 ? '#c8b688' : noise(x, y, 2) < 0.15 ? '#d8c89a' : '#eadcb0';
      p.set(x, y, hexc(t), 235);
    }
  };
  tape(4, -1, 0.15);
  tape(w - 22, -1, -0.15);
  return p;
}

// little paper tag (room labels / price tags): w x h, string hole at the left
export function paintTag(w, h, { tone = 'paper', seed = 2 } = {}) {
  const P = tone === 'red' ? ramp(['#80202e', '#b0303a', '#d9453b', '#f07a52']) : ramp(['#b7a57c', '#dccdaa', '#e9dcbe', '#f4ead3', '#fcf6e8']);
  const p = new Pix(w + 2, h + 3);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    // clipped corners at the hole end
    if (x < 4 && (y < 4 - x || y > h - 5 + x)) continue;
    const t = P.length - 2 + (bay(x, y) < 0.15 ? 1 : 0) - (y === h - 1 ? 2 : 0) + (noise(x, y, seed) < 0.06 ? -1 : 0);
    p.set(x + 1, y + 1, P[clamp(t, 0, P.length - 1)]);
  }
  p.outline(INK);
  // the string hole with a brass eyelet
  const hy = Math.floor(h / 2) + 1;
  p.set(4, hy - 1, BRASS[3]); p.set(5, hy - 1, BRASS[4]); p.set(3, hy, BRASS[2]); p.set(4, hy, INK); p.set(5, hy, INK); p.set(6, hy, BRASS[4]);
  p.set(4, hy + 1, BRASS[2]); p.set(5, hy + 1, BRASS[3]);
  for (let x = 2; x < w + 1; x++) if (!p.a(x, h + 2) && (x & 1) === 0) p.set(x, h + 2, hexc('#120a06'), 120);
  return p;
}
