// Real-gameplay screenshots and GIF frames for the Steam page.
//
//   node tools/promo/steam/shoot.mjs <scene>[,<scene>...] [--only shot1,shot2]
//
// Scenes live in tools/promo/steam/scenes.js (imported into the game page): each is a URL, a viewport and a list
// of steps. A step runs its `run` in the page (staging through the game's own systems), then either waits and
// takes a screenshot (`shot`) or records frames (`rec`: { frames, fps, clip: [x, y, w, h] }) with the page
// clock paused and advanced 1/fps per frame, so animation is smooth however slow the software renderer is.
// Output: tools/promo/steam/shots/<shot>.png, tools/promo/steam/shots/<rec>/fNN.png
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { createRequire } from 'module';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const URL0 = process.env.STEAM_URL || 'http://localhost:5211';
const OUT = path.join(HERE, 'shots');
const require = createRequire(process.env.PW || '/opt/node-tools/node_modules/');
const { chromium } = require('playwright');
const oi = process.argv.indexOf('--only'), only = oi > 0 ? process.argv[oi + 1].split(',') : null;
fs.mkdirSync(OUT, { recursive: true });
// a fresh module URL per run: the no-HMR dev server would otherwise keep serving the scenes.js it first transformed
const SC = `/tools/promo/steam/scenes.js?v=${Date.now()}`;

const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
for (const scene of process.argv[2].split(',')) {
  const t0 = Date.now();
  // scene metadata (url, size, steps) from the page-side module, read through a blank page first
  const meta = await (async () => {
    const p = await browser.newPage();
    await p.goto(`${URL0}/tools/promo/steam/blank.html`);
    const m = await p.evaluate(async ([s, sc]) => { const S = await import(sc); return S.meta(s); }, [scene, SC]);
    await p.close();
    return m;
  })();
  const [w, h] = meta.size || [1920, 1080];
  const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
  page.on('pageerror', (e) => console.log('[pageerror]', e.message.slice(0, 300)));
  page.on('console', (m) => { if (m.type() === 'error') console.log('[console]', m.text().slice(0, 200)); });
  if (meta.steps.some((s) => s.rec)) await page.clock.install();
  await page.goto(`${URL0}/${meta.url}`, { waitUntil: 'load' });
  await page.waitForFunction(meta.ready || 'window.__game && window.__game.started', null, { timeout: 300000 });
  await page.waitForTimeout(meta.boot ?? 2500);
  for (let i = 0; i < meta.steps.length; i++) {
    const st = meta.steps[i];
    const out = await page.evaluate(async ([s, i, sc]) => { const S = await import(sc); return S.run(s, i); }, [scene, i, SC]);
    if (out) console.log(' ', scene, i, JSON.stringify(out).slice(0, 300));
    if (st.wait) await page.waitForTimeout(st.wait);
    if (st.shot && (!only || only.includes(st.shot))) {
      await page.evaluate(async () => { const P = await import('/tools/promo/steam/play.js'); P.cleanHud(); });
      await page.screenshot({ path: path.join(OUT, `${st.shot}.png`), timeout: 300000 });
      console.log('shot', st.shot);
    }
    if (st.rec && (!only || only.includes(st.rec.name))) {
      const R = st.rec, dir = path.join(OUT, R.name);
      fs.rmSync(dir, { recursive: true, force: true });
      fs.mkdirSync(dir, { recursive: true });
      await page.clock.pauseAt(await page.evaluate(() => Date.now()) + 2000);
      // one render per GIF frame: the game updates every rAF of fake time, but only the last one draws
      await page.evaluate(() => { const g = window.__game; if (g && !g.__steamRender) { const r = g.render.bind(g); g.__steamRender = r; g.render = (dt) => { if (!window.__steamSkip) r(dt); }; } });
      const ms = 1000 / R.fps;
      for (let k = 0; k < R.frames; k++) {
        if (R.each) await page.evaluate(async ([s, i, k, sc]) => { const S = await import(sc); return S.each(s, i, k); }, [scene, i, k, SC]);
        await page.evaluate(() => { window.__steamSkip = true; });
        await page.clock.runFor(Math.max(1, ms - 17));
        await page.evaluate(() => { window.__steamSkip = false; });
        await page.clock.runFor(17);
        const clip = R.clip ? { x: R.clip[0], y: R.clip[1], width: R.clip[2], height: R.clip[3] } : undefined;
        await page.screenshot({ path: path.join(dir, `f${String(k).padStart(3, '0')}.png`), clip, timeout: 300000 });
      }
      await page.clock.resume();
      console.log('rec', R.name, R.frames, 'frames');
    }
  }
  await page.close();
  console.log('scene', scene, `${((Date.now() - t0) / 1000).toFixed(0)}s`);
}
await browser.close();
