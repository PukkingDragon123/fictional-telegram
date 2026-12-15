// [v34 cine] game.physics: the small, deterministic physics world behind the cutscenes and the
// physical follow-through in play (installed by src/game/ext/physics.js).
//
// Why our own solver and not cannon-es: everything here collides with one thing (the terrain
// height field and the pond), the bodies are a few dozen props and a handful of tumbling actors,
// and the look wants cartoon tuning (17 g gravity, coins that roll on their rims, bears that float).
// A ~600 line impulse solver on a fixed 120 Hz step does that for a fraction of a millisecond;
// cannon-es would add ~150 kB and still need the height field, water and actor glue written here.
//
//   physics.spawn(kind, at, { v, w, q, tint, life })          one prop body (coin crate log chunk pebble fish)
//   physics.burst(kind, at, { n, power, up, spread, dir })   a fountain of them (coins scatter and roll)
//   physics.toss(kind | Object3D, from, to, { t, spin })     a thrown arc that lands on `to`
//   physics.knock(actor, dir, { power, up, spin, style })    ragdoll-lite tumble (returns the Tumble: .landed .done)
//   physics.hatOff(actor, { v })  /  physics.hatBack(actor)  the hat flies (and floats), then homes back on
//   physics.hang(a, b, { kind: 'bunting' | 'lights' | 'laundry' })  a springy hanging line
//   physics.stumble(actor, k) / physics.jiggle(actor, kind, k)       follow-through without a tumble
//   physics.launchFish(f, v) / physics.flopFish(f)            a real pond fish out of the water: arcs, bounces, flops home
//   physics.blast(at, { power, r })                          a shock wave: props jump, lines whip, hats fly
//   physics.stats                                            { ms, msMax, steps, bodies, tumbles, lines }
//
// Steps on real time x game.timeScale (slow motion slows it, a hit-stop freezes it), while a Director
// scene runs even though the game itself is paused.
import * as THREE from 'three';
import { Body, stepBody, collidePair, GRAV } from './body.js';
import { PROP_KINDS, PropPool } from './props.js';
import { Tumble, bearLayer, bearLayerDone } from './tumble.js';
import { Hangers } from './hangers.js';
import { Spring, kickRig } from './spring.js';
import { WATER_Y, FISH_Y } from '../../world/grid.js';
import { SpriteBatch } from '../../core/spriteBatch.js';
import { FISH_TPU } from '../fishSprites.js';
import { OFFICE, HUT } from '../../world/worldgen.js';

const STEP = 1 / 120;
const MAX_STEPS = 12;
const _v = new THREE.Vector3(), _v2 = new THREE.Vector3(), _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _s = new THREE.Vector3(), _e = new THREE.Euler();
const _slope = { x: 0, z: 0 };

