// [reels2] Devlog reels, round 2 (vertical 1080x1920): the fish, the UI objects, the feast, beyond the pond.
// Real game footage staged in the live game through the dev hooks; captions, memes and the mix are added in post
// (scratchpad reels_tools). Driven by director.js through reels2_render.mjs (a real mouse for the UI shots:
// shots named *_ui render at 540x960 CSS, DPR 2).
import * as THREE from 'three';
import { setCam, camAt, D2R } from './director.js';
import { prep, clearDecos, stockPond, addFox, once } from './shots_promo.js';

export const SHOTS = {};
const D = window.__dir;
const cue = (c, name, o = {}) => c.sfx(name, o);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const camPath = (c, keys) => c.every((t) => setCam(c.g.rig, camAt(keys, t)));

// ------------------------------------------------------------------ cursor (a hand on a mouse: eased, bowed, trembling)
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
// keys: [{ t, to: [x, y] | sel (CSS selector) + at: [u, v] | fn: () => [x, y], move?, click?: true, press? }] (CSS px)
function cursor(c, keys, { seed = 7 } = {}) {
  const el = cursorEl(3);
  const rnd = (i) => { const x = Math.sin(i * 127.1 + seed * 311.7) * 43758.5453; return x - Math.floor(x); };
  const resolve = (k) => {
    if (k.to) return k.to;
    if (k.fn) return k.fn();
    const e = document.querySelector(k.sel);
    if (!e) { console.warn('[dir] cursor: no', k.sel); return [innerWidth * 0.5, innerHeight * 0.5]; }
    const r = e.getBoundingClientRect(), at = k.at || [0.5, 0.5];
    return [r.left + r.width * at[0], r.top + r.height * at[1]];
  };
  const P = keys.map(() => null);
  let down = false;
  c.every((t) => {
    let i = 0;
    while (i < keys.length - 1 && t >= keys[i + 1].t) i++;
    if (!P[i]) P[i] = resolve(keys[i]);
    let x, y;
    const a = keys[i], b = keys[i + 1];
    if (!b) { [x, y] = P[i]; }
    else {
      const mv = b.move ?? Math.min(0.55, (b.t - a.t) * 0.8);
      const t0 = b.t - mv;
      if (t < t0) { [x, y] = P[i]; }
      else {
        if (!P[i + 1]) P[i + 1] = resolve(b);
        const u = (t - t0) / mv;
        const e = u < 1 ? 1 - Math.pow(1 - u, 3) + Math.sin(u * Math.PI) * 0.08 * (rnd(i) - 0.3) : 1;
        const [x0, y0] = P[i], [x1, y1] = P[i + 1];
        const dx = x1 - x0, dy = y1 - y0, L = Math.hypot(dx, dy) || 1;
        const bow = Math.sin(u * Math.PI) * L * (0.06 + 0.08 * rnd(i + 3)) * (rnd(i + 5) > 0.5 ? 1 : -1);
        x = x0 + dx * e + (-dy / L) * bow;
        y = y0 + dy * e + (dx / L) * bow;
      }
    }
    x += 0.9 * (Math.sin(t * 7.3 + seed) * 0.6 + Math.sin(t * 2.1 + seed * 2) * 1.1);
    y += 0.9 * (Math.sin(t * 6.1 + seed * 3) * 0.5 + Math.sin(t * 1.7 + seed) * 0.9);
    const wantDown = keys.some((q) => q.click && t >= q.t && t < q.t + (q.press ?? 0.09));
    if (wantDown && !down) cue(c, 'mouse_click');
    down = wantDown;
    D.mouse = { x: +x.toFixed(2), y: +y.toFixed(2), down };
    el.style.transform = `translate(${(x - 0.5).toFixed(1)}px, ${(y - 0.5).toFixed(1)}px)`;
  });
  return el;
}
// world -> CSS px
function toScreen(c, x, y, z) {
  const v = new THREE.Vector3(x, y, z).project(c.g.rig.camera);
  return [(v.x * 0.5 + 0.5) * innerWidth, (-v.y * 0.5 + 0.5) * innerHeight];
}

// ------------------------------------------------------------------ staging
function quiet(c, o = {}) {
  const g = c.g;
  prep(c, o);
  c.noTalk();
  if (g.quests) g.quests.toast = () => {};
  if (g.ui) { g.ui.notify = () => null; g.ui.toast = () => null; }
}
// a deep spot of the pond: the water tile with the most water around it, near (x, z)
function pondSpot(g, x = 67, z = 34, R = 9) {
  let best = null, bs = -1;
  for (let dz = -R; dz <= R; dz++) for (let dx = -R; dx <= R; dx++) {
    const tx = Math.floor(x) + dx, tz = Math.floor(z) + dz;
    if (!g.grid.isWater(tx, tz)) continue;
    let s = 0;
    for (let j = -3; j <= 3; j++) for (let i = -3; i <= 3; i++) if (g.grid.isWater(tx + i, tz + j)) s++;
    s -= Math.hypot(dx, dz) * 0.15;
    if (s > bs) { bs = s; best = { x: tx + 0.5, z: tz + 0.5 }; }
  }
  return best;
}
// a dry, open meadow tile near (x, z)
function landSpot(g, x, z, R = 8) {
  let best = null, bd = 1e9;
  for (let dz = -R; dz <= R; dz++) for (let dx = -R; dx <= R; dx++) {
    const tx = Math.floor(x) + dx, tz = Math.floor(z) + dz;
    let ok = true;
    for (let j = -2; j <= 2 && ok; j++) for (let i = -2; i <= 2 && ok; i++) if (g.grid.isWater(tx + i, tz + j) || !g.grid.meadow[(tz + j) * g.grid.w + tx + i]) ok = false;
    if (!ok) continue;
    const d = Math.hypot(dx, dz);
    if (d < bd) { bd = d; best = { x: tx + 0.5, z: tz + 0.5 }; }
  }
  return best || { x, z };
}
function fishGenes(g, sp, o = {}) {
  const G = window.__genes;
  const gn = G.rollGenes(sp, g.mods, { luck: 0 });
  Object.assign(gn, o);
  return gn;
}
async function fishPrep() {
  window.__genes ||= await import('../../src/game/genes.js');
  window.__species ||= await import('../../src/data/species.js');
}
// adult fish of the given species / genes at (x, z), hungry or not
function addFish(g, sp, x, z, { genes = null, hunger = 0.2, heading = Math.random() * 6.28 } = {}) {
  const f = g.fish.spawn(sp, x, z, { adult: true, hunger, heading, g: genes || undefined });
  return f;
}

