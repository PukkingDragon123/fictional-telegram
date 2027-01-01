"""The things on the brewer's bench, each sculpted in the scene's own perspective and then
finished by hand (texture laid on the surface, glints, beads, weave, labels, a selective outline).

  brazier_kettle   a clay shichirin on a slate tile, its draught door half open on the coals; on it
                   a Nanbu tetsubin: arare beads in rows over the shoulder, a bud knob, lugs and a
                   rattan-bound bail, a spout curling toward the customer, a bloom of rust
  charcoal_basket  a low woven basket of binchotan sticks, iron fire tongs laid across it
  tray             the brew spot: a negoro tray, red lacquer worn through to black where cups sit,
                   a gold crest in one corner, the woven rattan coaster the cup goes on
  suribachi        a stoneware grinding bowl: amber glaze on the rim, comb ridges inside fanning
                   from the centre, ground matcha in the bottom, a sansho-wood pestle leaning out
  board_knife      a thick hinoki board, a heap of fresh leaves, chopped bits, a nakiri knife
  scale            a brass beam balance: a pan of leaves, a pan with stacked weights, chains,
                   the pointer; a box of graduated weights beside it
  whisk_stand      a chasen on its celadon kusenaoshi: fine bamboo tines curling inward
  fukusa_scoop     a folded silk fukusa, the chashaku on it, a black natsume with gold maki-e
  far_row          along the far edge: a washi-wrapped tin, a tall red tin with a brass band,
                   a kraft packet tied with twine, a basket of dried flowers, a kiri-wood box
  ledger           the brewing ledger lying open at your right hand: leather boards, cockled pages
                   of runes and sketches, a pressed leaf, a ribbon, a brush
"""
import math
import numpy as np

import brew_station_kit as K
from brew_station_kit import W, H, F, YC, Yh, proj, BAYER4
import woodgrain as WG

H0 = K.COUNTER_H
SPOTS = {}          # anchors and hot spots, filled in as props are placed


def finish(layer, g, rgba, outline=True, emit=None):
    g, rgba = K.pad_box(g, rgba, 1)
    if emit is not None:
        e = np.zeros(rgba.shape[:2])
        e[1:-1, 1:-1] = emit
        emit = e
    out = K.outline_into(g, rgba) if outline else rgba
    K.g_place(layer, g, out, emit=emit)
    return g, out


def at(g, X, Y, Z):
    """screen point of a world point, relative to g's box"""
    x, y = proj(X, Y, Z)
    return x - g['x0'], y - g['y0']


def visible(g, X, Y, Z, tol=0.012, mats=None):
    x, y = at(g, X, Y, Z)
    ix, iy = int(math.floor(x)), int(math.floor(y))
    if not (0 <= iy < g['h'] and 0 <= ix < g['w']) or not g['hit'][iy, ix]:
        return None
    if mats is not None and g['mat'][iy, ix] not in mats:
        return None
    if abs(g['z'][iy, ix] - K.depth(X, Y, Z)) > tol:
        return None
    return ix, iy


def on_top(layer, x, y):
    """is the bare counter top what shows at this pixel?"""
    x, y = int(x), int(y)
    return 0 <= x < W and 0 <= y < H and layer.kind[y, x] == 1 and abs(layer.p[y, x, 1] - YC) < 0.002


def shift_sel(rgba, sel, n):
    for (y, x) in zip(*np.nonzero(sel)):
        K.step_px(rgba, y, x, n)


def put_ramp(rgba, sel, ramp_name, idx):
    pal = np.array(K.ramp(ramp_name), np.uint8)
    idx = np.clip(idx, 0, len(pal) - 1)
    rgba[sel, :3] = pal[idx[sel]] if np.ndim(idx) else pal[idx]
    rgba[sel, 3] = 255


# ================================================================ brazier + tetsubin
BRZ = dict(x=-0.215, z=1.165, r0=0.104, r1=0.112, h=0.158)


def brazier_kettle(layer, rng):
    b = BRZ
    X, Z = b['x'], b['z']
    S = K.Sculpt()
    tile_h = 0.016
    h_b = H0 + tile_h
    # slate tile under it
    S.box((X + 0.01, Yh(H0 + tile_h / 2), Z - 0.01), (0.15, tile_h / 2, 0.125), rot=K.rot_y(0.08), rnd=0.003, mat=9)
    # the clay body, its lip and two iron bands
    S.upright_cone((X, Yh(h_b), Z), b['r0'], b['r1'], b['h'], rnd=0.006, mat=1)
    S.cut('upright_cyl', (X, Yh(h_b + 0.05), Z), b['r1'] - 0.016, 0.3, mat=2)
    S.tor((X, Yh(h_b + b['h'] - 0.004), Z), b['r1'] - 0.008, 0.009, mat=3)
    S.upright_cyl((X, Yh(h_b + 0.112), Z), b['r1'] * 0.995 + 0.003, 0.012, mat=4)
    S.upright_cyl((X, Yh(h_b + 0.016), Z), b['r0'] + 0.003, 0.01, mat=4)
    # draught door: an opening facing you, its sliding iron door pushed to the right
    S.box((X - 0.006, Yh(h_b + 0.058), Z - b['r0']), (0.034, 0.024, 0.04), mat=2, op=K.SUB)
    S.box((X + 0.05, Yh(h_b + 0.058), Z - b['r0'] - 0.006), (0.03, 0.028, 0.004), rot=K.rot_y(0.42), rnd=0.002, mat=5)
    S.cap((X + 0.034, Yh(h_b + 0.058), Z - b['r0'] - 0.02), (X + 0.034, Yh(h_b + 0.058), Z - b['r0'] - 0.01), 0.004, mat=4)
    # trivet prongs on the rim
    for k in range(3):
        a = k * 2 * math.pi / 3 + 1.0
        S.box((X + (b['r1'] - 0.03) * math.cos(a), Yh(h_b + b['h'] + 0.006), Z + (b['r1'] - 0.03) * math.sin(a)),
              (0.012, 0.01, 0.007), rot=K.rot_y(-a), rnd=0.003, mat=3)
    # ---- the kettle (its own object: its flat-bottom cut must not carve the brazier)
    S.group()
    kb = h_b + b['h'] + 0.008
    kX, kZ = X + 0.004, Z + 0.004
    S.ell((kX, Yh(kb + 0.052), kZ), (0.098, 0.072, 0.098), mat=6)
    S.cut('box', (kX, Yh(kb - 0.06), kZ), (0.2, 0.06, 0.2), mat=0)
    S.upright_cyl((kX, Yh(kb + 0.106), kZ), 0.05, 0.016, rnd=0.004, mat=6)          # the collar
    S.upright_cyl((kX, Yh(kb + 0.118), kZ), 0.046, 0.006, rnd=0.003, mat=7)         # lid rim
    S.ell((kX, Yh(kb + 0.124), kZ), (0.042, 0.011, 0.042), mat=7)                    # lid dome
    S.cap((kX, Yh(kb + 0.13), kZ), (kX, Yh(kb + 0.142), kZ), 0.006, 0.005, mat=7)   # knob stem
    S.ell((kX, Yh(kb + 0.147), kZ), (0.011, 0.009, 0.011), mat=7)                    # bud
    # spout: from the shoulder toward the customer and right, curling up at the lip
    sp = [(kX + 0.07, Yh(kb + 0.05), kZ + 0.05), (kX + 0.1, Yh(kb + 0.07), kZ + 0.075),
          (kX + 0.118, Yh(kb + 0.098), kZ + 0.09), (kX + 0.124, Yh(kb + 0.112), kZ + 0.095)]
    S.cap(sp[0], sp[1], 0.019, 0.013, k=0.012, mat=6)
    S.cap(sp[1], sp[2], 0.013, 0.0095, mat=6)
    S.cap(sp[2], sp[3], 0.0095, 0.009, mat=6)
    S.cap((sp[3][0], sp[3][1] - 0.004, sp[3][2]), (sp[3][0] + 0.002, sp[3][1] - 0.012, sp[3][2] + 0.002), 0.006, mat=8,
          op=K.SUB)
    # lugs on the shoulder, rings, and the bail
    lug_y = kb + 0.1
    for s in (-1, 1):
        S.box((kX + s * 0.074, Yh(lug_y - 0.004), kZ - 0.004), (0.01, 0.01, 0.008), rnd=0.003, mat=6)
        S.tor((kX + s * 0.08, Yh(lug_y + 0.006), kZ - 0.004), 0.009, 0.0028, rot=K.rot_z(math.pi / 2), mat=7)
    n = 18
    bail = []
    for i in range(n + 1):
        a = math.pi * i / n
        bail.append((kX - 0.082 * math.cos(a), Yh(lug_y + 0.012 + 0.108 * math.sin(a) ** 0.85), kZ + 0.012 - 0.01 * math.sin(a)))
    for i in range(n):
        wrap = 4 <= i < n - 4
        S.cap(bail[i], bail[i + 1], 0.0078 if wrap else 0.0058, mat=10 if wrap else 7)
    g = S.trace((X, Yh(H0 + 0.2), Z), 0.27, steps=200)
    mats = {1: dict(ramp='clay', amb=0.26, kd=0.95, lo=0.08, hi=1.05, rim=0.18),
            2: dict(ramp='coal', amb=0.0, kd=0.35, lo=0.0, hi=1.0),
            3: dict(ramp='clay', amb=0.35, kd=0.85, lift=1),
            4: dict(ramp='iron', amb=0.22, kd=0.95, spec=0.06, spec_pow=30, lift=1),
            5: dict(ramp='iron', amb=0.2, kd=0.9, lift=1),
            6: dict(ramp='iron', amb=0.16, kd=0.95, spec=0.06, spec_pow=30, spec_steps=3, rim=0.32, lo=0.04, hi=0.98),
            7: dict(ramp='iron', amb=0.16, kd=0.95, spec=0.06, spec_pow=40, spec_steps=3, rim=0.2, lift=0),
            8: dict(ramp='coal', amb=0.0, kd=0.2),
            9: dict(ramp='granite', amb=0.25, kd=0.75, lift=0),
            10: dict(ramp='bamboo', amb=0.22, kd=0.95, lo=0.05)}
    rgba, idx, v = K.style(g, mats)
    P, mat = g['p'], g['mat']
    yy, xx = np.mgrid[0:g['h'], 0:g['w']]
    # clay: pitting, a hairline crack, soot under the lip, the chipped lip
    clay = mat == 1
    pit = clay & (K.hash2(xx + g['x0'], yy + g['y0'], 3.0) > 0.93)
    shift_sel(rgba, pit, -1)
    hgt = K.EYE - P[..., 1]
    ang = np.arctan2(P[..., 2] - Z, P[..., 0] - X)
    soot = clay & (hgt > h_b + b['h'] - 0.03 + (WG.noise2(ang * 6, hgt * 30, 1.0) - 0.5) * 0.03)
    shift_sel(rgba, soot, -1)
    soot2 = clay & (hgt > h_b + b['h'] - 0.015) & ((xx + yy) % 2 == 0)
    shift_sel(rgba, soot2, -1)
    # the crack: down the front-left of the body
    pts = []
    for k in range(18):
        hh = h_b + b['h'] - 0.012 - k * 0.0055
        aa = -2.1 + 0.05 * math.sin(k * 1.3)
        rr = b['r0'] + (b['r1'] - b['r0']) * (hh - h_b) / b['h']
        pts.append(at(g, X + rr * math.cos(aa), Yh(hh), Z + rr * math.sin(aa)))
    K.stroke(rgba, pts, lambda x, y: K.AP.darker(tuple(int(c) for c in rgba[y, x, :3]), 2)
             if 0 <= y < g['h'] and 0 <= x < g['w'] and mat[y, x] == 1 else None)
    # stamped maker's mark on the front, below the band
    mx_, my_ = at(g, X - 0.05, Yh(h_b + 0.096), Z - 0.09)
    for (dx, dy) in ((0, 0), (1, 0), (2, 0), (0, 1), (2, 1), (0, 2), (1, 2), (2, 2), (1, 1)):
        if (dx, dy) != (1, 1):
            K.step_px(rgba, int(my_) + dy, int(mx_) + dx, -2)
    # iron bands: rust on the lower band, rivets
    band = mat == 4
    rus = band & (WG.noise2(ang * 5, hgt * 80, 2.0) > 0.62)
    put_ramp(rgba, rus, 'rust', np.clip(idx - 1, 0, 4))
    for a in np.linspace(-2.6, -0.4, 6):
        for hh in (h_b + 0.112, h_b + 0.016):
            p = visible(g, X + (b['r1'] + 0.003) * math.cos(a), Yh(hh), Z + (b['r1'] + 0.003) * math.sin(a), tol=0.02)
            if p:
                K.put(rgba, p[1], p[0], 'iron5')
                K.put(rgba, p[1] + 1, p[0], 'iron1')
    # slate tile: cleft layers and a chipped corner
    sl = mat == 9
    lay = sl & (np.abs(np.sin((P[..., 0] * 0.7 + P[..., 2]) * 160)) > 0.93)
    shift_sel(rgba, lay, -1)
    shift_sel(rgba, sl & (K.hash2(xx, yy, 6.0) > 0.95), 1)
    # ---- the kettle's arare: rows of beads over the shoulder and round the belly
    kmat = (mat == 6)
    for row in range(7):
        hh = kb + 0.03 + row * 0.0118
        t = (hh - (kb + 0.052)) / 0.072
        if abs(t) >= 1:
            continue
        rr = 0.098 * math.sqrt(1 - t * t) + 0.0012
        nbead = int(2 * math.pi * rr / 0.0125)
        off = (row % 2) * 0.5
        for j in range(nbead):
            a = 2 * math.pi * (j + off) / nbead
            bx, bz = kX + rr * math.cos(a), kZ + rr * math.sin(a)
            p = visible(g, bx, Yh(hh), bz, tol=0.012, mats=(6,))
            if not p:
                continue
            x, y = p
            # facing: is this part of the body facing the key light?
            nrm = np.array([math.cos(a), -t * 0.8, math.sin(a)])
            lit = float(-(nrm / np.linalg.norm(nrm)) @ K.KEY)
            K.step_px(rgba, y, x, 3 if lit > 0.45 else 2)
            if lit > 0.2:
                K.step_px(rgba, y + 1, x + 1, -2)
            else:
                K.step_px(rgba, y + 1, x, -2)
    # the lid: a ring of fine beads round the dome, the bud knob in bronze
    for j in range(16):
        a = 2 * math.pi * j / 16
        p = visible(g, kX + 0.03 * math.cos(a), Yh(kb + 0.127), kZ + 0.03 * math.sin(a), tol=0.012, mats=(7,))
        if p:
            K.step_px(rgba, p[1], p[0], 1)
    bud = (mat == 7) & (hgt > kb + 0.138)
    put_ramp(rgba, bud, 'copper', np.clip(idx - 1, 0, 4))
    # rust blooms: under the spout and on the belly's lower edge
    rbl = kmat & (((P[..., 0] - (kX + 0.07)) ** 2 + (hgt - (kb + 0.03)) ** 2 + (P[..., 2] - (kZ + 0.02)) ** 2 < 0.03 ** 2) |
                  (hgt < kb + 0.012)) & (WG.noise2(ang * 9, hgt * 120, 4.0) > 0.45)
    put_ramp(rgba, rbl, 'rust', np.clip(idx - 1, 0, 3))
    # rattan wrap on the bail: diagonal turns
    rat = mat == 10
    s_al = P[..., 0] * 260 + hgt * 160
    put_ramp(rgba, rat & ((np.floor(s_al) % 3) == 0), 'bamboo', np.clip(idx - 2, 0, 5))
    # the spout's mouth
    tip = at(g, sp[3][0] + 0.001, sp[3][1] - 0.008, sp[3][2])
    K.put(rgba, int(tip[1]), int(tip[0]), 'coal0')
    g, out = finish(layer, g, rgba)
    # the coal-dark inside of the brazier as it shows on screen (draught door + the gap under the kettle)
    ys, xs = np.nonzero(g['hit'] & (g['mat'] == 2))
    SPOTS['brazier_inner_px'] = [(int(x + g['x0']), int(y + g['y0']), float(g['z'][y, x])) for y, x in zip(ys, xs)]
    SPOTS['kettle_spout'] = proj(sp[3][0] + 0.002, sp[3][1] - 0.012, sp[3][2])
    SPOTS['kettle_lid'] = proj(kX, Yh(kb + 0.15), kZ)
    SPOTS['brazier_door'] = proj(X - 0.006, Yh(h_b + 0.058), Z - b['r0'])
    SPOTS['brazier_door_w'] = (X - 0.006, Yh(h_b + 0.058), Z - b['r0'])
    SPOTS['brazier_top'] = proj(X, Yh(h_b + b['h']), Z)
    SPOTS['kettle_base'] = (kX, kb, kZ)
    return g


