"""The brewer's bench: the counter top under your hands and the stone furnace at your left.

Counter: a thick workbench of planks running away from you (their seams meet at the vanishing
point), oiled dark at the ends, worn pale where the work is done; butt joints with wooden pegs, a
crack held by a bowtie key, cup rings, a scorch where the brazier once stood too close, knife
scores by the board, spilled leaf and matcha dust, a rounded front edge polished by your hands,
a little raised lip along the customer's edge.

Furnace: granite blocks in courses, a ring of voussoirs round the arched mouth (exactly the
opening the fire / spirit / coal sheets of the cook room were drawn for, so those sprites sit in
it unchanged), a stone sill under it, soot fanning up the face, moss in the low joints, a few
patched bricks; a heavy top slab, firewood stacked on it, and a beaten-copper hood and flue rising to the roof.
"""
import math
import numpy as np
from PIL import Image

import brew_station_kit as K
from brew_station_kit import W, H, F, YC, Z_NEAR, Z_FAR, Yh, proj, BAYER4
import woodgrain as WG

ROOT = None

# ---------------------------------------------------------------- the furnace (positions)
FZ = Z_NEAR                       # its front face is flush with your edge of the counter
FX_R = -0.374                     # its right side (the counter starts here)
FZ_BACK = 1.30
F_TOP = 1.37                      # height of the top slab
SLAB_T = 0.034
FIRE_SX, FIRE_SY = -9, 167        # where the 180x125 fire / heat / coal sheets go (in the face's own pixels, K.art_*)
MOUTH = (FIRE_SX + 35, FIRE_SY + 33, 112, 92)
SPIRIT_FEET = (FIRE_SX + 90, FIRE_SY + 117)
CHIM = dict(x0=-0.98, x1=-0.56, z0=1.08, z1=1.30)


ART_H, ART_W = 420, 320


def face_art():
    """for every pixel: where on the furnace's face it looks, in the face's own pixels (floats), and if it does"""
    P, ok = K.plane(0, 0, W, H, (0, 0, 1), FZ)
    return P[..., 0] * K.ART_S + K.ART_X, P[..., 1] * K.ART_S + K.ART_Y, P, ok


def spirit_xy():
    """where the 112x112 spirit frame goes: its feet (56, 108) in the coal bed"""
    x, y = K.art_proj(*SPIRIT_FEET)
    return int(round(x)) - 56, int(round(y)) - 108


def on_face(tex, ax0, ay0):
    """a texture (or mask) lying on the face with its corner at (ax0, ay0), as the camera sees it"""
    ax, ay, _, ok = face_art()
    x, y = np.floor(ax - ax0), np.floor(ay - ay0)
    m = ok & (x >= 0) & (y >= 0) & (x < tex.shape[1]) & (y < tex.shape[0])
    out = np.zeros((H, W) + tex.shape[2:], tex.dtype)
    out[m] = tex[y[m].astype(int), x[m].astype(int)]
    return out


def mouth_mask(root):
    """The firebox opening the cook-room fire sheet was drawn for (union of its opaque pixels)."""
    sh = np.array(Image.open(f'{root}/remake/props/room1/furnace_fire_sheet.png').convert('RGBA'))
    n = sh.shape[1] // 180
    full = np.zeros((125, 180), bool)
    for f in range(n):
        full |= sh[:, f * 180:(f + 1) * 180, 3] == 255
    full[:30] = False
    m = np.zeros((ART_H, ART_W), bool)
    ys, xs = np.nonzero(full)
    ys2, xs2 = ys + FIRE_SY, xs + FIRE_SX
    ok = (ys2 >= 0) & (ys2 < ART_H) & (xs2 >= 0) & (xs2 < ART_W)
    m[ys2[ok], xs2[ok]] = True
    # close the opening's outline (the sheet's interior is solid)
    from scipy import ndimage
    m = ndimage.binary_closing(m, iterations=2) | m
    return m


# ---------------------------------------------------------------- stones
class Courses:
    """Stones laid in courses on a plane with coordinates (u along, v up), in metres."""

    def __init__(self, seed, u0, u1, v0, v1, ch=(0.045, 0.062), sw=(0.07, 0.15), joint=0.006):
        rng = np.random.default_rng(seed)
        self.rows = []
        v = v0
        while v < v1:
            hgt = rng.uniform(*ch)
            stones = []
            u = u0 - rng.uniform(0, sw[1])
            while u < u1:
                w = rng.uniform(*sw)
                stones.append((u, u + w, rng.uniform(-1, 1), rng.integers(0, 1000)))
                u += w
            self.rows.append((v, v + hgt, stones))
            v += hgt
        self.joint = joint

    def lookup(self, u, v):
        """per point: stone id (-1 mortar), distance to its edge, the gradient direction of the
        pillow (du, dv), its tone offset and its seed."""
        sid = np.full(u.shape, -1, np.int64)
        dist = np.zeros(u.shape)
        gu = np.zeros(u.shape)
        gv = np.zeros(u.shape)
        tone = np.zeros(u.shape)
        seed = np.zeros(u.shape, np.int64)
        lv = np.zeros(u.shape)
        lu = np.zeros(u.shape)
        k = 0
        for (va, vb, stones) in self.rows:
            inrow = (v >= va) & (v < vb)
            if not inrow.any():
                k += len(stones)
                continue
            for (ua, ub, t, s) in stones:
                m = inrow & (u >= ua) & (u < ub)
                if m.any():
                    # rounded-rectangle distance with a little wobble
                    du0, du1 = u[m] - ua, ub - u[m]
                    dv0, dv1 = v[m] - va, vb - v[m]
                    wob = 0.004 * np.sin(u[m] * 90 + s) + 0.003 * np.sin(v[m] * 130 + s * 0.7)
                    d = np.minimum(np.minimum(du0, du1), np.minimum(dv0, dv1)) + wob
                    # corners rounder
                    cu = np.minimum(du0, du1)
                    cv = np.minimum(dv0, dv1)
                    rc = 0.012
                    cor = (cu < rc) & (cv < rc)
                    d = np.where(cor, rc - np.hypot(rc - cu, rc - cv), d)
                    sid[m] = k
                    dist[m] = d - self.joint / 2
                    # gradient points toward the nearest edge (outwards)
                    gu[m] = np.where(du0 < du1, -1, 1) * (np.minimum(du0, du1) <= np.minimum(dv0, dv1))
                    gv[m] = np.where(dv0 < dv1, -1, 1) * (np.minimum(dv0, dv1) < np.minimum(du0, du1))
                    tone[m] = t
                    seed[m] = s
                    lu[m] = (u[m] - ua) / (ub - ua)
                    lv[m] = (v[m] - va) / (vb - va)
                k += 1
        sid[dist < 0] = -1
        return sid, dist, gu, gv, tone, seed, lu, lv


