// [reels] Devlog reels (vertical 1080x1920): the painted buildings' pixel outline, the skins, the working
// beavers. Real game footage staged in the live game; captions, cursor, memes and the mix are added in post
// (scratchpad reels_tools). Driven by director.js through reels_render.mjs (a real mouse for the UI shots).
import * as THREE from 'three';
import { setCam, camAt, D2R } from './director.js';
import { prep, clearDecos } from './shots_promo.js';

export const SHOTS = {};
const D = window.__dir;

// ------------------------------------------------------------------ staging helpers
async function artOn(on) { const A = await import('../../src/core/artPixel.js'); A.ART.on = on; return A.ART; }

function hut(g) { const h = g.world.hut.position; return { x: Math.round(h.x), z: Math.round(h.z) }; }

// place `type` on the first free tile near (x, z) (clears trees, bushes and clutter round it first)
function placeNear(g, type, x, z, o = {}) {
  const S = g.structures;
  for (let rr = 0; rr <= 4; rr++) for (let a = -rr; a <= rr; a++) for (let b = -rr; b <= rr; b++) {
    if (Math.max(Math.abs(a), Math.abs(b)) !== rr) continue;
    const tx = x + a, tz = z + b;
    for (let ex = -1; ex <= 2; ex++) for (let ez = -1; ez <= 2; ez++) { try { g.beavers?.clearInstant?.(tx + ex, tz + ez); } catch { /* */ } if (g.world.hasClutter?.(tx + ex, tz + ez)) g.world.removeClutter(tx + ex, tz + ez); }
    const c = S.canPlace(type, tx, tz);
    if (!(c === true || c?.ok)) continue;
    const s = S.place(type, tx, tz, { instant: true, free: true, skin: o.skin || null });
    if (s) { if (o.seed != null) { s.seed = o.seed; S.buildMesh(s); } return s; }
  }
  console.warn('[dir] noplace', type, x, z);
  return null;
}

// wait (real time, before the clock starts) until every structure shows its painted model
async function paintedReady(list, ms = 60000) {
  const t0 = Date.now();
  while (Date.now() - t0 < ms) {
    if (list.every((s) => !s || s.obj?.userData?.painted)) return true;
    await new Promise((r) => setTimeout(r, 250));
  }
  console.warn('[dir] painted not ready', list.filter((s) => s && !s.obj?.userData?.painted).map((s) => s.type).join(','));
  return false;
}

// the town: one layout used by every reel (tile offsets from the cottage), rows of shops facing the camera with
// a gravel walk in front of each row
export const TOWN = [
  // row 1: the three skinned heroes in the middle
  ['beaverbar', -7, 5], ['rs_souvenir', -4, 5], ['mailbox', -1, 5], ['rs_icecream', 1, 5], ['shovelshed', 4, 5], ['rs_ticket', 8, 5], ['rs_photo', 11, 5],
  // row 2
  ['rs_sauna', -8, 9], ['umbrellatable', -4, 9], ['lantern', -2, 9], ['bbq', 0, 9], ['picnictable', 3, 9], ['tikitorch', 6, 9], ['feedsilo', 8, 9], ['watchtower', 11, 9],
  // row 3
  ['woodgarage', -8, 13], ['firepit', -4, 13], ['greenhouse', -1, 13], ['jukebox', 3, 13], ['rs_lockers', 6, 13], ['stringlights', 9, 13], ['buglamp', 12, 13],
  // dressing
  ['gnome', -6, 7], ['birdbath', 7, 7], ['flag', -3, 11], ['pinwheel', 2, 11], ['stonelantern', 10, 11], ['planterbox', 5, 11], ['tikitorch', -6, 11],
];
const WALKS = [[6, -9, 13], [10, -9, 13], [14, -9, 13]]; // [dz, dx0, dx1]: gravel walks in front of each row
async function buildTown(c, { only = null, swap = {}, skins = {}, skip = [] } = {}) {
  const g = c.g, h = hut(g);
  clearDecos(g, h.x - 10, h.z + 3, h.x + 14, h.z + 15);
  const out = {}, all = [];
  for (const [t0, dx, dz] of TOWN) {
    const t = swap[t0] || t0;
    if ((only && !only.includes(t0)) || skip.includes(t0)) continue;
    const s = placeNear(g, t, h.x + dx, h.z + dz, { seed: 3, skin: skins[t0] || null });
    all.push(s);
    if (!out[t0]) out[t0] = s;
  }
  if (!only) for (const [dz, x0, x1] of WALKS) for (let x = h.x + x0; x <= h.x + x1; x++) if (!g.paths.canPaint(x, h.z + dz, 2)) g.paths.set(x, h.z + dz, 2, { quiet: true });
  try { g.paths.rebuild?.(); } catch (e) { console.warn('[dir] paths', e); }
  await paintedReady(all);
  out.all = all;
  out.h = h;
  return out;
}

