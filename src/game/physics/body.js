// [v34 cine] Rigid bodies for the props physics: coins, fish, crates, logs, debris, flying hats and
// the "ragdoll-lite" capsule an actor tumbles in.
//
// Each body is a mass with an orientation and spin. It collides with the terrain height field
// (game.grid: the visual ground, so smoothed slopes roll), bounces off cliff steps as walls, floats
// or sinks in the pond (buoyancy, water drag, a real splash and a wave in the water sim on entry),
// and touches other bodies as spheres. Contact is impulse based (restitution + Coulomb friction at
// the touching point), so a box lands on a corner and tips over, a coin rolls on its rim and wobbles
// flat, a log rolls downhill.
//
// Shapes (local frame, Y up):
//   sphere  { r }               capsule { r, hh } (axis Y, hh = half the straight part)
//   box     { hx, hy, hz }      disk    { r, t } (a coin: axis Y, thickness t)
import * as THREE from 'three';
import { WATER_Y } from '../../world/grid.js';

export const GRAV = 17; // cartoon gravity: snappy arcs
const _q = new THREE.Quaternion();
const _w = new THREE.Vector3(), _r = new THREE.Vector3(), _n = new THREE.Vector3(), _vp = new THREE.Vector3(), _t = new THREE.Vector3();
const _a = new THREE.Vector3(), _b = new THREE.Vector3(), _m3 = new THREE.Matrix3(), _m4 = new THREE.Matrix4();
const _n0 = new THREE.Vector3();

let nextId = 1;

export class Body {
  constructor(o = {}) {
    this.id = nextId++;
    this.kind = o.kind || 'prop';
    this.shape = o.shape || 'sphere';
    this.r = o.r ?? 0.1;
    this.hh = o.hh ?? 0;
    this.hx = o.hx ?? this.r; this.hy = o.hy ?? this.r; this.hz = o.hz ?? this.r;
    this.t = o.t ?? 0.03;
    this.mass = o.mass ?? 1;
    this.invMass = this.mass > 0 ? 1 / this.mass : 0;
    this.rest = o.rest ?? 0.35; // restitution
    this.fric = o.fric ?? 0.55;
    this.drag = o.drag ?? 0.02;
    this.angDrag = o.angDrag ?? 0.25;
    this.buoy = o.buoy ?? 0; // 0 sinks like a stone, 1 neutral, > 1 floats
    this.collide = o.collide ?? true; // touches other bodies
    this.p = new THREE.Vector3();
    this.v = new THREE.Vector3();
    this.q = new THREE.Quaternion();
    this.w = new THREE.Vector3();
    this.pp = new THREE.Vector3(); // position at the start of the step
    if (o.p) this.p.copy(o.p);
    if (o.v) this.v.copy(o.v);
    if (o.q) this.q.copy(o.q);
    if (o.w) this.w.copy(o.w);
    this.sleeping = false;
    this.restT = 0;
    this.age = 0;
    this.life = o.life ?? 9; // seconds before it fades away (Infinity: stays)
    this.fade = 0; // 0..1 while fading out
    this.dead = false;
    this.touching = false;
    this.wasTouching = false;
    this.inWater = false;
    this.wet = 0; // submerged fraction
    this.obj = o.obj || null; // an Object3D that follows the body
    this.onHit = o.onHit || null; // (body, speed, wall) => void
    this.onWater = o.onWater || null; // (body, speed) => void
    this.kinematic = false; // driven from outside (homing hats): no gravity, no contacts
    this.user = o.user || {};
    this._supports(o);
    this._inertia();
    this.bound = this._bound();
  }

