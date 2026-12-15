"""Paint the shared texture set for the painted buildings (no Blender needed: numpy only).

    <bvenv python> tools/blender/textures.py

Writes src/assets/models/tex/*.png and tex/cards.json (where each card sits in the card atlas,
read by the model scripts for their UVs and by src/world/painted.js for runtime cards). Every texture is painted stroke by stroke
(lib/paint.py), then quantised to a small palette so it reads as painted pixels, not noise.

Tileable textures (repeat in both axes; the models map them at a fixed texel density, see
lib/pt.py TEX):
  logs      a log's face unrolled (U along the log, V from the bottom groove to the top)
  shingles  wooden roof shingles, staggered rows, a shadow under each row, a little moss
  stone     fieldstone with dark mortar, painted top-light on each stone, moss on a few
  wood      natural plank wood, vertical boards (tinted per material: honey, cedar, dark)
  boards    light painted boards (tinted per material: red door, green shutters, cream)
  trim      smooth cream paint (tinted)
  metal     brushed light grey (tinted: iron, brass, copper)
  water     the hot tub's water (scrolled at runtime)
Card atlas (cards.png, alpha cut-outs, not tiling): log ends, signs, window rooms, flowers, flag,
smoke and steam puffs, the bar's bottle shelves.
"""
import os
import sys
import json
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'lib'))
from paint import Canvas, rgb, mix, shade  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'src', 'assets', 'models', 'tex')
os.makedirs(OUT, exist_ok=True)


# ------------------------------------------------------------------ logs
def logs():
    c = Canvas(256, 32, seed=11)
    W, H = c.w, c.h
    # base: lit top, darker underside (rows from the top of the image = the top of the log)
    for y in range(H):
        t = y / (H - 1)  # 0 top .. 1 bottom
        col = mix(0xd29a5e, 0xb57a46, min(1, t * 1.6)) if t < 0.62 else mix(0xb57a46, 0x8c5a33, (t - 0.62) / 0.38)
        c.a[y, :] = col
    c.tint_noise(6, 0.06)
    c.warm_cool(4, 0.04)
    # long grain strokes along the log
    for _ in range(260):
        y = c.r(1, H - 2)
        base = c.a[int(y), int(c.r(0, W - 1))]
        k = c.pick([0.84, 0.88, 1.1, 1.14, 0.92])
        c.stroke(c.r(0, W), y, c.r(-0.04, 0.04), c.r(14, 70), c.pick([1, 1, 1.4, 2]), base * k, alpha=c.r(0.45, 0.9), wobble=c.r(0, 0.8))
    # bark left in the grooves, a lighter worn band on the top
    for _ in range(40):
        c.stroke(c.r(0, W), c.r(H - 4, H - 1), 0, c.r(6, 26), c.r(1, 2.2), 0x5e3a22, alpha=0.8)
    for _ in range(26):
        c.stroke(c.r(0, W), c.r(2, 5), 0, c.r(10, 40), 1.2, 0xd8a468, alpha=0.6)
    # knots and checks (cracks)
    for _ in range(5):
        x, y = c.r(0, W), c.r(10, 22)
        c.dab(x, y, 3.2, 0x9a6438, squash=0.65)
        c.dab(x, y, 2.0, 0x6a4325, squash=0.6)
        c.dab(x - 0.6, y - 0.4, 0.8, 0x4a2c18)
    for _ in range(12):
        x, y = c.r(0, W), c.r(9, 24)
        c.stroke(x, y, c.r(-0.08, 0.08), c.r(5, 16), 1, 0x5a361e, alpha=0.85, taper=0.9)
    # the groove line between logs (bottom row) + a rim of light on the very top
    c.rect(0, H - 1, W, H, 0x4e2f1a)
    c.rect(0, 0, W, 1, 0x6e4426, alpha=0.6)
    c.quantize(18)
    c.save(os.path.join(OUT, 'logs.png'))