// ------------------------------------------------------------------ probe: positions + stills
SHOTS.probe = {
  dur: 14 / 30,
  async setup(c) {
    const g = c.g;
    prep(c, { hour: 12 });
    c.noTalk();
    const T = await buildTown(c);
    const h = T.h;
    const rec = {};
    for (const [k, s] of Object.entries(T)) if (s?.type) rec[k] = [s.x - h.x, s.z - h.z];
    console.log('[dir] hut', JSON.stringify(h), 'town', JSON.stringify(rec));
    const ic = T.rs_icecream, sh = T.shovelshed;
    const W = { x: h.x + 2, z: h.z + 9.5, y: 0, yaw: 0, pitch: 44, wupp: 0.026 };
    const V = [
      [12, W], [15.5, W], [17, W], [18, W], [19, W], [20.5, W], [22, W],
      [12, { ...W, wupp: 0.038, z: h.z + 8 }],
      [12, { x: ic.x + 0.5, z: ic.z + 0.4, y: 0.3, yaw: 0, pitch: 40, wupp: 0.0045 }],
      [12, { x: sh.x + 0.5, z: sh.z + 0.4, y: 0.3, yaw: 0, pitch: 40, wupp: 0.0045 }],
      [20.5, { x: ic.x + 0.5, z: ic.z + 0.4, y: 0.3, yaw: 0, pitch: 40, wupp: 0.0045 }],
      [20.5, { x: sh.x + 0.5, z: sh.z + 0.4, y: 0.3, yaw: 0, pitch: 40, wupp: 0.0045 }],
      [16.5, { x: ic.x + 0.5, z: ic.z + 0.4, y: 0.3, yaw: 0, pitch: 40, wupp: 0.0045 }],
      [16.5, { ...W, wupp: 0.018, z: h.z + 7 }],
    ];
    c.every((t) => { const i = Math.min(V.length - 1, Math.round(t * 30)); const [hr, v] = V[i]; c.hour = hr; c.phase = hr >= 16.9 ? 'night' : 'day'; setCam(g.rig, v); });
  },
};

// hire a staff beaver and put it to work at s (the ice cream cart's @worker spot); presim until it is there
async function staffAt(c, s, { seed = 4242, sim = 14 } = {}) {
  const g = c.g;
  const { rollBeaver } = await import('../../src/data/staffGen.js');
  const rec = g.staff.hire(rollBeaver({ seed, quality: 0.6 }), { x: s.x + 1.2, z: s.z + 1.6 });
  const ok = g.staff.assign(rec.id, s);
  for (let t = 0; t < sim; t += 1 / 30) { g.state.hour = c.hour; if (c.phase) g.state.phase = c.phase; g.update(1 / 30); }
  const ws = g.staff.workersAt(s);
  console.log('[dir] staff', ok, 'workers', ws.length, JSON.stringify(ws.map((b) => [+(b.x - s.x).toFixed(2), +(b.z - s.z).toFixed(2)])));
  return rec;
}

