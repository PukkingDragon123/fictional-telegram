// [v36 fossil3d] Prof. Snapp's LAB BENCH as a 3D voxel scene (replaces the flat panel of
// src/ui/dig/LabBench.js, kept behind BENCH_3D.on). Inside his hut, at his workbench:
//   - the CRATE of finds (each a crusted lump, its own crust art in voxels): click one, it hops onto the mat
//   - the green cutting MAT under the desk LAMP and the MAGNIFIER on its arm: hold and drag to scrub the
//     crust off, voxel by voxel; the find (its pixel art as a voxel relief) comes out, Snapp names it
//   - then put it somewhere: the glass DISPLAY CASE (on show), the coin TIN (sell) or the bench DRAWER (keep)
//   - the COLLECTION: the specimen cabinet on the wall (every find, dark plaster for the ones not found yet;
//     click one you keep to put it on show) and the case itself (click a find in it to take it down)
//   - the VIAL stand (after the research): 1 amber + 3 cleaned fossils -> a Primordial Vial
//
//   openLabBench3D(sys, { tab })  sys = game.digsite   tab: 'bench' | 'collection' | 'vial' (where the camera looks)
import * as THREE from 'three';
import { FIND_BY_ID, FINDS, RARITY_COLORS, RARITY_NAMES, CONDITIONS, findValue, GROUP_NAMES } from '../../../data/digFinds.js';
import { SNAPP } from '../../../data/digDialogue.js';
import { findPix, crustPix } from '../../../ui/dig/findArt.js';
import { makeDisplayCase, makeFindMini } from '../../../entities/digModels.js';
import { Stage, HField, P, VoxelModel, voxMesh as voxMeshK, reliefOf, hsh, tone, clamp, ease, shadeHex, brushModel, pickModel, highlight, esc } from './kit.js';
import { tagURL } from './css.js';

const V = 0.025; // props, the mat, the find
const S = 0.05; // the room: floor, wall, bench body
const TOP = 0.65; // bench top height (13 room voxels): Snapp's belly
const MATY = TOP + V; // the mat's top
const voxMesh = (m, o = {}) => voxMeshK(m, { scale: V, ...o }); // this scene's voxel size unless told
const pick = (a) => a[Math.floor(Math.random() * a.length)];
const fromName = (s) => (!s || /debug|test|todo|dev\b/i.test(String(s)) ? 'The Bluff' : String(s));
const _v = new THREE.Vector3(), _c = new THREE.Color();
const MAT_C = new THREE.Vector3(-0.05, MATY, 0.12);

let current = null;
export function openLabBench3D(sys, opts = {}) {
  current?.close?.();
  current = new LabBench3D(sys, opts);
  return current;
}
export const labBench3DOpen = () => !!current;

class LabBench3D extends Stage {
  constructor(sys, { tab = 'bench', from = null } = {}) {
    super(sys.game, { from, cls: 'f3d-bench' });
    this.sys = sys;
    this.tab = tab;
    this.spec = null; // the specimen on the mat: { it, rel, crust, ... }
    this.busy = 0;
    this.lastHit = null;
  }

