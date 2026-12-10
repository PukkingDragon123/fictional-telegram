"""Remade cloth props of room 4: the chair with its draped scarf, the striped curtain half drawn over the moon
window, the traveler's patched cloak on its hook, and the indigo noren over the doorway.

The motion is the pack's own cloth simulation (cloth.py, same pins, wind and seeds), drawn with the remade
cloth renderer (remake_props_room2_cloth.render): fold normals lit from the upper left, crisp creases,
the weave riding the folds, stitched hems and frayed raw edges."""
import math
import random
import numpy as np

import remake_props_room24_kit as K
from remake_props_room24_kit import rprop, put, new, fill, paste
from remake_props_room2_cloth import render, cached
import cloth as C
from layout import WIN_ROUND

FC = 12
INDIGO = ['indigo0', 'indigo1', 'indigo2', 'indigo3', 'indigo4']
LINEN = ['paper1', 'paper2', 'paper3', 'paper4', 'white']
PAPER = ['paper0', 'paper1', 'paper2', 'paper3', 'paper4']
RED = ['red0', 'red1', 'red2', 'red3', 'red4']
TEAL = ['teal0', 'teal1', 'teal2', 'teal3']
GOLD = ['gold0', 'gold1', 'gold2', 'gold3', 'gold4']


# ---------------------------------------------------------------- chair + scarf
def _chair_base():
    """The chair seen from behind (it faces the desk): the far parts first - the seat's top beyond the
    backrest, the front legs (their feet higher: further away), the far stretcher - then the near back
    posts down to the floor, the top and mid rails, three slats with the seat showing between them, the
    seat's back rail and the near stretcher. Old oak, the top rail worn pale where hands grab it."""
    rng = random.Random(4200)
    W, H = 60, 106
    a = new(W, H)
    o = 1                                                            # old coordinates + the 1 px margin
    for y in range(44, 56):                                          # the seat top, beyond the backrest
        inset = (56 - y) * 0.3
        for x in range(int(5 + inset), int(W - 5 - inset)):
            put(a, x, y + o, 'wood4' if y < 47 else ('wood3' if (x + y * 3) % 11 else 'wood2'))
    for x in range(7, W - 7):
        put(a, x, 44 + o, 'wood5')
    for lx in (10, W - 16):                                          # front legs, further away
        K.board(a, lx, 54 + o, 7, H - 66, 'v', base=2, seed=lx * 0.7, bevel=1)
    K.board(a, 15, H - 25 + o, W - 30, 3, 'h', base=1, seed=3.0, bevel=0)
    for lx in (5, W - 13):                                           # the near back posts
        K.board(a, lx, o, 8, H - 2, 'v', base=3 if lx < 10 else 2, seed=lx * 1.3 + 0.2, bevel=1, chips=2, rng=rng)
        for y in range(H - 6, H - 1):
            put(a, lx + 1, y, 'wood4')                               # scuffed feet
        put(a, lx + 3, 2, 'wood5'); put(a, lx + 4, 2, 'wood4')       # rounded post tops
    for (sy, base) in ((6, 3), (20, 2)):                             # top rail and mid rail (their backs)
        K.board(a, 5, sy + o, W - 10, 6, 'h', base=base, seed=sy * 0.37, bevel=1)
    for x in range(18, 40):                                          # worn pale on the top rail
        put(a, x, 7 + o, 'wood5')
    for sx in (21, 29, 37):                                          # slats
        K.board(a, sx, 26 + o, 4, 28, 'v', base=2, seed=sx * 0.11, bevel=1)
    K.board(a, 5, 54 + o, W - 10, 6, 'h', base=2, seed=5.4, bevel=1)    # seat back rail
    K.board(a, 11, H - 14 + o - 2, W - 22, 3, 'h', base=1, seed=6.1, bevel=0)   # near stretcher
    for (x, y) in ((8, 30), (52, 70), (9, 88)):                       # nicks
        put(a, x, y, 'wood1')
    return a


