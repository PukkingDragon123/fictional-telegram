"""Behind the Ashwood lumber hut: the storage yard.

The back of the cabin with its back door and a rain barrel under the eave; a lean-to of bark
shingles over stacked, sawn lumber; racks of bark drying; a hand cart loaded with logs; barrels of
syrup; the forest's first goods in crates and sacks with rune tags (Ashwood Bark, Silence Root,
Mistberry); raised beds and stacked logs where the mushrooms grow, the ashpuffs puffing their
spores; a split-rail fence and the misty forest beyond.

    python3 ash_hut_yard.py OUT_DIR
"""
import math
import os
import random
import sys

import numpy as np

import ash_palette as AP
from pixel import Canvas, PAL, RAMPS, LOOKUP, step, text
import woodgrain as WG
import ash_kit as K
from ash_kit import (N, FPS, tone, hsh, outlined, stamp_canvas, clump_canvas, spray_canvas, group_canvas, warm,
                     char_timber, ash_planks, wind, sway)
import ash_props as PR
import ash_house as AH

W, H = 640, 360
GY = 232                     # where the yard meets the fence and the forest


def hut_back(rng):
    """The back wall of the cabin, seen straight on: logs, the back door, a small window, the eave."""
    w, h = 178, 200
    cv = Canvas(w, h)
    eave = 26
    y = h
    k = 0
    while y > eave:
        AH.log_band(cv, rng, 0, w - 6, max(eave, y - AH.LOG_H), lit=0, seed=200.0 + k * 3.1)
        y -= AH.LOG_H
        k += 1
    for yy in range(eave, eave + 12):                          # warmer, sheltered under the eave
        for xx in range(w - 6):
            warm(cv, xx, yy)
    # log ends at the right corner
    for yc in range(eave + 3, h, AH.LOG_H):
        PR.end_grain(cv, w - 4, yc, 3, 3, 'ash', crack=False)
    # the back door
    dx0, dx1, dy0 = 92, 120, h - 58
    char_timber(cv, dx0 - 3, dx0, dy0 - 3, h, 'v', seed=1.0)
    char_timber(cv, dx1, dx1 + 3, dy0 - 3, h, 'v', seed=2.0)
    char_timber(cv, dx0 - 5, dx1 + 5, dy0 - 4, dy0, 'h', seed=3.0)
    ash_planks(cv, rng, dx0, dx1, dy0, h - 1, base=5, widths=(5, 6, 5), replaced=0.0, seed=8.0, seam=2)
    for yy in (dy0 + 6, h - 10):
        for xx in range(dx0, dx1):
            cv.px(xx, yy, 'ash6'); cv.px(xx, yy + 1, 'ash3')
    cv.px(dx1 - 5, dy0 + 28, 'paper3'); cv.px(dx1 - 5, dy0 + 29, 'paper2'); cv.px(dx1 - 6, dy0 + 30, 'paper1')
    K.spirit_spiral(cv, (dx0 + dx1) // 2, dy0 - 2, r=1.6)
    # a small window, lit
    wx0, wy0 = 30, eave + 30
    for yy in range(wy0, wy0 + 20):
        for xx in range(wx0, wx0 + 26):
            u = (xx - wx0) / 26
            v = (yy - wy0) / 20
            g = math.exp(-((u - 0.45) / 0.45) ** 2 - ((v - 0.35) / 0.6) ** 2)
            cv.px(xx, yy, 'lamp3' if g > 0.8 else ('lamp2' if g > 0.62 else ('lamp1' if g > 0.45 else 'ashsoil1')))
    for xx in range(wx0 - 2, wx0 + 28):
        cv.px(xx, wy0 - 2, 'ash6'); cv.px(xx, wy0 - 1, 'ash4'); cv.px(xx, wy0 + 20, 'ash7'); cv.px(xx, wy0 + 21, 'ash3')
    for yy in range(wy0 - 2, wy0 + 21):
        cv.px(wx0 - 2, yy, 'ash6'); cv.px(wx0 - 1, yy, 'ash4'); cv.px(wx0 + 26, yy, 'ash4'); cv.px(wx0 + 27, yy, 'ash2')
        cv.px(wx0 + 13, yy, 'ash3')
    # the eave: three courses of bark shingle butts and the fascia
    for yy in range(0, eave):
        for xx in range(0, w):
            course = yy // 5
            kk = (xx + course * 4) % 7
            r = yy % 5
            c = 'ashsoil3'
            if r == 4:
                c = 'ashsoil5' if kk else 'ashsoil2'
            elif r == 0:
                c = 'ashsoil1'
            elif kk == 0:
                c = 'ashsoil1'
            elif kk == 1:
                c = 'ashsoil4'
            if yy >= eave - 4:
                c = 'char2' if yy < eave - 1 else 'char0'
                if yy == eave - 4:
                    c = 'ash3'
            cv.px(xx, yy, c)
    for (x, nm) in ((10, 'moss_a'), (60, 'moss_c'), (120, 'moss_b'), (150, 'moss_a')):
        s = outlined(stamp_canvas(nm, 'ashleaf', 0), steps=1)
        cv.blit(s, x, 20 - s.h + 1)
    return cv


def lean_to(w, h, rng):
    """A lean-to of bark shingles on three ash posts, sawn lumber stacked under it on bearers, plank
    ends toward you, a few boards leaning at the side."""
    cv = Canvas(w, h)
    roof_h = 22
    # back wall of the shed in shadow
    for y in range(roof_h, h):
        for x in range(4, w - 4):
            cv.px(x, y, 'ashsoil1' if (x // 6) % 2 else 'ashsoil2')
    # stacked lumber drying: long boards in layers, small stickers between the layers, the sawn ends
    # at the right catching the light
    row = 0
    y = h - 8
    while y > roof_h + 12:
        x0 = 10 + (row % 3) * 2
        x1 = w - 16 - (row % 2) * 3
        for yy in range(y - 3, y):
            for xx in range(x0, x1):
                k = yy - (y - 3)
                c = ('ash6', 'ash5', 'ash3')[k]
                if (xx - x0) % 23 == 0 and k > 0:
                    c = 'ash2'
                cv.px(xx, yy, c)
        for xx in range(x1, x1 + 3):                          # the ends
            for yy in range(y - 3, y):
                cv.px(xx, yy, 'ash6' if xx == x1 else ('ash5' if (xx + yy) % 2 else 'ash4'))
        for sx in range(x0 + 6, x1 - 4, 26):                   # stickers between the layers
            cv.px(sx, y, 'ash3'); cv.px(sx + 1, y, 'ash2')
        y -= 5
        row += 1
    for x in range(8, w - 8):                                  # the bearers
        for yy in (h - 4, h - 3):
            cv.px(x, yy, 'ash3' if yy == h - 4 else 'char1')
    # posts
    for px in (2, w // 2 - 2, w - 7):
        for y in range(roof_h - 4, h):
            cv.px(px, y, 'ash5'); cv.px(px + 1, y, 'ash4'); cv.px(px + 2, y, 'ash4'); cv.px(px + 3, y, 'ash2')
    # the roof's front edge: shingles, a fascia
    for y in range(0, roof_h):
        for x in range(-2, w + 2):
            course = y // 4
            kk = (x + course * 3) % 6
            r = y % 4
            c = 'ashsoil3'
            if r == 3:
                c = 'ashsoil5' if kk else 'ashsoil2'
            elif kk == 0 or r == 0:
                c = 'ashsoil1'
            if y >= roof_h - 3:
                c = ('ash3', 'char2', 'char0')[y - (roof_h - 3)]
            cv.px(x, y, c)
    for (x, nm) in ((6, 'moss_c'), (54, 'moss_a'), (110, 'moss_b'), (150, 'moss_a')):
        if x < w - 10:
            s = outlined(stamp_canvas(nm, 'ashleaf', 0), steps=1)
            cv.blit(s, x, 3 - s.h + 3)
    return cv


def drying_rack(w, h, rng):
    """An A-frame of poles with sheets of bark hung over its rails to dry."""
    cv = Canvas(w, h)
    for (x0, x1) in ((2, w // 2 - 4), (w - 3, w // 2 + 3)):
        cv.line(x0, h - 1, (x0 + x1) // 2 if False else x1, 2, 'ash5')
        cv.line(x0 + 1, h - 1, x1 + 1, 2, 'ash3')
    for ry in (6, h // 2):
        for x in range(0, w):
            cv.px(x, ry, 'ash6'); cv.px(x, ry + 1, 'ash3')
        x = 3
        i = 0
        while x < w - 8:
            sw = 7 + int(hsh(x, ry) * 4)
            sh_ = 12 + int(hsh(ry, x) * 8)
            kind = ('ash', 'char', 'ash', 'heart')[i % 4] if ry > 6 else ('ash', 'ash', 'char')[i % 3]
            ramp = {'ash': ['ash2', 'ash3', 'ash4', 'ash5'], 'char': ['char0', 'char1', 'char2', 'ash2'],
                    'heart': ['spirit0', 'spirit1', 'spirit2', 'spirit3']}[kind]
            for yy in range(ry + 2, ry + 2 + sh_):
                for xx in range(x, x + sw):
                    u = (xx - x) / sw
                    c = ramp[2] if u < 0.3 else (ramp[1] if u < 0.8 else ramp[0])
                    if yy == ry + 2:
                        c = ramp[3]
                    if (xx - x) % 3 == 1 and (yy * 7 + xx) % 5 == 0:
                        c = ramp[0]
                    if yy == ry + 1 + sh_ and (xx + i) % 2:
                        continue
                    cv.px(xx, yy, c)
            x += sw + 2
            i += 1
    return cv


def cart(w, h):
    """A two-wheeled hand cart of ash, loaded with logs."""
    cv = Canvas(w, h)
    bed_y = h - 22
    for x in range(4, w - 12):                                  # the bed
        for k in range(6):
            cv.px(x, bed_y + k, ('ash6', 'ash5', 'ash4', 'ash4', 'ash3', 'ash2')[k])
    for x in range(w - 12, w):                                  # the shafts
        cv.px(x, bed_y + 2 - (x - (w - 12)) // 4, 'ash5')
        cv.px(x, bed_y + 3 - (x - (w - 12)) // 4, 'ash3')
    # logs on it
    for i in range(3):
        lg = PR.log_round(w - 20, 9, 'ash', seed=60 + i)
        cv.blit(lg, 6 + (i % 2) * 3, bed_y - 9 - i * 6 + (i // 2) * 2 if i < 2 else bed_y - 14)
    # the wheel
    cx, cy, r = w // 2 - 4, h - 9, 8.5
    for y in range(int(cy - r) - 1, int(cy + r) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            if r - 2 <= d <= r:
                lit = -(x - cx) - (y - cy)
                cv.px(x, y, 'ash6' if lit > 2 else ('ash4' if lit > -3 else 'ash2'))
            elif d < 1.6:
                cv.px(x, y, 'ash5')
    for k in range(6):
        a = k * math.pi / 3
        for t in np.linspace(1.6, r - 2, 6):
            cv.px(int(cx + math.cos(a) * t), int(cy + math.sin(a) * t), 'ash3')
    return cv


def tag(word, w=None):
    """A little ash tag with a rune word, nailed to a crate."""
    w = w or len(word) * 4 + 5
    cv = Canvas(w, 9)
    for y in range(9):
        for x in range(w):
            cv.px(x, y, 'ash6' if y < 2 else ('ash5' if y < 7 else 'ash3'))
    text(cv, 3, 2, word, 'char1')
    cv.px(1, 1, 'ash3'); cv.px(w - 2, 1, 'ash3')
    return cv


def mushroom_bed(w, h, kinds, seed=0):
    """A raised bed framed with logs, dark soil, mushrooms of a few species standing in it."""
    cv = Canvas(w, h)
    soil_top = 10
    for y in range(soil_top, h - 6):
        for x in range(2, w - 2):
            cv.px(x, y, 'ashsoil1' if (x * 3 + y * 5) % 7 else 'ashsoil2')
    lg = PR.log_round(w, 8, 'ash', seed)
    cv.blit(lg, 0, h - 8)
    for x in range(w):
        cv.px(x, soil_top, 'ashsoil3' if x % 4 else 'ashsoil2')
    i = 0
    x = 4
    while x < w - 10:
        kind = kinds[i % len(kinds)]
        m = PR.mushroom(12 + (i % 3) * 3, kind, seed=seed + i, n=1 if i % 2 else None)
        cv.blit(m, x, soil_top + 6 - m.h + (i % 2) * 3)
        x += m.w + 1
        i += 1
    return cv


def log_stack(w, h, seed=0):
    """Inoculated logs stacked crosswise (two this way, two that), violet ears sprouting from them."""
    cv = Canvas(w, h)
    for row in range(4):
        y = h - 10 - row * 8
        if row % 2 == 0:
            for i in range(2):
                lg = PR.log_round(w - 4, 8, 'ash', seed + row * 3 + i)
                cv.blit(lg, 2, y - i * 0)
        else:
            for i in range(3):
                PR.end_grain(cv, 8 + i * (w - 16) / 2, y + 4, 4, 4, 'ash', crack=False)
    for (x, y, sd) in ((6, h - 22, 1), (w - 18, h - 14, 2), (w // 2 - 4, h - 38, 3), (4, h - 40, 4)):
        cv.blit(PR.mushroom(12, 'violet_ear', seed + sd), x, y)
    return cv


def build_yard():
    rng = random.Random(9)
    bd = AH.backdrop()
    gr = Canvas(W, H)
    for y in range(GY, H):
        t = (y - GY) / (H - GY)
        for x in range(W):
            v = 4.6 - 1.4 * t + 0.25 * math.sin(x / 71.0 + y / 41.0) + 0.15 * math.sin(x / 29.0 - y / 17.0 + 2.0)
            gr.px(x, y, tone('ashsoil', int(math.floor(v))))
    for (x, nm) in [(x, ('fern', 'tuft_b', 'fern_small')[i % 3]) for i, x in enumerate(range(170, 640, 15))]:
        s = outlined(stamp_canvas(nm, 'ashleaf', -1), steps=1)
        gr.blit(s, x + int(hsh(x, 2) * 5), GY + 3 - s.h)
    # a trodden path from the back door across the yard and round the hut's side
    for y in range(GY + 10, H):
        cx = 110 + (y - GY) * 0.35 + 30 * math.sin((y - GY) / 40.0)
        hw = 10 + (y - GY) * 0.1
        for x in range(int(cx - hw), int(cx + hw)):
            gr.px(x, y, 'ashsoil5' if abs(x - cx) < hw * 0.6 else 'ashsoil4')
    for blobs, tufts in (([(520, 350, 40, 9), (580, 344, 30, 8), (620, 354, 24, 7)], [(500, 'tuft_c'), (566, 'tuft_a')]),
                         ([(250, 248, 30, 4), (300, 250, 26, 4)], [(240, 'tuft_c'), (300, 'tuft_a')]),
                         ([(20, 350, 26, 8)], [(18, 'tuft_b')])):
        AH.moss_swathe(gr, blobs, tufts)
    # the split-rail fence along the forest's edge
    fence = Canvas(W, H)
    for px in range(176, W, 58):
        for y in range(GY - 20, GY + 4):
            fence.px(px, y, 'ash5'); fence.px(px + 1, y, 'ash4'); fence.px(px + 2, y, 'ash2')
    for ry in (GY - 15, GY - 6):
        for x in range(176, W):
            yy = ry + int(round(1.0 * math.sin(x / 29.0)))
            fence.px(x, yy, 'ash6'); fence.px(x, yy + 1, 'ash4'); fence.px(x, yy + 2, 'ash2')
    fence.a = AP.selout(fence.a)
    # the things in the yard, y-sorted
    items = []

    def put(spr, x, y, hid=None, foot=None):
        o = outlined(spr)
        items.append((foot if foot is not None else y + o.h, x, y, o, hid))
    hb = hut_back(rng)
    items.append((262, -6, 262 - hb.h, outlined(hb), None))
    lt = lean_to(200, 104, rng)
    put(lt, 214, 146, 'ash_planks')
    put(drying_rack(84, 66, rng), 424, 180, 'charred_bark')
    put(log_stack(58, 52, 5), 546, 192, 'violet_ear')
    put(cart(96, 46), 352, 222, 'firewood_bundle')
    # barrels of syrup by the hut, a rain barrel under the eave
    put(PR.barrel(26, 32, content='syrup'), 134, 234, 'ash_syrup_jar')
    put(PR.barrel(24, 30, content='syrup'), 158, 240, 'ash_syrup_jar')
    rb = PR.barrel(30, 30)
    for y in range(4):                                         # rainwater in it: mist on the surface
        for x in range(4, 26):
            if rb.get(x, y)[3] and rb.get(x, y)[:3] != PAL['ash6']:
                rb.px(x, y, 'mist2' if (x + y) % 3 else 'mist4')
    put(rb, 10, 234, None)
    # the starting ingredients: a crate of ashwood bark, a sack of silence root, a crate of mistberries
    cr = PR.crate(64, 40, fill=PR.fill_bark)
    cr.blit(outlined(tag('BARK')), 20, 22)
    put(cr, 176, 276, 'ash_bark')
    sk = PR.sack(44, 54, ramp=['ashsoil1', 'ashsoil2', 'ashsoil3', 'ashsoil4', 'ashsoil5'], fill=PR.fill_roots)
    sk.blit(outlined(tag('ROOT')), 10, 30)
    put(sk, 246, 266, 'silence_root')
    cb = PR.crate(60, 38, fill=PR.fill_berries)
    cb.blit(outlined(tag('BERRY')), 13, 20)
    put(cb, 296, 284, 'mistberry')
    put(PR.basket(38, 20, fill=PR.fill_berries), 344, 320, 'mistberry')
    put(PR.silence_root(42, 20, 7), 214, 326, 'silence_root')
    put(PR.bark_bundle(40, 20, 'ash', 3), 150, 322, 'ash_bark')
    put(PR.bark_bundle(36, 18, 'char', 4), 112, 300, 'charred_bark')
    # mushroom beds and their logs
    put(mushroom_bed(116, 36, ['lantern_cap', 'ghostgill'], seed=11), 398, 276, 'lantern_cap')
    put(mushroom_bed(112, 36, ['ashpuff', 'ghostgill', 'ashpuff'], seed=21), 520, 292, 'ashpuff')
    put(mushroom_bed(100, 32, ['ghostgill'], seed=31), 420, 318, 'ghostgill')
    items.sort(key=lambda it: it[0])
    props = Canvas(W, H)
    hot = {}
    for (fy, x, y, spr, hid) in items:
        props.blit(spr, x, y)
        if hid:
            hot.setdefault(hid, []).append([x, y, spr.w, spr.h])
    front = Canvas(W, H)
    for (x, y, nm, flip) in ((0, 360, 'fern', False), (606, 361, 'fern', True), (150, 360, 'tuft_b', False),
                             (380, 361, 'tuft_c', True), (470, 360, 'fern_small', False)):
        front.blit(outlined(stamp_canvas(nm, 'ashleaf', -1, flip=flip)), x, y - len(K.STAMPS[nm]) - 1)
    return bd, gr, fence, props, front, hot


def spore_frames():
    """The ashpuffs in the far bed puff out a cloud of spores now and then; motes drift up off the
    lantern caps; a leaf or two falls."""
    frames = []
    puffs = [(536, 300, 0), (574, 302, 32), (600, 300, 64), (446, 326, 16)]
    for f in range(N):
        cv = Canvas(W, H)
        for (px, py, ph) in puffs:
            age = (f - ph) % N
            if age < 30:
                a = age / 30.0
                for k in range(9):
                    ang = -math.pi / 2 + (k - 4) * 0.32
                    d = 2 + a * 14 * (0.7 + 0.3 * math.sin(k * 1.7))
                    x = px + math.cos(ang) * d + a * 6 * wind(px, f)
                    y = py + math.sin(ang) * d * 0.8 - a * 4
                    if a < 0.75 or k % 2:
                        cv.px(int(x), int(y), 'ash6' if a < 0.4 else 'ash5')
                        if a < 0.3:
                            cv.px(int(x) + 1, int(y), 'ash5')
        for j in range(5):
            ph = (f / N + j / 5.0) % 1.0
            x = int(408 + j * 20 + 3 * math.sin(2 * math.pi * (ph * 2 + j * 0.37)))
            y = int(276 - ph * 50)
            cv.px(x, y, 'lamp4' if j % 2 else 'lamp5')
        frames.append(cv.a)
    return frames


def leaf_frames():
    frames = []
    for f in range(N):
        cv = Canvas(W, H)
        for (x0, ph, ramp, shift) in ((260, 0, 'ashleaf', 2), (470, 40, 'ashleaf', 1), (590, 70, 'spirit', 0)):
            t = ((f + ph) % N) / N
            x = x0 + 26 * t + 8 * math.sin(t * 9 + ph)
            y = -6 + t * 300
            pose = AH.LEAF_POSES[int(t * 24 + ph) % 4]
            for j, row in enumerate(pose):
                for i, ch in enumerate(row):
                    if ch != '.':
                        n = len(RAMPS[ramp])
                        cv.px(int(x) + i, int(y) + j, f'{ramp}{min(n - 1, int(ch) - 1 + shift)}')
        frames.append(cv.a)
    return frames


def door_lantern_frames():
    frames = []
    for f in range(N):
        cv = Canvas(W, H)
        t = 2 * math.pi * f / N
        fl = 0.85 + 0.15 * math.sin(t * 9) * math.sin(t * 4 + 1)
        s = int(round(sway(130, f, amp=0.9, lag=2.0)))
        cv.line(130, 92, 130 + s, 100, 'paper1')
        cv.blit(outlined(PR.lantern(12, lit=fl)), 130 + s - 4, 100)
        frames.append(cv.a)
    return frames


def export_yard(out_dir):
    bd, gr, fence, props, front, hot = build_yard()
    layers = [
        dict(name='00_backdrop', frames=bd.a),
        dict(name='01_ground', frames=gr.a),
        dict(name='02_fence', frames=fence.a),
        dict(name='03_yard', frames=props.a, note='the hut\'s back, the lean-to, racks, cart, barrels, crates, beds'),
        dict(name='04_door_lantern', frames=door_lantern_frames(), fps=FPS),
        dict(name='05_spores', frames=spore_frames(), fps=FPS, note='ashpuffs puffing spores, motes off the lantern caps'),
        dict(name='06_front', frames=front.a),
        dict(name='07_leaves', frames=leaf_frames(), fps=FPS),
    ]
    extra = {'hotspot_rects': hot,
             'doors': [{'id': 'back_door', 'to': 'inside', 'rect': [80, 196, 40, 64], 'label': 'In by the back door'},
                       {'id': 'round', 'to': 'outside', 'rect': [0, 300, 60, 60], 'label': 'Round to the front'}]}
    rec, comps = K.export_scene(out_dir, 'backyard', layers, extra)
    return rec, comps


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..',
                                                              'ashwood_forest', 'hut', 'backyard')
    export_yard(out)