// the shed's '@vendor' beaver runs its own act loop from an unseeded start: take over its animation so a shot
// can say what he does when (D.vendorPlan = [[t0, anim], ...] in shot seconds)
async function vendorControl(c, plan) {
  const { BeaverChibi } = await import('../../src/entities/beaverChibi.js');
  const P = BeaverChibi.prototype;
  if (!P.__vidPlay) {
    P.__vidPlay = P.play;
    P.play = function (n, o = {}) {
      if (this.root?.name === 'paintedVendor') { (window.__vendors ||= new Set()).add(this); if (D.vendorPlan && !o.__vid) return this; }
      return P.__vidPlay.call(this, n, o);
    };
  }
  D.vendorPlan = plan;
  let cur = '';
  c.every((t) => {
    if (!D.vendorPlan) return;
    let a = D.vendorPlan[0][1];
    for (const [t0, n] of D.vendorPlan) if (t >= t0) a = n;
    if (a === cur) return;
    for (const r of window.__vendors || []) { try { P.__vidPlay.call(r, a, { fade: cur ? 0.2 : 0, __vid: true, restart: true }); } catch { /* */ } }
    if ((window.__vendors || new Set()).size) cur = a;
  });
}

// common staging: the town, no HUD / chatter, the cart's staff beaver at work, the art pass on/off
async function stage(c, { hour = 12, art = true, staff = true, town = {}, vendor = null, phase = null } = {}) {
  const g = c.g;
  if (phase === 'day') g.startRush = () => {}; // held at a late hour in the day phase: no 5 PM rush
  prep(c, { hour, phase });
  c.noTalk();
  if (g.quests) g.quests.toast = () => {}; // no quest / errand toasts over the footage
  if (vendor) await vendorControl(c, vendor);
  const T = await buildTown(c, town);
  if (staff && T.rs_icecream) await staffAt(c, T.rs_icecream);
  await artOn(art);
  for (let t = 0; t < 1.0; t += 1 / 30) { g.state.hour = c.hour; if (c.phase) g.state.phase = c.phase; g.update(1 / 30); }
  for (let i = 0; i < 12; i++) await new Promise((r) => setTimeout(r, 60)); // a few real frames: the sky settles on the hour
  return T;
}
// camera on a 1x1 building (its front, the walk below it)
const onB = (s, o = {}) => ({ x: s.x + 0.5 + (o.dx || 0), z: s.z + 0.4 + (o.dz || 0), y: o.y ?? 0.3, yaw: o.yaw ?? 0, pitch: o.pitch ?? 40, wupp: o.wupp ?? 0.0045 });
const camPath = (c, keys) => c.every((t) => setCam(c.g.rig, camAt(keys, t)));
// world -> device px of the frame (for post overlays), logged as D.meta[key]
function mark(c, key, pts) {
  const g = c.g, cam = g.rig.camera, v = new THREE.Vector3();
  const dpr = window.devicePixelRatio || 1;
  const out = pts.map(([x, y, z]) => { v.set(x, y, z).project(cam); return [Math.round((v.x * 0.5 + 0.5) * innerWidth * dpr), Math.round((-v.y * 0.5 + 0.5) * innerHeight * dpr)]; });
  (D.meta ||= {})[key] = out;
  return out;
}
// an ext cue for the mix (my own post sounds) / an event marker for the edit
const cue = (c, name, o = {}) => c.sfx(name, o);

