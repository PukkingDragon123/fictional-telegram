// [v37 desk] Closing the Books: the hand-built props and painted papers of the v37 desk scene (desk37.js).
//
// Every round prop is lathed from a hand-written radius table, one row per voxel layer, and each layer's
// footprint comes from the hand-typed disc masks below (half-widths per row), never a computed circle.
// Painted things are hard-pixel canvases: no gradients, no blur; fades are dithered.
import { VoxelModel } from '../../core/voxel.js';
import { pxTextBuf } from '../../ui/kinetic/pxfont.js';
import { hsh, cv, txt, tw, px, paperBG, icon, fmt, sgn, clamp, INK, RED, GREEN, PENCIL, stars, penLine, CW, CH } from './deskReport.js';
import { pxWrap } from '../../ui/kinetic/pxfont.js'; // [v37 desk fixer]

const H = (s) => (typeof s === 'number' ? s : parseInt(s.slice(1), 16));

// ------------------------------------------------------------------ hand-typed disc masks: half-width of each row, z = -r..r
export const DISC = {
  1: [0, 1, 0],
  2: [1, 2, 2, 2, 1],
  3: [1, 2, 3, 3, 3, 2, 1],
  4: [2, 3, 4, 4, 4, 4, 4, 3, 2],
  5: [2, 4, 4, 5, 5, 5, 5, 5, 4, 4, 2],
  6: [2, 4, 5, 5, 6, 6, 6, 6, 6, 5, 5, 4, 2],
  7: [3, 5, 6, 6, 7, 7, 7, 7, 7, 7, 7, 6, 6, 5, 3],
  8: [3, 5, 6, 7, 7, 8, 8, 8, 8, 8, 8, 8, 7, 7, 6, 5, 3],
  9: [3, 5, 6, 7, 8, 8, 9, 9, 9, 9, 9, 9, 9, 8, 8, 7, 6, 5, 3],
};
export function inDisc(r, x, z) {
  if (r <= 0) return false;
  const row = DISC[Math.min(9, r)];
  const hw = row[z + r];
  return hw != null && Math.abs(x) <= hw;
}
/** the cells of a disc of radius r as [x, z, edge] */
export function discCells(r) {
  const out = [];
  if (r <= 0) return out;
  const row = DISC[Math.min(9, r)];
  for (let z = -r; z <= r; z++) {
    const hw = row[z + r];
    for (let x = -hw; x <= hw; x++) {
      const edge = !inDisc(r, x + 1, z) || !inDisc(r, x - 1, z) || !inDisc(r, x, z + 1) || !inDisc(r, x, z - 1);
      out.push([x, z, edge]);
    }
  }
  return out;
}
/** the front-most z of column x in a disc (the camera side) */
export function frontZ(r, x) { for (let z = r; z >= -r; z--) if (inDisc(r, x, z)) return z; return 0; }
/** light from the upper left front: the ramp index for an edge cell at (x, z) of a disc of radius r */
export function rampAt(n, x, z, r, seed = 1, top = false) {
  const k = (-0.6 * x + 0.8 * z) / Math.max(1, r);
  const i = Math.round(((k + 1) / 2) * (n - 1) + (hsh(x, z, seed) - 0.5) * 0.7 + (top ? 0.8 : 0));
  return clamp(i, 0, n - 1);
}
/** stack disc layers from a radius table; color(x, y, z, r, edge, row) -> hex | null */
export function lathe(v, radii, color, o = {}) {
  radii.forEach((r, i) => {
    const y = (o.y0 || 0) + i;
    for (const [x, z, edge] of discCells(r)) {
      if (o.shell && !edge && i > 0 && i < radii.length - 1) continue;
      const c = color(x, y, z, r, edge, i);
      if (c != null) v.set(x, y, z, H(c));
    }
  });
  return v;
}

const BRASS = ['#5a3a10', '#8a6420', '#c8962a', '#e8b84a', '#fff0a0'];
const WALNUT = ['#2e1a10', '#51301a', '#6e4024', '#8c5632', '#a8703e'];
const BEECH = ['#6a4020', '#a06a36', '#cc9450', '#ecc282']; // [v38 v38desk] r3 the stamp's turned handle
const BAIZE = ['#16301f', '#224a30', '#2e5e3a', '#46784c']; // [v38 v38desk] r3 the tray's felt
const BURLAP = ['#4a2e16', '#6e4a28', '#94683c', '#b88c58', '#d8b07a'];

// ------------------------------------------------------------------ voxel props (VS voxels, origin = bottom centre)
/** the keyboard: a beige case and hand-placed cream 2x1 keycaps (the caps are a separate mesh so they can press) */
export function keyboardModel() {
  const body = new VoxelModel(), keys = new VoxelModel();
  const CASE = 0xd8ccae, CASE_D = 0xb8aa88, CASE_L = 0xe8dcc0, SH = 0xc8b894;
  for (let x = -16; x <= 15; x++) for (let z = -6; z <= 5; z++) {
    if ((x === -16 || x === 15) && (z === -6 || z === 5)) continue;
    body.set(x, 0, z, z === 5 ? CASE_D : x === -16 ? CASE_L : hsh(x, z, 61) < 0.08 ? CASE_D : CASE);
  }
  for (let x = -15; x <= 14; x++) body.set(x, 1, -6, x % 7 === 0 ? CASE_D : CASE_L); // the raised back lip
  const CAP = 0xf0e6cc, HI = 0xfff8e8, ENTER = 0x8c867a, ESC = 0xc8302a, ESC_L = 0xe85a4a;
  const cap = (x0, x1, z0, z1, col = CAP, hi = HI) => {
    for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++) keys.set(x, 1, z, x === x0 && z === z0 ? hi : col);
    for (let x = x0; x <= x1; x++) body.set(x, 0, z1 + 1, SH); // its shadow row on the case
  };
  for (let ri = 0; ri < 4; ri++) {
    const z = -4 + ri * 2;
    for (let x = -14 + (ri % 2); x + 1 <= 13; x += 3) {
      if (ri === 3 && x >= -7 && x <= 5) continue; // the spacebar
      if ((ri === 1 || ri === 2) && x + 1 >= 11) continue; // the tall Enter
      if (ri === 0 && x === -14) { cap(x, x + 1, z, z, ESC, ESC_L); continue; }
      cap(x, x + 1, z, z);
    }
  }
  cap(-6, 5, 2, 2); // the long spacebar
  cap(11, 13, -2, 0, ENTER, 0xa8a294); // the tall grey Enter
  return { body, keys };
}

/** the coin jar: clear glass (only the silhouette columns, the lip ring and two glint streaks) and a brass screw lid with a slot */
export const JAR_R = [7, 8, 8, 8, 8, 8, 8, 8, 7, 6, 5, 5, 6, 6];
export function jarModels() {
  const glass = new VoxelModel(), lid = new VoxelModel();
  const G = 0x8fc4cc, GL = 0xbfe4ea, GD = 0x6fa8b4, GB = 0x5f9aa6, W = 0xf4feff;
  // the base: a thick glass disc the coins sit on
  // [v37desk fix2] only the base's rim: through the glass you see the coins and the tray, not a blue floor
  for (const [x, z, edge] of discCells(7)) if (edge) glass.set(x, 0, z, z < 0 ? GD : z > 3 ? GL : G);
  void GB;
  const top = JAR_R.length - 1;
  JAR_R.forEach((r, y) => {
    if (y === 0) return;
    const row = DISC[r];
    for (let z = -r; z <= r; z++) {
      const hw = row[z + r];
      if (hw !== r) continue; // the side columns: where the disc is widest
      glass.set(-r, y, z, GL); glass.set(r, y, z, GD);
    }
    // shoulders and the neck: dashes of the front arc so the change in radius reads
    if (r !== JAR_R[y - 1] || y >= top - 1) {
      for (const [x, z, edge] of discCells(r)) {
        if (!edge) continue;
        if (y >= top - 1) { if (y === top) glass.set(x, y, z, z > 0 ? GL : GD); else if (z <= 0) glass.set(x, y, z, GD); continue; }
        if (z > 0 && Math.abs(x) >= r - 2) glass.set(x, y, z, G); // [v38 v38desk] the shoulder curves at the silhouette, not a dotted net
      }
    }
  });
  // [v38 v38desk] the back of the glass is solid, a cool tint with a few lighter flecks: held up side-on it is the jar's
  // body behind the gold (not the tray's planks through an outline); from above it is the far wall of the jar
  JAR_R.forEach((r, y) => {
    if (y === 0 || y >= top - 1) return;
    for (const [x, z, edge] of discCells(r)) if (edge && z < 0 && Math.abs(x) < r) glass.set(x, y, z, (x * 3 + y * 5 + 70) % 9 === 0 ? GD : GB);
  });
  // two white glint streaks down the front left, where the band does not cover them (below it, and up the neck)
  const gl = (x, y) => glass.set(x, y, frontZ(JAR_R[y], x), W);
  [1, 2, 8].forEach((y) => gl(-6, y)); [9, 10].forEach((y) => gl(-4, y)); gl(-3, 12); gl(-4, 2); gl(5, 1);
  // the lid: two brass rows, screw ridges, a coin slot on top
  // [v37desk fix2] a screw band knurled into vertical ridges (two rows), then the top: a rolled rim, an inset ring, the slot
  // [v38 v38desk] the lid is a band now (a knurled ring one voxel proud of the lip, then the slotted cap), so the glass
  // shoulders and the coins read around it from above, not a brass disc as wide as the jar
  [7, 6].forEach((r, i0) => {
    const i = i0 === 0 ? 1 : 2;
    for (const [x, z, edge] of discCells(r)) {
      const y = i0;
      if (i === 2 && Math.abs(x) <= 2 && (z === 0 || z === -1)) { lid.set(x, y, z, z === 0 ? 0x1a1006 : 0x3a2a10); continue; }
      let c;
      if (i < 2 && edge) {
        const rid = Math.floor((Math.atan2(z, x) + Math.PI) * (r * 0.9)) % 2; // the ridges
        c = BRASS[clamp(rampAt(5, x, z, r, 7, false) + (rid ? 1 : -1), 0, 4)];
      } else if (i < 2) c = BRASS[1];
      else {
        const d = Math.hypot(x, z);
        c = edge ? BRASS[clamp(rampAt(5, x, z, r, 9, true), 1, 4)] : d > r - 2.2 ? BRASS[1] : d < 2.6 ? BRASS[3] : BRASS[2];
        if ((x === -2 && z === 2) || (x === -3 && z === 1) || (x === -1 && z === 3)) c = BRASS[4]; // the shine
      }
      lid.set(x, y, z, H(c));
    }
  });
  return { glass, lid };
}

/** [v37 desk fixer] the takings sack at fill k (0 full .. 1 empty): a cartoon money bag, lathed from hand-typed
 *  radius rows: a flat base, a fat belly, a rope-cinched neck and a gathered, ragged flare on top (closed: no
 *  dark mouth). Six coin knuckles push at the cloth, a gold coin is painted on the front, the rope ends dangle. */
const SACK_FULL = [5, 7, 8, 8, 8, 8, 7, 6, 4, 2, 2, 3, 4, 4, 3];
const SACK_FLAT = [7, 8, 8, 6, 3, 2, 3, 3, 2];
const SACK = ['#5a3818', '#8a5a2e', '#b07a42', '#d4a05e', '#ecc888'];
const LUMPS = [[2.4, 3], [5.3, 4]]; // [v37desk fix2] two knuckles of coin, not six bumps
const COIN_DISC = ['..###..', '.#####.', '#######', '#######', '#######', '.#####.', '..###..'];
export function sackModel(k) {
  if (k >= 0.99) return emptySackModel(); // [v38 v38desk] r2: emptied, it lies folded flat, never a mound
  k = Math.min(k, 0.55); // [v38 v38desk] r2: it slumps a little per row, then folds flat at the end
  const v = new VoxelModel();
  const n = Math.round(SACK_FULL.length + (SACK_FLAT.length - SACK_FULL.length) * k);
  const radii = [];
  for (let i = 0; i < n; i++) {
    const u = n > 1 ? i / (n - 1) : 0;
    const a = SACK_FULL[Math.round(u * (SACK_FULL.length - 1))], b = SACK_FLAT[Math.round(u * (SACK_FLAT.length - 1))];
    radii.push(clamp(Math.round(a + (b - a) * k), 1, 8));
  }
  // the tie: the narrowest row above the belly
  let neck = Math.max(3, n - 4);
  for (let i = 3; i < n - 1; i++) if (radii[i] < radii[neck]) neck = i;
  const top = n - 1;
  // [v37desk fix2] three flat tones lit from the upper left (a highlight up the left of the belly, the shadow side at the
  // back right), no noise: the burlap is a sparse cross-stitch fleck. Empty, its rim crumples into folds.
  // [v38 v38desk] r2: three big flat tones by side (lit left, body, shade right), no per-voxel speckle
  const tone = (x, z, r, i, lift = 0) => {
    const kk = -x / Math.max(1, r) + (z > 0 ? 0.15 : -0.25) + lift;
    return kk > 0.55 && i > 1 && i < neck - 1 ? 3 : kk > -0.45 ? 2 : 1;
  };
  // emptied, the cloth slumps into an irregular two-lobed puddle (not a disc): the footprint is cut by an angular profile
  const lobe = (x, z, r, i) => {
    if (k < 0.3 || i > neck) return true;
    const ang = Math.atan2(z, x), kk = (k - 0.3) / 0.7;
    const re = r * (1 - 0.2 * kk + 0.2 * kk * Math.cos(2 * ang + 0.7) + 0.16 * kk * (hsh(Math.floor((ang + Math.PI) * 2.4), i >> 1, 44) - 0.5));
    return Math.hypot(x, z) <= re + 0.5;
  };
  lathe(v, radii, (x, y, z, r, edge, i) => {
    if (!lobe(x, z, r, i)) return null;
    edge = edge || !lobe(x + 1, z, r, i) || !lobe(x - 1, z, r, i) || !lobe(x, z + 1, r, i) || !lobe(x, z - 1, r, i);
    // a cell the next row up does not cover is part of the top surface you see (no holes where the radius steps in)
    const covered = i < top && inDisc(radii[i + 1], x, z) && lobe(x, z, radii[i + 1], i + 1);
    if (!edge && covered && i > 0) return null;
    const ang = Math.atan2(z, x);
    if (!edge && !covered && i >= 1 && i < neck) { // the shoulders seen from above: slack folds when empty, the lit cloth when full
      if (k > 0.45) return Math.floor((ang + Math.PI) * 2.5) % 2 ? SACK[2] : SACK[1];
      return SACK[clamp(tone(x, z, r, i, 0.5), 1, 4)];
    }
    if (i === neck) return (x + z + y) % 2 ? '#c89850' : '#7a4a1e'; // twisted rope
    if (i > neck) { // the gathered flare: vertical folds, a ragged rim, closed cloth on top
      if (i === top && edge && hsh(x, z, 37) < 0.28) return null;
      const fold = Math.floor((ang + Math.PI) * 2.2) % 2;
      if (i === top && !edge) return hsh(x, z, 38) < 0.3 ? SACK[1] : SACK[2];
      return SACK[clamp(tone(x, z, r, i) + (fold ? 1 : -1), 0, 4)];
    }
    if (i === 0) return edge ? SACK[0] : SACK[1];
    if (edge && i === 1 && z < 0) return SACK[0];
    return SACK[tone(x, z, r, i) + 1]; // big flat tone areas: it reads as one sack, not a patchwork [v38 v38desk] r3: a step brighter (it sank into the dark tray)
  });
  // a patch sewn on the front left: lighter cloth, dark running stitches round it
  if (neck >= 6 && k < 0.7) for (let y = 2; y <= 4; y++) for (let dx = -6; dx <= -3; dx++) {
    const r = radii[y]; if (!r || -dx > r) continue;
    const z = frontZ(r, dx), ed = y === 2 || y === 4 || dx === -6 || dx === -3;
    v.set(dx, y, z, ed ? ((dx + y) % 2 ? 0x3a2410 : 0xb88c58) : (dx + y) % 3 ? 0xcaa070 : 0xd8b07a);
  }
  // knuckles of coins pushing at the cloth
  if (k < 0.85) for (const [a, y] of LUMPS) {
    if (y >= neck - 1) continue;
    const r = radii[y] + 1, x = Math.round(Math.cos(a) * r), z = Math.round(Math.sin(a) * r);
    for (const dy of [0, 1]) v.set(x, y + dy, z, H(SACK[clamp(rampAt(5, x, z, r, 19) + 1, 0, 4)]));
  }
  // the knot at the front of the rope, and its two ends hanging down the belly
  const nr = radii[neck], fz = frontZ(nr, 0) + 1;
  v.set(0, neck, fz, 0xc89850); v.set(1, neck, fz, 0x7a4a1e); v.set(-1, neck, fz, 0x9a6a30);
  for (let d = 1; d <= 3 && neck - d >= 1; d++) {
    const r = radii[neck - d];
    v.set(-1, neck - d, frontZ(r, -1) + 1, d === 3 ? 0x7a4a1e : 0xc89850);
    if (d < 3) v.set(1, neck - d, frontZ(r, 1) + 1, d === 2 ? 0x7a4a1e : 0xb88a44);
  }
  // a gold coin painted on the front of the belly
  const my = Math.min(neck - 3, 7);
  if (my >= 4) COIN_DISC.forEach((row, j) => [...row].forEach((ch, i) => {
    if (ch !== '#') return;
    const x = i - 3 + 2, y = my - j + 1, r = radii[y];
    if (y < 1 || !r || Math.abs(x) > r) return;
    const ed = COIN_DISC[j][i - 1] !== '#' || COIN_DISC[j][i + 1] !== '#' || COIN_DISC[j - 1]?.[i] !== '#' || COIN_DISC[j + 1]?.[i] !== '#';
    const c = ed ? 0x6a4210 : (i === 3 && j >= 2 && j <= 4) ? 0xc88a18 : (i <= 2 && j <= 2) ? 0xfff3a0 : (i + j >= 7 ? 0xe0a020 : 0xffd23f);
    v.set(x, y, frontZ(r, x), c);
  }));
  // a coin peeking out of the gathered top
  if (k < 1) { v.set(0, n, 0, 0xffd23f); v.set(1, n, 0, 0xe0a020); v.set(0, n, 1, 0xfff0a0); }
  return { v, h: n, r0: radii[0] };
}

/** [v38 v38desk] r2: the takings sack once it is emptied: the cloth lies folded flat on its side (a hand-cut, slightly
 *  crumpled footprint, two fold creases), its gathered neck still tied with the rope, the drawstring ends trailing, the
 *  sewn patch on top. 3 flat tones. Origin = the bottom centre, like the full sack. */