// ================================================================== REEL 4: THE FISH
// a. feeding: a handful of pellets lands in a crowd of hungry fish
SHOTS.f_feed = {
  dur: 5.6,
  async setup(c) {
    const g = c.g;
    await fishPrep();
    quiet(c, { hour: 10.5 });
    const P = pondSpot(g);
    console.log('[dir] pond spot', JSON.stringify(P));
    const sp = ['bluegill', 'perch', 'brook', 'sockeye', 'rainbow', 'tiger', 'mapleKoi', 'aurora'];
    for (let i = 0; i < 26; i++) {
      const a = Math.random() * 6.28, r = 0.6 + Math.random() * 2.4;
      const x = P.x + Math.cos(a) * r, z = P.z + Math.sin(a) * r;
      if (g.grid.isWater(Math.floor(x), Math.floor(z))) addFish(g, sp[i % sp.length], x, z, { hunger: 0.85 });
    }
    c.presim(1.5);
    const cam = { x: P.x, z: P.z + 0.3, y: 0, yaw: 0, pitch: 52, wupp: 0.0085 };
    camPath(c, [{ t: 0, ...cam }, { t: 5.6, ...cam, wupp: 0.0079, ease: 'linear' }]);
    const toss = (t, tx, tz, n) => c.at(t, () => g.food.throwHandful(P.x - 3.2, 2.2, P.z + 3.4, tx, tz, n, 0.5, 'pellets'));
    toss(0.5, P.x, P.z, 9);
    toss(2.4, P.x + 0.8, P.z - 0.6, 8);
    c.every((t) => { if (Math.abs(t - 1.5) < 0.02) console.log('[dir] fish', g.fish.list.length, 'pellets', g.food.pellets.length); });
  },
};

// b. the date: two fish meet (smooch), swim little loops, lay a clutch, dad fertilises, it hatches
SHOTS.f_court = {
  dur: 8.0,
  async setup(c) {
    const g = c.g;
    await fishPrep();
    quiet(c, { hour: 11 });
    g.quickEggs = true;
    const P = pondSpot(g);
    for (let i = 0; i < 10; i++) { const p = g.fish.randomWaterPoint(); if (p && Math.hypot(p.x - P.x, p.z - P.z) > 2.5) addFish(g, 'bluegill', p.x, p.z); }
    const mk = (sex, dx) => addFish(g, 'sockeye', P.x + dx, P.z, { genes: fishGenes(g, 'sockeye', { sex }), hunger: 0.1, heading: dx < 0 ? 0 : Math.PI });
    const a = mk('F', -0.75), b = mk('M', 0.75);
    for (const f of [a, b]) { f.fed = 1; f.loveT = 0; f.hunger = 0.1; }
    c.presim(0.3);
    a.state = b.state = 'court'; a.mate = b; b.mate = a; a.courtT = b.courtT = 20; a.target = b.target = null;
    c.pair = [a, b];
    let egg = null, cut = false, fert = false, hatched = false;
    c.every((t) => {
      // the date runs ~2 s instead of 7
      if (!cut && a.dateT > 0) { cut = true; a.dateT = Math.min(a.dateT, 2.2); b.dateT = Math.min(b.dateT, 2.2); console.log('[dir] smooch at', t.toFixed(2)); }
      if (!egg && g.fish.eggs.length) { egg = g.fish.eggs[g.fish.eggs.length - 1]; console.log('[dir] eggs at', t.toFixed(2), egg.count); c.eggT = t; }
      if (egg && !fert && t > c.eggT + 1.3) { fert = true; const dad = [a, b].find((f) => f.state === 'fertilize') || b; g.fish.fertilize(egg, dad); console.log('[dir] fert at', t.toFixed(2)); }
      if (egg && fert && !hatched && t > c.eggT + 2.6) { hatched = true; const born = g.fish.hatchNow(egg); console.log('[dir] hatch at', t.toFixed(2), born.length); }
    });
    // follow the pair (slow, smoothed)
    let cx = P.x, cz = P.z;
    c.every((t, dt) => {
      const [p, q] = c.pair; const mx = (p.x + q.x) / 2, mz = (p.z + q.z) / 2;
      const k = Math.min(1, (dt || 1 / 30) * 1.6); cx += (mx - cx) * k; cz += (mz - cz) * k;
      setCam(g.rig, { x: cx, z: cz + 0.15, y: 0, yaw: 0, pitch: 55, wupp: 0.0046 - t * 0.00004 });
    });
  },
};

// c. the weird ones: mutations and colour morphs together
SHOTS.f_mutants = {
  dur: 6.0,
  async setup(c) {
    const g = c.g;
    await fishPrep();
    quiet(c, { hour: 11.5 });
    const P = pondSpot(g);
    const set = [
      ['rainbow', { mut: 'galaxy' }], ['perch', { mut: 'hot' }], ['brook', { mut: 'frozen' }], ['bluegill', { mut: 'doge' }],
      ['sockeye', { morph: 'golden' }], ['tiger', { mut: 'titan' }], ['mapleKoi', { mut: 'candy' }], ['aurora', { morph: 'ghost' }],
      ['bluegill', { mut: 'zombie' }], ['perch', { mut: 'shiny' }],
    ];
    c.mut = [];
    set.forEach(([sp, o], i) => {
      const a = (i / set.length) * 6.28, r = 0.5 + (i % 3) * 0.45;
      const f = addFish(g, sp, P.x + Math.cos(a) * r, P.z + Math.sin(a) * r * 0.8, { genes: fishGenes(g, sp, o) });
      c.mut.push(f);
    });
    c.presim(1.0);
    const cam = { x: P.x, z: P.z + 0.2, y: 0, yaw: 0, pitch: 55, wupp: 0.0062 };
    camPath(c, [{ t: 0, ...cam }, { t: 6, ...cam, wupp: 0.0057, ease: 'linear' }]);
    c.every((t) => { if (Math.abs(t - 0.5) < 0.02) console.log('[dir] muts', c.mut.map((f) => f.sp.id + ':' + (f.g.mut || f.g.morph) + '@' + f.x.toFixed(1) + ',' + f.z.toFixed(1)).join(' ')); });
  },
};

