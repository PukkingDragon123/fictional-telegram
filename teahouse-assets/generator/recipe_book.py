"""The tea master's ledger: an animated ingredient & recipe book for the teahouse.

Paints every piece of the book at the game's native density (640x360, shown at 3x) into
teahouse-assets/recipe_book/, writes the book's content to book_data.json and the hand-drawn fonts to
fonts.json, and builds recipe_book.html (the interactive book; it draws everything on a 640x360 canvas and
scales it up by whole numbers).

    python3 generator/recipe_book.py

The background the book lies over is one config value in book_data.json ("config.background"): an image
(desk.png by default, the brewer's desk under the lamp, the closed ledger lying on it) or a scene.json (e.g.
../brew_station/scene.json, drawn live, the ledger picked up off its counter).
    python3 generator/recipe_book.py html     # only rebuild recipe_book.html (after editing book_data.json)
"""
import json
import math
import os
import random
import sys
import zlib

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import recipe_book_paint as P          # noqa: E402
import recipe_book_art as A            # noqa: E402
import recipe_book_fonts as F          # noqa: E402
import recipe_book_ingredients as I    # noqa: E402
import recipe_book_ui as UI            # noqa: E402
import recipe_book_craft as C          # noqa: E402
import recipe_book_hand as HD          # noqa: E402
import recipe_book_cup as TR           # noqa: E402
import recipe_book_marks as MK         # noqa: E402
import recipe_book_photos as PH        # noqa: E402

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
    """Warm lamplight falling from the upper left; the corners sink into the dark. A smooth falloff
    (a light overlay, not a dither pattern, so the pages stay clean)."""
    W, H = 640, 360
    X, Y = P.grid(W, H)
    d = np.hypot((X - 250) / 420, (Y - 120) / 300)
    v = np.clip((d - 0.42) * 1.5, 0, 1)
    a = np.zeros((H, W, 4), np.uint8)
    a[..., 0], a[..., 1], a[..., 2] = 14, 8, 10
    a[..., 3] = np.round(v ** 1.15 * 150).astype(np.uint8)
    Image.fromarray(a, 'RGBA').save(os.path.join(OUT, 'vignette.png'), optimize=True)


