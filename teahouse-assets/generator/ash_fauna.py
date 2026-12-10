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
CROW_WING = R((0, 7, 'hhhh'), (1, 4, 'hhhbbbbh'), (2, 2, 'hhbbmbbmbbh'), (3, 1, 'hbbmbbmbbmbb'),
              (4, 0, 'hbbbbbbbbbbbm'), (5, 0, 'bmmdbmmdbmmd'), (6, 1, 'dmdmdmdm'), (7, 2, 'd.d.d'))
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


# open wings: arm angle (0 = forward, pi/2 = up), turn of the fan toward the trailing edge (+ for a raised
# wing, - for a lowered one), length scale, and whether we see the paler underside
CROW_FAN = dict(up=(1.72, 1, 1.0, 1), upmid=(2.2, 1, 0.95, 1), mid=(3.3, -1, 0.55, 0), downmid=(3.9, -1, 0.85, 0),
                down=(4.45, -1, 1.0, 0), lift=(1.5, 1, 0.95, 1), brake=(1.2, 1, 0.95, 1), half=(2.3, 1, 0.65, 0))


def _crow_fan(a, sx, sy, pose, near=True):
    """A spread wing as one shape: leading edge from shoulder to wrist, five primaries splayed into fingers
    (notched between), the secondaries' rounded tips along the trailing edge, back to the body. Feather lines
    run from the wrist to each notch and from the arm to each secondary notch; coverts darken the leading edge.
    Raised, it shows the paler underside of the flight feathers."""
    arm, sgn, sc, under = CROW_FAN[pose]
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
    trail = arm + sgn * 1.45                                   # the secondaries point back from the arm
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
        vane, line, cov, lead = (('ash3', 'ash1', 'char2', 'ash4') if under else ('char2', 'char0', 'char1', 'gloss3'))
    else:
        vane, line, cov, lead = 'char1', 'char0', 'char0', 'char2'
    a[m, :3] = rgb(vane)
    a[m, 3] = 255
    for nt in notches:                                         # feather lines
        l = _line_mask(W, H, P, nt) & m
        a[l, :3] = rgb(line)
    for i, sn in enumerate(snotch[1:]):
        t = 0.95 - 0.27 * (i + 1)
        base = (sx + (P[0] - sx) * t, sy + (P[1] - sy) * t)
        l = _line_mask(W, H, base, sn) & m
        a[l, :3] = rgb(line)
    cm = _poly_mask(W, H, [S, P, at(*P, arm + sgn * 1.0, 3.2), at(sx, sy, trail, 3.5)]) & m      # coverts
    a[cm, :3] = rgb(cov)
    l = _line_mask(W, H, S, P) & m
    a[l, :3] = rgb(lead)                                       # the lit leading edge
    return m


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
    wing = q['wing']
    fan = wing in CROW_FAN
    sxw, syw = bx + 1.0, by - 5.0 + q['wing_dy']
    if fan:                                                    # the far wing, behind him
        _crow_fan(a, sxw - 2, syw - 1, q['far_wing'] or wing, near=False)
    if q['legs'] == 'stand':
        top = int(by + ry - 3)
        st = q['step']
        foot = min(gy, top + 8)                                # legs reach down a little, then dangle
        _crow_leg(a, int(fx - 3), top, foot, near=False, step=-st, lift=q['leg_lift'])
    # tail
    tx, ty = int(round(bx - rx + 2)), int(round(by + ry * 0.25 + q['tail']))
    stamp(a, CROW_TAIL, CROW_WING_PAL, tx - 7, ty)
    # body
    m, sh, th = _ell(W, H, bx, by, rx, ry, tuft=0.25 + fl, k=13, ph=q['ruffle'])
    idx = _bands(sh, th, [-0.42, -0.08, 0.38, 0.7], [1, 2, 3, 4, 5], scallop=0.2, k=16, ph=q['ruffle'])
    _paint(a, m, 'ash', idx)
    for (ux, uy, c) in ((-0.97, -0.25, 'ash4'), (-0.99, 0.05, 'ash3'), (-0.6, 0.82, 'ash2'), (0.2, 1.0, 'ash2')):
        px(a, int(round(bx + ux * (rx + 0.6))), int(round(by + uy * (ry + 0.6))), c)     # fluff tufts on the rim
    for (ux, uy) in CROW_SCALLOPS:                                       # layered feather tips on the breast
        x0, y0 = int(round(bx + ux * rx)), int(round(by + uy * ry))
        for ddx, ddy in ((-1, 0), (0, 1), (1, 0)):
            if 0 <= y0 + ddy < H and 0 <= x0 + ddx < W and m[y0 + ddy, x0 + ddx]:
                a[y0 + ddy, x0 + ddx, :3] = pixel.step(tuple(a[y0 + ddy, x0 + ddx, :3]), -1)
        if 0 <= y0 < H and 0 <= x0 < W and m[y0, x0]:
            a[y0, x0, :3] = pixel.step(tuple(a[y0, x0, :3]), 1)
    if q['legs'] == 'stand':                                   # the near leg over the belly fluff
        _crow_leg(a, int(fx + 1), int(by + ry - 2), foot, near=True, step=st, lift=q['leg_lift'])
    elif q['legs'] == 'tuck':                                  # feet tucked up under the belly in flight
        for i, c in enumerate(('char1', 'char1', 'ash2')):
            px(a, int(bx - 1 + i), int(by + ry), c)
    if fan:
        _crow_fan(a, sxw, syw, wing, near=True)
    # head, with the ruff round the neck under it
    hx, hy = bx + 3.6 + q['hdx'], by - 6.6 + q['hdy']
    face = q['face']
    if q['tuck']:                                              # asleep: head sunk into the ruff, beak in the back
        hx, hy = bx + 2.0, by - 4.8
    rux = hx + 1.0 * face - 0.5 * q['hdx'] * (q['beak_down'] and face > 0)
    ruy = hy + 4.8 - 0.55 * q['hdy'] * (q['beak_down'] and face > 0)
    if q['beak_down'] and face < 0:                            # preening: the ruff stays round the neck
        rux, ruy = hx + 4.0, hy + 4.0
    mr, shr, thr = _ell(W, H, rux, ruy, 6.6 + fl, 4.0 + 0.5 * fl, tuft=1.3, k=17, ph=0.3)
    yy, xx = np.mgrid[0:H, 0:W]
    rel = (xx + 0.5 - (hx - 1.5 * face)) / 6.6 * face
    ridx = np.where(rel < 0.25, 7, np.where(rel < 0.85, 6, 5))
    ridx = np.where((yy + 0.5) > hy + 6.9, ridx - 1, ridx)               # the hanging tips in shadow
    _paint(a, mr, 'ash', ridx)
    if wing == 'fold' and face < 0:                            # preening: the wing lies under the turned head
        stamp(a, CROW_WING, CROW_WING_PAL, int(round(bx - 10)), int(round(by - 3 + q['wing_dy'])))
    mh, shh, thh = _ell(W, H, hx, hy, 6.5, 5.9, ang=q['tilt'], tuft=0.2, k=9)
    _paint(a, mh, 'ash', _bands(shh, thh, [-0.3, 0.12, 0.5], [1, 2, 3, 4], scallop=0.16, k=12))
    tx_, ty_ = int(round(hx - 1)), int(round(hy - 6))                     # a tuft of crown feathers
    if not q['tuck']:
        px(a, tx_, ty_, 'ash3')
        px(a, tx_ + 1, ty_ - 1, 'ash3')
        px(a, tx_ - 1, ty_ + 1, 'ash4')
    # the folded wing on his side
    if wing == 'fold' and face > 0:
        stamp(a, CROW_WING, CROW_WING_PAL, int(round(bx - 10)), int(round(by - 3 + q['wing_dy'])))
    # face
    if q['tuck']:
        for i in range(3):
            px(a, int(round(hx + 1 + i)), int(round(hy - 0.5)) + (i == 1), 'ash1')    # the closed eye
        stamp(a, R((0, 0, 'wuu'), (1, 1, 'dd')), CROW_BEAK_PAL, int(round(bx - 5)), int(round(by - 7)), flip=True)
    else:
        ca, sa = math.cos(q['tilt']), math.sin(q['tilt'])
        ex, ey = hx + face * (2.6 * ca + 2.0 * sa), hy - 1.6 * ca + 2.6 * sa * face
        stamp(a, CROW_EYE[q['eye']], CROW_EYE_PAL, int(round(ex)) - 1, int(round(ey)) - 1, flip=face < 0)
        bxx, byy = hx + face * (5.4 * ca - 0.2 * sa), hy - 1.2 + 5.4 * sa * face
        if q['beak_down']:
            bt = CROW_BEAK_DOWN
            bw = len(bt[0])
            stamp(a, bt, CROW_BEAK_PAL, int(round(bxx)) - 1 if face > 0 else int(round(bxx)) - bw + 2,
                  int(round(byy)), flip=face < 0)
        else:
            b = q['beak']
            bt = CROW_BEAK[b]
            bw = max(len(r) for r in bt)
            stamp(a, bt, CROW_BEAK_PAL, int(round(bxx)) if face > 0 else int(round(bxx)) - bw + 1,
                  int(round(byy)) + CROW_BEAK_DY[b], flip=face < 0)
        bb = int(round(bxx)) - (1 if face > 0 else -1)
        px(a, bb, int(round(byy)) + 1, 'char2')                            # nasal bristles at the beak base
        px(a, int(round(bxx)), int(round(byy)) + 1, 'char2')
    return outline(a)


