// [v34 cine] The cinematic camera (game.director.cam): a physical camera operator on top of the
// game's camera rig (src/core/cameraRig.js).
//
// The script says where to look; the operator gets there like a real rig would:
//   cut     straight there
//   ease    a timed move on an easing curve (what c.shot always did)
//   dolly   a critically damped spring: starts soft, lands soft
//   whip    an under-damped spring: a fast whip pan that overshoots and settles, the zoom breathing out
//   track   follows a moving actor on a spring, leading it a little
// and on top of that layers:
//   handheld  slow drift, like a camera on a shoulder (amplitude in screen pixels)
//   impact    a directional shake on a stiff, lightly damped spring (it knocks and rings out)
//   punch     a zoom kick that springs back (an impact pushing the lens in)
//
// While a scene runs the camera writes rig.goal / rig.target / wupp / yaw every frame, so the rig's
// own smoothing never doubles up. Old scripts that set rig.goal / rig.wuppGoal / rig.yawGoal directly
// still work: the operator notices the new framing and eases there the way the rig used to.
import { Spring, Spring3 } from '../physics/spring.js';

const EASE = {
  inout: (t) => (t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2),
  out: (t) => 1 - (1 - t) ** 3,
  in: (t) => t * t * t,
  linear: (t) => t,
  smooth: (t) => t * t * (3 - 2 * t),
  expo: (t) => (t >= 1 ? 1 : 1 - 2 ** (-10 * t)),
};
const angleDiff = (a, b) => { let d = b - a; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI; return d; };
const damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt));

export class CineCam {
  constructor(game) {
    this.game = game;
    this.on = false;
    this.t = 0;
    this.want = { x: 0, y: 0, z: 0, zoom: 0.03, yaw: 0 };
    this.cur = { x: 0, y: 0, z: 0, lz: Math.log(0.03), yaw: 0 };
    this.vel = { x: 0, y: 0, z: 0, lz: 0, yaw: 0 };
    this.mode = 'adopt';
    this.spr = { freq: 1, zeta: 1 };
    this.move = null;
    this.trackOn = null;
    this.hand = { amp: 0, goal: 0 };
    this.shk = new Spring3(7.5, 0.16);
    this.punchS = new Spring(3.2, 0.32);
    this.last = { x: NaN, z: NaN, w: NaN, yaw: NaN };
    this.seed = 17.3;
  }

  get rig() { return this.game.rig; }

  begin() {
    const r = this.rig;
    if (!r) return;
    this.on = true;
    this.mode = 'adopt';
    this.move = null; this.trackOn = null;
    this.cur.x = r.target.x; this.cur.y = r.target.y; this.cur.z = r.target.z;
    this.cur.lz = Math.log(r.wupp); this.cur.yaw = r.yaw;
    this.want.x = r.goal.x; this.want.y = r.goal.y || 0; this.want.z = r.goal.z; this.want.zoom = r.wuppGoal; this.want.yaw = r.yawGoal;
    for (const k in this.vel) this.vel[k] = 0;
    this.shk.reset(); this.punchS.reset();
    this.hand.amp = this.hand.goal = 0;
    this.last.x = NaN;
  }
  end() {
    this.on = false;
    this.move = null; this.trackOn = null;
    this.hand.amp = this.hand.goal = 0;
  }