# ===================================================================================== little paintings
def cup(rng, tea='roast', tea_lo=2, glaze='jade', S=1.0):
    """The finished brew: a thrown yunomi on a lacquered wooden chataku, seen from the brewer's chair.
    Lathe-built and lit from the lamp (upper left): glaze poured over the top two thirds, pooled and
    darker at its drip line with a few runs, fine crackle, glaze thinning to clay at the lip; bare
    toasted clay below with throwing ridges and a trimmed foot; inside, the far wall and the tea with
    the lamp's reflection and a meniscus. S scales the whole drawing (it is painted at that size, not
    resampled)."""
    W, H = int(round(46 * S)), int(round(46 * S))
    a = P.canvas(W, H)
    Yi, Xi = np.mgrid[0:H, 0:W]
    cx = 23.0 * S
    K = 0.42                                   # ellipse squash for a ~25 degree look down
    top, bot = 14.0 * S, 35.0 * S                    # rim centre, foot centre (screen y)

    def rad(t):                                # the thrown profile: flared lip, full belly, tucked foot
        return S * (10.4 - 0.5 * math.exp(-t / 0.08) + 1.6 * math.sin(min(1, t / 0.45) * math.pi / 2)
                    - 5.4 * max(0, (t - 0.45) / 0.55) ** 1.5)
    # ---- the chataku (saucer): lacquered wood with grain, rim catching the light
    scx, scy, srx, sry = cx + 0.5 * S, 39.0 * S, 21.0 * S, 5.6 * S
    sd = ((Xi + 0.5 - scx) / srx) ** 2 + ((Yi + 0.5 - scy) / sry) ** 2
    side = (((Xi + 0.5 - scx) / srx) ** 2 + ((Yi - 1.5 * S - scy) / sry) ** 2 <= 1) & (sd > 1) & (Yi + 0.5 > scy)
    face = sd <= 1
    P.put(a, side, P.C('roast', 1))
    P.put(a, side & (Xi < scx - 6 * S), P.C('roast', 2))
    g = (Xi + 0.5 - scx) / srx
    gv = 0.45 + 0.18 * np.sin((Xi * 0.9 / S + np.sin(Yi * 1.7 / S) * 2.0)) * 0.5 - 0.25 * g + 0.12 * (Yi - scy) / sry
    grgb, _ = P.quant(np.clip(gv, 0, 0.999), 'roast', 2, 5, dither=0.3)
    P.put(a, face, grgb)
    rimr = face & (sd > 0.72)
    P.put(a, rimr & (Yi + 0.5 < scy) & (Xi < scx + 6 * S), P.C('roast', 6))
    P.put(a, rimr & (Yi + 0.5 >= scy), P.C('roast', 3))
    P.put(a, face & (sd < 0.55) & (sd > 0.42), P.C('roast', 2))         # the turned recess
    # ---- body: sample the lathe surface, keep the point nearest the eye per pixel
    depth = np.full((H, W), -1e9); T = np.zeros((H, W)); PH = np.zeros((H, W)); NL = np.zeros((H, W))
    L = np.array([-0.55, 0.62, 0.56]); L /= np.linalg.norm(L)
    Hh = bot - top
    for t in np.linspace(0, 1, int(160 * S)):
        r = rad(t)
        dr = (rad(min(1, t + 0.01)) - rad(max(0, t - 0.01))) / (0.02 * Hh)
        al = math.atan(dr)                     # >0: the wall faces down here
        y0 = top + t * Hh
        for ph in np.linspace(-math.pi / 2, math.pi / 2, int(120 * S)):
            x = cx + r * math.sin(ph)
            y = y0 + r * K * math.cos(ph)
            xi, yi = int(x), int(y)
            if not (0 <= xi < W and 0 <= yi < H):
                continue
            d = r * math.cos(ph) - t * 3 * S
            if d > depth[yi, xi]:
                depth[yi, xi] = d
                T[yi, xi] = t; PH[yi, xi] = ph
                n = np.array([math.sin(ph) * math.cos(al), -math.sin(al) + 0.25, math.cos(ph) * math.cos(al)])
                NL[yi, xi] = float(n @ L) / np.linalg.norm(n)
    body = depth > -1e8
    # the wall shades onto the saucer first: a soft contact shadow to the right of the foot
    sh = face & (((Xi + 0.5 - cx - 3 * S) / (10.5 * S)) ** 2 + ((Yi + 0.5 - bot - 1.5 * S) / (3.6 * S)) ** 2 <= 1)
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
    cr = P.vnoise(W, H, 4 * S, rng, 2)
    P.shift_ramp(a, glazed & ~pool & (np.abs(cr) < 0.018) & (NL > 0.45) & (T > 0.08), -1)
    # specular: the lamp's highlight runs down the upper left of the belly
    spec = glazed & (NL > 0.93)
    P.put(a, spec, P.C(glaze, gn - 1))
    P.put(a, glazed & (NL > 0.975) & (T > 0.12) & (T < 0.45), (255, 246, 222))
    # bare clay: toasted, throwing ridges, darker in the foot's undercut
    cv = np.clip(0.2 + 0.7 * NL + 0.08 * np.sin(T * 70 / max(1, S * 0.8)), 0, 0.999)
    crgb, _ = P.quant(cv, 'roast', 3, 6, dither=0.0)
    P.put(a, clay, crgb)
    P.shift_ramp(a, clay & (T > 0.93), -1)
    # ---- the mouth: lip (glaze thin, clay shows through), far inner wall, the tea
    rim_o = ((Xi + 0.5 - cx) / rad(0)) ** 2 + ((Yi + 0.5 - top) / (rad(0) * K)) ** 2 <= 1
    ri = rad(0) - 1.3 * S
    rim_i = ((Xi + 0.5 - cx) / ri) ** 2 + ((Yi + 0.5 - top) / (ri * K)) ** 2 <= 1
    lip = rim_o & ~rim_i
    P.put(a, lip, P.C(glaze, min(gn - 1, 3)))
    P.put(a, lip & (Xi < cx - 3 * S) & (Yi + 0.5 < top), P.C(glaze, gn - 1))
    P.put(a, lip & (Yi + 0.5 >= top + 1 * S), P.C('roast', 5))                    # kuchibeni: the lip's clay
    inner = rim_i
    iv = np.clip(0.25 + 0.5 * ((Xi + 0.5 - cx) / ri) * 0.5 + 0.25, 0, 0.999)  # far wall lit on the right
    irgb, _ = P.quant(iv, glaze, 0, max(1, gn - 3))
    P.put(a, inner, irgb)
    tl = top + 1.3 * S
    tr_ = ri - 0.4 * S
    tea_m = inner & (((Xi + 0.5 - cx) / tr_) ** 2 + ((Yi + 0.5 - tl) / (tr_ * K)) ** 2 <= 1)
    tn = len(P.R(tea))
    tv = np.clip(0.3 + 0.5 * (Yi + 0.5 - (tl - tr_ * K)) / (2 * tr_ * K), 0, 0.999)
    trgb, _ = P.quant(tv, tea, tea_lo, min(tn - 1, tea_lo + 2))
    P.put(a, tea_m, trgb)
    # meniscus on the near side, the lamp mirrored on the far side
    men = tea_m & ~P.shift(tea_m, 0, -1)
    P.put(a, men & (Yi + 0.5 > tl), P.C(tea, min(tn - 1, tea_lo + 3)))
    refl = tea_m & (((Xi + 0.5 - (cx - 3.5 * S)) / (2.6 * S)) ** 2 + ((Yi + 0.5 - (tl - 0.8 * S)) / (0.9 * S)) ** 2 <= 1)
    P.put(a, refl, P.C(tea, min(tn - 1, tea_lo + 4)))
    P.put(a, refl & (Xi + 0.5 < cx - 3.5 * S), (255, 240, 206))
    a = P.finish(a, 2, 1, 0)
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


