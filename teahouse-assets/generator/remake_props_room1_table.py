"""Cook room, the prep table and the stores under it: cutting board with a
nakiri knife, suribachi, basket of fresh leaves, brass scale, the open jar, the
tea cake, the big sacks, firewood, the water bucket, the crate of jars, the
basket of dried flowers, the tsubo jar and the indigo tenugui on the table edge.

These all stand below the eye line, so we see their tops."""
import math
import random
import numpy as np
from pixel import Canvas, PAL, step
import pixel
import moss
import remake_props_room1_kit as K
from remake_props_room1_kit import T, px, put, sh, ell, poly, lathe, tube, stroke
import remake_props_room1_wall as WALL

PROPS = {}


def reg(name, x, y, **shadow):
    def deco(fn):
        PROPS[name] = (fn, (x, y), shadow)
        return fn
    return deco


# ================================================================ leaves
def tea_leaf(cv, x, y, ang, ln, ramp, lit=True, wd=0.42):
    """One fresh tea leaf: a pointed oval, serrated hint, a pale midrib, the
    half that faces the light a tone brighter. ramp: 4-5 tones dark->light."""
    ca, sa = math.cos(ang), math.sin(ang)
    w = ln * wd
    for j in range(-int(ln) - 1, int(ln) + 2):
        for i in range(-int(w) - 1, int(w) + 2):
            u = j / ln
            if abs(u) > 1:
                continue
            half = w * (1 - u * u) ** 0.75 * (1 - 0.15 * (u > 0))
            if abs(i) > half:
                continue
            X, Y = x + j * ca - i * sa, y + j * sa + i * ca
            if i == 0 and abs(u) < 0.85:
                c = ramp[2] if lit else ramp[1]             # the midrib
            elif (i < 0) == lit:
                c = ramp[-1] if abs(u) < 0.35 and abs(i) < half * 0.7 else ramp[-2]
            else:
                c = ramp[1] if abs(u) < 0.6 else ramp[0]
            if abs(i) >= half - 0.6 and (j % 3 == 0):
                c = ramp[max(0, ramp.index(c) - 1)]          # serrated edge
            px(cv, X, Y, c)