CROW_SCALLOPS = [(0.55, 0.15), (0.8, 0.2), (0.4, 0.42), (0.68, 0.45), (0.2, 0.62), (0.5, 0.68), (0.78, 0.62),
                 (0.3, 0.85), (0.6, 0.86)]
CROW_POSE = dict(W=48, H=46, fx=21, gy=43, squash=0.0, fluff=0.0, breath=0.0, ruffle=0.0, dx=0, dy=0, lift=0,
                 legs='stand', step=0, leg_lift=0, tail=0, hdx=0, hdy=0, tilt=0.0, tuck=False, wing='fold',
                 far_wing=None, wing_dy=0, eye='open', beak=0, beak_down=False, face=1)
CROW_ANCHOR = (21, 43)


def _seq(name, poses, fps, **kw):
    record('crow', 'crow', name, [crow(p) for p in poses], fps, kw.pop('anchor', CROW_ANCHOR),
           kw.pop('facing', 'right'), extra=dict(species='ash crow (talking)'), **kw)


def crow_all():
    """Every animation of the ash crow (scene scale, facing right; mirror for left except where both are given)."""
    sin = lambda f, n, k=1: math.sin(2 * math.pi * k * f / n)
    # idle: two slow breaths, a blink, then a fluff-up shake of the feathers
    n = 24
    eyes = {9: 'half', 10: 'closed', 11: 'half'}
    ps = []
    for f in range(n):
        fl = {16: 0.5, 17: 1.0, 18: 0.9, 19: 0.5, 20: 0.2}.get(f, 0.0)
        ps.append(dict(breath=0.5 + 0.5 * sin(f, n, 2), eye=eyes.get(f, 'open'), fluff=fl,
                       ruffle=0.35 * (f in (17, 19)), tail=-1 if f in (18,) else 0, hdy=1 if f in (17, 18) else 0))
    _seq('idle', ps, 8)
    # talk: syllables - the beak opens and shuts in uneven beats, the head bobs on the stressed ones
    beak = [0, 1, 2, 1, 0, 2, 3, 2, 1, 0, 1, 2, 2, 1, 0, 0]
    bob = [0, 0, -1, -1, 0, 0, -1, -1, 0, 0, 0, -1, 0, 0, 0, 0]
    ps = [dict(beak=beak[f], hdy=bob[f], hdx=1 if beak[f] == 3 else 0, breath=0.5 + 0.5 * sin(f, 16),
               eye='half' if f == 14 else 'open') for f in range(16)]
    _seq('talk', ps, 12)
    # expressions, each a short loop
    ps = [dict(eye='smug', tilt=-0.12, hdy=-1, breath=1.0, fluff=0.2, beak=1 if f in (4, 5) else 0,
               tail=-1 if f in (4, 5) else 0) for f in range(8)]
    _seq('smug', ps, 8)
    ps = [dict(eye='wide', squash=-0.25, fluff=0.8 + 0.2 * (f % 2), hdy=-1, beak=1 if f > 1 else 2, dy=-1 if f < 2 else 0)
          for f in range(8)]
    _seq('surprised', ps, 8)
    ps = [dict(eye='happy', beak=[3, 2, 3, 1, 3, 2, 3, 1][f], tilt=-0.15, hdy=-1 + (f % 2), dy=f % 2,
               squash=0.15 * (f % 2), fluff=0.3) for f in range(8)]
    _seq('laugh', ps, 10)
    ps = [dict(eye='annoyed', hdy=1, squash=0.15, fluff=0.4, beak=1 if f in (3,) else 0, tail=-1 if f in (5, 6) else 0)
          for f in range(8)]
    _seq('annoyed', ps, 8)
    ps = [dict(eye=['sleepy', 'sleepy', 'sleepy', 'closed', 'closed', 'closed', 'half', 'sleepy'][f],
               hdy=[1, 1, 1, 2, 2, 2, 1, 1][f], fluff=0.5, breath=0.5 + 0.5 * sin(f, 8)) for f in range(8)]
    _seq('sleepy', ps, 6)
    # head tilt: a curious tilt one way, hold, and back
    tl = [0, 0.15, 0.28, 0.32, 0.32, 0.32, 0.25, 0.1, 0, 0, 0, 0]
    _seq('head_tilt', [dict(tilt=t, hdy=-1 if t > 0.2 else 0) for t in tl], 8)
    # hop: crouch, spring, tuck, land and settle (in place: move him ~8 px over the loop); both directions
    hop = [dict(squash=0.3, dy=1), dict(squash=-0.25, lift=2), dict(lift=5, legs='tuck', wing='half'),
           dict(lift=6, legs='tuck', wing='half'), dict(lift=4, legs='tuck', wing='fold'), dict(lift=1, squash=-0.1),
           dict(squash=0.35, dy=1), dict(squash=0.1)]
    _seq('hop_right', hop, 10, note='move him about 8 px right over the loop')
    rec = RECORDS[-1]
    record('crow', 'crow', 'hop_left', [flip(f) for f in rec['frames']], 10, (48 - 1 - CROW_ANCHOR[0], CROW_ANCHOR[1]),
           'left', note='move him about 8 px left over the loop', extra=dict(species='ash crow (talking)'))
    # walk: a waddle, rocking side to side, short steps
    st = [1, 1, 0, -1, -1, -1, 0, 1]
    ps = [dict(step=st[f], leg_lift=1 if f in (2, 6) else 0, dx=[0, 1, 1, 0, 0, -1, -1, 0][f] * 0, dy=[0, -1, 0, 0, 0, -1, 0, 0][f],
               tilt=[0.06, 0.08, 0.06, 0, -0.06, -0.08, -0.06, 0][f], tail=[0, 0, 1, 1, 0, 0, 1, 1][f]) for f in range(8)]
    _seq('walk', ps, 10, note='move him about 6 px per loop')
    # stretch: wings up over the back, two slow flaps, folded away; the feathers fluff
    wings = ['fold', 'half', 'lift', 'lift', 'lift', 'up', 'mid', 'downmid', 'up', 'mid', 'downmid', 'half', 'fold', 'fold']
    ps = [dict(wing=w, squash=-0.2 if w in ('lift', 'up') else 0, fluff=0.6 if f in (12, 13) else 0.2,
               hdy=-1 if w == 'lift' else 0, ruffle=0.3 * (f == 13)) for f, w in enumerate(wings)]
    _seq('stretch', ps, 10)
    # peck at the ground: tip forward, two jabs, up again
    keys = [0, 1, 2, 3, 2, 3, 2, 1, 0, 0]
    ps = []
    for f, k in enumerate(keys):
        if k == 0:
            ps.append(dict())
        elif k == 1:
            ps.append(dict(dx=1, dy=1, hdx=2, hdy=4, tail=-2))
        else:
            ps.append(dict(dx=2, dy=2, hdx=4, hdy=8 + (k == 3), beak_down=True, tail=-3, eye='open'))
    _seq('peck', ps, 10)
    # preen: head turned back into the wing, nibbling, a shake
    ps = [dict()] + [dict(face=-1, hdx=-5, hdy=1 + (f % 2), beak_down=True, wing_dy=-1, fluff=0.4, eye='half')
                     for f in range(8)] + [dict(fluff=0.8, ruffle=0.3), dict(fluff=0.3)]
    _seq('preen', ps, 8)
    # caw: draw up, then the big call - beak wide, body squashed down, feathers out
    ps = [dict(), dict(squash=-0.2, hdy=-1), dict(squash=-0.3, hdy=-2, beak=1),
          dict(squash=0.4, dy=1, hdx=2, hdy=0, beak=3, eye='wide', fluff=0.8, tail=-2),
          dict(squash=0.45, dy=1, hdx=2, hdy=0, beak=3, eye='wide', fluff=0.9, tail=-2),
          dict(squash=0.35, dy=1, hdx=2, hdy=0, beak=3, eye='wide', fluff=0.8, tail=-1),
          dict(squash=0.1, hdx=1, beak=2, fluff=0.4), dict(beak=1, fluff=0.2), dict(), dict()]
    _seq('caw', ps, 10)
    # sleep: a round puffball, head tucked, slow breathing
    ps = [dict(tuck=True, fluff=1.0, legs='none', dy=2, breath=0.5 + 0.5 * sin(f, 16)) for f in range(16)]
    _seq('sleep', ps, 6)
    # flight: in a taller frame; anchor = the ground under him for take off / land, his body centre for fly
    FW, FH, FX, FG = 60, 64, 26, 61
    base = dict(W=FW, H=FH, fx=FX, gy=FG)
    cyc = ['up', 'upmid', 'mid', 'downmid', 'down', 'downmid', 'mid', 'upmid']
    ps = []
    for f, w in enumerate(cyc):
        d = dict(base, wing=w, legs='tuck', lift=18 + (1 if w in ('down', 'downmid') else 0), hdx=1, hdy=1, tail=-1)
        ps.append(d)
    _seq('fly', ps, 12, anchor=(FX, FG - 18 - 13), note='flight loop in place; anchor = the body centre')
    take = [dict(squash=0.35, dy=1), dict(squash=-0.3, lift=3, wing='lift'), dict(lift=6, wing='down', legs='tuck'),
            dict(lift=9, wing='up', legs='tuck'), dict(lift=12, wing='mid', legs='tuck'), dict(lift=14, wing='down', legs='tuck'),
            dict(lift=16, wing='up', legs='tuck'), dict(lift=17, wing='mid', legs='tuck'), dict(lift=18, wing='downmid', legs='tuck')]
    _seq('takeoff', [dict(base, **d) for d in take], 12, anchor=(FX, FG),
         note='rises 18 px in the frame and ends where the fly loop holds him')
    land = [dict(lift=18, wing='up', legs='tuck'), dict(lift=15, wing='brake', legs='tuck'), dict(lift=11, wing='brake'),
            dict(lift=7, wing='brake'), dict(lift=3, wing='lift'), dict(squash=0.4, dy=1, wing='half'),
            dict(squash=0.2, wing='half', fluff=0.5), dict(fluff=0.3), dict()]
    _seq('land', [dict(base, **d) for d in land], 12, anchor=(FX, FG), note='starts at the fly loop height')