  _supports() {
    const S = (this.sup = []);
    const sh = this.shape;
    if (sh === 'box') {
      for (const sx of [-1, 1]) for (const sy of [-1, 1]) for (const sz of [-1, 1]) S.push([sx * this.hx, sy * this.hy, sz * this.hz, 0]);
    } else if (sh === 'capsule') {
      S.push([0, this.hh, 0, this.r], [0, -this.hh, 0, this.r], [0, 0, 0, this.r]);
    } else if (sh === 'disk') {
      const n = 12;
      for (let i = 0; i < n; i++) { const a = (i / n) * Math.PI * 2; S.push([Math.cos(a) * this.r, 0, Math.sin(a) * this.r, this.t * 0.5]); }
    } else S.push([0, 0, 0, this.r]);
  }

  _inertia() {
    const m = this.mass;
    let ix, iy, iz;
    if (this.shape === 'box') {
      const x = 2 * this.hx, y = 2 * this.hy, z = 2 * this.hz;
      ix = (m / 12) * (y * y + z * z); iy = (m / 12) * (x * x + z * z); iz = (m / 12) * (x * x + y * y);
    } else if (this.shape === 'capsule') {
      const L = 2 * this.hh + 2 * this.r, r = this.r;
      ix = iz = m * (3 * r * r + L * L) / 12; iy = 0.5 * m * r * r;
    } else if (this.shape === 'disk') {
      const r = this.r;
      ix = iz = 0.25 * m * r * r; iy = 0.5 * m * r * r;
    } else ix = iy = iz = 0.4 * m * this.r * this.r;
    this.invI = new THREE.Vector3(1 / Math.max(1e-6, ix), 1 / Math.max(1e-6, iy), 1 / Math.max(1e-6, iz));
  }

  _bound() {
    if (this.shape === 'box') return Math.hypot(this.hx, this.hy, this.hz);
    if (this.shape === 'capsule') return this.hh + this.r;
    if (this.shape === 'disk') return this.r;
    return this.r;
  }

  wake() { this.sleeping = false; this.restT = 0; }

  /** impulse J (world) at world point P */
  impulse(J, P) {
    this.v.addScaledVector(J, this.invMass);
    _r.copy(P).sub(this.p);
    _a.crossVectors(_r, J);
    this.w.add(this.applyInvI(_a));
    this.wake();
  }

  /** world inverse inertia times a vector (in place on v) */
  applyInvI(v) {
    _q.copy(this.q).invert();
    v.applyQuaternion(_q);
    v.x *= this.invI.x; v.y *= this.invI.y; v.z *= this.invI.z;
    return v.applyQuaternion(this.q);
  }

  /** the effective inverse mass along n at offset r */
  _k(r, n) {
    _b.crossVectors(r, n);
    this.applyInvI(_b);
    _b.cross(r);
    return this.invMass + n.dot(_b);
  }
}