  // ================================================================ build
  build() {
    this.makeScene(0x2a1c14);
    this.lights({ sky: 0xffe6c8, ground: 0x5a4030, hemi: 1.35, key: 0xfff0d8, keyI: 1.0, dir: [-3.5, 6, 4.5], extent: 5 });
    const R = this.root;
    this.buildRoom(R);
    this.buildBench(R);
    this.buildLamp(R);
    this.buildMagnifier(R);
    this.buildCase(R);
    this.buildCabinet(R);
    this.buildTin(R);
    this.buildVial(R);
    this.buildBrush(R);
    this.crateG = new THREE.Group(); R.add(this.crateG);
    this.buildCrate();
    this.addSnapp(1.28, -1.02, -0.2, 1.05);
    this.parts.u = V * 1.2;
    this.parts.floorAt = (x, z) => (Math.abs(x) < 2.0 && z > -0.6 && z < 0.8 ? (this.spec && this.onMat(x, z) ? this.surfY(x, z) : MATY) : 0);
    this.views = {
      bench: { target: new THREE.Vector3(0.3, 0.95, -0.35), w: 6.7, h: 3.8, yaw: -0.08, pitch: 0.6 },
      mat: { target: new THREE.Vector3(0.05, 0.85, -0.1), w: 4.6, h: 2.6, yaw: -0.06, pitch: 0.74 },
      collection: { target: new THREE.Vector3(1.15, 1.3, -1.0), w: 4.8, h: 2.7, yaw: -0.16, pitch: 0.42 },
      vial: { target: new THREE.Vector3(1.5, 0.95, -0.35), w: 2.8, h: 1.6, yaw: -0.1, pitch: 0.58 },
    };
    this.frame(this.views[this.tab === 'collection' ? 'collection' : this.tab === 'vial' && this.vialG ? 'vial' : 'bench']);
    this.viewName = this.tab === 'collection' ? 'collection' : this.tab === 'vial' && this.vialG ? 'vial' : 'bench';
  }
  look(name) {
    if (!this.views[name] || this.viewName === name) return;
    this.viewName = name;
    this.focus(this.views[name]);
    this.game.audio?.play?.('whoosh', { volume: 0.2, pitch: 1.3 });
  }
  buildRoom(R) {
    // the floor: long planks with seams and nail heads; the back wall: vertical boards, battens, a window
    const fl = new HField(R, {
      w: 180, d: 90, ox: -90, oz: -34, chunk: 45, perFrame: 99, scale: S,
      cols: (x, z, put) => {
        const vx = x - 90, vz = z - 34, row = Math.floor((vz + 400) / 5), off = (row * 37) % 23;
        const seam = (vz + 400) % 5 === 0 || (vx + off + 400) % 23 === 0;
        put(-1, seam ? 0x7a4e2c : tone(vx, row, 0, 0x9c6a3e, 0x8e5e34, 0xa87446, 0.16, 0.1));
        if (!seam && (vx + off + 401) % 23 === 0 && (vz + 402) % 5 === 0) put(-1, 0x3a2a1a);
      },
    });
    fl.update(true);
    const w = new VoxelModel();
    const wz = -32, H = 56;
    for (let x = -90; x < 90; x++) for (let y = 0; y < H; y++) {
      const board = Math.floor((x + 400) / 6), seam = (x + 400) % 6 === 0;
      const win = x >= 34 && x < 58 && y >= 26 && y < 46;
      if (win) {
        const frame = x === 34 || x === 57 || y === 26 || y === 45 || x === 45 || x === 46 || y === 36;
        if (frame) w.set(x, y, wz, 0x6a4424);
        continue;
      }
      w.set(x, y, wz - 1, 0x3a2414);
      w.set(x, y, wz, seam ? 0x8a5a32 : tone(board, y >> 3, 1, 0xb07a46, 0xa2703e, 0xbc8650, 0.14, 0.1));
      if ((y === 10 || y === 48) && !win) w.set(x, y, wz + 1, (x + 400) % 6 === 3 ? 0x4a3220 : 0x94623a); // battens with nails
    }
    for (let x = 33; x < 59; x++) w.set(x, 25, wz + 1, 0x8a5a30).set(x, 25, wz + 2, 0x7a5030); // the sill
    R.add(voxMesh(w, { scale: S }));
    // the window: a pane of morning sky with a cloud and the bluff's grass
    const gl = new VoxelModel();
    for (let x = 35; x < 57; x++) for (let y = 27; y < 45; y++) {
      if (x === 45 || x === 46 || y === 36) continue;
      let c = y < 30 ? 0x6aa63e : y < 31 ? 0x8cc452 : (y + x) % 13 === 0 ? 0xd8f0ff : 0xa8d8f0;
      if (y > 38 && y < 42 && x > 37 && x < 44 && (x - 40) ** 2 / 9 + (y - 40) ** 2 / 2 < 1.4) c = 0xfafcff;
      gl.set(x, y, wz - 1, c);
    }
    R.add(voxMesh(gl, { scale: S, glow: true }));
    // a hand-woven rug in front of the bench: stripes, a diamond border, frayed ends
    const rg = new VoxelModel();
    const RW = 120, RD = 46;
    for (let x = 0; x < RW; x++) for (let z = 0; z < RD; z++) {
      const bx = Math.min(x, RW - 1 - x), bz = Math.min(z, RD - 1 - z), b = Math.min(bx, bz);
      let c = b < 2 ? 0x6a2a24 : b < 4 ? ((x + z) % 4 < 2 ? 0xe8c070 : 0x6a2a24) : b < 6 ? 0xb8402e : ((Math.abs((x % 16) - 8) + Math.abs(z - RD / 2) * 0.5) % 9 < 1.2 ? 0xe8c070 : z % 6 < 3 ? 0xa83a2a : 0x8e3024);
      if ((x === 0 || x === RW - 1) && z % 2 === 0) c = 0xe8dcc4;
      rg.set(x, 0, z, c);
    }
    for (let z = 0; z < RD; z += 2) { rg.set(-1, 0, z, 0xe8dcc4); rg.set(RW, 0, z, 0xe8dcc4); }
    const rug = voxMesh(rg, { pivot: [RW / 2, 0, RD / 2] }); rug.position.set(-0.1, 0.001, 1.35); rug.rotation.y = 0.04; R.add(rug);
    // a pegboard of tools on the left of the wall
    const pb = new VoxelModel();
    for (let x = -98; x < -58; x++) for (let y = 38; y < 64; y++) pb.set(x, y, 0, (x % 3 === 0 && y % 3 === 0) ? 0x6a4428 : x === -98 || x === -59 || y === 38 || y === 63 ? 0x7a5030 : 0xd0aa78);
    const pbm = voxMesh(pb, { scale: V }); pbm.position.set(0, 0, -1.58); R.add(pbm);
    const hang = (model, x, y, rz, s = V * 0.8) => { const m = voxMesh(model, { scale: s }); m.position.set(x, y, -1.53); m.rotation.set(0, 0, rz); R.add(m); };
    hang(brushModel(), -2.12, 1.32, Math.PI / 2 + 0.05);
    hang(brushModel(), -1.92, 1.35, Math.PI / 2 - 0.08, V * 0.6);
    hang(pickModel(), -1.72, 1.12, 0.02);
    hang(pickModel(), -1.58, 1.18, -0.12, V * 0.6);
    // chisels
    const ch = new VoxelModel(); for (let y = 0; y < 18; y++) for (const x of [0, 1]) ch.set(x, y, 0, y < 6 ? P.steel : y < 7 ? P.brass : tone(x, y, 0, P.woodL, P.wood, 0xd8a468, 0.2, 0.2)); ch.set(0, -1, 0, P.steelL);
    for (let k = 0; k < 4; k++) { const m = voxMesh(ch, { scale: V * 0.8 }); m.position.set(-2.4 + k * 0.07, 1.1 + (k % 2) * 0.03, -1.555); R.add(m); }
    // a shelf with jars of bits and a stacked pile of notebooks, right of the pegboard
    const sf = new VoxelModel();
    for (let x = 0; x < 40; x++) for (let z = 0; z < 8; z++) sf.set(x, 0, z, z === 7 ? 0x7a5030 : tone(x, 0, z, P.wood, P.woodD, P.woodL, 0.15, 0.12));
    const jar = (x0, h, c) => { for (let y = 1; y <= h; y++) for (let x = 0; x < 6; x++) for (let z = 1; z < 7; z++) { if ((x === 0 || x === 5) && (z === 1 || z === 6)) continue; const edge = x === 0 || x === 5 || z === 1 || z === 6; sf.set(x0 + x, y, z, y === h ? 0xc8402a : edge && y > 2 ? 0xbfe2ee : c); } };
    jar(2, 9, 0xd2ae70); jar(10, 7, 0xe8dcc4); jar(18, 10, 0x8a8678);
    for (let k = 0; k < 4; k++) for (let x = 27; x < 38; x++) for (let z = 1; z < 7; z++) sf.set(x - (k % 2), 1 + k * 2, z, [0x3a6ab0, 0xc8402a, 0x4caa3c, 0xd8b04a][k]).set(x - (k % 2), 2 + k * 2, z, x === 27 - (k % 2) || x === 37 - (k % 2) ? 0xf4ead0 : [0x2e5a96, 0xa82a24, 0x3a8a2e, 0xb89030][k]);
    const sfm = voxMesh(sf, { scale: V }); sfm.position.set(-2.45, 1.8, -1.56); R.add(sfm);
  }
  buildBench(R) {
    const b = new VoxelModel();
    const x0 = -40, x1 = 40, z0 = -12, z1 = 16, top = 12;
    for (let x = x0; x < x1; x++) for (let z = z0; z < z1; z++) {
      const plank = Math.floor((z - z0) / 7);
      const seam = (z - z0) % 7 === 0 && z !== z0;
      for (const y of [top - 1, top]) b.set(x, y, z, y === top - 1 && z !== z1 - 1 && z !== z0 && x !== x0 && x !== x1 - 1 ? P.woodDD : seam ? 0x6a4424 : tone(x >> 1, plank, 2, 0xb88850, 0xa0703e, 0xcc9c60, 0.18, 0.14));
      if (hsh(x, z, 5) < 0.012) b.set(x, top, z, 0x5a3a22); // old scorch marks and knots
    }
    // apron under the top (front, with the drawer opening), legs, a low shelf with boxes
    for (let x = x0 + 1; x < x1 - 1; x++) for (let y = top - 4; y < top - 1; y++) { if (x >= -24 && x < -4) continue; b.set(x, y, z1 - 1, y === top - 4 ? 0x6a4424 : tone(x, y, 3, P.wood, P.woodD, P.woodL, 0.12, 0.1)); b.set(x, y, z0, P.woodD); }
    for (let x = -25; x <= -4; x++) { b.set(x, top - 4, z1 - 1, 0x6a4424); }
    for (const x of [x0 + 1, x1 - 3]) for (const z of [z0 + 1, z1 - 3]) for (let y = 0; y < top - 1; y++) for (let a = 0; a < 2; a++) for (let c = 0; c < 2; c++) b.set(x + a, y, z + c, a === 0 && c === 1 ? P.woodL : P.woodD);
    for (let x = x0 + 1; x < x1 - 1; x++) for (let z = z0 + 1; z < z1 - 1; z++) b.set(x, 3, z, tone(x, 3, z, P.wood, P.woodD, P.woodL, 0.15, 0.1));
    for (const [bx, bz, w, h, c] of [[-36, -8, 9, 4, 0xc8a070], [-26, -6, 7, 3, 0x8a5a30], [16, -9, 10, 4, 0xd8c898], [28, -4, 8, 3, 0x6a7a5a]]) for (let x = 0; x < w; x++) for (let z = 0; z < 8; z++) for (let y = 4; y < 4 + h; y++) b.set(bx + x, y, bz + z, y === 3 + h ? shadeHex(c, 1.12) : (x === 0 || x === w - 1) ? shadeHex(c, 0.8) : c);
    R.add(voxMesh(b, { scale: S }));
    // the drawer: its own group, slides out (z+) when you keep a find
    const d = new VoxelModel();
    for (let x = 0; x < 20; x++) for (let y = 0; y < 3; y++) d.set(x, y, 0, x === 0 || x === 19 ? P.woodD : tone(x, y, 9, 0xc48c52, 0xa8743e, 0xd8a468, 0.15, 0.12));
    for (let x = 0; x < 20; x++) for (let z = -12; z < 0; z++) { d.set(x, 0, z, P.woodD); if (x === 0 || x === 19 || z === -12) for (let y = 1; y < 3; y++) d.set(x, y, z, P.woodD); }
    const dh = new VoxelModel(); for (let x = 0; x < 8; x++) dh.set(x, 0, 0, x === 0 || x === 7 ? P.brassD : P.brassL).set(x, 1, 0, P.brass); for (const x of [0, 7]) dh.set(x, 0, -1, P.brassD).set(x, 1, -1, P.brassD);
    this.drawer = new THREE.Group();
    this.drawer.add(voxMesh(d, { scale: S }));
    const dhm = voxMesh(dh, { scale: V }); dhm.position.set(0.4, 0.04, S + V * 1.5); this.drawer.add(dhm);
    this.drawer.position.set(-24 * S, (top - 3) * S, (z1 - 1) * S);
    this.drawerZ = this.drawer.position.z;
    R.add(this.drawer);
    this.pickable(this.drawer, { label: 'Drawer', sub: () => this.readyItem() ? 'keep it (for vials, for later)' : `${this.sys.kept().length} kept`, dy: 0.12, onClick: () => this.place('keep') });
    // the cutting mat: green, a grid, a ruler edge, numbers in dots
    const m = new VoxelModel();
    const mw = 78, md = 54;
    this.matW = mw; this.matD = md;
    for (let x = 0; x < mw; x++) for (let z = 0; z < md; z++) {
      const edge = x === 0 || z === 0 || x === mw - 1 || z === md - 1;
      const grid = (x - 3) % 8 === 0 || (z - 3) % 8 === 0;
      const tick = (z <= 2 && x % 2 === 0) || (x <= 2 && z % 2 === 0);
      m.set(x, 0, z, edge ? P.greenD : tick ? 0xd8e8c8 : grid ? 0x5aa476 : ((x * 7 + z * 3) % 29 === 0 ? 0x478a5e : P.green));
    }
    this.matMesh = voxMesh(m, { pivot: [mw / 2, 0, md / 2] });
    this.matMesh.position.set(MAT_C.x, TOP, MAT_C.z);
    R.add(this.matMesh);
    // the chalk doodle on an empty mat (a fossil fish), drawn in pale voxels
    const ck = new VoxelModel(), add = (x, y) => ck.set(x, 0, y, 0xd8ecd8);
    for (let x = 6; x <= 26; x++) if (x % 5 !== 3) add(x, 7);
    [[24, 4], [20, 4], [16, 3], [12, 3], [8, 2]].forEach(([x, n]) => { for (let k = 0; k <= n; k++) { add(x - k, 6 - k); add(x - k, 8 + k); } });
    for (let k = 0; k <= 5; k++) { add(6 - k, 7 - k); add(6 - k, 7 + k); }
    for (let x = 27; x <= 31; x++) { add(x, 2); add(x, 12); }
    for (let y = 2; y <= 12; y++) if (y !== 7) add(27, y);
    [[32, 3], [33, 4], [34, 5], [34, 6], [35, 7], [34, 8], [33, 9], [32, 10], [32, 11], [30, 5], [31, 5], [31, 7]].forEach(([x, y]) => add(x, y));
    this.chalk = voxMesh(ck, { pivot: [18, 0, 7], scale: V * 1.4 });
    this.chalk.position.set(MAT_C.x, MATY + 0.001, MAT_C.z);
    R.add(this.chalk);
  }
  segs(model, pts, r, col) { // a voxel tube through points (voxel coords)
    for (let k = 0; k < pts.length - 1; k++) {
      const [a, b] = [pts[k], pts[k + 1]];
      const n = Math.ceil(Math.max(Math.abs(b[0] - a[0]), Math.abs(b[1] - a[1]), Math.abs(b[2] - a[2])));
      for (let q = 0; q <= n; q++) {
        const x = a[0] + (b[0] - a[0]) * q / n, y = a[1] + (b[1] - a[1]) * q / n, z = a[2] + (b[2] - a[2]) * q / n;
        for (let dx = -r; dx <= r; dx++) for (let dy = -r; dy <= r; dy++) for (let dz = -r; dz <= r; dz++) if (dx * dx + dy * dy + dz * dz <= r * r + 0.5) model.set(Math.round(x + dx), Math.round(y + dy), Math.round(z + dz), typeof col === 'function' ? col(dy) : col);
      }
    }
  }
  buildLamp(R) {
    // an articulated desk lamp clamped to the back edge: two arms, a spring, a cone shade over the mat
    const v = new VoxelModel(), g = new VoxelModel();
    const Y = TOP / V;
    for (let x = -3; x <= 3; x++) for (let z = -3; z <= 3; z++) for (let y = 0; y < 3; y++) if (Math.abs(x) + Math.abs(z) < 6) v.set(x, Y + y, z, y === 2 ? 0x4a4a58 : P.iron);
    const elbow = [2, Y + 30, 4], head = [14, Y + 34, 20];
    this.segs(v, [[0, Y + 3, 0], elbow], 1, (dy) => (dy > 0 ? 0x6a6a78 : P.iron));
    this.segs(v, [elbow, head], 1, (dy) => (dy > 0 ? 0x6a6a78 : P.iron));
    for (let k = 0; k < 9; k++) v.set(1 + Math.round(k * 0.2) + (k % 2), Y + 8 + k * 2, 2 + (k % 2), P.brass); // the spring
    for (const p of [elbow]) for (let dx = -2; dx <= 2; dx++) for (let dz = -1; dz <= 1; dz++) v.set(p[0] + dx, p[1], p[2] + dz, P.brassD);
    // the shade: its own piece, a banker's-green cone with a brass rim, tipped toward the mat so the bulb shows
    const sh = new VoxelModel(), bulb = new VoxelModel();
    for (let y = 0; y < 12; y++) {
      const rr = 1.6 + y * 0.6;
      for (let x = -10; x <= 10; x++) for (let z = -10; z <= 10; z++) {
        const d = Math.hypot(x, z);
        if (d > rr || (d < rr - 1.5 && y > 1)) continue;
        const lit = x - z * 0.4 < -1;
        sh.set(x, -y, z, y === 11 ? (lit ? P.brassL : P.brass) : y === 10 ? P.brassD : y === 0 ? 0x2e5a3c : y === 4 ? P.brassD : (lit ? 0x5aa06e : (x + y) % 5 === 0 ? 0x2e6040 : 0x3e7a52));
      }
    }
    for (let x = -1; x <= 1; x++) for (let z = -1; z <= 1; z++) for (let y = 1; y <= 2; y++) sh.set(x, y, z, P.brassD);
    for (let x = -3; x <= 3; x++) for (let z = -3; z <= 3; z++) for (let y = -13; y <= -6; y++) if (Math.hypot(x, (y + 10) * 0.9, z) < 3.3) bulb.set(x, y, z, Math.hypot(x + 1, y + 11, z + 1) < 1.7 ? 0xffffff : 0xfff0b0);
    const shade = new THREE.Group();
    shade.add(voxMesh(sh), voxMesh(bulb, { glow: true }));
    shade.position.set(head[0] * V, head[1] * V, head[2] * V);
    shade.rotation.set(0.28, 0, -0.15);
    const lamp = new THREE.Group();
    lamp.add(voxMesh(v), voxMesh(g, { glow: true }), shade);
    lamp.position.set(-0.8, 0, -0.5);
    R.add(lamp);
    const L = (this.lampLight = new THREE.PointLight(0xffd8a0, 1.6, 2.6, 1.4));
    L.position.set(-0.8 + head[0] * V, (head[1] - 8) * V, -0.5 + head[2] * V);
    R.add(L);
    // a pool of lamp light on the mat (dithered, so it reads as light without a gradient)
    const pool = new VoxelModel();
    for (let x = -26; x <= 26; x++) for (let z = -20; z <= 20; z++) { const d = Math.hypot(x / 26, z / 20); if (d > 1) continue; const bay = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5][(z & 3) * 4 + (x & 3)] / 16; if (bay < 0.5 + d * 0.5) continue; pool.set(x, 0, z, 0x6aae7c); }
    this.pool = voxMesh(pool, { glow: true });
    this.pool.position.set(MAT_C.x - 0.1, MATY + 0.0005, MAT_C.z);
    R.add(this.pool);
  }
  buildMagnifier(R) {
    const v = new VoxelModel(), Y = TOP / V;
    for (let x = -2; x <= 2; x++) for (let z = -2; z <= 2; z++) for (let y = 0; y < 2; y++) v.set(x, Y + y, z, P.iron);
    this.segs(v, [[0, Y + 2, 0], [0, Y + 22, 0], [-10, Y + 21, 12]], 1, (dy) => (dy > 0 ? P.brassL : P.brass));
    const arm = new THREE.Group();
    arm.add(voxMesh(v));
    const ring = new VoxelModel(), glass = new VoxelModel();
    for (let a = 0; a < 64; a++) { const t = (a / 64) * Math.PI * 2; for (const r of [8, 9]) ring.set(Math.round(Math.cos(t) * r), 0, Math.round(Math.sin(t) * r), r === 9 ? P.brassD : P.brassL); }
    for (let x = -8; x <= 8; x++) for (let z = -8; z <= 8; z++) if (Math.hypot(x, z) < 7.6) glass.set(x, 0, z, (x - z === -6 || x - z === -5) && x < 0 ? 0xffffff : 0xcfeeff);
    const head = new THREE.Group();
    head.add(voxMesh(ring));
    const gm = new THREE.Mesh(glass.build({ scale: V, ao: false }), (this.glassMat = new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, opacity: 0.3, depthWrite: false })));
    gm.userData.own = true; gm.renderOrder = 5;
    head.add(gm);
    head.position.set(-10 * V, (Y + 20) * V, 14 * V);
    head.rotation.x = 0.35;
    arm.add(head);
    arm.position.set(0.5, 0, -0.5);
    R.add(arm);
    this.mag = arm; this.magHead = head;
  }
  buildCase(R) {
    const c = makeDisplayCase();
    c.position.set(2.72, 0, -0.85);
    c.rotation.y = -0.4;
    c.scale.setScalar(1.05);
    R.add(c);
    this.case = c;
    this.caseItems = new THREE.Group();
    c.add(this.caseItems);
    this.pickable(c, { label: 'Display case', sub: () => `${this.sys.displayed().length}/9 on show${this.readyItem() ? ' · click: put it here' : ''}`, dy: 0.05, onClick: () => { if (this.readyItem()) this.place('show'); else this.look(this.viewName === 'collection' ? 'bench' : 'collection'); } });
    this.refreshCase();
  }
  refreshCase() {
    for (const ch of [...this.caseItems.children]) this.caseItems.remove(ch);
    this.pickables = this.pickables.filter((p) => !p.caseItem);
    const slots = this.case.userData.slots || [];
    this.sys.displayed().slice(0, slots.length).forEach((it, k) => {
      const m = makeFindMini(it.id);
      m.position.copy(slots[k]);
      m.position.z += 0.02;
      m.rotation.y = 0.3;
      this.caseItems.add(m);
      const F = FIND_BY_ID[it.id];
      this.pickable(m, { caseItem: true, label: F.name, sub: 'on show · click to take down', dy: 0.06, onClick: () => { if (this.sys.undisplay(it.uid)) { this.game.audio?.play?.('drop', { volume: 0.35 }); this.refreshCase(); this.refreshCabinet(); } } });
    });
  }
  buildCabinet(R) {
    // the specimen cabinet: 4 x 4 cubbies of dark wood, a paper label strip under each
    const v = new VoxelModel();
    const cw = 13, chh = 12, n = 4;
    const W2 = n * cw + 1, H2 = n * chh + 1;
    for (let x = 0; x < W2; x++) for (let y = 0; y < H2; y++) {
      const frame = x % cw === 0 || y % chh === 0;
      v.set(x, y, 0, 0x4a2e1a);
      if (frame) for (let z = 1; z <= 7; z++) v.set(x, y, z, z === 7 ? (x % cw === 0 && y % chh === 0 ? P.brass : 0x8a5a30) : 0x6a4424);
      else if (y % chh === 1) for (let z = 5; z <= 7; z++) { if (z === 7 && x % cw > 2 && x % cw < cw - 2) v.set(x, y, z, (x + y) % 5 ? 0xf4ead0 : 0xd8cca8); }
    }
    for (let x = -1; x <= W2; x++) for (let z = 0; z <= 8; z++) { v.set(x, H2, z, 0x3a2414); v.set(x, -1, z, 0x3a2414); }
    const cab = voxMesh(v);
    cab.position.set(-0.95, 1.02, -1.6);
    R.add(cab);
    this.cab = cab;
    this.cubbies = new THREE.Group();
    R.add(this.cubbies);
    this.cubbyAt = (k) => new THREE.Vector3(-0.95 + ((k % n) * cw + cw / 2 + 0.5) * V, 1.02 + ((n - 1 - Math.floor(k / n)) * chh + 2) * V, -1.6 + 3.5 * V);
    this.refreshCabinet();
  }
  refreshCabinet() {
    for (const ch of [...this.cubbies.children]) { this.cubbies.remove(ch); }
    this.pickables = this.pickables.filter((p) => !p.cubby);
    const S0 = this.sys.S;
    FINDS.slice(0, 16).forEach((F, k) => {
      const got = S0.found?.[F.id] || 0;
      const m = makeFindMini(F.id);
      m.scale.setScalar(0.62);
      m.position.copy(this.cubbyAt(k));
      m.rotation.y = 0.15;
      if (!got) m.traverse((o) => { if (o.isMesh) { o.material = this.plaster || (this.plaster = new THREE.MeshLambertMaterial({ color: 0x3a2a1e })); } });
      this.cubbies.add(m);
      this.pickable(m, {
        cubby: true, dy: 0.06,
        label: got ? F.name : '???',
        sub: () => {
          if (!got) return 'not found yet';
          const kept = this.sys.kept(F.id).length, shown = this.sys.displayed().filter((x) => x.id === F.id).length;
          return kept ? `${kept} kept · click to put on show` : shown ? 'on show in the case' : `found ${got} · none kept`;
        },
        onClick: () => {
          if (!got) { this.say(pick(['Not found yet. The bluff is patient. Are you?', 'A gap in my cabinet. It HAUNTS me.']), { dur: 2.6 }); return; }
          const kk = this.sys.kept(F.id)[0];
          if (!kk) { this.say('None in the drawer. Dig up another one.', { dur: 2.4 }); return; }
          if (!this.sys.displayRoom()) { this.say('The case is full. Take something down first.', { mood: 'angry', dur: 2.6 }); return; }
          if (this.sys.display(kk.uid)) { this.flyMini(F.id, m, () => { this.refreshCase(); this.refreshCabinet(); }); this.say(pick(SNAPP.shown), { dur: 3 }); }
        },
      });
    });
  }
  buildTin(R) {
    // a dented biscuit tin of coins with its lid propped open
    const v = new VoxelModel();
    for (let x = 0; x < 16; x++) for (let z = 0; z < 12; z++) for (let y = 0; y < 7; y++) {
      const wall = x === 0 || x === 15 || z === 0 || z === 11;
      if (!wall && y > 0) continue;
      v.set(x, y, z, y === 6 ? 0xc8ccd4 : y === 3 ? 0xd8403a : (x + z) % 7 === 0 ? 0x8a929c : 0x9aa2ac);
    }
    for (let x = 1; x < 15; x++) for (let z = 1; z < 11; z++) { const h = 3 + Math.round(2 * Math.sin(x * 0.7) * Math.cos(z * 0.6) + hsh(x, z, 3)); for (let y = 1; y <= h; y++) v.set(x, y, z, y === h ? ((x + z) % 3 ? 0xffd23f : 0xfff0a0) : 0xc89a1a); }
    for (let x = 0; x < 16; x++) for (let y = 0; y < 12; y++) v.set(x, 7 + y, -1 - Math.round(y * 0.25), y === 0 || y === 11 || x === 0 || x === 15 ? 0x8a929c : (x + y) % 6 === 0 ? 0xd8403a : 0xb4bcc6);
    const tin = voxMesh(v, { pivot: [8, 0, 6] });
    const g = new THREE.Group(); g.add(tin);
    g.position.set(1.45, TOP + S, 0.45); g.rotation.y = -0.35;
    R.add(g);
    this.tin = g;
    this.pickable(g, { label: 'Coin tin', sub: () => { const it = this.readyItem(); return it ? `sell it for ${findValue(it.id, it.cond)}` : 'the museum gift shop money'; }, dy: 0.1, onClick: () => this.place('sell') });
  }
  buildVial(R) {
    if (!this.sys.has('r_dig_vial') && !this.sys.vials()) return;
    const v = new VoxelModel(), gl = new VoxelModel();
    for (let x = 0; x < 14; x++) for (let z = 0; z < 8; z++) v.set(x, 0, z, (x + z) % 4 ? P.brass : P.brassD);
    for (const x of [0, 13]) for (let y = 1; y < 14; y++) v.set(x, y, 4, P.brassD);
    for (let x = 0; x < 14; x++) v.set(x, 13, 4, P.brass);
    for (let y = 1; y < 12; y++) for (let x = 3; x <= 10; x++) for (let z = 1; z <= 7; z++) {
      const r = y < 7 ? Math.hypot(x - 6.5, z - 4) : 1.6;
      if (r > (y < 7 ? 3.6 : 1.8)) continue;
      const edge = r > (y < 7 ? 2.6 : 0.8);
      if (y < 6) gl.set(x, y, z, (x + y) % 5 === 0 ? 0xc8ff8a : 0x7ae05a);
      else if (edge) v.set(x, y, z, 0xcfeeff);
    }
    for (let x = 5; x <= 8; x++) for (let z = 3; z <= 5; z++) v.set(x, 12, z, 0xa86a3a);
    const g = new THREE.Group(); g.add(voxMesh(v), voxMesh(gl, { glow: true }));
    g.position.set(1.62, TOP + V, -0.38); g.rotation.y = -0.3;
    R.add(g);
    this.vialG = g;
    this.pickable(g, {
      label: 'Primordial Vial',
      sub: () => { const p = this.sys.vialPlan(); return p.ok ? 'click to brew one' : `needs 1 amber + 3 fossils (have ${p.amber ? 1 : 0} + ${p.fossils.length}) · ${this.sys.vials()} made`; },
      dy: 0.1,
      onClick: () => {
        const p = this.sys.vialPlan();
        if (!this.sys.has('r_dig_vial')) { this.say('Research it first. I do not hand out primordial soup to amateurs.', { dur: 3 }); return; }
        if (!p.ok) { this.say(`One amber, three cleaned fossils. From the DRAWER. You have ${p.amber ? 'the amber' : 'no amber'} and ${p.fossils.length} fossil${p.fossils.length === 1 ? '' : 's'}.`, { dur: 3.6 }); return; }
        if (this.sys.brew()) {
          g.getWorldPosition(_v);
          this.parts.burst(_v.x, _v.y + 0.3, _v.z, 12, 0x9aff7a, 'spark', 0.6);
          this.say(pick(SNAPP.vial) + ' ...There. One vial.', { dur: 3.4 });
          this.react('happy', 'proud');
          this.refreshCabinet();
        }
      },
    });
  }
  buildBrush(R) {
    const g = new THREE.Group(), inner = new THREE.Group();
    inner.add(voxMesh(brushModel(), { scale: V * 0.75 }));
    inner.position.set(9 * V * 0.75, -0.5 * V * 0.75, -0.5 * V * 0.75);
    g.add(inner);
    this.brushRest = { pos: new THREE.Vector3(0.95, TOP + S + 0.03, 0.6), rot: new THREE.Euler(0, 0.5, 0) };
    g.position.copy(this.brushRest.pos); g.rotation.copy(this.brushRest.rot);
    R.add(g);
    this.brush = g;
  }
  // the crate of crusted finds: slatted, packed with straw, a lump per find (up to six on top)
  buildCrate() {
    const G = this.crateG;
    for (const ch of [...G.children]) G.remove(ch);
    this.pickables = this.pickables.filter((p) => !p.lump);
    const v = new VoxelModel();
    const w = 30, d = 32, h = 12;
    for (let x = 0; x < w; x++) for (let z = 0; z < d; z++) for (let y = 0; y < h; y++) {
      const wall = x === 0 || x === w - 1 || z === 0 || z === d - 1;
      if (!wall && y > 0) continue;
      const gap = wall && (y === 4 || y === 8) && !(x === 0 || x === w - 1) === !(z === 0 || z === d - 1);
      if (gap && hsh(x, z, y) < 0.7) continue;
      v.set(x, y, z, (x === 0 || x === w - 1) && (z === 0 || z === d - 1) ? 0x5a3a1e : y === h - 1 ? 0xc48c52 : tone(x + z, y, 1, 0xb07a44, 0x946234, 0xc48c52, 0.18, 0.12));
    }
    // straw: crossing strands
    for (let k = 0; k < 160; k++) {
      let x = 1 + hsh(k, 1, 9) * (w - 2), z = 1 + hsh(k, 2, 9) * (d - 2);
      const y = 3 + Math.floor(hsh(k, 3, 9) * 4), dx = hsh(k, 4, 9) < 0.5 ? 1 : -1, dz = hsh(k, 5, 9) < 0.5 ? 0.5 : -0.5;
      const col = [0xd8b456, 0xf0d27a, 0xb08a3a, 0xfff0a8][k % 4];
      for (let q = 0; q < 6; q++) { const xi = Math.round(x), zi = Math.round(z); if (xi > 0 && zi > 0 && xi < w - 1 && zi < d - 1) { for (let yy = 1; yy < y; yy++) if (!v.has?.(xi, yy, zi)) v.set(xi, yy, zi, 0x8a6a2a); v.set(xi, y, zi, col); } x += dx; z += dz; }
    }
    for (let x = 1; x < w - 1; x++) for (let z = 1; z < d - 1; z++) if (!v.get(x, 3, z) && !v.get(x, 4, z)) for (let y = 1; y <= 3; y++) v.set(x, y, z, y === 3 ? 0xc8a04a : 0x8a6a2a);
    const crate = voxMesh(v, { pivot: [w / 2, 0, d / 2] });
    G.add(crate);
    G.position.set(-1.5, TOP + S, 0.05); G.rotation.y = 0.12;
    this.crate = crate;
    const items = this.sys.crate().filter((it) => it.uid !== this.spec?.it?.uid);
    this.lumps = [];
    items.slice(0, 6).forEach((it, k) => {
      const rel = reliefOf(crustPix(it.id, it.uid % 97, 1), { maxH: 5 });
      const m = voxMesh(rel.model, { pivot: [rel.w / 2, 0, rel.h / 2], scale: V * 0.62 });
      const g = new THREE.Group(); g.add(m);
      const sx = [-0.18, 0.17, 0.0, -0.2, 0.2, 0.0][k], sz = [-0.2, -0.17, 0.05, 0.22, 0.2, -0.02][k];
      g.position.set(sx, 7 * V + (k >= 4 ? 0.06 : 0), sz); g.rotation.y = hsh(it.uid, k, 3) * 6;
      if (k === 2) g.position.y += 0.08;
      G.add(g);
      this.lumps.push({ g, it });
      const F = FIND_BY_ID[it.id];
      this.pickable(g, { lump: true, label: 'Crusted find', sub: `${RARITY_NAMES[F.r]} · from ${fromName(it.from)}`, dy: 0.08, onClick: () => this.take(it, g) });
    });
    this.pickable(crate, { lump: true, label: 'The crate', sub: () => `${this.sys.crate().length} to clean`, dy: 0.1, onClick: () => { const l = this.lumps[0]; if (l) this.take(l.it, l.g); else this.say('Empty. Go dig. The bluff will not dig itself.', { dur: 2.6 }); } });
  }

  // ================================================================ the specimen on the mat
  onMat(x, z) { const s = this.spec; if (!s) return false; const lx = Math.floor((x - s.ox) / V), lz = Math.floor((z - s.oz) / V); return lx >= 0 && lz >= 0 && lx < s.cw && lz < s.cd; }
  surfY(x, z) {
    const s = this.spec; if (!s) return MATY;
    const lx = Math.floor((x - s.ox) / V), lz = Math.floor((z - s.oz) / V);
    if (lx < 0 || lz < 0 || lx >= s.cw || lz >= s.cd) return MATY;
    const i = lz * s.cw + lx;
    const top = Math.max(s.hi[i], s.ftop(lx, lz) + 1);
    return MATY + top * V;
  }
  setSpecimen(it) {
    this.clearSpecimen();
    if (!it) return;
    const F = FIND_BY_ID[it.id];
    const fp = findPix(it.id, 2);
    const rel = reliefOf(fp, { maxH: 3 });
    const M = 4; // crust margin
    const cw = rel.w + M * 2, cd = rel.h + M * 2;
    const s = { it, F, rel, cw, cd, M };
    s.ox = MAT_C.x - (cw / 2) * V; s.oz = MAT_C.z - (cd / 2) * V;
    s.ftop = (x, z) => { const fx = x - M, fz = z - M; return fx < 0 || fz < 0 || fx >= rel.w || fz >= rel.h ? -1 : rel.top[fz * rel.w + fx]; };
    // distance (in columns) to the find, for a lumpy rock around it
    const dist = new Uint8Array(cw * cd).fill(9);
    for (let z = 0; z < cd; z++) for (let x = 0; x < cw; x++) if (s.ftop(x, z) >= 0) dist[z * cw + x] = 0;
    for (let pass = 0; pass < 5; pass++) for (let z = 0; z < cd; z++) for (let x = 0; x < cw; x++) { const i = z * cw + x; for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const xx = x + dx, zz = z + dz; if (xx >= 0 && zz >= 0 && xx < cw && zz < cd) dist[i] = Math.min(dist[i], dist[zz * cw + xx] + 1); } }
    s.lo = new Int8Array(cw * cd); s.hi = new Int8Array(cw * cd);
    const seed = it.uid % 97;
    let maxTop = 0; for (let i = 0; i < rel.top.length; i++) maxTop = Math.max(maxTop, rel.top[i]);
    s.findN = 0;
    for (let z = 0; z < cd; z++) for (let x = 0; x < cw; x++) {
      const i = z * cw + x, ft = s.ftop(x, z), dd = dist[i];
      const lump = hsh(x >> 2, z >> 2, seed) * 0.6 + hsh(x >> 1, z >> 1, seed + 1) * 0.4;
      const reach = 2.5 + lump * 2.2;
      s.lo[i] = ft + 1;
      if (ft >= 0) s.findN++;
      if (dd > reach) { s.hi[i] = s.lo[i]; continue; }
      const h = Math.round(maxTop + 2 + lump * 2.4 - Math.max(0, dd - 1) * 0.9);
      s.hi[i] = Math.max(s.lo[i] + (ft >= 0 ? 1 : 0), Math.min(12, h));
      if (it.clean) s.hi[i] = s.lo[i];
    }
    s.prog = it.clean ? 1 : 0;
    s.g = new THREE.Group();
    s.g.position.set(s.ox, MATY, s.oz);
    this.root.add(s.g);
    s.find = voxMesh(rel.model, { pivot: [-M, 0, -M] });
    s.g.add(s.find);
    // the crust: a heightfield of matrix rock (stone, sand speckle, a dark seam, a peek of bone / amber)
    const peek = F.kind === 'amber' ? 0xf0a020 : P.boneL;
    s.crust = new HField(s.g, {
      w: cw, d: cd, chunk: 20, perFrame: 2, scale: V,
      cols: (x, z, put) => {
        const i = z * cw + x;
        for (let y = s.lo[i]; y < s.hi[i]; y++) {
          let c = tone(x, y, z + seed, P.stone, P.stoneD, P.stoneL, 0.22, 0.16);
          if (hsh(x >> 1, z >> 1, seed + y) < 0.1) c = 0xc8b078;
          if (Math.abs(x - z * 0.6 - seed % 9) < 0.7 && y === s.hi[i] - 1) c = 0x4a463e;
          if (y === s.hi[i] - 1 && s.hi[i] - s.lo[i] <= 1 && s.ftop(x, z) >= 0 && hsh(x, z, seed + 7) < 0.25) c = peek; // nearly through: the find shows
          put(y, c);
        }
      },
    });
    s.crust.update(true);
    this.spec = s;
    this.chalk.visible = false;
  }
  clearSpecimen() {
    const s = this.spec;
    if (!s) return;
    s.crust.dispose();
    s.find.geometry?.dispose?.();
    this.root.remove(s.g);
    this.spec = null;
    this.chalk.visible = !this.sys.crate().length;
  }
  readyItem() { const s = this.spec; return s && s.it.clean && !s.leaving ? s.it : null; }

  take(it, lumpG) {
    if (this.busy > 0) return;
    const s = this.spec;
    if (s && !s.it.clean && s.prog > 0.05) { this.say('Finish that one first. One rock at a time.', { mood: 'angry', dur: 2.4 }); return; }
    this.busy = 0.6;
    this.label('cta', null); this.label('tag', null); this.ctas(false);
    lumpG.getWorldPosition(_v);
    const from = _v.clone();
    this.game.audio?.play?.('place', { volume: 0.4 });
    this.hop = { t: 0, from, to: new THREE.Vector3(MAT_C.x, MATY + 0.05, MAT_C.z), g: lumpG, it };
  }
  scrub(dt) {
    const s = this.spec, h = this.lastHit;
    if (!s || s.it.clean || !h) return;
    const x1 = (h.x - s.ox) / V, z1 = (h.z - s.oz) / V;
    const x0 = this.lastSx ?? x1, z0 = this.lastSz ?? z1;
    this.lastSx = x1; this.lastSz = z1;
    const steps = Math.max(1, Math.ceil(Math.hypot(x1 - x0, z1 - z0) / 2));
    const r = 5.5;
    let rem = 0;
    for (let q = 1; q <= steps; q++) {
      const cx = x0 + (x1 - x0) * (q / steps), cz = z0 + (z1 - z0) * (q / steps);
      for (let z = Math.floor(cz - r); z <= cz + r; z++) for (let x = Math.floor(cx - r); x <= cx + r; x++) {
        if (x < 0 || z < 0 || x >= s.cw || z >= s.cd) continue;
        const i = z * s.cw + x;
        if (s.hi[i] <= s.lo[i]) continue;
        const d = Math.hypot(x - cx, z - cz) / r;
        if (d > 1 || Math.random() > (dt * 26 / steps + 0.05) * (1.25 - d)) continue;
        s.hi[i]--; rem++;
        s.crust.touch(x, z);
        if (Math.random() < 0.22) this.parts.add(s.ox + (x + 0.5) * V, MATY + (s.hi[i] + 0.5) * V, s.oz + (z + 0.5) * V, (Math.random() - 0.5) * 0.6, 0.4 + Math.random() * 0.6, (Math.random() - 0.5) * 0.4 + 0.15, 1.1, tone(x, s.hi[i], z, P.stone, P.stoneD, 0xc8b078, 0.3, 0.3), 'flake', V * (0.8 + Math.random() * 0.6));
      }
    }
    if (rem && (this.sfxT = (this.sfxT || 0) - dt) <= 0) { this.game.audio?.play?.('dig_brush', { volume: 0.2, pitch: 1.1 + Math.random() * 0.2 }); this.sfxT = 0.15; }
    if (rem && Math.random() < 0.3) this.parts.add(h.x, h.y + 0.02, h.z, (Math.random() - 0.5) * 0.3, 0.25, (Math.random() - 0.5) * 0.3, 0.8, 0x9a9488, 'dust', V * 1.6);
    let covered = 0;
    for (let z = 0; z < s.cd; z++) for (let x = 0; x < s.cw; x++) { const i = z * s.cw + x; if (s.ftop(x, z) >= 0 && s.hi[i] > s.lo[i]) covered++; }
    s.prog = 1 - covered / Math.max(1, s.findN);
    if (s.prog > 0.86) {
      for (let z = 0; z < s.cd; z++) for (let x = 0; x < s.cw; x++) {
        const i = z * s.cw + x;
        if (s.hi[i] > s.lo[i]) { if (Math.random() < 0.18) this.parts.add(s.ox + (x + 0.5) * V, MATY + s.hi[i] * V, s.oz + (z + 0.5) * V, (Math.random() - 0.5) * 1.2, 0.6 + Math.random() * 0.8, (Math.random() - 0.5) * 1.0, 1.2, P.stone, 'flake', V * 1.2); s.hi[i] = s.lo[i]; }
      }
      s.crust.all();
      this.finishClean();
    }
  }
  finishClean() {
    const s = this.spec, it = s.it, F = s.F;
    if (it.clean) return;
    this.sys.clean(it.uid);
    this.game.audio?.play?.(['reveal_common', 'reveal_common', 'reveal_rare', 'reveal_epic', 'reveal_legendary'][F.r] || 'reveal_rare', { volume: 0.45 });
    this.parts.burst(MAT_C.x, MATY + 0.1, MAT_C.z, 18, F.kind === 'amber' ? 0xffd27a : 0xfffbe8, 'spark', 0.9);
    // cracks the dig left, painted into the relief
    const cr = it.cond || 0, rel = s.rel;
    for (let k = 0; k < cr; k++) {
      let x = Math.floor(rel.w * (0.3 + 0.2 * k)), y = Math.floor(rel.h * 0.3);
      for (let q = 0; q < 14; q++) { const t = rel.top[y * rel.w + x]; if (t >= 0) { rel.model.set(x, t, y, 0x2a1e14); const t2 = rel.top[y * rel.w + x + 1]; if (t2 >= 0) rel.model.set(x + 1, t2, y, 0xfff6e2); } x += hsh(k, q, 3) < 0.5 ? 1 : 0; y += 1; if (y >= rel.h) break; }
    }
    if (cr) { s.g.remove(s.find); s.find.geometry.dispose(); s.find = voxMesh(rel.model, { pivot: [-s.M, 0, -s.M] }); s.g.add(s.find); }
    this.say(`${F.name}! ${F.fact}`, { mood: F.r >= 2 ? 'excited' : 'normal', dur: 5.5 });
    this.react(F.r >= 2 ? 'happy' : 'loupe', F.r >= 2 ? 'proud' : 'neutral');
    this.look('bench');
    this.showTag();
    this.ctas(true);
    this.lastSx = this.lastSz = null;
  }
  showTag() {
    const it = this.spec.it, F = this.spec.F, C = CONDITIONS[it.cond] || CONDITIONS[1];
    const el = this.label('tag', {
      html: `<div class="nm">${esc(F.name)}</div><span class="rr" style="background:${RARITY_COLORS[F.r]}">${esc(RARITY_NAMES[F.r])}</span>
        <div class="er">${esc(F.era)}<br>${F.kind === 'amber' ? 'Amber' : esc(GROUP_NAMES[F.group] || 'Fossil')}</div><span class="st" style="color:${C.color}">${esc(C.stamp)}</span>`,
      cls: 'f3d-tag left', at: new THREE.Vector3(MAT_C.x - this.matW * V / 2 + 0.1, MATY + 0.35, MAT_C.z + 0.3), dy: 0, dx: 0,
    });
    if (el) { el.style.backgroundImage = `url("${tagURL(150, 70, it.uid % 7)}")`; el.style.pointerEvents = 'none'; }
    this.game.audio?.play?.('tag', { volume: 0.35 });
  }
  ctas(on) {
    if (!on) { for (const k of ['cta_show', 'cta_sell', 'cta_keep']) this.label(k, null); return; }
    const it = this.readyItem(); if (!it) return;
    const room = this.sys.displayRoom();
    this.label('cta_show', { html: room ? 'Display' : 'Case full', cls: 'f3d-cta' + (room ? '' : ' bad'), at: this.case, dy: 0.08 });
    this.label('cta_sell', { html: `Sell ${findValue(it.id, it.cond)}`, cls: 'f3d-cta', at: this.tin, dy: 0.12 });
    this.label('cta_keep', { html: 'Keep', cls: 'f3d-cta', at: this.drawer, dy: -0.02, dx: 0 });
  }
  /** put the cleaned find somewhere: 'show' | 'sell' | 'keep' */
  place(a) {
    const it = this.readyItem();
    if (!it || this.busy > 0) { if (!it && a !== 'keep') this.look(a === 'show' ? 'collection' : this.viewName); return; }
    if (a === 'show' && !this.sys.displayRoom()) { this.say('The case is full. Take something down first. Click it in the case.', { mood: 'angry', dur: 3 }); this.look('collection'); return; }
    const s = this.spec;
    s.leaving = true;
    this.label('tag', null); this.ctas(false);
    const target = a === 'show' ? this.case : a === 'sell' ? this.tin : this.drawer;
    target.getWorldPosition(_v);
    if (a === 'show') _v.y += 1.0;
    if (a === 'keep') { _v.z += 0.1; this.drawerOpen = 1.4; this.game.audio?.play?.('drop', { volume: 0.3 }); }
    this.busy = 0.8;
    this.fly = { t: 0, from: s.g.position.clone(), to: _v.clone().sub(new THREE.Vector3(s.cw * V / 2, 0, s.cd * V / 2)), a, it };
  }
  flyMini(id, fromObj, done) {
    const m = makeFindMini(id);
    fromObj.getWorldPosition(_v);
    m.position.copy(_v);
    this.root.add(m);
    this.case.getWorldPosition(_v); _v.y += 1.2;
    this.minis = this.minis || [];
    this.minis.push({ m, t: 0, from: m.position.clone(), to: _v.clone(), done });
    this.game.audio?.play?.('place', { volume: 0.35 });
  }

  // ================================================================ input
  hitBench(sx, sy) {
    const ray = this.ray(sx, sy), o = ray.origin, d = ray.direction;
    let t = (MATY + 0.6 - o.y) / d.y;
    for (let i = 0; i < 260; i++) {
      _v.copy(o).addScaledVector(d, t);
      const top = this.spec && this.onMat(_v.x, _v.z) ? this.surfY(_v.x, _v.z) : MATY;
      if (_v.y <= top) break;
      t += 0.005;
    }
    return { x: _v.x, y: _v.y, z: _v.z, onSpec: !!this.spec && this.onMat(_v.x, _v.z), onMat: Math.abs(_v.x - MAT_C.x) < this.matW * V / 2 && Math.abs(_v.z - MAT_C.z) < this.matD * V / 2 };
  }
  pointerMove(sx, sy) {
    const h = this.hitBench(sx, sy);
    this.lastHit = h;
    const cleaning = this.spec && !this.spec.it.clean && !this.spec.leaving;
    this.brushing = cleaning && h.onMat;
    if (this.ptr?.down && this.scrubbing) { this.setHover(null); return; }
    const p = this.brushing ? null : this.pickAt(sx, sy);
    this.setHover(p);
    this.cursor = this.brushing ? 'none' : '';
    if (this.el && !this.hover) this.el.style.cursor = this.cursor;
  }
  pointerDown(sx, sy) {
    this.pointerMove(sx, sy);
    const h = this.lastHit;
    if (this.brushing) { this.scrubbing = true; this.lastSx = this.lastSz = null; if (!this.toldScrub) { this.toldScrub = true; } return; }
    const p = this.pickAt(sx, sy);
    if (p?.onClick) { this.game.audio?.play?.('click', { volume: 0.3 }); p.onClick(); return; }
    if (this.viewName !== 'bench' && !p) { this.look('bench'); return; }
    if (h?.onMat && !this.spec) { const l = this.lumps?.[0]; if (l) this.take(l.it, l.g); else this.say('Nothing to clean. Bring me rocks. Interesting ones.', { dur: 2.6 }); }
  }
  pointerUp() { this.scrubbing = false; this.lastSx = this.lastSz = null; }
  onBack() { if (this.viewName !== 'bench' && this.viewName !== this.startView) { this.look('bench'); return; } this.close(); }

  // ================================================================ per frame
  onIn() {
    this.startView = this.viewName;
    const n = this.sys.crate().length;
    setTimeout(() => {
      if (this.closed) return;
      if (this.viewName === 'collection') this.say(`On show: ${this.sys.displayed().length} of 9. ${this.sys.has('r_dig_museum') ? `About ${this.sys.ticketCoins()} coins of tickets a morning.` : 'Research the Museum Wing and it sells tickets.'}`, { dur: 4 });
      else this.say(n ? pick(SNAPP.bench) : 'Nothing to clean. Bring me rocks. Interesting ones.', { dur: 3 });
      this.react('wave', 'neutral');
      if (n && this.viewName === 'bench') this.label('cta', { html: 'Pick a rock', cls: 'f3d-cta', at: this.crate, dy: 0.12 });
    }, 500);
  }
  tick(dt) {
    this.busy = Math.max(0, this.busy - dt);
    const s = this.spec;
    if (this.scrubbing && this.ptr?.down && s && !s.it.clean) {
      this.scrub(dt);
      if (this.labels.has('cta')) this.label('cta', null);
    }
    s?.crust.update();
    // the lump hops from the crate to the mat, then becomes the specimen
    if (this.hop) {
      const H = this.hop;
      H.t += dt;
      const k = ease(Math.min(1, H.t / 0.45));
      H.g.parent?.worldToLocal?.(_v.copy(H.from).lerp(H.to, k).add(new THREE.Vector3(0, Math.sin(k * Math.PI) * 0.35, 0)));
      H.g.position.copy(_v);
      H.g.rotation.y += dt * 8;
      if (k >= 1) {
        this.hop = null;
        this.game.audio?.play?.('dig_thud', { volume: 0.35, pitch: 1.2 });
        this.parts.burst(MAT_C.x, MATY + 0.02, MAT_C.z, 8, 0x9a9488, 'dust', 0.5);
        this.setSpecimen(H.it);
        this.buildCrate();
        this.label('hint', { html: 'Hold and scrub', cls: 'f3d-cta', at: new THREE.Vector3(MAT_C.x, MATY + 0.25, MAT_C.z - 0.6), dy: 0 });
        setTimeout(() => this.label('hint', null), 2600);
        if (this.viewName === 'bench') this.look('mat');
      }
    }
    // the cleaned find flies to where you put it
    if (this.fly && s) {
      const Fl = this.fly;
      Fl.t += dt;
      const k = ease(Math.min(1, Fl.t / 0.55));
      s.g.position.copy(Fl.from).lerp(Fl.to, k); s.g.position.y += Math.sin(k * Math.PI) * 0.5;
      s.g.scale.setScalar(1 - k * 0.75);
      if (k >= 1) {
        this.fly = null;
        const it = Fl.it, a = Fl.a;
        this.clearSpecimen();
        if (a === 'show') { if (this.sys.display(it.uid)) this.say(pick(SNAPP.shown), { dur: 3 }); this.refreshCase(); }
        else if (a === 'sell') { const c = this.sys.sell(it.uid); if (c) { this.say(pick(SNAPP.sold), { dur: 3 }); this.tin.getWorldPosition(_v); this.parts.burst(_v.x, _v.y + 0.2, _v.z, 10, 0xffd23f, 'chip', 0.5); this.parts.burst(_v.x, _v.y + 0.25, _v.z, 6, 0xfff0a0, 'spark', 0.5); } }
        else this.say('Into the drawer. I label everything. EVERYTHING.', { dur: 2.6 });
        this.refreshCabinet();
        if (this.viewName === 'mat') this.look('bench');
        if (this.sys.crate().length) this.label('cta', { html: 'Next rock', cls: 'f3d-cta', at: this.crate, dy: 0.12 });
      }
    }
    if (this.minis) for (let i = this.minis.length - 1; i >= 0; i--) {
      const M = this.minis[i];
      M.t += dt;
      const k = ease(Math.min(1, M.t / 0.5));
      M.m.position.copy(M.from).lerp(M.to, k); M.m.position.y += Math.sin(k * Math.PI) * 0.4;
      if (k >= 1) { this.root.remove(M.m); this.minis.splice(i, 1); M.done?.(); }
    }
    // the drawer slides out and back
    if (this.drawerOpen > 0) this.drawerOpen -= dt;
    const dz = this.drawerOpen > 0 ? Math.min(1, (1.4 - this.drawerOpen) * 6, this.drawerOpen * 4) * 0.32 : 0;
    this.drawer.position.z += (this.drawerZ + dz - this.drawer.position.z) * Math.min(1, dt * 14);
    // the brush: rests on the bench, follows the pointer over the mat while there is crust to clean
    const B = this.brush;
    if (this.brushing && this.lastHit) {
      const h = this.lastHit, down = this.scrubbing && this.ptr?.down;
      const wig = down ? Math.sin(this.time * 34) * 0.018 : 0;
      _v.set(h.x + wig, h.y + (down ? 0.005 : 0.05), h.z + wig * 0.5);
      B.position.lerp(_v, Math.min(1, dt * 24));
      B.rotation.x += (0 - B.rotation.x) * Math.min(1, dt * 14);
      B.rotation.y += (-0.7 - B.rotation.y) * Math.min(1, dt * 14);
      B.rotation.z += ((down ? 0.7 : 0.85) - B.rotation.z) * Math.min(1, dt * 14);
    } else {
      B.position.lerp(this.brushRest.pos, Math.min(1, dt * 10));
      B.rotation.x += (this.brushRest.rot.x - B.rotation.x) * Math.min(1, dt * 10);
      B.rotation.y += (this.brushRest.rot.y - B.rotation.y) * Math.min(1, dt * 10);
      B.rotation.z += (this.brushRest.rot.z - B.rotation.z) * Math.min(1, dt * 10);
    }
    // the magnifier swings a little toward where you work
    if (this.mag) { const want = this.brushing && this.lastHit ? clamp((this.lastHit.x - 0.4) * 0.5, -0.5, 0.35) : Math.sin(this.time * 0.5) * 0.04; this.mag.rotation.y += (want - this.mag.rotation.y) * Math.min(1, dt * 3); }
    // the clean find glints now and then
    if (s?.it.clean && !s.leaving && Math.random() < dt * 3) this.parts.add(s.ox + Math.random() * s.cw * V, MATY + 0.08, s.oz + Math.random() * s.cd * V, 0, 0.25, 0, 0.5, s.F.kind === 'amber' ? 0xffd27a : 0xfffbe8, 'spark', V * 0.9);
    if (this.jaw) this.jaw.rotation.y = Math.sin(this.time * 0.7) * 0.25;
    this.lampLight.intensity = 1.6 + (Math.floor(this.time * 3) % 17 === 0 ? -0.1 : 0);
    this.snappLook = this.brushing && this.lastHit && this.snapp ? Math.atan2(this.lastHit.x - this.snapp.root.position.x, this.lastHit.z - this.snapp.root.position.z) : null;
    this.mutT = (this.mutT ?? 12) - dt;
    if (this.mutT <= 0) { this.mutT = 13 + Math.random() * 9; if (Math.random() < 0.5) this.say(pick(SNAPP.idle), { dur: 3 }); }
  }

  // ================================================================ API
  close() {
    if (this.phase === 'in') this.leave();
    else if (this.phase === 'zoom' || this.phase === 'irisin') this.abort();
  }
  onClosed() {
    if (current === this) current = null;
    this.game.audio?.play?.('close', { volume: 0.3 });
    try { this.sys.onBenchClosed?.(); } catch (e) { console.warn(e); }
  }
  onDispose() {
    this.spec?.crust?.dispose();
    this.glassMat?.dispose();
    this.plaster?.dispose();
    highlight(null, false);
  }
}
