"""Uncle Pong, remade at the pack's own pixel density.

The pack drew him on a 56 x 72 grid and blew it up 3x. Here he is drawn straight at 168 x 216, the same
size, place and poses (the same design coordinates as npc.py, times three), so every pixel is placed at the
room's density: real volume on every muscle, slate fur in strands with the fireback's fine wavy barring,
glossy blue-black chest and belly with a sheen on each muscle, golden fire feathers with shafts and barbs,
a glossy ruff and silver hackles, wrinkled trunk and ivory tusks, bead eyes with a wet shine, thick brows
that carry the moods, and a red checked pha khao ma woven in proper checks with its knot and tails.
An old notch in his left ear, a scar across one knuckle: he's been about.

Moods (12 frames each, 8 fps): idle, talk, happy, angry, surprised, sad, sip, flex. The poses follow
npc.py beat for beat, with in-between positions now that a pixel is a third of a grid cell, so the
breathing, bobbing and arm moves run smoother."""
import math
import numpy as np

import remake_props_room24_kit as K
from remake_props_room24_kit import rprop, put, new, fill
from pixel import PAL

S3 = 3                         # design unit -> pixels
OY = 8
GW, GH = 56, 72
W, H = GW * S3, GH * S3        # 168 x 216
CE = 53                        # counter back edge, design rows
NF = 12
SHADOW = (24, 12, 22)
HX0, HY0, BX0 = 28, 16, 28

FUR = ['fgrey0', 'fgrey1', 'fgrey2', 'fgrey3', 'fgrey4', 'fgrey5']
GLOSS = ['gloss0', 'gloss1', 'gloss2', 'gloss3', 'gloss4']
FIRE = ['copper0', 'copper1', 'copper2', 'gold2', 'gold3', 'gold4']
SKIN = ['scarlet0', 'scarlet1', 'scarlet2', 'scarlet3', 'scarlet4']
IVORY = ['paper1', 'paper2', 'paper3', 'paper4', 'white']
HAIR = ['ink', 'gloss0', 'gloss1', 'gloss2', 'gloss3', 'gloss4']
CLOTH = ['red0', 'red1', 'red2', 'red3', 'red4']

TRUNK = {
    'hang':  [(0, 3), (0, 7), (0, 10), (1, 13), (3, 14), (4, 12)],
    'lift':  [(0, 3), (1, 6), (4, 8), (7, 7), (8, 5), (7, 3)],
    'curl':  [(0, 3), (2, 6), (6, 7), (9, 5), (9, 2), (7, 1)],
    'S':     [(0, 3), (-1, 7), (1, 10), (4, 10), (6, 8), (6, 6)],
    'up':    [(0, 3), (2, 6), (6, 5), (9, 2), (10, -2), (10, -4)],
    'droop': [(0, 3), (0, 8), (0, 12), (-1, 15), (-1, 18), (0, 19)],
    'sip':   [(0, 3), (3, 5), (7, 5), (10, 3), (10, 0), (8, -1)],
}


# ---------------------------------------------------------------- design-space masks (at full density)
_YY, _XX = np.mgrid[0:H, 0:W].astype(float)
DX = (_XX + 0.5) / S3                 # design x of each pixel centre
DY = (_YY + 0.5) / S3 - OY            # design y


def E(cx, cy, rx, ry):
    return ((DX - cx) / rx) ** 2 + ((DY - cy) / ry) ** 2 <= 1


def P(pts):
    return K.poly(W, H, [(x * S3, (y + OY) * S3) for x, y in pts])


def S(pts, r0, r1, n=10):
    m, samples = K.capsule(W, H, [(x * S3, (y + OY) * S3) for x, y in pts], r0 * S3, r1 * S3, n=n)
    return m, samples


def px(x, y):
    """design -> pixel"""
    return x * S3, (y + OY) * S3


# ---------------------------------------------------------------- poses
def _ease(t):
    return 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, t)))


def _mix(a, b, t):
    return [(xa + (xb - xa) * t, ya + (yb - ya) * t) for (xa, ya), (xb, yb) in zip(TRUNK[a], TRUNK[b])]