# ------------------------------------------------------------------ shingles
def shingles():
    c = Canvas(128, 128, seed=23)
    W, H = c.w, c.h
    ROW = 16
    TABS = [0xb2483a, 0xa64234, 0x9c3e31, 0xb84e3e, 0xa94536, 0xae4a38]
    c.fill(0x5b241c)
    rows = H // ROW
    # paint from the bottom row (eave side, image bottom) up: each upper row overlaps the one below
    for ri in range(rows - 1, -1, -1):
        y0 = ri * ROW  # top of this row's band
        y1 = y0 + ROW + 3  # tabs hang 3 px over the row below
        x = c.r(0, 20)
        start = x
        while x < start + W:
            w = c.ri(11, 19)
            col = c.jitter(c.pick(TABS), 0.07)
            # shadow the tab casts on the row below
            c.poly([(x + 1, y1 - 2), (x + w + 1, y1 - 2), (x + w, y1 + 2), (x + 2, y1 + 2)], 0x5b241c, alpha=0.85)
            # the tab: straight sides, slightly ragged rounded bottom
            bl, br = c.r(-1.2, 1.2), c.r(-1.2, 1.2)
            pts = [(x + 0.5, y0), (x + w - 0.5, y0), (x + w - 0.5, y1 - 3 + br), (x + w - 2.5, y1 - 0.5 + br), (x + 2.5, y1 - 0.5 + bl), (x + 0.5, y1 - 3 + bl)]
            c.poly(pts, col)
            # vertical grain strokes, a lit lower lip, a darker top under the row above
            for _ in range(c.ri(2, 4)):
                sx = x + c.r(1.5, w - 1.5)
                c.stroke(sx, y0 + c.r(0, 5), math.pi / 2 + c.r(-0.08, 0.08), c.r(5, 13), c.pick([1, 1.3]), col * c.pick([0.88, 1.1, 1.14]), alpha=0.7)
            c.stroke(x + 2.5, y1 - 2.2 + (bl + br) / 2, 0, w - 5, 1.2, shade(col, 1.24), alpha=0.85, taper=0.2)
            c.rect(x + 1, y0, x + w - 1, y0 + 2, shade(col, 0.72), alpha=0.7)
            # a chip or a crack now and then
            if c.r() < 0.18:
                c.stroke(x + c.r(3, w - 3), y0 + c.r(6, 12), math.pi / 2 + c.r(-0.3, 0.3), c.r(3, 6), 1, 0x6a2a20, alpha=0.9, taper=0.9)
            # moss tufts sitting on the lower lip of a few tabs
            if c.r() < 0.12:
                mx, my = x + c.r(3, w - 3), y1 - 2
                for _ in range(c.ri(3, 7)):
                    c.dab(mx + c.r(-3, 3), my + c.r(-2, 1), c.r(0.8, 1.8), c.pick([0x7f8f46, 0x6c7d3c, 0x8fa050, 0x5e6e34]))
            # gap between tabs
            c.stroke(x + 0.4, y0, math.pi / 2, y1 - y0 - 1, 1, 0x5b241c, alpha=0.95, taper=0)
            x += w
    c.warm_cool(3, 0.03)
    c.tint_noise(4, 0.05)
    c.quantize(20)
    c.save(os.path.join(OUT, 'shingles.png'))


# ------------------------------------------------------------------ stone
def stone():
    import numpy as np
    c = Canvas(128, 128, seed=37)
    W, H = c.w, c.h
    N = 22
    sites = np.stack([c.rng.uniform(0, W, N), c.rng.uniform(0, H, N)], 1)
    # squash vertically: stones a bit wider than tall
    tiles = np.concatenate([sites + np.array([dx * W, dy * H]) for dx in (-1, 0, 1) for dy in (-1, 0, 1)])
    owner = np.tile(np.arange(N), 9)
    X, Y = c.X + 0.5, c.Y + 0.5
    d = np.sqrt(((X[..., None] - tiles[None, None, :, 0]) * 0.8) ** 2 + (Y[..., None] - tiles[None, None, :, 1]) ** 2)
    order = np.argsort(d, axis=2)
    f1 = np.take_along_axis(d, order[..., :1], 2)[..., 0]
    f2 = np.take_along_axis(d, order[..., 1:2], 2)[..., 0]
    near = order[..., 0]
    sid = owner[near]
    sy = tiles[near][..., 1]
    edge = f2 - f1
    STONE = [0x9a968c, 0x8a867e, 0xaaa69a, 0x8f897f, 0x9f988a, 0xa29a8c]
    base = np.array([rgb(c.pick(STONE)) for _ in range(N)])
    col = base[sid]
    # painted top-light: the upper part of each stone lighter, the bottom darker, a bevel near the edges
    up = np.clip((sy - Y) / 9.0, -1, 1)
    k = 1 + up * 0.13 - np.clip(1.6 - edge, 0, 1.6) * 0.1
    col = col * k[..., None]
    c.a[:] = np.clip(col, 0, 1)
    # brushy dabs inside stones
    for _ in range(420):
        x, y = c.r(0, W), c.r(0, H)
        b = c.a[int(y) % H, int(x) % W]
        c.stroke(x, y, c.r(-0.5, 0.5), c.r(2, 6), c.pick([1, 1.5, 2]), b * c.pick([0.9, 0.93, 1.07, 1.1]), alpha=0.6)
    # mortar
    mortar = edge < 2.1
    c.a[mortar] = rgb(0x5c5853)
    deep = edge < 0.9
    c.a[deep] = rgb(0x46423e)
    # a light lip on the top edge of each stone (the edge catching the sun)
    lip = (edge >= 2.1) & (edge < 3.0) & (Y < sy)
    c.a[lip] = np.clip(c.a[lip] * 1.12, 0, 1)
    # moss on a few stone tops
    for i in range(N):
        if c.r() < 0.35:
            sx, syy = sites[i]
            for _ in range(c.ri(4, 9)):
                c.dab(sx + c.r(-5, 5), syy - c.r(3, 6), c.r(0.8, 1.8), c.pick([0x7f8f46, 0x6c7d3c, 0x8a9a4a]))
    c.tint_noise(3, 0.04)
    c.quantize(18)
    c.save(os.path.join(OUT, 'stone.png'))


