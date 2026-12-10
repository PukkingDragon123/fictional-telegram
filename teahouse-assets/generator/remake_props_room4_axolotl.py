"""Remake of the black axolotl-frog under the bed (room 4), at the pack's own pixel size (196 x 52 of art).

The same 3D creature and the same slow loop as axolotl.py (the spine follows the path round the dark
under the bed, rippling as it walks; each pixel takes the nearest spine section in front, so it turns in
depth and the tail passes behind the body; it dims as it goes deeper into the dark). Drawn again:

  - the skin wet blue-black: clean tone clusters lit from the upper left, a cool rim of window light
    along its back, a crisp wet shine that slides along it, and pale speckles fixed to the skin
  - a broad flat head with the axolotl smile and two nostril dots; bulging frog eyes, gold with a dark
    horizontal pupil and a glint, ringed in black
  - three feathery gill fronds each side, purple with pink filaments combed out along them, swaying
  - a tail fin along the top and the underside, darker at its edge, with faint fin rays
  - four legs stepping in a diagonal gait, each foot with splayed toes and pale toe tips
48 frames at 12 fps."""
import math
import numpy as np

import remake_props_room24_kit as K
from remake_props_room24_kit import rprop, put, new
from pixel import PAL, step
import axolotl as AX

N = AX.N
SC = AX.SC
W, H = AX.W, AX.H
SKIN = ['ink', 'gloss0', 'gloss1', 'gloss2', 'gloss3']
LIGHT = np.array([-0.45, -0.7, 0.55])
LIGHT = LIGHT / np.linalg.norm(LIGHT)
HALF = (LIGHT + np.array([0, 0, 1.0])) / np.linalg.norm(LIGHT + np.array([0, 0, 1.0]))
_radius, _path, _proj, _dim = AX._radius, AX._path, AX._proj, AX._dim


def _col(name, dim):
    c = K.rgb(name)
    if dim < 0.55:
        c = step(c, -2)
    elif dim < 0.8:
        c = step(c, -1)
    return c


def _stroke(a, pts, r0, r1, cols, dims, mask=None):
    """A tapered 2D stroke through projected points; cols = (lit, mid, dark): lit along its upper edge."""
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) * 2))
        for k in range(n + 1):
            u = (i + k / n) / (len(pts) - 1)
            r = r0 + (r1 - r0) * u
            x, y = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
            d = dims[min(len(dims) - 1, i)]
            for yy in range(int(y - r), int(y + r) + 1):
                for xx in range(int(x - r), int(x + r) + 1):
                    if (xx + 0.5 - x) ** 2 + (yy + 0.5 - y) ** 2 <= r * r and 0 <= xx < W and 0 <= yy < H:
                        c = cols[0] if yy + 0.5 < y - r * 0.3 else (cols[1] if yy + 0.5 < y + r * 0.4 else cols[2])
                        a[yy, xx, :3] = _col(c, d)
                        a[yy, xx, 3] = 255
                        if mask is not None:
                            mask[yy, xx] = True


