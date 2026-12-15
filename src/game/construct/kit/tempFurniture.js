// [v34 build] TEMP furniture stand-ins (until painted models exist: the paint helper's kit has a
// table and a chair; beds, shelves, lamps, rugs, counters, stoves, sofas, tubs... are TEMP for now).
// Hand-placed voxels on the facility model kit (src/entities/extra/facilityModels.js): coarse 0.1
// and fine 0.05 voxels, root at the ground centre of the footprint, front = +Z, 1 tile = 1 unit.
// Indoor pieces: no grass tufts. Three colour variants each (seed % 3).
import { P, defineModels, rbox, ball, log, pix, fw, toneOf } from '../../../entities/extra/facilityModels.js';
import { shade, mix } from '../../../core/voxel.js';
import { hash3 } from '../../../core/rng.js';

const PI = Math.PI;
const { WOOD, WOOD_D, WOOD_M, WOOD_L, HONEY, BARK, LOG_END, LEAF, RED, WHITE, CREAM, PAPER, IRON, IRON_L, BRASS, BRASS_D, BRASS_L, FLAME, METAL, METAL_L, CHROME } = P;
const h3 = (x, y, z, s = 0) => hash3(x * 7 + s * 31, y * 13 - s * 17, z * 5 + s * 3);
const PLAID = [[0xc83a2a, 0x2a2a2a, 0xa82a22, 0xe86a4a], [0x2f6a4a, 0x1e3668, 0x24553a, 0xf2c230], [0xd8a030, 0x6a3a22, 0xb8862a, 0xf6e6c8]];
const QUILT = [[0xd9529b, 0xf2c230, 0x5a9ad8, 0xf6f2ea, 0x6aae4a], [0x3a6ac0, 0xf6e6c8, 0xc83a3a, 0x8ac0e8, 0xf2c230], [0x4a9a5a, 0xf07a4a, 0xf6f2ea, 0xa8d878, 0x9a86ea]];
const VELVET = [0x8a1a3a, 0x2a6a4a, 0x2a3a8a];
const plaid = (K, a, b) => (a % 4 === 0 || b % 4 === 0 ? K[1] : (a + b) % 4 === 2 ? K[3] : (a + b) & 1 ? K[0] : K[2]);
const pineTop = (x, z) => (x % 5 === 4 ? HONEY[1] : HONEY[(Math.floor(x / 5) + 3) % 3]);

// turned leg: 2x2 fine with a bead (fine coords, from y0 to y1)
function leg(f, x, z, y0, y1, col = WOOD_D) {
  for (let y = y0; y <= y1; y++) {
    const bead = (y - y0) % 7 === 3;
    f.box(x - (bead ? 1 : 0), y, z - (bead ? 1 : 0), x + 1 + (bead ? 1 : 0), y, z + 1 + (bead ? 1 : 0), bead ? shade(col, 1.15) : col);
  }
}

// ================================================================ DINING TABLE (1x1)
function cx_table(d, rnd, v) {
  const { f, gf } = d;
  const RUN = [[0xd23a2e, 0xf6f2ea], [0x3a6ac0, 0xf6f2ea], [0x4a9a5a, 0xf6e6c8]][v];
  f.box(-9, 15, -9, 8, 15, 8, (x, y, z) => (x === -9 || x === 8 || z === -9 || z === 8 ? WOOD_L : pineTop(z + 9, x)));
  f.box(-9, 14, -9, 8, 14, 8, WOOD_M);
  f.box(-8, 12, -8, 7, 13, 7, (x, y, z) => (x === -8 || x === 7 || z === -8 || z === 7 ? WOOD_M : null));
  for (const [x, z] of [[-8, -8], [6, -8], [-8, 6], [6, 6]]) leg(f, x, z, 0, 11);
  // gingham runner, hanging over both ends
  f.box(-10, 16, -3, 9, 16, 2, (x, y, z) => (((x >> 1) + (z >> 1)) & 1 ? RUN[0] : RUN[1]));
  for (const x of [-10, 9]) f.box(x, 12, -3, x, 15, 2, (xx, y, z) => (((y >> 1) + (z >> 1)) & 1 ? RUN[0] : RUN[1]));
  // brass candlestick + flame, a pie, a mug
  f.box(-1, 17, -1, 0, 17, 0, BRASS); f.set(-1, 18, -1, BRASS_D); f.box(-1, 19, -1, -1, 22, -1, 0xf6eedc);
  const fl = d.part({ pivot: fw(-1, 23, -1), anim: 'flicker', speed: 1.4 });
  fl.gf.set(-1, 23, -1, FLAME[0]); fl.gf.set(-1, 24, -1, FLAME[1]);
  for (let x = 3; x <= 7; x++) for (let z = -7; z <= -3; z++) {
    const r = Math.hypot(x - 5, z + 5);
    if (r > 2.6) continue;
    f.set(x, 16, z, WHITE);
    f.set(x, 17, z, r > 1.8 ? 0xd8a050 : (x + z) & 1 ? 0xc88440 : 0xe8b868);
  }
  f.set(5, 18, -5, 0xa82a5a);
  f.box(-7, 16, 4, -6, 18, 5, 0x5a9ad8); f.set(-5, 17, 5, 0x5a9ad8); f.set(-7, 18, 4, 0x3a2414);
  void gf; void rnd;
}

