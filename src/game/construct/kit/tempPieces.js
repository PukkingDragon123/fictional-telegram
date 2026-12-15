// [v34 build] TEMP stand-ins (until the painted construction kit lands in src/assets/models/kit/):
// walls, door and window walls, corner posts and floor tiles as hand-placed fine voxels (0.05)
// in the game's palette. Swapped out automatically by kit/index.js when a painted piece exists.
//
// Local frames (world units, 1 tile = 1):
//   wall / door / window: along X, centred on the edge (x -0.5..0.5), thickness across Z
//     (-0.1..0.1), base y = 0, height WALL_H. +Z is the "outside" face (shutters, flower box).
//   door leaf: hinge at x = 0, closed along +X, swings round Y.
//   post: centred on the vertex, base y = 0.
//   floor: one tile centred on the origin, top face at y = 0 (slab y -0.1..0).
import { VoxelModel } from '../../../core/voxel.js';
import { hash3 } from '../../../core/rng.js';
import { shade, mix } from '../../../core/voxel.js';
import { P } from '../../../entities/extra/facilityModels.js';
import { WALL_MATS, WALL_H, DOOR_H } from '../../../data/construct.js';

export const VF = 0.05;
const WV = Math.round(WALL_H / VF); // 36 fine voxels tall
const DV = Math.round(DOOR_H / VF); // 28
const h3 = (x, y, z, s = 0) => hash3(x * 7 + s * 31, y * 13 - s * 17, z * 5 + s * 3);
const { WOOD, WOOD_D, WOOD_M, WOOD_L, HONEY, BARK, BARK_D, LOG_END, LOG_RING, STONE, MOSS, IRON_L, BRASS, BRASS_L, CREAM, WHITE } = P;
const MORTAR = 0xd2c8b0;