def frame(f):
    a = new(W, H)
    t = f / N
    walk = 2 * math.pi * f / N * 8
    length = 64.0 * SC
    path_len = 2 * math.pi * math.sqrt((AX.RX ** 2 + AX.RZ ** 2) / 2)
    S = []
    for k in range(96):
        s = k / 95
        x, z, hd = _path((t - s * length / path_len) % 1.0)
        wave = 2.6 * SC * math.sin(walk - s * 5.5) * min(1.0, s * 2.2)
        x += -math.sin(hd) * wave
        z += math.cos(hd) * wave * 0.6
        S.append((x, z, hd, s, _radius(s)))
    hx, hz, hd, _, hr = S[2]
    fx, fz = math.cos(hd), math.sin(hd)
    lx, lz = -fz, fx
    near_side = -1 if lz > 0 else 1
    head_y = hr * 0.8 + 0.6
    LEG = ('gloss2', 'gloss1', 'ink')

    def legs(which):
        for (si, phase) in ((0.22, 0.0), (0.5, math.pi)):
            bx, bz, bd, _, rb = S[int(si * 95)]
            bfx, bfz = math.cos(bd), math.sin(bd)
            blx, blz = -bfz, bfx
            for side in (-1, 1):
                if (side == near_side) != (which == 'near'):
                    continue
                ph = walk + phase + (math.pi if side > 0 else 0)
                stride = 3.2 * SC * math.sin(ph)
                lift = max(0.0, math.cos(ph)) * 1.8 * SC
                hip = (bx + blx * side * rb * 0.75, rb * 0.8, bz + blz * side * rb * 0.75)
                foot = (bx + blx * side * (rb + 4 * SC) + bfx * stride, 0.5 + lift,
                        bz + blz * side * (rb + 4 * SC) + bfz * stride)
                knee = ((hip[0] + foot[0]) / 2 + blx * side * 1.5, hip[1] + 1.6 * SC, (hip[2] + foot[2]) / 2 + blz * side * 1.5)
                P = [_proj(*p)[:2] for p in (hip, knee, foot)]
                d = [_dim(p[2]) for p in (hip, knee, foot)]
                _stroke(a, P, 2.7, 1.9, LEG, d)
                for toe in (-0.75, -0.25, 0.25, 0.75):                  # splayed toes with pale tips
                    ang = bd + side * 0.4 + toe
                    tx, tz = foot[0] + math.cos(ang) * 2.6 * SC, foot[2] + math.sin(ang) * 2.6 * SC
                    tp = _proj(tx, 0.3, tz)[:2]
                    _stroke(a, [P[2], tp], 0.9, 0.6, LEG, [d[2]])
                    xi, yi = int(tp[0]), int(tp[1])
                    if 0 <= xi < W and 0 <= yi < H:
                        a[yi, xi, :3] = _col('smoke2', d[2])
                        a[yi, xi, 3] = 255

    def gills(which):
        gx, gz, gd, _, gr = S[10]
        for side in (-1, 1):
            if (side == near_side) != (which == 'near'):
                continue
            for k in range(3):
                spread = (k - 1) * 0.85
                sway = 0.3 * math.sin(2 * math.pi * f / N * 4 + k * 1.3 + side)
                pts3 = []
                for j in range(9):
                    u = j / 8
                    out = gr * 0.7 + 7.4 * SC * u
                    back = -(1.0 + 3.6 * u) * SC
                    up = head_y + (1.3 - k * 1.2 + 2.2 * math.sin(spread + sway)) * u * SC + 0.6 * k
                    X = gx + fx * back + lx * side * out * math.cos(spread * 0.5 + sway)
                    Z = gz + fz * back + lz * side * out * math.cos(spread * 0.5 + sway)
                    pts3.append((X, up, Z))
                P = [_proj(*p)[:2] for p in pts3]
                d = [_dim(p[2]) for p in pts3]
                _stroke(a, P, 0.9, 0.5, ('purp2', 'purp1', 'purp0'), d)
                for j in range(2, 9):                                    # filaments combed out along the frond
                    (x0, y0), (x1, y1) = P[j - 1], P[j]
                    tx, ty = x1 - x0, y1 - y0
                    ln = math.hypot(tx, ty) or 1
                    nx, ny = -ty / ln, tx / ln
                    for sgn in (-1, 1):
                        for r in (1.2, 2.2) if j % 2 == 0 else (1.4,):
                            xx = int(x1 + nx * sgn * r - tx / ln * (r - 0.8))
                            yy = int(y1 + ny * sgn * r - ty / ln * (r - 0.8))
                            if 0 <= xx < W and 0 <= yy < H:
                                a[yy, xx, :3] = _col('pink2' if r < 2 else 'pink1', d[j])
                                a[yy, xx, 3] = 255
                xt, yt = int(P[-1][0]), int(P[-1][1])
                if 0 <= xt < W and 0 <= yt < H:
                    a[yt, xt, :3] = _col('pink3', d[-1])
                    a[yt, xt, 3] = 255

    def fin():
        for (x, z, hd_, s, r) in S:
            if s < 0.4:
                continue
            fh = 3.2 * SC * max(0.0, 1 - (s - 0.4) / 0.6) ** 0.8
            sx, sy, sc_ = _proj(x, r * 0.8 + 0.6 + r * 0.85, z)
            d = _dim(z)
            top = int(fh * sc_)
            for k in range(top + 1):
                yy, xx = int(sy - k), int(sx)
                if 0 <= xx < W and 0 <= yy < H:
                    c = 'gloss1' if k < top - 1 else 'gloss0'
                    if k == top:
                        c = 'purp0'
                    if int(s * 95) % 6 == 0 and 0 < k < top - 1:
                        c = 'gloss0'                                   # a faint fin ray
                    a[yy, xx, :3] = _col(c, d)
                    a[yy, xx, 3] = 255
            # the lower fin on the tail's underside (just a sliver below the tube)
            if s > 0.55:
                bx_, by_, _ = _proj(x, max(0.2, r * 0.8 + 0.6 - r * 0.9), z)
                for k in range(int(fh * 0.45 * sc_) + 1):
                    yy, xx = int(by_ + k), int(bx_)
                    if 0 <= xx < W and 0 <= yy < H and not a[yy, xx, 3]:
                        a[yy, xx, :3] = _col('gloss0' if k else 'gloss1', d)
                        a[yy, xx, 3] = 255

    fin()
    legs('far')
    gills('far')
    # the body: a tube, each pixel taking the nearest spine section in front
    px_ = np.array([_proj(x, r * 0.8 + 0.6, z)[0] for (x, z, _, _, r) in S])
    py_ = np.array([_proj(x, r * 0.8 + 0.6, z)[1] for (x, z, _, _, r) in S])
    sc_ = np.array([_proj(x, 0, z)[2] for (x, z, _, _, _) in S])
    R = np.array([r for (_, _, _, _, r) in S]) * sc_
    D = np.array([-z for (_, z, _, _, _) in S])
    dims = np.array([_dim(z) for (_, z, _, _, _) in S])
    x0, x1 = int(max(0, (px_ - R).min() - 1)), int(min(W, (px_ + R).max() + 2))
    y0, y1 = int(max(0, (py_ - R).min() - 1)), int(min(H, (py_ + R).max() + 2))
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(float)
    P = np.stack([xx.ravel() + 0.5, yy.ravel() + 0.5], 1)
    dx = P[:, 0:1] - px_[None, :]
    dy = P[:, 1:2] - py_[None, :]
    q = (dx * dx + dy * dy) / (R[None, :] ** 2)
    inside = q <= 1.0
    nz = np.sqrt(np.clip(1 - q, 0, 1))
    depth = np.where(inside, D[None, :] + nz * R[None, :] * 0.3, -1e9)
    j = depth.argmax(1)
    hit = inside[np.arange(len(j)), j]
    ii = np.nonzero(hit)[0]
    j = j[ii]
    ox, oy = dx[ii, j] / R[j], dy[ii, j] / R[j]
    nzz = nz[ii, j]
    lit = np.clip(ox * LIGHT[0] + oy * LIGHT[1] + nzz * LIGHT[2], 0, 1)
    spec = np.clip(ox * HALF[0] + oy * HALF[1] + nzz * HALF[2], 0, 1) ** 30
    ang = np.arctan2(oy, ox)
    v = (0.08 + 0.92 * lit) * (0.5 + 0.5 * dims[j])
    rim = (oy < -0.55) & (ox > -0.2) & (dims[j] > 0.6)                 # cool window light along the back
    idx = np.clip((v * len(SKIN)).astype(int), 0, len(SKIN) - 1)
    idx = np.where(rim, np.maximum(idx, 3), idx)
    pal = K.ramp_rgb(SKIN)
    pyx = (P[ii, 1] - 0.5).astype(int), (P[ii, 0] - 0.5).astype(int)
    # tone clusters: clean lone tones on the body
    imap = np.full((H, W), 0)
    bm = np.zeros((H, W), bool)
    imap[pyx] = idx
    bm[pyx] = True
    imap = K._clean_idx(imap, bm)
    rgb = pal[imap[pyx]]
    speck = ((np.sin(j * 2.3 + ang * 5.1) * np.sin(j * 1.7 - ang * 3.3)) > 0.9) & (np.abs(ang + 1.2) < 1.3)
    rgb[speck] = K.rgb('smoke2')
    wet = (spec > 0.5) & (dims[j] > 0.5)
    rgb[wet] = K.rgb('haze1')
    rgb[wet & (spec > 0.8)] = K.rgb('cloud2')
    a[pyx[0], pyx[1], :3] = rgb
    a[pyx[0], pyx[1], 3] = 255
    body = bm
    edge = body & ~(np.roll(body, -1, 0) & np.roll(body, -1, 1))
    a[edge & ~(np.roll(body, 1, 0) == 0), :3] = K.rgb('ink')
    legs('near')
    gills('near')
    # eyes: bulging, gold with a horizontal pupil, ringed in black, a glint
    for side in (-1, 1):
        ex, ez = hx + fx * 1.5 * SC + lx * side * hr * 0.62, hz + fz * 1.5 * SC + lz * side * hr * 0.62
        sx, sy, s_ = _proj(ex, head_y + hr * 0.66, ez)
        d = _dim(ez)
        rr = 2.1 * s_ * SC / 1.4
        for yv in range(int(sy - rr - 1), int(sy + rr + 2)):
            for xv in range(int(sx - rr - 1), int(sx + rr + 2)):
                dd = math.hypot(xv + 0.5 - sx, yv + 0.5 - sy)
                if dd <= rr and 0 <= xv < W and 0 <= yv < H:
                    c = 'gold3' if yv + 0.5 < sy else 'gold2'
                    if yv + 0.5 > sy + rr * 0.45:
                        c = 'gold1'
                    if dd > rr - 0.8:
                        c = 'ink'
                    a[yv, xv, :3] = _col(c, d)
                    a[yv, xv, 3] = 255
        cx_, cy_ = int(sx), int(sy)
        for dxp in (-1, 0, 1):                                           # the horizontal pupil
            if 0 <= cx_ + dxp < W and 0 <= cy_ < H:
                a[cy_, cx_ + dxp, :3] = K.rgb('ink')
        if 0 <= cy_ - 1 < H and 0 <= cx_ - 1 < W and d > 0.5:
            a[cy_ - 1, cx_ - 1, :3] = K.rgb('white')
    # the axolotl smile along the front of the head, nostrils
    sx, sy, _ = _proj(hx + fx * hr * 0.9, head_y - hr * 0.25, hz + fz * hr * 0.9)
    wdt = int(hr * 0.9 * (abs(lx) * 0.9 + 0.2))
    for k in range(-wdt, wdt + 1):
        xv, yv = int(sx + k), int(sy + 0.08 * k * k)
        if 0 <= xv < W and 0 <= yv < H and body[yv, xv]:
            a[yv, xv, :3] = K.rgb('ink')
            if 0 <= yv + 1 < H and body[yv + 1, xv] and abs(k) < wdt - 1:
                a[yv + 1, xv, :3] = K.rgb('gloss1')                      # the lower lip catches a little light
    nx_, ny_, _ = _proj(hx + fx * hr * 1.0, head_y + hr * 0.2, hz + fz * hr * 1.0)
    for dxn in (-2, 2):
        xv, yv = int(nx_ + dxn * abs(lx)), int(ny_)
        if 0 <= xv < W and 0 <= yv < H and body[yv, xv]:
            a[yv, xv, :3] = K.rgb('ink')
    return a


@rprop('black_axolotl', anchor='none')
def black_axolotl():
    return [frame(f) for f in range(N)]
