// Page-side scene scripts for tools/promo/steam/shoot.mjs. Each scene: { url, size, steps: [{ run(g, P, ctx), wait, shot | rec }] }.
// `run` stages through the game's own systems; shoot.mjs then screenshots or records.
import * as P from './play.js';

const AUTOSTART = '?autostart=new&notut=1';
const ctx = {};
const nextFrame = () => new Promise((r) => requestAnimationFrame(() => r()));
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function view(g, x, z, wupp, instant = true) {
  const R = g.rig;
  R.follow = null;
  R.lookAt(x, z, instant);
  if (wupp) { R.wupp = R.wuppGoal = wupp; }
  if (instant) { R.target.copy(R.goal); }
}

// no toasts / trophies / errands over the shots (keepNotify: the research GIF wants its 'Research done!')
function quiet(g, { keepNotify = false } = {}) {
  if (g.quests) g.quests.silentToasts = true;
  if (g.ui && !g.ui.__steamQuiet) {
    g.ui.__steamQuiet = true;
    g.ui.toast = () => {};
    if (!keepNotify) { g.ui.notify = () => {}; g.notify = () => {}; }
  }
}
async function openZone(g, id) {
  const { ZONE_BY_ID } = await import('/src/data/zones.js');
  const Z = ZONE_BY_ID[id];
  if (Z && !g.zones.isOpen(id)) await g.zones.reveal(Z, null, { quiet: true });
}

// the home pond, dressed with the game's own structures and a mixed school of fish
async function homePond(g, { fish = 30, more = true } = {}) {
  g.state.coins = 2480;
  P.dress(g, [['lilypad', 5, { skip: 3 }], ['duckweed', 3, { skip: 5 }], ['cattail', 4, { skip: 2 }], ['reeds', 4, { skip: 3 }], ['feeder', 2, { skip: 6 }], ['canoe', 1, { skip: 4 }],
    ['flowers', 6, { min: 7, skip: 2 }], ['fern', 4, { min: 7, skip: 3 }], ['bench', 2, { min: 8, skip: 5 }], ['lantern', 3, { min: 8, skip: 4 }],
    ...(more ? [['berries', 3, { min: 9, skip: 3 }], ['umbrellatable', 2, { min: 9, skip: 3 }], ['tikitorch', 2, { min: 8, skip: 6 }], ['stringlights', 2, { min: 9, skip: 2 }], ['hatchery', 1, { min: 8 }]] : [])]);
  P.fish(g, fish);
  const c = P.pond(g);
  ctx.pond = c;
  return c;
}

