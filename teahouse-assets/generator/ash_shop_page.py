"""shop.json and shop.html for the Ashwood lumber hut.

shop.json lists, for each of the three scenes, its layers in draw order (file, frames, fps, x, y, w,
h, sheet columns), its hotspots (every sellable thing: id, item, name, desc, price, rect, icon) and
its doors to the other scenes. shop.html is the playable shop as one self-contained file: the
scenes drawn on a 640 x 360 canvas scaled crisp, tabs and doors between them, a parchment tooltip
over each good, a basket with totals, and the woodcutter's thanks when you buy.
"""
import base64
import json
import os
import sys

import ash_goods as G

HERE = os.path.dirname(os.path.abspath(__file__))
SCENES = ['outside', 'inside', 'backyard']
TITLES = {'outside': 'Outside', 'inside': 'Inside', 'backyard': 'Backyard'}
THANKS = [
    "Mind the step on your way out. And come back when the mist lifts.",
    "That'll keep you warm. The ash gives what it has left, and we don't waste it.",
    "Good choice. Tap the syrup jar before you open it - it settles.",
    "Bark's best brewed slow. Don't let anyone tell you otherwise.",
    "Thank you kindly. The spirits are gone, but the wood remembers them.",
]


def _merge(rects):
    """Merge rects of one item that sit in the same row into one hotspot."""
    rows = {}
    for r in rects:
        key = round((r[1] + r[3]) / 24.0)
        rows.setdefault(key, []).append(r)
    out = []
    for rs in rows.values():
        rs.sort()
        cur = list(rs[0])
        for r in rs[1:]:
            if r[0] <= cur[0] + cur[2] + 10:
                x0, y0 = min(cur[0], r[0]), min(cur[1], r[1])
                x1, y1 = max(cur[0] + cur[2], r[0] + r[2]), max(cur[1] + cur[3], r[1] + r[3])
                cur = [x0, y0, x1 - x0, y1 - y0]
            else:
                out.append(cur)
                cur = list(r)
        out.append(cur)
    return out


def build_json(hut_dir, items_rel='../items'):
    shop = {
        'title': 'Ashwood Lumber Hut',
        'place': 'The Ashwood Forest: the woodcutter\'s hut and shop, its first location',
        'screen': [640, 360], 'scale_hint': 3, 'start': 'outside',
        'currency': 'coins',
        'goods': [{'id': g[0], 'name': g[1], 'price': g[2], 'desc': g[3], 'kind': g[4],
                   'icon': f'{items_rel}/{g[0]}_32.png', 'icon64': f'{items_rel}/{g[0]}_64.png'} for g in G.GOODS],
        'thanks': THANKS,
        'scenes': {},
    }
    for sc in SCENES:
        with open(os.path.join(hut_dir, sc, f'{sc}.json')) as fh:
            rec = json.load(fh)
        layers = []
        for L in rec['layers']:
            d = {k: L[k] for k in ('name', 'x', 'y', 'w', 'h', 'frames') if k in L}
            d['file'] = f'{sc}/{L["file"]}'
            if L['frames'] > 1:
                d.update(fps=L['fps'], sheet_cols=L['sheet_cols'], sheet_rows=L['sheet_rows'], frame0=f'{sc}/{L["frame0"]}')
            if 'note' in L:
                d['note'] = L['note']
            layers.append(d)
        hots = []
        for gid, rr in rec['hotspot_rects'].items():
            rects = rr if isinstance(rr[0], list) else [rr]
            for k, r in enumerate(_merge(rects)):
                g = G.GOOD_BY_ID[gid]
                hots.append({'id': f'{gid}_{k + 1}' if len(rects) > 1 else gid, 'item': gid, 'name': g[1], 'desc': g[3],
                             'price': g[2], 'rect': [int(v) for v in r], 'icon': f'{items_rel}/{gid}_32.png'})
        scene = {'title': TITLES[sc], 'layers': layers, 'draw_order': [L['name'] for L in layers],
                 'hotspots': hots, 'doors': rec['doors'], 'frames': rec['frames'], 'fps': rec['fps'],
                 'preview': f'{sc}/{rec["preview"]}', 'gif': f'{sc}/{rec["gif"]}'}
        for k in ('ground_centre', 'door', 'porch', 'steps', 'climb_wall', 'tree_species', 'shopkeeper_spot',
                  'counter_top_y'):
            if k in rec:
                scene[k] = rec[k]
        shop['scenes'][sc] = scene
    with open(os.path.join(hut_dir, 'shop.json'), 'w') as fh:
        json.dump(shop, fh, indent=1)
    return shop