// keep one UI element on screen while the rest of the HUD is hidden (the child of #ui / body that holds it)
function keepEl(el) {
  if (typeof el === 'string') el = document.querySelector(el);
  if (!el) { console.warn('[dir] keepEl: none'); return null; }
  let e = el;
  while (e.parentElement && e.parentElement.id !== 'ui' && e.parentElement !== document.body) e = e.parentElement;
  e.classList.add('vid-keep');
  return el;
}
const realWait = async (ms) => { for (let t = 0; t < ms; t += 50) await sleep(50); };

// d. the parade: one mutant at a time, the camera rides along (hard cuts in post)
SHOTS.f_parade = {
  dur: 6.4,
  async setup(c) {
    const g = c.g;
    await fishPrep();
    quiet(c, { hour: 11.5 });
    const P = pondSpot(g);
    for (let i = 0; i < 14; i++) { const p = g.fish.randomWaterPoint(); if (p) addFish(g, ['bluegill', 'perch', 'brook'][i % 3], p.x, p.z); }
    const list = [['tiger', { mut: 'titan' }], ['rainbow', { mut: 'galaxy' }], ['perch', { mut: 'hot' }], ['sockeye', { morph: 'golden' }]];
    const fs = list.map(([sp, o], i) => {
      const a = i * 1.7, x = P.x + Math.cos(a) * 1.6, z = P.z + Math.sin(a) * 1.2;
      return addFish(g, sp, x, z, { genes: fishGenes(g, sp, { ...o, size: 1.1 }) });
    });
    c.presim(1.0);
    const seg = 1.6;
    c.every((t) => {
      const i = Math.min(fs.length - 1, Math.floor(t / seg));
      const f = fs[i], u = t - i * seg;
      setCam(g.rig, { x: f.x, z: f.z + 0.1, y: 0, yaw: 0, pitch: 56, wupp: (i === 0 ? 0.0056 : 0.0042) - u * 0.00012 });
    });
    c.every((t) => { if (Math.abs(t - 0.1) < 0.02) console.log('[dir] parade', fs.map((f) => f.sp.id + ':' + (f.g.mut || f.g.morph)).join(' ')); });
  },
};

// e. the hatch ceremony: a legendary egg, three taps, a Prismatic rainbow trout
SHOTS.f_hatch_ui = {
  dur: 7.4,
  async setup(c) {
    const g = c.g;
    await fishPrep();
    quiet(c, { hour: 11 });
    const P = pondSpot(g);
    stockPond(g, 16);
    setCam(g.rig, { x: P.x, z: P.z, y: 0, yaw: 0, pitch: 50, wupp: 0.0085 });
    const G = window.__genes;
    const gn = fishGenes(g, 'rainbow', { morph: 'rainbow', mut: null, sex: 'F', size: 1.12 });
    gn.stars = G.starsFor('rainbow', gn);
    const rarity = G.rarityOf(gn.stars);
    console.log('[dir] egg stars', gn.stars, 'rarity', rarity);
    g.state.eggTray.push({ uid: 9001, species: 'rainbow', g: gn, rarity, t: 0, total: 30, mystery: false });
    c.at(0.0, () => { g.ui.tapEgg(9001); keepEl('#ceremony-root'); });
    const egg = () => { const e = document.querySelector('#ceremony-root .egg-pos'); if (!e) return [innerWidth / 2, innerHeight * 0.46]; const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height * 0.45]; };
    cursor(c, [
      { t: 0, to: [innerWidth * 0.86, innerHeight * 0.82] },
      { t: 1.35, fn: egg, move: 0.6 },
      { t: 1.5, fn: egg, move: 0.1, click: true },
      { t: 1.95, fn: () => { const [x, y] = egg(); return [x + 6, y - 4]; }, move: 0.2, click: true },
      { t: 2.4, fn: () => { const [x, y] = egg(); return [x - 4, y + 3]; }, move: 0.2, click: true },
      { t: 2.85, fn: () => { const [x, y] = egg(); return [x + 3, y + 5]; }, move: 0.2, click: true },
      { t: 3.9, to: [innerWidth * 0.8, innerHeight * 0.66], move: 0.7 },
      { t: 7.4, to: [innerWidth * 0.82, innerHeight * 0.68], move: 1.0 },
    ], { seed: 5 });
  },
};

// f. the fishscope on a galaxy rainbow trout: flip the tags
SHOTS.f_scope_ui = {
  dur: 6.0,
  async setup(c) {
    const g = c.g;
    await fishPrep();
    quiet(c, { hour: 11 });
    const P = pondSpot(g);
    stockPond(g, 14);
    const f = addFish(g, 'rainbow', P.x, P.z, { genes: fishGenes(g, 'rainbow', { mut: 'galaxy', morph: 'normal', sex: 'F', size: 1.08 }) });
    setCam(g.rig, { x: P.x, z: P.z, y: 0, yaw: 0, pitch: 50, wupp: 0.0085 });
    c.at(0.0, () => { window.__fishScope.open(g, f); keepEl('.fsc'); });
    const tag = (k) => `.fsc-call[data-k="${k}"]`;
    cursor(c, [
      { t: 0, to: [innerWidth * 0.55, innerHeight + 30] },
      { t: 1.5, sel: tag('mut'), at: [0.55, 0.55], move: 0.7 },
      { t: 1.62, sel: tag('mut'), at: [0.56, 0.55], move: 0.1, click: true },
      { t: 2.9, sel: tag('morph'), at: [0.5, 0.55], move: 0.55 },
      { t: 3.02, sel: tag('morph'), at: [0.5, 0.56], move: 0.1, click: true },
      { t: 4.2, sel: tag('sex'), at: [0.5, 0.5], move: 0.5 },
      { t: 4.32, sel: tag('sex'), at: [0.5, 0.52], move: 0.1, click: true },
      { t: 6.0, to: [innerWidth * 0.62, innerHeight * 0.4], move: 1.2 },
    ], { seed: 9 });
  },
};