def pose(mood, f):
    """npc.pose, beat for beat, with the in-betweens kept (no rounding to whole grid cells)."""
    t = f / NF
    c1 = math.cos(2 * math.pi * t)
    p = dict(by=0.0, hy=0.0, hx=0.0, trunk=list(TRUNK['hang']), eyes='open', look=0.0, brow='neutral',
             mouth='smile', hands=[('fist', -5, 57), ('fist', 5, 57)], ear=0.0, tuft=0.0, tuft_lift=0.0,
             marks=None, tear=None, flex=0.0, pump=0, blush=0.0)
    p['by'] = -0.5 * (1 - c1) * 0.9                       # breathing: the chest rises and falls
    p['hy'] = p['by'] * 0.8
    p['tuft'] = math.sin(2 * math.pi * (t - 0.15))
    if mood == 'idle':
        sw = math.sin(2 * math.pi * t)
        p['trunk'] = [(x + sw * 0.9 * (y - 3) / 14, y) for x, y in TRUNK['hang']]
        p['look'] = 1.0 if f < 5 else (0.5 if f == 5 or f == 11 else 0.0)
        if f == 9:
            p['eyes'] = 'shut'
        elif f in (8, 10):
            p['eyes'] = 'half'
    elif mood == 'talk':
        seq = ['open1', 'open2', 'smile', 'open2', 'open1', 'grin', 'open2', 'open1', 'smile', 'open2', 'grin', 'open1']
        p['mouth'] = seq[f]
        p['trunk'] = _mix('hang', 'lift', 0.85)
        p['brow'] = 'raised' if f in (1, 3, 6, 9) else 'neutral'
        p['hy'] += 0.8 if p['mouth'] == 'open2' else 0
        up = [0, 0.4, 1, 1, 1, 1, 1, 0.6, 0.2, 0, 0, 0][f]
        p['hands'] = [('fist', -6, 57), ('palm', 23, 39 - 3 * up)]
        if f == 7:
            p['eyes'] = 'half'
    elif mood == 'happy':
        p['eyes'] = 'happy'
        p['brow'] = 'raised'
        p['mouth'] = 'laugh' if f % 4 < 2 else 'grin'
        b = abs(math.sin(2 * math.pi * t * 2))
        p['by'] = -b
        p['hy'] = -b * 1.6
        p['trunk'] = _mix('hang', 'curl', 1.0)
        p['tuft_lift'] = -b * 2
        p['hands'] = [('fist', -6, 57), ('thumb', 23, 34 - b)]
        p['marks'] = ('sparkle', f)
        p['blush'] = 1.0
    elif mood == 'angry':
        p['brow'] = 'angry'
        p['mouth'] = 'grit'
        p['trunk'] = [(x + (0.5 if f % 2 else -0.5) * (y - 3) / 10, y) for x, y in TRUNK['S']]
        p['ear'] = 1.0
        p['tuft_lift'] = -1
        slam = {2: -4, 3: -7, 4: -8, 5: 0}.get(f, 0)
        p['hands'] = [('fist', -6, 57), ('fist', 9, 57 + slam)]
        p['hx'] = (0.7 if f % 2 else -0.7) if f in (5, 6) else 0
        p['marks'] = ('vein', f) if f >= 5 else ('vein_small', f)
    elif mood == 'surprised':
        k = _ease(f / 3) if f < 3 else 1.0
        p['eyes'] = 'wide'
        p['brow'] = 'high'
        p['mouth'] = 'O'
        p['trunk'] = _mix('hang', 'up', k)
        p['hy'] = -2 * k
        p['by'] = -k
        p['ear'] = k
        p['tuft_lift'] = -3 * k
        p['hands'] = [('palm', -(10 + 13 * k), 57 - 21 * k), ('palm', 10 + 13 * k, 57 - 21 * k)]
        p['marks'] = ('shock', f) if f >= 2 else None
    elif mood == 'sad':
        p['eyes'] = 'down' if f != 9 else 'shut'
        p['brow'] = 'sad'
        p['mouth'] = 'frown'
        p['trunk'] = [(x + 0.3 * math.sin(2 * math.pi * t) * (y - 3) / 16, y) for x, y in TRUNK['droop']]
        p['hy'] = 1 + 0.3 * (1 - c1)
        p['ear'] = -1
        p['tuft_lift'] = 2
        p['tear'] = f
    elif mood == 'sip':
        k = _ease([0, 0.2, 0.55, 0.85, 1, 1, 1, 1, 0.85, 0.55, 0.2, 0][f])
        p['trunk'] = _mix('hang', 'sip', min(1.0, k * 1.4))
        p['hands'] = [('fist', -6, 57), ('cup', 10 - 7 * k, 57 - 25 * k)]
        if k > 0.95:
            p['eyes'] = 'shut'
        elif f in (8, 9):
            p['eyes'] = 'happy'
            p['blush'] = 0.6
    elif mood == 'flex':
        k = _ease(f / 3) if f < 3 else 1.0
        pump = 1 if f in (5, 6, 9, 10) else 0
        p['flex'] = max(0.01, k)
        p['pump'] = pump
        p['eyes'] = 'shut' if pump else 'open'
        p['brow'] = 'angry' if pump else 'raised'
        p['mouth'] = 'grin'
        p['trunk'] = _mix('hang', 'curl', k)
        p['by'] = -0.7 * pump
        p['hy'] = -0.7 * pump
        p['marks'] = ('sparkle', f) if pump else None
    return p


# ---------------------------------------------------------------- painting
class Fig:
    """The figure being painted: an RGBA array plus a per-pixel material tag (so the textures and the
    final passes know fur from gloss from cloth)."""
    def __init__(self):
        self.a = new(W, H)
        self.mat = np.zeros((H, W), np.int8)       # 0 none, 1 fur, 2 gloss, 3 other

    def part(self, m, ramp, mat=1, line=-2, R=None, amb=0.16, kd=0.95, cuts=None, spec=0, spec_thr=0.86,
             spec_cols=None, tex=None, profile='round', light=K.LIGHT, flat=0.0):
        """Shade a body part as a rounded solid; where it overlaps parts already drawn, a 1 px line one or two
        tones darker than that part marks the join (muscle against muscle)."""
        if not m.any():
            return
        if line:
            ring = K.dilate(m) & ~m & (self.a[..., 3] == 255)
            K.darken_mask(self.a, ring, line)
        n = K.dome_normals(m, R=R, profile=profile, blur=2)
        if flat:
            n = n * (1 - flat) + np.array([0, 0, 1.0]) * flat
            n /= np.linalg.norm(n, axis=2, keepdims=True)
        v = K.lambert(n, light, amb, kd)
        if tex is not None:
            v = v + tex
        sp = K.specular(n, spec) if spec else None
        K.paint_v(self.a, m, v, ramp, cuts=cuts, spec=sp, spec_thr=spec_thr, spec_cols=spec_cols)
        self.mat[m] = mat

    def dot(self, x, y, c):
        put(self.a, x, y, c)


def fur_tex(m, ox, oy, flow=(0.0, 1.0), amp=0.0, seed=0):
    """Fur strands anchored to the part (ox, oy): short strokes along the flow, staggered, as small tone
    offsets - they only flip a pixel where it sits near a tone boundary, so the fur reads as clusters."""
    X = _XX - ox
    Y = _YY - oy
    fx, fy = flow
    u = X * fx + Y * fy                       # along the strands
    v = X * fy - Y * fx                       # across
    lane = np.floor(v / 2.0)
    h = np.sin(lane * 12.9898 + seed) * 43758.5453
    ph = (h - np.floor(h)) * 6
    s = ((u + ph) % 6) < 3.2
    t = np.where(s, amp, -amp * 0.6) * ((lane % 2) * 2 - 1)
    return np.where(m, t, 0)


