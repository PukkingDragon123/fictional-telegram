"""The Ashwood Forest's animals: the tribe's pets, the wall salamander, forest critters and bugs.

Everything here is hand-pixelled. Each creature is drawn as string grids of tone letters (one grid per
pose, or a body grid plus small part grids - head, tail, legs - placed per frame the way a pixel artist
keys a walk cycle). Letters map to the Ashwood ramps (ash_palette) and the pack's own ramps; nothing is
generated from noise and nothing is resampled. Light comes from the upper left: tops and left edges get
the lighter tones, bellies and right edges the darker ones, and every frame gets ash_palette.selout()
(a selective outline: each edge takes the colour of the part it touches, darker). Bugs of 3-6 px get a
1 px dark shadow below-right instead, so the outline does not swallow them.

Groups and creatures (one folder each under teahouse-assets/ashwood_forest/fauna/):
    pets       cat (sit, sleep, walk, groom), dog (lie, sit, walk, sniff), hen_russet / hen_silver
               (peck, walk, flap)
    salamander climb (seen from above on a wall), pause, crawl (side view on the ground)
    critters   squirrel, rabbit, fox, deer, owl, woodpecker, frog, hedgehog, snail
    bugs       ash moth, glow-mites (violet and warm), beetles, butterflies, dragonfly, ladybird,
               ants, spider in its web, bees at flowers

Files per animation, in <creature>/:
    <creature>_<anim>_sheet.png   frames left to right, wrapping into rows no wider than 4096 px
    <creature>_<anim>.png         frame 0
    <creature>_<anim>.json        {name, anim, frames, fps, w, h, sheet_cols, anchor, facing, path?, note?}
    <creature>_<anim>.gif         4x preview on the forest floor and on the mist, looping
and <creature>/<creature>.json lists every record of the creature. anchor = [x, y] of the ground
contact under the feet (for wall climbers: the centre of the wall contact). Flying bugs come two
ways: '<bug>_flap' is the wing cycle in place with a looping 'path' in the JSON ([x, y] per frame of
the flight loop, frame i uses flap frame i % flap_frames), and '<bug>_fly' is the same flight baked
into a box sheet whose last frame meets the first.

fauna/contact/<group>_floor.png and <group>_mist.png are 4x contact sheets of every frame.

    python3 teahouse-assets/generator/ash_fauna.py           # rebuild everything
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pixel                                   # noqa: E402
import ash_palette as AP                       # noqa: E402
from pixel import PAL                          # noqa: E402

OUT = os.path.join(os.path.dirname(HERE), 'ashwood_forest', 'fauna')
BGS = dict(floor=PAL['ashsoil2'], mist=PAL['mist4'])
RECORDS = []                                   # every animation, filled by the builders


# ================================================================ drawing helpers
def G(s):
    """A pixel grid from a triple-quoted block: one row per line, '.' is transparent."""
    return [ln.strip() for ln in s.strip('\n').split('\n') if ln.strip()]


def R(*runs, top=0):
    """A pixel grid from runs: R((row, col, 'text'), ...) - each run starts at its column, so long grids
    can be written without counting dots. Rows run from `top`."""
    rows = {}
    for r, c, t in runs:
        rows.setdefault(r, {})
        for i, ch in enumerate(t):
            if ch != '.':
                rows[r][c + i] = ch
    h = max(rows) + 1
    w = max(max(d) for d in rows.values() if d) + 1
    return [''.join(rows.get(r, {}).get(x, '.') for x in range(w)) for r in range(top, h)]


def new(w, h):
    return np.zeros((h, w, 4), np.uint8)


def rgb(c):
    return PAL[c] if isinstance(c, str) else tuple(c)


def px(a, x, y, c):
    x, y = int(x), int(y)
    if 0 <= y < a.shape[0] and 0 <= x < a.shape[1] and c is not None:
        a[y, x, :3] = rgb(c)
        a[y, x, 3] = 255


def stamp(a, rows, legend, x, y, flip=False, only_empty=False):
    """Draw a grid with its top-left at (x, y). flip mirrors it left-right inside its own width."""
    W = max(len(r) for r in rows)
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch == '.' or legend.get(ch) is None:
                continue
            xx = x + (W - 1 - c if flip else c)
            if only_empty and 0 <= y + r < a.shape[0] and 0 <= xx < a.shape[1] and a[y + r, xx, 3]:
                continue
            px(a, xx, y + r, legend[ch])


def shade(legend, n):
    """The same legend n steps along each ramp (negative = darker): the far-side legs, the shadow side."""
    out = {}
    for k, v in legend.items():
        out[k] = None if v is None else pixel.step(rgb(v), n)
    return out


def over(a, rows, legend, x, y, line='ash2', sides=((0, 1), (0, -1), (1, 0), (-1, 0)), flip=False):
    """Stamp a part (a raised paw, a near leg) over the body and draw an internal line where it overlaps,
    so the two forms separate the way a pixel artist draws them."""
    layer = new(a.shape[1], a.shape[0])
    stamp(layer, rows, legend, x, y, flip=flip)
    m = layer[..., 3] > 0
    ring = np.zeros_like(m)
    for dy, dx in sides:
        ring |= np.roll(np.roll(m, dy, 0), dx, 1)
    ring &= ~m & (a[..., 3] > 0)
    a[ring, :3] = rgb(line)
    a[m] = layer[m]
    return a


def flip(a):
    return a[:, ::-1].copy()


def outline(a):
    return AP.selout(a)


def drop_shadow(a, col='char0', offs=((1, 1),)):
    """For bugs too small for a full outline: a dark pixel below-right of the body."""
    a = a.copy()
    al = a[..., 3] > 0
    for dx, dy in offs:
        m = np.zeros_like(al)
        m[dy:, dx:] = al[:a.shape[0] - dy, :a.shape[1] - dx]
        m &= ~(a[..., 3] > 0)
        a[m, :3] = rgb(col)
        a[m, 3] = 255
    return a


def leg(a, joints, lit, dark, paw=None, toe=0, w=2, thigh=0):
    """A leg as row spans through its joints (x, y), top to bottom: crisp, never a jaggy line.
    The left column takes the lit tone, the rest the shadow tone; the last row is the paw, with `toe`
    extra pixels reaching forward (+) or back (-); `thigh` widens the top rows (hind legs)."""
    pts = [(float(x), float(y)) for x, y in joints]
    y0, y1 = int(round(pts[0][1])), int(round(pts[-1][1]))
    ys = [p[1] for p in pts]
    xs = [p[0] for p in pts]
    for y in range(y0, y1 + 1):
        x = int(round(float(np.interp(y, ys, xs))))
        ww = w + (1 if y - y0 < thigh else 0)
        for i in range(ww):
            c = lit if i == 0 else dark
            if y == y1 and paw:
                c = paw
            px(a, x + i - (1 if (y - y0 < thigh) else 0), y, c)
        if y == y1 and toe:
            for i in range(abs(toe)):
                px(a, x + (ww + i if toe > 0 else -1 - i), y, paw or dark)


# ================================================================ export
def record(group, creature, anim, frames, fps, anchor, facing, path=None, note=None, extra=None, loop=True):
    extra = dict(extra or {})
    extra['loop'] = loop
    RECORDS.append(dict(group=group, creature=creature, anim=anim, frames=[np.asarray(f, np.uint8) for f in frames],
                        fps=fps, anchor=list(anchor), facing=facing, path=path, note=note, extra=extra))


def _sheet(frames):
    h, w = frames[0].shape[:2]
    cols = max(1, min(len(frames), 4096 // w))
    rows = (len(frames) + cols - 1) // cols
    s = np.zeros((rows * h, cols * w, 4), np.uint8)
    for i, f in enumerate(frames):
        r, c = divmod(i, cols)
        s[r * h:(r + 1) * h, c * w:(c + 1) * w] = f
    return s, cols


def _over(a, bg):
    out = np.empty(a.shape[:2] + (3,), np.uint8)
    out[:] = bg
    m = a[..., 3] > 0
    out[m] = a[m, :3]
    return out


def _gif(frames, path, fps, scale=4):
    ims = []
    for f in frames:
        pan = np.concatenate([_over(f, BGS['floor']), _over(f, BGS['mist'])], 1)
        im = Image.fromarray(pan)
        ims.append(im.resize((im.width * scale, im.height * scale), Image.NEAREST))
    allc = np.concatenate([np.asarray(i).reshape(-1, 3) for i in ims], 0)
    uniq = np.unique(allc, axis=0)
    pal_im = Image.new('P', (1, 1))
    flat = [int(v) for c in uniq[:256] for v in c] + [0] * (768 - 3 * min(256, len(uniq)))
    pal_im.putpalette(flat)
    q = [i.quantize(palette=pal_im, dither=Image.NONE) for i in ims]
    q[0].save(path, save_all=True, append_images=q[1:], duration=int(round(1000 / fps)), loop=0, disposal=1)


def export(gifs=True):
    by_creature = {}
    for r in RECORDS:
        d = os.path.join(OUT, r['creature'])
        os.makedirs(d, exist_ok=True)
        frames = r['frames']
        h, w = frames[0].shape[:2]
        for f in frames:
            assert f.shape[:2] == (h, w), (r['creature'], r['anim'])
        sheet, cols = _sheet(frames)
        base = f"{r['creature']}_{r['anim']}"
        Image.fromarray(sheet, 'RGBA').save(os.path.join(d, base + '_sheet.png'), optimize=True)
        Image.fromarray(frames[0], 'RGBA').save(os.path.join(d, base + '.png'), optimize=True)
        meta = dict(name=r['creature'], anim=r['anim'], frames=len(frames), fps=r['fps'], w=w, h=h,
                    sheet_cols=cols, anchor=r['anchor'], facing=r['facing'])
        if r['path'] is not None:
            meta['path'] = [[int(x), int(y)] for x, y in r['path']]
        meta.update(r['extra'])
        if r['note']:
            meta['note'] = r['note']
        meta['sheet'] = base + '_sheet.png'
        with open(os.path.join(d, base + '.json'), 'w') as fh:
            json.dump(meta, fh, indent=1)
        if gifs:
            _gif(frames, os.path.join(d, base + '.gif'), r['fps'])
        by_creature.setdefault(r['creature'], []).append(meta)
    for c, metas in by_creature.items():
        with open(os.path.join(OUT, c, c + '.json'), 'w') as fh:
            json.dump(dict(name=c, animations=metas), fh, indent=1)


def contact(group, scale=4, recs=None, out_dir=None):
    """Every frame of every animation in a group, at 4x, one row per animation, labelled; once per backdrop."""
    recs = recs if recs is not None else [r for r in RECORDS if r['group'] == group]
    if not recs:
        return []
    out_dir = out_dir or os.path.join(OUT, 'contact')
    os.makedirs(out_dir, exist_ok=True)
    gap, lab = 2, 8
    rows, W = [], 0
    for r in recs:
        fr = r['frames']
        h, w = fr[0].shape[:2]
        per = max(1, min(len(fr), 1200 // (w + gap)))
        nrow = (len(fr) + per - 1) // per
        rows.append((r, per, nrow, w, h))
        W = max(W, per * (w + gap) + gap)
    H = sum(lab + nrow * (h + gap) + gap for (_, _, nrow, _, h) in rows)
    paths = []
    for bgname, bg in BGS.items():
        cv = np.zeros((H, W, 4), np.uint8)
        cv[..., :3] = bg
        cv[..., 3] = 255
        y = 0
        for (r, per, nrow, w, h) in rows:
            c = pixel.Canvas(W, lab)
            pixel.text(c, 2, 1, f"{r['creature']} {r['anim']} {len(r['frames'])}F {w}X{h}".replace('_', ' '),
                       'ash7' if bgname == 'floor' else 'ash1', script='latin')
            m = c.a[..., 3] > 0
            cv[y:y + lab][m] = c.a[m]
            y += lab
            for i, f in enumerate(r['frames']):
                rr, cc = divmod(i, per)
                x0, y0 = gap + cc * (w + gap), y + gap + rr * (h + gap)
                sub = cv[y0:y0 + h, x0:x0 + w]
                mm = f[..., 3] > 0
                sub[mm] = f[mm]
            y += nrow * (h + gap) + gap
        p = os.path.join(out_dir, f'{group}_{bgname}.png')
        Image.fromarray(cv, 'RGBA').resize((W * scale, H * scale), Image.NEAREST).save(p, optimize=True)
        paths.append(p)
    return paths


# ================================================================ THE SALAMANDER
# A fire-salamander-like newt, glossy black with pale-gold and violet spots, climbing the wall seen from
# above (head up). The body is drawn row by row along its spine: each row a span with a lit left edge, a
# wet highlight down the left of the back, and spots pinned to the skin, so they ride the S-curve.
SAL = dict(k='char0', K='char1', b='char2', B='ash1', h='ash3', H='ash5', g='gold3', G='gold4', v='spirit3',
           V='spirit4', t='ash2', T='ash3', e='ink0', E='ash4', p='spirit2')
SAL_W = [2, 4, 4, 5, 5, 4, 4, 5, 5, 5, 5, 5, 5, 5, 4, 3, 3, 3, 2, 2, 2, 2, 2, 1, 1, 1]
# spots on the skin: (row along the body, position across: 0 = left edge .. 1 = right edge, colour)
SAL_SPOTS = [(3, 0.0, 'g'), (3, 1.0, 'g'), (4, 0.0, 'G'), (4, 1.0, 'g'),           # parotoid glands
             (7, 0.2, 'G'), (8, 0.2, 'g'), (8, 0.8, 'v'), (9, 0.8, 'V'),
             (10, 0.25, 'V'), (11, 0.25, 'v'), (11, 0.8, 'G'), (12, 0.8, 'g'),
             (14, 0.3, 'g'), (16, 0.5, 'V'), (19, 1.0, 'g'), (21, 0.0, 'v')]
# the leg seen from above, left side: five reaches from forward (up the wall) to back; 'A' is the body
# edge it hangs from (not drawn). Planted toes splay; lifted toes close up.
SAL_LEG = dict(
    fwd=G("""
t.t..
.tL..
..LgA
"""), fmid=G("""
t....
tLL..
...gA
"""), mid=G("""
t....
tLLgA
t....
"""), bmid=G("""
...gA
tLL..
t....
"""), back=G("""
..LgA
.tL..
t.t..
"""))
SAL_LEG_LIFT = dict(
    fwd=G("""
