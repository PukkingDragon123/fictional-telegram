// [v36 fossil3d] Shared kit for the two 3D fossil scenes (the dig pit and Snapp's lab bench).
// Both are voxel dioramas drawn by the game's pixel renderer through game.overrideScene /
// game.overrideRig (the same pattern as the neighbours' homes): iris in, play, iris out.
//
//   class Stage           base: pause + lock input, iris transitions, own rAF loop, picking,
//                         floating-word labels, voxel particles, Professor Snapp with bubbles
//   HField                a chunked voxel heightfield (dirt layers, crust) rebuilt only where it changed
//   reliefOf(pix)         the find's own pixel art as a raised voxel relief (the "real" fossil)
//   P                     the dig palette
import * as THREE from 'three';
import { CameraRig } from '../../../core/cameraRig.js';
import { VoxelModel, buildGeo, matFor, grainMaterial, hash3, tone } from '../../../entities/critterKit.js';
import { injectF3dCSS } from './css.js';

const SnapMods = import.meta.glob('../../../entities/critterSnapper.js', { eager: true });
const Snapper = SnapMods['../../../entities/critterSnapper.js']?.SnapperProf || null;

export const V = 0.05; // world units per voxel (the props' scale)
export const P = {
  grass: 0x6aa63e, grassD: 0x4e8630, grassL: 0x8cc452, grassDD: 0x3a6a26,
  soil: 0x6a4a2e, soilD: 0x4e3420, soilL: 0x84603c, root: 0x8a6a44,
  sand: 0xd8b878, sandD: 0xb89858, sandL: 0xead090, clay: 0x9a6a4e, clayD: 0x7e543c, clayL: 0xb07e5e,
  rock: 0x8a8690, rockD: 0x6a6672, rockL: 0xaaa6ae, floor: 0x3e2a1c, floorD: 0x30201a,
  bone: 0xeee2c4, boneD: 0xcab890, boneL: 0xfff8e4,
  wood: 0xa8743e, woodD: 0x7e5228, woodL: 0xc48c52, woodDD: 0x5a3a1e, plank: 0xb88850,
  canvas: 0xd8c898, canvasD: 0xb8a878, canvasL: 0xeee0b4, rope: 0xd8c898,
  iron: 0x3e3e48, ironL: 0x6a6a78, steel: 0xa8b0bc, steelD: 0x6e7684, steelL: 0xe0e6ee,
  brass: 0xe0b44a, brassD: 0xa8822a, brassL: 0xfff0a0, uv: 0x8a5ae0, uvL: 0xc8a8ff, uvD: 0x5a3aa8,
  red: 0xd8403a, redD: 0xa82a24, flag: 0xff7a2a, flagD: 0xc8501a, yellow: 0xf0c832, yellowD: 0xc89a1a, ink: 0x2a1e14,
  paper: 0xf4ead0, green: 0x3e7a52, greenD: 0x2e6040, greenL: 0x5a9a6a, stone: 0x8a8678, stoneD: 0x6a665a, stoneL: 0xaaa69a,
};
export const hsh = (x, y, s = 0) => hash3(x | 0, y | 0, (s | 0) + 17);
export const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
export const ease = (k) => 1 - (1 - k) * (1 - k);
export const easeIO = (k) => (k < 0.5 ? 2 * k * k : 1 - (-2 * k + 2) ** 2 / 2);
export { VoxelModel, tone, hash3 };
export const shadeHex = (c, k) => { const r = Math.min(255, ((c >> 16) & 255) * k) | 0, g = Math.min(255, ((c >> 8) & 255) * k) | 0, b = Math.min(255, (c & 255) * k) | 0; return (r << 16) | (g << 8) | b; };
export const rgbHex = (r, g, b) => ((r & 255) << 16) | ((g & 255) << 8) | (b & 255);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
export { esc };