const SACK_E = [ // [v38 v38desk] r2 redrawn: the top view, front at the bottom (z+): # cloth, n neck gather, r rope,
  // t rope tail, p patch (its rim is stitched in code), f fold crease (lit on its left). No coin and no two dark dots: the
  // old coin and stitch pair read as a face.
  '...#######.####........',
  '.###############.......',
  '################f##....',
  '#ppppppp#######f###nn..',
  '#ppppppp######f####nrrt',
  '#ppppppp#####f#####nrrt',
  '#ppppppp####f######nrr.t',
  '##ppppp####f#######nnr.t',
  '##########f########nn..t',
  '.#########f#######nn..t.',
  '.##########f######n....',
  '..##########f####......',
  '...####.#########......',
  '.....##...######.......',
];
function emptySackModel() {
  const v = new VoxelModel(), W = SACK_E[0].length, D = SACK_E.length;
  const at = (x, z) => SACK_E[z]?.[x] && SACK_E[z][x] !== '.' ? SACK_E[z][x] : null;
  const isP = (x, z) => at(x, z) === 'p';
  let st = 0;
  for (let z = 0; z < D; z++) for (let x = 0; x < W; x++) {
    const ch = at(x, z); if (!ch) continue;
    const X = x - 9, Z = z - 7;
    const edgeW = !at(x - 1, z), edgeE = !at(x + 1, z), edgeS = !at(x, z + 1), edgeN = !at(x, z - 1);
    const inner = !edgeW && !edgeE && !edgeS && !edgeN && at(x - 1, z - 1) && at(x + 1, z + 1);
    const tall = ch === 't' ? 1 : ch === 'n' || ch === 'r' ? 3 : ch === 'f' ? 1 : inner && z >= 2 && z <= 11 ? 2 : 1; // the crease dips
    for (let y = 0; y < tall; y++) {
      let c;
      if (ch === 'r') c = (x + y + z) % 2 ? '#f0c060' : '#a8702a';
      else if (ch === 't') c = (x + z) % 2 ? '#e8b850' : '#b88838';
      else if (ch === 'n') c = y === tall - 1 ? ((x + z) % 2 ? SACK[2] : SACK[1]) : SACK[1];
      else if (y < tall - 1) c = edgeS ? SACK[1] : SACK[0];
      else if (ch === 'f') c = SACK[1];
      else if (ch === 'p') { // a lighter patch sewn on with a running stitch round its rim
        const rim = !isP(x - 1, z) || !isP(x + 1, z) || !isP(x, z - 1) || !isP(x, z + 1);
        c = rim ? ((st++ & 1) ? '#5a3818' : '#e8c890') : (x + z) % 5 === 0 ? '#c8a070' : '#d8b07a';
      } else if (at(x + 1, z) === 'f' || at(x + 1, z + 1) === 'f') c = SACK[3]; // the crease's lit lip
      else c = edgeN || edgeW ? SACK[3] : edgeE || edgeS ? SACK[1] : SACK[2];
      v.set(X, y, Z, H(c));
    }
  }
  return { v, h: 2, r0: 8 };
}

/** the bill spike: a lathed brass base and a one-voxel steel needle */
export const SPIKE_H = 18;
export function spikeModel() {
  const v = new VoxelModel();
  // [v38 v38desk] r2: a dark turned-walnut foot with one brass collar (all brass, it read as a gold heap under the slips)
  lathe(v, [5, 5, 4, 2, 2], (x, y, z, r, edge, i) => i <= 2 ? WALNUT[clamp(rampAt(5, x, z, r, 23 + i, i === 2) - (i === 0 ? 1 : 0), 0, 4)] : BRASS[clamp(rampAt(5, x, z, r, 23 + i, i === 4) + 1, 1, 4)]);
  for (let y = 5; y < SPIKE_H; y++) v.set(0, y, 0, y >= SPIKE_H - 2 ? 0xe4e8f0 : y % 4 === 0 ? 0x80869a : 0x9aa0b0);
  return v;
}

/** the walnut counting tray: planked floor, a 2-voxel rim, brass corner plates, a carved finger notch at the front */
export const TRAY = { x0: -22, x1: 21, z0: -15, z1: 14 };
export function trayModel() {
  const v = new VoxelModel(), T = TRAY;
  for (let x = T.x0; x <= T.x1; x++) for (let z = T.z0; z <= T.z1; z++) {
    const plank = Math.floor((z - T.z0) / 6), seam = (z - T.z0) % 6 === 0;
    const gr = hsh(x >> 2, plank, 81), fleck = hsh(x, z, 82);
    let c = seam ? WALNUT[0] : gr < 0.3 ? WALNUT[1] : WALNUT[2];
    if (!seam && fleck < 0.06) c = WALNUT[3];
    const rim = x === T.x0 || x === T.x1 || z === T.z0 || z === T.z1;
    // [v38 v38desk] r3: a felt-lined tray: green baize inside a walnut rim (held up, the plank floor read as a crate wall).
    // The felt is a shadow band along the back and left rims, a lit nap toward the front, and a hand-placed sparse fleck.
    if (!rim) {
      const inX = Math.min(x - T.x0, T.x1 - x), back = z - T.z0;
      c = back <= 1 || x - T.x0 <= 1 ? BAIZE[0] : back === 2 || inX === 2 ? BAIZE[1] : fleck < 0.05 ? BAIZE[3] : fleck > 0.93 ? BAIZE[1] : BAIZE[2];
    }
    v.set(x, 0, z, H(c));
    if (!rim) continue;
    const notch = z === T.z1 && x >= -3 && x <= 2;
    // [v38 v38desk] r2: the front rim is half height (one voxel, a lit lip), so held up you see into the tray
    if (z === T.z1) { v.set(x, 1, z, H(notch ? WALNUT[1] : (x & 3) === 0 ? WALNUT[3] : WALNUT[4])); continue; }
    v.set(x, 1, z, H(WALNUT[1]));
    if (!notch) v.set(x, 2, z, H(x === T.x0 || z === T.z0 ? WALNUT[4] : WALNUT[3]));
  }
  // brass corner plates (3 x 3 on the rim corners) with a rivet
  for (const [cx, cz, fx, fz] of [[T.x0, T.z0, 1, 1], [T.x1, T.z0, -1, 1], [T.x0, T.z1, 1, -1], [T.x1, T.z1, -1, -1]]) {
    const py = cz === T.z1 ? 2 : 3; // [v38 v38desk] r2: on the low front lip the plates sit lower
    for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) {
      if (i > 0 && j > 0) continue; // an L along both rims
      if (cz === T.z1 && j > 0) continue;
      v.set(cx + i * fx, py, cz + j * fz, H(i + j === 0 ? BRASS[4] : BRASS[2]));
    }
    v.set(cx, py, cz, H(BRASS[3]));
  }
  return v;
}

/** [v37 desk fixer] the grade stamp, half again as big: a red rubber foot, a turned walnut block, a brass collar
 *  with a glint, a turned neck and a fat knob to grab (all lathed from hand-typed radius rows) */
export function stampModel() {
  // [v37desk fix2] a desk stamp read side-on: a rectangular red rubber die, a walnut mount with chamfered top edges and a
  // cream index label on its front, a brass ferrule, a turned neck with a bead and a polished walnut knob
  const v = new VoxelModel();
  const box = (x0, x1, y, z0, z1, col) => { for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++) { const c = col(x, z, x === x0 || x === x1 || z === z0 || z === z1); if (c != null) v.set(x, y, z, H(c)); } };
  for (let y = 0; y < 2; y++) box(-6, 6, y, -4, 4, (x, z, ed) => {
    if (y === 0) return ed ? '#4a0e0e' : '#7a1616';
    return !ed ? '#c83030' : z === 4 ? '#e84a3a' : x === -6 ? '#d83c34' : '#901e1c';
  });
  for (let y = 2; y < 5; y++) box(-7, 7, y, -5, 5, (x, z, ed) => {
    const corner = (x === -7 || x === 7) && (z === -5 || z === 5);
    if (y === 4 && corner) return null; // the chamfered corners
    if (y === 4) {
      if (ed) return z === 5 || x === -7 ? WALNUT[4] : WALNUT[2];
      return (z * 3 + (x >> 2)) % 7 === 0 ? WALNUT[2] : WALNUT[3]; // the grain on top
    }
    if (z === 5) { // the front: the index label
      if (x >= -4 && x <= 4 && y === 3) return x % 2 === 0 ? '#c83030' : '#f0e6c8';
      if (x >= -4 && x <= 4 && y === 2) return '#f0e6c8';
      return x === -7 ? WALNUT[4] : WALNUT[3];
    }
    if (x === -7) return WALNUT[3];
    return y === 2 ? WALNUT[1] : WALNUT[2];
  });
  lathe(v, [2], (x, y, z, r, edge) => (x === -1 && z === 1 ? BRASS[4] : edge ? BRASS[clamp(rampAt(5, x, z, r, 31, false) + 1, 1, 4)] : BRASS[3]), { y0: 5 });
  // [v39 desk] a dark rosewood neck and knob (the pale beech rings read as a striped beehive): flat tones lit upper left,
  // ONE polished highlight band on the knob's shoulder, a brass collar between them
  const RW = ['#1a0c10', '#36181a', '#542a26', '#7a4434', '#c8946a'];
  lathe(v, [1, 2, 1, 1], (x, y, z, r, edge, i) => (i === 1 ? BRASS[x < 0 || z > 0 ? 4 : 2] : RW[x < 0 || z > 0 ? 2 : 1]), { y0: 6 });
  lathe(v, [2, 3, 4, 4, 3, 2], (x, y, z, r, edge, i) => {
    const t = -x / Math.max(1, r) * 0.6 + z / Math.max(1, r) * 0.3;
    if (i === 3 && t > 0.1) return RW[4]; // the one highlight band
    if (i === 4 && x === -1 && z === 1) return '#f0d0a8'; // its glint
    return edge && x > 0 && z < 0 ? RW[0] : RW[t > 0.35 ? 3 : t > -0.3 ? 2 : 1];
  }, { y0: 10 });
  return v;
}
/** the ink pad: a tin with an open lid (separate, hinged at the back) */
export function inkPadModels() {
  const tin = new VoxelModel(), lid = new VoxelModel();
  // [v39 desk] a dented tin (one rim voxel knocked dark), red-black inked felt with a wet sheen speck, the lid's inside
  // a darker tin with a rolled rim and a hinge row; the printed crest label rides on the lid (paintInkLabel)
  const T0 = 0x3a3e4a, T1 = 0x6a7084, T2 = 0xb0b6c8, F0 = 0x2a0a12, F1 = 0x4a121c, F2 = 0x6a1a24, WET = 0xf08a90;
  for (let x = -6; x <= 5; x++) for (let z = -4; z <= 3; z++) {
    const ed = x === -6 || x === 5 || z === -4 || z === 3;
    tin.set(x, 0, z, T0);
    const dent = (x === 2 && z === 3) || (x === 3 && z === 3);
    const felt = (x * 7 + z * 13) % 5 === 0 ? F0 : x < -2 && z > 0 ? F2 : F1;
    tin.set(x, 1, z, ed ? (dent ? T0 : x === -6 || z === 3 ? T2 : T1) : (x === -3 && z === 0) ? WET : (x === -2 && z === 0) || (x === -3 && z === 1) ? F2 : felt);
  }
  for (let x = -6; x <= 5; x++) for (let y = 0; y <= 7; y++) lid.set(x, y, 0, y === 0 ? (x % 3 === 0 ? T2 : T0) : x === -6 || y === 7 ? T2 : x === 5 ? T0 : T1);
  return { tin, lid };
}
/** the lamp's pull chain: 8 brass beads and a little tassel (built at half a desk voxel) */
export function chainModel() {
  // [v37desk fix2] a bead chain you can see: 3-voxel brass beads (lit left, shadow right) on dark 1-voxel links, then a
  // separate brass pear on its own hinge so it lags behind the swing. Built at half a prop voxel.
  const v = new VoxelModel(), pull = new VoxelModel();
  let y = 0;
  v.set(0, y--, 0, 0x6a4a14);
  for (let i = 0; i < 10; i++) {
    for (let x = -1; x <= 1; x++) for (let z = -1; z <= 1; z++) {
      if (x && z) continue;
      v.set(x, y, z, x < 0 || z > 0 ? 0xfff0a0 : x > 0 || z < 0 ? 0x8a6420 : 0xe8b84a);
    }
    y--;
    v.set(0, y--, 0, 0x4a3010);
  }
  const len = -y;
  // the pear: a ring cap, a fat brass drop with a lit flank and a dark seam, a point
  let py = 0;
  pull.set(0, py--, 0, 0x4a3010);
  [1, 2, 3, 4, 4, 3, 2, 1].forEach((r, i) => {
    for (const [x, z, edge] of discCells(r)) {
      if (!edge && i > 0 && i < 7) continue;
      const k = (-0.6 * x + 0.8 * z) / Math.max(1, r);
      let c = k > 0.55 ? 0xfff0a0 : k > 0 ? 0xe8b84a : k > -0.5 ? 0xc8962a : 0x8a6420;
      if (i === 0) c = 0x8a6420;
      if (i === 2 && edge) c = k > 0 ? 0xc8962a : 0x6a4a14; // the cap's seam
      pull.set(x, py, z, c);
    }
    py--;
  });
  pull.set(0, py, 0, 0x6a4a14);
  return { v, pull, len, plen: -py + 1 };
}

// ------------------------------------------------------------------ painted things
/** a thumbnail at the desk's density: the darkest pixel of a block where there is ink, else the paper */
export function thumbCanvas(src, w, h) {
  const sw = src.width, sh = src.height;
  const s = src.getContext('2d').getImageData(0, 0, sw, sh).data;
  const [c, g] = cv(Math.max(1, w), Math.max(1, h));
  const id = g.createImageData(c.width, c.height), d = id.data;
  const lum = (k) => s[k] * 0.3 + s[k + 1] * 0.59 + s[k + 2] * 0.11;
  for (let y = 0; y < c.height; y++) for (let x = 0; x < c.width; x++) {
    const x0 = Math.floor((x * sw) / c.width), x1 = Math.max(x0 + 1, Math.floor(((x + 1) * sw) / c.width));
    const y0 = Math.floor((y * sh) / c.height), y1 = Math.max(y0 + 1, Math.floor(((y + 1) * sh) / c.height));
    const ck = ((((y0 + y1) >> 1) * sw) + ((x0 + x1) >> 1)) * 4;
    let best = ck, bl = lum(ck);
    for (let j = y0; j < y1; j++) for (let i = x0; i < x1; i++) { const k = (j * sw + i) * 4; const l = lum(k); if (l < bl && s[k + 3] > 0) { bl = l; best = k; } }
    const k = bl < lum(ck) - 50 ? best : ck, o = (y * c.width + x) * 4;
    d[o] = s[k]; d[o + 1] = s[k + 1]; d[o + 2] = s[k + 2]; d[o + 3] = s[k + 3];
  }
  g.putImageData(id, 0, 0);
  return c;
}

const BLOT_A = ['...##....', '..####.#.', '.######..', '#######..', '.#####.#.', '..###....', '...#.....'];
const BLOT_B = ['.##..', '####.', '.###.', '..#..', '....#'];
/** the green leather desk blotter, painted at the desk's density (k = pixels per art pixel step) */
export function paintBlotter(w, h, k) {
  const [c, g] = cv(w, h);
  const id = g.createImageData(w, h), d = id.data;
  const F = [0x1e3626, 0x2a4a33, 0x40633a, 0x587a44].map((x) => [(x >> 16) & 255, (x >> 8) & 255, x & 255]); // [v39 desk] the lit steps warmed toward amber (the lamp pool read olive)
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const r = hsh(x, y, 91);
    let col = r < 0.13 ? F[2] : r > 0.94 ? F[0] : r > 0.925 ? F[3] : F[1];
    if (Math.min(x, y, w - 1 - x, h - 1 - y) === 0) col = [0x16, 0x28, 0x1c];
    const i = (y * w + x) * 4; d[i] = col[0]; d[i + 1] = col[1]; d[i + 2] = col[2]; d[i + 3] = 255;
  }
  g.putImageData(id, 0, 0);
  // a coffee ring (a brown stain soaked into the felt, broken, a drip beside it)
  // [v38 v38desk] moved out from under the clipboard to the felt left of the ledger, where you can see it; coffee-brown
  // [v39 desk] two tones and k thick so it reads: a pale soaked band, a dark dried rim on the outside, a drip running off
  const cx = Math.round(w * 0.075), cy = Math.round(h * 0.78), rr = Math.round(8 * k), kk = Math.max(1, Math.round(k));
  for (let i = 0; i < 160; i++) {
    if (hsh(i, 7, 51) < 0.14) continue;
    const a = (i / 160) * Math.PI * 2, ca = Math.cos(a), sa = Math.sin(a);
    px(g, Math.round(cx + ca * rr), Math.round(cy + sa * rr * 0.7), '#6a5028', kk, kk);
    px(g, Math.round(cx + ca * (rr + kk)), Math.round(cy + sa * (rr + kk) * 0.7), sa > 0.2 ? '#2e2010' : '#4a3618', kk, kk);
  }
  for (let j = 0; j < 3; j++) px(g, cx + rr + kk * (1 + j), cy + kk * (1 + j), j === 2 ? '#2e2010' : '#4a3618', kk, kk);
  // [v39 desk] three ink blots at k px per art px (they were 1 texel per art px: specks), each with flicked splatter dots
  const blot = (B, x0, y0) => {
    B.forEach((row, j) => [...row].forEach((ch, i) => {
      if (ch !== '#') return;
      const edge = row[i - 1] !== '#' || row[i + 1] !== '#' || B[j - 1]?.[i] !== '#' || B[j + 1]?.[i] !== '#';
      px(g, x0 + i * kk, y0 + j * kk, edge ? '#23305a' : '#141c30', kk, kk);
    }));
    const bw = B[0].length * kk, bh = B.length * kk;
    for (const [dx, dy] of [[1.4, 0.2], [1.7, 0.6], [-0.4, 0.9], [0.6, -0.35]]) px(g, Math.round(x0 + dx * bw), Math.round(y0 + dy * bh), '#23305a', kk, kk);
    px(g, x0 + kk, y0 + kk, '#4a5a8a', kk, kk); // the wet glint
  };
  // [v38 v38desk] where they show: one dripped below the ink pad, one flicked off the stamp toward the clipboard; [v39 desk] + one left of the ledger
  blot(BLOT_A, Math.round(w * 0.545), Math.round(h * 0.74));
  blot(BLOT_B, Math.round(w * 0.65), Math.round(h * 0.27));
  blot(BLOT_B, Math.round(w * 0.16), Math.round(h * 0.42));
  // leather corner triangles with a gold stitch and a brass glint
  const C = Math.round(15 * k);
  const corner = (fx, fy) => {
    for (let j = 0; j < C; j++) for (let i = 0; i < C - j; i++) {
      const x = fx > 0 ? i : w - 1 - i, y = fy > 0 ? j : h - 1 - j;
      const diag = i + j === C - 1, out = i === 0 || j === 0;
      let col = diag ? '#6a9a62' : out ? '#16281c' : hsh(i, j, 93) < 0.1 ? '#376a44' : '#2f5a3a';
      if (i + j === C - 4 && (i % 2 === 0) && i > 0 && j > 0) col = '#c8962a';
      px(g, x, y, col);
    }
    px(g, fx > 0 ? 1 : w - 2, fy > 0 ? 1 : h - 2, '#fff0a0');
  };
  corner(1, 1); corner(-1, 1); corner(1, -1); corner(-1, -1);
  return c;
}
/** the lamp's light on the desk: a stepped pool (alpha .22 / .12 / dithered .12), normal blending */
export function paintPool(w, h) {
  const [c, g] = cv(w, h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const dx = (x + 0.5 - w / 2) / (w / 2), dy = (y + 0.5 - h / 2) / (h / 2), d = dx * dx + dy * dy;
    const a = d < 0.2 ? 0.28 : d < 0.55 ? 0.16 : d < 1 && (x + y) % 2 === 0 ? 0.16 : 0;
    if (a) { g.fillStyle = `rgba(255,168,72,${a})`; g.fillRect(x, y, 1, 1); } // [v38 v38desk] amber, not olive, over the green felt
  }
  return c;
}
// coffee steam: three hand-drawn 7 x 14 S-curl frames; % = the dithered fading top
const STEAM = [
  ['..%....', '...%...', '..%.%..', '.%.%...', '.+#+...', '..+#+..', '...+#+.', '...+#+.', '..+#+..', '.+#+...', '.+#+...', '..+#+..', '...+#..', '....+..'],
  ['...%...', '..%....', '..%.%..', '...%.%.', '...+#+.', '..+#+..', '.+#+...', '.+#+...', '..+#+..', '...+#+.', '...+#+.', '..+#+..', '..#+...', '..+....'],
  ['....%..', '...%...', '..%.%..', '.%.%...', '..+#+..', '.+#+...', '.+#+...', '..+#+..', '...+#+.', '...+#+.', '..+#+..', '.+#+...', '..#+...', '...+...'],
];
export function steamFrames() {
  return STEAM.map((F) => {
    const [c, g] = cv(7, 14);
    F.forEach((row, y) => [...row].forEach((ch, x) => { if (ch === '#' || ch === '%') px(g, x, y, '#f4ead8'); else if (ch === '+') px(g, x, y, '#cfc2a8'); }));
    return c;
  });
}
/** [v37 desk fixer] the stamp's shadow on the page: opaque shadowed-paper pixels (no alpha), a solid core and a
 *  checker-dithered rim; alphaTest keeps it hard */
