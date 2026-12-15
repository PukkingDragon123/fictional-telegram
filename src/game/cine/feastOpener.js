// [v31 cine] The 5 PM opener, super cinematic. Replaces the single office shot at the start of
// every feast (src/game/Cinematic.js startFeast -> the intro). About six seconds, a tap skips it,
// then the camera is handed to the player as before.
// [v34 cine] Restaged on the physical camera (game.director.cam: springs, whip pans, impacts) and
// the physics world (game.physics): the bears now burst out on a beat.
//
//   A  0.0s  extreme close-up on the rooftop steam whistle: TOOOOOT! knocks the lens, the steam
//            blasts, the camera keeps creeping in on a slow dolly
//   B  1.25s whip pan down to the facade clock (it overshoots and settles); the day's title card
//            drops in; the camera tilts down the tower to the lobby
//   C  2.8s  low on the lobby doors. The first bear bursts out: an impact frame (hit-stop), the lens
//            takes the knock, time drops to slow motion. A spray of pay-day coins rolls down the steps,
//            the bunting over the doors whips, the lead bear trips on the step and goes head over
//            heels down the trail, its hat spinning off; the next one stumbles
//   D  4.5s  time snaps back, a crane shot sweeps down the trail to the pond
// The office model is voxels at 0.25 world units placed at OFFICE (src/world/buildings.js).
import { OFFICE } from '../../world/worldgen.js';
import { floatTitle, clearFloats } from '../../ui/kinetic/floatText.js';

const VS = 0.25;
const W = (vx, vy, vz) => ({ x: OFFICE.x + vx * VS, y: OFFICE.h + vy * VS, z: OFFICE.z + vz * VS });
const WHISTLE = W(12.5, 45, -4.5);
const CLOCK = W(0, 27, 8);
const DOORS = W(-0.5, 2, 9);
const DOOR_T = 2.95; // when the first bear comes through the doors (opener time)
const lerp = (a, b, k) => a + (b - a) * k;

const DAY_TITLE = {
  Monday: ['MONDAY', 'OFF WORK!', 'shout'],
  Tuesday: ['TUESDAY', 'OFF WORK!', 'shout'],
  Wednesday: ['HUMP DAY', 'OFF WORK!', 'shout'],
  Thursday: ['THURSDAY', 'OFF WORK!', 'shout'],
  Friday: ['FRIDAY', 'TGIF!!!', 'gold'],
  Saturday: ['SATURDAY', 'OVERTIME!', 'shout'],
  Sunday: ['SUNDAY', 'BRUNCH!', 'happy'],
};

export class FeastOpener {
  constructor(game, end) {
    this.game = game;
    this.end = end; // { x, z, wupp }: where the crane lands (the player's camera)
    this.t = 0;
    this.beat = '';
    this.done = false;
    this.steamT = 0;
    this.barked = false;
    this.burst = false;
    this.tripped = false;
    this.stumbled = 0;
    // [v34 cine] the physical camera (falls back to writing the rig, as before)
    const D = game.director;
    this.cam = D?.cam && !D.active ? D.cam : null;
    if (this.cam) this.cam.begin();
    // the trail heads away from the doors this way
    const T = game.bears?.trail;
    if (T?.length > 8) { const dx = T[8][0] - T[0][0], dz = T[8][2] - T[0][2], l = Math.hypot(dx, dz) || 1; this.dir = [dx / l, dz / l]; } else this.dir = [1, 0.3];
    // a blood moon night: no pay day, no pratfalls
    this.blood = !!game.bearEvents?.moon?.siege;
    // the first bear comes through the doors on the beat
    this.holdBears();
  }

  get rig() { return this.game.rig; }
  get P() { return this.game.physics || null; }
  get D() { return this.game.director || null; }

  holdBears() {
    const q = (this.game.bears?.list || []).filter((b) => b.state === 'queued');
    if (!q.length) return;
    const first = Math.min(...q.map((b) => b.t));
    const shift = DOOR_T - first;
    if (shift > 0) for (const b of q) b.t += shift;
  }

  set(goal, wupp, yaw) {
    const r = this.rig;
    if (this.cam) { this.cam.cut([goal.x, goal.z], { lift: goal.y, zoom: wupp, yaw }); return; }
    r.goal.set(goal.x, goal.y, goal.z);
    r.target?.copy?.(r.goal);
    r.wupp = r.wuppGoal = wupp;
    if (yaw != null) { r.yaw = r.yawGoal = yaw; }
  }

  /** the first bears through the doors (visible, out of the queue) */
  outBears() { return (this.game.bears?.list || []).filter((b) => b.visible && b.rig && b.state !== 'queued' && !b.def?.boss); }