def barring(fig, m, ox, oy, period=7.0, seed=0.0):
    """The fireback's vermiculation: fine wavy dark bars across the grey plumage, anchored to the part."""
    X = _XX - ox
    Y = _YY - oy
    w = np.sin((Y + 1.3 * np.sin(X * 0.45 + seed) + 0.6 * np.sin(X * 0.17 + seed * 2)) * (2 * np.pi / period))
    bars = (w > 0.93) & m
    a = fig.a
    for tone_from, tone_to in ((PAL['fgrey4'], PAL['fgrey3']), (PAL['fgrey3'], PAL['fgrey2'])):
        sel = bars & np.all(a[..., :3] == np.array(tone_from, np.uint8), axis=2)
        a[sel, :3] = tone_to


def hand(fig, kind, cx, cy, flip, f=0):
    """Hands drawn at full density. (cx, cy) in pixels. flip: the right hand (mirror)."""
    s = -1 if flip else 1
    if kind == 'fist':
        body = K.ell(W, H, cx, cy + 1, 11, 9.5) | K.rect(W, H, int(cx - 10), int(cy - 3), 20, 9)
        fig.part(body, FUR, R=6, amb=0.12)
        # four knuckles along the top, the fingers folded down the front, the thumb across
        for k in range(4):
            kx = cx - 7.5 + k * 5
            kn = K.ell(W, H, kx, cy - 5, 2.9, 2.6)
            fig.part(kn, FUR, R=2.5, amb=0.16, line=-1)
        for k in range(3):
            lx = int(round(cx - 5 + k * 5))
            for yy in range(int(cy - 2), int(cy + 2)):
                K.tone(fig.a, lx, yy, -1)
        th, _ = K.capsule(W, H, [(cx - s * 9, cy + 2), (cx - s * 2, cy + 5), (cx + s * 4, cy + 4)], 3.2, 2.6, n=6)
        fig.part(th, FUR, R=2.5, amb=0.14, line=-2)
        put(fig.a, cx + s * 5, cy + 3, 'fgrey1')          # the thumbnail's edge
    elif kind == 'palm':
        pm = K.ell(W, H, cx, cy + 4, 10.5, 9.5)
        fig.part(pm, FUR, R=6, amb=0.12)
        for k, (dx, ln) in enumerate(((-7.5, 10), (-2.5, 12), (2.5, 12), (7.5, 10))):
            fm, _ = K.capsule(W, H, [(cx + dx * 0.9, cy - 1), (cx + dx * 1.05, cy - ln * 0.6), (cx + dx * 1.15, cy - ln)],
                              2.5, 2.2, n=5)
            fig.part(fm, FUR, R=2.2, amb=0.14, line=-2)
            put(fig.a, cx + dx * 1.15, cy - ln - 1, 'fgrey4')   # fingertip pad catching light
        th, _ = K.capsule(W, H, [(cx - s * 9, cy + 6), (cx - s * 14, cy + 1), (cx - s * 16, cy - 4)], 3.0, 2.4, n=5)
        fig.part(th, FUR, R=2.4, amb=0.14, line=-2)
        for k in range(4):                                  # palm creases
            put(fig.a, cx - 4 + k * 2, cy + 5 + (k % 2), 'fgrey2')
    elif kind == 'thumb':
        body = K.ell(W, H, cx, cy + 4, 10, 10)
        fig.part(body, FUR, R=6, amb=0.12)
        for k in range(4):                                  # curled fingers, seen side on
            fm = K.ell(W, H, cx + s * 2, cy + 1 + k * 4.2, 8, 2.6)
            fig.part(fm, FUR, R=2.2, amb=0.14, line=-2)
        th, _ = K.capsule(W, H, [(cx - s * 3, cy - 1), (cx - s * 3.5, cy - 8), (cx - s * 3, cy - 14)], 3.4, 2.8, n=5)
        fig.part(th, FUR, R=2.5, amb=0.16, line=-2)
        put(fig.a, cx - s * 3, cy - 16, 'fgrey4'); put(fig.a, cx - s * 2, cy - 16, 'fgrey3')
    elif kind == 'cup':
        # a little matcha cup held in the fist
        cup, cm = K.lathe(16, 13, lambda t: 7 - 1.2 * t, ['wood1', 'wood2', 'paper2', 'paper3', 'paper4'],
                          spec_pow=30, spec_cols=['white'], spec_thr=0.9)
        K.paste(fig.a, cup, int(cx - 8), int(cy - 19))
        fig.mat[cm.nonzero()[0] + int(cy - 19), cm.nonzero()[1] + int(cx - 8)] = 3
        for x in range(int(cx - 7), int(cx + 8)):
            put(fig.a, x, cy - 19, 'paper4' if x < cx + 2 else 'paper3')
            if abs(x - cx) < 5.5:
                put(fig.a, x, cy - 18, 'leaf3' if x < cx - 1 else 'leaf2')
        put(fig.a, cx - 3, cy - 18, 'leaf5'); put(fig.a, cx - 2, cy - 18, 'leaf4')
        hand(fig, 'fist', cx, cy, flip, f)
        if f % 4 < 2:
            for k, (dx, dy) in enumerate(((0, -22), (1, -24), (0, -26), (-1, -28))):
                put(fig.a, cx + dx, cy + dy, 'cloud3' if k < 2 else 'cloud2')


EYE_W = 3.6


