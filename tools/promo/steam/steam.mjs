// Steam store art renders: the game's title diorama posed by tools/promo/stage.js, one still per job.
//
//   (own Vite server running)  STEAM_URL=http://localhost:5211 node tools/promo/steam/steam.mjs <job,job,...|all> [--frames]
//
// Jobs live in tools/promo/steam/jobs.js: { scene, size: [w, h], scale (screen px per art px), still, opts }.
// Each job -> tools/promo/steam/renders/<job>.png at exactly `size`. --frames renders every loop frame
// (renders/<job>/fNN.png) for animated pieces. compose.py lays the logo, frames and crops on top.
import fs from 'fs';
import path from 'path';
import { fileURLToPath, pathToFileURL } from 'url';
import { createRequire } from 'module';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const URL0 = process.env.STEAM_URL || 'http://localhost:5211';
const OUT = path.join(HERE, 'renders');
const { JOBS } = await import(pathToFileURL(path.join(HERE, 'jobs.js')).href + '?t=' + Date.now());
const require = createRequire(process.env.PW || '/opt/node-tools/node_modules/');
const { chromium } = require('playwright');

const names = (process.argv[2] || 'all') === 'all' ? Object.keys(JOBS) : process.argv[2].split(',');
const allFrames = process.argv.includes('--frames');
const si = process.argv.indexOf('--stills'), stills = si > 0 ? process.argv[si + 1].split(',').map(Number) : null; // candidate stills -> renders/<job>-sNN.png
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const first = JOBS[names[0]];
const page = await browser.newPage({ viewport: { width: first.size[0], height: first.size[1] }, deviceScaleFactor: 1 });
page.on('pageerror', (e) => console.log('[pageerror]', e.message));
page.on('console', (m) => { if (m.type() === 'error') console.log('[console]', m.text().slice(0, 300)); });
await page.goto(`${URL0}/?title=pond`, { waitUntil: 'load' });
await page.waitForFunction(() => window.__title && window.__title.active, null, { timeout: 180000 });
await page.waitForTimeout(6000);
const raf = (n = 2) => page.evaluate((n) => new Promise((r) => { const f = (k) => (k ? requestAnimationFrame(() => f(k - 1)) : r()); f(n); }), n);
fs.mkdirSync(OUT, { recursive: true });
for (const name of names) {
  const J = JOBS[name];
  if (!J) { console.log('no job', name); continue; }
  const t0 = Date.now();
  const [w, h] = J.size;
  await page.setViewportSize({ width: w, height: h });
  await raf(2);
  // pixelScale = round(diag / (760 * density)) (src/core/pixelRenderer.js): pick the density for the wanted scale
  const px = Math.hypot(w, h) / (760 * (J.scale || 2));
  const opts = { ...J.opts, px, loop: J.opts.loop || { frames: 1, period: 1, timeAmp: 0 } };
  await page.evaluate(async ([k, o]) => { const S = await import('/tools/promo/stage.js'); await S.setup(k, o); S.prepLoop(); }, [J.scene, opts]);
  const N = opts.loop.frames;
  const list = allFrames ? [...Array(N).keys()] : stills || [J.still ?? 0];
  if (allFrames) fs.mkdirSync(path.join(OUT, name), { recursive: true });
  for (const i of list) {
    await page.evaluate(async (i) => { const S = await import('/tools/promo/stage.js'); S.frame(i); }, i);
    await raf(J.rafs ?? 3);
    const f = allFrames ? path.join(OUT, name, `f${String(i).padStart(2, '0')}.png`) : stills ? path.join(OUT, `${name}-s${String(i).padStart(2, '0')}.png`) : path.join(OUT, `${name}.png`);
    await page.screenshot({ path: f, timeout: 300000 });
  }
  const sc = await page.evaluate(() => window.__title.game.renderer.pixelScale);
  console.log('rendered', name, `${w}x${h}`, 'pixelScale', sc, `${((Date.now() - t0) / 1000).toFixed(0)}s`);
}
await browser.close();