// ------------------------------------------------------------------ wall faces
// face(mat, x, y, v) -> [colour, depth]  depth: -1 recessed (mortar, seams), 0 flush, 1 proud (trim)
function faceCol(mat, x, y, v) {
  const M = WALL_MATS[mat] || WALL_MATS.planks;
  const R = M.ramp;
  const X = x + 10; // 0..19 along the piece
  if (M.plaster) return plasterFace(R, X, y, v);
  switch (mat) {
    case 'logs': {
      const r = y % 6, L = Math.floor(y / 6);
      if (r === 0) return [h3(X, y, L) < 0.2 ? shade(MORTAR, 0.92) : MORTAR, -1]; // chinking
      const base = BARK[(L + Math.floor(h3(Math.floor(X / 5), L, 3) * 3)) % 3];
      let c = r === 1 ? shade(base, 0.82) : r >= 4 ? shade(base, 1.12) : base;
      if (h3(X, L, 7) < 0.08) c = BARK_D; // bark cracks
      if (r === 4 && h3(X, L, 9) < 0.14) c = mix(base, LOG_END, 0.5); // worn top
      return [c, r >= 2 && r <= 4 ? 1 : 0];
    }
    case 'stone': {
      const H = [6, 5, 7, 6, 6, 6];
      let y0 = 0, c = 0;
      while (c < H.length - 1 && y >= y0 + H[c]) { y0 += H[c]; c++; }
      if (y === y0 + H[c] - 1 && c < H.length - 1) return [MORTAR, -1];
      let bx = -Math.floor(h3(c, v, 1) * 6), bi = 0;
      while (bx + 5 + Math.floor(h3(c, bi, v + 2) * 5) <= X) { bx += 5 + Math.floor(h3(c, bi, v + 2) * 5); bi++; }
      const len = 5 + Math.floor(h3(c, bi, v + 2) * 5);
      if (X === bx + len - 1) return [MORTAR, -1];
      const base = R[1 + Math.floor(h3(c, bi, 5) * 4) % 4];
      let col = h3(X, y, 11) < 0.12 ? shade(base, 0.9) : h3(X, y, 12) < 0.08 ? shade(base, 1.1) : base;
      const edge = X === bx || y === y0 || y === y0 + H[c] - 2 || X === bx + len - 2;
      if (c <= 1 && h3(X, y, 13) < 0.1) col = MOSS[(X + y) % 3];
      return [edge ? shade(col, 0.92) : col, edge ? 0 : 1];
    }
    case 'brick': {
      if (y <= 2) return [STONE[(X + y) % 4], 1]; // stone plinth
      const yy = y - 3, r = yy % 3, c = Math.floor(yy / 3);
      if (r === 2) return [MORTAR, -1];
      const off = c % 2 ? 3 : 0;
      if ((X + off) % 6 === 5) return [MORTAR, -1];
      const bi = Math.floor((X + off) / 6);
      let base = R[1 + Math.floor(h3(c, bi, v) * 3)];
      if (h3(c, bi, 4) < 0.07) base = R[0];
      return [h3(X, y, 2) < 0.1 ? shade(base, 1.1) : base, 0];
    }
    case 'birch': {
      const p = X % 5, pi = Math.floor(X / 5);
      if (p === 4) return [BARK_D, -1];
      const dash = (Math.floor(h3(pi, Math.floor(y / 3), 3) * 9) === 0) || (h3(pi, y, 5) < 0.06);
      const c = dash ? 0x2e2a26 : p === 0 ? R[1] : p === 3 ? R[2] : R[3 + (h3(X, y, 1) < 0.2 ? 1 : 0)];
      return [c, p === 1 || p === 2 ? 1 : 0];
    }
    default: { // planks
      if (y <= 2) return [y === 2 ? R[3] : R[1], 1]; // skirting
      if (y >= WV - 2) return [y === WV - 2 ? R[1] : R[0], 1]; // top plate
      if (X % 4 === 0) return [R[1], -1]; // board seam
      const b = Math.floor(X / 4);
      const base = R[2 + Math.floor(h3(b, v, 1) * 3) % 3];
      if ((y === 5 || y === WV - 6) && X % 4 === 2) return [IRON_L, 0]; // nail heads
      if (h3(b, Math.floor(y / 5), 6) < 0.06 && X % 4 === 2) return [shade(base, 0.7), 0]; // knot
      return [h3(X, Math.floor(y / 4) + b * 7, 2) < 0.14 ? shade(base, 0.9) : base, 0];
    }
  }
}
function plasterFace(R, X, y, v) {
  if (y <= 3) return [y === 3 ? WOOD_L : WOOD_M, 1]; // skirting board
  if (y >= WV - 3) return [y === WV - 3 ? WOOD_M : WOOD_D, 1]; // top beam
  if (X <= 1 || X >= 18) return [X === 0 || X === 19 ? WOOD_D : WOOD_M, 1]; // half-timber studs
  if (v === 1 && Math.abs(y - 4 - (X - 2) * 1.75) < 1.3) return [WOOD_M, 1]; // brace
  if (v === 2 && (y === 18 || y === 19)) return [y === 19 ? WOOD_M : WOOD_D, 1]; // mid rail
  if (v === 0 && X >= 12 && X <= 14 && y >= 8 && y <= 10) return [(X + y) % 3 ? 0xb8583a : MORTAR, -1]; // a chip showing brick
  const h = h3(X, y, 4);
  return [h < 0.07 ? R[2] : h > 0.95 ? R[4] : R[3], 0];
}

function fillFace(v, x, y, col, depth, z0 = -2, z1 = 1) {
  if (depth < 0) { v.box(x, y, z0 + 1, x, y, z1 - 1, col); return; }
  if (depth > 0) { v.box(x, y, z0 - 1, x, y, z1 + 1, col); return; }
  v.box(x, y, z0, x, y, z1, col);
}

// ------------------------------------------------------------------ pieces
const SHUTTER = [0x4f8a44, 0x3a6aa8, 0xc8443a];
const BLOOM = [[0xd9529b, 0xffffff, 0xf2c230], [0xf07a4a, 0xf2c230, 0xffffff], [0x9a86ea, 0xf06a8a, 0xffffff]];
export const DOOR_COLS = [HONEY[0], 0xb84a3a, 0x3e7a44];