def leaf_heap(w, h, seed=3, n=None, ramp_lit=('leaf1', 'leaf2', 'leaf3', 'leaf4', 'leaf5'),
              ramp_dark=('leaf0', 'leaf1', 'leaf2', 'leaf3', 'leaf4'), buds=True):
    """A mounded heap of single leaves; the back and low ones in shade, young
    buds with silver down on top."""
    rng = random.Random(seed)
    cv = Canvas(w, h)
    leaves = []
    n = n or int(w * h / 7)
    for _ in range(n):
        x = rng.uniform(2, w - 2)
        top = h * (1 - 0.95 * math.sqrt(max(0.0, 1 - ((x - w / 2) / (w / 2)) ** 2)))
        y = rng.uniform(top + 1.5, h - 1.5)
        leaves.append((y, x, rng.uniform(-0.6, 0.6) + (math.pi if rng.random() < 0.5 else 0), rng.uniform(2.6, 4.2)))
    leaves.sort()
    for (y, x, ang, ln) in leaves:
        depth = (y - h * 0.15) / h
        ramp = list(ramp_lit if depth < 0.55 else ramp_dark)
        tea_leaf(cv, x, y, ang, ln, ramp, lit=(math.cos(ang) < 0.2) != (x > w * 0.6))
    if buds:
        for _ in range(max(2, w // 7)):
            x = rng.uniform(w * 0.2, w * 0.75)
            y = h * 0.12 + rng.uniform(0, h * 0.3)
            px(cv, x, y, 'leaf5'); px(cv, x + 1, y - 1, 'leaf4'); px(cv, x, y - 1, 'paper4')
    return cv


# ================================================================ basket
STRAW = ['wood1', 'wood2', 'gold1', 'gold2', 'gold3', 'paper3']


def basket(w, h, contents=None, flare=0.12, seed=1, rim_ry=4.5, strip=3):
    """Woven bamboo basket: wide weavers going over and under the stakes, each
    'over' a little rounded tile (lit top edge, shaded lower edge), the whole
    body shaded as a cylinder; a coiled rim wound with a split-cane wrap."""
    rng = random.Random(seed)
    extra = max(0, contents.h - 6) if contents is not None else 0
    cv = Canvas(w, h + extra)
    rim_y = 6 + extra
    top_hw, bot_hw = w / 2 - 1, w / 2 * (1 - flare) - 1
    cx = w / 2
    # inside back wall, shaded
    for y in range(int(rim_y - rim_ry), int(rim_y + rim_ry) + 1):
        for x in range(w):
            if ((x + 0.5 - cx) / top_hw) ** 2 + ((y + 0.5 - rim_y) / rim_ry) ** 2 <= 1 and y <= rim_y + 1:
                cv.px(x, y, 'wood1' if y < rim_y - 1 else 'wood2')
    if contents is not None:
        cv.blit(contents, int(cx - contents.w / 2), rim_y + 2 - contents.h)
    body_top, body_bot = rim_y + 1, h + extra - 2
    n_st = 13
    for y in range(body_top, body_bot + 1):
        t = (y - body_top) / max(1, body_bot - body_top)
        hw = top_hw + (bot_hw - top_hw) * t ** 1.5
        row = (y - body_top) // strip
        ry = (y - body_top) % strip
        for x in range(int(round(cx - hw)), int(round(cx + hw))):
            u = max(-0.999, min(0.999, (x + 0.5 - cx) / hw))
            ang = math.asin(u)
            stake = int(math.floor((ang + math.pi / 2) / math.pi * n_st))
            over = (stake + row) % 2 == 0
            # light across the cylinder
            lv = -0.52 * u + 0.5 * math.sqrt(1 - u * u)
            base = 3 if lv > 0.5 else (2 if lv > 0.1 else 1)
            if over:
                tone = base + (1 if ry == 0 else (0 if ry < strip - 1 else -1))
                frac = (ang + math.pi / 2) / math.pi * n_st - stake
                if frac < 0.12 or frac > 0.88:
                    tone -= 1                                # the weaver bends round the stake
            else:
                tone = base - 1 - (1 if ry == strip - 1 else 0)
            if t > 0.85:
                tone -= 1
            cv.px(x, y, STRAW[max(0, min(5, tone))])
    for x in range(int(cx - bot_hw), int(cx + bot_hw)):
        cv.px(x, body_bot + 1, 'wood1')
    # a broken weaver sticking out, and a darned spot
    px(cv, cx + hw * 0.55, body_top + strip * 2, 'gold3'); px(cv, cx + hw * 0.55 + 1, body_top + strip * 2 - 1, 'gold2')
    # coiled rim, wrapped with split cane
    for a in range(0, 360, 1):
        r = math.radians(a)
        for k in range(3):
            x = cx + math.cos(r) * (top_hw + 0.3 - k * 0.5)
            y = rim_y + math.sin(r) * (rim_ry - k * 0.3) + k
            if math.sin(r) < -0.05 and contents is not None and k >= 1:
                continue
            wrap = (a // 9) % 2
            c = STRAW[4] if (k == 0 and wrap) else (STRAW[3] if k < 2 else STRAW[2])
            if wrap == 0 and k == 1:
                c = STRAW[2]
            if math.cos(r) > 0.55:
                c = step(K.rgb(c), -1)
            if math.sin(r) < -0.3:
                c = step(K.rgb(c), -1)
            cv.px(int(round(x)), int(round(y)), c)
    return cv


# ================================================================ cutting board
@reg('cutting_board_leaves', 276, 262)
def cutting_board():
    W, H = 86, 22
    cv = Canvas(W, H)
    rng = random.Random(4)
    bx0, bx1, ty, fy = 0, 66, 8, 16
    # thick hinoki block: the top seen from above, a deep front face, end grain on the right
    for y in range(ty, fy):
        t = (y - ty) / (fy - ty)
        inset = int(round((1 - t) * 1.5))
        for x in range(bx0 + inset, bx1 - inset):
            g = K.WG.noise2(x / 14.0, y * 0.9, 1.0)              # long straight hinoki grain along the board
            tone = 3 + (1 if g > 0.6 else 0) - (1 if g < 0.24 else 0)
            if y in (10, 13) and K.WG.noise2(x / 5.0, y, 3.0) > 0.45:
                tone = 2                                         # a latewood line
            px(cv, x, y, T('hinoki', tone))
    for x in range(bx0 + 2, bx1 - 2):
        px(cv, x, ty, 'hinoki2')                                 # the far edge
        px(cv, x, fy - 1, 'hinoki5')                             # the lit front arris
    for k in range(7):                                           # knife scores, a damp green stain
        x0 = 12 + k * 7 + rng.randint(-1, 1)
        stroke(cv, [(x0, 10 + k % 3), (x0 + 3, 13 + k % 2)], lambda x, y: 'hinoki2')
    for (x, y) in ((30, 12), (31, 12), (32, 13), (35, 11), (29, 13), (33, 12)):
        px(cv, x, y, 'hinoki1' if (x + y) % 2 else 'hinoki2')
    for y in range(fy, fy + 5):
        for x in range(bx0, bx1):
            tone = 2 if y < fy + 4 else 1
            if y == fy + 2 and K.WG.noise2(x / 6.0, 2.0, 5.0) > 0.5:
                tone = 1                                         # grain on the thick front edge
            if y == fy + 1 and K.WG.noise2(x / 8.0, 4.0, 6.0) > 0.62:
                tone = 3
            px(cv, x, y, T('hinoki', tone))
    for x in (9, 10, 28, 51, 52, 53):
        px(cv, x, fy + 1, 'hinoki1')                             # nicks knocked out of the edge
    for x in range(bx0, bx1):
        px(cv, x, fy, 'hinoki3')
    for y in range(fy, fy + 5):                                  # end grain rings at the right
        px(cv, bx1 - 1, y, 'hinoki1'); px(cv, bx1 - 2, y, 'hinoki3' if y % 2 else 'hinoki2')
        px(cv, bx1 - 3, y, 'hinoki2')
    px(cv, bx0, fy, 'hinoki4')
    for y in range(fy + 1, fy + 4):                              # a check (crack) in the end
        px(cv, bx1 - 5 + (y - fy), y, 'hinoki0')
    # the heap of fresh leaves
    heap = leaf_heap(26, 11, seed=11)
    cv.blit(heap, 5, 1)
    for _ in range(18):                                          # chopped bits
        x, y = rng.randint(30, 43), rng.randint(9, 14)
        px(cv, x, y, rng.choice(('leaf2', 'leaf3', 'leaf3', 'leaf4')))
        if rng.random() < 0.4:
            px(cv, x + 1, y, 'leaf2')
    # nakiri knife: a black kurouchi blade with a bright honed edge, ferrule, ho-wood handle
    blade = poly(W, H, [(41, 7), (64, 7), (65, 8), (65, 13), (41, 14)])
    for (y, x) in zip(*np.nonzero(blade)):
        if y <= 9:
            c = 'stone0' if x < 60 else 'ink1'                  # forge scale near the spine
            if (x * 7 + y) % 11 == 0:
                c = 'stone1'
        elif y <= 11:
            c = 'stone2' if x < 58 else 'stone1'
        else:
            c = 'stone3'
        px(cv, x, y, c)
    for x in range(42, 64):
        px(cv, x, 7, 'stone1')                                   # the spine
        px(cv, x, 12, 'stone4' if x < 56 else 'stone3')          # the polished bevel
        px(cv, x, 13, 'white' if 44 < x < 52 else 'stone3')
        px(cv, x, 14, 'stone1')
    for (x, y) in ((46, 11), (47, 11), (53, 12), (58, 10)):
        px(cv, x, y, 'leaf3')                                    # bits stuck to the blade
    px(cv, 50, 9, 'paper1'); px(cv, 51, 9, 'paper1')             # a smith's stamp
    for y in range(8, 14):
        px(cv, 65, y, 'ink'); px(cv, 66, y, 'ink1' if y < 10 else 'ink')
        px(cv, 67, y, 'stone0' if y == 9 else 'ink1')
    for x in range(68, 84):                                      # octagonal handle
        px(cv, x, 8, 'wood4'); px(cv, x, 9, 'wood5' if x < 78 else 'wood4')
        px(cv, x, 10, 'wood4'); px(cv, x, 11, 'wood3'); px(cv, x, 12, 'wood2'); px(cv, x, 13, 'wood1')
        if x % 5 == 2:
            px(cv, x, 11, 'wood2')
    for y in range(8, 14):
        px(cv, 84, y, 'wood2' if y < 12 else 'wood1')
    px(cv, 76, 10, 'wood2'); px(cv, 77, 10, 'wood2')             # a darker grip patch, worn
    for x in range(42, 84):
        if cv.get(x, 15)[3] and x > 66:
            pass
    return K.finish(K.margin(cv))


# ================================================================ suribachi
@reg('mortar_pestle', 366, 254)
def suribachi():
    W, H = 36, 30
    cv = Canvas(W, H)
    cx, top = 15.5, 10
    BODY = ['wood0', 'wood1', 'copper1', 'copper2', 'copper3']
    S = lathe(cv, cx, top, H - top - 2, lambda t: 15.5 * (1 - 0.36 * t ** 1.5), BODY, amb=0.18, refl=0.16,
              spec=0.05, spec_col='copper4', cuts=[0.26, 0.42, 0.56, 0.7], wob=0.3, seed=2, vy=0.5)
    for x in range(int(cx - 6), int(cx + 7)):                    # unglazed foot ring
        px(cv, x, H - 2, 'copper2' if x < cx else 'copper1')
        px(cv, x, H - 1, 'wood1')
    for (x0, y0, ln) in ((6, 14, 5), (11, 13, 9), (22, 15, 4)):  # glaze runs
        for j in range(ln):
            sh(cv, x0 + (j > ln // 2), y0 + j, -1)
    # the opening: unglazed rim, combed ridges inside, matcha in the well
    rim = ell(W, H, cx, top, 15.5, 4.4)
    inner = ell(W, H, cx, top + 0.5, 13.5, 3.4)
    for (y, x) in zip(*np.nonzero(rim & ~inner)):
        front = y > top
        px(cv, x, y, ('copper3' if x < cx + 4 else 'copper2') if front else 'copper2')
    for (y, x) in zip(*np.nonzero(inner)):
        px(cv, x, y, 'copper1' if y < top else 'copper2')
    for k in range(-6, 7):                                       # kushime: the combed ridges
        for j in range(5):
            x, y = cx + k * 2.1 * (1 - j / 6), top - 2.5 + j * 1.1
            if 0 <= int(y) < H and inner[int(y), int(x)]:
                px(cv, x, y, 'copper0' if y < top + 0.5 else 'copper1')
    mat = ell(W, H, cx + 0.5, top + 1.2, 6.5, 1.9) & inner
    for (y, x) in zip(*np.nonzero(mat)):
        px(cv, x, y, 'leaf4' if (x < cx and y <= top + 1) else 'leaf3')
    px(cv, cx - 2, top, 'leaf5'); px(cv, cx + 5, top + 2, 'leaf2'); px(cv, cx - 6, top + 1, 'leaf3')
    # surikogi: a long sansho-wood pestle resting on the rim
    tube(cv, [(cx + 3, top + 1), (cx + 19, top - 9.5)], 1.6, ['wood2', 'wood3', 'wood4', 'paper2', 'paper3'], amb=0.2,
         cuts=[0.25, 0.42, 0.58, 0.72], r_end=1.4)
    px(cv, cx + 10, top - 4, 'wood2'); px(cv, cx + 15, top - 7, 'wood2')     # bark nubs
    for (x, y) in ((cx + 3, top + 1), (cx + 4, top + 1), (cx + 3, top + 2)):
        px(cv, x, y, 'leaf3')                                    # matcha on its tip
    return K.finish(K.margin(cv))


# ================================================================ basket of fresh leaves
@reg('basket_fresh_leaves', 406, 238)
def basket_leaves():
    heap = leaf_heap(54, 18, seed=5)
    cv = basket(62, 34, heap, seed=1)
    # a few leaves spilling over the rim
    for (x, y, a) in ((5, 15, 2.6), (55, 14, 0.4), (49, 17, 0.9)):
        tea_leaf(cv, x, y, a, 3.4, ['leaf1', 'leaf2', 'leaf3', 'leaf4'])
    return K.finish(K.margin(cv))


# ================================================================ balance scale
@reg('balance_scale', 476, 236)
def balance_scale():
    W, H = 52, 48
    cv = Canvas(W, H)
    BR = ['gold0', 'gold1', 'gold2', 'gold3', 'gold4']
    BC = [0.26, 0.42, 0.58, 0.72]
    cx = 26
    # stepped round foot
    lathe(cv, cx, 44, 4, lambda t: 10.5, BR, amb=0.22, refl=0.16, spec=0.1, spec_col='white', cuts=BC)
    lathe(cv, cx, 41, 3, lambda t: 7.0, BR, amb=0.22, refl=0.16, spec=0.1, spec_col='white', cuts=BC)
    for x in range(cx - 10, cx + 11):
        px(cv, x, 44, 'gold4' if x < cx + 2 else 'gold3')
    for x in range(cx - 7, cx + 8):
        px(cv, x, 41, 'gold4' if x < cx + 1 else 'gold3')
        sh(cv, x, 44, -1) if x > cx + 4 else None
    # turned column with rings
    lathe(cv, cx, 9, 32, lambda t: 1.9, BR, amb=0.22, refl=0.16, spec=0.1, spec_col='gold4', cuts=BC)
    for y0 in (14, 25, 37):
        lathe(cv, cx, y0, 2, lambda t: 2.9, BR, amb=0.22, refl=0.16, spec=0.12, spec_col='white', cuts=BC)
        for x in range(cx - 2, cx + 3):
            sh(cv, x, y0 + 2, -1)
    # the beam, tipped down to the heavier (left) pan, with its pointer
    bl, br = (4, 12), (48, 8)
    for (x, y) in stroke(Canvas(W, H), [bl, br], 'white'):
        px(cv, x, y, 'gold3'); px(cv, x, y + 1, 'gold1')
    for (hx, hy) in (bl, br):
        px(cv, hx, hy - 1, 'gold3'); px(cv, hx, hy + 2, 'gold2')       # the hanger eyes
    for k in range(4):
        px(cv, cx, 8 - k, 'gold2' if k < 3 else 'gold3')         # pointer
    pv = ell(W, H, cx + 0.5, 10, 2.6, 2.4)
    K.shade_mask(cv, pv, BR, R=2, amb=0.2, spec=0.15, spec_col='white')
    px(cv, cx, 10, 'gold0')
    # chains and pans
    for (hx, hy), load in ((bl, 'weights'), (br, 'leaves')):
        py = hy + 15
        for dx in (-7, 7):
            for (x, y) in stroke(Canvas(W, H), [(hx, hy + 2), (hx + dx, py)], 'white'):
                px(cv, x, y, 'gold3' if (y % 2) else 'gold1')
        px(cv, hx, hy + 1, 'gold3')
        pan = lathe(cv, hx, py, 4, lambda t: 8.5 - t * 3.5, BR, amb=0.22, refl=0.16, spec=0.12, spec_col='white', cuts=BC)
        for x in range(hx - 8, hx + 9):
            px(cv, x, py, 'gold4' if x < hx + 3 else 'gold3')
        if load == 'weights':
            for (wx, wh, ww) in ((hx - 4, 4, 4), (hx + 1, 3, 3)):
                for y in range(py - wh, py):
                    for x in range(wx, wx + ww):
                        px(cv, x, y, 'stone3' if x == wx else ('stone2' if x < wx + ww - 1 else 'stone1'))
                px(cv, wx + 1, py - wh - 1, 'stone2'); px(cv, wx + 1, py - wh, 'stone4')
        else:
            for (x, y, a) in ((hx - 4, py - 1, 0.3), (hx + 1, py - 2, 2.9), (hx + 4, py - 1, 0.1)):
                tea_leaf(cv, x, y, a, 2.4, ['leaf1', 'leaf2', 'leaf3', 'leaf4'])
    # tarnish and a spot of verdigris
    for (x, y) in ((cx - 1, 30), (cx + 1, 20), (cx - 5, 46), (cx + 6, 45)):
        px(cv, x, y, 'gold1')
    px(cv, cx + 2, 39, 'teal2'); px(cv, cx - 9, 46, 'teal1')
    return K.finish(K.margin(cv))


# ================================================================ open jar on the table
@reg('jar_open_table', 478, 250)
def jar_open():
    cv = WALL.glass_jar(random.Random(1430), 22, 34, ('wood2', 'wood3', 'wood1', 'wood4', 'wood2'), lid='wood', word='HOJ',
                        open_top=True, fill_frac=0.82)
    # the jar stands with the mouth below its old lid height: clear the top rows above the neck
    return K.finish(K.margin(cv))


# ================================================================ tea cake
@reg('tea_brick', 506, 270)
def tea_brick():
    W, H = 36, 14
    cv = Canvas(W, H)
    cx, cy, rx, ry = 18, 6, 16.5, 5.0
    top = ell(W, H, cx, cy, rx, ry)
    edge = ell(W, H, cx, cy + 2, rx, ry) & ~top
    # the pressed cake: dark leaf fragments packed in a swirl, a dimple in the middle
    for (y, x) in zip(*np.nonzero(top | edge)):
        a = math.atan2((y - cy) * 3, x - cx)
        r = math.hypot((x - cx) / rx, (y - cy) / ry)
        k = int(a * 4 + r * 9) % 5
        tone = [2, 3, 2, 1, 3][k]
        if edge[y, x]:
            tone = 1 if x < cx + 8 else 0
        if r < 0.18:
            tone = 0
        px(cv, x, y, T('wood', tone))
    for (x, y) in ((22, 4), (25, 6), (28, 5), (24, 8), (30, 7), (20, 7)):
        px(cv, x, y, 'gold1')                                    # golden tips in the leaf
    # the wrapper: pleated paper over the left half, its edge lifted
    wrap = top & (np.mgrid[0:H, 0:W][1] < cx + 1 + 2 * np.sin(np.mgrid[0:H, 0:W][0] * 0.9))
    wrap_e = edge & (np.mgrid[0:H, 0:W][1] < cx + 1)
    for (y, x) in zip(*np.nonzero(wrap | wrap_e)):
        a = math.atan2((y - cy) * 3, x - cx)
        pleat = int(a * 6) % 2
        tone = 4 if pleat else 3
        if wrap_e[y, x]:
            tone = 2
        if x > cx - 2 and wrap[y, x]:
            tone -= 1
        px(cv, x, y, T('paper', tone))
    for y in range(1, H - 2):                                    # the lifted, torn edge
        xe = int(cx + 1 + 2 * math.sin(y * 0.9))
        if top[y, min(W - 1, xe)]:
            px(cv, xe, y, 'paper4'); px(cv, xe + 1, y, 'wood0')
    # printed red seal and rune on the wrapper
    for y in range(4, 8):
        for x in range(8, 13):
            px(cv, x, y, 'red3' if (x + y) % 5 else 'red2')
    px(cv, 9, 5, 'paper4'); px(cv, 10, 5, 'paper4'); px(cv, 11, 6, 'paper4'); px(cv, 10, 7, 'paper4')
    K.micro_runes(cv, random.Random(2), 4, 9, 9, 'red1')
    # a chunk broken off the far right, crumbs
    for (x, y) in ((33, 4), (34, 5), (33, 5)):
        px(cv, x, y, None)
    px(cv, 33, 6, 'wood1'); px(cv, 35, 9, 'wood2'); px(cv, 34, 11, 'wood1')
    return K.finish(K.margin(cv))


# ================================================================ big sacks
def big_sack(w, h, seed=5, mark='TEA', tag=True, torn=False, tie_c=('wood1', 'wood2', 'wood3')):
    rng = random.Random(seed)
    cv = Canvas(w, h)
    cx = w / 2
    pts = [(cx - 5, 9), (cx - 9, 14), (cx - 17, 23), (cx - 21.5, 35), (cx - 21, h - 5), (cx - 15, h - 1),
           (cx + 15, h - 1), (cx + 21.5, h - 6), (cx + 21.5, 33), (cx + 16, 21), (cx + 9, 14), (cx + 5, 9)]
    if torn:
        pts = [(cx - 4, 9), (cx - 8, 14), (cx - 15, 22), (cx - 19.5, 33), (cx - 19, h - 4), (cx - 13, h - 1),
               (cx + 16, h - 1), (cx + 20.5, h - 4), (cx + 19.5, 30), (cx + 13, 19), (cx + 8, 14), (cx + 4, 9)]
    m = poly(w, h, pts)
    BUR = ['paper0', 'paper1', 'paper2', 'paper3', 'paper4']
    K.shade_mask(cv, m, BUR, R=w * 0.3, profile='soft', amb=0.3, cuts=[0.3, 0.46, 0.64, 0.84])
    # burlap weave: threads catch the light on the lit flank, darker crossings in the body
    K.burlap(cv, m, 'paper')
    # heavy folds and creases into the neck
    folds = [((cx - 3, 15), (cx - 10, 26), (cx - 12, 40)), ((cx + 4, 15), (cx + 9, 24), (cx + 11, 37)),
             ((cx, 16), (cx - 1, 24), (cx + 1, 31)), ((cx - 16, 30), (cx - 14, 38), (cx - 15, h - 4))]
    for f in folds:
        for (x, y) in stroke(Canvas(w, h), K.smooth_path(list(f), 6), 'white'):
            if m[y, x]:
                sh(cv, x, y, -1)
                if x + 1 < w and m[y, x + 1]:
                    sh(cv, x + 1, y, 1)
    for x in range(w):                                           # where it slumps onto the shelf
        for y in (h - 1, h - 2):
            if m[y, x]:
                sh(cv, x, y, -1)
    # frilled mouth above the tie, fraying
    mouth = poly(w, h, [(cx - 7, 10), (cx - 9, 2), (cx - 5, 5), (cx - 1, 0), (cx + 3, 4), (cx + 8, 1), (cx + 7, 10)])
    K.shade_mask(cv, mouth, BUR, R=3, amb=0.2, cuts=[0.22, 0.42, 0.62, 0.84])
    for (x, y) in ((cx - 9, 1), (cx - 1, -0), (cx + 8, 0), (cx - 6, 3), (cx + 4, 2)):
        px(cv, x, y, 'paper3')
    for x in range(int(cx - 5), int(cx + 6)):
        if x % 2:
            sh(cv, x, 8, -1)
    # rope tie: three turns of twisted hemp, knot, a hanging end
    for k, y in enumerate((10, 11, 12)):
        for x in range(int(cx - 7 + (k == 1)), int(cx + 8 - (k == 1))):
            ph = (x + k * 2) // 2 % 2
            px(cv, x, y, tie_c[2] if ph and x < cx + 3 else (tie_c[1] if ph else tie_c[0]))
    for (x, y, c) in ((cx + 7, 10, tie_c[2]), (cx + 8, 11, tie_c[1]), (cx + 9, 12, tie_c[1]), (cx + 10, 14, tie_c[0]),
                      (cx + 11, 16, tie_c[1]), (cx + 11, 17, tie_c[0]), (cx + 12, 18, tie_c[0]), (cx + 10, 13, tie_c[1]),
                      (cx + 11, 15, tie_c[1])):
        px(cv, x, y, c)
    # stencilled mark in faded red runes, with the stencil's bridges
    if mark:
        mk = Canvas(w, h)
        pixel.text(mk, int(cx - 7), 29, mark, 'red1')
        for (y, x) in zip(*np.nonzero(mk.a[..., 3] > 0)):
            if (x + y) % 5 != 0 and m[y, x]:
                px(cv, x, y, 'red1' if cv.get(x, y)[:3] != K.rgb('paper1') else 'red0')
        for x in range(int(cx - 9), int(cx + 8)):
            if x % 7 != 3:
                px(cv, x, 36, 'red1')
    # a darned patch
    if not torn:
        for y in range(38, 44):
            for x in range(int(cx - 17), int(cx - 10)):
                if m[y, x]:
                    px(cv, x, y, 'paper1' if x > cx - 13 or y > 42 else 'paper2')
        for x in range(int(cx - 17), int(cx - 10)):
            if x % 2:
                px(cv, x, 37, 'wood1'); px(cv, x, 38, 'paper3')   # big tacking stitches round it
        for y in range(38, 44):
            if y % 2:
                px(cv, cx - 18, y, 'wood1'); px(cv, cx - 17, y, 'paper3')
    # paper tag on a string
    if tag:
        tx, ty = int(cx + 12), 18
        for (x, y) in ((cx + 9, 13), (cx + 10, 15), (cx + 11, 17)):
            px(cv, x, y, 'paper1')
        for y in range(ty, ty + 10):
            for x in range(tx, tx + 7):
                px(cv, x, y, 'paper4' if (x < tx + 5 and y < ty + 8) else 'paper2')
        px(cv, tx + 3, ty + 1, 'wood1')
        K.micro_runes(cv, rng, tx + 1, ty + 3, 5, 'wood1', rows=2, gap=2)
        px(cv, tx + 6, ty, None); px(cv, tx + 5, ty, 'paper2')
    # leaves escaped at the foot
    for k in range(6):
        tea_leaf(cv, cx + 9 + k * 2.2, h - 2 - (k % 2), 0.3 + k * 0.6, 2.0, ['leaf1', 'leaf2', 'leaf3', 'leaf4'])
    return cv, m


@reg('sack_big', 294, 290)
def sack_big():
    cv, m = big_sack(46, 46)
    return K.finish(K.margin(cv))


@reg('sack_big_torn', 272, 294)
def sack_big_torn():
    W, H = 42, 42
    cv, m = big_sack(W, H, seed=9, mark=None, tag=False, torn=True, tie_c=('jade0', 'jade1', 'jade2'))
    # a torn hole low on the right, frayed threads round it, leaves pouring out
    hole = ell(W, H, 30, 29, 4.2, 3.4)
    for (y, x) in zip(*np.nonzero(hole & m)):
        px(cv, x, y, 'wood0' if y < 29 else 'wood1')
    for a in range(0, 360, 30):
        r = math.radians(a)
        px(cv, 30 + math.cos(r) * 5.2, 29 + math.sin(r) * 4.2, 'paper3' if a > 180 else 'paper1')
    heap = leaf_heap(16, 9, seed=21)
    cv.blit(heap, 26, H - 10)
    for (x, y) in ((28, 30), (30, 31), (32, 30), (29, 32)):
        tea_leaf(cv, x, y, 1.2, 2.0, ['leaf1', 'leaf2', 'leaf3', 'leaf4'])
    return K.finish(K.margin(cv))


# ================================================================ firewood
def _log_end(cv, x, y, r, seed, split=None):
    """An oak log seen end on: bark round it, growth rings round an off-centre
    heart, a few silver rays, a check from the heart. split: the direction
    (rad) of the axe face - that side is cut flat by a chord, bark-less."""
    rng = random.Random(seed)
    px0, py0 = x + rng.uniform(-r * 0.2, r * 0.2), y + rng.uniform(-r * 0.15, r * 0.25)   # the pith, off centre
    if split is not None:
        nx_, ny_ = math.cos(split), math.sin(split)
        px0, py0 = x + nx_ * r * 0.55, y + ny_ * r * 0.55          # a half log: the heart sits on the flat face
    for yy in range(int(y - r) - 1, int(y + r) + 2):
        for xx in range(int(x - r) - 1, int(x + r) + 2):
            dx, dy = xx + 0.5 - x, (yy + 0.5 - y) * 1.04
            d = math.hypot(dx, dy)
            if d > r:
                continue
            face = False
            if split is not None:
                dd = dx * nx_ + dy * ny_
                if dd > r * 0.55:
                    continue
                face = dd > r * 0.55 - 1.2
            if d > r - 1.7 and not face:
                c = 'bark2' if (dx + dy) < -r * 0.3 else ('bark1' if (dx + dy) < r * 0.4 else 'bark0')
                if (int((math.atan2(dy, dx) + 4) * 7) % 3 == 0) and d > r - 0.9:
                    c = 'bark0'                                   # craggy bark
            elif face:
                c = 'wood3' if ny_ < 0.3 else 'wood2'             # the axe face, rough and in shade
            else:
                dp = math.hypot(xx + 0.5 - px0, (yy + 0.5 - py0) * 1.04)
                ring = dp * 1.15
                c = 'wood5' if int(ring) % 3 == 1 else 'wood4'
                if (ring % 3) < 0.45 and dp > 1.5:
                    c = 'wood3'                                   # latewood line
                if dx > r * 0.3 and dy > r * 0.15:
                    c = step(K.rgb(c), -1)                       # the end face turns from the light lower right
                if dp < 1.2:
                    c = 'wood2'
            cv.px(xx, yy, c)
    for k in range(3):                                           # silver rays (oak), short and faint
        a = rng.uniform(0, 6.28)
        for j in range(int(r * 0.3), int(r * 0.7)):
            X, Y = px0 + math.cos(a) * j, py0 + math.sin(a) * j
            if cv.get(int(X), int(Y))[:3] == K.rgb('wood4'):
                px(cv, X, Y, 'wood5')
    a = rng.uniform(0, 6.28)                                     # a drying check from the heart
    for j in range(1, int(r * 0.8)):
        X, Y = px0 + math.cos(a) * j, py0 + math.sin(a) * j
        if cv.get(int(X), int(Y))[:3] in (K.rgb('wood4'), K.rgb('wood5'), K.rgb('wood3')):
            px(cv, X, Y, 'wood1')


@reg('firewood', 348, 302)
def firewood():
    W, H = 78, 34
    cv = Canvas(W, H)
    logs = [(13, 25, 8.2, None), (31, 26, 8.6, None), (49, 25, 7.8, 0.2), (66, 26, 7.2, None),
            (22, 11.5, 7.6, -2.3), (40, 12, 8.2, None), (57, 12.5, 7.2, -0.9)]
    # the dark gaps between the logs, and bark slivers down their sides (seen in perspective)
    for i, (x, y, r, sp) in enumerate(logs):
        for k in range(1, 6):
            for yy in range(int(y - r), int(y + r)):
                if abs(yy - y) < r * 0.92:
                    c = 'bark1' if k < 3 else 'bark0'
                    if k == 1 and yy < y:
                        c = 'bark2'
                    cv.px(int(x + r - 1 + k), yy - k // 2, c)
    for i, (x, y, r, sp) in enumerate(logs):
        _log_end(cv, x, y, r, 61 + i, sp)
    # axe marks on the split faces, moss on the bottom log, chips at the foot
    moss.clump(cv, random.Random(3), 3, 21, 8, 4, mode='ledge', spores=0.2)
    for (x, y, c) in ((20, 33, 'wood4'), (21, 33, 'wood3'), (45, 33, 'wood4'), (60, 33, 'bark1'), (61, 32, 'wood3')):
        px(cv, x, y, c)
    return K.finish(K.margin(cv))


# ================================================================ bucket
@reg('bucket_water', 448, 298)
def bucket():
    W, H = 40, 38
    cv = Canvas(W, H)
    cx = 20
    prof = lambda t: 19.6 - t * 3.6
    S = lathe(cv, cx, 7, H - 7, prof, ['wood1', 'wood2', 'wood3', 'wood4', 'wood5'], amb=0.2, refl=0.16,
              cuts=[0.24, 0.42, 0.58, 0.72], wob=0.0)
    # staves: each a slightly different tone, a dark joint between them, grain streaks
    n = 11
    for (y, x) in zip(*np.nonzero(S.m)):
        u = S.u[y, x]
        a = math.asin(max(-0.999, min(0.999, u)))
        k = int(math.floor((a + math.pi / 2) / math.pi * n))
        fr = (a + math.pi / 2) / math.pi * n - k
        if fr < 0.09:
            px(cv, x, y, 'wood0' if u > -0.5 else 'wood1')
        else:
            d = [0, 1, -1, 0, 1, 0, -1, 1, 0, -1, 0][k % 11]
            if d:
                sh(cv, x, y, d)
            if fr > 0.55 and fr < 0.62 and (y // 3 + k) % 3 == 0:
                sh(cv, x, y, -1)                                  # a grain line down the stave
    # wet, dark foot and a tide line
    K.soot(cv, S.m, S.t, [0.82], amp=0.05, seed=3.0)
    # copper hoops with rivets, the lower one gone green
    for y0, green in ((12, False), (29, True)):
        t = (y0 - 7) / (H - 7)
        hw = prof(t) + 0.6
        lathe(cv, cx, y0, 3, lambda tt: hw, ['copper0', 'copper1', 'copper2', 'copper3', 'copper4'], amb=0.2, refl=0.16,
              spec=0.14, spec_col='gold4', cuts=[0.24, 0.42, 0.58, 0.72])
        for x in range(int(cx - hw), int(cx + hw)):
            sh(cv, x, y0 + 3, -1)
            if green and (6 < x < 13 or 24 < x < 28):
                px(cv, x, y0 + 2, 'teal2' if x % 3 else 'teal3')
                if x % 2:
                    px(cv, x, y0 + 3, 'teal1')
        px(cv, cx - hw * 0.5, y0 + 1, 'copper4'); px(cv, cx + hw * 0.4, y0 + 1, 'copper1')
    # the rim: the stave tops seen from above, water inside with the light on it
    rim = ell(W, H, cx, 7, 19.5, 4.8)
    water = ell(W, H, cx, 7.5, 17.0, 3.4)
    for (y, x) in zip(*np.nonzero(rim & ~water)):
        px(cv, x, y, 'wood4' if y > 7 else ('wood3' if x < cx + 8 else 'wood2'))
        a = math.atan2(y - 7, x - cx)
        if int((a + math.pi) / (2 * math.pi) * 22) % 2 == 0 and y > 7:
            px(cv, x, y, 'wood5' if x < cx else 'wood4')
    for (y, x) in zip(*np.nonzero(water)):
        far = y < 7
        px(cv, x, y, 'water0' if far else 'water1')
    for x in range(int(cx - 9), int(cx + 3)):
        px(cv, x, 6, 'water2')                                   # the window light on the water
    px(cv, cx - 6, 7, 'sky4'); px(cv, cx - 5, 7, 'water2'); px(cv, cx + 6, 9, 'water2')
    tea = [(cx + 6, 8), (cx + 7, 8), (cx + 8, 7)]                # a floating leaf
    for (x, y) in tea:
        px(cv, x, y, 'leaf3')
    px(cv, cx + 7, 9, 'leaf1')
    # drips down the side, moss at the foot
    for (x0, ln) in ((10, 6), (27, 4)):
        for j in range(ln):
            sh(cv, x0, 16 + j, -1)                               # damp runs down the staves
    moss.clump(cv, random.Random(11), 4, H - 1, 9, 3, mode='ledge', spores=0.0)
    return K.finish(K.margin(cv))


# ================================================================ crate of jars
@reg('crate_jars', 448, 298)
def crate():
    W, H = 64, 38
    cv = Canvas(W, H)
    rng = random.Random(1520)
    fills = (('leaf2', 'leaf3', 'leaf1'), ('red3', 'red2', 'red4'), ('wood2', 'wood3', 'wood1'), ('leaf2', 'leaf3', 'leaf4'))
    # the jars standing in straw, seen over the front board
    for i in range(4):
        jar = WALL.glass_jar(rng, 13, 18, fills[i], lid='cork', label=False, string=False)
        cv.blit(jar, 2 + i * 15, 0)
    for x in range(1, W - 1):                                    # straw packing between them
        for y in (13, 14):
            if K.WG._hash(float(x), float(y), 3.0) > 0.45:
                px(cv, x, y, 'gold3' if y == 13 else 'gold2')
        if x % 5 == 0:
            px(cv, x, 12, 'gold3'); px(cv, x + 1, 11, 'gold2')
    # the broken one: a jagged top, shards in the straw
    for (x, y) in ((48, 0), (49, 0), (50, 1), (51, 0), (52, 0), (53, 1), (54, 0), (55, 2), (49, 1), (52, 1), (54, 1),
                   (48, 1), (47, 0), (47, 1), (49, 2)):
        cv.px(x, y, None)
    for (x, y, c) in ((48, 2, 'sky4'), (50, 2, 'white'), (51, 1, 'sky3'), (53, 2, 'sky4'), (54, 2, 'sky3'), (55, 3, 'sky3'),
                      (58, 12, 'white'), (59, 12, 'sky3'), (42, 13, 'sky4')):
        px(cv, x, y, c)
    # the crate: two front boards, corner posts, nails, a stencilled rune
    K.plank(cv, 0, 14, W, 12, 'wood', 3, 2.2, 'h', ring=2.4)
    K.plank(cv, 0, 26, W, 12, 'wood', 2, 6.8, 'h', ring=2.4)
    for x in range(W):
        px(cv, x, 14, 'wood5'); px(cv, x, 25, 'wood1'); px(cv, x, 26, 'wood0'); px(cv, x, 27, 'wood4')
        px(cv, x, H - 1, 'wood0')
    for (x0, x1) in ((0, 4), (W - 5, W - 1)):
        for y in range(13, H):
            for x in range(x0, x1 + 1):
                px(cv, x, y, 'wood4' if x == x0 else ('wood3' if x < x1 else 'wood1'))
        K.nail(cv, x0 + 1, 17); K.nail(cv, x0 + 1, 31)
    mk = Canvas(W, H)
    pixel.text(mk, 26, 18, 'CHA', 'wood1')
    for (y, x) in zip(*np.nonzero(mk.a[..., 3] > 0)):
        if (x * 3 + y) % 7:
            px(cv, x, y, 'wood1')
    for x in range(22, 44):
        if x % 5:
            px(cv, x, 33, 'wood1')                               # a scuffed old label line
    K.chip(cv, rng, 9, 27, r=1.2, elong=2.0)
    K.chip(cv, rng, 50, 15, r=1.0, elong=2.0)
    return K.finish(K.margin(cv))


# ================================================================ basket of dried flowers
@reg('basket_dried_flowers', 532, 304)
def flower_basket():
    rng = random.Random(12)
    heap = Canvas(40, 12)
    base = leaf_heap(40, 12, seed=31, n=40, ramp_lit=('wood1', 'leaf1', 'gold1', 'leaf2', 'gold2'),
                     ramp_dark=('wood0', 'wood1', 'leaf1', 'gold1', 'leaf2'), buds=False)
    heap.blit(base, 0, 0)
    for _ in range(8):                                           # lavender sprigs
        x, y = rng.randint(4, 33), rng.randint(1, 6)
        d = rng.choice((-1, 1))
        for k in range(5):
            px(heap, x + (k // 2) * d, y + k, 'purp3' if k == 0 else ('purp2' if k < 3 else 'leaf1'))
            if k < 3:
                px(heap, x + (k // 2) * d + 1, y + k, 'purp1')
    for _ in range(11):                                          # dried rosebuds
        x, y = rng.randint(4, 35), rng.randint(2, 10)
        px(heap, x, y - 1, 'red4'); px(heap, x, y, 'red3'); px(heap, x + 1, y, 'red2'); px(heap, x + 1, y - 1, 'red3')
        px(heap, x, y + 1, 'leaf1'); px(heap, x + 1, y + 1, 'leaf2')
    for _ in range(16):                                          # chamomile heads
        x, y = rng.randint(3, 36), rng.randint(2, 10)
        px(heap, x, y, 'gold3'); px(heap, x + 1, y, 'gold2')
        for (dx, dy) in ((-1, 0), (2, 0), (0, -1), (1, -1), (0, 1), (1, 1)):
            px(heap, x + dx, y + dy, 'paper4' if dy <= 0 else 'paper3')
    cv = basket(46, 26, heap, flare=0.2, seed=7, rim_ry=4.0)
    return K.finish(K.margin(cv))


# ================================================================ tsubo
@reg('tsubo_jar', 492, 294)
def tsubo():
    W, H = 36, 42
    cv = Canvas(W, H)
    cx, top = 18, 10

    def prof(t):
        return 6.5 + 10.8 * math.sin(math.pi * min(1.0, 0.13 + t * 0.94)) ** 0.7
    CLAY = ['wood0', 'wood1', 'copper1', 'copper2', 'copper3']
    S = lathe(cv, cx, top, H - top, prof, CLAY, amb=0.22, refl=0.16, spec=0.03, spec_col='copper4',
              cuts=[0.24, 0.38, 0.56, 0.72], wob=0.6, seed=9, vy=0.4)
    # fire flashing: an orange blush on one side, kiln grit popping through
    for (y, x) in zip(*np.nonzero(S.m)):
        u, t = S.u[y, x], S.t[y, x]
        if -0.6 < u < 0.1 and 0.35 < t < 0.8 and K.WG.noise2(x / 5.0, y / 5.0, 2.0) > 0.55:
            sh(cv, x, y, 1)
        if (x, y) in ((11, 27), (22, 33), (15, 36), (26, 24)):
            px(cv, x, y, 'paper2' if u < 0.3 else 'paper1')     # feldspar grains popped through the clay
    # natural ash glaze: green-olive pooled on the shoulder, runs beading below
    for x in range(W):
        col = np.nonzero(S.m[:, x])[0]
        if not len(col):
            continue
        y0 = col[0]
        run = 5 + int(1.5 * math.sin(x * 0.9)) + (int(4 + 3 * math.sin(x * 2.3)) if x % 4 == 1 else 0)
        for y in range(y0, min(col[-1], y0 + run)):
            u = S.u[y, x]
            c = 'leaf2' if u < -0.3 else ('leaf1' if u < 0.45 else 'leaf0')
            if y == y0 and u < 0.2:
                c = 'leaf3'
            px(cv, x, y, c)
        if x % 4 == 1:
            px(cv, x, y0 + run, 'leaf1')
            px(cv, x, y0 + run - 1, 'leaf3' if S.u[min(H - 1, y0 + run - 1), x] < 0 else 'leaf2')
    for (x, y) in ((11, 12), (12, 12), (10, 13)):
        px(cv, x, y, 'leaf4')                                    # glassy glint on the glaze
    # a chip knocked off the shoulder
    for (x, y, c) in ((27, 13, 'copper3'), (28, 13, 'copper2'), (27, 14, 'copper2'), (28, 12, 'leaf0')):
        px(cv, x, y, c)
    # indigo cloth tied over the mouth with twine
    cloth = poly(W, H, [(9, 12), (7, 7), (11, 2.5), (18, 0.5), (25, 2.5), (29, 7), (27, 12), (23, 11), (18, 12.5), (13, 11)])
    K.shade_mask(cv, cloth, ['indigo0', 'indigo1', 'indigo2', 'indigo3', 'indigo4'], R=4, amb=0.18,
                 cuts=[0.22, 0.42, 0.62, 0.8])
    for (x0, y0, x1, y1) in ((13, 10, 15, 5), (18, 11, 18, 4), (23, 10, 22, 5)):
        for (x, y) in stroke(Canvas(W, H), [(x0, y0), (x1, y1)], 'white'):
            if cloth[y, x]:
                sh(cv, x, y, -1)
    for (x, y) in ((12, 4), (16, 2), (20, 3), (24, 4), (14, 7), (21, 7), (10, 9), (26, 8)):
        if cloth[y, x]:
            px(cv, x, y, 'paper4' if x < 20 else 'paper3')       # shibori dots
    for x in range(9, 28):
        px(cv, x, 9, 'paper3' if x % 2 else 'paper2')
    px(cv, 28, 9, 'paper2'); px(cv, 29, 10, 'paper1'); px(cv, 29, 12, 'paper1'); px(cv, 30, 13, 'paper0')
    px(cv, 30, 11, 'paper2')
    # foot
    for x in range(int(cx - 6), int(cx + 7)):
        px(cv, x, H - 1, 'wood0')
    return K.finish(K.margin(cv))


# ================================================================ tenugui towel
def towel_frames(n=12):
    """An indigo tenugui laid on the table and hanging over its front edge. The
    part on the table lies flat in the light, foreshortened, with a wrinkle or
    two; it rolls over the edge in a bright fold; the hanging part has two soft
    folds that deepen toward the hem and stir in the heat of the hearth. White
    shibori dots, a white end band with an indigo stripe, a frayed hem."""
    W, H = 46, 74
    lie0, edge = 14, 23
    x0, x1 = 10, 37
    INDIGO = ['indigo0', 'indigo1', 'indigo2', 'indigo3', 'indigo4']
    WHITE = ['paper1', 'paper2', 'paper3', 'paper4', 'white']
    frames = []
    for f in range(n):
        ph = 2 * math.pi * f / n
        cv = Canvas(W, H)
        z = np.zeros((H, W))
        mask = np.zeros((H, W), bool)
        uu = np.zeros((H, W))
        vv = np.zeros((H, W))
        for y in range(lie0, H):
            if y <= edge:
                t = (y - lie0) / (edge - lie0)
                l, r = x0 + 1.5 * (1 - t), x1 - 1.5 * (1 - t)
                v = 0.25 * t
            else:
                d = (y - edge) / (H - edge)
                sway = math.sin(ph - d * 2.2) * 1.5 * d ** 1.4
                l = x0 + sway - d * 1.5 + math.sin(d * 5 + ph) * 0.6 * d
                r = x1 + sway + d * 2.0 + math.sin(d * 4 + ph + 1.3) * 0.7 * d
                v = 0.25 + d * 0.75
            for x in range(int(math.floor(l)), int(math.ceil(r))):
                if not 0 <= x < W:
                    continue
                u = (x + 0.5 - l) / max(1, r - l)
                if y > edge:
                    d = (y - edge) / (H - edge)
                    hemy = H - 3 + 1.4 * math.sin(u * 6.5 + ph - 1) * d
                    if y > hemy + 2:
                        continue
                    if y > hemy and x % 2 == 0:
                        continue                                 # frayed threads
                    amp = 0.35 + 1.7 * d
                    zz = amp * math.sin(u * 2 * math.pi * 1.25 + 0.6 + math.sin(ph) * 0.5 * d)                         + 0.35 * d * math.sin(u * 2 * math.pi * 3.1 - ph + d * 2)
                else:
                    zz = 0.0
                z[y, x] = zz
                mask[y, x] = True
                uu[y, x], vv[y, x] = u, v
        gy, gx = np.gradient(z)
        nrm = np.dstack([-gx * 1.6, -gy * 0.5, np.ones_like(z)])
        nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
        lv = np.clip(nrm @ K.LIGHT, 0, 1)
        idx = K.quant(lv, 5, cuts=[0.2, 0.35, 0.5, 0.63])
        flat = np.zeros((H, W), bool)
        flat[lie0:edge + 1] = True
        idx = np.where(flat, 3, idx)                             # lying flat, facing up into the light
        band = (vv > 0.84) & (vv < 0.97)
        stripe = (vv > 0.875) & (vv < 0.895)
        gu, gv = uu * 6.5, vv * 24
        dots = ((gu.astype(int) + gv.astype(int)) % 2 == 0) & ((gv % 1) < 0.5) & ((gu % 1) < 0.42) & ~band
        for (y, x) in zip(*np.nonzero(mask)):
            i = idx[y, x]
            if band[y, x] and not stripe[y, x]:
                c = WHITE[i]
            elif dots[y, x]:
                c = WHITE[min(4, i + 1)] if i > 0 else 'indigo3'
            else:
                c = INDIGO[i]
            px(cv, x, y, c)
        # the far edge of the part on the table, a wrinkle across it
        for x in range(x0 + 2, x1 - 1):
            if mask[lie0, x]:
                px(cv, x, lie0, 'indigo4')
            if mask[lie0 + 4, x] and 14 < x < 30:
                px(cv, x, lie0 + 4, 'indigo2'); px(cv, x, lie0 + 5, 'indigo4') if x % 3 else None
        # rolling over the table edge: a bright crest, then the shade just under it
        for x in range(W):
            if mask[edge, x]:
                px(cv, x, edge, 'indigo4' if x < x1 - 5 else 'indigo3')
            if mask[edge + 1, x]:
                px(cv, x, edge + 1, 'indigo3' if x < x1 - 5 else 'indigo2')
            if mask[edge + 2, x]:
                sh(cv, x, edge + 2, -1)
                sh(cv, x, edge + 3, -1)
        # a darned spot
        for (x, y) in ((17, 40), (18, 40), (17, 41), (18, 41), (19, 41)):
            if mask[y, x]:
                px(cv, x, y, 'indigo1' if (x + y) % 2 else 'indigo3')
        frames.append(K.finish(cv))
    return frames


PROPS['tenugui_towel'] = (towel_frames, (552, 272), {})