export function shadowCanvas(w = 34, h = 20) {
  const [c, g] = cv(w, h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const dx = (x + 0.5 - w / 2) / (w / 2), dy = (y + 0.5 - h / 2) / (h / 2), d = dx * dx + dy * dy;
    if (d < 0.5) px(g, x, y, '#8e9070');
    else if (d < 1 && (x + y) % 2 === 0) px(g, x, y, '#a6a886');
  }
  return c;
}
/** text drawn at a whole-number zoom (hard pixels) */
export function bigTxt(g, s, x, y, o = {}) {
  const b = pxTextBuf(String(s), { font: o.font || 'bold', color: o.color || INK });
  const z = o.zoom || 2, cw = b.w * z;
  const dx = o.align === 'right' ? x - cw : o.align === 'center' ? x - (cw >> 1) : x;
  g.drawImage(b.toCanvas(), 0, 0, b.w, b.h, Math.round(dx), Math.round(y) - 2 * z, cw, b.h * z);
  return cw;
}
const GRADE_C = { 'A+': '#6af07a', A: '#6af07a', B: '#5ae0e8', C: '#ffe85a', D: '#ff9a4a', F: '#ff5a5a' };
/** the CRT at the size it shows on screen: S = { e, H, page, k, flash, tear, off, gflash, t } */
export function paintCRT37(g, W, Hh, S) {
  const e = S.e;
  // [v37desk fix2] the 77 x 45 layout grows with the tube (960 x 540: 1.5x): big type stays big, never a shrunk copy
  const L = Math.max(1, Math.min(W / 77, Hh / 45)), P = (v) => Math.round(v * L);
  const zs = Math.max(2, Math.round(2 * L)), zv = Math.max(1, Math.round(L));
  g.fillStyle = '#0a0c1a'; g.fillRect(0, 0, W, Hh);
  if (S.off != null) { // the tube collapsing: a white line, then a dot, then black
    const k = S.off;
    if (k < 0.55) { const lw = Math.max(2, Math.round(W * (1 - k / 0.55))); px(g, (W - lw) >> 1, (Hh >> 1) - 1, '#f4f4ff', lw, 2); }
    else if (k < 1) px(g, (W >> 1) - 1, (Hh >> 1) - 1, '#f4f4ff', 2, 2);
    return;
  }
  g.fillStyle = '#16228a'; g.fillRect(0, 0, W, Hh);
  const ox = Math.max(0, (W - P(77)) >> 1), oy = Math.max(0, (Hh - P(45)) >> 1);
  if (!e) { bigTxt(g, 'NO BOOKS', W >> 1, (Hh >> 1) - 4, { color: '#f4f4ff', align: 'center', zoom: zv }); return; }
  const fl = S.flash && Math.floor(S.t * 8) % 2 === 0;
  if (S.page === 0) {
    const net = Math.round((e.net || 0) * S.k), s = sgn(net);
    bigTxt(g, 'NET', ox + P(4), oy + P(5), { color: fl ? '#ffe85a' : '#a8b0ff', zoom: zs });
    const col = fl ? '#ffffff' : net >= 0 ? '#6af07a' : '#ff6a6a';
    if (tw(s, 'alagard') * zv <= P(44)) bigTxt(g, s, ox + P(4), oy + P(22), { font: 'alagard', color: col, zoom: zv });
    else bigTxt(g, s, ox + P(4), oy + P(24), { font: 'bold', color: col, zoom: zv });
    if (Math.floor(S.t * 2) % 2) px(g, ox + P(5), oy + P(38), '#f4f4ff', P(5), P(2));
    // the grade box
    let gc = GRADE_C[e.grade] || '#f4f4ff';
    if (S.gflash > 0) gc = ['#ffffff', gc, '#ffe85a'][Math.floor(S.gflash * 10) % 3];
    const bx = ox + P(49), by = oy + P(7), bw = P(26), bh = P(32), t2 = P(2);
    px(g, bx, by, gc, bw, bh); px(g, bx + t2, by + t2, '#16228a', bw - 2 * t2, bh - 2 * t2);
    if (S.graded !== false) {
      const Lt = String(e.grade || '?');
      if (Lt.length === 1) bigTxt(g, Lt, bx + bw / 2, by + P(9), { font: 'alagard', color: gc, align: 'center', zoom: zs });
      else bigTxt(g, Lt, bx + bw / 2, by + P(12), { font: 'alagard', color: gc, align: 'center', zoom: zv });
    } else for (let i = 0; i < P(14); i += P(3)) px(g, bx + P(6) + i, by + P(24), '#5a66c8', P(2), zv); // waiting for the stamp
  } else {
    // [v38 v38desk] r2: the trend page. Under three booked days a designed empty state (a fox doodle, the days so far as
    // dots, NOT ENOUGH DAYS blinking); after that, chunky NET columns per day (green up, red down) with their values
    const days = (S.H || []).filter((x) => x && (x.inTotal || x.outTotal || x.net || x.coins)).slice(-7);
    const zl = Math.max(1, Math.round(L + 0.2));
    if (days.length < 3) {
      const FOXD = ['#.......#', '##.....##', '#########', '#.#####.#', '##o###o##', '.#######.', '..##w##..', '...###...'];
      FOXD.forEach((r, j) => [...r].forEach((ch, i) => { if (ch !== '.') px(g, ox + P(6) + i * zs, oy + P(6) + j * zs, ch === 'o' ? '#16228a' : ch === 'w' ? '#f4f4ff' : '#ffb04a', zs, zs); }));
      if (Math.floor(S.t * 1.5) % 4 !== 3) ['NEED', 'MORE', 'DAYS'].forEach((wd, i) => bigTxt(g, wd, ox + P(34), oy + P(4) + i * P(11), { color: i === 2 ? '#ffe85a' : '#f4f4ff', zoom: zl }));
      for (let i = 0; i < 3; i++) { const on = i < days.length, x = ox + P(6) + i * P(8), y = oy + P(25); px(g, x, y, on ? '#6af07a' : '#5a66c8', P(5), P(5)); if (!on) px(g, x + zv, y + zv, '#16228a', P(5) - 2 * zv, P(5) - 2 * zv); }
      bigTxt(g, `DAY ${days.length} OF 3`, ox + P(6), oy + P(36), { color: '#a8b0ff', zoom: zv });
    } else {
      bigTxt(g, 'NET / DAY', ox + P(4), oy + P(2), { color: '#a8b0ff', zoom: zv });
      const vals = days.map((x) => x.net || 0), mx = Math.max(1, ...vals.map(Math.abs));
      const n = vals.length, cw = Math.floor(P(68) / n), base = oy + P(27), hh = P(12);
      px(g, ox + P(3), base, '#5a66c8', P(71), zv);
      const upto = n * (S.k ?? 1);
      vals.forEach((v, i) => {
        if (i >= Math.ceil(upto)) return;
        const f = clamp(upto - i, 0, 1), h = Math.max(zv, Math.round((Math.abs(v) / mx) * hh * f)), x = ox + P(4) + i * cw, bw = Math.max(2 * zv, cw - P(3));
        const col = v >= 0 ? '#6af07a' : '#ff6a6a', top = v >= 0 ? base - h : base + zv;
        px(g, x, top, col, bw, h); px(g, x, top, v >= 0 ? '#c8ffd0' : '#ffc0c0', bw, zv); px(g, x + bw - zv, top, v >= 0 ? '#3a9a4a' : '#a83a3a', zv, h);
        if (f >= 1 && i === n - 1) { const t = sgn(v); bigTxt(g, t, Math.min(ox + P(74), x + bw), oy + P(33), { color: col, zoom: zv, align: 'right' }); }
      });
      bigTxt(g, `D${days[0].d ?? 1}`, ox + P(4), oy + P(33), { color: '#5a66c8', zoom: zv });
    }
  }
  if (S.word) { // [v38 v38desk] r2: a word typed on the keyboard, printed along the tube's foot
    const yy = oy + P(36), n = Math.min(S.word.s.length, Math.floor(S.word.age * 24) + 1);
    px(g, ox, yy - P(2), '#0e1660', W - 2 * ox, P(10));
    const w0 = bigTxt(g, '>' + S.word.s.slice(0, n), ox + P(4), yy, { color: '#f4f4ff', zoom: zv });
    if (Math.floor(S.t * 4) % 2) px(g, ox + P(4) + w0 + zv, yy - zv, '#f4f4ff', P(3), P(6));
  }
  // scanlines: every other row dimmed by one hard step (no alpha ramp)
  const id = g.getImageData(0, 0, W, Hh), d = id.data;
  for (let y = 1; y < Hh; y += 2) for (let x = 0; x < W; x++) { const o = (y * W + x) * 4; d[o] = d[o] * 0.8; d[o + 1] = d[o + 1] * 0.8; d[o + 2] = d[o + 2] * 0.84; }
  g.putImageData(id, 0, 0);
  if (S.tear > 0) { const y = Math.floor(hsh(Math.floor(S.t * 30), 1) * (Hh - 6)); const im = g.getImageData(0, y, W, 6); g.putImageData(im, Math.round((hsh(y, 2) - 0.5) * 12 * S.tear), y); }
}
/** the yellow sticky on the bezel */
export function paintSticky() {
  const w = 42, h = 19;
  const [c, g] = cv(w, h);
  paperBG(g, w, h, { base: 0xffe66a, dark: 0xf0d24a, light: 0xfff29a, edge: 0xe0c040, seed: 95 });
  for (let x = 0; x < w; x++) px(g, x, 0, '#f0d24a', 1, 2); // the glued strip
  txt(g, 'BUY LOW.', 3, 4, { font: 'tiny', color: INK });
  txt(g, 'SELL FISH.', 3, 11, { font: 'tiny', color: RED });
  return c;
}
/** the brass maker's plate under the screen */
export function paintPlate() {
  const w = 83, h = 11;
  const [c, g] = cv(w, h);
  px(g, 0, 0, '#5a3a10', w, h); px(g, 1, 1, '#c8962a', w - 2, h - 2); px(g, 1, 1, '#e8b84a', w - 2, 1); px(g, 1, h - 2, '#8a6420', w - 2, 1);
  px(g, 2, 2, '#fff0a0'); px(g, w - 3, h - 3, '#5a3a10');
  txt(g, 'REYNARD 386SX', w >> 1, 3, { font: 'bold', color: '#3a2208', align: 'center' });
  return c;
}
/** the jar's paper band */
// [v38 v38desk] icon only, no lettering (the hanging tag already says what the jar is): red rules, a gold coin seal at 2x
// with a red wax rim, coin stacks either side
export function paintBand(w, h) {
  const [c, g] = cv(w, h);
  paperBG(g, w, h, { base: 0xefe2c0, dark: 0xe0d0a8, light: 0xf8f0da, edge: 0xc8b48a, seed: 97 });
  px(g, 0, 1, '#b0302a', w, 1); px(g, 0, h - 2, '#b0302a', w, 1); px(g, 0, 2, '#e8a89a', w, 1);
  const cx = (w >> 1) - 7, cy = (h - 14) >> 1;
  px(g, cx - 1, cy + 1, '#8a1a14', 16, 12); px(g, cx + 1, cy - 1, '#8a1a14', 12, 16); // the wax under the seal
  COIN_TAG.forEach((r, j) => [...r].forEach((ch, i) => { if (ch !== '.') px(g, cx + i * 2, cy + j * 2, ch === '#' ? '#8a5a10' : ch === 'h' ? '#fff3a0' : '#e8b830', 2, 2); }));
  for (const sx of [cx - 15, cx + 22]) for (let k = 0; k < 4; k++) { const y = cy + 11 - k * 3; px(g, sx, y, '#8a5a10', 8, 1); px(g, sx, y + 1, '#e8b830', 8, 1); px(g, sx, y + 1, '#fff3a0', 2, 1); }
  return c;
}
/** [v37desk fix2] the jar's paper band at rest, painted at the desk's density: red rules, a gold coin seal, two coin stacks */
export function paintBandRest37(w, h) {
  const [c, g] = cv(w, h);
  paperBG(g, w, h, { base: 0xefe2c0, dark: 0xe0d0a8, light: 0xf8f0da, edge: 0xc8b48a, seed: 98 });
  px(g, 0, 1, '#b0302a', w, 1); px(g, 0, h - 2, '#b0302a', w, 1);
  const cx = (w >> 1) - 3, cy = (h - 7) >> 1;
  COIN_TAG.forEach((r, j) => [...r].forEach((ch, i) => { if (ch !== '.') px(g, cx + i, cy + j, ch === '#' ? '#8a5a10' : ch === 'h' ? '#fff3a0' : '#e8b830'); }));
  for (const sx of [cx - 9, cx + 11]) for (let k = 0; k < 3; k++) { px(g, sx, cy + 5 - k * 2, '#8a5a10', 5, 1); px(g, sx, cy + 6 - k * 2, '#e8b830', 5, 1); px(g, sx, cy + 6 - k * 2, '#fff3a0'); }
  return c;
}
export const TAG_W = 88, TAG_H = 44;
/** [v37 desk fixer] the jar's luggage tag, sized to what it says (never truncated):
 *  { row, out, val } -> icon + the full label in script + the amount in alagard; { net, coins } -> NET; {} -> a coin */
function tagShape(g, w, h, cut) {
  paperBG(g, w, h, { base: 0xe8d4a4, dark: 0xd8c08c, light: 0xf4e4bc, edge: 0xb89a62, seed: 21 + w });
  for (let i = 0; i < cut; i++) for (let j = 0; j < cut - i; j++) { g.clearRect(i, j, 1, 1); g.clearRect(i, h - 1 - j, 1, 1); }
  const hy = (h >> 1) - 2;
  px(g, 3, hy - 1, '#8a6a3a', 5, 6); px(g, 4, hy, '#3a2a18', 3, 4); px(g, 4, hy, '#c8962a', 1, 1); // the eyelet
  px(g, 0, hy + 1, '#8a6438', 4, 1); // the string, off to the jar
}
export function paintTag37(o = {}) {
  if (o.row) {
    const s = `${o.out ? '-' : '+'}${fmt(o.val ?? o.row.v)}`, lab = o.row.label || '';
    const iw = o.row.icon ? 17 : 0;
    const w1 = 13 + iw + tw(lab, 'script') + 6, w2 = 13 + tw(s, 'alagard') + 6;
    const W = Math.max(64, w1, w2), Hh = 42;
    const [c, g] = cv(W, Hh);
    tagShape(g, W, Hh, 6);
    const w0 = icon(g, o.row.icon, 12, 3);
    txt(g, lab, 13 + (w0 ? w0 + 2 : 0), 6, { color: INK });
    txt(g, s, W - 5, 23, { font: 'alagard', color: o.out ? RED : GREEN, align: 'right' });
    return c;
  }
  if (o.net != null) {
    const s = sgn(o.net), cs = `${fmt(o.coins)} in the jar`;
    const W = Math.max(70, 13 + tw(cs, 'script') + 6, 13 + 22 + tw(s, 'alagard') + 6), Hh = 42;
    const [c, g] = cv(W, Hh);
    tagShape(g, W, Hh, 6);
    txt(g, 'NET', 13, 25, { font: 'bold', color: INK });
    txt(g, s, W - 5, 21, { font: 'alagard', color: o.net >= 0 ? GREEN : RED, align: 'right' });
    if (o.coins != null) txt(g, cs, 13, 5, { color: PENCIL });
    return c;
  }
  const [c, g] = cv(44, 30);
  tagShape(g, 44, 30, 5);
  COIN_TAG.forEach((r, j) => [...r].forEach((ch, i) => { if (ch !== '.') px(g, 17 + i, 8 + j, ch === '#' ? '#b07a18' : ch === 'h' ? '#fff3a0' : '#e8b830'); }));
  return c;
}
const COIN_TAG = ['..###..', '.#hoo#.', '#ho#oo#', '#oo#oo#', '#oo#oo#', '.#oo##.', '..###..'];
/** the tag at rest, painted at the desk's density (1 texel = 1 low px): a coin, and the NET once it is counted */
export function paintTagRest37(net) {
  // [v37desk fix2] before the count it says what the jar is ("Takings", script); after, the NET
  const s = net == null ? 'Takings' : sgn(net), f = net == null ? 'script' : 'alagard';
  const W = 12 + 9 + tw(s, f) + 4, Hh = 20;
  const [c, g] = cv(W, Hh);
  tagShape(g, W, Hh, 4);
  COIN_TAG.forEach((r, j) => [...r].forEach((ch, i) => { if (ch !== '.') px(g, 10 + i, 6 + j, ch === '#' ? '#8a5a10' : ch === 'h' ? '#fff3a0' : '#e8b830'); }));
  txt(g, s, W - 3, net == null ? 2 : 3, { font: f, color: net == null ? '#6a3a1a' : net >= 0 ? GREEN : RED, align: 'right' });
  return c;
}
/** a bill for the spike: a till receipt, as wide as its name in script and as long as the amount is big
 *  [v37desk fix2] no BILL header: the icon, the name in script (16 px at 1280 when read) and the amount in alagard;
 *  the PAID stamp lands tilted, above and left of the amount, never over it */