def _uri(path):
    with open(path, 'rb') as fh:
        return 'data:image/png;base64,' + base64.b64encode(fh.read()).decode('ascii')


PAGE = r'''<title>Ashwood Lumber Hut</title>
<style>
:root {
  color-scheme: dark;
  --bg: #1c1a22;
  --panel: #2a2632;
  --panel-edge: #423e4a;
  --ink: #ece8e2;
  --ink-dim: #b4b0b6;
  --ash: #949196;
  --violet: #be86e4;
  --violet-deep: #683268;
  --amber: #f2ac52;
  --parch: #ecdcb0;
  --parch-ink: #3a2a22;
  --parch-edge: #8a7458;
  --focus: #e6c4f8;
}
@media (prefers-color-scheme: light) {
  :root:not([data-theme="dark"]) { --bg: #1c1a22; }
}
* { box-sizing: border-box; }
body {
  margin: 0; background: var(--bg); color: var(--ink);
  font: 15px/1.45 Georgia, 'Iowan Old Style', 'Palatino Linotype', serif;
  padding: 16px max(16px, env(safe-area-inset-right, 0px)) 24px max(16px, env(safe-area-inset-left, 0px));
  padding-left: max(16px, env(safe-area-inset-left, 0px));
  padding-right: max(16px, env(safe-area-inset-right, 0px));
}
main { max-width: 1960px; margin: 0 auto; }
header { display: flex; flex-wrap: wrap; align-items: baseline; gap: 6px 16px; margin-bottom: 10px; }
h1 { font-size: 22px; margin: 0; letter-spacing: .02em; }
header p { margin: 0; color: var(--ink-dim); font-size: 14px; }
.tabs { display: flex; gap: 6px; margin: 0 0 10px; flex-wrap: wrap; }
.tabs button {
  font: inherit; color: var(--ink); background: var(--panel); border: 2px solid var(--panel-edge);
  padding: 6px 14px; cursor: pointer; border-radius: 0;
}
.tabs button[aria-selected="true"] { border-color: var(--violet); color: #fff; background: #3a3044; }
.tabs button:focus-visible, .basket button:focus-visible { outline: 2px solid var(--focus); outline-offset: 2px; }
.stage-wrap { position: relative; display: flex; justify-content: center; min-width: 0; }
.stage { position: relative; line-height: 0; }
canvas#view {
  image-rendering: pixelated; image-rendering: crisp-edges; display: block;
  border: 2px solid var(--panel-edge); background: #b2b2c4; touch-action: manipulation;
  max-width: 100%; height: auto;
}
.tip {
  position: absolute; z-index: 3; pointer-events: none; min-width: 170px; max-width: 250px;
  background: var(--parch); color: var(--parch-ink); border: 2px solid var(--parch-edge);
  box-shadow: 3px 3px 0 rgba(0,0,0,.35); padding: 8px 10px 9px; line-height: 1.3;
  display: none;
}
.tip.on { display: block; }
.tip .row { display: flex; gap: 8px; align-items: center; }
.tip img { width: 32px; height: 32px; image-rendering: pixelated; flex: none; }
.tip b { font-size: 15px; display: block; }
.tip .price { font-size: 14px; color: #6a3a1a; }
.tip .desc { font-size: 13px; margin-top: 5px; font-style: italic; }
.tip .hint { font-size: 12px; margin-top: 6px; color: #6a5a48; }
.tip button { pointer-events: auto; font: inherit; font-size: 13px; margin-top: 7px; background: #5a3a64; color: #fff;
  border: 2px solid #2a1a30; padding: 4px 10px; cursor: pointer; }
.layout { display: grid; grid-template-columns: minmax(0, 1fr); gap: 14px; margin-top: 12px; }
@media (min-width: 1100px) { .layout { grid-template-columns: minmax(0, 1fr) 300px; align-items: start; } }
.basket { background: var(--panel); border: 2px solid var(--panel-edge); padding: 12px 14px; }
.basket h2 { font-size: 17px; margin: 0 0 8px; }
.basket ul { list-style: none; margin: 0; padding: 0; }
.basket li { display: flex; align-items: center; gap: 8px; padding: 5px 0; border-bottom: 1px solid var(--panel-edge); }
.basket li img { width: 32px; height: 32px; image-rendering: pixelated; }
.basket li .n { flex: 1; }
.basket li .q button { font: inherit; width: 26px; height: 26px; background: #3a3444; color: var(--ink);
  border: 1px solid var(--panel-edge); cursor: pointer; }
.basket .empty { color: var(--ink-dim); font-style: italic; }
.basket .total { display: flex; justify-content: space-between; margin: 10px 0; font-size: 16px; }
.basket .buy { font: inherit; width: 100%; padding: 8px; background: #6a3e78; color: #fff; border: 2px solid #2a1a30;
  cursor: pointer; }
.basket .buy:disabled { opacity: .45; cursor: default; }
.thanks { margin-top: 10px; background: var(--parch); color: var(--parch-ink); border: 2px solid var(--parch-edge);
  padding: 8px 10px; font-style: italic; display: none; }
.thanks.on { display: block; }
.coin { color: var(--amber); }
footer { margin-top: 12px; color: var(--ink-dim); font-size: 13px; }
@media (prefers-reduced-motion: reduce) { * { transition: none !important; animation: none !important; } }
</style>
<meta name="viewport" content="width=device-width, initial-scale=1">
<main>
  <header>
    <h1>Ashwood Lumber Hut</h1>
    <p>The woodcutter sells what the dead forest gives: bark, syrup, wood and mushrooms. Hover or tap a thing to see it; click to put it in your basket.</p>
  </header>
  <div class="tabs" role="tablist" id="tabs"></div>
  <div class="layout">
    <div class="stage-wrap"><div class="stage" id="stage"><canvas id="view" width="640" height="360" aria-label="The lumber hut"></canvas><div class="tip" id="tip" role="status"></div></div></div>
    <aside class="basket" aria-label="Basket">
      <h2>Your basket</h2>
      <ul id="items"></ul>
      <div class="total"><span>Total</span><span id="total">0 <span class="coin">coins</span></span></div>
      <button class="buy" id="buy" disabled>Buy</button>
      <div class="thanks" id="thanks"></div>
    </aside>
  </div>
  <footer>Doors and arrows in the picture lead between the clearing, the shop and the yard.</footer>
</main>
<script>
const DATA = __DATA__;
const IMG = __IMAGES__;
const W = 640, H = 360;
const reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const cv = document.getElementById('view'), ctx = cv.getContext('2d');
ctx.imageSmoothingEnabled = false;
const tip = document.getElementById('tip');
const images = {};
let scene = DATA.start, frame = 0, hover = null, selected = null, last = 0;
const basket = new Map();
const goods = Object.fromEntries(DATA.goods.map(g => [g.id, g]));

function load(src) { return new Promise(r => { const im = new Image(); im.onload = () => r(im); im.src = src; }); }
async function loadAll() {
  const keys = Object.keys(IMG);
  await Promise.all(keys.map(async k => { images[k] = await load(IMG[k]); }));
}
function fitCanvas() {
  const wrap = document.querySelector('.stage-wrap');
  const avail = Math.max(160, wrap.clientWidth - 4);
  let s = avail / W;
  if (s >= 1) s = Math.max(1, Math.floor(s * 2) / 2);
  s = Math.min(s, 3);
  cv.style.width = Math.round(W * s) + 'px';
  cv.style.height = Math.round(H * s) + 'px';
}
function draw() {
  const sc = DATA.scenes[scene];
  ctx.clearRect(0, 0, W, H);
  for (const L of sc.layers) {
    const im = images[L.file];
    if (!im) continue;
    if (L.frames > 1) {
      const f = reduce ? 0 : frame % L.frames;
      const c = f % L.sheet_cols, r = Math.floor(f / L.sheet_cols);
      ctx.drawImage(im, c * L.w, r * L.h, L.w, L.h, L.x, L.y, L.w, L.h);
    } else {
      ctx.drawImage(im, L.x, L.y);
    }
  }
  const h = selected || hover;
  if (h) {
    const [x, y, w, hh] = h.rect;
    ctx.fillStyle = 'rgba(230,196,248,0.9)';
    for (let i = 0; i < w; i += 4) { ctx.fillRect(x + i, y - 1, 2, 1); ctx.fillRect(x + i, y + hh, 2, 1); }
    for (let i = 0; i < hh; i += 4) { ctx.fillRect(x - 1, y + i, 1, 2); ctx.fillRect(x + w, y + i, 1, 2); }
  }
}
function tick(t) {
  if (!reduce && t - last > 1000 / DATA.scenes[scene].fps) { frame = (frame + 1) % 96; last = t; draw(); }
  requestAnimationFrame(tick);
}
function at(px, py) {
  const sc = DATA.scenes[scene];
  for (const h of sc.hotspots.slice().reverse()) {
    const [x, y, w, hh] = h.rect;
    if (px >= x && px < x + w && py >= y && py < y + hh) return { kind: 'good', ...h };
  }
  for (const d of sc.doors) {
    const [x, y, w, hh] = d.rect;
    if (px >= x && px < x + w && py >= y && py < y + hh) return { kind: 'door', ...d };
  }
  return null;
}
function toCanvas(e) {
  const r = cv.getBoundingClientRect();
  return [(e.clientX - r.left) * W / r.width, (e.clientY - r.top) * H / r.height];
}
function showTip(h, e, touch) {
  if (!h) { tip.classList.remove('on'); return; }
  if (h.kind === 'door') {
    tip.innerHTML = `<b>${h.label}</b><div class="hint">${touch ? 'Tap again to go' : 'Click to go'}</div>`;
  } else {
    const g = goods[h.item];
    tip.innerHTML = `<div class="row"><img alt="" src="${IMG[g.icon]}"><div><b>${g.name}</b><span class="price">${g.price} coins</span></div></div>` +
      `<div class="desc">${g.desc}</div>` + (touch ? `<button type="button" id="tipadd">Add to basket</button>` : `<div class="hint">Click to add to your basket</div>`);
    if (touch) document.getElementById('tipadd').onclick = ev => { ev.stopPropagation(); add(h.item); };
  }
  const r = cv.getBoundingClientRect(), s = r.width / W;
  const [x, y, w, hh] = h.rect;
  let left = (x + w / 2) * s - 90, top = (y + hh) * s + 8;
  const sw = cv.clientWidth;
  left = Math.max(4, Math.min(left, sw - 260));
  if (top > r.height - 120) top = Math.max(4, y * s - 130);
  tip.style.left = left + 'px'; tip.style.top = top + 'px';
  tip.style.pointerEvents = touch ? 'auto' : 'none';
  tip.classList.add('on');
}
function go(to) { scene = to; hover = selected = null; showTip(null); setTabs(); draw(); }
function add(id) {
  basket.set(id, (basket.get(id) || 0) + 1);
  document.getElementById('thanks').classList.remove('on');
  renderBasket();
}
function renderBasket() {
  const ul = document.getElementById('items');
  ul.innerHTML = '';
  let total = 0;
  if (!basket.size) ul.innerHTML = '<li class="empty">Nothing yet. The shelves are full.</li>';
  for (const [id, q] of basket) {
    const g = goods[id]; total += g.price * q;
    const li = document.createElement('li');
    li.innerHTML = `<img alt="" src="${IMG[g.icon]}"><span class="n">${g.name}<br><small>${g.price} coins each</small></span>` +
      `<span class="q"><button type="button" aria-label="One fewer ${g.name}">-</button> ${q} <button type="button" aria-label="One more ${g.name}">+</button></span>`;
    const [minus, plus] = li.querySelectorAll('button');
    minus.onclick = () => { const n = basket.get(id) - 1; if (n <= 0) basket.delete(id); else basket.set(id, n); renderBasket(); };
    plus.onclick = () => { basket.set(id, basket.get(id) + 1); renderBasket(); };
    ul.appendChild(li);
  }
  document.getElementById('total').innerHTML = `${total} <span class="coin">coins</span>`;
  document.getElementById('buy').disabled = !basket.size;
}
document.getElementById('buy').onclick = () => {
  const n = [...basket.values()].reduce((a, b) => a + b, 0);
  const line = DATA.thanks[Math.floor(Math.random() * DATA.thanks.length)];
  const t = document.getElementById('thanks');
  t.textContent = `"${line}" - the woodcutter, wrapping your ${n} ${n === 1 ? 'thing' : 'things'} in bark paper.`;
  t.classList.add('on');
  basket.clear(); renderBasket();
};
function setTabs() {
  const tabs = document.getElementById('tabs');
  tabs.innerHTML = '';
  for (const k of Object.keys(DATA.scenes)) {
    const b = document.createElement('button');
    b.type = 'button'; b.role = 'tab'; b.textContent = DATA.scenes[k].title;
    b.setAttribute('aria-selected', k === scene ? 'true' : 'false');
    b.onclick = () => go(k);
    tabs.appendChild(b);
  }
}
let touchMode = false;
cv.addEventListener('pointermove', e => {
  if (e.pointerType !== 'mouse') return;
  const [x, y] = toCanvas(e);
  const h = at(x, y);
  if ((h && h.id) !== (hover && hover.id)) { hover = h; showTip(h, e, false); draw(); }
  cv.style.cursor = h ? 'pointer' : 'default';
});
cv.addEventListener('pointerleave', () => { if (!touchMode) { hover = null; showTip(null); draw(); } });
cv.addEventListener('pointerup', e => {
  const [x, y] = toCanvas(e);
  const h = at(x, y);
  touchMode = e.pointerType !== 'mouse';
  if (!h) { selected = null; showTip(null); draw(); return; }
  if (touchMode) {
    if (selected && selected.id === h.id) { if (h.kind === 'door') go(h.to); else add(h.item); return; }
    selected = h; showTip(h, e, true); draw(); return;
  }
  if (h.kind === 'door') go(h.to); else { add(h.item); }
});
window.addEventListener('resize', () => { fitCanvas(); showTip(null); });
(async () => {
  await loadAll();
  setTabs(); fitCanvas(); renderBasket(); draw();
  requestAnimationFrame(tick);
})();
</script>
'''


def build_page(hut_dir, shop):
    images = {}
    for sc in SCENES:
        for L in shop['scenes'][sc]['layers']:
            images[L['file']] = _uri(os.path.join(hut_dir, L['file']))
    items_dir = os.path.join(hut_dir, '..', 'items')
    for g in shop['goods']:
        images[g['icon']] = _uri(os.path.join(items_dir, os.path.basename(g['icon'])))
    html = PAGE.replace('__DATA__', json.dumps(shop)).replace('__IMAGES__', json.dumps(images))
    path = os.path.join(hut_dir, 'shop.html')
    with open(path, 'w') as fh:
        fh.write(html)
    return path, len(html.encode('utf-8'))


if __name__ == '__main__':
    hut = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'ashwood_forest', 'hut')
    shop = build_json(hut)
    p, n = build_page(hut, shop)
    print(p, round(n / 1e6, 2), 'MB')
