"""Inside the cook-room furnace, animated, 12 frames that loop (same sprite boxes as the pack:
180 x 125 at scene (50, 225), drawn into the mouth of remake_room_counter's furnace).

  furnace_fire   drawn before the fire spirit: the firebrick at the back, lit from the bed and
                 blackened at the crown, the inner face of the right-hand wall catching the glow, two
                 charred logs lying across the back of the bed (alligator char with glowing seams,
                 grey ash on top, glowing cut ends), a deep bed of coal, flames licking up from the
                 logs at the sides (the middle is left clear for the spirit), sparks, and smoke that
                 curls up, spills out of the arch and pools under the wooden top.
  furnace_coals  the front row of coals and a few loose embers, drawn over the spirit so it sits
                 down in the bed rather than on top of it.

Everything is palette colour except the smoke, which has partial alpha in four steps."""
import math
import random
import numpy as np
from pixel import Canvas, PAL, RAMPS
from remake_room_counter import MOUTH, HEARTH_TOP, mouth_mask, STONE_TOP
from remake_room_kit import hashf, vnoise, sh, grow

NF = 12
FX0, FY0 = 50, 225                       # sprite origin in the scene (as scene.json's furnace_fire)
FW, FH = 180, 125
BED = MOUTH['bottom'] - 2                # bottom of the coal bed
HEAT = ['ink', 'wood0', 'red0', 'fire0', 'fire1', 'fire2', 'fire3', 'fire4', 'fire5']
HEATC = np.array([PAL[n] for n in HEAT], np.uint8)
YY, XX = np.mgrid[0:FH, 0:FW].astype(float)
SX, SY = XX + FX0, YY + FY0              # scene coordinates of every sprite pixel
MOUTHM = mouth_mask()[FY0:FY0 + FH, FX0:FX0 + FW]
HEARTH_SLOT = dict(x=MOUTH['x0'], y=MOUTH['top'], w=MOUTH['x1'] - MOUTH['x0'], h=MOUTH['bottom'] - MOUTH['top'],
                   spring=MOUTH['spring'], cx=MOUTH['cx'], bed_y=BED - 9, bed_bottom=BED)


def _t(f, k=1, ph=0.0):
    return math.sin(2 * math.pi * f * k / NF + ph)


def _paint(img, m, idx):
    """Write heat index idx (scalar or array) where m."""
    ii = np.clip(np.broadcast_to(np.asarray(idx), m.shape)[m], 0, len(HEAT) - 1).astype(int)
    img[m, :3] = HEATC[ii]
    img[m, 3] = 255


def _put(img, m, name):
    img[m] = (*PAL[name], 255)


# ---------------------------------------------------------------- the firebox
def _firebox(img, f):
    flick = 0.88 + 0.08 * _t(f) + 0.04 * _t(f, 3, 1.0)
    gx, gy = MOUTH['cx'] + 4, BED - 6
    d = np.hypot((SX - gx) / 80.0, (SY - gy) / 64.0)
    g = flick * np.clip(1 - d, 0, 1) ** 1.05 * 1.3
    # firebrick courses, 7 high, 14 long, a slight bow toward the crown
    row = np.floor((SY - MOUTH['top']) / 7)
    mort = (np.mod(SY - MOUTH['top'], 7) == 6) | (np.mod(SX + (row % 2) * 7, 14) == 0)
    g = g - 0.13 * mort
    g = g - 0.06 * (hashf(np.floor((SX + (row % 2) * 7) / 14), row, 3.0) > 0.6)   # each brick its own tone
    # the right-hand inner wall faces the fire: brighter, its courses running back to the left
    side = SX > MOUTH['x1'] - 15 + (SY - MOUTH['spring']) * 0.0
    g = np.where(side, g + 0.14 - 0.02 * (MOUTH['x1'] - SX), g)
    sidem = side & (np.mod(SY - MOUTH['top'] + (SX - MOUTH['x1']) * 0.35, 7) < 1)
    g = g - 0.12 * sidem
    # the crown is black with soot
    g = g - 0.5 * np.clip((MOUTH['top'] + 20 - SY) / 18.0, 0, 1)
    idx = np.digitize(g, [0.1, 0.22, 0.36, 0.5, 0.66, 0.84])
    _paint(img, MOUTHM, idx)
    # the edge of the opening: a dark band where the arch and jambs shade the box
    edge = MOUTHM & ~(sh(MOUTHM, 0, 4) & sh(MOUTHM, 0, -4) & sh(MOUTHM, 4, 0))
    cur = np.zeros(MOUTHM.shape, int)
    for k, c in enumerate(HEATC):
        cur[np.all(img[..., :3] == c, axis=2) & MOUTHM] = k
    _paint(img, edge, np.maximum(0, cur - 1))


