"""Remade cloth props of room 2 (the jade drapes and their pole is in remake_props_room2.py) and the cloth
renderer the room-4 cloth uses too.

The motion is the pack's own cloth simulation (cloth.py, same pins, wind and seeds, so every drape moves
and hangs as before). What is new is how it is drawn: the mesh is rasterised with a z-buffer, lit from
the upper left with exaggerated fold normals, snapped to the ramp in clean tone clusters, and given the
cloth itself - the weft of the linen as broken thread lines that follow the folds, slubs, a stitched hem,
frayed threads at the raw edge, the darker back of the cloth where it turns."""
import math
import numpy as np

import remake_props_room24_kit as K
from remake_props_room24_kit import rprop, put, new
import cloth as C
from layout import WIN_MAIN

FC = 12
LIGHT = np.array([-0.45, -0.6, 0.66])
LIGHT /= np.linalg.norm(LIGHT)
_CACHE = {}


def cached(key, fn):
    if key not in _CACHE:
        _CACHE[key] = fn()
    return _CACHE[key]


def raster(cloth, P, w, h, ox=0, oy=0, tilt=0.0, fold=1.6):
    """Rasterise the cloth mesh: per pixel u, v, the (exaggerated) normal, depth and a back-facing flag."""
    nx, ny = cloth.nx, cloth.ny
    cloth.P = P
    N = cloth.normals()
    G = P.reshape(ny, nx, 3)
    sx = G[:, :, 0] + ox
    sy = G[:, :, 1] + G[:, :, 2] * tilt + oy
    Nn = N.copy()
    Nn[:, :, :2] *= fold
    Nn /= np.linalg.norm(Nn, axis=2, keepdims=True) + 1e-9
    zb = np.full((h, w), -1e9)
    U = np.zeros((h, w))
    V = np.zeros((h, w))
    NB = np.zeros((h, w, 3))
    Y, X = np.mgrid[0:h, 0:w].astype(float)
    X += 0.5
    Y += 0.5
    uu = np.linspace(0, 1, nx)
    vv = np.linspace(0, 1, ny)

    def tri(ia, ib, ic):
        (ja, ka), (jb, kb), (jc, kc) = ia, ib, ic
        xa, ya, za = sx[ja, ka], sy[ja, ka], G[ja, ka, 2]
        xb, yb, zb_ = sx[jb, kb], sy[jb, kb], G[jb, kb, 2]
        xc, yc, zc = sx[jc, kc], sy[jc, kc], G[jc, kc, 2]
        x0, x1 = max(0, int(math.floor(min(xa, xb, xc)))), min(w, int(math.ceil(max(xa, xb, xc))) + 1)
        y0, y1 = max(0, int(math.floor(min(ya, yb, yc)))), min(h, int(math.ceil(max(ya, yb, yc))) + 1)
        if x1 <= x0 or y1 <= y0:
            return
        den = (yb - yc) * (xa - xc) + (xc - xb) * (ya - yc)
        if abs(den) < 1e-9:
            return
        px_, py_ = X[y0:y1, x0:x1], Y[y0:y1, x0:x1]
        l1 = ((yb - yc) * (px_ - xc) + (xc - xb) * (py_ - yc)) / den
        l2 = ((yc - ya) * (px_ - xc) + (xa - xc) * (py_ - yc)) / den
        l3 = 1 - l1 - l2
        ins = (l1 >= -0.02) & (l2 >= -0.02) & (l3 >= -0.02)
        z = l1 * za + l2 * zb_ + l3 * zc
        sub = zb[y0:y1, x0:x1]
        upd = ins & (z > sub)
        if not upd.any():
            return
        sub[upd] = z[upd]
        U[y0:y1, x0:x1][upd] = (l1 * uu[ka] + l2 * uu[kb] + l3 * uu[kc])[upd]
        V[y0:y1, x0:x1][upd] = (l1 * vv[ja] + l2 * vv[jb] + l3 * vv[jc])[upd]
        for c in range(3):
            NB[y0:y1, x0:x1, c][upd] = (l1 * Nn[ja, ka, c] + l2 * Nn[jb, kb, c] + l3 * Nn[jc, kc, c])[upd]

    for j in range(ny - 1):
        for i in range(nx - 1):
            tri((j, i), (j, i + 1), (j + 1, i + 1))
            tri((j, i), (j + 1, i + 1), (j + 1, i))
    cov = zb > -1e8
    n = NB / (np.linalg.norm(NB, axis=2, keepdims=True) + 1e-9)
    view = np.array([0.0, -tilt, 1.0])
    view /= np.linalg.norm(view)
    back = (n @ view) < 0
    n[back] *= -1
    return cov, U, V, n, back, zb