# ------------------------------------------------------------------ vertical boards
def boards(name, base_cols, seam, chip, seed, light=False):
    c = Canvas(128, 128, seed=seed)
    W, H = c.w, c.h
    widths = []
    while sum(widths) < W:
        widths.append(c.ri(10, 15))
    widths[-1] -= sum(widths) - W
    if widths[-1] < 6:
        widths[-2] += widths.pop()
    x = 0
    for w in widths:
        col = c.jitter(c.pick(base_cols), 0.05)
        c.rect(x, 0, x + w, H, col)
        # grain strokes along the board
        for _ in range(int(w * 2.2)):
            sx = x + c.r(0.8, w - 0.8)
            c.stroke(sx, c.r(0, H), math.pi / 2 + c.r(-0.03, 0.03), c.r(10, 50), c.pick([1, 1, 1.5]), col * c.pick([0.9, 0.94, 1.06, 1.1]), alpha=c.r(0.35, 0.75), wobble=c.r(0, 0.5))
        # a butt joint across some boards
        if c.r() < 0.45:
            jy = c.r(10, H - 10)
            c.rect(x + 1, int(jy), x + w, int(jy) + 1, seam)
            c.rect(x + 1, int(jy) + 1, x + w, int(jy) + 2, shade(col, 1.12), alpha=0.8)
            if not light:
                c.dab(x + 2.5, jy - 2, 0.8, 0x3a2818); c.dab(x + w - 2.5, jy - 2, 0.8, 0x3a2818)
        # knots on natural wood
        if not light and c.r() < 0.35:
            kx, ky = x + c.r(3, w - 3), c.r(0, H)
            c.dab(kx, ky, 2.4, shade(col, 0.82), squash=1.6, angle=math.pi / 2)
            c.dab(kx, ky, 1.2, shade(col, 0.55))
        # seam: dark line on the left, a lit bevel next to it
        c.rect(x, 0, x + 1, H, seam)
        c.rect(x + 1, 0, x + 2, H, shade(col, 1.1), alpha=0.6)
        c.rect(x + w - 1, 0, x + w, H, shade(col, 0.86), alpha=0.6)
        x += w
    # chipped paint / wear
    for _ in range(14 if light else 6):
        cx, cy = c.r(0, W), c.r(0, H)
        for _ in range(c.ri(2, 5)):
            c.dab(cx + c.r(-2, 2), cy + c.r(-3, 3), c.r(0.7, 1.6), chip, alpha=0.85)
    c.tint_noise(4, 0.04)
    c.quantize(18)
    c.save(os.path.join(OUT, name + '.png'))


def trim():
    c = Canvas(64, 64, seed=51)
    c.fill(0xf2eadb)
    for _ in range(160):
        c.stroke(c.r(0, 64), c.r(0, 64), math.pi / 2 + c.r(-0.06, 0.06), c.r(6, 24), c.pick([1, 1.5, 2]), c.pick([0xe8dfcc, 0xfaf4e8, 0xe2d8c2, 0xf6efe0]), alpha=0.6)
    for _ in range(4):
        c.dab(c.r(0, 64), c.r(0, 64), c.r(0.8, 1.4), 0xb89c76, alpha=0.8)
    c.quantize(10)
    c.save(os.path.join(OUT, 'trim.png'))