// ------------------------------------------------------------------ the cursor (UI shots)
// A pixel arrow drawn in the page (so the screenshot has it) that drives the REAL mouse (reels_render.mjs moves
// Playwright's mouse to D.mouse each frame: :hover, pointerenter, click all fire for real). Moves like a hand:
// curved, eased, a little overshoot and correction, slow drift while it hovers and a pause before a click.
const ARROW = [
  'X...........', 'XX..........', 'XwX.........', 'XwwX........', 'XwwwX.......', 'XwwwwX......', 'XwwwwwX.....', 'XwwwwwwX....',
  'XwwwwwwwX...', 'XwwwwwwwwX..', 'XwwwwwwwwwX.', 'XwwwwwwXXXXX', 'XwwwXwwX....', 'XwwX.XwwX...', 'XwX..XwwX...', 'XX....XwwX..',
  'X.....XwwX..', '.......XwwX.', '.......XXX..',
];
function cursorEl(px = 3) {
  const dpr = window.devicePixelRatio || 1;
  const cv = document.createElement('canvas');
  cv.width = 12 * px; cv.height = 19 * px;
  const g2 = cv.getContext('2d');
  ARROW.forEach((row, y) => [...row].forEach((ch, x) => { if (ch === '.') return; g2.fillStyle = ch === 'X' ? '#000' : '#fff'; g2.fillRect(x * px, y * px, px, px); }));
  Object.assign(cv.style, { position: 'fixed', left: '0', top: '0', width: (12 * px) / dpr + 'px', height: (19 * px) / dpr + 'px', imageRendering: 'pixelated', zIndex: 2147483600, pointerEvents: 'none', willChange: 'transform' });
  document.getElementById('vid-ov').appendChild(cv);
  return cv;
}
// keys: [{ t, to: [x, y] | sel (CSS selector) + at: [u, v], hold?, click?: true }] in shot seconds / CSS px
function cursor(c, keys, { seed = 7 } = {}) {
  const el = cursorEl(3);
  const rnd = (i) => { const x = Math.sin(i * 127.1 + seed * 311.7) * 43758.5453; return x - Math.floor(x); };
  const resolve = (k) => {
    if (k.to) return k.to;
    const e = document.querySelector(k.sel);
    if (!e) { console.warn('[dir] cursor: no', k.sel); return [innerWidth * 0.5, innerHeight * 0.5]; }
    const r = e.getBoundingClientRect(), at = k.at || [0.5, 0.5];
    return [r.left + r.width * at[0], r.top + r.height * at[1]];
  };
  const P = keys.map(() => null);
  let down = false;
  c.every((t) => {
    // segment: from key i (resolved when we leave it) to key i+1 (resolved when the move starts)
    let i = 0;
    while (i < keys.length - 1 && t >= keys[i + 1].t) i++;
    if (!P[i]) P[i] = resolve(keys[i]);
    let x, y;
    const a = keys[i], b = keys[i + 1];
    if (!b) { [x, y] = P[i]; }
    else {
      const mv = b.move ?? Math.min(0.55, (b.t - a.t) * 0.8); // the move takes the end of the gap; it rests first
      const t0 = b.t - mv;
      if (t < t0) { [x, y] = P[i]; }
      else {
        if (!P[i + 1]) P[i + 1] = resolve(b);
        const u = (t - t0) / mv;
        // eased, with an overshoot that settles back (a hand stopping on a target)
        const e = u < 1 ? 1 - Math.pow(1 - u, 3) + Math.sin(u * Math.PI) * 0.08 * (rnd(i) - 0.3) : 1;
        const [x0, y0] = P[i], [x1, y1] = P[i + 1];
        const dx = x1 - x0, dy = y1 - y0, L = Math.hypot(dx, dy) || 1;
        const bow = Math.sin(u * Math.PI) * L * (0.06 + 0.08 * rnd(i + 3)) * (rnd(i + 5) > 0.5 ? 1 : -1); // a curved stroke
        x = x0 + dx * e + (-dy / L) * bow;
        y = y0 + dy * e + (dx / L) * bow;
      }
    }
    // hand tremor: always a little, more while resting
    const k = 0.9;
    x += k * (Math.sin(t * 7.3 + seed) * 0.6 + Math.sin(t * 2.1 + seed * 2) * 1.1);
    y += k * (Math.sin(t * 6.1 + seed * 3) * 0.5 + Math.sin(t * 1.7 + seed) * 0.9);
    const wantDown = keys.some((q) => q.click && t >= q.t && t < q.t + (q.press ?? 0.09));
    if (wantDown && !down) cue(c, 'mouse_click');
    down = wantDown;
    D.mouse = { x: +x.toFixed(2), y: +y.toFixed(2), down };
    el.style.transform = `translate(${(x - 0.5).toFixed(1)}px, ${(y - 0.5).toFixed(1)}px)`;
  });
  return el;
}

