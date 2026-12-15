// [v34 cine] Springy hanging things: festival bunting, string lights and laundry lines.
//
// Each line is a verlet rope between two wooden posts (or any two points). The cord sags under its
// own weight, breathes in the scene's wind with gusts, and gets shoved aside by whoever walks into
// it (Reynard, bears, stage actors), then swings back and settles. Every pennant / bulb / sock hangs
// off the cord on its own little pendulum, so a shove ripples down the line.
//
// All lines share a handful of InstancedMeshes (cord bits, posts, pennants, bulbs, clothes):
// a whole festival of bunting is a few draw calls.
import * as THREE from 'three';
import { VoxelModel, addGrain } from '../../core/voxel.js';

const MV = 0.1;
const _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _s = new THREE.Vector3(), _p = new THREE.Vector3(), _c = new THREE.Color();
const _x = new THREE.Vector3(), _y = new THREE.Vector3(), _z = new THREE.Vector3(), _mb = new THREE.Matrix4();
const _qa = new THREE.Quaternion(), _qb = new THREE.Quaternion();

// ------------------------------------------------------------------ models
function cordModel() { const M = new VoxelModel(); M.box(0, 0, 0, 0, 0, 9, 0xffffff); return M.build({ pivot: [0.5, 0.5, 0], scale: MV, ao: false }); }
function postModel() {
  const M = new VoxelModel();
  const wd = [0x8a5a2c, 0x7a4c22, 0x9c6a36];
  for (let y = 0; y < 18; y++) for (const [x, z] of [[0, 0], [1, 0], [0, 1], [1, 1]]) M.set(x, y, z, wd[(y + x * 2 + z) % 3]);
  M.box(-1, 18, -1, 2, 18, 2, 0x6a4020); M.set(0, 19, 0, 0x6a4020); M.set(1, 19, 1, 0x6a4020); // cap
  M.set(1, 6, 2, 0x5a3418); M.set(0, 11, -1, 0x5a3418); // knots
  return M.build({ pivot: [1, 0, 1], scale: MV });
}
function pennantModel() {
  // a hanging triangle with a sewn hem along the top, white so it can be tinted
  const M = new VoxelModel();
  for (let y = 0; y < 6; y++) { const w = 6 - y; for (let x = -Math.floor(w / 2); x < Math.ceil(w / 2); x++) M.set(x, -y, 0, y === 0 ? 0xd8d8d8 : (x + y) % 4 === 0 ? 0xeeeeee : 0xffffff); }
  return M.build({ pivot: [0, 0, 0.5], scale: MV });
}
function bulbModel() {
  const M = new VoxelModel();
  M.set(0, 0, 0, 0x403020); M.set(0, -1, 0, 0xffffff); M.set(0, -2, 0, 0xffffff); M.set(1, -1, 0, 0xe8e8e8); M.set(-1, -1, 0, 0xe8e8e8); M.set(0, -1, 1, 0xf4f4f4); M.set(0, -1, -1, 0xf4f4f4);
  return M.build({ pivot: [0.5, 0, 0.5], scale: MV, ao: false });
}
function shirtModel() {
  const M = new VoxelModel();
  // a little shirt pegged by its shoulders: sleeves, a collar, a pocket
  const rows = ['SS.CC.SS', 'SSBBBBSS', '.BBBBBB.', '.BBBPBB.', '.BBBBBB.', '.BBBBBB.', '.HHHHHH.'];
  const col = { S: 0xffffff, B: 0xffffff, C: 0xd0d0d0, P: 0xdadada, H: 0xe4e4e4 };
  rows.forEach((r, y) => [...r].forEach((ch, x) => { if (ch !== '.') M.set(x - 4, -y, 0, col[ch]); }));
  M.set(-3, 1, 0, 0xb08a5a); M.set(2, 1, 0, 0xb08a5a); // pegs
  return M.build({ pivot: [0, 0, 0.5], scale: MV });
}
function sockModel() {
  const M = new VoxelModel();
  const rows = ['RR', 'WW', 'WW', 'WW', 'WWW', 'TTT'];
  const col = { R: 0xd8d8d8, W: 0xffffff, T: 0xe0e0e0 };
  rows.forEach((r, y) => [...r].forEach((ch, x) => M.set(x - 1, -y, 0, col[ch])));
  M.set(-1, 1, 0, 0xb08a5a);
  return M.build({ pivot: [0, 0, 0.5], scale: MV });
}

