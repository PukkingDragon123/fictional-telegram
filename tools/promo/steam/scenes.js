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

// the home pond, dressed with the game's own structures and a mixed school of fish
async function homePond(g, { fish = 30, more = true } = {}) {
  g.state.coins = 2480;
  P.dress(g, [['lilypad', 5, { skip: 3 }], ['duckweed', 3, { skip: 5 }], ['floatlantern', 2, { skip: 9 }],
    ['cattail', 4, { skip: 2 }], ['reeds', 4, { skip: 3 }], ['feeder', 2, { skip: 6 }], ['canoe', 1, { skip: 4 }],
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
    { async run(g) { const c = await homePond(g, { fish: 30, more: false }); view(g, c.cx + 0.5, c.cz + 0.5, 0.022); return c.tiles.length; }, wait: 3000 },
    { rec: { name: 'gif_feed', frames: 48, fps: 12, clip: [332, 186, 616, 348], each: true } },
  ] },
};

// per-frame hooks for recordings (k = frame index)
const EACH = {
  feedgif: { 1(g, k) {
    if (k % 12 === 0) {
      const c = ctx.pond, f = g.fox?.rig?.root?.position || { x: c.cx, y: 1, z: c.cz + 6 };
      const tx = c.cx + 0.5 + Math.sin(k * 0.7) * 1.5, tz = c.cz + 0.5 + Math.cos(k * 0.5) * 1.0;
      g.food.throwHandful(tx - 1.5, 1.2, tz + 2.5, tx, tz, 9, 0.7, 'pellets');
      g.audio?.play?.('splash', { volume: 0.1 });
    }
  } },
};

export function meta(name) {
  const S = SCENES[name];
  if (!S) throw new Error('no scene ' + name);
  return { url: S.url, size: S.size, boot: S.boot, ready: S.ready, steps: S.steps.map((s) => ({ wait: s.wait, shot: s.shot, rec: s.rec })) };
}
export async function run(name, i) {
  const s = SCENES[name].steps[i];
  if (!s.run) return null;
  return s.run(window.__game, P, ctx);
}
export async function each(name, i, k) {
  const f = EACH[name]?.[i];
  if (f) f(window.__game, k);
}
export { nextFrame, sleep };
