"""30_foreground and 40_light_overlay, remade (2560 x 360, 8 frames each).

  foreground  the posts between the rooms, nearest of all and so in shade: squared red-lacquered
              timber with chamfered arrises (the left one catching the light), lacquer worn through
              to the wood along the arrises and where hands touch, long checking cracks, brass
              bands with rivets and verdigris, a stone foot with moss, a paper charm on one post;
              ivy hanging from the top, leaf by leaf, swaying; dark leafy plants in the near corners.
  light       kept modest (a separate lighting pass lights the rooms properly): sun shafts from
              the windows with dust turning in them, the hearth glow flickering, the bedroom
              lantern's glow, and a faint sky reflection across the window glass."""
import math
import random
import numpy as np
import moss
from pixel import Canvas, PAL, RAMPS
from layout import W, H, WIN_MAIN, WIN_ROUND, WIN_BELL, FLOOR, POSTS, POST_W
from remake_room_kit import hashf, vnoise, sh, grow, shrink, selout, Paint, put
from remake_room_counter import MOUTH
import woodgrain as WG

F = 8
YY, XX = np.mgrid[0:H, 0:W].astype(float)


# ---------------------------------------------------------------- posts
def posts():
    rng = random.Random(31)
    P = Paint(H, W)
    for pi, px in enumerate(POSTS):
        x0 = px - POST_W // 2
        m = (XX >= x0) & (XX < x0 + POST_W) & (YY < H - 14)
        c = XX - x0
        # chamfered square timber: lit left chamfer, a broad face shaded to the right, dark right chamfer
        prof = np.select([c < 1, c < 2, c < 4, c < 5, c < 9, c < 16, c < 21, c < 23, c < 25],
                         [0, 2, 3, 2, 2, 1, 1, 0, 0], 0)
        P.fill(m, 'red', prof)
        lv = WG.levels(YY * 1.0 + px, c, px * 0.013, POST_W, ring=3.6)
        P.add(m & (c > 4) & (c < 21) & (lv <= -2), -1)
        P.add(m & (c > 4) & (c < 21) & (lv == 1) & (hashf(np.floor(YY / 5), px) < 0.5), 1)
        P.fill(m & (c < 1), 'ink', 0)
        P.fill(m & (c >= POST_W - 1), 'ink', 0)
        # lacquer worn through along the lit arris, and where hands rub at mid height
        wear = m & (c >= 2) & (c < 4) & (vnoise(YY / 9.0, 1.0, px * 0.1) > 0.55)
        P.fill(wear, 'wood', 3)
        P.fill(wear & (c == 3), 'wood', 2)
        rub = m & (c > 4) & (c < 18) & (np.abs(YY - 200 - 10 * math.sin(px)) < 26) & \
            (vnoise(XX / 2.5, YY / 7.0, px * 0.3) > 0.62)
        P.fill(rub, 'wood', 2)
        P.fill(rub & ~sh(rub, 0, 1), 'wood', 3)
        P.fill(sh(rub, -1, 0) & m & ~rub, 'red', 3)
        # checking: long cracks along the grain, each with a lit lip
        for k in range(2):
            cx0 = x0 + rng.randint(7, 18)
            y0, ln = rng.randint(20, 150), rng.randint(60, 150)
            cr = m & (np.abs(XX - cx0 - 1.3 * np.sin((YY - y0) / 21.0 + k)) < 0.5) & (YY > y0) & (YY < y0 + ln)
            P.fill(cr, 'ink', 0)
            P.fill(sh(cr, 0, 1) & m & ~cr, 'red', 3)
        # brass bands
        for by in (24, H - 64):
            b = (XX >= x0 - 1) & (XX < x0 + POST_W + 1) & (YY >= by) & (YY < by + 7)
            bc = XX - x0
            P.fill(b, 'gold', 1)
            P.fill(b & (YY == by), 'gold', 3)
            P.fill(b & (YY == by + 1), 'gold', 2)
            P.fill(b & (YY == by + 5), 'gold', 0)
            P.fill(b & (YY == by + 6), 'ink', 0)
            P.fill(b & (bc < 4) & (YY > by) & (YY < by + 5), 'gold', 2)
            P.fill(b & (bc > POST_W - 6) & (YY > by + 1), 'gold', 0)
            for rx in range(x0 + 3, x0 + POST_W - 1, 6):
                P.fill((XX == rx) & (YY == by + 3), 'gold', 4)
                P.fill((XX == rx + 1) & (YY == by + 4), 'gold', 0)
            ver = b & (YY >= by + 4) & (vnoise(XX / 3.0, YY / 2.0, by + px) > 0.62)
            P.fill(ver, 'teal', 2)
            P.fill(ver & (YY == by + 5), 'teal', 1)
            P.fill((XX == x0 + rng.randint(6, 18)) & (YY == by + 2), 'gold', 4)     # a bright dent
        # stone foot
        fm = (XX >= x0 - 5) & (XX < x0 + POST_W + 5) & (YY >= H - 14)
        P.fill(fm, 'stone', 1)
        P.fill(fm & (YY == H - 14), 'stone', 3)
        P.fill(fm & (YY == H - 13), 'stone', 2)
        P.fill(fm & (XX == x0 - 5), 'stone', 2)
        P.fill(fm & (XX >= x0 + POST_W + 3), 'stone', 0)
        P.fill(fm & (YY >= H - 3), 'stone', 0)
        ch = fm & (np.abs(XX - (x0 + 4 + pi * 3)) < 2) & (YY < H - 10)
        P.fill(ch, 'stone', 0)                                                 # a chip off the edge
        P.add(m & (YY > H - 22), -1)                                           # damp, dark foot of the post
    cv = Canvas(W, H)
    cv.a = P.render()
    # a paper charm pasted on the post between the seating and tea rooms, curling, half torn
    ox, oy = 1280 - 4, 92
    for yy in range(0, 26):
        for xx in range(0, 8):
            if yy > 21 and (xx + yy) % 3 == 0:
                continue
            c = 'paper3' if xx > 0 else 'paper2'
            if yy == 0 or xx == 7:
                c = 'paper2'
            cv.px(ox + xx, oy + yy, c)
    for (gx, gy) in ((3, 4), (4, 4), (3, 5), (2, 7), (3, 8), (4, 9), (3, 11), (4, 12), (3, 14), (2, 15), (4, 15)):
        cv.px(ox + gx, oy + gy, 'ink')
    for (gx, gy) in ((2, 18), (3, 18), (4, 18), (2, 19), (4, 19), (2, 20), (3, 20), (4, 20)):
        cv.px(ox + gx, oy + gy, 'red3')
    cv.px(ox + 7, oy + 24, 'paper4'); cv.px(ox + 6, oy + 25, 'paper4')        # the curl
    for yy in range(oy + 1, oy + 26):
        cv.px(ox + 8, yy, 'red0')
    for pi, px in enumerate(POSTS):
        x0 = px - POST_W // 2
        moss.along(cv, rng, x0 - 5, x0 + POST_W + 5, H - 14, 'ledge', every=(1, 4), size=(10, 18), height=(3, 8),
                   spores=0.4)
        moss.patches(cv, rng, (x0 + 2, H - 90, x0 + POST_W - 2, H - 18), 3, size=(7, 13))
        moss.patches(cv, rng, (x0 + 2, 34, x0 + POST_W - 2, 150), 2, size=(6, 11))
    return cv