/** mesh a voxel model with the game's grain material (lit) or flat (glow) */
export function voxMesh(model, { pivot = [0, 0, 0], scale = V, glow = false, shadow = true } = {}) {
  if (!model || !model.vox.size) { const g = new THREE.Group(); g.userData.empty = true; return g; }
  const geo = glow ? model.build({ pivot, scale, ao: false }) : buildGeo(model, pivot, scale);
  const m = new THREE.Mesh(geo, glow ? glowMat() : matFor(geo, 0.08));
  m.castShadow = shadow; m.receiveShadow = true;
  m.userData.own = true;
  return m;
}
let GLOW = null;
export const glowMat = () => (GLOW ||= new THREE.MeshBasicMaterial({ vertexColors: true }));
export const hiMatOf = (geo) => grainMaterial(geo.userData.scale || V, geo.userData.grain || [0, 0, 0], 0.08, 0x4a3414);
/** warm hover highlight on every lit mesh under obj */
export function highlight(obj, on) {
  obj?.traverse((m) => {
    if (!m.isMesh || !m.geometry?.userData?.grain || (m.userData.baseMat || m.material)?.transparent) return;
    if (!m.userData.baseMat) m.userData.baseMat = m.material;
    m.material = on ? hiMatOf(m.geometry) : m.userData.baseMat;
  });
}

// ------------------------------------------------------------------ the find as a voxel relief
/** the find's pixel art (findPix) as a raised relief: thicker where it is solid, the ink outline a low lip.
 *  Returns { model, top: Int8Array (w*h, -1 = none), w, h }. Lying flat: pixel (x, y) -> voxel (x, 0..h-1, y). */
export function reliefOf(pix, { base = 0, maxH = 3, colorAt = null } = {}) {
  const w = pix.w, h = pix.h, d = pix.d;
  const on = (x, y) => x >= 0 && y >= 0 && x < w && y < h && d[(y * w + x) * 4 + 3] > 127;
  const dist = new Uint8Array(w * h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    if (!on(x, y)) continue;
    let r = 0;
    while (r < maxH + 1 && on(x - r - 1, y) && on(x + r + 1, y) && on(x, y - r - 1) && on(x, y + r + 1)) r++;
    dist[y * w + x] = r;
  }
  const model = new VoxelModel();
  const top = new Int8Array(w * h).fill(-1);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    if (!on(x, y)) continue;
    const k = (y * w + x) * 4;
    const c = rgbHex(d[k], d[k + 1], d[k + 2]);
    const lum = (d[k] * 0.3 + d[k + 1] * 0.55 + d[k + 2] * 0.15) / 255;
    const inkish = lum < 0.22;
    let hh = 1 + Math.min(maxH - 1, dist[y * w + x] >> 1);
    if (inkish) hh = Math.max(1, hh - 1);
    if (lum > 0.8 && dist[y * w + x] >= 2) hh = Math.min(maxH, hh + 1);
    for (let yy = 0; yy < hh; yy++) model.set(x, base + yy, y, colorAt ? colorAt(x, y, yy, hh, c) : yy === hh - 1 ? c : shadeHex(c, 0.78));
    top[y * w + x] = base + hh - 1;
  }
  return { model, top, w, h };
}

// ------------------------------------------------------------------ a chunked heightfield of voxels
/** cols(x, z, put) fills one column via put(y, color); chunks of CH x CH columns rebuild lazily. */
export class HField {
  constructor(parent, { w, d, ox = 0, oz = 0, cols, chunk = 24, scale = V, perFrame = 3 }) {
    this.w = w; this.d = d; this.ox = ox; this.oz = oz; this.cols = cols; this.C = chunk; this.scale = scale; this.perFrame = perFrame;
    this.nx = Math.ceil(w / chunk); this.nz = Math.ceil(d / chunk);
    this.meshes = new Array(this.nx * this.nz).fill(null);
    this.dirty = new Set();
    this.group = new THREE.Group();
    parent.add(this.group);
    for (let i = 0; i < this.meshes.length; i++) this.dirty.add(i);
  }
  touch(x, z) { // a column changed (and its neighbours' AO)
    for (const [dx, dz] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const cx = Math.floor((x + dx) / this.C), cz = Math.floor((z + dz) / this.C);
      if (cx >= 0 && cz >= 0 && cx < this.nx && cz < this.nz) this.dirty.add(cz * this.nx + cx);
    }
  }
  all() { for (let i = 0; i < this.meshes.length; i++) this.dirty.add(i); }
  build(i) {
    const cx = i % this.nx, cz = (i / this.nx) | 0, C = this.C;
    const m = new VoxelModel();
    for (let z = cz * C; z < Math.min(this.d, cz * C + C); z++) for (let x = cx * C; x < Math.min(this.w, cx * C + C); x++) {
      this.cols(x, z, (y, c) => m.set(x + this.ox, y, z + this.oz, c));
    }
    const old = this.meshes[i];
    if (old) { this.group.remove(old); old.geometry?.dispose?.(); }
    const mesh = m.vox.size ? voxMesh(m, { scale: this.scale }) : null;
    if (mesh) this.group.add(mesh);
    this.meshes[i] = mesh;
  }
  update(force = false) {
    let n = 0;
    for (const i of this.dirty) { this.dirty.delete(i); this.build(i); if (!force && ++n >= this.perFrame) break; }
  }
  dispose() { for (const m of this.meshes) m?.geometry?.dispose?.(); this.group.parent?.remove(this.group); }
}

