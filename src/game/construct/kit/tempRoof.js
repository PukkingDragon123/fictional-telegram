// [v34 build] TEMP stand-in roofs (until painted gable / hip / flat roof pieces exist): one voxel
// model (0.1 voxels) per roof rectangle, origin at the rectangle's min tile corner, base y = 0 at
// the wall tops. Stepped shingle courses with staggered seams, a ridge cap, fascia boards, gable
// ends in the wall's own material with a round attic window, an optional brick chimney.
import { VoxelModel, shade, mix } from '../../../core/voxel.js';
import { hash3 } from '../../../core/rng.js';
import { P } from '../../../entities/extra/facilityModels.js';
import { ROOF_COLS, WALL_MATS } from '../../../data/construct.js';

const h3 = (x, y, z, s = 0) => hash3(x * 7 + s * 31, y * 13 - s * 17, z * 5 + s * 3);
const OH = 2; // eave overhang (voxels)
const { WOOD_D, WOOD_M, MOSS } = P;

// rise per voxel of run: steep for small rooms, gentler for wide ones (cap the ridge height)
const slopeFor = (halfVox) => Math.max(0.45, Math.min(0.8, 15 / Math.max(1, halfVox)));

/**
 * w, d: tiles. style: gable | hip | flat. col: ROOF_COLS key. wallMat: gable ends.
 * opts: { chimney: [tx, tz] tile inside the rect (local), seed }
 * -> { model: VoxelModel, peak (world units above the base) }
 */
export function roofModel(w, d, style, col, wallMat = 'planks', opts = {}) {
  const v = new VoxelModel();
  const RC = (ROOF_COLS[col] || ROOF_COLS.red).ramp;
  const W = w * 10, D = d * 10;
  const x0 = -OH, x1 = W + OH - 1, z0 = -OH, z1 = D + OH - 1;
  const seed = opts.seed || 0;
  let peak = 0;
  if (style === 'flat') {
    peak = flatRoof(v, W, D, RC, seed);
  } else {
    const alongX = style === 'hip' ? W >= D : W >= D;
    const spanA = alongX ? (z1 - z0 + 1) : (x1 - x0 + 1); // across the ridge
    const k = slopeFor(spanA / 2);
    const thatch = col === 'thatch';
    for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++) {
      const ex = Math.min(x - x0, x1 - x), ez = Math.min(z - z0, z1 - z);
      const eAcross = alongX ? ez : ex, eAlong = alongX ? ex : ez;
      const e = style === 'hip' ? Math.min(eAcross, eAlong) : eAcross;
      const top = Math.floor(e * k) + 1;
      peak = Math.max(peak, top);
      const eMax = Math.floor((spanA - 1) / 2);
      const ridge = style === 'hip' ? (eAcross >= eMax && eAlong >= eMax) || (eAcross === eAlong && e > 1) : eAcross >= eMax;
      const row = Math.floor(e / 3);
      const seam = ((alongX ? x : z) + (row % 2) * 2) % 4 === 0;
      // shingle courses: a dark shadow lip under each course, a lit butt edge above it
      const r3 = e % 3;
      let c = r3 === 0 ? RC[1] : seam && r3 === 1 ? shade(RC[0], 0.86) : r3 === 2 ? mix(RC[0], RC[2], 0.35) : RC[0];
      const hh = h3(x, Math.floor(e / 3), z, seed);
      if (r3 !== 0 && hh < 0.07) c = RC[2];
      if (!thatch && hh > 0.985) c = MOSS[(x + z) % 3];
      if (thatch) c = e % 3 === 0 ? RC[1] : hh < 0.2 ? RC[2] : hh > 0.85 ? shade(RC[0], 0.92) : RC[0];
      if (ridge) c = RC[3];
      if (e === 0) c = thatch ? RC[1] : WOOD_D; // fascia
      const thick = thatch ? 3 : 2;
      for (let y = Math.max(0, top - thick); y <= top; y++) v.set(x, y, z, y < top ? shade(c, 0.8) : c);
      if (ridge && !thatch) v.set(x, top + 1, z, shade(RC[3], 1.1));
      // gable rakes: a fascia board up the slope at both ends
      if (style === 'gable' && eAlong === 0) v.set(x, top + 1, z, WOOD_M);
    }
    if (style === 'gable') gableEnds(v, W, D, alongX, k, wallMat);
  }
  if (opts.chimney && style !== 'flat') {
    const [tx, tz] = opts.chimney;
    const cx = tx * 10 + 3, cz = tz * 10 + 3;
    let topAt = 0;
    for (let x = cx; x < cx + 4; x++) for (let z = cz; z < cz + 4; z++) {
      let t = 0; for (let y = 0; y < 60; y++) if (v.has(x, y, z)) t = y;
      topAt = Math.max(topAt, t);
    }
    const ch = Math.max(topAt + 5, peak + 3); // up past the ridge, so it shows from every side
    chimneyStack(v, cx, cz, ch);
    peak = Math.max(peak, ch);
    v.chimneyTop = [(cx + 2) * 0.1, (ch + 1) * 0.1, (cz + 2) * 0.1];
  }
  return { model: v, peak: peak * 0.1 };
}