# ---------------------------------------------------------------- the crow's dialogue portrait (128 px)
def _scallop_rows(a, mask, cx, cy, rx, ry, rows, spacing, size, ang0, ang1, dark=-1, lit=1, litmask=None):
    """Layered feathers: rows of feather tips along rings of an ellipse. Each tip is a small downward arc
    one tone darker, with a lighter pixel on its crown where the light falls."""
    H, W = mask.shape
    for k, rr in enumerate(rows):
        circ = math.pi * (rx + ry) * rr
        n = max(3, int(circ * (ang1 - ang0) / (2 * math.pi) / spacing))
        for j in range(n + 1):
            t = ang0 + (ang1 - ang0) * (j + 0.5 * (k % 2)) / max(1, n)
            x0, y0 = cx + rx * rr * math.cos(t), cy + ry * rr * math.sin(t)
            for q in range(-size, size + 1):
                yy = int(round(y0 + size * 0.55 * (1 - (q / size) ** 2)))
                xx = int(round(x0 + q))
                if 0 <= yy < H and 0 <= xx < W and mask[yy, xx]:
                    a[yy, xx, :3] = pixel.step(tuple(a[yy, xx, :3]), dark)
            xx, yy = int(round(x0 - size * 0.4)), int(round(y0 - 1))
            if 0 <= yy < H and 0 <= xx < W and mask[yy, xx] and (litmask is None or litmask[yy, xx]):
                a[yy, xx, :3] = pixel.step(tuple(a[yy, xx, :3]), lit)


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