// ================================================================ LADDERBACK CHAIR (1x1)
function cx_chair(d, rnd, v) {
  const { f } = d;
  const CUSH = [0xc83a3a, 0x3a6ac0, 0x4a9a5a][v];
  for (const [x, z] of [[-6, -6], [5, -6], [-6, 5], [5, 5]]) f.box(x, 0, z, x, 8, z, WOOD_D);
  f.box(-6, 3, -6, 5, 3, -6, WOOD_M); f.box(-6, 3, 5, 5, 3, 5, WOOD_M);
  // woven rush seat
  f.box(-6, 9, -6, 5, 9, 5, (x, y, z) => ((x + 6) % 3 === 0 || (z + 6) % 3 === 0 ? 0xb89048 : 0xd8b060));
  rbox(f, -5, 4, 10, 11, -5, 4, 1.2, (x, y, z) => (y === 11 && (x + z) % 5 === 0 ? shade(CUSH, 1.2) : CUSH));
  // ladder back: tall rear posts with finials, three curved slats
  for (const x of [-6, 5]) { f.box(x, 9, -6, x, 27, -6, WOOD_D); f.set(x, 28, -6, WOOD_L); }
  for (const y of [14, 19, 24]) f.box(-5, y, -7, 4, y + 1, -7, (x) => (Math.abs(x + 0.5) < 3 ? HONEY[0] : HONEY[2]));
  f.box(-5, 26, -6, 4, 27, -6, HONEY[1]);
  pix(f, ['#.#', '###', '.#.'], -2, 27, -5, { '#': RED });
  void rnd;
}

// ================================================================ COUNTER (1x1)
function cx_counter(d, rnd, v) {
  const { f, glass } = d;
  const TOP = [[0xd4a46a, 0xc0905a], [0xeeeae2, 0xc8c4bc], [0x2f6a4a, 0x24553a]][v];
  // panelled body
  f.box(-10, 0, -8, 9, 17, 7, (x, y, z) => {
    if (y <= 1) return WOOD_D;
    const panel = z === 7 && ((x + 10) % 10 === 0 || (x + 10) % 10 === 9 || y === 2 || y === 16);
    return z === 7 ? (panel ? WOOD_M : y % 5 === 0 ? HONEY[1] : HONEY[0]) : HONEY[2];
  });
  f.box(-10, 18, -9, 9, 19, 8, (x, y, z) => (y === 19 ? (h3(x, z, 1) < 0.08 ? TOP[1] : TOP[0]) : TOP[1]));
  // service bell
  f.box(-7, 20, 2, -5, 20, 4, BRASS_D); f.box(-7, 21, 2, -5, 21, 4, BRASS); f.set(-6, 22, 3, BRASS_L); f.set(-6, 23, 3, BRASS);
  if (v === 1) {
    // a pie under a glass cloche
    for (let x = 0; x <= 6; x++) for (let z = -6; z <= 0; z++) { const r = Math.hypot(x - 3, z + 3); if (r <= 3.2) f.set(x, 20, z, r > 2.2 ? 0xd8a050 : 0xa82a5a); }
    for (let y = 20; y <= 25; y++) for (let x = -1; x <= 7; x++) for (let z = -7; z <= 1; z++) { const r = Math.hypot(x - 3, z + 3); const R = 4.4 - Math.max(0, y - 23) * 1.2; if (r <= R && r > R - 1.1) glass.set(x, y, z, (x + y) % 5 ? 0xd8f0f4 : 0xffffff); }
  } else {
    // a brass till
    f.box(1, 20, -6, 7, 24, -1, (x, y) => (y === 24 ? BRASS_L : (x + y) % 3 ? BRASS : BRASS_D));
    f.box(2, 25, -6, 6, 27, -5, BRASS); f.box(2, 25, -4, 6, 25, -2, 0x2a2a2a);
    for (let x = 2; x <= 6; x += 2) f.set(x, 24, 0, WHITE);
  }
  void rnd;
}