const PALETTES = {
  bunting: [0xe2463a, 0xf2c23a, 0x4a9ad8, 0x6cc04a, 0xf28a3a, 0xf6f0e0],
  lights: [0xffd870, 0xff9a5a, 0xfff0b0, 0x9ad8ff, 0xffb0d0],
  laundry: [0xd84a3a, 0xf6f0e0, 0x4a7ad8, 0xf2c23a, 0x6cb04a, 0xb07ad8],
};

class Pool {
  constructor(scene, geo, max, { basic = false, shadow = true, name } = {}) {
    const mat = basic ? new THREE.MeshBasicMaterial({ vertexColors: true }) : addGrain(new THREE.MeshLambertMaterial({ vertexColors: true }));
    this.mesh = new THREE.InstancedMesh(geo, mat, max);
    this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.mesh.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(max * 3).fill(1), 3);
    this.mesh.frustumCulled = false;
    this.mesh.castShadow = shadow;
    this.mesh.receiveShadow = !basic;
    this.mesh.count = 0;
    this.mesh.name = name || 'hang';
    this.max = max; this.n = 0;
    scene.add(this.mesh);
  }
  push(m, hex) {
    if (this.n >= this.max) return;
    this.mesh.setMatrixAt(this.n, m);
    this.mesh.setColorAt(this.n, hex == null ? _c.setRGB(1, 1, 1) : _c.setHex(hex));
    this.n++;
  }
  end() {
    const M = this.mesh, n = this.n;
    M.visible = n > 0;
    this.n = 0;
    if (!n && !M.count) return;
    M.count = n;
    M.instanceMatrix.clearUpdateRanges(); M.instanceMatrix.addUpdateRange(0, Math.max(1, n) * 16); M.instanceMatrix.needsUpdate = true;
    M.instanceColor.clearUpdateRanges(); M.instanceColor.addUpdateRange(0, Math.max(1, n) * 3); M.instanceColor.needsUpdate = true;
  }
}

// ------------------------------------------------------------------ a rope
export class HangLine {
  constructor(a, b, o = {}) {
    this.kind = o.kind || 'bunting';
    this.a = new THREE.Vector3(a.x, a.y, a.z);
    this.b = new THREE.Vector3(b.x, b.y, b.z);
    this.posts = o.posts !== false;
    const n = (this.n = o.n ?? Math.max(6, Math.round(this.a.distanceTo(this.b) / 0.28)));
    const span = this.a.distanceTo(this.b);
    this.seg = (span * (1 + (o.slack ?? 0.06))) / n;
    this.P = new Float32Array((n + 1) * 3);
    this.Q = new Float32Array((n + 1) * 3); // previous
    for (let i = 0; i <= n; i++) {
      const t = i / n;
      _p.lerpVectors(this.a, this.b, t);
      _p.y -= Math.sin(t * Math.PI) * span * 0.08;
      this.P.set([_p.x, _p.y, _p.z], i * 3);
      this.Q.set([_p.x, _p.y, _p.z], i * 3);
    }
    const pal = o.colors || PALETTES[this.kind] || PALETTES.bunting;
    // the hanging things: one per cord point (skip the ends), each on its own pendulum
    this.items = [];
    const every = this.kind === 'laundry' ? 2 : 1;
    for (let i = 1; i < n; i += every) {
      const kind = this.kind === 'laundry' ? (i % 4 === 1 ? 'shirt' : 'sock') : this.kind === 'lights' ? 'bulb' : 'pennant';
      this.items.push({ i, kind, col: pal[(i * 7 + (o.seed || 0)) % pal.length], ax: 0, av: 0, bx: 0, bv: 0, flip: i % 2 ? 1 : -1 });
    }
    this.seed = o.seed ?? Math.random() * 100;
    this.t = 0;
    this.awake = 1;
  }

