// [v34 cine] Ragdoll-lite: an actor knocked flying.
//
// The actor's whole rig rides a physics capsule (src/game/physics/body.js): it is thrown, spins,
// lands, bounces, rolls and slides on the real terrain, or splashes into the pond and bobs. The
// limbs flail on top of it (bears: a pose layer, Reynard: his panic animation), every impact kicks
// the rig's own jiggle springs, it lies there a beat seeing stars, then gets back up: the capsule
// blends back to standing with a little hop and a squash, and the normal animation takes over.
//
//   const t = new Tumble(world, actor, { dir: [dx, dz], power: 4, up: 4, spin: 7, style: 'flail' })
//   await t.done   // standing again (t.landed resolves at the first touch-down)
//
// Actors: a Director StageBear, a BearSystem bear (it gets a b.script so its AI waits), the fox.
// style: 'flail' (arms and legs everywhere) | 'ball' (tucked cannonball) | 'flop' (spread out)
import * as THREE from 'three';
import { Body } from './body.js';
import { kickRig } from './spring.js';

const _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _v = new THREE.Vector3(), _f = new THREE.Vector3(), _e = new THREE.Euler();
const UP = new THREE.Vector3(0, 1, 0);
const smooth = (x) => (x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x));

// ------------------------------------------------------------------ bear pose layer
// One layer per bear rig (BearRig.layer is a hook that runs after every pose): it chains whatever
// layer was there (the seasons' shiver / umbrella), hides the hat while it is off flying, and flails.
export function bearLayer(rig) {
  if (rig.__phys) return rig.__phys;
  const st = { prev: rig.layer || null, hatOff: false, flail: null, fn: null };
  st.fn = (F, c, name, B, dt) => {
    if (st.prev) st.prev(F, c, name, B, dt);
    if (st.flail) st.flail(F, c, name, B, dt);
    if (st.hatOff) { F.s(B.hat, 1e-4, 1e-4, 1e-4); }
  };
  rig.layer = st.fn;
  rig.__phys = st;
  return st;
}
export function bearLayerDone(rig) {
  const st = rig.__phys;
  if (!st || st.hatOff || st.flail) return;
  if (rig.layer === st.fn) rig.layer = st.prev;
  rig.__phys = null;
}

function flailLayer(T) {
  return (F, c, name, B) => {
    const t = T.t, k = T.flailK;
    if (k <= 0.01) return;
    const S = Math.sin;
    if (T.style === 'ball' && T.phase === 'air') return; // the cannonball pose tucks by itself
    if (T.phase === 'down' || T.style === 'flop') {
      // limp: arms thrown out, legs splayed, a twitch now and then
      const tw = Math.max(0, S(t * 7.3)) ** 18;
      F.aim(B.armL, -15, 15 + tw * 3, 3, 0.4);
      F.aim(B.armR, 15, 15 + tw * 2, 3, 0.4);
      F.r(B.legL, -0.35, 0, -0.45 - tw * 0.2); F.r(B.legR, -0.35, 0, 0.45);
      F.ar(B.head, -0.15, 0.2 * S(t * 2.1), 0.1);
      c.face = 'dizzy';
      return;
    }
    F.aim(B.armL, -11 + 2.5 * S(t * 19), 22 + 6 * S(t * 23) * k, 5 + 3.5 * Math.cos(t * 17), 0.5);
    F.aim(B.armR, 11 + 2.5 * S(t * 21 + 1), 22 + 6 * S(t * 19 + 2) * k, 5 + 3.5 * Math.cos(t * 15 + 1), 0.5);
    F.r(B.legL, 0.75 * S(t * 17) * k - 0.2, 0, -0.3); F.r(B.legR, 0.75 * S(t * 17 + Math.PI) * k - 0.2, 0, 0.3);
    F.ar(B.head, 0.25 * S(t * 13) * k, 0.3 * S(t * 9) * k, 0);
    F.ar(B.spine, -0.2 * k, 0, 0);
    c.face = 'shocked';
  };
}