// ================================================================ WOOD STOVE (1x1)
function cx_stove(d, rnd, v) {
  const { f, gf } = d;
  const KET = [0x3a6ac0, 0xc83a3a, 0x4a9a5a][v];
  for (const [x, z] of [[-7, -5], [6, -5], [-7, 4], [6, 4]]) { f.box(x, 0, z, x, 2, z, IRON); f.set(x + (x < 0 ? -1 : 1), 0, z, IRON); }
  f.box(-7, 3, -5, 6, 17, 4, (x, y, z) => (y === 3 || y === 17 || x === -7 || x === 6 ? IRON_L : (x + y) % 6 === 0 ? 0x2e2e36 : IRON));
  f.box(-8, 18, -6, 7, 18, 5, IRON_L);
  for (const [cx0, cz0] of [[-3, -1], [3, -1]]) for (let x = -2; x <= 1; x++) for (let z = -2; z <= 1; z++) if (Math.abs(x + 0.5) + Math.abs(z + 0.5) >= 2) f.set(cx0 + x, 19, cz0 + z, 0x2a2a32);
  // fire door with a glowing window
  f.box(-5, 5, 5, 4, 13, 5, 0x2e2e36);
  f.box(-5, 5, 6, 4, 5, 6, BRASS); f.box(-5, 13, 6, 4, 13, 6, BRASS); f.set(3, 9, 6, BRASS_L);
  const fire = d.part({ pivot: fw(0, 7, 5), anim: 'flicker', speed: 1.1 });
  for (let x = -3; x <= 2; x++) for (let y = 7; y <= 11; y++) if (h3(x, y, 1) < 0.95 - (y - 7) * 0.16) fire.gf.set(x, y, 6, y <= 8 ? FLAME[0] : h3(x, y, 2) < 0.5 ? FLAME[1] : FLAME[2]);
  // stovepipe up to the ceiling
  f.box(-1, 19, -5, 1, 34, -3, (x, y) => (y % 8 === 0 ? IRON_L : IRON));
  f.box(-2, 35, -6, 2, 35, -2, IRON_L);
  // enamel kettle
  rbox(f, 1, 5, 19, 22, -2, 2, 1.4, KET); f.box(2, 23, -1, 4, 23, 1, shade(KET, 0.8)); f.box(6, 20, 0, 7, 21, 0, KET);
  f.box(2, 24, 0, 4, 24, 0, IRON);
  const steam = d.part({ pivot: fw(7, 23, 0), anim: 'float', period: 2.6, rise: 0.35 });
  steam.gf.set(7, 23, 0, 0xf4f8ff); steam.gf.set(8, 24, 0, 0xe8eef8);
  void gf; void rnd;
}