@rprop('chair_with_scarf', anchor='none')
def chair_with_scarf():
    def build():
        base = _chair_base()
        W, H = base.shape[1], base.shape[0]
        s = C.Cloth(6, 30, 2.6, origin=(30, 6, 1))
        for i in range(6):
            s.pin(i, 0, (22 + i * 2.8, 6, 2))
            s.pin(i, 1, (22 + i * 2.8, 9, 3.5))
        s.wall_z = 1.5
        wnd = C.breeze(amp=(2.5, 0.5, 2), period=1.0, waves=0.08, seed=42)
        snaps = C.simulate(s, wnd, frames=FC, substeps=10, warm_periods=3)

        def tex(u, v, back):
            if v > 0.95:
                return None if int(u * 12) % 2 else ['gold1', 'gold2', 'gold3', 'gold4']   # fringe
            if int(v * 14) % 4 == 0:
                return ['gold0', 'gold1', 'gold2', 'gold3']
            return RED
        frames = []
        for f, P in enumerate(snaps):
            a = base.copy()
            sc, cov = render(s, P, tex, W - 2, H - 2, fold=1.6, mid=0.6, spread=0.75, weave=0, weave_u=8, slubs=False,
                             seed=4)
            paste(a, sc, 1, 1)
            frames.append(K.finish(a))
        return frames
    return cached('chair', build)


# ---------------------------------------------------------------- moon-window curtain
@rprop('curtain_moon_window', anchor='none')
def curtain_moon_window():
    def build():
        c = C.Cloth(15, 34, 4.0, origin=(0, 0, 0))
        c.pin_row(0, gather=0.55, pleat=2.0)
        c.wall_z = -3
        w = C.breeze(base=(-8, -1, 14), amp=(8, 2, 14), period=1.0, waves=0.06, seed=21)
        snaps = C.simulate(c, w, frames=FC, substeps=10, warm_periods=3)

        def tex(u, v, back):
            if v > 0.975:
                return None if int(u * 40) % 3 == 0 else RED[1:]
            if 0.9 < v < 0.94:
                return RED
            if int(u * 20) % 5 == 0:
                return ['red1', 'red2', 'red3', 'red3']          # the faded woven stripe
            return LINEN if not back else PAPER
        x_min = min(P[:, 0].min() for P in snaps) - 4
        out = []
        for P in snaps:
            a, cov = render(c, P, tex, 96, 150, ox=-x_min, oy=4, fold=1.7, mid=0.6, spread=0.75, weave=6.0, fray=0.3,
                            seed=21, hem=(0.945, 0.955, 'red4'), pleats=(4, 0.55))
            out.append(K.finish(a))
        return out
    return cached('moon', build)