// ------------------------------------------------------------------ voxel particles (dust, chips, sparks)
const _m4 = new THREE.Matrix4(), _q = new THREE.Quaternion(), _s3 = new THREE.Vector3(), _p3 = new THREE.Vector3(), _c = new THREE.Color();
export class Parts {
  constructor(parent, max = 360) {
    const box = new THREE.BoxGeometry(1, 1, 1);
    this.lit = new THREE.InstancedMesh(box, new THREE.MeshLambertMaterial({ color: 0xffffff }), max);
    this.glow = new THREE.InstancedMesh(box, new THREE.MeshBasicMaterial({ color: 0xffffff }), 120);
    for (const m of [this.lit, this.glow]) { m.count = 0; m.frustumCulled = false; m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); parent.add(m); }
    this.lit.castShadow = true;
    this.max = max; this.list = []; this.floorY = 0; this.u = V;
    this.box = box;
  }
  /** kind: 'dust' (drifts, shrinks) | 'chip' (falls, bounces) | 'spark' (glows, rises) | 'flake' (tumbles down) */
  add(x, y, z, vx, vy, vz, life, color, kind = 'dust', size = this.u * 0.8) {
    if (this.list.length >= this.max) this.list.shift();
    this.list.push({ x, y, z, vx, vy, vz, life, max: life, color, kind, size, rx: Math.random() * 3, ry: Math.random() * 3, floor: this.floorAt ? this.floorAt(x, z) : this.floorY });
  }
  burst(x, y, z, n, color, kind, spd = 1, size) {
    for (let i = 0; i < n; i++) {
      const a = Math.random() * Math.PI * 2, s = (0.3 + Math.random()) * spd;
      const up = kind === 'chip' ? 1.2 + Math.random() * 1.4 : kind === 'spark' ? 0.6 + Math.random() : 0.25 + Math.random() * 0.4;
      this.add(x, y, z, Math.cos(a) * s, up * spd, Math.sin(a) * s, kind === 'dust' ? 0.7 + Math.random() * 0.6 : kind === 'spark' ? 0.45 + Math.random() * 0.4 : 0.9 + Math.random() * 0.5, color, kind, size ?? (kind === 'dust' ? this.u * (0.9 + Math.random() * 0.9) : kind === 'spark' ? this.u * 0.7 : this.u * (0.6 + Math.random() * 0.6)));
    }
  }
  update(dt) {
    let nl = 0, ng = 0;
    for (let i = this.list.length - 1; i >= 0; i--) {
      const p = this.list[i];
      p.life -= dt;
      if (p.life <= 0) { this.list.splice(i, 1); continue; }
      if (p.kind === 'chip' || p.kind === 'flake') {
        p.vy -= (p.kind === 'flake' ? 3.2 : 9) * dt;
        if (p.kind === 'flake') { p.vx *= 0.97; p.vz *= 0.97; }
        p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt;
        if (p.y < p.floor + p.size / 2) { p.y = p.floor + p.size / 2; p.vy = Math.abs(p.vy) * 0.3; p.vx *= 0.6; p.vz *= 0.6; if (Math.abs(p.vy) < 0.2) p.vy = 0; }
        p.rx += dt * 9 * (p.vy ? 1 : 0); p.ry += dt * 7 * (p.vy ? 1 : 0);
      } else if (p.kind === 'spark') { p.vy -= 1.2 * dt; p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt; }
      else { p.vx *= 0.94; p.vz *= 0.94; p.vy = p.vy * 0.96 + 0.05 * dt; p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt; }
      const a = p.life / p.max;
      // shrink in hard steps (a quantised fade, no alpha)
      const s = p.size * (p.kind === 'dust' ? (a > 0.66 ? 1 : a > 0.33 ? 0.72 : 0.45) : p.kind === 'spark' ? (a > 0.5 ? 1 : 0.6) : (a > 0.2 ? 1 : 0.6));
      _q.setFromEuler(new THREE.Euler(p.rx, p.ry, 0));
      _m4.compose(_p3.set(p.x, p.y, p.z), _q, _s3.set(s, s, s));
      if (p.kind === 'spark') { if (ng < 120) { this.glow.setMatrixAt(ng, _m4); this.glow.setColorAt(ng, _c.setHex(a > 0.5 ? 0xfffbe8 : p.color)); ng++; } }
      else { this.lit.setMatrixAt(nl, _m4); this.lit.setColorAt(nl, _c.setHex(p.kind === 'dust' ? shadeHex(p.color, 1.25) : p.color)); nl++; }
    }
    this.lit.count = nl; this.glow.count = ng;
    for (const m of [this.lit, this.glow]) { m.instanceMatrix.needsUpdate = true; if (m.instanceColor) m.instanceColor.needsUpdate = true; }
  }
  dispose() { this.box.dispose(); this.lit.material.dispose(); this.glow.material.dispose(); this.lit.parent?.remove(this.lit); this.glow.parent?.remove(this.glow); }
}

