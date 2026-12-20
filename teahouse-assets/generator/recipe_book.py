"""The tea master's ledger: an animated ingredient & recipe book for the teahouse.

Paints every piece of the book at the game's native density (640x360, shown at 3x) into
teahouse-assets/recipe_book/, writes the book's content to book_data.json and the hand-drawn fonts to
fonts.json, and builds recipe_book.html (the interactive book; it draws everything on a 640x360 canvas and
scales it up by whole numbers).

    python3 generator/recipe_book.py

The background the book lies over is one config value in book_data.json ("config.background"): a scene.json
(the brew station by default, drawn live, the ledger picked up off its counter) or any 640x360 image.
    python3 generator/recipe_book.py html     # only rebuild recipe_book.html (after editing book_data.json)
"""
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import recipe_book_paint as P          # noqa: E402
import recipe_book_art as A            # noqa: E402
import recipe_book_fonts as F          # noqa: E402
import recipe_book_ingredients as I    # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'recipe_book')
ING = os.path.join(OUT, 'ing')
BG_SRC = os.path.join(ROOT, 'remake', 'lighting', 'preview', 'room1_cook_lit_3x.png')


SCENE_DIR = os.path.join(ROOT, 'brew_station')
SCENE_BG = '../brew_station/scene.json'         # relative to recipe_book/


def scene_patch():
    """The counter without the ledger on it, for while the book is lifted out of the brew station
    scene: the hotspot, the ledger's pale page edges and board just outside it, and its red ribbon (grown
    out along its red pixels) are refilled with counter. Planks are carried in along their own direction
    (measured from the wood round the ledger), from the side with more clean wood, the run of grain just
    past the edge played back and forth so it isn't one pixel smeared; the lip and front face below
    are horizontal bands, filled from the same row. Read-only on brew_station/."""
    from PIL import ImageDraw
    sc = json.load(open(os.path.join(SCENE_DIR, 'scene.json')))
    hs = sc['anchors']['recipe_book_hotspot']
    bench = np.array(Image.open(os.path.join(SCENE_DIR, 'layers', '20_bench.png')).convert('RGBA')).astype(float)
    H, W = bench.shape[:2]
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).polygon([tuple(p) for p in hs['polygon']], fill=255)
    poly = np.array(m) > 0

    def dil(a, n):
        o = a.copy()
        for _ in range(n):
            o = o | np.roll(o, 1, 0) | np.roll(o, -1, 0) | np.roll(o, 1, 1) | np.roll(o, -1, 1)
        return o
    rgb = bench[..., :3]
    lum = rgb.mean(-1)
    R, G, B = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    redish = (R > G * 1.6) & (R > 110) & (G < 100)
    yellow = G > 0.72 * R
    pale = (lum > 170) & ~(yellow & (B < 0.7 * G))
    lip = sc['camera'].get('counter_near_y', 348) - 2          # top of the counter's front lip
    mask = dil(poly, 4) | (dil(poly, 8) & pale) | (dil(poly, 7) & (B >= G - 4) & (R > G * 1.4))
    red_ext, grow = dil(redish, 1), mask.copy()
    for _ in range(80):                                        # the ribbon, wherever it trails off to
        n = (dil(grow, 1) & red_ext) | grow
        if (n == grow).all():
            break
        grow = n
    mask = dil(mask, 1) | dil(grow, 2)
    rows = np.arange(H)[:, None]
    mask |= dil(grow, 5) & (rows >= lip - 1) & (rows < lip + 6)      # its tip hanging over the lip
    wood = ~mask & ~redish & ~yellow & (R - G > 8) & (R - B > 14) & (lum < 150) & (G >= B - 2) & ~pale
    # plank direction: structure tensor in 20px windows of plain wood near the ledger, coherence-weighted
    gy, gx = np.gradient(lum)
    near = dil(mask, 40)
    vs = []
    for y0 in range(sc['camera'].get('counter_far_y', 207) - 7, lip - 12, 12):
        for x0 in range(max(0, hs['x'] - 80), W - 12, 12):
            win = (slice(y0, y0 + 20), slice(x0, x0 + 20))
            if wood[win].mean() < 0.7 or not near[win].any():
                continue
            jxx, jyy, jxy = (gx[win] ** 2).sum(), (gy[win] ** 2).sum(), (gx[win] * gy[win]).sum()
            coh = np.hypot(jxx - jyy, 2 * jxy) / (jxx + jyy + 1e-6)
            if coh >= 0.35:
                th = 0.5 * np.arctan2(2 * jxy, jxx - jyy) + np.pi / 2
                vs.append((np.cos(2 * th) * coh, np.sin(2 * th) * coh))
    vs = np.array(vs) if vs else np.array([[0.0, 1.0]])
    th = 0.5 * np.arctan2(vs[:, 1].sum(), vs[:, 0].sum())
    d = (np.cos(th), np.sin(th))

    def run(x, y, sgn):
        t, t1 = 1.0, None
        while t < 240:
            ix, iy = int(round(x + sgn * d[0] * t)), int(round(y + sgn * d[1] * t))
            if not (0 <= ix < W and 0 <= iy < lip):
                return None
            if not mask[iy, ix] and wood[iy, ix]:
                t1 = t
                break
            t += 0.5
        if t1 is None:
            return None
        ls = 0.0
        while ls < 36:
            ix, iy = int(round(x + sgn * d[0] * (t1 + ls + .5))), int(round(y + sgn * d[1] * (t1 + ls + .5)))
            if not (0 <= ix < W and 0 <= iy < lip) or mask[iy, ix] or not wood[iy, ix]:
                break
            ls += 0.5
        return t1, ls
    out = bench.copy()
    for y, x in zip(*np.nonzero(mask)):
        if y >= lip:
            for T in range(1, 200):
                hit = next((x + s * T for s in (1, -1) if 0 <= x + s * T < W and not mask[y, x + s * T]), None)
                if hit is not None:
                    out[y, x] = bench[y, hit]
                    break
            continue
        best = None
        for sgn in (1, -1):
            r = run(x, y, sgn)
            if r and (best is None or min(r[1], 24) - r[0] * .08 > min(best[2], 24) - best[1] * .08):
                best = (sgn, r[0], r[1])
        if not best:
            continue
        sgn, t1, ls = best
        off = 0.0
        if ls >= 3:
            u = (t1 - 1) % (2 * ls)
            off = u if u < ls else 2 * ls - u
        ix, iy = int(round(x + sgn * d[0] * (t1 + off))), int(round(y + sgn * d[1] * (t1 + off)))
        out[y, x] = bench[iy, ix]
    res = np.zeros_like(bench)
    res[mask] = out[mask]
    res[..., 3] = np.where(mask, 255, 0)
    Image.fromarray(res.astype(np.uint8)).save(os.path.join(OUT, 'scene_counter_patch.png'))