// ------------------------------------------------------------------ actor adapters
function adapter(game, a) {
  // the fox
  if (a === game.fox || a?.kind === 'fox') {
    const f = game.fox;
    return {
      kind: 'fox', rig: f.rig, root: f.rig.root, h: 1.25, r: 0.27, scale: 1,
      get x() { return f.x; }, get z() { return f.z; }, get y() { return f.y; }, get heading() { return f.heading; },
      take(T) {
        T.prevCine = f.cine; T.prevTarget = f.target;
        f.target = null;
        f.cine = { anim: 'panic', face: null };
      },
      pose(T) {
        if (!f.cine) f.cine = { anim: null, face: null };
        f.cine.face = null;
        f.cine.anim = T.phase === 'air' ? (T.style === 'ball' ? 'cower' : 'panic') : T.phase === 'down' ? (T.inWater ? 'panic' : 'faint') : T.phase === 'getup' ? 'dizzy' : null;
      },
      place(x, y, z, heading) { f.x = x; f.z = z; f.y = y; if (heading != null) f.heading = heading; },
      release(T) {
        f.cine = T.prevCine && T.prevCine !== f.cine ? T.prevCine : T.keepCine ? f.cine : null;
        if (f.cine) f.cine.anim = null;
        // back on his feet: he dusts his coat off and sets his hat straight
        if (T.inWater || T.dustOff === false) return;
        const c = f.cine || (f.cine = { anim: null, face: null, dust: true });
        c.anim = 'dust_off';
        try { game.particles?.dust?.(f.x, (f.y || 0) + 0.35, f.z, 5); } catch { /* */ }
        T.world.after(1.9, () => { if (f.cine === c && c.anim === 'dust_off') { c.anim = null; if (c.dust) f.cine = null; } });
      },
    };
  }
  // a gameplay bear (BearSystem)
  if (a && a.rig && a.def && a.typeId && !a.dir) {
    const b = a, s = (b.def.scale || 1) * (b.rig.P?.size || 1);
    return {
      kind: 'bear', rig: b.rig, root: b.rig.root, h: 2.0 * s, r: 0.4 * s, scale: s,
      get x() { return b.x; }, get z() { return b.z; }, get y() { return b.y; }, get heading() { return b.heading; },
      take(T) {
        T.prevScript = b.script || null;
        b.script = { tumble: T, update: () => !T.finished, pose: () => T.bearPose() };
        b.moving = false; b.lunge = 0;
      },
      pose() {},
      place(x, y, z, heading) { b.x = x; b.z = z; b.y = y; if (heading != null) b.heading = heading; },
      release(T) {
        if (b.script?.tumble === T) b.script = T.prevScript;
        // a bear knocked off the trail picks the walk up from where it landed (no snap back)
        const S = game.bears;
        if (S?.trail && (b.state === 'commute' || b.state === 'commuteUp')) {
          let best = 0, bd = Infinity;
          for (let i = 0; i < S.trail.length; i++) { const p = S.trail[i], d = (p[0] - b.x) ** 2 + (p[2] - b.z) ** 2; if (d < bd) { bd = d; best = i; } }
          b.trailD = S.trailLen[best] ?? b.trailD;
        }
      },
    };
  }
  // a Director StageBear (or anything with x / z / heading / rig)
  const sb = a;
  const s = (sb.def?.scale || 1) * (sb.scaleK || 1) * (sb.rig?.P?.size || 1);
  return {
    kind: 'stage', rig: sb.rig, root: sb.rig.root, h: 2.0 * s, r: 0.4 * s, scale: s,
    get x() { return sb.x; }, get z() { return sb.z; }, get y() { return sb.y; }, get heading() { return sb.heading; },
    take(T) { sb.tumble = T; sb.walk?.res?.(false); sb.walk = null; },
    pose() {},
    place(x, y, z, heading) { sb.x = x; sb.z = z; sb.y = y; if (heading != null) sb.heading = heading; },
    release(T) { if (sb.tumble === T) sb.tumble = null; },
  };
}

// ------------------------------------------------------------------ the tumble
export class Tumble {
  constructor(world, actor, o = {}) {
    this.world = world;
    this.game = world.game;
    this.actor = actor;
    this.A = adapter(this.game, actor);
    const A = this.A;
    this.style = o.style || 'flail';
    this.t = 0;
    this.phase = 'air';
    this.flailK = 1;
    this.downT = 0;
    this.lie = o.lie ?? (this.style === 'flop' ? 1.0 : 0.55);
    this.getupDur = o.getup ?? 0.55;
    this.maxT = o.maxT ?? 3.2;
    this.onLand = o.onLand || null;
    this.onDone = o.onDone || null;
    this.bounces = 0;
    this.finished = false;
    this.inWater = false;
    this.landed = new Promise((r) => { this._landRes = r; });
    this.done = new Promise((r) => { this._doneRes = r; });
    // the capsule: centre at mid height, axis along the body
    const h = A.h, r = A.r;
    this.c = h * 0.48; // root -> capsule centre
    const heading = A.heading || 0;
    const body = (this.body = new Body({
      kind: 'actor', shape: 'capsule', r, hh: Math.max(0.05, h * 0.5 - r), mass: o.mass ?? 6 * A.scale,
      rest: o.rest ?? 0.32, fric: o.fric ?? 0.55, buoy: A.kind === 'fox' ? 1.25 : 1.35, drag: 0.05, angDrag: 0.35, collide: false, life: Infinity,
    }));
    body.p.set(A.x, (A.y || 0) + this.c, A.z);
    body.q.setFromEuler(_e.set(0, Math.PI / 2 - heading, 0, 'YXZ'));
    const [dx, dz] = o.dir || [Math.cos(heading + Math.PI), Math.sin(heading + Math.PI)];
    const dl = Math.hypot(dx, dz) || 1;
    const ux = dx / dl, uz = dz / dl;
    const power = o.power ?? 3.5, up = o.up ?? 4;
    body.v.set(ux * power, up, uz * power);
    // head over heels along the push (axis = up x dir), a touch of twist
    const spin = o.spin ?? 6;
    _v.set(uz, 0, -ux).multiplyScalar(-spin); // cross(dir, up)
    body.w.copy(_v);
    body.w.y = (o.twist ?? (Math.random() - 0.5) * 3);
    body.onHit = (B, sp) => this.hit(sp);
    body.onWater = (B, sp) => this.splash(sp);
    A.take(this);
    if (A.kind !== 'fox' && A.rig) {
      const L = bearLayer(A.rig);
      L.flail = flailLayer(this);
    }
    kickRig(A.rig, 'hit', 1.2);
    world.audio('whoosh', { volume: 0.35, pitch: 1.1 + Math.random() * 0.2 });
  }

