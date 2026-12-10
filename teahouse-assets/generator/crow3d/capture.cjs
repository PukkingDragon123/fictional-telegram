// Headless capture for the Ashwood crow viewer (teahouse-assets/crow3d/crow.html).
// Usage: NODE_PATH=/opt/node-tools/node_modules node capture.cjs <mode> [args]
//   modes: shot <view|az,el,dist,ty> <out.png> [w h]   one still
//          stills <outdir>                              the 4 hero stills (1920x1080)
//          turntable <framesdir> [frames]               turntable frames (jpeg) for ffmpeg
//          glb <out.glb>                                export the model via GLTFExporter
// three@0.160.0 is served from a local npm copy (THREE_DIR) instead of the CDN.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const PAGE_DIR = path.resolve(__dirname, '../../crow3d');
const THREE_DIR = process.env.THREE_DIR || path.resolve(process.env.HOME || '/root', 'three160/node_modules/three');
const CDN = 'https://cdn.jsdelivr.net/npm/three@0.160.0/';

async function open(w, h, extra = '') {
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
  page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') console.log('[page]', m.type(), m.text().slice(0, 400)); });
  page.on('pageerror', e => console.log('[pageerror]', e.message));
  await page.route('**/*', async route => {
    const url = route.request().url();
    if (url.startsWith(CDN)) {
      const f = path.join(THREE_DIR, url.slice(CDN.length).split('?')[0]);
      return route.fulfill({ status: 200, contentType: 'application/javascript', body: fs.readFileSync(f), headers: { 'Access-Control-Allow-Origin': '*' } });
    }
    if (url.startsWith('http://crow.local/')) {
      const rel = url.slice('http://crow.local/'.length).split('?')[0];
      const f = path.join(PAGE_DIR, rel);
      if (!fs.existsSync(f)) return route.fulfill({ status: 404, body: '' });
      const ct = rel.endsWith('.html') ? 'text/html' : 'application/octet-stream';
      return route.fulfill({ status: 200, contentType: ct, body: fs.readFileSync(f) });
    }
    return route.abort();
  });
  const t0 = Date.now();
  await page.goto(`http://crow.local/crow.html?capture=1&w=${w}&h=${h}${process.env.CROW_EXTRA||""}`);
  await page.waitForFunction(() => window.CROW && window.CROW.ready, null, { timeout: 300000 });
  console.log('built in', ((Date.now() - t0) / 1000).toFixed(1), 's');
  return { browser, page };
}
const save = (dataUrl, out) => fs.writeFileSync(out, Buffer.from(dataUrl.split(',')[1], 'base64'));

const STILL_HEADS = {
  front: { y: 0.06, p: 0.13, r: 0.07 },
  threequarter: { y: -0.32, p: 0.0, r: 0.1 },
  side: { y: 0, p: 0.0, r: 0 },
  back: { y: 0.55, p: 0.0, r: -0.08 },
};

(async () => {
  const [mode, a1, a2, a3, a4] = process.argv.slice(2);
  if (mode === 'shot') {
    const w = +a3 || 1280, h = +a4 || 720;
    const { browser, page } = await open(w, h);
    const t = Date.now();
    const data = await page.evaluate(([v, head]) => {
      let view = v;
      if (v.includes(',')) { const [az, el, dist, ty] = v.split(',').map(Number); view = { az, el, dist, ty }; }
      CROW.still(true);
      if (head) CROW.setHead(head);
      for (let i = 0; i < 30; i++) CROW.update(1 / 30);
      CROW.setView(view);
      return CROW.frame();
    }, [a1, process.env.CROW_HEAD ? Object.fromEntries(process.env.CROW_HEAD.split(',').map((x, i) => [['y', 'p', 'r'][i], +x])) : (STILL_HEADS[a1] || null)]);
    save(data, a2);
    console.log('rendered in', ((Date.now() - t) / 1000).toFixed(1), 's');
    await browser.close();
  } else if (mode === 'views') {
    // quick review sheet: front, threequarter, side, back at w x h each
    const w = +a2 || 960, h = +a3 || 720;
    const { browser, page } = await open(w, h);
    for (const v of ['front', 'threequarter', 'side', 'back']) {
      const data = await page.evaluate(([v, head]) => {
        CROW.still(true); CROW.setHead(head);
        for (let i = 0; i < 30; i++) CROW.update(1 / 30);
        CROW.setView(v); return CROW.frame();
      }, [v, STILL_HEADS[v]]);
      save(data, path.join(a1, `view_${v}.png`));
    }
    await browser.close();
  } else if (mode === 'stills') {
    const { browser, page } = await open(1920, 1080);
    fs.mkdirSync(a1, { recursive: true });
    for (const v of ['front', 'threequarter', 'side', 'back']) {
      const data = await page.evaluate(([v, head]) => {
        CROW.still(true); CROW.setHead(head);
        for (let i = 0; i < 45; i++) CROW.update(1 / 30);
        CROW.setView(v); return CROW.frame();
      }, [v, STILL_HEADS[v]]);
      save(data, path.join(a1, `crow_${v}.png`));
      console.log('still', v);
    }
    await browser.close();
  } else if (mode === 'turntable') {
    const frames = +a2 || 270;
    const { browser, page } = await open(1920, 1080);
    fs.mkdirSync(a1, { recursive: true });
    const t = Date.now();
    for (let i = 0; i < frames; i++) {
      const data = await page.evaluate(([i, n]) => {
        if (i === 0) { CROW.state.nextRing = 3.2; }
        CROW.update(1 / 30);
        CROW.setView({ az: -i / n * Math.PI * 2, el: 0.07, dist: 8.2, ty: 0.92, tz: -0.25 });
        return CROW.frameJpeg(0.95);
      }, [i, frames]);
      save(data, path.join(a1, `f${String(i).padStart(4, '0')}.jpg`));
      if (i % 10 === 0) console.log('frame', i, ((Date.now() - t) / 1000 / (i + 1)).toFixed(2), 's/frame');
    }
    await browser.close();
  } else if (mode === 'atlas') {
    const { browser, page } = await open(320, 240);
    save(await page.evaluate(() => CROW.atlas()), a1);
    await browser.close();
  } else if (mode === 'glb') {
    const { browser, page } = await open(640, 480);
    const b64 = await page.evaluate(async () => { CROW.still(true); CROW.setHead({ y: 0, p: 0.03, r: 0 }); for (let i = 0; i < 10; i++) CROW.update(1 / 30); return await CROW.glb(); });
    fs.writeFileSync(a1, Buffer.from(b64, 'base64'));
    console.log('glb bytes', fs.statSync(a1).size);
    await browser.close();
  }
})().catch(e => { console.error(e); process.exit(1); });
