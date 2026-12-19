// [v36 lake] Looking under Loon Lake. Swimming is gone (data/dive.js DIVE_SWIM); instead you tap
// the lake and the camera dips through the surface: ripple rings spread from the tap, lake water
// floods the screen in dithered steps, and underneath it the dive diorama (entities/diveScene.js)
// is swapped in, cut out of the lake as a block (entities/lakeCutaway.js) and seen through the
// game's own isometric camera. The surface above it thins out to ripple lines, so you look down
// through clear water at the sand, the rocks, the swaying kelp, the barge in the Deep Hole, the
// fish schools, the crayfish, the turtle, Old Whiskers (on his quest) and any old farms.
//
// Controls are the world's: drag to pan, wheel / pinch / Z X + - to zoom, Q E to turn,
// WASD / arrows to pan. Hover a fish for its name, tap it for its page in the field guide.
// Tap the water: a puff of bubbles and the fish scatter. The BACK UP rope (top left) or Esc
// comes back up the same way. The world is paused while you look.
//
//   view.enter({ x, z, instant })   view.exit()   view.active   view.state ('dip' | 'sink' | 'view' | 'rise' | 'surface')
import * as THREE from 'three';
import { CameraRig } from '../../core/cameraRig.js';
import { buildDiveScene, SURF, X0, X1, Z0, Z1, UW, uwMat } from '../../entities/diveScene.js';
import { buildLakeCutaway } from '../../entities/lakeCutaway.js';
import { diveGeo, farmModel } from '../../entities/diveModels.js';
import { VS } from '../../entities/critterKit.js';
import { DiveLife } from './life.js';
import { FARMS, LAKE } from '../../data/dive.js';
import { SPECIES_BY_ID } from '../../data/species.js';
import { WATER_Y } from '../../world/grid.js';
import { LakeViewUI, DipOverlay } from '../../ui/dive/lakeViewUI.js';
import { openEncyclopedia } from '../../ui/Encyclopedia.js';

const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
const lerp = (a, b, t) => a + (b - a) * t;
const ease = (t) => t * t * (3 - 2 * t);
const _v = new THREE.Vector3();
const FOG = 0x174652;
const AIM_Y = 0.7; // the camera looks at this height (the sand is around 0..1)
const DIST = 40;
const T_DIP = 0.75, T_SINK = 1.15, T_RISE = 0.7, T_SURF = 0.6;

export class LakeView {
  constructor(sys) {
    this.sys = sys;
    this.game = sys.game;
    this.active = false;
    this.state = 'off';
    this.t = 0;
    this.keys = new Set();
    this.ptrs = new Map();
    this.poke = { x: 0, y: -99, z: 0, t: 0 };
    this._onKey = (e) => this.onKey(e, true);
    this._onKeyUp = (e) => this.onKey(e, false);
    this._onDown = (e) => this.onDown(e);
    this._onMove = (e) => this.onMove(e);
    this._onUp = (e) => this.onUp(e);
    this._onWheel = (e) => this.onWheel(e);
  }

  get S() { return this.sys.S; }

  blocked() {
    const g = this.game;
    if (this.active) return 'busy';
    if (g.dive?.mode?.active || g.lab?.active || g.homes?.active || g.homePC?.roomActive || g.classroom?.active || g.bedtime?.active || g.cutscene?.active || g.cine?.active || g.tutorial?.active || g.titleMode) return 'busy';
    if (g.director?.active || g.zones?.busy || g.npcScenes?.busy || g.overrideScene) return 'busy';
    const be = g.bearEvents;
    if (be?.boss?.active || be?.moon?.siege) return 'danger';
    const ph = g.state.phase;
    if (ph !== 'day' && ph !== 'morning') return 'closed';
    return null;
  }