export function billLen(v, unit) { return clamp(84 + Math.round(Math.sqrt(Math.max(0, v) / Math.max(1, unit)) * 4), 84, 100); }
export const BILL_W = 64;
export function billW(row) { return clamp(Math.max(tw(row.label || '', 'script') + 12, tw(`-${fmt(row.v)}`, 'alagard') + 10), BILL_W, 100); }
export function paintBill(row, len, seed, w = billW(row)) {
  const h = len;
  const [c, g] = cv(w, h);
  paperBG(g, w, h, { base: 0xf6f0dc, dark: 0xe6dcc0, light: 0xfdf9ec, edge: 0xd8ccac, seed: 40 + seed });
  for (let x = 0; x < w; x++) { const t = (x + seed) % 6; for (let y = 0; y < (t < 3 ? t : 6 - t); y++) g.clearRect(x, y, 1, 1); } // the torn top
  px(g, (w >> 1) - 1, 6, '#4a4030', 2, 2); // the spike hole
  icon(g, row.icon, 4, 10);
  for (let x = 4; x < w - 4; x += 2) px(g, x, 21, '#c8bca0'); // a dotted rule under the till's header
  txt(g, row.label || '', w >> 1, 25, { color: INK, align: 'center', maxW: w - 6 });
  const s = `-${fmt(row.v)}`;
  txt(g, s, w - 4, h - 26, { font: 'alagard', color: RED, align: 'right' });
  for (let x = 4; x < w - 4; x += 2) px(g, x, h - 10, '#c8bca0');
  for (let x = 2; x < w - 2; x += 3) px(g, x, h - 5, '#b8ac90', 2, 1); // the tear line
  return c;
}
/** [v38 v38desk] r2: the same bill as it sits skewered in the stack: a plain till slip (torn top, the spike hole, pencil
 *  scribble lines, a red total bar), so the stack reads as paper, never as tiny broken words */
export function paintBillStack(row, len, seed, w = billW(row)) {
  const h = len;
  const [c, g] = cv(w, h);
  paperBG(g, w, h, { base: 0xf6f0dc, dark: 0xe6dcc0, light: 0xfdf9ec, edge: 0xc8b890, seed: 40 + seed });
  for (let x = 0; x < w; x++) { const t = (x + seed) % 6; for (let y = 0; y < (t < 3 ? t : 6 - t); y++) g.clearRect(x, y, 1, 1); }
  px(g, (w >> 1) - 1, 6, '#4a4030', 2, 2);
  for (let i = 0; i < 4; i++) { const y = 16 + i * 9, x1 = w - 8 - ((seed * 7 + i * 13) % 18); for (let x = 6; x < x1; x++) if ((x + i) % 7 !== 0) px(g, x, y + ((x >> 3) & 1), '#9a96a8', 1, 2); }
  px(g, w - 30, h - 24, RED, 24, 6); px(g, w - 30, h - 24, '#d84a40', 24, 1);
  for (let x = 2; x < w - 2; x += 3) px(g, x, h - 8, '#b8ac90', 2, 1);
  return c;
}
/** [v38 v38desk] r2: the torn-off stub a bill leaves on the spike: a ragged scrap with the hole and a red corner */
export function paintBillStub(seed) {
  const w = 22, h = 12;
  const [c, g] = cv(w, h);
  paperBG(g, w, h, { base: 0xf2ead2, dark: 0xe0d4b4, light: 0xfaf4e2, edge: 0xb8a880, seed: 70 + seed });
  for (let x = 0; x < w; x++) { const t = (x * 3 + seed * 5) % 5; for (let y = h - 1; y > h - 2 - (t < 3 ? t : 5 - t); y--) g.clearRect(x, y, 1, 1); } // the rip
  for (let x = 0; x < w; x++) { const t = (x + seed) % 6; for (let y = 0; y < (t < 3 ? t : 6 - t) >> 1; y++) g.clearRect(x, y, 1, 1); }
  px(g, (w >> 1) - 1, 4, '#4a4030', 2, 2);
  px(g, 2, 3, RED, 3, 2);
  // [v38 v38desk] r2: a hard ink rim so every torn slip on the spike reads as its own sheet in the stack, not a heap
  const id = g.getImageData(0, 0, w, h), d = id.data, a = (x, y) => x >= 0 && y >= 0 && x < w && y < h && d[(y * w + x) * 4 + 3] > 0;
  const rim = [];
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (a(x, y) && (!a(x - 1, y) || !a(x + 1, y) || !a(x, y - 1) || !a(x, y + 1))) rim.push([x, y, !a(x, y + 1)]);
  for (const [x, y, low] of rim) px(g, x, y, low ? '#6a5a40' : '#a8987a');
  for (let x = 3; x < w - 3; x += 3) px(g, x, 7, '#b8ac90', 2, 1); // a line of print
  return c;
}
/** where PAID lands on a bill (w x len): above the amount, to its left */
export function paidAt(w, len) { return { x: 3, y: len - 47 }; }
export function paintPaid(g, x, y, seed) {
  const w = 38, h = 18;
  const [c2, g2] = cv(w, h);
  g2.fillStyle = RED;
  for (let i = 0; i < w; i++) { g2.fillRect(i, 0, 1, 2); g2.fillRect(i, h - 2, 1, 2); }
  for (let j = 0; j < h; j++) { g2.fillRect(0, j, 2, 1); g2.fillRect(w - 2, j, 2, 1); }
  txt(g2, 'PAID', w >> 1, 4, { font: 'alagard', color: RED, align: 'center' });
  const id = g2.getImageData(0, 0, w, h), d = id.data;
  for (let i = 0; i < w * h; i++) if (d[i * 4 + 3] && hsh(i % w, (i / w) | 0, seed) < 0.14) d[i * 4 + 3] = 0;
  g2.putImageData(id, 0, 0);
  // [v37desk fix2] slapped on at a tilt: a pixel shear, one column step every 6 rows
  for (let j = 0; j < h; j++) g.drawImage(c2, 0, j, w, 1, Math.round(x) + Math.round((h - j) / 6), Math.round(y) + j, w, 1);
}
/** the grade imprint: a double ragged box, the letter at double size, GRADE under it, three splats */
export function paintGrade(g, cx, cy, letter, seed) {
  // [v37 desk fixer] the stamp at twice the old size: a 3x letter, GRADE under it, a double rule, ink splats
  const col = { 'A+': '#2f8a3a', A: '#2f8a3a', B: '#2a6a9a', C: '#a8862a', D: '#b8602a', F: '#b8282a' }[letter] || INK;
  const w = 60, h = 54;
  const [c2, g2] = cv(w, h);
  g2.fillStyle = col;
  for (let i = 0; i < w; i++) { g2.fillRect(i, 0, 1, 2); g2.fillRect(i, h - 2, 1, 2); if (i % 2) { g2.fillRect(i, 3, 1, 1); g2.fillRect(i, h - 5, 1, 1); } }
  for (let j = 0; j < h; j++) { g2.fillRect(0, j, 2, 1); g2.fillRect(w - 2, j, 2, 1); if (j % 2) { g2.fillRect(3, j, 1, 1); g2.fillRect(w - 4, j, 1, 1); } }
  const L = String(letter || '?');
  bigTxt(g2, L, w / 2 + 1, 8, { font: 'alagard', color: col, align: 'center', zoom: L.length > 1 ? 2 : 3 });
  txt(g2, 'GRADE', w / 2, 40, { font: 'bold', color: col, align: 'center' });
  const id = g2.getImageData(0, 0, w, h), d = id.data;
  for (let i = 0; i < w * h; i++) if (d[i * 4 + 3] && hsh(i % w, (i / w) | 0, seed) < 0.08) d[i * 4 + 3] = 0; // dry rubber
  g2.putImageData(id, 0, 0);
  const x = Math.round(cx - w / 2), y = Math.round(cy - h / 2);
  g.drawImage(c2, x, y);
  // splats: a few flung drops, bigger near the box, and one fat blot with a tail
  for (let k = 0; k < 14; k++) {
    const a = hsh(k, 3, seed) * Math.PI * 2, r = 0.55 + hsh(k, 4, seed) * 0.5;
    const sx = Math.round(x + w / 2 + Math.cos(a) * (w / 2 + 2) * r * 1.15), sy = Math.round(y + h / 2 + Math.sin(a) * (h / 2 + 2) * r * 1.15);
    if (sx > x + 3 && sx < x + w - 3 && sy > y + 3 && sy < y + h - 3) continue;
    const big = hsh(k, 5, seed) < 0.35;
    px(g, sx, sy, col);
    if (big) { px(g, sx + 1, sy, col); px(g, sx, sy + 1, col); px(g, sx + 1, sy + 1, col); }
  }
  const bx = x + w + 1, by = y + 8 + Math.round(hsh(1, 9, seed) * 20);
  px(g, bx, by, col, 3, 2); px(g, bx + 1, by - 1, col); px(g, bx + 3, by + 1, col); px(g, bx + 4, by + 1, col); px(g, bx + 6, by + 2, col);
}
/** the cover of the ledger at the desk's density */
export function paintCover37(W, Hh) {
  const [c, g] = cv(W, Hh);
  const id = g.createImageData(W, Hh), d = id.data;
  const L = [0x2f5a3a, 0x284e32, 0x37663f, 0x223f2a];
  for (let y = 0; y < Hh; y++) for (let x = 0; x < W; x++) {
    const r = hsh(x, y, 31), r2 = hsh(x, y, 32);
    let col = r < 0.16 ? L[1] : r > 0.88 ? L[2] : L[0];
    if (r2 < 0.03) col = L[3];
    const ed = Math.min(x, y, W - 1 - x, Hh - 1 - y);
    if (ed === 0) col = 0x1a3020; else if (ed === 1) col = L[1];
    if (ed === 3 && (x + y) % 3 !== 0) col = 0xc8a040;
    if (x === 2 && y > 2 && y < Hh - 3) col = 0x1e3a26;
    const i = (y * W + x) * 4;
    d[i] = (col >> 16) & 255; d[i + 1] = (col >> 8) & 255; d[i + 2] = col & 255; d[i + 3] = 255;
  }
  g.putImageData(id, 0, 0);
  const corner = (cx, cy, fx, fy) => {
    for (let j = 0; j < 6; j++) for (let i = 0; i < 6 - j; i++) px(g, cx + i * fx, cy + j * fy, i + j === 5 || i === 0 || j === 0 ? '#8a6420' : i + j < 3 ? '#ffe08a' : '#d8a83a');
  };
  corner(W - 1, 0, -1, 1); corner(W - 1, Hh - 1, -1, -1);
  const pw = Math.min(44, W - 14), ph = 14, x0 = ((W - pw) >> 1) + 2, y0 = Math.round(Hh * 0.3);
  px(g, x0 - 1, y0 - 1, '#8a6420', pw + 2, ph + 2); px(g, x0, y0, '#1f3b27', pw, ph);
  for (let i = 0; i < pw; i += 2) { px(g, x0 + i, y0 + 1, '#c8a040'); px(g, x0 + i + 1, y0 + ph - 2, '#c8a040'); }
  txt(g, 'LEDGER', x0 + (pw >> 1), y0 + 4, { font: 'bold', color: '#e8c050', align: 'center' });
  return c;
}
/** the page corner lifting (12 x 12): the folded-back flap shows the back of the page */
export function paintDogEar(mirror) {
  // [v37 desk fixer] 20 texels: the page beneath where the corner was, the folded flap lying on the page, its shadow
  const N = 20;
  const [c, g] = cv(N, N);
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const x = mirror ? N - 1 - i : i, s = i + j;
    if (s >= N + 1) px(g, x, j, s === N + 1 ? '#a89c74' : '#ddd0a6');
    else if (s >= 13) px(g, x, j, s === N ? '#8a8e6a' : s === 13 ? '#b8b890' : (i * 3 + j) % 7 === 0 ? '#efe8cc' : '#fbf6e2');
    else if (s === 12 && i % 2 === 0) px(g, x, j, '#c8bc94');
  }
  return c;
}
// quiet-day doodles in pencil (# dark, + light)
const DOODLES = {
  fish: ['....................####....', '..........#.#.#.#..#+++##...', '#........#.#.#.#.#.#++++##..', '##.......#.#.#.#.#.#+++#+#..', '#+#......#.#.#.#.#.#+++++#..', '.#+#######################+#', '#+#......#.#.#.#.#.#+++++#..', '##.......#.#.#.#.#.#++++#...', '#.........#.#.#.#..#+++#....', '....................####....'],
  coin: ['.##.......######.......##...', '#++#....##++++++##....#++#..', '#+++#..#++######++#..#+++#..', '.#+++#.#+#++++++#+#.#+++#...', '..#++##+#++####++#+##++#....', '...#+++#+#++##+++#+#+++#....', '....#++#+#+++#+++#+#++#.....', '.....##+#++###+++#+###......', '.......#++######++#.........', '........##++++++##..........', '..........######............'],
  fox: ['..#.......#.........#.......', '.#+#.....#+#.......#.#......', '.#++#...#++#........#.......', '.#+++###+++#....#.#.........', '#++++++++++#.....#..........', '#+##+++##+++#...#.#.........', '#++++++++++++#..............', '.#++++##+++++#####..........', '..#++####++++++++#..........', '...##########++++#..........', '.............#####..........'],
};
export function paintDoodle(g, kind, x0, y0) {
  const D = DOODLES[kind] || DOODLES.coin;
  D.forEach((row, j) => [...row.padEnd(28, '.').slice(0, 28)].forEach((ch, i) => { if (ch === '#') px(g, x0 + i, y0 + j, PENCIL); else if (ch === '+') px(g, x0 + i, y0 + j, '#8a8694'); }));
  return D.length;
}