def paint_stones(shape, sid, dist, gu, gv, tone, seed, light2, px_per_m, ramp='granite', base=3.6,
                 bevel=0.016, xx=None, yy=None, mortar_shadow=None, variants=None, lu=None, lv=None):
    """Stones painted the way a pixel artist blocks them in: a lit bevel on the edges facing the
    light, a dark one (twice as wide) on the edges facing away, a pillow fall-off across the face
    (lighter toward the lit corner, one tone darker toward the far one), a few flecks and pits.
    dist is in metres; px_per_m converts it (scalar or array) so the bevels stay 1-2 px wide at
    any depth. light2 = (lu, lv) direction the light comes FROM in the plane's terms."""
    h, w = shape
    out = np.zeros((h, w, 4), np.uint8)
    st = sid >= 0
    dpx = dist * px_per_m
    # which side's edge are we near: +1 if that edge faces the light
    face_l = gu * light2[0] + gv * light2[1]
    lit_edge = (face_l > 0.3) & (dpx < 1.3)
    lit_edge2 = (face_l > 0.3) & (dpx < 2.4) & ~lit_edge
    dark_edge = (face_l < -0.3) & (dpx < 2.2)
    v = np.full((h, w), float(base)) + np.round(tone * 1.2) * 0.8
    if lu is not None:
        # pillow: toward the lit corner +1, toward the far corner -1 (band edges in clusters)
        pil = (lv - 0.5) * light2[1] * 1.6 + (lu - 0.5) * light2[0] * 1.6
        nz = (WG.noise2(xx / 4.0, yy / 3.0, 3.0) - 0.5) * 0.7 if xx is not None else 0
        v = v + np.floor(pil + 0.5 + nz) * 0.95
    v = np.where(lit_edge, v + 1.6, v)
    v = np.where(lit_edge2, v + 0.7, v)
    v = np.where(dark_edge, v - 1.2, v)
    if xx is not None:
        fl = K.hash2(xx, yy, 7.0)
        clump = K.hash2(xx // 2, yy // 2, 9.0)
        v = v + np.where((fl > 0.975) & ~lit_edge & ~dark_edge, 1.0, 0) - np.where((clump > 0.94) & (fl < 0.5) & ~dark_edge, 1.0, 0)
    rp = K.ramp(ramp)
    i = np.clip(np.floor(v), 0, len(rp) - 1).astype(int)
    pal = np.array(rp, np.uint8)
    out[st, :3] = pal[i[st]]
    out[st, 3] = 255
    if variants is not None:
        for (rname, pick, off) in variants:
            m = st & pick
            rp2 = np.array(K.ramp(rname), np.uint8)
            i2 = np.clip(np.floor(v - base + off), 0, len(rp2) - 1).astype(int)
            out[m, :3] = rp2[i2[m]]
    # mortar: recessed; the joint under a stone's lower edge in its shadow
    mo = ~st
    mp = np.array(K.ramp('mortar'), np.uint8)
    mi = np.where(mortar_shadow, 0, 2) if mortar_shadow is not None else np.full((h, w), 1)
    if xx is not None:
        mi = np.where((K.hash2(xx, yy, 2.0) > 0.8) & (mi == 2), 1, mi)
    out[mo, :3] = mp[np.clip(mi, 0, 3)[mo]]
    out[mo, 3] = 255
    return out


# ---------------------------------------------------------------- the counter
def counter_planks(seed=11):
    rng = np.random.default_rng(seed)
    xs = [FX_R]
    while xs[-1] < 1.8:
        xs.append(xs[-1] + rng.uniform(0.098, 0.128))
    planks = []
    for i in range(len(xs) - 1):
        joint = rng.uniform(0.86, 1.32) if rng.random() < 0.6 else None
        planks.append(dict(x0=xs[i], x1=xs[i + 1], seed=float(rng.uniform(0, 50)), tone=float(rng.uniform(-0.45, 0.4)),
                           joint=joint, shift=float(rng.uniform(0, 0.3))))
    return planks


PLANKS = counter_planks()
FAR_LIP = 0.022                   # the raised lip along the customer's edge (height)


SLAB_H = 0.05                     # the counter slab's thickness


def _cabinet(rgba, taken):
    """under the slab, set back a little: a run of tea-chest drawers in dark oiled wood, each with its own
    figure, an iron ring pull on a flower plate and iron straps on the corners"""
    P, ok = K.plane(0, 0, W, H, (0, 0, 1), Z_NEAR + 0.03)
    X, Hh = P[..., 0], K.EYE - P[..., 1]
    m = ok & ~taken & (X >= FX_R) & (Hh < K.COUNTER_H - SLAB_H) & (Hh > 0)
    pal, iron = np.array(K.ramp('farwood'), np.uint8), np.array(K.ramp('iron'), np.uint8)
    top = K.COUNTER_H - SLAB_H
    dw, dh = 0.235, 0.155
    cu, cv = np.floor((X - FX_R) / dw), np.floor((top - Hh) / dh)
    u, v = (X - FX_R) - cu * dw, (top - Hh) - cv * dh              # metres from the cell's top left corner
    e = np.minimum(np.minimum(u, dw - u), np.minimum(v, dh - v))
    g = WG.levels(u * 260 + cu * 53 + cv * 31, v * 260, 11.0, 40, ring=5.0, contrast=0.9)
    i = 3.1 + g * 0.8 + (K.hash2(cu, cv, 2.0) - 0.5) * 0.9
    i = np.where(e < 0.011, 2.4 + g * 0.3, i)                      # the frame between the drawers
    i = np.where((e >= 0.011) & (e < 0.0145), 0, i)                # the gap round a drawer
    lit = (e >= 0.0145) & (e < 0.018)
    i = np.where(lit & ((v < 0.02) | (u < 0.02)), 5, np.where(lit, 1.5, i))
    i = i - np.clip((0.05 - (top - Hh)) / 0.05, 0, 1) * 1.8        # in the slab's own shade
    rgba[m, :3] = pal[np.clip(np.floor(i), 0, 5).astype(int)][m]
    # iron: corner straps, the plate, the ring
    cx, cy = np.abs(u - dw / 2), v - dh / 2
    strap = (e >= 0.0145) & (np.minimum(u, dw - u) + np.minimum(v, dh - v) < 0.052)
    stud = strap & (np.hypot(np.minimum(u, dw - u) - 0.0235, np.minimum(v, dh - v) - 0.0235) < 0.0028)
    r = np.hypot(cx, cy + 0.016)
    plate = r < 0.017 + 0.003 * np.cos(np.arctan2(cy + 0.016, u - dw / 2) * 6)
    ring = np.abs(np.hypot(cx, cy - 0.004) - 0.0215) < 0.0034
    shade = np.abs(np.hypot(cx - 0.002, cy - 0.010) - 0.0215) < 0.0036
    rgba[m & shade & ~strap, :3] = pal[0]
    for (sel, k) in ((strap, 2 + (v < dh / 2)), (stud, 5), (plate, 3 + (cy < -0.02)), (r < 0.005, 6), (ring, 4 + (cy < 0) + (u < dw / 2))):
        k = np.broadcast_to(np.clip(k, 0, len(iron) - 1), m.shape)
        rgba[m & sel, :3] = iron[k[m & sel]]
    return m, P


def counter_layer(layer, root):
    """Paint the counter top, its rounded front edge and the far lip into `layer`."""
    x0r = 0
    P, ok = K.plane(0, 0, W, H, (0, 1, 0), YC)
    X, Z = P[..., 0], P[..., 2]
    yy, xx = np.mgrid[0:H, 0:W]
    top = ok & (Z >= Z_NEAR) & (Z <= Z_FAR) & (X >= FX_R)
    rp = K.ramp('wood')
    pal = np.array(rp, np.uint8)
    hin = np.array(K.ramp('hinoki'), np.uint8)
    lv = np.zeros((H, W))
    pidx = np.full((H, W), -1)
    across = np.zeros((H, W))
    KS = 230.0                                         # grain scale: px of "texture" per metre
    for k, pl in enumerate(PLANKS):
        m = top & (X >= pl['x0']) & (X < pl['x1'])
        if not m.any():
            continue
        ys, xs = np.nonzero(m)
        sl = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
        u = (np.nan_to_num(Z[sl]) + pl['shift']) * KS
        vv = np.clip(np.nan_to_num(X[sl]) - pl['x0'], 0, 1) * KS
        wd = (pl['x1'] - pl['x0']) * KS
        g = WG.levels(u, vv, pl['seed'], wd, ring=5.0, knots=True, contrast=0.6)
        # far away the grain is denser than a pixel: let it fade toward the plank's own tone
        fade = np.clip((np.nan_to_num(Z[sl]) - 0.95) / 0.6, 0, 0.55)
        sub = m[sl]
        lvs = lv[sl]
        lvs[sub] = (g * (1 - fade) + pl['tone'])[sub]
        lv[sl] = lvs
        pidx[m] = k
        across[m] = (X[m] - pl['x0']) / (pl['x1'] - pl['x0'])
    # worn, paler work area in the middle (around the brew spot and the board)
    wear = np.exp(-(((X - 0.08) / 0.42) ** 2 + ((Z - 0.88) / 0.26) ** 2))
    wear += 0.6 * np.exp(-(((X - 0.46) / 0.22) ** 2 + ((Z - 1.08) / 0.16) ** 2))
    wn = WG.noise2(X * 22, Z * 22, 5.0)
    wear = wear * (0.75 + 0.5 * wn)
    # the ends, near the furnace and near the far edge: darker, oiled with use and smoke
    dark = np.clip((FX_R + 0.18 - X) / 0.18, 0, 1) * 0.9 + np.clip((Z - 1.33) / 0.12, 0, 1) * 0.5
    base = 3.3 + lv * 0.72 + wear * 0.7 - dark
    base = base + BAYER4[yy % 4, xx % 4] * 0.3
    ti = np.clip(np.floor(base), 0, len(rp) - 1).astype(int)
    rgba = np.zeros((H, W, 4), np.uint8)
    rgba[top, :3] = pal[ti[top]]
    # the most worn spots take the pale hinoki ramp (sanded by years of wiping)
    pale = top & (wear > 0.9) & (ti >= 5)
    rgba[pale, :3] = hin[np.clip(ti[pale] - 3, 0, 5)]
    rgba[top, 3] = 255
    # how much of the board one pixel covers, across and along
    gx = np.maximum(np.abs(np.gradient(X, axis=1)), np.abs(np.gradient(X, axis=0)))
    gz = np.maximum(np.abs(np.gradient(Z, axis=1)), np.abs(np.gradient(Z, axis=0)))
    # plank seams: a dark gap with a lit chamfer on its right-hand board (light from the left)
    for pl in PLANKS[1:]:
        d = (X - pl['x0']) / np.maximum(gx, 1e-6)
        gap = top & (np.abs(d) <= 0.5)
        rgba[gap, :3] = np.where((Z[gap] < 1.2)[:, None], pal[0], pal[1])
        for (y, x) in zip(*np.nonzero(top & (d > 0.5) & (d <= 1.5) & (Z < 1.15))):
            K.step_px(rgba, y, x, 1)
    # butt joints and their pegs
    for pl in PLANKS:
        if pl['joint'] is None:
            continue
        zj = pl['joint']
        on = top & (X > pl['x0'] + 0.002) & (X < pl['x1'] - 0.002)
        d = (Z - zj) / np.maximum(gz, 1e-6)
        rgba[on & (np.abs(d) <= 0.5), :3] = pal[1]
        for (y, x) in zip(*np.nonzero(on & (d < -0.5) & (d >= -1.5))):
            K.step_px(rgba, y, x, 1)
        for dz in (-0.022, 0.022):
            for t in (0.3, 0.7):
                Xc = pl['x0'] + (pl['x1'] - pl['x0']) * t
                peg = on & (np.hypot(X - Xc, Z - zj - dz) < 0.0075)
                rgba[peg, :3] = np.where((Z[peg] > zj + dz)[:, None], pal[2], pal[1])
                lip = on & ~peg & (np.hypot(X - Xc, Z - zj - dz + 0.003) < 0.0075)
                rgba[lip, :3] = pal[4]
    P = P.copy()
    # the far lip (raised strip along the customer's edge): lit top, darker face toward you
    Pl, okl = K.plane(0, 0, W, H, (0, 1, 0), YC - FAR_LIP)
    lt = okl & (Pl[..., 2] >= Z_FAR) & (Pl[..., 2] <= Z_FAR + 0.034) & (Pl[..., 0] >= FX_R)
    Pf, okf = K.plane(0, 0, W, H, (0, 0, 1), Z_FAR)
    lf = okf & (Pf[..., 1] >= YC - FAR_LIP) & (Pf[..., 1] <= YC) & (Pf[..., 0] >= FX_R) & ~lt
    gl = WG.noise2(Pl[..., 0] * 40, Pl[..., 2] * 260, 8.0)
    rgba[lt, :3] = pal[np.clip(4 + (gl[lt] > 0.45) + (Pl[..., 2][lt] < Z_FAR + 0.005), 0, 6)]
    rgba[lf, :3] = pal[np.where(Pf[..., 1][lf] > YC - 0.004, 1, 2 + (WG.noise2(Pf[..., 0] * 30, Pf[..., 1] * 200, 2.0)[lf] > 0.6))]
    # the rounded front edge under your hands, and the slab's front face below it
    Pn, okn = K.plane(0, 0, W, H, (0, 0, 1), Z_NEAR)
    dy = (Pn[..., 1] - YC) * 400
    nf = okn & (dy >= 0) & (dy < SLAB_H * 400) & (Pn[..., 0] >= FX_R) & ~top
    gl = (WG.noise2(Pn[..., 0] * 180 + 3, dy * 0.35, 3.0) - 0.5) * 2.2
    ti_ = np.where(dy < 1.5, 5, np.where(dy < 3.5, 4, np.clip(2.6 + gl * 0.7 - (dy - 4) * 0.12, 0, 6))).astype(int)
    rgba[nf, :3] = pal[ti_[nf]]
    nose = top & (Z < Z_NEAR + 0.005)
    rgba[nose, :3] = pal[6]
    cab, Pc = _cabinet(rgba, top | nf)
    for m, Q in ((lt, Pl), (lf, Pf), (nf, Pn), (cab, Pc)):
        P[m] = Q[m]
        rgba[m, 3] = 255
    top = top | lt | lf | nf | cab
    Z = P[..., 2]
    nrm = np.zeros((H, W, 3))
    nrm[..., 1] = -1.0
    nrm[lf | nf | cab] = (0, 0, -1)
    layer.put_box(0, 0, rgba, z=np.where(top, Z, np.inf), n=nrm, p=P,
                  mask=top)
    return dict(top=top)


def counter_marks(layer, rng):
    """Cup rings, a scorch, knife scores, spilled leaf and dust, a crack with a bowtie key."""
    a = layer.rgba

    def ring(X, Z, r, n=-1, frac=1.0, ph=0.0, thick=1):
        pts = []
        for k in range(160):
            t = ph + 2 * math.pi * k / 160 * frac
            pts.append(proj(X + r * math.cos(t), YC, Z + r * math.sin(t)))
        seen = set()
        for (x, y) in pts:
            key = (int(x), int(y))
            if key in seen:
                continue
            seen.add(key)
            K.step_px(a, key[1], key[0], n)
            if thick > 1:
                K.step_px(a, key[1] + 1, key[0], n)

    # tea rings round the brew spot and by the kettle
    ring(0.21, 0.98, 0.036, -1, 0.8, 0.4)
    ring(0.23, 1.0, 0.034, -1, 0.5, 2.5)
    ring(-0.06, 0.74, 0.032, -1, 0.7, 3.4)
    ring(0.14, 1.24, 0.03, -1, 1.0, 0.0)
    ring(-0.27, 0.8, 0.04, -1, 0.65, 4.2)
    # scorch: an old burn where a too-hot pot was set down
    for yy in range(H):
        pass
    P = layer.p
    X, Z = P[..., 0], P[..., 2]
    sc = np.exp(-(((X + 0.05) / 0.07) ** 2 + ((Z - 1.2) / 0.05) ** 2))
    sc = sc * (0.7 + 0.6 * WG.noise2(X * 60, Z * 60, 9.0))
    yy, xx = np.mgrid[0:H, 0:W]
    m1 = (sc > 0.45) & (layer.kind == 1)
    m2 = (sc > 0.8) & (layer.kind == 1)
    for (y, x) in zip(*np.nonzero(m1)):
        K.step_px(a, y, x, -1)
    for (y, x) in zip(*np.nonzero(m2 & ((xx + yy) % 2 == 0))):
        K.step_px(a, y, x, -1)
    # knife scores by the board: short cuts with a lit lip below
    for _ in range(26):
        Xc = rng.uniform(0.27, 0.66)
        Zc = rng.uniform(0.9, 1.26)
        ang = rng.uniform(-0.5, 0.5) + (0 if rng.random() < 0.6 else 1.4)
        L = rng.uniform(0.02, 0.05)
        x0, y0 = proj(Xc, YC, Zc)
        x1, y1 = proj(Xc + L * math.cos(ang), YC, Zc + L * math.sin(ang))
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for k in range(int(n) + 1):
            x = int(round(x0 + (x1 - x0) * k / n))
            y = int(round(y0 + (y1 - y0) * k / n))
            K.step_px(a, y, x, -1)
            if rng.random() < 0.5:
                K.step_px(a, y + 1, x, 1)
    # a crack along one plank near the far edge, held by a bowtie (butterfly) key of dark wood
    pl = PLANKS[5]
    Xk = pl['x0'] + (pl['x1'] - pl['x0']) * 0.45
    zs = np.linspace(1.12, 1.42, 120)
    for i, zz in enumerate(zs):
        xw = Xk + 0.006 * math.sin(i * 0.31) + 0.003 * math.sin(i * 0.9)
        x, y = proj(xw, YC, zz)
        K.put(a, int(round(y)), int(round(x)), 'wood0')
    zc = 1.24
    pts = [(-0.03, -0.016), (0.03, -0.016), (0.012, 0), (0.03, 0.016), (-0.03, 0.016), (-0.012, 0)]
    poly = [proj(Xk + dz * 0.6, YC, zc + dx * 1.0) for (dx, dz) in pts]
    poly = [proj(Xk + dx, YC, zc + dz) for (dx, dz) in [(-0.02, -0.024), (0.02, -0.024), (0.008, 0), (0.02, 0.024),
                                                         (-0.02, 0.024), (-0.008, 0)]]
    m = K.poly_mask(H, W, poly)
    ys, xs = np.nonzero(m)
    for y, x in zip(ys, xs):
        K.put(a, y, x, 'leather1' if (x + y) % 5 else 'leather2')
    for y, x in zip(ys, xs):
        if not m[y - 1, x]:
            K.put(a, y, x, 'leather3')
        if y + 1 < H and not m[y + 1, x]:
            K.put(a, y + 1, x, 'wood1')


# ---------------------------------------------------------------- the furnace
def furnace_layer(layer, root, rng):
    """Front face (frontal plane Z=FZ), right side face (plane X=FX_R), top slab, chimney."""
    mouth = on_face(mouth_mask(root), 0, 0)
    yy, xx = np.mgrid[0:H, 0:W]
    sx_, sy_ = xx, yy                             # the picture's own pixels
    ax, ay, Pw, okw = face_art()                  # from here on xx, yy are the face's own pixels
    xx, yy = np.floor(ax), np.floor(ay)
    sc = K.ART_S                                  # of which there are so many to a metre
    xr = K.ART_X + FX_R * sc
    y_top_front = K.ART_Y + Yh(F_TOP) * sc
    y_slab_b = K.ART_Y + Yh(F_TOP - SLAB_T) * sc
    # ---- front face stones (u = X, v = height)
    U = Pw[..., 0]
    V = K.EYE - Pw[..., 1]
    face = okw & (xx < xr) & (yy >= y_slab_b)
    # arch ring geometry (in px): segmental arch centre below the crown
    mx, my, mw, mh = MOUTH
    cx = mx + mw / 2 - 0.5
    crown = my
    spring = my + 30
    half = mw / 2
    # circle through the springs and the crown
    R = (half ** 2 + (spring - crown) ** 2) / (2 * (spring - crown))
    acy = crown + R
    ring_w = 15
    dx, dy = xx + 0.5 - cx, yy + 0.5 - acy
    rr = np.hypot(dx, dy)
    ang = np.arctan2(dx, -dy)
    arch_ring = face & (yy < spring + 2) & (rr >= R - 1) & (rr < R + ring_w) & ~mouth
    jamb = face & (yy >= spring + 2) & (yy < my + mh + 2) & (np.abs(xx + 0.5 - cx) < half + ring_w - 2) & ~mouth
    C = Courses(21, -2.0, FX_R + 0.01, -0.2, F_TOP, ch=(0.042, 0.06), sw=(0.075, 0.16))
    sid, dist, gu, gv, tone, seed, lu, lv = C.lookup(U, V)
    # voussoirs: radial joints every ~9 degrees, depth joint at the ring's outer edge
    nv = 13
    amax = math.asin(min(1, half / R)) + 0.06
    a_norm = (ang + amax) / (2 * amax)
    vi = np.floor(a_norm * nv)
    vf = a_norm * nv - vi
    vd_side = np.minimum(vf, 1 - vf) * (2 * amax / nv) * rr      # px to the radial joint
    vd_ring = np.minimum(rr - (R - 1), R + ring_w - rr)
    vd = np.minimum(vd_side, vd_ring) / sc - 0.003
    sid = np.where(arch_ring, 5000 + vi.astype(int), sid)
    dist = np.where(arch_ring, vd, dist)
    # outward edge normals in (u right, v up): radial joints are tangential, ring edges radial
    gu = np.where(arch_ring, np.where(vd_side < vd_ring, np.sign(vf - 0.5) * np.cos(ang), np.sin(ang) * np.sign(rr - R - ring_w / 2)), gu)
    gv = np.where(arch_ring, np.where(vd_side < vd_ring, -np.sign(vf - 0.5) * np.sin(ang), np.cos(ang) * np.sign(rr - R - ring_w / 2)), gv)
    tone = np.where(arch_ring, 0.35 + 0.4 * np.sin(vi * 2.3), tone)
    # jamb quoins: alternating long and short blocks up each side
    jy = (yy - spring - 2) // 16
    jx_in = np.abs(xx + 0.5 - cx) - half
    jlen = np.where(jy % 2 == 0, ring_w - 2, 9)
    jq = jamb & (jx_in < jlen)
    jd = np.minimum(np.minimum(jx_in, jlen - jx_in), np.minimum((yy - spring - 2) % 16 + 0.5, 15.5 - (yy - spring - 2) % 16)) / sc - 0.003
    sid = np.where(jq, 6000 + jy * 2 + (xx > cx), sid)
    dist = np.where(jq, jd, dist)
    d_in, d_out = jx_in, jlen - jx_in
    d_top = (yy - spring - 2) % 16 + 0.5
    d_bot = 15.5 - (yy - spring - 2) % 16
    side_s = np.where(xx < cx, 1.0, -1.0)            # the mouth lies to the right of the left jamb
    near_h = np.minimum(d_in, d_out) <= np.minimum(d_top, d_bot)
    gu = np.where(jq, np.where(near_h, np.where(d_in < d_out, side_s, -side_s), 0.0), gu)
    gv = np.where(jq, np.where(near_h, 0.0, np.where(d_top < d_bot, 1.0, -1.0)), gv)
    tone = np.where(jq, 0.2 + 0.3 * np.cos(jy * 1.7 + (xx > cx)), tone)
    sid = np.where(dist < 0, -1, sid)
    # the sill: one long stone under the mouth (the coals spill onto it)
    sill_top = my + mh
    sill = face & (yy >= sill_top) & (yy < sill_top + 10) & (np.abs(xx + 0.5 - cx) < half + 18)
    sid = np.where(sill, 7000, sid)
    sd = np.minimum(np.minimum(yy - sill_top + 0.5, sill_top + 9.5 - yy), half + 18 - np.abs(xx + 0.5 - cx)) / sc - 0.002
    dist = np.where(sill, sd, dist)
    gv = np.where(sill, np.where(yy - sill_top < 4, 1, -1), gv)
    gu = np.where(sill, 0, gu)
    tone = np.where(sill, 0.6, tone)
    mortar_sh = np.zeros((H, W), bool)
    st = sid >= 0
    mortar_sh[1:] = ~st[1:] & st[:-1]                       # the joint right under a stone lies in its shadow
    mortar_sh[:, 1:] |= ~st[:, 1:] & st[:, :-1]
    brick = (K.hash2(seed, seed * 0.3, 4.0) > 0.86) & (sid < 5000)
    warm = (K.hash2(seed, seed * 0.7, 1.0) > 0.7) & (sid < 5000) & ~brick
    lu2 = np.where(arch_ring | jq | sill, 0.5, lu)
    lv2 = np.where(arch_ring | jq | sill, 0.5, lv)
    rgba = paint_stones((H, W), sid, dist, gu, gv, tone, seed, (-0.7, 0.7), F / np.maximum(K.depth_of(Pw), 0.1), 'granite', base=3.5,
                        xx=xx, yy=yy, mortar_shadow=mortar_sh, lu=lu2, lv=lv2,
                        variants=[('stone', warm, 2.4), ('clay', brick, 1.6)])
    # soot fanning up from the mouth over the arch and the face
    soot = np.exp(-(((xx + 0.5 - cx) / (40 + (my - yy).clip(0) * 0.7)) ** 2)) * np.clip((my + 26 - yy) / 60, 0, 1)
    soot = soot * (0.8 + 0.5 * WG.noise2(xx / 5.0, yy / 4.0, 2.0))
    s1 = face & (soot > 0.35)
    s2 = face & (soot > 0.7) & ((xx + yy) % 2 == 0)
    s3 = face & (soot > 0.95)
    for m in (s1, s2, s3):
        for (y, x) in zip(*np.nonzero(m)):
            K.step_px(rgba, y, x, -1)
    # heat crazing on the voussoirs nearest the fire: fine dark cracks
    for k in range(9):
        a0 = rng.uniform(-amax, amax)
        r0 = R + rng.uniform(1, 6)
        pts = []
        for s in range(8):
            r1 = r0 + s * 1.2
            a1 = a0 + rng.uniform(-0.05, 0.05)
            pts.append(K.art_proj(cx + r1 * math.sin(a1), acy - r1 * math.cos(a1)))
            a0 = a1
        K.stroke(rgba, pts, lambda x, y: tuple(int(v) for v in K.AP.darker(tuple(rgba[y, x, :3]) if 0 <= y < H and 0 <= x < W else (0, 0, 0), 1)) if (0 <= y < H and 0 <= x < W and face[y, x] and rgba[y, x, 3]) else None)
    # moss in the low joints and along the sill ends
    moss_c = ['sage2', 'sage3', 'sage4', 'leaf2', 'leaf3']
    for _ in range(26):
        x, y = [int(v) for v in K.art_proj(rng.uniform(-60, xr - 4), rng.uniform(sill_top + 12, 400))]
        if not (0 <= x < W and 0 <= y < H) or sid[y, x] >= 0:
            continue
        for k in range(rng.integers(3, 9)):
            xo, yo = x + rng.integers(-3, 4), y + rng.integers(-1, 2)
            if 0 <= xo < W and 0 <= yo < H and face[yo, xo]:
                K.put(rgba, yo, xo, moss_c[min(4, int(rng.integers(0, 3)) + (1 if yo < y else 0))])
    rgba[~face | mouth] = 0
    # top slab front face: one long stone with a chipped corner, lit top edge
    slab = okw & (ax < xr + 0.5) & (ay >= y_top_front) & (ay < y_slab_b)
    gp = np.array(K.ramp('granite'), np.uint8)
    for (y, x) in zip(*np.nonzero(slab)):
        t = ay[y, x] - y_top_front
        i = 5 if t < 1 else (4 if t < 3 else 3)
        if (x * 7 + y * 3) % 23 == 0:
            i -= 1
        if ay[y, x] > y_slab_b - 1.2:
            i = 1
        rgba[y, x, :3] = gp[i]
        rgba[y, x, 3] = 255
    # the slab's right end (receding toward the vanishing point)
    nrm = np.zeros((H, W, 3))
    nrm[..., 2] = -1
    P = Pw
    m = (rgba[..., 3] > 0)
    layer.put_box(0, 0, rgba, z=np.where(m, FZ, np.inf), n=nrm, p=P, mask=m)

    xx, yy = sx_, sy_
    # ---- right side face (plane X = FX_R), from the counter up to the slab
    Ps, ok = K.plane(0, 0, W, H, (1, 0, 0), FX_R)
    Zs, Ys = Ps[..., 2], Ps[..., 1]
    hs = K.EYE - Ys
    side = ok & (Zs >= FZ) & (Zs <= FZ_BACK) & ((hs >= K.COUNTER_H - 0.05) | (Zs < Z_NEAR + 0.032)) & (hs >= 0) & (hs <= F_TOP)
    C2 = Courses(33, FZ - 0.1, FZ_BACK + 0.1, -0.1, F_TOP, ch=(0.042, 0.06), sw=(0.08, 0.16))
    sid2, dist2, gu2, gv2, tone2, seed2, lu_s, lv_s = C2.lookup(Zs, hs)
    slab2 = side & (hs > F_TOP - SLAB_T)
    sid2 = np.where(slab2, 9000, sid2)
    dist2 = np.where(slab2, np.minimum(F_TOP - hs, hs - (F_TOP - SLAB_T)) + 0.004, dist2)
    gv2 = np.where(slab2, np.where(F_TOP - hs < 0.01, 1, -1), gv2)
    # the side face turns away from the key light: darker, lit along its top edges
    ms2 = np.zeros((H, W), bool)
    st2 = sid2 >= 0
    ms2[1:] = ~st2[1:] & st2[:-1]
    rg2 = paint_stones((H, W), sid2, dist2, gu2, gv2, tone2 - 0.3, seed2, (0.3, 0.8), F / np.maximum(K.depth_of(Ps), 0.1), 'granite',
                       base=2.9, xx=xx, yy=yy, mortar_shadow=ms2, lu=lu_s, lv=lv_s,
                       variants=[('stone', (K.hash2(seed2, 1.0, 1.0) > 0.7) & (sid2 < 9000), 2.0)])
    # soot creeping round the corner near the top
    for (y, x) in zip(*np.nonzero(side & (hs > 1.18) & (Zs < 0.86) & ((xx + yy) % 2 == 0))):
        K.step_px(rg2, y, x, -1)
    n2 = np.zeros((H, W, 3))
    n2[..., 0] = 1
    layer.put_box(0, 0, rg2, z=np.where(side, Zs, np.inf), n=n2, p=Ps, mask=side)

    # ---- top surface of the slab (plane h = F_TOP), receding
    Pt, ok = K.plane(0, 0, W, H, (0, 1, 0), Yh(F_TOP))
    Xt, Zt = Pt[..., 0], Pt[..., 2]
    topm = ok & (Zt >= FZ) & (Zt <= FZ_BACK) & (Xt <= FX_R)
    rgt = np.zeros((H, W, 4), np.uint8)
    g = WG.noise2(Xt * 40, Zt * 40, 4.0)
    ti = np.clip(np.floor(3.6 + (g - 0.5) * 1.6 + BAYER4[yy % 4, xx % 4] * 0.6 - np.clip((Zt - 1.0) * 3, 0, 1.2)), 0, 7).astype(int)
    rgt[topm, :3] = gp[ti[topm]]
    rgt[topm, 3] = 255
    # the slab is two stones: a joint across it, and the front arris catching the light
    gz = np.maximum(np.abs(np.gradient(Zt, axis=1)), np.abs(np.gradient(Zt, axis=0)))
    rgt[topm & (np.abs(Zt - 0.98) < 0.6 * gz), :3] = gp[1]
    rgt[topm & ((Zt < FZ + 0.004) | (Xt > FX_R - 0.003)), :3] = gp[5]
    nt = np.zeros((H, W, 3))
    nt[..., 1] = -1
    layer.put_box(0, 0, rgt, z=np.where(topm, Zt, np.inf), n=nt, p=Pt, mask=topm)
    flue(layer, rng)
    return dict(mouth=mouth)


FLUE = dict(x=-0.70, z=1.10, r_base=0.215, r_top=0.098, h0=1.398, h1=1.66, pipe_r=0.082)
LOGS = [(-0.545, 0.021), (-0.499, 0.022), (-0.455, 0.0205), (-0.522, 0.0195), (-0.477, 0.02)]


def _place_sculpt(layer, g, rgba):
    g, rgba = K.pad_box(g, rgba, 1)
    out = K.outline_into(g, rgba)
    K.g_place(layer, g, out)


def flue(layer, rng):
    """A beaten-copper hood standing on a stone collar at the back of the slab, narrowing into a
    riveted flue pipe that rises out of sight: seams with rows of rivets, the rolled rim and the
    lower hood heat-tempered plum and violet, soot at the rim, verdigris weeping from the pipe bands,
    an iron damper handle."""
    f = FLUE
    X0, Z0, rb, rt, h0, h1, pr = f['x'], f['z'], f['r_base'], f['r_top'], f['h0'], f['h1'], f['pipe_r']
    S = K.Sculpt()
    S.upright_cyl((X0, Yh(F_TOP), Z0), rb + 0.014, 0.024, rnd=0.004, mat=1)
    S.upright_cone((X0, Yh(h0), Z0), rb, rt, h1 - h0, rnd=0.002, mat=2)
    S.tor((X0, Yh(h0 + 0.005), Z0), rb + 0.001, 0.0085, mat=3)
    seams = []
    for k in range(8):
        a = k * 2 * math.pi / 8 + 0.25
        p0 = (X0 + (rb - 0.004) * math.cos(a), Yh(h0 + 0.012), Z0 + (rb - 0.004) * math.sin(a))
        p1 = (X0 + (rt + 0.001) * math.cos(a), Yh(h1 - 0.006), Z0 + (rt + 0.001) * math.sin(a))
        S.cap(p0, p1, 0.0042, 0.0028, mat=3)
        for t in np.linspace(0.1, 0.86, 5):
            q = [p0[j] + (p1[j] - p0[j]) * t for j in range(3)]
            nx, nz = math.cos(a), math.sin(a)
            S.ell((q[0] + nx * 0.003, q[1], q[2] + nz * 0.003), (0.0042, 0.0042, 0.0042), mat=4)
    S.upright_cyl((X0, Yh(h1 - 0.012), Z0), rt + 0.008, 0.03, rnd=0.003, mat=3)
    S.upright_cyl((X0, Yh(h1), Z0), pr, 1.25, mat=5)
    bands = (1.96, 2.30)
    for hb in bands:
        S.upright_cyl((X0, Yh(hb), Z0), pr + 0.006, 0.022, rnd=0.003, mat=3)
        for k in range(10):
            a = k * 2 * math.pi / 10
            S.ell((X0 + (pr + 0.0065) * math.cos(a), Yh(hb + 0.011), Z0 + (pr + 0.0065) * math.sin(a)),
                  (0.0034, 0.0034, 0.0034), mat=4)
    a_s = -0.55
    S.cap((X0 + (pr + 0.001) * math.cos(a_s), Yh(h1 + 0.03), Z0 + (pr + 0.001) * math.sin(a_s)),
          (X0 + (pr + 0.001) * math.cos(a_s), Yh(2.95), Z0 + (pr + 0.001) * math.sin(a_s)), 0.0035, mat=3)
    # damper: a rod through the pipe, a flat iron handle turned toward you
    hd = 1.84
    S.cap((X0 - pr - 0.012, Yh(hd), Z0), (X0 + pr + 0.05, Yh(hd), Z0), 0.0048, mat=6)
    S.box((X0 + pr + 0.078, Yh(hd), Z0 - 0.004), (0.028, 0.004, 0.011), rot=K.rot_y(0.35), rnd=0.003, mat=6)
    S.ell((X0 + pr + 0.106, Yh(hd), Z0 - 0.014), (0.009, 0.007, 0.009), mat=6)
    S.tor((X0 - pr - 0.014, Yh(hd), Z0), 0.008, 0.0026, rot=K.rot_z(math.pi / 2), mat=6)
    # ---- firewood stacked at the front of the slab: oak rounds, end grain toward you
    S.group()
    lz0, lz1 = FZ + 0.12, FZ + 0.30
    log_ids = []
    for i, (lx, r) in enumerate(LOGS):
        lift = F_TOP + r if i < 3 else F_TOP + 0.021 * 2 + r - 0.009
        dz = (K.hash2(i, 2, 3.0) - 0.5) * 0.03
        pid = S.cyl((lx, Yh(lift), (lz0 + lz1) / 2 + dz), r, (lz1 - lz0) / 2, rot=K.rot_x(math.pi / 2), rnd=0.003, mat=7)
        log_ids.append((pid, lx, Yh(lift), r, (lz0 + dz)))
    g = S.trace((X0 + 0.08, Yh(1.9), Z0 - 0.1), 0.75, steps=220)
    mats = {1: dict(ramp='granite', amb=0.26, kd=0.85, lo=0.05, hi=1.0, lift=0),
            2: dict(ramp='copperx', amb=0.22, kd=0.9, lo=0.04, hi=1.04, spec=0.05, spec_pow=26, spec_steps=2, rim=0.22),
            3: dict(ramp='copperx', amb=0.28, kd=0.92, lo=0.04, hi=1.05, spec=0.08, spec_pow=22, spec_steps=2, lift=1),
            4: dict(ramp='copperx', amb=0.3, kd=0.95, spec=0.2, spec_pow=12, spec_steps=2, lift=1),
            5: dict(ramp='copperx', amb=0.2, kd=0.9, lo=0.03, hi=1.04, spec=0.05, spec_pow=30, spec_steps=2, rim=0.2),
            6: dict(ramp='iron', amb=0.2, kd=0.95, spec=0.08, spec_pow=30, lift=1),
            7: dict(ramp='roast', amb=0.16, kd=0.85, lo=0.04, hi=1.0, rim=0.06)}
    rgba, idx, v = K.style(g, mats)
    hit, mat, P, nrm = g['hit'], g['mat'], g['p'], g['n']
    gh, gw = g['h'], g['w']
    yy, xx = np.mgrid[0:gh, 0:gw]
    hgt = K.EYE - P[..., 1]
    dx, dz = P[..., 0] - X0, P[..., 2] - Z0
    ang = np.arctan2(dz, dx)
    cop = hit & np.isin(mat, (2, 3, 5))
    # hammer marks: a soft dimple in about a third of the cells (a light pixel at its lit lip)
    cu = np.floor(ang * 0.15 / 0.011)
    cv = np.floor(hgt / 0.011)
    hsh = K.hash2(cu, cv, 7.0)
    fu = ang * 0.15 / 0.011 - cu
    fv = hgt / 0.011 - cv
    dimple = cop & (mat == 2) & (hsh > 0.62) & (fu < 0.34) & (fv > 0.62)
    dim_dk = cop & (mat == 2) & (hsh > 0.62) & (fu > 0.55) & (fv < 0.3)
    idx = np.where(dimple, idx + 1, np.where(dim_dk, idx - 1, idx))
    # heat: the lower hood tempered (plum/violet) with a ragged straw edge, the rim sooted
    tn = WG.noise2(ang * 6.0, hgt * 40.0, 5.0)
    heat = cop & (hgt < h0 + 0.07 + (tn - 0.5) * 0.05)
    edge = cop & ~heat & (hgt < h0 + 0.078 + (tn - 0.5) * 0.05)
    soot = hit & np.isin(mat, (2, 3, 4)) & (hgt < h0 + 0.035 + (tn - 0.5) * 0.03)
    tmp = np.array(K.ramp('temper'), np.uint8)
    cpx = np.array(K.ramp('copperx'), np.uint8)
    ti = np.clip(np.round(idx * 4 / 6.0).astype(int), 0, 4)
    rgba[heat, :3] = tmp[ti[heat]]
    rgba[edge, :3] = cpx[np.clip(idx[edge] + 1, 0, 6)]
    rgba[soot, :3] = np.array(K.ramp('iron'), np.uint8)[np.clip(idx[soot] - 1, 0, 6)]
    for (y, x) in zip(*np.nonzero(cop & ~heat & ~edge & ~dimple & ~dim_dk)):
        rgba[y, x, :3] = cpx[np.clip(idx[y, x], 0, 6)]
    # verdigris weeping from under each band and from the seam rivets
    vd = np.array(K.ramp('verdi'), np.uint8)
    for hb in bands:
        col = np.floor(ang / 0.09)
        ln = K.hash2(col, hb * 10, 4.0)
        run = cop & (mat == 5) & (hgt < hb - 0.002) & (hgt > hb - 0.004 - ln * 0.12) & (ln > 0.55) & \
            (np.abs(ang / 0.09 - col - 0.5) < 0.22)
        vi = np.clip(np.round(idx * 3 / 6.0).astype(int) - ((hb - hgt) > ln * 0.08), 0, 3)
        rgba[run, :3] = vd[vi[run]]
    # soot streaks climbing the pipe
    sk = cop & (mat == 5) & (WG.noise2(ang * 9.0, hgt * 3.0, 9.0) > 0.66)
    for (y, x) in zip(*np.nonzero(sk & ((yy + xx) % 2 == 0))):
        K.step_px(rgba, y, x, -1)
    # log ends: growth rings, a dark heart check, sapwood under the bark
    eg = np.array(K.ramp('endgrain'), np.uint8)
    ends = hit & (mat == 7) & (nrm[..., 2] < -0.75)
    for (pid, lx, ly, r, lzn) in log_ids:
        sel = ends & (g['pid'] == pid)
        if not sel.any():
            continue
        ox, oy = P[..., 0] - (lx + (K.hash2(pid, 1, 1.0) - 0.5) * r * 0.5), P[..., 1] - ly
        rr = np.hypot(ox, oy) / r
        th = np.arctan2(oy, ox)
        ring = (np.sin(rr * 26 + np.sin(th * 3 + pid) * 0.7) > 0.55)
        base = 3 - (rr > 0.8) * 0 + (rr < 0.35) * 0 - (rr > 0.9) * 1
        lit = np.clip(np.round((v - 0.35) * 2.2), -1, 1).astype(int)
        ei = np.clip(base - ring * 1 + lit, 0, 4)
        crack = (np.abs(((th + 0.4 + pid) % (2 * math.pi)) - math.pi) < 0.06) & (rr < 0.75)
        ei = np.where(crack, 0, ei)
        rgba[sel, :3] = eg[ei[sel]]
        bark = sel & (rr > 0.93)
        rgba[bark, :3] = np.array(K.ramp('bark'), np.uint8)[1]
    # bark: deep furrows running along each log, lit ridges between them, a lichen fleck or two
    sides = hit & (mat == 7) & ~ends
    for (pid, lx, ly, r, lzn) in log_ids:
        sel = sides & (g['pid'] == pid)
        th = np.arctan2(P[..., 1] - ly, P[..., 0] - lx)
        fur = WG.noise2(th * 7.0 + pid, P[..., 2] * 9.0, 2.0 + pid)
        for (y, x) in zip(*np.nonzero(sel & (fur > 0.58))):
            K.step_px(rgba, y, x, -1)
        for (y, x) in zip(*np.nonzero(sel & (fur < 0.24) & (idx >= 2))):
            K.step_px(rgba, y, x, 1)
        lich = sel & (WG.noise2(th * 3.0, P[..., 2] * 30.0, 5.0 + pid) > 0.8) & (nrm[..., 1] < -0.3)
        rgba[lich, :3] = np.array(K.ramp('sage'), np.uint8)[np.clip(idx[lich] + 2, 0, 6)]
    _place_sculpt(layer, g, rgba)