/** wall | door | window body (the door leaf is a separate piece) */
export function wallModel(kind, mat, variant = 0) {
  const v = new VoxelModel();
  const hole = kind === 'door' ? (x, y) => x >= -6 && x <= 5 && y < DV
    : kind === 'window' ? (x, y) => x >= -5 && x <= 4 && y >= 14 && y <= 27 : () => false;
  for (let x = -10; x <= 9; x++) for (let y = 0; y < WV; y++) {
    if (hole(x, y)) continue;
    const [c, d] = faceCol(mat, x, y, variant);
    fillFace(v, x, y, c, d);
  }
  const TRIM = WALL_MATS[mat]?.plaster ? WOOD_M : mat === 'stone' || mat === 'brick' ? WOOD_D : shade(WOOD_D, 0.9);
  if (kind === 'door') {
    // chunky frame + lintel with a keystone, a stone step outside
    for (let y = 0; y <= DV + 1; y++) for (const x of [-8, -7, 6, 7]) v.box(x, y, -3, x, y, 2, (x === -8 || x === 7) ? shade(TRIM, 0.85) : TRIM);
    v.box(-8, DV, -3, 7, DV + 1, 2, (x, y) => (y === DV + 1 ? shade(TRIM, 1.15) : TRIM));
    v.box(-2, DV, 3, 1, DV + 2, 3, TRIM);
    v.box(-7, 0, 2, 6, 0, 5, (x, y, z) => STONE[(x + z * 3) & 3]);
    v.box(-6, 0, -1, 5, 0, 0, shade(TRIM, 0.7)); // threshold
  } else if (kind === 'window') {
    const FR = 0xf4ead0;
    for (let x = -6; x <= 5; x++) for (let y = 13; y <= 28; y++) {
      if (x >= -5 && x <= 4 && y >= 14 && y <= 27) continue;
      v.box(x, y, -3, x, y, 2, y === 28 ? shade(FR, 1.04) : FR);
    }
    // mullions
    for (let y = 14; y <= 27; y++) v.set(-1, y, 0, FR), v.set(-1, y, -1, FR);
    for (let x = -5; x <= 4; x++) v.set(x, 21, 0, FR), v.set(x, 21, -1, FR);
    // sill (outside), flower box, shutters
    v.box(-7, 12, -3, 6, 12, 4, (x, y, z) => (z >= 3 ? shade(FR, 0.92) : FR));
    v.box(-6, 9, 3, 5, 11, 5, (x, y, z) => (y === 11 ? WOOD_M : (x + y) % 4 ? WOOD : WOOD_D));
    const B = BLOOM[variant % 3];
    for (let x = -6; x <= 5; x++) {
      const hgt = 1 + Math.floor(h3(x, variant, 3) * 3);
      for (let y = 12; y < 12 + hgt; y++) v.set(x, y, 4 + (x & 1 ? 0 : -1) + 1, P.LEAF[(x + y) & 3]);
      if (h3(x, variant, 9) < 0.55) v.set(x, 12 + hgt, 4 + (x & 1 ? 0 : -1) + 1, B[Math.floor(h3(x, 1, variant) * 3)]);
    }
    const S = SHUTTER[variant % 3];
    for (const x0 of [-10, 6]) for (let x = x0; x < x0 + 4; x++) for (let y = 13; y <= 28; y++) {
      v.set(x, y, 2, (y - 13) % 3 === 0 ? shade(S, 0.78) : x === x0 || x === x0 + 3 ? shade(S, 0.9) : S);
    }
    v.set(-6, 20, 3, IRON_L); v.set(5, 20, 3, IRON_L);
  }
  return v;
}

/** the window glass (drawn with the translucent glass material) */
export function windowGlass() {
  const v = new VoxelModel();
  for (let x = -5; x <= 4; x++) for (let y = 14; y <= 27; y++) {
    if (x === -1 || y === 21) continue;
    const hi = (x + y) % 7 === 0 || (x + y) % 7 === 1;
    v.set(x, y, -1, hi ? 0xffffff : 0xc6ecf4);
  }
  return v;
}