// g. the field guide: the fish chapter, a flip, then the Mutations & Morphs tab
SHOTS.f_book_ui = {
  dur: 8.4,
  async setup(c) {
    const g = c.g, st = g.state;
    await fishPrep();
    quiet(c, { hour: 11 });
    const S = window.__species;
    st.discovered = S.SPECIES.map((s) => s.id).slice(0, 23);
    st.morphsSeen = ['bluegill:golden', 'perch:albino', 'rainbow:rainbow', 'brook:ghost', 'sockeye:calico', 'tiger:melanistic'];
    st.mutationsSeen = ['galaxy', 'hot', 'frozen', 'doge', 'titan', 'candy', 'shiny'];
    // no trophy chatter from Reynard while the book is open
    if (g.ui) { g.ui.foxSay = () => {}; }
    g.ui.openBook({ chapter: 'fish' });
    keepEl('.enc-ov');
    await realWait(3500);
    const tabs = () => [...document.querySelectorAll('.enc-tabs .enc-tab')];
    const tabAt = (i) => () => { const e = tabs()[i]; if (!e) return [innerWidth * 0.95, innerHeight * 0.4]; const r = e.getBoundingClientRect(); return [r.left + r.width * 0.55, r.top + r.height * 0.5]; };
    cursor(c, [
      { t: 0, to: [innerWidth * 0.7, innerHeight + 30] },
      { t: 0.9, sel: '.enc-corner-next', at: [0.45, 0.45], move: 0.6 },
      { t: 1.0, sel: '.enc-corner-next', at: [0.45, 0.45], move: 0.08, click: true },
      { t: 1.9, sel: '.enc-corner-next', at: [0.5, 0.5], move: 0.25, click: true },
      { t: 3.4, fn: tabAt(1), move: 0.5 },
      { t: 3.52, fn: tabAt(1), move: 0.1, click: true },
      { t: 5.4, sel: '.enc-corner-next', at: [0.45, 0.45], move: 0.5 },
      { t: 5.5, sel: '.enc-corner-next', at: [0.45, 0.45], move: 0.08, click: true },
      { t: 6.3, sel: '.enc-corner-next', at: [0.5, 0.5], move: 0.25, click: true },
      { t: 7.4, to: [innerWidth * 0.6, innerHeight * 0.75], move: 0.9 },
    ], { seed: 13 });
  },
};

// ================================================================== REEL 5: EVERY MENU IS A PHYSICAL OBJECT
// the pond behind the menus
function pondBack(c, { wupp = 0.0125, n = 18, hour = 10.5 } = {}) {
  const g = c.g;
  quiet(c, { hour });
  if (g.ui) g.ui.foxSay = () => {};
  const P = pondSpot(g);
  stockPond(g, n);
  setCam(g.rig, { x: P.x, z: P.z + 0.6, y: 0, yaw: 0, pitch: 46, wupp });
  return P;
}
const at = (sel, u = 0.5, v = 0.5) => ({ sel, at: [u, v] });

// a. the quest log: Reynard shoves the notebook in, the pen ticks two steps, DONE!
SHOTS.u_ql_ui = {
  dur: 6.6,
  async setup(c) {
    const g = c.g;
    pondBack(c);
    const QL = g.ui.ensureQuestLog();
    const v0 = g.quests.view();
    const V = (k) => { const v = JSON.parse(JSON.stringify(v0)); for (let i = 0; i < k; i++) if (v[0].steps[i]) v[0].steps[i].done = true; return v; };
    console.log('[dir] quest', v0[0]?.id, v0[0]?.title, (v0[0]?.steps || []).map((s) => s.text).join(' | '));
    c.at(0.0, () => { QL.open(); const e = document.querySelector('.qn-pg'); if (e) keepEl(e); });
    c.every(() => { const e = document.querySelector('.qn-pg'); if (e && !c._qk) { keepEl(e); c._qk = 1; } });
    c.at(3.0, () => QL.set(V(1)));
    c.at(3.9, () => QL.set(V(2)));
    c.at(4.8, () => QL.complete(v0[0].id));
    cursor(c, [
      { t: 0, to: [innerWidth + 30, innerHeight * 0.55] },
      { t: 2.6, to: [innerWidth * 0.78, innerHeight * 0.36], move: 0.8 },
      { t: 3.7, to: [innerWidth * 0.8, innerHeight * 0.4], move: 0.5 },
      { t: 6.6, to: [innerWidth * 0.84, innerHeight * 0.44], move: 1.2 },
    ], { seed: 21 });
  },
};

// b. the pocket watch: hover (it swings, a paper tag drops), tap the crown (speed 2x, 3x)
SHOTS.u_watch_ui = {
  dur: 4.6,
  async setup(c) {
    const g = c.g;
    pondBack(c);
    c.noUI(false);
    await realWait(1500);
    cursor(c, [
      { t: 0, to: [innerWidth * 0.5, innerHeight * 0.45] },
      { t: 0.9, ...at('.bclock-cv', 0.5, 0.55), move: 0.7 },
      { t: 2.5, ...at('.bclock-cv', 0.5, 0.42), move: 0.3, click: true },
      { t: 3.4, ...at('.bclock-cv', 0.52, 0.42), move: 0.2, click: true },
      { t: 4.6, ...at('.bclock-cv', 0.56, 0.5), move: 0.8 },
    ], { seed: 23 });
  },
};

// c. the blueprint sheet: the hanging skin tags over a parcel
SHOTS.u_bp_ui = {
  dur: 4.6,
  async setup(c) {
    const g = c.g;
    const P0 = pondBack(c, { wupp: 0.0095 });
    const L = landSpot(g, P0.x, P0.z + 5);
    console.log('[dir] land', JSON.stringify(L));
    setCam(g.rig, { x: L.x, z: L.z + 0.3, y: 0, yaw: 0, pitch: 46, wupp: 0.0085 });
    c.noUI(false);
    g.state.inventory = { ...(g.state.inventory || {}), rs_icecream: 1, shovelshed: 1, mailbox: 2 };
    g.ui.bpForce = { tab: 'inv', select: { kind: 'build', type: 'rs_icecream', free: true } };
    g.ui.blueprint.enter();
    g.ui.bpForce = null;
    await realWait(2000);
    const tag = (k) => `.skp-float .skp-tag[data-skin="${k}"]`;
    console.log('[dir] tags', document.querySelectorAll('.skp-tag').length);
    cursor(c, [
      { t: 0, to: [innerWidth * 0.5, innerHeight * 0.52] },
      { t: 0.3, to: [innerWidth * 0.5, innerHeight * 0.53], move: 0.2 },
      { t: 1.0, sel: tag('classic'), at: [0.55, 0.6], move: 0.6 },
      { t: 1.4, sel: tag('forest'), at: [0.5, 0.6], move: 0.3 },
      { t: 1.55, sel: tag('forest'), at: [0.52, 0.6], move: 0.1, click: true },
      { t: 2.6, sel: tag('berry'), at: [0.45, 0.62], move: 0.35 },
      { t: 2.75, sel: tag('berry'), at: [0.46, 0.6], move: 0.1, click: true },
      { t: 4.6, to: [innerWidth * 0.62, innerHeight * 0.4], move: 1.0 },
    ], { seed: 25 });
  },
};

