"""shop.json and shop.html for the Ashwood lumber hut, over the teahouse-format rooms.

shop.json: the goods (names, words, prices, icons), and for each view - the workshop, the shop and the
storage (the three rooms of hut/scene.json) and the clearing outside (the exterior sprite and the yard
props in front of the Ashwood window view) - its hotspots (every sellable prop: id, item, name, desc,
price, rect in the view's 640x360 coordinates, icon) and its doors to the other views.

shop.html: the playable shop as one self-contained file. Each view is drawn as a game would draw it:
the forest through the windows (parallax), the shell, the props by layer, the furniture, the posts,
then the lighting (room_light.py's multiply and add layers). Hover or tap a good for a parchment
tooltip, click to put it in the basket, buy for the woodcutter's thanks.

    python3 ash_shop_page.py [HUT_DIR]
"""
import base64
import io
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ash_goods as G                                            # noqa: E402

ROOMS = [('workshop', 'Workshop', 0), ('shop', 'Shop', 640), ('storage', 'Storage', 1280)]
CAMS = {'workshop': 0, 'shop': 800 + 160 - 320, 'storage': 1764 - 320}
THANKS = [
    "Mind the step on your way out. And come back when the mist lifts.",
    "That'll keep you warm. The ash gives what it has left, and we don't waste it.",
    "Good choice. Tap the syrup jar before you open it - it settles.",
    "Bark's best brewed slow. Don't let anyone tell you otherwise.",
    "Thank you kindly. The spirits are gone, but the wood remembers them.",
]
ACTION_LABELS = {'service_bell': 'Ring the bell for the woodcutter', 'paper_lantern_a': 'Nudge the lantern',
                 'paper_lantern_b': 'Nudge the lantern', 'red_lantern': 'Nudge the lantern',
                 'block_tackle': 'Give the block and tackle a push'}
# the clearing outside: (sprite, anchor x, anchor y, item or None)
YARD = [('sap_tree_1', 600, 292, 'ash_syrup_bottle'), ('woodpile', 82, 300, 'firewood_bundle'),
        ('sap_tree_0', 516, 304, 'ash_syrup_bottle'), ('exterior', 300, 318, None),
        ('plank_stack', 218, 334, 'ash_planks'), ('sawhorse', 40, 336, None), ('syrup_kettle', 446, 340, 'ash_syrup_jar'),
        ('chopping_block', 152, 348, None)]


def _png_uri(a):
    buf = io.BytesIO()
    Image.fromarray(np.ascontiguousarray(a), 'RGBA').save(buf, 'PNG', optimize=True)
    return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode('ascii')


def _file_uri(path):
    with open(path, 'rb') as fh:
        return 'data:image/png;base64,' + base64.b64encode(fh.read()).decode('ascii')


def _load(path):
    return np.asarray(Image.open(path).convert('RGBA'))


