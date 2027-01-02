"""The things on the work table, drawn again one by one: carved stone mortar, chopping board with a knife and
picked leaves, handled basket of tea leaves, brass scale that rocks on its pivot.

    python table_props.py            into remake/props/room1, props_3x and parts/props_room1.json
    python table_props.py --sheet F  a close-up of all of them on linen, to look at
"""
import json, math, os, random, sys
import numpy as np
from PIL import Image
from room_polish import R, sway, N

STONE = [(26, 24, 38), (44, 42, 60), (68, 66, 86), (98, 96, 112), (134, 131, 140), (174, 169, 166), (214, 207, 192)]
WOOD = [(38, 20, 24), (64, 34, 32), (96, 54, 40), (132, 80, 50), (168, 110, 66), (202, 146, 88), (232, 186, 124)]
MAPLE = [(84, 48, 38), (124, 76, 48), (164, 110, 66), (198, 146, 90), (222, 178, 118), (240, 206, 150), (252, 232, 188)]
CANE = [(40, 22, 24), (72, 42, 30), (110, 68, 36), (150, 98, 46), (190, 134, 62), (222, 174, 92), (246, 214, 142)]
BRASS = [(48, 26, 26), (86, 50, 30), (132, 84, 36), (180, 124, 44), (220, 168, 66), (246, 212, 112), (255, 242, 190)]
STEEL = [(24, 26, 42), (44, 50, 70), (74, 82, 104), (112, 122, 142), (156, 166, 180), (204, 212, 218), (244, 248, 244)]
GREEN = [(12, 30, 34), (20, 50, 44), (30, 76, 48), (50, 108, 52), (86, 144, 58), (136, 180, 74), (196, 216, 120)]
DARK = (24, 12, 22)


class Art:
    def __init__(self, w, h):
        self.a = np.zeros((h, w, 4), np.uint8)
        self.w, self.h = w, h

    def px(self, x, y, c, al=255):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[y, x] = (*c[:3], al)

    def solid(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h and self.a[y, x, 3] == 255

    def line(self, pts, c):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
            for k in range(n + 1):
                self.px(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n, c)

    def outline(self, k=0.42):
        """A one-pixel edge in a darker tone of what it borders; left open to the light on the upper left."""
        s = self.a[..., 3] == 255
        src = self.a.copy()
        for y in range(self.h):
            for x in range(self.w):
                if s[y, x]:
                    continue
                for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):          # what lies above, left, right, below
                    if self.solid(x + dx, y + dy) and s[y + dy, x + dx]:
                        q = k if (dx, dy) in ((0, -1), (-1, 0)) else k + 0.16
                        self.a[y, x] = (*(int(v * q + d * 0.25) for v, d in zip(src[y + dy, x + dx, :3], DARK)), 255)
                        break

    def ground(self, cx, y, rx, ry=2.4):
        """Its shadow on the cloth: dark where it touches, thin further out to the right."""
        for yy in range(self.h):
            for xx in range(self.w):
                if self.a[yy, xx, 3]:
                    continue
                d = math.hypot((xx - cx - 1.5) / (rx + 2.5), (yy - y) / ry)
                if d < 1:
                    self.a[yy, xx] = (*DARK, 130 if d < 0.8 else 70)


def tone(ramp, v):
    return ramp[int(np.clip(math.floor(v), 0, len(ramp) - 1))]