def eye(fig, cx, cy, kind, look, s):
    """A bead eye in its scarlet skin: wet black with a two-pixel shine; the moods change its shape."""
    a = fig.a
    lx = cx + look * 1.5
    if kind in ('open', 'half', 'down', 'wide'):
        rx, ry = (3.8, 4.8) if kind == 'wide' else (3.0, 3.8)
        em = K.ell(W, H, lx, cy, rx, ry)
        if kind == 'wide':                                    # the whites showing round it
            wm = K.ell(W, H, lx, cy, rx + 1.4, ry + 1.4)
            fill(a, wm, 'paper4')
            fill(a, wm & ~K.erode(wm) & (_YY > cy), 'paper2')
        fill(a, em, 'ink')
        fill(a, em & (_YY > cy + ry * 0.35) & (_XX > lx), 'gloss1')       # the bead's lower glow
        sy = cy - ry * 0.45 + (1.6 if kind == 'down' else 0)
        put(a, lx - 1, sy, 'white'); put(a, lx, sy, 'white'); put(a, lx - 1, sy + 1, 'cloud2')
        if kind == 'half':
            lid = em & (_YY < cy - 0.2)
            fill(a, lid, 'scarlet2')
            fill(a, lid & ~K.shift(lid, 0, -1) & em, 'scarlet0')
            fill(a, K.shift(lid & ~K.shift(lid, 0, -1), 0, 0) & em & (_YY >= cy - 1.2) & (_YY < cy + 0.5), 'ink')
        if kind == 'down':
            lid = em & (_YY < cy - 1.0)
            fill(a, lid, 'scarlet2')
            for x in range(int(lx - 3), int(lx + 4)):
                put(a, x, cy - 1, 'ink')
    elif kind == 'shut':
        for x in range(int(cx - 3), int(cx + 4)):
            put(a, x, cy + 1 + (0.6 if abs(x - cx) > 2 else 0), 'ink')
        put(a, cx - 3 * s, cy + 2, 'ink')
    elif kind == 'happy':                                      # ^ ^
        for x in range(-3, 4):
            y = cy + 1 - (3 - abs(x)) * 0.8
            put(a, cx + x, y, 'ink'); put(a, cx + x, y + 1, 'ink')


def brow(fig, cx, cy, kind, s):
    """Thick brows: a tapered stroke with a lit top edge. s: -1 his right (viewer's left), +1 his left."""
    # (inner end dy, middle dy, outer end dy, thickness) in pixels; inner end is toward the centre line
    shapes = {'neutral': (0.5, -1.0, 0.5, 5.6), 'raised': (-1.5, -4.5, -2.0, 5.6), 'angry': (4.5, 1.0, -2.5, 6.2),
              'sad': (-3.5, -1.5, 2.5, 5.4), 'high': (-5, -8.5, -5.5, 5.4)}
    i0, mid, o0, th = shapes[kind]
    xi, xo = cx - s * 5.5, cx + s * 6.5
    pts = [(xi, cy + i0), (cx + s * 0.5, cy + mid), (xo, cy + o0)]
    m, _ = K.capsule(W, H, pts, th * 0.5, th * 0.32, n=6)
    fill(fig.a, m, 'gloss1')
    fill(fig.a, m & ~K.shift(m, 0, -2), 'gloss0')                 # the underside in shade
    top = m & ~K.shift(m, 0, 1)
    fill(fig.a, top, 'gloss2')
    fill(fig.a, top & ((_XX - cx) * s < 0), 'gloss3')

    fig.mat[m] = 3


def mouth(fig, cx, cy, kind):
    a = fig.a
    if kind == 'smile':
        for x in range(-6, 7):
            put(a, cx + x, cy + 1 + (x * x) / 26.0 * -1 + 1.2, 'ink')
        put(a, cx - 7, cy, 'ink'); put(a, cx + 7, cy, 'ink')
    elif kind == 'frown':
        for x in range(-6, 7):
            put(a, cx + x, cy + 2.4 - (36 - x * x) / 22.0, 'ink')
    elif kind in ('grin', 'laugh', 'open1', 'open2', 'grit', 'O'):
        if kind == 'O':
            m = K.ell(W, H, cx, cy + 3, 4.0, 4.6)
        else:
            hgt = {'grin': 3.6, 'laugh': 7.5, 'open1': 4.0, 'open2': 6.0, 'grit': 4.0}[kind]
            wid = {'grin': 12, 'laugh': 12.5, 'open1': 9.5, 'open2': 10.5, 'grit': 12}[kind]
            m = K.ell(W, H, cx, cy + 0.5, wid, hgt * 1.0) & (_YY >= cy - (0 if kind in ('open1', 'open2', 'O') else 0.5))
            if kind in ('open1', 'open2'):
                m = K.ell(W, H, cx, cy + hgt * 0.5, wid * 0.8, hgt * 0.75)
        fill(a, K.dilate(m) & ~m, 'ink')
        fill(a, m, 'red0')
        if kind in ('open2', 'laugh', 'O'):                    # the tongue
            tm = m & K.ell(W, H, cx + 1, cy + (8 if kind == 'laugh' else 6), 6.5, 3.6)
            fill(a, tm, 'scarlet2')
            fill(a, tm & ~K.shift(tm, 0, 1), 'scarlet3')
        if kind in ('grin', 'laugh', 'grit'):                  # the teeth
            tt = m & (_YY < cy + (2.2 if kind != 'grit' else 4))
            fill(a, tt, 'paper4')
            fill(a, tt & ~K.shift(tt, 0, -1), 'paper2')
            if kind == 'grit':
                for x in range(-9, 10, 3):
                    for y in range(-1, 5):
                        if m[int(cy + y), int(cx + x)]:
                            put(a, cx + x, cy + y, 'paper1')
                lo = m & (_YY >= cy + 1.5)
                fill(a, lo & (_YY < cy + 2.5), 'ink')
        fig.mat[K.dilate(m)] = 3