  hit(sp) {
    const g = this.game, B = this.body;
    this.bounces++;
    const k = Math.min(1.6, sp / 4);
    kickRig(this.A.rig, 'land', 0.5 + k);
    try {
      const gy = this.world.ground(B.p.x, B.p.z);
      g.particles?.dust?.(B.p.x, gy + 0.05, B.p.z, Math.round(3 + k * 6));
      if (sp > 3) g.particles?.kick?.(B.p.x, gy + 0.05, B.p.z, 3);
    } catch { /* */ }
    this.world.audio(sp > 4 ? 'box_thump' : 'box_land', { volume: Math.min(0.55, 0.15 + k * 0.3), pitch: 0.7 + Math.random() * 0.2 });
    if (sp > 4.5) this.world.shake?.(Math.min(0.6, 0.15 + sp * 0.04) * this.A.scale);
    if (this.bounces === 1) { this._landRes?.(this); this.onLand?.(this); }
  }

  splash(sp) {
    const g = this.game, B = this.body;
    this.inWater = true;
    kickRig(this.A.rig, 'land', 1.4);
    try {
      if (sp > 2.5 || this.A.scale > 1) g.particles?.bigSplash?.(B.p.x, B.p.z);
      else g.particles?.splash?.(B.p.x, B.p.z, 18, 1.1);
      g.world?.sim?.disturb?.(B.p.x, B.p.z, 0.9 * this.A.scale, 0.9);
    } catch { /* */ }
    this.world.audio(sp > 2.5 ? 'bigsplash' : 'splash', { volume: 0.6, pitch: 1.1 - this.A.scale * 0.15 });
    this.world.shake?.(0.25 * this.A.scale);
    if (!this.bounces) { this.bounces = 1; this._landRes?.(this); this.onLand?.(this); }
  }

  /** the BearSystem pose while a gameplay bear tumbles */
  bearPose() {
    if (this.phase === 'air') return this.style === 'ball' ? 'cannonball' : 'stagger';
    if (this.phase === 'down') return this.inWater ? 'swim' : 'stagger';
    return this.inWater ? 'swim' : 'idle';
  }
  /** the StageBear pose (and its t01) */
  stagePose() {
    if (this.phase === 'air') return this.style === 'ball' ? ['cannonball', 0.55] : ['stagger', 0.06];
    if (this.phase === 'down') return this.inWater ? ['swim', null] : ['stagger', 0.06];
    return this.inWater ? ['swim', null] : ['idle', null];
  }

  /** a fixed physics step (the body is stepped by the world) */
  tick(h) {
    if (this.finished) return;
    this.t += h;
    const B = this.body;
    if (this.phase === 'air') {
      // a bear is not a ball: once it has hit the ground a while it digs in and stops rolling
      if (B.touching && this.t > 1.1 && !this.inWater) { const k = Math.max(0, 1 - 3.5 * h); B.w.multiplyScalar(k); B.v.x *= Math.max(0, 1 - 2.2 * h); B.v.z *= Math.max(0, 1 - 2.2 * h); }
      const calm = B.v.lengthSq() < 0.5 && B.w.lengthSq() < 1.2;
      if ((B.touching || this.inWater) && calm) this.downT += h; else this.downT = Math.max(0, this.downT - h * 2);
      if (this.downT > 0.12 || B.sleeping || this.t > this.maxT) { this.phase = 'down'; this.downT = 0; this.flailK = 1; }
    } else if (this.phase === 'down') {
      this.downT += h;
      // (one told to lie still gets up anyway once the scene that floored it is over)
      if (this.downT > this.lie || (this.lie === Infinity && this.downT > 1 && !this.game.director?.active)) this.startGetup();
    } else if (this.phase === 'getup') {
      this.gt += h;
      if (this.gt >= this.getupDur) this.finish();
    }
    // the flail calms as it slows down
    if (this.phase === 'air') this.flailK = Math.min(1, 0.35 + B.v.length() / 4);
  }