  // ------------------------------------------------------------------ flow
  enter({ x = LAKE.buoy.x, z = LAKE.buoy.z, instant = false } = {}) {
    const g = this.game;
    const why = this.blocked();
    if (why) {
      if (why === 'closed') g.notify?.('Too dark to see the bottom now. Come back in the morning!', 'no');
      else if (why === 'danger') g.notify?.('Not now. Bears!', 'no');
      return false;
    }
    this.active = true;
    this.t = 0;
    this.at = { x, z };
    this.wasPaused = g.state.paused;
    g.state.paused = true;
    g.inputLocked = true;
    g.ui?.closePanel?.();
    g.villagers?.card?.close?.();
    g.setTool?.({ kind: 'feed' });
    try { g.ui?.bubbles?.clear?.((b) => b.key === 'notify'); } catch { /* ignore */ }
    this.saved = { x: g.rig.goal.x, z: g.rig.goal.z, wupp: g.rig.wuppGoal, free: g.rig.freeBounds };
    document.body.classList.add('lab-trans', 'dive-mode');
    window.addEventListener('keydown', this._onKey, true);
    window.addEventListener('keyup', this._onKeyUp, true);
    this.dip = new DipOverlay();
    if (instant) { this.swapIn(); this.t = T_SINK; return true; }
    this.state = 'dip';
    g.rig.freeBounds = true;
    g.rig.goal.set(x, g.rig.goal.y, z);
    g.rig.wuppGoal = Math.min(g.rig.wuppGoal, 0.016);
    g.audio?.play?.('splash', { volume: 0.5 });
    return true;
  }

  exit() {
    if (!this.active || this.state !== 'view') return;
    const g = this.game;
    this.state = 'rise';
    this.t = 0;
    this.ui?.label(null);
    this.ui?.hidePull(true);
    g.audio?.play?.('dv_bubbles', { volume: 0.45, pitch: 0.8 });
    g.audio?.play?.('whoosh', { volume: 0.3, pitch: 1.3 });
    this.life?.bubble(this.rig.target.x, AIM_Y + 0.4, this.rig.target.z, 16, 2);
  }

  /** the diorama goes in under the flood */
  swapIn() {
    const g = this.game;
    try { this.build(); } catch (e) {
      console.error('[lake] build failed', e);
      this.teardown();
      this.finish();
      return false;
    }
    g.overrideScene = this.scene;
    g.overrideRig = this.rig;
    document.body.classList.add('lab-mode', 'dive-mode');
    this.mountInput();
    this.ui = new LakeViewUI({ onBack: () => this.exit(), sfx: (n, o) => g.audio?.play?.(n, o) });
    this.ui.hidePull(true);
    g.audio?.play?.('dv_plunge', { volume: 0.5 });
    g.audio?.setMusic?.('night');
    this.state = 'sink';
    this.t = 0;
    const S = this.S;
    S.dives = (S.dives || 0) + 1;
    g.emit('diveEnter', { view: true });
    return true;
  }

  /** back in the world, still under the flood */
  swapOut() {
    const g = this.game;
    this.removeInput();
    this.teardown();
    g.overrideScene = null;
    g.overrideRig = null;
    document.body.classList.remove('lab-mode');
    const s = this.saved;
    g.rig.goal.set(this.at.x, g.rig.goal.y, this.at.z);
    g.rig.target.set(this.at.x, g.rig.target.y, this.at.z);
    g.rig.wupp = g.rig.wuppGoal = 0.014;
    g.rig.wuppGoal = Math.max(0.02, s.wupp);
    g.rig.freeBounds = s.free;
    g.audio?.setMusic?.(g.state.phase === 'rush' ? 'feast' : 'day');
    g.audio?.play?.('splash', { volume: 0.5, pitch: 1.2 });
    try { g.particles?.splash?.(this.at.x, this.at.z, 12, 1); } catch { /* ignore */ }
    this.state = 'surface';
    this.t = 0;
  }

  finish() {
    const g = this.game;
    window.removeEventListener('keydown', this._onKey, true);
    window.removeEventListener('keyup', this._onKeyUp, true);
    this.removeInput();
    this.dip?.dispose(); this.dip = null;
    g.overrideScene = null;
    g.overrideRig = null;
    g.rig.freeBounds = this.saved?.free ?? g.rig.freeBounds;
    g.rig.clampGoal?.();
    g.state.paused = this.wasPaused;
    g.inputLocked = false;
    this.active = false;
    this.state = 'off';
    document.body.classList.remove('lab-mode', 'lab-trans', 'dive-mode');
    g.save?.();
  }