# ---------------------------------------------------------------- logs
LOGS = [dict(x0=MOUTH['x0'] + 2, y0=BED - 27, x1=MOUTH['cx'] + 14, y1=BED - 19, r=6.5, ph=0.4),
        dict(x0=MOUTH['cx'] - 10, y0=BED - 18, x1=MOUTH['x1'] - 2, y1=BED - 28, r=7.0, ph=2.2)]


def _log(img, L, f):
    ax, ay = L['x1'] - L['x0'], L['y1'] - L['y0']
    ln = math.hypot(ax, ay)
    ux, uy = ax / ln, ay / ln
    s = (SX - L['x0']) * ux + (SY - L['y0']) * uy                     # along the log
    t = (SX - L['x0']) * -uy + (SY - L['y0']) * ux                    # across it (+ = lower)
    r = L['r']
    m = (s >= 0) & (s <= ln) & (np.abs(t) <= r) & MOUTHM
    # alligator char: blocks along the log, offset course by course across it
    band = np.floor((t + r) / 3.4)
    cell = np.floor((s + band * 3.1) / 6.5)
    crack = (np.mod(s + band * 3.1, 6.5) < 1.0) | (np.mod(t + r, 3.4) < 0.8)
    breathe = 0.5 + 0.5 * np.sin(2 * math.pi * f / NF + hashf(cell, band, L['ph']) * 6.28)
    under = (t / r + 1) / 2                                          # 0 top .. 1 underside (on the coals)
    idx = np.where(crack, 4 + np.round(breathe * 2 + under * 1.4), np.where(under > 0.82, 3, 1))
    idx = np.where(~crack & (t < -r * 0.45) & (hashf(cell, band, 7.0) > 0.35), -1, idx)   # ash on top
    endglow = (s < 2.5) | (s > ln - 2.5)
    idx = np.where(endglow & m, np.where(np.abs(t) < r * 0.45, 7, 5) + (breathe > 0.6), idx)
    _paint(img, m & (idx >= 0), np.maximum(idx, 0))
    ashm = m & (idx < 0)
    _put(img, ashm, 'stone2')
    _put(img, ashm & (t < -r * 0.75), 'stone3')
    _paint(img, m & ~sh(m, 1, 0) & ~ashm, 1)                         # the log's dark upper edge


# ---------------------------------------------------------------- coal
def _lumps(seed, n, ymin, ymax, front=False):
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        x = rng.uniform(MOUTH['x0'] + 4, MOUTH['x1'] - 4)
        y = rng.uniform(ymin, ymax)
        centre = 1 - abs(x - MOUTH['cx']) / (MOUTH['x1'] - MOUTH['cx'])
        heat = min(1.0, rng.uniform(0.2, 0.7) + centre * 0.35 + (0.12 if not front else 0))
        out.append(dict(x=x, y=y, rx=rng.uniform(4.5, 8.5), ry=rng.uniform(3.0, 5.2), heat=heat,
                        ph=rng.uniform(0, 6.28), k=rng.choice((1, 1, 2)), ash=rng.random() < 0.4,
                        tilt=rng.uniform(-0.3, 0.3)))
    out.sort(key=lambda l: l['y'])
    return out


BACK_LUMPS = _lumps(51, 30, BED - 14, BED - 3)
FRONT_LUMPS = _lumps(52, 11, BED - 3, BED + 1, front=True)