def leaf(cv, x, y, ang, ln, wd, lv, clip=None):
    """One tea leaf, pointed, with its midrib, a lit half, a shaded half and a dark line under it."""
    ca, sa = math.cos(ang), math.sin(ang)
    R_ = int(ln) + 3
    ins = {}
    for dy in range(-R_, R_ + 1):
        for dx in range(-R_, R_ + 1):
            t, s = (dx * ca + dy * sa) / ln, -dx * sa + dy * ca
            s += 0.10 * ln * math.sin(math.pi * np.clip(t, 0, 1))
            if 0 <= t <= 1 and abs(s) <= wd * math.sin(math.pi * t ** 0.8) ** 0.8 + 0.32:
                ins[(dx, dy)] = (t, s)
    X, Y = int(round(x)), int(round(y))
    ok = lambda q, r: clip is None or clip(q, r)
    for (dx, dy) in ins:                                   # the gap of shade it leaves on the leaves below
        for q, r in ((1, 1), (0, 1), (1, 0)):
            if (dx + q, dy + r) not in ins and cv.solid(X + dx + q, Y + dy + r) and ok(X + dx + q, Y + dy + r):
                cv.px(X + dx + q, Y + dy + r, GREEN[max(0, int(lv) - 3)])
    up = ca >= 0                                           # which half faces the light from the upper left
    for (dx, dy), (t, s) in ins.items():
        if not ok(X + dx, Y + dy):
            continue
        v = lv + (0.9 if (s < 0) == up else -0.5)
        if abs(s) < 0.5 and 0.08 < t < 0.86 and ln > 5:
            v = lv + 1.9
        elif t > 0.88:
            v = lv - 0.4
        cv.px(X + dx, Y + dy, tone(GREEN, v))


def heap(cv, cx, base, rx, ht, seed, count, size=(6.5, 9), clip=None, blossoms=()):
    """Leaves one on another: dark ones deep in the pile, bright ones on the lit shoulder."""
    rng = random.Random(seed)
    for yy in range(int(base - ht), int(base) + 1):        # the dark inside of the pile
        for xx in range(int(cx - rx), int(cx + rx) + 1):
            if ((xx - cx) / rx) ** 2 + ((yy - base) / ht) ** 2 < 0.86 and (clip is None or clip(xx, yy)):
                cv.px(xx, yy, GREEN[1])
    spots = []
    for k in range(count):
        an, d = rng.uniform(0, math.pi), math.sqrt(rng.random())
        spots.append((cx + math.cos(an) * d * rx * 0.92, base - math.sin(an) * d * ht * 0.9, d))
    spots.sort(key=lambda p: -p[2] + rng.uniform(-0.25, 0.25))
    for x, y, d in spots:
        u, v = (x - cx) / rx, (base - y) / ht
        lv = 2.3 + 1.5 * v - 1.25 * u + rng.uniform(-0.7, 0.7)
        out = math.atan2(-(v + 0.25), u) if d > 0.55 else rng.uniform(0, 2 * math.pi)
        ang = out + rng.uniform(-0.7, 0.7)
        ln = rng.uniform(*size)
        leaf(cv, x - math.cos(ang) * ln * 0.4, y - math.sin(ang) * ln * 0.4, ang, ln, ln * 0.235, float(np.clip(lv + 0.55, 1.3, 4.7)), clip)
    for bx, by in blossoms:                                # tea flowers: five white petals, gold heart
        for dx, dy, c in ((0, -2, 2), (1, -2, 2), (-2, -1, 2), (-1, -1, 2), (2, -1, 1), (3, -1, 1), (-2, 0, 1), (-1, 0, 2), (2, 0, 1),
                          (-1, 1, 1), (0, 1, 1), (1, 1, 0), (2, 1, 0), (-1, 2, 0), (1, 2, 0)):
            cv.px(bx + dx, by + dy, ((196, 178, 168), (232, 222, 206), (255, 252, 240))[c])
        for dx, dy, c in ((0, -1, 5), (1, -1, 4), (0, 0, 4), (1, 0, 3)):
            cv.px(bx + dx, by + dy, BRASS[c])