def metal():
    c = Canvas(32, 32, seed=61)
    c.fill(0xd4d4d4)
    for _ in range(60):
        c.stroke(c.r(0, 32), c.r(0, 32), c.r(-0.1, 0.1), c.r(4, 14), 1, c.pick([0xc4c4c4, 0xe4e4e4, 0xcacaca, 0xdedede]), alpha=0.7)
    for _ in range(5):
        c.dab(c.r(0, 32), c.r(0, 32), c.r(0.6, 1.2), 0xa8a29a, alpha=0.7)
    c.quantize(8)
    c.save(os.path.join(OUT, 'metal.png'))


def water():
    c = Canvas(128, 128, seed=71)
    c.fill(0x3aa8d8)
    c.tint_noise(3, 0.08)
    for _ in range(90):
        y = c.r(0, 128)
        c.stroke(c.r(0, 128), y, c.r(-0.25, 0.25), c.r(8, 26), c.pick([1, 1.5]), c.pick([0x2a98c8, 0x2a8cbc]), alpha=0.8, wobble=c.r(0.5, 1.5))
    for _ in range(70):
        c.stroke(c.r(0, 128), c.r(0, 128), c.r(-0.25, 0.25), c.r(5, 16), 1, c.pick([0x8ae0f8, 0x6ad0f0]), alpha=0.85, wobble=c.r(0.3, 1.2))
    for _ in range(18):
        x, y = c.r(0, 128), c.r(0, 128)
        c.dab(x, y, 1.0, 0xffffff)
        c.dab(x + 1.5, y + 0.5, 0.6, 0xd8f4ff)
    c.quantize(8)
    c.save(os.path.join(OUT, 'water.png'))


# ------------------------------------------------------------------ the card atlas
FONT = {  # chunky 5-row pixel letters (the game's sign font, 3 wide + 1 gap)
    'A': ['.#.', '#.#', '###', '#.#', '#.#'], 'B': ['##.', '#.#', '##.', '#.#', '##.'], 'D': ['##.', '#.#', '#.#', '#.#', '##.'],
    'E': ['###', '#..', '##.', '#..', '###'], 'I': ['###', '.#.', '.#.', '.#.', '###'], 'N': ['#..#', '##.#', '#.##', '#..#', '#..#'],
    'R': ['##.', '#.#', '##.', '#.#', '#.#'], 'S': ['.##', '#..', '.#.', '..#', '##.'], 'Y': ['#.#', '#.#', '.#.', '.#.', '.#.'],
    'Z': ['###', '..#', '.#.', '#..', '###'], ' ': ['...', '...', '...', '...', '...'],
}


class Atlas:
    """cards packed in rows; layout saved as {name: [x, y, w, h]} in pixels (y from the top)"""

    def __init__(self, w, h):
        self.c = Canvas(w, h, seed=99, wrap=False, alpha=True)
        self.layout = {}
        self.x = 0
        self.y = 0
        self.rowh = 0

    def add(self, name, card):
        if self.x + card.w > self.c.w:
            self.x = 0
            self.y += self.rowh + 2
            self.rowh = 0
        assert self.y + card.h <= self.c.h, 'atlas full at ' + name
        self.c.paste(card, self.x, self.y)
        self.layout[name] = [self.x, self.y, card.w, card.h]
        self.x += card.w + 2
        self.rowh = max(self.rowh, card.h)


def card(w, h, seed):
    return Canvas(w, h, seed=seed, wrap=False, alpha=True)


def logend(seed, big=False):
    c = card(32, 32, seed)
    cx, cy, R = 16, 16, 15.5
    c.dab(cx, cy, R, 0x6e4426)  # bark rim
    c.dab(cx, cy, R - 2.2, 0xd9aa70)
    for i, r in enumerate((11.5, 8.5, 5.5, 3)):
        for k in range(int(r * 6)):
            a = k / (r * 6) * math.pi * 2
            rr = r + c.r(-0.4, 0.4)
            c.dab(cx + math.cos(a) * rr, cy + math.sin(a) * rr, 0.7, 0xc28d56 if i % 2 == 0 else 0xb27c48)
    c.dab(cx - 3, cy - 3, 4, 0xeac08a, alpha=0.6)  # sun on the cut face
    c.dab(cx + 0.5, cy + 0.5, 1.4, 0x8a5a32)  # pith
    a = c.r(0, math.pi * 2)
    c.line(cx, cy, cx + math.cos(a) * 12, cy + math.sin(a) * 12, 0x6a4325, 1)  # a check
    c.quantize(8)
    return c


