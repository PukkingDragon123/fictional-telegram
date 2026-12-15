// [v34 cine] Debug helpers to jump straight into the restaged cutscenes and the physics demos.
//
//   URL   ?autostart=new&notut=1&noloader&cine=feast     the 5 PM feast opener (plans a wave on day 1)
//         ...&cine=boss                                   a boss day: the feast opener, then the boss's stomp intro
//         ...&cine=dig                                    the Bonebed Bluff arrival with Prof. Snapp
//         ...&cine=opening                                the tutorial's opening crane (bubbles; the real tour
//                                                         plays it with ?autostart=new&tutfrom=opening)
//         ...&cine=physics                                props, a tumble, a hat and a fish by Reynard
//   console  __cine.feast() .boss() .dig() .opening() .physics() .knock() .coins(n) .hat() .fish() .busy(n) .perf()
import { TUT_SCENES } from '../cine/tutorialScenes.js';

export function cineDebug(game) {
  const P = () => game.physics;
  const fox = () => game.fox;
  const near = (dx = 1, dz = 0) => [fox().x + dx, fox().z + dz];
  const waterNear = (x, z, R = 14) => {
    for (let r = 0.5; r < R; r += 0.5) for (let a = 0; a < 6.28; a += 0.2) { const px = x + Math.cos(a) * r, pz = z + Math.sin(a) * r; if (game.grid.isWater(Math.floor(px), Math.floor(pz))) return [px, pz]; }
    return null;
  };
  const wave = (n = 5, boss = false) => {
    const day = Math.max(3, game.state.day + 2);
    const plan = game.bears.planWave(day);
    const base = plan.bears.filter((b) => !b.boss);
    plan.bears = [];
    for (let i = 0; i < n && base.length; i++) { const b = base[i % base.length]; plan.bears.push({ ...b, wants: [...(b.wants || [])] }); }
    plan.bears.forEach((b, i) => { b.delay = 0.8 + i * 0.55; });
    if (boss) {
      const bp = game.bearEvents?.boss?.planFor(5, { force: true });
      if (bp) plan.bears.push({ type: bp.type, wants: [bp.fav], prefer: null, boss: true, bossPlan: bp, delay: 0.8 + n * 0.55 + 1.2 });
    }
    plan.dayOff = false;
    return plan;
  };
  const D = {
    /** the 5 PM opener (a wave is planned if today has none) */
    feast(n = 6) {
      if (game.state.phase !== 'day') return 'not daytime';
      if (!game.wave?.bears?.length) game.wave = wave(n);
      game.ringBell();
      return game.wave.bears.length + ' bears';
    },
    boss(n = 4) {
      if (game.state.phase !== 'day') return 'not daytime';
      game.wave = wave(n, true);
      if (game.feast?.st) game.feast.st.autoCam = true; // the director's camera cuts to the boss's entrance
      game.ringBell();
      return game.wave.bears.map((b) => b.type).join(',');
    },
    dig() {
      const d = game.digsite;
      if (!d) return 'no dig site';
      d.debugUnlock(1);
      d.debugScene('arrival');
      return 'arrival';
    },
    opening() {
      // Reynard by the water, as the tour leaves him (it walks him to the nearest shore first)
      const f = fox(), sh = game.shoreTiles?.() || [];
      const s = sh.sort((a, b) => Math.hypot(a[0] - f.x, a[1] - f.z) - Math.hypot(b[0] - f.x, b[1] - f.z))[0];
      if (s) { const w = waterNear(s[0] + 0.5, s[1] + 0.5, 3); f.x = s[0] + 0.5; f.z = s[1] + 0.5; if (w) { const d = Math.hypot(w[0] - f.x, w[1] - f.z) || 1; f.x -= (w[0] - f.x) / d * 0.35; f.z -= (w[1] - f.z) / d * 0.35; } f.target = null; f.cine = { anim: null, face: null }; } // (held there, the way the tour holds him)
      return game.director.play((c) => TUT_SCENES.opening(c), { id: 'tut:opening' });
    },
    /** a bit of everything at Reynard's feet */
    physics() {
      const f = fox(), W = P();
      W.burst('coin', near(1.2, 0.3), { n: 14, power: 2.4, up: 5 });
      W.burst('crate', near(2.2, -0.6), { n: 2, power: 1.2, up: 4 });
      const w = waterNear(f.x, f.z);
      if (w) { W.toss('log', near(1, 0), w, { t: 0.9 }); W.spawnFish({ x: w[0], y: 0.2, z: w[1] }, { v: [-(w[0] - f.x) * 0.25, 5, -(w[1] - f.z) * 0.25] }); }
      W.hatOff(f, {});
      W.knock(f, [1, 0.2], { power: 3.5, up: 4 });
      return { water: w };
    },
    knock(dir = [1, 0.2], o = {}) { return P().knock(fox(), dir, { power: 3.5, up: 4, ...o }); },
    coins(n = 16) { return P().burst('coin', near(0.8, 0.2), { n, power: 2.4, up: 5 }).length; },
    hat() { return P().hatOff(fox(), {}); },
    fish() {
      const f = fox(), w = waterNear(f.x, f.z);
      const live = (game.fish?.list || []).filter((x) => !x.dead && !x.tank && !x.held).sort((a, b) => Math.hypot(a.x - f.x, a.z - f.z) - Math.hypot(b.x - f.x, b.z - f.z))[0];
      if (live) { P().launchFish(live, [(f.x - live.x) * 0.3, 5, (f.z - live.z) * 0.3]); return 'pond fish'; }
      if (w) { P().spawnFish({ x: w[0], y: 0.2, z: w[1] }, { v: [(f.x - w[0]) * 0.35, 5, (f.z - w[1]) * 0.35] }); return 'prop fish'; }
      return 'no water';
    },
    /** a busy town: n bears out on the trail and at the pond, plus props, for the perf numbers */
    busy(n = 30) {
      const plan = wave(n);
      plan.bears.forEach((b, i) => { b.delay = i * 0.12; });
      game.wave = plan;
      if (game.state.phase === 'day') game.ringBell();
      for (let i = 0; i < 4; i++) P().burst('coin', near(i - 2, 1), { n: 10 });
      return plan.bears.length;
    },
    perf() { const S = P().stats; return { ms: +S.ms.toFixed(3), msMax: +S.msMax.toFixed(3), steps: S.steps, bodies: S.bodies, tumbles: S.tumbles, lines: S.lines, bears: game.bears.list.filter((b) => b.visible).length }; },
  };
  return D;
}

/** ?cine=<name>: once the game is running, play it */
export function cineFromUrl(game, D) {
  let want = null;
  try { want = new URLSearchParams(location.search).get('cine'); } catch { /* */ }
  if (!want || !D[want]) return;
  let n = 0;
  const iv = setInterval(() => {
    if (game.titleMode || !game.director || !game.state || game.state.phase !== 'day' || game.tutorial?.active) { n = 0; return; }
    if (++n < 8) return;
    clearInterval(iv);
    try { console.log('[cine]', want, D[want]()); } catch (e) { console.warn('[cine]', e); }
  }, 250);
}