  // ---------------------------------------------------------------- moves
  /** where a target is: [x, z] | actor | () => ({x, z}) */
  _at(who, dx = 0, dz = 0) {
    if (!who) return { x: this.want.x, z: this.want.z };
    if (typeof who === 'function') { const p = who(); return { x: p.x + dx, z: p.z + dz }; }
    if (Array.isArray(who)) return { x: who[0] + dx, z: who[1] + dz };
    return { x: who.x + dx, z: who.z + dz };
  }
  _set(p, o) {
    this.want.x = p.x; this.want.z = p.z;
    if (o.lift != null) this.want.y = o.lift;
    if (o.zoom != null) this.want.zoom = o.zoom;
    if (o.yaw != null) this.want.yaw = this.cur.yaw + angleDiff(this.cur.yaw, o.yaw);
  }
  cut(who, o = {}) {
    const p = this._at(who, o.dx, o.dz);
    this._set(p, o);
    this.cur.x = p.x; this.cur.z = p.z; this.cur.y = this.want.y;
    this.cur.lz = Math.log(this.want.zoom); this.cur.yaw = this.want.yaw;
    for (const k in this.vel) this.vel[k] = 0;
    this.mode = 'hold'; this.move = null; this.trackOn = null;
    this._write(0);
    return Promise.resolve();
  }
  ease(who, o = {}) {
    const dur = Math.max(0.01, o.dur ?? 1.1);
    const p = this._at(who, o.dx, o.dz);
    const from = { x: this.cur.x, y: this.cur.y, z: this.cur.z, lz: this.cur.lz, yaw: this.cur.yaw };
    this._set(p, o);
    this.trackOn = null;
    this.mode = 'ease';
    return new Promise((res) => {
      this.move = { t: 0, dur, from, who, dx: o.dx || 0, dz: o.dz || 0, E: EASE[o.ease] || EASE.inout, res, arc: o.arc || 0 };
    });
  }
  spring(who, o = {}) {
    const p = this._at(who, o.dx, o.dz);
    this._set(p, o);
    this.trackOn = null;
    this.move = null;
    this.mode = 'spring';
    this.spr.freq = o.freq ?? 0.9; this.spr.zeta = o.zeta ?? 1;
    const max = o.max ?? 3;
    return new Promise((res) => { this.springRes = res; this.springMax = max; this.springT = 0; });
  }
  dolly(who, o = {}) { return this.spring(who, { freq: 0.75, zeta: 1, ...o }); }
  whip(who, o = {}) {
    // a whip pan: a stiff, under-damped spring (overshoot, settle) and the lens breathing out mid-move
    this.punch(-(o.breathe ?? 0.12));
    this.impact(0.15);
    return this.spring(who, { freq: 1.7, zeta: 0.45, max: 1.6, ...o });
  }
  track(who, o = {}) {
    this.mode = 'track';
    this.move = null;
    this.trackOn = { who, lead: o.lead ?? 0.6, dx: o.dx || 0, dz: o.dz || 0, px: who.x, pz: who.z, vx: 0, vz: 0 };
    if (o.zoom != null) this.want.zoom = o.zoom;
    if (o.lift != null) this.want.y = o.lift;
    this.spr.freq = o.freq ?? 1.2; this.spr.zeta = o.zeta ?? 0.85;
    let on = true;
    return () => { if (on && this.trackOn?.who === who) { this.trackOn = null; this.mode = 'spring'; } on = false; };
  }
  zoomTo(zoom, dur = 1.5, ease = 'out') {
    // a push-in / pull-out that leaves the position move alone
    const z0 = Math.log(this.want.zoom), z1 = Math.log(zoom);
    this.want.zoom = zoom;
    this.zoomMove = { t: 0, dur, z0, z1, E: EASE[ease] || EASE.out };
  }
  /** cut so that `b` lands on screen where `a` was (a match cut) */
  match(a, b, o = {}) {
    const pa = this._at(a), pb = this._at(b);
    const ox = this.cur.x - pa.x, oz = this.cur.z - pa.z;
    const k = (o.zoom ?? this.want.zoom) / this.want.zoom;
    return this.cut([pb.x + ox * k, pb.z + oz * k], { zoom: o.zoom ?? this.want.zoom, lift: o.lift, yaw: o.yaw });
  }

  // ---------------------------------------------------------------- overlays
  handheld(amp = 1.5) { this.hand.goal = amp; }
  /** a knock: power ~ 0.2 (bump) .. 1 (a bear lands on the lens); dir [x, y] in screen space */
  impact(power = 0.5, dir = null) {
    const a = Math.random() * Math.PI * 2;
    const dx = dir ? dir[0] : Math.cos(a), dy = dir ? dir[1] : Math.sin(a) * 0.6 + 0.4;
    const k = 60 * power;
    this.shk.kick(dx * k, dy * k, 0);
  }
  punch(k = 0.1) { this.punchS.kick(-k * 22); }