# ===================================================================================== content
SECTIONS = [
    {'id': 'leaves', 'tab': 'LEAVES', 'title': 'Leaves', 'icon': 'leaf', 'cloth': 'jade',
     'intro': 'Camellia leaf in all its moods: steamed green, rolled, roasted, milled, darkened. Every pot in '
              'the house begins on this page.'},
    {'id': 'blossoms', 'tab': 'BLOOMS', 'title': 'Blossoms & Fruit', 'icon': 'blossom', 'cloth': 'rubric',
     'intro': 'What goes in for sweetness and scent. Pick in the morning after the dew, dry in the shade, '
              'and keep them away from the stove.'},
    {'id': 'forest', 'tab': 'FOREST', 'title': 'Roots & Forest', 'icon': 'mushroom', 'cloth': 'purp',
     'intro': 'Gathered past the hut in the Ashwood, where the old trees went grey. Ask before you take, '
              'and never take the last one.'},
    {'id': 'brews', 'tab': 'BREWS', 'title': 'Brews', 'icon': 'cup', 'cloth': 'gold',
     'intro': 'The house recipes. A wax seal marks a brew the master has perfected; the rest are still being refined.'},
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
         found='Terraced gardens below the east ridge, first flush.', pairs=['mint', 'honey'],
         steep='70\u00b0C \u00b7 1 min'),
    dict(id='matcha', name='Matcha', section='leaves', wash=('matcha', 3, 5),
         profile=[2, 4, 4, 3, 3],
         flavour='Shade-grown leaf, stone-milled to a green dust. Whisk it, never stir it, until it froths '
                 'like moss on a log. Rich and savoury, with a long sweet finish.',
         found='Stone-milled at the river mill.', pairs=['honey', 'osmanthus'],
         steep='80\u00b0C \u00b7 whisk 15 s'),
    dict(id='hojicha', name='Hojicha', section='leaves', wash=('roast', 4, 6),
         profile=[5, 4, 1, 4, 3],
         flavour='Green leaf and stem roasted over charcoal until it smells of toast and autumn. Kind to '
                 'the stomach, kind at bedtime, kind to a bad day.',
         found='Roasted in-house over charcoal.', pairs=['honey', 'ash_syrup'],
         steep='90\u00b0C \u00b7 30 s'),
    dict(id='jade_oolong', name='Jade Oolong', section='leaves', wash=('oolong', 4, 6),
         profile=[3, 3, 4, 2, 4],
         flavour='Rolled by hand into tight pearls that open in the pot like slow fists unclenching. '
                 'Orchid, butter and a cool green breath.',
         found='Mountain gardens beyond the old shrine.', pairs=['osmanthus', 'mistberry'],
         steep='90\u00b0C \u00b7 2 min, five pots'),
    dict(id='red_tea', name='Red Tea', section='leaves', wash=('rubric', 2, 4),
         profile=[5, 2, 2, 3, 4],
         flavour='Leaves bruised and left to darken until they smell of malt, plum skins and woodsmoke. '
                 'The golden tips are for guests who notice.',
         found='Southern estates, by river barge.', pairs=['goji', 'honey'],
         steep='95\u00b0C \u00b7 3 min'),
    dict(id='tea_brick', name='Aged Tea Brick', section='leaves', wash=('brick', 3, 5), discovered=False,
         profile=[4, 4, 1, 5, 2],
         flavour='Pressed leaf, aged in the dark for longer than anyone remembers.',
         found='', hint='They say there is one behind the loose stone in the cellar.', pairs=[],
         steep=''),
    # ---- blossoms & fruit
    dict(id='osmanthus', name='Osmanthus', section='blossoms', wash=('osman', 2, 4),
         profile=[3, 4, 4, 1, 5],
         flavour='Tiny apricot-gold flowers that scent a whole lane in autumn. A pinch in the pot smells '
                 'like the last warm evening of the year.',
         found='The old tree by the well, late autumn.', pairs=['jade_oolong', 'matcha'],
         steep='with green or oolong'),
    dict(id='goji', name='Goji Berries', section='blossoms', wash=('goji', 2, 4),
         profile=[3, 2, 3, 2, 4],
         flavour='Small and bright, a little bitter at the skin and sweet inside. Dried on the sill they '
                 'wrinkle up like tiny red purses.',
         found='The hedge along the south wall, late summer.', pairs=['red_tea', 'silence_root'],
         steep='simmer 5 min'),
    dict(id='mistberry', name='Mistberry', section='blossoms', wash=('mistberry', 2, 4),
         profile=[1, 4, 3, 2, 4],
         flavour='Dusky berries with a bloom like fog on a window. Tart first, then honeyed, then gone '
                 'before you can name it.',
         found='Ashwood clearings where the mist settles.', pairs=['jade_oolong', 'ghostgill'],
         steep='crush, then 85\u00b0C'),
    dict(id='honey', name='Wild Honey', section='blossoms', wash=('honey', 3, 5),
         profile=[4, 3, 2, 2, 5],
         flavour='From the hive in the hollow ash. Thick and dark, it tastes of chestnut flowers and a '
                 'little of smoke.',
         found='The hive in the hollow ash, Ashwood.', pairs=['hojicha', 'matcha'],
         steep='stir in, never boil'),
    dict(id='mint', name='Fresh Mint', section='blossoms', wash=('mint', 3, 5),
         profile=[0, 3, 5, 1, 1],
         flavour='Cool as a draught under the door. Bruise one leaf between your fingers before it goes in. '
                 'Never chop it.',
         found='Grown wild by the back door.', pairs=['sencha', 'silence_root'],
         steep='80\u00b0C \u00b7 3 min'),
    dict(id='moon_jasmine', name='Moon Jasmine', section='blossoms', wash=('jasm', 2, 4), discovered=False,
         profile=[1, 5, 3, 1, 4], flavour='', found='', hint='Opens only at night, somewhere along the river.',
         pairs=[], steep=''),
    # ---- roots & forest
    dict(id='silence_root', name='Silence Root', section='forest', wash=('silroot', 2, 4),
         profile=[1, 5, 1, 5, 1],
         flavour='Bone-white root that hushes a busy head. Shave one curl into the pot. It tastes of cold '
                 'earth and clean linen.',
         found='Beneath the dead ash, Ashwood. Dried on the beam.', pairs=['mint', 'goji'],
         steep='95\u00b0C \u00b7 6 min'),
    dict(id='ghostgill', name='Ghostgill', section='forest', wash=('ghost', 2, 4),
         profile=[1, 4, 2, 4, 2],
         flavour='Pale as mist, with gills you can see through. Mild and cool, like a cellar on a summer '
                 'afternoon.',
         found='North side of fallen logs, Ashwood.', pairs=['mistberry', 'hojicha'],
         steep='dry first, 90\u00b0C'),
    dict(id='ashpuff', name='Ashpuff', section='forest', wash=('ashsoil', 3, 5),
         profile=[3, 3, 1, 5, 3],
         flavour='Squeeze one and it sighs out grey dust. Earthy and a little sweet. Toast it first or it '
                 'tastes of the floor.',
         found='Grey clearings, the morning after rain.', pairs=['red_tea', 'honey'],
         steep='toast, then 95\u00b0C'),
    dict(id='ash_syrup', name='Ash Syrup', section='forest', wash=('lamp', 2, 4),
         profile=[4, 3, 2, 3, 5],
         flavour='Sap of the ashen trees, boiled down slow in a birch-bark pail. Amber, with a violet glow '
                 'nobody can explain.',
         found='Tapping trees of the ash tribe, early spring.', pairs=['hojicha', 'red_tea'],
         steep='one drop, stirred'),
    dict(id='lantern_cap', name='Lantern Cap', section='forest', wash=('lcap', 2, 4),
         profile=[4, 2, 4, 3, 3],
         flavour='Glows amber on a dark night. Brewed, it tastes of roast chestnut, and the cup glows '
                 'faintly for a minute.',
         found='Old logs by the forest hut.', pairs=['ash_syrup', 'hojicha'],
         steep='90\u00b0C \u00b7 4 min'),
    dict(id='heartbark', name='Violet Heartbark', section='forest', wash=('spirit', 2, 4), discovered=False,
         profile=[3, 4, 2, 4, 2], flavour='', found='', hint='Only where the forest spirits once lived.',
         pairs=[], steep=''),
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
    # the default surface the ledger lies on: a close-up of the brewer's walnut desk under the lamp
    # (a few px larger than the screen so the mouse parallax never shows its edge)
    save(C.desk(640 + 2 * DESK_PAD, 360 + 2 * DESK_PAD), 'desk.png')
    save(A.cover_front(7), 'cover_front.png')
    save(A.cover_inside(11, 'L'), 'cover_inside.png')
    save(A.cover_inside(13, 'R'), 'board_back.png')
    # the leaves: each its own wear (LEAF_WEAR: one big piece on every other leaf, a medium one or two on
    # the rest, the worn silhouette and a crease or two on all), with the leaf beneath as it shows
    # through the holes and past the worn edge
    import recipe_book_wear as WR
    PAPERS.clear()
    for f in os.listdir(OUT):
        if f.startswith(('paper_', 'under_')) and f.endswith('.png'):
            os.remove(os.path.join(OUT, f))
    bases = {}

    def _base(side, seed):
        if (side, seed) not in bases:
            bases[(side, seed)] = A.paper(side, seed, clean=True)
        return bases[(side, seed)]
    for j, spec in enumerate(LEAF_WEAR):
        for side, s0 in (('L', 100), ('R', 200)):
            pg, under, holes, _m = WR.worn_leaf(_base(side, s0 + j % 4), side, spec, _base(side, s0 + 40 + j % 6))
            save(pg, f'paper_{side}{j}.png')
            save(under, f'under_{side}{j}.png')
            PAPERS[f'paper_{side}{j}'] = {'under': f'under_{side}{j}', 'holes': holes}
    # the 3D book's own faces: gilt page edges (fore-edge: a column per leaf; near face: a row per
    # leaf), the boards' cut edges with their brass corners, the round of the spine
    save(C.block_edge(40, 310), 'block_edge.png')
    save(C.block_edge(40, A.PAGE_W, random.Random(44)).transpose(1, 0, 2).copy(), 'block_near.png')
    save(C.board_edge(A.BOARD_W, corners=(True, False)), 'board_edge_L.png')
    save(C.board_edge(A.BOARD_W, random.Random(45), corners=(False, True)), 'board_edge_R.png')
    save(C.spine_tex(A.BOARD_H, 24), 'spine.png')
    save(MK.ribbon(), 'ribbon.png')
    save(A.wax_seal(rng), 'seal.png')
    save(A.cursor(rng), 'cursor.png')
    save(C.clasp(), 'clasp.png')
    save(C.plate_frame(176, 192), 'plate_frame.png')
    tf = C.thumb_frame()
    save(tf, 'thumb_frame.png')
    # the small pen drawings, every frame drawn (strips + icons.json, for the game too)
    import recipe_book_icons as IC
    for f in os.listdir(OUT):
        if f.startswith('icon_') and f.endswith('.png'):
            os.remove(os.path.join(OUT, f))
    ICON_META.clear()
    ICON_META.update(IC.export(os.path.join(OUT, 'icons'), SECTIONS))
    # the title page's broken teacup: the same kind of strip, bigger, washed in colour
    save(TR.strip(), 'icons/broken_cup.png')
    ICON_META['broken_cup'] = {'w': TR.W, 'h': TR.OUT_H, 'rest': TR.REST, 'frames': TR.ACT, 'fps': TR.FPS, 'rest_fps': IC.REST_FPS}
    with open(os.path.join(OUT, 'icons', 'icons.json'), 'w') as f:
        json.dump(ICON_META, f, indent=1)
    card, win = C.card()
    save(card, 'card.png')
    cardl, _ = C.card(True)
    save(cardl, 'card_locked.png')
    win_bg = C.window_bg(card, win)
    tw = tf[4:30, 4:30, :3].reshape(-1, 3)
    vals, cnt = np.unique(tw, axis=0, return_counts=True)
    thumb_bg = tuple(int(v) for v in vals[cnt.argmax()])
    for s in SECTIONS:
        save(MK.slip(s['cloth']), f"tab_{s['id']}.png")              # its emblem is drawn live (icons/tab_*.png)
        # the same slip seen from behind once its leaf is turned
        save(MK.slip(s['cloth'], back=True), f"tab_{s['id']}_back.png")
    cups = {}
    for r in RECIPES:
        cups[r['id']] = cup(random.Random(r['id']), r['tea'][0], r['tea'][1], r['glaze'])
        save(cups[r['id']], f"cup_{r['id']}.png")
    # the dividers: a pen flourish, a different one on each page
    for k in range(HD.NFLOURISH):
        save(HD.flourish(k), f'flourish_{k}.png')
    save(blank_cup(), 'cup_blank.png')
    plates = {}
    # the blossoms' opening frames take a while: drawn side by side
    try:
        from multiprocessing import Pool
        with Pool(min(8, os.cpu_count() or 2)) as pool:
            blooms = dict(zip([g['id'] for g in INGREDIENTS], pool.map(_bloom_job, range(len(INGREDIENTS)))))
    except Exception:
        blooms = {}
    for ing in INGREDIENTS:
        w = ing['wash']
        ink, wash = HD.flavour_blossom(ing['profile'], w[0], w[1], w[2], 30, zlib.crc32(ing['id'].encode()) % 9973)
        save(ink, f"ing/{ing['id']}_chart_ink.png")
        save(wash, f"ing/{ing['id']}_chart_wash.png")
        save(blooms.get(ing['id']) if ing['id'] in blooms else bloom_strip(ing), f"ing/{ing['id']}_bloom.png")
        for mode in ('plate', 'card', 'thumb'):
            a = I.paint(ing['id'], mode)
            save(a, f"ing/{ing['id']}_{mode}.png")
            if PH.has(ing['id']):
                save(PH.photo(ing['id'], mode), f"ing/{ing['id']}_photo_{mode}.png")
            if mode == 'plate':
                plates[ing['id']] = a
            if mode in ('card', 'thumb'):
                bg = win_bg if mode == 'card' else thumb_bg
                save(UI.deboss(a, bg, mark=(mode == 'card')), f"ing/{ing['id']}_{mode}_blot.png")
    # paper pop-ups: a few big die-cut pieces that stand up out of the gutter on the spreads that keep a
    # clear zone for them (title, section openers, brews), each painted at the size it is shown
    for key, spec in POPUPS.items():
        if 'cup' in spec:
            r = next(r for r in RECIPES if r['id'] == spec['cup'])
            art = cup(random.Random(r['id']), r['tea'][0], r['tea'][1], r['glaze'], S=spec['S'])
        else:
            cut = PH.cutout if spec.get('photo') and PH.has(spec['ing']) else I.popup_art
            art = cut(spec['ing'], spec['h'], spec['max_w'])
        front, back, x0 = C.popup_piece(art, spec['cx'], reach=spec.get('reach', 9))
        save(front, f'popup_{key}.png')
        save(back, f'popup_{key}_back.png')
        POPUP_X0[key] = x0
    # assets of earlier looks that nothing draws any more
    for f in os.listdir(OUT):
        if f.startswith(('doodle_', 'tape_', 'pin_')) or f in ('plate_mount.png', 'icon_kettle.png', 'icon_mortar.png',
                                                             'stack_near.png'):
            os.remove(os.path.join(OUT, f))
        elif f.startswith('popup_') and f[6:].replace('_back', '').replace('.png', '') not in POPUPS:
            os.remove(os.path.join(OUT, f))
    for f in os.listdir(os.path.join(OUT, 'ing')):
        if '_popup' in f:
            os.remove(os.path.join(OUT, 'ing', f))
    return win