def render(cloth, P, tex, w, h, ox=0, oy=0, tilt=0.0, fold=1.6, mid=0.62, spread=0.75, weave=5.0, weave_u=0.0,
           slubs=True, fray=0.0, seed=0, hem=None, creases=True, pleats=None):
    """Draw the cloth: tex(u, v, back) -> ramp (dark -> light) or None (a hole). weave: px between the broken
    weft lines that follow the cloth (0 = none). fray: chance a column of the raw bottom edge is frayed.
    hem: (v0, v1, colour) a line of running stitches between those v."""
    cov, U, V, n, back, zb = raster(cloth, P, w, h, ox, oy, tilt, fold)
    if pleats:                                  # woven-in pleats: vertical folds that ride the cloth's u
        pn, pa = pleats
        ph = 2 * np.pi * (pn * U + 0.18 * np.sin(5.3 * U + seed))      # folds of uneven width
        n = n.copy()
        n[..., 0] += pa * np.sin(ph) * (0.45 + 0.55 * V) * (0.7 + 0.3 * np.sin(7.1 * U + 1 + seed))
        n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-9
        crest = np.cos(ph)
    lit = n @ LIGHT - 0.25 * back
    a = new(w, h)
    idx = np.full((h, w), -1)
    ramps = {}
    rid = np.full((h, w), -1)
    ys, xs = np.nonzero(cov)
    keys = []
    for y, x in zip(ys, xs):
        r = tex(U[y, x], V[y, x], bool(back[y, x]))
        if r is None:
            continue
        key = tuple(r)
        if key not in ramps:
            ramps[key] = len(ramps)
            keys.append(key)
        rid[y, x] = ramps[key]
        k = len(r)
        idx[y, x] = int(max(0, min(k - 1, ((lit[y, x] - mid) / spread + 0.5) * k)))
    m = rid >= 0
    # the weave: broken weft threads one tone darker, following the cloth's v (so they ride the folds)
    if weave:
        vpx = V * (h if weave_u == 0 else h)
        line = (np.floor(vpx / weave) != np.floor(np.roll(vpx, 1, axis=0) / weave))
        ug = np.floor(U * 60 + 0.5 * np.floor(vpx / weave))
        keep = ((ug * 7 + np.floor(vpx / weave) * 3) % 5) < 2
        wl = line & m & keep & (idx >= 3)
        idx[wl] -= 1
    if weave_u:
        upx = U * weave_u
        line = (np.floor(upx) != np.floor(np.roll(upx, 1, axis=1)))
        wl = line & m & (idx >= 1) & (((np.floor(V * h)) % 3) != 0)
        idx[wl] -= 1
    if slubs:                                   # slubs: a thicker thread catching the light here and there
        h1 = np.sin(np.floor(U * 40) * 12.9898 + np.floor(V * h / 3) * 78.233 + seed) * 43758.5453
        sl = (h1 - np.floor(h1)) > 0.975
        sl &= m & (idx >= 1)
        for k in range(len(keys)):
            sel = sl & (rid == k)
            idx[sel] = np.minimum(idx[sel] + 1, len(keys[k]) - 1)
    # the folds drawn crisp: a dark crease line in each valley, a lit line along each ridge's lit side
    if creases:
        zz = np.where(cov, zb, np.nan)
        L_, R_ = np.roll(zz, 1, axis=1), np.roll(zz, -1, axis=1)
        L2, R2 = np.roll(zz, 2, axis=1), np.roll(zz, -2, axis=1)
        valley = m & (zz < L_ - 0.02) & (zz <= R_) & (zz < L2 - 0.15) & (zz < R2 - 0.15)
        ridge = m & (zz > L_ + 0.02) & (zz >= R_) & (zz > L2 + 0.15) & (zz > R2 + 0.15)
        valley &= (V > 0.04)
        idx[valley] = np.maximum(idx[valley] - 1, 0)
        rl = np.roll(ridge, -1, axis=1) & m
        idx[rl] = idx[rl] + 1
        for k in range(len(keys)):
            sel = rid == k
            idx[sel] = np.minimum(idx[sel], len(keys[k]) - 1)
    # tone clusters, not noise
    idx = np.where(m, idx, -1)
    clean = K._clean_idx(np.maximum(idx, 0), m)
    idx = np.where(m, clean, -1)
    for k, key in enumerate(keys):
        pal = K.ramp_rgb(key)
        sel = rid == k
        a[sel, :3] = pal[np.clip(idx[sel], 0, len(key) - 1)]
        a[sel, 3] = 255
    if hem:
        v0, v1, c = hem
        hm = m & (V > v0) & (V < v1) & ~back
        hx = np.floor(U * 80) % 3 == 0
        sel = hm & hx
        a[sel, :3] = K.rgb(c)
    if pleats:                                  # the hem rides the pleats: a scalloped bottom edge
        for x in np.nonzero(m.any(axis=0))[0]:
            yb = np.nonzero(a[:, x, 3])[0]
            if not len(yb):
                continue
            yb = yb.max()
            if V[yb, x] > 0.9 and crest[yb, x] < -0.55:
                a[yb, x] = 0
    if fray:
        rng = np.random.RandomState(seed)
        cols = np.nonzero(m.any(axis=0))[0]
        for x in cols:
            yb = np.nonzero(m[:, x])[0].max()
            if V[yb, x] < 0.9:
                continue
            r = rng.rand()
            if r < fray:
                a[yb, x] = 0                                  # a thread pulled out
                if r < fray * 0.4 and yb + 2 < h:
                    a[yb + 1, x, :3] = a[yb - 1, x, :3]
                    a[yb + 1, x, 3] = 255                     # a loose thread hanging
    return a, cov