// ------------------------------------------------------------------ the step
// env: { ground(x, z), water(x, z) -> surface y | null, gravity }
export function stepBody(B, h, env) {
  if (B.dead || B.sleeping) return;
  B.age += h;
  B.pp.copy(B.p);
  if (B.kinematic) { B.p.addScaledVector(B.v, h); integrateQ(B, h); return; }
  const g = env.gravity ?? GRAV;
  B.v.y -= g * h;
  // water: buoyancy + drag
  const ws = env.water(B.p.x, B.p.z);
  const was = B.inWater;
  if (ws != null) {
    const R = B.bound * 0.8 + 0.02;
    const d = ws - (B.p.y - R);
    const f = d <= 0 ? 0 : Math.min(1, d / (2 * R));
    B.wet = f;
    B.inWater = f > 0.05;
    if (f > 0) {
      B.v.y += g * B.buoy * f * h;
      const dk = 1 - Math.min(0.9, (2.8 + 2 * f) * f * h);
      B.v.multiplyScalar(dk);
      B.w.multiplyScalar(1 - Math.min(0.9, 3.5 * f * h));
      // floaters drift with the wave slope a little
      if (B.buoy > 1 && env.slope) { const s = env.slope(B.p.x, B.p.z); B.v.x += s.x * 0.8 * h; B.v.z += s.z * 0.8 * h; }
    }
    if (!was && B.inWater) {
      const sp = -B.v.y;
      if (sp > 0.6) B.onWater?.(B, sp);
    }
  } else { B.inWater = false; B.wet = 0; }
  // free flight
  const lin = 1 - Math.min(0.5, B.drag * h);
  B.v.multiplyScalar(lin);
  B.w.multiplyScalar(1 - Math.min(0.5, B.angDrag * h));
  B.p.addScaledVector(B.v, h);
  integrateQ(B, h);
  // terrain contacts
  B.wasTouching = B.touching;
  B.touching = false;
  let maxPen = 0, hitSpeed = 0, wall = false;
  // small bodies (coins, pebbles, fish) see the ground as one plane under their centre: one height
  // and one normal per step instead of one per support point (a pile of coins stays cheap)
  const small = B.bound < 0.35;
  let g0 = 0, nx = 0, nz = 0, ny = 1;
  if (small) {
    // the plane is cached until the body has moved 5 cm (a rolling coin asks the terrain every few steps)
    const C = B._gc || (B._gc = { x: NaN, z: NaN, g: 0, n: false, nx: 0, ny: 1, nz: 0 });
    const dx = B.p.x - C.x, dz = B.p.z - C.z;
    if (!(dx * dx + dz * dz < 0.0025)) { C.x = B.p.x; C.z = B.p.z; C.g = env.ground(C.x, C.z); C.n = false; }
    if (B.p.y - B.bound > C.g + 0.3) { sleepCheck(B, h); return; } // clear of the ground
    if (!C.n) { env.normal(C.x, C.z, _n0); C.n = true; C.nx = _n0.x; C.ny = Math.max(0.2, _n0.y); C.nz = _n0.z; }
    nx = C.nx; ny = C.ny; nz = C.nz;
    g0 = C.g - (nx * (B.p.x - C.x) + nz * (B.p.z - C.z)) / ny;
    _n0.set(nx, ny, nz);
  }
  for (let i = 0; i < B.sup.length; i++) {
    const s = B.sup[i];
    _w.set(s[0], s[1], s[2]).applyQuaternion(B.q).add(B.p);
    const rad = s[3];
    const gy = small ? g0 - (nx * (_w.x - B.p.x) + nz * (_w.z - B.p.z)) / ny : env.ground(_w.x, _w.z);
    const pen = gy - (_w.y - rad);
    if (pen <= 0) continue;
    // a cliff step taller than the body is a wall: bounce back sideways, never climb it
    if (pen > Math.max(0.28, B.bound * 1.2)) {
      env.normal(_w.x, _w.z, _n);
      _n.y = 0;
      if (_n.lengthSq() < 1e-6) _n.set(B.pp.x - B.p.x, 0, B.pp.z - B.p.z);
      _n.normalize();
      const vn = B.v.dot(_n);
      if (vn < 0) B.v.addScaledVector(_n, -(1 + B.rest * 0.6) * vn);
      B.p.x = B.pp.x; B.p.z = B.pp.z;
      wall = true; hitSpeed = Math.max(hitSpeed, -vn);
      continue;
    }
    B.touching = true;
    if (small) _n.copy(_n0); else env.normal(_w.x, _w.z, _n);
    // contact point and its velocity
    _w.y -= rad;
    _r.copy(_w).sub(B.p);
    _vp.crossVectors(B.w, _r).add(B.v);
    const vn = _vp.dot(_n);
    if (pen > maxPen) maxPen = pen;
    if (vn >= 0) continue;
    if (-vn > hitSpeed) hitSpeed = -vn;
    const e = -vn < 0.9 ? 0 : B.rest;
    const jn = (-(1 + e) * vn) / B._k(_r, _n);
    _t.copy(_n).multiplyScalar(jn);
    B.impulse(_t, _w);
    // friction (recompute the sliding velocity after the normal impulse)
    _vp.crossVectors(B.w, _r).add(B.v);
    const vnn = _vp.dot(_n);
    _t.copy(_vp).addScaledVector(_n, -vnn);
    const vt = _t.length();
    if (vt > 1e-5) {
      _t.multiplyScalar(1 / vt);
      let jt = vt / B._k(_r, _t);
      jt = Math.min(jt, B.fric * jn);
      _t.multiplyScalar(-jt);
      B.impulse(_t, _w);
    }
  }
  if (maxPen > 0) {
    B.p.y += maxPen * 0.85;
    // rolling resistance: bodies on the ground lose spin slowly (coins, logs keep rolling a while)
    const rr = B.shape === 'sphere' ? 0.6 : B.shape === 'disk' ? 0.9 : B.shape === 'capsule' ? 1.2 : 2.5;
    B.w.multiplyScalar(1 - Math.min(0.6, rr * h));
  }
  if ((hitSpeed > 0.8 && (!B.wasTouching || wall)) || (wall && hitSpeed > 0.3)) B.onHit?.(B, hitSpeed, wall);
  sleepCheck(B, h);
}

