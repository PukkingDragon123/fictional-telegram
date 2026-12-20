"""The brewer's view: you stand behind the cook-room counter, your tools under your hands, the
fire spirit's furnace at your left, the customer's seat across the bench and the teahouse beyond.

    python3 teahouse-assets/generator/brew_station.py            # everything (needs numpy, scipy, numba, ffmpeg)
    python3 teahouse-assets/generator/brew_station.py --quick    # layers, sheets and json, no previews

Writes teahouse-assets/brew_station/:

    layers/00_window_view(_sheet).png   the outside, seen through the back window (remake/layers/outside)
    layers/10_room.png                  the seating room, its window panes left clear
    layers/20_bench.png                 the counter, the furnace (mouth left clear) and the tools on it
    props/*                             the animated parts (sheets) and the reused fire-spirit sheets
    lighting/61_fire_flicker_add_sheet.png, 62_brazier_flicker_add_sheet.png
                                        the extra light of the furnace / brazier flicker (additive)
    lighting/grade_brew.png             the colour grade as a LUT (already baked into the layers; use it
                                        on NPC sprites so customers sit in the same light)
    scene.json                          layers and props in draw order, anchors, hot spots
    preview/                            stills at 3x, 6x crops of every prop, a looping GIF, a 1080p MP4
    brew_station.html                   a viewer that plays the layers

The scene is built in one 3D room (brew_station_kit: one camera, one vanishing point) - see
brew_station_bench / _room / _props for the art, _light for the light and _fx for the motion.
"""
import json
import math
import os
import sys
import time

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'brew_station')

import brew_station_kit as K                          # noqa: E402
import brew_station_bench as B                        # noqa: E402
import brew_station_room as RM                        # noqa: E402
import brew_station_props as PR                       # noqa: E402
import brew_station_light as LT                       # noqa: E402
import brew_station_fx as FX                          # noqa: E402

W, H = K.W, K.H
FPS = 10
LOOP = 96                     # the master loop: 9.6 s; every animation's loop divides it
OUTSIDE_OFF = (220, 54)       # outside panorama px shown at screen (0, 0) through the window
LANTERNS = [(-0.62, 1.95, 2.0), (0.64, 1.93, 2.05)]