// ================================================================ QUILT BED (1x2, long along Z)
function cx_bed(d, rnd, v) {
  const { f } = d;
  const Q = QUILT[v];
  // frame
  f.box(-9, 2, -19, 8, 6, 18, (x, y, z) => (y === 6 ? WOOD_L : HONEY[(z + 40) % 3]));
  for (const [x, z] of [[-9, -19], [8, -19], [-9, 18], [8, 18]]) f.box(x, 0, z, x, 1, z, WOOD_D);
  // headboard (back, -Z) with a carved heart, footboard
  f.box(-10, 0, -20, 9, 22, -19, (x, y) => (y >= 21 ? WOOD_L : (x + 10) % 5 === 0 ? WOOD_M : HONEY[1]));
  for (let x = -10; x <= 9; x++) f.set(x, 23 + (Math.abs(x + 0.5) < 6 ? 1 : 0), -20, WOOD_L);
  pix(f, ['##.##', '#####', '.###.', '..#..'], -2, 19, -18, { '#': RED });
  f.box(-10, 0, 18, 9, 11, 19, (x, y) => (y === 11 ? WOOD_L : (x + 10) % 5 === 0 ? WOOD_M : HONEY[1]));
  // mattress, pillow, patchwork quilt with a folded-down sheet
  f.box(-8, 7, -18, 7, 8, 17, 0xf4f0e4);
  rbox(f, -7, 6, 9, 11, -18, -13, 1.5, WHITE);
  f.box(-9, 9, -10, 8, 10, 17, (x, y, z) => (y === 9 && (x === -9 || x === 8) ? shade(Q[0], 0.85) : Q[(Math.floor((x + 9) / 4) + Math.floor((z + 10) / 4) * 2) % 5]));
  f.box(-9, 11, -10, 8, 11, -9, WHITE);
  for (const x of [-9, 8]) f.box(x, 3, -10, x, 8, 17, (xx, y, z) => Q[(Math.floor((z + 10) / 4) + y) % 5]);
  // a little teddy on the pillow
  ball(f, 2.5, 13.5, -15.5, 1.8, 0x9a6230); ball(f, 2.5, 16.2, -15.5, 1.3, 0xa86d38);
  f.set(1, 17, -16, 0x9a6230); f.set(3, 17, -16, 0x9a6230); f.set(2, 16, -14, 0x2a1a14);
  void rnd;
}

// ================================================================ BOOKSHELF (1x1, against the back)
function cx_shelf(d, rnd, v) {
  const { f } = d;
  const BODY = [WOOD_M, 0x6e341e, 0x4a6a8a][v];
  f.box(-10, 0, -10, 9, 37, -3, (x, y, z) => (z === -10 ? shade(BODY, 0.8) : BODY));
  f.box(-9, 1, -9, 8, 35, -3, null);
  const COLS = [0xc8402a, 0x3a6aa8, 0x5aae3c, 0xe8c050, 0x8a6ac8, 0xf4e8c8, 0xd87a3a, 0x2a5a4a];
  for (let r = 0; r < 4; r++) {
    const y = 1 + r * 9;
    if (r) f.box(-9, y - 1, -9, 8, y - 1, -3, shade(BODY, 1.15));
    let x = -9;
    while (x <= 8) {
      const kind = h3(x, r, v);
      if (kind < 0.1 && r === 1) { // a jar
        f.box(x, y, -7, x + 2, y + 3, -5, 0xe8a028); f.box(x, y + 4, -7, x + 2, y + 4, -5, RED); x += 4; continue;
      }
      if (kind < 0.16) { x += 2; continue; } // a gap
      const w = 1 + (kind > 0.8 ? 1 : 0), hgt = 5 + Math.floor(h3(x, r, 3) * 3);
      const c = COLS[Math.floor(h3(x, r, 5) * COLS.length)];
      const lean = kind > 0.94 && x < 7;
      f.box(x, y, -8, x + w - 1, y + hgt - 1, -4, (xx, yy) => (yy === y + hgt - 2 ? shade(c, 1.25) : c));
      if (lean) { f.box(x, y + hgt - 1, -8, x, y + hgt - 1, -4, null); }
      x += w;
    }
  }
  // a fern and a tiny Reynard bust on top
  f.box(-8, 38, -8, -5, 40, -5, 0xc86a3a);
  for (const [x, y, z] of [[-7, 41, -7], [-9, 42, -7], [-4, 42, -6], [-6, 43, -8], [-8, 43, -5], [-5, 41, -5]]) f.set(x, y, z, LEAF[(x + z + 8) & 3]);
  f.box(3, 38, -7, 5, 38, -5, 0x2a2a2a); f.box(3, 39, -7, 5, 41, -5, 0xe0662a); f.set(4, 40, -4, 0xf6e6c8); f.box(3, 42, -7, 5, 42, -5, 0x1a1a1e); f.box(4, 43, -7, 4, 44, -6, 0x1a1a1e);
  void rnd;
}