// ------------------------------------------------------------------ [v37 desk fixer] the mail: the day's reviews as little letters
// Each review is its own letter with a bear postage stamp, stacked on the clipboard under the day's numbers.
// Click one: a good one gets pinned to the cork board, a bad one is balled up and binned, a so-so one goes to the back.
const BEAR_FACE = ['##....##', '#b####b#', '########', '#e#mm#e#', '##mnnm##', '.##mm##.', '..####..'];
const LETTER_PAPER = [[0xf6f0e0, 0xe8dfc8, 0xfdf9ee, 0xc8b88e], [0xeef2f8, 0xdce4ee, 0xf8fbff, 0xa8b4c8], [0xf8ece8, 0xeadad4, 0xfff6f2, 0xc8a89e]];
const STAMP_BG = ['#9ad0e8', '#f0b0c0', '#b8e0a0'];
function bearStamp(g, x, y, k) {
  for (let i = 0; i < 12; i++) for (let j = 0; j < 12; j++) {
    const edge = i === 0 || j === 0 || i === 11 || j === 11;
    if (edge && (i + j) % 2) continue; // perforations
    px(g, x + i, y + j, edge ? '#fdf9ee' : i === 1 || j === 1 || i === 10 || j === 10 ? '#fdf9ee' : STAMP_BG[k % 3]);
  }
  BEAR_FACE.forEach((r, j) => [...r].forEach((ch, i) => {
    if (ch === '.') return;
    px(g, x + 2 + i, y + 2 + j, ch === 'e' || ch === 'n' ? '#2a1a10' : ch === 'm' ? '#e8c89a' : ch === 'b' ? '#5a3418' : '#8a5a30');
  }));
  // the postmark: two wavy lines across the stamp's corner
  for (let i = -4; i < 6; i++) { px(g, x + i, y + 8 + ((i >> 1) & 1), '#6a6a80'); px(g, x + i, y + 10 + ((i >> 1) & 1), '#6a6a80'); }
}
/** the height a letter needs for its quote (wrapped, never cut) */
function letterLines(r, w) { return pxWrap(`"${r.t || '...'}"`, w - 10, 'script'); }
const nameRow = (r, w) => !!r.n && tw(r.n, 'script') > w - 46 - 16; // [v38 v38desk] r2: a long name gets its own row, never cut
export function letterH(r, w) { return 13 + (nameRow(r, w) ? 11 : 0) + letterLines(r, w).length * 11 + 2; }
/** one letter: { s, t, n }, its slot k, its width; drawn into g at x, y (or into its own canvas) */
export function paintMiniLetter(r, k, w, g = null, x = 0, y = 0) {
  const h = letterH(r, w);
  let c = null;
  if (!g) { [c, g] = cv(w, h); x = 0; y = 0; }
  const [b, d, l, e] = LETTER_PAPER[k % 3];
  const [pc, pg] = cv(w, h);
  paperBG(pg, w, h, { base: b, dark: d, light: l, edge: e, seed: 70 + k });
  // the airmail edge on the left: red and blue dashes
  for (let j = 0; j < h; j++) { const m = (j >> 2) % 2; pg.fillStyle = m ? '#c84040' : '#3a5aa8'; pg.fillRect(0, j, 2, 1); }
  g.drawImage(pc, x, y);
  starsM(g, x + 5, y + 3, r.s || 0); // [v38 v38desk] 7 x 6 stars: 14 x 12 screen px on the held sheet
  const nr = nameRow(r, w); // [v38 v38desk] r2
  if (r.n && !nr) txt(g, r.n, x + 46, y + 1, { color: PENCIL });
  if (nr) txt(g, r.n, x + 5, y + 12, { color: PENCIL, maxW: w - 22 });
  bearStamp(g, x + w - 14, y + 1, k);
  const col = r.s >= 4 ? GREEN : r.s <= 2 ? RED : INK;
  letterLines(r, w).forEach((L, i) => txt(g, L, x + 5, y + 12 + (nr ? 11 : 0) + i * 11, { color: col }));
  return c;
}
/** the clipboard's sheets: the header on the first, then as many letters as fit; returns { sheets, rects } */
const MINI_ICON = {
  bear: ['##...##.', '#######.', '#e###e#.', '###nn##.', '.#mmm#..', '..###...'],
  heart: ['.##.##..', '#hh####.', '#h#####.', '.#####..', '..###...', '...#....'],
  claw: ['#..#..#.', '#..#..#.', '.#..#..#', '.#..#..#', '..#..#..', '..#..#..'],
};
const MINI_COL = { bear: { '#': '#8a5a30', e: '#2a1a10', n: '#2a1a10', m: '#e8c89a' }, heart: { '#': '#d83a4a', h: '#ff9aa8' }, claw: { '#': '#b0302a' } };
const y0c = 44;
export function paintMailSheets(e, list, hover = -1) {
  const sheets = [], rects = [];
  const X0 = 9, X1 = CW - 9, LW = CW - 16;
  const sheet = (first, n) => {
    const [c, g] = cv(CW, CH);
    paperBG(g, CW, CH, { base: 0xf6f0e0, dark: 0xe8dfc8, light: 0xfdf9ee, edge: 0xd8ccae, seed: n + 7 });
    for (const hx of [CW / 2 - 18, CW / 2 + 16]) { px(g, hx, 8, '#8a6438', 4, 3); px(g, hx + 1, 7, '#8a6438', 2, 5); }
    return [c, g];
  };
  let [c, g] = sheet(true, 0), R = [];
  txt(g, 'REVIEWS', X0, 15, { font: 'bold', color: RED });
  txt(g, e ? `day ${e.d}` : '', X1, 13, { color: PENCIL, align: 'right' });
  const r1 = e?.r1 ?? 0, dr = Math.round(((e?.r1 ?? 0) - (e?.r0 ?? 0)) * 10) / 10;
  stars(g, X0, 28, r1, true);
  txt(g, r1.toFixed(1), X1 - (dr ? 26 : 0), 26, { font: 'alagard', color: INK, align: 'right' });
  if (dr) txt(g, `${dr > 0 ? '+' : '-'}${Math.abs(dr).toFixed(1)}`, X1, 29, { font: 'bold', color: dr > 0 ? GREEN : RED, align: 'right' });
  // served / happy / rampage: a hand-drawn icon and the count
  const cols = [['bear', e?.served || 0, INK], ['heart', e?.happy || 0, GREEN], ['claw', e?.rampages || 0, (e?.rampages || 0) ? RED : INK]];
  cols.forEach(([ic, v, col], i) => {
    const x = X0 + 2 + i * 42;
    MINI_ICON[ic].forEach((r, j) => [...r].forEach((ch, ii) => { if (ch !== '.') px(g, x + ii, y0c + 3 + j, MINI_COL[ic][ch]); }));
    txt(g, fmt(v), x + 12, y0c, { font: 'alagard', color: col });
  });
  penLine(g, X0, 60, X1, PENCIL, 2);
  let y = 64;
  if (!list.length) { // [v38 v38desk] r2: an inked ALL READ stamp and the bin doodle, not bare paper
    if (e?.reviews?.length) { inkStamp(g, CW / 2 - 40, 72, 'ALL READ', 3); binDoodle(g, CW / 2 - 14, 116); txt(g, 'Mostly lies.', CW / 2, 168, { align: 'center', color: PENCIL }); }
    else { txt(g, 'No mail today.', CW / 2, 112, { align: 'center', color: PENCIL }); txt(g, 'No bears, no gripes.', CW / 2, 128, { align: 'center', color: PENCIL }); envelope(g, CW / 2 - 18, 146); }
  }
  list.forEach((it, idx) => {
    const h = letterH(it.r, LW);
    if (y + h > CH - 4) {
      if (CH - 6 - y >= 18) { // [v39 desk] the sheet's foot before the break: the next letter's top edge peeks up under a pencilled count
        const n = list.length - idx, ly = CH - 9;
        txt(g, `${n} more under`, CW / 2, Math.max(y + 2, ly - 16), { align: 'center', color: PENCIL });
        px(g, X0, ly, '#5a4a32', LW, 1); px(g, X0, ly + 1, '#f6efdc', LW, CH - ly - 2); px(g, X0, ly, '#5a4a32', 1, CH - ly); px(g, X0 + LW - 1, ly, '#5a4a32', 1, CH - ly);
        for (let i = 0; i < 5; i++) px(g, X0 + 4 + i * 6, ly + 3, '#e8b84a', 4, 3); // its star row
      }
      sheets.push(c); rects.push(R); [c, g] = sheet(false, sheets.length); R = []; y = 18; }
    const lift = idx === hover ? 3 : 0, x = X0 - 2 + (idx % 3 === 1 ? 2 : idx % 3 === 2 ? 1 : 0) - (lift ? 1 : 0);
    if (lift) { px(g, x + 3, y + h - 2, '#8a7a5a', LW - 2, 2); px(g, x + LW, y, '#8a7a5a', 2, h - 2); } // its shadow on the sheet as it lifts
    else px(g, x + 1, y + h, '#d8ccae', LW - 1, 1);
    paintMiniLetter(it.r, it.i, LW, g, x, y - lift);
    R.push({ x, y: y - lift, w: LW, h, idx });
    y += h + 2;
  });
  // [v38 v38desk] the sheet's empty foot (letters pinned or binned): the pencil envelope and a running count, not bare paper
  if (list.length && CH - 6 - y >= 56) {
    const done = Math.max(0, (e?.reviews?.length || 0) - list.length), room = CH - 6 - y;
    // [v38 v38desk] r2: a FILED stamp, a pencil bin with a balled-up letter in it, the running count
    if (done && room >= 74) { inkStamp(g, X0 + 4, y + 10, 'FILED', done); binDoodle(g, X1 - 34, y + 8); txt(g, `${done} read, ${list.length} to go`, CW / 2, CH - 22, { align: 'center', color: PENCIL }); }
    else { const ey = CH - 34; txt(g, done ? `${done} read, ${list.length} to go` : `${list.length} to read`, CW / 2, ey - 18, { align: 'center', color: PENCIL }); envelope(g, CW / 2 - 18, ey); }
  } else if (list.length && CH - 6 - y >= 18) { // [v39 desk] a shorter foot still gets the count and a pencilled tally, never bare paper
    const done = Math.max(0, (e?.reviews?.length || 0) - list.length), ty = y + Math.max(2, ((CH - 6 - y) >> 1) - 7);
    txt(g, done ? `${done} read, ${list.length} to go` : `${list.length} to read`, CW / 2 + 8, ty, { align: 'center', color: PENCIL });
    const tx = X0 + 4; // the tally: one stroke a letter, read ones struck through
    for (let i = 0; i < Math.min(6, e?.reviews?.length || list.length); i++) px(g, tx + i * 3, ty + 1, PENCIL, 1, 9);
    if (done) for (let i = 0; i < 4 + done * 3; i++) px(g, tx - 1 + i, ty + 7 - (i >> 1), PENCIL, 1, 1);
  }
  sheets.push(c); rects.push(R);
  return { sheets, rects };
}
/** [v38 v38desk] r2: a rubber stamp in purple ink: a double ruled box, the word in bold at 2x, a pixel shear, worn speckle */
function inkStamp(g, x, y, word, seed) {
  const b = pxTextBuf(word, { font: 'bold', color: '#6a2a8a' }), w = b.w * 2 + 12, h = b.h * 2 + 6;
  const [c2, g2] = cv(w, h);
  g2.fillStyle = '#6a2a8a';
  g2.fillRect(0, 0, w, 2); g2.fillRect(0, h - 2, w, 2); g2.fillRect(0, 0, 2, h); g2.fillRect(w - 2, 0, 2, h);
  g2.fillRect(3, 3, w - 6, 1); g2.fillRect(3, h - 4, w - 6, 1);
  g2.drawImage(b.toCanvas(), 0, 0, b.w, b.h, 6, 1, b.w * 2, b.h * 2);
  const id = g2.getImageData(0, 0, w, h), d = id.data;
  for (let i = 0; i < w * h; i++) if (d[i * 4 + 3] && hsh(i % w, (i / w) | 0, seed + 5) < 0.12) d[i * 4 + 3] = 0;
  g2.putImageData(id, 0, 0);
  for (let j = 0; j < h; j++) g.drawImage(c2, 0, j, w, 1, x + Math.round((h - j) / 7), y + j, w, 1);
}
/** [v38 v38desk] r2: a pencil doodle of a wastebasket with a balled-up letter in it and two motion lines, 30 x 36 */
function binDoodle(g, x, y) {
  const P = PENCIL;
  for (let j = 0; j < 24; j++) { const i0 = Math.round(j * 0.18); px(g, x + 2 + i0, y + 12 + j, P); px(g, x + 27 - i0, y + 12 + j, P); }
  for (let i = 2; i < 28; i++) px(g, x + i, y + 12, P);
  for (let i = 7; i < 23; i++) px(g, x + i, y + 35, P);
  for (let i = 0; i < 4; i++) for (let j = 0; j < 22; j += 4) px(g, x + 8 + i * 5 + Math.round(j * 0.05), y + 14 + j, '#9a96a8', 1, 2); // the wicker
  const BALL = ['..####..', '.#.#..#.', '#..##..#', '#.#..#.#', '.#..#.#.', '..####..'];
  BALL.forEach((r, j) => [...r].forEach((ch, i) => { if (ch === '#') px(g, x + 11 + i, y + 5 + j, P); }));
  for (let i = 0; i < 4; i++) { px(g, x + 4 + i, y + 2 + i, '#9a96a8'); px(g, x + 22 - i, y + 1 + i, '#9a96a8'); }
}
/** [v38 v38desk] a pencilled envelope doodle, 36 x 23 */
function envelope(g, ex, ey) {
  for (let i = 0; i < 36; i++) { px(g, ex + i, ey, PENCIL); px(g, ex + i, ey + 22, PENCIL); }
  for (let j = 0; j <= 22; j++) { px(g, ex, ey + j, PENCIL); px(g, ex + 35, ey + j, PENCIL); }
  for (let i = 0; i < 18; i++) { px(g, ex + i, ey + Math.round(i * 0.6), PENCIL); px(g, ex + 35 - i, ey + Math.round(i * 0.6), PENCIL); }
}
/** a balled-up letter (q low px a texel): two frames, so it tumbles */
export function paintPaperBall(k, f) {
  const M = ['..#####...', '.#oxxoo#..', '#oxooxoxo#', '#xoooxoox#', '#oxxoooxo#', '#ooxoxxoo#', '.#xooooxo#', '.#ooxxo##.', '..#####...'];
  const [b, d, l, e] = LETTER_PAPER[k % 3];
  const hex = (v) => '#' + v.toString(16).padStart(6, '0');
  const [c, g] = cv(10, 9);
  M.forEach((r, j) => [...r].forEach((ch, i) => {
    if (ch === '.') return;
    const ii = f ? 9 - i : i;
    px(g, ii, j, ch === '#' ? hex(e) : ch === 'x' ? hex(d) : (i + j) % 4 === 0 ? hex(l) : hex(b));
  }));
  return c;
}

// ------------------------------------------------------------------ [v37desk fix2] the back wall, repainted at the desk's density
// The room's cork board and profit chart are 0.05 voxels (25 screen px blocks next to 6 px props): two painted boards
// hang over them at one texel per rest texel, so the whole frame is one pixel density.
const CORK = ['#4e2c14', '#6a3e1e', '#8a5428', '#a86c38', '#c88a4e', '#e0aa6e'];
const WALNUT_F = ['#24140a', '#3a2212', '#51301a', '#6e4024', '#8c5632', '#a8703e'];
function frameWood(g, W, H, F, ramp, seed) {
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const ed = Math.min(x, y, W - 1 - x, H - 1 - y);
    if (ed >= F) continue;
    const horiz = Math.min(y, H - 1 - y) < Math.min(x, W - 1 - x); // top/bottom rail vs. side stile
    const lit = horiz ? y < H / 2 : x < W / 2; // light from the upper left
    let i = ed === 0 ? 0 : ed === F - 1 ? 1 : lit ? (ed === 1 ? 5 : 4) : (ed === 1 ? 2 : 3);
    const gr = hsh(horiz ? x >> 3 : y >> 3, ed, seed), fl = hsh(x, y, seed + 1);
    if (ed > 1 && ed < F - 1 && gr < 0.22) i = Math.max(1, i - 1); // grain streak
    if (ed > 1 && ed < F - 1 && fl < 0.04) i = Math.min(5, i + 1);
    // the mitred corners
    const cx = Math.min(x, W - 1 - x), cy = Math.min(y, H - 1 - y);
    if (cx < F && cy < F && cx === cy && ed > 0) i = 1;
    px(g, x, y, ramp[i]);
  }
}
function pushpin(g, x, y, col = ['#7a1410', '#c8302a', '#f06a5a', '#ffd0c0']) {
  px(g, x + 1, y + 3, '#2a1408', 3, 2); // its hard shadow on the board
  px(g, x, y, col[0], 3, 3); px(g, x, y, col[1], 2, 2); px(g, x, y, col[2]); px(g, x + 1, y + 2, col[0]);
  px(g, x + 1, y - 1, col[1]); px(g, x + 1, y - 1, col[3]);
}
const BEAR_SIL = ['..##.....##..', '.####...####.', '.############', '##############', '###.######.###', '##############', '.############.', '.#####..#####.', '..##########..', '...########...', '....######....'];
/** the cork board: walnut frame, cork with pores, a sticky, a WANTED polaroid, a receipt; pins = [{ s, k, x, y }] letters (texels) */
export function paintCork37(W, H, pins = [], o = {}) { // [v38 v38desk] r2: o.noWanted (the poster is its own prop now)
  const [c, g] = cv(W, H);
  const id = g.createImageData(W, H), d = id.data;
  const rgb = CORK.map((h) => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)]);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const n = hsh(x, y, 61), m = hsh(x >> 2, y >> 2, 62), p = hsh((x + 1) >> 1, (y + 1) >> 1, 63);
    let i = m < 0.3 ? 2 : 3;
    if (p < 0.07) i = 1; else if (p < 0.09) i = 0; // pores in little 2 x 2 clumps
    if (n > 0.985) i = 5; else if (n > 0.95) i = 4; // flecks
    const o = (y * W + x) * 4; d[o] = rgb[i][0]; d[o + 1] = rgb[i][1]; d[o + 2] = rgb[i][2]; d[o + 3] = 255;
  }
  g.putImageData(id, 0, 0);
  frameWood(g, W, H, 5, WALNUT_F, 64);
  // a yellow sticky, a corner curling up
  { const x = 27, y = 18, w = 30, h = 26;
    px(g, x + 2, y + 2, '#3a2010', w, h);
    px(g, x, y, '#f0d24a', w, h); px(g, x, y, '#ffe66a', w - 1, h - 1); px(g, x, y, '#fff29a', w - 1, 3);
    for (let i = 0; i < 6; i++) for (let j = 0; j < 6 - i; j++) px(g, x + w - 1 - i, y + h - 1 - j, i + j === 5 ? '#c8a830' : CORK[3]);
    for (let i = 0; i < 5; i++) px(g, x + w - 6 + i, y + h - 2 - i, '#e0c040');
    txt(g, 'FISH', x + 4, y + 6, { color: RED });
    for (let i = 4; i < w - 8; i += 2) px(g, x + i, y + 20 + ((i >> 2) & 1), '#5e5a66');
    pushpin(g, x + (w >> 1) - 1, y + 1); }
  // the WANTED polaroid, a red X over the bear
  if (!o.noWanted) { const w = 40, h = 46, x = W - 9 - w, y = 14;
    px(g, x + 2, y + 2, '#3a2010', w, h);
    px(g, x, y, '#e8dfc8', w, h); px(g, x + 1, y + 1, '#f6f0e0', w - 2, h - 2);
    px(g, x + 4, y + 4, '#2a2238', w - 8, 26); px(g, x + 4, y + 4, '#3a3050', w - 8, 2);
    BEAR_SIL.forEach((r, j) => [...r].forEach((ch, i) => { if (ch === '#') px(g, x + 13 + i, y + 12 + j, j === 4 && (i === 3 || i === 10) ? '#ffe66a' : '#8a5a30'); }));
    for (let k = 0; k < 20; k++) { px(g, x + 9 + k, y + 7 + k, '#d8302a', 2, 1); px(g, x + w - 10 - k, y + 7 + k, '#d8302a', 2, 1); }
    txt(g, 'WANTED', x + (w >> 1), y + 33, { font: 'bold', color: '#b0302a', align: 'center' });
    pushpin(g, x + (w >> 1) - 1, y + 1, ['#14304a', '#2a6ab0', '#6ab0f0', '#d0f0ff']); }
  // a till receipt, zig-zag foot
  { const w = 16, h = 40, x = Math.round(W * 0.47), y = 12;
    px(g, x + 2, y + 2, '#3a2010', w, h - 2);
    px(g, x, y, '#f6f0dc', w, h);
    for (let i = 0; i < w; i++) for (let j = 0; j < ((i % 4) < 2 ? i % 4 : 4 - i % 4); j++) px(g, x + i, y + h - 1 - j, CORK[2]);
    for (let r = 0; r < 6; r++) { px(g, x + 2, y + 6 + r * 5, '#8a8694', 6 + ((r * 3) % 5), 1); px(g, x + w - 5, y + 6 + r * 5, '#b0302a', 3, 1); }
    pushpin(g, x + 6, y + 1, ['#1a4a1a', '#3a9a3a', '#7ad07a', '#d8ffd0']); }
  // the good letters pinned up on earlier nights
  for (const p of pins) paintLetterPin(g, p.x, p.y, p.s, p.k);
  return c;
}
/** [v38 v38desk] r2: the WANTED polaroid as its own card (42 x 48 with its shadow); back = the bear's mugshot on the other side */
export const WANTED_AT = { dx: 49, y: 14, w: 42, h: 48 }; // its top-left on the cork: x = W - dx
export function paintWanted37(back = false) {
  const w = 40, h = 46, [c, g] = cv(w + 2, h + 2), x = 0, y = 0;
  px(g, x + 2, y + 2, '#3a2010', w, h);
  px(g, x, y, '#e8dfc8', w, h); px(g, x + 1, y + 1, '#f6f0e0', w - 2, h - 2);
  if (!back) {
    px(g, x + 4, y + 4, '#2a2238', w - 8, 26); px(g, x + 4, y + 4, '#3a3050', w - 8, 2);
    BEAR_SIL.forEach((r, j) => [...r].forEach((ch, i) => { if (ch === '#') px(g, x + 13 + i, y + 12 + j, j === 4 && (i === 3 || i === 10) ? '#ffe66a' : '#8a5a30'); }));
    for (let k = 0; k < 20; k++) { px(g, x + 9 + k, y + 7 + k, '#d8302a', 2, 1); px(g, x + w - 10 - k, y + 7 + k, '#d8302a', 2, 1); }
    txt(g, 'WANTED', x + (w >> 1), y + 33, { font: 'bold', color: '#b0302a', align: 'center' });
  } else {
    // the mugshot: a height chart, the bear front-on holding her number board, BANNED stamped across
    px(g, x + 4, y + 4, '#c8c4b8', w - 8, 30);
    for (let r = 0; r < 5; r++) { px(g, x + 4, y + 7 + r * 6, '#8a8694', w - 8, 1); px(g, x + 4, y + 7 + r * 6, '#5a5666', 4, 1); }
    BEAR_SIL.forEach((r, j) => [...r].forEach((ch, i) => { if (ch === '#') px(g, x + 13 + i, y + 9 + j, j === 4 && (i === 3 || i === 10) ? '#2a1a10' : j >= 6 && i >= 4 && i <= 9 ? '#c89a6a' : '#8a5a30'); }));
    px(g, x + 18, y + 16, '#2a1a10', 4, 1); // a grumpy mouth
    px(g, x + 9, y + 21, '#2a2238', 22, 11); px(g, x + 10, y + 22, '#f6f0e0', 20, 9);
    txt(g, 'No.42', x + 20, y + 22, { font: 'bold', color: '#2a2238', align: 'center' });
    txt(g, 'BANNED', x + (w >> 1), y + 35, { font: 'bold', color: '#b0302a', align: 'center' });
  }
  pushpin(g, x + (w >> 1) - 1, y + 1, ['#14304a', '#2a6ab0', '#6ab0f0', '#d0f0ff']);
  return c;
}
/** [v38 v38desk] r2: the outline ring for a flat prop: every clear pixel touching the art (4-way) turns cream; canvas grows 1 px a side */
export function ringCanvas(src, col = '#fff2c8') {
  const w = src.width, h = src.height, [c, g] = cv(w + 2, h + 2);
  const a = src.getContext('2d').getImageData(0, 0, w, h).data, on = (x, y) => x >= 0 && y >= 0 && x < w && y < h && a[(y * w + x) * 4 + 3] > 127;
  g.fillStyle = col;
  for (let y = -1; y <= h; y++) for (let x = -1; x <= w; x++) if (!on(x, y) && (on(x - 1, y) || on(x + 1, y) || on(x, y - 1) || on(x, y + 1))) g.fillRect(x + 1, y + 1, 1, 1);
  return c;
}
export const LP_W = 36, LP_H = 27;
/** [v37desk fix2] a pinned letter, 36 x 27 texels (72 x 54 screen px): airmail edge, stars, writing, a bear stamp, a red pin */
export function paintLetterPin(g, x, y, s, k) {
  const W = LP_W, Hh = LP_H;
  const hex = (v) => '#' + v.toString(16).padStart(6, '0');
  const [b, d, l, e] = LETTER_PAPER[k % 3];
  px(g, x + 2, y + 2, '#3a2010', W, Hh); // its shadow on the cork
  px(g, x, y, hex(e), W, Hh); px(g, x + 1, y + 1, hex(b), W - 2, Hh - 2); px(g, x + 1, y + 1, hex(l), W - 2, 1);
  for (let j = 1; j < Hh - 1; j++) px(g, x + 1, y + j, (j >> 1) % 2 ? '#c84040' : '#3a5aa8', 2, 1); // the airmail edge
  for (let i = 0; i < 5; i++) { const sx = x + 5 + i * 5, sy = y + 4, on = i < s; const sc = on ? '#e8a820' : '#c8bca0', sh = on ? '#b07a10' : '#a89c80';
    px(g, sx + 1, sy, sc); px(g, sx, sy + 1, sc, 3, 1); px(g, sx, sy + 2, sh); px(g, sx + 2, sy + 2, sh); }
  for (let r = 0; r < 3; r++) for (let i = 0; i < 20 - r * 4; i += 1) if (hsh(i, r, k) > 0.2) px(g, x + 5 + i, y + 11 + r * 4 + ((i >> 2) & 1), hex(d === 0 ? 0x8a8694 : 0x6a6678));
  px(g, x + W - 10, y + 3, STAMP_BG[k % 3], 7, 8); px(g, x + W - 9, y + 5, '#8a5a30', 5, 4); px(g, x + W - 8, y + 6, '#2a1a10'); px(g, x + W - 6, y + 6, '#2a1a10');
  px(g, x + W - 13, y + 9, '#6a6a80', 9, 1); // the postmark
  pushpin(g, x + (W >> 1) - 1, y + 1);
}
/** the framed profit chart: brass frame, squared paper, a green line that only ever goes up, a red arrow, a coin */
const ROCKET = ['....#..', '...###.', '...#w#.', '..##w##', '..#####', '.#.###.#', '#..#.#..#', '...f.f..', '...f.f..']; // [v38 v38desk] r2
export function paintChart37(W, H, r0 = 0, hist = null) { // [v38 v38desk] r2: hist = the real coin history; under 3 days it is GOALS
  const [c, g] = cv(W, H);
  r0 = Math.max(0, Math.min(H - 70, r0)); // the first row the camera can see: everything hangs below it
  paperBG(g, W, H, { base: 0xf6ecd2, dark: 0xe8dcbc, light: 0xfdf6e4, edge: 0xd8c8a0, seed: 66 });
  for (let x = 10; x < W - 8; x += 12) for (let y = 8; y < H - 8; y++) if (y % 2) px(g, x, y, '#e0d2b0');
  for (let y = 12; y < H - 8; y += 12) for (let x = 8; x < W - 8; x++) if (x % 2) px(g, x, y, '#e0d2b0');
  frameWood(g, W, H, 5, ['#5a3a10', '#8a6420', '#a87a28', '#c8962a', '#e8b84a', '#fff0a0'], 67);
  for (const [x, y] of [[2, 2], [W - 4, 2], [2, H - 4], [W - 4, H - 4]]) { px(g, x, y, '#fff0a0', 2, 2); px(g, x + 1, y + 1, '#8a6420'); }
  const ox = 14, oy = H - 14, gw = W - 34, gh = H - 46 - r0;
  px(g, ox, oy - gh, '#5e5a66', 1, gh + 1); px(g, ox, oy, '#5e5a66', gw, 1); // the axes
  const real = Array.isArray(hist) && hist.filter(Number.isFinite).length >= 3;
  let P = [0, 0.18, 0.12, 0.36, 0.3, 0.52, 0.46, 0.7, 0.64, 0.9];
  if (real) { const hv = hist.filter(Number.isFinite).slice(-10), lo = Math.min(...hv), hi = Math.max(...hv); P = hv.map((v) => 0.06 + ((v - lo) / Math.max(1, hi - lo)) * 0.8); }
  else { // GOALS: a pencilled launch straight up the chart, a rocket on its tip
    const x0 = ox + 10, y0 = oy - 8, gx = gw - 64, gy = gh - 30;
    for (let i = 0; i < 90; i++) { const t = i / 89, xx = x0 + Math.round(t * gx), yy = y0 - Math.round(t * t * t * gy); if (i % 6 < 4) { px(g, xx, yy, '#d8302a', 3, 3); px(g, xx, yy + 3, '#8a1a14', 3, 1); } }
    const rx = x0 + gx - 4, ry = y0 - gy - 26; // the rocket, 3x, on the tip
    ROCKET.forEach((r, j) => [...r].forEach((ch, i) => { if (ch !== '.') px(g, rx + i * 3, ry + j * 3, ch === 'w' ? '#6ab0f0' : ch === 'f' ? (j === 7 ? '#ffb02a' : '#d8302a') : '#e8dcc8', 3, 3); }));
    ROCKET.forEach((r, j) => [...r].forEach((ch, i) => { if (ch === '#' && r[i + 1] !== '#') px(g, rx + i * 3 + 2, ry + j * 3, '#8a8694', 1, 3); }));
    // where he is now: a little X and "you are here", and three $$$ stars up the curve
    for (let k = -3; k <= 3; k++) { px(g, x0 + k, y0 + k, '#2a2238', 2, 2); px(g, x0 + k, y0 - k, '#2a2238', 2, 2); }
    txt(g, 'you are here', x0 + 8, y0 - 16, { color: '#5e5a66' });
    for (const [t, sx] of [[0.55, 0], [0.75, 1], [0.9, 2]]) { const xx = x0 + Math.round(t * gx) - 14, yy = y0 - Math.round(t * t * t * gy) - 4; px(g, xx, yy, '#c8962a', 2, 6); px(g, xx - 2, yy + 2, '#c8962a', 6, 2); void sx; }
    txt(g, 'GOALS', 14, r0 + 9, { font: 'alagard', color: '#2a6a3a' });
    txt(g, 'up. obviously.', ox + 70, r0 + 13, { color: '#5e5a66' });
    return c;
  }
  let p = null;
  P.forEach((v, i) => {
    const q = [ox + 2 + Math.round((i / (P.length - 1)) * (gw - 8)), oy - 2 - Math.round(v * gh)];
    if (p) { const n = Math.max(Math.abs(q[0] - p[0]), Math.abs(q[1] - p[1])); for (let j = 0; j <= n; j++) { const xx = Math.round(p[0] + ((q[0] - p[0]) * j) / n), yy = Math.round(p[1] + ((q[1] - p[1]) * j) / n); px(g, xx, yy, '#2f8a3a', 2, 2); px(g, xx, yy + 2, '#9ac88a'); } }
    px(g, q[0] - 1, q[1] - 1, '#1e5a26', 4, 4); px(g, q[0], q[1], '#6ad07a', 2, 2);
    p = q;
  });
  // the arrow head, off the top right
  const [ax, ay] = p;
  if (P[P.length - 1] >= P[0]) {
  for (let i = 0; i < 7; i++) { px(g, ax + 2 + i, ay - 2 - i, '#d8302a', 3, 3); }
  for (let i = 0; i < 6; i++) { px(g, ax + 9 - i, ay - 9, '#d8302a', 1, 3); px(g, ax + 9, ay - 9 + i, '#d8302a', 3, 1); }
  px(g, ax + 6, ay - 9, '#b0201a', 6, 3); px(g, ax + 9, ay - 6, '#b0201a', 3, 6); px(g, ax + 7, ay - 8, '#ff8a7a', 2, 1);
  }
  txt(g, 'COINS', 14, r0 + 9, { font: 'alagard', color: '#2a6a3a' }); // [v38 v38desk] r2: it plots his real coins
  // a gold coin, top right
  const cx = W - 34, cy = r0 + 8;
  COIN_TAG.forEach((r, j) => [...r].forEach((ch, i) => { if (ch !== '.') px(g, cx + i * 2, cy + j * 2, ch === '#' ? '#8a5a10' : ch === 'h' ? '#fff3a0' : '#e8b830', 2, 2); }));
  return c;
}