// ================================================================== REEL 1: the outline
// the cart: old look, the switch, then toggled on and off
SHOTS.r1_cart = {
  dur: 6.4,
  async setup(c) {
    const T = await stage(c, { hour: 12, art: false });
    const ic = T.rs_icecream;
    const A = await artOn(false);
    // [t, on]: the reveal at 2.5, then flicked on / off (each a debug-key press)
    const TOG = [[2.5, 1], [3.55, 0], [3.85, 1], [4.15, 0], [4.45, 1], [4.75, 0], [5.05, 1]];
    for (const [t, on] of TOG) c.at(t, () => { A.on = !!on; cue(c, on ? 'art_on' : 'art_off'); });
    camPath(c, [{ t: 0, ...onB(ic, { wupp: 0.0046, dz: 0.05 }) }, { t: 6.4, ...onB(ic, { wupp: 0.0040, dz: 0.0, yaw: 0.04 }), ease: 'linear' }]);
  },
};
// the shed (its beaver hammering): old, then new
SHOTS.r1_shed = {
  dur: 3.6,
  async setup(c) {
    const T = await stage(c, { hour: 12, art: false, vendor: [[0, 'hammer']] });
    const sh = T.shovelshed;
    const A = await artOn(false);
    c.at(1.0, () => { A.on = true; cue(c, 'art_on'); });
    camPath(c, [{ t: 0, ...onB(sh, { wupp: 0.0046, dx: 0.12 }) }, { t: 3.6, ...onB(sh, { wupp: 0.0041, dx: 0.12, yaw: -0.04 }), ease: 'linear' }]);
  },
};
// the mailbox: old, new, and then we just... stay
SHOTS.r1_mail = {
  dur: 4.6,
  async setup(c) {
    const T = await stage(c, { hour: 12, art: false });
    const mb = T.mailbox;
    const A = await artOn(false);
    c.at(0.9, () => { A.on = true; cue(c, 'art_on'); });
    camPath(c, [{ t: 0, ...onB(mb, { wupp: 0.0042, y: 0.25 }) }, { t: 4.6, ...onB(mb, { wupp: 0.0039, y: 0.25 }), ease: 'linear' }]);
  },
};
// pull out from the cart to the whole town
SHOTS.r1_pull = {
  dur: 7.4,
  async setup(c) {
    const T = await stage(c, { hour: 14.5, art: true });
    const ic = T.rs_icecream, h = T.h;
    camPath(c, [
      { t: 0, ...onB(ic, { wupp: 0.0042 }) },
      { t: 0.5, ...onB(ic, { wupp: 0.0041 }), ease: 'linear' },
      { t: 4.2, x: h.x + 2.0, z: h.z + 9.2, y: 0, yaw: 0.0, pitch: 46, wupp: 0.024, ease: 'smooth' },
      { t: 7.4, x: h.x + 2.0, z: h.z + 9.0, y: 0, yaw: 0.03, pitch: 46, wupp: 0.0225, ease: 'linear' },
    ]);
  },
};