def _lump(img, l, f, clip):
    """A coal: a dark rounded lump, ash-grey on its lit upper-left shoulder, glowing in its cracks
    and from underneath; the hottest glow right through."""
    h = l['heat'] * (0.8 + 0.2 * _t(f, l['k'], l['ph']))
    u = (SX + 0.5 - l['x']) / l['rx']
    v = (SY + 0.5 - l['y']) / l['ry']
    u2 = u + l['tilt'] * v
    rr = np.abs(u2) ** 2.4 + np.abs(v) ** 2.1
    m = (rr <= 1) & clip
    if not m.any():
        return
    under = v + 0.25 * np.abs(u)
    sa = math.cos(l['ph'] * 3.0)
    crack = (np.abs(u * sa + v * math.sin(l['ph'] * 3.0) + 0.15 * np.sin(u * 4 + l['ph'])) < 0.11) & (rr < 0.7)
    idx = np.full(m.shape, -1)
    if h > 0.86:
        idx = np.where(rr < 0.3, 8, np.where(rr < 0.7, 7, 6))
    else:
        idx = np.where(crack & (h > 0.4), np.where(h > 0.62, 7, 6), idx)
        g = h * (0.55 + 0.6 * np.maximum(0, under))
        idx = np.where((idx < 0) & (g > 0.62) & (under > 0.2), np.where(g < 0.8, 5, 6), idx)
        idx = np.where((idx < 0) & (g > 0.45) & (under > 0.35), 4, idx)
    lit = (v < -0.3) & (u < 0.25)
    body = m & (idx < 0)
    _paint(img, m & (idx >= 0), np.maximum(idx, 0))
    img[body] = (*PAL['stone0'], 255)
    img[body & (v > 0.35)] = (*PAL['ink'], 255)
    img[body & lit] = (*PAL['stone2' if l['ash'] else 'stone1'], 255)
    img[body & lit & (v < -0.65) & (u < -0.1) & l['ash']] = (*PAL['stone3'], 255)


# ---------------------------------------------------------------- flames, sparks, smoke
FLAMES = [(MOUTH['x0'] + 11, 26, 0.3, 1), (MOUTH['x0'] + 22, 19, 2.0, 2), (MOUTH['x1'] - 12, 28, 1.2, 1),
          (MOUTH['x1'] - 24, 20, 4.1, 2), (MOUTH['cx'] - 33, 13, 5.0, 1), (MOUTH['cx'] + 36, 14, 3.3, 1),
          (MOUTH['x0'] + 4, 14, 3.7, 2), (MOUTH['x1'] - 5, 15, 0.9, 2)]


def _flame(img, x, base, hgt, f, ph, k):
    """A tongue of flame: a hot core, an orange body, red tips that break off."""
    h = hgt * (0.7 + 0.3 * abs(_t(f, k, ph)))
    sway = _t(f, 1, ph) * 2.0
    t = (base - SY) / h
    cx = x + sway * np.clip(t, 0, 1) ** 2 + 0.8 * np.sin(t * 5 + 2 * math.pi * f / NF * k + ph)
    w = (1 - np.clip(t, 0, 1)) ** 0.9 * (2.2 + hgt * 0.1) * np.where(t < 0.15, 0.7 + t * 2, 1)
    d = np.abs(SX + 0.5 - cx) / np.maximum(0.6, w)
    m = (t >= 0) & (t <= 1) & (d <= 1) & MOUTHM
    idx = np.where((d < 0.35) & (t < 0.45), 8, np.where(d < 0.62, 7, np.where(t < 0.75, 6, 5)))
    _paint(img, m, idx)
    # a scrap of flame torn off above the tip
    tip_y = base - h - 2 - (f * k + int(ph * 3)) % 4
    tm = (np.abs(SY - tip_y) < 1) & (np.abs(SX - x - sway) < 1) & MOUTHM
    _paint(img, tm, 5)


def _sparks(img, f):
    rng = random.Random(90)
    for i in range(11):
        xs, ph = rng.uniform(MOUTH['x0'] + 8, MOUTH['x1'] - 8), rng.uniform(0, 1)
        a = (f / NF + ph) % 1.0
        y = BED - 16 - a * 78
        x = xs + math.sin(a * 6 + i) * 4
        if a < 0.85:
            c = 8 if a < 0.3 else (7 if a < 0.6 else 5)
            px, py = int(x) - FX0, int(y) - FY0
            if 0 <= px < FW and 0 <= py < FH:
                img[py, px] = (*HEATC[c], 255)
                if a < 0.25 and py + 1 < FH:
                    img[py + 1, px] = (*HEATC[c - 2], 255)       # a short trail