  update(dt) {
    if (this.done) return true;
    const g = this.game, r = this.rig, cam = this.cam;
    this.t += Math.min(0.1, dt);
    const t = this.t;
    // ---- A: the whistle (TOOOOOT!)
    if (t < 1.25) {
      if (this.beat !== 'A') {
        this.beat = 'A';
        this.yaw0 = r.yawGoal;
        this.set({ x: WHISTLE.x - 0.6, y: WHISTLE.y - 1.2, z: WHISTLE.z + 0.8 }, 0.0112, this.yaw0 + 0.35);
        if (cam) {
          // (a touch higher than the old framing, so the steam column is in the shot)
          cam.dolly([WHISTLE.x - 0.5, WHISTLE.z + 0.7], { zoom: 0.0092, lift: WHISTLE.y + 0.15, freq: 0.45 });
          cam.handheld(0.8);
        } else r.shake = Math.max(r.shake || 0, 0.55);
      }
      if (!this.tooted && t > 0.08) {
        // the blast knocks the lens up and pushes it in
        this.tooted = true;
        if (cam) { cam.impact(0.75, [0.2, 1]); cam.punch(0.1); }
        // the first blast: a fat burst of steam
        try { for (let i = 0; i < 3; i++) g.particles.puff(WHISTLE.x + (Math.random() - 0.5) * 0.3, WHISTLE.y + 0.4, WHISTLE.z, 3, 0.4); } catch { /* */ }
      }
      this.steamT -= dt;
      if (this.steamT <= 0) {
        this.steamT = 0.07;
        try { g.particles.puff(WHISTLE.x + (Math.random() - 0.5) * 0.2, WHISTLE.y + 0.5, WHISTLE.z, 2, 0.32 + Math.random() * 0.12); } catch { /* */ }
        if (Math.random() < 0.5) try { g.particles.smoke(WHISTLE.x, WHISTLE.y + 0.8, WHISTLE.z); } catch { /* */ }
      }
      if (!cam) r.wuppGoal = lerp(0.0105, 0.0094, t / 1.25);
      return false;
    }
    // ---- B: whip down to the clock, the day's title, tilt down the tower
    if (t < 2.8) {
      if (this.beat !== 'B') {
        this.beat = 'B';
        clearFloats((it) => it.cine);
        if (cam) {
          cam.handheld(0.4);
          cam.whip([CLOCK.x, CLOCK.z], { zoom: 0.021, lift: CLOCK.y - 1.4, yaw: this.yaw0, freq: 2.1, zeta: 0.42 });
          try { g.audio?.play?.('whoosh', { volume: 0.4, pitch: 0.9 }); } catch { /* */ }
        } else this.set({ x: CLOCK.x, y: CLOCK.y - 1.4, z: CLOCK.z }, 0.021, this.yaw0);
        const name = g.weekday?.() || 'Monday';
        const [kick, title, style] = DAY_TITLE[name] || DAY_TITLE.Monday;
        // [v32 cine] the day's shout hangs in front of the clock as 3D voxel letters; the time sits above as a card
        this.title = floatTitle({ kicker: kick, title: '5:00 PM', style: style === 'gold' ? 'gold' : 'shout', y: 0.1, ms: 2300 });
        this.word = g.director?.words3d?.(title, { at: { x: CLOCK.x, y: CLOCK.y - 1.6, z: CLOCK.z + 1.6 }, pal: style === 'gold' ? 'gold' : style === 'happy' ? 'green' : 'red', ms: 2600, size: 0.085 });
        g.audio?.play?.('bell', { volume: 0.35 });
      }
      if (cam) {
        // the title lands with a thump, then the tilt down to the lobby
        if (!this.thump && t > 1.5) { this.thump = true; cam.impact(0.35, [0, -1]); }
        if (!this.tilt && t > 1.85) { this.tilt = true; cam.ease([CLOCK.x, CLOCK.z], { lift: DOORS.y + 2.6, zoom: 0.026, dur: 0.95, ease: 'inout' }); }
      } else {
        const k = Math.min(1, (t - 1.25) / 1.55), e = k < 0.5 ? 2 * k * k : 1 - (-2 * k + 2) ** 2 / 2;
        r.goal.y = lerp(CLOCK.y - 1.4, DOORS.y + 2.6, e);
        r.wuppGoal = lerp(0.021, 0.026, e);
      }
      return false;
    }
    // ---- C: the doors burst open
    if (t < 4.5) {
      if (this.beat !== 'C') {
        this.beat = 'C';
        this.set({ x: DOORS.x + 1.2, y: DOORS.y + 0.6, z: DOORS.z + 1.6 }, 0.0165, this.yaw0 - 0.25);
        if (cam) { cam.handheld(1.3); cam.dolly([DOORS.x + 1.0, DOORS.z + 1.5], { zoom: 0.0178, lift: DOORS.y + 0.6, freq: 0.5 }); }
        try { g.audio?.play?.('footsteps', { volume: 0.5, pitch: 0.8 }); } catch { /* */ }
      }
      const out = this.outBears();
      if (!this.burst && (out.length || t > DOOR_T + 0.35)) this.doBurst(out);
      // the lead bear trips on the step and goes head over heels down the trail
      if (this.burst && !this.tripped && !this.blood && t > this.burstT + 0.28) this.doTrip();
      // the next ones out stumble through the mess
      if (this.tripped && this.stumbled < 2) {
        for (const b of out) {
          if (b === this.lead || b._cineStumble || this.stumbled >= 2) continue;
          if (Math.hypot(b.x - DOORS.x, b.z - DOORS.z) < 2.2) continue;
          b._cineStumble = true; this.stumbled++;
          this.P?.stumble(b, 1.1, this.dir);
          // no hat flew yet: this one loses it
          if (!this.hatFlew && this.P?.hatGeo(b.rig)) { this.hatFlew = true; this.P.hatOff(b, { v: [this.dir[0] * 0.8, 6, 1], spin: 13 }); }
        }
      }
      if (!cam) r.wuppGoal = lerp(0.0165, 0.0185, (t - 2.8) / 1.7);
      return false;
    }
    // ---- D: the crane down to the pond
    if (t < 6.2) {
      if (this.beat !== 'D') {
        this.beat = 'D';
        const E = this.end;
        if (cam) {
          cam.handheld(0);
          cam.ease([E.x, E.z], { zoom: E.wupp, lift: 0, yaw: E.yaw ?? this.yaw0, dur: 1.6, ease: 'inout', arc: 1.2 });
        } else this.from = { x: r.goal.x, y: r.goal.y, z: r.goal.z, w: r.wuppGoal, yaw: r.yawGoal };
        if (!this.D?.slow) g.timeScale = 1;
      }
      if (!cam) {
        const k0 = Math.min(1, (t - 4.5) / 1.7), k = k0 < 0.5 ? 2 * k0 * k0 : 1 - (-2 * k0 + 2) ** 2 / 2;
        const E = this.end;
        r.goal.x = lerp(this.from.x, E.x, k);
        r.goal.z = lerp(this.from.z, E.z, k);
        r.goal.y = lerp(this.from.y, 0, k);
        r.wuppGoal = lerp(this.from.w, E.wupp, k);
        r.yawGoal = lerp(this.from.yaw, E.yaw ?? this.yaw0, k);
      }
      return false;
    }
    this.stop();
    return true;
  }