.t...
.L...
..LgA
"""), fmid=G("""
.....
.tL..
..LgA
"""), mid=G("""
.....
.tLgA
.....
"""), bmid=G("""
..LgA
.tL..
.....
"""), back=G("""
..LgA
.L...
.t...
"""))
SAL_STEP = ['fwd', 'fwd', 'fmid', 'mid', 'bmid', 'back', 'back', 'bmid', 'mid', 'fmid', 'fwd', 'fwd']
SAL_LIFT = [False, False, False, False, False, False, False, True, True, True, True, False]


def _sal_leg(a, ax, ay, pose, lifted, side):
    rows = (SAL_LEG_LIFT if lifted else SAL_LEG)[pose]
    ar = [i for i, r in enumerate(rows) if 'A' in r][0]
    acol = rows[ar].index('A')
    pal = dict(t='ash3', L='char2', g='gold3')
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch in '.A':
                continue
            dx = c - acol
            px(a, ax + (dx if side < 0 else -dx), ay + r - ar, pal[ch])


def _sal_body(a, ox, oy, off, throat=0, head_dx=0):
    """Rows along the spine from the snout (row 0) down to the tail tip; off[s] = lateral offset."""
    edges = []
    for s, w in enumerate(SAL_W):
        ww = w + (1 if throat and s in (5, 6) else 0)
        cx = ox + off[s] + (head_dx if s < 5 else 0)
        x0 = int(math.floor(cx - ww / 2 + 0.5))
        edges.append((x0, x0 + ww - 1))
        for i in range(ww):
            u = i / max(1, ww - 1)
            c = 'K'
            if i == 0 and ww > 1:
                c = 'b'                                   # the lit left flank
            elif i == ww - 1 and ww > 2:
                c = 'k'
            px(a, x0 + i, oy + s, SAL[c])
        # the wet shine: a broken line down the left of the back, brightest on the head
        if s in (7, 8, 12, 15) and ww >= 3:
            px(a, x0 + 1, oy + s, SAL['h'])
        if s == 1:
            px(a, x0 + 1, oy + s, SAL['h'])
    for s, u, c in SAL_SPOTS:
        x0, x1 = edges[s]
        px(a, x0 + int(round(u * (x1 - x0))), oy + s, SAL[c])
    # eyes bulging at the sides of the head
    x0, x1 = edges[2]
    px(a, x0 - 1, oy + 2, SAL['e'])
    px(a, x1 + 1, oy + 2, SAL['e'])
    px(a, x0 - 1, oy + 1, 'ash5')                        # glints on the bulging eyes
    px(a, x1 + 1, oy + 1, 'ash3')
    return edges


def _sal_offsets(theta, amp=1.2, tail_amp=2.2):
    off = []
    for s in range(len(SAL_W)):
        o = amp * math.cos(theta) * math.cos(math.pi * (s - 9.5) / 9.0)
        if s > 13:
            k = (s - 13) / 12.0
            o += tail_amp * k * math.sin(theta - (s - 13) * 0.45)
        off.append(o)
    return off


def salamander():
    # climb: 12 frames. Diagonal pairs: left fore with right hind, right fore with left hind; the trunk
    # bends into a standing S (head away from the reaching forefoot), the tail swings a travelling wave.
    N = 12
    frames = []
    for f in range(N):
        a = new(18, 30)
        ox, oy = 9, 2
        th = 2 * math.pi * f / N
        off = _sal_offsets(th)
        edges = _sal_body(a, ox, oy, off)
        for (s, side, ph) in ((6, -1, 0), (6, 1, N // 2), (13, -1, N // 2), (13, 1, 0)):
            k = (f + ph) % N
            x0, x1 = edges[s]
            ax = x0 - 1 if side < 0 else x1 + 1
            _sal_leg(a, ax, oy + s, SAL_STEP[k], SAL_LIFT[k], side)
        frames.append(outline(a))
    record('salamander', 'salamander', 'climb', frames, 10, (9, 14), 'up',
           note='seen from above on a vertical wall, head up; move it up the wall about 6 px per loop')
    # pause: holds on to the wall; the head turns to one side and back, the throat pumps
    N = 16
    frames = []
    head = [0, 0, 0, -1, -1, -1, -1, -1, 0, 0, 0, 1, 1, 1, 0, 0]
    throat = [0, 1, 0, 1, 0, 0, 1, 0, 1, 0, 0, 1, 0, 1, 0, 0]
    for f in range(N):
        a = new(18, 30)
        ox, oy = 9, 2
        off = _sal_offsets(0.9, tail_amp=1.4 + 0.3 * math.sin(2 * math.pi * f / N))
        edges = _sal_body(a, ox, oy, off, throat=throat[f], head_dx=head[f])
        for (s, side, pose) in ((6, -1, 'fmid'), (6, 1, 'bmid'), (13, -1, 'bmid'), (13, 1, 'fmid')):
            x0, x1 = edges[s]
            _sal_leg(a, x0 - 1 if side < 0 else x1 + 1, oy + s, pose, False, side)
        frames.append(outline(a))
    record('salamander', 'salamander', 'pause', frames, 8, (9, 14), 'up')

    _salamander_crawl()


# side on, crawling on the ground, facing right: the body as columns from the tail tip to the snout
SAL_H = [2, 3, 3, 3, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 3, 3, 3, 3, 2, 2, 2, 2, 1, 1, 1]       # by s from the snout
SAL_SIDE_SPOTS = [(4, 1, 'G'), (5, 1, 'g'), (9, 1, 'g'), (10, 1, 'G'), (12, 2, 'v'), (13, 1, 'V'), (16, 1, 'g'),
                  (17, 1, 'g'), (20, 0, 'v')]


def _salamander_crawl():
    N = 12
    frames = []
    for f in range(N):
        a = new(31, 11)
        ox, gy = 2, 9                                # x of the tail tip, ground row
        th = 2 * math.pi * f / N
        far, near = new(31, 11), new(31, 11)
        # legs: diagonal pairs; near fore with far hind. (paw dx, lift) per step of the cycle
        reach = [(2, 0), (1, 0), (1, 0), (0, 0), (-1, 0), (-1, 0), (-2, 0), (-1, 1), (0, 1), (1, 1), (2, 1), (2, 0)]
        for s, layer, ph, col in ((6, far, N // 2, ('char1', 'ash2')), (13, far, 0, ('char1', 'ash2')),
                                  (6, near, 0, ('ash1', 'ash4')), (13, near, N // 2, ('ash1', 'ash4'))):
            x = ox + 25 - s
            dx, lift = reach[(f + ph) % N]
            top = gy - 2
            px(layer, x, top, 'gold3' if layer is near else 'gold1')
            px(layer, x + (1 if dx > 0 else (-1 if dx < 0 else 0)), top + 1 - lift, col[0])
            px(layer, x + dx, gy - lift, col[0])
            px(layer, x + dx + 1, gy - lift, col[1])            # toes forward
            if not lift:
                px(layer, x + dx - 1, gy, col[1])
        m = far[..., 3] > 0
        a[m] = far[m]
        for s, h in enumerate(SAL_H):
            x = ox + 25 - s
            wave = 0.7 * math.sin(th - s * 0.4) * max(0, s - 14) / 11.0           # the tail lifts and swings
            bot = gy - 2 + int(round(wave))
            for i in range(h):
                y = bot - i
                c = 'char1'
                if i == h - 1:
                    c = 'char2'                                 # the lit back
                if i == 0 and h > 2:
                    c = 'char0'                                 # the belly in shadow
                px(a, x, y, c)
            if s in (1, 8, 13) and h >= 3:
                px(a, x, bot - h + 1, 'ash4' if s == 1 else 'ash3')        # wet shine along the back
        for s, i, c in SAL_SIDE_SPOTS:
            x = ox + 25 - s
            top = int(np.argmax(a[:, x, 3] > 0))
            px(a, x, top + i, SAL[c])
        ex = ox + 25 - 2
        top = int(np.argmax(a[:, ex, 3] > 0))
        px(a, ex, top - 1, 'char1')                             # the eye bulging on top of the head
        px(a, ex - 1, top - 1, 'char1')
        px(a, ex, top, 'ink0')
        px(a, ex, top - 1, 'ash5')                              # its glint
        for x in (ox + 24, ox + 25):
            px(a, x, gy - 2, 'char0')                           # the mouth line
        m = near[..., 3] > 0
        a[m] = near[m]
        frames.append(outline(a))
    record('salamander', 'salamander', 'crawl', frames, 10, (15, 9), 'right',
           note='side on, on the ground; move it right about 4 px per loop')


# ================================================================ painting helpers for the big creatures
LIGHT3 = np.array([-0.55, -0.68, 0.48])
LIGHT3 = LIGHT3 / np.linalg.norm(LIGHT3)


def _ell(W, H, cx, cy, rx, ry, ang=0.0, tuft=0.0, k=11, ph=0.0):
    """Mask, sphere shade and angle of a (rotated) ellipse; `tuft` scallops its rim into fluffy tips."""
    yy, xx = np.mgrid[0:H, 0:W]
    dx, dy = xx + 0.5 - cx, yy + 0.5 - cy
    ca, sa = math.cos(ang), math.sin(ang)
    u = (dx * ca + dy * sa) / rx
    v = (-dx * sa + dy * ca) / ry
    th = np.arctan2(v, u)
    d2 = u * u + v * v
    rim = 1.0 + tuft * (np.abs(np.sin(k * (th + ph) / 2.0)) - 0.6) / max(rx, ry) * 2.0
    m = d2 <= rim * rim
    nz = np.sqrt(np.clip(1 - d2, 0, 1))
    nx, ny = u * ca - v * sa, u * sa + v * ca                      # back to screen axes
    sh = nx * LIGHT3[0] + ny * LIGHT3[1] + nz * LIGHT3[2]
    return m, sh, th


def _bands(sh, th, cuts, idx, scallop=0.0, k=14, ph=0.0):
    """Quantise a shade into ramp indices; the band edges wave in scallops like layered feathers."""
    s = sh + scallop * (np.abs(np.sin(k * (th + ph) / 2.0)) - 0.5)
    out = np.full(sh.shape, idx[0])
    for c, i in zip(cuts, idx[1:]):
        out = np.where(s > c, i, out)
    return out


def _paint(a, mask, ramp, index):
    cols = np.array(pixel.RAMPS[ramp], np.uint8)
    a[mask, :3] = cols[index[mask]]
    a[mask, 3] = 255


def _poly_mask(W, H, pts):
    from PIL import ImageDraw
    im = Image.new('L', (W, H), 0)
    ImageDraw.Draw(im).polygon([(round(x), round(y)) for x, y in pts], fill=255, outline=255)
    return np.asarray(im) > 0


def _line_mask(W, H, p0, p1):
    from PIL import ImageDraw
    im = Image.new('L', (W, H), 0)
    ImageDraw.Draw(im).line([(round(p0[0]), round(p0[1])), (round(p1[0]), round(p1[1]))], fill=255, width=1)
    return np.asarray(im) > 0


def _tufts(W, H, cx, cy, rx, ry, tufts):
    """Hand-placed feather tufts on an ellipse's rim: (angle in degrees, 0 = right, 90 = down; length; half
    width) - each a little pointed feather tip leaning with the flow."""
    m = np.zeros((H, W), bool)
    for ang, ln, hw in tufts:
        t = math.radians(ang)
        x0, y0 = cx + rx * 0.97 * math.cos(t), cy + ry * 0.97 * math.sin(t)
        nx, ny = math.cos(t), math.sin(t)
        tx, ty = -ny, nx
        tip = (x0 + nx * ln + tx * ln * 0.35, y0 + ny * ln + ty * ln * 0.35)
        m |= _poly_mask(W, H, [(x0 - tx * hw, y0 - ty * hw), tip, (x0 + tx * hw, y0 + ty * hw)])
    return m


def _hash(*v):
    """A fixed per-stroke variation (deterministic): the same stroke always gets the same length and tone."""
    h = 2166136261
    for x in v:
        h = ((h ^ (int(x) & 0xffffffff)) * 16777619) & 0xffffffff
    return (h % 10007) / 10007.0


def _strokes(a, mask, flow, tone, spacing=3.0, length=(3, 6), order='top', lattice_ofs=(0, 0)):
    """Paint directional feather/hair strokes: on a staggered lattice inside `mask`, each stroke follows
    flow(x, y) -> (dx, dy) for a few pixels, coloured tone(x, y, t, seed) -> rgb (t = 0 at the root, 1 at
    the tip). Strokes are drawn top to bottom, so lower feathers lie over the ones above."""
    H, W = mask.shape
    pts = []
    j = 0
    y = lattice_ofs[1]
    while y < H:
        x = lattice_ofs[0] + (spacing / 2 if j % 2 else 0)
        while x < W:
            xi, yi = int(x), int(y)
            if 0 <= xi < W and 0 <= yi < H and mask[yi, xi]:
                pts.append((x, y, j))
            x += spacing
        y += spacing * 0.75
        j += 1
    if order == 'top':
        pts.sort(key=lambda p: p[1])
    for (x, y, j) in pts:
        seed = _hash(int(x * 7), int(y * 13), j)
        n = int(round(length[0] + (length[1] - length[0]) * seed))
        cx, cy = x, y
        for k in range(n):
            xi, yi = int(round(cx)), int(round(cy))
            if not (0 <= xi < W and 0 <= yi < H) or not mask[yi, xi]:
                break
            c = tone(xi, yi, k / max(1, n - 1), seed)
            if c is not None:
                a[yi, xi, :3] = c
                a[yi, xi, 3] = 255
            dx, dy = flow(cx, cy)
            cx += dx
            cy += dy


def _ramp_idx(ramp, i):
    r = pixel.RAMPS[ramp]
    return r[max(0, min(len(r) - 1, int(i)))]


# ================================================================ THE CROW
# The tribe's talking crow: a fantasy crow with the shape of a puffed-up pigeon - a fat round ball of a body,
# a tiny head, a hugely puffed collar of fine hair-feathers, short legs, the tail sticking out behind. Crow
# plumage: charcoal-black, with a violet-blue sheen on the collar and wings, a few ash-grey feathers mixed in
# and violet glints; a tiny crest; a thick black crow beak with bristles over the nostrils; dark scaly feet;
# eyes like solid black beads. He smokes a little carved ashwood pipe with a violet ember, and blows smoke rings.
# Far view: side on, facing right, built from hand-drawn grids (head, beak, collar, wing, tail, feet) over a
# body drawn in three clean bands; the close-up faces you.
CROW_PAL = dict(k='char0', c='char1', C='ash1', a='ash2', A='ash3', B='ash4', g='gloss1', v='gloss2', V='gloss3',
                p='spirit2', P='spirit3', o='ink0', n='char2', b='char1', r='ash3', m='bark0', t='bark2')
# the small round head: lit crown, a heavy brow line resting on the bead eye (calm, a bit grumpy)
CROW_HEAD = G("""
...BAA...
..ABBAa..
.ABAAaaC.
.AAakkaC.
.aaaooaC.
.Caaooac.
..CaaaC..
...CCC...
""")
# eye cells (rows 3-5, columns 4-5) per state: brow row, bead top, bead bottom
CROW_EYES = dict(open=('kk', 'oo', 'oo'), closed=('aa', 'aa', 'kk'), half=('kk', 'kk', 'oo'),
                 wide=('AA', 'oo', 'oo'), happy=('aa', 'ka', 'ak'), smug=('kk', 'kk', 'oo'),
                 annoyed=('ak', 'ko', 'oo'), sleepy=('kk', 'kk', 'ko'))
# the beak: short, crow-thick, black, a worn pale tip; bristles over the nostril. closed, open, wide, caw
CROW_BEAK = [G("""
nBBr.
nbbbB
.kkkb
"""), G("""
nBBr.
nbbbB
.mmm.
.kkkb
"""), G("""
nBBr.
nbbbB
.mmt.
.mmm.
.kkkb
"""), G("""
.BBr..
nbbbBr
.mmmm.
.mttm.
.mmm..
..kkkb
""")]
CROW_BEAK_DY = [0, 0, 0, -1]
CROW_BEAK_DOWN = G("""
nBB.
nbbB
.bbB
.kbr
..kb
""")
# collar hair-tufts: lit (sheen on top), sheened with a violet glint, and dark; each a little lock of
# hair-feathers hanging out and down
TUFTS = dict(L=G("""
.v.
vVv
vav
.V.
"""), M=G("""
.a.
ava
aCv
.p.
"""), D=G("""
.c.
cCc
ckc
.C.
"""))
# hand-placed in three tiers round the neck (x, y relative to the collar's top-left), outer tier first
CROW_TUFTS = [(0, 6, 'L'), (-1, 9, 'L'), (1, 12, 'M'), (4, 14, 'M'), (7, 15, 'M'), (10, 15, 'D'), (13, 14, 'D'),
              (16, 12, 'D'), (17, 9, 'D'), (17, 6, 'M'),
              (3, 4, 'L'), (2, 8, 'L'), (5, 11, 'M'), (8, 12, 'M'), (11, 12, 'D'), (14, 10, 'D'), (15, 7, 'D'),
              (6, 2, 'L'), (5, 6, 'L'), (8, 8, 'M'), (11, 8, 'M'), (13, 5, 'D'), (9, 4, 'L')]
CROW_WING = G("""
..........aBBa...
.......aBBaCABa..
.....aBCaACaACaa.
...aACaACaACaACa.
..akkkakkkakkka..
.aACaACaACaACaa..
vakkkakkkakkkC...
vCCCCCCCCCCCC....
kvCvCvCvCC.......
.kCvCkCv.........
..k..k...........
""")
CROW_TAIL = G("""
.......vcc.
......vccck
.....vcckk.
....vcckk..
...vcckk...
..vcckk....
.vckkk.....
vkkk.......
kk.........
""")
PIPE_PAL = dict(s='ash6', S='ash5', w='ash6', W='ash7', r='ash4', d='ash3', e='spirit4', E='spirit5')
PIPE = G("""
ss.eE
.SWwr
..wrd
..dd.
""")
PIPE_HOT = G("""
ss.EE
.SWwr
..wrd
..dd.
""")
# the near wing lifted like a hand, the pipe held in its fingers in front of the breast
CROW_WING_HAND = G("""
......aA
...aAacc
.aAcakcc
AcakcAck
vcakckc.
.kvkck..
..k.k...
""")


# open wings: arm angle (0 = forward, pi/2 = up), turn of the fan toward the trailing edge (+ for a raised
# wing, - for a lowered one), length scale, and whether we see the paler underside
CROW_FAN = dict(up=(1.72, 1, 1.0, 1), upmid=(2.2, 1, 0.95, 1), mid=(3.3, -1, 0.55, 0), downmid=(3.9, -1, 0.85, 0),
                down=(4.45, -1, 1.0, 0), lift=(1.5, 1, 0.95, 1), brake=(1.2, 1, 0.95, 1), half=(2.3, 1, 0.65, 0))


def _crow_fan(a, sx, sy, pose, near=True, size=1.0):
    """A spread wing as one clean shape: leading edge from shoulder to wrist, five primaries splayed into
    fingers (notched between), the secondaries' tips along the trailing edge. Feather lines run from the wrist
    to each notch; coverts and a band of violet-blue sheen lie along the leading edge. Raised, it shows the
    paler grey underside of the flight feathers."""
    arm, sgn, sc, under = CROW_FAN[pose]
    sc *= size
    H, W = a.shape[:2]

    def at(x, y, ang, ln):
        return x + math.cos(ang) * ln, y - math.sin(ang) * ln
    S = (sx, sy)
    P = at(sx, sy, arm, 7 * sc)
    tips, notches = [], []
    for i in range(5):
        ang = arm + sgn * (0.1 + 0.2 * i)
        tips.append(at(*P, ang, (14.5 - abs(i - 1) * 1.1) * sc))
        if i < 4:
            notches.append(at(*P, ang + sgn * 0.1, (10.5 - abs(i - 1) * 0.9) * sc))
    trail = arm + sgn * 1.45
    secs, snotch = [], []
    for i in range(4):
        t = 0.95 - 0.27 * i
        base = (sx + (P[0] - sx) * t, sy + (P[1] - sy) * t)
        secs.append(at(*base, trail - sgn * 0.05 * i, 8 * sc))
        snotch.append(at(*base, trail - sgn * 0.05 * i - sgn * 0.12, 5.5 * sc))
    back = at(sx, sy, trail, 3)
    poly = [S, P]
    for i in range(5):
        poly.append(tips[i])
        if i < 4:
            poly.append(notches[i])
    poly.append(at(*P, arm + sgn * 1.2, 9 * sc))
    for i in range(4):
        poly.append(secs[i])
        if i < 3:
            poly.append(snotch[i + 1])
    poly.append(back)
    m = _poly_mask(W, H, poly)
    if near:
        vane, line, cov, lead, tipc = (('ash2', 'char1', 'ash1', 'ash3', 'char1') if under else
                                       ('char1', 'char0', 'ash1', 'gloss3', 'char0'))
    else:
        vane, line, cov, lead, tipc = 'char0', 'char0', 'char1', 'char2', 'char0'
    a[m, :3] = rgb(vane)
    a[m, 3] = 255
    tipm = m & ~_poly_mask(W, H, [S, P] + [at(*P, arm + sgn * (0.1 + 0.2 * i), 9.5 * sc) for i in range(5)] + secs[::-1])
    a[tipm, :3] = rgb(tipc)
    for nt in notches:
        l = _line_mask(W, H, P, nt) & m
        a[l, :3] = rgb(line)
    for i, sn in enumerate(snotch[1:]):
        t = 0.95 - 0.27 * (i + 1)
        base = (sx + (P[0] - sx) * t, sy + (P[1] - sy) * t)
        l = _line_mask(W, H, base, sn) & m
        a[l, :3] = rgb(line)
    cm = _poly_mask(W, H, [S, P, at(*P, arm + sgn * 1.0, 3.2), at(sx, sy, trail, 3.5)]) & m
    a[cm, :3] = rgb(cov)
    bar = _line_mask(W, H, at(sx, sy, trail, 2.5), at(*P, arm + sgn * 1.0, 2.5)) & m
    a[bar, :3] = rgb('gloss2' if near else 'char1')
    l = _line_mask(W, H, S, P) & m
    a[l, :3] = rgb(lead)
    return m


def _crow_leg(a, x, top, gy, near=True, step=0, lift=0):
    """A short dark scaly leg: lit scales down the front, three toes forward with pale claws, one back."""
    lit, dk, claw = ('ash2', 'char1', 'ash3') if near else ('char2', 'char0', 'ash2')
    fy = gy - lift
    for y in range(int(top), fy):
        sx = x + (step if y > (top + fy) / 2 else 0)
        px(a, sx, y, lit if y % 2 == 0 else dk)
        px(a, sx + 1, y, dk)
    sx = x + step
    if lift:
        px(a, sx, fy, dk)
        px(a, sx + 1, fy, dk)
        px(a, sx + 2, fy, claw)
        return
    px(a, sx - 1, fy, dk)
    px(a, sx, fy, dk)
    px(a, sx + 1, fy, dk)
    px(a, sx + 2, fy, dk)
    px(a, sx + 3, fy, claw)


def _smoke(a, x, y, t, n=5, rise=1.0):
    """A curl of smoke from (x, y): a few pixels winding upward, thinning as they rise. t = phase 0..1."""
    H, W = a.shape[:2]
    for k in range(n):
        u = (k + (t * 3) % 1.0) / n
        sx = x + 1.6 * math.sin(2 * math.pi * (u * 1.3 - t)) * u * 2
        sy = y - 1 - u * 9 * rise
        c = 'mist6' if u < 0.35 else ('mist5' if u < 0.7 else 'mist4')
        xi, yi = int(round(sx)), int(round(sy))
        if 0 <= xi < W and 0 <= yi < H and a[yi, xi, 3] == 0:
            px(a, xi, yi, c)


def _smoke_ring(a, x, y, r):
    """A smoke ring: a small hollow loop, lighter on top."""
    H, W = a.shape[:2]
    for k in range(16):
        t = 2 * math.pi * k / 16
        xi, yi = int(round(x + r * math.cos(t))), int(round(y + r * 0.6 * math.sin(t)))
        if 0 <= xi < W and 0 <= yi < H and a[yi, xi, 3] == 0:
            px(a, xi, yi, 'mist6' if math.sin(t) < 0.2 else 'mist4')


def _collar_strokes(a, m, ox, oy, puff=1.0):
    """The far collar's hair: tiers of short strokes radiating from the base of the head, each 3 px from a
    darker root to a lit tip; lit grey at the upper left, violet-blue sheen over the front with a few violet
    glints, near-black at the lower right. Outer tier first, so the inner tiers lie over its roots."""
    H, W = m.shape
    for tier, r0 in enumerate((8.0, 5.5, 3.0)):
        r0 *= puff
        n = int(2 * math.pi * r0 / 1.9)
        for j in range(n):
            t = 2 * math.pi * (j + 0.5 * (tier % 2)) / n
            dx, dy = math.cos(t), math.sin(t)
            if dy < -0.75:
                continue
            lit = -dx * 0.55 - dy * 0.7
            if lit > 0.3:
                tones = ('ash2', 'ash3', 'ash4')
            elif dx > 0.15 and dy < 0.8:
                tones = ('gloss2', 'gloss3', 'spirit3' if (j + tier) % 4 == 0 else 'gloss4')
            elif lit > -0.35:
                tones = ('ash1', 'ash2', 'gloss3')
            else:
                tones = ('char1', 'char2', 'ash1')
            for k_ in range(3):
                x_ = int(round(ox + dx * (r0 + k_ * 1.1)))
                y_ = int(round(oy + 1 + dy * (r0 * 0.9 + k_ * 1.1)))
                if 0 <= x_ < W and 0 <= y_ < H and m[y_, x_]:
                    a[y_, x_, :3] = PAL[tones[k_]]


def _head_grid(eye):
    brow, top, bot = CROW_EYES[eye]
    rows = list(CROW_HEAD)
    rows[3] = rows[3][:4] + brow + rows[3][6:]
    rows[4] = rows[4][:4] + top + rows[4][6:]
    rows[5] = rows[5][:4] + bot + rows[5][6:]
    return rows


def crow(p):
    """One far-view pose (side on, facing right). See CROW_POSE for the keys."""
    q = dict(CROW_POSE)
    q.update(p)
    W, H = q['W'], q['H']
    a = new(W, H)
    fx, gy = q['fx'], q['gy']
    sq, fl = q['squash'], q['fluff']
    rx = 11.5 + 1.4 * sq + 0.4 * q['breath'] + 0.3 * fl
    ry = 11.0 - 1.4 * sq + 0.4 * q['breath'] + 0.3 * fl
    bx = fx + q['dx']
    by = gy - 2.5 - ry + q['dy'] - q['lift']
    wing, face = q['wing'], q['face']
    fan = wing in CROW_FAN
    sxw, syw = bx + 0.5, by - 4.0 + q['wing_dy']
    if fan:
        _crow_fan(a, sxw - 2, syw - 1, q['far_wing'] or wing, near=False)
    foot = gy
    if q['legs'] == 'stand':
        top = int(by + ry - 3)
        st = q['step']
        foot = min(gy, top + 7)
        _crow_leg(a, int(fx - 3), top, foot, near=False, step=-st, lift=q['leg_lift'])
    stamp(a, CROW_TAIL, CROW_PAL, int(round(bx - rx - 3)), int(round(by + 5 + q['tail'])))
    # the body: three clean bands - a lit rim (upper left), the black mid, a dark core - and a cool reflected
    # rim along the belly
    m, sh, th = _ell(W, H, bx, by, rx, ry, tuft=0.2 + 0.6 * fl, k=13, ph=q['ruffle'])
    cols = np.array([PAL['char1'], PAL['ash1'], PAL['ash2'], PAL['ash3'], PAL['gloss2']], np.uint8)
    idx = _bands(sh, th, [-0.35, 0.1, 0.6], [0, 1, 2, 3], scallop=0.12, k=14, ph=q['ruffle'])
    yy, xx = np.mgrid[0:H, 0:W]
    rim = m & ~_ell(W, H, bx - 0.6, by - 1.0, rx, ry)[0] & (yy + 0.5 > by + ry * 0.35)
    idx = np.where(rim, 4, idx)
    a[m, :3] = cols[idx[m]]
    a[m, 3] = 255
    if q['legs'] == 'stand':
        _crow_leg(a, int(fx + 1), int(by + ry - 2), foot, near=True, step=st, lift=q['leg_lift'])
    elif q['legs'] == 'tuck':
        for k_, c in enumerate(('char2', 'ash2')):
            px(a, int(bx - 1 + k_), int(by + ry), c)
    if fan:
        _crow_fan(a, sxw, syw, wing, near=True)
    # the collar: a dark halo round the neck, then the hair-tufts in tiers; the small head sits on top
    hdx, hdy = q['hdx'], q['hdy']
    cx0 = int(round(bx - 5 + 0.4 * hdx * (face > 0)))
    cy0 = int(round(by - 15 + 0.5 * hdy - 0.6 * fl))
    if q['tuck']:
        cx0, cy0 = int(round(bx - 7)), int(round(by - 12))
    puff = 1.0 + 0.12 * fl
    hcx_, hcy_ = cx0 + 10, cy0 + 9.5
    hm, hs, ht = _ell(W, H, hcx_, hcy_, 10.0 * puff, 9.0 * puff, tuft=0.9 + fl, k=15)
    a[hm, :3] = PAL['ash1']
    a[hm & (hs < -0.05), :3] = PAL['char2']
    a[hm & (hs > 0.45), :3] = PAL['ash2']
    a[hm, 3] = 255
    _collar_strokes(a, hm, cx0 + 11, cy0 + 2, puff)
    if wing == 'fold' and face < 0:
        over(a, CROW_WING, CROW_PAL, int(round(bx - 13)), int(round(by - 1 + q['wing_dy'])), line='char0')
    hx0, hy0 = cx0 + 7 + hdx, cy0 - 5 + hdy
    if q['tuck']:
        hx0, hy0 = cx0 + 4, cy0 - 1
    head = _head_grid('closed' if q['tuck'] else q['eye'])
    if q['tilt'] > 0.15:                                   # a curious tilt: the face rolls down a pixel
        head = [head[0]] + head[:-1]
    elif q['tilt'] < -0.15:
        head = head[1:] + [head[-1]]
    stamp(a, head, CROW_PAL, hx0, hy0, flip=face < 0)
    if wing == 'fold' and face > 0:
        over(a, CROW_WING, CROW_PAL, int(round(bx - 13)), int(round(by - 1 + q['wing_dy'])), line='char0')
    btx = bty = None
    if not q['tuck']:
        if q['beak_down']:
            bt, bdy = CROW_BEAK_DOWN, 1
        else:
            bt, bdy = CROW_BEAK[q['beak']], CROW_BEAK_DY[q['beak']]
        bw = max(len(r) for r in bt)
        x0 = hx0 + 8 if face > 0 else hx0 - bw + 1
        y0 = hy0 + 3 + bdy + (1 if q['tilt'] > 0.15 else (-1 if q['tilt'] < -0.15 else 0))
        stamp(a, bt, CROW_PAL, x0, y0, flip=face < 0)
        btx, bty = (x0 + bw - 2 if face > 0 else x0 + 1), y0 + 2
    ember = None
    if q['pipe'] == 'beak' and btx is not None:
        x0, y0 = btx - 1 + q['pipe_dx'], bty + q['pipe_dy']
        stamp(a, PIPE_HOT if q['ember'] else PIPE, PIPE_PAL, x0, y0)
        ember = (x0 + 4, y0 - 1)
    if q['pipe'] == 'wing':
        hx1, hy1 = int(round(bx + 2 + q['hand_dx'])), int(round(by - 1 + q['hand_dy']))
        x0, y0 = hx1 + 6, hy1 - 2
        stamp(a, PIPE_HOT if q['ember'] else PIPE, PIPE_PAL, x0, y0)
        over(a, CROW_WING_HAND, CROW_PAL, hx1, hy1, line='char0')
        ember = (x0 + 4, y0 - 1)
    a = outline(a)
    if ember and q['smoke'] is not None:
        _smoke(a, ember[0], ember[1], q['smoke'])
    if q['ring'] is not None and btx is not None:
        k = q['ring']
        _smoke_ring(a, btx + 2 + k * 0.6, bty - 3 - k * 2.2, 1.2 + k * 0.45)
    for (sx_, sy_, c) in q['sparks']:
        px(a, sx_, sy_, c)
    return a


CROW_POSE = dict(W=56, H=52, fx=26, gy=48, squash=0.0, fluff=0.0, breath=0.0, ruffle=0.0, dx=0, dy=0, lift=0,
                 legs='stand', step=0, leg_lift=0, tail=0, hdx=0, hdy=0, tilt=0.0, tuck=False, wing='fold',
                 far_wing=None, wing_dy=0, eye='open', beak=0, beak_down=False, face=1, pipe='beak', pipe_dx=0,
                 pipe_dy=0, ember=False, smoke=0.0, ring=None, hand_dx=0, hand_dy=0, sparks=())
CROW_ANCHOR = (26, 48)
CROW_SP = dict(species='the crow (Ashwood smoking crow; pigeon-shaped, crow plumage)')


def _cseq(name, poses, fps, loop=True, **kw):
    record('crow', 'crow', name, [crow(p) for p in poses], fps, kw.pop('anchor', CROW_ANCHOR),
           kw.pop('facing', 'right'), extra=CROW_SP, loop=loop, **kw)


def crow_all():
    """Every far-view animation of the crow (side on, facing right; hop has both directions)."""
    sin = lambda f, n, k=1: math.sin(2 * math.pi * k * f / n)
    # idle: breathing, a blink, a puff on the pipe (the ember brightens), a fluff-up of the collar
    n = 24
    eyes = {9: 'half', 10: 'closed', 11: 'half'}
    ps = []
    for f in range(n):
        fl = {16: 0.5, 17: 1.0, 18: 0.9, 19: 0.5, 20: 0.2}.get(f, 0.0)
        ps.append(dict(breath=0.5 + 0.5 * sin(f, n, 2), eye=eyes.get(f, 'open'), fluff=fl, smoke=f / n,
                       ruffle=0.35 * (f in (17, 19)), ember=f in (4, 5, 6), hdy=1 if f in (17, 18) else 0))
    _cseq('idle', ps, 8)
    # talk: pipe out of the beak, held in the wing like a hand; the beak opens in uneven syllables
    beak = [0, 1, 2, 1, 0, 2, 3, 2, 1, 0, 1, 2, 2, 1, 0, 0]
    bob = [0, 0, -1, -1, 0, 0, -1, -1, 0, 0, 0, -1, 0, 0, 0, 0]
    gest = [0, 0, -1, -1, -1, 0, -2, -2, -1, 0, 0, -1, -1, 0, 0, 0]
    ps = [dict(beak=beak[f], hdy=bob[f], hdx=1 if beak[f] == 3 else 0, breath=0.5 + 0.5 * sin(f, 16), pipe='wing',
               hand_dy=gest[f], smoke=f / 16, eye='half' if f == 14 else 'open') for f in range(16)]
    _cseq('talk', ps, 12, note='pipe held in the wing while he talks')
    # talk with the pipe clamped in the beak: a mumble out of the side, the pipe bobbing
    ps = [dict(pipe_dy=[0, 1, 0, 1, 1, 0, 0, 1][f % 8], beak=[0, 1, 0, 1, 1, 0, 0, 1][f % 8], hdy=bob[f],
               smoke=f / 16, breath=0.5 + 0.5 * sin(f, 16)) for f in range(16)]
    _cseq('talk_pipe', ps, 12, note='talking round the pipe stem')
    # smoke: a long draw (the ember glows), then a smoke ring blown and drifting up
    ps = [dict(), dict(ember=True, breath=0.6), dict(ember=True, breath=1.0, fluff=0.2), dict(ember=True, breath=1.0, fluff=0.3),
          dict(breath=0.8, beak=1, ring=0), dict(breath=0.4, beak=1, ring=1), dict(breath=0.2, ring=2), dict(ring=3, eye='smug'),
          dict(ring=4, eye='smug'), dict(ring=5, eye='smug'), dict(ring=6), dict()]
    for k_, p_ in enumerate(ps):
        p_['smoke'] = k_ / 12
    _cseq('smoke_ring', ps, 8)
    # tap: knocks the pipe against the ground, ash and a violet spark falling out
    ps = []
    for f, (hy_, sp) in enumerate([(0, ()), (3, ()), (6, ()), (5, ((33, 47, 'ash4'),)), (6, ((34, 47, 'spirit4'),)),
                                   (5, ((33, 47, 'ash5'), (35, 46, 'spirit3'))), (3, ((35, 47, 'ash4'),)), (0, ())]):
        ps.append(dict(pipe='wing', hand_dy=hy_, hand_dx=1 if hy_ > 4 else 0, hdy=1 if hy_ > 4 else 0, sparks=sp,
                       smoke=None, eye='half' if hy_ > 4 else 'open'))
    _cseq('pipe_tap', ps, 10)
    # expressions
    ps = [dict(eye='smug', tilt=-0.12, hdy=-1, breath=1.0, fluff=0.3, ember=f in (2, 3), smoke=f / 8, pipe_dy=-1)
          for f in range(8)]
    _cseq('smug', ps, 8)
    ps = [dict(eye='wide', squash=-0.25, fluff=1.0 + 0.2 * (f % 2), hdy=-1, beak=2 if f < 2 else 1, dy=-1 if f < 2 else 0,
               pipe='none' if f < 1 else 'beak', pipe_dy=1, smoke=f / 8) for f in range(8)]
    _cseq('surprised', ps, 8)
    ps = [dict(eye='happy', beak=[3, 2, 3, 1, 3, 2, 3, 1][f], tilt=-0.15, hdy=-1 + (f % 2), dy=f % 2, pipe='wing',
               hand_dy=f % 2, squash=0.15 * (f % 2), fluff=0.4, smoke=f / 8) for f in range(8)]
    _cseq('laugh', ps, 10)
    ps = [dict(eye='annoyed', hdy=1, squash=0.15, fluff=0.6, ember=f in (3, 4), smoke=f / 8, tail=-1 if f in (5, 6) else 0)
          for f in range(8)]
    _cseq('annoyed', ps, 8)
    ps = [dict(eye=['sleepy', 'sleepy', 'sleepy', 'closed', 'closed', 'closed', 'half', 'sleepy'][f],
               hdy=[1, 1, 1, 2, 2, 2, 1, 1][f], pipe_dy=[0, 0, 1, 1, 2, 2, 1, 0][f], fluff=0.6,
               breath=0.5 + 0.5 * sin(f, 8), smoke=f / 8) for f in range(8)]
    _cseq('sleepy', ps, 6)
    tl = [0, 0.15, 0.28, 0.32, 0.32, 0.32, 0.25, 0.1, 0, 0, 0, 0]
    _cseq('head_tilt', [dict(tilt=t, hdy=-1 if t > 0.2 else 0, smoke=i / 12) for i, t in enumerate(tl)], 8)
    # hop, both ways
    hop = [dict(squash=0.3, dy=1), dict(squash=-0.25, lift=2), dict(lift=5, legs='tuck', wing='half'),
           dict(lift=6, legs='tuck', wing='half'), dict(lift=4, legs='tuck'), dict(lift=1, squash=-0.1),
           dict(squash=0.35, dy=1), dict(squash=0.1)]
    for k_, p_ in enumerate(hop):
        p_['smoke'] = k_ / 8
    _cseq('hop_right', hop, 10, note='move him about 8 px right over the loop')
    rec = RECORDS[-1]
    record('crow', 'crow', 'hop_left', [flip(f) for f in rec['frames']], 10, (CROW_POSE['W'] - 1 - CROW_ANCHOR[0],
           CROW_ANCHOR[1]), 'left', note='move him about 8 px left over the loop', extra=CROW_SP)
    # walk: a waddle, short steps, the head nodding as pigeons do
    st = [1, 1, 0, -1, -1, -1, 0, 1]
    ps = [dict(step=st[f], leg_lift=1 if f in (2, 6) else 0, dy=[0, -1, 0, 0, 0, -1, 0, 0][f],
               hdx=[1, 1, 0, -1, 1, 1, 0, -1][f], tilt=[0.05, 0.06, 0.03, 0, -0.05, -0.06, -0.03, 0][f],
               tail=[0, 0, 1, 1, 0, 0, 1, 1][f], smoke=f / 8) for f in range(8)]
    _cseq('walk', ps, 10, note='move him about 6 px per loop')
    wings = ['fold', 'half', 'lift', 'lift', 'lift', 'up', 'mid', 'downmid', 'up', 'mid', 'downmid', 'half', 'fold', 'fold']
    ps = [dict(wing=w, squash=-0.2 if w in ('lift', 'up') else 0, fluff=0.8 if f in (12, 13) else 0.2, smoke=f / 14,
               hdy=-1 if w == 'lift' else 0, ruffle=0.3 * (f == 13)) for f, w in enumerate(wings)]
    _cseq('stretch', ps, 10)
    keys = [0, 1, 2, 3, 2, 3, 2, 1, 0, 0]
    ps = []
    for f, k_ in enumerate(keys):
        if k_ == 0:
            ps.append(dict(pipe='none'))
        elif k_ == 1:
            ps.append(dict(dx=1, dy=1, hdx=2, hdy=4, tail=-2, pipe='none'))
        else:
            ps.append(dict(dx=2, dy=2, hdx=5, hdy=9 + (k_ == 3), beak_down=True, tail=-3, pipe='none'))
    _cseq('peck', ps, 10, note='pipe left aside (no pipe) while he pecks')
    ps = [dict(pipe='none')] + [dict(face=-1, hdx=-6, hdy=2 + (f % 2), beak_down=True, wing_dy=-1, fluff=0.5, eye='half',
                                     pipe='none') for f in range(8)] + [dict(fluff=1.0, ruffle=0.3, pipe='none'),
                                                                        dict(fluff=0.3, pipe='none')]
    _cseq('preen', ps, 8)
    ps = [dict(pipe='none'), dict(squash=-0.2, hdy=-1, pipe='none'), dict(squash=-0.3, hdy=-2, beak=1, pipe='none'),
          dict(squash=0.4, dy=1, hdx=2, beak=3, eye='wide', fluff=1.0, tail=-2, pipe='none'),
          dict(squash=0.45, dy=1, hdx=2, beak=3, eye='wide', fluff=1.1, tail=-2, pipe='none'),
          dict(squash=0.35, dy=1, hdx=2, beak=3, eye='wide', fluff=0.9, tail=-1, pipe='none'),
          dict(squash=0.1, hdx=1, beak=2, fluff=0.4, pipe='none'), dict(beak=1, fluff=0.2, pipe='none'),
          dict(pipe='none'), dict(pipe='none')]
    _cseq('caw', ps, 10, note='the call - a deep puffed-up coo-caw; pipe aside')
    ps = [dict(tuck=True, fluff=1.2, legs='none', dy=2, breath=0.5 + 0.5 * sin(f, 16), pipe='none') for f in range(16)]
    _cseq('sleep', ps, 6)
    FW, FH, FX, FG = 64, 68, 30, 64
    base = dict(W=FW, H=FH, fx=FX, gy=FG, pipe='beak')
    cyc = ['up', 'upmid', 'mid', 'downmid', 'down', 'downmid', 'mid', 'upmid']
    ps = [dict(base, wing=w, legs='tuck', lift=18 + (1 if w in ('down', 'downmid') else 0), hdx=1, hdy=1, tail=-1, smoke=f / 8)
          for f, w in enumerate(cyc)]
    _cseq('fly', ps, 12, anchor=(FX, FG - 18 - 13), note='flight loop in place; anchor = the body centre')
    take = [dict(squash=0.35, dy=1), dict(squash=-0.3, lift=3, wing='lift'), dict(lift=6, wing='down', legs='tuck'),
            dict(lift=9, wing='up', legs='tuck'), dict(lift=12, wing='mid', legs='tuck'), dict(lift=14, wing='down', legs='tuck'),
            dict(lift=16, wing='up', legs='tuck'), dict(lift=17, wing='mid', legs='tuck'), dict(lift=18, wing='downmid', legs='tuck')]
    _cseq('takeoff', [dict(base, **d) for d in take], 12, loop=False, anchor=(FX, FG),
          note='one-shot: rises 18 px in the frame and ends where the fly loop holds him')
    land = [dict(lift=18, wing='up', legs='tuck'), dict(lift=15, wing='brake', legs='tuck'), dict(lift=11, wing='brake'),
            dict(lift=7, wing='brake'), dict(lift=3, wing='lift'), dict(squash=0.4, dy=1, wing='half'),
            dict(squash=0.2, wing='half', fluff=0.6), dict(fluff=0.3), dict()]
    _cseq('land', [dict(base, **d) for d in land], 12, loop=False, anchor=(FX, FG), note='one-shot: starts at the fly loop height')


# ---------------------------------------------------------------- the close-up, facing the viewer (176 px)
CLOSE_EXPR = dict(
    neutral=dict(lid=0.0, brow=(0, 0), fluff=0.0, pipe=0.0, ring=1.0),
    smug=dict(lid=0.45, brow=(2, -3), fluff=0.3, pipe=-0.35, ring=1.0),
    surprised=dict(lid=0.0, brow=(5, 0), fluff=1.0, pipe=0.5, ring=1.8),
    laugh=dict(lid='happy', brow=(3, 0), fluff=0.5, pipe=-0.15, ring=1.0),
    annoyed=dict(lid=0.35, brow=(-2, 5), fluff=0.6, pipe=0.1, ring=1.0),
    sleepy=dict(lid=0.65, brow=(-2, -2), fluff=0.2, pipe=0.45, ring=1.0),
)
CLOSE_RUFF_TUFTS = [(200, 7, 5), (185, 8, 5), (170, 9, 6), (155, 11, 6), (140, 12, 7), (125, 13, 7), (110, 12, 7),
                    (98, 14, 7), (85, 12, 7), (72, 13, 7), (58, 12, 7), (44, 11, 6), (30, 9, 6), (16, 8, 5),
                    (2, 7, 5), (-12, 6, 5), (192, 6, 4)]


def _sheen(x, y, cx, cy, rx, ry):
    """Which sheen a collar strand carries: green close round the head, violet through the middle, grey at the rim."""
    r = math.hypot((x - cx) / rx, (y - cy) / ry)
    if r < 0.5:
        return ['pong1', 'pong2', 'teal1', 'teal2', 'fgrey4']
    if r < 0.82:
        return ['pong1', 'mistberry1', 'pong3', 'lilac1', 'lilac2']
    return ['fgrey1', 'fgrey2', 'fgrey3', 'fgrey4', 'fgrey5']


def crow_close(expr='neutral', beak=0.0, blink=False, breath=0.0, ember=False, smoke=0.0, ring=None, shake=0,
               fluff=None):
    E = CLOSE_EXPR[expr]
    fl = E['fluff'] if fluff is None else fluff
    W = H = 176
    a = new(W, H)
    yy, xx = np.mgrid[0:H, 0:W]
    sx = shake
    # body and the wings at its sides
    bcx, bcy, brx, bry = 88 + sx, 126 - breath, 74 + 2 * fl, 46 + breath
    mb, sb, tb = _ell(W, H, bcx, bcy, brx, bry)
    bidx = _bands(sb, tb, [-0.45, -0.05, 0.4], [1, 2, 3, 4], scallop=0.05)
    _paint(a, mb, 'ash', bidx)
    for side in (-1, 1):
        mw = mb & _ell(W, H, bcx + side * 62, bcy + 4, 24, 42)[0]
        _paint(a, mw, 'ash', np.clip(bidx - 1, 0, 8))
        # wing coverts: rows of overlapping rounded scale-feathers, pale with dark edges; two rows carry the
        # dark checks that make the wing bars. Upper rows first, so each row lies over the one above.
        for row in range(9):
            for col in range(4):
                fx_ = bcx + side * (46 + col * 7 + (row % 2) * 3.5)
                fy_ = bcy - 26 + row * 6
                sc = np.hypot((xx + 0.5 - fx_) / 3.6, (yy + 0.5 - fy_) / 3.2) <= 1.0
                sc &= mw
                if not sc.any():
                    continue
                bar = row in (4, 6)
                a[sc, :3] = PAL['ash2']
                a[sc & (yy + 0.5 < fy_ - 0.5) & (side * (xx + 0.5 - fx_) < 1), :3] = PAL['ash3']
                edge = sc & ~(np.hypot((xx + 0.5 - fx_) / 2.7, (yy + 0.5 - fy_ + 0.6) / 2.4) <= 1.0) & (yy + 0.5 > fy_)
                a[edge, :3] = PAL['char1']
                if bar:
                    sp = sc & (np.hypot(xx + 0.5 - fx_, yy + 0.5 - fy_ - 0.8) <= 1.7)
                    a[sp, :3] = PAL['char0']
                elif (row + col) % 5 == 2:
                    a[sc & (yy + 0.5 < fy_), :3] = PAL['gloss3']      # violet-blue sheen on a few coverts
    # soft breast feathers flowing down under the collar
    def breast_tone(x, y, t, seed):
        if not (mb[y, x] and abs(x - bcx) < 46):
            return None
        i_ = bidx[y, x] + (1 if t > 0.6 and seed > 0.4 else 0) - (1 if t < 0.2 else 0)
        return _ramp_idx('ash', min(4, i_))
    _strokes(a, mb, lambda x, y: (0.25 * (x - bcx) / brx, 1.0), breast_tone, spacing=4.0, length=(3, 5))
    # feet peeping out under the belly
    for fx_ in (70 + sx, 106 + sx):                         # dark scaly toes peeping out, pale claw tips
        for dx_ in (-4, -2, 0, 2, 4):
            for dy_ in range(3):
                px(a, fx_ + dx_ + (dx_ // 2) * dy_ // 2, 170 + dy_, 'ash2' if dy_ == 0 else 'char1')
            px(a, fx_ + dx_ + dx_ // 2, 173, 'ash4')
    # the collar: a huge puffed ruff of fine hair-feathers in layers round the head. Outer layers first; each
    # inner layer lies over the roots of the one outside it. A strand runs dark at the root to light at the tip;
    # its sheen is chosen per strand - green high round the head, violet over the front, grey at the rim.
    rcx, rcy, rrx, rry = 88 + sx, 92 - 0.6 * breath, 66 + 6 * fl, 46 + 4 * fl
    hcx, hcy = 88 + sx, 54
    mr, sr, tr = _ell(W, H, rcx, rcy, rrx * 0.96, rry * 0.96)
    ridx = _bands(sr, tr, [-0.4, 0.0, 0.4], [0, 1, 2, 3], scallop=0.05)
    for y_, x_ in zip(*np.nonzero(mr)):
        a[y_, x_, :3] = PAL[['char0', 'char1', 'char2', 'ash1'][ridx[y_, x_]]]
        a[y_, x_, 3] = 255
    oc = (rcx, rcy - 16)                                     # strands radiate from about the throat
    layers = [1.0, 0.89, 0.78, 0.67, 0.56, 0.46, 0.37, 0.29, 0.22]
    for k, f_ in enumerate(layers):
        per = 2 * math.pi * f_ * (rrx + rry) / 2
        n = int(per / 2.2)
        for j in range(n):
            th_ = 2 * math.pi * (j + 0.5 * (k % 2)) / n
            if math.sin(th_) < -0.55 and f_ < 0.45:
                continue                                     # hidden behind the head
            seed = _hash(k, j)
            ex_ = math.cos(th_) * rrx
            ey_ = math.sin(th_) * rry
            tip_len = f_ + (0.06 if math.sin(th_) > 0.2 else 0.0) * (1 + fl) + 0.03 * seed
            root = (oc[0] + ex_ * (f_ - 0.17), oc[1] + 16 + ey_ * (f_ - 0.17))
            tip = (oc[0] + ex_ * tip_len, oc[1] + 16 + ey_ * tip_len)
            ln_ = math.hypot(tip[0] - root[0], tip[1] - root[1])
            steps = max(2, int(ln_ * 1.2))
            sxn, syn = (tip[0] - oc[0]), (tip[1] - oc[1])
            nn = math.hypot(sxn, syn) + 1e-6
            lit_ = -(sxn / nn) * 0.6 - (syn / nn) * 0.75     # strands facing up-left catch the light
            base = 1 + (1 if lit_ > -0.1 else 0) + (1 if lit_ > 0.45 else 0)
            up = math.sin(th_) < -0.05
            if f_ >= 0.95 or seed > 0.9:
                ramp = ['char0', 'char2', 'ash2', 'ash3', 'ash4']          # charcoal, a few ash-grey strands
            elif (up and seed < 0.7) or (f_ < 0.5 and seed < 0.45):
                ramp = ['char0', 'gloss1', 'gloss2', 'gloss3', 'gloss4']   # blue sheen high round the head
            elif seed < 0.8:
                ramp = ['char0', 'gloss1', 'mistberry1', 'spirit2', 'spirit3']   # violet over the front
            else:
                ramp = ['char0', 'char1', 'char2', 'ash1', 'ash3']
            for s_ in range(steps + 1):
                t_ = s_ / steps
                x_ = int(round(root[0] + (tip[0] - root[0]) * t_))
                y_ = int(round(root[1] + (tip[1] - root[1]) * t_))
                if not (0 <= x_ < W and 0 <= y_ < H):
                    continue
                i_ = base - 1 if t_ < 0.2 else (base if t_ < 0.7 else base + 1)
                if t_ > 0.92 and seed > 0.45:
                    i_ = base + 2
                a[y_, x_, :3] = PAL[ramp[max(0, min(4, i_))]]
                a[y_, x_, 3] = 255
    # the tiny head
    mh, sh, th = _ell(W, H, hcx, hcy, 26, 23)
    hidx = _bands(sh, th, [-0.4, 0.0, 0.42], [1, 2, 3, 4], scallop=0.05)
    _paint(a, mh, 'ash', hidx)

    def head_tone(x, y, t, seed):
        return _ramp_idx('ash', hidx[y, x] + (1 if t > 0.5 and seed > 0.5 else 0))
    _strokes(a, mh, lambda x, y: ((x - hcx) / 30.0, (y - (hcy + 12)) / 30.0 + 0.1), head_tone, spacing=4, length=(2, 4))
    # bead eyes: black, glossy, a catchlight; brows and lids by expression
    br, bt = E['brow']
    for side in (-1, 1):
        ex, ey = hcx + side * 14, hcy - 3
        d = np.hypot(xx + 0.5 - ex, yy + 0.5 - ey)
        feath = d <= 6.2 + 0.4 * (E['ring'] - 1)
        a[feath & mh, :3] = PAL['char1']                   # dark feathering round the eye
        ringm = d <= 4.9 + 0.4 * (E['ring'] - 1)
        a[ringm, :3] = PAL['gold3']                        # the golden iris
        a[ringm & (yy + 0.5 > ey + 1.2), :3] = PAL['gold2']
        a[ringm & (d > 4.0), :3] = PAL['gold1']
        bead = d <= 2.4 + (0.3 if expr == 'surprised' else 0)
        a[bead, :3] = PAL['ink0']                          # the round black pupil
        cl = np.hypot(xx + 0.5 - (ex - 1.6), yy + 0.5 - (ey - 1.6)) <= 1.0
        a[cl, :3] = PAL['ash8']                            # a small catchlight
        lid = 1.0 if blink else E['lid']
        if lid == 'happy':
            a[ringm, :3] = np.array(pixel.RAMPS['ash'], np.uint8)[hidx[ringm]]
            arc = (np.abs(d - 3.6) < 0.75) & (yy + 0.5 < ey + 0.5)
            a[arc, :3] = PAL['ink0']
        elif lid > 0:
            top = ey - 4.8 + 9.6 * lid
            if expr == 'annoyed':
                top_line = lambda x_: top + side * (x_ - ex) * 0.35
            else:
                top_line = lambda x_: top
            cov = ringm & (yy + 0.5 < top_line(xx + 0.5))
            a[cov, :3] = np.array(pixel.RAMPS['ash'], np.uint8)[np.clip(hidx[cov], 0, 8)]
            edge = ringm & (np.abs(yy + 0.5 - top_line(xx + 0.5)) < 0.8)
            a[edge, :3] = PAL['char0']
        for k in range(9):                                  # the brow: a little tuft of darker feathers
            u = k / 8.0
            x_ = ex - 5 + 10 * u
            y_ = ey - 8 - br - 1.5 * math.sin(math.pi * u) + side * bt * (u - 0.5) * 1.2
            px(a, x_, y_, 'char1')
            px(a, x_, y_ + 1, 'char2')
    # the beak: thick and black, a lit ridge and a worn pale tip, bristles lying over the nostrils;
    # the lower mandible drops to talk
    op = beak * 5
    if op > 0.5:
        mm = _poly_mask(W, H, [(hcx - 5, hcy + 15), (hcx + 5, hcy + 15), (hcx + 2, hcy + 27 + op), (hcx - 2, hcy + 27 + op)])
        a[mm, :3] = PAL['bark0']
        a[mm, 3] = 255
        a[mm & (yy + 0.5 > hcy + 17 + op * 0.6), :3] = PAL['bark2']
    lo = _poly_mask(W, H, [(hcx - 5, hcy + 17 + op * 0.4), (hcx + 5, hcy + 17 + op * 0.4), (hcx + 1, hcy + 29 + op),
                           (hcx - 1, hcy + 29 + op)])
    a[lo, :3] = PAL['char0']
    a[lo, 3] = 255
    up = _poly_mask(W, H, [(hcx - 7, hcy + 6), (hcx + 7, hcy + 6), (hcx + 6, hcy + 14), (hcx + 2, hcy + 29),
                           (hcx, hcy + 31), (hcx - 2, hcy + 29), (hcx - 6, hcy + 14)])
    a[up, :3] = PAL['char1']
    a[up, 3] = 255
    a[up & (xx + 0.5 < hcx - 1.5) & (yy + 0.5 < hcy + 22), :3] = PAL['ash1']             # the lit side
    a[_line_mask(W, H, (hcx - 0.5, hcy + 7), (hcx - 0.5, hcy + 28)) & up, :3] = PAL['ash2']   # the ridge
    a[_line_mask(W, H, (hcx - 1, hcy + 29), (hcx + 1, hcy + 30)) & up, :3] = PAL['ash4']       # worn tip
    for k in range(-5, 6):                                   # nasal bristles combed down over the base
        x0 = hcx + k
        for t in range(5):
            px(a, x0 + (k > 0) * (t // 3) - (k < 0) * (t // 3), hcy + 5 + t, 'char2' if t < 3 else 'ash1')
    # the pipe, from the corner of the beak to a carved bowl, the ember glowing violet
    tilt = E['pipe']
    p0 = (hcx + 5, hcy + 22 + op * 0.3)
    bowl = (hcx + 32, hcy + 36 + 10 * tilt)
    stem = _seg_mask(W, H, p0, bowl, 1.6, 2.0)
    a[stem, :3] = PAL['ash5']
    a[stem, 3] = 255
    a[stem & (yy + 0.5 > (p0[1] + (bowl[1] - p0[1]) * np.clip((xx + 0.5 - p0[0]) / (bowl[0] - p0[0]), 0, 1)) + 0.6), :3] = PAL['ash4']
    bw = _poly_mask(W, H, [(bowl[0] - 6, bowl[1] - 9), (bowl[0] + 6, bowl[1] - 9), (bowl[0] + 5, bowl[1] + 4),
                           (bowl[0] + 2, bowl[1] + 7), (bowl[0] - 2, bowl[1] + 7), (bowl[0] - 5, bowl[1] + 4)])
    a[bw, :3] = PAL['ash5']
    a[bw, 3] = 255
    a[bw & (xx + 0.5 < bowl[0] - 2), :3] = PAL['ash6']
    a[bw & (xx + 0.5 > bowl[0] + 2.5), :3] = PAL['ash3']
    for k in (-3, 0, 3):                                     # carved grooves round the bowl
        g = _line_mask(W, H, (bowl[0] + k, bowl[1] - 7), (bowl[0] + k * 0.7, bowl[1] + 5)) & bw
        a[g, :3] = PAL['ash4'] if k < 0 else PAL['ash3']
    rim = _poly_mask(W, H, [(bowl[0] - 6, bowl[1] - 10), (bowl[0] + 6, bowl[1] - 10), (bowl[0] + 6, bowl[1] - 8),
                            (bowl[0] - 6, bowl[1] - 8)])
    a[rim, :3] = PAL['ash7']
    a[rim, 3] = 255
    emb = _poly_mask(W, H, [(bowl[0] - 4, bowl[1] - 10), (bowl[0] + 4, bowl[1] - 10), (bowl[0] + 3, bowl[1] - 11),
                            (bowl[0] - 3, bowl[1] - 11)])
    a[emb, :3] = PAL['spirit5' if ember else 'spirit3']
    a[emb, 3] = 255
    a = outline(a)
    # after the outline: the ember's glow, smoke curling up from the bowl, and a smoke ring
    gx, gy = int(round(bowl[0])), int(round(bowl[1] - 12))
    for k in range(-4 if ember else -3, 5 if ember else 4):
        px(a, gx + k, gy, 'spirit4' if abs(k) < 2 else 'spirit2')
    if ember:
        px(a, gx, gy - 1, 'spirit5')
        px(a, gx - 1, gy - 1, 'spirit3')
        px(a, gx + 1, gy - 1, 'spirit3')
    for strand in range(2):
        for k in range(34):
            u = k / 34.0
            ph = smoke + strand * 0.5
            x_ = gx + 5 * math.sin(2 * math.pi * (u * 1.4 - ph)) * (0.3 + u) + strand * 2
            y_ = gy - 2 - u * 52
            if (k + int(ph * 34)) % 7 < 5 and u < 0.95:
                c = 'mist6' if u < 0.3 else ('mist5' if u < 0.65 else 'mist4')
                xi, yi = int(round(x_)), int(round(y_))
                if 0 <= yi < H and 0 <= xi < W and a[yi, xi, 3] == 0:
                    px(a, xi, yi, c)
    if ring is not None:
        rx_, ry_ = hcx + 4 + ring * 3, hcy + 10 - ring * 7
        rr = 3 + ring * 1.4
        for k in range(40):
            t = 2 * math.pi * k / 40
            xi, yi = int(round(rx_ + rr * math.cos(t))), int(round(ry_ + rr * 0.55 * math.sin(t)))
            if 0 <= yi < H and 0 <= xi < W:
                px(a, xi, yi, 'mist6' if math.sin(t) < 0 else 'mist5')
                if math.sin(t) < -0.3:
                    px(a, xi, yi - 1, 'mist5')
    return a


# ---------------------------------------------------------------- the close-up, v2: clumps, not lines
CHARC = ['char0', 'char1', 'char2', 'ash1', 'ash2', 'ash3']           # charcoal plumage, dark to lit
BLUE = ['char0', 'char1', 'gloss1', 'gloss2', 'gloss3', 'gloss4']     # where the sheen catches: blue
VIOL = ['char0', 'char1', 'mistberry1', 'spirit1', 'spirit2', 'spirit3']   # and violet


def _clump(a, cx, cy, ang, ln, wd, ramp, base, glob, seed, H, W):
    """One fluffy feather clump: a rounded tuft pointing along `ang` (radians, screen y down), slightly wavy
    at the tip; lit on its upper-left edge, darker underneath, two short curved strokes of hair inside, and a
    soft occlusion shadow cast on whatever lies under its lower edge."""
    ca, sa = math.cos(ang), math.sin(ang)
    x0, x1 = int(cx - ln - 2), int(cx + ln + 3)
    y0, y1 = int(cy - ln - 2), int(cy + ln + 3)
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(W, x1), min(H, y1)
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1]
    dx, dy = xx + 0.5 - cx, yy + 0.5 - cy
    u = (dx * ca + dy * sa) / ln                       # along the clump, -1 root .. +1 tip
    v = (-dx * sa + dy * ca) / wd
    wav = 0.12 * math.sin(seed * 20) * np.clip(u, 0, 1)
    shape = (u * u + (v - wav) ** 2 * (1.0 + 0.6 * np.clip(u, 0, 1))) <= 1.0
    shadow = ((u - 0.18) ** 2 + ((v - wav) * 0.92) ** 2 <= 1.0) & ~shape
    sub = a[y0:y1, x0:x1]
    sh_m = shadow & (sub[..., 3] > 0)
    sub[sh_m, :3] = (sub[sh_m, :3].astype(int) * 0.72).astype(np.uint8)      # occlusion: darker where tiers overlap
    nx = (u * ca - v * sa)
    ny = (u * sa + v * ca)
    lit = -nx * 0.55 - ny * 0.7                        # which edge faces the light
    idx = np.full(u.shape, base)
    idx = np.where(lit > 0.45, base + 1, idx)
    idx = np.where(lit < -0.4, base - 1, idx)
    idx = np.where((u > 0.55) & (lit > 0.0), base + 1, idx)                  # the lit tip of the tuft
    idx = idx + glob
    for k in (-0.35, 0.3):                             # two curved hair strokes inside
        line = np.abs(v - k - 0.25 * u * u * np.sign(k + 0.01)) < 0.11
        idx = np.where(shape & line & (u > -0.5) & (u < 0.8), idx + (1 if k < 0 else -1), idx)
    idx = np.clip(idx, 0, len(ramp) - 1)
    cols = np.array([PAL[c] for c in ramp], np.uint8)
    sub[shape, :3] = cols[idx[shape]]
    sub[shape, 3] = 255


def _scallop_feather(a, cx, cy, rx, ry, ramp, base, H, W, edge_dark=True):
    """One rounded scale-like feather (coverts, belly): lit upper-left edge, a dark gap along its lower rim."""
    x0, x1 = max(0, int(cx - rx - 2)), min(W, int(cx + rx + 3))
    y0, y1 = max(0, int(cy - ry - 2)), min(H, int(cy + ry + 3))
    yy, xx = np.mgrid[y0:y1, x0:x1]
    u, v = (xx + 0.5 - cx) / rx, (yy + 0.5 - cy) / ry
    d = u * u + v * v
    m = d <= 1
    rim = m & (d > 0.55) & (v > 0.1)
    lit = m & (d > 0.45) & (u + v < -0.4)
    sub = a[y0:y1, x0:x1]
    cols = [PAL[c] for c in ramp]
    sub[m, :3] = cols[base]
    sub[lit, :3] = cols[min(len(cols) - 1, base + 1)]
    if edge_dark:
        sub[rim, :3] = cols[max(0, base - 2)]
    sub[m, 3] = 255


def crow_close2(expr='neutral', beak=0.0, blink=False, breath=0.0, ember=False, smoke=0.0, ring=None, shake=0,
                fluff=None):
    E = CLOSE_EXPR[expr]
    fl = E['fluff'] if fluff is None else fluff
    W = H = 160
    a = new(W, H)
    yy, xx = np.mgrid[0:H, 0:W]
    sx = shake
    cxb = 80 + sx
    # the perch at the bottom: a bit of ash branch
    pm = (yy >= 150) & (yy <= 157) & (xx >= 22) & (xx <= 138)
    a[pm, :3] = PAL['ash4']
    a[pm & (yy <= 151), :3] = PAL['ash6']
    a[pm & (yy >= 156), :3] = PAL['ash2']
    for gx in range(26, 136, 9):
        a[(yy == 153 + (gx // 9) % 2) & (xx >= gx) & (xx <= gx + 5), :3] = PAL['ash3']   # bark grain
    a[pm, 3] = 255
    # the body: a sphere, darker lower right, a rim light on the right edge
    bcy = 106 - breath
    mb, sb, tb = _ell(W, H, cxb, bcy, 68 + 2 * fl, 48 + breath)
    bidx = np.digitize(sb, [-0.35, 0.0, 0.3, 0.6])
    a[mb, :3] = np.array([PAL[c] for c in ('char1', 'char2', 'ash1', 'ash2', 'ash3')], np.uint8)[bidx[mb]]
    a[mb, 3] = 255
    rimm = mb & ~_ell(W, H, cxb - 1.5, bcy - 1, 68 + 2 * fl, 48 + breath)[0] & (xx > cxb + 20)
    a[rimm, :3] = PAL['ash3']
    # belly: soft scallops in clustered tones, rows from the top down so each row lies over the one above
    for row in range(6):
        y = bcy + 6 + row * 6.5
        n = 7 - abs(row - 2)
        for j in range(n):
            x = cxb + (j - (n - 1) / 2) * 11 + (row % 2) * 5
            u, v = (x - cxb) / 68.0, (y - bcy) / 48.0
            if u * u + v * v > 0.8:
                continue
            s = -0.55 * u - 0.68 * v + 0.48 * math.sqrt(max(0, 1 - u * u - v * v))
            base = 1 + (s > 0.0) + (s > 0.35)
            _scallop_feather(a, x, y, 6.0, 4.2, ['char0', 'char1', 'char2', 'ash1', 'ash2'], base, H, W)
    # wings at the sides: overlapping covert scallops, two dark bars, primaries layered below
    for side in (-1, 1):
        wx = cxb + side * 56
        for row in range(9, -1, -1):                  # bottom rows first: upper rows lie over them like tiles
            for col in range(3):
                x = wx + side * (col * 7 - 6) + (row % 2) * 3.5 * side
                y = bcy - 30 + row * 6
                if (x - cxb) ** 2 / 70.0 ** 2 + (y - bcy) ** 2 / 50.0 ** 2 > 0.98:
                    continue
                bar = row in (4, 6)
                ramp = ['char0', 'char0', 'char1', 'char2', 'ash1'] if bar else ['char0', 'char1', 'char2', 'ash1', 'ash2', 'ash3']
                base = 2 if bar else (3 if side < 0 else 2)
                if not bar and (row + col) % 4 == 1:
                    ramp = BLUE
                    base = 3
                _scallop_feather(a, x, y, 4.6, 3.6, ramp, base, H, W)
        for k in range(4):                            # primaries: long feathers layered at the lower side
            x = wx + side * (4 + k * 3)
            _clump(a, x, bcy + 24 + k * 3, math.pi / 2 + side * 0.35, 9, 2.6, CHARC, 2, 0, 0.3 * k, H, W)
    # feet gripping the perch: scaled toes curling over, pale claws
    for fx_ in (cxb - 20, cxb + 20):
        for t in (-7, -2, 3, 8):
            for k in range(6):
                x, y = fx_ + t + (k // 3) * np.sign(t), 146 + k
                px(a, x, y, 'ash2' if k % 2 == 0 else 'char1')
                px(a, x + 1, y, 'char1')
            px(a, fx_ + t + 2 * np.sign(t), 152, 'ash4')
    # the head: round, lit top-left, rim light right, feather scallops, brow ridges, cheeks
    hcx, hcy = cxb, 44
    mh, sh, th = _ell(W, H, hcx, hcy, 25, 23)
    mh |= _ell(W, H, hcx, hcy + 8, 29, 14)[0]                 # fuller cheeks sinking into the collar
    hidx = np.digitize(sh, [-0.3, 0.05, 0.38, 0.66])
    hcols = np.array([PAL[c] for c in ('char2', 'ash1', 'ash2', 'ash3', 'ash4')], np.uint8)
    a[mh, :3] = hcols[hidx[mh]]
    a[mh, 3] = 255
    a[mh & ~_ell(W, H, hcx - 1.2, hcy - 0.8, 25, 23)[0] & (xx > hcx + 8), :3] = PAL['ash3']       # rim light
    for (x, y) in ((hcx - 8, hcy - 16), (hcx, hcy - 18), (hcx + 8, hcy - 16), (hcx - 13, hcy - 10), (hcx - 4, hcy - 12),
                   (hcx + 5, hcy - 12), (hcx + 13, hcy - 10), (hcx - 17, hcy + 4), (hcx + 17, hcy + 4),
                   (hcx - 15, hcy + 10), (hcx + 15, hcy + 10)):
        u, v = (x - hcx) / 25.0, (y - hcy) / 23.0
        s = -0.55 * u - 0.68 * v + 0.48 * math.sqrt(max(0, 1 - u * u - v * v))
        b = 1 + (s > 0.05) + (s > 0.38)
        _scallop_feather(a, x, y, 4.0, 2.6, ['char0', 'char1', 'char2', 'ash1', 'ash2', 'ash3'], b + 1, H, W)
    for side in (-1, 1):                              # cheeks: a soft fuller patch under each eye
        cm = _ell(W, H, hcx + side * 13, hcy + 9, 8, 5)[0] & mh
        a[cm, :3] = PAL['ash2' if side < 0 else 'ash1']
    # the ruff: overlapping tiers of fluffy clumps round the neck, outer and lower tiers first; the sheen
    # lies across them in broad bands
    rcx, rcy = cxb, 82 - 0.6 * breath
    rrx, rry = 60 + 5 * fl, 38 + 4 * fl
    tiers = [(1.0, 26, 11), (0.84, 23, 10), (0.68, 20, 9), (0.53, 17, 8), (0.4, 14, 7), (0.28, 11, 7),
             (0.16, 8, 6), (0.04, 4, 6)]
    for t_i, (f_, n, ln) in enumerate(tiers):
        for j in range(n):
            th = 2 * math.pi * (j + 0.5 * (t_i % 2)) / n
            ex_, ey_ = math.cos(th), math.sin(th)
            if ey_ < -0.5 and abs(ex_) < 0.55 and f_ < 0.9:
                continue                                    # the face itself stays clear
            cx_ = rcx + ex_ * rrx * f_ * 0.85
            cy_ = rcy + ey_ * rry * f_ * 0.85 + 6
            ang = math.atan2(ey_ * 0.9 + 0.55, ex_)    # the tufts flow outward and down
            seed = _hash(t_i, j)
            # where the light catches the ruff: a broad blue band high on the left, violet low in front
            band = -ex_ * 0.5 - ey_ * 0.4 + (0.25 if f_ < 0.7 else 0)
            if -0.15 < band < 0.75 and seed > 0.12:
                ramp = BLUE
            elif ey_ > 0.1 and abs(ex_) < 0.75 and seed > 0.2:
                ramp = VIOL
            else:
                ramp = CHARC
            u, v = ex_ * f_, ey_ * f_
            s = -0.55 * u - 0.68 * v + 0.48 * math.sqrt(max(0, 1 - min(1, u * u + v * v)))
            glob = -1 if s < 0.0 else (1 if s > 0.45 else 0)
            _clump(a, cx_, cy_, ang, ln * (1 + 0.25 * fl), ln * 0.55, ramp, 3, glob, seed, H, W)
    # a few feather tips breaking the collar's silhouette at the top and sides
    for (ang, ln_) in ((-160, 9), (-140, 8), (-120, 7), (-60, 7), (-40, 8), (-20, 9), (170, 8), (10, 8), (150, 7),
                       (30, 7)):
        t_ = math.radians(ang)
        cx_ = rcx + math.cos(t_) * rrx * 0.98
        cy_ = rcy + 6 + math.sin(t_) * rry * 0.98
        _clump(a, cx_, cy_, math.atan2(math.sin(t_), math.cos(t_)), ln_, ln_ * 0.42,
               BLUE if math.cos(t_) < 0 else CHARC, 3, 0, _hash(ang), H, W)
    # shadow under the chin, where the beak overhangs the collar
    chin = _ell(W, H, cxb, 74, 14, 5)[0] & (a[..., 3] > 0)
    a[chin, :3] = (a[chin, :3].astype(int) * 0.7).astype(np.uint8)
    # eyes: set in, with a dark rim of feathers and a slight lid; golden iris, black pupil, catchlight
    br, bt = E['brow']
    for side in (-1, 1):
        ex, ey = hcx + side * 13, hcy - 2
        d = np.hypot(xx + 0.5 - ex, yy + 0.5 - ey)
        a[(d <= 7.2) & mh, :3] = PAL['char0']
        iris = d <= 5.4
        a[iris, :3] = PAL['gold3']
        a[iris & (yy + 0.5 > ey + 1.0), :3] = PAL['gold2']
        a[iris & (d > 4.4), :3] = PAL['gold1']
        a[d <= 2.6 + (0.4 if expr == 'surprised' else 0), :3] = PAL['ink0']
        a[np.hypot(xx + 0.5 - (ex - 1.7), yy + 0.5 - (ey - 1.8)) <= 1.1, :3] = PAL['ash8']
        lid = 1.0 if blink else E['lid']
        if lid == 'happy':
            a[(d <= 7.2) & mh, :3] = hcols[hidx[(d <= 7.2) & mh]]
            a[(np.abs(d - 4.5) < 0.8) & (yy + 0.5 < ey + 0.5), :3] = PAL['char0']
        else:
            lidv = max(0.18, lid if lid else 0.18)    # always a slight lid: a calm, slightly grumpy look
            top = ey - 5.6 + 11 * lidv
            tl = lambda x_: top + (side * (x_ - ex) * 0.3 if expr in ('annoyed', 'neutral') else 0) * (1 if expr == 'annoyed' else 0.35)
            cov = (d <= 6.0) & (yy + 0.5 < tl(xx + 0.5))
            a[cov, :3] = PAL['ash1']
            a[cov & (yy + 0.5 > tl(xx + 0.5) - 1.2), :3] = PAL['char0']
        for k in range(15):                           # the feathered brow ridge over the eye
            u = k / 14.0
            x = ex - 8 + 16 * u
            y = ey - 7.5 - br - 2.2 * math.sin(math.pi * u) + side * bt * (u - 0.5) * 1.3 + (side * (u - 0.5) * 2.5)
            px(a, x, y, 'ash3')
            px(a, x, y + 1, 'ash2')
            px(a, x, y + 2, 'char1')
    # the beak, front on: a thick wedge coming toward us - broad base about an eye wide, a lit ridge, darker
    # sides, the tip a little down, bristle feathers over the nostrils
    op = beak * 6
    bx0, by0 = hcx, hcy + 9
    if op > 0.5:
        mm = _poly_mask(W, H, [(bx0 - 7, by0 + 8), (bx0 + 7, by0 + 8), (bx0 + 3, by0 + 16 + op), (bx0 - 3, by0 + 16 + op)])
        a[mm, :3] = PAL['bark0']
        a[mm, 3] = 255
        a[mm & (yy + 0.5 > by0 + 12 + op * 0.6), :3] = PAL['bark2']
    lo = _poly_mask(W, H, [(bx0 - 6, by0 + 9 + op), (bx0 + 6, by0 + 9 + op), (bx0 + 2, by0 + 17 + op), (bx0 - 2, by0 + 17 + op)])
    a[lo, :3] = PAL['char2']
    a[lo, 3] = 255
    up = _poly_mask(W, H, [(bx0 - 8, by0 - 1), (bx0 + 8, by0 - 1), (bx0 + 7, by0 + 7), (bx0 + 3, by0 + 15),
                           (bx0, by0 + 18), (bx0 - 3, by0 + 15), (bx0 - 7, by0 + 7)])
    a[up, :3] = PAL['ash1']
    a[up, 3] = 255
    a[up & (xx + 0.5 < bx0 - 2), :3] = PAL['ash2']                       # the lit side
    a[up & (xx + 0.5 > bx0 + 3), :3] = PAL['char1']                      # the shadowed side
    ridge = _poly_mask(W, H, [(bx0 - 1.5, by0), (bx0 + 1.0, by0), (bx0 + 0.8, by0 + 15), (bx0 - 0.8, by0 + 15)])
    a[ridge & up, :3] = PAL['ash4']
    edge = up & ~np.roll(up, -1, 0)
    a[edge, :3] = PAL['char0']                                           # the cutting edge
    a[_line_mask(W, H, (bx0 - 1, by0 + 16), (bx0 + 1, by0 + 17)) & up, :3] = PAL['ash4']      # worn tip
    for k in range(-7, 8, 2):                          # nasal bristles: feathers combed forward over the base
        for t in range(6):
            x = bx0 + k + (k / 7.0) * t * 0.4
            px(a, x, by0 - 2 + t, 'ash2' if t < 2 else ('ash1' if t < 4 else 'char2'))
    # the pipe: a carved ashwood pipe, the curved stem held in the side of the beak, a bowl with grain and a
    # carved rim, the violet ember glowing in it
    tilt = E['pipe']
    p0 = (bx0 + 6, by0 + 14 + op * 0.5)
    p1 = (bx0 + 20, by0 + 32 + 6 * tilt)
    p2 = (bx0 + 31, by0 + 28 + 8 * tilt)
    for k in range(26):                                   # the curved stem, from the side of the beak
        t = k / 25.0
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        m = np.hypot(xx + 0.5 - x, yy + 0.5 - y) <= 1.8
        a[m, :3] = PAL['ash5']
        a[m & (yy + 0.5 > y + 0.5), :3] = PAL['ash3']
        a[m & (yy + 0.5 < y - 0.8), :3] = PAL['ash7']
        a[m, 3] = 255
    # the bowl: rounded and a little tapered, wider at the rim, curving down into the stem
    bxp, byp = p2[0] + 5, p2[1] - 6
    bowl = np.zeros((H, W), bool)
    for k in range(13):                                   # a round-bottomed U, the stem entering low on its side
        yk = byp - 7 + k
        hw = 6.4 if k < 3 else 6.4 * math.sqrt(max(0.0, 1 - ((k - 3) / 10.0) ** 2))
        bowl |= (np.abs(yy + 0.5 - yk) < 0.5) & (np.abs(xx + 0.5 - bxp) <= hw)
    a[bowl, :3] = PAL['ash5']
    a[bowl, 3] = 255
    rel = (xx + 0.5 - bxp)
    a[bowl & (rel < -2.5), :3] = PAL['ash6']
    a[bowl & (rel < -4.5), :3] = PAL['ash7']
    a[bowl & (rel > 2.5), :3] = PAL['ash4']
    a[bowl & (rel > 4.5), :3] = PAL['ash3']
    for k, c in ((-3, 'ash6'), (0, 'ash4'), (3, 'ash3')):  # grain curving round the bowl
        for yk in range(int(byp - 6), int(byp + 5)):
            xk = bxp + k * (1 - 0.04 * (yk - byp)) + 0.6 * math.sin((yk - byp) * 0.7)
            if bowl[yk, int(round(xk))]:
                a[yk, int(round(xk)), :3] = PAL[c]
    a[np.hypot(xx + 0.5 - (bxp + 1.5), yy + 0.5 - (byp + 1)) <= 1.1, :3] = PAL['ash3']   # a knot
    rim = _ell(W, H, bxp, byp - 7.5, 7.0, 2.3)[0]
    a[rim, :3] = PAL['char2']                              # the charred rim
    a[rim & (xx + 0.5 < bxp - 3), :3] = PAL['ash2']
    a[rim, 3] = 255
    emb = _ell(W, H, bxp, byp - 8.0, 5.0, 1.4)[0]
    a[emb, :3] = PAL['spirit3']
    a[emb & (np.abs(xx + 0.5 - bxp) < 2.5), :3] = PAL['spirit5' if ember else 'spirit4']
    a = outline(a)
    # after the outline: the ember's glow, smoke curling up from the bowl, and a smoke ring
    gx, gy = int(round(bowl[0])), int(round(bowl[1] - 12))
    for k in range(-4 if ember else -3, 5 if ember else 4):
        px(a, gx + k, gy, 'spirit4' if abs(k) < 2 else 'spirit2')
    if ember:
        px(a, gx, gy - 1, 'spirit5')
        px(a, gx - 1, gy - 1, 'spirit3')
        px(a, gx + 1, gy - 1, 'spirit3')
    for strand in range(2):
        for k in range(34):
            u = k / 34.0
            ph = smoke + strand * 0.5
            x_ = gx + 5 * math.sin(2 * math.pi * (u * 1.4 - ph)) * (0.3 + u) + strand * 2
            y_ = gy - 2 - u * 52
            if (k + int(ph * 34)) % 7 < 5 and u < 0.95:
                c = 'mist6' if u < 0.3 else ('mist5' if u < 0.65 else 'mist4')
                xi, yi = int(round(x_)), int(round(y_))
                if 0 <= yi < H and 0 <= xi < W and a[yi, xi, 3] == 0:
                    px(a, xi, yi, c)
    if ring is not None:
        rx_, ry_ = hcx + 4 + ring * 3, hcy + 10 - ring * 7
        rr = 3 + ring * 1.4
        for k in range(40):
            t = 2 * math.pi * k / 40
            xi, yi = int(round(rx_ + rr * math.cos(t))), int(round(ry_ + rr * 0.55 * math.sin(t)))
            if 0 <= yi < H and 0 <= xi < W:
                px(a, xi, yi, 'mist6' if math.sin(t) < 0 else 'mist5')
                if math.sin(t) < -0.3:
                    px(a, xi, yi - 1, 'mist5')
    return a


# ---------------------------------------------------------------- the close-up, v2: clumps, not lines
CHARC = ['char0', 'char1', 'char2', 'ash1', 'ash2', 'ash3']           # charcoal plumage, dark to lit
BLUE = ['char0', 'char1', 'gloss1', 'gloss2', 'gloss3', 'gloss4']     # where the sheen catches: blue
VIOL = ['char0', 'char1', 'mistberry1', 'spirit1', 'spirit2', 'spirit3']   # and violet


def _clump(a, cx, cy, ang, ln, wd, ramp, base, glob, seed, H, W):
    """One fluffy feather clump: a rounded tuft pointing along `ang` (radians, screen y down), slightly wavy
    at the tip; lit on its upper-left edge, darker underneath, two short curved strokes of hair inside, and a
    soft occlusion shadow cast on whatever lies under its lower edge."""
    ca, sa = math.cos(ang), math.sin(ang)
    x0, x1 = int(cx - ln - 2), int(cx + ln + 3)
    y0, y1 = int(cy - ln - 2), int(cy + ln + 3)
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(W, x1), min(H, y1)
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1]
    dx, dy = xx + 0.5 - cx, yy + 0.5 - cy
    u = (dx * ca + dy * sa) / ln                       # along the clump, -1 root .. +1 tip
    v = (-dx * sa + dy * ca) / wd
    wav = 0.12 * math.sin(seed * 20) * np.clip(u, 0, 1)
    shape = (u * u + (v - wav) ** 2 * (1.0 + 0.6 * np.clip(u, 0, 1))) <= 1.0
    shadow = ((u - 0.18) ** 2 + ((v - wav) * 0.92) ** 2 <= 1.0) & ~shape
    sub = a[y0:y1, x0:x1]
    sh_m = shadow & (sub[..., 3] > 0)
    sub[sh_m, :3] = (sub[sh_m, :3].astype(int) * 0.72).astype(np.uint8)      # occlusion: darker where tiers overlap
    nx = (u * ca - v * sa)
    ny = (u * sa + v * ca)
    lit = -nx * 0.55 - ny * 0.7                        # which edge faces the light
    idx = np.full(u.shape, base)
    idx = np.where(lit > 0.45, base + 1, idx)
    idx = np.where(lit < -0.4, base - 1, idx)
    idx = np.where((u > 0.55) & (lit > 0.0), base + 1, idx)                  # the lit tip of the tuft
    idx = idx + glob
    for k in (-0.35, 0.3):                             # two curved hair strokes inside
        line = np.abs(v - k - 0.25 * u * u * np.sign(k + 0.01)) < 0.11
        idx = np.where(shape & line & (u > -0.5) & (u < 0.8), idx + (1 if k < 0 else -1), idx)
    idx = np.clip(idx, 0, len(ramp) - 1)
    cols = np.array([PAL[c] for c in ramp], np.uint8)
    sub[shape, :3] = cols[idx[shape]]
    sub[shape, 3] = 255


def _scallop_feather(a, cx, cy, rx, ry, ramp, base, H, W, edge_dark=True):
    """One rounded scale-like feather (coverts, belly): lit upper-left edge, a dark gap along its lower rim."""
    x0, x1 = max(0, int(cx - rx - 2)), min(W, int(cx + rx + 3))
    y0, y1 = max(0, int(cy - ry - 2)), min(H, int(cy + ry + 3))
    yy, xx = np.mgrid[y0:y1, x0:x1]
    u, v = (xx + 0.5 - cx) / rx, (yy + 0.5 - cy) / ry
    d = u * u + v * v
    m = d <= 1
    rim = m & (d > 0.55) & (v > 0.1)
    lit = m & (d > 0.45) & (u + v < -0.4)
    sub = a[y0:y1, x0:x1]
    cols = [PAL[c] for c in ramp]
    sub[m, :3] = cols[base]
    sub[lit, :3] = cols[min(len(cols) - 1, base + 1)]
    if edge_dark:
        sub[rim, :3] = cols[max(0, base - 2)]
    sub[m, 3] = 255


def crow_close2(expr='neutral', beak=0.0, blink=False, breath=0.0, ember=False, smoke=0.0, ring=None, shake=0,
                fluff=None):
    E = CLOSE_EXPR[expr]
    fl = E['fluff'] if fluff is None else fluff
    W = H = 160
    a = new(W, H)
    yy, xx = np.mgrid[0:H, 0:W]
    sx = shake
    cxb = 80 + sx
    # the perch at the bottom: a bit of ash branch
    pm = (yy >= 150) & (yy <= 157) & (xx >= 22) & (xx <= 138)
    a[pm, :3] = PAL['ash4']
    a[pm & (yy <= 151), :3] = PAL['ash6']
    a[pm & (yy >= 156), :3] = PAL['ash2']
    for gx in range(26, 136, 9):
        a[(yy == 153 + (gx // 9) % 2) & (xx >= gx) & (xx <= gx + 5), :3] = PAL['ash3']   # bark grain
    a[pm, 3] = 255
    # the body: a sphere, darker lower right, a rim light on the right edge
    bcy = 106 - breath
    mb, sb, tb = _ell(W, H, cxb, bcy, 68 + 2 * fl, 48 + breath)
    bidx = np.digitize(sb, [-0.35, 0.0, 0.3, 0.6])
    a[mb, :3] = np.array([PAL[c] for c in ('char1', 'char2', 'ash1', 'ash2', 'ash3')], np.uint8)[bidx[mb]]
    a[mb, 3] = 255
    rimm = mb & ~_ell(W, H, cxb - 1.5, bcy - 1, 68 + 2 * fl, 48 + breath)[0] & (xx > cxb + 20)
    a[rimm, :3] = PAL['ash3']
    # belly: soft scallops in clustered tones, rows from the top down so each row lies over the one above
    for row in range(6):
        y = bcy + 6 + row * 6.5
        n = 7 - abs(row - 2)
        for j in range(n):
            x = cxb + (j - (n - 1) / 2) * 11 + (row % 2) * 5
            u, v = (x - cxb) / 68.0, (y - bcy) / 48.0
            if u * u + v * v > 0.8:
                continue
            s = -0.55 * u - 0.68 * v + 0.48 * math.sqrt(max(0, 1 - u * u - v * v))
            base = 1 + (s > 0.0) + (s > 0.35)
            _scallop_feather(a, x, y, 6.0, 4.2, ['char0', 'char1', 'char2', 'ash1', 'ash2'], base, H, W)
    # wings at the sides: overlapping covert scallops, two dark bars, primaries layered below
    for side in (-1, 1):
        wx = cxb + side * 56
        for row in range(9, -1, -1):                  # bottom rows first: upper rows lie over them like tiles
            for col in range(3):
                x = wx + side * (col * 7 - 6) + (row % 2) * 3.5 * side
                y = bcy - 30 + row * 6
                if (x - cxb) ** 2 / 70.0 ** 2 + (y - bcy) ** 2 / 50.0 ** 2 > 0.98:
                    continue
                bar = row in (4, 6)
                ramp = ['char0', 'char0', 'char1', 'char2', 'ash1'] if bar else ['char0', 'char1', 'char2', 'ash1', 'ash2', 'ash3']
                base = 2 if bar else (3 if side < 0 else 2)
                if not bar and (row + col) % 4 == 1:
                    ramp = BLUE
                    base = 3
                _scallop_feather(a, x, y, 4.6, 3.6, ramp, base, H, W)
        for k in range(4):                            # primaries: long feathers layered at the lower side
            x = wx + side * (4 + k * 3)
            _clump(a, x, bcy + 24 + k * 3, math.pi / 2 + side * 0.35, 9, 2.6, CHARC, 2, 0, 0.3 * k, H, W)
    # feet gripping the perch: scaled toes curling over, pale claws
    for fx_ in (cxb - 20, cxb + 20):
        for t in (-7, -2, 3, 8):
            for k in range(6):
                x, y = fx_ + t + (k // 3) * np.sign(t), 146 + k
                px(a, x, y, 'ash2' if k % 2 == 0 else 'char1')
                px(a, x + 1, y, 'char1')
            px(a, fx_ + t + 2 * np.sign(t), 152, 'ash4')
    # the head: round, lit top-left, rim light right, feather scallops, brow ridges, cheeks
    hcx, hcy = cxb, 44
    mh, sh, th = _ell(W, H, hcx, hcy, 25, 23)
    mh |= _ell(W, H, hcx, hcy + 8, 29, 14)[0]                 # fuller cheeks sinking into the collar
    hidx = np.digitize(sh, [-0.3, 0.05, 0.38, 0.66])
    hcols = np.array([PAL[c] for c in ('char2', 'ash1', 'ash2', 'ash3', 'ash4')], np.uint8)
    a[mh, :3] = hcols[hidx[mh]]
    a[mh, 3] = 255
    a[mh & ~_ell(W, H, hcx - 1.2, hcy - 0.8, 25, 23)[0] & (xx > hcx + 8), :3] = PAL['ash3']       # rim light
    for (x, y) in ((hcx - 8, hcy - 16), (hcx, hcy - 18), (hcx + 8, hcy - 16), (hcx - 13, hcy - 10), (hcx - 4, hcy - 12),
                   (hcx + 5, hcy - 12), (hcx + 13, hcy - 10), (hcx - 17, hcy + 4), (hcx + 17, hcy + 4),
                   (hcx - 15, hcy + 10), (hcx + 15, hcy + 10)):
        u, v = (x - hcx) / 25.0, (y - hcy) / 23.0
        s = -0.55 * u - 0.68 * v + 0.48 * math.sqrt(max(0, 1 - u * u - v * v))
        b = 1 + (s > 0.05) + (s > 0.38)
        _scallop_feather(a, x, y, 4.0, 2.6, ['char0', 'char1', 'char2', 'ash1', 'ash2', 'ash3'], b + 1, H, W)
    for side in (-1, 1):                              # cheeks: a soft fuller patch under each eye
        cm = _ell(W, H, hcx + side * 13, hcy + 9, 8, 5)[0] & mh
        a[cm, :3] = PAL['ash2' if side < 0 else 'ash1']
    # the ruff: overlapping tiers of fluffy clumps round the neck, outer and lower tiers first; the sheen
    # lies across them in broad bands
    rcx, rcy = cxb, 82 - 0.6 * breath
    rrx, rry = 60 + 5 * fl, 38 + 4 * fl
    tiers = [(1.0, 26, 11), (0.84, 23, 10), (0.68, 20, 9), (0.53, 17, 8), (0.4, 14, 7), (0.28, 11, 7),
             (0.16, 8, 6), (0.04, 4, 6)]
    for t_i, (f_, n, ln) in enumerate(tiers):
        for j in range(n):
            th = 2 * math.pi * (j + 0.5 * (t_i % 2)) / n
            ex_, ey_ = math.cos(th), math.sin(th)
            if ey_ < -0.5 and abs(ex_) < 0.55 and f_ < 0.9:
                continue                                    # the face itself stays clear
            cx_ = rcx + ex_ * rrx * f_ * 0.85
            cy_ = rcy + ey_ * rry * f_ * 0.85 + 6
            ang = math.atan2(ey_ * 0.9 + 0.55, ex_)    # the tufts flow outward and down
            seed = _hash(t_i, j)
            # where the light catches the ruff: a broad blue band high on the left, violet low in front
            band = -ex_ * 0.5 - ey_ * 0.4 + (0.25 if f_ < 0.7 else 0)
            if -0.15 < band < 0.75 and seed > 0.12:
                ramp = BLUE
            elif ey_ > 0.1 and abs(ex_) < 0.75 and seed > 0.2:
                ramp = VIOL
            else:
                ramp = CHARC
            u, v = ex_ * f_, ey_ * f_
            s = -0.55 * u - 0.68 * v + 0.48 * math.sqrt(max(0, 1 - min(1, u * u + v * v)))
            glob = -1 if s < 0.0 else (1 if s > 0.45 else 0)
            _clump(a, cx_, cy_, ang, ln * (1 + 0.25 * fl), ln * 0.55, ramp, 3, glob, seed, H, W)
    # a few feather tips breaking the collar's silhouette at the top and sides
    for (ang, ln_) in ((-160, 9), (-140, 8), (-120, 7), (-60, 7), (-40, 8), (-20, 9), (170, 8), (10, 8), (150, 7),
                       (30, 7)):
        t_ = math.radians(ang)
        cx_ = rcx + math.cos(t_) * rrx * 0.98
        cy_ = rcy + 6 + math.sin(t_) * rry * 0.98
        _clump(a, cx_, cy_, math.atan2(math.sin(t_), math.cos(t_)), ln_, ln_ * 0.42,
               BLUE if math.cos(t_) < 0 else CHARC, 3, 0, _hash(ang), H, W)
    # shadow under the chin, where the beak overhangs the collar
    chin = _ell(W, H, cxb, 74, 14, 5)[0] & (a[..., 3] > 0)
    a[chin, :3] = (a[chin, :3].astype(int) * 0.7).astype(np.uint8)
    # eyes: set in, with a dark rim of feathers and a slight lid; golden iris, black pupil, catchlight
    br, bt = E['brow']
    for side in (-1, 1):
        ex, ey = hcx + side * 13, hcy - 2
        d = np.hypot(xx + 0.5 - ex, yy + 0.5 - ey)
        a[(d <= 7.2) & mh, :3] = PAL['char0']
        iris = d <= 5.4
        a[iris, :3] = PAL['gold3']
        a[iris & (yy + 0.5 > ey + 1.0), :3] = PAL['gold2']
        a[iris & (d > 4.4), :3] = PAL['gold1']
        a[d <= 2.6 + (0.4 if expr == 'surprised' else 0), :3] = PAL['ink0']
        a[np.hypot(xx + 0.5 - (ex - 1.7), yy + 0.5 - (ey - 1.8)) <= 1.1, :3] = PAL['ash8']
        lid = 1.0 if blink else E['lid']
        if lid == 'happy':
            a[(d <= 7.2) & mh, :3] = hcols[hidx[(d <= 7.2) & mh]]
            a[(np.abs(d - 4.5) < 0.8) & (yy + 0.5 < ey + 0.5), :3] = PAL['char0']
        else:
            lidv = max(0.18, lid if lid else 0.18)    # always a slight lid: a calm, slightly grumpy look
            top = ey - 5.6 + 11 * lidv
            tl = lambda x_: top + (side * (x_ - ex) * 0.3 if expr in ('annoyed', 'neutral') else 0) * (1 if expr == 'annoyed' else 0.35)
            cov = (d <= 6.0) & (yy + 0.5 < tl(xx + 0.5))
            a[cov, :3] = PAL['ash1']
            a[cov & (yy + 0.5 > tl(xx + 0.5) - 1.2), :3] = PAL['char0']
        for k in range(15):                           # the feathered brow ridge over the eye
            u = k / 14.0
            x = ex - 8 + 16 * u
            y = ey - 7.5 - br - 2.2 * math.sin(math.pi * u) + side * bt * (u - 0.5) * 1.3 + (side * (u - 0.5) * 2.5)
            px(a, x, y, 'ash3')
            px(a, x, y + 1, 'ash2')
            px(a, x, y + 2, 'char1')
    # the beak, front on: a thick wedge coming toward us - broad base about an eye wide, a lit ridge, darker
    # sides, the tip a little down, bristle feathers over the nostrils
    op = beak * 6
    bx0, by0 = hcx, hcy + 9
    if op > 0.5:
        mm = _poly_mask(W, H, [(bx0 - 7, by0 + 8), (bx0 + 7, by0 + 8), (bx0 + 3, by0 + 16 + op), (bx0 - 3, by0 + 16 + op)])
        a[mm, :3] = PAL['bark0']
        a[mm, 3] = 255
        a[mm & (yy + 0.5 > by0 + 12 + op * 0.6), :3] = PAL['bark2']
    lo = _poly_mask(W, H, [(bx0 - 6, by0 + 9 + op), (bx0 + 6, by0 + 9 + op), (bx0 + 2, by0 + 17 + op), (bx0 - 2, by0 + 17 + op)])
    a[lo, :3] = PAL['char2']
    a[lo, 3] = 255
    up = _poly_mask(W, H, [(bx0 - 8, by0 - 1), (bx0 + 8, by0 - 1), (bx0 + 7, by0 + 7), (bx0 + 3, by0 + 15),
                           (bx0, by0 + 18), (bx0 - 3, by0 + 15), (bx0 - 7, by0 + 7)])
    a[up, :3] = PAL['ash1']
    a[up, 3] = 255
    a[up & (xx + 0.5 < bx0 - 2), :3] = PAL['ash2']                       # the lit side
    a[up & (xx + 0.5 > bx0 + 3), :3] = PAL['char1']                      # the shadowed side
    ridge = _poly_mask(W, H, [(bx0 - 1.5, by0), (bx0 + 1.0, by0), (bx0 + 0.8, by0 + 15), (bx0 - 0.8, by0 + 15)])
    a[ridge & up, :3] = PAL['ash4']
    edge = up & ~np.roll(up, -1, 0)
    a[edge, :3] = PAL['char0']                                           # the cutting edge
    a[_line_mask(W, H, (bx0 - 1, by0 + 16), (bx0 + 1, by0 + 17)) & up, :3] = PAL['ash4']      # worn tip
    for k in range(-7, 8, 2):                          # nasal bristles: feathers combed forward over the base
        for t in range(6):
            x = bx0 + k + (k / 7.0) * t * 0.4
            px(a, x, by0 - 2 + t, 'ash2' if t < 2 else ('ash1' if t < 4 else 'char2'))
    # the pipe: a carved ashwood pipe, the curved stem held in the side of the beak, a bowl with grain and a
    # carved rim, the violet ember glowing in it
    tilt = E['pipe']
    p0 = (bx0 + 6, by0 + 12 + op * 0.5)
    p1 = (bx0 + 24, by0 + 26 + 6 * tilt)
    p2 = (bx0 + 34, by0 + 18 + 8 * tilt)
    for k in range(26):
        t = k / 25.0
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        m = np.hypot(xx + 0.5 - x, yy + 0.5 - y) <= 2.0
        a[m, :3] = PAL['ash5']
        a[m & (yy + 0.5 > y + 0.6), :3] = PAL['ash3']
        a[m & (yy + 0.5 < y - 0.9), :3] = PAL['ash7']
        a[m, 3] = 255
    bxp, byp = p2[0] + 2, p2[1] - 4
    bowl = _poly_mask(W, H, [(bxp - 7, byp - 8), (bxp + 7, byp - 8), (bxp + 6, byp + 3), (bxp + 3, byp + 7),
                             (bxp - 3, byp + 7), (bxp - 6, byp + 3)])
    a[bowl, :3] = PAL['ash5']
    a[bowl, 3] = 255
    a[bowl & (xx + 0.5 < bxp - 3), :3] = PAL['ash6']
    a[bowl & (xx + 0.5 > bxp + 3), :3] = PAL['ash3']
    for k, c in ((-4, 'ash6'), (-1, 'ash4'), (2, 'ash4'), (4, 'ash3')):   # wood grain running down the bowl
        g = _line_mask(W, H, (bxp + k, byp - 6), (bxp + k * 0.8, byp + 5)) & bowl
        a[g, :3] = PAL[c]
    knot = np.hypot(xx + 0.5 - (bxp + 1), yy + 0.5 - (byp + 1)) <= 1.2
    a[knot & bowl, :3] = PAL['ash3']
    rim = _ell(W, H, bxp, byp - 8, 7.5, 2.4)[0]
    a[rim, :3] = PAL['ash7']
    a[rim, 3] = 255
    a[rim & (yy + 0.5 > byp - 7.6), :3] = PAL['ash4']                    # the carved groove under the lip
    emb = _ell(W, H, bxp, byp - 8.6, 5.4, 1.5)[0]
    a[emb, :3] = PAL['spirit3']
    a[emb & (np.abs(xx + 0.5 - bxp) < 2.5), :3] = PAL['spirit5' if ember else 'spirit4']
    a = outline(a)
    # after the outline: the ember's glow, a wisp of smoke, a smoke ring
    gx, gy = int(round(bxp)), int(round(byp - 10))
    for k in range(-4, 5):
        if a[gy, gx + k, 3] == 0:
            px(a, gx + k, gy, 'spirit2' if abs(k) > 2 else 'spirit3')
    if ember:
        px(a, gx, gy - 1, 'spirit4')
    for k in range(40):
        u = k / 40.0
        x_ = gx + 4 * math.sin(2 * math.pi * (u * 1.3 - smoke)) * (0.25 + u)
        y_ = gy - 2 - u * 46
        if (k + int(smoke * 40)) % 6 < 4 and 0 <= y_ < H:
            xi, yi = int(round(x_)), int(round(y_))
            if 0 <= xi < W and a[yi, xi, 3] == 0:
                px(a, xi, yi, 'mist6' if u < 0.3 else ('mist5' if u < 0.65 else 'mist4'))
                if u < 0.5 and xi + 1 < W and a[yi, xi + 1, 3] == 0:
                    px(a, xi + 1, yi, 'mist5')
    if ring is not None:
        rx_, ry_ = bx0 + 10 + ring * 3, by0 + 4 - ring * 7
        rr = 3 + ring * 1.4
        for k in range(48):
            t = 2 * math.pi * k / 48
            xi, yi = int(round(rx_ + rr * math.cos(t))), int(round(ry_ + rr * 0.55 * math.sin(t)))
            if 0 <= yi < H and 0 <= xi < W:
                px(a, xi, yi, 'mist6' if math.sin(t) < 0 else 'mist5')
                if math.sin(t) < -0.3 and yi > 0:
                    px(a, xi, yi - 1, 'mist5')
    return a


def crow_closeups():
    """The close-up (160 x 160, facing you): idle (breathing with the collar rising and falling, a blink, a draw
    on the pipe), a talk loop for every expression, and a smoke ring."""
    n = 16
    frames = [crow_close2('neutral', breath=1.0 + math.sin(2 * math.pi * f / n), blink=f in (10, 11), smoke=f / n,
                          fluff=0.15 + 0.15 * math.sin(2 * math.pi * f / n), ember=f in (3, 4, 5)) for f in range(n)]
    record('crow', 'crow_close', 'idle', frames, 8, (80, 157), 'front', extra=CROW_SP,
           note='close-up facing the viewer, perched; anchor = the perch under the feet')
    for expr in CLOSE_EXPR:
        beaks = [0.0, 0.6, 1.0, 0.5, 0.0, 0.4, 0.0, 0.0]
        frames = [crow_close2(expr, beak=b, blink=(i == 7 and expr not in ('laugh',)), smoke=i / 8,
                              shake=(i % 2) if expr == 'laugh' else 0, breath=0.5 * (i % 4 in (1, 2)),
                              ember=(expr == 'annoyed' and i in (4, 5))) for i, b in enumerate(beaks)]
        record('crow', 'crow_close', 'talk_' + expr, frames, 10, (80, 157), 'front', extra=CROW_SP)
    frames = []
    for f, (em, rg, b) in enumerate([(False, None, 0), (True, None, 0), (True, None, 0), (True, None, 0),
                                     (False, 0, 0.4), (False, 1, 0.3), (False, 2, 0), (False, 3, 0), (False, 4, 0),
                                     (False, 5, 0), (False, 6, 0), (False, None, 0)]):
        frames.append(crow_close2('smug' if rg is not None and rg > 1 else 'neutral', beak=b, ember=em, ring=rg,
                                  smoke=f / 12, breath=1.5 if em else 0))
    record('crow', 'crow_close', 'smoke_ring', frames, 8, (80, 157), 'front', extra=CROW_SP)


def crow_test():
    frames = [crow_close2('neutral'), crow_close2('surprised', beak=1.0), crow_close2('smug', beak=0.6),
              crow_close2('annoyed', ember=True)]
    record('crow', 'crow', 'test', frames, 8, CROW_ANCHOR, 'right')


# ================================================================ THE ASHWOOD DEER
# A deer of the dead forest, rarely seen: an ash-grey coat with pale dapples in rows along the flank, a pale
# belly and throat, a white tail flag, and antlers like bare ashen branches whose tips still glow faintly
# violet with what is left of the spirits, a few silver ash leaves caught in them. Side on, facing right.
# One rig drawn at two scales: 'far' (~28 px tall) and 'mid' (~56 px tall).
DEER_DAPPLES = [(-0.62, -0.42), (-0.38, -0.5), (-0.12, -0.55), (0.14, -0.52), (0.4, -0.45),
                (-0.5, -0.05), (-0.25, -0.12), (0.0, -0.15), (0.26, -0.12), (-0.38, 0.3), (-0.12, 0.25), (0.14, 0.27)]
# antler branches in head units (x forward, y up) from the burr: (parent index, angle deg, length)
DEER_ANTLER = [(-1, 100, 5.0), (0, 125, 4.0), (1, 95, 3.5), (0, 60, 3.0), (1, 160, 2.5), (2, 70, 2.0), (2, 130, 2.0),
               (3, 40, 2.0)]
DEER_LEAVES = [(1, 0.6), (3, 0.9)]


def _seg_mask(W, H, p0, p1, r0, r1):
    """A tapered limb segment from p0 (radius r0) to p1 (radius r1)."""
    yy, xx = np.mgrid[0:H, 0:W]
    px_, py_ = xx + 0.5, yy + 0.5
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L2 = max(1e-6, dx * dx + dy * dy)
    t = np.clip(((px_ - p0[0]) * dx + (py_ - p0[1]) * dy) / L2, 0, 1)
    cx, cy = p0[0] + t * dx, p0[1] + t * dy
    r = r0 + (r1 - r0) * t
    return (px_ - cx) ** 2 + (py_ - cy) ** 2 <= r * r


def _coat(a, mask, flow, spacing=3.0, length=(3, 6), seed0=0):
    """Hand-painted hair: strokes on a staggered lattice following the lie of the coat; a stroke either lifts
    the colour under it a tone (catching light) or sinks it a tone (a parting between locks), so the coat
    reads as clusters of hair, never as noise."""
    def tone(x, y, t, seed):
        c = tuple(int(v) for v in a[y, x, :3])
        if seed > 0.62 and t > 0.15:
            return pixel.step(c, 1)
        if seed < 0.3 and 0.1 < t < 0.85:
            return pixel.step(c, -1)
        return None
    _strokes(a, mask, flow, tone, spacing=spacing, length=length, lattice_ofs=(seed0 % 3, seed0 % 2))


def _deer_leg(a, hip, knee, ank, hoof, s, near, lift_hoof=False):
    W, H = a.shape[1], a.shape[0]
    th = max(0.62, 1.0 * s) if s <= 1.2 else 0.72 * s
    cols = ('ash4', 'ash4', 'ash3', 'char1') if near else ('ash2', 'ash2', 'ash1', 'char0')
    m1 = _seg_mask(W, H, hip, knee, th * 1.5, th * 0.85)
    m2 = _seg_mask(W, H, knee, ank, th * 0.75, th * (0.45 if s > 1.2 else 0.55))
    m3 = _seg_mask(W, H, ank, hoof, th * (0.5 if s > 1.2 else 0.65), th * 0.7)
    for m, c in ((m1, cols[0]), (m2, cols[1]), (m3, cols[1])):
        a[m, :3] = rgb(c)
        a[m, 3] = 255
    # the shadowed back edge of the leg
    for m in (m1, m2, m3):
        e = m & ~np.roll(m, -1, 1)
        a[e, :3] = rgb(cols[2])
    hx, hy = int(round(hoof[0])), int(round(hoof[1]))
    px(a, hx, hy, cols[3])
    if s > 0.7:
        px(a, hx + 1, hy, cols[3])


def deer(p, s=1.0):
    """One pose of the deer at scale s. p: body (dx, dy) offset, neck angle, head angle, legs (four tuples of
    hoof dx, lift), ears, tail up, glow phase."""
    q = dict(DEER_POSE)
    q.update(p)
    W, H = int(round(78 * s)) + 4, int(round(80 * s)) + 4
    a = new(W, H)
    gx, gy = W / 2 - 5 * s, H - 2                           # under the middle of the body
    S = lambda x, y: (gx + (x + q['dx']) * s, gy + (y + q['dy']) * s)
    bc = S(0, -29)
    # legs: far pair first. joints relative to the hip/shoulder, hoof offsets per pose
    legs = q['legs']                                        # (near fore, far fore, near hind, far hind)

    def fore(near, hoof_dx, lift, tuck):
        sh = S(9 + (0 if near else 1.5), -26)
        hf = S(9 + hoof_dx + (0 if near else 1.5), -lift)
        kn = ((sh[0] + hf[0]) / 2 + tuck * 3 * s, sh[1] + (hf[1] - sh[1]) * 0.5)
        an = (hf[0] + tuck * 1.5 * s, hf[1] - 4 * s + tuck * 2 * s)
        _deer_leg(a, sh, kn, an, hf, s, near)

    def hind(near, hoof_dx, lift, tuck):
        hp = S(-10 + (0 if near else 1.5), -28)
        hf = S(-11 + hoof_dx + (0 if near else 1.5), -lift)
        kn = (hp[0] + 2.0 * s, hp[1] + 7 * s)               # the stifle forward
        hk = (hf[0] - 3 * s - tuck * 1.5 * s, gy + (q['dy'] - 9 - lift * 0.6) * s)   # the hock back
        _deer_leg(a, hp, kn, hk, hf, s, near)
    (nf, ff, nh, fh) = legs
    fore(False, *ff)
    hind(False, *fh)
    # body masses
    for (cx, cy, rx, ry) in ((0, -29.5, 13.5, 5.6), (8.5, -30, 6.0, 6.4), (-9.5, -31, 6.8, 6.8)):
        c = S(cx, cy)
        m, sh, th = _ell(W, H, c[0], c[1], rx * s, ry * s)
        idx = _bands(sh, th, [-0.4, 0.0, 0.45], [2, 3, 4, 5], scallop=0.0)
        yy_ = np.mgrid[0:H, 0:W][0] + 0.5
        idx = np.where((yy_ > c[1] + ry * s * 0.62) & (idx <= 3), 9, idx)     # the pale underside
        cols_ = np.array(pixel.RAMPS['ash'] + [PAL['silroot2']], np.uint8)
        a[m, :3] = cols_[idx[m]]
        a[m, 3] = 255
    if s > 1.2:                                             # the coat: hair lying back along the body
        bm_ = a[..., 3] > 0
        _coat(a, bm_, lambda x, y: (-0.95, 0.3), spacing=2.8 + 0.6 * s, length=(int(3 * s), int(5 * s)))
    # dapples: pale spots in rows along the flank
    if s > 1.2:
        for (u, v) in DEER_DAPPLES:
            x, y = bc[0] + u * 13 * s, bc[1] + v * 7 * s
            dm = _ell(W, H, x, y, 0.95 * s, 0.75 * s)[0] & (a[..., 3] > 0)
            a[dm, :3] = PAL['silroot3']
            dm2 = _ell(W, H, x - 0.3 * s, y - 0.25 * s, 0.5 * s, 0.4 * s)[0] & dm
            a[dm2, :3] = PAL['silroot4']
    for (u, v) in ((DEER_DAPPLES if s > 0.7 else DEER_DAPPLES[::2]) if s <= 1.2 else ()):
        x, y = int(round(bc[0] + u * 13 * s)), int(round(bc[1] + v * 7 * s))
        if 0 <= y < H and 0 <= x + 1 < W and a[y, x, 3]:
            a[y, x, :3] = PAL['silroot4'] if v < 0 else PAL['silroot3']
            if s > 0.7 and v < -0.3 and a[y, x + 1, 3]:
                a[y, x + 1, :3] = PAL['silroot3']
    # tail: a short flag, white beneath, raised in alarm
    tb = S(-17.5, -31)
    ttip = S(-20 if not q['tail'] else -19.5, -27 if not q['tail'] else -36)
    mt = _seg_mask(W, H, tb, ttip, 1.6 * s + 0.3, 0.9 * s + 0.3)
    a[mt, :3] = PAL['ash3']
    a[mt, 3] = 255
    if q['tail']:
        mt2 = _seg_mask(W, H, (tb[0] - 0.8 * s, tb[1] + 1 * s), (ttip[0] - 0.8 * s, ttip[1] + 1 * s), 1.2 * s, 0.8 * s)
        a[mt2, :3] = PAL['silroot5']
        a[mt2, 3] = 255
    # near legs over the body
    hind(True, *nh)
    fore(True, *nf)
    if s > 1.2:
        lm = a[..., 3] > 0
        lm &= np.mgrid[0:H, 0:W][0] > bc[1] + 4 * s
        _coat(a, lm, lambda x, y: (0.0, 1.0), spacing=2.4 + 0.2 * s, length=(2, int(2 + 1.5 * s)), seed0=1)
    # neck and head
    na = math.radians(q['neck'])
    sh0 = S(10, -30)
    nl = 15
    ne = (sh0[0] + math.cos(na) * nl * s, sh0[1] - math.sin(na) * nl * s)
    mn = _seg_mask(W, H, sh0, ne, 4.2 * s, 2.2 * s)
    a[mn, :3] = PAL['ash4']
    a[mn, 3] = 255
    lit = mn & ~_seg_mask(W, H, (sh0[0] + 1.0 * s, sh0[1] + 1.0 * s), (ne[0] + 0.8 * s, ne[1] + 0.8 * s), 4.0 * s,
                          2.1 * s)
    shd = mn & ~_seg_mask(W, H, (sh0[0] - 1.0 * s, sh0[1] - 1.0 * s), (ne[0] - 0.8 * s, ne[1] - 0.8 * s), 4.0 * s,
                          2.1 * s)
    a[lit, :3] = PAL['ash5']
    a[shd, :3] = PAL['ash3']
    tp = _seg_mask(W, H, (ne[0] - 0.4 * s, ne[1] + 1.4 * s), (ne[0] + 0.6 * s, ne[1] + 2.2 * s), 1.2 * s, 1.0 * s) & mn
    a[tp, :3] = PAL['silroot4']                              # the pale throat patch
    if s > 1.2:
        ndx, ndy = (sh0[0] - ne[0]), (sh0[1] - ne[1])
        nn_ = math.hypot(ndx, ndy) + 1e-6
        _coat(a, mn, lambda x, y: (ndx / nn_, ndy / nn_), spacing=2.4 + 0.2 * s, length=(2, int(2 + 1.5 * s)), seed0=2)
    ha = math.radians(q['head'])                            # head direction (0 = forward/right, -90 = down)
    hd = (math.cos(ha), -math.sin(ha))
    skull = (ne[0] + hd[0] * 1.5 * s, ne[1] + hd[1] * 1.5 * s)
    muz = (ne[0] + hd[0] * 7.5 * s, ne[1] + hd[1] * 7.5 * s)
    mh = _seg_mask(W, H, skull, muz, 3.0 * s, 1.7 * s)
    a[mh, :3] = PAL['ash4']
    a[mh, 3] = 255
    a[mh & ~_seg_mask(W, H, (skull[0] + 0.7 * s, skull[1] + 0.9 * s), (muz[0] + 0.5 * s, muz[1] + 0.7 * s), 2.8 * s,
                      1.6 * s), :3] = PAL['ash5']
    a[mh & ~_seg_mask(W, H, (skull[0] - 0.5 * s, skull[1] - 0.8 * s), (muz[0] - 0.4 * s, muz[1] - 0.6 * s), 2.8 * s,
                      1.6 * s), :3] = PAL['ash3']
    nx, ny = int(round(muz[0] + hd[0] * 1.2 * s)), int(round(muz[1] + hd[1] * 1.2 * s))
    px(a, nx, ny, 'char1')                                  # the nose
    nrm = (-hd[1], hd[0])                                   # toward the top of the head
    if nrm[1] > 0:
        nrm = (-nrm[0], -nrm[1])
    ex, ey = skull[0] + hd[0] * 1.6 * s + nrm[0] * 0.9 * s, skull[1] + hd[1] * 1.6 * s + nrm[1] * 0.9 * s
    px(a, ex, ey, 'ink0')                                   # the eye
    if s > 1.2:                                             # a large dark glossy eye, a catchlight, a pale ring
        em_ = _ell(W, H, ex, ey, 1.0 * s, 0.8 * s)[0]
        ring_ = _ell(W, H, ex, ey, 1.0 * s + 1, 0.8 * s + 1)[0] & ~em_
        a[ring_, :3] = PAL['silroot3']
        a[em_, :3] = PAL['ink0']
        a[em_, 3] = 255
        px(a, ex - 0.35 * s, ey - 0.3 * s, 'ash7')
        nx_, ny_ = muz[0] + hd[0] * 0.6 * s, muz[1] + hd[1] * 0.6 * s     # nostril and mouth line
        nm_ = _ell(W, H, nx_, ny_, 0.9 * s, 0.7 * s)[0] & (a[..., 3] > 0)
        a[nm_, :3] = PAL['char1']
        ml_ = _line_mask(W, H, (muz[0] - hd[0] * 1.2 * s - nrm[0] * 1.1 * s, muz[1] - hd[1] * 1.2 * s - nrm[1] * 1.1 * s),
                         (muz[0] + hd[0] * 0.5 * s - nrm[0] * 1.1 * s, muz[1] + hd[1] * 0.5 * s - nrm[1] * 1.1 * s))
        a[ml_ & (a[..., 3] > 0), :3] = PAL['ash2']
        mz_ = _seg_mask(W, H, (muz[0] - hd[0] * 1.5 * s, muz[1] - hd[1] * 1.5 * s), muz, 1.2 * s, 1.1 * s) & (a[..., 3] > 0)
        a[mz_ & ~nm_ & ~ml_, :3] = PAL['ash3']              # the darker muzzle
        _coat(a, mh, lambda x, y: (-hd[0], -hd[1]), spacing=2.2 + 0.2 * s, length=(2, int(1 + s)), seed0=3)
    elif s > 0.7:
        px(a, ex + 1, ey, 'char1')
        px(a, ex, ey - 1, 'ash3')
        px(a, ex - 1, ey + 1, 'silroot4')                   # a pale eye ring
    # ears: leaf shapes back from the poll; an ear flick turns one
    for k, (eang, eln) in enumerate(((q['ear'] + 22, 4.6), (q['ear'], 5.0))):
        e0 = (skull[0] - hd[0] * 1.0 * s + nrm[0] * 1.6 * s, skull[1] - hd[1] * 1.0 * s + nrm[1] * 1.6 * s)
        ea = math.radians(eang) + ha
        e1 = (e0[0] + math.cos(ea) * eln * s, e0[1] - math.sin(ea) * eln * s)
        emid = ((e0[0] * 0.4 + e1[0] * 0.6), (e0[1] * 0.4 + e1[1] * 0.6))
        me = _seg_mask(W, H, e0, emid, 0.6 * s + 0.2, 1.5 * s + 0.2) | _seg_mask(W, H, emid, e1, 1.5 * s + 0.2, 0.3)
        a[me, :3] = PAL['ash2' if k == 0 else 'ash4']
        a[me, 3] = 255
        if s > 0.7 and k == 1:
            mi = _seg_mask(W, H, e0, emid, 0.3, 0.7 * s)
            a[mi, :3] = PAL['ash3']
            if s > 1.2:                                     # the inner ear: dark, with a pale fringe of hair
                mi2 = _seg_mask(W, H, e0, ((e0[0] + e1[0] * 1.2) / 2.2, (e0[1] + e1[1] * 1.2) / 2.2), 0.3, 0.8 * s) & me
                a[mi2, :3] = PAL['char2']
                fr_ = mi2 & ~np.roll(mi2, 1, 1)
                a[fr_, :3] = PAL['silroot4']
    a = outline(a)
    # antlers after the outline: bare ash branches, their tips glowing violet, two leaves caught
    burr = (skull[0] - hd[0] * 0.2 * s + nrm[0] * 2.4 * s, skull[1] - hd[1] * 0.2 * s + nrm[1] * 2.4 * s)
    pts = []
    tips = []
    ab = math.degrees(ha)
    for i, (par, ang, ln) in enumerate(DEER_ANTLER):
        base = burr if par < 0 else pts[par]
        t = math.radians(ang + ab * 0.6)
        end = (base[0] + math.cos(t) * ln * s * 1.7, base[1] - math.sin(t) * ln * s * 1.7)
        pts.append(end)
        thick = 1.0 if (par < 0 and s > 0.7) else 0.55
        if s > 1.2:
            thick = (1.0 if par < 0 else (0.75 if par < 2 else 0.55)) * s
        mm = _seg_mask(W, H, base, end, thick * 0.9 + 0.2, max(0.45, thick * 0.55))
        a[mm, :3] = PAL['ash6' if par < 1 else 'ash5']
        a[mm, 3] = 255
        if s > 1.2:                                         # bark: a lit left edge, a shadowed right, a crack
            lit_ = mm & ~np.roll(mm, 1, 1)
            dk_ = mm & ~np.roll(mm, -1, 1)
            a[lit_, :3] = PAL['ash7']
            a[dk_, :3] = PAL['ash4']
        else:
            sh_ = mm & ~np.roll(mm, 1, 1)
            a[sh_ & (np.roll(a[..., 3], 1, 1) > 0), :3] = PAL['ash6']
        if i not in [j[0] for j in DEER_ANTLER]:
            tips.append(end)
    for i, (x, y) in enumerate(tips):
        g = (q['glow'] + i * 0.37) % 1.0
        x, y = int(round(x)), int(round(y))
        if g < 0.6:
            for dx_, dy_ in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if 0 <= y + dy_ < H and 0 <= x + dx_ < W and a[y + dy_, x + dx_, 3] == 0 and s > 0.7:
                    px(a, x + dx_, y + dy_, 'spirit2')
        px(a, x, y, 'spirit5' if g < 0.6 else 'spirit3')
        if s > 1.2:                                         # a soft halo of lighter tones round the glow
            for rr, c in ((1.2, 'spirit4'), (2.2, 'spirit2' if g < 0.6 else None)):
                if c is None:
                    continue
                for k in range(16):
                    t_ = 2 * math.pi * k / 16
                    xi, yi = int(round(x + rr * math.cos(t_))), int(round(y + rr * math.sin(t_)))
                    if 0 <= xi < W and 0 <= yi < H and a[yi, xi, 3] == 0:
                        px(a, xi, yi, c)
            px(a, x, y, 'spirit5' if g < 0.6 else 'spirit4')
    for (bi, t) in DEER_LEAVES:
        if bi < len(pts):
            par = DEER_ANTLER[bi][0]
            base = burr if par < 0 else pts[par]
            x = int(round(base[0] + (pts[bi][0] - base[0]) * t))
            y = int(round(base[1] + (pts[bi][1] - base[1]) * t))
            if s > 1.2:                                     # a silver ash leaf hanging from the tine
                lm_ = _seg_mask(W, H, (x, y + 1), (x + 0.8 * s + q['leaf_sway'], y + 3.2 * s), 0.3, 1.1 * s)
                lm2 = _seg_mask(W, H, (x + 0.8 * s + q['leaf_sway'], y + 3.2 * s), (x + 1.0 * s + q['leaf_sway'], y + 4.2 * s), 1.1 * s, 0.2)
                lm_ |= lm2
                a[lm_, :3] = PAL['ashleaf4']
                a[lm_, 3] = 255
                a[lm_ & ~np.roll(lm_, 1, 1), :3] = PAL['ashleaf5']
                a[lm_ & ~np.roll(lm_, -1, 1), :3] = PAL['ashleaf3']
                vein = _line_mask(W, H, (x, y + 1), (x + 0.9 * s + q['leaf_sway'], y + 4 * s)) & lm_
                a[vein, :3] = PAL['ashleaf3']
                continue
            for (dx_, dy_, c) in (((0, 1, 'ashleaf4'), (1, 1, 'ashleaf5'), (0, 2, 'ashleaf3')) if s > 0.7 else
                                  ((0, 1, 'ashleaf4'),)):
                px(a, x + dx_, y + dy_ + q['leaf_sway'], c)
    return a


DEER_POSE = dict(dx=0, dy=0, neck=60, head=-30, ear=150, tail=False, glow=0.0, leaf_sway=0,
                 legs=((0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0)))


def deer_all():
    """walk, graze, look (raise the head from grazing and watch), ear flick, bound away - at both scales."""
    sp = dict(species='Ashwood deer')
    for name, s in (('deer_far', 0.5), ('deer_mid', 1.6), ('deer_hero', 2.6)):
        W, H = int(round(78 * s)) + 4, int(round(80 * s)) + 4
        anchor = (int(round(W / 2 - 5 * s)), H - 2)

        def rec(anim, poses, fps, loop=True, note=None):
            record('deer', name, anim, [deer(p, s) for p in poses], fps, anchor, 'right', extra=sp, loop=loop,
                   note=note)
        # walk: lateral sequence (hind, fore on the same side, then the other side); the head nods
        N = 12
        ps = []
        for f in range(N):
            legs = []
            for off in (0.25, 0.75, 0.0, 0.5):                    # near fore, far fore, near hind, far hind
                ph = (f / N + off) % 1.0
                if ph < 0.62:
                    dx, lift, tuck = 3.5 - 7 * ph / 0.62, 0, 0
                else:
                    u = (ph - 0.62) / 0.38
                    dx, lift, tuck = -3.5 + 7 * u, 3.2 * math.sin(math.pi * u), math.sin(math.pi * u)
                legs.append((dx, lift, tuck))
            ps.append(dict(legs=tuple(legs), neck=60 + 3 * math.sin(4 * math.pi * f / N), dy=-0.4 * abs(math.sin(2 * math.pi * f / N)),
                           glow=f / N))
        rec('walk', ps, 8, note=f'move it about {round(14 * s)} px per loop')
        # graze: head down, nibbling; an ear turns, the tail flicks
        N = 16
        ps = [dict(neck=-38 + (2 if f % 4 in (1, 2) else 0), head=-95 + (5 if f % 4 in (1, 2) else 0),
                   ear=150 + (25 if f in (9, 10) else 0), tail=f in (12,), glow=f / N, leaf_sway=(f // 4) % 2,
                   legs=((1, 0, 0), (2, 0, 0), (0, 0, 0), (-1, 0, 0))) for f in range(N)]
        rec('graze', ps, 8)
        # look: the head comes up from grazing, ears up, and it watches (ends alert)
        necks = [-38, -25, -5, 20, 45, 62, 68, 70, 70, 70, 70, 70]
        heads = [-95, -80, -60, -40, -25, -15, -12, -12, -10, -10, -12, -12]
        ps = [dict(neck=n, head=h, ear=150 - 30 * min(1, i / 5), glow=i / 12, legs=((1, 0, 0), (2, 0, 0), (0, 0, 0), (-1, 0, 0)))
              for i, (n, h) in enumerate(zip(necks, heads))]
        rec('look', ps, 8, loop=False, note='one-shot: from graze to alert; continue with ear_flick')
        # ear flick: standing alert, an ear twitches round and back
        N = 10
        ps = [dict(neck=70, head=-12, ear=120 + (35 if f in (3, 4) else (15 if f == 5 else 0)), glow=f / N,
                   legs=((1, 0, 0), (2, 0, 0), (0, 0, 0), (-1, 0, 0))) for f in range(N)]
        rec('ear_flick', ps, 8)
        # bound away: gather, push, fly, land on the forelegs, swing the hind legs through; tail flag up
        keys = [(0, ((-3, 0, 0), (-2, 0, 0), (6, 0, 0), (5, 0, 0))),
                (-2, ((2, 6, 1), (1, 5, 1), (-2, 0, 0), (-3, 0, 0))),
                (-7, ((6, 6, 0.5), (5, 7, 0.5), (-6, 5, 0), (-7, 4, 0))),
                (-9, ((7, 8, 0), (6, 9, 0), (-7, 8, 0.5), (-8, 7, 0.5))),
                (-4, ((4, 0, 0), (5, 1, 0), (-4, 7, 1), (-5, 6, 1))),
                (-1, ((0, 0, 0), (1, 0, 0), (2, 5, 1), (1, 4, 1))),
                (0, ((-3, 0, 0), (-2, 1, 0.5), (5, 1, 0), (4, 0, 0)))]
        ps = [dict(dy=dy, legs=lg, neck=48, head=-5, ear=165, tail=True, glow=i / 7) for i, (dy, lg) in enumerate(keys)]
        rec('bound', ps, 12, note=f'move it about {round(22 * s)} px per loop')


def deer_test():
    record('deer', 'deer_hero', 'test', [deer(dict(neck=68, head=-12, ear=125), 2.6)], 8, (0, 0), 'right')
    record('deer', 'deer_mid', 'test', [deer(dict(neck=68, head=-12, ear=125), 1.6), deer(dict(neck=-38, head=-95), 1.6)],
           8, (0, 0), 'right')



# ================================================================ BUGS AND SMALL SPIRITS
def _loop_path(n, box, cx, cy, terms):
    """A closed flight path: a sum of sines with whole-number frequencies over n frames, so the last frame
    meets the first. terms: (ax, fx, px, ay, fy, py)."""
    pts = []
    for f in range(n):
        t = 2 * math.pi * f / n
        x = cx + sum(ax * math.sin(fx * t + px_) for ax, fx, px_, _, _, _ in terms)
        y = cy + sum(ay * math.sin(fy * t + py_) for _, _, _, ay, fy, py_ in terms)
        pts.append((int(round(x)), int(round(y))))
    return pts


def _flier(group, name, species, flap, flap_fps, n, box, terms, note, flip_with_dx=False, anchor=None, extra=None):
    """Record the flap cycle in place (with a looping path in its JSON) and the same flight baked into a box."""
    fw, fh = flap[0].shape[1], flap[0].shape[0]
    path = _loop_path(n, box, box[0] / 2, box[1] / 2, terms)
    ex = dict(species=species, path_frames=n, path_box=list(box),
              path_note='frame i of the flight uses flap frame i % flap_frames, drawn with its centre at path[i]')
    ex.update(extra or {})
    record(group, name, 'flap', flap, flap_fps, anchor or (fw // 2, fh // 2), 'up', path=path, extra=ex,
           note=note)
    frames = []
    for i, (x, y) in enumerate(path):
        a = new(*box)
        fr = flap[i % len(flap)]
        if flip_with_dx:
            dx = path[(i + 1) % n][0] - path[i - 1][0]
            if dx < 0:
                fr = flip(fr)
        x0, y0 = x - fw // 2, y - fh // 2
        sub = a[max(0, y0):y0 + fh, max(0, x0):x0 + fw]
        src_ = fr[max(0, -y0):max(0, -y0) + sub.shape[0], max(0, -x0):max(0, -x0) + sub.shape[1]]
        m = src_[..., 3] > 0
        sub[m] = src_[m]
        frames.append(a)
    record(group, name, 'fly', frames, flap_fps, (box[0] // 2, box[1] // 2), 'up',
           extra=dict(species=species, note='the flap cycle baked into a box; the last frame meets the first'))


# --- the lantern moth: ash-grey wings, a violet eye-spot on each forewing, a warm glowing abdomen
MOTH = dict(a='ash5', k='ash3', b='ash7', h='ash6', l='ash4', m='ash2', z='ash3', v='spirit1', V='spirit3',
            W='spirit5', L='lamp4', M='lamp2')
# from above: swept forewings with a zigzag band, rounded hindwings carrying the violet eye-spots, a fuzzy
# pale thorax and a long abdomen that glows like a lantern
MOTH_FLAP = [G("""
.....a...a.....
......a.a......
.hhhhhhkhhhhhh.
hhlzllhbhllzlhh
.mlllzlblzlllm.
..mmlvVbVvlmm..
...mvWVLVWvm...
....mvvLvvm....
.....mmLmm.....
.......M.......
"""), G("""
.....a...a.....
......a.a......
...hhhhkhhhh...
..hlzlhbhlzlh..
...mllzbzllm...
...mlvVbVvlm...
....vWVLVWv....
....mvvLvvm....
.....mmLmm.....
.......M.......
"""), G("""
.....a...a.....
......a.a......
......hkh......
......hbh......
......lbl......
......vbv......
.......L.......
.......L.......
.......L.......
.......M.......
"""), G("""
.....a...a.....
......a.a......
...hhhhkhhhh...
..hlzlhbhlzlh..
...mllzbzllm...
...mlvVbVvlm...
....vWVLVWv....
....mvvLvvm....
.....mmLmm.....
.......M.......
""")]


def lantern_moth():
    frames = []
    for i, g in enumerate(MOTH_FLAP):
        a = new(17, 12)
        pal = dict(MOTH)
        if i in (1, 2):
            pal['L'] = 'lamp5'                                 # the lantern pulses
        stamp(a, g, pal, 1, 1)
        frames.append(outline(a))
    _flier('bugs', 'lantern_moth', 'lantern moth', frames, 14, 48, (64, 48),
           [(18, 1, 0.0, 9, 2, 0.5), (5, 3, 1.0, 4, 5, 2.0), (2, 7, 0.3, 2, 6, 1.1)],
           note='seen from above; the abdomen glows like a little lantern')


# --- the glimmer beetle: an iridescent shell patterned with gold studs and sheen bands; tripod gait
BEETLE = dict(a='char2', h='mistberry1', H='mistberry4', p='mistberry1', P='spirit3', e='mistberry0', E='teal2',
              G='gold3', g='gold4', k='char0', s='mistberry5')
# the shell, from above: a domed pronotum with a sheen, and the wing-cases split by a dark seam, each with a
# band of iridescent sheen, two gold studs and a white glint where the light catches the dome
BEETLE_BODY = G("""
..hHh..
.pPpPp.
.ppkpp.
eEgkgEe
esekeEe
eGekeGe
eEekeEe
.eEkEe.
..eke..
""")
SHEEN = ['teal2', 'teal3', 'mistberry3', 'spirit3', 'mistberry3', 'teal3']


def glimmer_beetle():
    """Walking up (top view): tripod gait (left fore, right middle, left hind against the other three), the
    antennae feeling ahead, the iridescent band shifting colour as it moves."""
    frames = []
    for f in range(6):
        a = new(13, 14)
        ox, oy = 3, 3
        pal = dict(BEETLE)
        pal['E'] = SHEEN[f]
        pal['P'] = SHEEN[(f + 2) % 6]
        stamp(a, BEETLE_BODY, pal, ox, oy)
        a = outline(a)
        step = [0, 1, 2, 3, 2, 1][f]
        for side in (-1, 1):
            for k, row in enumerate((2, 4, 6)):
                tri = (k % 2 == 0) == (side < 0)               # which tripod this leg belongs to
                ph = step if tri else 3 - step
                dy = [-1, 0, 0, 1][ph]
                x1 = ox + (-2 if side < 0 else 8)
                px(a, x1, oy + row + dy, 'char1')
                px(a, x1 + side, oy + row + dy + (k - 1), 'char1')
        ant = [0, 0, 1, 0, 0, -1][f]
        for side, bx_ in ((-1, ox + 2), (1, ox + 4)):
            px(a, bx_ + side * 0, oy - 2, 'char1')
            px(a, bx_ + side + (ant if side < 0 else -ant), oy - 3, 'char1')
        frames.append(a)
    record('bugs', 'glimmer_beetle', 'walk', frames, 10, (6, 8), 'up', extra=dict(species='glimmer beetle'),
           note='top view, walking up; move it up about 3 px per loop')


# --- the ash wisp: a small spirit-light, a teardrop of glow with two dark eyes and a wisp of a tail
WISP = [G("""
...h...
..hVh..
.hVWVh.
.VWkWk.
.hVWVh.
..hVh..
...h...
...v...
....v..
"""), G("""
...h...
..hVh..
.hVWVh.
.VkWkV.
.hVWVh.
..hVh..
...h...
..v....
..v....
"""), G("""
..hhh..
.hVWVh.
hVWWWVh
hVkWkVh
hVWWWVh
.hVWVh.
..hVh..
...v...
....v..
"""), G("""
...h...
..hVh..
.hVWVh.
.VkWkV.
.hVWVh.
..hVh..
...h...
....v..
...v...
""")]
WISP_PAL = dict(h='spirit3', V='spirit4', W='spirit5', k='spirit0', v='spirit2')


def ash_wisp():
    frames = []
    for i, g in enumerate(WISP + [WISP[1], WISP[0]]):
        a = new(9, 11)
        stamp(a, g, WISP_PAL, 1, 1)
        frames.append(a)                                       # its own light needs no outline
    _flier('bugs', 'ash_wisp', 'ash wisp', frames, 8, 64, (72, 56),
           [(24, 1, 0.0, 6, 1, 1.4), (6, 2, 0.7, 10, 2, 0.2), (2, 5, 0.1, 2, 4, 0.9)],
           note='a drifting spirit-light; it glances about (the eyes shift) and swells as it breathes')


# --- glow-mites: a speck of a body that lights up and fades, with a soft halo of lighter tones
def _mite(state, warm):
    r = ('lamp', 'lamp2', 'lamp3', 'lamp4', 'lamp5') if warm else ('spirit', 'spirit2', 'spirit3', 'spirit4', 'spirit5')
    a = new(5, 5)
    core = {0: 'char2', 1: r[2], 2: r[3], 3: r[4], 4: r[4]}[state]
    if state >= 2:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            px(a, 2 + dx, 2 + dy, r[1] if state == 2 else r[2])
    if state == 4:
        for dx, dy in ((1, 1), (-1, -1), (1, -1), (-1, 1)):
            px(a, 2 + dx, 2 + dy, r[1])
    px(a, 2, 2, core)
    if state < 2:
        px(a, 3, 3, 'char0')                                   # dark speck with a shadow when unlit
    return a


def glow_mites():
    seq = [0, 0, 1, 2, 3, 4, 4, 3, 4, 3, 2, 1, 0, 0, 0, 0]
    for warm, name, sp in ((False, 'glowmite_violet', 'spirit glow-mite'), (True, 'glowmite_warm', 'ember glow-mite')):
        flap = [_mite(s, warm) for s in seq]
        _flier('bugs', name, sp, flap, 12, 64, (48, 40),
               [(14, 1, 0.3 if warm else 1.9, 8, 1, 2.2), (4, 3, 0.8, 5, 2, 0.4), (1.5, 7, 0.0, 1.5, 5, 1.0)],
               note='blinks: dark speck, swelling light, full glow with a soft halo, fading; 16-frame blink')
        # a little swarm: six mites drifting and blinking out of step, in one box
        n, box = 48, (56, 40)
        frames = [new(*box) for _ in range(n)]
        for k in range(6):
            pts = _loop_path(n, box, 8 + k * 8, 12 + (k % 3) * 8,
                             [(5 + k % 3, 1, k * 1.1, 4, 1 + k % 2, k * 0.7), (2, 3, k, 2, 2, k * 2.0)])
            for f, (x, y) in enumerate(pts):
                m = _mite(seq[(f * 2 // 3 + k * 5) % 16], warm)
                sub = frames[f][y - 2:y + 3, x - 2:x + 3]
                if sub.shape[:2] == (5, 5):
                    mm = m[..., 3] > 0
                    sub[mm] = m[mm]
        record('bugs', name, 'swarm', frames, 12, (box[0] // 2, box[1] // 2), 'up', extra=dict(species=sp),
               note='six mites in a 56x40 box, looping')