// ------------------------------------------------------------------ the stage
const _v = new THREE.Vector3();
export class Stage {
  constructor(game, { from = null, cls = '' } = {}) {
    injectF3dCSS();
    this.game = game;
    this.from = from;
    this.cls = cls;
    this.phase = 'zoom';
    this.t = 0;
    this.time = 0;
    this.rig = new CameraRig();
    this.rig.freeBounds = true;
    this.rig.minWupp = 0.001; this.rig.maxWupp = 1;
    this.raycaster = new THREE.Raycaster();
    this.pickables = []; // { obj, label, sub, onClick, onHover, enabled() }
    this.hover = null;
    this.labels = new Map();
    this.closed = false;
    this.wasPaused = game.state.paused;
    game.state.paused = true;
    this.wasLocked = game.inputLocked;
    game.inputLocked = true;
    try { game.ui?.closePanel?.(); } catch { /* ignore */ }
    try { game.ui?.bubbles?.clear?.((b) => b.key === 'notify'); } catch { /* ignore */ }
    this.saved = { x: game.rig.goal.x, z: game.rig.goal.z, wupp: game.rig.wuppGoal, yaw: game.rig.yawGoal };
    if (from) { game.rig.goal.set(from.x, 0.4, from.z); game.rig.freeBounds = true; game.rig.wuppGoal = Math.max(0.008, game.rig.wuppGoal * 0.45); }
    game.audio?.play?.('whoosh', { volume: 0.4 });
    document.body.classList.add('lab-trans');
    this.last = performance.now();
    this.raf = requestAnimationFrame((t) => this.loop(t));
  }
  get R() { return this.game.renderer; }

  // ---------------------------------------------------------------- scene basics
  makeScene(bg) {
    const sc = (this.scene = new THREE.Scene());
    sc.background = new THREE.Color(bg);
    this.root = new THREE.Group();
    sc.add(this.root);
    this.parts = new Parts(this.root);
    return sc;
  }
  lights({ sky = 0xffe8cc, ground = 0x5a4636, hemi = 1.45, key = 0xfff0d8, keyI = 1.05, dir = [-3, 8, 5], extent = 7 } = {}) {
    const h = (this.hemi = new THREE.HemisphereLight(sky, ground, hemi));
    const k = (this.key = new THREE.DirectionalLight(key, keyI));
    k.position.set(...dir); k.target.position.set(0, 0, 0);
    k.castShadow = true;
    const S = k.shadow.camera; S.left = -extent; S.right = extent; S.top = extent; S.bottom = -extent; S.near = 0.5; S.far = 40;
    k.shadow.mapSize.set(1024, 1024); k.shadow.bias = -0.0015;
    this.root.add(h, k, k.target);
    this.base = { hemi, keyI, sky: new THREE.Color(sky), key: new THREE.Color(key) };
  }
  frame({ target, w, h, yaw = 0, pitch = 0.9 }) {
    const r = this.R;
    const wupp = Math.max(w / Math.max(1, r.lowW), h / Math.max(1, r.lowH));
    const rig = this.rig;
    rig.goal.copy(target); rig.target.copy(target);
    rig.wuppGoal = rig.wupp = wupp;
    rig.yawGoal = rig.yaw = yaw;
    rig.pitchGoal = rig.pitch = pitch;
    this.view = { target: target.clone(), w, h, yaw, pitch, wupp };
  }
  /** ease the camera to another framing (keeps yaw / pitch unless given) */
  focus({ target, w, h, yaw, pitch }) {
    const r = this.R, rig = this.rig;
    rig.goal.copy(target);
    rig.wuppGoal = Math.max(w / Math.max(1, r.lowW), h / Math.max(1, r.lowH));
    if (yaw != null) rig.yawGoal = yaw;
    if (pitch != null) rig.pitchGoal = pitch;
  }