  /** verlet step: gravity, wind, shoves, constraints */
  step(h, env) {
    const P = this.P, Q = this.Q, n = this.n;
    this.t += h;
    const wind = env.wind || 0;
    const gust = (Math.sin(this.t * 0.9 + this.seed) * 0.5 + Math.sin(this.t * 2.3 + this.seed * 1.7) * 0.3 + Math.sin(this.t * 5.1 + this.seed * 0.3) * 0.2);
    const wx = env.windDir?.x ?? 0.7, wz = env.windDir?.z ?? 0.7;
    const wk = (0.25 + 0.75 * Math.max(0, gust)) * wind * 1.6;
    const damp = 0.985, gh = -9.8 * h * h;
    for (let i = 1; i < n; i++) {
      const o = i * 3;
      const x = P[o], y = P[o + 1], z = P[o + 2];
      let vx = (x - Q[o]) * damp, vy = (y - Q[o + 1]) * damp, vz = (z - Q[o + 2]) * damp;
      Q[o] = x; Q[o + 1] = y; Q[o + 2] = z;
      vx += wx * wk * h * h * 4; vz += wz * wk * h * h * 4;
      vy += gh;
      P[o] = x + vx; P[o + 1] = y + vy; P[o + 2] = z + vz;
    }
    // shoves: anyone walking into the line pushes the cord out of the way
    if (env.pushers) {
      for (const u of env.pushers) {
        for (let i = 1; i < n; i++) {
          const o = i * 3;
          const dy = P[o + 1] - u.y;
          if (dy < 0 || dy > u.h) continue;
          const dx = P[o] - u.x, dz = P[o + 2] - u.z, d2 = dx * dx + dz * dz;
          if (d2 >= u.r * u.r || d2 < 1e-8) continue;
          const d = Math.sqrt(d2), k = (u.r - d) / d;
          P[o] += dx * k; P[o + 2] += dz * k;
          P[o + 1] += (u.r - d) * 0.35; // ride up over a head
          this.awake = 1;
        }
      }
    }
    // distance constraints, ends pinned to the posts
    P[0] = this.a.x; P[1] = this.a.y; P[2] = this.a.z;
    const e = n * 3;
    P[e] = this.b.x; P[e + 1] = this.b.y; P[e + 2] = this.b.z;
    const L = this.seg;
    for (let it = 0; it < 6; it++) {
      for (let i = 0; i < n; i++) {
        const o = i * 3, p = o + 3;
        const dx = P[p] - P[o], dy = P[p + 1] - P[o + 1], dz = P[p + 2] - P[o + 2];
        const d = Math.sqrt(dx * dx + dy * dy + dz * dz) || 1e-6;
        const k = (d - L) / d;
        const wa = i === 0 ? 0 : 0.5, wb = i + 1 === n ? 0 : 0.5;
        const s = wa + wb || 1;
        P[o] += dx * k * (wa / s); P[o + 1] += dy * k * (wa / s); P[o + 2] += dz * k * (wa / s);
        P[p] -= dx * k * (wb / s); P[p + 1] -= dy * k * (wb / s); P[p + 2] -= dz * k * (wb / s);
      }
    }
    // the pendulums: driven by the cord's sideways speed and the gusts
    for (const it of this.items) {
      const o = it.i * 3;
      const vx = (P[o] - Q[o]) / h, vz = (P[o + 2] - Q[o + 2]) / h;
      // the cord tangent (for "sideways")
      const a0 = (it.i - 1) * 3, a1 = (it.i + 1) * 3;
      let tx = P[a1] - P[a0], tz = P[a1 + 2] - P[a0 + 2];
      const tl = Math.hypot(tx, tz) || 1; tx /= tl; tz /= tl;
      const side = vx * -tz + vz * tx; // velocity across the line
      const kk = it.kind === 'bulb' ? 120 : it.kind === 'pennant' ? 55 : 35;
      const c = it.kind === 'bulb' ? 5 : 3.2;
      const windSide = (wx * -tz + wz * tx) * wk * (it.kind === 'bulb' ? 0.05 : 0.6);
      it.av += (-kk * it.ax - c * it.av - side * 14 + windSide * 6) * h;
      it.ax += it.av * h;
      it.ax = Math.max(-1.3, Math.min(1.3, it.ax));
      const along = vx * tx + vz * tz;
      it.bv += (-kk * 1.5 * it.bx - c * it.bv - along * 6) * h;
      it.bx += it.bv * h;
      it.bx = Math.max(-0.6, Math.min(0.6, it.bx));
    }
  }