function sleepCheck(B, h) {
  if (B.touching && B.v.lengthSq() < 0.01 && B.w.lengthSq() < 0.04) {
    B.restT += h;
    if (B.restT > 0.45) { B.sleeping = true; B.v.set(0, 0, 0); B.w.set(0, 0, 0); }
  } else if (!B.inWater || B.v.lengthSq() > 0.02) B.restT = 0;
}

export function integrateQ(B, h) {
  const w = B.w;
  if (w.lengthSq() < 1e-10) return;
  _q.set(w.x * h * 0.5, w.y * h * 0.5, w.z * h * 0.5, 0).multiply(B.q);
  B.q.x += _q.x; B.q.y += _q.y; B.q.z += _q.z; B.q.w += _q.w;
  B.q.normalize();
}

/** two bodies as spheres: push apart and exchange the normal velocity */
export function collidePair(A, B2) {
  const dx = B2.p.x - A.p.x, dy = B2.p.y - A.p.y, dz = B2.p.z - A.p.z;
  const R = A.bound * 0.85 + B2.bound * 0.85;
  const d2 = dx * dx + dy * dy + dz * dz;
  if (d2 >= R * R || d2 < 1e-10) return false;
  const d = Math.sqrt(d2), nx = dx / d, ny = dy / d, nz = dz / d;
  const im = A.invMass + B2.invMass;
  if (im <= 0) return false;
  const pen = R - d;
  const ka = A.invMass / im, kb = B2.invMass / im;
  A.p.x -= nx * pen * ka; A.p.y -= ny * pen * ka; A.p.z -= nz * pen * ka;
  B2.p.x += nx * pen * kb; B2.p.y += ny * pen * kb; B2.p.z += nz * pen * kb;
  const vn = (B2.v.x - A.v.x) * nx + (B2.v.y - A.v.y) * ny + (B2.v.z - A.v.z) * nz;
  if (vn < 0) {
    const e = Math.min(A.rest, B2.rest);
    const j = (-(1 + e) * vn) / im;
    A.v.x -= nx * j * A.invMass; A.v.y -= ny * j * A.invMass; A.v.z -= nz * j * A.invMass;
    B2.v.x += nx * j * B2.invMass; B2.v.y += ny * j * B2.invMass; B2.v.z += nz * j * B2.invMass;
    // a glancing knock sets them spinning
    A.w.x += (Math.random() - 0.5) * j * A.invMass * 6; A.w.z += (Math.random() - 0.5) * j * A.invMass * 6;
    B2.w.x += (Math.random() - 0.5) * j * B2.invMass * 6; B2.w.z += (Math.random() - 0.5) * j * B2.invMass * 6;
    A.wake(); B2.wake();
    return -vn;
  }
  return 0;
}

/** sync an Object3D (or a matrix) to the body */
export function bodyMatrix(B, out = _m4, scale = 1) {
  return out.compose(B.p, B.q, _a.set(scale, scale, scale));
}

export { WATER_Y, _m3 };