  // ---------------------------------------------------------------- frame
  update(dt) {
    if (!this.on) return;
    const r = this.rig;
    if (!r) return;
    dt = Math.min(0.1, Math.max(0, dt || 0));
    this.t += dt;
    // outside writes: an old script moved rig.goal / zoom / yaw itself
    const L = this.last;
    if (!(Math.abs(r.goal.x - L.x) < 1e-4 && Math.abs(r.goal.z - L.z) < 1e-4)) {
      if (Number.isFinite(L.x)) {
        const cutNow = Math.abs(r.target.x - r.goal.x) < 1e-4 && Math.abs(r.target.z - r.goal.z) < 1e-4;
        this.want.x = r.goal.x; this.want.z = r.goal.z; this.want.y = r.goal.y || 0;
        if (cutNow) { this.cur.x = r.goal.x; this.cur.z = r.goal.z; this.cur.y = this.want.y; }
        this.mode = 'adopt'; this.move = null; this.trackOn = null;
      }
    }
    if (Number.isFinite(L.w) && Math.abs(r.wuppGoal - L.w) > 1e-7 && !this.move) {
      this.want.zoom = r.wuppGoal;
      if (Math.abs(r.wupp - r.wuppGoal) < 1e-7) this.cur.lz = Math.log(r.wuppGoal);
      this.zoomMove = null;
      if (this.mode !== 'adopt' && this.mode !== 'track') this.mode = this.mode === 'hold' ? 'adopt' : this.mode;
    }
    if (Number.isFinite(L.yaw) && Math.abs(angleDiff(L.yaw, r.yawGoal)) > 1e-5) this.want.yaw = this.cur.yaw + angleDiff(this.cur.yaw, r.yawGoal);
    // old one-shot shakes (rig.shake) become impacts on the spring
    if (r.shake > 0) { this.impact(Math.min(1.2, r.shake * 0.8)); r.shake = 0; }
    const C = this.cur, V = this.vel, W = this.want;
    const lzW = Math.log(Math.max(1e-4, W.zoom));
    switch (this.mode) {
      case 'ease': {
        const M = this.move;
        if (!M) { this.mode = 'hold'; break; }
        M.t += dt;
        const k = Math.min(1, M.t / M.dur), e = M.E(k);
        const p = M.who ? this._at(M.who, M.dx, M.dz) : W;
        C.x = M.from.x + (p.x - M.from.x) * e;
        C.z = M.from.z + (p.z - M.from.z) * e;
        C.y = M.from.y + (W.y - M.from.y) * e + (M.arc ? Math.sin(k * Math.PI) * M.arc : 0);
        if (!this.zoomMove) C.lz = M.from.lz + (lzW - M.from.lz) * e;
        C.yaw = M.from.yaw + (W.yaw - M.from.yaw) * e;
        if (k >= 1) { this.move = null; this.mode = 'hold'; W.x = p.x; W.z = p.z; M.res?.(); }
        break;
      }
      case 'spring':
      case 'track': {
        if (this.trackOn) {
          const T = this.trackOn, a = T.who;
          const vx = (a.x - T.px) / Math.max(1e-3, dt), vz = (a.z - T.pz) / Math.max(1e-3, dt);
          T.px = a.x; T.pz = a.z;
          T.vx = damp(T.vx, Math.abs(vx) < 30 ? vx : 0, 4, dt); T.vz = damp(T.vz, Math.abs(vz) < 30 ? vz : 0, 4, dt);
          W.x = a.x + T.dx + T.vx * T.lead; W.z = a.z + T.dz + T.vz * T.lead;
        }
        this._springStep(dt, lzW);
        if (this.springRes) {
          this.springT += dt;
          const near = Math.abs(C.x - W.x) + Math.abs(C.z - W.z) < 0.01 && Math.abs(V.x) + Math.abs(V.z) < 0.05;
          if (near || this.springT > this.springMax) { const f = this.springRes; this.springRes = null; f(); }
        }
        break;
      }
      case 'hold':
        C.x = W.x; C.z = W.z; C.y = damp(C.y, W.y, 8, dt);
        if (!this.zoomMove) C.lz = damp(C.lz, lzW, 10, dt);
        C.yaw = damp(C.yaw, W.yaw, 9, dt);
        break;
      default: // adopt: behave like the rig itself would
        C.x = damp(C.x, W.x, 6, dt); C.z = damp(C.z, W.z, 6, dt); C.y = damp(C.y, W.y, 6, dt);
        if (!this.zoomMove) C.lz = damp(C.lz, lzW, 12, dt);
        C.yaw = damp(C.yaw, W.yaw, 9, dt);
        break;
    }
    if (this.zoomMove) {
      const Z = this.zoomMove;
      Z.t += dt;
      const k = Math.min(1, Z.t / Z.dur);
      C.lz = Z.z0 + (Z.z1 - Z.z0) * Z.E(k);
      if (k >= 1) this.zoomMove = null;
    }
    this._write(dt);
  }