DESK_PAD = 6
# the pop-ups: what each is painted from, how big (px, shown 1:1), where its art stands (cx: page px from
# the gutter, negative = left) and its base line (v: page row). Each spread lays out round its zone.
POPUPS = {
    'title': {'ing': 'sencha', 'h': 104, 'max_w': 104, 'cx': -38, 'v': 282, 'reach': 5},
    'leaves': {'ing': 'sencha_whole', 'photo': True, 'h': 52, 'max_w': 124, 'cx': 0, 'v': 290},
    'blossoms': {'ing': 'osmanthus', 'photo': True, 'h': 56, 'max_w': 124, 'cx': 0, 'v': 290},
    'forest': {'ing': 'lantern_cap', 'photo': True, 'h': 54, 'max_w': 124, 'cx': 0, 'v': 290},
    'brews': {'cup': 'hearthside', 'S': 2.0, 'cx': -52, 'v': 287, 'reach': 5},
}
POPUP_X0 = {}


def blank_cup():
    """The empty recipe slot: a clean teacup-and-saucer silhouette blind-stamped into the page with a
    neat question mark."""
    W, H = 72, 52
    Y, X = np.mgrid[0:H, 0:W] + 0.5
    cx = W / 2
    bowl = (Y > 6) & (Y < 36) & (np.abs(X - cx) < 24 * np.sqrt(np.clip(1 - ((Y - 6) / 31.0) ** 2, 0, 1)) + 0.01)
    foot = (Y >= 35) & (Y < 39) & (np.abs(X - cx) < 10)
    saucer = (((X - cx) / 34.0) ** 2 + ((Y - 41) / 6.0) ** 2 < 1)
    handle = (np.abs(np.hypot((X - cx - 25) / 7.0, (Y - 17) / 8.0) - 1) < 0.28) & (X > cx + 22)
    sil = bowl | foot | saucer | handle
    art = P.canvas(W, H)
    P.put(art, sil, (0, 0, 0))
    return UI.deboss(art, P.C('parch', 6), mark=True, qy=14)


