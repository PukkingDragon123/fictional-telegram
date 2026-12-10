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
def record(group, creature, anim, frames, fps, anchor, facing, path=None, note=None, extra=None):
    RECORDS.append(dict(group=group, creature=creature, anim=anim, frames=[np.asarray(f, np.uint8) for f in frames],
                        fps=fps, anchor=list(anchor), facing=facing, path=path, note=note, extra=extra or {}))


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


# ================================================================ THE ASH CROW
# The star: a fat, fluffy grey crow who talks. Round as a ball; soft grey body feathers in layered bands
# (the band edges are scalloped like overlapping feather tips), a pale ash ruff with tufts hanging over the
# breast, dark glossy wings and tail with a blue-violet sheen, bright amber eyes with a catchlight, and an
# old slate beak, chipped and worn pale at the edges. He is built as a puppet: painted parts placed per pose
# (body squash, head offset and tilt, beak opening, eye state, wing state, legs), the features (eyes, beak,
# feet) drawn as hand-placed grids.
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


CROW_EYE = dict(                       # 3x3 around the eye centre; W catchlight, k pupil, g iris, l lid
    open=G("""
.g.
gkW
.kg
"""), wide=G("""
ggg
gkW
gkg
"""), half=G("""
lll
gkW
...
"""), closed=G("""
...
lll
...
"""), happy=G("""
.l.
l.l
...
"""), smug=G("""
lll
lkW
...
"""), annoyed=G("""
ll.
gkl
.kg
"""), sleepy=G("""
...
lll
.k.
"""))
CROW_EYE_PAL = dict(g='gold3', k='ink0', W='ash8', l='ash2')
# the beak, facing right, from the face: closed, a little open, open, wide (caw). u upper mandible, w its
# worn pale edge, d lower mandible, m the mouth (dark), t tongue, c a chip in the tip
CROW_BEAK = [R((0, 0, 'wwuu'), (1, 0, 'uuuuuw'), (2, 0, 'uuuuuuuw'), (3, 0, 'dddddd'), (4, 0, 'ddd')),
             R((0, 0, 'wwuu'), (1, 0, 'uuuuuw'), (2, 0, 'uuuuuuuw'), (3, 0, 'mmmm'), (4, 0, 'dddddd'), (5, 0, 'ddd')),
             R((0, 0, 'wwuu'), (1, 0, 'uuuuuw'), (2, 0, 'uuuuuuw'), (3, 0, 'mmmmm'), (4, 0, 'mtt'), (5, 0, 'dddddd'),
               (6, 0, 'ddd')),
             R((0, 1, 'ww'), (1, 0, 'wuuu'), (2, 0, 'uuuuuw'), (3, 0, 'mmuuuw'), (4, 0, 'mmmm'), (5, 0, 'mtttm'),
               (6, 0, 'mmmdd'), (7, 0, 'ddddd'), (8, 0, 'dd'))]
CROW_BEAK_DY = [0, 0, 0, -1]
# pointing down at the ground (pecking)
CROW_BEAK_DOWN = R((0, 0, 'wuu'), (1, 0, 'wuuu'), (2, 1, 'uuud'), (3, 1, 'wuud'), (4, 2, 'uud'), (5, 2, 'wud'),
                   (6, 3, 'ud'), (7, 3, 'w'))
CROW_BEAK_PAL = dict(u='ash2', w='ash4', d='ash1', m='bark0', t='bark3', c=None)

# the folded wing, hand-drawn: lesser coverts (scalloped) at the shoulder, a row of greater-covert tips,
# the secondaries with rounded tips along the lower edge, and the primaries running back to the point.
CROW_WING = R((0, 11, 'hhhhh'), (1, 8, 'hhhbbbbbh'), (2, 5, 'hhhbbbmbbmbbh'), (3, 3, 'hhbbbbmbbbmbbbm'),
              (4, 1, 'hhbbmmbmmbmmbmmm'), (5, 0, 'hbbbbbbbbbbbbbbm'), (6, 0, 'bmmdbmmdbmmdbmd'), (7, 1, 'ddmdmdmd'),
              (8, 3, 'd.d'))
CROW_WING_PAL = dict(h='gloss2', b='char2', m='char1', d='char0', k='char0')
CROW_TAIL = R((0, 5, 'hbb'), (1, 2, 'hhbbmm'), (2, 0, 'hbbmbmd'), (3, 0, 'bmdmd'), (4, 1, 'd.d'))


def _crow_leg(a, x, top, gy, near=True, step=0, lift=0):
    """A stout black leg: a 2 px shank with a lit edge, three toes forward with claws and one back."""
    lit, dk, claw = ('ash1', 'char1', 'ash3') if near else ('char2', 'char0', 'ash2')
    fy = gy - lift
    for y in range(int(top), fy):
        sx = x + (step if y > (top + fy) / 2 else 0)
        px(a, sx, y, lit)
        px(a, sx + 1, y, dk)
    sx = x + step
    if lift:                                   # tucked: toes curled under
        px(a, sx, fy, dk)
        px(a, sx + 1, fy, dk)
        px(a, sx + 2, fy, claw)
        return
    px(a, sx - 1, fy, dk)                      # the back toe
    for i in range(3):
        px(a, sx + i, fy, dk)
    px(a, sx + 3, fy, claw)