  _springStep(dt, lzW) {
    const C = this.cur, V = this.vel, W = this.want;
    const w = 2 * Math.PI * this.spr.freq, k = w * w, c = 2 * this.spr.zeta * w;
    const n = Math.max(1, Math.ceil(dt / (1 / 240))), h = dt / n;
    for (let i = 0; i < n; i++) {
      V.x += (-k * (C.x - W.x) - c * V.x) * h; C.x += V.x * h;
      V.z += (-k * (C.z - W.z) - c * V.z) * h; C.z += V.z * h;
      V.y += (-k * (C.y - W.y) - c * V.y) * h; C.y += V.y * h;
      if (!this.zoomMove) { V.lz += (-k * (C.lz - lzW) - c * V.lz) * h; C.lz += V.lz * h; }
      V.yaw += (-k * (C.yaw - W.yaw) - c * V.yaw) * h; C.yaw += V.yaw * h;
    }
  }

  _write(dt) {
    const r = this.rig, C = this.cur;
    // overlays: impact spring, handheld drift, zoom punch
    this.shk.step(dt, 0, 0, 0);
    this.punchS.step(dt, 0);
    this.hand.amp = damp(this.hand.amp, this.hand.goal, 2, dt);
    const zoom = Math.exp(C.lz) * Math.max(0.6, 1 + this.punchS.x * 0.02);
    let ox = this.shk.x, oy = this.shk.y;
    if (this.hand.amp > 0.01) {
      const t = this.t + this.seed;
      ox += this.hand.amp * (Math.sin(t * 0.61) * 0.6 + Math.sin(t * 1.37 + 1.3) * 0.3 + Math.sin(t * 2.9 + 0.2) * 0.1);
      oy += this.hand.amp * (Math.sin(t * 0.47 + 2.1) * 0.6 + Math.sin(t * 1.13 + 0.4) * 0.3 + Math.sin(t * 3.3 + 1.1) * 0.1);
    }
    // screen pixels -> world along the camera's right / up
    const px = zoom, yaw = C.yaw, pitch = r.pitch ?? 0.77;
    const sy = Math.sin(yaw), cy = Math.cos(yaw), sp = Math.sin(pitch), cp = Math.cos(pitch);
    const x = C.x + (cy * ox + -sy * sp * oy) * px;
    const y = C.y + (cp * oy) * px;
    const z = C.z + (-sy * ox + -cy * sp * oy) * px;
    r.goal.set(x, y, z);
    r.target.set(x, y, z);
    r.wupp = r.wuppGoal = zoom;
    r.yaw = r.yawGoal = C.yaw;
    this.last.x = x; this.last.z = z; this.last.w = zoom; this.last.yaw = C.yaw;
  }
}

export { EASE };