def _smoke(f):
    rng = random.Random(77)
    streams = [(rng.uniform(MOUTH['x0'] + 14, MOUTH['x1'] - 14), rng.uniform(0, 1), rng.uniform(0, 6.28))
               for _ in range(9)]
    D = np.zeros((FH, FW))
    top_exit = MOUTH['top'] + 6
    lip = HEARTH_TOP[1] + 9
    K = 3
    for (xs, ph, wph) in streams:
        for j in range(K):
            a = (f / (K * NF) + ph + j / K) % 1.0
            y = (BED - 26) - a * (BED - 26 - (lip - 2))
            inside = y > top_exit
            pull = min(1.0, a * 2.2)
            x = xs + (MOUTH['cx'] + (xs - MOUTH['cx']) * 0.35 - xs) * pull
            x += math.sin(a * 9 + wph) * 3.5 * a
            if y < lip + 12:
                x += math.copysign(1, xs - MOUTH['cx'] + 0.01) * (lip + 12 - y) / 12 * 26
            r = 4 + 10 * a
            amp = min(1.0, a / 0.12) * (1 - max(0.0, (a - 0.74) / 0.26)) * (0.6 if inside else 1.05)
            D += amp * np.exp(-(((SX + 0.5 - x) ** 2) / (r * r * 1.3) + ((SY + 0.5 - y) ** 2) / (r * r)) * 1.6)
    warp = np.sin(XX * 0.35 + YY * 0.22 + 2 * math.pi * f / NF) * 0.18 + np.sin(YY * 0.5 - 2 * math.pi * f / NF) * 0.12
    D = D * (1 + warp)
    D[SY > MOUTH['spring'] + 6] *= 0.3                         # it rises; the bed itself stays clear
    out = np.zeros((FH, FW, 4), np.uint8)
    done = np.zeros((FH, FW), bool)
    for th, c, al in ((1.1, 'smoke1', 175), (0.72, 'smoke2', 140), (0.42, 'cloud0', 100), (0.2, 'cloud1', 56)):
        m = (D > th) & ~done
        out[m, :3] = PAL[c]
        out[m, 3] = al
        done |= m
    faint = (out[..., 3] == 56) & ((XX + YY) % 2 == 0)
    out[faint] = 0
    return out


def fire_frame(f):
    img = np.zeros((FH, FW, 4), np.uint8)
    _firebox(img, f)
    for (x, hgt, ph, k) in FLAMES[:4]:                        # flames behind the logs
        _flame(img, x, BED - 22, hgt + 6, f, ph, k)
    for L in LOGS:
        _log(img, L, f)
    for (x, hgt, ph, k) in FLAMES:                            # and licking up in front of them
        _flame(img, x, BED - 12, hgt, f, ph + 1.3, k)
    for l in BACK_LUMPS:
        _lump(img, l, f, MOUTHM)
    _sparks(img, f)
    sm = _smoke(f)
    m = sm[..., 3] > 0
    al = sm[..., 3:4].astype(np.float32) / 255.0
    solid = img[..., 3] > 0
    blended = img[..., :3] * (1 - al) + sm[..., :3] * al
    inside = m & solid
    img[inside, :3] = np.clip(blended[inside], 0, 255).astype(np.uint8)
    outside = m & ~solid & (SY < STONE_TOP + 40)
    img[outside] = sm[outside]
    return img


def coals_frame(f):
    img = np.zeros((FH, FW, 4), np.uint8)
    clip = MOUTHM | ((SY >= MOUTH['bottom'] - 3) & (SY < MOUTH['bottom'] + 1) & (SX >= MOUTH['x0'] + 2) & (SX < MOUTH['x1'] - 2))
    for l in FRONT_LUMPS:
        _lump(img, l, f, clip)
    # a couple of embers tumbled onto the hearth slab
    for (ex, ey, ph) in ((MOUTH['cx'] - 22, MOUTH['bottom'] + 1, 0.5), (MOUTH['cx'] + 15, MOUTH['bottom'] + 2, 2.5)):
        g = 0.5 + 0.5 * _t(f, 1, ph)
        px, py = int(ex - FX0), int(ey - FY0)
        if 0 <= py < FH:
            img[py, px] = (*HEATC[6 + int(g > 0.5)], 255)
            img[py, px + 1] = (*PAL['stone0'], 255)
    return img


def _cv(a):
    cv = Canvas(FW, FH)
    cv.a = a
    return cv


def fire_frames():
    return [_cv(fire_frame(f)) for f in range(NF)]


def coals_frames():
    return [_cv(coals_frame(f)) for f in range(NF)]


if __name__ == '__main__':
    import sys
    from PIL import Image
    out = sys.argv[1] if len(sys.argv) > 1 else '/tmp/fire.png'
    fr = fire_frames()
    co = coals_frames()
    sheet = Image.new('RGBA', (FW * NF, FH * 2))
    for i in range(NF):
        sheet.paste(fr[i].image(), (i * FW, 0))
        sheet.paste(co[i].image(), (i * FW, FH))
    sheet.save(out)