  // ------------------------------------------------------------------ build / tear down
  build() {
    const g = this.game, S = this.S, r = g.renderer;
    const restored = (S.farms || []).some((f) => f.type === 'hatchery');
    const sc = (this.sc = buildDiveScene({ wreck: restored ? 'restored' : 'old' }));
    this.scene = sc.scene;
    // the side-view backdrop and the surface-from-below band go: we look down from above now
    sc.parts.back.visible = false;
    sc.parts.surf.visible = false;
    sc.parts.shafts.visible = false; // the side-view light shafts read as white blobs from above
    UW.uDeep.value = 0.32; // looking down through the whole water column: a step bluer and darker
    sc.scene.background = new THREE.Color(0x0b2230);
    sc.scene.fog = new THREE.Fog(FOG, -(DIST - 6), DIST + 95); // negative near: dithered steps (diveScene FOG_PATCH)
    this.fogSaved = UW.uFogR.value.clone();
    UW.uFogR.value.set(DIST - 6, DIST + 95);
    this.cut = buildLakeCutaway(sc);
    this.cut.setCov(1);
    this.life = new DiveLife(sc, { whiskers: this.sys.whiskersHere() });
    // the farms built in the swimming days stay where they were (just to look at)
    this.farmVis = [];
    for (const f of S.farms || []) {
      const d = FARMS[f.type];
      if (!d) continue;
      if (d.fixed) continue; // the hatchery is the restored barge itself
      const geo = diveGeo('farm_' + f.type, () => farmModel(f.type), { scale: VS });
      const m = new THREE.Mesh(geo, uwMat(geo));
      m.position.set(f.x, sc.bedH(f.x, f.z) - 0.04, f.z);
      this.scene.add(m);
      this.farmVis.push(m);
    }
    // the camera: the world's own isometric rig
    const rig = (this.rig = new CameraRig());
    const lw = Math.max(1, r.lowW);
    rig.pitch = g.rig.pitch;
    rig.pitchGoal = null;
    rig.yaw = rig.yawGoal = g.rig.yawGoal;
    rig.dist = DIST;
    rig.bounds = { minX: X0 + 8, maxX: X1 - 8, minZ: Z0 + 7, maxZ: Z1 - 7 };
    rig.hardBounds = { minX: X0 + 3, maxX: X1 - 3, minZ: Z0 + 3, maxZ: Z1 - 3 };
    rig.minWupp = 9 / lw;
    rig.maxWupp = 48 / lw;
    this.wuppView = 18 / lw;
    // the tap on the world lake maps onto the diorama (Loon Lake runs x 81..103, z 151..164)
    const gx = clamp(lerp(-22, 24, (this.at.x - 81) / 22), rig.bounds.minX, rig.bounds.maxX);
    const gz = clamp(lerp(-4, 2, (this.at.z - 151) / 13), rig.bounds.minZ, rig.bounds.maxZ);
    rig.goal.set(gx, SURF + 0.5, gz);
    rig.target.copy(rig.goal);
    rig.wupp = rig.wuppGoal = this.wuppView * 0.45;
    rig.update(0, r);
    this.whiskT = 0;
  }

  teardown() {
    try { this.life?.dispose(); } catch { /* ignore */ }
    try { this.cut?.dispose(); } catch { /* ignore */ }
    try { this.sc?.dispose(); } catch { /* ignore */ }
    if (this.fogSaved) UW.uFogR.value.copy(this.fogSaved);
    UW.uDeep.value = 0;
    UW.uPush.value.set(0, -99, 0, 1.2);
    this.ui?.dispose();
    this.ui = null;
    this.sc = null; this.scene = null; this.life = null; this.cut = null; this.farmVis = [];
  }

  // ------------------------------------------------------------------ input (the world's controls)
  mountInput() {
    const cv = this.game.renderer?.domElement || document.querySelector('canvas');
    this.canvas = cv;
    cv?.addEventListener('pointerdown', this._onDown);
    window.addEventListener('pointermove', this._onMove);
    window.addEventListener('pointerup', this._onUp);
    window.addEventListener('pointercancel', this._onUp);
    window.addEventListener('wheel', this._onWheel, { capture: true, passive: false });
  }
  removeInput() {
    this.canvas?.removeEventListener('pointerdown', this._onDown);
    window.removeEventListener('pointermove', this._onMove);
    window.removeEventListener('pointerup', this._onUp);
    window.removeEventListener('pointercancel', this._onUp);
    window.removeEventListener('wheel', this._onWheel, { capture: true });
    if (this.canvas) this.canvas.style.cursor = '';
    this.canvas = null;
    this.keys.clear();
    this.ptrs.clear();
    this.pinch = null;
  }
  local(e) { const r = this.canvas.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; }
  busy() { return this.state !== 'view' || !!document.querySelector('.enc-ov'); }

