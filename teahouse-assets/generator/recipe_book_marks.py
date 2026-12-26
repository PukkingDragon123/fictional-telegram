"""The book's markers, flat and old: five slips of hand-dyed paper sewn to the fore-edge, each torn its
own way, faded, stained and creased, ruled and lettered in brown-black ink; and the place ribbon, a flat
worn strip of madder cotton. No bevels, no sheen, no cast light: colour, ink and wear only."""
import math
import random
import zlib
import numpy as np
from PIL import Image, ImageDraw

W, H, IN = 24, 46, 6                                    # IN: the part sewn down on the page
INK, INK2 = (52, 36, 36), (96, 72, 60)
FIBRE = (232, 218, 184)                                 # bare paper where the dye has gone
# faded plant dyes: worn, body, soaked-in
DYE = {
    'jade': [(178, 184, 136), (146, 158, 110), (112, 126, 88)],        # weld over woad
    'rubric': [(206, 142, 112), (178, 104, 82), (138, 72, 62)],        # madder
    'purp': [(178, 152, 154), (148, 120, 130), (112, 86, 100)],        # elderberry
    'gold': [(218, 184, 116), (194, 152, 82), (152, 110, 60)],         # onion skin
    'indigo': [(150, 164, 164), (114, 134, 142), (80, 98, 112)],       # woad
}
# each one's own outline, from the page out to its torn end and back
SHAPE = {
    'jade': [(0, 2), (12, 1), (20.4, 2.4), (22.4, 8), (23, 18), (22.4, 28), (17.4, 34.6), (21.6, 39), (22.8, 44), (10, 44.6), (0, 43.6)],       # a ragged swallowtail
    'rubric': [(0, 1.6), (15, 2.4), (20.6, 5), (22.8, 11), (23, 27), (22, 31), (18.6, 32.4), (19.4, 36.4), (15.4, 38.4), (14.6, 44), (0, 44.4)],   # rounded, a corner gone
    'purp': [(0, 2.4), (14, 1.4), (20.4, 6.6), (21.4, 14), (23.6, 22.6), (21, 31), (20, 38), (13.6, 43.8), (0, 44)],                           # a blunt point
    'gold': [(0, 1.4), (9.6, 2), (12, 5.6), (16.4, 6.4), (18, 10.6), (22.4, 12), (22, 26), (23.4, 34), (22, 43), (12, 44.4), (0, 43.8)],        # the top corner torn away
    'indigo': [(0, 2), (21, 1.4), (23, 6), (20.8, 11), (23, 18), (21.6, 27), (23.2, 32), (19, 38), (21, 44.4), (11, 43.4), (0, 44.4)],          # torn all down the end
}
CREASE = {'jade': [(6, 9), (13, 7.4), (22, 9)], 'rubric': [(15, 2), (18, 8), (23, 12)], 'purp': [(7, 9), (14, 11), (21, 9)],
          'gold': [(12, 44), (16, 37), (23, 33)], 'indigo': [(6, 38), (14, 36), (20, 38)]}
STAIN = {'jade': (22, 6, 8), 'rubric': (8, 40, 9), 'purp': (20, 42, 10), 'gold': (7, 9, 8), 'indigo': (23, 24, 8)}