# ================================================================ charcoal basket + tongs
SUMI = dict(x=-0.298, z=0.805, w=0.12, d=0.10, hh=0.032)


def _kiku(rgba, sel, ox, oy, r, idx, spokes=9, seed=0.0):
    """chrysanthemum charcoal end: a silvery face split by radial cracks, an ash rim, a dark pith"""
    rr = np.hypot(ox, oy) / r
    th = np.arctan2(oy, ox) + seed
    fr = (th / (2 * math.pi) * spokes) % 1
    crack = (np.abs(fr - 0.5) > 0.4) & (rr > 0.22) & (rr < 0.9)
    lit = np.clip(np.round((oy / r) * -1.2 + (ox / r) * -0.6), -1, 1).astype(int)
    fg = np.array(K.ramp('fgrey'), np.uint8)
    base = np.clip(1 + lit, 0, 2)
    base = np.where(rr > 0.84, 2 + (lit > 0), base)
    base = np.where(crack, 0, base)
    base = np.where(rr < 0.16, 0, base)
    rgba[sel, :3] = fg[base[sel]]
    rgba[sel, 3] = 255


def charcoal_basket(layer, rng):
    """A square sumitori: woven bamboo with a bound rim, three short kiku-zumi stood on end (their
    chrysanthemum cracks to the sky), two long sticks laid along the front, iron hibashi across."""
    c = SUMI
    X, Z, w, d, hh = c['x'], c['z'], c['w'], c['d'], c['hh']
    S = K.Sculpt()
    R = K.rot_y(0.06)
    S.box((X, Yh(H0 + hh / 2), Z), (w / 2, hh / 2, d / 2), rot=R, rnd=0.006, mat=1)
    S.box((X, Yh(H0 + hh / 2 + 0.006), Z), (w / 2 - 0.007, hh / 2, d / 2 - 0.007), rot=R, rnd=0.004, mat=1, op=K.SUB)
    # bound rim: four rods along the top edges
    ex, ez = R @ np.array([w / 2 - 0.0035, 0, 0]), R @ np.array([0, 0, d / 2 - 0.0035])
    corners = [(X - ex[0] - ez[0], Z - ex[2] - ez[2]), (X + ex[0] - ez[0], Z + ex[2] - ez[2]),
               (X + ex[0] + ez[0], Z + ex[2] + ez[2]), (X - ex[0] + ez[0], Z - ex[2] + ez[2])]
    for k in range(4):
        a, b = corners[k], corners[(k + 1) % 4]
        S.cap((a[0], Yh(H0 + hh), a[1]), (b[0], Yh(H0 + hh), b[1]), 0.0042, mat=2)
    S.group()
    # three short pieces standing on end at the back, two long ones lying along the front
    stand = []
    for k, (dx, dz, r, ht) in enumerate(((-0.036, 0.018, 0.0175, 0.052), (0.0, 0.022, 0.016, 0.046), (0.035, 0.016, 0.0185, 0.05))):
        cx, cz = X + dx, Z + dz
        pid = S.upright_cyl((cx, Yh(H0 + 0.006), cz), r, ht, rnd=0.002, mat=3)
        stand.append((pid, cx, cz, r, H0 + 0.006 + ht))
    lie = []
    for k, (dx, r, lift) in enumerate(((-0.02, 0.0135, 0.0), (0.012, 0.0125, 0.0), (-0.004, 0.012, 0.022))):
        cx = X + dx
        cy = H0 + 0.006 + r + lift
        pid = S.cyl((cx, Yh(cy), Z - 0.012), r, 0.04, rot=K.rot_x(math.pi / 2) @ K.rot_z(0.02 * k), rnd=0.002, mat=3)
        lie.append((pid, cx, Yh(cy), r, Z - 0.052))
    # hibashi: two iron chopsticks joined by a ring, laid across the rim and out over the counter
    S.group()
    t0 = (X - 0.11, Yh(H0 + 0.003), Z - 0.075)
    t1 = (X + 0.07, Yh(H0 + hh + 0.006), Z + 0.012)
    S.cap(t0, t1, 0.0032, 0.0026, mat=4)
    S.cap((t0[0] + 0.004, t0[1], t0[2] + 0.01), (t1[0] + 0.004, t1[1], t1[2] + 0.012), 0.0032, 0.0026, mat=4)
    S.tor((X - 0.115, Yh(H0 + 0.004), Z - 0.071), 0.0085, 0.0024, rot=K.rot_x(0.2), mat=5)
    g = S.trace((X - 0.01, Yh(H0 + 0.035), Z - 0.01), 0.17, steps=180)
    mats = {1: dict(ramp='bamboo', amb=0.24, kd=0.9, lo=0.02, hi=1.02),
            2: dict(ramp='bamboo', amb=0.3, kd=0.95, spec=0.06, spec_pow=24, spec_steps=1, lift=0),
            3: dict(ramp='coal', amb=0.18, kd=1.0, spec=0.1, spec_pow=16, spec_steps=1),
            4: dict(ramp='iron', amb=0.22, kd=1.0, spec=0.12, spec_pow=18, spec_steps=2, lift=1),
            5: dict(ramp='brass', amb=0.25, kd=0.9, spec=0.2, spec_pow=12, spec_steps=1)}
    rgba, idx, v = K.style(g, mats)
    P, mat, nrm, pid = g['p'], g['mat'], g['n'], g['pid']
    hgt = K.EYE - P[..., 1]
    Ri = R.T
    loc = (P - np.array([X, 0, Z])) @ Ri.T
    lx, lz = loc[..., 0], loc[..., 2]
    bas = mat == 1
    # weave: flat weavers running round, stakes every 13 mm, over-under; the inside darker
    along = np.where(np.abs(np.abs(lz) - d / 2) < 0.004, lx, lz)
    rowf = (hgt - H0) / 0.0068
    colf = along / 0.013
    over = ((np.floor(rowf) + np.floor(colf)) % 2) == 0
    gap = (rowf % 1) < 0.2
    stake = (np.abs((colf % 1) - 0.5) < 0.12) & ~over
    put_ramp(rgba, bas & over & ~gap, 'bamboo', np.clip(idx + 1, 0, 5))
    put_ramp(rgba, bas & (gap | stake), 'bamboo', np.clip(idx - 2, 0, 5))
    inside = bas & (hgt < H0 + hh - 0.003) & (nrm[..., 1] > -0.5) & (np.abs(lx) < w / 2 - 0.005) & (np.abs(lz) < d / 2 - 0.005)
    shift_sel(rgba, inside, -1)
    # rim binding: diagonal wraps of cane
    rim = mat == 2
    wrap = (np.floor((lx + lz + hgt * 0.5) / 0.0045) % 2) == 0
    put_ramp(rgba, rim & wrap, 'bamboo', np.clip(idx - 1, 0, 5))
    # standing pieces: kiku ends on top; bark-like lengthwise cracks with a silver sheen on the sides
    ch = mat == 3
    for (p_, cx, cz, r, top) in stand:
        sel = ch & (pid == p_) & (nrm[..., 1] < -0.75)
        _kiku(rgba, sel, P[..., 0] - cx, P[..., 2] - cz, r, idx, seed=p_ * 0.7)
        side = ch & (pid == p_) & ~sel
        th = np.arctan2(P[..., 2] - cz, P[..., 0] - cx)
        lines = side & (np.abs(((th / (2 * math.pi) * 14 + p_ * 0.3) % 1) - 0.5) > 0.42)
        shift_sel(rgba, lines, -1)
        sheen = side & ~lines & (idx >= 2) & ((np.floor(hgt / 0.006) + np.floor(th * 4)) % 3 == 0)
        put_ramp(rgba, sheen, 'fgrey', np.clip(idx, 0, 2))
    for (p_, cx, cy, r, zf) in lie:
        sel = ch & (pid == p_) & (nrm[..., 2] < -0.75)
        _kiku(rgba, sel, P[..., 0] - cx, P[..., 1] - cy, r, idx, spokes=8, seed=p_)
        side = ch & (pid == p_) & ~sel
        th = np.arctan2(P[..., 1] - cy, P[..., 0] - cx)
        lines = side & (np.abs(((th / (2 * math.pi) * 12 + p_ * 0.3) % 1) - 0.5) > 0.42)
        shift_sel(rgba, lines, -1)
        sheen = side & ~lines & (nrm[..., 1] < -0.4) & (K.hash2(np.floor(P[..., 2] / 0.006), np.floor(th * 3), p_) > 0.6)
        put_ramp(rgba, sheen, 'fgrey', 2)
    # white ash dust in the bottom of the basket
    ash = inside & (K.hash2(lx * 3e3, lz * 3e3, 4.0) > 0.86)
    put_ramp(rgba, ash, 'fgrey', 3)
    g, out = finish(layer, g, rgba)
    return g


