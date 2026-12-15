// [v34 cine] Springs for secondary motion and the cinematic camera.
//
//   Spring(freq, zeta)   one value, frequency in Hz, damping ratio (1 = critical, < 1 overshoots)
//   Spring3(freq, zeta)  the same on x / y / z
//   kickRig(rig, kind, k) an impulse into any rig's own jiggle springs (bear, fox, critterKit rigs):
//                        'hit' | 'land' | 'turn' | 'jolt' | 'wobble', k = strength (1 = a solid knock)
//
// Every step is sub-stepped to <= 1/240 s, so a slow frame never blows a stiff spring up.
const TAU = Math.PI * 2;
const H = 1 / 240;

export class Spring {
  constructor(freq = 2, zeta = 0.6, x = 0) {
    this.freq = freq; this.zeta = zeta;
    this.x = x; this.v = 0; this.target = x;
  }
  set(freq, zeta) { if (freq != null) this.freq = freq; if (zeta != null) this.zeta = zeta; return this; }
  reset(x = 0) { this.x = x; this.v = 0; this.target = x; return this; }
  kick(v) { this.v += v; return this; }
  step(dt, target = this.target) {
    this.target = target;
    if (!(dt > 0)) return this.x;
    const w = TAU * this.freq, k = w * w, c = 2 * this.zeta * w;
    const n = Math.max(1, Math.ceil(dt / H)), h = dt / n;
    for (let i = 0; i < n; i++) {
      this.v += (-k * (this.x - target) - c * this.v) * h;
      this.x += this.v * h;
    }
    return this.x;
  }
  /** settled within eps (value) and epsV (speed) */
  settled(eps = 1e-3, epsV = 1e-2) { return Math.abs(this.x - this.target) < eps && Math.abs(this.v) < epsV; }
}

export class Spring3 {
  constructor(freq = 2, zeta = 0.6) {
    this.freq = freq; this.zeta = zeta;
    this.x = 0; this.y = 0; this.z = 0; this.vx = 0; this.vy = 0; this.vz = 0;
  }
  set(freq, zeta) { if (freq != null) this.freq = freq; if (zeta != null) this.zeta = zeta; return this; }
  reset(x = 0, y = 0, z = 0) { this.x = x; this.y = y; this.z = z; this.vx = this.vy = this.vz = 0; return this; }
  kick(x, y, z) { this.vx += x; this.vy += y; this.vz += z; return this; }
  step(dt, tx = 0, ty = 0, tz = 0) {
    if (!(dt > 0)) return this;
    const w = TAU * this.freq, k = w * w, c = 2 * this.zeta * w;
    const n = Math.max(1, Math.ceil(dt / H)), h = dt / n;
    for (let i = 0; i < n; i++) {
      this.vx += (-k * (this.x - tx) - c * this.vx) * h;
      this.vy += (-k * (this.y - ty) - c * this.vy) * h;
      this.vz += (-k * (this.z - tz) - c * this.vz) * h;
      this.x += this.vx * h; this.y += this.vy * h; this.z += this.vz * h;
    }
    return this;
  }
  settled(tx = 0, ty = 0, tz = 0, eps = 1e-3) {
    return Math.abs(this.x - tx) + Math.abs(this.y - ty) + Math.abs(this.z - tz) < eps && Math.abs(this.vx) + Math.abs(this.vy) + Math.abs(this.vz) < eps * 10;
  }
}

// ------------------------------------------------------------------ rig impulses
// Every rig in the game already carries jiggle springs driven by its own motion (bearRig.sp,
// FoxRig._sec, critterKit _jiggles). An outside event (a knock, a landing, a whip turn) pushes on
// those same springs, so a hit reads all the way through the hat, ears, tail, belly and tie.
const rnd = (a) => (Math.random() - 0.5) * 2 * a;
export function kickRig(rig, kind = 'hit', k = 1) {
  if (!rig) return;
  try {
    const S = rig.sp;
    if (S && S.hatY) { // bear
      const s = kind === 'land' ? { sq: -5, hat: 15, ear: 9, bel: -6, tie: 4, tail: 5 }
        : kind === 'turn' ? { sq: 0.4, hat: 4, ear: 5, bel: 2, tie: 6, tail: 7 }
          : kind === 'jolt' ? { sq: -1.6, hat: 7, ear: 4, bel: -3, tie: -3, tail: 3 }
            : kind === 'wobble' ? { sq: 1, hat: 5, ear: 5, bel: 4, tie: 4, tail: 4 }
              : { sq: 2.4, hat: 13, ear: 7, bel: 5, tie: -7, tail: 6 };
      S.squash.kick(s.sq * k);
      S.hatY.kick(s.hat * k); S.hatX.kick(rnd(5) * k); S.hatZ.kick(rnd(5) * k);
      S.earLz.kick(-s.ear * k); S.earRz.kick(s.ear * k); S.earLx.kick(rnd(4) * k); S.earRx.kick(rnd(4) * k);
      S.bellyS.kick(s.bel * k); S.bellyZ.kick(rnd(2) * k);
      S.tieX.kick(s.tie * k); S.tieZ.kick(rnd(4) * k);
      S.tailX.kick(rnd(s.tail) * k); S.tailZ.kick(rnd(s.tail) * k);
      S.headX?.kick(rnd(2) * k); S.headZ?.kick(rnd(2) * k);
      return;
    }
    const F = rig._sec;
    if (F && F.tail) { // fox
      const up = kind === 'land' ? 1 : kind === 'turn' ? 0.3 : 0.7;
      for (const t of F.tail) { t.x.v += rnd(5) * k; t.y.v += (rnd(6) + (kind === 'turn' ? 6 : 0)) * k; }
      for (const e of F.ears) { e.x.v += rnd(5) * k; e.z.v += rnd(7) * k; }
      F.hat.x.v += rnd(3) * k; F.hat.z.v += rnd(3) * k; F.hat.y.v += 1.4 * up * k;
      F.belly.v += (kind === 'land' ? -2.5 : 1.5) * k;
      if (rig._hatSq) rig._hatSq.v += (kind === 'land' ? -4 : 2.5) * k;
      if (rig._headSq) rig._headSq.v += (kind === 'land' ? -2 : 1.2) * k;
      return;
    }
    if (rig._jiggles?.length) { // critterKit rigs
      for (const J of rig._jiggles) J.sp.v += rnd(6) * k + (kind === 'land' ? 3 * k : 0);
    }
  } catch { /* a rig without springs */ }
}
