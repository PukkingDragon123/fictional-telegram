// [v36 fossil3d] THE DIG as a 3D voxel scene (replaces the flat dirt tray of src/ui/dig/DigGame.js,
// which stays behind DIG_3D.on). Same rules, same result:
//   BRUSH (hold + scrub) takes soft dirt off gently, slow on rock, never hurts the find.
//   PICK  (click)        breaks anything in a small radius; a hit right next to the find can crack it.
//   LAMP  (UV, research) hold it: the buried bone glows through the dirt.
// A pit dug into the bluff's meadow, 40 x 26 cells of layered dirt (topsoil, sand, clay, rock nodules)
// stacked as real voxels; the find (its own pixel art raised into a voxel relief) lies in a clay jacket
// at the bottom. Tools lie on a canvas cloth by the pit: click one to pick it up. A row of bones on a
// board is the condition gauge, a tape measure along the pit edge pulls out as the find is uncovered.
// Prof. Snapp stands at the edge and reacts.
//
//   openDigPit3D(game, { find, siteName, has, onDone, tip, from })  -> { close(result) }
import * as THREE from 'three';
import { findPix } from '../../../ui/dig/findArt.js';
import { FIND_BY_ID, RARITY_COLORS, RARITY_NAMES, condOf } from '../../../data/digFinds.js';
import { SNAPP } from '../../../data/digDialogue.js';
import { makeSieveBench, makeFieldTent } from '../../../entities/digModels.js';
import { Stage, HField, P, VoxelModel, voxMesh as voxMeshK, reliefOf, hsh, tone, clamp, ease, shadeHex, brushModel, pickModel, lampModel, boneModel, esc } from './kit.js';
import { tagURL } from './css.js';

const V = 0.025; // the pit is built in the game's fine voxels (props scale), so Snapp stands tall beside it
const HV = V * 0.6; // tools
const voxMesh = (m, o = {}) => voxMeshK(m, { scale: V, ...o }); // this scene's voxel size unless told
const CS = 3, CW = 40, CH = 26, TW = CW * CS, TH = CH * CS; // cells, voxels per cell, tray size in voxels
const X0 = -TW / 2, Z0 = -TH / 2; // tray voxel origin
const LT = 2; // voxels per dirt layer
const GROUND = 10; // ground top voxel row (the meadow around the pit)
const HP = { soil: 1.0, sand: 0.7, clay: 1.5, rock: 9 };
const MAT = {
  soil: [0x6a4a2e, 0x5a3e26, 0x7c5a3a], sand: [0xd2ae70, 0xb8945a, 0xe6c88c],
  clay: [0xa0684c, 0x86543c, 0xb67e5e], rock: [0x8a8690, 0x6e6a76, 0xa8a4ae],
};
const RAR_HINT = ['Something small in here...', 'Something nice in here...', 'Something RARE in here!', 'Something BIG in here!!', 'Something... glowing?!'];
const pick = (a) => a[Math.floor(Math.random() * a.length)];
function vn2(x, y, s) {
  const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi, u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
  const a = hsh(xi, yi, s), b = hsh(xi + 1, yi, s), c = hsh(xi, yi + 1, s), d = hsh(xi + 1, yi + 1, s);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
}
const W = (vx) => vx * V; // voxel -> world
const _v = new THREE.Vector3(), _e = new THREE.Euler();

export function openDigPit3D(game, opts) { return new DigPit3D(game, opts); }

class DigPit3D extends Stage {
  constructor(game, { find, siteName = 'Dig site', has = () => false, onDone = () => {}, tip = '', from = null }) {
    super(game, { from, cls: 'f3d-dig' });
    this.F = FIND_BY_ID[find] || FIND_BY_ID.ammonite;
    this.siteName = siteName;
    this.has = has;
    this.onDone = onDone;
    this.tip = tip;
    this.tool = null;
    this.cracks = 0;
    this.done = false;
    this.lift = -1;
    this.lampOn = false;
    this.exposedOnce = false;
    this.sfxT = 0; this.pickCD = 0; this.swing = 0;
    this.seed = Math.floor(Math.random() * 1e6);
    this.tp = { x: -99, y: -99, inside: false, moved: 0 }; // pointer in tray voxels
    this.result = null;
    game.audio?.play?.('dig_open', { volume: 0.5 });
  }

  // ================================================================ the ground (same rules as the 2D tray)
  gen() {
    const F = this.F;
    const s = [1.5, 2, 2.6][F.big] || 2;
    this.fp = findPix(F.id, s);
    const fw = this.fp.w, fh = this.fp.h;
    this.fx = 6 + Math.floor(Math.random() * Math.max(1, TW - fw - 12));
    this.fy = 6 + Math.floor(Math.random() * Math.max(1, TH - fh - 12));
    this.cover = new Uint16Array(CW * CH);
    this.total = 0;
    for (let y = 0; y < fh; y++) for (let x = 0; x < fw; x++) {
      if (this.fp.d[(y * fw + x) * 4 + 3] < 128) continue;
      const cx = Math.floor((this.fx + x) / CS), cy = Math.floor((this.fy + y) / CS);
      if (cx < 0 || cy < 0 || cx >= CW || cy >= CH) continue;
      this.cover[cy * CW + cx]++;
      this.total++;
    }
    const sd = this.seed, deep = 1 + F.r * 0.25;
    this.L = [];
    this.prog = new Float32Array(CW * CH);
    this.scuff = new Uint8Array(CW * CH);
    for (let cy = 0; cy < CH; cy++) for (let cx = 0; cx < CW; cx++) {
      const i = cy * CW + cx;
      const n = vn2(cx * 0.22, cy * 0.22, sd);
      const depth = clamp(Math.round(2 + n * 2.4 * deep), 2, 5);
      const L = [];
      const rocky = vn2(cx * 0.3 + 40, cy * 0.3, sd + 7) > 0.6;
      for (let k = 0; k < depth; k++) {
        const topM = vn2(cx * 0.16 + 9, cy * 0.16, sd + 21);
        let m = k === depth - 1 ? (topM > 0.66 ? 'sand' : topM < 0.24 ? 'clay' : 'soil') : (k + Math.floor(n * 3)) % 2 ? 'sand' : 'clay';
        if (rocky && k > 0 && k < depth - 1) m = 'rock';
        L.push(m);
      }
      if (this.cover[i]) L[0] = hsh(cx, cy, sd + 3) < 0.22 ? 'rock' : 'clay';
      this.L[i] = L;
    }
    let peek = null;
    for (let cy = 0; cy < CH && !peek; cy++) for (let cx = 0; cx < CW && !peek; cx++) if (this.cover[cy * CW + cx] > 2) peek = [cx, cy];
    if (peek) for (const [dx, dy] of [[0, 0], [1, 0], [0, 1]]) { const i = (peek[1] + dy) * CW + peek[0] + dx; if (this.L[i] && this.cover[i]) this.L[i] = []; }
  }
  layersAt(cx, cy) { return cx < 0 || cy < 0 || cx >= CW || cy >= CH ? null : this.L[cy * CW + cx]; }
  exposure() {
    let e = 0;
    for (let i = 0; i < CW * CH; i++) if (this.cover[i] && !this.L[i].length) e += this.cover[i];
    return this.total ? e / this.total : 1;
  }
  fossilTop(tx, ty) { // highest fossil voxel at a tray column, -1 none
    const x = tx - this.fx, y = ty - this.fy;
    if (x < 0 || y < 0 || x >= this.rel.w || y >= this.rel.h) return -1;
    return this.rel.top[y * this.rel.w + x];
  }