// ------------------------------------------------------------------ [v37desk fix2] the 386 at the desk's density
// The room's PC is 0.025 voxels (19 screen px steps on the hood). This one is the same machine in prop voxels (1 unit = VS,
// shown at REST_S, so one voxel = one prop voxel), origin = the office PC group's origin, front face at z = 24.
// Only the shell is set. The screen plane (the office's, at z 22.6) sits in a two-step recess.
export function crtModel() {
  const v = new VoxelModel();
  const B = 0xe4d8ba, BL = 0xf4ecd4, BD = 0xc8b894, BDD = 0x9c8c6c, SEAM = 0x8a7c5e, SLOT = 0x2a2620;
  const solid = (inside, col, x0, x1, y0, y1, z0, z1) => {
    for (let x = x0; x < x1; x++) for (let y = y0; y < y1; y++) for (let z = z0; z < z1; z++) {
      if (!inside(x, y, z)) continue;
      if (inside(x - 1, y, z) && inside(x + 1, y, z) && inside(x, y - 1, z) && inside(x, y + 1, z) && inside(x, y, z - 1) && inside(x, y, z + 1)) continue;
      const c = col(x, y, z); if (c != null) v.set(x, y, z, c);
    }
  };
  const sp = (x, y, z, s, c, a = 0.07) => (hsh(x * 7 + z, y, s) < a ? BD : c);
  // the pizza-box case: 64 x 16 x 51
  const inCase = (x, y, z) => x >= -33 && x < 31 && y >= 0 && y < 16 && z >= -27 && z < 24 && !(z === 23 && (y === 15 || x === -33 || x === 30));
  solid(inCase, (x, y, z) => {
    if (y === 0) return BDD;
    if (z === 23) {
      if (y === 14) return BL; // the front lip catches the light
      if (y === 1) return BD;
      if (x >= -30 && x < -12 && y >= 5 && y < 12) { // the 5.25" bay: a frame, a slot, a lever
        if (x === -30 || x === -13 || y === 5 || y === 11) return BD;
        if (y === 8 && x > -29 && x < -15) return SLOT;
        if (y === 9 && x > -29 && x < -15) return BDD;
        if (y === 6 && x >= -17 && x <= -15) return SEAM;
        return B;
      }
      if (x >= -9 && x < 5 && y >= 6 && y < 11) { // the 3.5"
        if (y === 8 && x > -8 && x < 3) return SLOT;
        if (y === 6 && (x === 2 || x === 3)) return BD;
        if (y === 9 && x === 3) return 0x4ad06a; // its drive light
        return x === -9 || y === 10 ? BD : B;
      }
      if (x >= 25 && x < 29 && y >= 4 && y < 10) return y === 9 ? 0xf06a5a : y === 4 ? 0x8a1e1a : 0xd83a32; // the big red switch
      if (y === 11 && x === 26) return 0xffb02a; // turbo
      return sp(x, y, z, 1, x === -32 ? BL : x === 29 ? BD : B, 0.04);
    }
    if (y === 15) return z === 22 ? BL : (z - 2) % 9 === 0 && x > -28 && x < 26 ? BD : sp(x, y, z, 2, B, 0.05); // the lid's pressed ribs
    return x < 0 ? B : BD;
  }, -33, 31, 0, 16, -27, 24);
  // the bezel: 51 x 48 x 7, rounded corners, a chamfered rim and a two-step recess for the screen
  const SX0 = -21, SX1 = 18, SY0 = 26, SY1 = 58;
  const ring = (x, y) => Math.max(SX0 - x, x - (SX1 - 1), SY0 - y, y - (SY1 - 1)); // <= 0 inside the screen, 1 = first ring out
  const corner = (x, y, x0, x1, y0, y1, r) => {
    const dx = x < x0 + r ? x0 + r - x - 0.5 : x > x1 - 1 - r ? x - (x1 - 1 - r) + 0.5 : 0;
    const dy = y < y0 + r ? y0 + r - y - 0.5 : y > y1 - 1 - r ? y - (y1 - 1 - r) + 0.5 : 0;
    return dx > 0 && dy > 0 && dx * dx + dy * dy > r * r;
  };
  const inBez = (x, y, z) => {
    if (x < -27 || x >= 24 || y < 16 || y >= 64 || z < 17 || z >= 24) return false;
    if (corner(x, y, -27, 24, 16, 64, 4)) return false;
    if (z === 23 && (x === -27 || x === 23 || y === 63 || corner(x, y, -26, 23, 16, 63, 4))) return false; // the chamfer
    const r = ring(x, y);
    if (r <= 0 && z >= 22) return false;
    if (r === 1 && z === 23) return false;
    return true;
  };
  solid(inBez, (x, y, z) => {
    const r = ring(x, y);
    if (r <= 0) return 0x1a2a22; // the tube's black, behind the glass
    if (r === 1) return y >= SY1 ? 0x24242c : 0x34343c; // the inner rim
    if (z === 23 && r === 2) return y >= SY1 || x < SX0 ? BD : BL; // the inner bevel: lit from below and the right
    if (z === 23) {
      if (y === 20 && (x === 18 || x === 19)) return 0x4ad06a; // power LED
      if (y === 20 && x === 21) return SEAM;
      if (y === 62 || x === -26) return BL;
      if (y === 16 || x === 22) return BD;
      return sp(x, y, z, 3, B, 0.035);
    }
    if (y === 63 || y === 62) return z === 22 ? BL : B;
    return x < -2 ? B : BD;
  }, -27, 24, 16, 64, 17, 24);
  // the hood: tapers back to the tube's neck, rounded on top, vent slots across the back
  const cx = -2;
  const sec = (z) => { const t = clamp((4 - z) / 26, 0, 1); return { hw: 24 - Math.round(t * 10), yT: 62 - Math.round(t * 9), yB: 16 + Math.round(t * 5) }; };
  const inHood = (x, y, z) => {
    if (z < -22 || z >= 17) return false;
    const { hw, yT, yB } = sec(z);
    if (x < cx - hw || x >= cx + hw || y < yB || y > yT) return false;
    return !corner(x, y, cx - hw, cx + hw, yB - 10, yT + 1, 6);
  };
  solid(inHood, (x, y, z) => {
    const { hw, yT } = sec(z);
    if (z === 16 && y >= yT - 1) return SEAM; // where the hood meets the bezel
    if (z === -22) return BD;
    if (y >= yT - 1) {
      if (z >= -19 && z <= -5 && (z % 3 === 0) && Math.abs(x - cx) < 13) return BDD; // vents
      if (z >= -19 && z <= -5 && (z % 3 === 1) && Math.abs(x - cx) < 13) return BL;
      return z === 15 ? BL : sp(x, y, z, 4, B, 0.05);
    }
    return x < cx ? (Math.abs(x - (cx - hw)) < 2 ? BL : B) : BD;
  }, cx - 25, cx + 25, 16, 64, -22, 17);
  return v;
}

// ------------------------------------------------------------------ [v37desk fix2] the banker's lamp at the desk's density
// Same lamp as the office's (0.025 voxels), rebuilt in prop voxels (1 unit = VS at REST_S, pivot [0.5, 0, 0.5], origin = the
// lamp group's origin): a bevelled brass base with two screws, a turned stem with collars, a green glass half-tube shade
// with brass end caps, a lit top and a glint. { v: brass, glass: the shade (drawn with the office's glass material) }
export function lampModel37() {
  const v = new VoxelModel(), glass = new VoxelModel();
  const BD = 0x8a6420, B = 0xc8962a, BL = 0xe8b84a, BH = 0xfff0a0, BDD = 0x5a3a10;
  // the base: 23 x 17, rounded corners, three rows, the top bevelled in by one
  for (let y = 0; y < 3; y++) for (let x = -11; x <= 11; x++) for (let z = -8; z <= 8; z++) {
    const ins = y === 2 ? 1 : 0;
    const ax = Math.abs(x) - (11 - ins - 3), az = Math.abs(z) - (8 - ins - 3);
    if (Math.abs(x) > 11 - ins || Math.abs(z) > 8 - ins || (ax > 0 && az > 0 && ax * ax + az * az > 9.5)) continue;
    const ed = Math.abs(x) >= 10 - ins || Math.abs(z) >= 7 - ins || (ax > 0 && az > 0 && ax * ax + az * az > 4);
    let c = y === 0 ? BDD : y === 1 ? (ed ? (z > 0 || x < 0 ? BL : BD) : B) : ed ? (z > 0 || x < 0 ? BH : BD) : BL;
    if (y === 2 && !ed && (x + z * 3) % 11 === 0) c = B; // the brushed top
    if (y === 2 && (x === -7 || x === 7) && z === 4) c = BDD; // two screws
    if (y === 2 && (x === -8 || x === 6) && z === 5) c = BH;
    v.set(x, y, z, c);
  }
  // the stem: a turned column with collars at the foot, the knuckle and the head
  for (let y = 3; y <= 32; y++) {
    const r = y <= 4 || y === 17 || y === 18 || y >= 31 ? 2 : 1;
    for (const [x, z, edge] of discCells(r)) {
      const k = (-0.6 * x + 0.8 * z) / Math.max(1, r);
      v.set(x, y, z - 2, k > 0.4 ? BH : k > -0.3 ? BL : BD);
    }
  }
  // the shade: a half-tube along x, axis at y 33 z -1, elliptical (8 deep, 6 tall), a brass cap at each end
  for (let x = -17; x <= 17; x++) for (let y = 32; y <= 40; y++) for (let z = -10; z <= 8; z++) {
    const dy = y - 33, dz = z + 1, e = (dz / 8.5) ** 2 + (dy / 6.5) ** 2;
    if (dy < 0 || e > 1 || (e < 0.6 && Math.abs(x) < 17)) continue;
    if (Math.abs(x) === 17) { v.set(x, y, z, e > 0.8 ? (x < 0 ? BL : BD) : BD); continue; } // the end caps
    // [v38 v38desk] cased banker's-green glass, banded round the tube (it is unlit: the tones ARE the form): a deep back,
    // a mid crown, one broken specular stripe on the upper front, a darker belly, a brass bead and a near-black inner lip.
    // Band edges are checker-dithered one row; the glass panels meet in a darker seam every 8 voxels.
    const ang = Math.atan2(dy, dz), ck = (x + y + z) & 1;
    // [v38 v38desk] r2: a calmer, darker banker's green in three tones (#1f5a3a / #2f7a4c / #4f9a62) with a near-black back;
    // no stripe of dashes: the specular is three hand-placed clusters on the upper front, and the lower lip glows warm
    const SH = [0x0c2a1a, 0x16402a, 0x1f5a3a, 0x2f7a4c, 0x4f9a62, 0xb8e8c8];
    const bands = [[0.4, 2], [0.95, 3], [1.5, 4], [2.1, 3], [9, 2]];
    let bi = bands.findIndex(([t]) => ang < t);
    const t0 = bi > 0 ? bands[bi - 1][0] : -1;
    let c = SH[bands[bi][1]];
    if (bi > 0 && ang - t0 < 0.08 && ck) c = SH[bands[bi - 1][1]]; // the dithered band edge
    const SPEC = [[-11, 1.2], [-10, 1.2], [-11, 1.28], [-3, 1.15], [-2, 1.15], [-2, 1.24], [6, 1.2], [7, 1.2]]; // [x, angle] clusters
    if (SPEC.some(([sx, sa]) => sx === x && Math.abs(ang - sa) < 0.06)) c = SH[5];
    else if (SPEC.some(([sx, sa]) => Math.abs(sx - x) === 1 && Math.abs(ang - sa) < 0.06) && ck) c = SH[4];
    if (dy === 0) c = dz > 0 ? ((x + 40) % 3 ? 0xffb050 : 0xffd890) : SH[0]; // the lower lip: the bulb's warm glow on its edge
    else if (dy === 1 && dz > 4) c = (x + 40) % 4 === 0 ? BH : BL; // the brass bead round the front edge
    glass.set(x, y, z, c);
  }
  return { v, glass };
}