def sign_reynard(glow=False):
    """REYNARD board on the roof: dark plank board, brass studs, cream letters (glow: letters only)"""
    text = 'REYNARD'
    S = 3  # px per font pixel
    w = 4 + sum((len(FONT[ch][0]) + 1) * S for ch in text) + 4 - S + 3
    h = 5 * S + 10
    c = card(w, h, 7)
    if not glow:
        c.fill(0x4a3020)
        for y in range(0, h, 5):
            c.rect(0, y, w, y + 1, 0x3a2416, alpha=0.8)
        for _ in range(70):
            c.stroke(c.r(0, w), c.r(1, h - 1), c.r(-0.03, 0.03), c.r(6, 30), 1, c.pick([0x553724, 0x5e3e28, 0x42291b]), alpha=0.7)
        c.rect(0, 0, w, 2, 0x2e1e14); c.rect(0, h - 2, w, h, 0x2e1e14); c.rect(0, 0, 2, h, 0x2e1e14); c.rect(w - 2, 0, w, h, 0x2e1e14)
        for (x, y) in ((3, 3), (w - 4, 3), (3, h - 4), (w - 4, h - 4)):
            c.dab(x, y, 1.3, 0xe8bc48)
    x = 5
    for ch in text:
        g = FONT[ch]
        for r in range(5):
            for col in range(len(g[0])):
                if g[r][col] == '#':
                    y0 = 5 + r * S
                    if not glow:
                        c.rect(x + col * S + 1, y0 + 1, x + col * S + S + 1, y0 + S + 1, 0x2a1a10)  # drop shadow
                    c.rect(x + col * S, y0, x + col * S + S, y0 + S, 0xfff0c4 if glow else 0xf6e6b4)
        x += (len(g[0]) + 1) * S
    c.quantize(10)
    return c


