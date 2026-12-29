// [v37 lake] (fixer) The barge in the Deep Hole for the iso lake view: a lofted, painted hull in place of the
// voxel wreck (which read as a raw block pile from up here). Same footprint and placement as the voxel barge
// (7.68 x 2.64 x 1.8, keel at y 0, the bow at +x), so the anchor rope, the cork and the obstacles still fit.
//   - the hull: a superellipse section (flat bottom, round bilge, a little flare) lofted bow to stern, the
//     bottom raked up into a bluff scow bow, a flat transom; DoubleSide, so the inside shows over the
//     broken sheer
//   - painted in the shader on a 0.025 texel grid (one texel = one pixel): strakes that follow the girth, dark
//     seams with a lit lip, staggered butt joints, nail pairs, grain streaks, water-dark wood below and
//     silver-grey weathered wood above, algae on everything facing up, a zebra-mussel crust along the keel,
//     silt filling the bilge inside
//   - the wreck: the near side's upper strakes broken out (staggered plank ends, raw splintered tips), a
//     stove-in hole on the far side, missing deck planks, ribs inside
//   - a deckhouse with board walls, brass portholes, a dark doorway, and a roof that sags with a corner
//     stove in; a snapped mast
//   - algae beards hanging off the gunwales and the eaves (thin camera-facing strands that sway)
// Light: the stones' stepped ramp (4 steps + a dithered seam), LAKE_WATER with LW_WARM (old wood keeps its
// warm under-ramp).
//   const B = buildLakeBarge(UW, { restored });  B.mesh (place it), B.addBeards(parent), B.dispose()
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { LAKE_FRAG_HEAD, glc, LW } from './lakeWater.js';

const { sin, cos, abs, pow, PI, max, hypot } = Math;
function rnd(seed) { let s = (seed * 2654435761) >>> 0 || 1; return () => { s ^= s << 13; s >>>= 0; s ^= s >> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; }

// ------------------------------------------------------------------ the lines
const LEN = 7.68, XS = -3.84, BEAM = 1.3, DEP = 1.8, NE = 3.2;
const hw = (u) => {
  let w = BEAM;
  if (u < 0.06) w *= 0.95 + 0.05 * (u / 0.06);
  if (u > 0.74) w *= 1 - pow((u - 0.74) / 0.26, 1.8) * 0.4;
  return w;
};
const yb = (u) => (u > 0.7 ? DEP * 0.58 * pow((u - 0.7) / 0.3, 1.7) : u < 0.05 ? 0.1 * (1 - u / 0.05) : 0);
const sheer = (u) => DEP + 0.12 * pow(abs(u - 0.42) / 0.58, 2);
/** a point of the hull: u 0 (transom) .. 1 (bow), t -1 (far gunwale) .. 0 (keel) .. 1 (near gunwale) */
function sec(u, t) {
  const th = abs(t) * PI / 2, s = t < 0 ? -1 : 1;
  const w = hw(u), y0 = yb(u), y1 = sheer(u);
  const cz = pow(sin(th), 2 / NE), cy = 1 - pow(cos(th), 2 / NE);
  return [XS + u * LEN, y0 + (y1 - y0) * cy, s * w * cz * (1 + 0.05 * cy)];
}

// geometry helpers: every part carries aPl (plank space: along, across, world units) and aKind
function part(kind) { return { kind, pos: [], pl: [], idx: [] }; }
function vtx(P, p, pl) { P.pos.push(p[0], p[1], p[2]); P.pl.push(pl[0], pl[1]); return P.pos.length / 3 - 1; }
function geoOf(P, outward) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(P.pos, 3));
  g.setAttribute('aPl', new THREE.Float32BufferAttribute(P.pl, 2));
  g.setAttribute('aKind', new THREE.Float32BufferAttribute(new Float32Array(P.pos.length / 3).fill(P.kind), 1));
  g.setIndex(P.idx);
  g.computeVertexNormals();
  // the normals point out of the solid (the shader tells the inside by the view)
  const p = g.attributes.position, n = g.attributes.normal;
  for (let i = 0; i < p.count; i++) {
    const o = outward(p.getX(i), p.getY(i), p.getZ(i));
    if (n.getX(i) * o[0] + n.getY(i) * o[1] + n.getZ(i) * o[2] < 0) n.setXYZ(i, -n.getX(i), -n.getY(i), -n.getZ(i));
  }
  return g;
}
function grid(P, nu, nv, at, plOf) {
  const b = P.pos.length / 3;
  for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) vtx(P, at(i / nu, j / nv), plOf(i / nu, j / nv));
  for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) {
    const a = b + j * (nu + 1) + i, c = a + nu + 1;
    P.idx.push(a, c, a + 1, a + 1, c, c + 1);
  }
}