  /** a shock wave: points near (x, y, z) are thrown outward and up (verlet: the velocity goes into Q) */
  blast(x, y, z, power = 4, r = 5) {
    const P = this.P, Q = this.Q, h = 1 / 120;
    for (let i = 1; i < this.n; i++) {
      const o = i * 3;
      const dx = P[o] - x, dz = P[o + 2] - z, d = Math.hypot(dx, dz);
      if (d > r) continue;
      const k = (1 - d / r) * power * h;
      Q[o] -= (dx / (d || 1)) * k; Q[o + 2] -= (dz / (d || 1)) * k; Q[o + 1] -= k * 0.8;
    }
    for (const it of this.items) it.av += (Math.random() - 0.5) * power * 6;
    this.awake = 1;
  }

  /** draw into the shared pools */
  draw(pools, cordHex = 0x5a4a38) {
    const P = this.P, n = this.n;
    for (let i = 0; i < n; i++) {
      const o = i * 3, p = o + 3;
      _p.set(P[o], P[o + 1], P[o + 2]);
      _z.set(P[p] - P[o], P[p + 1] - P[o + 1], P[p + 2] - P[o + 2]);
      const len = _z.length() || 1e-4;
      _z.multiplyScalar(1 / len);
      _q.setFromUnitVectors(_x.set(0, 0, 1), _z);
      _m.compose(_p, _q, _s.set(0.35, 0.35, len / 0.9));
      pools.cord.push(_m, this.kind === 'lights' ? 0x2a2a22 : cordHex);
    }
    if (this.posts) {
      for (const e of [this.a, this.b]) {
        const top = e.y;
        _m.compose(_p.set(e.x, top - 1.9, e.z), _q.identity(), _s.set(1, 1, 1));
        pools.post.push(_m, null);
      }
    }
    for (const it of this.items) {
      const o = it.i * 3, a0 = (it.i - 1) * 3, a1 = (it.i + 1) * 3;
      _p.set(P[o], P[o + 1], P[o + 2]);
      // frame: X along the cord, Y up swung about X by the pendulum, then a little lean along the cord
      _x.set(P[a1] - P[a0], 0, P[a1 + 2] - P[a0 + 2]);
      if (_x.lengthSq() < 1e-8) _x.set(1, 0, 0);
      _x.normalize();
      _y.set(0, 1, 0);
      _z.crossVectors(_x, _y).normalize();
      _mb.makeBasis(_x, _y, _z);
      _q.setFromRotationMatrix(_mb);
      _q.multiply(_qa.setFromAxisAngle(_x.set(1, 0, 0), it.ax)).multiply(_qb.setFromAxisAngle(_y.set(0, 0, 1), it.bx));
      const k = it.kind === 'bulb' ? 0.5 : it.kind === 'pennant' ? 0.55 : 0.5;
      _m.compose(_p, _q, _s.set(k, k, k));
      const pool = it.kind === 'bulb' ? pools.bulb : it.kind === 'pennant' ? pools.pennant : it.kind === 'shirt' ? pools.shirt : pools.sock;
      pool.push(_m, it.col);
    }
  }
}

export class Hangers {
  constructor(scene) {
    this.scene = scene;
    this.lines = [];
    this.pools = null;
  }
  ensure() {
    if (this.pools) return this.pools;
    const S = this.scene;
    this.pools = {
      cord: new Pool(S, cordModel(), 600, { shadow: false, name: 'hang_cord' }),
      post: new Pool(S, postModel(), 48, { name: 'hang_post' }),
      pennant: new Pool(S, pennantModel(), 400, { name: 'hang_pennant' }),
      bulb: new Pool(S, bulbModel(), 300, { basic: true, shadow: false, name: 'hang_bulb' }),
      shirt: new Pool(S, shirtModel(), 80, { name: 'hang_shirt' }),
      sock: new Pool(S, sockModel(), 120, { name: 'hang_sock' }),
    };
    return this.pools;
  }
  add(a, b, o) { this.ensure(); const L = new HangLine(a, b, o); this.lines.push(L); return L; }
  remove(L) { const i = this.lines.indexOf(L); if (i >= 0) this.lines.splice(i, 1); }
  step(h, env) { for (const L of this.lines) if (!L.hidden) L.step(h, env); }
  draw() {
    if (!this.pools) return;
    for (const L of this.lines) if (!L.hidden) L.draw(this.pools);
    for (const k in this.pools) this.pools[k].end();
  }
}
