"""Cook room, the walls: the big chalkboard, the five recipe cards, the long
storage shelf and everything kept on it or on the apothecary chest (jars,
tins, sacks, bottle, crock, scrolls, herbs, mortar), and the apothecary chest.

The small turned and soft things (glass jar, tin, sack, ...) are shared with
the prep table (remake_props_room1_table.py)."""
import math
import random
import numpy as np
from pixel import Canvas, PAL, step
import pixel
import moss
import remake_props_room1_kit as K
from remake_props_room1_kit import T, px, put, sh, ell, poly, lathe, tube, stroke

PROPS = {}


def reg(name, x, y, **shadow):
    def deco(fn):
        PROPS[name] = (fn, (x, y), shadow)
        return fn
    return deco


# ================================================================ shared small things
def twine(cv, x0, x1, y, knot=True, ends=True, c=('paper1', 'paper2', 'paper0')):
    """Twine wound round a neck: a twisted line, a knot on the right, two ends."""
    for x in range(x0, x1 + 1):
        px(cv, x, y, c[1] if (x // 2) % 2 else c[0])
    if knot:
        px(cv, x1 + 1, y, c[1]); px(cv, x1 + 1, y + 1, c[0])
    if ends:
        px(cv, x1 + 1, y + 2, c[2]); px(cv, x1 + 2, y + 3, c[0]); px(cv, x1 + 2, y + 2, c[2])
        px(cv, x1, y + 2, c[0]); px(cv, x1, y + 3, c[2])


def paper_label(cv, rng, x, y, w, h, word=None, ink='wood1', peel=False, curve=True, base=3):
    """A paper label wrapped round a cylinder: it darkens toward the right as it
    turns away, has a lit top edge and a shadowed bottom edge, rune marks."""
    for j in range(h):
        for i in range(w):
            u = i / max(1, w - 1)
            tone = base + (1 if (u < 0.25 and j < h - 1) else 0) - (1 if u > 0.78 else 0)
            if j == 0:
                tone += 1
            if j == h - 1:
                tone -= 1
            px(cv, x + i, y + j, T('paper', tone))
    if word and len(word) * 4 - 1 <= w - 2:
        tw = len(word) * 4 - 1
        pixel.text(cv, x + (w - tw) // 2, y + (h - 5) // 2, word, ink, rng, True)
    elif word:
        K.micro_runes(cv, rng, x + 1, y + h // 2 - 1, w - 2, ink)
    if peel:
        px(cv, x + w - 1, y, None); px(cv, x + w - 2, y, T('paper', base + 1)); px(cv, x + w - 1, y + 1, T('paper', base - 1))


def glass_jar(rng, w, h, fill, fill_frac=0.72, lid='cork', word=None, label=True, string=True, open_top=False,
              content='leaf'):
    """Glass storage jar (w x h, no margin): the contents seen through tinted
    glass, a thick glass base, highlights where the glass turns to the light, a
    lid, a twine tie and a paper label. open_top: lid off, we look into the mouth
    (it stands below the eye line)."""
    cv = Canvas(w, h)
    lid_h = max(3, h // 7)
    neck = 0.64
    cx = w / 2

    def prof(t):
        if t < 0.08:
            return w / 2 * neck + 0.5
        if t < 0.2:
            return w / 2 * (neck + (1 - neck) * math.sin((t - 0.08) / 0.12 * math.pi / 2))
        if t > 0.94:
            return w / 2 - 1.0
        return w / 2
    by = lid_h
    bh = h - by
    m = np.zeros((h, w), bool)
    for j in range(bh):
        hw = prof(j / max(1, bh - 1))
        m[by + j, int(round(cx - hw)):int(round(cx + hw))] = True
    # the glass itself (empty part): a dark cool tint with the far wall showing
    S = lathe(cv, cx, by, bh, prof, ['sky0', 'sky1', 'sky2', 'sky2'], amb=0.3, refl=0.0, cuts=[0.4, 0.62, 0.8])
    # contents
    top_fill = by + int(bh * (1 - fill_frac))
    inner = m.copy()
    inner[:, :] = False
    for y in range(top_fill, h - 2):
        row = np.nonzero(m[y])[0]
        if len(row) > 2:
            inner[y, row[0] + 1:row[-1]] = True
    n = len(fill)
    # contents: a dark bed, then small shapes packed in from the bottom up - rolled leaves, berries, florets
    for (y, x) in zip(*np.nonzero(inner)):
        px(cv, x, y, step(K.rgb(fill[0]), -1))
    ys, xs = np.nonzero(inner)
    cr = random.Random(int(w * 31 + h * 7 + n))
    cells = list(zip(ys, xs))
    cr.shuffle(cells)
    for (y, x) in cells[:max(1, len(cells) * 2 // 3)]:
        if content == 'berry':
            for (dx, dy, k) in ((0, 0, 1), (1, 0, 0), (0, 1, 0), (1, 1, -1)):
                if inner[min(h - 1, y + dy), min(w - 1, x + dx)]:
                    px(cv, x + dx, y + dy, fill[0] if k == 0 else (fill[1] if k > 0 else fill[-1]))
            if cr.random() < 0.35:
                px(cv, x, y, 'red5')
        elif content == 'blossom':
            c = fill[cr.randrange(n)]
            for (dx, dy) in ((0, -1), (-1, 0), (1, 0), (0, 1)):
                if inner[max(0, min(h - 1, y + dy)), max(0, min(w - 1, x + dx))]:
                    px(cv, x + dx, y + dy, c)
            px(cv, x, y, 'gold3' if cr.random() < 0.5 else 'paper4')
        else:
            dx, dy = cr.choice(((1, 0), (1, 1), (1, -1), (0, 1)))
            c0, c1 = fill[cr.randrange(n)], fill[cr.randrange(n)]
            for k in range(3):
                X, Y = x + dx * k, y + dy * k
                if 0 <= Y < h and 0 <= X < w and inner[Y, X]:
                    px(cv, X, Y, c0 if k < 2 else c1)
    for (y, x) in zip(*np.nonzero(inner)):
        u = (x + 0.5 - cx) / (w / 2)
        if u > 0.5:
            sh(cv, x, y, -1)                                     # the far side of the jar, in shade
        elif u < -0.55 and (x + y) % 2 == 0:
            sh(cv, x, y, 1)
    for x in range(1, w - 1):                                  # the heaped top of the contents
        if inner[top_fill, x] and rng.random() < 0.55:
            px(cv, x, top_fill - 1, fill[(x * 2) % n])
    # thick glass base and the walls catching the light
    for x in range(w):
        if m[h - 2, x]:
            px(cv, x, h - 2, 'sky3' if 0.2 < x / w < 0.6 else 'sky2')
        if m[h - 1, x]:
            px(cv, x, h - 1, 'sky1')
    hx = max(1, int(w * 0.2))
    for y in range(by + int(bh * 0.24), h - 3):
        px(cv, hx, y, 'white' if y < h - 6 else 'sky4')
        if y % 5 != 3:
            px(cv, hx + 1, y, 'sky4')
    for y in range(by + int(bh * 0.3), h - 4):
        px(cv, w - 2, y, 'sky3' if y % 4 else 'sky2')
    for y in range(by + 1, by + int(bh * 0.2)):                # the shoulder glints
        row = np.nonzero(m[y])[0]
        if len(row):
            px(cv, row[0] + 1, y, 'sky4')
    # lid
    nx0 = int(round(cx - w / 2 * neck)) - 1
    nw = w - 2 * nx0
    if open_top:
        # the mouth, seen from above: the rim and the contents inside
        rim = K.ell(w, h, cx, lid_h + 1.2, w / 2 * neck + 0.6, 2.0)
        inn = K.ell(w, h, cx, lid_h + 1.4, w / 2 * neck - 0.6, 1.2)
        put(cv, rim & ~inn, 'sky3')
        for (y, x) in zip(*np.nonzero(rim & ~inn)):
            if x > cx + 2:
                px(cv, x, y, 'sky2')
            if y <= lid_h and x < cx:
                px(cv, x, y, 'sky4')
        for (y, x) in zip(*np.nonzero(inn)):
            px(cv, x, y, fill[(x + y) % n] if x < cx + 2 else step(K.rgb(fill[(x + y) % n]), -1))
    elif lid == 'cork':
        for y in range(0, lid_h + 1):
            for x in range(nx0 + 1, nx0 + nw - 1):
                u = (x - nx0) / nw
                c = 'wood5' if u < 0.35 else ('wood4' if u < 0.75 else 'wood3')
                if y == 0:
                    c = 'wood5' if u < 0.7 else 'wood4'
                px(cv, x, y, c)
        for (x, y) in ((nx0 + 2, 1), (nx0 + nw - 4, 2), (nx0 + nw // 2, lid_h - 1)):
            px(cv, x, y, 'wood2')                              # cork pores
    else:
        rmp = {'wood': ['wood1', 'wood2', 'wood3', 'wood4', 'wood5'], 'metal': ['stone0', 'stone1', 'stone2', 'stone3', 'stone4'],
               'gold': ['gold0', 'gold1', 'gold2', 'gold3', 'gold4']}[lid]
        lathe(cv, cx, 0, lid_h + 1, lambda t: nw / 2 + 0.5, rmp, amb=0.2, refl=0.12, spec=0.1, spec_col=rmp[-1],
              cuts=[0.3, 0.48, 0.62, 0.74])
        for x in range(nx0, nx0 + nw):
            sh(cv, x, lid_h, -1)
            if lid != 'wood' and x % 2 == 0:
                sh(cv, x, 1, -1)                              # knurled ridges
    if string and not open_top:
        twine(cv, nx0, nx0 + nw - 1, lid_h + 2)
    if label and w >= 12:
        ly = by + int(bh * 0.44)
        lw, lh = w - 5, max(7, h // 4)
        paper_label(cv, rng, 2, ly, lw, lh, word, peel=rng.random() < 0.5)
    return cv


def tin(rng, w, h, base, band=None, dent=False, word='CHA'):
    """Tea tin: a lacquered cylinder with an iron slip lid, a coloured band, a
    stamped rune mark, scratches through to the metal, rust at the seams."""
    cv = Canvas(w, h)
    cx = w / 2
    rmp = [T(base, i) for i in range(0, 5)]
    S = lathe(cv, cx, 0, h, lambda t: w / 2 - (0.5 if t > 0.97 else 0), rmp, amb=0.22, refl=0.16, spec=0.05,
              spec_col=T(base, 5), cuts=[0.26, 0.44, 0.6, 0.74])
    # slip lid of tinned iron
    lathe(cv, cx, 0, 5, lambda t: w / 2, ['stone0', 'stone1', 'stone2', 'stone3', 'stone4'], amb=0.22, refl=0.16,
          spec=0.12, spec_col='white', cuts=[0.26, 0.44, 0.6, 0.74])
    for x in range(w):
        px(cv, x, 5, T(base, 0))                              # the lid's shadow on the body
        if x % 3 == 1:
            sh(cv, x, 0, 1)
    px(cv, 2, 1, 'white')
    if band:
        bramp = [T(band, i) for i in range(0, 5)]
        b0 = h // 2 - 3
        lathe(cv, cx, b0, 6, lambda t: w / 2, bramp, amb=0.22, refl=0.16, spec=0.12, spec_col=T(band, 5),
              cuts=[0.26, 0.44, 0.6, 0.74])
        for x in range(1, w - 1, 3):                          # embossed pattern on the band
            sh(cv, x, b0 + 2, -1); sh(cv, x + 1, b0 + 3, -1)
        stamp_y = b0 + 8
    else:
        stamp_y = h // 2
    # a paper label with a big brush glyph
    if word is not None:
        lw, lh = min(w - 6, 10), 9
        lx, ly = int(cx - lw / 2), stamp_y - 1
        paper_label(cv, rng, lx, ly, lw, lh, None)
        gr = random.Random(len(word) + w)
        gx, gy = lx + lw // 2 - 3, ly + 2
        for (x0, y0, x1, y1) in ((0, 0, 5, 0), (2, 0, 2, 4), (0, 2, 5, 2), (1, 4, 4, 4), (5, 0, 5, 3)):
            if gr.random() < 0.8:
                for (x, y) in stroke(Canvas(w, h), [(gx + x0, gy + y0), (gx + x1, gy + y1)], 'white'):
                    px(cv, x, y, 'ink' if (x + y) % 4 else 'wood0')
    # scratches through the lacquer, rust at the bottom seam
    for (x0, y0, x1, y1) in ((3, h - 6, 6, h - 4), (w - 6, 8, w - 4, 11)):
        for (x, y) in stroke(Canvas(w, h), [(x0, y0), (x1, y1)], 'white'):
            px(cv, x, y, 'stone3')
    for x in (2, 5, w - 4):
        px(cv, x, h - 2, 'copper1'); px(cv, x, h - 1, 'copper0')
    if dent:
        for (dx, dy, n) in ((0, 0, -2), (1, 0, -1), (-1, 1, -1), (0, 1, -1), (1, 1, 1), (-1, -1, 1), (0, 2, 1)):
            sh(cv, w * 0.62 + dx, h * 0.62 + dy, n)
    return cv


def sack_shape(rng, w, h, base='paper', tie='red2', mark=True, spill=None, seed=1, torn=False):
    """Small burlap sack: a slumped body shaded soft, a gathered neck with
    creases, a frilled mouth, a cord tie, the weave in the mid tones."""
    cv = Canvas(w, h)
    cx = w / 2
    neck_y = int(h * 0.3)
    pts = [(cx - 3, 1), (cx - 1, 0), (cx + 2, 1), (cx + 4, 0), (cx + 4, neck_y - 2), (cx + 3, neck_y),
           (cx + w * 0.3, neck_y + h * 0.15), (w - 1, h * 0.62), (w - 1.5, h - 2), (w - 4, h - 1), (4, h - 1),
           (1, h - 3), (0.5, h * 0.64), (cx - w * 0.3, neck_y + h * 0.16), (cx - 3, neck_y), (cx - 4, neck_y - 2)]
    m = poly(w, h, pts)
    BUR = [T(base, i) for i in range(0, 5)]
    K.shade_mask(cv, m, BUR, R=w * 0.32, profile='soft', amb=0.32, cuts=[0.3, 0.46, 0.64, 0.84])
    K.burlap(cv, m, base)
    # creases running up into the gathered neck
    for (x0, y0, x1, y1) in ((cx - 1, neck_y + 1, cx - w * 0.22, h * 0.62), (cx + 1, neck_y + 1, cx + w * 0.18, h * 0.55),
                             (cx, neck_y + 2, cx - 1, h * 0.45)):
        for (x, y) in stroke(Canvas(w, h), [(x0, y0), (x1, y1)], 'white'):
            if m[y, x]:
                sh(cv, x, y, -1)
                if m[y, x + 1]:
                    sh(cv, x + 1, y, 1)
    # the bottom sits flat: a darker band where it rests
    for x in range(w):
        for y in (h - 1, h - 2):
            if m[y, x]:
                sh(cv, x, y, -1)
    # cord tie with its knot
    for x in range(int(cx - 4), int(cx + 5)):
        px(cv, x, neck_y - 1, T(K.ramp_name(tie), int(tie[-1]) + (1 if x < cx else 0)))
        px(cv, x, neck_y, step(K.rgb(tie), -1))
    px(cv, cx + 5, neck_y, tie); px(cv, cx + 6, neck_y + 1, tie); px(cv, cx + 6, neck_y + 3, step(K.rgb(tie), -1))
    px(cv, cx + 7, neck_y + 2, step(K.rgb(tie), -1))
    # the frilled mouth: fabric edge with frayed threads
    for x in range(int(cx - 4), int(cx + 5)):
        px(cv, x, 0 if x % 3 else 1, T(base, 4 if x < cx else 3))
    if mark:                                                   # stencilled leaf, faded
        mx, my = int(cx) - 3, int(h * 0.62)
        for k in range(7):
            if k != 3:
                px(cv, mx + k, my + 2 - k // 2, 'jade1')
            if 1 < k < 6:
                px(cv, mx + k, my - k // 2, 'jade1')
        px(cv, mx - 1, my + 3, 'jade1')
    if spill:
        for k in range(7):
            px(cv, cx - 3 + k, k % 2, spill[k % len(spill)])
        px(cv, cx - 1, -0, spill[0]); px(cv, cx + 1, 1, spill[-1])
    return cv


# ================================================================ chalkboard
@reg('recipe_board', 246, 74)
def recipe_board():
    W, H = 234, 120
    cv = Canvas(W, H)
    rng = random.Random(1100)
    F = 7                                                      # frame width
    yy, xx = np.mgrid[0:H, 0:W]
    # the slate: deep teal, wiped clean in broad arcs, with ghosts of old chalk
    slate = (xx >= F) & (xx < W - F) & (yy >= F) & (yy < H - F)
    put(cv, slate, 'teal0')
    # wiped with a rag: long overlapping side-to-side swathes leave a faint chalk haze
    haze = np.zeros((H, W))
    wr = random.Random(77)
    for k in range(14):
        y0 = wr.uniform(12, H - 14)
        x0, x1 = wr.uniform(F, W * 0.5), wr.uniform(W * 0.5, W - F)
        bend = wr.uniform(-5, 5)
        wd = wr.uniform(4, 9)
        amp = wr.uniform(0.25, 0.55)
        u = np.clip((xx - x0) / max(1, x1 - x0), 0, 1)
        yc = y0 + bend * np.sin(u * np.pi) + (xx - x0) * wr.uniform(-0.04, 0.04)
        fall = np.clip(np.minimum(xx - x0, x1 - xx) / 14.0, 0, 1)
        haze += amp * np.exp(-((yy - yc) / wd) ** 2) * fall
    haze += 0.15 * (K.WG.noise2(xx / 23.0, yy / 9.0, 3.0) - 0.5)
    # the haze is laid down as the rag left it: short horizontal smears, denser where it lingered
    dens = np.clip(haze, 0, 0.7)
    for y in range(F + 2, H - F - 1):
        x = F + 1 + (y * 7) % 5
        while x < W - F - 2:
            hsh = K.WG._hash(float(x), float(y), 13.0)
            ln = 2 + int(hsh * 7)
            if hsh < dens[y, x] * 1.15 and slate[y, x]:
                for k in range(ln):
                    if x + k < W - F - 1 and (k < ln - 1 or hsh > 0.3):
                        px(cv, x + k, y, 'teal1')
                x += ln + 2 + int(K.WG._hash(float(x), float(y), 17.0) * 6)
            else:
                x += 3 + int(hsh * 5)
    # where the rag turned, a firmer streak
    for (x0, y0, x1, y1) in ((40, 58, 120, 52), (128, 34, 196, 40), (60, 88, 150, 92)):
        for (x, y) in stroke(Canvas(W, H), K.smooth_path([(x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2 + 2), (x1, y1)], 8),
                             'white'):
            if (x // 2 + y) % 3:
                px(cv, x, y, 'teal1')
    # ghost writing: a title and some lines, half wiped away
    ghost = Canvas(W, H)
    pixel.text(ghost, 22, 16, 'SENCHA', 'white', rng, True)
    pixel.text(ghost, 22, 26, '80C 2 MIN', 'white', rng, True)
    pixel.text(ghost, 130, 70, 'HOJI', 'white', rng, True)
    pixel.text(ghost, 150, 84, '95C', 'white', rng, True)
    gy, gx = np.nonzero(ghost.a[..., 3] > 0)
    for (y, x) in zip(gy, gx):
        if K.WG._hash(float(x // 3), float(y // 2), 2.0) > 0.35:
            px(cv, x, y, 'teal2' if K.WG._hash(float(x), float(y), 5.0) > 0.8 else 'teal1')
    for a in range(0, 360, 9):                                 # a ghost circle diagram
        if 40 < a < 300:
            px(cv, 186 + math.cos(math.radians(a)) * 13, 30 + math.sin(math.radians(a)) * 10, 'teal1')
    for (x0, y0, x1, y1) in ((30, 92, 88, 90), (100, 40, 118, 52), (160, 102, 200, 99)):    # fine scratches
        for (x, y) in stroke(Canvas(W, H), [(x0, y0), (x1, y1)], 'white'):
            if slate[y, x] and (x + y) % 5:
                px(cv, x, y, 'teal1')
    # chalk dust settled at the bottom
    for x in range(F, W - F):
        for k, th in ((1, 0.35), (2, 0.7), (3, 0.9)):
            if K.WG._hash(float(x), float(k), 9.0) > th:
                px(cv, x, H - F - k, 'teal2' if k == 1 else 'teal1')
    # the frame lip shades the slate along the top and left
    for x in range(F, W - F):
        px(cv, x, F, 'ink'); sh(cv, x, F + 1, -1)
    for y in range(F, H - F):
        px(cv, F, y, 'ink'); sh(cv, F + 1, y, -1)
    # the frame: four mitred boards with grain, a lit chamfer outside, a dark lip inside
    top = poly(W, H, [(0, 0), (W, 0), (W - F, F), (F, F)])
    bot = poly(W, H, [(F, H - F), (W - F, H - F), (W, H), (0, H)])
    lef = poly(W, H, [(0, 0), (F, F), (F, H - F), (0, H)]) & ~top & ~bot
    rig = poly(W, H, [(W - F, F), (W, 0), (W, H), (W - F, H - F)]) & ~top & ~bot
    tmp = Canvas(W, H)
    K.plank(tmp, 0, 0, W, F, 'wood', 3, 1.3, 'h', ring=2.2)
    K.plank(tmp, 0, H - F, W, F, 'wood', 3, 2.9, 'h', ring=2.2)
    K.plank(tmp, 0, 0, F, H, 'wood', 3, 4.1, 'v', ring=2.2)
    K.plank(tmp, W - F, 0, F, H, 'wood', 2, 5.7, 'v', ring=2.2)
    for m_ in (top, bot, lef, rig):
        cv.a[m_] = tmp.a[m_]
    for i in range(W):                                         # chamfers: lit top/left, shaded bottom/right
        px(cv, i, 0, 'wood1'); px(cv, i, 1, 'wood5'); px(cv, i, H - 1, 'wood0'); px(cv, i, H - 2, 'wood1')
        px(cv, i, F - 1, 'wood1') if F <= i < W - F else None
        px(cv, i, H - F, 'wood4') if F <= i < W - F else None
    for j in range(H):
        px(cv, 0, j, 'wood1'); px(cv, 1, j, 'wood5') if 1 <= j < H - 2 else None
        px(cv, W - 1, j, 'wood0'); px(cv, W - 2, j, 'wood1') if 1 <= j < H - 1 else None
        px(cv, F - 1, j, 'wood1') if F <= j < H - F else None
        px(cv, W - F, j, 'wood3') if F <= j < H - F else None
    for k in range(F):                                         # mitre joints
        for (x, y) in ((k, k), (W - 1 - k, k), (k, H - 1 - k), (W - 1 - k, H - 1 - k)):
            px(cv, x, y, 'wood1')
    # chips knocked out of the frame, and nail holes
    for (x, y) in ((40, 2), (95, 3), (172, H - 3), (3, 58), (W - 4, 40), (130, H - 4)):
        K.chip(cv, rng, x, y, r=1.2, elong=1.8 if y < 10 or y > H - 10 else 0.6)
    # brass corner plates with nails, tarnished, verdigris in the cracks
    for (bx, by, fx, fy) in ((0, 0, 1, 1), (W - 13, 0, -1, 1), (0, H - 13, 1, -1), (W - 13, H - 13, -1, -1)):
        plate = poly(13, 13, [(0, 0), (13, 0), (13, 4), (4, 13), (0, 13)])
        if fx < 0:
            plate = plate[:, ::-1]
        if fy < 0:
            plate = plate[::-1, :]
        for (y, x) in zip(*np.nonzero(plate)):
            lit = (x * fx if fx > 0 else (12 - x)) + (y if fy > 0 else (12 - y))
            c = 'gold2'
            if (fx > 0 and x == 0) or (fy > 0 and y == 0):
                c = 'gold4'
            elif (fx < 0 and x == 12) or (fy < 0 and y == 12):
                c = 'gold0'
            px(cv, bx + x, by + y, c)
        # the plate's inner edge
        for k in range(13):
            ex, ey = (k, 0) if True else (0, 0)
        for (y, x) in zip(*np.nonzero(plate)):
            nb = [(x + dx, y + dy) for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1))]
            if any(0 <= a < 13 and 0 <= b < 13 and not plate[b, a] for a, b in nb):
                px(cv, bx + x, by + y, 'gold1' if (x + y) > 8 else 'gold3')
        for (nx, ny) in ((3, 3), (8, 2), (2, 8)):
            X = bx + (nx if fx > 0 else 12 - nx)
            Y = by + (ny if fy > 0 else 12 - ny)
            px(cv, X, Y, 'gold4'); px(cv, X + 1, Y, 'gold1'); px(cv, X, Y + 1, 'gold1'); px(cv, X + 1, Y + 1, 'gold0')
        for (tx, ty) in ((5, 6), (6, 5), (10, 3)):
            X = bx + (tx if fx > 0 else 12 - tx)
            Y = by + (ty if fy > 0 else 12 - ty)
            if cv.get(X, Y)[:3] == K.rgb('gold2'):
                px(cv, X, Y, 'teal2' if (tx + ty) % 2 else 'gold1')
    # the chalk ledge along the bottom: a lit top, a shaded front, shadow beneath
    lx0, lx1, ly = 12, W - 13, H - 9
    for x in range(lx0, lx1 + 1):
        px(cv, x, ly, 'wood5'); px(cv, x, ly + 1, 'wood4')
        for k, c in ((2, 'wood3'), (3, 'wood3'), (4, 'wood2'), (5, 'wood1')):
            px(cv, x, ly + k, c)
        if x % 11 == 3:
            px(cv, x, ly + 3, 'wood2')
        px(cv, x, ly + 6, 'wood0')
    for y in range(ly, ly + 6):
        px(cv, lx0, y, 'wood4'); px(cv, lx1, y, 'wood1')
    for x in range(lx0 + 2, lx1 - 2):                          # chalk dust in the groove
        hh = K.WG.noise2(x / 6.0, 3.0, 4.0)
        if hh > 0.62:
            px(cv, x, ly, 'paper4' if hh > 0.75 else 'paper3')
    # chalk sticks and the felt eraser
    for (x0, ln, ramp) in ((44, 9, ['paper2', 'paper3', 'paper4', 'white']), (56, 6, ['pink1', 'pink2', 'pink3', 'pink4'])):
        for x in range(x0, x0 + ln):
            px(cv, x, ly - 3, ramp[3]); px(cv, x, ly - 2, ramp[2]); px(cv, x, ly - 1, ramp[1])
        px(cv, x0 + ln, ly - 2, ramp[1]); px(cv, x0 + ln, ly - 3, ramp[2])     # the worn round end
        px(cv, x0 - 1, ly - 2, ramp[2]); px(cv, x0, ly - 3, ramp[2])
    ex = 186
    for x in range(ex, ex + 20):
        u = (x - ex) / 19
        px(cv, x, ly - 6, 'wood5' if u < 0.6 else 'wood4')
        px(cv, x, ly - 5, 'wood4' if u < 0.7 else 'wood3')
        px(cv, x, ly - 4, 'wood3' if x % 7 else 'wood2')
        px(cv, x, ly - 3, 'stone3' if u < 0.5 else 'stone2')
        px(cv, x, ly - 2, 'stone2' if x % 3 else 'paper3')
        px(cv, x, ly - 1, 'stone1')
    px(cv, ex - 1, ly - 4, 'wood3'); px(cv, ex + 20, ly - 4, 'wood1')
    # moss creeping onto the lower corners from the damp wall
    for (mx, mw, mh) in ((0, 15, 9), (W - 17, 16, 11)):
        moss.clump(cv, random.Random(mx + 3), mx, H - 1, mw, mh, mode='ledge', spores=0.3)
    moss.clump(cv, random.Random(8), 1, H - 19, 6, 9, mode='wall', spores=0.0)
    moss.clump(cv, random.Random(9), W - 7, H - 22, 6, 11, mode='wall', spores=0.0)
    return K.finish(K.margin(cv))


# ================================================================ recipe cards
CARDS = {'leaf': ('SENCHA', ['80C', '2 MIN', '3G LEAF']),
         'teapot': ('HOJICHA', ['95C', '1 MIN', 'ROAST']),
         'flower': ('ROSE', ['90C', '4 MIN', 'HONEY']),
         'drops': ('MIZU', ['COLD', '8 HRS', 'SLOW']),
         'burnt': ('SECRET', ['DONT', 'TELL', 'FIRE'])}


def recipe_card(seed, icon, W, H):
    """A recipe card clipped to a nail with a wooden peg: torn paper, stained,
    a fold, the corner curling off the wall; a red title, a little painting,
    three lines of brush runes."""
    rng = random.Random(seed)
    cv = Canvas(W, H)
    top = 6
    pw, ph = W, H - top
    # torn silhouette: a cut top, ragged sides and bottom, a bite out of one edge
    m = np.zeros((H, W), bool)
    lef = [int(round(0.6 + 0.8 * math.sin(j * 0.7 + seed) + (1 if rng.random() < 0.15 else 0))) for j in range(ph)]
    rig = [int(round(0.6 + 0.8 * math.sin(j * 0.5 + seed * 2) + (1 if rng.random() < 0.15 else 0))) for j in range(ph)]
    bot = [int(round(1 + 1.2 * math.sin(i * 0.9 + seed) + (1 if rng.random() < 0.3 else 0))) for i in range(pw)]
    for j in range(ph):
        for i in range(pw):
            if i < lef[j] or i > pw - 1 - rig[j]:
                continue
            if j > ph - 1 - bot[i]:
                continue
            if j == 0 and (i < 1 or i > pw - 2):
                continue
            m[top + j, i] = True
    bx, by = rng.randint(4, pw - 10), ph - 1
    for i in range(6):
        for d in range(int(math.sin(math.pi * i / 6) * 3)):
            m[top + by - d, bx + i] = False
    if icon == 'burnt':                                        # the bottom eaten by fire
        for i in range(pw):
            eat = int(5 + 3 * math.sin(i * 0.55 + 1.0) + 2 * math.sin(i * 1.7))
            m[H - eat:, i] = False
    # paper tones: bleached top left, aged edges, foxing
    yy, xx = np.mgrid[0:H, 0:W]
    tone = np.full((H, W), 3)
    tone = np.where((xx + (yy - top) * 0.7) < 10, 4, tone)
    d_edge = np.zeros((H, W), int)
    er = m.copy()
    for k in range(1, 3):
        er = er & np.roll(er, 1, 0) & np.roll(er, -1, 0) & np.roll(er, 1, 1) & np.roll(er, -1, 1)
        d_edge += er
    tone = np.where(m & (d_edge == 0), 2, tone)
    tone = np.where(m & (d_edge == 1) & (yy > H * 0.6), 2, tone)
    K.put_idx(cv, m, tone, ['paper0', 'paper1', 'paper2', 'paper3', 'paper4'])
    # lit top edge
    for x in range(W):
        if m[top, x]:
            px(cv, x, top, 'paper4')
    # a fold across the middle
    fy = top + int(ph * rng.uniform(0.45, 0.6))
    for x in range(W):
        if m[fy, x]:
            px(cv, x, fy, 'paper2')
        if m[fy + 1, x]:
            px(cv, x, fy + 1, 'paper4')
    # a tea ring and a few foxing spots
    rx, ry_, rr = W - 7, top + 13, 3
    for a in range(0, 360, 10):
        X, Y = rx + math.cos(math.radians(a)) * rr, ry_ + math.sin(math.radians(a)) * rr * 0.85
        if m[int(Y), int(X)] and (a // 10) % 5:
            px(cv, X, Y, 'paper2' if a < 200 else 'paper1')
    for _ in range(5):
        x, y = rng.randint(2, W - 3), rng.randint(top + 3, H - 4)
        if m[y, x]:
            px(cv, x, y, 'paper2')
    # the curled bottom-right corner, its back showing and its shadow on the card
    cs = 5
    rows = np.nonzero(m.any(axis=1))[0]
    yb = rows[-1]
    cols = np.nonzero(m[yb - 2])[0]
    xr = cols[-1] if len(cols) else W - 2
    if icon != 'burnt':
        for i in range(cs):
            for j in range(cs - i):
                m[yb - i, xr - j] = False
                cv.px(xr - j, yb - i, None)
        for i in range(cs):
            for j in range(i + 1):
                x_, y_ = xr - cs + 1 + j, yb - i + j - 1
                if j == i:
                    px(cv, x_, y_, 'paper1')
                else:
                    px(cv, x_, y_, 'paper4' if j < i - 1 else 'paper3')
        for k in range(cs + 1):
            sh(cv, xr - cs - 1 + k, yb - cs + k, -1)
    # title, underline, icon, the recipe in brush runes
    title, lines = CARDS[icon]
    tw = len(title) * 4 - 1
    pixel.text(cv, max(2, (W - tw) // 2), top + 4, title, 'red1', rng, True)
    for x in range(3, W - 4):
        if m[top + 10, x] and not (x > W - 7 and rng.random() < 0.5):
            px(cv, x, top + 10 + (1 if x > W * 0.7 else 0), 'red0' if x % 9 else 'red1')
    ix, iy = W // 2, top + 15
    if icon == 'leaf':
        for k in range(12):                                     # a tea leaf with its midrib and veins
            x = ix - 6 + k
            half = int(2.2 * math.sin(math.pi * k / 11))
            for d in range(-half, half + 1):
                px(cv, x, iy + 3 - k // 2 + d, 'leaf3' if d < 0 else 'leaf2')
            px(cv, x, iy + 3 - k // 2, 'leaf1')
            if k % 3 == 1 and half > 1:
                px(cv, x + 1, iy + 3 - k // 2 - 1, 'leaf1')
        px(cv, ix - 7, iy + 4, 'leaf1'); px(cv, ix - 8, iy + 5, 'leaf1')
    elif icon == 'teapot':
        body = ell(W, H, ix, iy + 2.5, 6.5, 4.2)
        for (y, x) in zip(*np.nonzero(body)):
            px(cv, x, y, 'wood3' if (x < ix - 1 and y < iy + 3) else 'wood2')
        for (x, y) in ((ix + 7, iy + 1), (ix + 8, iy), (ix + 9, iy - 1), (ix + 10, iy - 2)):
            px(cv, x, y, 'wood2')
        for (x, y) in ((ix - 7, iy + 1), (ix - 8, iy + 2), (ix - 8, iy + 3), (ix - 7, iy + 4)):
            px(cv, x, y, 'wood1')
        for x in range(ix - 3, ix + 4):
            px(cv, x, iy - 2, 'wood1')
        px(cv, ix, iy - 3, 'wood1'); px(cv, ix - 3, iy + 1, 'paper4')
        for k in range(3):                                      # steam
            px(cv, ix + 9 + (k % 2), iy - 4 - k, 'paper2')
    elif icon == 'flower':
        for y in range(iy + 3, iy + 9):                          # stem and a leaf
            px(cv, ix + (1 if y > iy + 6 else 0), y, 'leaf2')
        px(cv, ix - 1, iy + 6, 'leaf3'); px(cv, ix - 2, iy + 5, 'leaf3'); px(cv, ix - 1, iy + 5, 'leaf2')
        for (dx, dy, c) in ((-1, -2, 'red4'), (0, -2, 'red3'), (1, -1, 'red3'), (2, -1, 'red2'), (-2, -1, 'red4'),
                            (-2, 0, 'red3'), (2, 0, 'red2'), (-1, 1, 'red3'), (0, 2, 'red2'), (1, 1, 'red2'),
                            (-1, -1, 'red3'), (1, 0, 'red3'), (-1, 0, 'red3'), (0, 1, 'red3'), (0, -1, 'red3'),
                            (1, 2, 'red1'), (-1, 2, 'red2')):
            px(cv, ix + dx, iy + dy, c)
        px(cv, ix, iy, 'gold3'); px(cv, ix - 1, iy - 1, 'red4')
    elif icon == 'drops':
        for k in range(3):
            dx_ = ix - 7 + k * 6
            dy_ = iy - 1 + (1 if k == 1 else 0)
            for (x, y, c) in ((0, 0, 'water2'), (0, 1, 'water2'), (-1, 2, 'sky4'), (0, 2, 'water2'), (1, 2, 'water1'),
                              (-1, 3, 'water2'), (0, 3, 'water1'), (1, 3, 'water0'), (0, 4, 'water0')):
                px(cv, dx_ + x, dy_ + y, c)
    else:
        pixel.text(cv, ix - 4, iy - 1, '?!', 'red2', rng, True)
        px(cv, ix + 5, iy, 'red1')
    for i, ln in enumerate(lines):
        pixel.text(cv, 3, iy + 9 + i * 7, ln, 'wood1', rng, True)
    # burnt bottom: a char crust and a brown scorch above it
    if icon == 'burnt':
        for x in range(W):
            col = np.nonzero(m[:, x])[0]
            if not len(col):
                continue
            yb_ = col[-1]
            px(cv, x, yb_, 'wood0')
            px(cv, x, yb_ - 1, 'wood1' if x % 4 else 'wood0')
            px(cv, x, yb_ - 2, 'wood2' if (x * 7) % 5 else 'paper1')
            px(cv, x, yb_ - 3, 'paper1' if x % 3 else 'paper2')
            if (x * 3) % 7 == 0:
                px(cv, x, yb_ - 4, 'paper2')
    # the wooden peg on its nail: two prongs, a wire spring
    pxc = W // 2
    for y in range(0, top + 6):
        px(cv, pxc - 2, y, 'wood5' if y < top + 4 else 'wood4')
        px(cv, pxc - 1, y, 'wood4')
        px(cv, pxc, y, 'wood3')
        px(cv, pxc + 1, y, 'wood2')
    px(cv, pxc - 1, top + 5, 'wood1')                          # the gap between the prongs
    for x in range(pxc - 3, pxc + 3):
        px(cv, x, 4, 'stone3' if x < pxc else 'stone2')
    px(cv, pxc + 2, 5, 'stone1'); px(cv, pxc - 3, 3, 'stone2')
    px(cv, pxc - 1, 0, 'stone3'); px(cv, pxc, 0, 'stone1')     # the nail head peeping out above
    for x in range(pxc - 3, pxc + 3):
        sh(cv, x, top + 6, -1)                                 # the peg's shadow on the card
    return cv


_CARD_POS = (('leaf', 326, 80, 37, 51), ('teapot', 362, 80, 35, 51), ('flower', 398, 81, 36, 50), ('drops', 434, 80, 34, 50),
             ('burnt', 436, 132, 38, 52))
for _i, (_ic, _x, _y, _w, _h) in enumerate(_CARD_POS):
    def _mk(i=_i, ic=_ic, w=_w, h=_h):
        return K.finish(K.margin(recipe_card(1110 + i, ic, w, h)))
    PROPS[f'recipe_card_{"abcde"[_i]}'] = (_mk, (_x, _y), {})


# ================================================================ storage shelf
@reg('wall_shelf_long', 224, 66)
def wall_shelf():
    W, H = 412, 20
    cv = Canvas(W, H)
    rng = random.Random(1200)
    sag = lambda x: int(round(1.2 * math.sin(math.pi * ((x - 10) % 196) / 196))) if 10 < x < W - 10 else 0
    tmp = Canvas(W, H)
    K.plank(tmp, 0, 0, 230, 8, 'wood', 3, 7.7, 'h', ring=2.4)
    K.plank(tmp, 230, 0, W - 230, 8, 'wood', 3, 3.1, 'h', ring=2.4)
    for x in range(W):
        s = sag(x)
        for y in range(8):
            c = tmp.get(x, y)
            if c[3]:
                cv.a[y + s, x] = c
        px(cv, x, s, 'wood5')                                   # the lit front arris
        px(cv, x, s + 1, 'wood4' if x % 9 else 'wood5')
        px(cv, x, s + 6, 'wood2')
        px(cv, x, s + 7, 'wood1')                               # the underside, in shade
        px(cv, x, s + 8, 'wood0')
    for y in range(9):                                          # the butt joint of the two boards
        px(cv, 230, y + sag(230), 'wood0'); px(cv, 231, y + sag(231), 'wood4' if y < 6 else 'wood1')
    for x in (0, W - 1):
        for y in range(9):
            px(cv, x, y + sag(x), 'wood2' if x == 0 else 'wood1')
    # carved brackets: a scroll profile, lit face on the left
    for bx in (14, W // 2 - 4, W - 22):
        s = sag(bx)
        for k in range(11):
            wdt = max(1, 9 - int(k * 0.8 + (0.6 if k > 6 else 0)))
            for i in range(wdt + 1):
                c = 'wood3' if i == 0 else ('wood2' if i < wdt else 'wood1')
                px(cv, bx + i, 9 + s + k, c)
        for (dx, dy, c) in ((3, 2, 'wood1'), (4, 2, 'wood1'), (4, 3, 'wood1'), (3, 4, 'wood3'), (2, 3, 'wood1')):
            px(cv, bx + dx, 9 + s + dy, c)                     # the carved curl
        K.nail(cv, bx + 1, 10 + s)
        for k in range(3, 11):
            sh(cv, bx + max(1, 9 - int(k * 0.8)) + 1, 9 + s + k, -1)
    for (x, y) in ((60, 3), (118, 4), (300, 3), (377, 2)):     # nails into the wall cleat
        K.nail(cv, x, y + sag(x))
    # a split in the board, and moss sprigs along the top
    for x in range(150, 171):
        px(cv, x, 4 + sag(x), 'wood1')
        if x % 3 == 0:
            px(cv, x, 5 + sag(x), 'wood4')
    for (mx, shape) in ((40, '.##.###.'), (196, '..##.####..'), (330, '.###..##')):
        for i, ch in enumerate(shape):                        # little moss tufts on the front edge
            if ch == '#':
                y = sag(mx + i)
                px(cv, mx + i, y, 'leaf3' if i < len(shape) // 2 else 'leaf2')
                px(cv, mx + i, y + 1, 'leaf2')
                if shape[max(0, i - 1)] == '#' and shape[min(len(shape) - 1, i + 1)] == '#':
                    px(cv, mx + i, y - 1, 'leaf3')
        px(cv, mx + 1, sag(mx) + 2, 'leaf1')
    K.cobweb(cv, W - 21, 9 + sag(W - 21), 8, 'stone3', 'stone2', 'tr') if hasattr(K, 'cobweb') else None
    return K.finish(K.margin(cv))


# ================================================================ things on the shelf / chest
def _bottle(rng):
    W, H = 12, 32
    cv = Canvas(W, H)
    AMB = ['copper0', 'copper1', 'copper2', 'gold2', 'gold3']
    lathe(cv, 6, 4, 8, lambda t: 2.6, AMB, amb=0.25, refl=0.1, cuts=[0.3, 0.46, 0.6, 0.72])
    def prof(t):
        if t < 0.12:
            return 2.6 + (6 - 2.6) * math.sin(t / 0.12 * math.pi / 2)
        return 6.0 - (0.6 if t > 0.95 else 0)
    S = lathe(cv, 6, 10, 22, prof, AMB, amb=0.25, refl=0.16, spec=0.08, spec_col='gold4', cuts=[0.3, 0.46, 0.6, 0.72])
    for y in range(13, 16):                                     # the liquid line: darker below
        pass
    for (y, x) in zip(*np.nonzero(S.m)):
        if y > 14:
            sh(cv, x, y, -1)
    for x in range(1, 11):
        if S.m[14, x]:
            px(cv, x, 14, 'gold3' if x < 6 else 'gold2')
    for y in range(12, 29):
        px(cv, 2, y, 'gold4' if y < 22 else 'gold3')
    px(cv, 3, 12, 'white')
    for y in range(0, 5):                                       # cork, sealed with wax
        for x in range(4, 9):
            px(cv, x, y, 'wood5' if x < 6 else ('wood4' if x < 8 else 'wood3'))
    for x in range(3, 10):
        px(cv, x, 4, 'red2' if x < 7 else 'red1')
    px(cv, 9, 5, 'red1'); px(cv, 9, 6, 'red0')
    paper_label(cv, rng, 1, 18, 10, 8, 'OIL')
    return cv


def _crock(rng):
    W, H = 26, 30
    cv = Canvas(W, H)
    cx = 13

    def prof(t):
        if t < 0.06:
            return 7.0
        if t < 0.15:
            return 7.0 + 5.0 * math.sin((t - 0.06) / 0.09 * math.pi / 2)
        return 12.0 * (1 - ((t - 0.5) / 0.55) ** 2 * 0.28) - (1.5 if t > 0.94 else 0)
    CEL = ['jade0', 'jade1', 'jade2', 'jade3', 'jade4', 'jade5']
    S = lathe(cv, cx, 3, 27, prof, CEL, amb=0.2, refl=0.18, spec=0.06, spec_col='white', cuts=[0.24, 0.38, 0.52, 0.64, 0.76])
    # dark iron glaze poured over the shoulder, running down in drips
    for x in range(W):
        col = np.nonzero(S.m[:, x])[0]
        if not len(col):
            continue
        run = 5 + int(2.5 * math.sin(x * 1.3) + 2 * math.sin(x * 0.45 + 1)) + (5 if x % 7 == 3 else 0)
        for y in range(col[0], min(col[-1], 3 + run)):
            u = S.u[y, x]
            px(cv, x, y, 'wood3' if u < -0.45 else ('wood2' if u < 0.35 else 'wood1'))
        if run > 8:
            px(cv, x, 3 + run, 'wood1')                         # a bead at the end of a drip
    # crackle in the celadon on the lit side
    for pts in (((5, 14), (7, 16), (7, 19), (9, 21)), ((7, 16), (10, 17)), ((4, 21), (7, 24), (8, 26)), ((10, 23), (12, 25))):
        for (x, y) in stroke(Canvas(W, H), list(pts), 'white'):
            if S.m[y, x] and cv.get(x, y)[:3] in (K.rgb('jade3'), K.rgb('jade4'), K.rgb('jade2')):
                sh(cv, x, y, -1)
    # unglazed foot
    for x in range(W):
        for y in (28, 29):
            if S.m[y, x]:
                px(cv, x, y, 'copper2' if x < 12 else 'copper1')
    # wooden lid
    lathe(cv, cx, 0, 3, lambda t: 7.5, ['wood1', 'wood2', 'wood3', 'wood4', 'wood5'], amb=0.2, cuts=[0.3, 0.46, 0.6, 0.72])
    for x in range(6, 21):
        sh(cv, x, 3, -1)
    for (x, y) in ((5, 11), (6, 11), (5, 12)):
        px(cv, x, y, 'white')
    return cv


def _scrolls(rng):
    W, H = 42, 16
    cv = Canvas(W, H)
    rolls = ((9, 0, 40, 'paper3'), (5, 3, 36, 'paper2'), (10, 6, 30, 'paper3'), (1, 9, 28, 'paper4'))
    for (y, x, ln, base) in rolls:
        bi = int(base[-1])
        for yy_ in range(5):
            for xx_ in range(ln):
                tone = bi + (1 if yy_ == 1 else 0) - (1 if yy_ >= 3 else 0) - (1 if yy_ == 4 else 0)
                if (xx_ * 5 + y) % 13 == 0 and yy_ == 2:
                    tone -= 1                                    # a crease along the roll
                px(cv, x + xx_, y + yy_, T('paper', tone))
        # the rolled end: a little spiral
        ex = x + ln - 1
        for (dx, dy, c) in ((0, 0, 'paper2'), (0, 1, 'paper3'), (0, 2, 'paper1'), (0, 3, 'paper2'), (0, 4, 'paper1'),
                            (-1, 2, 'paper2'), (1, 1, 'paper2'), (1, 2, 'paper1'), (1, 3, 'paper1')):
            px(cv, ex + dx, y + dy, c)
        px(cv, ex, y + 2, 'wood1')
        for (dx, dy, c) in ((0, 1, 'paper4'), (0, 2, 'paper3'), (0, 3, 'paper2'), (-1, 0, 'paper3'), (-1, 4, 'paper1')):
            px(cv, x + dx, y + dy, c)
        px(cv, x, y + 2, 'paper1')
    for y in range(0, H):                                        # the red cord, and its knot and tassel
        px(cv, 20, y, 'red3'); px(cv, 21, y, 'red2')
    px(cv, 22, 6, 'red3'); px(cv, 23, 7, 'red2'); px(cv, 22, 7, 'red1')
    for k in range(4):
        px(cv, 23 + (k % 2), 8 + k, 'red2' if k < 3 else 'red1')
    px(cv, 20, 12, 'red4'); px(cv, 20, 2, 'red4')
    return cv


def _potted_basil(rng):
    W, H = 50, 45
    cv = Canvas(W, H)
    cx = W / 2
    # the terracotta pot: a rolled rim and a tapering body
    TER = ['red0', 'red1', 'red2', 'red3', 'red4']
    S = lathe(cv, cx, 31, 14, lambda t: 9.5 - t * 2.6, TER, amb=0.2, refl=0.16, cuts=[0.24, 0.42, 0.58, 0.72])
    R_ = lathe(cv, cx, 28, 4, lambda t: 11.0, TER, amb=0.2, refl=0.16, cuts=[0.24, 0.42, 0.58, 0.72])
    for x in range(int(cx - 11), int(cx + 11)):
        sh(cv, x, 32, -1)
    for (x, y) in ((cx + 2, 33), (cx + 3, 35), (cx + 2, 37), (cx + 3, 38), (cx + 4, 40)):
        px(cv, x, y, 'red0')                                     # a mended crack
    for y in (35, 38):
        px(cv, cx + 1, y, 'stone2'); px(cv, cx + 4, y, 'stone2')  # wire stitches across it
        for x in range(int(cx + 1), int(cx + 5)):
            px(cv, x, y, 'stone2' if x < cx + 3 else 'stone1')
    for x in range(int(cx - 10), int(cx + 10), 3):              # moss and white salt bloom on the rim
        px(cv, x, 29, 'leaf2' if x % 2 else 'paper3')
    # soil
    for x in range(int(cx - 9), int(cx + 10)):
        px(cv, x, 28, 'wood1' if x % 3 else 'wood2')
    # basil: a tidy dome of rounded, glossy leaves; outer leaves point outward, lit top left
    dcx, dcy, drx, dry = cx, 27.5, 21.0, 25.0
    lv = []
    for k in range(70):
        a = rng.uniform(math.pi * 1.04, math.pi * 1.96)
        r = rng.uniform(0.15, 1.0) ** 0.5
        x = dcx + math.cos(a) * r * (drx - 3)
        y = dcy + math.sin(a) * r * (dry - 3)
        lv.append((r, x, y, a + rng.uniform(-0.5, 0.5), rng.uniform(2.6, 3.6)))
    lv.sort(key=lambda t: (t[0], t[2]))
    for (r, x, y, ang, ln) in lv:
        ca, sa = math.cos(ang), math.sin(ang)
        nx_, ny_ = (x - dcx) / drx, (y - dcy) / dry               # where on the dome: light from the upper left
        lit = -0.55 * nx_ - 0.75 * ny_
        base = 2 + (1 if lit > 0.35 else 0) + (1 if lit > 0.7 else 0) - (1 if r < 0.45 else 0)
        for j in range(-int(ln) - 1, int(ln) + 2):
            for i in range(-3, 4):
                u = j / ln
                if abs(u) > 1:
                    continue
                half = ln * 0.62 * math.sqrt(max(0, 1 - u * u)) * (1.0 if u < 0.3 else 0.85)
                if abs(i) > half:
                    continue
                X, Y = x + j * ca - i * sa, y + j * sa + i * ca
                tone = base + (1 if i < 0 and u < 0.2 else 0) - (1 if i > half * 0.5 else 0)
                if i == 0 and -0.5 < u < 0.8:
                    tone = base - 1                                # the midrib
                px(cv, X, Y, T('leaf', tone))
        if lit > 0.55 and r > 0.5:
            px(cv, x - ca, y - sa - 1, 'leaf5')                   # a glossy glint
    for (x, y) in ((cx - 4, 26), (cx + 6, 27), (cx - 12, 27)):
        px(cv, x, y, 'leaf0')                                     # the shade under the canopy
    return cv


def _mortar(rng):
    W, H = 26, 26
    cv = Canvas(W, H)
    cx = 13
    GR = ['stone0', 'stone1', 'stone2', 'stone3', 'stone4']
    S = lathe(cv, cx, 9, 17, lambda t: 12.5 * (1 - t * t * 0.32), GR, amb=0.22, refl=0.16, cuts=[0.28, 0.44, 0.6, 0.74],
              wob=0.4, seed=4)
    # granite: speckles in clusters, chisel marks round the belly
    for (y, x) in zip(*np.nonzero(S.m)):
        h_ = K.WG._hash(float(x // 2), float(y), 6.0)
        if h_ > 0.95:
            sh(cv, x, y, -1)
        elif h_ < 0.03 and S.u[y, x] < 0.3:
            sh(cv, x, y, 1)
    for y in (14, 18, 22):
        row = S.rows.get(y)
        if row:
            for x in range(int(row[0]) + 2, int(row[1]) - 2, 3):
                sh(cv, x, y, -1)
    # the rim seen from just below the eye: a lit lip, matcha inside
    for x in range(1, W - 1):
        px(cv, x, 9, 'stone4' if x < 15 else 'stone3')
    for x in range(4, W - 4):
        px(cv, x, 8, 'leaf2' if x % 4 else 'leaf3')
    px(cv, 9, 7, 'leaf3'); px(cv, 10, 7, 'leaf2'); px(cv, 13, 7, 'leaf2')
    # pestle of sansho wood
    tube(cv, [(W - 4, 0.5), (cx + 1, 9)], 1.6, ['wood1', 'wood2', 'wood3', 'wood4', 'paper3'], amb=0.2,
         cuts=[0.25, 0.42, 0.58, 0.72])
    return cv


SHELF_ITEMS = {
    'jar_green_tea': (492, 63, lambda r: glass_jar(r, 22, 32, ('leaf2', 'leaf3', 'leaf1', 'leaf2', 'leaf4'), word='SEN')),
    'jar_dried_blossom': (516, 67, lambda r: glass_jar(r, 20, 28, ('pink2', 'pink3', 'paper3', 'pink1', 'pink4', 'red3'),
                                                       lid='gold', word='ROS', content='blossom')),
    'jar_goji': (286, 43, lambda r: glass_jar(r, 16, 22, ('red3', 'red4', 'red2', 'red1'), lid='metal', label=False,
                                              content='berry')),
    'tin_red': (306, 39, lambda r: tin(r, 20, 26, 'red', 'gold', word='CHA')),
    'tin_jade': (330, 43, lambda r: tin(r, 18, 22, 'jade', None, dent=True, word='MAT')),
    'sack_leaves_small': (352, 33, lambda r: sack_shape(r, 30, 32, spill=('leaf2', 'leaf3', 'leaf4'))),
    'sack_roasted': (384, 37, lambda r: sack_shape(r, 26, 28, tie='indigo2', mark=False)),
    'bottle_amber': (412, 33, _bottle),
    'crock_celadon': (428, 35, _crock),
    'scroll_bundle': (460, 49, _scrolls),
    'jar_hojicha': (538, 61, lambda r: glass_jar(r, 22, 34, ('wood2', 'wood3', 'wood1', 'wood4', 'wood2'), lid='wood',
                                                 word='HOJ')),
    'potted_basil': (562, 50, _potted_basil),
    'mortar_spare': (566, 39, _mortar),
}
for _i, (_n, (_x, _y, _fn)) in enumerate(SHELF_ITEMS.items()):
    def _mk(i=_i, fn=_fn):
        return K.finish(K.margin(fn(random.Random(1210 + i))))
    PROPS[_n] = (_mk, (_x, _y), {})


# ================================================================ apothecary chest
@reg('apothecary_chest', 490, 96)
def apothecary_chest():
    W, H = 97, 100
    cv = Canvas(W, H)
    rng = random.Random(1300)
    # the carcass: vertical boards, a heavy top with a jade-lacquered rail
    K.plank(cv, 0, 10, W, H - 16, 'wood', 2, 3.3, 'v', ring=2.4)
    for x in range(W):
        px(cv, x, 10, 'wood0')
    K.plank(cv, 0, 0, W, 10, 'wood', 3, 8.1, 'h', ring=2.6)
    for x in range(W):
        px(cv, x, 0, 'wood5'); px(cv, x, 1, 'wood4')
        px(cv, x, 8, 'wood2'); px(cv, x, 9, 'wood1')
    for x in range(3, W - 3):                                  # the jade rail, its lacquer worn through
        px(cv, x, 3, 'jade4' if x % 17 else 'jade3'); px(cv, x, 4, 'jade3'); px(cv, x, 5, 'jade2'); px(cv, x, 6, 'jade1')
    for (x0, ln) in ((14, 5), (52, 3), (77, 6)):
        for x in range(x0, x0 + ln):
            px(cv, x, 4, 'wood3'); px(cv, x, 5, 'wood2')
    cols, rows = 5, 5
    dw, dh = 17, 15
    ox, oy = 4, 13
    missing, pulled = (3, 4), (1, 2)
    # the openings: deep shadow between the drawers
    cv.rect(ox - 1, oy - 1, cols * (dw + 1) + 1, rows * (dh + 1) + 1, 'wood0')
    for c in range(cols + 1):                                  # dividers: thin lit edges
        x = ox - 1 + c * (dw + 1)
        for y in range(oy - 1, oy + rows * (dh + 1)):
            px(cv, x, y, 'wood1')
    labels = ['SEN', 'MAT', 'HOJ', 'GEN', 'BAN', 'ROS', 'KIK', 'YUZ', 'SAK', 'MUG', 'SHO', 'KUR', 'GOJ', 'NAT', 'KOM',
              'MIN', 'LAV', 'HIB', 'TAN', 'UME', 'IRI', 'KUZ', 'CHA', 'SOB', 'KEL']
    for r in range(rows):
        for c in range(cols):
            x, y = ox + c * (dw + 1), oy + r * (dh + 1)
            if (c, r) == missing:
                # an empty slot: the inside walls in perspective, a few leaves left behind
                cv.rect(x, y, dw, dh, 'ink')
                for k in range(dh):
                    px(cv, x, y + k, 'wood1'); px(cv, x + 1, y + k, 'wood0')
                for k in range(dw):
                    px(cv, x + k, y, 'wood1')
                for k in range(2, dw - 2):
                    px(cv, x + k, y + dh - 2, 'wood0')
                for (dx, dy, cc) in ((4, -2, 'leaf2'), (5, -3, 'leaf3'), (4, -4, 'leaf2'), (6, -5, 'leaf3'), (9, -2, 'leaf1'),
                                     (10, -2, 'leaf2')):
                    px(cv, x + dx, y + dh + dy, cc)
                continue
            base = 3 + (1 if (c * 7 + r * 3) % 5 == 0 else 0) - (1 if (c + r * 2) % 7 == 3 else 0)
            K.plank(cv, x, y, dw, dh, 'wood', base, 11.0 + c * 3.7 + r * 1.9, 'h', ring=2.0, knots=False)
            K.bevel(cv, x, y, dw, dh, 'wood', base, lit=2, dark=-2)
            # a small paper label under a brass holder, a rune name
            lx, ly = x + 4, y + 2
            for i in range(dw - 8):
                for j in range(5):
                    tone = 4 if (i < 3 and j < 2) else 3
                    if j == 4 or i == dw - 9:
                        tone = 2
                    if (i + j * 3 + c * 5 + r) % 13 == 0:
                        tone -= 1                                # a stain on the old label
                    px(cv, lx + i, ly + j, T('paper', tone))
            for i in range(-1, dw - 7):
                px(cv, lx + i, ly - 1, 'gold3' if i < dw // 2 - 2 else 'gold2')
            px(cv, lx - 1, ly, 'gold2'); px(cv, lx + dw - 8, ly, 'gold1')
            g = pixel.RUNES['ABCDEFGHKLMNOPQSTUVXYZ'[(r * 5 + c * 3) % 22]]
            for gy_, row_ in enumerate(g):
                for gx_, v_ in enumerate(row_):
                    if v_ == '#' and gy_ < 4:
                        px(cv, lx + 3 + gx_, ly + gy_, 'wood1' if gy_ < 3 else 'wood2')
            if (c + r) % 4 == 1:
                px(cv, lx + dw - 9, ly + 4, None if False else 'paper4'); px(cv, lx + dw - 9, ly + 3, 'paper1')  # peeling corner
            # brass drop ring on a rosette
            rx_, ry_ = x + dw // 2, y + 9
            for (dx, dy, cc) in ((-1, 0, 'gold2'), (0, 0, 'gold3'), (1, 0, 'gold1'), (0, -1, 'gold2')):
                px(cv, rx_ + dx, ry_ + dy, cc)
            for (dx, dy, cc) in ((-2, 1, 'gold4'), (-2, 2, 'gold3'), (-2, 3, 'gold2'), (-1, 4, 'gold2'), (0, 4, 'gold1'),
                                 (1, 4, 'gold1'), (2, 3, 'gold0'), (2, 2, 'gold1'), (2, 1, 'gold1'), (-1, 1, 'gold3'),
                                 (1, 1, 'gold2')):
                px(cv, rx_ + dx, ry_ + dy, cc)
            px(cv, rx_ + 3, ry_ + 3, T('wood', base - 2)); px(cv, rx_ + 1, ry_ + 5, T('wood', base - 2))
            px(cv, rx_ + 2, ry_ + 5, T('wood', base - 1))
            # scuffs where fingers pull
            px(cv, x + dw // 2 - 3, y + dh - 2, T('wood', base + 1))
    # the drawer pulled out: its sides, a heap of leaves inside, its front
    c, r = pulled
    x, y = ox + c * (dw + 1) - 2, oy + r * (dh + 1) + 4
    cv.rect(ox + c * (dw + 1), oy + r * (dh + 1), dw, 4, 'ink')
    for i in range(dw + 4):
        px(cv, x + i, y - 3, 'wood2'); px(cv, x + i, y - 2, 'wood1')
    for k in range(18):
        lx_ = x + 2 + (k * 7) % (dw)
        px(cv, lx_, y - 3 + (k % 3 == 0), ['leaf2', 'leaf3', 'leaf1', 'leaf4'][k % 4])
    px(cv, x, y - 3, 'wood3'); px(cv, x + dw + 3, y - 3, 'wood1')
    K.plank(cv, x, y, dw + 4, dh, 'wood', 4, 21.0, 'h', ring=2.0, knots=False)
    K.bevel(cv, x, y, dw + 4, dh, 'wood', 4, lit=1, dark=-2)
    for i in range(dw + 4):
        px(cv, x + i, y + dh, 'wood0')
    for i in range(dw + 2):
        sh(cv, x + 1 + i, y + dh + 1, -1)                        # its shadow on the drawer below
        sh(cv, x + 2 + i, y + dh + 2, -1)
    lx, ly = x + 4, y + 2
    for i in range(dw - 4):
        for j in range(5):
            px(cv, lx + i, ly + j, 'paper4' if j < 4 else 'paper2')
    K.micro_runes(cv, random.Random(99), lx + 1, ly + 1, dw - 6, 'wood1', rows=2, gap=2)
    for (dx, dy, cc) in ((-1, -1, 'gold3'), (0, -1, 'gold2'), (-1, 0, 'gold2'), (0, 0, 'gold1'), (-2, 1, 'gold3'),
                         (-2, 2, 'gold2'), (-1, 3, 'gold2'), (0, 3, 'gold1'), (1, 2, 'gold1'), (1, 1, 'gold0')):
        px(cv, x + dw // 2 + 2 + dx, y + 10 + dy, cc)
    for k in range(6):                                         # leaves spilled on the drawer below
        px(cv, x + 3 + k * 3, y + dh + 2 + (k % 2), 'leaf2' if k % 2 else 'leaf3')
    # plinth and feet
    for x in range(W):
        px(cv, x, H - 7, 'wood3'); px(cv, x, H - 6, 'wood1')
    for fx in (3, W - 11):
        for yy_ in range(H - 6, H):
            for xx_ in range(fx, fx + 8):
                px(cv, xx_, yy_, 'wood2' if xx_ < fx + 2 else ('wood1' if xx_ < fx + 7 else 'wood0'))
        for xx_ in range(fx, fx + 8):
            px(cv, xx_, H - 6, 'wood3')
    # side edges of the carcass
    for y in range(10, H - 6):
        px(cv, 0, y, 'wood3'); px(cv, 1, y, 'wood2'); px(cv, W - 1, y, 'wood0'); px(cv, W - 2, y, 'wood1')
    # a cobweb in the top right, dents and a water stain
    K.cobweb(cv, W - 3, 12, 11, 'stone3', 'stone2', 'tr')
    for (x, y) in ((22, 1), (60, 0), (85, 2)):
        K.chip(cv, rng, x, y, r=1.0, elong=1.5)
    return K.finish(K.margin(cv))