def crow(p):
    """Render one pose. p: dict - see CROW_POSE for the keys."""
    q = dict(CROW_POSE)
    q.update(p)
    W, H = q['W'], q['H']
    a = new(W, H)
    fx, gy = q['fx'], q['gy']
    sq, fl = q['squash'], q['fluff']
    rx = 11.0 + 1.4 * sq + 0.45 * q['breath'] + 0.6 * fl
    ry = 10.4 - 1.4 * sq + 0.45 * q['breath'] + 0.6 * fl
    bx = fx + q['dx']
    by = gy - 2.5 - ry + q['dy'] - q['lift']
    # legs, under the body
    if q['legs'] != 'none':
        top = int(by + ry - 3)
        st = q['step']
        _crow_leg(a, int(fx - 3), top, gy, near=False, step=-st, lift=q['leg_lift'])
    # tail
    tx, ty = int(round(bx - rx + 1)), int(round(by + ry * 0.45 + q['tail']))
    stamp(a, CROW_TAIL, CROW_WING_PAL, tx - 7, ty, )
    # body
    m, sh, th = _ell(W, H, bx, by, rx, ry, tuft=0.45 + fl, k=13, ph=q['ruffle'])
    idx = _bands(sh, th, [-0.35, -0.02, 0.3, 0.62], [1, 2, 3, 4, 5], scallop=0.2, k=16, ph=q['ruffle'])
    _paint(a, m, 'ash', idx)
    # the near leg goes over the belly fluff a little
    if q['legs'] != 'none':
        _crow_leg(a, int(fx + 1), int(by + ry - 2), gy, near=True, step=st, lift=q['leg_lift'])
    # head, with the ruff under it
    hx, hy = bx + 4.5 + q['hdx'], by - 8.0 + q['hdy']
    if not q['tuck']:
        mr, shr, thr = _ell(W, H, hx - 0.5, hy + 5.6, 7.0, 3.4, tuft=1.3, k=17, ph=0.3)
        _paint(a, mr, 'ash', _bands(shr, thr, [-0.25, 0.2], [5, 6, 7], scallop=0.3, k=20))
        mh, shh, thh = _ell(W, H, hx, hy, 6.6, 6.0, ang=q['tilt'], tuft=0.3, k=9)
        _paint(a, mh, 'ash', _bands(shh, thh, [-0.3, 0.08, 0.45], [2, 3, 4, 5], scallop=0.18, k=12))
        tx_, ty_ = int(round(hx - 1)), int(round(hy - 6))                 # a tuft of crown feathers
        px(a, tx_, ty_, 'ash4')
        px(a, tx_ + 1, ty_ - 1, 'ash4')
        px(a, tx_ - 1, ty_ + 1, 'ash5')
    # the folded wing on his side
    if q['wing'] == 'fold':
        stamp(a, CROW_WING, CROW_WING_PAL, int(round(bx - 12)), int(round(by - 2 + q['wing_dy'])))
    # face
    if not q['tuck']:
        ca, sa = math.cos(q['tilt']), math.sin(q['tilt'])
        ex, ey = hx + 2.6 * ca + 2.0 * sa, hy - 1.6 * ca + 2.6 * sa
        eye = CROW_EYE[q['eye']]
        stamp(a, eye, CROW_EYE_PAL, int(round(ex)) - 1, int(round(ey)) - 1)
        bxx, byy = hx + 5.4 * ca - 0.2 * sa, hy - 1.2 + 5.4 * sa
        if q['beak_down']:
            stamp(a, CROW_BEAK_DOWN, CROW_BEAK_PAL, int(round(bxx)) - 1, int(round(byy)))
        else:
            b = q['beak']
            stamp(a, CROW_BEAK[b], CROW_BEAK_PAL, int(round(bxx)), int(round(byy)) + CROW_BEAK_DY[b])
        px(a, int(round(bxx)) - 1, int(round(byy)) + 1, 'char2')          # nasal bristles at the beak base
        px(a, int(round(bxx)), int(round(byy)) + 1, 'char2')
    return outline(a)


CROW_POSE = dict(W=46, H=40, fx=20, gy=37, squash=0.0, fluff=0.0, breath=0.0, ruffle=0.0, dx=0, dy=0, lift=0,
                 legs='stand', step=0, leg_lift=0, tail=0, hdx=0, hdy=0, tilt=0.0, tuck=False, wing='fold',
                 wing_dy=0, eye='open', beak=0, beak_down=False)


def crow_test():
    frames = [crow({}), crow(dict(beak=2)), crow(dict(beak=3, eye='wide', squash=0.3)), crow(dict(eye='smug', tilt=0.2))]
    record('crow', 'crow', 'test', frames, 8, (20, 37), 'right')