def _save(arr, *parts):
    p = os.path.join(OUT, *parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    Image.fromarray(np.asarray(arr, np.uint8)).save(p, optimize=True)
    return os.path.relpath(p, OUT)


def build_static(log=print):
    t0 = time.time()
    room = K.Layer('10_room')
    orect = {}
    RM.room_layer(room, orect)
    seat = RM.stool_layer(room)
    log(f'  room {time.time() - t0:.1f}s')
    bench = K.Layer('20_bench')
    rng = np.random.default_rng(5)
    B.counter_layer(bench, ROOT)
    B.counter_marks(bench, rng)
    fur = B.furnace_layer(bench, ROOT, rng)
    log(f'  counter + furnace {time.time() - t0:.1f}s')
    PR.SPOTS.clear()
    PR.all_props(bench, np.random.default_rng(9))
    log(f'  props {time.time() - t0:.1f}s')
    # the furnace mouth stays clear for the fire / spirit / coal sheets
    bench.rgba[fur['mouth']] = 0
    bench.z[fur['mouth']] = np.inf
    bench.kind[fur['mouth']] = 0
    return dict(room=room, bench=bench, orect=orect, seat=seat, mouth=fur['mouth'], spots=dict(PR.SPOTS))


def fire_levels():
    """how bright the furnace fire is on each frame of its 12-frame sheet (relative), so the light it
    throws on the room can flicker with it"""
    sh = np.asarray(_sheet_cache(os.path.join(ROOT, 'remake/props/room1/furnace_fire_sheet.png')), float)
    n = sh.shape[1] // 180
    lv = []
    for k in range(n):
        fr = sh[:, k * 180:(k + 1) * 180]
        a = fr[..., 3] / 255
        lum = (fr[..., 0] * 0.3 + fr[..., 1] * 0.59 + fr[..., 2] * 0.11) * a
        lv.append(lum.sum() / max(1.0, a.sum()))
    lv = np.array(lv)
    return lv / lv.mean()


def light_static(S, kf=0.8, kb=0.75, log=print):
    """bake the light into the room and bench layers; kf / kb are the furnace and brazier levels
    baked in (the flicker sheets add what is above them)"""
    room, bench = S['room'], S['bench']
    zbuf = np.where(np.isfinite(bench.z), bench.z, room.z)
    Ls = LT.scene_lights(S['spots'], B.MOUTH, RM.WIN, LANTERNS)
    out = {}
    parts = {}
    for L in (room, bench):
        amb, mask = LT.ambient_ao(L, zbuf)
        Vs, _ = LT.light_layer(L, zbuf, Ls, groups=('static',))
        Vf, _ = LT.light_layer(L, zbuf, Ls, groups=('fire',))
        Vb, _ = LT.light_layer(L, zbuf, Ls, groups=('brazier',))
        parts[L.name] = (amb, Vs, Vf, Vb, mask)
        out[L.name] = LT.apply(L.rgba, amb + Vs + Vf * kf + Vb * kb, mask)
    log('  lit')
    return out, parts, zbuf


def relight(S, parts, kf, kb):
    """the room + bench composite at the given fire / brazier levels"""
    img = np.zeros((H, W, 4), np.uint8)
    for L in (S['room'], S['bench']):
        amb, Vs, Vf, Vb, mask = parts[L.name]
        lit = LT.apply(L.rgba, amb + Vs + Vf * kf + Vb * kb, mask)
        over(img, lit, 0, 0)
    return img


def over(dst, src, x, y):
    """alpha-composite src (RGBA uint8) onto dst (RGBA uint8) at x, y, clipped to dst"""
    h, w = src.shape[:2]
    H_, W_ = dst.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W_, x + w), min(H_, y + h)
    if x0 >= x1 or y0 >= y1:
        return dst
    s = src[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    d = dst[y0:y1, x0:x1].astype(np.float32)
    a = s[..., 3:4] / 255.0
    da = d[..., 3:4] / 255.0
    oa = a + da * (1 - a)
    rgb = (s[..., :3] * a + d[..., :3] * da * (1 - a)) / np.maximum(oa, 1e-6)
    dst[y0:y1, x0:x1, :3] = np.clip(rgb + 0.5, 0, 255).astype(np.uint8)
    dst[y0:y1, x0:x1, 3] = np.clip(oa[..., 0] * 255 + 0.5, 0, 255).astype(np.uint8)
    return dst


def add(dst, src, x, y):
    """additive light (the canvas 'lighter' blend) of src's rgb where its alpha is set"""
    h, w = src.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    s = src[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.int32)
    m = s[..., 3:4] > 0
    d = dst[y0:y1, x0:x1, :3].astype(np.int32)
    dst[y0:y1, x0:x1, :3] = np.clip(d + s[..., :3] * m, 0, 255).astype(np.uint8)
    return dst


def outside_frame(f, n=LOOP):
    """the outside as seen through the window at loop frame f (each layer re-timed to fit the loop)"""
    od = os.path.join(ROOT, 'remake', 'layers', 'outside')
    sc = json.load(open(os.path.join(ROOT, 'remake', 'scene.json')))
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ox, oy = OUTSIDE_OFF
    for L in sc['layers']:
        if not L['file'].startswith('layers/outside'):
            continue
        frames = L.get('frames', 1)
        y = L.get('y', 0)
        if frames > 1:
            loops = max(1, round(n / FPS * L.get('fps', 6) / frames))
            k = int(f * frames * loops // n) % frames
            sh = _sheet_cache(os.path.join(ROOT, 'remake', L['sheet']))
            cols = L.get('sheet_cols', 1)
            fw, fh = L['w'], L['h']
            fr = sh.crop(((k % cols) * fw, (k // cols) * fh, (k % cols) * fw + fw, (k // cols) * fh + fh))
        else:
            fr = _sheet_cache(os.path.join(ROOT, 'remake', L['file']))
        img.alpha_composite(fr, (-ox, y - oy)) if -ox >= 0 else img.paste(fr, (-ox, y - oy), fr)
    return np.array(img)


_SC = {}


def _sheet_cache(p):
    if p not in _SC:
        _SC[p] = Image.open(p).convert('RGBA')
    return _SC[p]


def sheet(frames, cols=12):
    n = len(frames)
    h, w = frames[0].shape[:2]
    cols = min(cols, n)
    rows = (n + cols - 1) // cols
    out = np.zeros((rows * h, cols * w, 4), np.uint8)
    for k, fr in enumerate(frames):
        r, c = divmod(k, cols)
        out[r * h:(r + 1) * h, c * w:(c + 1) * w] = fr
    return out


def frames_of(path, fw, fh, n=None, cols=None):
    sh = np.asarray(_sheet_cache(path))
    cols = cols or sh.shape[1] // fw
    n = n or cols * (sh.shape[0] // fh)
    return [sh[(k // cols) * fh:(k // cols + 1) * fh, (k % cols) * fw:(k % cols + 1) * fw].copy() for k in range(n)]


def bbox_of(frames, pad=0):
    m = np.zeros(frames[0].shape[:2], bool)
    for fr in frames:
        m |= fr[..., 3] > 0
    ys, xs = np.nonzero(m)
    return xs.min() - pad, ys.min() - pad, xs.max() + 1 + pad, ys.max() + 1 + pad


FIRE_DESC = {
    'furnace_fire': 'inside the furnace: firebrick, charred logs, the coal bed, flames at the sides (reused from '
                    'remake/props/room1; the middle is left clear for the spirit)',
    'stove_heat_mouth': 'heat shimmer inside the furnace mouth (remake stove_heat calm, clipped to the opening)',
    'hedgehog_spirit': 'the hedgehog fire spirit sitting in the coals (ashwood_forest/hedgehog_spirit idle; every '
                       'other anim of that set fits the same box: x, y = anchor - (56, 108))',
    'furnace_coals': 'the front of the coal bed, drawn over the spirit\'s feet so she sits IN the coals',
}


def build_all(quick=False, log=print):
    t0 = time.time()
    S = build_static(log)
    rng = np.random.default_rng(3)
    # ---- the motion first: the brazier's breath sets its light level per frame
    log('  fx ...')
    brz, bf = FX.brazier_glow(S['spots'], S['bench'], np.random.default_rng(11))
    fl = fire_levels()
    kf_f = 0.8 * fl                                    # furnace light level per fire frame
    kb_f = 0.75 * bf / bf.mean()                       # brazier light level per master frame
    kf0, kb0 = float(kf_f.min()), float(kb_f.min())
    lit, parts, zbuf = light_static(S, kf0, kb0, log)
    # the furnace mouth: a deep firebox colour under the fire sheet (never the room behind)
    mouth = S['mouth']
    lit['20_bench'][mouth] = (30, 18, 22, 255)
    base = relight(S, parts, kf0, kb0)
    base[mouth] = (30, 18, 22, 255)
    # ---- flicker: what the brighter furnace / brazier add over the baked minimum, only where that
    # light really reaches (elsewhere the band changes would just crawl)
    log('  flicker ...')
    onb = S['bench'].rgba[..., 3] > 0

    def vis(k):
        return np.where(onb[..., None], parts['20_bench'][k], parts['10_room'][k])

    def lum(v):
        return v[..., 0] * 0.3 + v[..., 1] * 0.59 + v[..., 2] * 0.11
    from scipy.ndimage import binary_dilation, binary_opening
    fmask = binary_dilation(binary_opening(lum(vis(2)) > 0.09, iterations=1), iterations=1)
    bmask = binary_dilation(binary_opening(lum(vis(3)) > 0.05, iterations=1), iterations=1)
    fire_add = []
    for k in range(len(kf_f)):
        img = relight(S, parts, float(kf_f[k]), kb0)
        d = np.clip(img[..., :3].astype(int) - base[..., :3].astype(int), 0, 255)
        a = np.zeros((H, W, 4), np.uint8)
        a[..., :3] = d
        a[..., 3] = np.where(d.max(-1) > 0, 255, 0)
        a[mouth | ~fmask] = 0
        fire_add.append(a)
    brz_add = []
    for f in range(LOOP):
        img = relight(S, parts, kf0, float(kb_f[f]))
        d = np.clip(img[..., :3].astype(int) - base[..., :3].astype(int), 0, 255)
        a = np.zeros((H, W, 4), np.uint8)
        a[..., :3] = d
        a[..., 3] = np.where(d.max(-1) > 0, 255, 0)
        a[~bmask] = 0
        brz_add.append(a)
    fx0, fy0, fx1, fy1 = bbox_of(fire_add)
    bx0, by0, bx1, by1 = bbox_of(brz_add)
    fire_add = [a[fy0:fy1, fx0:fx1] for a in fire_add]
    brz_add = [a[by0:by1, bx0:bx1] for a in brz_add]
    log(f'  flicker boxes fire {fx0, fy0, fx1 - fx0, fy1 - fy0} brazier {bx0, by0, bx1 - bx0, by1 - by0}')
    # ---- the rest of the motion
    fx = dict(brazier_coals=brz)
    fx['kettle_steam'] = FX.steam(S['spots'], np.random.default_rng(21))
    slab_y = int(round(K.proj(0, K.Yh(B.F_TOP - B.SLAB_T), B.FZ)[1]))
    fx['furnace_smoke'] = FX.furnace_smoke(B.MOUTH, slab_y + 1, np.random.default_rng(31))
    for L in FX.lanterns(LANTERNS, np.random.default_rng(41)):
        fx[L['name']] = L
    fx['herbs_overhead'] = FX.herbs(np.random.default_rng(51))
    clip = S['bench'].rgba[..., 3] == 0
    fx['dust_motes'] = FX.motes(S['orect']['box'], int(round(K.proj(0, K.YC, K.Z_FAR)[1])), clip,
                                np.random.default_rng(61))
    log(f'  fx done {time.time() - t0:.1f}s')
    # ---- the fire spirit's furnace (reused sheets)
    r1 = os.path.join(ROOT, 'remake/props/room1')
    hs = os.path.join(ROOT, 'ashwood_forest/hedgehog_spirit')
    fire = frames_of(os.path.join(r1, 'furnace_fire_sheet.png'), 180, 125)
    coals = frames_of(os.path.join(r1, 'furnace_coals_sheet.png'), 180, 125)
    heat = frames_of(os.path.join(r1, 'stove_heat_calm_sheet.png'), 180, 125)
    mloc = mouth[B.FIRE_SY:B.FIRE_SY + 125, :]
    mclip = np.zeros((125, 180), bool)
    x_a = max(0, B.FIRE_SX)
    mclip[:, x_a - B.FIRE_SX:] = mloc[:, x_a:B.FIRE_SX + 180]
    for fr in heat:
        fr[~mclip, 3] = 0
    # the remake's fire sheet also curls smoke out over its furnace's wooden top: not on this furnace
    from scipy.ndimage import binary_dilation as _dil
    mclip2 = _dil(mclip, iterations=2)
    for fr in fire:
        fr[~mclip2, 3] = 0
        # and its grey flue-smoke column at the top of the firebox reads as a slab in this arch:
        # turn it into the sooty dark of the firebox roof
        c = fr[..., :3].astype(int)
        grey = (np.arange(125)[:, None] < 64) & (fr[..., 3] > 0) & (np.abs(c[..., 0] - c[..., 1]) < 16) & \
            (c[..., 2] >= c[..., 0]) & (c[..., 2] - c[..., 0] < 30) & (c.max(-1) < 125)
        lumg = c.sum(-1)
        fr[grey & (lumg < 200)] = (30, 18, 22, 255)
        fr[grey & (lumg >= 200)] = (44, 26, 28, 255)
    spirit = frames_of(os.path.join(hs, 'hedgehog_spirit_idle_sheet.png'), 112, 112)
    furnace = [('furnace_fire', fire, (B.FIRE_SX, B.FIRE_SY), 10), ('stove_heat_mouth', heat, (B.FIRE_SX, B.FIRE_SY), 10),
               ('hedgehog_spirit', spirit, B.SPIRIT_XY, 10), ('furnace_coals', coals, (B.FIRE_SX, B.FIRE_SY), 10)]
    win = S['orect']['box']
    view = []
    if not quick:
        for f in range(LOOP):
            ov = outside_frame(f)
            fr = ov[win[1]:win[1] + win[3], win[0]:win[0] + win[2]].copy()
            m = S['orect']['mask'][win[1]:win[1] + win[3], win[0]:win[0] + win[2]]
            fr[~m] = 0
            view.append(fr)
    else:
        ov = outside_frame(0)
        fr = ov[win[1]:win[1] + win[3], win[0]:win[0] + win[2]].copy()
        fr[~S['orect']['mask'][win[1]:win[1] + win[3], win[0]:win[0] + win[2]]] = 0
        view = [fr] * LOOP
    log(f'  window view {time.time() - t0:.1f}s')
    return dict(S=S, lit=lit, base=base, fire_add=(fire_add, (fx0, fy0)), brz_add=(brz_add, (bx0, by0)), fx=fx,
                furnace=furnace, view=view, win=win, kf=kf_f, kb=kb_f, kf0=kf0, kb0=kb0)


def compose(A, f, npc=None):
    """the full frame f of the loop, drawn in the scene's order"""
    img = np.zeros((H, W, 4), np.uint8)
    img[..., 3] = 255
    win = A['win']
    over(img, A['view'][f % len(A['view'])], win[0], win[1])
    over(img, A['lit']['10_room'], 0, 0)
    if npc is not None:
        over(img, *npc)
    fx = A['fx']
    for n in ('lantern_a', 'lantern_b', 'dust_motes'):
        e = fx[n]
        over(img, e['frames'][f % len(e['frames'])], e['x'], e['y'])
    over(img, A['lit']['20_bench'], 0, 0)
    fa, (x, y) = A['fire_add']
    add(img, fa[f % len(fa)], x, y)
    ba, (x, y) = A['brz_add']
    add(img, ba[f % len(ba)], x, y)
    for (n, frs, xy, fps) in A['furnace']:
        over(img, frs[f % len(frs)], xy[0], xy[1])
    for n in ('furnace_smoke', 'brazier_coals', 'kettle_steam', 'herbs_overhead'):
        e = fx[n]
        over(img, e['frames'][f % len(e['frames'])], e['x'], e['y'])
    return img


DRAW = ['00_window_view', '10_room', 'npc', 'lantern_a', 'lantern_b', 'dust_motes', '20_bench',
        '61_fire_flicker_add', '62_brazier_flicker_add', 'furnace_fire', 'stove_heat_mouth', 'hedgehog_spirit',
        'furnace_coals', 'furnace_smoke', 'brazier_coals', 'kettle_steam', 'herbs_overhead']

FX_DESC = {
    'kettle_steam': 'steam from the tetsubin spout and round its lid: buoyant puffs with drag and turbulence, '
                    'chuffing with the boil, drawn left toward the flue',
    'furnace_smoke': 'a thin smoke leaking from the crown of the furnace arch, climbing the stone and spreading '
                     'under the top slab',
    'brazier_coals': 'the coals behind the brazier\'s draught door and in the gap under the kettle, breathing with '
                     'the draughts; sparks on the strong gusts',
    'lantern_a': 'paper lantern over the seating room (left): a damped pendulum kicked by the draughts, tassel '
                 'lagging, flame shivering',
    'lantern_b': 'paper lantern over the seating room (right, nearer the doorway, swings harder)',
    'herbs_overhead': 'bundles of drying herbs hung just over your head (foreground): pendulums with their sprigs '
                      'swinging on after them',
    'dust_motes': 'dust settling and wandering in the window light (behind the counter)',
}


def export(A, log=print):
    S = A['S']
    os.makedirs(OUT, exist_ok=True)
    files = {}
    files['00_window_view'] = _save(A['view'][0], 'layers', '00_window_view.png')
    files['00_window_view_sheet'] = _save(sheet(A['view']), 'layers', '00_window_view_sheet.png')
    files['10_room'] = _save(A['lit']['10_room'], 'layers', '10_room.png')
    files['20_bench'] = _save(A['lit']['20_bench'], 'layers', '20_bench.png')
    fa, (fx0, fy0) = A['fire_add']
    ba, (bx0, by0) = A['brz_add']
    files['61'] = _save(sheet(fa), 'lighting', '61_fire_flicker_add_sheet.png')
    files['62'] = _save(sheet(ba), 'lighting', '62_brazier_flicker_add_sheet.png')
    _save(np.dstack([LT.lut_strip(), np.full((16, 256), 255, np.uint8)]), 'lighting', 'grade_brew.png')
    props = []
    for (n, frs, xy, fps) in A['furnace']:
        f_ = _save(frs[0], 'props', 'furnace', n + '.png')
        sh = _save(sheet(frs, len(frs)), 'props', 'furnace', n + '_sheet.png')
        h, w = frs[0].shape[:2]
        props.append(dict(name=n, layer='furnace', x=int(xy[0]), y=int(xy[1]), w=w, h=h, frames=len(frs), fps=fps,
                          file=f_, sheet=sh, sheet_cols=len(frs), loop=True, desc=FIRE_DESC[n]))
    for n in ('lantern_a', 'lantern_b', 'dust_motes', 'furnace_smoke', 'brazier_coals', 'kettle_steam', 'herbs_overhead'):
        e = A['fx'][n]
        f_ = _save(e['frames'][0], 'props', n + '.png')
        sh = _save(sheet(e['frames']), 'props', n + '_sheet.png')
        d = dict(name=n, layer='fx', x=e['x'], y=e['y'], w=e['w'], h=e['h'], frames=len(e['frames']), fps=FPS, file=f_,
                 sheet=sh, sheet_cols=min(12, len(e['frames'])), loop=True, desc=FX_DESC[n])
        if 'pivot' in e:
            d['pivot'] = list(e['pivot'])
        props.append(d)
    sp = S['spots']
    mx, my, mw, mh = B.MOUTH
    anchors = {
        'brew_spot': dict(x=int(round(sp['brew_spot'][0])), y=int(round(sp['brew_spot'][1])),
                          tray_box=list(sp['brew_tray_box']),
                          note='centre of the rattan coaster on the negoro tray: put the cup / pot here'),
        'customer_seat': dict(x=int(S['seat']['seat'][0]), y=int(S['seat']['seat'][1]),
                              px_per_m=round(K.F / RM.STOOL['z'], 1), clip_y=int(round(K.proj(0, K.YC, K.Z_FAR)[1])),
                              note='top of the stool cushion (where the customer sits), 2.0 m away; scale NPCs to '
                                   'about px_per_m (a 0.9 m seated customer is ~117 px tall from the cushion); draw '
                                   'them in the npc slot so the counter (its far edge at clip_y) hides their lap'),
        'recipe_book_hotspot': dict(x=sp['recipe_book_hotspot'][0], y=sp['recipe_book_hotspot'][1],
                                    w=sp['recipe_book_hotspot'][2], h=sp['recipe_book_hotspot'][3],
                                    polygon=[list(p) for p in sp['recipe_book_polygon']],
                                    note='the open brewing ledger at your right hand: click to open the recipe book'),
        'hedgehog': dict(x=int(B.SPIRIT_FEET[0]), y=int(B.SPIRIT_FEET[1]), sprite_xy=list(B.SPIRIT_XY), sprite_wh=[112, 112],
                         sprite_anchor=[56, 108], mouth_box=[mx, my, mw, mh],
                         note='the spirit\'s feet in the coal bed; sprite top-left = sprite_xy (any '
                              'hedgehog_spirit_* sheet); draw furnace_fire, stove_heat_mouth, the spirit, then '
                              'furnace_coals'),
        'kettle_spout': [round(v, 1) for v in sp['kettle_spout']],
        'ingredient_row': list(sp['ingredient_row']),
        'window': dict(box=list(A['win'])),
    }
    layers = [
        dict(name='00_window_view', file=files['00_window_view'], sheet=files['00_window_view_sheet'], x=A['win'][0],
             y=A['win'][1], w=A['win'][2], h=A['win'][3], frames=LOOP, fps=FPS, sheet_cols=12,
             note='the outside (remake/layers/outside, every layer re-timed onto the 9.6 s loop) through the back '
                  'window; draw it first, the room layer frames it'),
        dict(name='10_room', file=files['10_room'], x=0, y=0, w=W, h=H, frames=1,
             note='the seating room across the counter: walls, window frame (panes clear), curtains, scrolls, '
                  'tables, the doorway, the customer\'s stool; light baked in'),
        dict(name='npc', slot=True, note='customers go here (see anchors.customer_seat); grade them with '
                                         'lighting/grade_brew.png so they sit in the same light'),
        dict(name='20_bench', file=files['20_bench'], x=0, y=0, w=W, h=H, frames=1,
             note='your counter, the furnace (mouth filled with the firebox dark) and every tool on the bench; '
                  'light baked in at the low point of the fire / brazier flicker'),
        dict(name='61_fire_flicker_add', file=files['61'], sheet=files['61'], x=int(fx0), y=int(fy0),
             w=int(fa[0].shape[1]), h=int(fa[0].shape[0]), frames=len(fa), fps=FPS, sheet_cols=min(12, len(fa)),
             blend='add', note='the furnace light rising and falling with the fire sheet (frame k = fire frame k)'),
        dict(name='62_brazier_flicker_add', file=files['62'], sheet=files['62'], x=int(bx0), y=int(by0),
             w=int(ba[0].shape[1]), h=int(ba[0].shape[0]), frames=len(ba), fps=FPS, sheet_cols=12, blend='add',
             note='the brazier light breathing with brazier_coals'),
    ]
    scene = dict(
        name="Brewer's view (brew station)",
        version='brew-1',
        native_resolution=[W, H], recommended_scale='integer (3x -> 1920x1080), nearest-neighbour',
        camera=dict(kind='one-point perspective, first person behind the counter', vanishing_point=[K.VPX, K.VPY],
                    focal_px=K.F, eye_height_m=K.EYE, counter_height_m=K.COUNTER_H,
                    counter_near_y=int(round(K.proj(0, K.YC, K.Z_NEAR)[1])),
                    counter_far_y=int(round(K.proj(0, K.YC, K.Z_FAR)[1])),
                    note='world X right, height up, Z away from you; screen = VP + focal * (X, -(h - eye)) / Z'),
        loop=dict(frames=LOOP, fps=FPS, seconds=LOOP / FPS,
                  note='every animation divides the 96-frame loop (fire / coals 12, spirit / heat 16), so '
                       'frame = master_frame % frames'),
        draw_order=DRAW,
        layers=layers,
        props=props,
        anchors=anchors,
        lighting=dict(grade_lut='lighting/grade_brew.png',
                      note='light is baked into the layers (warm firelight left, the brazier, the work lamp over your '
                           'head, the two lanterns, cool window light behind); the *_add sheets are additive '
                           '(canvas globalCompositeOperation "lighter")'),
        hedgehog_anims='../ashwood_forest/hedgehog_spirit/hedgehog_spirit_<anim>_sheet.png (112x112 frames) - '
                       'same sprite_xy for all',
    )
    with open(os.path.join(OUT, 'scene.json'), 'w') as fh:
        json.dump(scene, fh, indent=1)
    log('  exported layers, props, scene.json')
    return scene


def previews(A, scene, frames=None, log=print):
    pv = os.path.join(OUT, 'preview')
    os.makedirs(pv, exist_ok=True)
    frames = frames or [compose(A, f) for f in range(LOOP)]
    Image.fromarray(frames[0]).convert('RGB').resize((W * 3, H * 3), Image.NEAREST).save(
        os.path.join(pv, 'brew_station_3x.png'))
    # 6x crops of every part of the bench and the animated props
    crops = dict(furnace=(0, 120, 250, 360), flue_firewood=(90, 0, 230, 160), brazier_kettle=(200, 130, 340, 260),
                 tray_suribachi=(180, 230, 400, 330), board_scale_tins=(330, 160, 560, 270),
                 ledger_brush=(420, 250, 640, 360), whisk_fukusa_natsume=(320, 200, 430, 290),
                 room_window_lanterns=(200, 0, 460, 210), stool_doorway=(280, 120, 640, 230),
                 herbs=(0, 0, 640, 70))
    for n, (x0, y0, x1, y1) in crops.items():
        Image.fromarray(frames[7][y0:y1, x0:x1]).convert('RGB').resize(((x1 - x0) * 6, (y1 - y0) * 6), Image.NEAREST).save(
            os.path.join(pv, f'crop6x_{n}.png'))
    # the loop: GIF at 1x (and the hearth corner at 3x), MP4 at 1080p
    ims = [Image.fromarray(f).convert('RGB') for f in frames]
    tmp = '/tmp/claude-0/s/999209442152/scratchpad/bs/frames'
    os.makedirs(tmp, exist_ok=True)
    for k, im in enumerate(ims):
        im.save(os.path.join(tmp, f'f{k:03d}.png'))
    pal = 'split[a][b];[a]palettegen=max_colors=256:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle'
    src = f'-framerate {FPS} -i {tmp}/f%03d.png'
    os.system(f'ffmpeg -y -loglevel error {src} -vf "{pal}" -loop 0 {os.path.join(pv, "brew_station.gif")}')
    os.system(f'ffmpeg -y -loglevel error {src} -vf "crop=330:210:0:120,scale=990:630:flags=neighbor,{pal}" -loop 0 '
              f'{os.path.join(pv, "brew_station_hearth_3x.gif")}')
    mp4 = os.path.join(pv, 'brew_station_1080p.mp4')
    os.system(f'ffmpeg -y -loglevel error {src} -vf "scale=1920:1080:flags=neighbor" '
              f'-r 30 -c:v libx264 -preset slow -crf 14 -pix_fmt yuv420p -movflags +faststart {mp4}')
    log('  previews written')
    return frames


if __name__ == '__main__':
    t0 = time.time()
    quick = '--quick' in sys.argv
    A = build_all(quick)
    scene = export(A)
    if not quick:
        previews(A, scene)
        import brew_station_html
        brew_station_html.write(scene, OUT)
    else:
        f0 = compose(A, 0)
        Image.fromarray(f0).save('/tmp/claude-0/s/999209442152/scratchpad/bs/lit_1x.png')
        Image.fromarray(f0).resize((W * 3, H * 3), Image.NEAREST).save('/tmp/claude-0/s/999209442152/scratchpad/bs/lit_3x.png')
    print(f'done {time.time() - t0:.1f}s')