# ================================================================ the tray (brew spot)
TRAY = dict(x=0.05, z=0.91, w=0.30, d=0.22, rim=0.022)


def tray(layer, rng):
    t = TRAY
    X, Z = t['x'], t['z']
    S = K.Sculpt()
    rot = K.rot_y(-0.03)
    S.box((X, Yh(H0 + t['rim'] / 2), Z), (t['w'] / 2, t['rim'] / 2, t['d'] / 2), rot=rot, rnd=0.008, mat=1)
    S.box((X, Yh(H0 + t['rim'] / 2 + 0.006), Z), (t['w'] / 2 - 0.012, t['rim'] / 2, t['d'] / 2 - 0.012), rot=rot,
          rnd=0.01, mat=2, op=K.SUB)
    # the woven rattan coaster in the middle
    S.upright_cyl((X, Yh(H0 + 0.006), Z), 0.058, 0.004, rnd=0.002, mat=3)
    g = S.trace((X, Yh(H0 + 0.01), Z), 0.22, steps=160)
    mats = {1: dict(ramp='shu', amb=0.3, kd=0.85, spec=0.05, spec_pow=26, spec_steps=2, lift=0),
            2: dict(ramp='shu', amb=0.38, kd=0.7, spec=0.03, spec_pow=40, spec_steps=1, lift=-1),
            3: dict(ramp='bamboo', amb=0.3, kd=0.85)}
    rgba, idx, v = K.style(g, mats)
    P, mat = g['p'], g['mat']
    lx = P[..., 0] - X
    lz = P[..., 2] - Z
    hgt = K.EYE - P[..., 1]
    # negoro: the red worn through to the black under-coat on the rim top and where cups have sat
    lac = (mat == 1) | (mat == 2)
    wn = WG.noise2(lx * 90, lz * 90, 3.0) + 0.5 * WG.noise2(lx * 260, lz * 260, 5.0)
    rimtop = (mat == 1) & (hgt > H0 + t['rim'] - 0.004)
    # (negoro: the black under-coat shows only where hands and cups have rubbed - the rim's
    # corners and two faint rings on the floor)
    corner = (np.abs(np.abs(lx) - (t['w'] / 2 - 0.006)) < 0.012) & (np.abs(np.abs(lz) - (t['d'] / 2 - 0.006)) < 0.03)
    worn = lac & rimtop & (wn > 0.95) & corner
    put_ramp(rgba, worn, 'lacq', np.clip(idx, 1, 4))
    thin = lac & rimtop & (wn > 0.82) & ~worn
    put_ramp(rgba, thin, 'shu', np.clip(idx - 1, 0, 5))
    # a gold crest in the near-left corner: a little tea-leaf in maki-e
    cx, cy = at(g, X - 0.1, Yh(H0 + 0.006), Z - 0.06)
    for (dx, dy, c) in ((0, 0, 'gold3'), (1, 0, 'gold4'), (2, -1, 'gold3'), (-1, 1, 'gold2'), (1, 1, 'gold2'), (2, 0, 'gold2'),
                        (3, -1, 'gold1')):
        K.put(rgba, int(cy) + dy, int(cx) + dx, c)
    # coaster: concentric coil of rattan
    co = mat == 3
    rr = np.hypot(lx, lz)
    ring = co & ((np.floor(rr / 0.0065) % 2) == 0)
    put_ramp(rgba, ring, 'bamboo', np.clip(idx - 1, 0, 5))
    tie = co & (np.abs(((np.arctan2(lz, lx) + math.pi) / (2 * math.pi) * 10) % 1 - 0.5) < 0.08)
    put_ramp(rgba, tie, 'bamboo', np.clip(idx + 1, 0, 5))
    g, out = finish(layer, g, rgba)
    SPOTS['brew_spot'] = proj(X, Yh(H0 + 0.01), Z)
    corners = [proj(X + sx * t['w'] / 2, YC, Z + sz * t['d'] / 2) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    SPOTS['brew_tray_box'] = (int(min(c[0] for c in corners)), int(min(c[1] for c in corners)),
                              int(max(c[0] for c in corners) - min(c[0] for c in corners)),
                              int(max(c[1] for c in corners) - min(c[1] for c in corners)))
    return g


# ================================================================ suribachi + pestle
def suribachi(layer, rng):
    X, Z = -0.15, 0.755
    S = K.Sculpt()
    r_top, r_bot, hh = 0.082, 0.042, 0.062
    S.upright_cone((X, Yh(H0), Z), r_bot, r_top, hh, rnd=0.005, mat=1)
    S.cut('ell', (X, Yh(H0 + hh + 0.004), Z), (r_top - 0.009, hh - 0.01, r_top - 0.009), mat=2)
    S.tor((X, Yh(H0 + hh - 0.002), Z), r_top - 0.004, 0.0062, mat=3)
    S.upright_cyl((X, Yh(H0), Z), r_bot - 0.004, 0.005, mat=1)
    # matcha in the bottom
    S.ell((X + 0.004, Yh(H0 + 0.014), Z + 0.004), (0.036, 0.008, 0.036), mat=4)
    # the pestle leaning on the rim, out toward you and left
    p0 = (X - 0.008, Yh(H0 + 0.018), Z + 0.016)
    p1 = (X + 0.118, Yh(H0 + 0.098), Z - 0.052)
    S.cap(p0, p1, 0.0095, 0.0112, mat=5)
    g = S.trace((X - 0.02, Yh(H0 + 0.05), Z), 0.17, steps=170)
    mats = {1: dict(ramp='stoneware', amb=0.25, kd=0.9, rim=0.15), 2: dict(ramp='stoneware', amb=0.35, kd=0.7, lift=-1),
            3: dict(ramp='roast', amb=0.25, kd=0.9, spec=0.08, spec_pow=26, spec_steps=2, lift=1),
            4: dict(ramp='matcha', amb=0.35, kd=0.75, wrap=0.4),
            5: dict(ramp='hinoki', amb=0.3, kd=0.9, lift=-1, rim=0.1)}
    rgba, idx, v = K.style(g, mats)
    P, mat = g['p'], g['mat']
    lx, lz = P[..., 0] - X, P[..., 2] - Z
    hgt = K.EYE - P[..., 1]
    ang = np.arctan2(lz, lx)
    # comb ridges inside: groups of fine grooves fanning from the centre
    ins = mat == 2
    grp = np.floor((ang + math.pi) / (2 * math.pi) * 9)
    fan = ((ang + math.pi) / (2 * math.pi) * 9 - grp)
    rad = np.hypot(lx, lz)
    groove = ins & (np.abs(((fan * 5) % 1) - 0.5) < 0.14) & (fan > 0.1) & (fan < 0.9) & (rad > 0.022)
    shift_sel(rgba, groove, -1)
    # the amber glaze runs down from the rim inside and out
    run = ((mat == 1) | ins) & (hgt > H0 + hh - 0.014 - np.abs(np.sin(ang * 7)) * 0.012)
    put_ramp(rgba, run & ~(mat == 3), 'roast', np.clip(idx, 0, 4))
    # matcha: powder, a few clumps, and a dusting on the ridges
    mt = mat == 4
    shift_sel(rgba, mt & (K.hash2(lx * 1e3, lz * 1e3, 1.0) > 0.85), 1)
    dust = ins & (np.hypot(lx, lz) < 0.05) & (K.hash2(lx * 2e3, lz * 2e3, 2.0) > 0.7)
    put_ramp(rgba, dust, 'matcha', np.clip(idx, 0, 4))
    # pestle: sansho wood with bark knobs, the business end stained green
    pe = mat == 5
    s_along = np.hypot(P[..., 0] - p0[0], P[..., 2] - p0[2])
    bark = pe & (WG.noise2(s_along * 90, (P[..., 1] - p0[1]) * 400, 6.0) > 0.52) & (s_along > 0.03)
    put_ramp(rgba, bark, 'bark', np.clip(idx, 0, 5))
    knob = bark & (K.hash2(np.floor(s_along / 0.012), 1.0, 2.0) > 0.6) & \
        (np.abs((s_along / 0.012) % 1 - 0.5) < 0.18)
    shift_sel(rgba, knob, -1)
    green = pe & (s_along < 0.02)
    put_ramp(rgba, green, 'matcha', np.clip(idx - 1, 0, 4))
    g, out = finish(layer, g, rgba)
    # spilled matcha on the counter round its foot
    a = layer.rgba
    for k in range(40):
        rr = rng.uniform(0.07, 0.11)
        aa = rng.uniform(-0.3, 1.9)
        x, y = proj(X + rr * math.cos(aa), YC, Z - rr * math.sin(aa) * 0.6)
        if on_top(layer, x, y):
            K.put(a, int(y), int(x), 'matcha1' if k % 3 else 'matcha2')
    return g


# ================================================================ cutting board, leaves, knife
BOARD = dict(x=0.42, z=1.08, w=0.34, d=0.21, t=0.03, rot=0.12)


def _leaf_points(rng, n, X, Z, rx, rz, top):
    out = []
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi)
        r = math.sqrt(rng.uniform(0, 1))
        x, z = X + rx * r * math.cos(a), Z + rz * r * math.sin(a)
        hgt = top + 0.028 * (1 - r * r) + rng.uniform(-0.003, 0.003)
        out.append((x, z, hgt, rng.uniform(0, math.pi), rng.uniform(0.022, 0.034)))
    return out