# ------------------------------------------------------------------------------------------------- mortar
def mortar():
    cv = Art(54, 48)
    cx, ry_, rx, ry = 24, 20, 19.5, 5.4                    # the rim
    prof = lambda t: rx * (1.0 - 0.02 * t + 0.10 * math.sin(math.pi * min(1, t / 0.55)) * (t < 0.55)
                           - 0.50 * max(0, (t - 0.28) / 0.72) ** 1.7) if t < 0.86 else rx * 0.66
    body = 23
    rng = random.Random(5)
    pits = [(rng.uniform(-0.95, 0.95), rng.uniform(0.05, 0.95), rng.choice((1, 1, 2))) for _ in range(26)]
    for y in range(ry_, ry_ + body + 5):
        for x in range(cv.w):
            for_t = (y - ry_ - ry * 0.0)
            u0 = (x + 0.5 - cx) / rx
            if abs(u0) > 1.12:
                continue
            drop = math.sqrt(max(0, 1 - min(1, abs(u0)) ** 2)) * 4.2       # the curve of the bowl seen from above
            t = (for_t - drop) / (body - 4)
            if t > 1:
                continue
            r = prof(max(0, t))
            u = (x + 0.5 - cx) / r
            if abs(u) > 1:
                continue
            nx = u
            lv = 3.6 - 2.9 * nx - 1.1 * max(0, t - 0.25) * (1 if t < 0.86 else 0) - 1.3 * max(0, abs(nx) - 0.82) * 4 * (nx < 0)
            lv += 1.1 * (nx > 0.86)                        # light thrown back by the cloth
            th = math.asin(np.clip(u, -1, 1))
            if 0.02 < t < 0.10:
                lv -= 1.6                                  # under the lip
            elif 0.86 <= t < 0.92:
                lv += 0.9                                  # the foot ring
            elif 0.80 < t < 0.86:
                lv -= 1.5
            # a band of leaves cut into the stone
            if 0.17 < t < 0.60:
                s = (t - 0.385) / 0.215
                p = (th / 0.64 + 0.5) % 1 - 0.5
                if abs(s) > 0.86:
                    lv += -1.5 if s < 0 else 1.0           # a groove: its upper lip dark, its lower lip lit
                else:
                    e = abs(p + s * 0.14) / (0.34 * max(0.0, 1 - s * s * 1.15) ** 0.6 + 1e-6)
                    if e < 1:
                        lv += 0.9 if p < 0 else 0.0
                        if abs(p + s * 0.14) < 0.045:
                            lv -= 1.6
                    elif e < 1.35:
                        lv -= 1.7
            for pu, pt, pr in pits:
                if abs(u - pu) * r < pr * 0.6 and abs(t - pt) * body < 0.6 and not 0.14 < t < 0.63:
                    lv -= 1.0
            cv.px(x, y, tone(STONE, lv))
    for y in range(cv.h):                                   # the lip, thick, its top worn smooth
        for x in range(cv.w):
            dx, dy = x + 0.5 - cx, y + 0.5 - ry_
            e = math.hypot(dx / rx, dy / ry)
            i = math.hypot(dx / (rx - 3.4), (dy - 0.3) / (ry - 1.8))
            if e <= 1 and i > 1:
                lv = 5.1 - 1.5 * dx / rx + 0.5 * (dy > 0)
                if i < 1.12 and dy > 0:
                    lv += 0.9
                cv.px(x, y, tone(STONE, min(6.5, lv)))
            elif i <= 1:
                cv.px(x, y, tone(STONE, 0.4 + 1.5 * (dx / rx > 0.35) + 0.9 * (dx / rx > 0.62)))
    # crushed leaf in the bowl: bright paste with torn pieces, and whole leaves not yet ground
    inb = lambda x, y: math.hypot((x + 0.5 - cx) / (rx - 4.2), (y + 0.5 - ry_ - 0.6) / (ry - 2.3)) <= 1
    for y in range(cv.h):
        for x in range(cv.w):
            if inb(x, y) and y >= ry_ - 1 + abs(x - cx) * 0.05:
                cv.px(x, y, GREEN[4 if x < cx + 2 else 3])
    for x, y, c in ((13, 21, 5), (14, 21, 5), (17, 22, 6), (18, 22, 5), (21, 23, 5), (16, 20, 2), (20, 21, 2), (27, 22, 5),
                    (28, 22, 4), (30, 21, 2), (24, 20, 5), (25, 20, 5), (33, 21, 4)):
        if inb(x, y):
            cv.px(x, y, GREEN[c])
    leaf(cv, 12, 20, -0.5, 7, 1.5, 4)
    leaf(cv, 20, 22, 0.15, 6, 1.3, 4.2)
    # the pestle: turned wood, a knob at the end, leaning on the lip
    ax, ay, bx, by = 24, 21, 43.5, 3.5
    L = math.hypot(bx - ax, by - ay)
    dx, dy = (bx - ax) / L, (by - ay) / L
    for y in range(cv.h):
        for x in range(cv.w):
            px_, py_ = x + 0.5 - ax, y + 0.5 - ay
            t, s = px_ * dx + py_ * dy, -px_ * dy + py_ * dx
            if t < 0 or t > L + 3.4:
                continue
            r = 2.7 - 0.5 * t / L
            if t > L - 7:
                r = 1.7
            if t > L - 4:
                r = 3.3 * math.sqrt(max(0, 1 - ((t - L + 0.2) / 3.7) ** 2))
            if L - 9 < t <= L - 7:
                r = 2.9
            if abs(s) > r:
                continue
            q = s / max(r, 0.5)
            lv = 4.0 - 2.4 * q + (1.2 if -0.62 < q < -0.2 else 0)
            if int(t) in (6, 7, 12) and q > -0.2:
                lv -= 0.8                                  # the grain
            if L - 7.6 < t < L - 6.4:
                lv -= 1.4
            if t < 3:
                cv.px(x, y, GREEN[3 if q > 0 else 4])
                continue
            cv.px(x, y, tone(WOOD, lv))
    cv.outline()
    cv.ground(cx, 44, 15, 2.6)
    leaf(cv, 42, 43, -0.25, 8, 1.6, 3.6)                    # one that fell beside it
    return cv