  /** get up now (a tumble started with lie: Infinity stays down until told) */
  rise() { this.lie = 0; if (this.phase === 'down') this.startGetup(); }

  startGetup() {
    const B = this.body;
    this.phase = 'getup';
    this.gt = 0;
    B.kinematic = true; B.v.set(0, 0, 0); B.w.set(0, 0, 0);
    this.q0 = B.q.clone();
    this.p0 = B.p.clone();
    // stand facing where the belly points (or keep the old heading if it lies flat on its back)
    _f.set(0, 0, 1).applyQuaternion(B.q); _f.y = 0;
    if (_f.lengthSq() < 0.05) { _f.set(0, 1, 0).applyQuaternion(B.q); _f.y = 0; _f.multiplyScalar(-1); }
    if (_f.lengthSq() < 1e-4) _f.set(1, 0, 0);
    _f.normalize();
    this.heading1 = Math.atan2(_f.z, _f.x);
    this.q1 = new THREE.Quaternion().setFromEuler(_e.set(0, Math.PI / 2 - this.heading1, 0, 'YXZ'));
    const gy = this.inWater ? this.waterY() : this.world.ground(B.p.x, B.p.z);
    this.y1 = gy;
    if (this.A.kind !== 'fox' && this.A.rig?.__phys) this.A.rig.__phys.flail = null;
    kickRig(this.A.rig, 'jolt', 1);
    this.world.audio('pop', { volume: 0.25, pitch: 0.8 });
  }

  waterY() {
    const g = this.game;
    try { return -0.1 - 0.35 * this.A.scale + (g.world?.sim?.heightAt?.(this.body.p.x, this.body.p.z) || 0); } catch { return -0.45; }
  }

  finish() {
    if (this.finished) return;
    this.finished = true;
    const B = this.body;
    this.A.place(B.p.x, this.y1 ?? this.world.ground(B.p.x, B.p.z), B.p.z, this.heading1);
    if (this.A.kind !== 'fox' && this.A.rig) { const L = this.A.rig.__phys; if (L) L.flail = null; bearLayerDone(this.A.rig); }
    // the root goes back to the owner's own transform next frame
    try { this.A.root.quaternion.setFromEuler(_e.set(0, Math.PI / 2 - this.heading1, 0, 'YXZ')); } catch { /* */ }
    this.A.release(this);
    kickRig(this.A.rig, 'land', 0.8);
    this._landRes?.(this);
    this._doneRes?.(this);
    this.onDone?.(this);
  }

  /** after the world step: put the rig on the capsule */
  apply() {
    if (this.finished) return;
    const B = this.body, root = this.A.root;
    if (!root) return;
    let q = B.q, px = B.p.x, py = B.p.y, pz = B.p.z;
    if (this.phase === 'getup') {
      const u = smooth(this.gt / this.getupDur);
      _q.copy(this.q0).slerp(this.q1, u);
      q = _q;
      // a little hop up onto the feet
      const hop = Math.sin(Math.min(1, this.gt / this.getupDur) * Math.PI) * 0.22 * this.A.scale;
      const yc = this.y1 + this.c;
      py = this.p0.y + (yc - this.p0.y) * u + hop;
      px = this.p0.x; pz = this.p0.z;
    }
    // root = centre - q * (0, c, 0)
    _v.set(0, this.c, 0).applyQuaternion(q);
    root.position.set(px - _v.x, py - _v.y, pz - _v.z);
    root.quaternion.copy(q);
    // keep the owner's logical position on the body (bubbles, shadows, AI after)
    if (this.A.kind === 'bear') { this.actor.x = px; this.actor.z = pz; this.actor.y = root.position.y; }
    else if (this.A.kind === 'fox') { const f = this.game.fox; f.x = px; f.z = pz; }
    else { this.actor.x = px; this.actor.z = pz; }
    this.A.pose(this);
    // seeing stars while down
    if (this.phase === 'down' && !this.inWater && Math.random() < 0.08) {
      try { this.game.particles?.stars?.(px, py + 0.5 * this.A.scale, pz, 1); } catch { /* */ }
    }
  }
}

export { UP };