def _noise(w, h, cell, rs):
    g = (rs.rand(h // cell + 3, w // cell + 3) * 255).astype(np.uint8)
    return np.asarray(Image.fromarray(g).resize(((w // cell + 3) * cell, (h // cell + 3) * cell), Image.BICUBIC))[:h, :w] / 255.0


def _shift(m, dy, dx):
    o = np.zeros_like(m)
    o[max(0, dy):m.shape[0] + min(0, dy), max(0, dx):m.shape[1] + min(0, dx)] = m[max(0, -dy):m.shape[0] + min(0, -dy), max(0, -dx):m.shape[1] + min(0, -dx)]
    return o


def slip(name, back=False):
    """One marker. back: the same slip seen from behind (mirrored): the dye has barely come through."""
    seed = zlib.crc32(name.encode()) % 9973
    rng, rs = random.Random(seed), np.random.RandomState(seed)
    S = 6
    # a torn edge wanders: every length of it is broken into short pulls
    P, pts = SHAPE[name], []
    for i, (x0, y0) in enumerate(P):
        x1, y1 = P[(i + 1) % len(P)]
        L = math.hypot(x1 - x0, y1 - y0)
        n = 1 if x0 == x1 == 0 else max(1, int(L / 2.2))
        for k in range(n):
            j = 0.0 if x0 == 0 else 0.55
            pts.append((x0 + (x1 - x0) * k / n + rng.uniform(-j, j), y0 + (y1 - y0) * k / n + rng.uniform(-j, j)))
    im = Image.new('L', (W * S, H * S))
    ImageDraw.Draw(im).polygon([(x * S, y * S) for x, y in pts], fill=255)
    m = np.asarray(im.resize((W, H), Image.BOX)) > 127
    a = np.zeros((H, W, 4), np.uint8)
    a[m, 3] = 255
    Y, X = np.mgrid[0:H, 0:W]
    dye = DYE[name]
    if back:
        dye = [tuple(int(c * 0.45 + f * 0.55 * 0.93) for c, f in zip(col, FIBRE)) for col in dye]
    # one even dye, faded by the light toward the end that stands out of the book; the laid lines of the
    # paper show faintly through it; at the very end, where fingers go, it has rubbed off in specks
    v = _noise(W, H, 7, rs) * 0.7 + _noise(W, H, 3, rs) * 0.3
    mix = lambda p, q, k: tuple(int(round(i * (1 - k) + j * k)) for i, j in zip(p, q))
    faded, laid = mix(dye[1], dye[0], 0.55), mix(dye[1], dye[2], 0.22)
    a[m, :3] = dye[1]
    a[m & (X + 5 * (v - 0.5) > 15.5), :3] = faded
    a[m & (Y % 5 == 2) & (X + 5 * (v - 0.5) <= 15.5) & (rs.rand(H, W) > 0.25), :3] = laid
    a[m & (X < IN) & (Y % 5 != 2), :3] = mix(dye[1], dye[2], 0.35)
    worn = m & (X > 18.5) & (rs.rand(H, W) > 0.80)
    a[worn, :3] = FIBRE
    # an old damp stain: its edge dried in a line
    sx, sy, sr = STAIN[name]
    d = np.hypot(X - sx, Y - sy) + 2.4 * (v - 0.5)
    ring = m & (np.abs(d - sr) < 0.55)
    a[ring, :3] = mix(dye[1], dye[2], 0.8)
    ins = m & (d < sr - 0.5)
    a[ins, :3] = (a[ins, :3] * 0.95).astype(np.uint8)
    # foxing
    for _ in range(4):
        x, y = rng.randint(7, 20), rng.randint(4, 41)
        if m[y, x]:
            a[y, x, :3] = (134, 90, 58)
    # the torn edge: a hair of bare fibre, with the dirt of years along the outside of it
    e1 = m & ~(_shift(m, 0, 1) & _shift(m, 0, -1) & _shift(m, 1, 0) & _shift(m, -1, 0))
    c1 = m & ~e1
    e2 = c1 & ~(_shift(c1, 0, 1) & _shift(c1, 0, -1) & _shift(c1, 1, 0) & _shift(c1, -1, 0))
    r = rs.rand(H, W)
    a[e2 & (X > 7) & (r > 0.62), :3] = FIBRE
    a[e1 & (X > 0), :3] = INK2
    a[e1 & (X > 0) & (r > 0.55), :3] = INK
    # a fold it has been bent along so often the dye has cracked off
    cr = Image.new('L', (W, H)); ImageDraw.Draw(cr).line(CREASE[name], fill=255)
    cr = np.asarray(cr) > 0
    a[cr & c1 & (r > 0.3), :3] = FIBRE
    a[_shift(cr, 1, 0) & c1 & ~cr & (r > 0.45), :3] = dye[2]
    # small tears run in from the end
    for y in (rng.randint(5, 11), rng.randint(33, 40)):
        xs = np.nonzero(m[y])[0]
        if len(xs):
            x = xs.max()
            for k in range(rng.randint(2, 4)):
                a[y + (k > 1), x - k] = (0, 0, 0, 0)
            a[y + 1 + (k > 1), x - k, :3] = INK
    if not back:
        # one pen line ruled round it by hand, missing where it has rubbed away
        for y0 in (5, 40):
            for x in range(8, 20):
                yy = y0 + (1 if x > 13 + seed % 3 else 0)
                if c1[yy, x] and rng.random() > 0.1:
                    a[yy, x, :3] = INK2
    # sewn to the leaf with two crossed stitches of brown linen thread
    for y in (11, 33):
        for x, yy in ((2, y), (3, y + 1), (4, y + 2), (4, y), (2, y + 2)):
            a[yy, x, :3] = INK
        a[y - 1, 1, :3] = a[y + 3, 5, :3] = INK2
    return a[:, ::-1].copy() if back else a


def ribbon():
    """The place ribbon, laid out flat (one row of the strip per px of its length)."""
    w, h = 9, 27
    rng, rs = random.Random(71), np.random.RandomState(71)
    a = np.zeros((h, w, 4), np.uint8)
    c = DYE['rubric']
    v = _noise(w, h, 4, rs)
    for y in range(h):
        x0, x1 = 1 + (rng.random() < 0.14), 7 - (rng.random() < 0.16)
        for x in range(x0, x1 + 1):
            t = 0 if x == 4 and v[y, x] > 0.5 else 1    # paler down the middle, where the light got at it
            a[y, x] = (*c[t], 255)
            if x in (x0, x1):
                a[y, x, :3] = (92, 46, 46)
        if y % 3 == 1:                                  # the ribs of the weave
            a[y, x0 + 1:x1, :3] = (a[y, x0 + 1:x1, :3] * 0.9).astype(np.uint8)
    # its end: cut in a fishtail once, long since frayed
    for x, top in ((1, 23), (2, 25), (3, 21), (4, 19), (5, 20), (6, 24), (7, 22)):
        a[top:, x] = 0
        if a[top - 1, x, 3]:
            a[top - 1, x, :3] = (92, 46, 46)
    a[25, 2] = a[26, 2] = (*c[1], 255); a[24, 6] = (*c[2], 255); a[25, 7] = (*c[1], 255)
    # a hole worn through, and a pale rub
    a[12, 3] = a[13, 3] = a[13, 4] = 0
    a[7, 4, :3] = a[8, 5, :3] = a[16, 5, :3] = FIBRE
    return a


def clasp():
    """The strap's end that closes the book: a flat bit of worn leather, a flat brass stud, inked."""
    rows = ["....####################..",
            "..##LLLLLLLLLLLLLLLLLLLL#.",
            ".#LLLLLLLLLLLLLLLLLLLLLLL#",
            ".#LsLsLsLsLsLsLL####LLLLL#",
            "#LLLLLLLLLLLLLL#BBBB#LLLL#",
            "#LLLLwLLLLLLLL#BBBBBB#LLL#",
            "#LLwwLLLLLLLLL#BB##BB#LLL#",
            "#LLLLLLLLLLLLL#BB##BB#LLL#",
            "#LLLLLLLLLLwLL#BbbBBB#LLL#",
            "#LLLLLLLLLLLLLL#bbbB#LLLL#",
            ".#LsLsLsLsLsLsLL####LLLLL#",
            ".#LLLLLLLLLLLLLLLLLLLLLLL#",
            "..##LLLLLLLLLLLLLLLLLLLL#.",
            "....####################.."]
    pal = {'#': INK, 'L': (134, 74, 52), 's': (214, 186, 136), 'w': (164, 104, 74), 'B': (206, 164, 88), 'b': (160, 120, 64)}
    a = np.zeros((len(rows), len(rows[0]), 4), np.uint8)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in pal:
                a[y, x] = (*pal[ch], 255)
    return a


if __name__ == '__main__':
    import sys
    o = Image.new('RGB', (150, 100), (52, 34, 28))
    for i, n in enumerate(DYE):
        for j in (0, 1):
            t = Image.fromarray(slip(n, j == 1)); o.paste(t, (2 + i * 27, 2 + j * 48), t)
    t = Image.fromarray(ribbon()); o.paste(t, (139, 4), t)
    o.resize((1500, 1000), 0).save(sys.argv[1] + 'marks.png')