// d. Snapp's lab bench: pick a find from the crate, put it on display
SHOTS.u_bench_ui = {
  dur: 4.6,
  async setup(c) {
    const g = c.g;
    pondBack(c);
    g.digsite.debugUnlock(4);
    g.digsite.debugFinds(6, false);
    const LB = await import('../../src/ui/dig/LabBench.js');
    window.__bench = LB.openLabBench(g.digsite, { tab: 'bench' });
    await realWait(1200);
    const el = document.querySelector('.lb-box') || document.querySelector('.lb-top');
    if (el) keepEl(el);
    console.log('[dir] specs', document.querySelectorAll('.lb-spec').length);
    const cvp = (u, v) => () => { const e = document.querySelector('.lb-cv'); if (!e) return [innerWidth * 0.6, innerHeight * 0.5]; const r = e.getBoundingClientRect(); return [r.left + r.width * u, r.top + r.height * v]; };
    const keys = [
      { t: 0, to: [innerWidth * 0.2, innerHeight + 30] },
      { t: 0.8, ...at('.lb-spec:nth-child(2)', 0.4, 0.5), move: 0.6 },
      { t: 0.9, ...at('.lb-spec:nth-child(2)', 0.4, 0.5), move: 0.08, click: true },
      { t: 1.5, fn: cvp(0.42, 0.45), move: 0.45 },
      { t: 1.6, fn: cvp(0.42, 0.45), move: 0.08, click: true, press: 2.6 },
    ];
    for (let i = 0; i < 18; i++) { const k = i / 17; keys.push({ t: 1.75 + i * 0.14, fn: cvp(0.4 + 0.2 * k + (i % 2 ? 0.05 : -0.05), 0.42 + 0.14 * Math.sin(k * 6) * 0.5 + (i % 4 < 2 ? 0.03 : -0.03)), move: 0.13 }); }
    keys.push({ t: 4.6, fn: cvp(0.8, 0.9), move: 0.4 });
    cursor(c, keys, { seed: 27 });
  },
};

// e. the mine board: the crew, then the lunch pails, the machines
SHOTS.u_mine_ui = {
  dur: 4.6,
  async setup(c) {
    const g = c.g, st = g.state, M = g.mining;
    pondBack(c);
    for (const id of ['r_mine_survey', 'r_mine_mine', 'r_mine_pick', 'r_mine_helmet', 'r_mine_lunch']) if (!st.research.includes(id)) { st.research.push(id); g.emit('research', { id }); }
    if (!st.zones.includes('quarry')) st.zones.push('quarry');
    try { g.zones.rebuild(); } catch (e) { console.warn('[dir] zones', e); }
    g.refreshMods?.();
    M.buildMine(); M.S.mine.buildT = 0.01;
    c.presim(1.0);
    for (let i = 0; i < 3; i++) M.hire();
    c.presim(2.0);
    st.coins = 5000;
    M.ui.openMine('crew');
    await realWait(1200);
    keepEl('.fsm-wrap');
    const tab = (k) => `.fsm-tab[data-t="${k}"]`;
    console.log('[dir] mine tabs', [...document.querySelectorAll('.fsm-tab')].map((e) => e.dataset.t).join(','));
    cursor(c, [
      { t: 0, to: [innerWidth * 0.85, innerHeight + 30] },
      { t: 1.2, ...at(tab('lunch')), move: 0.7 },
      { t: 1.32, ...at(tab('lunch')), move: 0.08, click: true },
      { t: 2.5, ...at(tab('machines')), move: 0.4 },
      { t: 2.62, ...at(tab('machines')), move: 0.08, click: true },
      { t: 3.6, ...at(tab('crew')), move: 0.4 },
      { t: 3.72, ...at(tab('crew')), move: 0.08, click: true },
      { t: 4.6, to: [innerWidth * 0.6, innerHeight * 0.62], move: 0.7 },
    ], { seed: 29 });
  },
};

// f. the food tray: pick a bag off the shelf, throw a scoop into the pond
SHOTS.u_tray_ui = {
  dur: 5.0,
  async setup(c) {
    const g = c.g, st = g.state;
    const P = pondBack(c, { wupp: 0.0105, n: 22 });
    for (const f of g.fish.list) f.hunger = 0.8;
    g.unlockFeature('feed', { quiet: true });
    st.food = { ...(st.food || {}), pellets: 30, flakes: 22, worms: 14, krill: 9, blueberry: 6, carrot: 4 };
    if (g.foodStore?.inv) Object.assign(g.foodStore.inv, { pellets: 30, flakes: 22, worms: 14, krill: 9, blueberry: 6, carrot: 4 });
    g.setTool({ kind: 'feed' });
    c.noUI(false);
    for (let i = 0; i < 20; i++) { g.ui.syncFoodPicker?.(); await sleep(60); }
    const fp = document.querySelector('.fp-shelf') || document.querySelector('.fp-items');
    console.log('[dir] fp items', [...document.querySelectorAll('.fp-item')].map((e) => e.dataset.id + ':' + e.className.replace('fp-item', '').trim()).join(','), JSON.stringify(g.foodStore.inv), g.foodStore.selected);
    const water = () => toScreen(c, P.x - 0.2, 0, P.z - 0.1);
    const water2 = () => toScreen(c, P.x + 0.5, 0, P.z + 0.2);
    cursor(c, [
      { t: 0, to: [innerWidth * 0.5, innerHeight * 0.55] },
      { t: 0.8, ...at('.fp-item[data-id="pellets"]', 0.5, 0.5), move: 0.6 },
      { t: 0.92, ...at('.fp-item[data-id="pellets"]', 0.5, 0.5), move: 0.08, click: true },
      { t: 2.2, fn: water, move: 0.7 },
      { t: 2.32, fn: water, move: 0.08, click: true },
      { t: 3.1, fn: water2, move: 0.35 },
      { t: 3.22, fn: water2, move: 0.08, click: true },
      { t: 5.0, fn: () => { const [x, y] = water2(); return [x + 40, y - 60]; }, move: 1.2 },
    ], { seed: 31 });
  },
};