export const SCENES = {
  // ---- the pond: a screenshot and the feeding GIF
  pond: { url: AUTOSTART, size: [1920, 1080], steps: [
    { async run(g) { const c = await homePond(g, { fish: 36 }); view(g, c.cx + 0.5, c.cz + 1.5, 0.034); return c.tiles.length; }, wait: 4000, shot: 'ss_pond' },
  ] },
  feedgif: { url: AUTOSTART, size: [1280, 720], steps: [
    { async run(g) { quiet(g); const c = await homePond(g, { fish: 30, more: false }); view(g, c.cx + 0.5, c.cz + 2.2, 0.028); return c.tiles.length; }, wait: 3000 },
    { rec: { name: 'gif_feed', frames: 48, fps: 12, clip: [332, 96, 616, 348], each: true } },
  ] },
  // ---- screenshots (1920 x 1080, the game's own HUD)
  feast: { url: AUTOSTART, size: [1920, 1080], steps: [
    { async run(g) { quiet(g); await homePond(g, { fish: 40 }); g.wave = g.bears.planWave(9); if (g.feast?.st) g.feast.st.autoCam = false; return { wave: g.wave.bears.length }; }, wait: 1500 },
    { run(g) { g.startRush(); return { phase: g.state.phase }; }, wait: 4000 },
    { run(g) { try { g.cine.endIntro(); } catch (e) { return 'ERR ' + e.message; } window.__step(14); const c = ctx.pond; view(g, c.cx + 0.5, c.cz + 1.5, 0.036); return window.__step(0.1); }, wait: 5000, shot: 'ss_feast_a' },
    { run() { return window.__step(8); }, wait: 4000, shot: 'ss_feast_b' },
    { run() { return window.__step(8); }, wait: 4000, shot: 'ss_feast_c' },
  ] },
  scope: { url: AUTOSTART, size: [1920, 1080], steps: [
    { async run(g) { quiet(g); const c = await homePond(g, { fish: 26 }); const f = g.fish.spawn('rainbow', c.cx + 0.5, c.cz + 0.5, { adult: true }); f.g.morph = 'golden'; f.name = 'Goldie'; f.speed = 0; ctx.f = f; return f.sp.id; }, wait: 1500 },
    { run(g) { const f = ctx.f, c = ctx.pond; f.x = c.cx + 0.5; f.z = c.cz + 0.5; window.__fishScope.open(g, f); return 1; }, wait: 8000, shot: 'ss_scope' },
  ] },
  lab: { url: AUTOSTART, size: [1920, 1080], steps: [
    { async run(g) { quiet(g); await homePond(g, { fish: 10, more: false }); await P.unlock(g, ['pond', 'breed', 'beaver', 'garden', 'panfish']); g.ui.openLab(); return 1; }, wait: 9000, shot: 'ss_lab' },
  ] },
  ebuy: { url: AUTOSTART, size: [1920, 1080], steps: [
    { run(g) { quiet(g); g.state.coins = 2480; g.ui.openEBuy(); return 1; }, wait: 9000 },
    { run() { const b = document.querySelector('.ebuy-host .eb-boot'); b?.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true })); return !!b; }, wait: 6000, shot: 'ss_ebuy' },
  ] },
  dig: { url: AUTOSTART, size: [1920, 1080], steps: [
    { async run(g) { quiet(g); await openZone(g, 'bonebed'); g.digsite.debugUnlock(4); g.digsite.focusBluff(); return 1; }, wait: 8000, shot: 'ss_dig_bluff' },
    { run(g) { quiet(g); return g.digsite.debugDig('ammonite')?.id; }, wait: 9000, shot: 'ss_dig' },
  ] },
  dive: { url: AUTOSTART, size: [1920, 1080], steps: [
    { run(g) { quiet(g); g.dive.debugUnlock(); return g.dive.debugEnter(); }, wait: 8000 },
    { run(g) { return g.dive.debugFarms(); }, wait: 8000, shot: 'ss_dive' },
  ] },
  factory: { url: AUTOSTART, size: [1920, 1080], steps: [
    { async run(g) {
      quiet(g); g.state.coins = 99000;
      await openZone(g, 'quarry');
      await P.unlock(g, ['industry']);
      const m = g.mining, out = { mine: m.buildMine() };
      if (m.S.mine.buildT != null) { m.S.mine.buildT = 0.01; }
      window.__step(1);
      out.hire = [m.hire(), m.hire(), m.hire()].map((x) => x?.ok);
      for (const id of ['drill', 'rail', 'excavator']) out[id] = m.buildMachine(id)?.ok;
      for (const v of (m.veins || []).slice(0, 6)) m.toggleMark(v, true);
      view(g, 48, 14.6, 0.03);
      return out; }, wait: 2000 },
    { run() { return window.__step(10); }, wait: 6000, shot: 'ss_factory' },
  ] },
  classroom: { url: AUTOSTART, size: [1920, 1080], steps: [
    { async run(g) { quiet(g); const { Classroom } = await import('/src/game/Classroom.js'); g.classroom ||= new Classroom(g); g.classroom.lesson('pondlife'); return 1; }, wait: 60000, shot: 'ss_class_a' },
    { wait: 25000, shot: 'ss_class_b' },
    { wait: 25000, shot: 'ss_class_c' },
  ] },
  title: { url: '', size: [1920, 1080], ready: "document.querySelector('.tm-btn')", boot: 12000, steps: [
    { wait: 45000, shot: 'ss_title' },
  ] },

  // ---- GIF recordings (1280 x 720, a 616 x 348 window, 12 fps)
  breedgif: { url: AUTOSTART, size: [1280, 720], steps: [
    { async run(g) {
      quiet(g); const c = await homePond(g, { fish: 10, more: false });
      // a pair of bluegill, well fed and in the mood, side by side in the middle of the pond
      const a = g.fish.spawn('bluegill', c.cx + 0.2, c.cz + 0.5, { adult: true }), b = g.fish.spawn('bluegill', c.cx + 0.9, c.cz + 0.6, { adult: true });
      a.g.sex = 'f'; b.g.sex = 'm';
      for (const f of [a, b]) { f.fed = 1; f.loveT = 0; f.hunger = 0; }
      ctx.pair = [a, b];
      view(g, c.cx + 0.55, c.cz + 0.9, 0.02);
      return [a.g.sex, b.g.sex]; }, wait: 2000 },
    { rec: { name: 'gif_breed', frames: 72, fps: 12, clip: [332, 140, 616, 348], each: true } },
  ] },
  leapgif: { url: AUTOSTART, size: [1280, 720], steps: [
    { async run(g) { quiet(g); const c = await homePond(g, { fish: 30, more: false }); view(g, c.cx + 0.5, c.cz + 2.2, 0.022); return 1; }, wait: 3000 },
    { rec: { name: 'gif_leap', frames: 48, fps: 12, clip: [332, 96, 616, 348], each: true } },
  ] },
  scopegif: { url: AUTOSTART, size: [1280, 720], steps: [
    { async run(g) { quiet(g); await homePond(g, { fish: 22, more: false }); return 1; }, wait: 2500 },
    { rec: { name: 'gif_scope', frames: 48, fps: 12, clip: [0, 0, 1280, 720], each: true } },
  ] },
  researchgif: { url: AUTOSTART, size: [1280, 720], steps: [
    { async run(g) { quiet(g, { keepNotify: true }); await homePond(g, { fish: 10, more: false }); g.state.coins = 9000; ctx.R = (await import('/src/data/research.js')).RESEARCH; g.ui.openLab(); return 1; }, wait: 9000 },
    { rec: { name: 'gif_research', frames: 66, fps: 12, clip: [0, 0, 1280, 720], each: true } },
  ] },
  buildgif: { url: AUTOSTART, size: [1280, 720], steps: [
    { async run(g) {
      quiet(g); const c = await homePond(g, { fish: 14, more: false });
      // a patch of open meadow just off the shore: the camera sits on it, things get built into it
      const S = g.structures; let best = null;
      for (let dz = 5; dz <= 12 && !best; dz++) for (const dx of [0, -2, 2, -4, 4]) {
        const x0 = Math.round(c.cx + dx), z0 = Math.round(c.cz + dz); let ok = 0;
        for (let z = z0 - 1; z <= z0 + 1; z++) for (let x = x0 - 3; x <= x0 + 3; x++) if (S.canPlace('flowers', x, z).ok) ok++;
        if (ok >= 18) { best = [x0, z0]; break; }
      }
      ctx.spot = best || [Math.round(c.cx), Math.round(c.cz + 7)];
      view(g, ctx.spot[0] + 0.5, ctx.spot[1] + 0.2, 0.02);
      return ctx.spot; }, wait: 3000 },
    { rec: { name: 'gif_build', frames: 72, fps: 12, clip: [332, 150, 616, 348], each: true } },
  ] },
  beavergif: { url: AUTOSTART, size: [1280, 720], steps: [
    { async run(g) { quiet(g); const c = await homePond(g, { fish: 12, more: false }); await P.unlock(g, ['beaver', 'woodwork']); P.dress(g, [['lodge', 1, { skip: 2 }]]); const d = P.dress(g, [['dam', 2, { skip: 1 }]]); view(g, c.cx, c.cz + 1, 0.024); return d; }, wait: 4000 },
    { rec: { name: 'gif_beavers', frames: 60, fps: 12, clip: [332, 150, 616, 348] } },
  ] },
  vialgif: { url: AUTOSTART, size: [1280, 720], steps: [
    { async run(g) { quiet(g); await homePond(g, { fish: 14, more: false }); await openZone(g, 'bonebed'); g.digsite.debugUnlock(4); return 1; }, wait: 3000 },
    { rec: { name: 'gif_vial', frames: 116, fps: 12, clip: [0, 0, 1280, 720], each: true } },
  ] },
  diggif: { url: AUTOSTART, size: [1280, 720], steps: [
    { async run(g) { quiet(g); await openZone(g, 'bonebed'); g.digsite.debugUnlock(4); return g.digsite.debugDig('ammonite')?.id; }, wait: 6000 },
    { rec: { name: 'gif_dig', frames: 96, fps: 12, clip: [0, 0, 1280, 720], each: true } },
  ] },
  raingif: { url: '', size: [1280, 720], ready: "document.querySelector('.tm-btn')", boot: 10000, steps: [
    { rec: { name: 'gif_rain', frames: 48, fps: 12, clip: [0, 0, 1280, 720], each: true } },
  ] },
};

