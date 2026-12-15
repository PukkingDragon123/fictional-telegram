// [v34 cine] The physics props, hand-placed voxel models (same mesher, AO and grain as the builds),
// each drawn by one pooled InstancedMesh: a whole burst of coins is one draw call.
//
//   coin   a gold coin with a rim, a stamped fish and a glint (disk body: rolls on its rim)
//   crate  a slatted fish crate with corner posts, nails and a red stencil fish
//   log    a split-bark log with ringed ends (capsule body: rolls downhill)
//   chunk  a chipped wood / stone chunk, tinted per piece (debris)
//   pebble a lumpy pebble (stone splash fodder)
// Fish props are sprites from the fish atlas (src/game/fishSprites.js) in their own batch.
import * as THREE from 'three';
import { VoxelModel, addGrain } from '../../core/voxel.js';

// one model voxel = 0.1 model units (so the grain lines up with the voxels); the instance scale
// sets the real voxel size in the world
const MV = 0.1;

function coinModel() {
  const M = new VoxelModel();
  // a round coin, 7 x 7, two voxels thick: the rim and the back a darker gold, the face stamped
  const face = [
    '..RRR..',
    '.RGHGGR',
    'RGHHGGR',
    'RGHFFSR',
    'RGGFSSR',
    '.RGSSR.',
    '..RRR..',
  ];
  const C = { R: 0xb87818, G: 0xffc436, H: 0xfff0a0, F: 0xd88a1c, S: 0xe6a226 };
  for (let z = 0; z < 7; z++) for (let x = 0; x < 7; x++) {
    const ch = face[z][x];
    if (ch === '.') continue;
    M.set(x, 1, z, C[ch]);
    M.set(x, 0, z, ch === 'R' ? 0x9a6210 : 0xd8961e);
  }
  // the corner pixels of row 1 / col 6 round it off
  M.set(6, 1, 1, null); M.set(6, 0, 1, null);
  M.set(1, 1, 6, C.R); M.set(1, 0, 6, 0x9a6210); M.set(5, 1, 6, C.R); M.set(5, 0, 6, 0x9a6210);
  return M.build({ pivot: [3.5, 1, 3.5], scale: MV });
}

function crateModel() {
  const M = new VoxelModel();
  const N = 8;
  const post = 0x7a4a22, slat = 0xc28648, slatD = 0xa56c36, gap = 0x4e2e14, nail = 0xdcd4bc, ink = 0xc0392b;
  for (let x = 0; x < N; x++) for (let y = 0; y < N; y++) for (let z = 0; z < N; z++) {
    const ex = x === 0 || x === N - 1, ey = y === 0 || y === N - 1, ez = z === 0 || z === N - 1;
    if (!(ex || ey || ez)) continue;
    const edges = (ex ? 1 : 0) + (ey ? 1 : 0) + (ez ? 1 : 0);
    let c;
    if (edges >= 2) c = post; // the frame
    else {
      // slats run horizontally with a dark gap every third row; alternate boards a shade apart
      const row = ey ? x : y;
      c = row % 3 === 2 ? gap : ((row / 3) | 0) % 2 ? slatD : slat;
      if (ey) c = (z % 3 === 2) ? gap : ((z / 3) | 0) % 2 ? slatD : slat;
    }
    M.set(x, y, z, c);
  }
  // nails on the corner posts
  for (const [x, y, z] of [[0, 1, 0], [0, 6, 0], [7, 1, 7], [7, 6, 7], [0, 1, 7], [7, 6, 0]]) M.set(x, y, z, nail);
  // a stencilled fish on the front face (z = N-1)
  for (const [x, y] of [[2, 4], [3, 3], [3, 4], [3, 5], [4, 3], [4, 4], [4, 5], [5, 4], [6, 3], [6, 5]]) M.set(x, y, N - 1, ink);
  return M.build({ pivot: [N / 2, N / 2, N / 2], scale: MV });
}

function logModel() {
  const M = new VoxelModel();
  const L = 12, R = 2.6;
  const bark = [0x5c3a1e, 0x6e4626, 0x4a2e16], ring = 0xd9b27c, ringD = 0xa9783e, core = 0x8a5a2c;
  for (let y = 0; y < L; y++) for (let x = -3; x <= 3; x++) for (let z = -3; z <= 3; z++) {
    const d = Math.hypot(x, z);
    if (d > R + 0.25) continue;
    const end = y === 0 || y === L - 1;
    let c;
    if (end) c = d < 0.8 ? core : Math.abs(d - 1.8) < 0.45 ? ringD : d > R - 0.6 ? bark[0] : ring;
    else {
      // bark ridges run along the log, broken here and there
      const ridge = (Math.round(Math.atan2(z, x) * 2.5) + (y >> 2)) % 3;
      c = d > R - 0.7 ? bark[(ridge + 3) % 3] : ring;
    }
    M.set(x, y, z, c);
  }
  // a stub of a branch and a knot
  M.set(3, 7, 0, bark[1]); M.set(4, 7, 0, bark[0]); M.set(-3, 3, 1, 0x3a2410);
  return M.build({ pivot: [0, L / 2, 0], scale: MV });
}