// ================================================================ FLOOR LAMP (1x1)
function cx_lamp(d, rnd, v) {
  const { f } = d;
  const SH = [[0xf8d890, 0xd8a040], [0x8ad0a8, 0x4a9a6a], [0xf4a8b8, 0xc86a80]][v];
  for (let x = -4; x <= 3; x++) for (let z = -4; z <= 3; z++) if (Math.hypot(x + 0.5, z + 0.5) <= 3.8) f.set(x, 0, z, Math.hypot(x + 0.5, z + 0.5) > 3 ? BRASS_D : BRASS);
  f.box(-1, 1, -1, 0, 26, 0, (x, y) => (y % 9 === 4 ? BRASS_L : BRASS));
  const glow = d.part({ pivot: fw(0, 28, 0), anim: 'flicker', speed: 0.4 });
  glow.gf.box(-1, 27, -1, 0, 28, 0, 0xfff4c0);
  for (let y = 0; y < 8; y++) {
    const r = 6.5 - y * 0.45;
    for (let x = -7; x <= 6; x++) for (let z = -7; z <= 6; z++) {
      const q = Math.hypot(x + 0.5, z + 0.5);
      if (q > r || q < r - 1.2) continue;
      f.set(x, 28 + y, z, y === 0 ? SH[1] : (Math.round(Math.atan2(z + 0.5, x + 0.5) * 3) & 1) ? SH[0] : shade(SH[0], 0.9));
    }
  }
  for (let x = -7; x <= 6; x += 2) for (const z of [-7, 6]) f.set(x, 27, z, SH[1]); // fringe
  void rnd;
}

// ================================================================ BRAIDED RUG (2x1, flat)
function cx_rug(d, rnd, v) {
  const { f } = d;
  const R = [[0xc83a3a, 0xf2c230, 0x3a6ac0, 0xf6e6c8], [0x4a9a5a, 0xe8d8a8, 0x8a5a30, 0xd88a3a], [0x9a86ea, 0xf06a8a, 0xf6f2ea, 0x5a9ad8]][v];
  for (let x = -19; x <= 18; x++) for (let z = -9; z <= 8; z++) {
    const q = Math.hypot((x + 0.5) / 18.5, (z + 0.5) / 9);
    if (q > 1) continue;
    const ring = Math.floor(q * 7);
    const braid = (x + z + ring) % 3 === 0;
    f.set(x, 0, z, braid ? shade(R[ring % 4], 0.82) : R[ring % 4]);
  }
  void rnd;
}

// ================================================================ PLAID SOFA (2x1)
function cx_sofa(d, rnd, v) {
  const { f } = d;
  const K = PLAID[v];
  const pl = (x, y, z) => plaid(K, x + 40, (y + z) + 40);
  for (const x of [-18, 17]) for (const z of [-7, 6]) f.box(x, 0, z, x, 2, z, WOOD_D);
  rbox(f, -19, 18, 3, 9, -8, 7, 1.5, pl); // base
  rbox(f, -19, 18, 8, 22, -9, -4, 2, pl); // back
  for (const x0 of [-20, 15]) rbox(f, x0, x0 + 4, 3, 15, -8, 7, 1.6, pl); // arms
  for (const x0 of [-15, 0]) rbox(f, x0, x0 + 14, 10, 12, -4, 6, 1.4, (x, y, z) => (y === 12 && (x + z) % 7 === 0 ? shade(K[0], 1.18) : K[0])); // cushions
  rbox(f, -15, -10, 12, 18, -4, -1, 1.5, K[3]); rbox(f, 10, 15, 12, 18, -4, -1, 1.5, CREAM); // throw pillows
  void rnd;
}