export function paintInkLabel(W, H) {
  // [v39 desk] a printed tin label, not a white box saying INK: crimson enamel, a gold rim with corner rivets, and the
  // maker's crest in the middle (a gold shield with a red quill across it), hand-placed
  const [c, g] = cv(W, H);
  px(g, 0, 0, '#6a1420', W, H); px(g, 1, 1, '#8a1e2a', W - 2, H - 2);
  px(g, 0, 0, '#e8b84a', W, 1); px(g, 0, H - 1, '#8a6420', W, 1); px(g, 0, 0, '#e8b84a', 1, H); px(g, W - 1, 0, '#8a6420', 1, H);
  for (const [x, y] of [[1, 1], [W - 2, 1], [1, H - 2], [W - 2, H - 2]]) px(g, x, y, '#fff0a0', 1, 1);
  const SH = ['#####', '#yyy#', '#yry#', '#yry#', '.#r#.', '..#..'];
  const sx = Math.floor((W - 5) / 2), sy = Math.max(1, Math.floor((H - SH.length) / 2));
  SH.forEach((r, j) => [...r].forEach((ch, i) => { if (ch !== '.') px(g, sx + i, sy + j, ch === '#' ? '#3a0a10' : ch === 'y' ? '#e8b84a' : '#c83030', 1, 1); }));
  for (let x = 3; x < sx - 1; x += 2) { px(g, x, H >> 1, '#e8b84a', 1, 1); px(g, W - 1 - x, H >> 1, '#e8b84a', 1, 1); } // pinstripes
  return c;
}

// ------------------------------------------------------------------ [v38 v38desk] the back wall at the desk's density
// The room's wall behind the desk is 0.05-voxel stripes (40 screen px slabs) and the wardrobe is two flat purple boards.
// While the desk is up the wardrobe steps aside (Reynard's chair stands there) and one painted wall hangs over the room's:
// burgundy stripe paper with little gold fleurs, a walnut dado rail and panelled wainscot, Reynard's own cameo in a gilt
// oval (he would), and at the right a moonlit window (walnut frame, mullions, pines, a crescent, a velvet curtain with a
// tassel) whose light falls down the wall in two hard dithered steps. Both frame edges fall off into hard dithered dark.
// M = { x0, yTop, rw, rh, fx0, fx1 }: the canvas's world left / top, world size of a texel, the frame's left / right x.
const WALLP = ['#4a1a2a', '#5e2434', '#6e2c3e', '#7e3648', '#94485a']; // dark -> light stripe paper
const FLEUR = ['..#..', '.###.', '#.#.#', '..#..', '.#.#.'];
const OVAL = [6, 9, 11, 12, 13, 14, 14, 15, 15, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 16, 15, 15, 15, 14, 14, 13, 12, 11, 9, 6]; // half-widths, hand-typed
const CAMEO = [ // Reynard in profile, top hat on, facing right ('#' silhouette, 'e' his eye, 'm' the monocle glint)
  '........##########......', '........##########......', '........##########......', '........##########......',
  '...#....##########......', '...##...##########......', '...###..##########......', '...####.##########......',
  '..#####.##########......', '..####################..', '..####################..', '...###############......',
  '..#################.....', '..###########e#####.....', '..############m#####....', '..#####################.',
  '..######################', '...####################.', '...################.....', '....##############......',
  '.....############.......', '......##########........', '......#########.........', '.......#######..........',
  '.......#######..........', '.....###########........', '...###############......', '..#################.....',
  '.###################....', '.###################....',
];
const MOON = ['..###..', '.##....', '##.....', '##.....', '##.....', '.##....', '..###..'];
const PINES = [3, 5, 8, 6, 4, 7, 11, 9, 6, 4, 6, 9, 13, 10, 7, 5, 4, 6, 8, 6, 3, 5, 7, 10, 8, 5, 3, 4, 6, 9, 7, 4]; // treeline heights, hand-typed
export function paintWall37(W, Hh, M) {
  const [c, g] = cv(W, Hh);
  const I = (x) => Math.round((x - M.x0) / M.rw), J = (y) => Math.round((M.yTop - y) / M.rh);
  const rail = J(0.93), skirt = J(0.16);
  const id = g.createImageData(W, Hh), d = id.data;
  const rgb = (h) => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];
  const P = WALLP.map(rgb), WN = WALNUT_F.map(rgb);
  const put = (x, y, col) => { const o = (y * W + x) * 4; d[o] = col[0]; d[o + 1] = col[1]; d[o + 2] = col[2]; d[o + 3] = 255; };
  const panelW = 46; // wainscot panels, texels
  for (let y = 0; y < Hh; y++) for (let x = 0; x < W; x++) {
    let col;
    if (y < rail) {
      // stripe paper: a 22-texel repeat (wide ground, a dark pin line and a light pin line), fleurs between the stripes
      const sx = (x + 3) % 22;
      let i = sx < 2 ? 1 : sx === 2 ? 3 : sx >= 11 && sx <= 12 ? 2 : 2;
      if (sx >= 11 && sx <= 12) i = 1;
      const fx = (x + 3) % 22 - 4, fy = ((y + ((Math.floor((x + 3) / 22) & 1) ? 13 : 0)) % 26) - 10;
      if (fx >= 0 && fx < 5 && fy >= 0 && fy < 5 && FLEUR[fy][fx] === '#') i = 4;
      if (y >= rail - 3) i = 0; // the rail's shadow on the paper
      col = P[i];
    } else if (y < rail + 5) {
      const r = y - rail; col = WN[[5, 4, 3, 2, 1][r]]; // the dado rail: lit top, rounded nose, dark underside
    } else if (y < skirt) {
      // wainscot: raised panels with a 2-texel bevel lit from the upper left
      const px0 = x % panelW, py0 = y - rail - 5, ph = skirt - rail - 5;
      const ins = Math.min(px0 - 4, panelW - 5 - px0, py0 - 5, ph - 6 - py0);
      let i = 2;
      if (px0 < 4 || px0 >= panelW - 4) i = 2; // the stiles
      else if (ins < 0) i = 2;
      else if (ins < 2) i = (px0 - 4 < 2 || py0 - 5 < 2) ? 4 : 1; // bevel: light on the top/left, dark on the bottom/right
      else i = 3;
      if (px0 === 0) i = 0;
      if (i === 3 && hsh(x >> 3, y, 71) < 0.18) i = 2; // grain
      col = WN[i];
    } else { const r = y - skirt; col = WN[r < 1 ? 5 : r < 3 ? 2 : 1]; }
    put(x, y, col);
  }
  g.putImageData(id, 0, 0);
  // Reynard's cameo, high on the left [v38 v38desk] r2: its own swinging prop now (paintCameo37) unless M.cameo
  if (M.cameo) { const cx = I(M.fx0 + 0.115), cy = J(1.29), oh = OVAL.length;
    px(g, cx - 1, cy - oh / 2 - 7, '#2a1408', 2, 6); px(g, cx - 2, cy - oh / 2 - 8, '#c8962a', 4, 2); // the hook and its cord
    for (let j = -3; j < oh + 3; j++) {
      const r = OVAL[clamp(j, 0, oh - 1)] + (j < 0 || j >= oh ? -2 : 0) + 3;
      for (let i = -r; i < r; i++) {
        const inner = j >= 0 && j < oh && Math.abs(i + 0.5) < OVAL[j];
        const ring = Math.abs(i + 0.5) >= r - 3 || j < 0 || j >= oh;
        if (inner) px(g, cx + i, cy - (oh >> 1) + j, j < 3 || Math.abs(i + 0.5) > OVAL[j] - 2 ? '#d8c8a0' : '#eee2c4');
        else if (ring) { const lit = i < 0 && j < oh / 2; px(g, cx + i, cy - (oh >> 1) + j, lit ? (hsh(i, j, 72) < 0.25 ? '#fff0a0' : '#e8b84a') : (hsh(i, j, 73) < 0.3 ? '#8a6420' : '#c8962a')); }
        else px(g, cx + i, cy - (oh >> 1) + j, '#5a3a10');
      }
    }
    px(g, cx - 1, cy + (oh >> 1) + 4, '#3a2010', OVAL[oh - 1] * 2, 2); // its shadow on the paper
    CAMEO.forEach((row, j) => [...row].forEach((ch, i) => { if (ch === '.') return; px(g, cx - 12 + i, cy - 14 + j, ch === 'e' ? '#eee2c4' : ch === 'm' ? '#e8b84a' : '#3a1e2a'); }));
  }
  // the window, its velvet curtain and the moonlight down the wall
  const wx0 = I(3.79), wx1 = I(3.96), wy0 = J(1.5), wy1 = J(0.99);
  if (!M.day) { // the moon's light on the wall below the sill: two hard steps (a solid core, a checker fringe), leaning left as it falls
    const top = wy1 + 6, bot = rail - 4;
    for (let y = top; y < bot; y++) {
      const sh = Math.round((y - top) * 0.55), a = wx0 + 6 - sh, b = wx1 - 10 - sh;
      for (let x = a - 3; x <= b + 3; x++) {
        if (x < 0 || x >= W) continue;
        const core = x >= a && x <= b && y < bot - 3;
        if (!core && (x + y) % 2) continue;
        const pd = g.getImageData(x, y, 1, 1).data;
        px(g, x, y, `rgb(${Math.min(255, pd[0] + 40)},${Math.min(255, pd[1] + 44)},${Math.min(255, pd[2] + 70)})`);
      }
    }
  }
  { // panes: night sky, two hard bands toward the treeline, stars, the crescent, the pines
    const mx = (wx0 + wx1) >> 1, my = [wy0 + Math.round((wy1 - wy0) / 3), wy0 + Math.round((2 * (wy1 - wy0)) / 3)];
    for (let y = wy0; y < wy1; y++) for (let x = wx0; x < wx1; x++) {
      const k = (y - wy0) / (wy1 - wy0);
      if (M.day) px(g, x, y, k < 0.5 ? '#74ade6' : k < 0.75 ? ((x + y) % 2 ? '#74ade6' : '#a8d0f0') : '#a8d0f0'); // [v38 v38desk] r2: a daytime sky
      else px(g, x, y, k < 0.55 ? '#141c44' : k < 0.8 ? ((x + y) % 2 ? '#141c44' : '#1e2a5e') : '#1e2a5e');
    }
    if (M.day) { // [v38 v38desk] r2: a fat cartoon cloud and the sun's glint on the glass
      const CL = ['....####.....', '..########...', '.###########.', '#############', '.###########.'];
      CL.forEach((r, j) => [...r].forEach((ch, i) => { if (ch === '#') px(g, wx0 + 5 + i, wy0 + 8 + j, j === 0 || (j === 1 && i < 6) ? '#ffffff' : j === 4 ? '#c8dcf0' : '#f4f8ff'); }));
      px(g, wx1 - 9, wy0 + 4, '#ffe680', 5, 5); px(g, wx1 - 8, wy0 + 5, '#fff8c8', 3, 3);
      for (let i = 0; i < 4; i++) px(g, wx0 + 3 + i, wy1 - 12 - i, '#e8f4ff'); // the glint
    } else {
    for (let i = 0; i < 26; i++) { const x = wx0 + 2 + Math.floor(hsh(i, 1, 74) * (wx1 - wx0 - 4)), y = wy0 + 2 + Math.floor(hsh(i, 2, 74) * (wy1 - wy0) * 0.6); px(g, x, y, i % 5 ? '#8a94c8' : '#f4f0d8'); if (i % 7 === 0) { px(g, x - 1, y, '#5a64a0'); px(g, x + 1, y, '#5a64a0'); } }
    MOON.forEach((r, j) => [...r].forEach((ch, i) => { if (ch === '#') { px(g, wx0 + 6 + i * 2, wy0 + 6 + j * 2, j < 2 || i > 0 ? '#f4f0d0' : '#c8c4a8', 2, 2); } }));
    }
    for (let x = wx0; x < wx1; x++) { const h = PINES[(x - wx0) % PINES.length] + 3; px(g, x, wy1 - h, M.day ? '#2a5a34' : '#0c1228', 1, h); if (h > 8 && (x & 1)) px(g, x, wy1 - h, M.day ? '#4a8a4a' : '#2a3a66'); }
    // the frame and the mullions (walnut, lit from the left by the lamp)
    const wood = (x, y, w, h) => { px(g, x, y, '#51301a', w, h); px(g, x, y, '#8c5632', w, 1); px(g, x, y, '#6e4024', 1, h); px(g, x, y + h - 1, '#2e1a10', w, 1); };
    wood(wx0 - 4, wy0 - 4, wx1 - wx0 + 8, 4); wood(wx0 - 4, wy0, 4, wy1 - wy0); wood(wx1, wy0, 4, wy1 - wy0);
    wood(mx - 1, wy0, 3, wy1 - wy0); for (const yy of my) wood(wx0, yy - 1, wx1 - wx0, 3);
    // the sill, deep enough for a shadow
    px(g, wx0 - 6, wy1, '#a8703e', wx1 - wx0 + 12, 1); px(g, wx0 - 6, wy1 + 1, '#8c5632', wx1 - wx0 + 12, 3); px(g, wx0 - 6, wy1 + 4, '#2e1a10', wx1 - wx0 + 12, 1);
    px(g, wx0 - 4, wy1 + 5, '#3a1424', wx1 - wx0 + 8, 2);
    // the curtain: velvet folds, a gold tie and tassel, gathered at the waist
    const cx0 = wx0 - 14, cw = 16, tie = J(1.16);
    for (let y = wy0 - 8; y < rail - 1; y++) {
      const gather = y < tie ? Math.round(Math.max(0, (y - (wy0 - 8)) / (tie - wy0 + 8)) * 5) : Math.max(0, 5 - Math.round((y - tie) * 0.35));
      const w = cw - gather, x0 = cx0 + (y < tie ? 0 : gather >> 1);
      for (let i = 0; i < w; i++) { const f = Math.floor((i * 5) / w); px(g, x0 + i, y, ['#5a0e1a', '#8a1a28', '#b02a36', '#8a1a28', '#5a0e1a'][f] ); }
      px(g, x0 + w, y, '#2a0610'); // its edge shadow on the wall
    }
    px(g, cx0 + 3, tie - 1, '#e8b84a', 10, 2); px(g, cx0 + 3, tie - 1, '#fff0a0', 3, 1); px(g, cx0 + 6, tie + 1, '#c8962a', 3, 6); px(g, cx0 + 5, tie + 6, '#8a6420', 5, 2);
    px(g, cx0 - 2, wy0 - 10, '#2e1a10', wx1 - cx0 + 10, 2); px(g, cx0 - 2, wy0 - 11, '#c8962a', wx1 - cx0 + 10, 1); // the rod
  }
  // both edges of the frame fall off into hard dithered dark (two steps, Bayer 2 x 2)
  const B2 = [[0, 2], [3, 1]];
  for (const [edge, dir] of [[I(M.fx0), 1], [I(M.fx1), -1]]) {
    for (let k = -40; k < 36; k++) {
      const x = edge + k * dir; if (x < 0 || x >= W) continue;
      const lvl = k < 0 ? 4 : k < 6 ? 3 : k < 12 ? 2 : k < 18 ? 1 : 0;
      for (let y = 0; y < Hh; y++) if (B2[y & 1][x & 1] < lvl) px(g, x, y, '#0e0812');
    }
  }
  return c;
}