HEAD_TUFTS = [(-150, 4, 3), (-128, 5, 3), (-112, 7, 3), (-100, 6, 2.5), (-88, 5, 2), (-170, 4, 3), (170, 3, 3),
              (150, 4, 3), (-62, 3, 2)]
RUFF_TUFTS = [(178, 5, 3), (160, 7, 3.5), (142, 8, 3.5), (124, 9, 4), (106, 8, 3.5), (90, 9, 4), (74, 7, 3.5),
              (58, 8, 3.5), (40, 6, 3), (22, 5, 3), (8, 4, 3), (-170, 4, 3)]
BODY_TUFTS = [(-160, 5, 3), (-140, 4, 3), (-120, 3, 3), (180, 4, 3)]


# expressions: eye lid (0 open .. 1 shut; 'happy' = closed upward arcs), brow (raise in px, tilt toward the
# beak in px), pupil size, head tilt (px the head drops at the beak side), fluff
PORTRAIT_EXPR = dict(
    neutral=dict(lid=0.15, low=0.0, brow=(0, 0), pupil=4.2, fluff=0.0),
    smug=dict(lid=0.5, low=0.25, brow=(1, -3), pupil=3.6, fluff=0.3),
    surprised=dict(lid=0.0, low=0.0, brow=(6, 2), pupil=2.8, fluff=1.0),
    laugh=dict(lid='happy', low=0.0, brow=(3, 0), pupil=4.0, fluff=0.4),
    annoyed=dict(lid=0.42, low=0.18, brow=(-3, 5), pupil=3.4, fluff=0.5),
    sleepy=dict(lid=0.68, low=0.1, brow=(-2, -2), pupil=4.0, fluff=0.2),
)