/** door leaf: hinge at the origin, 12 wide along +X, swings round Y */
export function doorLeaf(variant = 0) {
  const v = new VoxelModel();
  const C = DOOR_COLS[variant % 3];
  for (let x = 0; x < 12; x++) for (let y = 0; y < DV; y++) {
    const seam = x % 4 === 0 && x > 0;
    v.box(x, y, -1, x, y, 0, seam ? shade(C, 0.8) : h3(x, y, 2) < 0.1 ? shade(C, 0.93) : C);
  }
  // Z brace on the inside, strap hinges, knob both sides, a heart cut-out
  for (const y of [5, 22]) v.box(0, y, -2, 11, y + 1, -2, shade(C, 0.86));
  for (let i = 0; i < 16; i++) v.set(1 + Math.round(i * 9 / 15), 7 + i, -2, shade(C, 0.86));
  for (const y of [5, 22]) v.box(0, y, 1, 4, y, 1, 0x3a3a42);
  for (const z of [1, -2]) { v.set(10, 13, z, BRASS); v.set(10, 14, z, BRASS_L); }
  for (const [x, y] of [[5, 23], [7, 23], [5, 22], [6, 22], [7, 22], [6, 21]]) v.box(x, y, -1, x, y, 0, null);
  return v;
}

/** corner post by material ('logs' get interlocking log ends) */
export function postModel(mat, variant = 0) {
  const v = new VoxelModel();
  const M = WALL_MATS[mat] || WALL_MATS.planks;
  if (mat === 'logs') {
    for (let L = 0; L * 6 < WV; L++) {
      const y0 = L * 6 + 1;
      const alongX = (L + variant) % 2 === 0;
      for (let a = -6; a <= 5; a++) for (let u = -2; u <= 1; u++) for (let yy = 0; yy < 5; yy++) {
        if ((u === -2 || u === 1) && (yy === 0 || yy === 4)) continue; // rounded
        const end = a === -6 || a === 5;
        const r = Math.hypot(u + 0.5, yy - 2);
        const c = end ? (r < 0.9 ? P.LOG_CORE : r < 1.8 ? LOG_RING : LOG_END) : BARK[(a + yy + L) % 3];
        if (alongX) v.set(a, y0 + yy, u, c); else v.set(u, y0 + yy, a, c);
      }
      v.box(-2, L * 6, -2, 1, L * 6, 1, MORTAR);
    }
    return v;
  }
  if (mat === 'stone' || mat === 'brick') {
    // quoins: alternating long / short dressed blocks
    for (let y = 0; y < WV + 1; y++) {
      const c = Math.floor(y / 4), mortar = y % 4 === 3;
      const long = c % 2 === 0;
      const ext = long ? 4 : 3;
      const col = mortar ? MORTAR : M.ramp[2 + (c % 2)];
      for (let x = -ext; x < ext; x++) for (let z = -ext; z < ext; z++) {
        if (mortar && (Math.abs(x + 0.5) > ext - 1.5 || Math.abs(z + 0.5) > ext - 1.5)) continue;
        v.set(x, y, z, h3(x, y, z) < 0.1 ? shade(col, 0.92) : col);
      }
    }
    v.box(-4, WV + 1, -4, 3, WV + 1, 3, M.ramp[3]);
    return v;
  }
  if (mat === 'birch') {
    for (let y = 0; y <= WV + 1; y++) for (let x = -3; x <= 2; x++) for (let z = -3; z <= 2; z++) {
      if (Math.hypot(x + 0.5, z + 0.5) > 3.1) continue;
      v.set(x, y, z, Math.floor(h3(x, Math.floor(y / 2), z) * 8) === 0 ? 0x2e2a26 : M.ramp[3]);
    }
    return v;
  }
  // timber post (planks, plaster): chamfered, base block, cap
  const W1 = WALL_MATS[mat]?.plaster ? WOOD_M : WOOD_D;
  for (let y = 0; y <= WV; y++) for (let x = -3; x <= 2; x++) for (let z = -3; z <= 2; z++) {
    if ((x === -3 || x === 2) && (z === -3 || z === 2)) continue;
    v.set(x, y, z, h3(x, y, z) < 0.12 ? shade(W1, 0.9) : (x === -3 || z === 2) ? shade(W1, 1.08) : W1);
  }
  v.box(-4, 0, -4, 3, 1, 3, STONE[1]);
  v.box(-4, WV, -4, 3, WV + 1, 3, (x, y) => (y === WV + 1 ? shade(W1, 1.15) : shade(W1, 0.92)));
  return v;
}