// g. the camera pad: hold zoom, turn the view
SHOTS.u_cam_ui = {
  dur: 4.4,
  async setup(c) {
    const g = c.g;
    pondBack(c, { wupp: 0.02 });
    keepEl('.campad');
    cursor(c, [
      { t: 0, to: [innerWidth * 0.5, innerHeight * 0.5] },
      { t: 0.8, ...at('.campad .zin'), move: 0.7 },
      { t: 0.9, ...at('.campad .zin'), move: 0.08, click: true, press: 0.5 },
      { t: 2.5, ...at('.campad .rr'), move: 0.5 },
      { t: 2.62, ...at('.campad .rr'), move: 0.08, click: true },
      { t: 4.4, to: [innerWidth * 0.55, innerHeight * 0.6], move: 1.0 },
    ], { seed: 33 });
  },
};

// h. the dig game: brush the dirt off a find
SHOTS.u_dig_ui = {
  dur: 5.2,
  async setup(c) {
    const g = c.g;
    pondBack(c);
    const DG = await import('../../src/ui/dig/DigGame.js');
    window.__dig = DG.openDigGame(g, { find: 'ammonite', siteName: 'The Bluff', has: () => true, tip: 'Brush gently!', onDone() {} });
    await realWait(1500);
    keepEl('.dg-wrap');
    const cv = () => { const e = document.querySelector('.dg-cv'); const r = e.getBoundingClientRect(); return r; };
    const p = (u, v) => () => { const r = cv(); return [r.left + r.width * u, r.top + r.height * v]; };
    const keys = [{ t: 0, to: [innerWidth * 0.85, innerHeight * 0.85] }, { t: 0.8, fn: p(0.4, 0.45), move: 0.7 }, { t: 0.9, fn: p(0.4, 0.45), move: 0.08, click: true, press: 3.6 }];
    for (let i = 0; i < 26; i++) {
      const k = i / 25, u = 0.4 + 0.16 * k + (i % 2 ? 0.045 : -0.045), v = 0.45 + 0.08 * Math.sin(k * 5.5) + (i % 4 < 2 ? 0.02 : -0.02);
      keys.push({ t: 1.0 + i * 0.135, fn: p(u, v), move: 0.13 });
    }
    keys.push({ t: 5.2, fn: p(0.75, 0.82), move: 0.6 });
    cursor(c, keys, { seed: 35 });
  },
};

// i. the wardrobe mirror (rendered landscape, the mirror is cropped out in post): try on two outfits
SHOTS.u_wd_land = {
  dur: 5.0,
  async setup(c) {
    const g = c.g, st = g.state;
    quiet(c, { hour: 11 });
    if (g.ui) g.ui.foxSay = () => {};
    const A = await import('../../src/data/achievements.js');
    st.achievements = [...new Set([...(st.achievements || []), ...A.ACHIEVEMENTS.map((a) => a.id)])];
    g.homePC.enterHouse();
    await realWait(5500);
    g.homePC.openWardrobe();
    await realWait(8000);
    c.noUI(false);
    const hang = (i) => `.wd-hanger:nth-child(${i})`;
    console.log('[dir] mirror', JSON.stringify(document.querySelector('.wd-mirror')?.getBoundingClientRect()));
    cursor(c, [
      { t: 0, to: [innerWidth * 0.62, innerHeight * 0.85] },
      { t: 0.8, ...at(hang(9), 0.5, 0.45), move: 0.7 },
      { t: 0.92, ...at(hang(9), 0.5, 0.45), move: 0.08, click: true },
      { t: 2.5, ...at(hang(5), 0.5, 0.45), move: 0.5 },
      { t: 2.62, ...at(hang(5), 0.5, 0.45), move: 0.08, click: true },
      { t: 5.0, to: [innerWidth * 0.5, innerHeight * 0.75], move: 1.4 },
    ], { seed: 37 });
  },
};

// ================================================================== REEL 6: THE BEARS MUST EAT
import { bearParade } from './shots_promo.js';
// the 5 PM rush: bears out of the trail, at the shore, eating (simulated ahead)
function feast(c, { day = 9, sim = 9 } = {}) {
  const g = c.g;
  stockPond(g, 38);
  clearDecos(g, 56, 36, 82, 60);
  g.state.day = day; g.wave = g.bears.planWave(day);
  g.state.hour = 16.95; g.startRush();
  for (const b of g.bears.list) b.t = Math.min(b.t ?? 0, 0.2 + Math.random());
  c.presim(1.6);
  for (const b of g.bears.list) if (b.state === 'commute') b.trailD = Math.max(b.trailD, g.bears.trailTotal - 2);
  c.presim(sim);
}
// keep the feast HUD (icons, the choice card) while the rest of the HUD stays hidden
function keepFeastUI(c) {
  c.every(() => {
    for (const s of ['.fe-icons', '.fe-card', '.fe-choices', '.fe-timing', '.fe-strip']) { const e = document.querySelector(s); if (e) keepEl(e); }
  });
}

// a. 5 PM: here they come
SHOTS.e_march = {
  dur: 4.0,
  async setup(c) {
    const g = c.g;
    quiet(c, { hour: 17.1 });
    stockPond(g, 24);
    clearDecos(g, 56, 14, 90, 70);
    const bs = bearParade(c, { x: 71, z0: 19.0, speed: 1.15, n: 9 });
    c.presim(0.3);
    // the camera walks with the parade: it follows the bears' centre (smoothed), drifting in a touch
    let cz = null;
    c.every((t, dt) => {
      const zs = bs.map((b) => b.z).sort((a, b) => a - b);
      const mid = (zs[0] + zs[zs.length - 1]) / 2 + 0.25;
      cz = cz == null ? mid : cz + (mid - cz) * Math.min(1, (dt || 1 / 30) * 2.5);

      setCam(g.rig, { x: 71, z: cz, y: 0.7, yaw: 0.06 - t * 0.01, pitch: 28, wupp: 0.0156 - t * 0.0002 });
    });
  },
};

// b. the feast at the shore
SHOTS.e_feast = {
  dur: 4.0,
  async setup(c) {
    const g = c.g;
    quiet(c, { hour: 17.5 });
    feast(c);
    camPath(c, [
      { t: 0, x: 68.0, z: 34.8, y: 0.3, yaw: -0.45, pitch: 36, wupp: 0.0118 },
      { t: 4.0, x: 68.3, z: 34.8, y: 0.3, yaw: -0.2, pitch: 33, wupp: 0.0106, ease: 'linear' },
    ]);
  },
};