  // ================================================================ build the diorama
  build() {
    this.gen();
    this.makeScene(0x4e7a34);
    this.lights({ sky: 0xfff0d4, ground: 0x6a5a3a, hemi: 1.35, keyI: 1.15, dir: [-4, 9, 5], extent: 7 });
    const R = this.root;
    // -- the find: its pixel art as a voxel relief, lying at the bottom of the pit
    this.rel = reliefOf(this.fp, { maxH: 3 });
    this.fossil = new THREE.Group();
    this.fossilMesh = voxMesh(this.rel.model, { pivot: [this.fp.w / 2, 0, this.fp.h / 2] });
    this.fossil.add(this.fossilMesh);
    this.fossil.position.set(W(X0 + this.fx + this.fp.w / 2), 0, W(Z0 + this.fy + this.fp.h / 2));
    R.add(this.fossil);
    // its UV twin: the same shape in flat violet, drawn through the dirt while the lamp is on
    const uv = new VoxelModel();
    // only the bone (or amber) glows, not the slab of rock some finds sit in: when the art fills most of its
    // square, the colours along its outer edge are matrix, and so is anything close to them
    const fd = this.fp.d, FW = this.fp.w, FH = this.fp.h, on = (x, y) => x >= 0 && y >= 0 && x < FW && y < FH && fd[(y * FW + x) * 4 + 3] > 127;
    // distance (in px) of every opaque pixel from the outside, so the outline is skipped and the band just
    // inside it tells the matrix colours
    let nOn = 0;
    const dist = new Int16Array(FW * FH).fill(99), q = [];
    for (let y = 0; y < FH; y++) for (let x = 0; x < FW; x++) {
      if (!on(x, y)) { dist[y * FW + x] = 0; continue; }
      nOn++;
      if (!on(x - 1, y) || !on(x + 1, y) || !on(x, y - 1) || !on(x, y + 1)) { dist[y * FW + x] = 1; q.push(y * FW + x); }
    }
    for (let h = 0; h < q.length; h++) {
      const j = q[h], x = j % FW, y = (j / FW) | 0;
      for (const [nx, ny] of [[x - 1, y], [x + 1, y], [x, y - 1], [x, y + 1]]) {
        if (nx < 0 || ny < 0 || nx >= FW || ny >= FH) continue;
        const n = ny * FW + nx;
        if (dist[n] > dist[j] + 1) { dist[n] = dist[j] + 1; q.push(n); }
      }
    }
    // the band's main colours (a fin or tail that reaches the edge is only a small share of it)
    const band = new Map();
    let nBand = 0;
    for (let j = 0; j < FW * FH; j++) if (dist[j] >= 2 && dist[j] <= 3) { nBand++; const c = (fd[j * 4] << 16) | (fd[j * 4 + 1] << 8) | fd[j * 4 + 2]; band.set(c, (band.get(c) || 0) + 1); }
    const edge = [...band.entries()].filter((e) => e[1] > nBand * 0.12).map(([c]) => [c >> 16, (c >> 8) & 255, c & 255]);
    const slab = nOn / (FW * FH) > 0.6 && this.F.group !== 'egg' ? edge : null;
    const isSlab = (i) => slab && (dist[i >> 2] <= 1 || slab.some((c) => Math.abs(c[0] - fd[i]) + Math.abs(c[1] - fd[i + 1]) + Math.abs(c[2] - fd[i + 2]) < 24));
    for (const [k] of this.rel.model.vox) {
      const x = (k & 1023) - 512, y = ((k >> 10) & 1023) - 512, z = ((k >> 20) & 1023) - 512;
      const i = (z * this.fp.w + x) * 4;
      if (isSlab(i)) continue;
      const lum = (fd[i] + fd[i + 1] + fd[i + 2]) / 765;
      uv.set(x, y, z, lum < 0.25 ? 0x7a4ad8 : (x + z) % 4 === 0 ? 0xf0e4ff : lum > 0.6 ? 0xd8c4ff : 0xb890ff);
    }
    this.uvMat = new THREE.MeshBasicMaterial({ vertexColors: true, depthTest: false, depthWrite: false, transparent: true, opacity: 1 });
    const uvGeo = uv.build({ pivot: [this.fp.w / 2, 0, this.fp.h / 2], scale: V, ao: false });
    this.uvMesh = new THREE.Mesh(uvGeo, this.uvMat);
    this.uvMesh.userData.own = true;
    this.uvMesh.renderOrder = 20;
    this.uvMesh.visible = false;
    this.fossil.add(this.uvMesh);
    // -- the dirt (chunked; rebuilt where it changes)
    this.dirt = new HField(R, { w: TW, d: TH, ox: X0, oz: Z0, chunk: 24, scale: V, perFrame: 3, cols: (x, z, put) => this.dirtCol(x, z, put) });
    this.dirt.update(true);
    // -- the pit's rim and the meadow
    this.buildRim(R);
    this.buildMeadow(R);
    // -- the cloth with the tools, the condition bones, the tape measure
    this.buildKit(R);
    // -- set dressing from the game's own dig models
    try { const b = makeSieveBench(); b.position.set(W(TW / 2 + 22), W(GROUND + 1), W(-TH / 2 - 26)); b.rotation.y = -0.35; R.add(b); } catch { /* ignore */ }
    try { const t = makeFieldTent(); t.position.set(W(-TW / 2 - 10), W(GROUND + 1), W(-TH / 2 - 52)); t.rotation.y = 0.4; R.add(t); } catch { /* ignore */ }
    // -- Snapp at the back right corner of the pit
    this.addSnapp(W(TW / 2 + 15), W(-TH / 2 + 4), -0.8, 0.92);
    if (this.snapp) this.snapp.root.position.y = W(GROUND + 1);
    this.parts.floorAt = (x, z) => this.heightAtW(x, z);
    this.parts.u = V * 1.1;
    // camera: the whole pit, the cloth and Snapp; three-quarter view from the front right
    this.frame({ target: new THREE.Vector3(W(-3), 0.1, W(1)), w: W(TW + 104), h: W(TH + 58), yaw: 0.32, pitch: 0.9 });
  }
  dirtCol(x, z, put) {
    const cx = Math.floor(x / CS), cy = Math.floor(z / CS), i = cy * CW + cx;
    const L = this.L[i], n = L.length, sd = this.seed;
    const vx = x + X0, vz = z + Z0;
    put(-1, tone(vx, -1, vz, P.floor, P.floorD, 0x4a3424, 0.2, 0.1)); // the damp pit floor
    const ft = this.fossilTop(x, z);
    for (let k = 0; k < n; k++) {
      const m = L[k], C = MAT[m] || MAT.soil;
      for (let yy = 0; yy < LT; yy++) {
        const y = k * LT + yy;
        if (y <= ft) continue; // the find is here
        const top = k === n - 1 && yy === LT - 1;
        const tex = vn2(vx * 0.45, vz * 0.45 + y * 0.7, sd + k * 5);
        let c = C[tex < 0.32 ? 1 : tex > 0.7 ? 2 : 0];
        if (m === 'rock' && ((vx + vz * 2 + y) % 7 === 0 || hsh(vx >> 1, vz >> 1, sd + y) < 0.08)) c = 0x5e5a66;
        if (hsh(vx >> 1, vz >> 1, sd + 9 + y) < 0.03) c = (vx & 1) || (vz & 1) ? 0x847868 : 0xb0a490; // pebbles
        if (top && m === 'soil' && n >= 4 && hsh(vx, vz >> 1, sd + 13) < 0.06) c = 0x6a9a3a; // roots and moss on top
        if (top && this.scuff[i] && hsh(vx, vz, sd + 31) < 0.45) c = shadeHex(c, 1.14); // brushed at
        if (top && this.cover[i] && n === 1 && hsh(vx, vz, sd + 41) > 0.93) c = P.boneL; // a fleck of bone
        put(y, c);
      }
    }
  }
  buildRim(R) {
    // the cut walls of the pit (strata) and a grassy lip, 12 voxels wide around the tray
    const M = 12, sd = this.seed;
    const rim = new HField(R, {
      w: TW + M * 2, d: TH + M * 2, ox: X0 - M, oz: Z0 - M, chunk: 36, perFrame: 99, scale: V,
      cols: (x, z, put) => {
        const tx = x - M, tz = z - M;
        if (tx >= 0 && tz >= 0 && tx < TW && tz < TH) return;
        const dIn = Math.max(-tx - 1, tx - TW, -tz - 1, tz - TH, 0); // distance from the pit wall
        const vx = tx + X0, vz = tz + Z0;
        const lip = dIn === 0 && hsh(vx, vz, sd + 5) < 0.3 ? -1 : 0; // a crumbly lip
        const y0 = dIn <= 2 ? -3 : GROUND - 2;
        for (let y = y0; y <= GROUND + lip; y++) {
          const w = y + Math.sin(vx * 0.09 + vz * 0.07) * 1.4;
          let c;
          if (y >= GROUND - 1 + lip) c = y === GROUND + lip ? tone(vx, y, vz, P.grass, P.grassD, P.grassL, 0.22, 0.16) : tone(vx, y, vz, P.soilD, 0x3a2818, P.soil, 0.2, 0.1);
          else if (w > 6.5) c = tone(vx, y, vz, P.soil, P.soilD, P.soilL, 0.18, 0.14);
          else if (w > 4) c = tone(vx, y, vz, P.sand, P.sandD, P.sandL, 0.2, 0.15);
          else if (w > 1.5) c = tone(vx, y, vz, P.clay, P.clayD, P.clayL, 0.2, 0.15);
          else c = tone(vx, y, vz, P.rock, P.rockD, P.rockL, 0.22, 0.14);
          if (y < GROUND - 1 && hsh(vx >> 1, y, sd + 61) < 0.025) c = P.boneD; // old bone scraps in the wall
          if (y === GROUND - 2 && hsh(vx, vz, sd + 71) < 0.1) c = P.root;
          put(y, c);
        }
        if (dIn > 0 && hsh(vx, vz, sd + 81) < 0.05) put(GROUND + 1, hsh(vx, vz, 82) < 0.5 ? P.grassL : P.grassD); // grass blades
      },
    });
    rim.update(true);
    // string-line stakes at the corners, flagged, with the survey string along the rim
    const st = new VoxelModel();
    const corners = [[-1, -1], [TW, -1], [-1, TH], [TW, TH]].map(([x, z]) => [x + X0 + (x < 0 ? -2 : 2), z + Z0 + (z < 0 ? -2 : 2)]);
    for (const [x, z] of corners) {
      for (let y = GROUND + 1; y <= GROUND + 9; y++) { st.set(x, y, z, y === GROUND + 9 ? P.woodDD : tone(x, y, z, P.wood, P.woodD, P.woodL, 0.2, 0.2)); st.set(x + 1, y, z, P.woodD); }
      for (let y = GROUND + 6; y <= GROUND + 7; y++) for (let k = 2; k <= 5; k++) st.set(x + k, y - (k > 3 ? 1 : 0), z, (k + y) % 2 ? P.flag : P.flagD);
    }
    const line = (a, b) => { const n = Math.max(Math.abs(b[0] - a[0]), Math.abs(b[1] - a[1])); for (let k = 0; k <= n; k++) st.set(Math.round(a[0] + (b[0] - a[0]) * k / n), GROUND + 5, Math.round(a[1] + (b[1] - a[1]) * k / n), k % 6 ? P.rope : 0xc0ac78); };
    line(corners[0], corners[1]); line(corners[2], corners[3]); line(corners[0], corners[2]); line(corners[1], corners[3]);
    R.add(voxMesh(st));
  }
  buildMeadow(R) {
    // the meadow beyond the rim at the world's own 0.1 voxels, flat with a gentle roll, tufts and stones
    const sd = this.seed, M = 12;
    const ix0 = Math.floor((X0 - M) / 2), ix1 = Math.ceil((X0 + TW + M) / 2), iz0 = Math.floor((Z0 - M) / 2), iz1 = Math.ceil((Z0 + TH + M) / 2);
    const g = new HField(R, {
      w: 170, d: 140, ox: -85, oz: -70, chunk: 34, perFrame: 99, scale: V * 2,
      cols: (x, z, put) => {
        const vx = x - 85, vz = z - 70;
        if (vx >= ix0 && vx < ix1 && vz >= iz0 && vz < iz1) return;
        const roll = vn2(vx * 0.08, vz * 0.08, sd + 3);
        const n = vn2(vx * 0.11, vz * 0.11, sd + 4) + (hsh(vx, vz, sd + 2) - 0.5) * 0.12; // broad patches, a dithered edge
        const top = 4 + (roll > 0.74 ? 1 : 0);
        const gc = n > 0.66 ? P.grassL : n < 0.3 ? P.grassD : P.grass;
        for (let y = 3; y <= top; y++) put(y, y === top ? gc : P.soilD);
        // clumps of taller blades and little flower patches, clustered (never an even sprinkle)
        const clump = hsh(vx >> 2, vz >> 2, sd + 9) < 0.16, patch = hsh(vx >> 3, vz >> 3, sd + 19) < 0.07;
        if (clump && hsh(vx, vz, sd + 10) < 0.35) put(top + 1, n > 0.5 ? P.grassL : P.grass);
        else if (patch && (vx & 1) && (vz & 1) && hsh(vx, vz, sd + 11) < 0.3) put(top + 1, [0xfff4d8, 0xffe27a, 0xf2a0b8][(vx >> 3 & 1) + (vz >> 3 & 1)]);
      },
    });
    g.group.position.y = W(GROUND + 1) - 5 * V * 2; // its top (row 4) meets the rim's grass
    g.update(true);
    this.meadow = g;
    // tufts that sway (each its own little mesh), hand-placed off the paths
    this.tufts = [];
    const tuftModel = (k) => { const v = new VoxelModel(); const n = 4 + (k % 3); for (let b = 0; b < n; b++) { const bx = Math.round((b - n / 2) * 1.3), h = 4 + ((b * 7 + k) % 4); for (let y = 0; y < h; y++) v.set(bx + Math.round((y / h) * (b - n / 2) * 0.8), y, (b % 2), y > h - 2 ? P.grassL : y < 2 ? P.grassDD : P.grass); } if (k % 4 === 0) { v.set(0, 7, 0, 0xffe27a).set(1, 7, 0, 0xffe27a).set(0, 8, 0, 0xfff4b0); } return v; };
    const spots = [[-5.2, -2.6], [-4.7, 2.3], [-2.4, 2.75], [1.2, 2.8], [3.6, 2.4], [4.6, 0.9], [-5.6, 0.4], [-3.3, -2.9], [2.2, -2.85], [5.2, -2.2], [-1.0, -3.0], [4.2, 3.2], [-6.0, 2.9], [0.2, 3.3]];
    spots.forEach(([x, z], k) => {
      const m = voxMesh(tuftModel(k), { pivot: [0, 0, 0] });
      const t = new THREE.Group(); t.add(m); t.position.set(x, W(GROUND + 1), z); t.rotation.y = hsh(k, 3, 1) * 3;
      R.add(t); this.tufts.push(t);
    });
    // a couple of hand-shaped stones by the rim
    const stone = (k) => { const v = new VoxelModel(); for (let x = -5; x <= 5; x++) for (let z = -4; z <= 4; z++) { const r = Math.hypot(x / 5.4, z / 4.2) + (hsh(x, z, k) - 0.5) * 0.25; if (r > 1) continue; const h = Math.round((1 - r) * 5 + hsh(x >> 1, z >> 1, k) * 1.5); for (let y = 0; y <= h; y++) v.set(x, y, z, y === h ? (x + z < -2 ? P.stoneL : P.stone) : P.stoneD); } return v; };
    [[W(X0 - 8), W(Z0 + 30)], [W(X0 + TW + 7), W(Z0 + TH - 10)], [W(-20), W(Z0 + TH + 9)]].forEach(([x, z], k) => { const m = voxMesh(stone(k + 3)); m.position.set(x, W(GROUND + 1), z); m.rotation.y = k; R.add(m); });
  }
  buildKit(R) {
    const y0 = W(GROUND + 1);
    // the canvas cloth, left of the pit: hemmed, creased, a corner flipped over
    const cl = new VoxelModel();
    const cw = 30, cd = 56;
    for (let x = 0; x < cw; x++) for (let z = 0; z < cd; z++) {
      if (x > cw - 6 && z > cd - 6 && x + z > cw + cd - 8) continue; // the flipped corner
      const hem = x === 0 || z === 0 || x === cw - 1 || z === cd - 1;
      const crease = z === 18 || z === 37 || x === 15;
      const c = hem ? P.canvasD : crease ? 0xc8b888 : ((x * 3 + z) % 11 === 0 ? P.canvasL : tone(x, 0, z, P.canvas, P.canvasD, P.canvasL, 0.1, 0.1));
      cl.set(x, 0, z, c);
      if (hem && (x + z) % 3 === 0) cl.set(x, 1, z, 0x8a6a44); // stitches
    }
    for (let k = 0; k < 6; k++) for (let j = 0; j <= k; j++) cl.set(cw - 6 + k, 1, cd - 1 - j, k === j ? P.canvasD : P.canvasL);
    this.cloth = voxMesh(cl);
    this.cloth.position.set(W(X0 - 13 - cw), y0, W(-cd / 2 + 2));
    R.add(this.cloth);
    const cx = W(X0 - 13 - cw / 2), cz0 = W(-cd / 2 + 2);
    // the tools: half-scale voxels for detail
    const hv = HV;
    // each tool hangs from its working tip (bristles, pick point, lens), so it can be put right on the dirt
    const mk = (model, glow, tip) => {
      const g = new THREE.Group(), inner = new THREE.Group();
      inner.add(voxMesh(model, { scale: hv }));
      if (glow) { this.lens = voxMesh(glow, { scale: hv, glow: true }); inner.add(this.lens); }
      inner.position.set(-tip[0] * hv, -tip[1] * hv, -tip[2] * hv);
      g.add(inner);
      return g;
    };
    this.tools = {};
    const L = lampModel();
    const defs = [
      ['brush', mk(brushModel(), null, [-9, 0.5, 0.5]), [-0.17, 0.04, W(10)], 'Brush', '1 · scrub the soft dirt'],
      ['pick', mk(pickModel(), null, [-10, 25, 0.5]), [-0.05, 0.03, W(20)], 'Pick', '2 · breaks rock, and bone'],
      ...(this.has('r_dig_lamp') ? [['lamp', mk(L.v, L.G, [-3, 0.5, 0.5]), [-0.15, 0.06, W(42)], 'UV Lamp', '3 · hold: bone glows']] : []),
    ];
    for (const [id, g, [dx, dy, dz], name, sub] of defs) {
      const rest = { pos: new THREE.Vector3(cx + dx, y0 + dy, cz0 + dz), rot: new THREE.Euler(0, id === 'brush' ? 0.15 : 0, 0) };
      if (id === 'pick') rest.rot.set(-Math.PI / 2, 0, 0);
      g.position.copy(rest.pos); g.rotation.copy(rest.rot);
      R.add(g);
      const T = { id, g, rest, name, held: 0 };
      this.tools[id] = T;
      this.pickable(g, { label: name, sub, dy: 0.18, onClick: () => this.setTool(id), enabled: () => this.tool !== id && !this.done });
    }
    // the condition gauge: four bones on a little board at the top of the cloth
    const bd = new VoxelModel();
    for (let x = 0; x < 26; x++) for (let z = 0; z < 9; z++) bd.set(x, 0, z, (z === 0 || z === 8 || x === 0 || x === 25) ? P.woodD : tone(x, 0, z, P.plank, P.wood, P.woodL, 0.15, 0.12));
    this.board = voxMesh(bd, { scale: V });
    this.board.position.set(cx - W(13), y0 + W(1), cz0 - W(14));
    R.add(this.board);
    this.bones = [];
    for (let k = 0; k < 4; k++) {
      const g = new THREE.Group();
      g.add(voxMesh(boneModel(0), { scale: V * 0.5 }));
      g.position.set(cx - W(13) + W(3.5 + k * 6.2), y0 + W(2), cz0 - W(14) + W(4.5));
      g.rotation.y = Math.PI / 2;
      R.add(g); this.bones.push(g);
    }
    this.pickable(this.board, { label: 'Condition', sub: () => condOf(this.cracks).name, dy: 0.2 });
    // the tape measure: a case at the front-left corner, its yellow tape pulling out along the front edge
    const tc = new VoxelModel();
    for (let x = -6; x <= 6; x++) for (let y = 0; y <= 12; y++) for (let z = -4; z <= 4; z++) {
      const r = Math.hypot(x, y - 6) + (Math.abs(x) > 4 && Math.abs(y - 6) > 4 ? 0.6 : 0);
      if (r > 6.4) continue;
      const face = Math.abs(z) === 4;
      tc.set(x, y, z, face && r < 2.2 ? (r < 1 ? P.steelD : P.steelL) : face && r > 5.2 ? 0xa82a24 : face && x + y < 5 ? 0xf06a4a : face ? P.red : y > 9 ? 0xf06a4a : 0xb83a2e);
    }
    for (let y = 2; y <= 10; y++) tc.set(-7, y, 0, P.steelD).set(-7, y, 1, P.steelD); // belt clip
    for (let z = -1; z <= 1; z++) tc.set(2, 13, z, P.yellow).set(3, 13, z, P.yellow); // the stop button
    for (let y = 0; y <= 2; y++) for (let z = -1; z <= 1; z++) tc.set(7, y, z, y === 2 ? P.brass : P.yellow); // the tape's hook
    this.tapeCase = voxMesh(tc, { scale: V * 0.8 });
    this.tapeCase.rotation.y = Math.PI / 2 - 0.2;
    const tz = W(Z0 + TH + 5);
    this.tapeCase.position.set(W(X0 - 6), y0, tz);
    R.add(this.tapeCase);
    this.tape = [];
    const seg = (k) => { const v = new VoxelModel(); for (let x = 0; x < 3; x++) for (let z = -1; z <= 1; z++) v.set(x, 0, z, x === 0 ? (k % 5 === 0 ? P.red : P.ink) : z === -1 && x === 1 && k % 5 === 0 ? P.ink : P.yellow); return v; };
    for (let k = 0; k < 40; k++) { const m = voxMesh(seg(k)); m.position.set(W(X0 + k * 3), y0, tz); m.visible = false; R.add(m); this.tape.push(m); }
    this.pickable(this.tapeCase, { label: 'Uncovered', sub: () => Math.round(this.exposure() * 100) + '%', dy: 0.2 });
  }