// ------------------------------------------------------------------ floors
export function floorModel(mat, variant = 0) {
  const v = new VoxelModel();
  for (let x = -10; x <= 9; x++) for (let z = -10; z <= 9; z++) {
    const [c, groove] = floorCol(mat, x + 10, z + 10, variant);
    v.set(x, -2, z, shade(c, 0.8));
    if (!groove) v.set(x, -1, z, c);
    else v.set(x, -2, z, c);
  }
  return v;
}
function floorCol(mat, X, Z, v) {
  switch (mat) {
    case 'walnut': {
      const bx = Math.floor(X / 5), bz = Math.floor(Z / 5);
      const along = (bx + bz) % 2 === 0;
      const u = along ? Z % 5 : X % 5;
      if (X % 5 === 4 && Z % 5 === 4) return [0x4a2214, true];
      const MAH = [0x7a3a22, 0x863f25, 0x6e341e, 0x93492b];
      if ((along ? X : Z) % 5 === 4 && u === 4) return [0x4a2214, true];
      const c = MAH[(u + bx * 3 + bz) % 4];
      return [h3(X, Z, 3) < 0.08 ? 0xb0623a : c, false];
    }
    case 'flags': {
      const sx = 10 + Math.floor((h3(v, 1, 2) - 0.5) * 6), sz = 10 + Math.floor((h3(v, 2, 3) - 0.5) * 6);
      const qx = X < sx ? 0 : 1, qz = Z < sz ? 0 : 1;
      const jz = qx ? sz + 2 * (v % 2 ? 1 : -1) : sz;
      const gx = X === sx || X === 0, gz = Z === (qx ? jz : sz) || Z === 0;
      if (gx || gz) return [0xb8b0a0, true];
      const base = STONE[(qx * 2 + qz + v) % 4];
      return [h3(X, Z, 7) < 0.12 ? shade(base, 0.92) : h3(X, Z, 8) < 0.06 ? shade(base, 1.08) : base, false];
    }
    case 'checker': {
      const red = (Math.floor(X / 5) + Math.floor(Z / 5)) % 2 === 0;
      const c = red ? (h3(X, Z, 2) < 0.05 ? 0xe86a5a : 0xd23a2e) : (h3(X, Z, 2) < 0.05 ? 0xffffff : 0xf2ead8);
      return [c, false];
    }
    case 'straw': {
      if (Z <= 1 || Z >= 18) return [Z === 1 || Z === 18 ? 0x4a6a32 : 0x3a5a2a, false];
      const c = (X + (Z % 2)) % 2 ? 0xe0c87a : 0xd4bc6c;
      return [h3(X, Z, 5) < 0.06 ? 0xc8a860 : c, false];
    }
    case 'moss': {
      const cx = Math.floor(X / 5), cz = Math.floor(Z / 5);
      const ox = cx * 5 + 2 + (h3(cx, cz, v) - 0.5) * 1.4, oz = cz * 5 + 2 + (h3(cz, cx, v + 1) - 0.5) * 1.4;
      const r = Math.hypot(X - ox, Z - oz);
      if (r > 2.2) return [MOSS[(X + Z) % 3], true];
      const base = STONE[(cx + cz * 2) % 4];
      return [r < 1 ? shade(base, 1.08) : base, false];
    }
    default: { // planks along X, staggered joints
      if (Z % 5 === 4) return [WOOD_M, true];
      const b = Math.floor(Z / 5);
      const j = Math.floor(h3(b, v, 1) * 18) + 1;
      if (X === j) return [WOOD_M, true];
      const seg = X < j ? 0 : 1;
      const base = HONEY[(b + seg + v) % 3];
      if ((X === j - 2 || X === j + 2) && Z % 5 === 2 && (b + v) % 2 === 0) return [shade(base, 0.72), false]; // nail heads
      return [h3(X, Z + b, 4) < 0.1 ? shade(base, 0.92) : base, false];
    }
  }
}

export { WV, DV, shade, mix, WOOD, WOOD_D, WHITE, CREAM };