def save(a, name):
    P.save(a, os.path.join(OUT, name))


# ===================================================================================== background
def background():
    im = Image.open(BG_SRC).convert('RGB')
    w, h = im.size
    s = w // 640
    arr = np.array(im)[s // 2::s, s // 2::s][:360, :640]      # nearest: the centre pixel of each 3x3 cell
    Image.fromarray(arr).save(os.path.join(OUT, 'bg_counter.png'), optimize=True)


def vignette():
    """Warm lamplight falling from the upper left; the corners sink into the dark. Dithered bands."""
    W, H = 640, 360
    X, Y = P.grid(W, H)
    d = np.hypot((X - 250) / 420, (Y - 120) / 300)
    v = np.clip((d - 0.42) * 1.5, 0, 1)
    yy, xx = np.mgrid[0:H, 0:W]
    lv = np.floor(v * 5 + A.BAY[yy % 4, xx % 4] - 0.5).clip(0, 4)
    a = np.zeros((H, W, 4), np.uint8)
    a[..., 0], a[..., 1], a[..., 2] = 14, 8, 10
    a[..., 3] = (lv * 38).astype(np.uint8)
    Image.fromarray(a, 'RGBA').save(os.path.join(OUT, 'vignette.png'), optimize=True)


# ===================================================================================== little paintings
def cup(rng, tea='roast', tea_lo=2, glaze='jade'):
    """The finished brew: a thrown yunomi on a lacquered wooden chataku, seen from the brewer's chair.
    Lathe-built and lit from the lamp (upper left): glaze poured over the top two thirds, pooled and
    darker at its drip line with a few runs, fine crackle, glaze thinning to clay at the lip; bare
    toasted clay below with throwing ridges and a trimmed foot; inside, the far wall and the tea with
    the lamp's reflection and a meniscus; pencil steam above."""
    W, H = 46, 46
    a = P.canvas(W, H)
    Yi, Xi = np.mgrid[0:H, 0:W]
    cx = 23.0
    K = 0.42                                   # ellipse squash for a ~25 degree look down
    top, bot = 14.0, 35.0                      # rim centre, foot centre (screen y)

    def rad(t):                                # the thrown profile: flared lip, full belly, tucked foot
        return 10.4 - 0.5 * math.exp(-t / 0.08) + 1.6 * math.sin(min(1, t / 0.45) * math.pi / 2) \
            - 5.4 * max(0, (t - 0.45) / 0.55) ** 1.5
    # ---- the chataku (saucer): lacquered wood with grain, rim catching the light
    scx, scy, srx, sry = cx + 0.5, 39.0, 21.0, 5.6
    sd = ((Xi + 0.5 - scx) / srx) ** 2 + ((Yi + 0.5 - scy) / sry) ** 2
    side = (((Xi + 0.5 - scx) / srx) ** 2 + ((Yi - 1.5 - scy) / sry) ** 2 <= 1) & (sd > 1) & (Yi + 0.5 > scy)
    face = sd <= 1
    P.put(a, side, P.C('roast', 1))
    P.put(a, side & (Xi < scx - 6), P.C('roast', 2))
    g = (Xi + 0.5 - scx) / srx
    gv = 0.45 + 0.18 * np.sin((Xi * 0.9 + np.sin(Yi * 1.7) * 2.0)) * 0.5 - 0.25 * g + 0.12 * (Yi - scy) / sry
    grgb, _ = P.quant(np.clip(gv, 0, 0.999), 'roast', 2, 5, dither=0.3)
    P.put(a, face, grgb)
    rimr = face & (sd > 0.72)
    P.put(a, rimr & (Yi + 0.5 < scy) & (Xi < scx + 6), P.C('roast', 6))
    P.put(a, rimr & (Yi + 0.5 >= scy), P.C('roast', 3))
    P.put(a, face & (sd < 0.55) & (sd > 0.42), P.C('roast', 2))         # the turned recess
    # ---- body: sample the lathe surface, keep the point nearest the eye per pixel
    depth = np.full((H, W), -1e9); T = np.zeros((H, W)); PH = np.zeros((H, W)); NL = np.zeros((H, W))
    L = np.array([-0.55, 0.62, 0.56]); L /= np.linalg.norm(L)
    Hh = bot - top
    for t in np.linspace(0, 1, 160):
        r = rad(t)
        dr = (rad(min(1, t + 0.01)) - rad(max(0, t - 0.01))) / (0.02 * Hh)
        al = math.atan(dr)                     # >0: the wall faces down here
        y0 = top + t * Hh
        for ph in np.linspace(-math.pi / 2, math.pi / 2, 120):
            x = cx + r * math.sin(ph)
            y = y0 + r * K * math.cos(ph)
            xi, yi = int(x), int(y)
            if not (0 <= xi < W and 0 <= yi < H):
                continue
            d = r * math.cos(ph) - t * 3
            if d > depth[yi, xi]:
                depth[yi, xi] = d
                T[yi, xi] = t; PH[yi, xi] = ph
                n = np.array([math.sin(ph) * math.cos(al), -math.sin(al) + 0.25, math.cos(ph) * math.cos(al)])
                NL[yi, xi] = float(n @ L) / np.linalg.norm(n)
    body = depth > -1e8
    # the wall shades onto the saucer first: a soft contact shadow to the right of the foot
    sh = face & (((Xi + 0.5 - cx - 3) / 10.5) ** 2 + ((Yi + 0.5 - bot - 1.5) / 3.6) ** 2 <= 1)
    P.shift_ramp(a, sh, -2)
    # glaze line: wavers round the pot, with three runs that went further and beaded
    seed = rng.random() * 6
    gl = 0.62 + 0.045 * np.sin(PH * 5 + seed) + 0.02 * np.sin(PH * 11 + seed * 2)
    for rp in (rng.uniform(-1.2, -0.6), rng.uniform(-0.2, 0.3), rng.uniform(0.6, 1.1)):
        gl = gl + 0.16 * np.exp(-((PH - rp) / 0.07) ** 2)
    glazed = body & (T < gl)
    bead = body & (T >= gl - 0.035) & (T < gl) & (gl > 0.7)
    pool = glazed & (T > gl - 0.09)
    clay = body & ~glazed
    gn = len(P.R(glaze))
    v = np.clip(0.18 + 0.82 * NL, 0, 0.999)
    grgb, gi = P.quant(v, glaze, 0, gn - 1, dither=0.0)
    P.put(a, glazed, grgb)
    P.shift_ramp(a, pool, -1)
    P.shift_ramp(a, bead, -1)
    # crackle in the glaze: a sparse network of hair lines
    cr = P.vnoise(W, H, 4, rng, 2)
    P.shift_ramp(a, glazed & ~pool & (np.abs(cr) < 0.018) & (NL > 0.45) & (T > 0.08), -1)
    # specular: the lamp's highlight runs down the upper left of the belly
    spec = glazed & (NL > 0.93)
    P.put(a, spec, P.C(glaze, gn - 1))
    P.put(a, glazed & (NL > 0.975) & (T > 0.12) & (T < 0.45), (255, 246, 222))
    # bare clay: toasted, throwing ridges, darker in the foot's undercut
    cv = np.clip(0.2 + 0.7 * NL + 0.08 * np.sin(T * 70), 0, 0.999)
    crgb, _ = P.quant(cv, 'roast', 3, 6, dither=0.0)
    P.put(a, clay, crgb)
    P.shift_ramp(a, clay & (T > 0.93), -1)
    # ---- the mouth: lip (glaze thin, clay shows through), far inner wall, the tea
    rim_o = ((Xi + 0.5 - cx) / rad(0)) ** 2 + ((Yi + 0.5 - top) / (rad(0) * K)) ** 2 <= 1
    ri = rad(0) - 1.3
    rim_i = ((Xi + 0.5 - cx) / ri) ** 2 + ((Yi + 0.5 - top) / (ri * K)) ** 2 <= 1
    lip = rim_o & ~rim_i
    P.put(a, lip, P.C(glaze, min(gn - 1, 3)))
    P.put(a, lip & (Xi < cx - 3) & (Yi + 0.5 < top), P.C(glaze, gn - 1))
    P.put(a, lip & (Yi + 0.5 >= top + 1), P.C('roast', 5))                    # kuchibeni: the lip's clay
    inner = rim_i
    iv = np.clip(0.25 + 0.5 * ((Xi + 0.5 - cx) / ri) * 0.5 + 0.25, 0, 0.999)  # far wall lit on the right
    irgb, _ = P.quant(iv, glaze, 0, max(1, gn - 3))
    P.put(a, inner, irgb)
    tl = top + 1.3
    tr_ = ri - 0.4
    tea_m = inner & (((Xi + 0.5 - cx) / tr_) ** 2 + ((Yi + 0.5 - tl) / (tr_ * K)) ** 2 <= 1)
    tn = len(P.R(tea))
    tv = np.clip(0.3 + 0.5 * (Yi + 0.5 - (tl - tr_ * K)) / (2 * tr_ * K), 0, 0.999)
    trgb, _ = P.quant(tv, tea, tea_lo, min(tn - 1, tea_lo + 2))
    P.put(a, tea_m, trgb)
    # meniscus on the near side, the lamp mirrored on the far side
    men = tea_m & ~P.shift(tea_m, 0, -1)
    P.put(a, men & (Yi + 0.5 > tl), P.C(tea, min(tn - 1, tea_lo + 3)))
    refl = tea_m & (((Xi + 0.5 - (cx - 3.5)) / 2.6) ** 2 + ((Yi + 0.5 - (tl - 0.8)) / 0.9) ** 2 <= 1)
    P.put(a, refl, P.C(tea, min(tn - 1, tea_lo + 4)))
    P.put(a, refl & (Xi + 0.5 < cx - 3.5), (255, 240, 206))
    a = P.finish(a, 2, 1, 0)
    # steam in pencil, rising off the tea and leaning away from the lamp's warm air
    for k, (x0, ph) in enumerate(((cx - 3, 0.0), (cx + 2, 1.9), (cx + 6, 3.4))):
        n = 9 - 2 * (k == 2)
        pts = [(x0 + 1.6 * math.sin(t * 0.55 + ph) + t * 0.18, top - 6 - t) for t in range(n)]
        P.polyline_px(a, pts, P.C('graph', 3 if k != 1 else 2), gaps=0.25, rng=rng)
    return a


def crest_ink(rng):
    """The crest redrawn in ink for the title page."""
    W = H = 120
    hgt, gilt, iron = A.kettle_crest(W, H, W / 2, H / 2, 48, rng)
    a = P.canvas(W, H)
    m = (hgt > 0.3)
    e = P.edge_of(m)
    P.put(a, e, P.C('sepia', 1))
    yy, xx = np.mgrid[0:H, 0:W]
    P.put(a, gilt & ~e & ((xx + yy) % 2 == 0), P.C('rubric', 3))
    P.put(a, iron & ~e & ~gilt & ((xx + 2 * yy) % 4 == 0), P.C('sepia', 3))
    return a


def clasp(rng):
    """The close button: a leather strap with a brass catch, lying off the fore-edge."""
    W, H = 26, 20
    a = P.canvas(W, H)
    X, Y = P.grid(W, H)
    strap = (X > 0) & (X < 18) & (Y > 4) & (Y < 15)
    v = 0.5 + 0.2 * np.exp(-((Y - 7) / 3) ** 2) + 0.06 * P.vnoise(W, H, 3, rng, 1)
    rgb, _ = P.quant(np.clip(v, 0, 0.999), 'leath', 2, 6)
    P.put(a, strap, rgb)
    st = strap & (np.abs(Y - 6) < 0.5) & (X.astype(int) % 3 == 0) & (X > 2)
    st |= strap & (np.abs(Y - 13) < 0.5) & (X.astype(int) % 3 == 0) & (X > 2)
    P.put(a, st, P.C('suede', 3))
    catch = P.ellipse(W, H, 18.5, 9.5, 6.4, 7.2)
    hf = P.dome(catch, None)
    lv, sp = P.lit(hf, spec_pow=16)
    crgb, _ = P.quant(np.clip(lv, 0, 0.999), 'brass', 1, 6)
    P.put(a, catch, crgb)
    P.put(a, catch & (sp > 0.8), P.C('brass', 7))
    hole = P.ellipse(W, H, 18.5, 9.5, 2.2, 2.6)
    P.put(a, hole, P.C('brass', 1))
    P.put(a, hole & (Y > 9.5), P.C('brass', 0))
    return P.finish(a, 2, 1, 0)


def tab_back(tab_img):
    """The back of a cloth tab (seen on the left stack): the same cloth, no stamping."""
    b = tab_img.copy()
    m = P.alpha(b)
    # repaint the stamped area with the cloth's mid colour (sampled), keep weave/edges
    H, W = m.shape
    mid = tuple(int(v) for v in b[H // 2, W - 6, :3])
    inner = m & (np.arange(W)[None, :] > 7) & (np.arange(W)[None, :] < W - 2)
    light = np.array([[sum(b[y, x, :3]) for x in range(W)] for y in range(H)]) > sum(mid) + 60
    P.put(b, inner & light, mid)
    return b[:, ::-1].copy()


# ===================================================================================== content
SECTIONS = [
    {'id': 'leaves', 'tab': 'LEAVES', 'title': 'Leaves', 'icon': 'leaf', 'cloth': 'jade',
     'intro': 'Camellia leaf in all its moods: steamed green, rolled, roasted, milled, darkened. Every pot in '
              'the house begins on this page.'},
    {'id': 'blossoms', 'tab': 'BLOOMS', 'title': 'Blossoms & Fruit', 'icon': 'blossom', 'cloth': 'rubric',
     'intro': 'What goes in for sweetness and scent. Pick in the morning after the dew, dry in the shade, '
              'and keep them away from the stove.'},
    {'id': 'forest', 'tab': 'FOREST', 'title': 'Roots & Forest', 'icon': 'root', 'cloth': 'purp',
     'intro': 'Gathered past the hut in the Ashwood, where the old trees went grey. Ask before you take, '
              'and never take the last one.'},
    {'id': 'brews', 'tab': 'BREWS', 'title': 'Brews', 'icon': 'cup', 'cloth': 'gold',
     'intro': 'House recipes. A wax seal means the master is satisfied; pencil means keep practising.'},
    {'id': 'notes', 'tab': 'NOTES', 'title': 'Notes', 'icon': 'quill', 'cloth': 'indigo',
     'intro': ''},
]

# axes: warmth, calm, brightness, earth, sweetness (0-5)
INGREDIENTS = [
    # ---- leaves
    dict(id='sencha', name='Sencha', section='leaves', wash=('sencha', 4, 6),
         profile=[1, 3, 5, 1, 2],
         flavour='First flush, steamed the morning it was picked. Grassy and bright, like rain on a warm '
                 'stone. Keep the water off the boil or it turns bitter and sulks.',
         found='Terraces below the east ridge, in spring.', pairs=['mint', 'honey'],
         steep='70\u00b0C \u00b7 1 min', note='a bud and two leaves, never more', doodle='leaf_study'),
    dict(id='matcha', name='Matcha', section='leaves', wash=('matcha', 3, 5),
         profile=[2, 4, 4, 3, 3],
         flavour='Shade-grown leaf, stone-milled to a green dust. Whisk it, never stir it, until it froths '
                 'like moss on a log. Rich and savoury, with a long sweet finish.',
         found='Milled at the river wheel. Ask the miller\'s wife.', pairs=['honey', 'osmanthus'],
         steep='80\u00b0C \u00b7 whisk 15 s', note='sift twice or the hedgehog sneezes', doodle='steam'),
    dict(id='hojicha', name='Hojicha', section='leaves', wash=('roast', 4, 6),
         profile=[5, 4, 1, 4, 3],
         flavour='Green leaf and stem roasted over charcoal until it smells of toast and autumn. Kind to '
                 'the stomach, kind at bedtime, kind to a bad day.',
         found='Roasted here, in the iron pan over the stove.', pairs=['honey', 'ash_syrup'],
         steep='90\u00b0C \u00b7 30 s', note='the stove spirit roasts it best when it is in a good mood',
         doodle='hedgehog_stove'),
    dict(id='jade_oolong', name='Jade Oolong', section='leaves', wash=('oolong', 4, 6),
         profile=[3, 3, 4, 2, 4],
         flavour='Rolled by hand into tight pearls that open in the pot like slow fists unclenching. '
                 'Orchid, butter and a cool green breath.',
         found='Mountain gardens past the old shrine. Traded for salt.', pairs=['osmanthus', 'mistberry'],
         steep='90\u00b0C \u00b7 2 min, five pots', note='seven pearls to a cup', doodle='kettle'),
    dict(id='red_tea', name='Red Tea', section='leaves', wash=('rubric', 2, 4),
         profile=[5, 2, 2, 3, 4],
         flavour='Leaves bruised and left to darken until they smell of malt, plum skins and woodsmoke. '
                 'The golden tips are for guests who notice.',
         found='Southern estates, carried up on the river barge.', pairs=['goji', 'honey'],
         steep='95\u00b0C \u00b7 3 min', note='a drop of syrup for the night shift', doodle='moth'),
    dict(id='tea_brick', name='Aged Tea Brick', section='leaves', wash=('brick', 3, 5), discovered=False,
         profile=[4, 4, 1, 5, 2],
         flavour='Pressed leaf, aged in the dark for longer than anyone remembers.',
         found='', hint='They say there is one behind the loose stone in the cellar.', pairs=[],
         steep='', note='', doodle=''),
    # ---- blossoms & fruit
    dict(id='osmanthus', name='Osmanthus', section='blossoms', wash=('osman', 2, 4),
         profile=[3, 4, 4, 1, 5],
         flavour='Tiny apricot-gold flowers that scent a whole lane in autumn. A pinch in the pot smells '
                 'like the last warm evening of the year.',
         found='The old tree by the well. Shake the branch over a cloth.', pairs=['jade_oolong', 'matcha'],
         steep='with green or oolong', note='late October, before the first frost', doodle='steam'),
    dict(id='goji', name='Goji Berries', section='blossoms', wash=('goji', 2, 4),
         profile=[3, 2, 3, 2, 4],
         flavour='Small and bright, a little bitter at the skin and sweet inside. Dried on the sill they '
                 'wrinkle up like tiny red purses.',
         found='The hedge along the south wall. The birds take half.', pairs=['red_tea', 'silence_root'],
         steep='simmer 5 min', note='soak the dried ones first', doodle='cat'),
    dict(id='mistberry', name='Mistberry', section='blossoms', wash=('mistberry', 2, 4),
         profile=[1, 4, 3, 2, 4],
         flavour='Dusky berries with a bloom like fog on a window. Tart first, then honeyed, then gone '
                 'before you can name it.',
         found='Ashwood clearings, where the mist sits longest.', pairs=['jade_oolong', 'ghostgill'],
         steep='crush, then 85\u00b0C', note='they stain. wear the old apron', doodle='moth'),
    dict(id='honey', name='Wild Honey', section='blossoms', wash=('honey', 3, 5),
         profile=[4, 3, 2, 2, 5],
         flavour='From the hive in the hollow ash. Thick and dark, it tastes of chestnut flowers and a '
                 'little of smoke.',
         found='The hollow ash past the forest hut. Bring smoke and patience.', pairs=['hojicha', 'matcha'],
         steep='stir in, never boil', note='the hedgehog steals it. count the jars', doodle='hedgehog_stove'),
    dict(id='mint', name='Fresh Mint', section='blossoms', wash=('mint', 3, 5),
         profile=[0, 3, 5, 1, 1],
         flavour='Cool as a draught under the door. Bruise one leaf between your fingers before it goes in. '
                 'Never chop it.',
         found='Wild in the gutter by the back door. Don\'t tell it.', pairs=['sencha', 'silence_root'],
         steep='80\u00b0C \u00b7 3 min', note='it will take the whole garden if you let it', doodle='leaf_study'),
    dict(id='moon_jasmine', name='Moon Jasmine', section='blossoms', wash=('jasm', 2, 4), discovered=False,
         profile=[1, 5, 3, 1, 4], flavour='', found='', hint='Opens only at night, somewhere along the river.',
         pairs=[], steep='', note='', doodle=''),
    # ---- roots & forest
    dict(id='silence_root', name='Silence Root', section='forest', wash=('silroot', 2, 4),
         profile=[1, 5, 1, 5, 1],
         flavour='Bone-white root that hushes a busy head. Shave one curl into the pot. It tastes of cold '
                 'earth and clean linen.',
         found='Under the dead ash in the Ashwood. Dried on the beam.', pairs=['mint', 'goji'],
         steep='95\u00b0C \u00b7 6 min', note='one curl. two and the guest sleeps at the counter',
         doodle='leaf_study'),
    dict(id='ghostgill', name='Ghostgill', section='forest', wash=('ghost', 2, 4),
         profile=[1, 4, 2, 4, 2],
         flavour='Pale as mist, with gills you can see through. Mild and cool, like a cellar on a summer '
                 'afternoon.',
         found='North side of fallen logs, Ashwood.', pairs=['mistberry', 'hojicha'],
         steep='dry first, 90\u00b0C', note='never the ones that glow green', doodle='moth'),
    dict(id='ashpuff', name='Ashpuff', section='forest', wash=('ashsoil', 3, 5),
         profile=[3, 3, 1, 5, 3],
         flavour='Squeeze one and it sighs out grey dust. Earthy and a little sweet. Toast it first or it '
                 'tastes of the floor.',
         found='Grey clearings, the morning after rain.', pairs=['red_tea', 'honey'],
         steep='toast, then 95\u00b0C', note='do not sneeze near the jar', doodle='steam'),
    dict(id='ash_syrup', name='Ash Syrup', section='forest', wash=('lamp', 2, 4),
         profile=[4, 3, 2, 3, 5],
         flavour='Sap of the ashen trees, boiled down slow in a birch-bark pail. Amber, with a violet glow '
                 'nobody can explain.',
         found='The tribe\'s tapping trees, early spring.', pairs=['hojicha', 'red_tea'],
         steep='one drop, stirred', note='trade: two cups for a pail', doodle='kettle'),
    dict(id='lantern_cap', name='Lantern Cap', section='forest', wash=('lcap', 2, 4),
         profile=[4, 2, 4, 3, 3],
         flavour='Glows amber on a dark night. Brewed, it tastes of roast chestnut, and the cup glows '
                 'faintly for a minute.',
         found='Old logs by the hut step.', pairs=['ash_syrup', 'hojicha'],
         steep='90\u00b0C \u00b7 4 min', note='good for the night shift. bad for sleeping', doodle='cat'),
    dict(id='heartbark', name='Violet Heartbark', section='forest', wash=('spirit', 2, 4), discovered=False,
         profile=[3, 4, 2, 4, 2], flavour='', found='', hint='Only where the forest spirits once lived.',
         pairs=[], steep='', note='', doodle=''),
]

RECIPES = [
    dict(id='hearthside', name='Hearthside Hojicha', mastered=True, tea=('roast', 1), glaze='jade',
         ingredients=['hojicha', 'honey', 'ash_syrup'], temp='90\u00b0C', time='45 s',
         steps=['Warm the pot with a splash from the kettle.',
                'Toast the hojicha again, ten breaths in the dry pan.',
                'Steep, then stir in honey and a single drop of syrup.'],
         note='The regulars ask for it by name.'),
    dict(id='autumn_lane', name='Autumn Lane Oolong', mastered=True, tea=('osman', 2), glaze='stone',
         ingredients=['jade_oolong', 'osmanthus'], temp='90\u00b0C', time='2 min',
         steps=['Rinse the pearls once and pour it away.',
                'Add the blossoms on top, never under.',
                'Five short steeps. The third is the best.'],
         note='Serve in the thin cups.'),
    dict(id='quiet_forest', name='Quiet Forest', mastered=False, tea=('ghost', 1), glaze='indigo',
         ingredients=['silence_root', 'ghostgill', 'mistberry'], temp='95\u00b0C', time='6 min',
         steps=['Shave one curl of root into the pot.',
                'Add the dried ghostgill and simmer low.',
                'Crush three mistberries into the cup, pour over.'],
         note='Still too bitter. Less root next time?'),
    dict(id='morning_mint', name='Morning Mint Sencha', mastered=False, tea=('sencha', 4), glaze='hinoki',
         ingredients=['sencha', 'mint', 'honey'], temp='70\u00b0C', time='1 min',
         steps=['Bruise two mint leaves in your palm.',
                'Steep the sencha cool and quick.',
                'Honey only if the guest looks tired.'],
         note='For the ferryman, first thing.'),
]

NOTES = [
    'The stove spirit sleeps in the embers after closing. Do not poke. Leave a pinch of hojicha on '
    'the hearthstone and it wakes up kind.',
    'East well for green teas. Rain barrel for roasted.',
    'The goat-dragon at the window likes his matcha thick enough to stand a whisk in.',
    'The kettle lid rattles four times, then a fifth, softer. Pour on the fifth.',
    'Mistberries stain everything. Wear the old apron.',
    'Owed: three cups to the river ferryman.',
    'Lantern caps only after dusk. Thank them before you cut; they keep their glow longer.',
]


def build_assets():
    os.makedirs(ING, exist_ok=True)
    rng = random.Random(42)
    background()
    vignette()
    save(A.cover_front(7), 'cover_front.png')
    save(A.cover_inside(11, 'L'), 'cover_inside.png')
    save(A.cover_inside(13, 'R'), 'board_back.png')
    papers = {}
    for i in range(4):
        save(A.paper('L', 100 + i, ring=(i == 2), dog_ear=(i == 1), heavy_fox=(i == 3)), f'paper_L{i}.png')
        save(A.paper('R', 200 + i, ring=(i == 1), dog_ear=(i == 3)), f'paper_R{i}.png')
    save(A.stack_near(A.PAGE_W, 10, rng), 'stack_near.png')
    save(A.ribbon_tex(rng), 'ribbon.png')
    save(A.wax_seal(rng), 'seal.png')
    for i, (w, h, ang) in enumerate(((26, 8, -0.35), (22, 8, 0.4), (30, 9, 0.12))):
        save(A.tape(w, h, random.Random(i), ang), f'tape_{i}.png')
    # diagonal corner tapes for the specimen mounts
    for name, ang in (('tl', -0.8), ('tr', 0.78), ('bl', 0.74), ('br', -0.82)):
        save(A.tape(26, 9, random.Random(name), ang), f'tape_{name}.png')
    save(A.plate_mount(176, 186, random.Random(77)), 'plate_mount.png')
    save(A.pin(rng, 'rubric'), 'pin_red.png')
    save(A.pin(rng, 'brass'), 'pin_brass.png')
    save(A.cursor(rng), 'cursor.png')
    save(clasp(rng), 'clasp.png')
    save(crest_ink(rng), 'crest_ink.png')
    for name in ('leaf', 'blossom', 'root', 'cup', 'quill', 'clock', 'thermo', 'kettle', 'flame', 'moon', 'sun',
                 'stone', 'drop', 'arrow', 'plus', 'mortar'):
        save(A.icon(name, rng), f'icon_{name}.png')
    for name in ('hedgehog_stove', 'steam', 'moth', 'leaf_study', 'kettle', 'cat'):
        save(A.doodle(name, random.Random(name)), f'doodle_{name}.png')
    card, win = A.specimen_card(98, 106, random.Random(5))
    save(card, 'card.png')
    cardl, _ = A.specimen_card(98, 106, random.Random(6), locked=True)
    save(cardl, 'card_locked.png')
    for s in SECTIONS:
        cloth = s['cloth'] if s['cloth'] in P.BOOK_RAMPS or s['cloth'] in __import__('pixel').RAMPS else 'linen'
        t = A.tab(cloth, A.tab_icon(s['icon'], rng), s['tab'], random.Random(s['id']))
        save(t, f"tab_{s['id']}.png")
        # the same strip of cloth seen from behind once its leaf is turned: no stamping, mirrored
        save(A.tab(cloth, None, '', random.Random(s['id']))[:, ::-1].copy(), f"tab_{s['id']}_back.png")
    for r in RECIPES:
        save(cup(random.Random(r['id']), r['tea'][0], r['tea'][1], r['glaze']), f"cup_{r['id']}.png")
    for ing in INGREDIENTS:
        for mode in ('plate', 'card', 'thumb'):
            a = I.paint(ing['id'], mode)
            save(a, f"ing/{ing['id']}_{mode}.png")
            if mode in ('card', 'thumb'):
                save(I.silhouette(a, random.Random(ing['id'] + mode)), f"ing/{ing['id']}_{mode}_blot.png")
    return win


def data(card_window):
    ings = []
    for ing in INGREDIENTS:
        d = dict(ing)
        d.setdefault('discovered', True)
        wash = d.pop('wash')
        d['wash'] = [list(P.C(wash[0], wash[1])), list(P.C(wash[0], wash[2])), list(P.C(wash[0], max(0, wash[1] - 2)))]
        d['images'] = {m: f"ing/{ing['id']}_{m}.png" for m in ('plate', 'card', 'thumb')}
        d['blots'] = {m: f"ing/{ing['id']}_{m}_blot.png" for m in ('card', 'thumb')}
        d['photo'] = None
        ings.append(d)
    return {
        'config': {
            'background': SCENE_BG if os.path.exists(os.path.join(SCENE_DIR, 'scene.json')) else 'bg_counter.png',
            'background_note': 'One value. A scene.json (default: the brew station, ../brew_station/scene.json) '
                               'draws that scene\'s live layers behind the book; the ledger lies open on the '
                               'counter at its recipe_book_hotspot and you pick it up from there. Any image path '
                               '(640x360, e.g. bg_counter.png, the standalone desk) instead shows the closed '
                               'ledger on that picture with the cover-opening flow. Served over http this file is '
                               'read live; opened from disk the page uses the copy embedded in recipe_book.html '
                               '(rebuild with: python3 generator/recipe_book.py html). Per load: '
                               'recipe_book.html?bg=bg_counter.png&dim=0.3&open=1',
            'scene_patch': 'scene_counter_patch.png',
            'scene_patch_note': 'the bare counter under the ledger, painted by the generator from the scene '
                                '(shown while the book is in your hands); regenerate after the scene changes',
            'background_dim': 0.42,
            'scale': 'auto',
            'start_open': False,
        },
        'images_note': 'Every ingredient has painted art in ing/ (plate 150x150, card 84x78, thumb 30x30). '
                       'To use a real photo instead, set "photo" to an image path or URL (JPG/PNG, any size): it '
                       'replaces all three and is fitted and cropped into each frame. Or replace a single entry '
                       'in "images". Locked ingredients show their "blots" until "discovered" is true.',
        'axes': [
            {'id': 'warmth', 'label': 'Warmth', 'icon': 'icon_flame.png'},
            {'id': 'calm', 'label': 'Calm', 'icon': 'icon_moon.png'},
            {'id': 'brightness', 'label': 'Bright', 'icon': 'icon_sun.png'},
            {'id': 'earth', 'label': 'Earth', 'icon': 'icon_stone.png'},
            {'id': 'sweetness', 'label': 'Sweet', 'icon': 'icon_drop.png'},
        ],
        'card_window': list(card_window),
        'sections': SECTIONS,
        'ingredients': ings,
        'recipes': [dict(r, tea_wash=[list(P.C(r['tea'][0], min(len(P.R(r['tea'][0])) - 1, r['tea'][1] + 2))),
                                       list(P.C(r['tea'][0], r['tea'][1] + 1)),
                                       list(P.C(r['tea'][0], max(0, r['tea'][1] - 1)))]) for r in RECIPES],
        'notes': NOTES,
    }


def build_html(book):
    src = os.path.join(HERE, 'recipe_book_page.html')
    html = open(src).read()
    fonts = open(os.path.join(OUT, 'fonts.json')).read()
    html = html.replace('/*@@BOOK_DATA@@*/null', json.dumps(book, ensure_ascii=False))
    html = html.replace('/*@@FONTS@@*/null', fonts)
    scene = os.path.join(SCENE_DIR, 'scene.json')
    if os.path.exists(scene):
        html = html.replace('/*@@SCENE@@*/null', json.dumps(json.load(open(scene)), ensure_ascii=False))
    with open(os.path.join(OUT, 'recipe_book.html'), 'w') as f:
        f.write(html)


def main():
    os.makedirs(OUT, exist_ok=True)
    win = build_assets()
    if os.path.exists(os.path.join(SCENE_DIR, 'scene.json')):
        scene_patch()
    F.export(os.path.join(OUT, 'fonts.json'))
    book = data(win)
    with open(os.path.join(OUT, 'book_data.json'), 'w') as f:
        json.dump(book, f, ensure_ascii=False, indent=1)
    if os.path.exists(os.path.join(HERE, 'recipe_book_page.html')):
        build_html(book)
    print('recipe book written to', OUT)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'html':
        book = json.load(open(os.path.join(OUT, 'book_data.json')))
        build_html(book)
    else:
        main()