def board_knife(layer, rng):
    b = BOARD
    X, Z = b['x'], b['z']
    S = K.Sculpt()
    rot = K.rot_y(b['rot'])
    S.box((X, Yh(H0 + b['t'] / 2), Z), (b['w'] / 2, b['t'] / 2, b['d'] / 2), rot=rot, rnd=0.004, mat=1)
    top = H0 + b['t']
    # the heap of fresh leaves, toward the back-left of the board
    lX, lZ = X - 0.05, Z + 0.035
    leaves = _leaf_points(rng, 46, lX, lZ, 0.075, 0.055, top)
    for (x, z, hgt, a, L) in leaves:
        R = K.rot_y(a) @ K.rot_z(rng.uniform(-0.35, 0.35)) @ K.rot_x(rng.uniform(-0.3, 0.3))
        S.ell((x, Yh(hgt), z), (L / 2, 0.0024, L / 3.6), rot=R, mat=2)
    # chopped bits strewn to the right
    for k in range(12):
        x = X + rng.uniform(0.02, 0.12)
        z = Z + rng.uniform(-0.07, 0.06)
        S.ell((x, Yh(top + 0.002), z), (0.005, 0.002, 0.0035), rot=K.rot_y(rng.uniform(0, 3)), mat=3)
    # the nakiri: a rectangular blade lying flat, handle toward you-right
    kr = K.rot_y(b['rot'] + 0.55)
    kc = (X + 0.06, Yh(top + 0.003), Z - 0.04)
    d = kr @ np.array([1.0, 0, 0])
    S.box(kc, (0.075, 0.0016, 0.022), rot=kr, rnd=0.0008, mat=4)
    hc = (kc[0] + d[0] * 0.13, Yh(top + 0.009), kc[2] + d[2] * 0.13)
    S.cap((kc[0] + d[0] * 0.078, Yh(top + 0.009), kc[2] + d[2] * 0.078), (kc[0] + d[0] * 0.088, Yh(top + 0.009), kc[2] + d[2] * 0.088),
          0.0085, mat=5)
    S.cap((kc[0] + d[0] * 0.09, Yh(top + 0.009), kc[2] + d[2] * 0.09), (kc[0] + d[0] * 0.19, Yh(top + 0.009), kc[2] + d[2] * 0.19),
          0.0085, 0.0095, mat=6)
    g = S.trace((X, Yh(top), Z), 0.25, steps=180)
    mats = {1: dict(ramp='hinoki', amb=0.32, kd=0.85, rim=0.1),
            2: dict(ramp='tealeaf', amb=0.34, kd=0.95, wrap=0.35, lo=0.0, hi=1.0, lift=1),
            3: dict(ramp='tealeaf', amb=0.3, kd=0.9, lift=1),
            4: dict(ramp='fgrey', amb=0.3, kd=0.8, spec=0.25, spec_pow=8, spec_steps=2, lift=1),
            5: dict(ramp='lacq', amb=0.2, kd=0.9, spec=0.1, spec_steps=2),
            6: dict(ramp='hinoki', amb=0.25, kd=0.9, lift=-1)}
    rgba, idx, v = K.style(g, mats)
    P, mat = g['p'], g['mat']
    R = rot.T
    loc = (P - np.array([X, 0, Z])) @ rot          # board-local x (along w), z (along d)
    lxb, lzb = loc[..., 0], loc[..., 2]
    hgt = K.EYE - P[..., 1]
    # end grain on the board's edges, long grain on its top, knife scores
    bd = mat == 1
    # long hinoki grain: soft streaks running along the board, a darker latewood line here and there
    gl = WG.noise2(lxb * 30 + 4, lzb * 260 + 9, 3.0) - 0.5
    late = np.abs(((lzb * 140 + WG.noise2(lxb * 12, lzb * 40, 4.0) * 2.0) % 1) - 0.5) < 0.06
    put_ramp(rgba, bd & (hgt > top - 0.002), 'hinoki', np.clip(idx + np.round(gl * 1.2).astype(int) - late, 0, 5))
    side = bd & (hgt <= top - 0.002)
    endg = side & (np.abs(np.sin(np.hypot(lxb - 0.3, hgt - H0 + 0.02) * 900)) > 0.85)
    shift_sel(rgba, endg, -1)
    # knife scores: short straight cuts across the grain near the leaves
    sc = np.zeros_like(bd)
    for k in range(14):
        cx_, cz_ = rng.uniform(-0.12, 0.08), rng.uniform(-0.07, 0.07)
        a_ = rng.uniform(-0.5, 0.5) + math.pi / 2
        L_ = rng.uniform(0.02, 0.05)
        dd = np.abs((lxb - cx_) * math.sin(a_) - (lzb - cz_) * math.cos(a_))
        aa = np.abs((lxb - cx_) * math.cos(a_) + (lzb - cz_) * math.sin(a_))
        sc |= (dd < 0.0011) & (aa < L_ / 2)
    shift_sel(rgba, bd & (hgt > top - 0.002) & sc, -1)
    stain = bd & (hgt > top - 0.002) & (np.hypot(lxb + 0.05, lzb - 0.03) < 0.09) & (WG.noise2(lxb * 80, lzb * 80, 2.0) > 0.55)
    put_ramp(rgba, stain, 'hinoki', np.clip(idx - 1, 0, 5))
    # the leaves: a midrib and veins on each, serrated edge darker
    lv = mat == 2
    pid = g['pid']
    for k in np.unique(pid[lv]):
        sel = lv & (pid == k)
        if sel.sum() < 4:
            continue
        ys, xs = np.nonzero(sel)
        cy, cx = ys.mean(), xs.mean()
        # the midrib: along the leaf's long axis (principal component)
        cov = np.cov(np.vstack([xs - cx, ys - cy]))
        ev, evec = np.linalg.eigh(cov)
        ax = evec[:, 1]
        L = math.sqrt(max(ev[1], 0.1)) * 1.7
        for s in np.linspace(-L, L, int(2 * L) + 1):
            x, y = int(round(cx + ax[0] * s)), int(round(cy + ax[1] * s))
            if 0 <= y < g['h'] and 0 <= x < g['w'] and sel[y, x]:
                K.step_px(rgba, y, x, 1 if idx[y, x] < 4 else -1)
    # the blade: hammered tsuchime near the spine, a bright edge, the hamon line
    bl = mat == 4
    bx = (P - np.array(kc)) @ kr
    tsu = bl & (bx[..., 2] < -0.004) & (K.hash2(np.floor(bx[..., 0] * 500), np.floor(bx[..., 2] * 500), 3.0) > 0.6)
    shift_sel(rgba, tsu, -1)
    edge = bl & (bx[..., 2] > 0.017)
    put_ramp(rgba, edge, 'fgrey', 5)
    ham = bl & (np.abs(bx[..., 2] - 0.009 - 0.002 * np.sin(bx[..., 0] * 300)) < 0.0012)
    shift_sel(rgba, ham, 1)
    g, out = finish(layer, g, rgba)
    # a few leaves fallen on the counter beside the board
    a = layer.rgba
    for k in range(6):
        Xl = X + rng.uniform(-0.2, -0.12)
        Zl = Z + rng.uniform(-0.14, -0.05)
        x, y = proj(Xl, YC, Zl)
        ang = rng.uniform(0, math.pi)
        for s in range(-2, 3):
            xx_, yy_ = int(round(x + s * math.cos(ang))), int(round(y + s * math.sin(ang) * 0.5))
            K.put(a, yy_, xx_, 'tealeaf3' if s < 1 else 'tealeaf2')
        K.put(a, int(round(y)) + 1, int(round(x)), 'tealeaf1')
    return g