ICONS = ('leaf', 'blossom', 'mushroom', 'cup', 'quill', 'clock', 'thermo', 'flame', 'moon', 'sun', 'stone',
         'drop', 'arrow', 'plus', 'seal', 'ring')
ICON_META = {}
PAPERS = {}
WR_VARIANTS = 24
# the wear of each leaf, by leaf (spread k's right page and spread k+1's left page are its two faces):
# planned against what is printed on both faces, so no tear, fold or crease touches text, cards or links
LEAF_WEAR = [
    {'seed': 0, 'tab': None, 'big': ('corner', 74, 62), 'med': [], 'creases': [[(204, 293), (228, 266), (264, 244)], [(228, 3), (246, 22), (264, 34)]]},
    {'seed': 1, 'tab': None, 'big': None, 'med': [('trc', 32, 25), ('foot', 84, 19)], 'creases': [[(228, 3), (246, 22), (264, 34)]]},
    {'seed': 2, 'tab': (9, 61), 'big': ('tear', 200, 48, 0.12), 'med': [], 'creases': [[(250, 60), (254, 110), (252, 160)]]},
    {'seed': 3, 'tab': None, 'big': None, 'med': [('foot', 90, 19), ('tape', 190)], 'creases': [[(60, 292), (40, 282), (8, 274)], [(256, 150), (259, 200), (255, 250)]]},
    {'seed': 4, 'tab': None, 'big': ('dogear', 42), 'med': [], 'creases': [[(256, 150), (259, 200), (255, 250)]]},
    {'seed': 5, 'tab': None, 'big': None, 'med': [('stitch', 84), ('top', 150, 11)], 'creases': [[(204, 293), (228, 266), (264, 244)]]},
    {'seed': 6, 'tab': None, 'big': ('chunk', 30, 86, 21), 'med': [], 'creases': [[(228, 3), (246, 22), (264, 34)], [(250, 60), (254, 110), (252, 160)]]},
    {'seed': 7, 'tab': None, 'big': None, 'med': [('fore', 150, 21), ('trc', 32, 25)], 'creases': [[(250, 60), (254, 110), (252, 160)]]},
    {'seed': 8, 'tab': (63, 115), 'big': ('corner', 74, 62), 'med': [], 'creases': [[(60, 292), (40, 282), (8, 274)]]},
    {'seed': 9, 'tab': None, 'big': None, 'med': [('topdog', 25), ('foot', 78, 19)], 'creases': [[(256, 150), (259, 200), (255, 250)], [(204, 293), (228, 266), (264, 244)]]},
    {'seed': 10, 'tab': None, 'big': ('tear', 214, 48, 0.12), 'med': [], 'creases': [[(204, 293), (228, 266), (264, 244)]]},
    {'seed': 11, 'tab': None, 'big': None, 'med': [('top', 166, 11), ('fore', 90, 21)], 'creases': [[(228, 3), (246, 22), (264, 34)]]},
    {'seed': 12, 'tab': None, 'big': ('dogear', 50), 'med': [], 'creases': [[(250, 60), (254, 110), (252, 160)], [(60, 292), (40, 282), (8, 274)]]},
    {'seed': 13, 'tab': None, 'big': None, 'med': [('top', 190, 11), ('fore', 150, 21)], 'creases': [[(60, 292), (40, 282), (8, 274)]]},
    {'seed': 14, 'tab': (117, 169), 'big': ('chunk', 30, 86, 21), 'med': [], 'creases': [[(204, 293), (228, 266), (264, 244)]]},
    {'seed': 15, 'tab': None, 'big': None, 'med': [('trc', 32, 25), ('foot', 78, 19)], 'creases': [[(204, 293), (228, 266), (264, 244)], [(228, 3), (246, 22), (264, 34)]]},
    {'seed': 16, 'tab': None, 'big': ('corner', 74, 62), 'med': [], 'creases': [[(228, 3), (246, 22), (264, 34)]]},
    {'seed': 17, 'tab': None, 'big': None, 'med': [('foot', 96, 19), ('top', 222, 11)], 'creases': [[(250, 60), (254, 110), (252, 160)]]},
    {'seed': 18, 'tab': None, 'big': ('tear', 200, 48, 0.12), 'med': [], 'creases': [[(60, 292), (40, 282), (8, 274)], [(256, 150), (259, 200), (255, 250)]]},
    {'seed': 19, 'tab': None, 'big': None, 'med': [('top', 150, 11), ('fore', 190, 21)], 'creases': [[(256, 150), (259, 200), (255, 250)]]},
    {'seed': 20, 'tab': (171, 223), 'big': ('chunk', 30, 86, 21), 'med': [], 'creases': [[(228, 3), (246, 22), (264, 34)]]},
    {'seed': 21, 'tab': None, 'big': None, 'med': [('fore', 110, 21), ('trc', 32, 25)], 'creases': [[(228, 3), (246, 22), (264, 34)], [(250, 60), (254, 110), (252, 160)]]},
    {'seed': 22, 'tab': None, 'big': ('tear', 200, 48, 0.12), 'med': [], 'creases': [[(250, 60), (254, 110), (252, 160)]]},
    {'seed': 23, 'tab': (225, 277), 'big': None, 'med': [('topdog', 25), ('foot', 96, 19)], 'creases': [[(60, 292), (40, 282), (8, 274)]]},
]
BLOOM_FRAMES, BLOOM_FPS = 13, 12