class Sheets:
    """Collects images for the page: each a (data URI, frame grid) record; long animations are thinned
    (every k-th frame, fps divided by k) to keep the page small."""

    def __init__(self):
        self.images = {}

    def add(self, key, frames, fps, max_frames=None):
        n = len(frames)
        k = 1
        if max_frames and n > max_frames:
            k = int(np.ceil(n / max_frames))
            frames = frames[::k]
        h, w = frames[0].shape[:2]
        cols = max(1, min(len(frames), 4096 // w))
        rows = -(-len(frames) // cols)
        sh = np.zeros((rows * h, cols * w, 4), np.uint8)
        for i, a in enumerate(frames):
            r, c = divmod(i, cols)
            sh[r * h:(r + 1) * h, c * w:(c + 1) * w] = a
        self.images[key] = dict(uri=_png_uri(sh), n=len(frames), fps=(fps or 6) / k, w=w, h=h, cols=cols)
        return key


def _frames_of(rec, base):
    """Frames of a scene.json layer / prop record."""
    n = rec.get('frames', 1)
    if n == 1 or 'sheet' not in rec:
        return [_load(os.path.join(base, rec['file']))]
    sh = _load(os.path.join(base, rec['sheet']))
    if rec.get('sheet_layout', '').startswith('frames stacked'):
        h = sh.shape[0] // n
        return [sh[i * h:(i + 1) * h] for i in range(n)]
    cols = rec.get('sheet_columns') or rec.get('sheet_cols')
    if cols and cols > 1:
        rows = -(-n // cols)
        h = sh.shape[0] // rows
        w = sh.shape[1] // cols
        return [sh[(i // cols) * h:(i // cols + 1) * h, (i % cols) * w:(i % cols + 1) * w] for i in range(n)]
    w = rec.get('w') or sh.shape[1] // n
    return [sh[:, i * w:(i + 1) * w] for i in range(n)]


def build(hut_dir):
    scene = json.load(open(os.path.join(hut_dir, 'scene.json')))
    S = Sheets()
    goods = {g[0]: dict(id=g[0], name=g[1], price=g[2], desc=g[3], kind=g[4], icon=f'../items/{g[0]}_32.png')
             for g in G.GOODS}
    for gid in goods:
        S.images['icon:' + gid] = dict(uri=_file_uri(os.path.join(hut_dir, '..', 'items', f'{gid}_32.png')), n=1, fps=0,
                                       w=32, h=32, cols=1)
    # the interior: window layers, shell, props, furniture, posts, lighting
    outs, room_layers = [], {}
    for l in scene['layers']:
        fr = _frames_of(l, hut_dir)
        if l['file'].startswith('layers/outside/'):
            light_layer = any(s in l['name'] for s in ('mist', 'wind', 'life'))      # small sheets: keep every frame
            key = S.add('out:' + l['name'], fr, l.get('fps', 8), max_frames=None if light_layer else 8)
            wo = l.get('window_offset', {})                    # the clearing outside uses the view unframed
            outs.append(dict(key=key, parallax=l['parallax'], x=l.get('x', 0), y=l.get('y', 0),
                             yx=l.get('x', 0) - wo.get('x', 0), yy=l.get('y', 0) - wo.get('y', 0)))
        elif l['name'] in ('10_room_shell', '20_counter', '30_foreground'):
            room_layers[l['name']] = S.add('room:' + l['name'], fr, l.get('fps', 6), max_frames=8)
    props = []
    for p in scene['props']:
        if not p.get('placed_by_default', True):
            continue
        key = S.add('prop:' + p['name'], _frames_of(p, hut_dir), p.get('fps', 6), max_frames=24)
        rec = dict(name=p['name'], key=key, layer=p['layer'], x=p['x'], y=p['y'])
        if p.get('anims'):                                       # the engine's named states, played on a click
            rec['anims'] = {}
            for state, an in p['anims'].items():
                sh = _load(os.path.join(hut_dir, an['sheet']))
                n, w = an['frames'], sh.shape[1] // an['frames']
                rec['anims'][state] = S.add(f'anim:{p["name"]}:{state}', [sh[:, i * w:(i + 1) * w] for i in range(n)], an['fps'])
        props.append(rec)
    lt = scene.get('lighting')
    light = None
    if lt:
        sh = _load(os.path.join(hut_dir, lt['shadow']))
        S.images['light:shadow'] = dict(uri=_png_uri(sh), n=1, fps=0, w=sh.shape[1], h=sh.shape[0], cols=1)
        ls = _load(os.path.join(hut_dir, lt['light_sheet']))
        n = lt['light_frames']
        h = ls.shape[0] // n
        S.add('light:add', [ls[i * h:(i + 1) * h] for i in range(n)], lt['light_fps'], max_frames=6)
        # each room's grade LUT (256x16, blue slices left to right), raw RGB bytes for the page's post pass
        luts = [base64.b64encode(np.ascontiguousarray(_load(os.path.join(hut_dir, p))[..., :3]).tobytes()).decode('ascii')
                for p in lt.get('luts', [])]
        light = dict(shadow='light:shadow', add='light:add', luts=luts)
    # hotspots per room: every prop that is a good
    views = {}
    for (vid, title, x0) in ROOMS:
        hs = []
        for p in scene['props']:
            if not (x0 <= p['x'] + p['w'] / 2 < x0 + 640):
                continue
            if p.get('item'):
                g = goods[p['item']]
                hs.append(dict(id=p['name'], item=p['item'], name=g['name'], desc=g['desc'], price=g['price'],
                               rect=[p['x'] - x0, p['y'], p['w'], p['h']], icon=g['icon'], layer=p['layer']))
            for i, row in enumerate(p.get('item_rows', [])):    # the price slate: each chalked row sells its good
                g = goods[row['item']]
                hs.append(dict(id=f"{p['name']}_{row['item']}", item=row['item'], name=g['name'], desc=g['desc'],
                               price=g['price'], rect=[p['x'] - x0, p['y'] + 1 + row['y'], p['w'], row['h']],
                               icon=g['icon'], layer=p['layer']))
        order = ['wall', 'ceiling', 'npc', 'floor', 'counter', 'front']
        hs.sort(key=lambda h_: order.index(h_['layer']))
        doors = []
        idx = [r[0] for r in ROOMS].index(vid)
        if idx > 0:
            doors.append(dict(id='left', to=ROOMS[idx - 1][0], rect=[0, 120, 28, 120], label=f'To the {ROOMS[idx - 1][1].lower()}',
                              arrow='left'))
        if idx < 2:
            doors.append(dict(id='right', to=ROOMS[idx + 1][0], rect=[612, 120, 28, 120], label=f'To the {ROOMS[idx + 1][1].lower()}',
                              arrow='right'))
        if vid == 'shop':
            doors.append(dict(id='out', to='outside', rect=[290, 334, 60, 26], label='Out to the clearing', arrow='down'))
        acts = [dict(id=p['name'], label=ACTION_LABELS.get(p['name'], 'Click it'), on_click=p['on_click'],
                     rect=[p['x'] - x0, p['y'], p['w'], p['h']])
                for p in scene['props'] if p.get('on_click') and x0 <= p['x'] + p['w'] / 2 < x0 + 640]
        views[vid] = dict(title=title, kind='room', x0=x0, cam=CAMS[vid], hotspots=hs, doors=doors, actions=acts)
    # the clearing outside: the forest, the cabin, the yard
    yard_dir = os.path.join(hut_dir, 'yard_props')
    ext_dir = os.path.join(hut_dir, 'exterior')
    ysprites = []
    yhs = []
    for (name, ax, ay, item) in YARD:
        if name == 'exterior':
            rec = json.load(open(os.path.join(ext_dir, 'lumber_hut.json')))
            sh = _load(os.path.join(ext_dir, rec['sheet']))
        else:
            rec = json.load(open(os.path.join(yard_dir, f'{name}.json')))
            sh = _load(os.path.join(yard_dir, rec['sheet']))
        w, h, cols, n = rec['w'], rec['h'], rec['sheet_cols'], rec['frames']
        fr = [sh[(i // cols) * h:(i // cols + 1) * h, (i % cols) * w:(i % cols + 1) * w] for i in range(n)]
        key = S.add('yard:' + name, fr, rec['fps'] or 1, max_frames=48)
        x, y = ax - rec['anchor'][0], ay - rec['anchor'][1]
        ysprites.append(dict(key=key, x=x, y=y))
        if item:
            g = goods[item]
            if name.startswith('sap_tree'):
                r = [x + w // 2 - 6, y + int(h * 0.55), 40, int(h * 0.3)]
            else:
                r = [x, y, w, h]
            yhs.append(dict(id=name, item=item, name=g['name'], desc=g['desc'], price=g['price'], rect=r, icon=g['icon'],
                            layer='front'))
        if name == 'exterior':
            door = rec['door']
            ext_door = [x + door[0] - 14, y + door[1] - 44, 28, 46]
    views['outside'] = dict(title='Outside', kind='yard', hotspots=yhs, actions=[],
                            doors=[dict(id='door', to='shop', rect=ext_door, label='Into the shop', arrow='up')])
    shop = dict(title='Ashwood Lumber Hut', place="The Ashwood Forest: the woodcutter's hut and shop, its first location",
                screen=[640, 360], strip=[1920, 360], start='shop', currency='coins',
                goods=list(goods.values()), thanks=THANKS, views=views,
                note='Rooms are hut/scene.json (the teahouse format); hotspot rects are in each view\'s 640x360 '
                     'coordinates (rooms: strip x minus the room\'s x0). The clearing is the exterior sprite and the '
                     'yard props (hut/exterior, hut/yard_props) in front of ashwood_forest/window_view.')
    draw = dict(outside_layers=outs, room_layers=room_layers, props=props, light=light, yard=ysprites,
                forest=[o for o in outs])
    with open(os.path.join(hut_dir, 'shop.json'), 'w') as fh:
        json.dump(shop, fh, indent=1)
    return shop, draw, S


PAGE = r'''<title>Ashwood Lumber Hut</title>
<style>
:root {
  color-scheme: dark;
  --bg: #1c1a22;
  --panel: #2a2632;
  --panel-edge: #423e4a;
  --ink: #ece8e2;
  --ink-dim: #b4b0b6;
  --violet: #be86e4;
  --amber: #f2ac52;
  --parch: #ecdcb0;
  --parch-ink: #3a2a22;
  --parch-edge: #8a7458;
  --focus: #e6c4f8;
}
* { box-sizing: border-box; }
body {
  margin: 0; background: var(--bg); color: var(--ink);
  font: 15px/1.45 Georgia, 'Iowan Old Style', 'Palatino Linotype', serif;
  padding-top: 16px; padding-bottom: 24px;
  padding-left: max(16px, env(safe-area-inset-left, 0px));
  padding-right: max(16px, env(safe-area-inset-right, 0px));
}
main { max-width: 1960px; margin: 0 auto; }
header { display: flex; flex-wrap: wrap; align-items: baseline; gap: 6px 16px; margin-bottom: 10px; }
h1 { font-size: 22px; margin: 0; }
header p { margin: 0; color: var(--ink-dim); font-size: 14px; }
.tabs { display: flex; gap: 6px; margin: 0 0 10px; flex-wrap: wrap; }
.tabs button { font: inherit; color: var(--ink); background: var(--panel); border: 2px solid var(--panel-edge);
  padding: 6px 14px; cursor: pointer; }
.tabs button[aria-selected="true"] { border-color: var(--violet); color: #fff; background: #3a3044; }
.tabs button:focus-visible, .basket button:focus-visible { outline: 2px solid var(--focus); outline-offset: 2px; }
.layout { display: grid; grid-template-columns: minmax(0, 1fr); gap: 14px; }
@media (min-width: 1660px) { .layout { grid-template-columns: minmax(0, 1fr) 300px; align-items: start; } }
.stage-wrap { position: relative; display: flex; justify-content: center; min-width: 0; }
.stage { position: relative; line-height: 0; }
canvas#view { image-rendering: pixelated; image-rendering: crisp-edges; display: block; max-width: 100%; height: auto;
  border: 2px solid var(--panel-edge); background: #b2b2c4; touch-action: manipulation; }
.tip { position: absolute; z-index: 3; pointer-events: none; min-width: 170px; max-width: 250px; display: none;
  background: var(--parch); color: var(--parch-ink); border: 2px solid var(--parch-edge);
  box-shadow: 3px 3px 0 rgba(0,0,0,.35); padding: 8px 10px 9px; line-height: 1.3; }
.tip.on { display: block; }
.tip .row { display: flex; gap: 8px; align-items: center; }
.tip img { width: 32px; height: 32px; image-rendering: pixelated; flex: none; }
.tip b { font-size: 15px; display: block; }
.tip .price { font-size: 14px; color: #6a3a1a; }
.tip .desc { font-size: 13px; margin-top: 5px; font-style: italic; }
.tip .hint { font-size: 12px; margin-top: 6px; color: #6a5a48; }
.tip button { pointer-events: auto; font: inherit; font-size: 13px; margin-top: 7px; background: #5a3a64; color: #fff;
  border: 2px solid #2a1a30; padding: 4px 10px; cursor: pointer; }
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
.basket .buy { font: inherit; width: 100%; padding: 8px; background: #6a3e78; color: #fff; border: 2px solid #2a1a30; cursor: pointer; }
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
    <div class="stage-wrap"><div class="stage"><canvas id="view" width="640" height="360" aria-label="The lumber hut"></canvas><div class="tip" id="tip" role="status"></div></div></div>
    <aside class="basket" aria-label="Basket">
      <h2>Your basket</h2>
      <ul id="items"></ul>
      <div class="total"><span>Total</span><span id="total">0 <span class="coin">coins</span></span></div>
      <button class="buy" id="buy" disabled>Buy</button>
      <div class="thanks" id="thanks"></div>
    </aside>
  </div>
  <footer>The arrows at the edges lead between the workshop, the shop and the storage; the shop's door opens on the clearing. Ring the bell on the counter if nobody comes; nudge a lantern and it swings.</footer>
</main>
<script>
const SHOP = __SHOP__;
const DRAW = __DRAW__;
const IMGS = __IMAGES__;
const W = 640, H = 360;
const reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const cv = document.getElementById('view'), ctx = cv.getContext('2d', { willReadFrequently: true });
ctx.imageSmoothingEnabled = false;
const tip = document.getElementById('tip');
const img = {};
let view = SHOP.start, hover = null, selected = null, t0 = performance.now(), touchMode = false;
const basket = new Map();
const playing = {};          // prop name -> {play, t0}: a state from the prop's anims, then back to its loop
const goods = Object.fromEntries(SHOP.goods.map(g => [g.id, g]));
function load(src) { return new Promise(r => { const im = new Image(); im.onload = () => r(im); im.src = src; }); }
async function loadAll() { await Promise.all(Object.keys(IMGS).map(async k => { img[k] = await load(IMGS[k].uri); })); }
function frameOf(key, t) {
  const m = IMGS[key];
  const i = (reduce || m.n <= 1) ? 0 : Math.floor(t * m.fps) % m.n;
  return [img[key], (i % m.cols) * m.w, Math.floor(i / m.cols) * m.h, m.w, m.h];
}
function blit(key, x, y, t) {
  const [im, sx, sy, w, h] = frameOf(key, t);
  ctx.drawImage(im, sx, sy, w, h, Math.round(x), Math.round(y), w, h);
}
function drawRoom(v, t) {
  const x0 = v.x0;
  for (const o of DRAW.outside_layers) {
    const m = IMGS[o.key];
    let x = (((Math.round(v.cam * (1 - o.parallax)) % 1280) + 1280) % 1280) - 1280 - x0;
    while (x < W) { blit(o.key, x + o.x, o.y, t); x += 1280; }
  }
  blit(DRAW.room_layers['10_room_shell'], -x0, 0, t);
  const order = ['wall', 'ceiling', '@counter', 'npc', 'floor', 'counter', 'front'];
  for (const L of order) {
    if (L === '@counter') { blit(DRAW.room_layers['20_counter'], -x0, 0, t); continue; }
    for (const p of DRAW.props) {
      if (p.layer !== L || p.x + IMGS[p.key].w <= x0 || p.x >= x0 + W) continue;
      const pl = playing[p.name];
      if (pl && p.anims && p.anims[pl.play]) {
        const k = p.anims[pl.play], m = IMGS[k], i = Math.floor((t - pl.t0) * m.fps);
        if (i < m.n) { ctx.drawImage(img[k], (i % m.cols) * m.w, Math.floor(i / m.cols) * m.h, m.w, m.h, p.x - x0, p.y, m.w, m.h); continue; }
        delete playing[p.name];
      }
      blit(p.key, p.x - x0, p.y, t);
    }
  }
  blit(DRAW.room_layers['30_foreground'], -x0, 0, t);
  if (DRAW.light) {
    ctx.globalCompositeOperation = 'multiply'; blit(DRAW.light.shadow, -x0, 0, t);
    ctx.globalCompositeOperation = 'lighter'; blit(DRAW.light.add, -x0, 0, t);
    ctx.globalCompositeOperation = 'source-over';
    const lut = LUTS[Math.round(x0 / W)];
    if (lut) grade(lut);
  }
}
// the room's grade: room_light.py's 16x16x16 LUT, sampled trilinearly as a shader would
const LUTS = ((DRAW.light && DRAW.light.luts) || []).map(b64 => {
  const s = atob(b64), a = new Float32Array(s.length);
  for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
  return a;
});
function grade(L) {
  const d = ctx.getImageData(0, 0, W, H), p = d.data;
  for (let i = 0; i < p.length; i += 4) {
    const r = p[i] * 15 / 255, g = p[i + 1] * 15 / 255, b = p[i + 2] * 15 / 255;
    const r0 = r | 0, g0 = g | 0, b0 = b | 0;
    const r1 = Math.min(r0 + 1, 15), g1 = Math.min(g0 + 1, 15), b1 = Math.min(b0 + 1, 15);
    const fr = r - r0, fg = g - g0, fb = b - b0;
    const a00 = (g0 * 256 + b0 * 16) * 3, a10 = (g1 * 256 + b0 * 16) * 3, a01 = (g0 * 256 + b1 * 16) * 3, a11 = (g1 * 256 + b1 * 16) * 3;
    const x0 = r0 * 3, x1 = r1 * 3;
    for (let c = 0; c < 3; c++) {
      const v0 = (L[a00 + x0 + c] * (1 - fr) + L[a00 + x1 + c] * fr) * (1 - fg) + (L[a10 + x0 + c] * (1 - fr) + L[a10 + x1 + c] * fr) * fg;
      const v1 = (L[a01 + x0 + c] * (1 - fr) + L[a01 + x1 + c] * fr) * (1 - fg) + (L[a11 + x0 + c] * (1 - fr) + L[a11 + x1 + c] * fr) * fg;
      p[i + c] = v0 * (1 - fb) + v1 * fb + 0.5;
    }
  }
  ctx.putImageData(d, 0, 0);
}
function drawYard(t) {
  for (const o of DRAW.forest) {
    let x = 0;
    while (x < W) { blit(o.key, x + o.yx, o.yy, t); x += 1280; }
  }
  for (const s of DRAW.yard) blit(s.key, s.x, s.y, t);
}
function arrow(d) {
  const [x, y, w, h] = d.rect;
  ctx.fillStyle = 'rgba(236,220,176,0.85)';
  const cx = x + w / 2, cy = y + h / 2;
  ctx.beginPath();
  if (d.arrow === 'left') { ctx.moveTo(cx - 6, cy); ctx.lineTo(cx + 5, cy - 9); ctx.lineTo(cx + 5, cy + 9); }
  else if (d.arrow === 'right') { ctx.moveTo(cx + 6, cy); ctx.lineTo(cx - 5, cy - 9); ctx.lineTo(cx - 5, cy + 9); }
  else if (d.arrow === 'down') { ctx.moveTo(cx, cy + 6); ctx.lineTo(cx - 9, cy - 5); ctx.lineTo(cx + 9, cy - 5); }
  else { ctx.moveTo(cx, cy - 7); ctx.lineTo(cx - 9, cy + 5); ctx.lineTo(cx + 9, cy + 5); }
  ctx.fill();
}
function draw() {
  const t = (performance.now() - t0) / 1000;
  const v = SHOP.views[view];
  ctx.clearRect(0, 0, W, H);
  if (v.kind === 'room') drawRoom(v, t); else drawYard(t);
  for (const d of v.doors) arrow(d);
  const h = selected || hover;
  if (h) {
    const [x, y, w, hh] = h.rect;
    ctx.fillStyle = 'rgba(230,196,248,0.95)';
    for (let i = 0; i < w; i += 4) { ctx.fillRect(x + i, y - 1, 2, 1); ctx.fillRect(x + i, y + hh, 2, 1); }
    for (let i = 0; i < hh; i += 4) { ctx.fillRect(x - 1, y + i, 1, 2); ctx.fillRect(x + w, y + i, 1, 2); }
  }
}
function tick() { draw(); if (!reduce) setTimeout(() => requestAnimationFrame(tick), 1000 / 12); }
function at(px, py) {
  const v = SHOP.views[view];
  for (const d of v.doors) { const [x, y, w, h] = d.rect; if (px >= x && px < x + w && py >= y && py < y + h) return { kind: 'door', ...d }; }
  for (const a of v.actions) { const [x, y, w, h] = a.rect; if (px >= x && px < x + w && py >= y && py < y + h) return { kind: 'action', ...a }; }
  for (const h of v.hotspots.slice().reverse()) { const [x, y, w, hh] = h.rect; if (px >= x && px < x + w && py >= y && py < y + hh) return { kind: 'good', ...h }; }
  return null;
}
function fitCanvas() {
  const wrap = document.querySelector('.stage-wrap');
  let s = Math.max(160, wrap.clientWidth - 4) / W;
  if (s >= 1) s = Math.floor(s);                       // whole pixels whenever the screen allows
  s = Math.min(s, 3);
  cv.style.width = Math.round(W * s) + 'px'; cv.style.height = Math.round(H * s) + 'px';
}
function toCanvas(e) { const r = cv.getBoundingClientRect(); return [(e.clientX - r.left) * W / r.width, (e.clientY - r.top) * H / r.height]; }
function showTip(h, touch) {
  if (!h) { tip.classList.remove('on'); return; }
  if (h.kind === 'door') tip.innerHTML = `<b>${h.label}</b><div class="hint">${touch ? 'Tap again to go' : 'Click to go'}</div>`;
  else if (h.kind === 'action') tip.innerHTML = `<b>${h.label}</b>`;
  else {
    const g = goods[h.item];
    tip.innerHTML = `<div class="row"><img alt="" src="${IMGS['icon:' + g.id].uri}"><div><b>${g.name}</b><span class="price">${g.price} coins</span></div></div>` +
      `<div class="desc">${g.desc}</div>` + (touch ? `<button type="button" id="tipadd">Add to basket</button>` : `<div class="hint">Click to add to your basket</div>`);
    if (touch) document.getElementById('tipadd').onclick = ev => { ev.stopPropagation(); add(h.item); poke(h); };
  }
  const r = cv.getBoundingClientRect(), s = r.width / W;
  const [x, y, w, hh] = h.rect;
  let left = (x + w / 2) * s - 90, top = (y + hh) * s + 8;
  left = Math.max(4, Math.min(left, cv.clientWidth - 260));
  if (top > r.height - 120) top = Math.max(4, y * s - 130);
  tip.style.left = left + 'px'; tip.style.top = top + 'px';
  tip.style.pointerEvents = touch ? 'auto' : 'none';
  tip.classList.add('on');
}
function act(a) {
  const t = (performance.now() - t0) / 1000;
  for (const c of a.on_click) playing[c.prop] = { play: c.play, t0: t };
  if (reduce) { draw(); setTimeout(() => { for (const c of a.on_click) delete playing[c.prop]; draw(); }, 1200); }
}
function poke(h) {           // a bought good reacts: it hops (or swings) and settles - its anims.react
  const p = DRAW.props.find(q => q.name === h.id);
  if (p && p.anims && p.anims.react) playing[p.name] = { play: 'react', t0: (performance.now() - t0) / 1000 };
}
function go(to) { view = to; hover = selected = null; showTip(null); setTabs(); draw(); }
function add(id) { basket.set(id, (basket.get(id) || 0) + 1); document.getElementById('thanks').classList.remove('on'); renderBasket(); }
function renderBasket() {
  const ul = document.getElementById('items'); ul.innerHTML = ''; let total = 0;
  if (!basket.size) ul.innerHTML = '<li class="empty">Nothing yet. The shelves are full.</li>';
  for (const [id, q] of basket) {
    const g = goods[id]; total += g.price * q;
    const li = document.createElement('li');
    li.innerHTML = `<img alt="" src="${IMGS['icon:' + id].uri}"><span class="n">${g.name}<br><small>${g.price} coins each</small></span>` +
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
  const line = SHOP.thanks[Math.floor(Math.random() * SHOP.thanks.length)];
  const el = document.getElementById('thanks');
  el.textContent = `"${line}" - the woodcutter, wrapping your ${n} ${n === 1 ? 'thing' : 'things'} in bark paper.`;
  el.classList.add('on'); basket.clear(); renderBasket();
};
function setTabs() {
  const tabs = document.getElementById('tabs'); tabs.innerHTML = '';
  for (const k of ['outside', 'workshop', 'shop', 'storage']) {
    const b = document.createElement('button'); b.type = 'button'; b.setAttribute('role', 'tab');
    b.textContent = SHOP.views[k].title; b.setAttribute('aria-selected', k === view ? 'true' : 'false');
    b.onclick = () => go(k); tabs.appendChild(b);
  }
}
cv.addEventListener('pointermove', e => {
  if (e.pointerType !== 'mouse') return;
  const [x, y] = toCanvas(e); const h = at(x, y);
  if ((h && h.id) !== (hover && hover.id)) { hover = h; showTip(h, false); draw(); }
  cv.style.cursor = h ? 'pointer' : 'default';
});
cv.addEventListener('pointerleave', () => { if (!touchMode) { hover = null; showTip(null); draw(); } });
cv.addEventListener('pointerup', e => {
  const [x, y] = toCanvas(e); const h = at(x, y);
  touchMode = e.pointerType !== 'mouse';
  if (!h) { selected = null; showTip(null); draw(); return; }
  if (h.kind === 'action') { act(h); return; }
  if (touchMode) {
    if (selected && selected.id === h.id) { if (h.kind === 'door') go(h.to); else { add(h.item); poke(h); } return; }
    selected = h; showTip(h, true); draw(); return;
  }
  if (h.kind === 'door') go(h.to); else { add(h.item); poke(h); }
});
window.addEventListener('resize', () => { fitCanvas(); showTip(null); });
(async () => { await loadAll(); setTabs(); fitCanvas(); renderBasket(); draw(); tick(); })();
</script>
'''


def build_page(hut_dir):
    shop, draw, S = build(hut_dir)
    html = PAGE.replace('__SHOP__', json.dumps(shop)).replace('__DRAW__', json.dumps(draw)).replace(
        '__IMAGES__', json.dumps(S.images))
    path = os.path.join(hut_dir, 'shop.html')
    with open(path, 'w') as fh:
        fh.write(html)
    return path, len(html.encode('utf-8'))


if __name__ == '__main__':
    hut = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'ashwood_forest', 'hut')
    p, n = build_page(hut)
    print(p, round(n / 1e6, 2), 'MB')