def crow_portrait(expr='neutral', beak=0.0, blink=False, breath=0.0):
    E = PORTRAIT_EXPR[expr]
    W = H = 128
    a = new(W, H)
    yy, xx = np.mgrid[0:H, 0:W]
    fl = E['fluff']
    # body and the folded wing at the bottom of the bust
    mb, sb, tb = _ell(W, H, 58, 112 - breath, 54 + 2 * fl, 42 + 2 * fl)
    mb |= _tufts(W, H, 58, 112 - breath, 54 + 2 * fl, 42 + 2 * fl, BODY_TUFTS)
    _paint(a, mb, 'ash', _bands(sb, tb, [-0.4, -0.05, 0.3, 0.62], [1, 2, 3, 4, 5], scallop=0.07, k=24))
    _scallop_rows(a, mb, 58, 112, 54, 42, [0.62, 0.74, 0.86], 9, 3, -2.9, -0.4)
    mw, sw, tw = _ell(W, H, 26, 116, 30, 20, ang=-0.35)
    mw &= mb | _ell(W, H, 26, 116, 31, 21, ang=-0.35)[0]
    _paint(a, mw, 'char', _bands(sw, tw, [-0.1, 0.35], [0, 1, 2], scallop=0.05, k=22))
    inner = _ell(W, H, 26, 117, 30, 20, ang=-0.35)[0]
    sheen = mw & ~inner & (sw > 0.2)                           # a thin blue-violet sheen along the top edge
    a[sheen, :3] = PAL['gloss2']
    for k in range(5):                                         # covert rows and the long flight feathers
        _scallop_rows(a, mw, 26, 116, 30, 20, [0.35 + 0.13 * k], 8, 3, -3.1, -1.2, dark=-1, lit=1)
    # the ruff: a pale fluffy collar, tufts hanging over the breast
    mr, sr, tr = _ell(W, H, 66, 86 - 0.5 * breath, 44 + 3 * fl, 19 + 2 * fl)
    mr |= _tufts(W, H, 66, 86 - 0.5 * breath, 44 + 3 * fl, 19 + 2 * fl,
                 [(t[0], t[1] * (1 + 0.4 * fl), t[2]) for t in RUFF_TUFTS])
    _paint(a, mr, 'ash', _bands(sr, tr, [-0.35, 0.0, 0.35], [4, 5, 6, 7], scallop=0.08, k=20))
    _scallop_rows(a, mr, 66, 86, 44, 19, [0.55, 0.75, 0.92], 8, 3, 0.2, 2.9, dark=-1, lit=1)
    # the head
    tilt = 0.0
    hx, hy = 66, 54
    mh, sh, th = _ell(W, H, hx, hy, 36 + fl, 33 + fl)
    mh |= _tufts(W, H, hx, hy, 36 + fl, 33 + fl, [(t[0], t[1] * (1 + 0.5 * fl), t[2]) for t in HEAD_TUFTS])
    _paint(a, mh, 'ash', _bands(sh, th, [-0.35, 0.0, 0.32, 0.62], [1, 2, 3, 4, 5], scallop=0.06, k=18))
    _scallop_rows(a, mh, hx - 4, hy + 2, 34, 31, [0.55, 0.7, 0.85], 7, 2, -3.0, -1.3, dark=-1, lit=1)   # crown
    _scallop_rows(a, mh, hx, hy, 34, 31, [0.6, 0.78], 6, 2, 1.7, 2.9, dark=-1, lit=0)                  # cheek
    for (x, y) in ((58, 21), (62, 19), (66, 20)):                # crown feathers sticking up
        for d in range(4):
            px(a, x - d // 2, y - d, 'ash4' if d < 3 else 'ash5')
    # the eye: dark ring, amber iris, pupil, two catchlights
    ex, ey, er = 88, 46, 8.5
    d = np.hypot(xx + 0.5 - ex, yy + 0.5 - ey)
    ring = d <= er + 1.6
    a[ring, :3] = PAL['ash1']
    a[ring, 3] = 255
    iris = d <= er
    ang = np.arctan2(yy + 0.5 - ey, xx + 0.5 - ex)
    a[iris, :3] = PAL['gold3']
    a[iris & (np.sin(ang) > 0.35), :3] = PAL['gold2']                    # lower iris in the lid's shadow
    a[iris & (d > er - 1.6) & (np.sin(ang) > -0.2), :3] = PAL['gold1']   # the iris rim
    a[iris & (d < er - 2.5) & (np.sin(ang) < -0.3) & (np.cos(ang) < 0.3), :3] = PAL['gold4']
    pup = d <= E['pupil']
    a[pup, :3] = PAL['ink0']
    for (cx_, cy_, r_) in ((ex - 3.2, ey - 3.2, 2.2), (ex + 3.0, ey + 2.6, 0.9)):
        cl = np.hypot(xx + 0.5 - cx_, yy + 0.5 - cy_) <= r_
        a[cl & ring, :3] = PAL['ash8']
    lid = 1.0 if blink else E['lid']
    head_col = lambda m: _bands(sh, th, [-0.35, 0.0, 0.32, 0.62], [1, 2, 3, 4, 5], scallop=0.06, k=18)
    if lid == 'happy':                                         # closed in smiling arcs
        cover = ring
        hc = head_col(None)
        a[cover, :3] = np.array(pixel.RAMPS['ash'], np.uint8)[hc[cover]]
        arc = (np.abs(d - er * 0.9) < 0.9) & (yy + 0.5 < ey + 1)
        a[arc, :3] = PAL['ash0']
    else:
        top = ey - er - 1.6 + (2 * er + 3.2) * lid
        bot = ey + er + 1.6 - (2 * er + 3.2) * E['low']
        cover = ring & ((yy + 0.5 < top) | (yy + 0.5 > bot))
        hc = head_col(None)
        a[cover, :3] = np.array(pixel.RAMPS['ash'], np.uint8)[np.clip(hc[cover] + 1, 0, 8)]
        if lid > 0.05:
            edge = ring & (np.abs(yy + 0.5 - top) < 1.0)
            a[edge, :3] = PAL['ash0']
            sh_ = ring & (yy + 0.5 >= top + 1) & (yy + 0.5 < top + 2.2) & ~cover
            a[sh_ & iris, :3] = PAL['gold1']                   # the lid's shadow on the iris
        if E['low'] > 0:
            edge = ring & (np.abs(yy + 0.5 - bot) < 0.9)
            a[edge, :3] = PAL['ash2']
    # the brow: a ridge of darker feathers over the eye, raised or knitted by the expression
    br, bt = E['brow']
    for i in range(16):
        u = i / 15.0
        x = ex - 11 + 22 * u
        y = ey - er - 4.5 - br - 3.5 * math.sin(math.pi * u) + bt * (u - 0.5) * 1.4
        for t in range(3):
            c = 'ash1' if t == 0 else ('ash2' if t == 1 else 'ash3')
            px(a, x, y + t, c)
    # the beak: upper mandible with a lit ridge and worn pale cutting edge and a chipped tip; the lower
    # mandible hinges open for speech
    op = beak * 11.0
    up = [(96, 44), (106, 47), (117, 52), (125, 58), (127, 62), (124, 64), (112, 62), (100, 63), (95, 62)]
    lo = [(97, 63), (112, 63 + op * 0.55), (122, 65 + op), (120, 67 + op), (110, 68 + op * 0.7), (99, 70)]
    if op > 0.5:                                              # the mouth inside
        mm = _poly_mask(W, H, [(97, 62), (124, 63), (122, 65 + op), (99, 69)])
        a[mm, :3] = PAL['bark0']
        a[mm, 3] = 255
        tg = _poly_mask(W, H, [(100, 66), (110, 65 + op * 0.5), (112, 66 + op * 0.6), (101, 69)])
        a[tg & mm, :3] = PAL['bark2']
    ml = _poly_mask(W, H, lo)
    a[ml, :3] = PAL['ash1']
    a[ml, 3] = 255
    a[ml & (yy + 0.5 < 65 + op * 0.6), :3] = PAL['ash2']
    mu = _poly_mask(W, H, up)
    a[mu, :3] = PAL['ash2']
    a[mu, 3] = 255
    a[mu & (yy + 0.5 > 58) & (xx > 100), :3] = PAL['ash1']                # the underside in shadow
    ridge = _line_mask(W, H, (97, 46), (117, 53)) | _line_mask(W, H, (117, 53), (125, 59))
    a[ridge & mu, :3] = PAL['ash4']
    a[_line_mask(W, H, (100, 49), (113, 53)) & mu, :3] = PAL['ash3']
    wear = _line_mask(W, H, (102, 62), (123, 63)) & mu
    a[wear, :3] = PAL['ash5']                                  # worn pale cutting edge
    for (x, y) in ((125, 61), (126, 61), (108, 61), (109, 61)):
        a[y, x, 3] = 0                                         # chips in the edge
    a[_line_mask(W, H, (105, 49), (107, 50)), :3] = PAL['ash1']           # the nostril
    for i in range(9):                                         # nasal bristles over the beak base
        x0, y0 = 92 + i, 46 + (i % 3) * 3
        for t in range(6):
            px(a, x0 + t, y0 + t // 3, 'char2' if t < 4 else 'ash1')
    a = outline(a)
    return a


def crow_portraits():
    """The dialogue portrait (128 x 128): for each expression a talk loop (beak shut, half, open, half, shut,
    shut with a blink), and a quiet idle with breathing and a blink."""
    for expr in PORTRAIT_EXPR:
        beaks = [0.0, 0.5, 1.0, 0.5, 0.0, 0.0]
        frames = [crow_portrait(expr, beak=b, blink=(i == 5 and expr not in ('laugh',))) for i, b in enumerate(beaks)]
        record('crow', 'crow_portrait', 'talk_' + expr, frames, 8, (64, 127), 'right',
               extra=dict(species='ash crow (talking)'), note='dialogue portrait; anchor = bottom centre')
    frames = [crow_portrait('neutral', breath=b, blink=(i == 6)) for i, b in enumerate([0, 0.5, 1, 1, 0.5, 0, 0, 0])]
    record('crow', 'crow_portrait', 'idle', frames, 6, (64, 127), 'right', extra=dict(species='ash crow (talking)'))


def crow_test():
    frames = []
    for pose in ('up', 'upmid', 'mid', 'downmid', 'down', 'lift', 'brake'):
        a = new(46, 40)
        _crow_fan(a, 20, 18, pose)
        frames.append(outline(a))
    record('crow', 'crow', 'test', frames, 8, (20, 37), 'right')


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


def _deer_leg(a, hip, knee, ank, hoof, s, near, lift_hoof=False):
    W, H = a.shape[1], a.shape[0]
    th = max(0.62, 1.0 * s)
    cols = ('ash4', 'ash4', 'ash3', 'char1') if near else ('ash2', 'ash2', 'ash1', 'char0')
    m1 = _seg_mask(W, H, hip, knee, th * 1.35, th * 0.9)
    m2 = _seg_mask(W, H, knee, ank, th * 0.8, th * 0.55)
    m3 = _seg_mask(W, H, ank, hoof, th * 0.65, th * 0.7)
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
    W, H = int(round(76 * s)) + 2, int(round(64 * s)) + 2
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
    # dapples: pale spots in rows along the flank
    for (u, v) in (DEER_DAPPLES if s > 0.7 else DEER_DAPPLES[::2]):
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
    if s > 0.7:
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
        mm = _seg_mask(W, H, base, end, thick * 0.9 + 0.2, 0.45)
        a[mm, :3] = PAL['ash6' if par < 1 else 'ash5']
        a[mm, 3] = 255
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
    for (bi, t) in DEER_LEAVES:
        if bi < len(pts):
            par = DEER_ANTLER[bi][0]
            base = burr if par < 0 else pts[par]
            x = int(round(base[0] + (pts[bi][0] - base[0]) * t))
            y = int(round(base[1] + (pts[bi][1] - base[1]) * t))
            for (dx_, dy_, c) in (((0, 1, 'ashleaf4'), (1, 1, 'ashleaf5'), (0, 2, 'ashleaf3')) if s > 0.7 else
                                  ((0, 1, 'ashleaf4'),)):
                px(a, x + dx_, y + dy_ + q['leaf_sway'], c)
    return a


DEER_POSE = dict(dx=0, dy=0, neck=60, head=-30, ear=150, tail=False, glow=0.0, leaf_sway=0,
                 legs=((0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0)))


def deer_all():
    """walk, graze, look (raise the head from grazing and watch), ear flick, bound away - at both scales."""
    sp = dict(species='Ashwood deer')
    for name, s in (('deer', 1.0), ('deer_far', 0.5)):
        W, H = int(round(76 * s)) + 2, int(round(64 * s)) + 2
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
        rec('walk', ps, 8, note='move it about 14 px (mid) / 7 px (far) per loop')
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
        rec('bound', ps, 12, note='move it about 22 px (mid) / 11 px (far) per loop')


def deer_test():
    frames = [deer({}, 1.0), deer(dict(neck=-40, head=-95, ear=170), 1.0)]
    record('deer', 'deer', 'test', frames, 8, (0, 0), 'right')
    record('deer', 'deer_far', 'test', [deer({}, 0.5), deer(dict(neck=-40, head=-95, ear=170), 0.5)], 8, (0, 0), 'right')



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
MOTH = dict(a='ash4', k='ash2', b='ash7', h='ash5', l='ash4', m='ash3', v='spirit1', V='spirit3', W='spirit5',
            L='lamp4', M='lamp2')
MOTH_FLAP = [G("""
.a.......a.
..a.....a..
.hhhhkhhhh.
hhvvhbhvvhh
hvVWvbvWVvh
mhvvhbhvvhm
.mmllLllmm.
..mm.M.mm..
"""), G("""
..a.....a..
...a...a...
..hhhkhhh..
.hvvhbhvvh.
.vVWvbvWVv.
.mvvhbhvvm.
..mllLllm..
...m.M.m...
"""), G("""
...a...a...
....a.a....
....hkh....
....hbh....
....vbv....
....mbm....
.....L.....
.....M.....
"""), G("""
..a.....a..
...a...a...
..hhhkhhh..
.hvvhbhvvh.
.vVWvbvWVv.
.mvvhbhvvm.
..mllLllm..
...m.M.m...
""")]


def lantern_moth():
    frames = []
    for i, g in enumerate(MOTH_FLAP):
        a = new(13, 10)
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
              G='gold3', g='gold4', k='char0', l='char1')
BEETLE_BODY = G("""
...hHh...
..pPpPp..
..ppkpp..
.eEgkgEe.
.eEekeEe.
.eGekeGe.
.eEekeEe.
..eEkEe..
...eke...
""")
BEETLE_LEGS = [R((2, 1, 'l'), (1, 0, 'l'), (2, 7, 'l'), (3, 8, 'l'), (4, 0, 'l'), (5, 0, 'l'), (4, 8, 'l'),
                 (5, 9, 'l'), (7, 1, 'l'), (8, 0, 'l'), (7, 7, 'l'), (8, 8, 'l')),
               R((2, 1, 'l'), (3, 0, 'l'), (2, 7, 'l'), (1, 8, 'l'), (4, 0, 'l'), (3, 0, 'l'), (4, 8, 'l'),
                 (5, 8, 'l'), (7, 1, 'l'), (6, 0, 'l'), (7, 7, 'l'), (8, 8, 'l'))]
SHEEN = ['teal2', 'teal3', 'mistberry3', 'spirit3', 'mistberry3', 'teal3']


def glimmer_beetle():
    """Walking up (top view): tripod gait in two steps with the in-betweens, antennae feeling ahead, the
    iridescent bands shifting colour as it moves."""
    frames = []
    legs_a = [(-1, 2, 'fwd'), (1, 4, 'back'), (-1, 7, 'fwd'), (1, 2, 'back'), (-1, 4, 'back'), (1, 7, 'back')]
    for f in range(6):
        a = new(13, 15)
        ox, oy = 2, 3
        pal = dict(BEETLE)
        pal['E'] = SHEEN[f]
        pal['P'] = SHEEN[(f + 2) % 6]
        # legs: tripod L1 R2 L3 against R1 L2 R3, each reaching forward then sweeping back
        step = [0, 1, 2, 3, 2, 1][f]
        for side in (-1, 1):
            for k, row in enumerate((2, 4, 7)):
                tri = (k % 2 == 0) == (side < 0)               # which tripod this leg belongs to
                ph = step if tri else 3 - step
                dy = [-1, 0, 0, 1][ph]
                x0 = ox + (1 if side < 0 else 7)
                x1 = x0 + side
                x2 = x1 + side
                px(a, x1, oy + row + dy, 'char1')
                px(a, x2, oy + row + dy + (1 if k == 2 else (-1 if k == 0 else 0)), 'char1')
        stamp(a, BEETLE_BODY, pal, ox, oy)
        ant = [(0, 0), (0, 0), (1, 0), (0, 0), (0, 0), (-1, 0)][f]
        for side, bx_ in ((-1, ox + 3), (1, ox + 5)):
            px(a, bx_ + side, oy - 1, 'char2')
            px(a, bx_ + 2 * side + (ant[0] if side < 0 else -ant[0]), oy - 2, 'char2')
        frames.append(outline(a))
    record('bugs', 'glimmer_beetle', 'walk', frames, 10, (6, 9), 'up', extra=dict(species='glimmer beetle'),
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