function hullGeometry(restored) {
  const parts = [];
  // the shell: the girth (arc length from the keel) is the plank space's across axis
  const NU = 80, NT = 26;
  const H = part(0);
  const gir = [];
  for (let i = 0; i <= NU; i++) {
    const u = i / NU, row = [0];
    let acc = 0, prev = sec(u, 0);
    for (let k = 1; k <= NT; k++) { const q = sec(u, k / NT); acc += hypot(q[1] - prev[1], q[2] - prev[2]); row.push(acc); prev = q; }
    gir.push(row);
  }
  for (let j = 0; j <= NT * 2; j++) for (let i = 0; i <= NU; i++) {
    const u = i / NU, k = j - NT, t = k / NT;
    const p = sec(u, t);
    vtx(H, p, [p[0], (k < 0 ? -1 : 1) * gir[i][abs(k)]]);
  }
  for (let j = 0; j < NT * 2; j++) for (let i = 0; i < NU; i++) {
    const a = j * (NU + 1) + i, c = a + NU + 1;
    H.idx.push(a, c, a + 1, a + 1, c, c + 1);
  }
  parts.push(geoOf(H, (x, y, z) => { const u = (x - XS) / LEN; return [0, y - (yb(u) + (sheer(u) - yb(u)) * 0.6), z]; }));
  // the transom and the bow: flat end panels, planked across
  for (const [u, kd] of [[0, 6], [1, 6]]) {
    const P = part(kd);
    const c = [XS + u * LEN, (yb(u) + sheer(u)) * 0.5, 0];
    const ci = vtx(P, c, [0, c[1]]);
    const first = P.pos.length / 3;
    for (let k = -NT; k <= NT; k++) { const p = sec(u, k / NT); vtx(P, p, [p[2], p[1]]); }
    for (let k = 0; k < NT * 2; k++) P.idx.push(ci, first + k, first + k + 1);
    parts.push(geoOf(P, () => [u ? 1 : -1, 0, 0]));
  }
  // ribs inside, every 0.7: strips following the section, set in 0.045
  {
    const P = part(1);
    for (let r = 0; r < 10; r++) {
      const u = 0.06 + r * 0.098;
      if (u > 0.93) break;
      const b = P.pos.length / 3, NS = 24;
      for (let k = 0; k <= NS; k++) {
        const t = -0.97 + (k / NS) * 1.94;
        const p = sec(u, t), q0 = sec(u, t - 0.02), q1 = sec(u, t + 0.02);
        let ny = q1[2] - q0[2], nz = -(q1[1] - q0[1]);
        const l = hypot(ny, nz) || 1; ny /= l; nz /= l;
        if (ny * (DEP * 0.6 - p[1]) + nz * (0 - p[2]) < 0) { ny = -ny; nz = -nz; }
        const g = (t < 0 ? -1 : 1) * gir[Math.round(u * NU)][Math.round(abs(t) * NT)];
        for (const dx of [-0.035, 0.035]) vtx(P, [p[0] + dx, p[1] + ny * 0.05, p[2] + nz * 0.05], [g, dx + 0.035]);
      }
      for (let k = 0; k < NS; k++) { const a = b + k * 2; P.idx.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
    }
    parts.push(geoOf(P, (x, y, z) => [0, DEP * 0.6 - y, -z]));
  }
  // decks: aft, midships (under the house), fore; planks fore and aft
  {
    const P = part(2);
    for (const [u0, u1] of [[0.0, 0.15], [0.3, 0.63], [0.83, 0.95]]) {
      const y = DEP - 0.1;
      grid(P, Math.max(2, Math.round((u1 - u0) * 30)), 6, (a, b) => {
        const u = u0 + (u1 - u0) * a, w = hw(u) * 0.97 * 1.05;
        return [XS + u * LEN, y, (b - 0.5) * 2 * w];
      }, (a, b) => { const u = u0 + (u1 - u0) * a; return [XS + u * LEN, (b - 0.5) * 2 * hw(u) + 3]; });
    }
    parts.push(geoOf(P, () => [0, 1, 0]));
  }
  // the deckhouse: board walls (leaning a touch aft), the roof sagging
  // [v37 lake] (fix2) lower, narrower at the eaves than at the deck (hand-built, not a cube), and the whole house
  // has settled: it leans off square (lean() below) as the hull sat down in the silt
  const hx0 = -1.2, hx1 = 0.72, hz = 0.72, hy0 = DEP - 0.1, hy1 = DEP + 0.8, lean = 0.05;
  const leanP = (P) => { for (let i = 0; i < P.pos.length; i += 3) { const dy = max(0, P.pos[i + 1] - hy0); P.pos[i + 2] -= dy * 0.16; P.pos[i] += dy * 0.05; P.pos[i + 1] -= dy * abs(P.pos[i + 2]) * 0.03; } };
  {
    const P = part(3);
    const wall = (pa, pb, plx) => grid(P, 8, 6, (a, b) => { const pinch = 1 - b * 0.07; return [((pa[0] + (pb[0] - pa[0]) * a) - (hx0 + hx1) / 2) * pinch + (hx0 + hx1) / 2 + lean * b, hy0 + (hy1 - hy0) * b, (pa[1] + (pb[1] - pa[1]) * a) * pinch]; }, (a, b) => [hy0 + (hy1 - hy0) * b, plx(a)]);
    wall([hx0, -hz], [hx1, -hz], (a) => hx0 + (hx1 - hx0) * a);
    wall([hx0, hz], [hx1, hz], (a) => hx0 + (hx1 - hx0) * a + 5);
    wall([hx0, -hz], [hx0, hz], (a) => -hz + 2 * hz * a + 9);
    wall([hx1, -hz], [hx1, hz], (a) => -hz + 2 * hz * a + 13);
    leanP(P);
    parts.push(geoOf(P, (x, y, z) => [x - (hx0 + hx1) / 2, 0, z]));
  }
  {
    const P = part(4);
    const rx0 = hx0 - 0.1 + lean, rx1 = hx1 + 0.1 + lean, rz = hz + 0.1;
    grid(P, 16, 12, (a, b) => {
      const x = rx0 + (rx1 - rx0) * a, z = -rz + 2 * rz * b;
      // [v37 lake] (fix2) a deeper sag, one eave lower than the other, a ridge that wanders
      let y = hy1 + 0.04 - (restored ? 0.15 : 0.26) * sin(PI * a) * sin(PI * b) - (restored ? 0 : (b - 0.5) * 0.14 + sin(a * 7.0) * 0.02);
      if (!restored) { const d = hypot((x - 0.5) / 0.55, (z - 0.5) / 0.5); y -= max(0, 1 - d) * 0.28; } // round the stove-in corner
      return [x, y, z];
    }, (a, b) => [-rz + 2 * rz * b, rx0 + (rx1 - rx0) * a]);
    leanP(P);
    parts.push(geoOf(P, () => [0, 1, 0]));
  }
  // the mast: a 7-sided pole, snapped (a jagged top) unless restored
  {
    const P = part(5);
    const n = 7, r0 = 0.07, h = restored ? 3.4 : 1.55, cx = -0.18, cz = 0.0, y0 = hy1 - 0.1;
    const R = rnd(5);
    const jag = Array.from({ length: n + 1 }, () => (restored ? 0 : (R() - 0.5) * 0.3));
    jag[n] = jag[0];
    const b = P.pos.length / 3;
    for (let k = 0; k <= n; k++) {
      const a = (k / n) * PI * 2;
      for (const s of [0, 1]) {
        const y = y0 + (s ? h + jag[k] : 0);
        const tilt = (y - y0) * 0.07;
        vtx(P, [cx + cos(a) * r0 * (s ? 0.82 : 1) + tilt, y, cz + sin(a) * r0 * (s ? 0.82 : 1)], [y, (k / n) * 0.44]);
      }
    }
    for (let k = 0; k < n; k++) { const a = b + k * 2; P.idx.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
    leanP(P);
    parts.push(geoOf(P, (x, y, z) => { const dy = max(0, y - hy0); return [x - cx - (y - y0) * 0.07 - dy * 0.05, 0, z - cz + dy * 0.16]; }));
  }
  // [v38 lake] one focal prop to read the wreck by: a brass deck lantern standing on the foredeck (an 8-sided glass
  // body, a cone cap, a bail), and a slatted crate on the aft deck. aPl: around (units) x height (units)
  {
    const P = part(7);
    const cx = 2.86, cz = 0.34, y0 = DEP - 0.1, n = 8, R0 = 0.115;
    const LS = 1.45; // [v38 lake] big enough to read at the default zoom
    const prof = [[0, 0.0], [0.13, 0.0], [0.13, 0.03], [R0, 0.04], [R0, 0.27], [0.13, 0.28], [0.13, 0.3], [0.07, 0.38], [0.03, 0.4], [0.0, 0.4]].map(([r, y]) => [r * LS, y * LS]);
    const b = P.pos.length / 3;
    for (let r = 0; r < prof.length; r++) for (let k = 0; k <= n; k++) {
      const a = (k / n) * PI * 2 + 0.2;
      const [rr, yy] = prof[r];
      vtx(P, [cx + cos(a) * rr, y0 + yy, cz + sin(a) * rr], [(k / n) * 0.72 * LS, yy / LS]);
    }
    for (let r = 0; r < prof.length - 1; r++) for (let k = 0; k < n; k++) {
      const a0 = b + r * (n + 1) + k, a1 = a0 + n + 1;
      P.idx.push(a0, a1, a0 + 1, a0 + 1, a1, a1 + 1);
    }
    // the bail: a flat wire hoop over the cap
    const hb = P.pos.length / 3, NB = 8;
    for (let k = 0; k <= NB; k++) {
      const a = (k / NB) * PI;
      for (const dz of [-0.016, 0.016]) vtx(P, [cx + cos(a) * 0.1 * LS, y0 + 0.38 * LS + sin(a) * 0.1 * LS, cz + dz], [2 + k * 0.02, 0.5]);
    }
    for (let k = 0; k < NB; k++) { const a = hb + k * 2; P.idx.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
    parts.push(geoOf(P, (x, y, z) => [x - cx, y > y0 + 0.37 * LS ? 1 : 0, z - cz]));
  }
  {
    const P = part(8);
    const cx = -3.12, cz = -0.42, y0 = DEP - 0.1, S = 0.21, H = 0.36, ang = 0.32;
    const rot = (x, z) => [cx + x * cos(ang) - z * sin(ang), cz + x * sin(ang) + z * cos(ang)];
    const face = (f) => grid(P, 2, 2, (a, b) => f(a, b)[0], (a, b) => f(a, b)[1]);
    for (const sgn of [-1, 1]) {
      face((a, b) => { const [x, z] = rot(sgn * S, (a - 0.5) * 2 * S); return [[x, y0 + b * H, z], [a * 0.42, b * H]]; });
      face((a, b) => { const [x, z] = rot((a - 0.5) * 2 * S, sgn * S); return [[x, y0 + b * H, z], [a * 0.42 + 1, b * H]]; });
    }
    face((a, b) => { const [x, z] = rot((a - 0.5) * 2 * S, (b - 0.5) * 2 * S); return [[x, y0 + H, z], [a * 0.42 + 2, b * 0.42 + 1]]; });
    parts.push(geoOf(P, (x, y, z) => [x - cx, y - (y0 + H / 2), z - cz]));
  }
  const g = mergeGeometries(parts, false);
  for (const p of parts) p.dispose();
  return g;
}

const WOOD = ['#22170f', '#33241a', '#4a3524', '#624a32', '#7c6242', '#987c54'];
const GREY = ['#26221d', '#38342d', '#524c40', '#6e6654', '#948a72', '#bab090']; // [v38 lake] lighter weathered tops (more contrast)
const MUD = ['#2e2a20', '#40392a', '#554b36', '#6c5f44'];
const ramp = (name, R) => `vec3 ${name}(float i) { return i < 0.5 ? ${glc(R[0])} : i < 1.5 ? ${glc(R[1])} : i < 2.5 ? ${glc(R[2])} : i < 3.5 ? ${glc(R[3])} : i < 4.5 ? ${glc(R[4])} : ${glc(R[5])}; }`;

const VERT = /* glsl */ `
attribute vec2 aPl;
attribute float aKind;
varying vec3 vWp;
varying vec3 vN;
varying vec2 vPl;
varying float vKind;
varying vec3 vLoc;
varying vec3 vV;
void main() {
  vec4 w = modelMatrix * vec4(position, 1.0);
  vWp = w.xyz;
  vN = normalize(mat3(modelMatrix) * normal);
  vPl = aPl;
  vKind = aKind;
  vLoc = position;
  vV = normalize(vec3(viewMatrix[0][2], viewMatrix[1][2], viewMatrix[2][2]));
  gl_Position = projectionMatrix * viewMatrix * w;
}`;
const FRAG = /* glsl */ `
${LAKE_FRAG_HEAD}
uniform float uRestored;
varying vec3 vWp;
varying vec3 vN;
varying vec2 vPl;
varying float vKind;
varying vec3 vLoc;
varying vec3 vV;
${ramp('wood', WOOD)}
${ramp('grey', GREY)}
vec3 mud(float i) { return i < 0.5 ? ${glc(MUD[0])} : i < 1.5 ? ${glc(MUD[1])} : i < 2.5 ? ${glc(MUD[2])} : ${glc(MUD[3])}; }
float bH(vec2 p) { return lwHash(p); }
void main() {
  float k = vKind;
  vec3 N = normalize(vN);
  bool inner = dot(N, vV) < 0.0;
  if (inner) N = -N;
  float bay = lwBay(gl_FragCoord.xy);
  vec2 T = floor(vPl / 0.025);
  bool hull = k < 0.5;
  bool wreck = uRestored < 0.5;
  // ---- the wreck: broken strakes, a stove-in hole, missing deck planks, the roof's corner
  float edge = 0.0; // > 0: a raw splintered plank end
  if (wreck && hull && vLoc.z > 0.2) {
    // the near side's upper strakes broken out between x 0.2 and 2.7: each strake ends at its own place
    float st = floor(abs(vPl.y) / 0.15);
    float jit = (bH(vec2(st, 9.0)) - 0.5) * 0.7;
    float env = clamp(min(vLoc.x - 0.2 + jit, 2.7 - vLoc.x + jit * 0.6) / 0.6, 0.0, 1.0);
    float d = env * (0.5 + 0.3 * bH(vec2(st, 11.0)));
    float brk = (1.86 - vLoc.y) - d;
    if (brk < 0.0) discard;
    if (brk < 0.03 && bH(T + 3.0) > 0.45) discard;
    if (brk < 0.055 && env > 0.0) edge = 1.0;
  }
  if (wreck && hull && vLoc.z < -0.2) {
    float e = length(vec2((vLoc.x + 1.9) / 0.42, (vLoc.y - 0.95) / 0.3)) + (lwVN(T * 0.22) - 0.5) * 0.4;
    if (e < 1.0) discard;
    if (e < 1.12) edge = 1.0;
  }
  // [v37 lake] (fix2) wider strakes (10 texels): from up here the hull side is foreshortened, and 6-texel strakes
  // with per-row grain aliased into dark smeared stripes
  float sw = k > 4.5 && k < 5.5 ? 100.0 : (k > 0.5 && k < 1.5) ? 100.0 : k > 6.5 ? 100.0 : (k > 2.5 && k < 3.5) ? 10.0 : k < 0.5 ? 16.0 : 13.0; // [v38 lake] half the seams (wider boards): it read as a grid
  float st = floor(T.y / sw);
  float sy = T.y - st * sw;
  float off = floor(bH(vec2(st, k * 7.0 + 1.0)) * 40.0);
  float pl = 44.0 + floor(bH(vec2(st, 3.0)) * 22.0);
  float pi = floor((T.x + off) / pl);
  float px = T.x + off - pi * pl;
  if (wreck && k > 1.5 && k < 2.5 && bH(vec2(st, pi + 17.0)) < 0.3) discard; // a deck plank gone
  // [v37 lake] (fix2) the roof: boards of uneven length with broken ends, two of them gone; the walls: boards
  // whose tops have rotted off at their own heights (a hand-built shack gone to ruin, not a box)
  if (wreck && k > 3.5 && k < 4.5) {
    float ends = 0.82 - bH(vec2(st, 41.0)) * 0.12 - (bH(vec2(st, 43.0)) > 0.8 ? 0.2 : 0.0);
    if (abs(vLoc.z + (vLoc.y - ${(DEP - 0.1).toFixed(2)}) * 0.16) > ends + (bH(T + 2.0) - 0.5) * 0.05) discard;
    if (bH(vec2(st, 47.0)) < 0.14) discard;
    if (abs(abs(vLoc.z + (vLoc.y - ${(DEP - 0.1).toFixed(2)}) * 0.16) - ends) < 0.04) edge = 1.0;
  }
  if (wreck && k > 2.5 && k < 3.5) {
    float top = ${(DEP + 0.8).toFixed(2)} - bH(vec2(st, 51.0)) * bH(vec2(st, 53.0)) * 0.42;
    if (vLoc.y > top + (bH(T) - 0.5) * 0.04) discard;
    if (vLoc.y > top - 0.04) edge = 1.0;
  }
  if (wreck && k > 3.5 && k < 4.5) {
    float e = length(vec2((vLoc.x - 0.5) / 0.42, (vLoc.z - 0.5) / 0.38)) + (lwVN(T * 0.25) - 0.5) * 0.45;
    if (e < 1.0) discard;
    if (e < 1.12) edge = 1.0;
  }
  // ---- light: the stones' stepped ramp
  float nl = dot(N, LW_SUN);
  float li = clamp(floor(4.0 * ((nl * 0.5 + 0.5) * 0.8 + N.y * 0.2) + 0.5 + (bay - 0.5) * 0.2), 0.0, 4.0);
  if (inner && N.y < 0.6) li = max(0.0, li - 1.0); // the hull's own shade inside
  if (uSurf - vWp.y > 7.0) li = min(li, 3.0);
  // ---- wood: a tone per plank, grain streaks, a dark seam with a lit lip, butt joints, nail pairs
  float pv = floor((bH(vec2(st * 13.0 + pi, k + 2.0)) - 0.5) * 2.4);
  // [v37 lake] (fix2) the grain runs along a plank and is the same right across it (per-row grain was the streaks)
  float gr = lwVN(vec2(T.x * 0.06 + st * 5.0, st * 1.7 + pi));
  float idx = li + 1.0 + pv + (gr > 0.7 ? -1.0 : gr < 0.18 ? 1.0 : 0.0);
  // a knot here and there: a dark oval with a lit rim
  vec2 kc = vec2(floor((T.x + off) / 17.0), st);
  if (bH(kc + 61.0) > 0.86) { float kx = T.x + off - kc.x * 17.0 - 8.0, ky = sy - sw * 0.5; float kd = kx * kx / 4.0 + ky * ky; if (kd < 1.2) idx = 0.0; else if (kd < 2.6) idx += 1.0; }
  bool seam = sw < 50.0 && sy < 0.5;
  if (seam) idx = 0.0;
  else if (sw < 50.0 && sy < 1.5) idx += 1.0;
  if (sw < 50.0 && px < 0.5) idx = 0.0;
  idx = clamp(idx, 0.0, 5.0);
  // weathered silver above, water-dark brown below
  float up = vLoc.y + (bH(vec2(st, pi + 5.0)) - 0.5) * 0.4;
  bool silver = (k > 1.5 && k < 2.5) || (k > 3.5 && k < 4.5) || (k > 4.5 && k < 5.5) || up > 1.35;
  vec3 c = silver ? grey(idx) : wood(idx);
  if (sw < 50.0 && !seam && (abs(px - 2.0) < 0.5 || abs(px - pl + 3.0) < 0.5) && (abs(sy - 2.0) < 0.5 || abs(sy - sw + 2.0) < 0.5))
    c = wreck ? ${glc('#7a3e22')} : ${glc('#d8b04a')}; // nails: rust (brass once restored)
  if (edge > 0.5) c = bH(T) > 0.5 ? ${glc('#b89a6a')} : ${glc('#8e7452')}; // raw wood where it broke
  // ---- portholes (the long walls), the doorway (the aft wall)
  if (k > 2.5 && k < 3.5) {
    // [v37 lake] (fix2) undo the house's lean and pinch to find the wall's own coordinates
    float dyh = max(0.0, vLoc.y - ${(DEP - 0.1).toFixed(2)});
    float pin = 1.0 - (dyh / 0.9) * 0.07;
    float wz = (vLoc.z + dyh * 0.16) / pin;
    float wx = (vLoc.x - dyh * 0.05 - 0.05 * dyh / 0.9 + 0.24) / pin - 0.24;
    if (abs(abs(wz) - 0.72) < 0.02) {
      for (int q = 0; q < 2; q++) {
        float cx = q == 0 ? -0.66 : 0.18;
        float d = length(vec2(wx - cx, vLoc.y - ${(DEP + 0.36).toFixed(2)}));
        if (d < 0.075) c = (d < 0.03 && vLoc.x - cx < 0.0) ? ${glc('#5a7a80')} : ${glc('#0e1416')};
        else if (d < 0.1) c = d < 0.0875 ? (li > 2.5 ? ${glc('#d8b048')} : ${glc('#a07a28')}) : ${glc('#3a2a10')};
      }
    } else if (wx < -1.0 && abs(wz) < 0.24 && vLoc.y < ${(DEP + 0.58).toFixed(2)}) {
      c = abs(wz) > 0.2 || vLoc.y > ${(DEP + 0.54).toFixed(2)} ? wood(1.0) : ${glc('#0c0e0e')};
    }
  }
  // [v38 lake] ---- the lantern: brass frame posts and rims, amber glass with a lit pane and a candle stub, a rusty cap
  if (k > 6.5 && k < 7.5) {
    float yy = vPl.y, ar = vPl.x;
    float lit2 = clamp(li, 0.0, 4.0);
    vec3 brass = lit2 > 2.5 ? ${glc('#f0c860')} : lit2 > 1.5 ? ${glc('#c8962e')} : ${glc('#7e561c')};
    if (ar > 1.5) c = lit2 > 2.5 ? ${glc('#d8b048')} : ${glc('#8a6420')}; // the bail
    else if (yy < 0.04 || (yy > 0.265 && yy < 0.305)) c = brass; // the base and the rim
    else if (yy >= 0.305) c = lit2 > 2.5 ? ${glc('#8a5a36')} : lit2 > 1.5 ? ${glc('#5e3e26')} : ${glc('#3a2618')}; // the cap
    else {
      float pc = fract(ar / (0.09 * 1.45));
      if (pc < 0.18) c = brass; // a frame post
      else {
        // the glass: deep amber, one pane lit with a bright streak, a candle stub inside
        c = lit2 > 2.5 ? ${glc('#e8a040')} : lit2 > 1.5 ? ${glc('#b8702a')} : ${glc('#7a4218')};
        if (lit2 > 2.5 && pc > 0.3 && pc < 0.48 && yy > 0.1) c = ${glc('#fff0b0')};
        if (yy < 0.13 && pc > 0.4 && pc < 0.8) c = ${glc('#f4e8c8')};
      }
    }
  }
  // [v38 lake] ---- the crate: three slats a side with dark gaps, corner battens, a stencilled ring
  if (k > 7.5) {
    float fx = mod(vPl.x, 1.0) / 0.42, fy = vPl.y / 0.36;
    bool top = vPl.x > 1.99;
    float slat = top ? fract(fx * 3.0) : fract(fy * 3.0);
    float bi2 = li + 1.0;
    if (slat < 0.1) bi2 = 0.0; else if (slat < 0.2) bi2 += 1.0;
    if (!top && (fx < 0.09 || fx > 0.91)) bi2 = li + 1.5; // battens
    if (fx < 0.03 || fx > 0.97 || (!top && (fy < 0.03 || fy > 0.97))) bi2 = 0.0;
    c = wood(clamp(bi2, 0.0, 5.0));
    if (!top && abs(length(vec2(fx - 0.5, (fy - 0.5) * 0.86)) - 0.2) < 0.045 && slat > 0.2) c = ${glc('#3a1e12')}; // stencil
  }
  // ---- silt in the bilge (inside, low)
  if (inner && hull && vLoc.y < 0.3 + (lwVN(T * 0.06) - 0.5) * 0.24 + max(0.0, vLoc.x - 1.5) * 0.25) {
    float m = lwVN(T * 0.1 + 4.0) + (bH(T + 1.0) - 0.5) * 0.2;
    c = mud(clamp(li - 1.0 + (m > 0.6 ? 1.0 : m < 0.3 ? -1.0 : 0.0), 0.0, 3.0));
    if (bH(T + 7.0) > 0.985) c = ${glc('#8a5a2a')};
  }
  // ---- moss: [v37 lake] (fix2) ragged world-space patches (plank-space noise drew square decals on each face) that
  // creep along the seams and the edges, with a dark 1-texel rim where they end
  if (wreck) {
    vec3 wq = floor(vWp / 0.025);
    vec2 mp = wq.xz + vec2(wq.y * 0.7, -wq.y * 0.4);
    vec2 mw = mp + 9.0 * vec2(lwVN(mp * 0.035), lwVN(mp * 0.035 + 7.0));
    float al = lwVN(mw * 0.05 + 3.0) * 0.62 + lwVN(mw * 0.14 + 11.0) * 0.38 + (bH(mp + 9.0) - 0.5) * 0.1;
    float seamy = (sw < 50.0 && (sy < 1.5 || sy > sw - 1.5)) ? 0.16 : 0.0;
    float cov = N.y - 0.86 + (al - 0.5) * 1.6 + seamy + edge * 0.25 + (hull && !inner && vLoc.y > 1.6 ? 0.08 : 0.0);
    // [v38 lake] moss clumps along the top edges (the gunwale, the house's rotted board tops), none on the lantern
    if (hull && vLoc.y > 1.74) cov += 0.22 * step(0.45, lwVN(mw * 0.09 + 5.0));
    if (k > 6.5 && k < 7.5) cov = -1.0;
    float tuft = lwVN(mw * 0.16 + 7.0);
    if (cov > 0.19) { // [v37 lake] (fix2) less of the hull under moss, tones in clumps only (the grain read as salt)
      float g = lwVN(mw * 0.22 + 13.0);
      if (tuft > 0.62) c = li > 2.5 ? (g > 0.78 ? ${glc('#a6c858')} : ${glc('#6a943a')}) : (g > 0.5 ? ${glc('#4e7a30')} : ${glc('#365c26')});
      else c = li > 2.5 ? (g > 0.7 ? ${glc('#8e8c4a')} : ${glc('#74703c')}) : (g > 0.6 ? ${glc('#5e5a32')} : ${glc('#4a462c')});
    } else if (cov > 0.15) c = ${glc('#2e2c1c')};
  }
  // ---- zebra mussels crusting the keel (outside): striped 3x2 shells in clusters
  if (wreck && hull && !inner && vLoc.y < 0.5 + (lwVN(T * 0.08) - 0.5) * 0.36) {
    vec2 m = floor(T / vec2(3.0, 2.0));
    vec2 mf = T - m * vec2(3.0, 2.0);
    float dens = 0.3 + (0.5 - vLoc.y) * 0.9;
    if (bH(m + 21.0) < dens) c = mf.y > 0.5 ? (mod(mf.x, 2.0) < 0.5 ? ${glc('#e6dcc0')} : ${glc('#a8946c')}) : ${glc('#3a2e22')};
  }
  c *= k > 6.5 && k < 7.5 ? 1.12 : 1.0; // [v38 lake] more contrast against the silt (was 0.92 everywhere)
  c = lakeWater(c, vWp, N);
  gl_FragColor = vec4(c, 1.0);
  #include <colorspace_fragment>
}`;

// ------------------------------------------------------------------ algae beards
const BEARD_VERT = /* glsl */ `
attribute float aS;
attribute float aSide;
attribute float aHW;
attribute float aPh;
uniform float uTime;
uniform vec2 uCur;
varying vec3 vWp;
varying vec2 vUv;
varying float vPh;
void main() {
  vec3 p = position;
  vec2 cd = normalize(uCur);
  p.xz += cd * aS * aS * 0.1 * (0.7 + 0.3 * sin(uTime * 0.9 + aPh));
  p.xz += vec2(-cd.y, cd.x) * sin(uTime * 1.3 + aPh + aS * 3.0) * 0.03 * aS;
  vec3 V = normalize(vec3(viewMatrix[0][2], viewMatrix[1][2], viewMatrix[2][2]));
  vec3 W = normalize(cross(vec3(0.0, -1.0, 0.0), V) + vec3(1e-4, 0.0, 0.0));
  vec3 wp = p + W * aSide * aHW;
  vWp = wp;
  vUv = vec2(aSide * 0.5 + 0.5, aS);
  vPh = aPh;
  gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0);
}`;
const BEARD_FRAG = /* glsl */ `
#define LW_NOCAUS 1
${LAKE_FRAG_HEAD}
varying vec3 vWp;
varying vec2 vUv;
varying float vPh;
void main() {
  vec2 T = floor(vWp.xz / 0.025) + floor(vWp.y / 0.025) * 7.0;
  float h = lwHash(T + vPh * 13.0);
  // ragged: the edge columns drop out more toward the tip
  if ((vUv.x < 0.3 || vUv.x > 0.7) && h < 0.25 + vUv.y * 0.5) discard;
  float s = vUv.y;
  vec3 c = s < 0.25 ? ${glc('#2a3a1c')} : s < 0.6 ? (h > 0.5 ? ${glc('#46622a')} : ${glc('#3a5222')}) : (h > 0.6 ? ${glc('#86a646')} : ${glc('#5e7e34')});
  if (vUv.x < 0.3 && s > 0.3) c *= 1.2; // the lit side
  c *= 0.95;
  c = lakeWater(c, vWp, vec3(0.0, 0.0, 1.0));
  gl_FragColor = vec4(c, 1.0);
  #include <colorspace_fragment>
}`;

export function buildLakeBarge(UW, { restored = false } = {}) {
  const geo = hullGeometry(restored);
  const mat = new THREE.ShaderMaterial({
    defines: { LW_WARM: 1, LW_LIFT: 1 }, // [v37 lake] (fix2) LW_LIFT: lit a band shallower in the Deep Hole
    vertexShader: VERT, fragmentShader: FRAG, side: THREE.DoubleSide,
    uniforms: { uTime: UW.uTime, uSurf: UW.uSurf, uCur: LW.uCur, uSun: LW.uSun, uRestored: { value: restored ? 1 : 0 } },
  });
  const mesh = new THREE.Mesh(geo, mat);
  mesh.frustumCulled = false;
  const disp = [geo, mat];
  let beards = null;
  return {
    mesh,
    /** hang the algae beards (world space: they hang straight down from the placed hull) */
    addBeards(parent) {
      if (restored) return;
      mesh.updateMatrix();
      const M = mesh.matrix, v = new THREE.Vector3();
      const R = rnd(71);
      const roots = [];
      // the gunwales (both sides), skipping the broken stretch on the near side
      for (let u = 0.03; u < 0.97; u += 0.022) for (const t of [-1, 1]) {
        if (R() > 0.62) continue;
        const p = sec(u, t);
        if (t > 0 && p[0] > 0.0 && p[0] < 2.9) continue;
        roots.push({ p: [p[0], p[1] - 0.02, p[2] * 1.02], L: 0.1 + R() * R() * 0.5 });
      }
      // the eaves of the deckhouse roof
      // [v37 lake] (fix2) the eaves moved with the leaning, lower roof
      for (let x = -1.25; x < 0.85; x += 0.07) for (const z of [-0.74, 0.74]) { if (R() > 0.55) continue; if (z > 0 && x > 0.1) continue; roots.push({ p: [x + 0.05 + 0.045, DEP + 0.8 + (z < 0 ? 0.06 : -0.08), z - 0.15], L: 0.1 + R() * 0.34 }); }
      // the transom's lip
      for (let z = -1.2; z < 1.2; z += 0.08) { if (R() > 0.5) continue; const p = sec(0, z / 1.3); roots.push({ p: [XS - 0.02, p[1] - 0.02, z], L: 0.1 + R() * 0.35 }); }
      const pos = [], aS = [], aSide = [], aHW = [], aPh = [], idx = [];
      for (const r of roots) {
        v.set(r.p[0], r.p[1], r.p[2]).applyMatrix4(M);
        const segs = 4, hw0 = 0.022 + R() * 0.014, ph = R() * 6.28;
        const b = pos.length / 3;
        for (let k = 0; k <= segs; k++) {
          const s = k / segs;
          for (const sd of [-1, 1]) { pos.push(v.x, v.y - s * r.L, v.z); aS.push(s); aSide.push(sd); aHW.push(hw0 * (1 - s * 0.55)); aPh.push(ph); }
          if (k < segs) { const a = b + k * 2; idx.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
        }
      }
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
      g.setAttribute('aS', new THREE.Float32BufferAttribute(aS, 1));
      g.setAttribute('aSide', new THREE.Float32BufferAttribute(aSide, 1));
      g.setAttribute('aHW', new THREE.Float32BufferAttribute(aHW, 1));
      g.setAttribute('aPh', new THREE.Float32BufferAttribute(aPh, 1));
      g.setIndex(idx);
      const m = new THREE.ShaderMaterial({ vertexShader: BEARD_VERT, fragmentShader: BEARD_FRAG, side: THREE.DoubleSide, uniforms: { uTime: UW.uTime, uSurf: UW.uSurf, uCur: LW.uCur, uSun: LW.uSun } });
      beards = new THREE.Mesh(g, m);
      beards.frustumCulled = false;
      parent.add(beards);
      disp.push(g, m);
    },
    dispose() { mesh.removeFromParent(); beards?.removeFromParent(); for (const d of disp) d.dispose?.(); },
  };
}