// c. they pay: Reynard counts it (coins from the bears at the shore)
SHOTS.e_coins = {
  dur: 3.6,
  async setup(c) {
    const g = c.g;
    quiet(c, { hour: 17.6 });
    feast(c);
    const fox = addFox(c, 69.6, 38.9, { ry: -0.15, anim: 'count_coins' });
    fox.setExpression('greedy', { hold: 9 });
    const vis = () => g.bears.list.filter((b) => b.visible && Math.abs(b.x - 68) < 5 && Math.abs(b.z - 35) < 4);
    for (const [t, k, amt] of [[0.2, 0, 22], [0.8, 1, 30], [1.4, 2, 41], [2.0, 3, 18], [2.6, 4, 26]]) c.at(t, () => { const b = vis()[k] || g.bears.list[k]; if (b) g.earn(amt, b); });
    for (const t of [0.4, 1.1, 1.8, 2.5]) c.at(t, () => g.particles.coins(69.6, 1.9, 38.9, 12));
    c.at(1.6, () => fox.play('greedy', { fade: 0.15 }));
    camPath(c, [
      { t: 0, x: 69.3, z: 38.3, y: 0.9, yaw: -0.25, pitch: 16, wupp: 0.0098 },
      { t: 3.6, x: 69.6, z: 38.9, y: 1.05, yaw: -0.1, pitch: 12, wupp: 0.0064, ease: 'smooth' },
    ]);
  },
};

// d. a feast event, played for real: Karen wants a refund; the cursor says no
function eventShot(id, choice, { dur, seed, card = 11.0 }) {
  return {
    dur,
    async setup(c) {
      const g = c.g;
      prep(c, { hour: 17.5 });
      if (g.ui) g.ui.foxSay = () => {};
      feast(c, { sim: 7 });
      keepFeastUI(c);
      const F = g.feast;
      let inst = null;
      for (let k = 0; k < 4 && !inst; k++) { try { inst = F.raise(id); } catch (e) { console.warn('[dir] raise', e); } if (!inst) c.presim(1); }
      console.log('[dir] raised', id, !!inst, inst?.actor?.name || '', inst?.actor ? [inst.actor.x?.toFixed(1), inst.actor.z?.toFixed(1)].join(',') : '');
      const A = inst?.actor || { x: 68, z: 35 };
      const cam0 = { x: A.x, z: A.z + 0.6, y: 0.4, yaw: -0.15, pitch: 32, wupp: 0.0128 };
      c.focused = false;
      c.every((t) => { if (!c.focused) setCam(g.rig, { ...cam0, wupp: cam0.wupp - t * 0.0004 }); });
      let seenCard = false;
      c.every((t) => {
        const card = document.querySelector('.fe-choice');
        if (card && !seenCard) { seenCard = true; c.cardT = t; console.log('[dir] card at', t.toFixed(2)); }
      });
      const icon = () => { const e = document.querySelector('.fe-ico .fe-badge') || document.querySelector('.fe-ico'); if (!e) return toScreen(c, A.x, 1.6, A.z); const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; };
      const ch = () => { const e = document.querySelector(`.fe-choice[data-id="${choice}"]`); if (!e) return [innerWidth * 0.5, innerHeight * 0.7]; const r = e.getBoundingClientRect(); return [r.left + r.width * 0.45, r.top + r.height * 0.5]; };
      const P = (c.p.plan || {});
      const tIcon = P.icon ?? 1.6, tCard = P.card ?? card;
      c.at(tIcon + 0.02, () => { c.focused = true; });
      cursor(c, [
        { t: 0, to: [innerWidth * 0.82, innerHeight * 0.86] },
        { t: tIcon - 0.1, fn: icon, move: 0.8 },
        { t: tIcon, fn: icon, move: 0.08, click: true },
        { t: tIcon + 1.0, to: [innerWidth * 0.86, innerHeight * 0.8], move: 0.8 },
        { t: tCard + 0.9, fn: ch, move: 0.8 },
        { t: tCard + 1.05, fn: ch, move: 0.1, click: true },
        { t: dur, to: [innerWidth * 0.9, innerHeight * 0.84], move: 1.2 },
      ], { seed });
      // fallback: the icon click must focus the event (the real click goes to the icon)
      c.at(tIcon + 0.4, () => { if (inst && !F.focusInst && F.focus) { console.log('[dir] focus fallback'); try { F.focus(inst); } catch (e) { console.warn(e); } } });
    },
  };
}
SHOTS.e_karen_ui = eventShot('karen', 'refuse', { dur: 22, seed: 41, card: 12.9 });
SHOTS.e_choke_ui = eventShot('choking', 'medic', { dur: 16, seed: 43, card: 5.6 });

// e. the restaurant menu: tonight's rating, then the reviews (written by the bears of a real feast)
SHOTS.e_menu_ui = {
  dur: 5.6,
  async setup(c) {
    const g = c.g;
    prep(c, { hour: 17.5 });
    c.noTalk();
    feast(c, { sim: 26 });
    console.log('[dir] reviews', g.state.reviews.length, JSON.stringify(g.state.reviews.slice(0, 4).map((r) => [r.stars, r.text])));
    setCam(g.rig, { x: 68, z: 35.4, y: 0.3, yaw: -0.3, pitch: 34, wupp: 0.012 });
    g.ui.openMenu();
    await realWait(2500);
    const root = document.querySelector('.rm-book') || document.querySelector('.rm-tabs');
    if (root) keepEl(root);
    console.log('[dir] menu tabs', [...document.querySelectorAll('.rm-tab')].map((e) => e.dataset.sec).join(','));
    cursor(c, [
      { t: 0, to: [innerWidth * 0.8, innerHeight * 0.9] },
      { t: 1.5, sel: '.rm-tab[data-sec="reviews"]', at: [0.5, 0.5], move: 0.8 },
      { t: 1.62, sel: '.rm-tab[data-sec="reviews"]', at: [0.5, 0.5], move: 0.08, click: true },
      { t: 3.2, to: [innerWidth * 0.7, innerHeight * 0.6], move: 0.8 },
      { t: 5.6, to: [innerWidth * 0.72, innerHeight * 0.64], move: 1.0 },
    ], { seed: 45 });
  },
};