def leaf_shapes(n):
    """Which paper each leaf has: its own (see LEAF_WEAR)."""
    return [k % len(LEAF_WEAR) for k in range(n)]


def _bloom_job(i):
    return bloom_strip(INGREDIENTS[i])


def bloom_strip(ing):
    """The flavour blossom opening when its page lands: petal after petal, clockwise from the top, each
    sprung out past its length and settling back. Frames left to right."""
    import recipe_book_icons as IC
    w = ing['wash']
    seed = zlib.crc32(ing['id'].encode()) % 9973
    fr = []
    for i in range(BLOOM_FRAMES):
        t = (i + 1) / BLOOM_FPS
        g = [min(1.12, max(0.0, IC.spring(t - (0.04 + k * 0.085), 2.1, 0.36))) for k in range(5)]
        ink, wash = HD.flavour_blossom(ing['profile'], w[0], w[1], w[2], 30, seed, grow=g)
        im = Image.fromarray(wash)
        im.alpha_composite(Image.fromarray(ink))
        fr.append(np.array(im))
    return np.concatenate(fr, 1)


def data(card_window):
    ings = []
    for ing in INGREDIENTS:
        d = dict(ing)
        d.setdefault('discovered', True)
        wash = d.pop('wash')
        d['wash'] = [list(P.C(wash[0], wash[1])), list(P.C(wash[0], wash[2])), list(P.C(wash[0], max(0, wash[1] - 2)))]
        painted = {m: f"ing/{ing['id']}_{m}.png" for m in ('plate', 'card', 'thumb')}
        d['images'] = {m: f"ing/{ing['id']}_photo_{m}.png" for m in painted} if PH.has(ing['id']) else painted
        d['painted'] = painted
        d['blots'] = {m: f"ing/{ing['id']}_{m}_blot.png" for m in ('card', 'thumb')}
        d['chart'] = {'ink': f"ing/{ing['id']}_chart_ink.png", 'wash': f"ing/{ing['id']}_chart_wash.png",
                      'bloom': f"ing/{ing['id']}_bloom.png", 'frames': BLOOM_FRAMES, 'fps': BLOOM_FPS}
        d['photo'] = None
        ings.append(d)
    return {
        'config': {
            'background': 'desk.png',
            'background_note': 'One value. An image (default: desk.png, the brewer\'s walnut desk under the '
                               'lamp, painted by the generator; any picture works, 640x360 or a few px larger '
                               'for the mouse parallax) shows the closed ledger lying on it with the '
                               'cover-opening flow. A scene.json (e.g. the brew station, ../brew_station/scene.json) '
                               'instead draws that scene\'s live layers behind the book; the ledger lies open on '
                               'the counter at its recipe_book_hotspot and you pick it up from there. Served over '
                               'http this file is read live; opened from disk the page uses the copy embedded in '
                               'recipe_book.html (rebuild with: python3 generator/recipe_book.py html). Per load: '
                               'recipe_book.html?bg=../brew_station/scene.json&dim=0.3&open=1',
            'scene_patch': 'scene_counter_patch.png',
            'scene_patch_note': 'the bare counter under the ledger, painted by the generator from the scene '
                                '(shown while the book is in your hands); regenerate after the scene changes',
            'background_dim': 0.0,
            'scene_dim': 0.42,
            'scene_dim_note': 'how much a scene.json background is dimmed while the ledger is held up',
            'popups': {k: {'image': f'popup_{k}.png', 'back': f'popup_{k}_back.png', 'x': POPUP_X0.get(k, 0),
                           'v': v['v']} for k, v in POPUPS.items()},
            'popups_note': 'the paper pieces that stand up out of the gutter when a spread lands: the title '
                           'spread, each section opener and the brews. image/back: the die-cut piece (back = '
                           'seen from behind); x: page px of its left column from the gutter (negative = over '
                           'the left page); v: the page row its base stands on. Remove an entry to leave that '
                           'spread flat.',
            'scale': 'auto',
            'start_open': False,
        },
        'images_note': 'Every ingredient shows a real photograph, printed at frame size (ing/<id>_photo_*: plate '
                       '150x150, card 84x78, thumb 30x30; all CC0, sources in photo_credits). The painted '
                       'specimens are kept: copy "painted" into "images" to show those instead. '
                       'To use another photo, set "photo" to an image path or URL (JPG/PNG, any size): it '
                       'replaces all three and is fitted and cropped into each frame. Or replace a single entry '
                       'in "images". Locked ingredients show their "blots" until "discovered" is true.',
        'photo_credits': json.load(open(os.path.join(PH.DIR, 'credits.json'))),
        'axes': [
            {'id': 'warmth', 'label': 'Warmth', 'icon': 'flame'},
            {'id': 'calm', 'label': 'Calm', 'icon': 'moon'},
            {'id': 'brightness', 'label': 'Bright', 'icon': 'sun'},
            {'id': 'earth', 'label': 'Earth', 'icon': 'stone'},
            {'id': 'sweetness', 'label': 'Sweet', 'icon': 'drop'},
        ],
        'card_window': list(card_window),
        'icons': ICON_META,
        'icons_note': 'icons/<name>.png: each a strip of frames, frame w x h: rest frames first (cycled at '
                      'rest_fps, out of phase per icon: the pen line "boils"), then the action frames (played at '
                      'fps when a page lands, on hover and on click). icons.json holds the same table.',
        'papers': PAPERS,
        'leaf_shapes': leaf_shapes(32),
        'flourishes': HD.NFLOURISH,
        'sections': [dict(s, thread=[int(v) for v in P.C(s['cloth'], 3)]) for s in SECTIONS],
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
    # the book's own images as data URIs: opened from disk a browser won't let the page read back the
    # pixels of image files, and the 3D book is rasterised from them (served over http the files are used)
    import base64
    emb = {}
    skip = {'desk.png', 'bg_counter.png', 'scene_counter_patch.png', 'vignette.png', 'cursor.png'}
    for sub in ('', 'ing/', 'icons/'):
        for f in sorted(os.listdir(os.path.join(OUT, sub))):
            if f.endswith('.png') and f not in skip:
                emb[sub + f] = 'data:image/png;base64,' + base64.b64encode(open(os.path.join(OUT, sub, f), 'rb').read()).decode()
    html = html.replace('/*@@IMAGES@@*/null', json.dumps(emb))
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