def room(kind, seed):
    """a painted room seen through a window (48 x 86 px = 0.5 x 0.9 units)"""
    w, h = 48, 86
    c = card(w, h, seed)
    if kind == 'living':
        c.fill(0xe6c88a)
        for y in range(0, 52, 6):
            for x in range(2 + (y // 6) % 2 * 4, w, 8):
                c.dab(x, y + 3, 1.0, 0xc8584a)
        c.rect(0, 52, w, 55, 0x6e4a2c)  # dado rail
        c.rect(0, 55, w, h, 0x9a6a40)
        for x in range(0, w, 6):
            c.rect(x, 55, x + 1, h, 0x84582f)
        # shelf + books, painting, lamp, armchair
        c.rect(2, 26, 24, 28, 0x6e4628)
        for i, (bc, bh) in enumerate([(0xb03a32, 9), (0x3a5a9a, 7), (0x4a7a3a, 9), (0xd0a030, 6), (0x8a4a8a, 8)]):
            c.rect(3 + i * 4, 26 - bh, 6 + i * 4, 26, bc)
            c.rect(3 + i * 4, 26 - bh, 4 + i * 4, 26, shade(bc, 1.25))
        c.rect(28, 8, 44, 22, 0xd0a840); c.rect(30, 10, 42, 20, 0x4a86b0); c.rect(30, 15, 42, 17, 0xf09a68); c.dab(35, 15, 1.5, 0xffd070)
        c.rect(30, 46, 33, 62, 0x5e3a20)  # lamp stand
        c.poly([(24, 34), (40, 34), (36, 46), (28, 46)], 0xffe0a0)  # shade
        c.poly([(26, 35), (38, 35), (35, 44), (29, 44)], 0xfff4d0)
        c.poly([(2, 60), (22, 60), (22, 80), (2, 80)], 0xb8423a)  # armchair
        c.rect(2, 52, 22, 62, 0xa83a34); c.rect(2, 70, 22, 74, 0x8a2a26)
        c.rect(24, 64, 40, 66, 0x7a4c2a)
    elif kind == 'kitchen':
        c.fill(0xeae6da)
        for y in range(0, 56, 6):
            for x in range(0, w, 6):
                c.rect(x, y, x + 1, y + 6, 0xbcd4dc); c.rect(x, y, x + 6, y + 1, 0xbcd4dc)
        c.rect(0, 50, w, 54, 0x8a5a32)  # counter top
        c.rect(0, 54, w, h, 0x5f8f74)
        for x in range(0, w, 8):
            c.rect(x, 54, x + 1, h, 0x46705a)
        c.rect(6, 44, 14, 50, 0xc4793e); c.rect(8, 42, 12, 44, 0x9a5a2c); c.rect(14, 45, 16, 47, 0xc4793e)  # kettle
        c.rect(22, 48, 34, 50, 0xe8e4dc); c.rect(24, 45, 32, 48, 0x6a90a8)  # fish on a plate
        c.rect(2, 24, 46, 26, 0x6e4628)
        for i, jc in enumerate([0xd09030, 0x6ab060, 0xb03040, 0xe8d8b0, 0x5a7ab8, 0x8a5a9a]):
            c.rect(3 + i * 7, 17, 8 + i * 7, 24, jc); c.rect(3 + i * 7, 16, 8 + i * 7, 17, 0xe8e4d8)
        c.rect(23, 0, 25, 8, 0x2b2a2d)
        c.poly([(16, 8), (32, 8), (36, 14), (12, 14)], 0x3d7a55)
        c.rect(18, 14, 30, 16, 0xfff4d0)
    elif kind == 'hall':
        c.fill(0xe2c78a)
        c.rect(0, 40, w, h, 0x936638)
        c.rect(6, 12, 42, 14, 0x6e4628)
        c.rect(20, 18, 30, 26, 0x24222a); c.rect(20, 24, 30, 26, 0xb8423a); c.rect(16, 26, 34, 28, 0x24222a)
        c.dab(36, 6, 3, 0xffe8b8)
    elif kind == 'lab':
        c.fill(0x52907e)
        for x in range(0, w, 6):
            c.rect(x, 0, x + 1, h, 0x3a6a5e)
        c.rect(0, 26, w, 28, 0x6e4628)
        for i, fc in enumerate([0x7cff9a, 0xb07cff, 0x7ce8ff, 0xffd060]):
            c.dab(8 + i * 10, 21, 3.5, fc); c.rect(7 + i * 10, 13, 10 + i * 10, 18, shade(fc, 0.8))
        c.rect(2, 44, 46, 70, 0x40d0a0); c.rect(2, 44, 46, 46, 0xa0ffd0); c.rect(0, 70, w, 74, 0x2b2a2d)
        c.dab(18, 56, 2.5, 0xff9a40); c.dab(30, 50, 1.2, 0xffffff)
    # warm light falloff from the lamp (painted, stepped)
    c.tint_noise(3, 0.05)
    c.quantize(16)
    return c


def curtains(cols, seed):
    """tied-back curtains framing a window (cut-out, 48 x 86)"""
    c = card(48, 86, seed)
    for side in (0, 1):
        for y in range(0, 86):
            t = y / 85
            wdt = 13 - 9 * math.exp(-((t - 0.5) ** 2) / 0.02)
            x0 = 0 if side == 0 else 48 - wdt
            col = cols[0] if (y // 3) % 2 else cols[1]
            c.rect(x0, y, x0 + wdt, y + 1, col)
        for k in range(3):
            xx = 3 + k * 3 if side == 0 else 44 - k * 3
            c.stroke(xx, 0, math.pi / 2, 86, 1, shade(cols[0], 0.8), alpha=0.6, taper=0)
    c.rect(0, 0, 48, 3, 0x5e3a20)
    c.dab(6, 43, 2, 0xe8bc48); c.dab(42, 43, 2, 0xe8bc48)
    c.quantize(8)
    return c


def flowers(seed):
    """flower box planting, bold enough to read at the game's pixel size: big leaf clumps, fat
    blooms (cut-out, 48 x 22; mapped ~64 texels per unit)"""
    c = card(48, 22, seed)
    for _ in range(26):  # leaf clumps, dark under light
        x, y = c.r(3, 45), c.r(9, 19)
        c.dab(x, y + 0.8, c.r(2.4, 3.4), 0x2f6a2a, squash=0.7)
    for _ in range(26):
        x, y = c.r(3, 45), c.r(8, 18)
        c.dab(x, y, c.r(1.8, 2.8), c.pick([0x4f8b3c, 0x5c9a44, 0x6aa84a]), squash=0.7, angle=c.r(0, 3.14))
    for _ in range(5):  # trailing ivy over the lip
        x = c.r(4, 44)
        for k in range(c.ri(2, 4)):
            c.dab(x + c.r(-1, 1), 18 + k * 1.5, 1.4, c.pick([0x3f7a31, 0x4f8b3c]))
    xs = [5 + i * 6.4 + c.r(-1, 1) for i in range(7)]
    cols = [0xe0453a, 0xf6f1e6, 0xf06d9c, 0xf3c335, 0xe0453a, 0xf6f1e6, 0xf06d9c]
    c.rng.shuffle(cols)
    for x, col in zip(xs, cols):
        y = c.r(4.5, 9)
        for a in range(5):  # five fat petals, darker underneath
            px, py = x + math.cos(a * 1.257 - 0.3) * 1.9, y + math.sin(a * 1.257 - 0.3) * 1.9
            c.dab(px, py + 0.5, 1.6, shade(col, 0.72))
            c.dab(px, py, 1.5, col)
        c.dab(x - 0.6, y - 0.7, 0.9, shade(col, 1.15) if col != 0xf6f1e6 else 0xffffff)
        c.dab(x, y, 1.1, 0xf3c335 if col != 0xf3c335 else 0xc8701c)
    c.outline_alpha(0x23401e, 0.7)
    c.quantize(14)
    return c


def daisy_logo():
    """Daisy Beer's daisy, painted on the bar's counter front (cut-out 26 x 26)"""
    c = card(26, 26, 7)
    m = 13
    for a in range(12):
        ang = a * math.pi / 6
        for t in (3.5, 6, 8.2):
            c.dab(m + math.cos(ang) * t + 0.4, m + math.sin(ang) * t + 0.6, 2.3 - t * 0.12, 0xb8b0a0)
        for t in (3.5, 6, 8.2):
            c.dab(m + math.cos(ang) * t, m + math.sin(ang) * t, 2.1 - t * 0.12, 0xfaf6ea)
    c.dab(m + 0.6, m + 0.8, 4.2, 0xc8901c)
    c.dab(m, m, 3.8, 0xf3c335)
    c.dab(m - 1.2, m - 1.3, 1.6, 0xfbe08a)
    c.outline_alpha(0x2a3050, 0.9)
    c.quantize(8)
    return c


def flag():
    c = card(48, 24, 5)
    c.fill(0xf6f4f0)
    c.rect(0, 0, 12, 24, 0xd52b1e); c.rect(36, 0, 48, 24, 0xd52b1e)
    leaf = ['....#....', '..#.#.#..', '.#######.', '..#####..', '#########', '.#######.', '...###...', '....#....', '....#....']
    for r, row in enumerate(leaf):
        for k, ch in enumerate(row):
            if ch == '#':
                c.rect(15 + k * 2, 3 + r * 2, 17 + k * 2, 5 + r * 2, 0xd52b1e)
    for _ in range(30):
        c.stroke(c.r(0, 48), c.r(0, 24), c.r(-0.2, 0.2), c.r(3, 10), 1, (0, 0, 0), alpha=0.06)
    for x in range(0, 48, 12):  # folds
        c.rect(x + 8, 0, x + 10, 24, (0.85, 0.85, 0.85), alpha=0.25)
    c.quantize(8)
    return c


def puff(r, seed, cols=(0xf4f2ee, 0xdcd8d2, 0xbcb8b4)):
    """a soft puff (smoke / steam), stepped shading, light from the top-left"""
    s = int(r * 2 + 4)
    c = card(s, s, seed)
    m = s / 2
    blobs = [(m + c.r(-r * 0.35, r * 0.35), m + c.r(-r * 0.3, r * 0.3), r * c.r(0.5, 0.72)) for _ in range(5)]
    for (x, y, rr) in blobs:
        c.dab(x + 1, y + 1.2, rr, cols[2])
    for (x, y, rr) in blobs:
        c.dab(x, y, rr * 0.92, cols[1])
    for (x, y, rr) in blobs:
        c.dab(x - rr * 0.25, y - rr * 0.28, rr * 0.6, cols[0])
    c.quantize(4)
    return c


def bottles(seed):
    """a shelf of bottles and glasses for the bar's back wall (cut-out, 96 x 22)"""
    c = card(96, 22, seed)
    GL = [0x3a7a3a, 0x8a5a1a, 0xc8d8d0, 0x6a2a4a, 0x2a6a8a, 0xa8681a, 0x3a7a3a]
    x = 2
    while x < 92:
        k = c.r()
        if k < 0.65:
            col = c.pick(GL)
            hgt = c.ri(12, 18)
            c.rect(x, 22 - hgt + 5, x + 4, 22, col)
            c.rect(x + 1, 22 - hgt, x + 3, 22 - hgt + 5, col)
            c.rect(x + 1, 22 - hgt - 1, x + 3, 22 - hgt, c.pick([0xe8c040, 0x2a2a2a, 0xd8d0c0]))
            c.rect(x, 22 - hgt + 8, x + 4, 22 - hgt + 11, c.pick([0xf6d030, 0xf0e6cc, 0xf6f2ea]))
            c.rect(x, 22 - hgt + 5, x + 1, 22, shade(col, 1.5), alpha=0.7)
            x += 5 + c.ri(0, 2)
        else:
            c.rect(x, 14, x + 4, 22, 0xc8e4ea); c.rect(x, 14, x + 4, 15, 0xf0fbff); c.rect(x + 1, 16, x + 2, 21, 0xffffff)
            x += 5
    c.outline_alpha(0x22201e, 0.45)
    c.quantize(18)
    return c


def heart_window():
    """the back shutters' heart cut-out, lit (glow card 24 x 20)"""
    c = card(24, 20, 3)
    pts = [(12, 17), (3, 9), (3, 5), (6, 2), (9, 2), (12, 5), (15, 2), (18, 2), (21, 5), (21, 9)]
    c.poly(pts, 0xffc870)
    c.dab(9, 6, 2, 0xffe0a0)
    c.quantize(4)
    return c


def round_window():
    """an attic oculus: warm light behind four little panes (glow card 24 x 24)"""
    c = card(24, 24, 4)
    c.dab(12, 12, 11.5, 0xffcf80)
    c.dab(9, 9, 5, 0xffe2a8)
    c.rect(11, 0, 13, 24, 0x6e4426); c.rect(0, 11, 24, 13, 0x6e4426)
    c.quantize(5)
    return c


def lantern_glow():
    c = card(12, 16, 8)
    c.rect(2, 3, 10, 14, 0xffc060); c.rect(3, 4, 9, 11, 0xffd890); c.rect(4, 5, 7, 9, 0xfff0c0)
    c.quantize(4)
    return c


def build_atlas():
    A = Atlas(512, 512)
    A.add('logend_a', logend(1))
    A.add('logend_b', logend(2))
    A.add('round_window', round_window())
    A.add('heart_window', heart_window())
    A.add('lantern', lantern_glow())
    A.add('puff_s', puff(6, 3))
    A.add('puff_m', puff(9, 4))
    A.add('puff_l', puff(12, 5))
    A.add('steam_m', puff(9, 6, (0xffffff, 0xeef6fc, 0xd4e4ee)))
    A.add('flag', flag())
    A.add('flowers_a', flowers(31))
    A.add('flowers_b', flowers(32))
    A.add('sign_reynard', sign_reynard())
    A.add('sign_reynard_glow', sign_reynard(glow=True))
    A.add('bottles_a', bottles(41))
    A.add('bottles_b', bottles(42))
    A.add('room_living', room('living', 51))
    A.add('room_kitchen', room('kitchen', 52))
    A.add('room_hall', room('hall', 53))
    A.add('room_lab', room('lab', 54))
    A.add('curtain_red', curtains((0xc8423a, 0xf2e4d2), 61))
    A.add('curtain_green', curtains((0x4a8a5a, 0xeef0e2), 62))
    A.add('daisy_logo', daisy_logo())
    A.c.save(os.path.join(OUT, 'cards.png'))
    with open(os.path.join(OUT, 'cards.json'), 'w') as f:
        json.dump({'size': [A.c.w, A.c.h], 'cards': A.layout}, f, separators=(',', ':'))


if __name__ == '__main__':
    logs()
    shingles()
    stone()
    boards('wood', [0xc0905a, 0xb48452, 0xb88a58, 0xc69a62], 0x5a3a20, 0x8a5a32, 81)
    boards('boards', [0xece4d4, 0xe4dccc, 0xf2ebdc, 0xe8e0d0], 0x8a8070, 0x9a7a5a, 82, light=True)
    trim()
    metal()
    water()
    build_atlas()
    for fn in sorted(os.listdir(OUT)):
        print(fn, os.path.getsize(os.path.join(OUT, fn)))