// a brick chimney stack, 4x4 voxels from y 0 to ch (sooty mouth, a stone collar under the top)
function chimneyStack(v, cx, cz, ch) {
  for (let y = 0; y <= ch; y++) for (let x = cx; x < cx + 4; x++) for (let z = cz; z < cz + 4; z++) {
    const inner = x > cx && x < cx + 3 && z > cz && z < cz + 3;
    if (y >= ch - 1 && inner) { v.set(x, y, z, y === ch ? null : 0x1e1a1c); continue; }
    const mortar = y % 3 === 2 || ((x + z + Math.floor(y / 3)) % 4 === 0 && y % 3 !== 2);
    v.set(x, y, z, mortar ? 0xd8c8b0 : [0xb8583a, 0x9a4a30, 0xc8684a][(x + y + z) % 3]);
  }
  for (let x = cx - 1; x <= cx + 4; x++) for (let z = cz - 1; z <= cz + 4; z++) if (x === cx - 1 || x === cx + 4 || z === cz - 1 || z === cz + 4) v.set(x, ch - 2, z, 0x8a867e);
}
/** TEMP chimney alone (for the painted gable, which has none): voxels 0..3 x 0..ch x 0..3 at scale 0.1 */
export function chimneyModel(ch) {
  const v = new VoxelModel();
  chimneyStack(v, 0, 0, ch);
  return v;
}

// triangular gable walls under the two ends of a gable roof (in the wall material) + attic window
function gableEnds(v, W, D, alongX, k, wallMat) {
  const M = WALL_MATS[wallMat] || WALL_MATS.planks;
  const span = alongX ? D : W;
  for (const end of [0, (alongX ? W : D) - 1]) {
    for (let a = 0; a < span; a++) {
      const e = Math.min(a + OH, span - 1 - a + OH);
      const top = Math.floor(e * k);
      const topMid = Math.floor((span / 2 + OH) * k), wy = Math.floor(topMid * 0.42), mid = span / 2 - 0.5;
      for (let y = 0; y < top; y++) {
        const win = topMid >= 7 ? Math.hypot(a - mid, y - wy) : 99;
        let c = M.plaster ? (h3(a, y, end) < 0.08 ? M.ramp[2] : M.ramp[3]) : M.ramp[1 + ((a + (wallMat === 'logs' ? 0 : y)) % 3)];
        if (wallMat === 'logs') c = y % 3 === 0 ? 0xd2c8b0 : P.BARK[(y + a) % 3];
        if (wallMat === 'planks' || wallMat === 'birch') c = a % 3 === 0 ? M.ramp[1] : M.ramp[2 + (a % 2)];
        if (win < 1.6) c = win < 1 ? 0x3a4a5a : 0xf4ead0;
        const p = alongX ? [end, y, a] : [a, y, end];
        v.set(p[0], p[1], p[2], c);
      }
    }
  }
}

function flatRoof(v, W, D, RC, seed) {
  const x0 = -1, x1 = W, z0 = -1, z1 = D;
  // a sun-bleached plank deck (planks along X, staggered butt joints, nail pairs, knots) inside
  // a parapet in the roof colour with a lit cap
  const DECK = [0xd2a672, 0xc4965e, 0xdcb482, 0xb8884e];
  for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++) {
    const rim = x === x0 || x === x1 || z === z0 || z === z1;
    v.set(x, 0, z, WOOD_D);
    if (rim) {
      v.set(x, 1, z, RC[1]); v.set(x, 2, z, RC[0]);
      v.set(x, 3, z, (x === x0 || z === z1) ? RC[2] : (x + z) % 4 === 0 ? RC[1] : RC[0]);
      continue;
    }
    const row = Math.floor((z + 9) / 3), zr = (z + 9) % 3;
    const joint = (x + 9 + row * 7) % 13;
    let c = DECK[Math.floor(h3(row, 1, Math.floor((x + 9 + row * 7) / 13), seed) * 3)];
    if (zr === 0 || joint === 0) c = DECK[3]; // seams
    else if (zr === 1 && (joint === 1 || joint === 12)) c = 0x8a6a48; // nail heads
    else if (zr === 2 && h3(x, 2, z, seed) < 0.06) c = shade(c, 0.86); // grain flecks
    else if (zr === 1 && h3(x, 3, z, seed) < 0.03) c = 0x9a7046; // knots
    v.set(x, 1, z, c);
  }
  // a vent pipe and a potted plant on the deck
  const vx = Math.min(W - 3, 3), vz = Math.min(D - 3, 3);
  for (let y = 2; y <= 5; y++) v.box(vx, y, vz, vx + 1, y, vz + 1, y === 5 ? 0x3a3a42 : 0xa8b0b8);
  const px = Math.max(2, W - 4), pz = Math.max(2, D - 4);
  v.box(px, 2, pz, px + 1, 3, pz + 1, 0xc86a3a);
  for (const [dx, dy, dz] of [[0, 4, 0], [1, 4, 1], [0, 5, 1], [1, 5, 0], [-1, 4, 0], [2, 4, 1]]) v.set(px + dx, dy, pz + dz, P.LEAF[(dx + dz + 4) % 4]);
  return 4;
}

export { mix };