// per-frame hooks for recordings (k = frame index)
const EACH = {
  feedgif: { 1(g, k) {
    if (k % 12 === 0) {
      const c = ctx.pond;
      const tx = c.cx + 0.5 + Math.sin(k * 0.7) * 1.5, tz = c.cz + 0.5 + Math.cos(k * 0.5) * 1.0;
      g.food.throwHandful(tx - 1.5, 1.2, tz + 2.5, tx, tz, 9, 0.7, 'pellets');
    }
  } },
  breedgif: { 1(g, k) {
    // in the mood (hearts), they spawn, the clutch hatches in the pond: a puff of shells and the fry swim off
    const [a, b] = ctx.pair;
    if (k === 0) { g.fish.readyFx?.(a); g.fish.readyFx?.(b); }
    if (k === 14) { const n = g.fish.eggs.length; g.fish.mate(a, b); ctx.egg = g.fish.eggs[n] || g.fish.eggs[g.fish.eggs.length - 1]; }
    if (k === 40 && ctx.egg) { for (const x of ctx.egg.genes || []) if (x) x.morph = 'golden'; g.fish.hatchNow(ctx.egg); }
  } },
  leapgif: { 1(g, k) {
    if (k % 6 === 0) {
      const c = ctx.pond, fl = g.fish.list.filter((f) => !f.jump && Math.hypot(f.x - c.cx - 0.5, f.z - c.cz - 0.5) < 4);
      const f = fl[(k * 7) % Math.max(1, fl.length)];
      if (f) { const a = Math.random() * 6.28; g.fish.startJump(f, { x: f.x + Math.cos(a) * 1.6, z: f.z + Math.sin(a) * 1.2, dead: true }); }
    }
  } },
  scopegif: { 1(g, k) { if (k === 2) { const f = g.fish.list.find((x) => x.sp.id === 'rainbow') || g.fish.list[2]; f.g.morph = 'golden'; window.__fishScope.open(g, f); } } },
  researchgif: { 1(g, k) {
    // open the Pond & Bugs app on the lab desktop, start a node, then it completes (the tree's own celebration)
    if (k === 2) document.querySelector('.lt-app[data-b="0"]')?.click();
    if (k === 16) { const r = ctx.R.find((x) => x.branch === 'lab' && g.canResearch(x.id).ok) || ctx.R.find((x) => g.canResearch(x.id).ok); if (r) { ctx.rid = r.id; g.startResearch(r.id); } }
    if (k === 34 && ctx.rid) g.rushResearch(ctx.rid);
  } },
  buildgif: { 1(g, k) {
    // one piece every half second, placed like the player does (free, not instant: greenery sprouts)
    const [x0, z0] = ctx.spot;
    const seq = [['umbrellatable', 0, 0], ['flowers', -2, -1], ['lantern', 2, -1], ['bench', -2, 1], ['tikitorch', 3, 1], ['fern', -3, 0], ['birdhouse', 1, 1], ['flowers', 3, -1], ['gnome', -1, -1], ['stringlights', 1, -1], ['flowers', -3, 1], ['pinwheel', 2, 0]];
    if (k % 6 === 0 && k / 6 < seq.length) {
      const [type, dx, dz] = seq[k / 6];
      const s = g.structures.place(type, x0 + dx, z0 + dz, { free: true });
      if (s) { g.audio?.play?.('build', { volume: 0.3 }); g.particles?.dust?.(x0 + dx + 0.5, z0 + dz + 0.5); }
    }
  } },
  vialgif: { 1(g, k) {
    if (k === 2) g.digsite.debugAncient('sockeye');
    // the scene's speech bubbles wait for a tap: tap through each line after ~1.3 s on screen
    const D = g.director;
    if (D?.adv) { ctx.advSince ??= k; if (k - ctx.advSince >= 16) { D.adv(); D.adv?.(); ctx.advSince = null; } } else ctx.advSince = null;
  } },
  diggif: { 1(g, k) {
    // brush like a player: hold and scrub a zigzag over the middle of the dig face
    const cv = document.querySelector('.dg-cv');
    if (!cv) return;
    const r = cv.getBoundingClientRect();
    const u = k / 95, row = Math.floor(u * 6), t = (u * 6) % 1;
    const x = r.left + r.width * (0.22 + 0.56 * (row % 2 ? 1 - t : t)), y = r.top + r.height * (0.3 + 0.07 * row + 0.03 * Math.sin(k * 0.9));
    const ev = (type) => cv.dispatchEvent(new PointerEvent(type, { bubbles: true, clientX: x, clientY: y, pointerId: 1, isPrimary: true, button: 0, buttons: 1 }));
    if (k === 0) ev('pointerdown'); else ev('pointermove');
    if (k === 95) ev('pointerup');
  } },
  raingif: { 0(g, k) { if (k % 16 === 1) document.querySelector('.tm-btn[data-c="fish"]')?.click(); } },
};

export function meta(name) {
  const S = SCENES[name];
  if (!S) throw new Error('no scene ' + name);
  return { url: S.url, size: S.size, boot: S.boot, ready: S.ready, steps: S.steps.map((s) => ({ wait: s.wait, shot: s.shot, rec: s.rec })) };
}
export async function run(name, i) {
  const s = SCENES[name].steps[i];
  if (!s.run) return null;
  try { return await s.run(window.__game, P, ctx); } catch (e) { console.error('[steam scene]', name, i, e); return 'ERR ' + e.message; }
}
export async function each(name, i, k) {
  const f = EACH[name]?.[i];
  if (f) { try { f(window.__game, k); } catch (e) { console.error('[steam each]', name, k, e); } }
}
export { nextFrame, sleep };
