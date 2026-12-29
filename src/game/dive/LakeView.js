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
import { LAKE_POST } from '../../entities/lake/lakeWater.js'; // [v37 lake]
import { FISH_CAM } from './voxFish.js'; // [v37 lake]

const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
const lerp = (a, b, t) => a + (b - a) * t;
const ease = (t) => t * t * (3 - 2 * t);
const _v = new THREE.Vector3();
// [v37 lake] texel discipline: one lake texel (0.025 units) is one low-res pixel at every zoom. The lake
// keeps wupp at 0.025 and zooms by the renderer's integer pixel scale instead (1x .. 4x at 1280x720), so the
// bed, the plants, the fish and the ink outlines always share one pixel size; at 960x540 the lake still
// renders at 2 device px a pixel (same chunky look as 1280).
const WUPP_VIEW = 0.025;
const TEXW = 0.025;
const ROW_HOLD = 0; // the steady row ripple in the view (1 tore the outlines at 960x540: only the plunge ripples)
const AIM_Y = 0.7; // the camera looks at this height (the sand is around 0..1)
// [v37 lake] screen points (in half-extents) whose rays must reach the bed inside the lake: corners, edges
const FRAME_SAMPLES = [-1, -1, -0.5, -1, 0, -1, 0.5, -1, 1, -1, -1, 1, -0.5, 1, 0, 1, 0.5, 1, 1, 1, -1, -0.5, -1, 0, -1, 0.5, 1, -0.5, 1, 0, 1, 0.5];
const FRAME_HOME = { x: 1, z: 0.5 }; // the middle of the lake: a frame that fits anywhere fits here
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
    this._onLeave = () => { this._lastPtr = null; this.ui?.label(null); this.hoverId = null; }; // [v37 lake] (fix2) the name never sticks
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
    this._dartMiss = null; // [v38 lake] the first sand tap of each visit flushes a sculpin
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
    this._savePost(); // [v37 lake] the lake's own grade; restored in teardown / finish
    this._psInit(); // [v37 lake] the lake's pixel scale (restored with the post)
    try { this.build(); } catch (e) {
      console.error('[lake] build failed', e);
      this.teardown();
      this.finish();
      return false;
    }
    this._applyPost();
    this._rowWave(2); // [v37 lake] the plunge: rows of pixels ripple, easing off over the sink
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
    this._restorePost(); // [v37 lake]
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
    const sc = (this.sc = buildDiveScene({ wreck: restored ? 'restored' : 'old', lake: true })); // [v37 lake]
    this.scene = sc.scene;
    // the side-view backdrop and the surface-from-below band go: we look down from above now
    sc.parts.back.visible = false;
    sc.parts.surf.visible = false;
    sc.parts.shafts.visible = false; // the side-view light shafts read as white blobs from above
    // [v37 lake] water is light, not fog: no THREE.Fog, no extra depth wash, no sky post
    sc.scene.fog = null;
    sc.scene.background = new THREE.Color(0x0a1c2a);
    delete sc.scene.userData.skyPost;
    this.cut = buildLakeCutaway(sc);
    this.cut.setCov(1);
    this.life = new DiveLife(sc, { whiskers: this.sys.whiskersHere(), lake: true });
    // the farms built in the swimming days stay where they were (just to look at)
    this.farmVis = [];
    for (const f of S.farms || []) {
      const d = FARMS[f.type];
      if (!d) continue;
      if (d.fixed) continue; // the hatchery is the restored barge itself
      const geo = diveGeo('farm_' + f.type, () => farmModel(f.type), { scale: VS });
      const m = new THREE.Mesh(geo, uwMat(geo, { lake: true }));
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
    // [v37 lake] no rubber band: the frame itself is kept inside the lake (_clampFrame), whatever the zoom and turn
    rig.freeBounds = true;
    rig.hardBounds = null;
    rig.minWupp = TEXW * 0.3; // [v37 lake] wupp stays at one texel; the zoom is the pixel scale (_zoomStep)
    rig.maxWupp = TEXW * 4;
    this.wuppView = WUPP_VIEW;
    void lw;
    this._heightGrid(); // [v37 lake]
    // the tap on the world lake maps onto the diorama (Loon Lake runs x 81..103, z 151..164)
    const gx = clamp(lerp(-22, 24, (this.at.x - 81) / 22), rig.bounds.minX, rig.bounds.maxX);
    const gz = clamp(lerp(-4, 2, (this.at.z - 151) / 13), rig.bounds.minZ, rig.bounds.maxZ);
    rig.goal.set(gx, SURF + 0.5, gz);
    this._clampFrame(TEXW); // [v37 lake]
    rig.target.copy(rig.goal);
    rig.wupp = rig.wuppGoal = this.wuppView * 0.45;
    rig.update(0, r);
    this.whiskT = 0;
  }

  teardown() {
    try { this.life?.dispose(); } catch { /* ignore */ }
    try { this.cut?.dispose(); } catch { /* ignore */ }
    try { this.sc?.dispose(); } catch { /* ignore */ }
    this._restorePost(); // [v37 lake]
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
    cv?.addEventListener('pointerleave', this._onLeave); // [v37 lake] (fix2)
    window.addEventListener('blur', this._onLeave);
    window.addEventListener('pointerup', this._onUp);
    window.addEventListener('pointercancel', this._onUp);
    window.addEventListener('wheel', this._onWheel, { capture: true, passive: false });
  }
  removeInput() {
    this.canvas?.removeEventListener('pointerdown', this._onDown);
    window.removeEventListener('pointermove', this._onMove);
    this.canvas?.removeEventListener('pointerleave', this._onLeave); // [v37 lake] (fix2)
    window.removeEventListener('blur', this._onLeave);
    this._lastPtr = null;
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
    if (document.querySelector('.enc-ov')) { // the field guide is open: its keys
      // [v38 lake] (r2) Esc always shuts the guide over the lake (it could fall through to nothing)
      if (down && e.key === 'Escape') { e.stopPropagation(); e.preventDefault(); const enc = this.game.ui?._encyclopedia || this.game._encyclopedia; enc?.close?.(); }
      return;
    }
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
    else if (k === 'z' || k === '+' || k === '=' || k === 'pageup') this._zoomStep(1); // [v37 lake] whole pixel-scale steps
    else if (k === 'x' || k === '-' || k === '_' || k === 'pagedown') this._zoomStep(-1);
  }

  onWheel(e) {
    if (!this.active || e.target?.closest?.('.enc-ov')) return;
    e.preventDefault(); e.stopPropagation();
    if (this.busy() || !this.canvas) return;
    // [v37 lake] the wheel collects into whole zoom steps (a notch = a step; a trackpad builds up to one)
    const p = this.local(e);
    const dy = e.deltaMode === 1 ? e.deltaY * 40 : e.deltaY;
    this._wheelAcc = (this._wheelAcc || 0) + dy;
    if (Math.abs(this._wheelAcc) >= 60 && !(this._zoomCool > 0)) {
      this._zoomStep(this._wheelAcc < 0 ? 1 : -1, p.x, p.y);
      this._wheelAcc = 0;
      this._zoomCool = 0.16;
    }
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
    if (!P) { if (e.pointerType !== 'touch' && !this.busy()) { this._lastPtr = { x: p.x, y: p.y }; this.hover(p.x, p.y); } return; } // [v37 lake] (fix2) remembered for the per-frame label
    const dx = p.x - P.x, dy = p.y - P.y;
    P.x = p.x; P.y = p.y;
    if (this.busy()) return;
    if (this.pinch && this.ptrs.size >= 2) {
      const [a, b] = [...this.ptrs.values()];
      const d = Math.hypot(a.x - b.x, a.y - b.y), mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
      // [v37 lake] a pinch builds up to whole zoom steps
      if (this.pinch.d > 0) {
        this.pinch.acc = (this.pinch.acc || 1) * (d / this.pinch.d);
        if (this.pinch.acc > 1.3) { this._zoomStep(1, mx, my); this.pinch.acc = 1; }
        else if (this.pinch.acc < 0.77) { this._zoomStep(-1, mx, my); this.pinch.acc = 1; }
      }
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
  // [v38 lake] the hover name agrees with the guide page a tap opens: a species not yet discovered is '???' there, so
  // it is '???' here too (Old Whiskers is a legend everyone knows by name)
  fishName(id) {
    if (id === 'whiskers') return 'Old Whiskers';
    const d = this.game?.state?.discovered;
    const known = !d || (typeof d.has === 'function' ? d.has(id) : Array.isArray(d) ? d.includes(id) : true);
    if (known) return SPECIES_BY_ID[id]?.name || id;
    // [v38 lake] (r3) an undiscovered fish gets a looks-hint, not a bare '???' (the guide still keeps its name hidden)
    const L = (SPECIES_BY_ID[id]?.look || '').toLowerCase();
    const hint = /whisker|barbel/.test(L) ? 'Whiskered' : /stripe|bars?\b/.test(L) ? 'Striped' : /spot/.test(L) ? 'Spotted' : /very long|long,? (torpedo|slender)/.test(L) ? 'Long' : /gold|yellow/.test(L) ? 'Golden' : /silver/.test(L) ? 'Silvery' : (SPECIES_BY_ID[id]?.size || 1) > 1.5 ? 'Big' : 'Shy';
    return hint + ' fish?';
  }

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

  /** [v37 lake] (fix2) the fish name under the pointer, re-picked every frame (the fish swim, the camera pans and
   * zooms): it follows its fish, goes when the fish leaves the pointer, and ducks under the fish rather than
   * sit on the BACK UP rope */
  _labelAt(sx, sy) {
    const f = this.pickFish(sx, sy);
    if (f) {
      const r = this.game.renderer;
      const s = this.rig.worldToScreen(_v.set(f.x, f.y, f.z), r);
      const off = 12 + 6 * r.pixelScale;
      this.ui?.label(this.fishName(f.id), s.x, s.y - off, f.gold, s.y + off); // [v37 lake] centred over the fish, clear of its back (more room as the zoom grows)
      if (this.hoverId !== f.id) { this.hoverId = f.id; this.game.audio?.play?.('bubble', { volume: 0.18, pitch: 1.3 + Math.random() * 0.3 }); }
      if (this.canvas) this.canvas.style.cursor = 'pointer';
    } else { this.ui?.label(null); this.hoverId = null; if (this.canvas) this.canvas.style.cursor = ''; }
    return f;
  }
  hover(sx, sy) {
    this._labelAt(sx, sy);
    // the kelp leans away from the cursor, like a hand trailing through the water
    const h = this.bedHit(sx, sy);
    if (h) this.hand = { x: h.x, y: h.y + 1.2, z: h.z }; else this.hand = null;
    // [v37 lake] a trail of little bubbles where the hand goes, and a soft bubble the first time it parts a clump
    if (h) {
      const now = performance.now() / 1000, lb = this._lastBub || { x: 1e9, z: 1e9, t: 0 };
      if (Math.hypot(h.x - lb.x, h.z - lb.z) > 0.35 && now - lb.t > 0.12) {
        this.life?.bubble(h.x, h.y + 0.6 + Math.random() * 0.8, h.z, 1, 0);
        this._lastBub = { x: h.x, z: h.z, t: now };
      }
      const cl = this.sc?.flora?.clumps;
      let inMeadow = false;
      if (cl) for (const c of cl) if (Math.abs(c.x - h.x) < 1.3 && Math.abs(c.z - h.z) < 1.3) { inMeadow = true; break; }
      if (inMeadow && !this._inMeadow && now - (this._meadowT || 0) > 1.2) { this._meadowT = now; this.game.audio?.play?.('bubble', { volume: 0.22, pitch: 0.75 + Math.random() * 0.2 }); }
      this._inMeadow = inMeadow;
    }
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
    // [v37 lake] the surface first: a water strider hops, a lily pad dips and rings spread
    const sp = this.surfHit(sx, sy);
    const L = this.life;
    if (sp && L?.striders && (this._effW() <= 0.04)) {
      const st = L.striders.near(sp.x, sp.z, 0.5);
      if (st) { L.striders.hop(st); L.rings.add(st.x, st.z); g.audio?.play?.('water_drip', { volume: 0.4, pitch: 1.1 + Math.random() * 0.2 }); return; }
    }
    if (sp && this.sc?.lily) {
      let pad = null, bd = 1e9;
      for (const p of this.sc.lily) { const d = Math.hypot(p.x - sp.x, p.z - sp.z); if (d < 0.55 * (p.s || 1) && d < bd) { bd = d; pad = p; } }
      if (pad) {
        pad.dip = -0.04; pad.v = 0;
        L?.rings.add(pad.x, pad.z);
        g.audio?.play?.('plop', { volume: 0.35, pitch: 0.9 + Math.random() * 0.25 });
        this.poke = { x: pad.x, y: SURF - 1.2, z: pad.z, t: 0.9 }; // the fish in its shadow scatter
        return;
      }
    }
    const h = this.bedHit(sx, sy);
    if (!h) return;
    // a pebble dropped in: bubbles, a puff of silt, the fish bolt
    this.life?.bubble(h.x, h.y + 0.2, h.z, 7, 1);
    this.life?.puffs?.add(h.x, h.y, h.z, true); // [v37 lake] [v38 lake] the big billowing tap puff
    this.poke = { x: h.x, y: h.y + 1.4, z: h.z, t: 0.9 };
    g.audio?.play?.('dv_bubbles', { volume: 0.3, pitch: 0.9 + Math.random() * 0.3 });
    g.audio?.play?.('dig_thud', { volume: 0.22, pitch: 0.55 }); // [v38 lake] a soft, muffled thud in the silt
    // [v38 lake] now and then a sculpin hiding in the silt bolts out of the puff: always on the first tap of a visit
    // (so it is found), then about one tap in three and never twice in a row
    const first = this._dartMiss == null;
    this._dartMiss = (this._dartMiss ?? 1) + 1;
    if (this.life?.darters && (first || (this._dartMiss >= 2 && Math.random() < 0.4))) {
      this._dartMiss = 0;
      const a = Math.random() * Math.PI * 2;
      this.life.darters.add(h.x + Math.cos(a) * 0.12, h.z + Math.sin(a) * 0.12, h.x, h.z);
    }
  }

  /** [v37 lake] the surface point under a screen point */
  surfHit(sx, sy) {
    const ray = this.rig.screenRay(sx, sy, this.game.renderer);
    const o = ray.origin, d = ray.direction;
    if (Math.abs(d.y) < 1e-4) return null;
    const t = (SURF + 0.03 - o.y) / d.y;
    if (t < 0) return null;
    const x = o.x + d.x * t, z = o.z + d.z * t;
    if (x < X0 || x > X1 || z < Z0 || z > Z1) return null;
    return { x, z };
  }

  // ------------------------------------------------------------------ [v37 lake] the lake's post grade
  // (TitleWorld's _savePost / _restorePost): no bloom, no haze, a blue-teal vignette, teal ink
  _savePost() {
    if (this._post) return;
    const R = this.game.renderer, U = R?.postMat?.uniforms;
    if (!U) return;
    this._post = { bloomStrength: R.bloomStrength, bloomOn: R.bloomOn, threshold: R.brightPass.mat.uniforms.threshold.value, u: {}, pd: R.pixelDensity }; // [v37 lake] pd: the player's pixel density
    for (const k of ['haze', 'vignette', 'saturation', 'contrast', 'outlineAmt', 'highlightAmt', 'rowWave']) if (U[k]) this._post.u[k] = U[k].value;
    for (const k of ['hazeColor', 'vignetteColor', 'grade', 'lift', 'outlineTint']) this._post.u[k] = U[k].value.clone();
  }
  _restorePost() {
    const s = this._post;
    if (!s) return;
    const R = this.game.renderer, U = R.postMat.uniforms;
    R.bloomStrength = s.bloomStrength;
    R.bloomOn = s.bloomOn;
    R.brightPass.mat.uniforms.threshold.value = s.threshold;
    for (const k of ['haze', 'vignette', 'saturation', 'contrast', 'outlineAmt', 'highlightAmt', 'rowWave']) if (U[k] && k in s.u) U[k].value = s.u[k];
    for (const k of ['hazeColor', 'vignetteColor', 'grade', 'lift', 'outlineTint']) U[k].value.copy(s.u[k]);
    // [v37 lake] the world's own pixel scale back
    if (s.pd != null && R.pixelDensity !== s.pd) { R.pixelDensity = s.pd; if (R.W) R.resize(R.W / (R.dpr || 1) + 1e-3, R.H / (R.dpr || 1) + 1e-3, R.dpr || 1); }
    this.ps = 0;
    this._post = null;
  }

  // ------------------------------------------------------------------ [v37 lake] zoom = the pixel scale
  /** the lake's zoom levels (pixel scales, widest view first) and its default; set the default (or keep the level) */
  _psInit(keep = false) {
    const R = this.game.renderer;
    if (!R?.W || !this._post) return;
    const pd0 = this._post.pd || 1;
    const nat = Math.max(1, Math.round(Math.hypot(R.W, R.H) / (760 * pd0)));
    const base = Math.max(2, nat);
    const L = [...new Set([Math.max(1, Math.round(base * 0.5)), base, Math.round(base * 1.5), base * 2])].sort((a, b) => a - b);
    const prev = keep && this.levels ? this.levels[this.lvl] : 0;
    this.levels = L;
    this.baseLvl = L.indexOf(base);
    this.basePS = base;
    this.lvl = prev && L.includes(prev) ? L.indexOf(prev) : this.baseLvl;
    this._setPS(L[this.lvl]);
  }
  _setPS(ps) {
    const R = this.game.renderer;
    if (!R?.W) return;
    if (R.pixelScale !== ps) {
      R.pixelDensity = Math.hypot(R.W, R.H) / (760 * ps);
      R.resize(R.W / (R.dpr || 1) + 1e-3, R.H / (R.dpr || 1) + 1e-3, R.dpr || 1);
    }
    this.ps = R.pixelScale;
    this._psW = R.W; this._psH = R.H;
  }
  /** the zoom as a wupp at the default pixel scale (what the old continuous zoom called wupp) */
  _effW() {
    const R = this.game.renderer, rig = this.rig;
    if (!rig || !R) return WUPP_VIEW;
    return (rig.wupp / Math.max(1, R.pixelScale)) * (this.basePS || 2);
  }
  /** one whole zoom step in (+1) or out (-1), keeping the ground under (ax, ay) in place */
  _zoomStep(dir, ax, ay) {
    if (!this.levels || !this.rig) return;
    const R = this.game.renderer, rig = this.rig;
    let i = clamp(this.lvl + dir, 0, this.levels.length - 1);
    // a wider level that can't stay inside the lake from here is skipped
    while (i < this.lvl && !this._fitsLevel(this.levels[i])) i++;
    if (i === this.lvl) { if (dir < 0) rig.shake = Math.max(rig.shake, 0.25); return; }
    const ps0 = R.pixelScale, ps1 = this.levels[i];
    const F0 = rig.wupp / ps0;
    let p = null;
    if (ax != null) { p = rig.screenToGround(ax, ay, R, rig.target.y || 0); if (!Number.isFinite(p.x)) p = null; }
    this._setPS(ps1);
    this.lvl = i;
    rig.wupp = F0 * ps1; // the same picture this frame, easing to one texel a pixel
    rig.wuppGoal = TEXW;
    const k = TEXW / ps1 / F0;
    if (p) { rig.goal.x = p.x + (rig.goal.x - p.x) * k; rig.goal.z = p.z + (rig.goal.z - p.z) * k; }
    this.game.audio?.play?.('bubble', { volume: 0.16, pitch: dir > 0 ? 1.35 : 0.9 });
  }
  _heightGrid() {
    const sc = this.sc, G = 0.5;
    const nx = Math.ceil((X1 - X0) / G) + 1, nz = Math.ceil((Z1 - Z0) / G) + 1;
    const h = new Float32Array(nx * nz);
    for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) h[j * nx + i] = sc.bedH(X0 + i * G, Z0 + j * G);
    this._hg = { h, nx, nz, G };
  }
  _hAt(x, z) {
    const g = this._hg;
    const fx = clamp((x - X0) / g.G, 0, g.nx - 1.001), fz = clamp((z - Z0) / g.G, 0, g.nz - 1.001);
    const i = Math.floor(fx), j = Math.floor(fz), u = fx - i, v = fz - j, n = g.nx;
    return (g.h[j * n + i] * (1 - u) + g.h[j * n + i + 1] * u) * (1 - v) + (g.h[(j + 1) * n + i] * (1 - u) + g.h[(j + 1) * n + i + 1] * u) * v;
  }
  /** is the whole frame inside the lake (every edge ray reaches the bed before it leaves the box)? */
  _frameOK(gx, gz, yaw, wupp, ps) {
    const R = this.game.renderer;
    const hw = (Math.ceil(R.W / ps) + 2) * wupp / 2, hh = (Math.ceil(R.H / ps) + 2) * wupp / 2;
    const p = this.rig.pitch, cp = Math.cos(p), sp = Math.sin(p);
    const Fx = -Math.sin(yaw) * cp, Fy = -sp, Fz = -Math.cos(yaw) * cp;
    const Rx = Math.cos(yaw), Rz = -Math.sin(yaw);
    const Ux = -Rz * Fy, Uy = Rz * Fx - Rx * Fz, Uz = Rx * Fy;
    const m = 0.08, ty = AIM_Y;
    const S = FRAME_SAMPLES;
    for (let n = 0; n < S.length; n += 2) {
      const a = S[n] * hw, b = S[n + 1] * hh;
      const ox = gx + Rx * a + Ux * b, oy = ty + Uy * b, oz = gz + Rz * a + Uz * b;
      // walk the ray down from the surface to the bed
      for (let y = SURF + 0.1; y > -7; y -= 0.2) {
        const t = (y - oy) / Fy, x = ox + Fx * t, z = oz + Fz * t;
        if (x < X0 + m || x > X1 - m || z < Z0 + m || z > Z1 - m) return false;
        if (y <= this._hAt(x, z)) break;
      }
    }
    return true;
  }
  _fitsLevel(ps) {
    const rig = this.rig, C = FRAME_HOME;
    return this._frameOK(C.x, C.z, rig.yawGoal, TEXW, ps) && this._frameOK(C.x, C.z, rig.yaw, TEXW, ps);
  }
  /** keep the goal where the whole frame stays inside the lake: slide toward the middle, then back along each axis */
  _clampFrame(wupp) {
    const rig = this.rig, R = this.game.renderer;
    if (!rig || !this._hg || !R?.W) return;
    const ps = R.pixelScale, g = rig.goal;
    const ok = (x, z) => this._frameOK(x, z, rig.yawGoal, wupp, ps) && (Math.abs(rig.yaw - rig.yawGoal) < 0.002 || this._frameOK(x, z, rig.yaw, wupp, ps));
    if (ok(g.x, g.z)) return;
    const C = FRAME_HOME;
    if (!ok(C.x, C.z)) {
      // this zoom no longer fits (a turn): one step in
      if (this.lvl < this.levels.length - 1 && this.state === 'view') this._zoomStep(1);
      g.x = C.x; g.z = C.z;
      return;
    }
    let lo = 0, hi = 1;
    for (let i = 0; i < 9; i++) { const k = (lo + hi) / 2; if (ok(C.x + (g.x - C.x) * k, C.z + (g.z - C.z) * k)) lo = k; else hi = k; }
    let x = C.x + (g.x - C.x) * lo, z = C.z + (g.z - C.z) * lo;
    // slide along the edge: win back what each axis alone allows
    let a = 0, b = 1;
    for (let i = 0; i < 7; i++) { const k = (a + b) / 2; if (ok(x + (g.x - x) * k, z)) a = k; else b = k; }
    x += (g.x - x) * a;
    a = 0; b = 1;
    for (let i = 0; i < 7; i++) { const k = (a + b) / 2; if (ok(x, z + (g.z - z) * k)) a = k; else b = k; }
    z += (g.z - z) * a;
    g.x = x; g.z = z;
  }
  _applyPost() {
    if (!this._post) return;
    const R = this.game.renderer, U = R.postMat.uniforms, P = LAKE_POST;
    R.bloomStrength = P.bloomStrength;
    R.bloomOn = false; // nothing to bloom: skip the passes too
    U.haze.value = P.haze;
    U.vignette.value = P.vignette;
    U.vignetteColor.value.set(...P.vignetteColor);
    U.saturation.value = P.saturation;
    U.contrast.value = P.contrast;
    U.grade.value.set(...P.grade);
    U.lift.value.set(...P.lift);
    U.outlineTint.value.set(...P.outlineTint);
    U.outlineAmt.value = P.outlineAmt;
    U.highlightAmt.value = P.highlightAmt;
  }
  _rowWave(k) {
    const U = this.game.renderer?.postMat?.uniforms;
    if (!U?.rowWave || !this._post) return;
    U.rowWave.value = document.body.classList.contains('tbme-reduce-motion') ? 0 : k;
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
    if (this.hold) dt = 0; // [v37 lake] screenshots: freeze the moment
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
      this.dip?.draw({ x: innerWidth / 2, y: innerHeight / 2, rings: -1, flood: 1, cov: 1 - ease(clamp((T - 0.05) / 0.8, 0, 1)), t: T + 1, edge: 'top' }); // [v38 lake] (r1b) the surface sweeps up and away (in step with the cutaway clearing)
      this.cut.setCov(1 - ease(clamp(T / 0.3, 0, 1))); // [v38 lake] (r3) cleared under the water before the waterline reveals it (its pale pane and hairlines showed below the line)
      rig.goal.y = lerp(SURF + 0.5, AIM_Y, ease(clamp(T / 0.95, 0, 1)));
      rig.wuppGoal = lerp(this.wuppView * 0.45, this.wuppView, ease(clamp(T / 1.0, 0, 1)));
      this._rowWave(lerp(2, ROW_HOLD, ease(clamp(T / T_SINK, 0, 1)))); // [v37 lake]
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
      this._rowWave(0); // [v37 lake]
      this.cut.setCov(ease(clamp(T / 0.5, 0, 1)));
      rig.goal.y = lerp(AIM_Y, SURF + 0.5, ease(clamp(T / 0.6, 0, 1)));
      rig.wuppGoal = this.wuppView * 0.55;
      this.dip?.draw({ x: innerWidth / 2, y: innerHeight / 2, rings: -1, flood: 1, cov: ease(clamp((T - 0.3) / 0.4, 0, 1)), t: T, bub: 0.3 + (T / T_RISE) * 0.75, edge: 'top' }); // [v38 lake] (r1b) edge // [v38 lake] the bubbles rise with you
      if (k >= 1) { this.swapOut(); return; }
    }
    if (this.state === 'view') {
      // [v37 lake] (fix2) the rope ducks out of the way of the field guide; the fish name follows its fish
      const enc = !!document.querySelector('.enc-ov');
      if (enc !== this._encOpen) { this._encOpen = enc; this.ui?.hidePull(enc); if (enc) this.ui?.label(null); }
      if (!enc && this._lastPtr && !this.ptrs.size) this._labelAt(this._lastPtr.x, this._lastPtr.y);
      this.panKeys(dt);
      this._rowWave(ROW_HOLD); // [v37 lake]
      this._zoomCool = Math.max(0, (this._zoomCool || 0) - dt);
      if (Math.abs(rig.wupp - rig.wuppGoal) < 2e-5) rig.wupp = rig.wuppGoal;
    }
    // [v37 lake] the window was resized: back to the lake's pixel scale; the frame stays in the lake
    if (r.pixelScale !== this.ps || r.W !== this._psW || r.H !== this._psH) this._psInit(true);
    if (this.state === 'view' || this.state === 'sink') this._clampFrame(this.state === 'sink' ? TEXW : Math.max(rig.wupp, rig.wuppGoal));
    this._applyPost(); // [v37 lake] (cheap; nothing else may touch the grade meanwhile)
    if (this.life) this.life.viewWupp = this._effW();
    FISH_CAM.yaw = rig.yaw; FISH_CAM.pitch = rig.pitch; // [v37 lake] the fish roll their backs toward the camera
    // life, plants, the camera
    const P = this.poke;
    P.t -= dt;
    const diver = P.t > 0 ? P : (this.hand ? _v.set(this.hand.x, -99, this.hand.z) : _v.set(0, -99, 0));
    this.sc.update(dt, T, this.hand || { x: 0, y: -99, z: 0 });
    if (this.hand) UW.uPush.value.set(this.hand.x, this.hand.y, this.hand.z, 1.7); // [v37 lake] (radius; lakeFlora bows the blades apart)
    this.life.update(dt, T, diver);
    rig.update(dt, r);
    // Old Whiskers on screen for a moment counts as spotted
    const W = this.life.whisk;
    if (W && this.state === 'view' && !this.whiskEmit) {
      const s = rig.worldToScreen(_v.set(W.x, W.y, W.z), r);
      const on = s.visible && s.x > 60 && s.x < innerWidth - 60 && s.y > 60 && s.y < innerHeight - 60 && this._effW() < this.wuppView * 1.3; // [v37 lake]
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
    this.dip?.draw({ x: p.x, y: p.y, rings: T * 0.9, flood: 1, cov: 1 - ease(clamp(T / (T_SURF * 0.8), 0, 1)), t: T, bub: 1.05 + T * 2.2, edge: 'bottom' }); // [v38 lake] [v38 lake] (r1b) the surface drops away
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
    const sp = 14 * this._effW() / 0.07 * dt * (K.has('shift') ? 2.2 : 1); // [v37 lake]
    this.rig.panRelative(f * sp, s * sp);
  }
}