  // ---------------------------------------------------------------- overlay + input
  buildOverlay() {
    const game = this.game;
    const root = game.ui?.root || document.getElementById('ui') || document.body;
    const el = (this.el = document.createElement('div'));
    el.className = 'f3d ' + this.cls;
    el.innerHTML = '<div class="f3d-labels"></div><div class="f3d-back" data-h="back"></div>';
    root.insertBefore(el, root.firstChild);
    const back = game.ui?.arrowButton?.('left') || Object.assign(document.createElement('button'), { textContent: '<' });
    back.classList.add('f3d-backbtn');
    back.addEventListener('click', (e) => { e.stopPropagation(); this.game.audio?.play?.('click', { volume: 0.35 }); this.onBack(); });
    back.addEventListener('pointerdown', (e) => e.stopPropagation());
    el.querySelector('[data-h="back"]').appendChild(back);
    this.labelsEl = el.querySelector('.f3d-labels');
    document.body.classList.add('lab-mode', 'home-mode', 'f3d-on');
    const cv = this.R.canvas || this.R.domElement || document.querySelector('canvas');
    const pos = (e) => { const r = cv ? cv.getBoundingClientRect() : { left: 0, top: 0 }; return [e.clientX - r.left, e.clientY - r.top]; };
    this._down = (e) => { if (this.phase !== 'in' || e.target.closest('.f3d-backbtn, .f3d-tag button')) return; e.preventDefault(); try { el.setPointerCapture?.(e.pointerId); } catch { /* synthetic */ } const [x, y] = pos(e); this.ptr = { x, y, down: true }; this.pointerDown(x, y, e); };
    this._move = (e) => { const [x, y] = pos(e); const was = this.ptr || {}; this.ptr = { x, y, down: !!was.down }; if (this.phase === 'in') this.pointerMove(x, y, e); };
    this._up = (e) => { if (this.ptr) this.ptr.down = false; if (this.phase === 'in') this.pointerUp(e); };
    el.addEventListener('pointerdown', this._down);
    el.addEventListener('pointermove', this._move);
    el.addEventListener('pointerup', this._up);
    el.addEventListener('pointercancel', this._up);
    el.addEventListener('wheel', (e) => { e.preventDefault(); e.stopPropagation(); }, { passive: false });
    this._key = (e) => {
      if (this.closed) return;
      if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); if (this.phase === 'in') this.onBack(); return; }
      if (this.phase === 'in' && this.onKey(e)) { e.preventDefault(); e.stopPropagation(); }
    };
    window.addEventListener('keydown', this._key, true);
  }
  ray(x, y) {
    this.rig.screenRay(x, y, this.R, this.raycaster.ray);
    return this.raycaster.ray;
  }
  pickAt(x, y) {
    this.ray(x, y);
    const objs = this.pickables.filter((p) => p.obj.visible && (!p.enabled || p.enabled()));
    let best = null, bd = Infinity;
    for (const p of objs) {
      const hit = this.raycaster.intersectObject(p.obj, true)[0];
      if (hit && hit.distance < bd) { bd = hit.distance; best = p; }
    }
    return best;
  }
  pickable(obj, o) { const p = { obj, ...o }; this.pickables.push(p); return p; }
  setHover(p) {
    if (p === this.hover) return;
    if (this.hover) { highlight(this.hover.obj, false); this.hover.leave?.(); }
    this.hover = p;
    if (p) { highlight(p.obj, true); p.enter?.(); this.game.audio?.play?.('hover', { volume: 0.18 }); }
    const lab = typeof p?.label === 'function' ? p.label() : p?.label;
    this.hoverLabel(p && lab ? lab : null, p);
    if (this.el) this.el.style.cursor = p ? 'pointer' : this.cursor || '';
  }
  hoverLabel(text, p) {
    if (!text) { this.label('hover', null); return; }
    const sub = typeof p?.sub === 'function' ? p.sub() : p?.sub;
    this.label('hover', { html: `${esc(text)}${sub ? `<small>${esc(sub)}</small>` : ''}`, at: p.at || p.obj, dy: p.dy ?? 0.25, cls: 'f3d-hl' });
  }
  /** a floating-word label anchored to a world point / object (null hides it) */
  label(key, o) {
    let L = this.labels.get(key);
    if (!o) { if (L) { L.el.classList.add('out'); setTimeout(() => L.el.remove(), 180); this.labels.delete(key); } return null; }
    if (!L || L.html !== o.html) {
      if (L) L.el.remove();
      const el = document.createElement('div');
      el.className = 'f3d-word ' + (o.cls || '');
      el.innerHTML = o.html;
      this.labelsEl.appendChild(el);
      L = { el, html: o.html };
      this.labels.set(key, L);
    }
    Object.assign(L, o, { el: L.el });
    this.placeLabel(L);
    return L.el;
  }
  placeLabel(L) {
    const a = L.at;
    if (!a) { L.el.style.left = (L.x ?? innerWidth / 2) + 'px'; L.el.style.top = (L.y ?? 80) + 'px'; return; }
    if (a.isObject3D) { a.updateWorldMatrix(true, false); const b = new THREE.Box3().setFromObject(a); b.getCenter(_v); _v.y = b.max.y; }
    else _v.copy(a);
    _v.y += L.dy || 0;
    const q = this.rig.worldToScreen(_v, this.R);
    L.el.style.left = Math.round(q.x + (L.dx || 0)) + 'px';
    L.el.style.top = Math.round(q.y) + 'px';
  }
  // hooks for scenes
  pointerDown() {} pointerMove() {} pointerUp() {} onKey() { return false; } onBack() { this.leave(); }
  build() {} tick() {} onIn() {} onDispose() {}

  // ---------------------------------------------------------------- Snapp
  addSnapp(x, z, rot = 0, scale = 1) {
    if (!Snapper) return null;
    try {
      const s = new Snapper({ shadows: true });
      s.root.position.set(x, 0, z); s.root.rotation.y = rot; s.root.scale.setScalar(scale);
      this.root.add(s.root);
      s.play('idle', { loop: true, fade: 0 });
      this.snapp = s; this.snappScale = scale;
      this.snappHome = rot;
      return s;
    } catch (e) { console.warn('[fossil3d] snapp', e); return null; }
  }
  snappAnchor() {
    return { getWorldPos: (p) => { const s = this.snapp; if (!s) return p.set(0, 1.5, 0); s.root.getWorldPosition(p); p.y += 1.62 * (this.snappScale || 1); return p; } };
  }
  say(text, o = {}) {
    if (!text || this.closed) return null;
    try { this.snapp?.talk?.(text); } catch { /* ignore */ }
    return this.game.say(this.snappAnchor(), text, { mood: 'normal', size: 'm', key: 'f3d_snapp', dur: Math.min(5.5, 1.8 + text.length * 0.05), ...o });
  }
  react(anim, expr) {
    const s = this.snapp;
    if (!s) return;
    try {
      if (expr) s.setExpression?.(expr, { hold: 2.4 });
      const A = s.anims, has = Array.isArray(A) ? A.includes(anim) : !!A?.[anim];
      if (anim && has) s.play(anim, { loop: false, restart: true, onDone: () => this.snapp?.play('idle', { loop: true }) });
    } catch { /* ignore */ }
  }

  // ---------------------------------------------------------------- flow
  loop(now) {
    if (this.closed) return;
    const dt = Math.min(0.05, Math.max(0, (now - this.last) / 1000));
    this.last = now;
    this.t += dt;
    const game = this.game, r = this.R;
    const RR = Math.hypot(innerWidth, innerHeight);
    try {
      if (this.phase === 'zoom') {
        const k = Math.min(1, this.t / 0.75);
        let cx = innerWidth / 2, cy = innerHeight / 2;
        if (this.from) { const q = game.rig.worldToScreen(_v.set(this.from.x, this.from.y ?? 0.3, this.from.z), r); cx = q.x; cy = q.y; }
        r.setIris(cx, cy, RR * (1 - k * k) + 1);
        if (k >= 1) {
          this.build();
          this.buildOverlay();
          game.overrideScene = this.scene;
          game.overrideRig = this.rig;
          this.phase = 'irisin'; this.t = 0;
          game.audio?.play?.('iris', { volume: 0.35 });
        }
      } else if (this.phase === 'irisin') {
        const k = Math.min(1, this.t / 0.6);
        r.setIris(innerWidth / 2, innerHeight / 2, RR * k * k);
        if (k >= 1) { r.setIris(0, 0, -1); this.phase = 'in'; this.t = 0; document.body.classList.remove('lab-trans'); this.onIn(); }
      } else if (this.phase === 'leaving') {
        const k = Math.min(1, this.t / 0.55);
        r.setIris(innerWidth / 2, innerHeight / 2, RR * (1 - k) * (1 - k) + 1);
        if (k >= 1) { this.restoreWorld(); this.phase = 'irisout'; this.t = 0; }
      } else if (this.phase === 'irisout') {
        const k = Math.min(1, this.t / 0.5);
        r.setIris(innerWidth / 2, innerHeight / 2, RR * k * k + 1);
        if (k >= 1) { r.setIris(0, 0, -1); this.finish(); return; }
      }
      if (this.scene && this.phase !== 'irisout') {
        this.time += dt;
        this.tick(dt);
        this.parts.update(dt);
        if (this.snapp) {
          // Snapp turns back to his spot after looking at things
          const want = this.snappLook ?? this.snappHome;
          let d = want - this.snapp.root.rotation.y; d = Math.atan2(Math.sin(d), Math.cos(d));
          this.snapp.root.rotation.y += d * Math.min(1, dt * 4);
          this.snapp.update(dt);
        }
        for (const L of this.labels.values()) this.placeLabel(L);
        if (this.hover && (this._hl = (this._hl || 0) + 1) % 12 === 0) { const p = this.hover, lab = typeof p.label === 'function' ? p.label() : p.label; if (lab) this.hoverLabel(lab, p); }
        this.rig.update(dt, r);
      }
    } catch (e) { console.error('[fossil3d]', e); this.abort(); return; }
    this.raf = requestAnimationFrame((t) => this.loop(t));
  }
  leave() {
    if (this.phase !== 'in') return;
    this.phase = 'leaving'; this.t = 0;
    this.setHover(null);
    this.game.audio?.play?.('iris', { volume: 0.35 });
  }
  restoreWorld() {
    const game = this.game, s = this.saved;
    game.overrideScene = null;
    game.overrideRig = null;
    game.rig.freeBounds = false;
    game.rig.goal.set(s.x, 0, s.z);
    game.rig.clampGoal?.();
    game.rig.wuppGoal = s.wupp;
    game.rig.yawGoal = s.yaw;
    this.removeOverlay();
  }
  removeOverlay() {
    window.removeEventListener('keydown', this._key, true);
    this.el?.remove(); this.el = null;
    document.body.classList.remove('lab-mode', 'home-mode', 'f3d-on', 'lab-trans');
    try { this.game.ui?.bubbles?.clear?.((b) => b.key === 'f3d_snapp'); } catch { /* ignore */ }
  }
  finish() {
    if (this.closed) return;
    this.closed = true;
    cancelAnimationFrame(this.raf);
    const game = this.game;
    game.state.paused = this.wasPaused;
    game.inputLocked = this.wasLocked || false;
    this.dispose();
    try { this.onClosed?.(); } catch (e) { console.warn('[fossil3d] closed', e); }
  }
  abort() {
    // something broke: never leave the player stuck behind an iris
    if (this.closed) return;
    try { this.game.renderer.setIris(0, 0, -1); } catch { /* ignore */ }
    if (this.game.overrideScene === this.scene) this.restoreWorld(); else this.removeOverlay();
    this.finish();
  }
  dispose() {
    try { this.onDispose(); } catch (e) { console.warn(e); }
    try { this.snapp?.dispose?.(); } catch { /* ignore */ }
    this.parts?.dispose();
    this.scene?.traverse((m) => { if (m.isMesh && m.userData.own) m.geometry?.dispose?.(); });
    this.scene = null; this.snapp = null; this.pickables = []; this.hover = null;
    for (const L of this.labels.values()) L.el.remove();
    this.labels.clear();
  }
}