/** [v38 v38desk] r2: Reynard's cameo as its own prop (it swings on its nail): hook and cord at the top centre */
export function paintCameo37() {
  const oh = OVAL.length, R = 16 + 3, W = R * 2 + 2, Hh = oh + 6 + 10;
  const [c, g] = cv(W, Hh);
  const cx = R + 1, cy = 10 + 3 + (oh >> 1);
  px(g, cx - 1, 2, '#2a1408', 2, 8); px(g, cx - 2, 0, '#c8962a', 4, 2); px(g, cx - 1, 0, '#fff0a0'); // the hook and its cord
  for (let j = -3; j < oh + 3; j++) {
    const r = OVAL[clamp(j, 0, oh - 1)] + (j < 0 || j >= oh ? -2 : 0) + 3;
    for (let i = -r; i < r; i++) {
      const inner = j >= 0 && j < oh && Math.abs(i + 0.5) < OVAL[j];
      const ring = Math.abs(i + 0.5) >= r - 3 || j < 0 || j >= oh;
      if (inner) px(g, cx + i, cy - (oh >> 1) + j, j < 3 || Math.abs(i + 0.5) > OVAL[j] - 2 ? '#d8c8a0' : '#eee2c4');
      else if (ring) { const lit = i < 0 && j < oh / 2; px(g, cx + i, cy - (oh >> 1) + j, lit ? (hsh(i, j, 72) < 0.25 ? '#fff0a0' : '#e8b84a') : (hsh(i, j, 73) < 0.3 ? '#8a6420' : '#c8962a')); }
      else px(g, cx + i, cy - (oh >> 1) + j, '#5a3a10');
    }
  }
  CAMEO.forEach((row, j) => [...row].forEach((ch, i) => { if (ch === '.') return; px(g, cx - 12 + i, cy - 14 + j, ch === 'e' ? '#eee2c4' : ch === 'm' ? '#e8b84a' : '#3a1e2a'); }));
  return { c, hook: [cx, 0], centre: [cx, cy] };
}
/** [v38 v38desk] r2: the brass service bell: a walnut foot, a domed brass bell with a lit crown, the plunger button on top */
export function bellModel() { // [v38 v38desk] r3: a low shiny dome on a black base ring, lit from the lamp (right), steel plunger
  const v = new VoxelModel();
  lathe(v, [7, 7], (x, y, z, r, edge, i) => (i === 1 && edge ? (x > 0 || z > 2 ? '#4a4a5a' : '#24242e') : i === 0 ? '#121218' : '#1e1e28')); // the black base ring
  lathe(v, [6, 6, 5, 4, 2], (x, y, z, r, edge, i) => {
    // one smooth dome read in four hard tones round a hot spot on the lamp side (right, front, high): no ribbed bands
    const d = Math.hypot(x - 2, z - 2, (4 - i) * 1.6);
    if (d < 1.3) return '#fffbe0'; // the specular dot
    if (i === 0 && edge) return x > 2 && z > 0 ? BRASS[2] : BRASS[1];
    return d < 3.2 ? BRASS[4] : d < 5.6 ? BRASS[3] : d < 7.6 ? BRASS[2] : BRASS[1];
  }, { y0: 2 });
  v.set(0, 7, 0, 0x8a8e9c); v.set(0, 8, 0, 0xdfe2ec); v.set(0, 9, 0, 0xb8bcc8); // the steel plunger, standing proud of the dome
  v.set(0, 10, 0, 0x2a2a34); v.set(-1, 10, 0, 0x1a1a22); v.set(1, 10, 0, 0x3a3a48); v.set(0, 10, -1, 0x1a1a22); v.set(0, 10, 1, 0x2a2a34); v.set(1, 11, 0, 0x9a9aaa); v.set(0, 11, 0, 0x4a4a5a); // its knob, one glint
  return v;
}
// ------------------------------------------------------------------ [v38 v38desk] medium stars and the resting papers
// A 7 x 6 hand-drawn star (outline, fill, a highlight pixel): 14 x 12 screen px wherever paper is held up at 1280.
const STAR_M = ['...#...', '..###..', '#######', '.#####.', '.##.##.', '##...##'];
export function starM(g, x, y, on) {
  const isIn = (i, j) => STAR_M[j]?.[i] === '#';
  for (let j = 0; j < 6; j++) for (let i = 0; i < 7; i++) {
    if (!isIn(i, j)) continue;
    const edge = !isIn(i - 1, j) || !isIn(i + 1, j) || !isIn(i, j - 1) || !isIn(i, j + 1);
    px(g, x + i, y + j, on ? (edge ? '#a86a10' : (i === 2 && j === 2) || (i === 3 && j === 1) ? '#fff3a0' : '#f0b828') : edge ? '#a89c80' : '#d8ccb0');
  }
}
export function starsM(g, x, y, v) { for (let i = 0; i < 5; i++) starM(g, x + i * 8, y, v - i >= 0.5); return 40; }
/** a 1-px pencil scribble standing in for a line of handwriting at rest (no shrunk, unreadable letters) */
function scribble(g, x, y, w, col, seed) {
  let yy = y;
  for (let i = 0; i < w; i++) {
    const h = hsh(i >> 1, seed, 81);
    if (h < 0.12 && i > 2 && i < w - 3) continue; // a gap between words
    yy = y + (h < 0.45 ? 0 : h < 0.8 ? -1 : 1);
    px(g, x + i, yy, col);
    if (hsh(i, seed, 82) < 0.18) px(g, x + i, yy - 1, col); // a riser
  }
}
/** [v38 v38desk] the notepad at rest, hand-simplified at the desk's density: FISH in the bold caps (2 screen px a texel),
 *  the fish sprite, red and green tally blocks, a little pond with fish (no shrunk words) */
export function paintNoteRest37(w, h, e) {
  const [c, g] = cv(w, h);
  paperBG(g, w, h, { base: 0xfdf3b0, dark: 0xf0e398, light: 0xfff9d0, edge: 0xe0cc80, rule: 0xd8c27a, ruleY0: 17, ruleStep: 9, seed: 11 });
  for (let x = 3; x < w - 3; x += 6) px(g, x, 1, '#b8a058', 2, 2);
  txt(g, 'FISH', 4, 5, { font: 'bold', color: INK });
  icon(g, 'fish', w - 17, 2);
  const tally = (y, n, col) => {
    let x = 5;
    for (let i = 0; i < Math.min(n, 15); i++) {
      const k = i % 5;
      if (k < 4) px(g, x + k * 2, y, col, 1, 6); else { for (let q = 0; q < 9; q++) px(g, x - 1 + q, y + 4 - Math.round(q * 0.45), col); x += 11; }
      if (x > w - 10) break;
    }
  };
  tally(16, e?.eaten || 0, RED);
  tally(24, e?.born || 0, GREEN);
  if (h < 44) return c; // a small window: the tallies are enough
  // the pond: a wobbly hand loop and its fish
  const cx = w >> 1, cy = Math.max(37, h - 9), rx = (w >> 1) - 7;
  const shore = [3, 6, 8, 9, 10, 10, 10, 9, 8, 6, 3]; // hand-typed half-widths per row, as a fraction of rx (/10)
  shore.forEach((q, j) => { const hw = Math.round((q / 10) * rx), y = cy - 5 + j; px(g, cx - hw, y, '#3a7ab8', hw * 2, 1); px(g, cx - hw, y, PENCIL); px(g, cx + hw - 1, y, PENCIL); });
  px(g, cx - Math.round(0.3 * rx), cy - 5, PENCIL, Math.round(0.6 * rx), 1); px(g, cx - Math.round(0.3 * rx), cy + 5, PENCIL, Math.round(0.6 * rx), 1);
  const nf = Math.min(4, Math.max(1, Math.round((e?.fish || 0) / 12)));
  for (let i = 0; i < nf; i++) { const fx = cx - rx + 8 + Math.round((i + 0.5) * ((rx * 2 - 16) / nf)), fy = cy - 2 + (i % 2) * 3; px(g, fx, fy, '#f0a040', 3, 2); px(g, fx + 3, fy - 1, '#f0a040', 1, 1); px(g, fx + 3, fy + 2, '#f0a040', 1, 1); px(g, fx, fy, '#2a1a10'); }
  return c;
}
/** [v38 v38desk] the reviews clipboard's sheet at rest: REVIEWS in the bold caps, the day's stars, then each letter as a
 *  little airmail strip with its stars, a bear stamp and pencil scribbles in its ink (green good, red bad) */
export function paintMailRest37(w, h, e, list, filed = true) { // [v38 v38desk] r3 filed: once he has dealt with one
  const [c, g] = cv(w, h);
  paperBG(g, w, h, { base: 0xf6f0e0, dark: 0xe8dfc8, light: 0xfdf9ee, edge: 0xd8ccae, seed: 7 });
  txt(g, 'REVIEWS', 5, 6, { font: 'bold', color: RED });
  starsM(g, 5, 17, e?.r1 ?? 0);
  if (w >= 80) txt(g, (e?.r1 ?? 0).toFixed(1), w - 4, 17, { font: 'bold', color: INK, align: 'right' });
  penLine(g, 4, 26, w - 4, PENCIL, 2);
  let y = 29;
  if (!list.length) {
    const ex = (w >> 1) - 12, ey = y + 8; // an empty envelope, flap open, a cobweb strand
    px(g, ex, ey, '#c8b088', 24, 15); px(g, ex + 1, ey + 1, '#e8d4a4', 22, 13);
    for (let i = 0; i < 12; i++) { px(g, ex + i, ey + Math.round(i * 0.55), '#a88c5c'); px(g, ex + 23 - i, ey + Math.round(i * 0.55), '#a88c5c'); }
    scribble(g, 8, ey + 20, w - 16, PENCIL, 3);
    y = ey + 26; // [v38 v38desk] r3: and the FILED stamp below
  }
  for (const it of list) {
    const lh = 15;
    if (y + lh > h - 3) break;
    const [b, , l, ed] = LETTER_PAPER[it.i % 3];
    const hex = (v) => '#' + v.toString(16).padStart(6, '0');
    px(g, 5, y + 1, '#d8ccae', w - 9, lh); px(g, 4, y, hex(ed), w - 9, lh); px(g, 5, y + 1, hex(b), w - 11, lh - 2); px(g, 5, y + 1, hex(l), w - 11, 1);
    for (let j = 1; j < lh - 1; j++) px(g, 5, y + j, (j >> 1) % 2 ? '#c84040' : '#3a5aa8', 2, 1);
    const sN = it.r.s || 0;
    for (let k = 0; k < 5; k++) { const sx = 9 + k * 4, on = k < sN; px(g, sx + 1, y + 3, on ? '#f0b828' : '#c8bca0'); px(g, sx, y + 4, on ? '#f0b828' : '#c8bca0', 3, 1); px(g, sx, y + 5, on ? '#a86a10' : '#a89c80'); px(g, sx + 2, y + 5, on ? '#a86a10' : '#a89c80'); }
    px(g, w - 13, y + 2, STAMP_BG[it.i % 3], 7, 8); px(g, w - 12, y + 4, '#8a5a30', 5, 4); px(g, w - 11, y + 5, '#2a1a10'); px(g, w - 9, y + 5, '#2a1a10');
    const col = sN >= 4 ? GREEN : sN <= 2 ? RED : INK;
    scribble(g, 9, y + 9, w - 26, col, it.i * 3 + 1); scribble(g, 9, y + 12, Math.round((w - 26) * 0.6), col, it.i * 3 + 2);
    y += lh + 2;
  }
  // [v38 v38desk] r3: the sheet's empty foot (once the letters are read) gets the red FILED stamp, struck at a slant with
  // a broken rubber edge, and a pencil waste basket with a balled-up letter in it
  if (filed && h - y >= 24) {
    const sy = y + Math.max(2, ((h - y - 22) >> 1)), sx = 7, sw = Math.min(w - 30, 46);
    for (let i = 0; i < sw; i++) {
      const dy = Math.round((i / sw) * -2);
      if (hsh(i, 1, 71) > 0.18) px(g, sx + i, sy + dy, '#c83030'); if (hsh(i, 2, 71) > 0.18) px(g, sx + i, sy + 17 + dy, '#c83030');
    }
    for (let j = 0; j < 18; j++) { if (hsh(j, 3, 71) > 0.15) px(g, sx, sy + j, '#c83030'); if (hsh(j, 4, 71) > 0.15) px(g, sx + sw - 1, sy + j - 2, '#c83030'); }
    txt(g, 'FILED', sx + (sw >> 1), sy + 4, { font: 'bold', color: '#c83030', align: 'center' });
    const bx = w - 20, by = sy + 3; // the basket: a tapered wire bin, a balled letter peeping over the rim
    for (let j = 0; j < 14; j++) { px(g, bx + (j >> 3), by + j, PENCIL); px(g, bx + 13 - (j >> 3), by + j, PENCIL); }
    px(g, bx, by, PENCIL, 14, 1); px(g, bx + 1, by + 13, PENCIL, 12, 1);
    for (let k = 3; k < 12; k += 3) for (let j = 2; j < 13; j += 2) px(g, bx + k, by + j, '#a8a4b0');
    px(g, bx + 3, by - 4, '#e8dfc8', 7, 5); px(g, bx + 3, by - 4, PENCIL, 7, 1); px(g, bx + 2, by - 3, PENCIL, 1, 3); px(g, bx + 10, by - 3, PENCIL, 1, 3);
    px(g, bx + 5, by - 2, '#a8a4b0', 2, 1); px(g, bx + 7, by - 3, '#a8a4b0', 1, 2);
  }
  return c;
}

// [v38 v38desk] r2: his sleep z's at lights out (moonlit cream letters with a plum outline, hand-placed: a small z and a big Z)
const ZZ = {
  s: ['#####', '...#.', '..#..', '.#...', '#####'],
  b: ['#######', '#....##', '....##.', '...##..', '..##...', '.##...#', '#######'],
};
export function paintZzz(big) {
  const rows = ZZ[big ? 'b' : 's'], w = rows[0].length + 2, h = rows.length + 2;
  const [c, g] = cv(w, h);
  const at = (x, y) => rows[y]?.[x] === '#';
  for (let y = -1; y <= rows.length; y++) for (let x = -1; x <= rows[0].length; x++) {
    if (at(x, y)) { px(g, x + 1, y + 1, y < 1 ? '#ffffff' : y >= rows.length - 1 ? '#a8b4f0' : '#dfe4ff'); continue; }
    if (at(x - 1, y) || at(x + 1, y) || at(x, y - 1) || at(x, y + 1)) px(g, x + 1, y + 1, '#1a1430');
  }
  return c;
}

// [v38 v38desk] r2: the hover name as a little paper tag on a string, tied to the prop under it (script, 16 px caps at 1280)
export function paintHoverTag(text) {
  const tw0 = tw(text, 'script'), W = tw0 + 15, Hh = 18, tail = 4;
  const [c, g] = cv(W, Hh + tail);
  const O = '#2a1408', cut = (x, y) => (x + y < 3) || (x + (Hh - 1 - y) < 3); // clipped left corners, a luggage tag
  for (let y = 0; y < Hh; y++) for (let x = 0; x < W; x++) {
    if (cut(x, y)) continue;
    const edge = y === 0 || y === Hh - 1 || x === W - 1 || cut(x - 1, y) || x === 0;
    const col = edge ? O : y === 1 ? '#fff4d8' : y >= Hh - 3 ? '#d4b886' : x >= W - 2 ? '#dcc294' : '#f2e0b4';
    px(g, x, y, col);
  }
  for (const [x, y] of [[4, 2], [9, 1], [W - 6, 2], [W - 12, Hh - 4], [7, Hh - 5]]) if (x > 2 && x < W - 2) px(g, x, y, '#e4cc98'); // paper fibre flecks
  const hy = (Hh >> 1) - 2;
  px(g, 3, hy, '#8a6a3a', 4, 4); px(g, 4, hy + 1, '#3a2418', 2, 2); px(g, 3, hy, '#c8a060'); // the eyelet
  txt(g, text, 9, 5, { color: '#23305a' });
  const sx = W >> 1; px(g, sx, Hh, '#3a2418', 1, tail); px(g, sx - 1, Hh + tail - 1, '#3a2418', 3, 1); // the string, down to the prop
  return c;
}

// [v38 v38desk] r2: the moon shaft through the window at lights out, on the desk top: a hard two-step band running from the
// window (top right) down across the desk to the left, its edges a fine 2 x 2 dither (never a coarse checker)
export function paintMoonShaft(w, h) {
  const [c, g] = cv(w, h);
  const B = [[0, 2], [3, 1]]; // 2 x 2 Bayer
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const u = x / w + (y / h) * 0.55; // a band slanting down to the left
    const d = Math.abs(u - 0.78) * 2.2; // 0 at the band's spine
    const t = B[y & 1][x & 1] / 4;
    const a = d < 0.16 ? 0.24 : d < 0.3 ? 0.13 : d < 0.36 && t < 0.5 ? 0.13 : d < 0.42 && t < 0.25 ? 0.13 : 0;
    if (a) { g.fillStyle = `rgba(196,212,255,${a})`; g.fillRect(x, y, 1, 1); }
  }
  return c;
}

/** [v38 v38desk] r2: Reynard's trophy on top of the 386 (it breaks up the bare hood and he can show it off): a gold fish
 *  leaping off a turned brass cup on a walnut plinth with a little brass plate. Hand-typed side profile, two voxels thick,
 *  lit from the upper left; origin = the plinth's bottom centre. */
const TROPHY_FISH = [ // [v38 v38desk] r3 redrawn side-on: x right, rows top -> bottom. # body, e eye, m mouth, g gill, f fin,
  // t tail (a clear fork). Facing left, leaping off the cup (it read as a gold teddy).
  '......##..........',
  '.....####......##.',
  '...#########..###.',
  '..#e###g#####.##..',
  '.m#####g#######...',
  '..####g#######.##.',
  '...#########..###.',
  '.....#####.....##.',
  '......f...........',
];
const SILVER = ['#2a3048', '#5a6484', '#8a96b8', '#c0cae0', '#f4f8ff'];
export function trophyModel() { // [v38 v38desk] r3: a silver fish leaping off a two-handled gold cup on a walnut plinth
  const v = new VoxelModel();
  const WD = ['#3a2010', '#5a3418', '#7a4a24', '#9a6434'];
  for (let x = -5; x <= 5; x++) for (let z = -3; z <= 3; z++) for (let y = 0; y < 3; y++) {
    if ((Math.abs(x) === 5 && Math.abs(z) === 3) || (y === 2 && (Math.abs(x) === 5 || Math.abs(z) === 3))) continue;
    v.set(x, y, z, H(y === 0 ? WD[0] : y === 2 ? (x < 0 ? WD[3] : WD[2]) : z === 3 ? (x < 0 ? WD[2] : WD[1]) : WD[1]));
  }
  for (let x = -2; x <= 2; x++) v.set(x, 1, 4, H(x === -2 ? BRASS[4] : x === 2 ? BRASS[1] : BRASS[3])); // the plate
  // the cup: a foot, a stem, a knop, then the bowl flaring to its rim (lit from the upper left, a hand-placed shine)
  lathe(v, [2, 1, 2, 2, 3, 3, 4, 4], (x, y, z, r, edge, i) => {
    if (i === 6 && x === -3 && z === 2) return BRASS[4];
    if (i === 5 && x === -2 && z === 2) return BRASS[4];
    if (i === 7 && edge) return x < 1 ? BRASS[4] : BRASS[2]; // the rim
    return BRASS[clamp(rampAt(5, x, z, r, 61 + i, false), 1, 3)];
  }, { y0: 3 });
  for (const sx of [-1, 1]) for (const [x, y] of [[4, 6], [5, 7], [6, 8], [6, 9], [5, 10]]) v.set(sx * x, y, 0, H(sx < 0 ? BRASS[3] : BRASS[1])); // two ear handles
  const F = TROPHY_FISH, rows = F.length, isF = (a, b) => F[b]?.[a] && F[b][a] !== '.';
  F.forEach((row, j) => [...row].forEach((ch, i) => {
    if (ch === '.') return;
    const x = i - 8, y = 11 + (rows - 1 - j);
    const zs = [0]; // one voxel thick: a crisp side-on silhouette (three deep it read as a lump from above)
    for (const z of zs) {
      const up = !isF(i, j - 1), dn = !isF(i, j + 1);
      let c;
      if (ch === 'e') c = '#14101c';
      else if (ch === 'm') c = SILVER[0];
      else if (ch === 'g') c = SILVER[1];
      else if (i >= 14 || j <= 1 || j >= 7) c = up ? SILVER[3] : SILVER[2]; // tail and fins: flat, a tone down
      else c = up ? SILVER[4] : dn ? SILVER[1] : j <= 3 ? SILVER[3] : SILVER[2];
      if (ch === '#' && j === 4 && i % 3 === 0 && i > 8 && i < 13) c = SILVER[1]; // a row of scale marks
      v.set(x, y, z, H(c));
    }
  }));
  v.set(-4, 16, 0, H('#ffffff')); // the eye's glint, just behind the dark eye
  return v;
}