// a tiny seeded generator: the same burst plays the same way (frame sequences, replays)
function mulberry(a) { return () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

export class PhysicsWorld {
  constructor(game) {
    this.game = game;
    this.bodies = [];
    this.tumbles = [];
    this.hats = [];
    this.flops = [];
    this.pools = {};
    this.hangers = new Hangers(game.scene);
    this.acc = 0;
    this.time = 0;
    this.timeK = 1; // extra time scale (the Director's hit-stop)
    this.rand = mulberry(20240611);
    this.enabled = true;
    this.gameplay = true; // physical follow-through in play (bears, fish)
    this.stats = { ms: 0, msMax: 0, steps: 0, bodies: 0, tumbles: 0, lines: 0, frames: 0 };
    this._bearPrev = new WeakMap();
    this._after = []; // little timers on the physics clock
    this._pushers = [];
    this.env = {
      gravity: GRAV,
      ground: (x, z) => this.ground(x, z),
      water: (x, z) => this.water(x, z),
      normal: (x, z, out) => this.normal(x, z, out),
      slope: (x, z) => { try { return this.game.world.sim.slopeAt(x, z, _slope); } catch { _slope.x = _slope.z = 0; return _slope; } },
    };
  }

  // ---------------------------------------------------------------- the world it lives in
  ground(x, z) {
    const g = this.game.grid;
    if (!g) return 0;
    const ix = Math.floor(x), iz = Math.floor(z);
    if (!g.inb(ix, iz)) return 0;
    try { return g.surfaceAtVisual ? g.surfaceAtVisual(x, z) : g.surfaceY(ix, iz); } catch { return 0; }
  }
  water(x, z) {
    const g = this.game.grid;
    if (!g || !g.isWater(Math.floor(x), Math.floor(z))) return null;
    let w = 0;
    try { w = this.game.world?.sim?.heightAt?.(x, z) || 0; } catch { /* */ }
    return WATER_Y + w;
  }
  normal(x, z, out) {
    const e = 0.12;
    const hx = this.ground(x + e, z) - this.ground(x - e, z);
    const hz = this.ground(x, z + e) - this.ground(x, z - e);
    // a step between tiles reads as a steep (not vertical) floor here; stepBody treats tall steps as walls
    const cx = Math.max(-0.9, Math.min(0.9, hx / (2 * e))), cz = Math.max(-0.9, Math.min(0.9, hz / (2 * e)));
    return out.set(-cx, 1, -cz).normalize();
  }

  audio(name, o) {
    // a pile of coins should clink, not machine-gun: one of each sound per 45 ms
    const now = performance.now(), L = (this._aT ||= {});
    if (now - (L[name] || 0) < 45) return;
    L[name] = now;
    try { this.game.audio?.play?.(name, o); } catch { /* */ }
  }
  shake(a) { const r = this.game.rig; if (!r) return; const cam = this.game.director?.cam; if (cam?.on) cam.impact(a); else r.shake = Math.max(r.shake || 0, a); }

  // ---------------------------------------------------------------- spawning
  pool(kind) {
    if (this.pools[kind]) return this.pools[kind];
    const def = PROP_KINDS[kind];
    if (!def) return null;
    return (this.pools[kind] = new PropPool(this.game.scene, kind, def));
  }

  add(B) { this.bodies.push(B); return B; }

  spawn(kind, at, o = {}) {
    if (kind === 'fish') return this.spawnFish(at, o);
    const def = PROP_KINDS[kind];
    if (!def) { console.warn('[physics] no prop', kind); return null; }
    this.pool(kind);
    const n = this.bodies.reduce((k, b) => k + (b.kind === kind ? 1 : 0), 0);
    if (n >= def.max) { const old = this.bodies.find((b) => b.kind === kind && !b.dead); if (old) old.dead = true; }
    const B = new Body({ kind, ...def.body, ...(o.body || {}), life: o.life ?? (kind === 'coin' ? 7 : kind === 'chunk' ? 5 : 10) });
    B.p.set(at.x, at.y ?? this.ground(at.x, at.z) + 0.3, at.z);
    if (o.v) B.v.set(o.v.x ?? o.v[0] ?? 0, o.v.y ?? o.v[1] ?? 0, o.v.z ?? o.v[2] ?? 0);
    if (o.q) B.q.copy(o.q); else B.q.setFromEuler(_e.set(this.rand() * 6.28, this.rand() * 6.28, this.rand() * 6.28));
    if (o.w) B.w.set(o.w.x ?? o.w[0] ?? 0, o.w.y ?? o.w[1] ?? 0, o.w.z ?? o.w[2] ?? 0);
    else B.w.set((this.rand() - 0.5) * 16, (this.rand() - 0.5) * 10, (this.rand() - 0.5) * 16);
    if (o.tint != null) B.user.tint = o.tint;
    if (kind === 'coin') B.collide = false; // a pile of coins: they bounce off the ground, not each other
    B.onHit = (b, sp, wall) => this.onPropHit(b, sp, wall);
    B.onWater = (b, sp) => this.onPropWater(b, sp);
    return this.add(B);
  }

  /** a fountain of props from a point */
  burst(kind, at, { n = 10, power = 3, up = 5, spread = 1, dir = null, tint = null, life } = {}) {
    const out = [];
    const ax = at.x ?? at[0], az = at.z ?? at[1];
    const ay = at.y ?? this.ground(ax, az) + 0.4;
    for (let i = 0; i < n; i++) {
      const a = this.rand() * Math.PI * 2, sp = power * (0.35 + 0.65 * this.rand()) * spread;
      let vx = Math.cos(a) * sp, vz = Math.sin(a) * sp;
      if (dir) { vx = vx * 0.45 + dir[0] * power; vz = vz * 0.45 + dir[1] * power; }
      const t = Array.isArray(tint) ? tint[i % tint.length] : tint;
      const B = this.spawn(kind, { x: ax + (this.rand() - 0.5) * 0.15, y: ay + this.rand() * 0.1, z: az + (this.rand() - 0.5) * 0.15 }, { v: [vx, up * (0.7 + 0.5 * this.rand()), vz], tint: t, life });
      if (B) out.push(B);
    }
    if (kind === 'coin') this.audio('coins', { volume: 0.45 });
    return out;
  }

  /** throw something from `from` so it lands on `to` after `t` seconds */
  toss(what, from, to, { t = 0.8, spin = 8, life } = {}) {
    const fx = from.x ?? from[0], fz = from.z ?? from[1], fy = from.y ?? this.ground(fx, fz) + 1;
    const tx = to.x ?? to[0], tz = to.z ?? to[1], ty = to.y ?? this.ground(tx, tz);
    const vx = (tx - fx) / t, vz = (tz - fz) / t, vy = (ty - fy + 0.5 * GRAV * t * t) / t;
    let B;
    if (typeof what === 'string') B = this.spawn(what, { x: fx, y: fy, z: fz }, { v: [vx, vy, vz], life });
    else {
      // any Object3D rides a box body sized to it
      const box = new THREE.Box3().setFromObject(what), sz = box.getSize(_v);
      B = new Body({ kind: 'object', shape: 'box', hx: Math.max(0.04, sz.x / 2), hy: Math.max(0.04, sz.y / 2), hz: Math.max(0.04, sz.z / 2), mass: 1, rest: 0.3, buoy: 1.4, life: life ?? 8, obj: what });
      B.p.set(fx, fy, fz); B.v.set(vx, vy, vz);
      what.getWorldQuaternion(B.q);
      if (what.parent !== this.game.scene) this.game.scene.attach(what);
      B.onHit = (b, sp, wall) => this.onPropHit(b, sp, wall);
      B.onWater = (b, sp) => this.onPropWater(b, sp);
      this.add(B);
    }
    if (B) B.w.set((this.rand() - 0.5) * spin, (this.rand() - 0.5) * spin * 0.5, (this.rand() - 0.5) * spin);
    return B;
  }

  onPropHit(B, sp, wall) {
    if (sp < 1) return;
    const g = this.game;
    if (B.kind === 'coin') this.audio('coin', { volume: Math.min(0.25, 0.05 + sp * 0.03), pitch: 1.2 + this.rand() * 0.5 });
    else if (B.kind === 'crate' || B.kind === 'log' || B.kind === 'object') {
      this.audio(B.kind === 'coin' ? 'coin' : 'box_thump', { volume: Math.min(0.45, 0.1 + sp * 0.06), pitch: 0.8 + this.rand() * 0.3 });
      if (sp > 3) try { g.particles?.dust?.(B.p.x, this.ground(B.p.x, B.p.z) + 0.05, B.p.z, 3); } catch { /* */ }
    } else if (B.kind === 'hat') this.audio('pop', { volume: 0.18, pitch: 1.3 });
    else if (sp > 2.5 && this.rand() < 0.3) this.audio('box_land', { volume: 0.12, pitch: 1.4 });
  }

  onPropWater(B, sp) {
    const g = this.game;
    const big = B.kind === 'crate' || B.kind === 'log' || B.kind === 'hat' || B.kind === 'object';
    try {
      g.particles?.splash?.(B.p.x, B.p.z, big ? 12 : 5, big ? 0.9 : 0.45);
      if (!big) g.particles?.bubbles?.(B.p.x, WATER_Y - 0.1, B.p.z, 2);
    } catch { /* */ }
    if (big || this.rand() < 0.35) this.audio('splash', { volume: big ? 0.4 : 0.15, pitch: big ? 1 : 1.5 + this.rand() * 0.3 });
  }

  // ---------------------------------------------------------------- prop fish (sprites)
  fishBatch() {
    if (this._fishB) return this._fishB;
    const F = this.game.fish;
    if (!F?.tex) return null;
    this._fishB = new SpriteBatch(F.tex, { max: 48, lit: true, castShadow: true, receiveShadow: false, renderOrder: 12, name: 'phys_fish' });
    this.game.scene.add(this._fishB.mesh);
    return this._fishB;
  }
  spawnFish(at, o = {}) {
    const B = new Body({ kind: 'fish', shape: 'sphere', r: 0.07, mass: 0.3, rest: 0.55, fric: 0.4, buoy: 0, angDrag: 0.5, life: o.life ?? 12 });
    B.p.set(at.x, at.y ?? this.ground(at.x, at.z) + 0.2, at.z);
    if (o.v) B.v.set(o.v.x ?? o.v[0] ?? 0, o.v.y ?? o.v[1] ?? 0, o.v.z ?? o.v[2] ?? 0);
    B.user.sp = o.species || this.game.fish?.list?.find((f) => !f.dead)?.sp?.id || 'bluegill';
    B.user.morph = o.morph || 'normal';
    B.user.size = o.size ?? 1;
    B.user.flop = { rot: 0, spin: (this.rand() - 0.5) * 18, hopT: 0.4, flip: this.rand() < 0.5, phase: 0 };
    B.onHit = (b, sp) => this.fishHit(b, sp);
    B.onWater = (b, sp) => this.fishWater(b, sp);
    return this.add(B);
  }
  fishHit(B, sp) {
    const fl = B.user.flop;
    fl.spin = (this.rand() < 0.5 ? -1 : 1) * (8 + this.rand() * 10) * Math.min(1, sp / 3);
    fl.flip = !fl.flip;
    if (sp > 1.5) this.audio('fish_flop', { volume: Math.min(0.3, 0.08 + sp * 0.04), pitch: 1.3 + this.rand() * 0.4 });
    try { if (sp > 2.5) this.game.particles?.kick?.(B.p.x, this.ground(B.p.x, B.p.z) + 0.03, B.p.z, 1); } catch { /* */ }
  }
  fishWater(B, sp) {
    try { this.game.particles?.splash?.(B.p.x, B.p.z, 7, 0.55); } catch { /* */ }
    this.audio('splash', { volume: 0.25, pitch: 1.4 + this.rand() * 0.3 });
    B.user.gone = true; // swims off under the surface
    B.life = Math.min(B.life, B.age + 0.5);
  }
  /** on land and calm: hop toward the nearest water, flipping over */
  fishFlop(B, h) {
    const fl = B.user.flop || (B.user.flop = { rot: 0, spin: 0, hopT: 0.4, flip: false, phase: 0 });
    fl.rot += fl.spin * h;
    fl.spin *= 1 - Math.min(0.5, (B.touching ? 6 : 0.4) * h);
    if (B.touching && !B.inWater) fl.rot += (Math.round(fl.rot / Math.PI) * Math.PI - fl.rot) * Math.min(1, h * 10);
    fl.phase += h * (B.touching ? 30 : 12);
    if (!B.touching || B.inWater || B.user.gone) return;
    fl.hopT -= h;
    if (fl.hopT > 0) return;
    fl.hopT = 0.32 + this.rand() * 0.35;
    // the nearest water within a few tiles
    let best = null, bd = 1e9;
    const g = this.game.grid, cx = Math.floor(B.p.x), cz = Math.floor(B.p.z);
    for (let dz = -4; dz <= 4; dz++) for (let dx = -4; dx <= 4; dx++) {
      if (!g?.isWater(cx + dx, cz + dz)) continue;
      const d = dx * dx + dz * dz;
      if (d < bd) { bd = d; best = [cx + dx + 0.5, cz + dz + 0.5]; }
    }
    let hx = (this.rand() - 0.5) * 0.6, hz = (this.rand() - 0.5) * 0.6;
    if (best) { const ddx = best[0] - B.p.x, ddz = best[1] - B.p.z, l = Math.hypot(ddx, ddz) || 1; hx += (ddx / l) * (0.9 + this.rand() * 0.8); hz += (ddz / l) * (0.9 + this.rand() * 0.8); }
    B.v.set(hx, 2.6 + this.rand() * 1.6, hz);
    B.wake();
    fl.spin = (this.rand() < 0.5 ? -1 : 1) * (10 + this.rand() * 8);
    this.audio('fish_flop', { volume: 0.18, pitch: 1.2 + this.rand() * 0.4 });
  }

  // ---------------------------------------------------------------- real pond fish
  /** throw a real fish out of the water (a cannonball wave): it arcs, lands, flops home */
  launchFish(f, v) {
    if (!f || f.dead || f.held || f.tank || f.flop || f.jump) return null;
    const fl = (f.flop = { body: new Body({ kind: 'pondfish', shape: 'sphere', r: 0.07, mass: 0.3, rest: 0.55, fric: 0.4, buoy: 0, angDrag: 0.5, life: Infinity }), region: f.region, rot: 0, spin: (this.rand() - 0.5) * 20, hopT: 0.35, t: 0, flip: !!f.flip });
    fl.body.p.set(f.x, Math.max(WATER_Y, f.y ?? FISH_Y), f.z);
    fl.body.v.set(v[0], v[1], v[2]);
    fl.body.user.flop = fl;
    fl.body.onHit = (b, sp) => this.fishHit(b, sp);
    fl.body.onWater = (b, sp) => { if (fl.t > 0.15) this.pondFishHome(f, sp); };
    f.region = -2; // out of every bear's reach while it flops
    this.flops.push(f);
    return fl;
  }
  /** a fish that ended a jump on dry land (FishSystem hands it over): flop back to the water */
  flopFish(f) {
    if (!this.enabled || !this.gameplay) return false;
    const fl = this.launchFish(f, [(this.rand() - 0.5) * 0.6, 1.2, (this.rand() - 0.5) * 0.6]);
    if (fl) { fl.body.p.y = this.ground(f.x, f.z) + 0.12; fl.landed = true; }
    return !!fl;
  }
  pondFishHome(f, sp = 1) {
    const fl = f.flop;
    if (!fl) return;
    f.flop = null;
    const g = this.game;
    const B = fl.body;
    f.x = B.p.x; f.z = B.p.z; f.y = FISH_Y;
    let reg = -1;
    try { reg = g.grid.regionAt(f.x, f.z); } catch { /* */ }
    if (reg == null || reg < 0) {
      const p = g.fish?.nearestWater?.(f.x, f.z);
      if (p) { f.x = p.x; f.z = p.z; try { reg = g.grid.regionAt(p.x, p.z); } catch { /* */ } }
    }
    f.region = reg != null && reg >= 0 ? reg : fl.region;
    f.state = 'flee'; f.fleeT = 0.8;
    try { g.particles?.splash?.(f.x, f.z, sp > 2 ? 9 : 6, 0.6); g.world?.sim?.disturb?.(f.x, f.z, 0.3, 0.25); } catch { /* */ }
    this.audio('splash', { volume: 0.3, pitch: 1.35 + this.rand() * 0.2 });
  }
  stepPondFish(f, h) {
    const fl = f.flop;
    if (!fl || f.dead) { const i = this.flops.indexOf(f); if (i >= 0) this.flops.splice(i, 1); if (f.flop) f.flop = null; return; }
    fl.t += h;
    stepBody(fl.body, h, this.env);
    this.fishFlop(fl.body, h);
    const B = fl.body;
    fl.rot = B.user.flop.rot;
    f.x = B.p.x; f.z = B.p.z; f.y = B.p.y;
    f.phase = (f.phase || 0) + h * (B.touching ? 26 : 10);
    if (Math.abs(B.v.x) + Math.abs(B.v.z) > 0.2) f.heading = Math.atan2(B.v.z, B.v.x);
    if (fl.t > 9) this.pondFishHome(f);
  }

  // ---------------------------------------------------------------- actors
  knock(actor, dir, o = {}) {
    if (!actor) return null;
    const prev = this.tumbles.find((t) => t.actor === actor && !t.finished);
    if (prev) { prev.body.v.x += (dir?.[0] || 0) * (o.power ?? 3); prev.body.v.z += (dir?.[1] || 0) * (o.power ?? 3); prev.body.v.y += o.up ?? 3; prev.body.wake(); return prev; }
    const T = new Tumble(this, actor, { ...o, dir });
    this.tumbles.push(T);
    return T;
  }
  /** run fn after `sec` seconds of physics time (slow motion stretches it, a hit-stop holds it) */
  after(sec, fn) { this._after.push({ t: sec, fn, done: false }); }
  tumbling(actor) { return this.tumbles.some((t) => t.actor === actor && !t.finished); }

  /** a stumble: the whole rig pitches over on a spring and rights itself (no fall) */
  stumble(actor, k = 1, dir = null) {
    const rig = actor?.rig;
    if (!rig) return;
    const L = (actor.__lean ||= { p: new Spring(2.4, 0.32), r: new Spring(2.4, 0.32), t: 0 });
    const a = dir ? Math.atan2(dir[1], dir[0]) - (actor.heading || 0) : (this.rand() - 0.5) * 2;
    L.p.kick(-Math.cos(a) * 5 * k);
    L.r.kick(Math.sin(a) * 4 * k);
    L.t = 2.5;
    if (!this._leaners) this._leaners = new Set();
    this._leaners.add(actor);
    kickRig(rig, 'jolt', 0.8 * k);
  }
  jiggle(actor, kind = 'hit', k = 1) { kickRig(actor?.rig || actor, kind, k); }

  // ---------------------------------------------------------------- hats
  hatGeo(rig) {
    const G = rig.G;
    if (G && G.__hatGeo !== undefined) return G.__hatGeo;
    let out = null;
    try {
      const src = rig.body.geometry, si = src.attributes.skinIndex, idx = src.index;
      const HAT = rig.bones.findIndex((b) => b.name === 'hat'), PROP = rig.bones.findIndex((b) => b.name === 'prop');
      const keep = (v) => { const b = si.getX(v); return b === HAT || b === PROP; };
      const tri = [];
      for (let i = 0; i < idx.count; i += 3) { const a = idx.getX(i); if (keep(a) && keep(idx.getX(i + 1)) && keep(idx.getX(i + 2))) tri.push(a, idx.getX(i + 1), idx.getX(i + 2)); }
      if (tri.length >= 36) {
        const map = new Map(), pos = [], nor = [], col = [], tint = [], ix = [];
        const P = src.attributes.position, N = src.attributes.normal, C = src.attributes.color, T = src.attributes.tint;
        for (const v of tri) {
          let j = map.get(v);
          if (j == null) {
            j = map.size; map.set(v, j);
            pos.push(P.getX(v), P.getY(v), P.getZ(v)); nor.push(N.getX(v), N.getY(v), N.getZ(v));
            col.push(C.getX(v), C.getY(v), C.getZ(v)); tint.push(T ? T.getX(v) : 0);
          }
          ix.push(j);
        }
        const g = new THREE.BufferGeometry();
        g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
        g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
        g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
        g.setAttribute('tint', new THREE.Float32BufferAttribute(tint, 1));
        g.setIndex(ix);
        g.computeBoundingBox();
        const c = g.boundingBox.getCenter(new THREE.Vector3());
        g.translate(-c.x, -c.y, -c.z);
        g.computeBoundingBox(); g.computeBoundingSphere();
        out = { geo: g, center: c, bone: HAT };
      }
    } catch (e) { console.warn('[physics] hat', e); }
    if (G) G.__hatGeo = out;
    return out;
  }

  /** knock the actor's hat off: it flies, lands (or floats on the pond) and waits for hatBack */
  hatOff(actor, { v = null, spin = 9 } = {}) {
    const g = this.game;
    const isFox = actor === g.fox || actor?.kind === 'fox';
    if (this.hats.some((h) => h.actor === actor && !h.done)) return null;
    const rig = isFox ? g.fox.rig : actor?.rig;
    if (!rig) return null;
    let mesh, hx, hy, hz;
    rig.root.updateMatrixWorld(true);
    if (isFox) {
      if (!rig.hatMesh || !rig.hat.visible) return null;
      mesh = new THREE.Mesh(rig.hatMesh.geometry, rig.hatMesh.material);
      rig.hatMesh.geometry.computeBoundingBox?.();
      const bb = rig.hatMesh.geometry.boundingBox;
      rig.hatMesh.matrixWorld.decompose(_v, _q, _s);
      const c = bb.getCenter(new THREE.Vector3());
      mesh.geometry = rig.hatMesh.geometry;
      // the hat mesh's pivot is its seat: offset it so the body centre is the hat's middle
      const holder = new THREE.Group();
      mesh.position.copy(c).multiplyScalar(-1);
      holder.add(mesh);
      holder.scale.copy(_s);
      const sz = bb.getSize(new THREE.Vector3()).multiply(_s);
      hx = sz.x / 2; hy = sz.y / 2; hz = sz.z / 2;
      _v2.copy(c).applyMatrix4(rig.hatMesh.matrixWorld);
      rig.hat.visible = false;
      mesh = holder;
      mesh.position.copy(_v2); mesh.quaternion.copy(_q);
    } else {
      const H = this.hatGeo(rig);
      if (!H) return null;
      const bone = rig.bones[H.bone];
      bone.updateMatrixWorld(true);
      _m.multiplyMatrices(bone.matrixWorld, rig.skeleton.boneInverses[H.bone]).multiply(rig.body.bindMatrix);
      _m.decompose(_v, _q, _s);
      const m = new THREE.Mesh(H.geo, rig.body.material);
      m.castShadow = true;
      m.scale.copy(_s);
      _v2.copy(H.center).applyMatrix4(_m);
      m.position.copy(_v2); m.quaternion.copy(_q);
      const sz = H.geo.boundingBox.getSize(new THREE.Vector3()).multiply(_s);
      hx = sz.x / 2; hy = sz.y / 2; hz = sz.z / 2;
      mesh = m;
      bearLayer(rig).hatOff = true;
    }
    g.scene.add(mesh);
    const B = new Body({ kind: 'hat', shape: 'box', hx: Math.max(0.05, hx), hy: Math.max(0.04, hy), hz: Math.max(0.05, hz), mass: 0.5, rest: 0.4, fric: 0.6, buoy: 2.2, angDrag: 0.4, drag: 0.15, life: Infinity, obj: mesh });
    B.p.copy(mesh.position); B.q.copy(mesh.quaternion);
    const head = isFox ? g.fox.heading : actor.heading || 0;
    if (v) B.v.set(v[0], v[1], v[2]); else B.v.set(-Math.cos(head) * 1.2 + (this.rand() - 0.5), 4.5 + this.rand(), -Math.sin(head) * 1.2 + (this.rand() - 0.5));
    B.w.set((this.rand() - 0.5) * spin, (this.rand() - 0.5) * spin, (this.rand() - 0.5) * spin);
    B.onHit = (b, sp, wall) => this.onPropHit(b, sp, wall);
    B.onWater = (b, sp) => this.onPropWater(b, sp);
    this.add(B);
    const hat = { actor, rig, isFox, body: B, mesh, done: false, home: null, auto: actor?.typeId && !actor?.dir ? 10 : 0 };
    this.hats.push(hat);
    kickRig(rig, 'hit', 0.6);
    this.audio('pop', { volume: 0.35, pitch: 1.4 });
    return hat;
  }

  /** the hat flies back onto its owner's head (an arc that homes on the seat) */
  hatBack(actor, { t = 0.55 } = {}) {
    const hat = this.hats.find((h) => h.actor === actor && !h.done && !h.home);
    if (!hat) return Promise.resolve(false);
    hat.body.kinematic = true;
    hat.body.v.set(0, 0, 0); hat.body.w.set(0, 0, 0);
    hat.home = { t: 0, dur: t, p0: hat.body.p.clone(), q0: hat.body.q.clone() };
    return new Promise((r) => { hat.res = r; });
  }
  _hatSeat(hat, outP, outQ) {
    const rig = hat.rig;
    rig.root.updateMatrixWorld(true);
    if (hat.isFox) {
      rig.hatSeat.updateMatrixWorld(true);
      const bb = rig.hatMesh.geometry.boundingBox;
      const c = bb ? bb.getCenter(_v2) : _v2.set(0, 0, 0);
      rig.hatSeat.matrixWorld.decompose(outP, outQ, _s);
      outP.copy(c).applyMatrix4(rig.hatSeat.matrixWorld);
    } else {
      const H = this.hatGeo(rig);
      const bone = rig.bones[H.bone];
      _m.multiplyMatrices(bone.matrixWorld, rig.skeleton.boneInverses[H.bone]).multiply(rig.body.bindMatrix);
      // the bone is shrunk to hide the hat while it's off: rebuild its matrix at full size from the head
      const head = rig.bones[H.bone].parent;
      if (head) { head.updateMatrixWorld(true); const hb = rig.bones.indexOf(head); _m.multiplyMatrices(head.matrixWorld, rig.skeleton.boneInverses[hb]).multiply(rig.body.bindMatrix); }
      _m.decompose(outP, outQ, _s);
      outP.copy(H.center).applyMatrix4(_m);
    }
  }
  _hatLanded(hat) {
    hat.done = true;
    hat.mesh.removeFromParent();
    hat.body.dead = true;
    if (hat.isFox) { hat.rig.hat.visible = true; if (hat.rig._hatSq) hat.rig._hatSq.v -= 4.5; }
    else { const L = hat.rig.__phys; if (L) L.hatOff = false; bearLayerDone(hat.rig); kickRig(hat.rig, 'jolt', 0.7); }
    this.audio('pop', { volume: 0.3, pitch: 1.1 });
    hat.res?.(true);
  }
  _stepHat(hat, h) {
    if (hat.done) return;
    hat.t = (hat.t || 0) + h;
    const a = hat.actor;
    if (!hat.home && (a?.removed || (a && a.visible === false && !hat.isFox && a.typeId))) { this._hatLanded(hat); return; }
    // a gameplay bear that never climbs out still gets its hat back
    if (!hat.home && hat.auto && hat.t > hat.auto) this.hatBack(a);
    if (!hat.home) return;
    const H = hat.home, B = hat.body;
    H.t += h;
    const u = Math.min(1, H.t / H.dur);
    this._hatSeat(hat, _v, _q);
    const e = u * u * (3 - 2 * u);
    B.p.lerpVectors(H.p0, _v, e);
    B.p.y += Math.sin(u * Math.PI) * 0.8;
    B.q.copy(H.q0).slerp(_q, e);
    if (u >= 1) this._hatLanded(hat);
  }

  // ---------------------------------------------------------------- hanging lines
  hang(a, b, o = {}) {
    const ay = a.y ?? this.ground(a.x, a.z) + (o.height ?? 1.9), by = b.y ?? this.ground(b.x, b.z) + (o.height ?? 1.9);
    return this.hangers.add({ x: a.x, y: ay, z: a.z }, { x: b.x, y: by, z: b.z }, o);
  }

  // ---------------------------------------------------------------- the frame
  frame(realDt) {
    if (!this.enabled) return;
    const t0 = performance.now();
    const g = this.game;
    const st = g.state;
    const scene = !!g.director?.active; // a Director scene: the stage is scripted, play's follow-through waits
    const running = !st?.paused || scene || g.cine?.active;
    const k = (g.timeScale ?? 1) * this.timeK;
    const dt = running ? Math.min(0.1, Math.max(0, realDt || 0)) * k : 0;
    this.collectPushers();
    this._decorCheck(realDt || 0);
    if (this.gameplay && !scene) { try { this.watchBears(realDt); } catch (e) { if (!this._warned) { this._warned = 1; console.warn('[physics] bears', e); } } }
    if (this._after.length) {
      for (const A of this._after) { A.t -= dt; if (A.t <= 0) { A.done = true; try { A.fn(); } catch (e) { console.warn('[physics] after', e); } } }
      this._after = this._after.filter((A) => !A.done);
    }
    this.acc += dt;
    let steps = 0;
    while (this.acc >= STEP && steps < MAX_STEPS) { this.acc -= STEP; this.step(STEP); steps++; }
    if (steps >= MAX_STEPS) this.acc = 0;
    this.sync();
    const ms = performance.now() - t0;
    const S = this.stats;
    S.frames++;
    S.ms = S.ms * 0.9 + ms * 0.1;
    S.msMax = Math.max(S.msMax * 0.995, ms);
    S.steps = steps; S.bodies = this.bodies.length; S.tumbles = this.tumbles.length; S.lines = this.hangers.lines.length;
  }

  step(h) {
    this.time += h;
    const env = this.env;
    const B = this.bodies;
    for (let i = 0; i < B.length; i++) {
      const b = B[i];
      if (b.dead) continue;
      if (b.kind === 'fish') this.fishFlop(b, h);
      stepBody(b, h, env);
      if (b.life !== Infinity && b.age > b.life) { b.fade += h / 0.5; if (b.fade >= 1) b.dead = true; }
      // tumbling into the pond floor, way out of the world: gone
      if (b.p.y < -6) b.dead = true;
    }
    // body vs body (spatial hash on 0.6 cells)
    if (B.length > 1) this.pairs();
    // pushers shove the props
    if (this._pushers.length) this.shoveProps(h);
    for (const T of this.tumbles) { if (T.finished) continue; if (!T.body.kinematic) stepBody(T.body, h, env); T.tick(h); }
    for (const hat of this.hats) this._stepHat(hat, h);
    for (let i = this.flops.length - 1; i >= 0; i--) this.stepPondFish(this.flops[i], h);
    if (this.hangers.lines.length) this.hangers.step(h, { wind: g_wind(this.game), windDir: this.windDir(), pushers: this._pushers });
    // leaning stumblers
    if (this._leaners) for (const a of this._leaners) { const L = a.__lean; L.p.step(h, 0); L.r.step(h, 0); L.t -= h; if (L.t <= 0) this._leaners.delete(a); }
  }

  pairs() {
    const B = this.bodies;
    const cell = this._cell || (this._cell = new Map());
    cell.clear();
    for (let i = 0; i < B.length; i++) {
      const b = B[i];
      if (b.dead || !b.collide || b.kinematic) continue;
      const k = (Math.floor(b.p.x / 0.6) * 73856093) ^ (Math.floor(b.p.z / 0.6) * 19349663);
      let a = cell.get(k);
      if (!a) cell.set(k, (a = []));
      a.push(b);
    }
    for (const [, a] of cell) {
      if (a.length < 2) continue;
      for (let i = 0; i < a.length; i++) for (let j = i + 1; j < a.length; j++) {
        const x = a[i], y = a[j];
        if (x.sleeping && y.sleeping) continue;
        const sp = collidePair(x, y);
        if (sp > 1.2 && (x.kind === 'crate' || y.kind === 'crate' || x.kind === 'log')) this.audio('box_thump', { volume: 0.15, pitch: 1.1 });
      }
    }
  }

  shoveProps(h) {
    for (const b of this.bodies) {
      if (b.dead || b.kinematic || b.kind === 'actor') continue;
      for (const u of this._pushers) {
        const dx = b.p.x - u.x, dz = b.p.z - u.z, d2 = dx * dx + dz * dz, R = u.r * 0.8 + b.bound;
        if (d2 > R * R || b.p.y > u.y + u.h || d2 < 1e-8) continue;
        const d = Math.sqrt(d2), k = (R - d) / d;
        b.p.x += dx * k; b.p.z += dz * k;
        // a kick from a walking foot
        const s = Math.hypot(u.vx || 0, u.vz || 0);
        if (s > 0.3) { b.v.x += (dx / d) * s * 0.9 + (u.vx || 0) * 0.4; b.v.z += (dz / d) * s * 0.9 + (u.vz || 0) * 0.4; b.v.y += s * 0.6; b.w.x += (this.rand() - 0.5) * 8; b.w.z += (this.rand() - 0.5) * 8; }
        b.wake();
      }
    }
    void h;
  }

  windDir() { const a = (this.game.windAngle ?? 0.7); return { x: Math.cos(a), z: Math.sin(a) }; }

  collectPushers() {
    const P = this._pushers;
    P.length = 0;
    const g = this.game;
    const add = (x, y, z, r, hh, vx, vz) => { if (P.length < 24) P.push({ x, y, z, r, h: hh, vx, vz }); };
    const f = g.fox;
    if (f && !this.tumbling(f)) { const vx = (f.x - (f._phx ?? f.x)) * 60, vz = (f.z - (f._phz ?? f.z)) * 60; f._phx = f.x; f._phz = f.z; add(f.x, f.y || 0, f.z, 0.32, 1.2, vx, vz); }
    for (const b of g.bears?.list || []) {
      if (!b.visible || P.length >= 20) continue;
      const s = b.def?.scale || 1;
      add(b.x, b.y || 0, b.z, 0.45 * s, 2.1 * s, b.moving ? Math.cos(b.heading) * (b._spd || 1) : 0, b.moving ? Math.sin(b.heading) * (b._spd || 1) : 0);
    }
    for (const a of g.director?.actors || []) {
      if (a.removed || a.kind !== 'bear' || a.tumble) continue;
      const s = (a.def?.scale || 1) * (a.scaleK || 1);
      add(a.x, a.y || 0, a.z, 0.45 * s, 2.1 * s, a.walk ? Math.cos(a.heading) * (a.spd || 1) : 0, a.walk ? Math.sin(a.heading) * (a.spd || 1) : 0);
    }
  }

  // ---------------------------------------------------------------- gameplay follow-through
  watchBears(dt) {
    const g = this.game;
    const list = g.bears?.list;
    if (!list?.length || !(dt > 0)) return;
    for (const b of list) {
      if (!b.visible || !b.rig) continue;
      let s = this._bearPrev.get(b);
      if (!s) { s = { jump: null, into: false, h: b.heading, cd: 0, hatT: 0, inWater: !!b.inWater }; this._bearPrev.set(b, s); }
      s.cd = Math.max(0, s.cd - dt);
      // landing from a jump
      if (s.jump && !b.jump) {
        if (s.into) this.onCannonball(b);
        else { kickRig(b.rig, 'land', 0.7); if (this.rand() < 0.22) this.stumble(b, 0.7); }
      }
      s.jump = b.jump || null; s.into = !!b.jump?.into;
      // whipping round while running: the tie, tail and ears swing out
      const dh = Math.atan2(Math.sin(b.heading - s.h), Math.cos(b.heading - s.h));
      s.h = b.heading;
      const rate = Math.abs(dh) / dt;
      if (rate > 5 && b.moving && s.cd <= 0) { s.cd = 0.5; kickRig(b.rig, 'turn', Math.min(1.4, rate / 8)); }
      // the hat comes back when the bear climbs out
      if (s.inWater && !b.inWater) { const hat = this.hats.find((h) => h.actor === b && !h.done && !h.home); if (hat) this.hatBack(b); }
      s.inWater = !!b.inWater;
      // a boss slam / stomp bowls over whoever stands close
      const ev = b.rig.events;
      if (ev?.length && (b.def?.boss || b.bossFight) && ev.includes('stomp') && b.rig.cur === 'boss_intro') this.bossIntroBlast(b);
      else if (ev?.length && (b.def?.boss || b.bossFight) && (ev.includes('slam') || ev.includes('stomp'))) this.bossShock(b);
    }
    // bears that bump into each other stumble
    for (let i = 0; i < list.length; i++) {
      const a = list[i];
      if (!a.visible || !a.moving || a.jump || a.script) continue;
      for (let j = i + 1; j < list.length; j++) {
        const b = list[j];
        if (!b.visible || b.jump || b.script) continue;
        const dx = b.x - a.x, dz = b.z - a.z, R = 0.5 * ((a.def?.scale || 1) + (b.def?.scale || 1));
        if (dx * dx + dz * dz > R * R) continue;
        const sa = this._bearPrev.get(a), sb = this._bearPrev.get(b);
        if (!sa || !sb || sa.cd > 0 || sb.cd > 0) continue;
        sa.cd = sb.cd = 1.5;
        this.stumble(a, 0.6, [-dx, -dz]); this.stumble(b, 0.6, [dx, dz]);
      }
    }
  }

  onCannonball(b) {
    const g = this.game;
    // the hat pops off now and then, and floats until its owner climbs out
    if (b.rig && this.rand() < 0.3 && this.hatGeo(b.rig)) this.hatOff(b, { v: [(this.rand() - 0.5) * 2, 5.5, (this.rand() - 0.5) * 2] });
    // the wave throws a fish or two clean out of the water
    let n = this.rand() < 0.55 ? 1 : this.rand() < 0.4 ? 2 : 0;
    for (const f of g.fish?.list || []) {
      if (n <= 0) break;
      if (f.dead || f.held || f.tank || f.jump || f.flop) continue;
      const dx = f.x - b.x, dz = f.z - b.z, d = Math.hypot(dx, dz);
      if (d > 2.2 || d < 0.05) continue;
      const k = 1.2 + this.rand() * 1.2;
      this.launchFish(f, [(dx / d) * k, 4 + this.rand() * 2, (dz / d) * k]);
      n--;
    }
  }

  bossShock(boss) {
    const g = this.game;
    const s = this._bearPrev.get(boss);
    if (s && s.shockT > g.time - 0.8) return;
    if (s) s.shockT = g.time;
    let n = 0;
    for (const b of g.bears.list) {
      if (b === boss || !b.visible || b.def?.boss || b.bossFight || b.script || b.jump || b.inWater || n >= 3) continue;
      const dx = b.x - boss.x, dz = b.z - boss.z, d = Math.hypot(dx, dz);
      if (d > 3.2 || d < 0.1) continue;
      const k = 1 - d / 3.2;
      if (k > 0.45) { this.knock(b, [dx / d, dz / d], { power: 2 + 3 * k, up: 3 + 3 * k, spin: 5 + 4 * k, style: 'flail', lie: 0.4 }); n++; }
      else this.stumble(b, 0.8, [dx, dz]);
    }
    // loose props jump
    for (const p of this.bodies) {
      const dx = p.p.x - boss.x, dz = p.p.z - boss.z, d = Math.hypot(dx, dz);
      if (d < 3.5 && !p.kinematic) { p.v.y += 3 * (1 - d / 3.5); p.wake(); }
    }
  }

  /** a shock wave from `at`: loose props jump away, hanging lines whip, hats on nearby heads fly */
  blast(at, { power = 4, r = 4, hats = 0, actors = false } = {}) {
    const ax = at.x ?? at[0], az = at.z ?? at[1], ay = at.y ?? this.ground(ax, az);
    for (const p of this.bodies) {
      if (p.kinematic) continue;
      const dx = p.p.x - ax, dz = p.p.z - az, d = Math.hypot(dx, dz);
      if (d > r) continue;
      const k = (1 - d / r) * power;
      p.v.x += (dx / (d || 1)) * k * 0.6; p.v.z += (dz / (d || 1)) * k * 0.6; p.v.y += k;
      p.w.x += (this.rand() - 0.5) * k * 4; p.w.z += (this.rand() - 0.5) * k * 4;
      p.wake();
    }
    for (const L of this.hangers.lines) L.blast?.(ax, ay, az, power, r * 1.6);
    let n = hats;
    const bears = (this.game.bears?.list || []).filter((b) => b.visible && b.rig && !b.def?.boss && !b.bossFight && !b.script);
    bears.sort((a, b) => Math.hypot(a.x - ax, a.z - az) - Math.hypot(b.x - ax, b.z - az));
    for (const b of bears) {
      const dx = b.x - ax, dz = b.z - az, d = Math.hypot(dx, dz) || 1;
      if (d > r * 2) break;
      if (n > 0 && this.hatGeo(b.rig) && !this.hats.some((h) => h.actor === b && !h.done)) { this.hatOff(b, { v: [(dx / d) * power * 0.5, 4 + power * 0.4, (dz / d) * power * 0.5], spin: 12 }); n--; }
      if (!actors) continue;
      const k = 1 - d / (r * 2);
      if (d < r * 0.8 && !b.jump && !b.inWater) this.knock(b, [dx / d, dz / d], { power: 1.5 + 3 * k, up: 2.5 + 3 * k, spin: 5 + 4 * k, style: 'flail', lie: 0.35 });
      else this.stumble(b, 0.5 + 0.6 * k, [dx, dz]);
    }
  }

  /** the boss's intro stomp: a hit-stop, the ground jumps, the crowd is bowled over and loses its hats */
  bossIntroBlast(boss) {
    const g = this.game;
    try { g.director?.hitstop?.(0.11); } catch { /* */ }
    this.shake(0.9);
    try { g.particles?.impact?.(boss.x, (boss.y || 0) + 0.05, boss.z, 1.4); } catch { /* */ }
    try { g.particles?.dust?.(boss.x, (boss.y || 0) + 0.05, boss.z, 22); } catch { /* */ }
    this.audio('boss_stomp', { volume: 0.7, pitch: 0.6 });
    this.blast(boss, { power: 6, r: 4.2, hats: 3, actors: true });
  }

  // ---------------------------------------------------------------- drawing
  sync() {
    for (const k in this.pools) this.pools[k].begin();
    const fb = this._fishB;
    if (fb) fb.clear();
    const B = this.bodies;
    let w = 0;
    for (let i = 0; i < B.length; i++) {
      const b = B[i];
      if (b.dead) { if (b.obj && b.kind !== 'hat') b.obj.removeFromParent(); continue; }
      B[w++] = b;
      if (b.obj) {
        b.obj.position.copy(b.p);
        b.obj.quaternion.copy(b.q);
        if (b.fade > 0) { const s0 = (b.user.s0 ||= b.obj.scale.clone()); b.obj.scale.copy(s0).multiplyScalar(Math.max(0.01, 1 - b.fade)); }
      } else if (b.kind === 'fish') this.drawFish(b);
      else this.pools[b.kind]?.push(b);
    }
    B.length = w;
    for (const k in this.pools) this.pools[k].end();
    // pond fish on land draw themselves through FishSystem (f.flop.rot)
    if (fb) fb.commit();
    // tumbling actors ride their bodies
    for (let i = this.tumbles.length - 1; i >= 0; i--) { const T = this.tumbles[i]; if (T.finished) { this.tumbles.splice(i, 1); continue; } T.apply(); }
    for (let i = this.hats.length - 1; i >= 0; i--) if (this.hats[i].done) this.hats.splice(i, 1);
    // stumbles: lean the whole rig on its spring
    if (this._leaners) for (const a of this._leaners) {
      const L = a.__lean, root = a.rig?.root;
      if (!root || this.tumbling(a)) continue;
      _q.setFromEuler(_e.set(L.p.x * 0.35, 0, L.r.x * 0.3, 'XYZ'));
      root.quaternion.multiply(_q);
    }
    this.hangers.draw();
  }

  drawFish(b) {
    const fb = this.fishBatch();
    const F = this.game.fish;
    if (!fb || !F?.atlas) return;
    const u = b.user, fl = u.flop || {};
    const fr = F.atlas.frame(u.sp, u.morph, Math.floor((fl.phase || 0) / (Math.PI / 2)) % 4, false);
    if (!fr) return;
    const fade = b.fade > 0 ? 1 - b.fade : 1;
    const o = this._fo || (this._fo = {});
    o.texels = FISH_TPU; o.scale = u.size * fade; o.mode = 0; o.ax = 0.5; o.ay = 0.5;
    o.flip = !!fl.flip; o.rot = fl.rot || 0; o.sway = 0; o.phase = 0; o.bend = 0.6; o.alpha = 1; o.emissive = 0;
    o.tint = b.inWater ? [0.8, 0.9, 1] : null;
    fb.push(fr, b.p.x, b.p.y, b.p.z, o);
  }

  // ---------------------------------------------------------------- the world's own swinging things
  /** bunting over the office doors (the bears burst out under it) and Reynard's washing line */
  decorate() {
    for (const L of this._decor || []) this.hangers.remove(L);
    this._decor = [];
    const add = (ax, az, bx, bz, o) => {
      const L = this.hang({ x: ax, y: this.ground(ax, az) + 1.9, z: az }, { x: bx, y: this.ground(bx, bz) + 1.9, z: bz }, o);
      L.deco = [[Math.floor(ax), Math.floor(az)], [Math.floor(bx), Math.floor(bz)]];
      this._decor.push(L);
      return L;
    };
    try {
      add(OFFICE.x - 2.4, OFFICE.z + 3.6, OFFICE.x + 2.4, OFFICE.z + 3.6, { kind: 'bunting', seed: 3, slack: 0.07 });
      add(HUT.x + 3.7, HUT.z + 0.5, HUT.x + 5.9, HUT.z + 1.4, { kind: 'laundry', seed: 5, slack: 0.09 });
    } catch (e) { console.warn('[physics] decorate', e); }
    this._decoT = 0;
    // build the prop meshes now, not mid-burst (each is a voxel model: a few ms the first time)
    for (const k of ['coin', 'crate', 'log', 'pebble', 'chunk']) try { this.pool(k); } catch { /* */ }
  }
  /** a line whose post tile got built on steps aside (it is only decoration) */
  _decorCheck(dt) {
    if (!this._decor?.length || (this._decoT -= dt) > 0) return;
    this._decoT = 0.5;
    const G = this.game.grid;
    for (const L of this._decor) L.hidden = !!L.deco?.some(([x, z]) => G?.structAt?.(x, z));
  }

  // ---------------------------------------------------------------- house keeping
  clear() {
    for (const b of this.bodies) { b.dead = true; if (b.obj) b.obj.removeFromParent(); }
    for (const hat of this.hats) if (!hat.done) this._hatLanded(hat);
    for (const T of this.tumbles) if (!T.finished) T.finish();
    for (const f of this.flops.slice()) this.pondFishHome(f);
    this.sync();
  }
}

function g_wind(game) { const w = game.wind; return typeof w === 'number' ? w : 1; }

export { STEP };