// ------------------------------------------------------------------ small voxel props shared by both scenes
/** a wooden-handled brush (x along the handle, bristles at -x); FV-ish detail at scale V/2 */
export function brushModel() {
  const v = new VoxelModel();
  for (let x = 0; x <= 22; x++) for (const [y, z] of [[0, 0], [1, 0], [0, 1], [1, 1]]) v.set(x, y, z, x > 19 ? P.woodDD : tone(x, y, z, P.woodL, P.wood, 0xd8a468, 0.2, 0.2));
  for (let x = 20; x <= 21; x++) v.set(x, 2, 0, P.woodDD);
  for (let x = -3; x <= -1; x++) for (let y = -1; y <= 2; y++) for (let z = -1; z <= 2; z++) v.set(x, y, z, x === -2 ? P.brassL : P.brass);
  for (let x = -9; x <= -4; x++) for (let y = -2 + (x < -7 ? 0 : 0); y <= 3; y++) for (let z = -2; z <= 3; z++) { if ((y === -2 || y === 3) && (z === -2 || z === 3)) continue; v.set(x, y, z, x < -8 ? 0x2a1e14 : (y + z + x) % 3 === 0 ? 0x5a4632 : 0x3e3024); }
  return v;
}
/** a geologist's pick: steel head (point at -x) on a wooden handle along +y */
export function pickModel() {
  const v = new VoxelModel();
  for (let y = 0; y <= 24; y++) for (const [x, z] of [[0, 0], [1, 0], [0, 1], [1, 1]]) v.set(x, y, z, y < 3 ? P.woodDD : tone(x, y, z, P.wood, P.woodD, P.woodL, 0.2, 0.2));
  for (let x = -10; x <= 9; x++) {
    const t = x < 0 ? Math.max(0, 2 - Math.floor(-x / 4)) : Math.max(1, 2 - Math.floor(x / 5));
    for (let y = 24 - t; y <= 25 + t - (x < -6 ? 1 : 0); y++) for (let z = -1 + (t < 2 ? 1 : 0); z <= 2 - (t < 2 ? 1 : 0); z++) v.set(x, y - (x < -6 ? x + 6 : 0) * 0, z, y === 25 + t - (x < -6 ? 1 : 0) ? P.steelL : x < -7 ? P.steelL : P.steel);
  }
  for (let x = 4; x <= 9; x++) v.set(x, 26, 0, P.steelD).set(x, 26, 1, P.steelD);
  return v;
}
/** the UV fossil lamp: a boxy iron torch with a purple lens (lens at -x) */
export function lampModel() {
  const v = new VoxelModel(), G = new VoxelModel();
  for (let x = 0; x <= 14; x++) for (let y = -2; y <= 3; y++) for (let z = -2; z <= 3; z++) {
    if ((y === -2 || y === 3) && (z === -2 || z === 3)) continue;
    v.set(x, y, z, x === 4 || x === 11 ? P.ironL : y === 3 ? 0x56566a : P.iron);
  }
  for (let x = -2; x <= -1; x++) for (let y = -3; y <= 4; y++) for (let z = -3; z <= 4; z++) if (!((y === -3 || y === 4) && (z === -3 || z === 4))) v.set(x, y, z, P.brassD);
  for (let y = -2; y <= 3; y++) for (let z = -2; z <= 3; z++) G.set(-3, y, z, (y + z) % 3 === 0 ? P.uvL : P.uv);
  for (let x = 5; x <= 10; x++) v.set(x, 4, 0, P.red).set(x, 4, 1, P.red);
  v.set(7, 5, 0, P.brass).set(7, 5, 1, P.brass);
  for (let x = 2; x <= 12; x++) for (let z = -1; z <= 2; z++) v.set(x, -3, z, 0x2a2a34);
  return { v, G };
}
/** a little bone (for the condition gauge): a pair of knobby ends and a shaft; broken = split in the middle */
export function boneModel(half = 0) {
  const v = new VoxelModel();
  const put = (x, y, z, c) => { if (!half || (half < 0 ? x < 0 : x >= 0)) v.set(x, y, z, c); };
  for (let x = -6; x <= 5; x++) for (let z = 0; z <= 1; z++) for (let y = 0; y <= 1; y++) put(x, y, z, y === 1 ? P.boneL : P.bone);
  for (const ex of [-8, -7, 6, 7]) for (const dz of [-1, 2]) for (let y = 0; y <= 1; y++) { put(ex, y, dz, y ? P.boneL : P.boneD); put(ex, y, dz === -1 ? 0 : 1, y ? P.boneL : P.bone); }
  if (half) for (let z = 0; z <= 1; z++) put(half < 0 ? -1 : 0, 1, z, P.boneD);
  return v;
}