def render(mood, f):
    p = pose(mood, f)
    fig = Fig()
    a = fig.a
    by, hx, hy = p['by'], HX0 + p['hx'], HY0 + p['hy']
    bx = BX0 + p['hx']
    above = DY < CE
    flex = p['flex']
    tl = p['tuft_lift']
    sw = p['tuft']
    # ---- topknot: the fireback's crest, tied up like an old ponytail; glossy locks with strand lines
    knot = (hx + 1, hy - 12 + tl * 0.3)
    hair = np.zeros((H, W), bool)
    locks = []
    for j, (reach, drop, r0) in enumerate(((10, 3, 2.6), (13, 0, 2.2), (8, 6, 2.0))):
        tip = (hx + 4 + reach + sw * (1 + j * 0.4), hy - 15 + drop + tl * 0.5 + abs(sw) * 0.5)
        m, smp = S([knot, (hx + 2, hy - 17 + tl), (hx + 5 + reach * 0.4, hy - 20 + tl + j),
                    (hx + 3 + reach * 0.8 + sw * 0.6, hy - 19 + drop * 0.5 + tl), tip], r0 * 1.1, 0.15)
        locks.append(smp)
        hair |= m
    fig.part(hair, HAIR, mat=3, R=4, spec=26, spec_thr=0.86, spec_cols=['gloss4'], amb=0.1)
    for smp in locks:                                       # strand lines along each lock, a sheen on top
        pts_d = [(x + r * 0.3, y + r * 0.25) for (x, y, r) in smp[3:-4]]
        pts_l = [(x - r * 0.35, y - r * 0.45) for (x, y, r) in smp[3:-6]]
        for (x0, y0), (x1, y1) in zip(pts_d, pts_d[1:]):
            K.line(a, x0, y0, x1, y1, 'gloss0')
        for (x0, y0), (x1, y1) in zip(pts_l[::2], pts_l[1::2]):
            K.line(a, x0, y0, x1, y1, 'gloss3')
    # ---- ears: big and fanned, flared when he's worked up, flat when sad; an old notch in the left one
    e = p['ear']
    for s in (-1, 1):
        ear = E(hx + s * (13 + e), hy + 1 + (2 if e < 0 else 0), 6.5 + max(0, e), 8.5) | E(hx + s * (11 + e), hy + 8, 4, 4)
        ear &= (DX - hx) * s > 5
        if s > 0:
            ear &= ~E(hx + 19.4 + e, hy - 2.5, 1.2, 1.1)          # the notch
        fig.part(ear, FUR, R=7, amb=0.14, tex=fur_tex(ear, *px(hx + s * 13, hy), flow=(s * 0.5, 0.86), seed=s))
        inner = E(hx + s * (13 + e), hy + 1, 3.6, 5.8) & ear & ((DX - hx) * s > 10)
        n = K.dome_normals(inner, R=4)
        v = 0.55 - 0.4 * (n @ K.LIGHT)                            # the hollow: lit on its far side
        K.paint_v(a, inner, v, ['fgrey0', 'fgrey1', 'fgrey2'], cuts=[0.3, 0.5])
        for k in range(3):                                        # veins in the ear
            x0, y0 = px(hx + s * (11.5 + e), hy - 2 + k * 3)
            K.line(a, x0, y0, x0 + s * (6 + k), y0 + 3 - k, 'scarlet0')
    # ---- body: neck and traps, a V torso, each muscle its own rounded shape
    traps = P([(bx - 8, 22 + by), (bx + 8, 22 + by), (bx + 20, 31 + by), (bx - 20, 31 + by)])
    torso = P([(bx - 19, 30 + by), (bx + 19, 30 + by), (bx + 16, 43), (bx + 12, CE + 1), (bx - 12, CE + 1),
               (bx - 16, 43)]) & above
    fig.part(traps | torso, GLOSS, mat=2, R=14, amb=0.1, spec=24, spec_thr=0.9, spec_cols=['gloss3'])
    if not flex:
        for s in (-1, 1):                                          # biceps at the sides (grey wing colour)
            bi = E(bx + s * 21, 42 + by * 0.5, 5.8, 7.4) & above
            fig.part(bi, FUR, R=9, tex=fur_tex(bi, *px(bx + s * 21, 42), flow=(0, 1), seed=3 + s))
    for s in (-1, 1):                                              # pecs: glossy black, a sheen on each
        pe = E(bx + s * 7.5, 35.5 + by, 7.6, 5.0)
        fig.part(pe, GLOSS, mat=2, R=9, amb=0.08, spec=20, spec_thr=0.8, spec_cols=['gloss3', 'gloss4'])
    for row, y in enumerate((41.5, 45.5)):                         # the six-pack (bottom pair under the cloth)
        for s in (-1, 1):
            ab = E(bx + s * 2.7, y, 2.7, 2.1)
            fig.part(ab, GLOSS, mat=2, R=4, amb=0.08, spec=16, spec_thr=0.82, spec_cols=['gloss3'])
    for s in (-1, 1):                                              # serratus notches
        for (dx, dy) in ((10, 40), (11, 42), (10.4, 44)):
            x0, y0 = px(bx + s * dx, dy)
            put(a, x0, y0, 'gloss3'); put(a, x0 + s, y0 + 1, 'gloss0')
    for s in (-1, 1):                                              # deltoids cap the shoulders
        de = E(bx + s * 19.5, 32.5 + by, 6.6, 5.6)
        fig.part(de, FUR, R=9, tex=fur_tex(de, *px(bx + s * 19.5, 32.5), flow=(s * 0.3, 0.95), seed=7 + s))
    # ---- the feather collar: golden fire feathers flaring behind, the glossy ruff, silver hackles
    nk = 27 + by
    for k in range(8):
        an = math.pi * (1.06 + 0.88 * k / 7)
        root = (bx + math.cos(an) * 12, nk - 2 + math.sin(an) * 4)
        tip = (bx + math.cos(an) * 23, nk - 3 + math.sin(an) * 9)
        fm, smp = S([root, ((root[0] + tip[0]) / 2, (root[1] + tip[1]) / 2 - 0.6), tip], 2.4, 0.6, n=6)
        rx_, ry_ = px(*root)
        tx_, ty_ = px(*tip)
        L2 = (tx_ - rx_) ** 2 + (ty_ - ry_) ** 2
        along = np.clip(((_XX - rx_) * (tx_ - rx_) + (_YY - ry_) * (ty_ - ry_)) / L2, 0, 1)
        fig.part(fm, FIRE, mat=3, R=3, amb=0.1, kd=0.7, line=-1, tex=0.45 * along - 0.1, spec=20, spec_thr=0.92,
                 spec_cols=['gold4'])
        sh_ = [(x, y - r * 0.15) for (x, y, r) in smp[1:-2]]       # the shaft
        for (x0, y0), (x1, y1) in zip(sh_, sh_[1:]):
            K.line(a, x0, y0, x1, y1, 'copper1')
    for k in range(9):
        u = (k - 4) / 4
        x = bx + u * 16
        y = nk + 1.5 + 1.5 * u * u
        sc = E(x, y, 3.0, 3.2) | P([(x - 2.6, y + 1), (x + 2.6, y + 1), (x + 0.3, y + 5.2)])
        fig.part(sc, GLOSS, mat=2, R=4, amb=0.08, line=-1, spec=18, spec_thr=0.78, spec_cols=['gloss3', 'gloss4'])
    for k in list(range(0, 11, 2)) + list(range(1, 11, 2)):
        u = (k - 5) / 5
        x = bx + u * 12
        y = nk - 1 + u * u + (0.6 if k % 2 else 0)
        ln = 3.6 + (0.8 if k % 2 else 0)
        hm = E(x, y - 0.5, 2.0, 2.2) | P([(x - 1.9, y), (x + 1.9, y), (x + 0.3, y + ln)])
        fig.part(hm, FUR, R=3.5, amb=0.22, line=-1)
        fill(a, hm & (DY >= y + 1.8), 'fgrey1')                    # dark tips
        x0, y0 = px(x, y)
        put(a, x0, y0 - 4, 'fgrey5'); put(a, x0, y0 - 3, 'fgrey4')    # the shaft catching light
    # ---- pha khao ma round the waist: checked cotton, rolled top edge, the knot and its tails
    cloth = torso & (DY >= 48) & above
    n = K.dome_normals(cloth | K.shift(cloth, 0, -8), R=14)
    lit = K.lambert(n, amb=0.2)
    U_ = (_XX - px(bx, 0)[0]) + 120
    V_ = (_YY - px(0, 48)[1])
    cu, cv_ = U_ % 12, V_ % 12
    wht_u, wht_v = (cu < 2), (cv_ < 2)
    ind_u, ind_v = (cu >= 7) & (cu < 9), (cv_ >= 7) & (cv_ < 9)
    base = np.full((H, W), 3)                                     # 3 red, 2 dark red, 1 white, 0 indigo
    base[ind_u | ind_v] = 0
    base[wht_u | wht_v] = 1
    base[(wht_u & wht_v)] = 4                                     # where the white threads cross: brightest
    base[(ind_u & ind_v)] = 5
    base[(wht_u & ind_v) | (ind_u & wht_v)] = 6
    ramps = {3: ['red0', 'red1', 'red2', 'red3'], 0: ['indigo0', 'indigo1', 'indigo2', 'indigo3'],
             1: ['red2', 'paper1', 'paper2', 'paper3'], 4: ['paper2', 'paper3', 'paper4', 'white'],
             5: ['gloss0', 'indigo0', 'indigo1', 'indigo2'], 6: ['red1', 'red2', 'red3', 'paper2']}
    for kk, rmp in ramps.items():
        sel = cloth & (base == kk)
        if sel.any():
            vv = lit + 0.04 * (((U_ + V_) % 2) == 0)               # the twill catches light on the diagonal
            idx = K.quant(vv, 4, [0.4, 0.6, 0.85])
            pal = K.ramp_rgb(rmp)
            a[sel, :3] = pal[idx[sel]]
            a[sel, 3] = 255
    fig.mat[cloth] = 3
    top_edge = cloth & ~K.shift(cloth, 0, 1)
    roll = K.dilate(top_edge, 1) & cloth & (_YY < px(0, 48)[1] + 3)
    fill(a, roll, 'red3')
    fill(a, roll & ~K.shift(roll, 0, 1), 'red4')
    fill(a, K.shift(top_edge, 0, -1) & torso & ~cloth, 'ink')     # the rolled top's shadow on his belly
    for k in range(4):                                             # wrinkles pulled toward the knot
        x0, y0 = px(bx + 2 + k * 1.6, 49.5 + k * 0.4)
        K.line(a, x0, y0, x0 + 12, y0 - 2, 'red0')
    kx, ky = bx + 9, 49
    km = E(kx, ky, 2.6, 2.1)
    fig.part(km, CLOTH, mat=3, R=4, amb=0.2, line=-1)
    x0, y0 = px(kx - 1, ky - 1)
    put(a, x0, y0, 'paper4'); put(a, x0 + 1, y0, 'paper3')
    tail = P([(kx, ky + 1), (kx + 3, ky + 1), (kx + 4.5, CE), (kx + 1, CE)]) & above
    fig.part(tail, CLOTH, mat=3, R=3, amb=0.2, line=-1)
    for x in range(int(px(kx, 0)[0]), int(px(kx + 4, 0)[0]), 4):
        K.line(a, x, px(0, ky + 1.5)[1], x + 2, px(0, CE)[1] - 1, 'red1')
    # ---- flexing arms
    if flex:
        up = flex
        for s in (-1, 1):
            bi = E(bx + s * (22 + 2 * up), 40 - 12 * up + by, 5.6 + 0.9 * p['pump'], 6.6 - up) & above
            fig.part(bi, FUR, R=9, line=-2, tex=fur_tex(bi, *px(bx + s * 22, 40 - 12 * up), flow=(0, 1)))
            fore, _ = S([(bx + s * (24 + 2 * up), 36 - 8 * up + by), (bx + s * (25 + up), 30 - 10 * up),
                         (bx + s * (22 + up), 24 - 9 * up)], 3.4, 3.0)
            fig.part(fore & above, FUR, R=7, line=-2,
                     tex=fur_tex(fore, *px(bx + s * 24, 30 - 10 * up), flow=(s * 0.2, -0.98)))
            hx_, hy_ = px(bx + s * (22 + up), 24 - 9 * up)
            hand(fig, 'fist', hx_, hy_, s > 0, f)
            de = E(bx + s * 19.5, 32.5 + by, 6.6, 5.6)
            fig.part(de, FUR, R=9, line=-2, tex=fur_tex(de, *px(bx + s * 19.5, 32.5), flow=(s * 0.3, 0.95)))
            if p['pump']:                                          # a vein on the pumped biceps
                x0, y0 = px(bx + s * (21 + 2 * up), 37 - 12 * up)
                K.line(a, x0, y0, x0 + s * 4, y0 + 5, 'fgrey2')
    # ---- head
    head = E(hx, hy - 1, 11.2, 10.0) | E(hx - 4.5, hy - 7.5, 6.6, 5) | E(hx + 4.5, hy - 7.5, 6.6, 5) | E(hx, hy + 5, 9, 5.5)
    fig.part(head, FUR, R=16, amb=0.14, tex=fur_tex(head, *px(hx, hy), flow=(0, 1), seed=11))
    for s in (-1, 1):                                              # cheeks and the brow ridge, softly modelled
        ch = E(hx + s * 6.5, hy + 5.0, 4.2, 3.4) & head
        fig.part(ch, FUR, R=6, amb=0.2, line=0)
    tie = E(hx + 1, hy - 11 + tl * 0.3, 1.9, 1.5)
    fig.part(tie, CLOTH, mat=3, R=2, amb=0.2, line=-1)
    for s in (-1, 1):                                              # the fireback's scarlet skin round the eyes
        sk = E(hx + s * 5, hy + 0.5, 3.4, 2.5)
        fig.part(sk, SKIN, mat=3, R=4, amb=0.25, line=-1, spec=20, spec_thr=0.9, spec_cols=['scarlet4'])
        x0, y0 = px(hx + s * 5, hy + 2.5)
        for k in range(-3, 4, 3):                                  # wrinkles under the eye
            put(a, x0 + k, y0 + 1, 'scarlet1')
    if p['blush']:
        for s in (-1, 1):
            x0, y0 = px(hx + s * 7.5, hy + 4)
            for (dx, dy) in ((-1, 0), (1, 0), (0, 1), (2, 1)):
                put(a, x0 + dx, y0 + dy, 'scarlet2')
    # mouth under the trunk, tusks
    mx, my = px(hx, hy + 6.3)
    mouth(fig, mx, my, p['mouth'])
    for s in (-1, 1):
        tm, smp = S([(hx + s * 3, hy + 6.6), (hx + s * 4.9, hy + 8.6), (hx + s * 5.5, hy + 10.8)], 1.25, 0.55, n=6)
        fig.part(tm, IVORY, mat=3, R=2, amb=0.3, line=-1, spec=20, spec_thr=0.9, spec_cols=['white'])
        for (x, y, r) in smp[2:-2:3]:                              # growth rings on the ivory
            put(a, x + r * 0.5, y, 'paper2')
    # eyes and brows
    for s in (-1, 1):
        ex, ey = px(hx + s * 5, hy + 0.2)
        eye(fig, ex, ey, p['eyes'], p['look'] if p['eyes'] in ('open', 'half') else 0, s)
        bx_, by_ = px(hx + s * 5, hy - 4.6)
        brow(fig, bx_, by_, p['brow'], s)
    # trunk: a tapered tube with wrinkle rings, lit down its left side
    tpts = [(hx + x, hy + y) for x, y in p['trunk']]
    tm, smp = S(tpts, 2.7, 1.3)
    fig.part(tm, FUR, R=6, amb=0.14, line=-2)
    for i in range(6, len(smp) - 4, 7):                            # wrinkle rings across the trunk
        (x, y, r), (x2, y2, _) = smp[i], smp[min(len(smp) - 1, i + 1)]
        dx, dy = x2 - x, y2 - y
        ln = math.hypot(dx, dy) or 1
        nx_, ny_ = -dy / ln, dx / ln
        for k in np.linspace(-r * 0.6, r * 0.6, max(3, int(r * 1.2))):
            put(a, x + nx_ * k, y + ny_ * k, 'fgrey2')
            put(a, x + nx_ * k - dx / ln, y + ny_ * k - dy / ln, 'fgrey4' if k < 0 else 'fgrey3')
    xe, ye, re_ = smp[-1]
    put(a, xe, ye, 'fgrey0'); put(a, xe + 1, ye, 'fgrey1')          # the nostril at the tip
    # ---- forearms + hands
    if not flex:
        for s, (kind, hx_, hy_) in zip((-1, 1), p['hands']):
            hpx, hpy = bx + hx_, hy_
            elbow = (bx + s * 21, 48)
            if hpy > 50:
                fa, _ = S([elbow, ((elbow[0] + hpx) / 2, (elbow[1] + hpy) / 2 + 1), (hpx, hpy)], 4.0, 3.4)
            else:
                mid = ((elbow[0] + hpx) / 2 + s * 3, (elbow[1] + hpy) / 2)
                fa, _ = S([elbow, mid, (hpx, hpy + 2)], 3.8, 3.2)
            fig.part(fa, FUR, R=9, line=-2,
                     tex=fur_tex(fa, *px(elbow[0], elbow[1]), flow=(np.sign(hpx - elbow[0]) * 0.8, 0.6), seed=s))
            X0, Y0 = px(hpx, hpy)
            if kind == 'palm':
                Y0 -= 3
            hand(fig, kind, X0, Y0, s > 0, f)
            if s < 0 and kind == 'fist':                          # an old scar across a knuckle
                put(a, X0 - 6, Y0 - 6, 'fgrey5'); put(a, X0 - 5, Y0 - 5, 'fgrey4')
    gl = fig.mat == 2
    sx_, sy_ = px(bx, 31 + by)                                    # the line between the pecs
    for y in range(int(sy_), int(sy_ + 26)):
        if gl[y, int(sx_)]:
            put(a, sx_, y, 'gloss0')
    # ---- the plumage barring over all the grey fur
    barring(fig, fig.mat == 1, *px(bx, 30), period=7.0, seed=0.7)
    # ---- mood marks
    mk = p['marks']
    marks = []
    if mk:
        kind, k = mk
        if kind == 'sparkle':
            for (sx, sy, ph) in ((hx - 15, hy - 12, 0), (hx + 16, hy - 9, 2), (hx + 12, hy - 20, 4)):
                r = [0, 1.5, 3, 1.5, 0.6, 0][(k + ph) % 6]
                if r:
                    X0, Y0 = px(sx, sy)
                    ri = int(round(r * 2))
                    for d in range(-ri, ri + 1):
                        c = 'white' if abs(d) < ri * 0.4 else 'gold4'
                        marks.append((X0 + d, Y0, c)); marks.append((X0, Y0 + d, c))
                    if r > 2:
                        for d in (-2, 2):
                            marks.append((X0 + d, Y0 + d, 'gold3')); marks.append((X0 + d, Y0 - d, 'gold3'))
        elif kind in ('vein', 'vein_small'):
            X0, Y0 = px(hx + 7, hy - 8)
            big = kind == 'vein'
            art = ['..X...X..', '.X.X.X.X.', 'X..X.X..X', '.XX...XX.', '.........', '.XX...XX.', 'X..X.X..X',
                   '.X.X.X.X.', '..X...X..'] if (big and k % 2 == 0) else \
                  ['.X...X.', 'X.X.X.X', '.XX.XX.', '.......', '.XX.XX.', 'X.X.X.X', '.X...X.']
            o = len(art) // 2
            for j_, row in enumerate(art):
                for i_, ch in enumerate(row):
                    if ch == 'X':
                        marks.append((X0 + i_ - o, Y0 + j_ - o, 'scarlet3'))
                        marks.append((X0 + i_ - o + 1, Y0 + j_ - o + 1, 'scarlet1'))
            if big and k in (5, 6):
                cx0, cy0 = px(bx + 10, 57)
                for (dx, dy, ln) in ((-1, 0, 6), (1, 0, 6), (-0.8, -0.6, 5), (0.8, -0.6, 5), (0, -1, 4)):
                    for t in range(ln):
                        marks.append((cx0 + dx * (16 + t), cy0 + dy * (10 + t), 'paper4'))
        elif kind == 'shock':
            for (dx, dy) in ((-13, -12), (-15, -9), (13, -12), (15, -9), (0, -17)):
                X0, Y0 = px(hx + dx, hy + dy)
                sx_ = 1 if dx > 0 else (-1 if dx < 0 else 0)
                for t in range(5):
                    marks.append((X0 + sx_ * t, Y0 - t * (1 if dx == 0 else 0.6), 'paper4'))
    if p['tear'] is not None:
        X0, Y0 = px(hx - 6, hy + 2)
        ty = Y0 + (p['tear'] % 6) * 3
        for (dx, dy, c) in ((0, 0, 'sky4'), (0, 1, 'sky3'), (-1, 1, 'sky3'), (1, 1, 'sky2'), (0, 2, 'sky2'),
                            (-1, 2, 'sky2'), (0, 3, 'sky1')):
            marks.append((X0 + dx, ty + dy, c))
        for y in range(int(Y0), int(ty)):
            marks.append((X0, y, 'fgrey4'))                           # its wet track
    # ---- below the counter edge only forearms, hands, the cup and shadows show
    keep = np.zeros((H, W), bool)
    if not flex:
        for s, (kind, hx_, hy_) in zip((-1, 1), p['hands']):
            hpx, hpy = bx + hx_, hy_
            elbow = (bx + s * 21, 48)
            if hpy > 50:
                fa, _ = S([elbow, ((elbow[0] + hpx) / 2, (elbow[1] + hpy) / 2 + 1), (hpx, hpy)], 5.0, 4.4)
            else:
                mid = ((elbow[0] + hpx) / 2 + s * 3, (elbow[1] + hpy) / 2)
                fa, _ = S([elbow, mid, (hpx, hpy + 2)], 4.8, 4.2)
            keep |= fa | E(hpx, hpy, 6, 5.5)
    below = DY >= CE
    a[below & ~keep] = 0
    # ---- outline: a selective line (a darker shade of what it touches), firmer than a prop's
    out = K.finish(a, steps=3, lit_steps=2)
    for (x, y, c) in marks:
        put(out, x, y, c)
    # ---- shadows on the counter (light from the window behind him), under everything
    sh = new(W, H)
    sh[..., :3] = SHADOW

    def shadow(cx, cy, rx, ry, al):
        d = ((DX - cx) / rx) ** 2 + ((DY - cy) / ry) ** 2
        for lim, aa in ((1.0, al * 0.55), (0.55, al)):
            m = (d <= lim) & (sh[..., 3] < aa)
            sh[m, 3] = int(aa)
    shadow(bx, CE + 1.5, 18, 2.2, 110)
    if not flex:
        for s, (kind, hx_, hy_) in zip((-1, 1), p['hands']):
            if hy_ > 50:
                shadow(bx + (s * 21 + hx_) / 2 + 1, hy_ + 3, abs(hx_ - s * 21) / 2 + 4, 2.4, 120)
    sh[out[..., 3] == 255, 3] = 0
    res = new(W, H)
    K.paste(res, sh)
    K.paste(res, out)
    return res


MOODS = ['idle', 'talk', 'happy', 'angry', 'surprised', 'sad', 'sip', 'flex']


@rprop('uncle_pong', anchor='none', shadow='none')
def uncle_pong():
    return {m: [render(m, f) for f in range(NF)] for m in MOODS}