// ================================================================== REEL 2: skins
// the cart flips classic -> forest -> berry
SHOTS.r2_flip = {
  dur: 4.6,
  async setup(c) {
    const T = await stage(c, { hour: 12 });
    const ic = T.rs_icecream, S = c.g.structures;
    for (const [t, k] of [[1.0, 'forest'], [1.95, 'berry'], [3.6, 'classic']]) c.at(t, () => { S.setSkin(ic, k); cue(c, 'skin_' + k); });
    camPath(c, [{ t: 0, ...onB(ic, { wupp: 0.0044 }) }, { t: 4.6, ...onB(ic, { wupp: 0.0041, yaw: 0.03 }), ease: 'linear' }]);
  },
};
// the build menu: the hanging skin tags over the cart's parcel, a hand that can't decide
SHOTS.r2_menu = {
  dur: 7.0,
  async setup(c) {
    const g = c.g;
    const T = await stage(c, { hour: 12 });
    c.noUI(false);
    for (let i = 0; i < 60; i++) await new Promise((r) => setTimeout(r, 70));
    const ic = T.rs_icecream;
    g.state.inventory = { ...(g.state.inventory || {}), rs_icecream: 1, shovelshed: 1, mailbox: 2 };
    setCam(g.rig, { x: ic.x + 0.5, z: ic.z + 0.7, y: 0, yaw: 0, pitch: 44, wupp: 0.0075 });
    g.ui.bpForce = { tab: 'inv', select: { kind: 'build', type: 'rs_icecream', free: true } };
    g.ui.blueprint.enter();
    g.ui.bpForce = null;
    for (let i = 0; i < 40; i++) await new Promise((r) => setTimeout(r, 50)); // let the sheet slide in (real time, before the clock)
    camPath(c, [{ t: 0, x: ic.x + 0.5, z: ic.z + 0.7, y: 0, yaw: 0, pitch: 44, wupp: 0.0075 }, { t: 7, x: ic.x + 0.5, z: ic.z + 0.7, y: 0, yaw: 0, pitch: 44, wupp: 0.0072, ease: 'linear' }]);
    const tag = (k) => `.skp-float .skp-tag[data-skin="${k}"]`;
    cursor(c, [
      { t: 0, to: [innerWidth + 30, innerHeight * 0.62] },
      { t: 0.9, sel: tag('classic'), at: [0.55, 0.62], move: 0.75 },
      { t: 1.65, sel: tag('forest'), at: [0.5, 0.6], move: 0.3 },
      { t: 2.6, sel: tag('berry'), at: [0.45, 0.62], move: 0.32 },
      { t: 3.55, sel: tag('forest'), at: [0.52, 0.58], move: 0.36 },
      { t: 4.15, sel: tag('forest'), at: [0.54, 0.6], move: 0.2, click: true },
      { t: 5.3, to: [innerWidth * 0.62, innerHeight * 0.36], move: 0.7 },
      { t: 7.0, to: [innerWidth * 0.6, innerHeight * 0.34], move: 1.0 },
    ], { seed: 3 });
  },
};
// the placed shed's card: click a tag, the shed changes on the spot
SHOTS.r2_card = {
  dur: 6.2,
  async setup(c) {
    const g = c.g;
    const T = await stage(c, { hour: 12, vendor: [[0, 'hammer'], [3.2, 'sweep']] });
    c.noUI(false);
    for (let i = 0; i < 60; i++) await new Promise((r) => setTimeout(r, 70));
    const sh = T.shovelshed;
    setCam(g.rig, onB(sh, { wupp: 0.0060, dz: -0.75, y: 0.3 }));
    g.buildMove.openCard(sh);
    for (let i = 0; i < 20; i++) await new Promise((r) => setTimeout(r, 50));
    camPath(c, [{ t: 0, ...onB(sh, { wupp: 0.0060, dz: -0.75 }) }, { t: 6.2, ...onB(sh, { wupp: 0.0058, dz: -0.75 }), ease: 'linear' }]);
    const tag = (k) => `.skp-row .skp-tag[data-skin="${k}"]`;
    cursor(c, [
      { t: 0, to: [innerWidth * 0.86, innerHeight * 0.8] },
      { t: 1.1, sel: tag('forest'), at: [0.5, 0.62], move: 0.8 },
      { t: 1.35, sel: tag('forest'), at: [0.52, 0.6], move: 0.15, click: true },
      { t: 2.9, sel: tag('berry'), at: [0.5, 0.62], move: 0.4 },
      { t: 3.3, sel: tag('berry'), at: [0.5, 0.6], move: 0.12, click: true },
      { t: 4.6, to: [innerWidth * 0.82, innerHeight * 0.5], move: 0.8 },
      { t: 6.2, to: [innerWidth * 0.84, innerHeight * 0.52], move: 1.0 },
    ], { seed: 11 });
  },
};
// the mailbox flips through all three
SHOTS.r2_mail = {
  dur: 3.0,
  async setup(c) {
    const T = await stage(c, { hour: 12 });
    const mb = T.mailbox, S = c.g.structures;
    for (const [t, k] of [[0.55, 'forest'], [1.2, 'berry'], [1.85, 'classic'], [2.5, 'berry']]) c.at(t, () => { S.setSkin(mb, k); cue(c, 'skin_' + k); });
    camPath(c, [{ t: 0, ...onB(mb, { wupp: 0.0041, y: 0.25 }) }, { t: 3, ...onB(mb, { wupp: 0.0039, y: 0.25 }), ease: 'linear' }]);
  },
};
// three carts in a row, one per skin
SHOTS.r2_row = {
  dur: 6.4,
  async setup(c) {
    const g = c.g;
    const T = await stage(c, { hour: 13, staff: false, town: { skip: ['mailbox', 'rs_icecream', 'shovelshed'] } });
    const h = T.h;
    const row = [['classic', 0], ['forest', 1], ['berry', 2]].map(([k, dx]) => placeNear(g, 'rs_icecream', h.x + dx, h.z + 5, { seed: 3, skin: k }));
    await paintedReady(row);
    c.presim(0.3);
    const [L, M, R] = row;
    console.log('[dir] row', JSON.stringify(row.map((s) => s && [s.skin, s.x - h.x, s.z - h.z])));
    const cx = (L.x + R.x) / 2 + 0.5;
    camPath(c, [{ t: 0, x: cx, z: M.z + 0.5, y: 0.35, yaw: 0, pitch: 42, wupp: 0.0094 }, { t: 6.4, x: cx, z: M.z + 0.48, y: 0.35, yaw: 0, pitch: 42, wupp: 0.0088, ease: 'linear' }]);
    c.at(0.0, () => mark(c, 'row0', row.map((s) => [s.x + 0.5, 1.5, s.z + 0.5])));
    c.at(6.3, () => mark(c, 'row1', row.map((s) => [s.x + 0.5, 1.5, s.z + 0.5])));
  },
};