// ================================================================ WINGBACK CHAIR (1x1)
function cx_armchair(d, rnd, v) {
  const { f } = d;
  const C = VELVET[v];
  const vel = (x, y, z) => (h3(x, y, z) < 0.12 ? shade(C, 1.15) : C);
  for (const [x, z] of [[-8, -7], [7, -7], [-8, 6], [7, 6]]) f.box(x, 0, z, x, 2, z, WOOD_D);
  rbox(f, -9, 8, 3, 9, -8, 7, 1.4, vel);
  rbox(f, -9, 8, 9, 30, -9, -5, 2, vel);
  for (const x0 of [-10, 6]) { rbox(f, x0, x0 + 3, 3, 15, -8, 6, 1.4, vel); rbox(f, x0, x0 + 3, 15, 26, -9, -3, 1.5, vel); }
  rbox(f, -6, 5, 10, 12, -4, 6, 1.4, shade(C, 1.2));
  for (let y = 12; y <= 27; y += 5) for (const x of [-4, 0, 4]) f.set(x, y, -4, BRASS); // tufting buttons
  void rnd;
}

// ================================================================ POTTED FERN (1x1)
function cx_plant(d, rnd, v) {
  const { f } = d;
  const POT = [0xc86a3a, 0x5a9ad8, 0xf2e6d0][v];
  for (let y = 0; y <= 8; y++) for (let x = -5; x <= 4; x++) for (let z = -5; z <= 4; z++) {
    const r = Math.hypot(x + 0.5, z + 0.5), R = 3.2 + y * 0.16 + (y >= 7 ? 0.7 : 0);
    if (r > R) continue;
    if (y === 8 && r < R - 1.2) { f.set(x, y, z, 0x4a3020); continue; }
    f.set(x, y, z, y >= 7 ? shade(POT, 1.12) : y === 3 ? shade(POT, 0.85) : POT);
  }
  // arching fronds: each a curve out and down with little leaflets
  for (let i = 0; i < 9; i++) {
    const a = i * 0.7 + v, len = 8 + (i % 3) * 2;
    let px = 0, py = 9, pz = 0;
    for (let s = 0; s < len; s++) {
      const t = s / len;
      px = Math.cos(a) * s * 0.9; pz = Math.sin(a) * s * 0.9; py = 9 + s * 1.3 - t * t * len * 1.6;
      const c = LEAF[(i + s) % 4];
      f.set(px, py, pz, c);
      if (s > 2 && s % 2 === 0) { f.set(px - Math.sin(a), py, pz + Math.cos(a), shade(c, 1.12)); f.set(px + Math.sin(a), py, pz - Math.cos(a), c); }
    }
  }
  void rnd;
}

// ================================================================ CLAWFOOT TUB (2x1)
function cx_tub(d, rnd, v) {
  const { f, glass } = d;
  const BODY = [0xf6f2ea, 0x8ac0e8, 0xf4a8b8][v];
  for (let x = -17; x <= 16; x++) for (let y = 4; y <= 14; y++) for (let z = -8; z <= 7; z++) {
    const ex = Math.abs(x + 0.5) / 17, ez = Math.abs(z + 0.5) / 8, ey = (y - 4) / 10;
    const k = Math.pow(ex, 4) + Math.pow(ez, 2.4) * (1 - ey * 0.3);
    if (k > 1) continue;
    const inside = Math.pow(Math.abs(x + 0.5) / 15.5, 4) + Math.pow(Math.abs(z + 0.5) / 6.5, 2.4) <= 1 && y >= 6;
    if (inside) { if (y <= 11) glass.set(x, y, z, 0x8ad8f0); continue; }
    f.set(x, y, z, y === 14 ? WHITE : h3(x, y, z) < 0.05 ? shade(BODY, 0.94) : BODY);
  }
  // brass claw feet + tap, foam, a rubber duck
  for (const [x, z] of [[-14, -5], [13, -5], [-14, 4], [13, 4]]) { f.box(x, 0, z, x + 1, 3, z + 1, BRASS); f.set(x + (x < 0 ? -1 : 2), 0, z, BRASS_D); }
  f.box(14, 15, -1, 15, 18, 0, BRASS); f.box(11, 18, -1, 14, 18, 0, BRASS_L); f.set(11, 17, -1, BRASS);
  for (let i = 0; i < 26; i++) { const x = -13 + Math.floor(h3(i, 1, v) * 26), z = -6 + Math.floor(h3(i, 2, v) * 12); ball(f, x + 0.5, 12.5, z + 0.5, 1 + h3(i, 3, v) * 1.2, WHITE); }
  const duck = d.part({ pivot: fw(-4, 13, 1), anim: 'bob', amp: 0.015, speed: 2 });
  duck.f.box(-6, 13, 0, -3, 14, 2, 0xf2c230); duck.f.box(-6, 15, 0, -5, 16, 1, 0xf2c230); duck.f.set(-7, 15, 0, 0xf07a2a); duck.f.set(-6, 16, 1, 0x1a1a1a);
  void rnd;
}