# ================================================================ balance scale + weights
def scale(layer, rng):
    X, Z = 0.665, 1.25
    S = K.Sculpt()
    # stepped round base and the column
    S.upright_cyl((X, Yh(H0), Z), 0.05, 0.012, rnd=0.004, mat=1)
    S.upright_cyl((X, Yh(H0 + 0.012), Z), 0.036, 0.01, rnd=0.003, mat=1)
    S.cap((X, Yh(H0 + 0.02), Z), (X, Yh(H0 + 0.21), Z), 0.0075, 0.0055, mat=1)
    S.ell((X, Yh(H0 + 0.215), Z), (0.011, 0.011, 0.011), mat=1)
    # the beam with its pointer, tilted a hair toward the heavier pan (the leaves)
    tilt = 0.06
    bl = 0.11
    a = (X - bl * math.cos(tilt), Yh(H0 + 0.205 - bl * math.sin(tilt)), Z)
    bb = (X + bl * math.cos(tilt), Yh(H0 + 0.205 + bl * math.sin(tilt)), Z)
    S.cap(a, bb, 0.0045, mat=1)
    S.cap((X, Yh(H0 + 0.205), Z), (X + 0.004, Yh(H0 + 0.25), Z), 0.0028, 0.0018, mat=1)
    S.ell((X, Yh(H0 + 0.252), Z), (0.006, 0.006, 0.006), mat=1)
    pans = []
    for s, end in ((-1, a), (1, bb)):
        ph = K.EYE - end[1] - 0.13
        pc = (end[0], Yh(ph), Z)
        # the pan: a shallow dish
        S.ell((pc[0], Yh(ph + 0.004), Z), (0.05, 0.012, 0.05), mat=1)
        S.cut('ell', (pc[0], Yh(ph + 0.012), Z), (0.046, 0.012, 0.046), mat=2)
        pans.append((pc, ph))
        # three chains from the beam end to the pan rim
        for k in range(3):
            aa = k * 2 * math.pi / 3 + 0.5
            rim = (pc[0] + 0.045 * math.cos(aa), Yh(ph + 0.012), Z + 0.045 * math.sin(aa))
            S.cap(end, rim, 0.0014, mat=3)
    # leaves heaped in the left pan, a stack of weights in the right one
    (pl, phl), (pr, phr) = pans
    for k in range(14):
        aa = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(0, 0.032)
        S.ell((pl[0] + rr * math.cos(aa), Yh(phl + 0.012 + 0.012 * (1 - rr / 0.032)), Z + rr * math.sin(aa)),
              (0.012, 0.004, 0.007), rot=K.rot_y(rng.uniform(0, 3)), mat=4)
    for k, (r_, hgt) in enumerate(((0.018, 0.012), (0.013, 0.01), (0.009, 0.008))):
        base = phr + 0.006 + sum(hh for _, hh in ((0.018, 0.012), (0.013, 0.01), (0.009, 0.008))[:k])
        S.upright_cyl((pr[0], Yh(base), Z), r_, hgt, rnd=0.002, mat=5)
    S.ell((pr[0], Yh(phr + 0.006 + 0.03 + 0.004), Z), (0.004, 0.004, 0.004), mat=5)
    # the weights box beside it: an open wooden box with graduated weights in their holes
    bx, bz = X - 0.03, Z - 0.13
    S.box((bx, Yh(H0 + 0.014), bz), (0.06, 0.014, 0.035), rot=K.rot_y(0.2), rnd=0.003, mat=6)
    for k, (dx, r_) in enumerate(((-0.04, 0.0075), (-0.018, 0.0065), (0.003, 0.0055), (0.022, 0.0045), (0.038, 0.0035))):
        R = K.rot_y(0.2)
        off = R @ np.array([dx, 0, 0])
        S.cut('upright_cyl', (bx + off[0], Yh(H0 + 0.018), bz + off[2]), r_ + 0.002, 0.02, mat=7)
        if k != 2:
            S.upright_cyl((bx + off[0], Yh(H0 + 0.02), bz + off[2]), r_, 0.012, rnd=0.0015, mat=5)
            S.ell((bx + off[0], Yh(H0 + 0.033), bz + off[2]), (r_ * 0.45, r_ * 0.45, r_ * 0.45), mat=5)
    g = S.trace((X - 0.02, Yh(H0 + 0.13), Z - 0.04), 0.24, steps=200)
    mats = {1: dict(ramp='brass', amb=0.22, kd=0.95, spec=0.08, spec_pow=24, spec_steps=2, rim=0.15),
            2: dict(ramp='brass', amb=0.3, kd=0.8, lift=-1),
            3: dict(ramp='brass', amb=0.3, kd=0.6, lift=-1),
            4: dict(ramp='tealeaf', amb=0.25, kd=0.9),
            5: dict(ramp='brass', amb=0.25, kd=0.95, spec=0.12, spec_pow=20, spec_steps=2),
            6: dict(ramp='wood', amb=0.3, kd=0.85, lift=1), 7: dict(ramp='leather', amb=0.1, kd=0.6)}
    rgba, idx, v = K.style(g, mats)
    P, mat = g['p'], g['mat']
    # chains: alternate links light / dark
    ch = mat == 3
    lk = ch & ((np.floor((K.EYE - P[..., 1]) * 700) % 2) == 0)
    shift_sel(rgba, lk, 1)
    # tarnish: dark clusters on the base, verdigris in the step
    br = mat == 1
    hg = K.EYE - P[..., 1]
    tar = br & (hg < H0 + 0.024) & (WG.noise2(P[..., 0] * 300, P[..., 2] * 300, 2.0) > 0.66)
    put_ramp(rgba, tar, 'teal', np.clip(idx - 2, 0, 3))
    g, out = finish(layer, g, rgba)
    return g


# ================================================================ whisk on its stand
def whisk_stand(layer, rng):
    """the chasen standing on its handle, ready: a bamboo handle with its node, a black thread
    woven round where the tines split, an open crown of fine outer tines flaring out and curling
    back in at the tips (matcha still green on them), the inner tines bunched in the middle"""
    X, Z = 0.245, 0.845
    S = K.Sculpt()
    h_tie = H0 + 0.042
    h_top = H0 + 0.098
    S.upright_cyl((X, Yh(H0), Z), 0.0102, h_tie - H0 + 0.002, rnd=0.0025, mat=4)        # handle
    S.upright_cyl((X, Yh(H0 + 0.024), Z), 0.0108, 0.003, rnd=0.001, mat=4)              # node ridge
    # the outer crown: a flared shell of tines, open at the top
    S.upright_cone((X, Yh(h_tie), Z), 0.0115, 0.031, h_top - h_tie, rnd=0.001, mat=2)
    S.cut('upright_cone', (X, Yh(h_tie + 0.006), Z), 0.0085, 0.0285, h_top - h_tie, mat=5)
    S.tor((X, Yh(h_top - 0.002), Z), 0.0272, 0.0034, mat=6)                              # curled tips
    # the inner tines: a tight bundle standing in the middle
    S.upright_cone((X, Yh(h_tie + 0.004), Z), 0.0075, 0.012, h_top - h_tie + 0.004, rnd=0.003, mat=5)
    S.upright_cyl((X, Yh(h_tie - 0.002), Z), 0.0122, 0.007, rnd=0.0015, mat=3)          # thread
    g = S.trace((X, Yh(H0 + 0.05), Z), 0.075, steps=200)
    mats = {2: dict(ramp='bamboo', amb=0.5, kd=0.7, lift=1, rim=0.15, wrap=0.35),
            3: dict(ramp='lacq', amb=0.2, kd=0.8, lift=1, spec=0.1, spec_steps=2),
            4: dict(ramp='bamboo', amb=0.3, kd=0.95, spec=0.1, spec_pow=24, spec_steps=1, rim=0.12),
            5: dict(ramp='bamboo', amb=0.42, kd=0.7, lift=1),
            6: dict(ramp='bamboo', amb=0.4, kd=0.8, lift=1)}
    rgba, idx, v = K.style(g, mats)
    P, mat, nrm = g['p'], g['mat'], g['n']
    hg = K.EYE - P[..., 1]
    ang = np.arctan2(P[..., 2] - Z, P[..., 0] - X)
    # each outer tine a lit strip with a dark slit between it and the next (seeing into the crown)
    tn = mat == 2
    ft = (ang / (2 * math.pi) * 22) % 1
    slit = tn & (np.abs(ft - 0.5) > 0.3) & (hg > h_tie + 0.008)
    put_ramp(rgba, slit, 'bamboo', np.clip(idx - 2, 0, 5))
    crest = tn & (np.abs(ft - 0.5) < 0.12)
    shift_sel(rgba, crest & (idx >= 2), 1)
    # curled tips: a beaded rim of tine ends, some still green with matcha
    tip = mat == 6
    beads = (np.floor(ang / (2 * math.pi) * 40) % 2) == 0
    put_ramp(rgba, tip & beads, 'bamboo', np.clip(idx + 1, 0, 5))
    put_ramp(rgba, tip & ~beads, 'bamboo', np.clip(idx - 1, 0, 5))
    green = tip & (K.hash2(np.floor(ang * 9), 3.0, 1.0) > 0.55)
    put_ramp(rgba, green, 'matcha', np.clip(idx - 1, 0, 4))
    # inner bundle: fine vertical lines, the tips pale
    inn = mat == 5
    put_ramp(rgba, inn & ((np.floor(ang / (2 * math.pi) * 24) % 2) == 0), 'bamboo', np.clip(idx - 1, 0, 5))
    shift_sel(rgba, inn & (hg > h_tie + 0.04), 1)
    # thread: a woven zig-zag, glinting
    th = mat == 3
    put_ramp(rgba, th & ((np.floor(ang * 6) + np.floor((hg - h_tie) / 0.003)) % 2 == 0), 'lacq', 3)
    # handle: the node, the cut end at the bottom darker, a skin of fine lengthwise fibres
    hd = mat == 4
    shift_sel(rgba, hd & (np.abs(hg - (H0 + 0.024)) < 0.0018), -1)
    shift_sel(rgba, hd & (np.abs(hg - (H0 + 0.0262)) < 0.001), 1)
    shift_sel(rgba, hd & (np.abs(np.sin(ang * 11)) > 0.93), -1)
    g, out = finish(layer, g, rgba)
    # its shadow-ring of spilled matcha drops on the counter beside it
    for k in range(10):
        aa = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(0.035, 0.06)
        x, y = proj(X + rr * math.cos(aa), YC, Z + rr * math.sin(aa) * 0.7)
        if on_top(layer, x, y):
            K.put(layer.rgba, int(y), int(x), 'matcha1')
    return g


# ================================================================ fukusa, chashaku, natsume
def fukusa_scoop(layer, rng):
    X, Z = 0.17, 1.10
    S = K.Sculpt()
    # the folded silk: a soft square pad, two fold layers
    R = K.rot_y(0.25)
    S.box((X, Yh(H0 + 0.004), Z), (0.075, 0.004, 0.06), rot=R, rnd=0.003, mat=1)
    S.box((X - 0.01, Yh(H0 + 0.009), Z + 0.005), (0.06, 0.0025, 0.05), rot=R, rnd=0.0025, mat=1)
    # chashaku: a slim bamboo scoop lying diagonally, a node in the middle, the tip curled up
    d = R @ np.array([1.0, 0, 0])
    c0 = (X - d[0] * 0.08, Yh(H0 + 0.013), Z - d[2] * 0.08 - 0.012)
    c1 = (X + d[0] * 0.06, Yh(H0 + 0.014), Z + d[2] * 0.06 - 0.012)
    c2 = (X + d[0] * 0.085, Yh(H0 + 0.021), Z + d[2] * 0.085 - 0.012)
    S.box(((c0[0] + c1[0]) / 2, Yh(H0 + 0.0135), (c0[2] + c1[2]) / 2), (0.072, 0.0012, 0.0045), rot=R, rnd=0.001, mat=2)
    S.cap(c1, c2, 0.0045, 0.004, mat=2)
    # natsume: the lacquer caddy behind
    nX, nZ = X + 0.1, Z + 0.07
    S.upright_cyl((nX, Yh(H0), nZ), 0.034, 0.024, rnd=0.014, mat=3)
    S.upright_cyl((nX, Yh(H0 + 0.024), nZ), 0.034, 0.022, rnd=0.014, mat=4)
    g = S.trace((X + 0.03, Yh(H0 + 0.02), Z + 0.02), 0.16, steps=170)
    mats = {1: dict(ramp='silk', amb=0.28, kd=0.9, wrap=0.3, rim=0.1),
            2: dict(ramp='bamboo', amb=0.3, kd=0.9, lift=1, spec=0.05, spec_steps=1),
            3: dict(ramp='lacq', amb=0.2, kd=1.0, spec=0.16, spec_pow=14, spec_steps=3, rim=0.35, lift=1),
            4: dict(ramp='lacq', amb=0.2, kd=1.0, spec=0.16, spec_pow=14, spec_steps=3, rim=0.35, lift=1)}
    rgba, idx, v = K.style(g, mats)
    P, mat = g['p'], g['mat']
    hg = K.EYE - P[..., 1]
    # natsume: the lid line, gold maki-e leaves scattered over the lid
    nt = (mat == 3) | (mat == 4)
    seam = nt & (np.abs(hg - (H0 + 0.024)) < 0.0018)
    put_ramp(rgba, seam, 'lacq', 0)
    ang = np.arctan2(P[..., 2] - nZ, P[..., 0] - nX)
    lf = (mat == 4) & (((np.abs(np.sin(ang * 3 + hg * 300)) > 0.9) & (hg > H0 + 0.032)) |
                       (np.hypot(P[..., 0] - nX + 0.012, P[..., 2] - nZ + 0.01) < 0.006))
    put_ramp(rgba, lf, 'gold', np.clip(idx, 1, 4))
    # silk: a woven sheen in bands, the fold edges lit
    sk = mat == 1
    put_ramp(rgba, sk & (np.abs(np.sin((P[..., 0] + P[..., 2]) * 500)) > 0.9), 'silk', np.clip(idx + 1, 0, 4))
    # scoop: the node
    sc = mat == 2
    along = (P - np.array(c0)) @ d
    shift_sel(rgba, sc & (np.abs(along - 0.075) < 0.003), -1)
    shift_sel(rgba, sc & (np.abs(along - 0.078) < 0.0015), 2)
    g, out = finish(layer, g, rgba)
    return g


