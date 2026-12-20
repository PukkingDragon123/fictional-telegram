"""Writes brew_station/brew_station.html: a small viewer that plays the brewer's view from its layers
and sheets (scene.json is inlined, so it opens straight from disk), with layer toggles, frame
stepping and an overlay of the anchors / hot spots."""
import json
import os

PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Brewer's view</title>
<style>
  :root { --bg: #15100f; --panel: #221a18; --ink: #eadbc8; --dim: #a89280; --accent: #e3a35a; }
  * { box-sizing: border-box; }
  html, body { margin: 0; background: var(--bg); color: var(--ink); font: 13px/1.4 system-ui, sans-serif; }
  main { display: flex; flex-direction: column; align-items: center; gap: 10px; padding: 12px 16px 24px; }
  #stage { position: relative; max-width: 100%; }
  canvas { display: block; image-rendering: pixelated; image-rendering: crisp-edges; background: #000;
           max-width: 100%; height: auto; }
  .bar { display: flex; flex-wrap: wrap; gap: 6px 14px; align-items: center; justify-content: center;
         background: var(--panel); padding: 8px 12px; border-radius: 8px; max-width: 1920px; }
  .bar button { background: #3a2c27; color: var(--ink); border: 1px solid #5a443b; border-radius: 6px;
                padding: 4px 10px; cursor: pointer; font: inherit; }
  .bar button:hover { border-color: var(--accent); }
  .bar label { display: inline-flex; gap: 4px; align-items: center; color: var(--dim); white-space: nowrap; }
  #info { color: var(--dim); min-width: 9em; text-align: center; font-variant-numeric: tabular-nums; }
  #hover { color: var(--accent); min-height: 1.4em; }
</style>
</head>
<body>
<main>
  <div id="stage"><canvas id="cv" width="640" height="360"></canvas></div>
  <div id="hover"></div>
  <div class="bar">
    <button id="play">Pause</button>
    <button id="prev">&lsaquo; frame</button>
    <button id="next">frame &rsaquo;</button>
    <span id="info"></span>
    <label><input type="checkbox" id="anch"> anchors</label>
    <label>scale <select id="scale"><option>auto</option><option>1</option><option>2</option><option>3</option></select></label>
  </div>
  <div class="bar" id="toggles"></div>
</main>
<script>
const SCENE = __SCENE__;
const W = SCENE.native_resolution[0], H = SCENE.native_resolution[1];
const LOOP = SCENE.loop.frames, FPS = SCENE.loop.fps;
const cv = document.getElementById('cv'), cx = cv.getContext('2d');
cx.imageSmoothingEnabled = false;
const items = {};
for (const L of SCENE.layers) items[L.name] = L;
for (const P of SCENE.props) items[P.name] = P;
const shown = {};
const imgs = {};
function load(src) {
  return new Promise((res, rej) => { const im = new Image(); im.onload = () => res(im);
    im.onerror = () => rej(new Error('could not load ' + src)); im.src = src; });
}
async function boot() {
  const jobs = [];
  for (const n of SCENE.draw_order) {
    const it = items[n];
    shown[n] = true;
    if (!it || it.slot) continue;
    const src = it.sheet || it.file;
    jobs.push(load(src).then(im => { imgs[n] = im; }));
  }
  await Promise.all(jobs);
  const tg = document.getElementById('toggles');
  for (const n of SCENE.draw_order) {
    if (!items[n] || items[n].slot) continue;
    const lab = document.createElement('label');
    const cb = document.createElement('input');
    cb.type = 'checkbox'; cb.checked = true;
    cb.onchange = () => { shown[n] = cb.checked; draw(); };
    lab.append(cb, ' ' + n);
    tg.append(lab);
  }
  fit();
  requestAnimationFrame(tick);
}
let frame = 0, playing = true, last = 0;
function drawItem(n, f) {
  const it = items[n], im = imgs[n];
  if (!it || !im || !shown[n]) return;
  const k = (it.frames || 1) > 1 ? f % it.frames : 0;
  const cols = it.sheet_cols || 1;
  const sx = it.sheet && it.frames > 1 ? (k % cols) * it.w : 0;
  const sy = it.sheet && it.frames > 1 ? Math.floor(k / cols) * it.h : 0;
  cx.globalCompositeOperation = it.blend === 'add' ? 'lighter' : 'source-over';
  cx.drawImage(im, sx, sy, it.w, it.h, it.x, it.y, it.w, it.h);
  cx.globalCompositeOperation = 'source-over';
}
function drawAnchors() {
  const A = SCENE.anchors;
  cx.save();
  cx.lineWidth = 1;
  cx.strokeStyle = '#7fe0ff'; cx.fillStyle = '#7fe0ff';
  const dot = (x, y, label) => { cx.fillRect(x - 1, y - 1, 3, 3); cx.font = '8px sans-serif';
    cx.fillText(label, x + 4, y - 3); };
  const tb = A.brew_spot.tray_box; cx.strokeRect(tb[0] + .5, tb[1] + .5, tb[2], tb[3]);
  dot(A.brew_spot.x, A.brew_spot.y, 'brew_spot');
  dot(A.customer_seat.x, A.customer_seat.y, 'customer_seat');
  cx.beginPath(); A.recipe_book_hotspot.polygon.forEach((p, i) => i ? cx.lineTo(p[0] + .5, p[1] + .5) : cx.moveTo(p[0] + .5, p[1] + .5));
  cx.closePath(); cx.stroke();
  dot(A.recipe_book_hotspot.x + 4, A.recipe_book_hotspot.y + 6, 'recipe_book_hotspot');
  const m = A.hedgehog.mouth_box; cx.strokeStyle = '#ffb86b'; cx.fillStyle = '#ffb86b';
  cx.strokeRect(m[0] + .5, m[1] + .5, m[2], m[3]);
  dot(A.hedgehog.x, A.hedgehog.y, 'hedgehog');
  cx.restore();
}
function draw() {
  cx.clearRect(0, 0, W, H);
  cx.fillStyle = '#000'; cx.fillRect(0, 0, W, H);
  for (const n of SCENE.draw_order) drawItem(n, frame);
  if (document.getElementById('anch').checked) drawAnchors();
  document.getElementById('info').textContent = 'frame ' + (frame + 1) + ' / ' + LOOP;
}
function tick(t) {
  if (playing && t - last >= 1000 / FPS) { last = t; frame = (frame + 1) % LOOP; draw(); }
  requestAnimationFrame(tick);
}
function fit() {
  const v = document.getElementById('scale').value;
  let s = v === 'auto' ? Math.max(1, Math.floor(Math.min((innerWidth - 32) / W, (innerHeight - 150) / H))) : +v;
  cv.style.width = (W * s) + 'px';
  draw();
}
document.getElementById('play').onclick = e => { playing = !playing; e.target.textContent = playing ? 'Pause' : 'Play'; };
document.getElementById('prev').onclick = () => { playing = false; document.getElementById('play').textContent = 'Play';
  frame = (frame + LOOP - 1) % LOOP; draw(); };
document.getElementById('next').onclick = () => { playing = false; document.getElementById('play').textContent = 'Play';
  frame = (frame + 1) % LOOP; draw(); };
document.getElementById('anch').onchange = draw;
document.getElementById('scale').onchange = fit;
addEventListener('resize', fit);
cv.addEventListener('mousemove', e => {
  const r = cv.getBoundingClientRect();
  const x = Math.floor((e.clientX - r.left) * W / r.width), y = Math.floor((e.clientY - r.top) * H / r.height);
  const A = SCENE.anchors, h = A.recipe_book_hotspot;
  const inPoly = (p, pts) => { let c = false; for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
    const [xi, yi] = pts[i], [xj, yj] = pts[j];
    if ((yi > p[1]) !== (yj > p[1]) && p[0] < (xj - xi) * (p[1] - yi) / (yj - yi) + xi) c = !c; } return c; };
  let msg = '';
  if (inPoly([x, y], h.polygon)) msg = 'the brewing ledger (recipe_book_hotspot)';
  const tb = A.brew_spot.tray_box;
  if (x >= tb[0] && x < tb[0] + tb[2] && y >= tb[1] && y < tb[1] + tb[3]) msg = 'the brew spot (brew_spot)';
  const m = A.hedgehog.mouth_box;
  if (x >= m[0] && x < m[0] + m[2] && y >= m[1] && y < m[1] + m[3]) msg = 'the fire spirit (hedgehog)';
  document.getElementById('hover').textContent = msg ? msg + '  ·  ' + x + ', ' + y : x + ', ' + y;
  cv.style.cursor = msg ? 'pointer' : 'default';
});
boot().catch(e => { document.getElementById('hover').textContent = e.message; console.error(e); });
</script>
</body>
</html>
"""


def write(scene, out_dir):
    html = PAGE.replace('__SCENE__', json.dumps(scene))
    p = os.path.join(out_dir, 'brew_station.html')
    with open(p, 'w') as fh:
        fh.write(html)
    return p