  onKey(e, down) {
    if (!this.active) return;
    if (e.target && (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA')) return;
    if (document.querySelector('.enc-ov')) return; // the field guide is open: its keys
    const k = e.key.toLowerCase();
    const mine = ['w', 'a', 's', 'd', 'q', 'e', 'z', 'x', '+', '=', '-', '_', 'arrowup', 'arrowdown', 'arrowleft', 'arrowright', 'escape', ' ', 'shift', 'pageup', 'pagedown'];
    if (!mine.includes(k)) return;
    e.stopPropagation();
    if (k === ' ' || k.startsWith('arrow')) e.preventDefault();
    if (!down) { this.keys.delete(k); return; }
    if (this.keys.has(k)) return;
    this.keys.add(k);
    if (this.state !== 'view') return;
    const rig = this.rig;
    if (k === 'escape') this.exit();
    else if (k === 'q') rig.rotate(-1);
    else if (k === 'e') rig.rotate(1);
    else if (k === 'z' || k === '+' || k === '=' || k === 'pageup') rig.zoom(0.8);
    else if (k === 'x' || k === '-' || k === '_' || k === 'pagedown') rig.zoom(1.25);
  }

  onWheel(e) {
    if (!this.active || e.target?.closest?.('.enc-ov')) return;
    e.preventDefault(); e.stopPropagation();
    if (this.busy() || !this.canvas) return;
    const f = Math.exp(Math.sign(e.deltaY) * Math.min(0.25, Math.abs(e.deltaY) * 0.0022));
    const p = this.local(e);
    this.rig.zoomAt(f, p.x, p.y, this.game.renderer);
  }

  onDown(e) {
    if (!this.active || this.busy()) return;
    const p = this.local(e);
    this.canvas.setPointerCapture?.(e.pointerId);
    this.ptrs.set(e.pointerId, { x: p.x, y: p.y, sx: p.x, sy: p.y, moved: false });
    if (this.ptrs.size === 2) {
      const [a, b] = [...this.ptrs.values()];
      this.pinch = { d: Math.hypot(a.x - b.x, a.y - b.y), mx: (a.x + b.x) / 2, my: (a.y + b.y) / 2, ang: Math.atan2(b.y - a.y, b.x - a.x), twist: 0 };
    }
  }
  onMove(e) {
    if (!this.active || !this.canvas) return;
    const p = this.local(e);
    const P = this.ptrs.get(e.pointerId);
    const r = this.game.renderer, rig = this.rig;
    if (!P) { if (e.pointerType !== 'touch' && !this.busy()) this.hover(p.x, p.y); return; }
    const dx = p.x - P.x, dy = p.y - P.y;
    P.x = p.x; P.y = p.y;
    if (this.busy()) return;
    if (this.pinch && this.ptrs.size >= 2) {
      const [a, b] = [...this.ptrs.values()];
      const d = Math.hypot(a.x - b.x, a.y - b.y), mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
      if (this.pinch.d > 0) rig.zoom(this.pinch.d / d);
      rig.panPixels(mx - this.pinch.mx, my - this.pinch.my, r);
      const ang = Math.atan2(b.y - a.y, b.x - a.x);
      this.pinch.twist += Math.atan2(Math.sin(ang - this.pinch.ang), Math.cos(ang - this.pinch.ang));
      this.pinch.ang = ang;
      if (Math.abs(this.pinch.twist) > 0.5) { rig.rotate(this.pinch.twist > 0 ? 1 : -1); this.pinch.twist = 0; }
      this.pinch.d = d; this.pinch.mx = mx; this.pinch.my = my;
      for (const q of this.ptrs.values()) q.moved = true;
      return;
    }
    if (!P.moved && Math.hypot(p.x - P.sx, p.y - P.sy) > 8) { P.moved = true; this.ui?.label(null); this.canvas.style.cursor = 'grabbing'; }
    if (P.moved) rig.panPixels(dx, dy, r);
  }
  onUp(e) {
    const P = this.ptrs.get(e.pointerId);
    if (!P) return;
    this.ptrs.delete(e.pointerId);
    if (this.ptrs.size < 2) this.pinch = null;
    if (this.canvas) this.canvas.style.cursor = '';
    if (!this.active || this.busy() || P.moved || this.ptrs.size) return;
    this.tap(P.x, P.y);
  }

  /** the fish under a screen point (schools, lurkers, Old Whiskers) */
  pickFish(sx, sy, R = 26) {
    const L = this.life;
    if (!L) return null;
    let best = null, bd = R;
    const r = this.game.renderer;
    const test = (x, y, z, id, gold, rr = 1) => {
      const s = this.rig.worldToScreen(_v.set(x, y, z), r);
      const d = Math.hypot(s.x - sx, s.y - sy) / rr;
      if (d < bd) { bd = d; best = { id, gold, x, y, z }; }
    };
    for (const sc of L.schools) for (const f of sc.fish) test(f.x, f.y, f.z, sc.d.id);
    for (const l of L.lurk) test(l.x, l.y, l.z, l.d.id, false, 1.5);
    if (L.whisk) test(L.whisk.x, L.whisk.y, L.whisk.z, 'whiskers', true, 2.6);
    return best;
  }
  fishName(id) { return id === 'whiskers' ? 'Old Whiskers' : SPECIES_BY_ID[id]?.name || id; }

  bedHit(sx, sy) {
    const ray = this.rig.screenRay(sx, sy, this.game.renderer);
    const o = ray.origin, d = ray.direction, sc = this.sc;
    let t = Math.max(0, (SURF - o.y) / d.y);
    for (let i = 0; i < 400; i++, t += 0.08) {
      _v.copy(o).addScaledVector(d, t);
      if (_v.y < -6) return null;
      if (_v.x < X0 || _v.x > X1 || _v.z < Z0 || _v.z > Z1) { if (_v.y < sc.bedH(clamp(_v.x, X0, X1), clamp(_v.z, Z0, Z1))) return null; continue; }
      if (_v.y <= sc.bedH(_v.x, _v.z)) return { x: _v.x, y: _v.y, z: _v.z };
    }
    return null;
  }

  hover(sx, sy) {
    const f = this.pickFish(sx, sy);
    if (f) {
      const s = this.rig.worldToScreen(_v.set(f.x, f.y, f.z), this.game.renderer);
      this.ui?.label(this.fishName(f.id), s.x, s.y - 14, f.gold);
      if (this.hoverId !== f.id) { this.hoverId = f.id; this.game.audio?.play?.('bubble', { volume: 0.18, pitch: 1.3 + Math.random() * 0.3 }); }
      this.canvas.style.cursor = 'pointer';
    } else { this.ui?.label(null); this.hoverId = null; this.canvas.style.cursor = ''; }
    // the kelp leans away from the cursor, like a hand trailing through the water
    const h = this.bedHit(sx, sy);
    if (h) this.hand = { x: h.x, y: h.y + 1.2, z: h.z }; else this.hand = null;
  }

  tap(sx, sy) {
    const g = this.game;
    const f = this.pickFish(sx, sy);
    if (f) {
      g.audio?.play?.('book_open', { volume: 0.4 });
      this.ui?.label(null);
      if (f.id === 'whiskers') this.sawWhiskers();
      try { openEncyclopedia(g, { chapter: 'fish', entry: f.id === 'whiskers' ? 'catfish' : f.id }); } catch (e) { console.warn('[lake] guide', e); }
      return;
    }
    const h = this.bedHit(sx, sy);
    if (!h) return;
    // a pebble dropped in: bubbles, a puff of silt, the fish bolt
    this.life?.bubble(h.x, h.y + 0.2, h.z, 7, 1);
    this.poke = { x: h.x, y: h.y + 1.4, z: h.z, t: 0.9 };
    g.audio?.play?.('dv_bubbles', { volume: 0.3, pitch: 0.9 + Math.random() * 0.3 });
  }

  sawWhiskers() {
    const S = this.S;
    if (this.whiskEmit) return;
    this.whiskEmit = true;
    S.seenWhiskers = true;
    this.game.emit('diveWhiskers', {});
  }

  // ------------------------------------------------------------------ per frame
  update(dt) {
    if (!this.active) return;
    const g = this.game, r = g.renderer;
    this.t += dt;
    const T = this.t;
    if (this.state === 'dip') {
      const k = Math.min(1, T / T_DIP);
      const p = g.rig.worldToScreen(_v.set(this.at.x, WATER_Y, this.at.z), r);
      this.dip?.draw({ x: p.x, y: p.y, rings: T, flood: ease(clamp((T - 0.28) / (T_DIP - 0.28), 0, 1)), cov: 1, t: T });
      if (k >= 1) { if (!this.swapIn()) return; }
      return;
    }
    if (!this.sc) {
      if (this.state === 'surface') this.surfaceFrame(dt);
      return;
    }
    const rig = this.rig;
    if (this.state === 'sink') {
      const k = Math.min(1, T / T_SINK);
      this.dip?.draw({ x: innerWidth / 2, y: innerHeight / 2, rings: -1, flood: 1, cov: 1 - ease(clamp(T / 0.62, 0, 1)), t: T + 1 });
      this.cut.setCov(1 - ease(clamp((T - 0.1) / 0.85, 0, 1)));
      rig.goal.y = lerp(SURF + 0.5, AIM_Y, ease(clamp(T / 0.95, 0, 1)));
      rig.wuppGoal = lerp(this.wuppView * 0.45, this.wuppView, ease(clamp(T / 1.0, 0, 1)));
      if (T > 0.2 && !this._burst) { this._burst = true; this.life.bubble(rig.target.x, SURF - 0.6, rig.target.z, 18, 2); }
      if (k >= 1) {
        this.state = 'view';
        this._burst = false;
        this.dip?.clear();
        this.ui?.hidePull(false);
        document.body.classList.remove('lab-trans');
      }
    }
    if (this.state === 'rise') {
      const k = Math.min(1, T / T_RISE);
      this.cut.setCov(ease(clamp(T / 0.5, 0, 1)));
      rig.goal.y = lerp(AIM_Y, SURF + 0.5, ease(clamp(T / 0.6, 0, 1)));
      rig.wuppGoal = this.wuppView * 0.55;
      this.dip?.draw({ x: innerWidth / 2, y: innerHeight / 2, rings: -1, flood: 1, cov: ease(clamp((T - 0.3) / 0.4, 0, 1)), t: T });
      if (k >= 1) { this.swapOut(); return; }
    }
    if (this.state === 'view') this.panKeys(dt);
    // life, plants, the camera
    const P = this.poke;
    P.t -= dt;
    const diver = P.t > 0 ? P : (this.hand ? _v.set(this.hand.x, -99, this.hand.z) : _v.set(0, -99, 0));
    this.sc.update(dt, T, this.hand || { x: 0, y: -99, z: 0 });
    if (this.hand) UW.uPush.value.set(this.hand.x, this.hand.y, this.hand.z, 1.6);
    this.life.update(dt, T, diver);
    rig.update(dt, r);
    // Old Whiskers on screen for a moment counts as spotted
    const W = this.life.whisk;
    if (W && this.state === 'view' && !this.whiskEmit) {
      const s = rig.worldToScreen(_v.set(W.x, W.y, W.z), r);
      const on = s.visible && s.x > 60 && s.x < innerWidth - 60 && s.y > 60 && s.y < innerHeight - 60 && rig.wupp < this.wuppView * 1.3;
      this.whiskT = on ? this.whiskT + dt : 0;
      if (this.whiskT > 1.2) {
        this.sawWhiskers();
        g.say?.({ getWorldPos: (v) => v.set(W.x, W.y + 1.2, W.z) }, 'Old Whiskers!', { voice: 'fox', mood: 'excited', size: 'm', key: 'lakewhisk', dur: 2.6 });
      }
    }
  }

  surfaceFrame() {
    const g = this.game, T = this.t;
    const p = g.rig.worldToScreen(_v.set(this.at.x, WATER_Y, this.at.z), g.renderer);
    this.dip?.draw({ x: p.x, y: p.y, rings: T * 0.9, flood: 1, cov: 1 - ease(clamp(T / (T_SURF * 0.8), 0, 1)), t: T });
    if (T >= T_SURF) this.finish();
  }

  panKeys(dt) {
    const K = this.keys;
    let f = 0, s = 0;
    if (K.has('w') || K.has('arrowup')) f += 1;
    if (K.has('s') || K.has('arrowdown')) f -= 1;
    if (K.has('d') || K.has('arrowright')) s += 1;
    if (K.has('a') || K.has('arrowleft')) s -= 1;
    if (!f && !s) return;
    const sp = 14 * this.rig.wupp / 0.07 * dt * (K.has('shift') ? 2.2 : 1);
    this.rig.panRelative(f * sp, s * sp);
  }
}
