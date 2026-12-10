// Renders a strip of animation states (puff ruff, smoke ring, turn) to check the buttons.
const path = require('path');
process.argv.splice(2, 0);
const { chromium } = require('playwright');
const fs = require('fs');
const PAGE_DIR = path.resolve(__dirname, '../../crow3d');
const THREE_DIR = process.env.THREE_DIR;
const CDN = 'https://cdn.jsdelivr.net/npm/three@0.160.0/';
(async () => {
  const out = process.argv[2];
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const page = await browser.newPage({ viewport: { width: 640, height: 480 } });
  page.on('pageerror', e => console.log('[pageerror]', e.message));
  await page.route('**/*', r => {
    const u = r.request().url();
    if (u.startsWith(CDN)) return r.fulfill({ status: 200, contentType: 'application/javascript', body: fs.readFileSync(path.join(THREE_DIR, u.slice(CDN.length))), headers: { 'Access-Control-Allow-Origin': '*' } });
    if (u.startsWith('http://crow.local/')) return r.fulfill({ status: 200, contentType: 'text/html', body: fs.readFileSync(path.join(PAGE_DIR, 'crow.html')) });
    return r.abort();
  });
  await page.goto('http://crow.local/crow.html?capture=1&w=640&h=480');
  await page.waitForFunction(() => window.CROW && window.CROW.ready);
  const shots = await page.evaluate(() => {
    const res = []; CROW.still(true);
    CROW.setView({ az: -0.5, el: 0.08, dist: 7.6, ty: 1.0 });
    for (let i = 0; i < 20; i++) CROW.update(1 / 30);
    res.push(CROW.frameJpeg(0.9));
    CROW.startPuff(); for (let i = 0; i < 18; i++) CROW.update(1 / 30); res.push(CROW.frameJpeg(0.9));
    for (let i = 0; i < 120; i++) CROW.update(1 / 30);
    CROW.startRing(); for (let i = 0; i < 52; i++) CROW.update(1 / 30); res.push(CROW.frameJpeg(0.9));
    for (let i = 0; i < 30; i++) CROW.update(1 / 30); res.push(CROW.frameJpeg(0.9));
    CROW.startTurn(); for (let i = 0; i < 14; i++) CROW.update(1 / 30); res.push(CROW.frameJpeg(0.9));
    for (let i = 0; i < 40; i++) CROW.update(1 / 30); res.push(CROW.frameJpeg(0.9));
    return res;
  });
  shots.forEach((d, i) => fs.writeFileSync(path.join(out, `anim_${i}.jpg`), Buffer.from(d.split(',')[1], 'base64')));
  await browser.close();
})();