# ---------------------------------------------------------------- cloak
@rprop('cloak_on_hook', anchor='none')
def cloak_on_hook():
    def build():
        c = C.Cloth(15, 28, 3.2, origin=(0, 0, 0))
        c.wall_z = -1
        cx = 7 * 3.2
        G = c.P.reshape(c.ny, c.nx, 3)
        for i in range(c.nx):
            G[:, i, 2] += 1.5 * (1 if i % 2 else -1)
        c.P = G.reshape(-1, 3); c.prev = c.P.copy()
        for i in range(c.nx):
            c.pin(i, 0, (cx + (i - 7) * 1.1, abs(i - 7) * 0.35, 1.0 + 1.2 * (i % 2)))
        w = C.breeze(base=(0, 0, 3), amp=(3, 1, 4), period=1.0, waves=0.05, seed=31)
        snaps = C.simulate(c, w, frames=FC, substeps=10, warm_periods=3)

        def tex(u, v, back):
            if v > 0.97 and int(u * 30) % 3 == 0:
                return None
            if 0.48 < u < 0.66 and 0.5 < v < 0.64:
                return GOLD[:4]                                  # the patch
            if (abs(u - 0.48) < 0.012 or abs(u - 0.66) < 0.012) and 0.5 < v < 0.64 or \
               (abs(v - 0.5) < 0.006 or abs(v - 0.64) < 0.006) and 0.48 < u < 0.66:
                return PAPER[:4]                                 # its stitches
            if 0.18 < u < 0.3 and 0.74 < v < 0.8:
                return ['teal0', 'teal1', 'teal1', 'teal2']      # a darned spot
            if v < 0.12:
                return ['teal0', 'teal1', 'teal2', 'teal3']      # the collar fold, darker
            return TEAL if not back else ['teal0', 'teal1', 'teal2']
        x_min = min(P[:, 0].min() for P in snaps) - 4
        frames = []
        for P in snaps:
            a, cov = render(c, P, tex, 64, 100, ox=-x_min, oy=5, fold=1.6, mid=0.62, spread=0.7, weave=4.0, fray=0.35,
                            seed=31)
            a = K.finish(a)
            hx = int(cx - x_min)
            for (dx, dy, col) in ((0, 1, 'stone3'), (0, 2, 'stone2'), (1, 3, 'stone1'), (0, 4, 'stone2'),
                                  (-1, 1, 'stone1'), (1, 1, 'stone0')):
                put(a, hx + dx, dy, col)
            frames.append(a)
        return frames
    return cached('cloak', build)


# ---------------------------------------------------------------- noren
@rprop('noren_doorway', anchor='none', shadow='none')
def noren_doorway():
    def build():
        panels = []
        for p in range(3):
            c = C.Cloth(11, 24, 3.6, origin=(p * 41.0, 0, 0))
            c.pin_row(0, gather=0.92, pleat=0.8)
            w = C.breeze(base=(2, 0, 10), amp=(10, 2, 16), period=1.0, waves=0.05, seed=10 + p)
            panels.append((c, C.simulate(c, w, frames=FC, substeps=10, warm_periods=3)))
        rng = random.Random(4)
        tears = [rng.random() for _ in range(40)]
        holes = [(rng.uniform(0.1, 0.9), rng.uniform(0.2, 0.8)) for _ in range(3)]
        frames = []
        for f in range(FC):
            a = new(132, 100)
            # the rod: a round pole, lit on top
            for x in range(132):
                put(a, x, 1, 'wood5'); put(a, x, 2, 'wood4'); put(a, x, 3, 'wood3'); put(a, x, 4, 'wood1')
            for p, (c, snaps) in enumerate(panels):
                def tex(u, v, back, p=p):
                    U = (p + u) / 3
                    if v > 0.9 - 0.12 * tears[int(u * 39)] * (1 + p % 2):
                        return None
                    for (hu, hv) in holes:
                        if p == 1 and abs(u - hu) < 0.05 and abs(v - hv) < 0.025:
                            return None
                    dx, dy = (U - 0.5) * 3.0, (v - 0.42) * 2.6
                    r = math.hypot(dx, dy)
                    if 0.34 < r < 0.42:
                        return LINEN[1:]
                    if r < 0.3 and abs(dy + dx * 0.45) < 0.07:
                        return LINEN[1:]
                    if r < 0.28 and abs(dy + dx * 0.45) < 0.2 and abs(dx) < 0.24:
                        return LINEN[1:] if not back else PAPER[1:]
                    if v < 0.05:
                        return INDIGO[1:]
                    if 0.86 < v < 0.875:
                        return INDIGO[:3]                       # a darker band above the torn hem
                    return INDIGO
                spr, cov = render(c, snaps[f], tex, 52, 100, ox=4 - p * 41, oy=4, fold=1.6, mid=0.7, spread=0.7,
                                  weave=5.0, fray=0.5, seed=10 + p)
                spr = K.finish(spr)
                paste(a, spr, p * 43 - 2, 0)
            frames.append(a)
        return frames
    return cached('noren', build)