  // ================================================================ input
  heightAtW(x, z) { // world surface height at a world point
    const tx = Math.floor(x / V - X0), tz = Math.floor(z / V - Z0);
    if (tx >= 0 && tz >= 0 && tx < TW && tz < TH) {
      const L = this.L[Math.floor(tz / CS) * CW + Math.floor(tx / CS)];
      if (L.length) return W(L.length * LT);
      return W(Math.max(0, this.fossilTop(tx, tz) + 1));
    }
    return W(GROUND + 1);
  }
  hitPit(sx, sy) {
    const ray = this.ray(sx, sy);
    const o = ray.origin, d = ray.direction;
    let t = (1.0 - o.y) / d.y;
    for (let i = 0; i < 320; i++) {
      _v.copy(o).addScaledVector(d, t);
      if (_v.y <= this.heightAtW(_v.x, _v.z)) break;
      t += 0.006;
    }
    return { x: _v.x, y: _v.y, z: _v.z, tx: _v.x / V - X0, ty: _v.z / V - Z0 };
  }
  setPtr(sx, sy) {
    const h = this.hitPit(sx, sy);
    const ox = this.tp.x, oy = this.tp.y;
    this.tp.x = h.tx; this.tp.y = h.ty; this.tp.w = h;
    this.tp.inside = h.tx >= 0 && h.ty >= 0 && h.tx < TW && h.ty < TH;
    if (ox > -90) this.tp.moved += Math.hypot(h.tx - ox, h.ty - oy);
  }
  pointerMove(sx, sy) {
    this.setPtr(sx, sy);
    const p = this.pickAt(sx, sy);
    this.setHover(p && !(this.tool && this.tp.inside && this.ptr?.down) ? p : null);
    this.cursor = this.tool && this.tp.inside ? 'none' : '';
    if (this.el && !this.hover) this.el.style.cursor = this.cursor;
  }
  pointerDown(sx, sy) {
    this.setPtr(sx, sy);
    if (this.done) { if (this.lift > 0.5) this.bag(); return; }
    const p = this.pickAt(sx, sy);
    if (p?.onClick && !(this.tool && this.tp.inside && p.obj === this.cloth)) { p.onClick(); return; }
    if (!this.tool) {
      if (this.tp.inside) { this.say(pick(['Pick a tool first. The BRUSH. Off the cloth.', 'With what, your claws? Tools are on the cloth.']), { mood: 'angry', dur: 2.6 }); this.nudgeTools(); }
      return;
    }
    if (!this.tp.inside) return;
    if (this.tool === 'pick') this.strike();
    if (this.tool === 'lamp') { this.lampOn = true; this.game.audio?.play?.('dig_uv', { volume: 0.35 }); }
  }
  pointerUp() { if (this.tool === 'lamp') this.lampOn = false; }
  onKey(e) {
    if (this.done && (e.code === 'Space' || e.key === 'Enter')) { if (this.lift > 0.5) this.bag(); return true; }
    if (e.key === '1') { this.setTool('brush'); return true; }
    if (e.key === '2') { this.setTool('pick'); return true; }
    if (e.key === '3' && this.tools.lamp) { this.setTool('lamp'); return true; }
    return e.code === 'Space';
  }
  onBack() { this.close(null); }
  nudgeTools() { for (const T of Object.values(this.tools)) if (T.id !== this.tool) T.nudge = 0.5; }
  setTool(id) {
    if (this.done || !this.tools[id]) return;
    if (this.tool === id) return;
    const prev = this.tools[this.tool];
    if (prev) { prev.back = 0; prev.from = prev.g.position.clone(); prev.fromRot = prev.g.rotation.clone(); }
    this.tool = id;
    const T = this.tools[id];
    T.fly = 0; T.from = T.g.position.clone();
    this.lampOn = false;
    this.game.audio?.play?.('place', { volume: 0.35, pitch: id === 'pick' ? 0.85 : 1.15 });
    this.setHover(null);
    if (!this.toldTool) { this.toldTool = true; if (id === 'pick') this.say('The PICK. Hard stuff only. Not near the bone.', { dur: 3 }); }
  }