# ================================================================ the far row of ingredients
def far_row(layer, rng):
    out = []
    Zr = 1.37
    # 1) a washi-wrapped tin: green paper with a white wave print, a paper label, a tin lid
    X = 0.25
    S = K.Sculpt()
    S.upright_cyl((X, Yh(H0), Zr), 0.036, 0.096, rnd=0.003, mat=1)
    S.upright_cyl((X, Yh(H0 + 0.096), Zr), 0.0375, 0.022, rnd=0.003, mat=2)
    S.ell((X, Yh(H0 + 0.118), Zr), (0.012, 0.004, 0.012), mat=2)
    g = S.trace((X, Yh(H0 + 0.06), Zr), 0.09, steps=150)
    rgba, idx, v = K.style(g, {1: dict(ramp='jade', amb=0.25, kd=0.95, rim=0.2),
                               2: dict(ramp='fgrey', amb=0.25, kd=0.95, spec=0.1, spec_pow=20, spec_steps=2, rim=0.2)})
    P, mat = g['p'], g['mat']
    hg = K.EYE - P[..., 1]
    ang = np.arctan2(P[..., 2] - Zr, P[..., 0] - X)
    wav = (mat == 1) & (np.abs(np.sin(ang * 9 + np.sin(hg * 300) * 1.2)) > 0.86) & ((np.floor(hg * 120) % 2) == 0)
    put_ramp(rgba, wav, 'jade', np.clip(idx + 2, 0, 5))
    lab = (mat == 1) & (np.abs(ang + 1.75) < 0.55) & (hg > H0 + 0.03) & (hg < H0 + 0.075)
    put_ramp(rgba, lab, 'washi', np.clip(idx, 1, 4))
    # a brushed name in a column, and the shop's red seal under it
    p = proj(X - 0.007, Yh(H0 + 0.07), Zr - 0.036)
    for (dy, dx) in ((0, 1), (1, 0), (1, 1), (1, 2), (2, 1), (4, 0), (4, 2), (5, 1), (6, 0), (6, 1), (6, 2)):
        K.put(rgba, int(p[1]) - g['y0'] + dy, int(p[0]) - g['x0'] + dx, (52, 40, 44))
    for (dy, dx) in ((8, 1), (8, 2), (9, 1), (9, 2)):
        K.put(rgba, int(p[1]) - g['y0'] + dy, int(p[0]) - g['x0'] + dx, 'scarlet2')
    seam = (mat == 2) & (np.abs(hg - (H0 + 0.1)) < 0.0018)
    shift_sel(rgba, seam, -2)
    finish(layer, g, rgba)
    # 2) a tall red tin with a brass band and a hand-written label
    X = 0.34
    S = K.Sculpt()
    S.upright_cyl((X, Yh(H0), Zr + 0.01), 0.031, 0.14, rnd=0.003, mat=1)
    S.upright_cyl((X, Yh(H0 + 0.118), Zr + 0.01), 0.0325, 0.026, rnd=0.003, mat=2)
    S.upright_cyl((X, Yh(H0 + 0.05), Zr + 0.01), 0.0318, 0.008, mat=2)
    g = S.trace((X, Yh(H0 + 0.08), Zr), 0.11, steps=150)
    rgba, idx, v = K.style(g, {1: dict(ramp='red', amb=0.25, kd=0.95, spec=0.06, spec_pow=24, spec_steps=2, rim=0.2),
                               2: dict(ramp='brass', amb=0.25, kd=0.95, spec=0.1, spec_pow=20, spec_steps=2, rim=0.2)})
    P, mat = g['p'], g['mat']
    hg = K.EYE - P[..., 1]
    ang = np.arctan2(P[..., 2] - Zr - 0.01, P[..., 0] - X)
    lab = (mat == 1) & (np.abs(ang + 1.7) < 0.6) & (hg > H0 + 0.065) & (hg < H0 + 0.108)
    put_ramp(rgba, lab, 'washi', np.clip(idx + 1, 1, 4))
    p = proj(X - 0.008, Yh(H0 + 0.102), Zr + 0.01 - 0.031)
    for (dy, dx) in ((0, 1), (1, 0), (1, 2), (2, 1), (3, 1), (5, 0), (5, 1), (5, 2), (6, 1), (7, 0), (7, 2)):
        K.put(rgba, int(p[1]) - g['y0'] + dy, int(p[0]) - g['x0'] + dx, (52, 40, 44))
    for (dy, dx) in ((9, 1), (9, 2), (10, 1)):
        K.put(rgba, int(p[1]) - g['y0'] + dy, int(p[0]) - g['x0'] + dx, 'scarlet2')
    dent = (mat == 1) & (np.hypot(ang + 0.9, (hg - H0 - 0.03) * 25) < 0.3)
    shift_sel(rgba, dent, -1)
    finish(layer, g, rgba)
    # 3) a kraft packet tied with twine, the top folded over twice
    X = 0.425
    S = K.Sculpt()
    R = K.rot_y(-0.25)
    S.box((X, Yh(H0 + 0.045), Zr), (0.034, 0.045, 0.022), rot=R, rnd=0.004, mat=1)
    S.box((X, Yh(H0 + 0.096), Zr - 0.004), (0.034, 0.008, 0.012), rot=R @ K.rot_x(0.4), rnd=0.004, mat=2)
    tw = R @ np.array([1, 0, 0])
    S.box((X, Yh(H0 + 0.045), Zr), (0.0355, 0.0018, 0.0235), rot=R, mat=3)
    S.box((X, Yh(H0 + 0.045), Zr), (0.0018, 0.047, 0.0235), rot=R, mat=3)
    S.tor((X - 0.002, Yh(H0 + 0.092), Zr - 0.016), 0.007, 0.0018, rot=R @ K.rot_x(1.2), mat=3)
    g = S.trace((X, Yh(H0 + 0.05), Zr), 0.09, steps=150)
    rgba, idx, v = K.style(g, {1: dict(ramp='kraft', amb=0.25, kd=0.95, rim=0.2), 2: dict(ramp='kraft', amb=0.3, kd=0.9, lift=1),
                               3: dict(ramp='twine', amb=0.3, kd=0.9, lift=1)})
    P, mat = g['p'], g['mat']
    kr = mat == 1
    crease = kr & (K.hash2(np.floor(P[..., 0] * 400), np.floor(P[..., 1] * 400), 2.0) > 0.88)
    shift_sel(rgba, crease, -1)
    # a red seal stamped on the front
    p = proj(X - 0.016, Yh(H0 + 0.03), Zr - 0.024)
    for (dx, dy) in ((0, 0), (1, 0), (0, 1), (1, 1), (2, 1), (1, 2)):
        K.put(rgba, int(p[1]) - g['y0'] + dy, int(p[0]) - g['x0'] + dx, 'shu2' if dx + dy < 3 else 'shu1')
    finish(layer, g, rgba)
    # 4) a basket of dried flowers: chamomile heads, rosebuds and lavender
    X = 0.53
    S = K.Sculpt()
    S.upright_cone((X, Yh(H0), Zr - 0.01), 0.042, 0.052, 0.04, rnd=0.004, mat=1)
    S.cut('upright_cone', (X, Yh(H0 + 0.01), Zr - 0.01), 0.036, 0.046, 0.04, mat=1)
    S.tor((X, Yh(H0 + 0.04), Zr - 0.01), 0.049, 0.0045, mat=2)
    for k in range(30):
        aa = rng.uniform(0, 2 * math.pi)
        rr = math.sqrt(rng.uniform(0, 1)) * 0.04
        m = 3 + (k % 3)
        hh = H0 + 0.04 + 0.01 * (1 - rr / 0.04) + rng.uniform(0, 0.005)
        size = {3: 0.0065, 4: 0.0055, 5: 0.0045}[m]
        S.ell((X + rr * math.cos(aa), Yh(hh), Zr - 0.01 + rr * math.sin(aa)), (size, size * 0.8, size), mat=m)
    g = S.trace((X, Yh(H0 + 0.03), Zr), 0.08, steps=150)
    rgba, idx, v = K.style(g, {1: dict(ramp='bamboo', amb=0.25, kd=0.9), 2: dict(ramp='bamboo', amb=0.3, kd=0.9, lift=1),
                               3: dict(ramp='chamo', amb=0.3, kd=0.9), 4: dict(ramp='rosebud', amb=0.25, kd=0.95),
                               5: dict(ramp='lavender', amb=0.3, kd=0.9)})
    P, mat = g['p'], g['mat']
    hg = K.EYE - P[..., 1]
    ang = np.arctan2(P[..., 2] - Zr + 0.01, P[..., 0] - X)
    bas = mat == 1
    over = ((np.floor((hg - H0) / 0.008) + np.floor(ang * 9 / math.pi)) % 2) == 0
    put_ramp(rgba, bas & over, 'bamboo', np.clip(idx + 1, 0, 5))
    put_ramp(rgba, bas & ((((hg - H0) / 0.008) % 1) < 0.25), 'bamboo', np.clip(idx - 2, 0, 5))
    # chamomile: yellow eye in each head
    ch = mat == 3
    for k in np.unique(g['pid'][ch]):
        ys, xs = np.nonzero(ch & (g['pid'] == k))
        if len(ys) > 2:
            K.put(rgba, int(ys.mean()), int(xs.mean()), 'gold3')
    finish(layer, g, rgba)
    # 5) a kiri-wood box with a sliding lid pushed back, a paper band with the tea's name
    X = 0.63
    S = K.Sculpt()
    R = K.rot_y(0.18)
    S.box((X, Yh(H0 + 0.022), Zr - 0.02), (0.05, 0.022, 0.03), rot=R, rnd=0.002, mat=1)
    S.box((X, Yh(H0 + 0.024), Zr - 0.02), (0.044, 0.022, 0.024), rot=R, mat=2, op=K.SUB)
    S.box((X + 0.012, Yh(H0 + 0.047), Zr - 0.006), (0.052, 0.003, 0.03), rot=R, rnd=0.0015, mat=3)
    for k in range(10):
        S.ell((X - 0.03 + rng.uniform(0, 0.02), Yh(H0 + 0.035 + rng.uniform(0, 0.006)), Zr - 0.04 + rng.uniform(0, 0.02)),
              (0.006, 0.0025, 0.004), rot=K.rot_y(rng.uniform(0, 3)), mat=4)
    g = S.trace((X, Yh(H0 + 0.025), Zr), 0.08, steps=150)
    rgba, idx, v = K.style(g, {1: dict(ramp='hinoki', amb=0.3, kd=0.9), 2: dict(ramp='wood', amb=0.15, kd=0.6),
                               3: dict(ramp='hinoki', amb=0.3, kd=0.9, lift=1), 4: dict(ramp='roast', amb=0.25, kd=0.9)})
    P, mat = g['p'], g['mat']
    lidm = mat == 3
    gl = (np.abs(np.sin((P[..., 0] * 0.3 + P[..., 2]) * 700)) > 0.9)
    shift_sel(rgba, lidm & gl, -1)
    band = lidm & (np.abs((P[..., 0] - X - 0.012)) < 0.008)
    put_ramp(rgba, band, 'washi', 3)
    shift_sel(rgba, band & (K.hash2(P[..., 2] * 1e3, 1.0) > 0.6), -3)
    finish(layer, g, rgba)
    xs = [proj(x, YC, Zr)[0] for x in (0.2, 0.69)]
    SPOTS['ingredient_row'] = (int(xs[0]), int(proj(0, Yh(H0 + 0.15), Zr)[1]), int(xs[1] - xs[0]),
                               int(proj(0, YC, Zr - 0.04)[1] - proj(0, Yh(H0 + 0.15), Zr)[1]))