# ---------------------------------------------------------------- the jade drapes
JADE = ['jade0', 'jade1', 'jade2', 'jade3', 'jade4']
GOLD = ['gold0', 'gold1', 'gold2', 'gold3', 'gold4']


def _drape(side, seed):
    c = C.Cloth(12, 39, 3.8, origin=(0, 0, 0))
    c.pin_row(0, gather=0.55, pleat=2.2)
    c.wall_z = -3
    w = C.breeze(base=(side * -2.0, 0, 7), amp=(4, 1, 9), period=1.0, waves=0.07, seed=seed)
    snaps = C.simulate(c, w, frames=FC, substeps=10, warm_periods=3)

    def tex(u, v, back):
        if v > 0.968:
            return GOLD[1:]                                   # the gold hem band
        if 0.9 < v < 0.93:
            return ['jade0', 'jade1', 'jade1', 'jade2']       # a darker woven border line
        if back:
            return JADE[:4]
        if int(u * 12) % 4 == 0:
            return ['jade0', 'jade1', 'jade2', 'jade3']       # woven stripe, a shade down
        return JADE
    x_min = min(P[:, 0].min() for P in snaps) - 4
    frames = []
    for f, P in enumerate(snaps):
        a, cov = render(c, P, tex, 72, 160, ox=-x_min, oy=4, fold=1.8, mid=0.58, spread=0.8, weave=6.0,
                        fray=0.3, seed=seed, hem=(0.955, 0.966, 'jade4'), pleats=(5, 0.75))
        # the rod pocket at the top: gathered, the pole showing through the fabric as a shadowed band
        top = np.nonzero(cov.any(axis=1))[0].min()
        for y in range(top + 2, top + 4):
            for x in np.nonzero(a[y, :, 3])[0]:
                a[y, x, :3] = K.step(tuple(a[y, x, :3]), -1)
        # sun-faded: the window side of the drape is a tone paler near the top
        frames.append(K.finish(a))
    return frames


@rprop('curtain_left', anchor='none')
def curtain_left():
    return cached('cl', lambda: _drape(-1, 5))


@rprop('curtain_right', anchor='none')
def curtain_right():
    return cached('cr', lambda: _drape(1, 6))