  // ================================================================ tools (the 2D rules, unchanged)
  cellOf(x, y) { return [Math.floor(x / CS), Math.floor(y / CS)]; }
  wpos(tx, ty, y = null) { return new THREE.Vector3(W(X0 + tx), y ?? this.heightAtW(W(X0 + tx), W(Z0 + ty)), W(Z0 + ty)); }
  popLayer(i, cx, cy, kind) {
    const L = this.L[i];
    const m = L.pop();
    this.prog[i] = 0;
    const was = this.scuff[i]; this.scuff[i] = 0;
    const p = this.wpos(cx * CS + 1.5, cy * CS + 1.5, W((L.length + 1) * LT));
    const c = (MAT[m] || MAT.soil)[0];
    if (kind === 'brush') this.parts.burst(p.x, p.y, p.z, 2, c, 'dust', 0.35);
    else this.parts.burst(p.x, p.y, p.z, 3, c, 'chip', 0.9);
    for (let y = 0; y < CS; y++) for (let x = 0; x < CS; x++) this.dirt.touch(cx * CS + x, cy * CS + y);
    void was;
    if (!L.length && this.cover[i]) {
      if (!this.exposedOnce) { this.exposedOnce = true; this.say(this.F.kind === 'amber' ? 'Ooh. Something SHINY. Easy now.' : 'BONE! There! Easy... easy now...', { mood: 'excited' }); this.react('loupe', 'surprised'); }
      if (Math.random() < 0.35) this.parts.burst(p.x, p.y - W(LT), p.z, 2, this.F.kind === 'amber' ? 0xffc850 : 0xfff8dc, 'spark', 0.4);
      if (this.sfxT <= 0) { this.game.audio?.play?.('dig_glint', { volume: 0.25, pitch: 0.9 + Math.random() * 0.3 }); this.sfxT = 0.18; }
    }
  }
  brush(dt) {
    const rate = 2.4 * (this.has('r_dig_brush') ? 2 : 1);
    const mv = clamp(this.tp.moved / 6, 0.35, 1);
    this.tp.moved = 0;
    const [pcx, pcy] = this.cellOf(this.tp.x, this.tp.y);
    let any = false;
    for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) {
      const cx = pcx + dx, cy = pcy + dy;
      const L = this.layersAt(cx, cy);
      if (!L || !L.length) continue;
      const d = Math.hypot((cx + 0.5) * CS - this.tp.x, (cy + 0.5) * CS - this.tp.y) / CS;
      if (d > 2.3) continue;
      const i = cy * CW + cx;
      this.prog[i] += rate * dt * mv * (1 - d / 2.6);
      any = true;
      if (this.prog[i] > 0.12 && !this.scuff[i]) { this.scuff[i] = 1; for (let y = 0; y < CS; y++) for (let x = 0; x < CS; x++) this.dirt.touch(cx * CS + x, cy * CS + y); }
      if (this.prog[i] >= HP[L[L.length - 1]]) this.popLayer(i, cx, cy, 'brush');
    }
    if (any) {
      const w = this.tp.w;
      if (w && Math.random() < dt * 16) this.parts.add(w.x + (Math.random() - 0.5) * 0.1, w.y + 0.02, w.z + (Math.random() - 0.5) * 0.08, (Math.random() - 0.5) * 0.3, 0.2 + Math.random() * 0.25, (Math.random() - 0.5) * 0.3, 0.8, 0x9a7a5a, 'dust', V * (0.8 + Math.random()));
      if (this.sfxT <= 0) { this.game.audio?.play?.('dig_brush', { volume: 0.22, pitch: 0.9 + Math.random() * 0.25 }); this.sfxT = 0.16; }
    }
  }
  strike() {
    if (this.pickCD > 0) return;
    this.pickCD = 0.24; this.swing = 0.22;
    const [pcx, pcy] = this.cellOf(this.tp.x, this.tp.y);
    const fine = this.has('r_dig_pick');
    let crackAt = null, rock = false;
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
      const centre = !dx && !dy;
      if (!centre && Math.random() < 0.25) continue;
      const cx = pcx + dx, cy = pcy + dy;
      const L = this.layersAt(cx, cy);
      if (!L) continue;
      const i = cy * CW + cx;
      if (!L.length) { if (this.cover[i] && (centre || Math.random() < 0.5)) crackAt = crackAt || [cx, cy]; continue; }
      if (L[L.length - 1] === 'rock') rock = true;
      this.popLayer(i, cx, cy, 'pick');
      if (!L.length && this.cover[i] && Math.random() < (centre ? (fine ? 0.1 : 0.32) : (fine ? 0.04 : 0.14))) crackAt = crackAt || [cx, cy];
    }
    this.rig.shake = Math.max(this.rig.shake || 0, rock ? 0.55 : 0.4);
    this.game.audio?.play?.(rock ? 'dig_pick' : 'dig_thud', { volume: 0.4, pitch: 0.9 + Math.random() * 0.2 });
    const w = this.tp.w;
    if (w) {
      this.parts.burst(w.x, w.y + 0.02, w.z, rock ? 7 : 4, rock ? 0xb4b0b8 : 0x7a5c40, 'chip', 1.1);
      this.parts.burst(w.x, w.y + 0.02, w.z, 3, 0xa08060, 'dust', 0.5);
      if (rock) this.parts.burst(w.x, w.y + 0.05, w.z, 4, 0xfff0b4, 'spark', 0.8);
    }
    if (crackAt) this.crack(crackAt[0], crackAt[1]);
  }
  crack(cx, cy) {
    this.cracks++;
    // a real crack through the find's voxels: a jagged dark line with a lit edge
    const x0 = cx * CS + 1 - this.fx, y0 = cy * CS + 1 - this.fy;
    let x = x0, y = y0, a = Math.random() * Math.PI * 2;
    const rel = this.rel, M = rel.model;
    for (let k = 0; k < 10 + this.cracks * 3; k++) {
      a += (Math.random() - 0.5) * 1.3;
      x += Math.cos(a) * 1.4; y += Math.sin(a) * 1.4;
      const ix = Math.round(x), iy = Math.round(y);
      if (ix < 0 || iy < 0 || ix >= rel.w || iy >= rel.h) continue;
      const t = rel.top[iy * rel.w + ix];
      if (t < 0) continue;
      M.set(ix, t, iy, 0x2a1e14);
      if (t > 0) M.set(ix, t - 1, iy, 0x2a1e14);
      const t2 = rel.top[iy * rel.w + Math.min(rel.w - 1, ix + 1)];
      if (t2 >= 0 && Math.random() < 0.6) M.set(ix + 1, t2, iy, 0xfff6e2);
    }
    this.fossil.remove(this.fossilMesh); this.fossilMesh.geometry.dispose();
    this.fossilMesh = voxMesh(M, { pivot: [this.fp.w / 2, 0, this.fp.h / 2] });
    this.fossil.add(this.fossilMesh);
    // a bone on the board snaps
    const b = this.bones[Math.min(3, this.cracks - 1)];
    if (b && !b.userData.broken) {
      b.userData.broken = true;
      b.clear();
      const l = voxMesh(boneModel(-1), { scale: V * 0.5 }), r = voxMesh(boneModel(1), { scale: V * 0.5 });
      l.position.x = -0.015; l.rotation.y = 0.22; r.position.x = 0.015; r.rotation.y = -0.3; r.position.z = 0.01;
      b.add(l, r);
      b.getWorldPosition(_v); this.parts.burst(_v.x, _v.y + 0.04, _v.z, 5, P.bone, 'chip', 0.5);
    }
    this.rig.shake = 0.9;
    this.flash = 0.4;
    this.game.audio?.play?.('dig_crack', { volume: 0.55 });
    const w = this.wpos(cx * CS + 1.5, cy * CS + 1.5);
    this.parts.burst(w.x, w.y + 0.02, w.z, 6, P.bone, 'chip', 0.7);
    this.say(['CRACK. ...Careful!', 'Oof. That was the BONE.', 'Gently! GENTLY!', 'I felt that. In my SHELL.'][Math.min(3, this.cracks - 1)], { mood: 'shout', dur: 2.4 });
    this.react(this.cracks >= 2 ? 'grumble' : 'snap', 'grumpy');
  }

  // ================================================================ per frame
  onIn() {
    const R = this.F.r;
    this.label('site', { html: `${esc(this.siteName)}<small style="color:${RARITY_COLORS[R]}">${esc(RAR_HINT[R])}</small>`, cls: 'f3d-site', x: innerWidth / 2, y: 26 });
    setTimeout(() => this.label('site', null), 3600);
    setTimeout(() => {
      if (this.closed) return;
      this.say(this.tip || 'Brush near the bone. Pick the hard stuff. Tools are on the cloth.', { dur: 4 });
      this.react('wave', 'neutral');
      this.label('cta', { html: 'Pick up a tool', cls: 'f3d-cta', at: this.cloth, dy: 0.35 });
    }, 700);
  }
  tick(dt) {
    this.sfxT -= dt; this.pickCD -= dt; this.swing = Math.max(0, this.swing - dt);
    const held = this.ptr?.down && this.tp.inside;
    if (!this.done && held && this.tool === 'brush') this.brush(dt);
    if (this.tool === 'lamp' && !this.ptr?.down) this.lampOn = false;
    if (this.tool && this.labels.has('cta') && !this.done) this.label('cta', null);
    // the tools: the one in use floats over the pointer, the rest lie on the cloth
    for (const T of Object.values(this.tools)) this.moveTool(T, dt);
    // UV lamp: the light drops to violet, the bone shows through
    const uv = this.lampOn ? 1 : 0;
    this.uvK = (this.uvK || 0) + (uv - (this.uvK || 0)) * Math.min(1, dt * 12);
    const k = this.uvK;
    this.hemi.intensity = this.base.hemi * (1 - k * 0.62);
    this.key.intensity = this.base.keyI * (1 - k * 0.8);
    this.hemi.color.copy(this.base.sky).lerp(_c3.setHex(0x9a7ae8), k);
    this.uvMesh.visible = k > 0.4 && this.lift < 0;
    if (this.uvMesh.visible) { const st = Math.floor(this.time * 8) % 3; this.uvMat.color.setScalar([1, 0.82, 0.92][st]); }
    // the dirt rebuilds where it changed
    this.dirt.update();
    // the tape measure pulls out
    const e = this.exposure();
    const n = Math.round(clamp(e / 0.9, 0, 1) * this.tape.length);
    for (let i = 0; i < this.tape.length; i++) this.tape[i].visible = i < n;
    if (!this.done && e >= 0.9) this.extract();
    // the lift: the find rises out of its bed, turns a little, glints
    if (this.lift >= 0) {
      this.lift += dt;
      const k2 = ease(Math.min(1, this.lift / 0.9));
      this.fossil.position.y = k2 * 0.42 + Math.sin(this.time * 2.2) * 0.015 * k2;
      this.fossil.rotation.y = Math.sin(this.time * 0.9) * 0.18 * k2;
      this.fossil.rotation.x = -0.35 * k2;
      if (Math.random() < dt * 5) { this.fossil.getWorldPosition(_v); this.parts.add(_v.x + (Math.random() - 0.5) * W(this.fp.w), _v.y + 0.08, _v.z + (Math.random() - 0.5) * W(this.fp.h) * 0.5, 0, 0.4, 0, 0.6, this.F.kind === 'amber' ? 0xffc850 : 0xfffbe8, 'spark', V * 0.8); }
      if (this.bagT != null) {
        this.bagT += dt;
        const b = Math.min(1, this.bagT / 0.45);
        this.fossil.position.y = 0.42 + b * b * 1.4;
        this.fossil.scale.setScalar(1 - b * 0.7);
        this.fossil.rotation.y += dt * 9;
        if (b >= 1 && this.phase === 'in') this.leave();
      }
    }
    // grass sways in a light breeze
    for (let i = 0; i < this.tufts.length; i++) { const t = this.tufts[i]; t.rotation.z = Math.sin(this.time * 1.7 + i * 1.3) * 0.08 + Math.sin(this.time * 0.6 + i) * 0.05; }
    // Snapp leans to watch the pointer when you work near him
    if (this.snapp && this.tp.inside && this.tool) { const s = this.snapp.root.position; this.snappLook = Math.atan2(W(X0) + this.tp.x * V - s.x, W(Z0) + this.tp.y * V - s.z); } else this.snappLook = null;
    this.mutT = (this.mutT ?? 9) - dt;
    if (this.mutT <= 0 && !this.done) { this.mutT = 11 + Math.random() * 8; if (this.tool && Math.random() < 0.6) this.say(pick(SNAPP.idle), { dur: 3 }); }
  }
  moveTool(T, dt) {
    const g = T.g;
    if (T.nudge > 0) { T.nudge -= dt; g.position.y = T.rest.pos.y + Math.abs(Math.sin(T.nudge * 18)) * 0.05; }
    if (this.tool !== T.id) {
      if (T.back != null) {
        T.back += dt;
        const k = ease(Math.min(1, T.back / 0.3));
        g.position.lerpVectors(T.from, T.rest.pos, k); g.position.y += Math.sin(k * Math.PI) * 0.2;
        g.rotation.set(T.fromRot.x + (T.rest.rot.x - T.fromRot.x) * k, T.fromRot.y + (T.rest.rot.y - T.fromRot.y) * k, T.fromRot.z + (T.rest.rot.z - T.fromRot.z) * k);
        if (k >= 1) T.back = null;
      } else if (!(T.nudge > 0)) { g.position.copy(T.rest.pos); g.rotation.copy(T.rest.rot); }
      if (T.id === 'lamp' && this.lens) this.lens.visible = true;
      return;
    }
    // held: hover over where the pointer hits the ground
    const w = this.tp.w || { x: 0, y: W(GROUND), z: 0 };
    const down = this.ptr?.down && this.tp.inside;
    let rot, off;
    if (T.id === 'brush') {
      const wig = down ? Math.sin(this.time * 34) * 0.025 : 0;
      rot = _e.set(0, 0.35, 0.8 + (down ? -0.12 : 0));
      off = new THREE.Vector3(wig, down ? 0.01 : 0.07, wig * 0.6);
    } else if (T.id === 'pick') {
      const up = this.swing > 0 ? Math.sin((this.swing / 0.22) * Math.PI) : 0;
      const ready = this.pickCD > 0 ? 0 : 1;
      rot = _e.set(0, 0.3, 2.2 + up * 0.45 + ready * 0.2);
      off = new THREE.Vector3(0, 0.01 + up * 0.12 + ready * 0.06, 0);
    } else {
      rot = _e.set(0, -0.4, Math.PI / 2 - 0.12);
      off = new THREE.Vector3(0, down ? 0.2 : 0.28, 0);
    }
    const goal = new THREE.Vector3(w.x, w.y, w.z).add(off);
    if (T.fly != null) {
      T.fly += dt;
      const k = ease(Math.min(1, T.fly / 0.28));
      g.position.lerpVectors(T.from, goal, k); g.position.y += Math.sin(k * Math.PI) * 0.2;
      if (k >= 1) T.fly = null;
    } else g.position.lerp(goal, Math.min(1, dt * 22));
    g.rotation.x += (rot.x - g.rotation.x) * Math.min(1, dt * 14);
    g.rotation.y += (rot.y - g.rotation.y) * Math.min(1, dt * 14);
    g.rotation.z += (rot.z - g.rotation.z) * Math.min(1, dt * 14);
  }

  // ================================================================ the end
  extract() {
    this.done = true;
    this.lampOn = false;
    for (let i = 0; i < CW * CH; i++) if (this.cover[i] && this.L[i].length) { const cx = i % CW, cy = (i / CW) | 0; while (this.L[i].length) this.popLayer(i, cx, cy, 'brush'); }
    this.dirt.update(true);
    // the held tool goes back on the cloth
    const T = this.tools[this.tool];
    if (T) { T.back = 0; T.from = T.g.position.clone(); T.fromRot = T.g.rotation.clone(); }
    this.tool = null;
    this.cursor = '';
    setTimeout(() => {
      if (this.closed) return;
      this.lift = 0;
      const R = this.F.r, C = condOf(this.cracks);
      this.game.audio?.play?.(['reveal_common', 'reveal_common', 'reveal_rare', 'reveal_epic', 'reveal_legendary'][R] || 'reveal_rare', { volume: 0.5 });
      this.fossil.getWorldPosition(_v);
      this.parts.burst(_v.x, _v.y + 0.1, _v.z, 16, this.F.kind === 'amber' ? 0xffd27a : 0xfffbe8, 'spark', 1.2);
      this.parts.burst(_v.x, _v.y + 0.05, _v.z, 10, 0x9a7a5a, 'dust', 0.8);
      this.say(pick(SNAPP.dug[C.id] || SNAPP.dug.good), { mood: this.cracks ? 'normal' : 'excited', dur: 4 });
      this.react(this.cracks === 0 ? 'happy' : this.cracks >= 2 ? 'grumble' : 'loupe', this.cracks === 0 ? 'proud' : this.cracks >= 2 ? 'grumpy' : 'neutral');
      this.showTag();
    }, 420);
  }
  showTag() {
    const C = condOf(this.cracks), R = this.F.r;
    this.tagPos = this.tagAt();
    const el = this.label('tag', {
      html: `<div class="nm">Unidentified find</div><span class="rr" style="background:${RARITY_COLORS[R]}">${esc(RARITY_NAMES[R])} ${this.F.kind === 'amber' ? 'amber' : 'fossil'}</span>
        <div class="er">Still crusted. Snapp's bench will clean it.</div><div class="go">Into the bag<kbd>Space</kbd></div><span class="st" style="color:${C.color}">${esc(C.stamp)}</span>`,
      cls: 'f3d-tag' + (this.tagLeft ? ' left' : ''), at: this.tagPos, dy: 0, dx: 0,
    });
    if (el) { el.style.backgroundImage = `url("${tagURL(150, 62, this.seed % 7)}")`; el.style.cursor = 'pointer'; el.addEventListener('pointerdown', (e) => { e.stopPropagation(); this.bag(); }); }
    this.game.audio?.play?.('tag', { volume: 0.35 });
  }
  tagAt() {
    const p = new THREE.Vector3(); this.fossil.getWorldPosition(p);
    const q = this.rig.worldToScreen(p, this.R);
    this.tagLeft = q.x > innerWidth * 0.55; // the side with room
    p.x += (this.tagLeft ? -1 : 1) * (W(this.fp.w / 2) + 0.06); p.y = 0.6;
    return p;
  }
  bag() {
    if (this.bagT != null || this.phase !== 'in') return;
    this.result = { find: this.F.id, cracks: this.cracks, cond: Math.min(3, this.cracks) };
    this.bagT = 0;
    this.label('tag', null);
    this.game.audio?.play?.('bag_rustle', { volume: 0.4 });
  }
  /** API: close(result | null) — Leave it / done */
  close(result = null) {
    if (result) this.result = result;
    if (this.phase === 'in') this.leave();
    else if (this.phase === 'zoom' || this.phase === 'irisin') this.abort();
  }
  onClosed() {
    if (this.phase === 'irisout' || this.closed) { /* normal */ }
    if (!this.result) this.game.audio?.play?.('close', { volume: 0.3 });
    try { this.onDone(this.result); } catch (e) { console.warn('[dig3d] done', e); }
  }
  onDispose() {
    this.dirt?.dispose();
    this.uvMat?.dispose();
  }
}
const _c3 = new THREE.Color();