// ================================================================== REEL 3: the beavers
// the shed guy: hammering, then sweeping, then tidying
SHOTS.r3_shed = {
  dur: 7.6,
  async setup(c) {
    const T = await stage(c, { hour: 11.5, vendor: [[0, 'hammer'], [3.4, 'sweep'], [5.6, 'pickup'], [6.8, 'hammer']] });
    const sh = T.shovelshed;
    camPath(c, [{ t: 0, ...onB(sh, { wupp: 0.0038, dx: 0.24, dz: 0.12, y: 0.32 }) }, { t: 7.6, ...onB(sh, { wupp: 0.0034, dx: 0.26, dz: 0.12, y: 0.32, yaw: -0.05 }), ease: 'linear' }]);
  },
};
// the ice cream cart's hired beaver at work
SHOTS.r3_scoop = {
  dur: 6.0,
  async setup(c) {
    const T = await stage(c, { hour: 12 });
    const ic = T.rs_icecream;
    camPath(c, [{ t: 0, ...onB(ic, { wupp: 0.0031, dz: -0.08, y: 0.5 }) }, { t: 6, ...onB(ic, { wupp: 0.0029, dz: -0.08, y: 0.5, yaw: 0.04 }), ease: 'linear' }]);
  },
};
// little life on the shed: the smoke from the stove pipe, the vane, the sign swinging
SHOTS.r3_smoke = {
  dur: 3.6,
  async setup(c) {
    const T = await stage(c, { hour: 12.5, vendor: [[0, 'hammer']] });
    const sh = T.shovelshed;
    camPath(c, [{ t: 0, ...onB(sh, { wupp: 0.0026, dx: -0.12, dz: -0.3, y: 1.05, yaw: 0.45, pitch: 30 }) }, { t: 3.6, ...onB(sh, { wupp: 0.0024, dx: -0.12, dz: -0.3, y: 1.1, yaw: 0.38, pitch: 30 }), ease: 'linear' }]);
  },
};
// the grindstone turning beside the shed guy (he stands a step further out so the wheel shows)
SHOTS.r3_grind = {
  dur: 3.6,
  async setup(c) {
    const T = await stage(c, { hour: 12.5, vendor: [[0, 'pickup'], [1.2, 'hammer']] });
    const sh = T.shovelshed;
    c.every(() => { for (const r of window.__vendors || []) { if (!r.__moved) { r.root.position.x += 0.2; r.root.position.z += 0.12; r.__moved = true; } } });
    camPath(c, [{ t: 0, ...onB(sh, { wupp: 0.0026, dx: 0.3, dz: -0.05, y: 0.3, yaw: -0.65, pitch: 32 }) }, { t: 3.6, ...onB(sh, { wupp: 0.0024, dx: 0.3, dz: -0.05, y: 0.3, yaw: -0.58, pitch: 32 }), ease: 'linear' }]);
  },
};
// timelapse into the night on the cart: the beaver clocks out, the bulbs come on
SHOTS.r3_night = {
  dur: 7.0,
  async setup(c) {
    const T = await stage(c, { hour: 16.95, phase: 'day' });
    const ic = T.rs_icecream;
    c.at(1.5, () => { c.phase = 'night'; });
    c.every((t) => { const u = Math.min(1, Math.max(0, (t - 0.3) / 5.2)); c.hour = 16.95 + (20.7 - 16.95) * (u * u * (3 - 2 * u)); });
    camPath(c, [{ t: 0, ...onB(ic, { wupp: 0.0052, dz: 0.12 }) }, { t: 7, ...onB(ic, { wupp: 0.0046, dz: 0.12 }), ease: 'linear' }]);
    c.every((t) => { if (Math.abs((t * 30) % 15) < 0.01) { const r = c.g.staff.S.list[0]; console.log('[dir] t', t.toFixed(1), 'hour', c.g.state.hour.toFixed(2), c.g.state.phase, r?.agent ? [+(r.agent.x - ic.x).toFixed(2), r.agent.sx?.st] : '-', 'night', c.g.sky?.state?.night?.toFixed(2)); } });
  },
};