# ---------------------------------------------------------------- ivy
def _leaf_stamp(size, lit_side):
    """An ivy leaf: three soft lobes, lit on its upper-left half, a darker vein."""
    s = size
    yy, xx = np.mgrid[0:s + 2, 0:s + 2].astype(float) - (s + 1) / 2
    r = np.hypot(xx, yy * 1.05)
    ang = np.arctan2(yy, xx)
    lobe = s / 2 * (0.78 + 0.22 * np.cos(3 * (ang + math.pi / 2)))
    m = r <= lobe
    lit = (-xx * 0.6 - yy * 0.8) > 0
    return m, lit, (np.abs(xx) < 0.6) & (yy > -s / 3)


def ivy_frame(f, strands, rng_seed=5):
    cv = Canvas(W, H)
    a = cv.a
    for (x, y0, ln, ph, side0) in strands:
        pts = []
        for j in range(ln):
            t = j / ln
            xx = x + math.sin(2 * math.pi * f / F + ph) * 2.2 * t * t + 1.2 * math.sin(j * 0.13 + ph)
            pts.append((int(round(xx)), y0 + j))
        for (px_, py_) in pts:
            if 0 <= px_ < W and 0 <= py_ < H:
                a[py_, px_] = (*PAL['leaf1'], 255)
        side = side0
        for j in range(4, ln, 6):
            px_, py_ = pts[j]
            side = -side
            size = 5 if j < ln - 12 else 4
            m, lit, vein = _leaf_stamp(size, side)
            ox_, oy_ = px_ + side * (size // 2 + 1) - (size + 2) // 2, py_ - (size + 2) // 2 + 1
            hh, ww = m.shape
            for yy in range(hh):
                for xx in range(ww):
                    if m[yy, xx]:
                        X, Y = ox_ + xx, oy_ + yy
                        if 0 <= X < W and 0 <= Y < H:
                            c = 'leaf4' if lit[yy, xx] else 'leaf2'
                            if vein[yy, xx]:
                                c = 'leaf1'
                            if lit[yy, xx] and (xx + yy) % 5 == 0:
                                c = 'leaf3'
                            a[Y, X] = (*PAL[c], 255)
    cv.a = selout(a)
    return cv


def foreground():
    rng = random.Random(900)
    base = posts()
    strands = []
    for cx in POSTS[1:-1]:
        for k in range(rng.randint(4, 6)):
            strands.append((cx + rng.randint(-POST_W // 2 - 4, POST_W // 2 + 4), 0, rng.randint(40, 120),
                            rng.uniform(0, 6.28), rng.choice((-1, 1))))
    from leaves import leafy
    DARK_GREEN = ['ink', 'leaf0', 'leaf0', 'leaf1', 'leaf2', 'leaf3']
    plant, ox, oy, _ = leafy(rng, [(0, 0, 44, 32), (-26, 18, 28, 22), (30, 22, 24, 20)], DARK_GREEN,
                             leaf_len=(9, 14), droop=0.1)
    plant2, ox2, oy2, _ = leafy(rng, [(0, 0, 34, 28), (22, 12, 22, 18)], DARK_GREEN, leaf_len=(9, 13), droop=0.1)
    frames = []
    for f in range(F):
        cv = base.copy()
        cv.blit(ivy_frame(f, strands), 0, 0)
        sw = int(round(math.sin(2 * math.pi * f / F)))
        cv.blit(plant, 12 - ox + sw, H + 8 - oy)
        cv.blit(plant2, W - 14 - ox2 + sw, H + 14 - oy2)
        frames.append(cv)
    return frames


# ---------------------------------------------------------------- light
WARM = (255, 236, 190)
FIRE = (255, 150, 60)
LANTERN = (255, 150, 60)


def _glass():
    from remake_room_shell import bell_halfwidth
    glass = np.zeros((H, W), bool)
    glass[WIN_MAIN['y']:WIN_MAIN['y'] + WIN_MAIN['h'], WIN_MAIN['x']:WIN_MAIN['x'] + WIN_MAIN['w']] = True
    glass |= (XX - WIN_ROUND['cx']) ** 2 + (YY - WIN_ROUND['cy']) ** 2 < (WIN_ROUND['r'] - 2) ** 2
    for y in range(WIN_BELL['top'], WIN_BELL['bottom']):
        hw = bell_halfwidth(y)
        if hw > 0:
            glass[y, int(WIN_BELL['cx'] - hw):int(WIN_BELL['cx'] + hw)] = True
    return glass


def light(open_mask=None):
    """F frames of RGBA light (normal blend). open_mask: the pixels where the outside shows."""
    glass = _glass() if open_mask is None else open_mask
    A = np.zeros((H, W))                     # alpha 0..1 of warm sun light
    wx, wy, ww, wh = WIN_MAIN['x'], WIN_MAIN['y'], WIN_MAIN['w'], WIN_MAIN['h']
    throw = 96
    for k in range(4):                       # one shaft per sash, slanting down to the right
        x0, x1 = wx + ww * k // 4 + 6, wx + ww * (k + 1) // 4 - 6
        t = np.clip((YY - wy) / (312 - wy), 0, 1)
        off = t * throw
        inside = (XX >= x0 + off) & (XX < x1 + off) & (YY >= wy) & (YY < 312)
        edge = np.minimum(XX - (x0 + off), (x1 + off) - XX)
        a = 0.12 * (1 - t * 0.55) * np.where(edge > 4, 1.0, 0.55)
        mun = np.abs(YY - (wy + 87 + t * 0)) < 0                     # (the muntins' shadows are too thin to show)
        A = np.maximum(A, np.where(inside & ~mun, a, 0))
    t = np.clip((YY - WIN_ROUND['cy']) / (FLOOR + 14 - WIN_ROUND['cy']), 0, 1)
    r = WIN_ROUND['r'] * (0.9 - 0.25 * t)
    c = WIN_ROUND['cx'] + t * 60
    A = np.maximum(A, np.where((YY >= WIN_ROUND['cy']) & (YY < FLOOR + 14) & (np.abs(XX - c) < r),
                               0.086 * (1 - t) ** 1.5, 0))
    t = np.clip((YY - WIN_BELL['bottom'] + 30) / (FLOOR + 20 - WIN_BELL['bottom'] + 30), 0, 1)
    c = WIN_BELL['cx'] + t * 50
    A = np.maximum(A, np.where((YY >= WIN_BELL['bottom'] - 30) & (YY < FLOOR + 20) & (np.abs(XX - c) < WIN_BELL['hw'] * (0.8 - 0.2 * t)),
                               0.07 * (1 - t) ** 1.4, 0))
    A[glass] = 0
    base = np.zeros((H, W, 4), np.uint8)
    base[..., :3] = WARM
    base[..., 3] = np.round(A * 255).astype(np.uint8)
    # glass: a faint reflection, two diagonal bands of sky light, brighter toward the top
    d = XX + YY * 0.9
    band = (np.abs((d % 150) - 40) < 9).astype(float) + (np.abs((d % 150) - 62) < 3).astype(float) * 0.7
    top = np.clip(1.2 - (YY - 60) / 160.0, 0.35, 1.0)
    al = (band * top * 30).astype(int)
    sel = glass & (al > 0)
    base[sel, 0], base[sel, 1], base[sel, 2] = 236, 246, 255
    base[sel, 3] = np.maximum(base[sel, 3], al[sel])
    # the bedroom lantern's glow
    lx, ly = 2441, 80
    g = np.clip(1 - np.hypot(XX - lx, (YY - ly) * 1.2) / 72, 0, 1)
    gl = (g * 40).astype(int)
    m = ~glass & (gl > base[..., 3])
    base[m, :3] = LANTERN
    base[m, 3] = gl[m]
    rng = random.Random(910)
    motes = [(rng.uniform(wx, wx + ww + 120), rng.uniform(wy, 300), rng.uniform(0, 6.28)) for _ in range(300)]
    motes += [(rng.uniform(WIN_ROUND['cx'] - 60, WIN_ROUND['cx'] + 120), rng.uniform(WIN_ROUND['cy'], 300),
               rng.uniform(0, 6.28)) for _ in range(80)]
    motes += [(rng.uniform(WIN_BELL['cx'] - 50, WIN_BELL['cx'] + 100), rng.uniform(WIN_BELL['bottom'] - 20, 290),
               rng.uniform(0, 6.28)) for _ in range(50)]
    fcx, fcy = MOUTH['cx'], MOUTH['bottom'] - 34
    frames = []
    for f in range(F):
        a = base.copy()
        flick = 0.84 + 0.16 * math.sin(2 * math.pi * f / F) + 0.07 * math.sin(2 * math.pi * 3 * f / F + 1)
        R_ = 150 * flick
        g = np.clip(1 - np.hypot(XX - fcx, (YY - fcy) * 1.1) / R_, 0, 1) ** 1.4
        gl = (64 * flick * g).astype(int)
        mm = ~glass & (gl > a[..., 3])
        a[mm, :3] = FIRE
        a[mm, 3] = gl[mm]
        for (mx, my, ph) in motes:
            x = int(mx + math.sin(2 * math.pi * f / F + ph) * 2)
            y = int(my - (f / F) * 3 + math.cos(ph))
            if 0 <= x < W and 0 <= y < H and base[y, x, 3] > 6 and not glass[y, x]:
                a[y, x] = (255, 250, 230, 150)
        cv = Canvas(W, H)
        cv.a = a
        frames.append(cv)
    return frames