// ================================================================ WORKBENCH (2x1)
function cx_bench(d, rnd, v) {
  const { f } = d;
  // thick top, legs, a lower shelf of planks
  f.box(-19, 15, -8, 18, 17, 7, (x, y, z) => (y === 17 ? ((x + 40) % 6 === 0 ? HONEY[1] : h3(x, z, 2) < 0.06 ? 0x8a5a32 : HONEY[0]) : WOOD_M));
  for (const x of [-18, 16]) for (const z of [-7, 5]) f.box(x, 0, z, x + 1, 14, z + 1, WOOD_D);
  f.box(-18, 4, -7, 17, 4, 6, (x) => ((x + 40) % 4 ? HONEY[2] : HONEY[1]));
  for (let i = 0; i < 4; i++) f.box(-14 + i * 7, 5, -6 + (i % 2), -9 + i * 7, 6, -4 + (i % 2), toneOf(BARK, i, 0, 0)); // offcuts
  // pegboard with hanging tools
  f.box(-19, 18, -9, 18, 38, -9, (x, y) => ((x + y) % 3 === 0 && (x % 3 === 0) ? 0x8a6a40 : 0xc8a070));
  f.box(-12, 24, -8, -11, 33, -8, METAL_L); f.box(-14, 33, -8, -9, 34, -8, WOOD_D); // saw (handle + blade)
  for (let y = 25; y <= 32; y += 2) f.set(-10, y, -8, METAL);
  f.box(-4, 26, -8, -4, 33, -8, WOOD); f.box(-6, 33, -8, -2, 35, -8, IRON); // hammer
  f.box(3, 28, -8, 9, 28, -8, BRASS); f.box(5, 22, -8, 5, 33, -8, WOOD_D); // square
  f.box(12, 24, -8, 13, 34, -8, 0xd23a2e); f.set(12, 35, -8, METAL); // screwdriver
  // vice at the front-right, curls of shavings
  f.box(13, 18, 6, 18, 21, 8, IRON); f.box(14, 22, 7, 17, 22, 7, IRON_L); f.box(16, 19, 9, 16, 19, 11, METAL_L);
  for (const [x, z] of [[-6, 2], [-3, 4], [0, 1], [-8, 5]]) { f.set(x, 18, z, 0xf0d098); f.set(x + 1, 18, z, 0xe0c080); f.set(x, 19, z, 0xf0d098); }
  f.box(4, 18, 2, 11, 18, 3, 0xd8b070); f.box(4, 18, 1, 4, 18, 1, 0x2a2a2a); // a planed board + pencil
  void rnd;
}