function chunkModel() {
  // a pale chunk (tinted per instance) with a chipped corner and a darker underside
  const M = new VoxelModel();
  const hi = 0xffffff, mid = 0xd8d8d8, lo = 0xa8a8a8;
  for (let x = 0; x < 3; x++) for (let y = 0; y < 2; y++) for (let z = 0; z < 3; z++) M.set(x, y, z, y ? (x + z) % 3 ? hi : mid : lo);
  M.set(2, 1, 2, null); M.set(0, 1, 0, null); M.set(1, 2, 1, mid);
  return M.build({ pivot: [1.5, 1, 1.5], scale: MV });
}

function pebbleModel() {
  const M = new VoxelModel();
  const a = 0x9a968c, b = 0x7c786e, c = 0xbab6aa;
  for (const [x, y, z, k] of [[0, 0, 0, b], [1, 0, 0, b], [2, 0, 0, b], [0, 0, 1, b], [1, 0, 1, a], [2, 0, 1, b], [1, 0, 2, b], [0, 1, 0, a], [1, 1, 0, a], [1, 1, 1, c], [0, 1, 1, a], [2, 1, 1, a]]) M.set(x, y, z, k);
  return M.build({ pivot: [1, 0.5, 0.5], scale: MV });
}

// kind -> how the body is shaped and how big a model voxel is in the world
export const PROP_KINDS = {
  coin: { model: coinModel, vox: 0.03, max: 160, body: { shape: 'disk', r: 0.1, t: 0.06, mass: 0.2, rest: 0.42, fric: 0.5, buoy: 0, angDrag: 0.05, drag: 0.01 } },
  crate: { model: crateModel, vox: 0.05, max: 24, body: { shape: 'box', hx: 0.2, hy: 0.2, hz: 0.2, mass: 3, rest: 0.25, fric: 0.7, buoy: 1.6, angDrag: 0.3 } },
  log: { model: logModel, vox: 0.05, max: 24, body: { shape: 'capsule', r: 0.13, hh: 0.17, mass: 4, rest: 0.2, fric: 0.6, buoy: 1.8, angDrag: 0.15 } },
  chunk: { model: chunkModel, vox: 0.05, max: 200, body: { shape: 'box', hx: 0.075, hy: 0.05, hz: 0.075, mass: 0.4, rest: 0.3, fric: 0.75, buoy: 0, angDrag: 0.4 } },
  pebble: { model: pebbleModel, vox: 0.045, max: 80, body: { shape: 'sphere', r: 0.06, mass: 0.3, rest: 0.35, fric: 0.6, buoy: 0, angDrag: 0.3 } },
};

const _m = new THREE.Matrix4(), _s = new THREE.Vector3(), _c = new THREE.Color();

export class PropPool {
  constructor(scene, kind, def) {
    this.kind = kind;
    this.def = def;
    const geo = def.model();
    const mat = addGrain(new THREE.MeshLambertMaterial({ vertexColors: true }));
    this.mesh = new THREE.InstancedMesh(geo, mat, def.max);
    this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.mesh.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(def.max * 3).fill(1), 3);
    this.mesh.frustumCulled = false;
    this.mesh.castShadow = true;
    this.mesh.receiveShadow = true;
    this.mesh.count = 0;
    this.mesh.name = 'phys_' + kind;
    this.k = def.vox / MV; // instance scale
    scene.add(this.mesh);
    this.n = 0;
  }
  begin() { this.n = 0; }
  push(B) {
    if (this.n >= this.def.max) return;
    const f = B.fade > 0 ? Math.max(0.01, 1 - B.fade) : 1;
    _m.compose(B.p, B.q, _s.set(this.k * f, this.k * f, this.k * f));
    this.mesh.setMatrixAt(this.n, _m);
    const t = B.user.tint;
    this.mesh.setColorAt(this.n, t ? _c.setHex(t) : _c.setRGB(1, 1, 1));
    this.n++;
  }
  end() {
    const M = this.mesh, n = this.n;
    M.visible = n > 0;
    if (!n && !M.count) return;
    M.count = n;
    // upload only the instances in use
    M.instanceMatrix.clearUpdateRanges(); M.instanceMatrix.addUpdateRange(0, Math.max(1, n) * 16); M.instanceMatrix.needsUpdate = true;
    M.instanceColor.clearUpdateRanges(); M.instanceColor.addUpdateRange(0, Math.max(1, n) * 3); M.instanceColor.needsUpdate = true;
  }
  dispose() { this.mesh.removeFromParent(); this.mesh.geometry.dispose(); this.mesh.material.dispose(); }
}