  /** the doors burst: impact frame, slow motion, coins, the bunting whips */
  doBurst(out) {
    const g = this.game, cam = this.cam, P = this.P, D = this.D;
    this.burst = true;
    this.burstT = this.t;
    const gy = P ? P.ground(DOORS.x, DOORS.z + 0.8) : DOORS.y;
    if (D) {
      D.hitstop(0.09);
      D.slowmo(0.3, 1.0, { rampIn: 0.06, rampOut: 0.55 });
      D.flash('#fff3d6', 90, 0.32);
    } else g.timeScale = 0.45;
    if (cam) { cam.impact(0.9, [0.3, -1]); cam.punch(0.16); }
    else r_shake(g, 0.35);
    try { g.particles.dust(DOORS.x, gy + 0.1, DOORS.z + 0.6, 14); } catch { /* */ }
    try { g.particles.kick(DOORS.x, gy + 0.1, DOORS.z + 0.6, 4); } catch { /* */ }
    try { g.audio?.play?.('box_thump', { volume: 0.55, pitch: 0.75 }); } catch { /* */ }
    if (P && !this.blood) {
      // pay day: a spray of coins out of the doors, rolling down the steps
      P.burst('coin', { x: DOORS.x, y: gy + 0.7, z: DOORS.z + 0.7 }, { n: 18, power: 2.4, up: 4.6, dir: [this.dir[0] * 0.6, 0.8], spread: 1.1 });
      P.blast({ x: DOORS.x, y: gy, z: DOORS.z }, { power: 5, r: 4 });
    }
    if (!this.barked && out.length) { this.barked = true; try { g.audio?.play?.('roar', { volume: 0.35, pitch: 1.1 }); } catch { /* */ } }
  }

  doTrip() {
    this.tripped = true;
    const P = this.P, cam = this.cam;
    const out = this.outBears();
    const b = out.sort((a, c) => (c.trailD || 0) - (a.trailD || 0))[0];
    if (!P || !b) return;
    this.lead = b;
    const [dx, dz] = this.dir;
    // tumble down the trail toward the lens
    P.knock(b, [dx * 0.8, 0.6], { power: 2.4, up: 4.4, spin: 8, style: 'flail', lie: 0.45 });
    if (P.hatGeo(b.rig)) { this.hatFlew = true; P.hatOff(b, { v: [dx * 0.6 - 0.4, 7, 1.2], spin: 15 }); }
    try { this.game.audio?.play?.('bonk', { volume: 0.4 }); } catch { /* */ }
    if (cam) cam.impact(0.25, [0.6, 0.2]);
  }

  stop() {
    if (this.done) return;
    this.done = true;
    const D = this.D;
    if (D && !D.active) { D.slow = null; D.hitT = 0; D._preHit = null; }
    this.game.timeScale = 1;
    if (this.cam && !D?.active) this.cam.end();
    this.title?.dismiss?.();
    this.word?.dismiss?.();
    clearFloats((it) => it.cine);
  }
}

function r_shake(g, a) { if (g.rig) g.rig.shake = Math.max(g.rig.shake || 0, a); }