# ------------------------------------------------------------------------------------------------- board
def board():
    cv = Art(92, 36)
    # top face: back edge y 12 from x 9..78, front edge y 25 from x 3..82; then the front edge, 5 high
    yb, yf, th = 12, 25, 5
    knots = ((30, 0.30), (63, 0.72))
    for y in range(yb, yf + th):
        s = min(1, (y - yb) / (yf - yb))
        l, r = 9 - 6 * s, 78 + 4 * s
        for x in range(math.ceil(l), int(r) + 1):
            if (y == yb and (x < l + 2 or x > r - 2)) or (y == yf + th - 1 and (x < l + 1 or x > r - 1)):
                continue
            u = (x - l) / (r - l) * 79
            if y < yf:
                strip = 0 if s < 0.30 else 1 if s < 0.40 else 2 if s < 0.70 else 1 if s < 0.80 else 3
                ramp, lv = (WOOD, 2.9) if strip == 1 else (MAPLE, (4.5, 0, 4.0, 4.7)[strip])
                lv -= 0.9 * u / 79
                g = math.sin(u * 0.16 + math.sin(u * 0.05 + strip * 2) * 2 + s * 31)
                lv -= 0.9 * (g > 0.80)
                for kx, ks in knots:
                    d = math.hypot((u - kx) / 4.5, (s - ks) * 6)
                    if strip != 1 and d < 1.3:
                        lv -= 1.3 if d < 0.45 or 0.85 < d < 1.15 else 0
                if u < 1.5:
                    lv += 0.8
                cv.px(x, y, tone(ramp, lv))
            else:
                k = y - yf
                lv = (6.2, 3.7, 3.3, 2.7, 1.7)[k] - 1.1 * u / 79
                if k and math.sin(u * 0.21 + k * 2.2) > 0.90:
                    lv -= 1.0
                cv.px(x, y, tone(MAPLE, lv))
    for x, y in ((40, 22), (41, 22), (42, 23), (48, 21), (49, 21), (36, 17), (37, 17), (52, 23)):       # old cuts
        cv.px(x, y, MAPLE[2])
    # the hanging hole at the right end, with its leather loop
    for y in range(16, 21):
        for x in range(71, 78):
            d = math.hypot((x - 74) / 3.1, (y - 18) / 1.9)
            if d < 1:
                cv.px(x, y, MAPLE[0] if y < 18.6 else MAPLE[1])
    cv.line([(74, 19), (78, 21), (82, 24), (84, 28), (83, 31), (80, 31), (80, 28), (78, 24), (75, 20)], WOOD[1])
    cv.line([(75, 19), (79, 21), (83, 24), (85, 28)], WOOD[3])
    cv.outline()
    cv.ground(43, 30.5, 41, 2.6)
    # the knife lying across: a broad blade with a polished edge and hammer marks, brass collar, dark handle
    def knife(x, y):                                       # along the blade 0..1 from heel to tip, across 0..1 from spine to edge
        ox, oy, ca, sa = 65.0, 14.0, math.cos(math.pi - 0.075), math.sin(math.pi - 0.075)
        return (x - ox) * ca + (y - oy) * sa, (x - ox) * sa * 1.0 - (y - oy) * ca
    for y in range(8, 30):
        for x in range(24, 92):
            t, s = knife(x + 0.5, y + 0.5)
            if 0 <= t <= 31:
                top = 0 if t < 22 else ((t - 22) / 9) ** 2 * 5.2
                if top <= s <= 8.0 - 0.02 * t:
                    lv = 2.9 if s < 4.6 else 4.3
                    if s < top + 1:
                        lv = 4.6                           # the spine
                    elif 4.6 <= s < 5.6:
                        lv = 5.2 if (int(t) // 3) % 2 else 4.0   # the wavy line of the temper
                    elif s >= 7.0:
                        lv = 6.3
                    elif s < 4.6 and ((int(t) * 7 + int(s) * 5) % 13) < 2:
                        lv = 2.0                           # hammer marks
                    if 9 < t < 13 and 1 < s:
                        lv += 1.2                          # a glint straight across
                    cv.px(x, y, tone(STEEL, lv))
            elif -2.6 <= t < 0 and 1.2 <= s <= 5.9:
                cv.px(x, y, tone(BRASS, 5.6 - 0.9 * (s - 1.2)))
            elif -22 <= t < -2.6 and 0.9 - (t < -17) * 0.3 <= s <= 6.1 + (t < -17) * 0.5:
                q = (s - 0.9) / 5.2
                lv = 4.4 - 3.4 * q + (0.9 if 0.16 < q < 0.36 else 0)
                if t < -20.6:
                    lv -= 1
                if int(t) in (-8, -14) and 2.6 < s < 4.4:
                    cv.px(x, y, BRASS[5 if s < 3.5 else 3])
                    continue
                cv.px(x, y, tone(WOOD, lv - 0.6))
    for x in range(30, 88):                                # the line of shade under blade and handle
        for y in range(30, 10, -1):
            if knife(x + 0.5, y - 0.5)[1] <= (8.0 if knife(x + 0.5, y)[0] > 0 else 6.3) < knife(x + 0.5, y + 0.5)[1]:
                t = knife(x + 0.5, y)[0]
                if -22 < t < 31 and cv.solid(x, y):
                    cv.px(x, y, WOOD[2])
                break
    heap(cv, 15, 22, 10.5, 13, 12, 24, (7, 9))
    for x, y, an, ln, lv in ((27, 24, 0.25, 7, 4), (6, 25, 2.6, 6, 3.6)):
        leaf(cv, x, y, an, ln, 1.4, lv)
    for x, y in ((37, 20), (40, 24), (43, 25), (45, 24), (47, 25), (51, 25), (35, 26)):       # cut ribbons
        cv.px(x, y, GREEN[5])
        cv.px(x + 1, y, GREEN[3])
    return cv


# ------------------------------------------------------------------------------------------------- basket
def basket():
    cv = Art(72, 76)
    cx, ry_, rx, ry, ht = 35, 42, 29.5, 6.2, 26
    # the handle's far side goes up behind the leaves
    arch = lambda p: (cx - math.cos(p) * 27.5, 41 - math.sin(p) * 37)
    def handle():
        pts = [arch(math.pi * k / 220) for k in range(221)]
        for k, (x, y) in enumerate(pts):
            nx, ny = (x - cx) / 27.5, (y - 41) / 37
            n = math.hypot(nx, ny) + 1e-6
            nx, ny = nx / n, ny / n
            for j in range(-5, 6):
                s = j * 0.5
                wrap = math.sin((k / 220) * 74 + s * 1.3)       # split cane wound round it
                lv = 3.5 - 1.5 * (nx * s * 0.55 * 1 + ny * s * 0.5) * -1 * (-1) + 1.25 * (wrap > 0.1) - 1.3 * (wrap < -0.65) - 0.8 * nx
                cv.px(x + nx * s, y + ny * s, tone(CANE, lv))
    handle()
    body = {}
    for y in range(ry_, ry_ + ht + 8):
        for x in range(cv.w):
            u0 = (x + 0.5 - cx) / rx
            if abs(u0) > 1:
                continue
            drop = math.sqrt(1 - u0 * u0) * ry
            t = (y + 0.5 - ry_ - drop) / (ht - 1)
            r = rx * (1 + 0.035 * math.sin(math.pi * np.clip(t, 0, 1)) - 0.15 * np.clip(t, 0, 1) ** 1.6)
            u = (x + 0.5 - cx) / r
            if t > 1 or t < -0.3 or abs(u) > 1:
                continue
            th = math.asin(u)
            col = (th + math.pi / 2) / math.pi * 13           # stakes round the front
            row = t * 6.6
            ci, ri = math.floor(col), math.floor(row)
            fc, fr = col - ci, row - ri
            over = (ci + ri) % 2 == 0
            lv = 3.55 - 1.75 * u
            if over:                                       # a flat weaver passing in front: rounded, lit on its upper edge
                lv += 1.25 if fr < 0.36 else 0.15 if fr < 0.74 else -1.7
                lv -= 1.1 * (fc < 0.12 or fc > 0.88)
            else:                                          # the stake, with the weaver gone behind it
                lv += -0.55 if 0.25 < fc < 0.62 else -1.5
                lv -= 0.9 * (fr > 0.72)
            lv += 0.9 * (u > 0.93) - 0.9 * max(0, t - 0.7)
            if ri in (2,) and over:                        # one dyed row
                body[(x, y)] = tone([(40, 14, 24), (70, 22, 32), (106, 34, 38), (144, 48, 44), (180, 72, 54), (208, 104, 74), (232, 146, 106)], lv)
            else:
                body[(x, y)] = tone(CANE, lv)
    for (x, y), c in body.items():
        cv.px(x, y, c)
    for y in range(cv.h):                                  # the mouth, dark
        for x in range(cv.w):
            if math.hypot((x + 0.5 - cx) / rx, (y + 0.5 - ry_) / ry) <= 1:
                cv.px(x, y, CANE[0])
    clip = lambda x, y: y < ry_ or math.hypot((x + 0.5 - cx) / (rx - 1), (y + 0.5 - ry_) / (ry - 0.8)) <= 1
    heap(cv, cx, ry_ + 3, 28, 24, 21, 74, (8, 10.5), clip, blossoms=((22, 27), (43, 24), (51, 35)))
    for k in range(0, 361):                                # the braided rim, front half over the leaves
        an = math.radians(k)
        if math.sin(an) < -0.12:
            continue
        x, y = cx + math.cos(an) * rx, ry_ + math.sin(an) * ry
        for j in range(4):
            br = math.sin(k * 0.30 + j * 1.25)
            lv = 4.3 - 1.5 * math.cos(an) + (1.2 if br > 0.25 else -1.4 if br < -0.55 else 0) - 0.5 * (j == 3)
            cv.px(x, y - 1 + j, tone(CANE, lv))
    for sx in (-1, 1):                                     # the handle is bound on with cord
        x0 = cx + sx * 27.5
        for j in range(7):
            for i in range(-2, 3):
                cv.px(x0 + i, 38 + j, (WOOD[1], MAPLE[5], MAPLE[3], WOOD[1], MAPLE[5], MAPLE[3], WOOD[1])[j] if abs(i) < 2 else WOOD[2])
    cv.outline()
    cv.ground(cx, 72, 25, 2.8)
    return cv


# ------------------------------------------------------------------------------------------------- scale
def scale(tilt):
    """tilt: how far the beam leans (radians); the pans hang straight below its ends."""
    cv = Art(76, 66)
    cx, py = 35, 12
    def disc(x0, y0, rx, ry, fn):
        for y in range(int(y0 - ry) - 1, int(y0 + ry) + 2):
            for x in range(int(x0 - rx) - 1, int(x0 + rx) + 2):
                u, v = (x + 0.5 - x0) / rx, (y + 0.5 - y0) / ry
                if u * u + v * v <= 1:
                    cv.px(x, y, fn(u, v))
    # a walnut box for the weights, a small drawer with a brass pull
    for y in range(50, 62):
        for x in range(15, 56):
            if y < 53:
                lv = 4.7 - 0.9 * (x - 15) / 40
                if (x + y * 7) % 17 < 3:
                    lv -= 0.8
                if y == 50 and x in (15, 55):
                    continue
            else:
                lv = 2.9 - 1.1 * (x - 15) / 40
                if y == 53:
                    lv = 1.0
                if y == 61:
                    lv = 1.0
                if math.sin(x * 0.4 + y * 2.3) > 0.88:
                    lv -= 0.7
                if 22 <= x <= 48 and 55 <= y <= 60:
                    lv = 3.5 - 0.9 * (x - 22) / 26 - 0.6 * (math.sin(x * 0.33 + y) > 0.8)
                    if x in (22, 48) or y in (55, 60):
                        lv = 0.5 if (x == 22 or y == 55) else 4.2
            cv.px(x, y, tone(WOOD, lv))
    for x in (17, 53):
        cv.px(x, 62, WOOD[0]); cv.px(x + 1, 62, WOOD[1]); cv.px(x - 1, 62, WOOD[1])
    disc(35.5, 58, 2.2, 1.8, lambda u, v: tone(BRASS, 4.4 - 1.8 * (u + v)))
    # the turned column
    prof = [(49, 52, 7.5), (47, 49, 5.5), (45, 47, 3.0), (42, 45, 3.9), (40, 42, 2.4), (24, 40, 1.9), (21, 24, 3.2), (19, 21, 2.0), (15, 19, 2.4)]
    for y0, y1, r in prof:
        for y in range(y0, y1):
            rr = r - (0.8 if r > 3 and y in (y0, y1 - 1) else 0)
            for x in range(int(cx - rr), int(cx + rr) + 1):
                u = (x - cx) / (rr + 0.3)
                lv = 4.5 - 2.5 * u + (1.5 if -0.65 < u < -0.2 else 0) - 0.9 * (y == y1 - 1 and r > 2.3) + 0.7 * (u > 0.85)
                cv.px(x, y, tone(BRASS, lv))
    # the beam: two arms that swell and curl, a knife-edge at the middle
    ends = []
    ca, sa = math.cos(tilt), math.sin(tilt)
    for sx in (-1, 1):
        for k in range(0, 109):
            t = k / 4
            lift = -2.2 * math.sin(math.pi * t / 27) + (-(t - 23) * 0.55 if t > 23 else 0)
            x, y = sx * t, lift
            X, Y = cx + x * ca - y * sa, py + 1 + x * sa + y * ca
            w = 1.5 - 0.55 * t / 27
            for j in range(-3, 4):
                s = j * 0.5
                if abs(s) <= w:
                    cv.px(X, Y + s, tone(BRASS, 4.5 - 1.5 * s - 0.6 * sx * t / 27))
        x, y = sx * 25.5, 0.3
        ends.append((cx + x * ca - y * sa, py + 1 + x * sa + y * ca))
    disc(cx + 0.5, py + 1.5, 3.4, 3.4, lambda u, v: tone(BRASS, 4.6 - 1.9 * (u + v) + (1.5 if u * u + v * v < 0.12 else 0)))
    for j in range(7):                                     # finial and pointer
        cv.px(cx + tilt * -16 * j / 7 * -1 * 0.4, py - 3 - j, BRASS[5 if j < 5 else 6])
    cv.px(cx + 1, py - 4, BRASS[3]); cv.px(cx - 1, py - 4, BRASS[4])
    for i, (ex, ey) in enumerate(ends):
        pan_y = ey + 23
        swing = tilt * (5 if i == 0 else 6)
        pxx = ex + swing
        for d in (-9.5, 0, 9.5):                           # three chains to the pan, link by link
            for j in range(2, 23):
                t = j / 23
                sag = math.sin(math.pi * t) * 0.5 * (1 if d > 0 else -1 if d < 0 else 0)
                c = BRASS[(5 if j % 2 else 2) - (1 if d == 0 else 0) - (i == 1 and j % 2)]
                cv.px(ex + (pxx + d - ex) * t + sag, ey + (pan_y - ey) * t, c)
        cv.px(ex, ey + 1, BRASS[6])
        x0 = pxx + 0.5
        disc(x0, pan_y + 1.6, 10.6, 4.2, lambda u, v: tone(BRASS, 3.8 - 2.0 * u - 1.3 * v))       # the bowl of the pan
        disc(x0, pan_y, 11, 2.5, lambda u, v: tone(BRASS, 6.2 - 0.9 * u) if u * u + v * v > 0.66 else tone(BRASS, 2.3 + 1.6 * u))
        if i == 0:                                         # brass weights
            for wx, wh, wr in ((-4, 7, 2.5), (2, 5, 2.1), (6, 3, 1.5)):
                for y in range(wh):
                    for x in range(int(-wr), int(wr) + 1):
                        u = x / wr
                        cv.px(x0 + wx + x, pan_y - y, tone(BRASS, 4.1 - 2.2 * u + (1.4 if y == wh - 1 else 0) - 1.2 * (y == wh - 2)))
                cv.px(x0 + wx, pan_y - wh, BRASS[5]); cv.px(x0 + wx, pan_y - wh - 1, BRASS[6])
        else:
            c2 = lambda x, y, yy=pan_y, xx=x0: y < yy + 1.2 and abs(x - xx) < 10
            heap(cv, x0 - 0.5, pan_y + 1, 8.5, 7.5, 4, 17, (5, 6.8), c2)
    cv.outline()
    cv.ground(35.5, 62, 22, 2.5)
    return cv


ITEMS = {  # name: (x, y in the room, the foot rests on the cloth, text)
    'cutting_board_leaves': (292, 257, 'Maple chopping board with walnut strips: picked tea leaves, a hammered knife with a brass collar'),
    'mortar_pestle': (381, 243, 'Stone mortar with a band of carved leaves, half-ground tea and a turned wooden pestle'),
    'basket_fresh_leaves': (427, 211, 'Woven cane basket with a wound handle, heaped with tea leaves and a few tea flowers'),
    'balance_scale': (503, 227, 'Brass balance scale on a walnut box: weights against leaves, the beam rocks on its pivot')}


def draw():
    sw = sway(2)
    return {'cutting_board_leaves': [board()], 'mortar_pestle': [mortar()], 'basket_fresh_leaves': [basket()],
            'balance_scale': [scale(0.045 + 0.075 * float(s)) for s in sw]}


if __name__ == '__main__':
    art = draw()
    if '--sheet' in sys.argv:
        o = Image.new('RGBA', (290, 80), (204, 182, 150, 255))
        x = 0
        for n in ITEMS:
            a = Image.fromarray(art[n][0].a)
            o.alpha_composite(a, (x, 79 - a.height))
            x += a.width
        o.resize((290 * 6, 480), 0).convert('RGB').save(sys.argv[sys.argv.index('--sheet') + 1])
        sys.exit()
    fp = os.path.join(R, 'parts', 'props_room1.json')
    d = json.load(open(fp))
    for p in d['props']:
        if p['name'] in ITEMS:
            x, y, desc = ITEMS[p['name']]
            fr = [f.a for f in art[p['name']]]
            p.update(x=x, y=y, w=fr[0].shape[1], h=fr[0].shape[0], desc=desc, placed_by_default=True)
            out = [(p['file'], fr[0])]
            if len(fr) > 1:
                p.update(frames=N, fps=10, sheet=p['file'].replace('.png', '_sheet.png'), sheet_cols=N)
                out.append((p['sheet'], np.concatenate(fr, 1)))
            for rel, a in out:
                im = Image.fromarray(a)
                im.save(os.path.join(R, rel), optimize=True)
                im.resize((im.width * 3, im.height * 3), 0).save(os.path.join(R, rel.replace('props/', 'props_3x/', 1)), optimize=True)
    order = list(ITEMS)
    json.dump(d, open(fp, 'w'), indent=1)