SHOTS.probe_grind = {
  dur: 6 / 30,
  async setup(c) {
    const T = await stage(c, { hour: 12.5, vendor: [[0, 'hammer']] });
    const sh = T.shovelshed;
    const V = [
      onB(sh, { wupp: 0.0030, dx: 0.25, dz: 0.0, y: 0.35, yaw: -0.6, pitch: 34 }),
      onB(sh, { wupp: 0.0030, dx: 0.30, dz: -0.1, y: 0.35, yaw: -0.9, pitch: 30 }),
      onB(sh, { wupp: 0.0026, dx: 0.30, dz: -0.1, y: 0.3, yaw: -1.2, pitch: 30 }),
      onB(sh, { wupp: 0.0030, dx: -0.1, dz: -0.2, y: 0.7, yaw: 0.6, pitch: 36 }),
      onB(sh, { wupp: 0.0034, dx: 0.0, dz: -0.1, y: 0.6, yaw: -0.3, pitch: 40 }),
      onB(sh, { wupp: 0.0030, dx: 0.30, dz: -0.1, y: 0.35, yaw: -0.9, pitch: 30 }),
    ];
    c.every((t) => { const i = Math.min(V.length - 1, Math.round(t * 30)); setCam(c.g.rig, V[i]); });
  },
};
SHOTS.probe_clockout = {
  dur: 7.0,
  async setup(c) {
    const T = await stage(c, { hour: 16.6 });
    const ic = T.rs_icecream;
    c.every((t) => { if (t >= 1.0) { const u = Math.min(1, (t - 1.0) / 4.5); c.hour = 16.95 + (20.4 - 16.95) * (u * u * (3 - 2 * u)); c.phase = 'night'; } });
    camPath(c, [{ t: 0, ...onB(ic, { wupp: 0.0062, dz: 0.3 }) }, { t: 7, ...onB(ic, { wupp: 0.0056, dz: 0.3 }), ease: 'linear' }]);
    c.every((t) => { if (Math.abs(t * 30 % 15) < 0.01) { const ws = c.g.staff.list?.length; const b = [...(c.g.staff.rigs || [])][0]; const r = c.g.staff.S.list[0]; console.log('[dir] t', t.toFixed(1), 'hour', c.g.state.hour.toFixed(2), c.g.state.phase, r?.agent ? [+(r.agent.x - ic.x).toFixed(2), +(r.agent.z - ic.z).toFixed(2), r.agent.sx?.st] : 'noagent', 'night', c.g.sky?.state?.night?.toFixed(2)); } });
  },
};