// ================================================================== REEL 7: BEYOND THE POND
// the game's own cutscenes play out (their camera, their cards); we only start them
function hideSkip() {
  if (document.getElementById('r2-noskip')) return;
  const st = document.createElement('style');
  st.id = 'r2-noskip';
  st.textContent = '.cut-skip, .cs-skip, .skipbtn, [class*="skip"] button, button[class*="skip"], .ffbtn { opacity: 0 !important; }';
  document.head.appendChild(st);
}
// a hand that taps through the dialogue (a tap types the rest of a line, the next moves on)
function tapper(c, t0, t1, every, { seed = 61, at: [u, v] = [0.62, 0.8] } = {}) {
  const keys = [{ t: 0, to: [innerWidth * (u + 0.25), innerHeight * (v + 0.12)] }];
  let k = 0;
  for (let t = t0; t < t1; t += every) {
    const j = Math.sin(k * 2.3 + seed) * 0.03, jy = Math.cos(k * 1.7 + seed) * 0.02;
    keys.push({ t: t - 0.12, to: [innerWidth * (u + j), innerHeight * (v + jy)], move: k ? 0.3 : 0.8 });
    keys.push({ t, to: [innerWidth * (u + j), innerHeight * (v + jy)], move: 0.06, click: true });
    k++;
  }
  keys.push({ t: t1 + 1.5, to: [innerWidth * (u + 0.2), innerHeight * (v + 0.08)], move: 1.0 });
  cursor(c, keys, { seed });
}
// a. Bonebed Bluff: the title card, Prof. Snapp brushing the wall, DON'T. MOVE.
SHOTS.x_arrival = {
  dur: 22,
  async setup(c) {
    const g = c.g;
    prep(c, { hour: 11 });
    if (g.ui) g.ui.foxSay = () => {};
    g.digsite.debugUnlock(4);
    c.presim(0.5);
    c.noUI(false);
    hideSkip();
    c.at(0.05, () => { g.digsite.S.arrived = false; g.digsite.playArrival(); });
    tapper(c, 7.6, 21, 1.75, { seed: 61 });
  },
};
// b. the Primordial Vial: one drop into the pond, something very old wakes up
SHOTS.x_vial = {
  dur: 20,
  async setup(c) {
    const g = c.g;
    prep(c, { hour: 11 });
    if (g.ui) g.ui.foxSay = () => {};
    stockPond(g, 16);
    g.digsite.debugUnlock(4);
    c.presim(0.5);
    c.noUI(false);
    hideSkip();
    c.at(0.05, () => { const f = g.digsite.debugAncient('sturgeon'); console.log('[dir] vial fish', f?.sp?.id, f?.x?.toFixed?.(1), f?.z?.toFixed?.(1)); });
    tapper(c, 2.6, 19, 1.75, { seed: 63 });
  },
};
// c. the quarry: the Bear Mine and its hard-hat crew
SHOTS.x_mine = {
  dur: 4.5,
  async setup(c) {
    const g = c.g, st = g.state, M = g.mining;
    quiet(c, { hour: 12.5 });
    for (const id of ['r_mine_survey', 'r_mine_mine', 'r_mine_pick', 'r_mine_helmet', 'r_mine_lunch']) if (!st.research.includes(id)) { st.research.push(id); g.emit('research', { id }); }
    if (!st.zones.includes('quarry')) st.zones.push('quarry');
    try { g.zones.rebuild(); } catch (e) { console.warn('[dir] zones', e); }
    g.refreshMods?.();
    M.buildMine(); M.S.mine.buildT = 0.01;
    c.presim(1.0);
    for (let i = 0; i < 3; i++) M.hire();
    c.presim(12);
    camPath(c, [
      { t: 0, x: 49.5, z: 13.6, y: 5, yaw: 0.12, pitch: 34, wupp: 0.0092 },
      { t: 4.5, x: 49.5, z: 13.2, y: 5, yaw: -0.04, pitch: 36, wupp: 0.0082, ease: 'linear' },
    ]);
  },
};
// d. diving: under the pond, the kelp farms
SHOTS.x_dive = {
  dur: 8,
  async setup(c) {
    const g = c.g;
    prep(c, { hour: 11 });
    g.dive.debugUnlock(); g.dive.debugFarms();
    g.dive.debugEnter();
    await realWait(3000);
    c.noUI(false);
    hideSkip();
    c.presim(1);
  },
};
// e. the lab: Reynard's hut opens into the secret lab (the room framed taller for a phone)
SHOTS.x_lab = {
  dur: 16,
  async setup(c) {
    const g = c.g;
    prep(c, { hour: 10.5 });
    c.noUI(false);
    hideSkip();
    c.at(0.05, () => g.lab.open());
    c.every((t) => {
      const L = g.lab, R = L?.rig;
      if (!R || !L.active || L.state === 'zoom') return;
      if (!c._w0) { c._w0 = R.wuppGoal; console.log('[dir] lab wupp', R.wuppGoal, 'at', t.toFixed(2), L.state); }
      R.wuppGoal = c._w0 * 0.62;
    });
  },
};
// f. research: the lab tree, a click starts a project
SHOTS.x_tree_ui = {
  dur: 6.0,
  async setup(c) {
    const g = c.g;
    pondBack(c);
    c.noUI(false);
    g.state.coins = 3000;
    g.ui.openLab();
    await realWait(4000);
    c.every((t) => { if (Math.abs(t - 2.0) < 0.02) console.log('[dir] nodes', [...document.querySelectorAll('.lt-node')].map((e) => e.dataset.id + (e.className.includes('lock') ? '(L)' : '')).join(' '), 'go', !!document.querySelector('.lt-go')); });
    cursor(c, [
      { t: 0, to: [innerWidth * 0.85, innerHeight * 0.95] },
      { t: 0.9, sel: '.lt-app', at: [0.5, 0.45], move: 0.7 },
      { t: 1.0, sel: '.lt-app', at: [0.5, 0.45], move: 0.08, click: true },
      { t: 2.5, sel: '.lt-node', at: [0.5, 0.5], move: 0.6 },
      { t: 2.6, sel: '.lt-node', at: [0.5, 0.5], move: 0.08, click: true },
      { t: 3.8, sel: '.lt-go', at: [0.5, 0.5], move: 0.6 },
      { t: 3.9, sel: '.lt-go', at: [0.5, 0.5], move: 0.08, click: true },
      { t: 6.0, to: [innerWidth * 0.6, innerHeight * 0.7], move: 1.0 },
    ], { seed: 51 });
  },
};
// g. the classroom: Prof. Reynard teaches genes (landscape; cropped in post)
SHOTS.x_class_land = {
  dur: 16,
  async setup(c) {
    const g = c.g;
    prep(c, { hour: 10.5 });
    c.noUI(false);
    hideSkip();
    c.at(0.05, () => { g.lessons.playClass('breeding'); });
    tapper(c, 6.0, 15, 1.8, { seed: 65, at: [0.7, 0.86] });
  },
};