// ================================================================ PAINTED DRESSER (1x1)
function cx_dresser(d, rnd, v) {
  const { f } = d;
  const B = [0x3a6aa8, 0xb84a3a, 0x3e7a44][v], FLW = [0xf6f2ea, 0xf2c230, 0xf07a8a];
  for (const [x, z] of [[-9, -9], [8, -9], [-9, -2], [8, -2]]) f.box(x, 0, z, x, 1, z, WOOD_D);
  f.box(-9, 2, -9, 8, 22, -2, (x, y, z) => (z === -2 ? B : shade(B, 0.85)));
  f.box(-10, 23, -10, 9, 23, -1, shade(B, 1.12));
  for (const [y0, y1] of [[3, 8], [10, 15], [17, 21]]) {
    f.box(-8, y0, -1, 7, y1, -1, (x, y) => (y === y0 || y === y1 || x === -8 || x === 7 ? shade(B, 0.8) : B));
    for (const x of [-5, 4]) f.set(x, Math.round((y0 + y1) / 2), 0, BRASS_L);
    // rosemaling: a little flower + scroll in the middle of each drawer
    const cy = Math.round((y0 + y1) / 2);
    for (const [dx, dy, k] of [[0, 0, 1], [-1, 0, 0], [1, 0, 0], [0, 1, 0], [0, -1, 0], [-3, 1, 2], [3, -1, 2], [-2, 1, 2], [2, -1, 2]]) if (cy + dy > y0 && cy + dy < y1) f.set(dx - 1, cy + dy, -1, FLW[k]);
  }
  // framed photo + a vase on top
  f.box(-7, 24, -8, -2, 29, -8, WOOD_D); f.box(-6, 25, -7, -3, 28, -7, (x, y) => (y >= 27 ? 0x8ac0e8 : 0x6aae4a));
  f.box(3, 24, -6, 5, 27, -4, 0xf6f2ea); f.set(4, 28, -5, LEAF[1]); f.set(3, 29, -5, 0xd9529b); f.set(5, 29, -4, 0xf2c230); f.set(4, 30, -5, 0xd9529b);
  void rnd;
}

// ================================================================ CUCKOO CLOCK STAND (1x1)
function cx_clock(d, rnd, v) {
  const { f } = d;
  const C = [WOOD_M, 0x6e341e, 0x3e5a3a][v];
  f.box(-5, 0, -6, 4, 26, -1, (x, y, z) => (y <= 1 || y === 26 ? shade(C, 0.8) : z === -1 && (x === -5 || x === 4) ? shade(C, 1.15) : C));
  f.box(-3, 4, 0, 2, 22, 0, 0x2a1a14); // pendulum window
  const pend = d.part({ pivot: fw(-1, 22, 0), anim: 'sway', axis: 'z', amp: 0.28, speed: 2.6 });
  pend.f.box(-1, 9, 1, -1, 21, 1, BRASS_D); pend.f.box(-2, 7, 1, 0, 9, 1, BRASS_L);
  // the cuckoo house: steep roof, clock face, little door + bird
  f.box(-6, 27, -7, 5, 36, 0, C);
  for (let y = 0; y < 6; y++) f.box(-7 + y, 37 + y, -8, 6 - y, 37 + y, 1, (x) => ((x + y) % 3 ? 0x6a3a22 : 0x4a2214));
  for (let x = -4; x <= 3; x++) for (let y = 28; y <= 35; y++) if (Math.hypot(x + 0.5, y - 31.5) <= 3.8) f.set(x, y, 1, Math.hypot(x + 0.5, y - 31.5) > 3 ? BRASS : CREAM);
  f.box(-1, 31, 2, -1, 34, 2, 0x2a1a14); f.box(-1, 31, 2, 1, 31, 2, 0x2a1a14);
  f.box(-1, 37, 1, 0, 39, 1, 0x2a1a14); f.set(0, 38, 2, 0xf2c230); f.set(0, 39, 2, 0x5a9ad8);
  for (const x of [-5, 4]) for (let y = 28; y <= 34; y += 3) f.set(x, y, 1, LEAF[2]);
  void rnd;
}

export const TEMP_FURNITURE_FOOTPRINTS = { cx_bed: { w: 1, d: 2 }, cx_rug: { w: 2, d: 1 }, cx_sofa: { w: 2, d: 1 }, cx_tub: { w: 2, d: 1 }, cx_bench: { w: 2, d: 1 } };
export const TEMP_FURNITURE = defineModels({
  cx_table, cx_chair, cx_counter, cx_stove, cx_bed, cx_shelf, cx_lamp, cx_rug, cx_sofa, cx_armchair, cx_plant, cx_tub, cx_bench, cx_dresser, cx_clock,
}, TEMP_FURNITURE_FOOTPRINTS);
export { log, mix, LOG_END, PAPER };