# ================================================================ the ledger
LEDGER = dict(x=0.455, z=0.79, w=0.31, d=0.215, rot=-0.22)


def ledger(layer, rng, book=True):
    L = LEDGER
    X, Z = L['x'], L['z']
    R = K.rot_y(L['rot'])
    S = K.Sculpt()
    cov_t = 0.006
    # the boards (a little larger than the book block), the spine running away from you
    S.box((X, Yh(H0 + cov_t / 2), Z), (L['w'] / 2 + 0.008, cov_t / 2, L['d'] / 2 + 0.008), rot=R, rnd=0.003, mat=1)
    # the two page blocks, cockled up toward the spine
    for s in (-1, 1):
        c = R @ np.array([s * L['w'] / 4, 0, 0])
        S.box((X + c[0], Yh(H0 + cov_t + 0.007), Z + c[2]), (L['w'] / 4 - 0.004, 0.007, L['d'] / 2), rot=R, rnd=0.006, mat=2)
        c2 = R @ np.array([s * 0.025, 0, 0])
        S.box((X + c2[0], Yh(H0 + cov_t + 0.013), Z + c2[2]), (0.026, 0.006, L['d'] / 2), rot=R @ K.rot_z(s * 0.35),
              rnd=0.008, k=0.02, mat=2)
    S.cyl((X, Yh(H0 + cov_t + 0.004), Z), 0.007, L['d'] / 2, rot=R @ K.rot_x(math.pi / 2), mat=2, op=K.SUB, k=0.01)
    # the ribbon lying across the right page and off the edge
    # the silk bookmark: a flat ribbon from the head of the spine, across the right page, over its
    # near edge and down onto the counter, ending in a swallowtail
    rb = [(0.006, H0 + 0.0272, 0.104), (0.012, H0 + 0.0295, 0.06), (0.02, H0 + 0.0305, 0.01), (0.034, H0 + 0.0298, -0.045),
          (0.046, H0 + 0.0285, -0.1), (0.049, H0 + 0.02, -0.112), (0.052, H0 + 0.0016, -0.122), (0.058, H0 + 0.0014, -0.14)]
    for (u0, h0_, w0), (u1, h1_, w1) in zip(rb[:-1], rb[1:]):
        du, dw, dh = u1 - u0, w1 - w0, h1_ - h0_
        ln = math.sqrt(du * du + dw * dw + dh * dh)
        along = np.array([du, -dh, dw]) / ln
        side = np.cross([0.0, 1.0, 0.0], along)
        side /= np.linalg.norm(side)
        c = R @ np.array([(u0 + u1) / 2, 0, (w0 + w1) / 2])
        S.box((X + c[0], Yh((h0_ + h1_) / 2), Z + c[2]), (0.0042, 0.0006, ln / 2 + 0.0015),
              rot=R @ np.column_stack([side, np.cross(along, side), along]), rnd=0.0004, mat=3)
    for s_ in (-1, 1):
        c = R @ np.array([0.06 + s_ * 0.0028, 0, -0.148])
        S.box((X + c[0], Yh(H0 + 0.0012), Z + c[2]), (0.0021, 0.0006, 0.009), rot=R @ K.rot_y(s_ * 0.3), rnd=0.0004, mat=3)
    if not book:                                   # the counter with the book taken off it: only its brush
        S = K.Sculpt()
    # a brush resting on a little three-peaked porcelain rest beside the book
    S.group()
    fr = R @ np.array([0.205, 0, 0.045])
    fX, fZ = X + fr[0], Z + fr[2]
    for k, (dx, hk) in enumerate(((-0.014, 0.012), (0.0, 0.017), (0.014, 0.012))):
        d_ = R @ np.array([0, 0, dx])
        S.ell((fX + d_[0], Yh(H0 + hk * 0.45), fZ + d_[2]), (0.0085, hk * 0.75, 0.009), mat=6)
    S.box((fX, Yh(H0 + 0.003), fZ), (0.008, 0.003, 0.024), rot=R, rnd=0.003, mat=6)
    S.group()
    b0 = R @ np.array([0.196, 0, -0.125])          # the handle end, on the counter
    b1 = R @ np.array([0.206, 0, 0.04])            # where it rests between the peaks
    b2 = R @ np.array([0.207, 0, 0.056])           # the ferrule
    b3 = R @ np.array([0.209, 0, 0.088])           # the tip of the hair
    hb0, hb1 = H0 + 0.0042, H0 + 0.0135
    S.cap((X + b0[0], Yh(hb0), Z + b0[2]), (X + b1[0], Yh(hb1), Z + b1[2]), 0.0042, 0.0046, mat=4)
    S.cap((X + b1[0], Yh(hb1), Z + b1[2]), (X + b2[0], Yh(hb1 + 0.001), Z + b2[2]), 0.0048, mat=5)
    S.cap((X + b2[0], Yh(hb1 + 0.001), Z + b2[2]), (X + b3[0], Yh(hb1 + 0.0035), Z + b3[2]), 0.0052, 0.0006, k=0.003, mat=7)
    bb = [X + b0[0], Yh(hb0), Z + b0[2]], [X + b1[0], Yh(hb1), Z + b1[2]]
    g = S.trace((X, Yh(H0 + 0.01), Z), 0.3, steps=180)
    mats = {1: dict(ramp='leather', amb=0.28, kd=0.9, rim=0.1), 2: dict(ramp='washi', amb=0.42, kd=0.7, wrap=0.2),
            3: dict(ramp='silk', amb=0.34, kd=0.85, spec=0.12, spec_pow=10, spec_steps=1),
            4: dict(ramp='bamboo', amb=0.3, kd=0.9, lift=1, spec=0.08, spec_pow=20, spec_steps=1),
            5: dict(ramp='lacq', amb=0.2, kd=0.85, lift=1, spec=0.15, spec_pow=14, spec_steps=2),
            6: dict(ramp='celadon', amb=0.32, kd=0.85, lift=1, spec=0.15, spec_pow=16, spec_steps=2, rim=0.15),
            7: dict(ramp='washi', amb=0.35, kd=0.8)}
    rgba, idx, v = K.style(g, mats)
    P, mat = g['p'], g['mat']
    loc = (P - np.array([X, 0, Z])) @ R              # book coords: u across (spine at 0), w along the spine
    u, w = loc[..., 0], loc[..., 2]
    hg = K.EYE - P[..., 1]
    pg = mat == 2
    top = pg & (hg > H0 + cov_t + 0.011)
    edge = pg & ~top
    # the page edges: fine lines of the stacked leaves
    put_ramp(rgba, edge & ((np.floor(hg * 2400) % 2) == 0), 'washi', np.clip(idx - 1, 0, 4))
    # foxing / age on the paper
    rim_d = np.minimum(L['w'] / 2 - np.abs(u), L['d'] / 2 - np.abs(w))
    fox = top & (WG.noise2(u * 60, w * 60, 4.0) > 0.66) & (rim_d < 0.022)
    shift_sel(rgba, fox, -1)
    # handwriting: rows of small rune strokes in page space (so they foreshorten with the page),
    # word gaps, ragged line ends; the right page leaves room for its sketch
    row_h, gw = 0.0135, 0.0042
    wpos = (L['d'] / 2 - 0.02 - w) / row_h
    row = np.floor(wpos)
    fy = wpos - row
    au = np.abs(u)
    gi = np.floor((au - 0.018) / gw)
    gf = (au - 0.018) / gw - gi
    side_ = np.sign(u)
    hsh = K.hash2(gi * 1.3 + side_ * 17, row * 2.1, 5.0)
    line_len = 0.04 + K.hash2(row, side_ * 3, 1.0) * (L['w'] / 2 - 0.07)
    word_gap = K.hash2(np.floor(gi / 3.7), row + side_, 2.0) < 0.22
    stroke_v = (gf < 0.5) & (fy > 0.38) & (fy < 0.66)
    asc = (hsh > 0.86) & (gf < 0.45) & (fy > 0.16) & (fy <= 0.38)
    para = (row % 5) == 4                                  # a blank line between entries
    indent = ((row % 5) == 0) & (au - 0.018 < 0.012)
    ink = top & (row >= 0) & (row < 14) & (au > 0.018) & (au - 0.018 < line_len) & ~word_gap & ~para & ~indent & \
        (stroke_v | asc) & (hsh > 0.1)
    sketch_zone = (u > 0.04) & (row >= 2) & (row <= 8)
    leaf_zone = (u < -0.06) & (row >= 6) & (row <= 10) & (au < 0.13)
    ink &= ~sketch_zone & ~leaf_zone
    faded = K.hash2(np.floor(gi / 4.0), row, 9.0) > 0.7
    rgba[ink & ~faded, :3] = (64, 40, 38)
    rgba[ink & faded, :3] = (96, 70, 62)
    red = top & (row == 0) & (au > 0.03) & (au < 0.09) & (fy > 0.3) & (fy < 0.6) & ((np.floor(au / gw) % 4) != 3)
    rgba[red, :3] = K.rgb_of('shu2')
    # the sketch on the right page: a tea leaf drawn in ink with a green wash
    cxy = R @ np.array([0.085, 0, 0.02])
    p = visible(g, X + cxy[0], Yh(H0 + cov_t + 0.013), Z + cxy[2], tol=0.03, mats=(2,))
    if p:
        x0, y0 = p
        leaf = [(-6, 1), (-5, 0), (-4, -1), (-3, -1), (-2, -2), (-1, -2), (0, -2), (1, -2), (2, -1), (3, -1), (4, 0), (5, 0),
                (6, 1), (5, 2), (4, 2), (3, 3), (2, 3), (1, 3), (0, 3), (-1, 3), (-2, 2), (-3, 2), (-4, 2), (-5, 1)]
        for (dx, dy) in leaf:
            K.put(rgba, y0 + dy, x0 + dx, 'ink')
        for dx in range(-4, 5):
            for dy in range(-1, 3):
                if 0 <= y0 + dy < g['h'] and 0 <= x0 + dx < g['w'] and rgba[y0 + dy, x0 + dx, :3].tolist() != list(K.rgb_of('ink')):
                    K.put(rgba, y0 + dy, x0 + dx, 'tealeaf4' if dy < 1 else 'tealeaf3')
        for dx in range(-5, 6):
            K.put(rgba, y0 + 1 - (dx > 0), x0 + dx, 'tealeaf1')
        for (dx, dy) in ((-7, 2), (-8, 3), (-9, 3)):
            K.put(rgba, y0 + dy, x0 + dx, 'ink')
    # a pressed maple leaf on the left page
    cxy = R @ np.array([-0.09, 0, -0.03])
    p = visible(g, X + cxy[0], Yh(H0 + cov_t + 0.013), Z + cxy[2], tol=0.03, mats=(2,))
    if p:
        x0, y0 = p
        for (dx, dy) in ((0, 0), (1, 0), (-1, 0), (0, -1), (0, -2), (0, -3), (-2, -1), (-3, -2), (2, -1), (3, -2), (-1, -1),
                         (1, -1), (-2, 1), (2, 1), (-3, 0), (3, 0), (0, 1), (0, 2), (0, 3), (1, 4)):
            K.put(rgba, y0 + dy, x0 + dx, 'shu3' if dy < 0 else 'shu2')
        K.put(rgba, y0 - 2, x0, 'shu4')
    # leather: worn corners, a tooled border line
    lt = mat == 1
    bord = lt & (np.abs(np.maximum(np.abs(u) - (L['w'] / 2 - 0.004), np.abs(w) - (L['d'] / 2 - 0.002))) < 0.0016)
    put_ramp(rgba, bord, 'gold', 1)
    worn = lt & (np.maximum(np.abs(u) / (L['w'] / 2 + 0.008), np.abs(w) / (L['d'] / 2 + 0.008)) > 0.96) & \
        (WG.noise2(u * 200, w * 200, 1.0) > 0.4)
    put_ramp(rgba, worn, 'leather', np.clip(idx + 1, 0, 5))
    # the ribbon: a sheen down its middle, the edges a step darker
    rbm = mat == 3
    shift_sel(rgba, rbm & (g['n'][..., 1] < -0.9) & ((np.floor((u + w) / 0.004) % 3) == 0), 1)
    # the brush: bamboo handle with two nodes, black lacquer ferrule, white hair wet black at the tip
    bm = mat == 4
    al = (P - np.array(bb[0])) @ ((np.array(bb[1]) - np.array(bb[0])) / np.linalg.norm(np.array(bb[1]) - np.array(bb[0])))
    for an in (0.05, 0.11):
        shift_sel(rgba, bm & (np.abs(al - an) < 0.002), -1)
        shift_sel(rgba, bm & (np.abs(al - an - 0.003) < 0.0012), 1)
    hair = mat == 7
    tipd = np.hypot(P[..., 0] - (X + b3[0]), P[..., 2] - (Z + b3[2]))
    put_ramp(rgba, hair & (tipd < 0.018), 'lacq', np.clip(idx - 1, 0, 3))
    # the rest: a crackle in the celadon, its peaks lit
    fm = mat == 6
    shift_sel(rgba, fm & (np.abs(np.sin(P[..., 0] * 1100 + P[..., 2] * 900)) > 0.97), -1)
    g, out = finish(layer, g, rgba)
    corners = [proj(*((np.array([X, YC, Z]) + R @ np.array([sx * (L['w'] / 2 + 0.01), 0, sz * (L['d'] / 2 + 0.01)])).tolist()))
               for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    x0 = int(min(c[0] for c in corners))
    y0 = int(min(c[1] for c in corners)) - 4
    x1 = int(max(c[0] for c in corners))
    y1 = int(max(c[1] for c in corners))
    SPOTS['recipe_book_hotspot'] = (x0, y0, min(W, x1) - x0, min(H, y1) - y0)
    SPOTS['recipe_book_polygon'] = [(int(round(c[0])), int(round(c[1]))) for c in corners]
    return g


# ================================================================ the brewer's tools on the furnace's side
def wall_tools(layer, rng):
    """an iron rail pinned to the warm stones, S-hooks on it, and what is reached for all day: a bamboo
    water ladle, a woven cane strainer, a goose-feather ash brush"""
    X = -0.374
    rail = 1.262
    S = K.Sculpt()
    S.cap((X + 0.022, Yh(rail), 0.735), (X + 0.022, Yh(rail), 1.035), 0.0042, mat=1)
    for z in (0.75, 1.02):
        S.cap((X - 0.01, Yh(rail), z), (X + 0.022, Yh(rail), z), 0.005, mat=1)
        S.ell((X + 0.002, Yh(rail), z), (0.004, 0.014, 0.014), mat=1)
    for z in (0.795, 0.875, 0.965):
        S.tor((X + 0.022, Yh(rail - 0.004), z), 0.0085, 0.0022, rot=K.rot_x(math.pi / 2), mat=1)
        S.tor((X + 0.022, Yh(rail - 0.02), z), 0.0075, 0.0022, rot=K.rot_x(math.pi / 2), mat=1)
    S.group()
    # the ladle: a long split-bamboo handle, a cup cut from a culm, its node for a floor
    z = 0.795
    S.cap((X + 0.02, Yh(rail - 0.022), z), (X + 0.01, Yh(rail - 0.24), z + 0.009), 0.0052, 0.0046, mat=2)
    S.upright_cyl((X + 0.034, Yh(rail - 0.245), z + 0.01), 0.027, 0.045, rnd=0.003, mat=3)
    S.cut('upright_cyl', (X + 0.034, Yh(rail - 0.238), z + 0.01), 0.0235, 0.06, mat=4)
    # the strainer: a round hoop, its basket of split cane, a bound handle
    z = 0.882
    S.group()
    S.cap((X + 0.02, Yh(rail - 0.022), z), (X + 0.016, Yh(rail - 0.095), z), 0.0048, 0.006, mat=6)
    S.tor((X + 0.016, Yh(rail - 0.14), z), 0.043, 0.0042, rot=K.rot_z(math.pi / 2), mat=5)
    S.ell((X + 0.014, Yh(rail - 0.14), z), (0.014, 0.041, 0.041), mat=7)
    # the ash brush: a feather fan, its quills bound in red cord
    z = 0.968
    S.group()
    S.cap((X + 0.02, Yh(rail - 0.022), z), (X + 0.018, Yh(rail - 0.085), z), 0.0055, 0.0075, mat=8)
    for k in range(7):
        a = (k - 3) * 0.13
        L = 0.118 - abs(k - 3) * 0.007
        zc, hc = z + math.sin(a) * L * 0.62, rail - 0.085 - math.cos(a) * L * 0.62
        S.ell((X + 0.016 + 0.003 * (k % 2), Yh(hc), zc), (0.003, L * 0.5, 0.0115), rot=K.rot_x(a), mat=9)
    g = S.trace((X + 0.02, Yh(rail - 0.12), 0.885), 0.25, steps=190)
    bam = dict(ramp='bamboo', amb=0.3, kd=0.9, rim=0.1)
    rgba, idx, v = K.style(g, {1: dict(ramp='iron', amb=0.25, kd=0.9, lift=1), 2: bam, 3: dict(bam, lift=1), 4: dict(bam, lift=-2),
                               5: bam, 6: dict(ramp='twine', amb=0.3, kd=0.9), 7: dict(bam, lift=-1),
                               8: dict(ramp='shu', amb=0.3, kd=0.9), 9: dict(ramp='washi', amb=0.25, kd=0.8)})
    P, mat = g['p'], g['mat']
    hh, zz = K.EYE - P[..., 1], P[..., 2]
    # handle and cup: the nodes of the culm, and its long fibres
    for hn in (rail - 0.08, rail - 0.15):
        shift_sel(rgba, (mat == 2) & (np.abs(hh - hn) < 0.0024), -2)
    shift_sel(rgba, (mat == 3) & (np.abs(hh - (rail - 0.232)) < 0.002), -2)
    shift_sel(rgba, (mat == 3) & (np.abs(np.sin(zz * 900)) > 0.9), -1)
    # the strainer's over-under
    a, b = np.floor((zz - 0.882) / 0.0068), np.floor((hh - rail) / 0.0068)
    shift_sel(rgba, (mat == 7) & ((a + b) % 2 == 0), 2)
    shift_sel(rgba, (mat == 7) & ((((zz - 0.882) / 0.0068) % 1 < 0.2) | (((hh - rail) / 0.0068) % 1 < 0.2)), -1)
    shift_sel(rgba, (mat == 6) & (np.floor((hh + zz) / 0.004) % 2 == 0), -1)
    shift_sel(rgba, (mat == 8) & (np.floor((hh + zz) / 0.0042) % 2 == 0), 1)
    # feathers: barbs swept down from a pale shaft, sooty tips
    f = mat == 9
    shift_sel(rgba, f & (np.floor((hh - np.abs(((zz - 0.968) * 40) % 1 - 0.5) * 0.02) / 0.0045) % 2 == 0), -1)
    put_ramp(rgba, f & (hh < rail - 0.178 + K.hash2(np.floor(zz * 250), 2.0) * 0.016), 'fgrey', np.clip(idx - 1, 0, 3))
    return finish(layer, g, rgba)[0]


def all_props(layer, rng, book=True):
    out = {}
    for fn in (wall_tools, far_row, scale, fukusa_scoop, board_knife, brazier_kettle, charcoal_basket, tray, whisk_stand, suribachi,
               ledger):
        r = fn(layer, rng, book) if fn is ledger else fn(layer, rng)
        out[fn.__name__] = r
    return out
