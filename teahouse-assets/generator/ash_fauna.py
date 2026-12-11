"""The Ashwood Forest's creatures: the talking crow, the Ashwood deer, the ember-newt on the wall, and the
small fantasy critters and spirit-bugs of the dead forest.

How they are drawn. Nothing is resampled; 1 art pixel = 1 screen pixel. Every colour comes from the pack's
ramps plus ash_palette's Ashwood ramps (greys and violets), light from the upper left, and every frame of a
creature gets ash_palette.selout() (a selective outline: each edge takes the colour of the part it touches,
darker). Small creatures are hand-placed pixel grids (one string grid per pose or part); the bigger ones are
painted in clustered tones per part with designed patterns (feather tiers, covert scales, hair strokes laid
along the coat), never with noise.

    crow        the far view, side on (~50 px), drawn by hand over orthographic renders of the approved 3D
                model (teahouse-assets/crow3d): the puffed ball body, collar ruff in tufts, covert scale rows,
                primaries and the long tail; bead eyes, thick dark beak, the carved ashwood pipe with its
                violet ember and smoke. idle, talk, talk_pipe, smoke_ring, smug, surprised, laugh, annoyed,
                sleepy, head_tilt, hop_right, hop_left, walk, stretch, peck, preen, caw, sleep, fly, takeoff, land
    crow_close  the close-up facing you (160 x 160, perched), matched to the 3D model's front view: the ruff in
                overlapping tiers of hand-shaped feathers with a violet-blue sheen, covert rows and primary tips
                at the sides, soft dark belly, bead eyes, the beak, the pipe. idle, talk_<expression> for
                neutral / smug / surprised / laugh / annoyed / sleepy, smoke_ring
    deer_far / deer_mid / deer_hero   the Ashwood deer at ~28, ~90 and ~146 px: dappled ash-grey coat painted
                in hair strokes at the larger sizes, bare-branch antlers with violet glowing tips and caught ash
                leaves. walk, graze, look, ear_flick, bound
    ember_newt  climb (on a wall, from above), pause, crawl (side on)
    critters    barkshell_snail (crawl), mossback_hedgemouse (walk, sniff), mist_hare (sit, hop),
                stained_glass_butterfly (flap, fly, glide), dew_spinner (web), puffcap (peek)
    bugs        lantern_moth, glimmer_beetle, ash_wisp, glowmite_violet, glowmite_warm

Files, in fauna/<creature>/ for every animation:
    <creature>_<anim>_sheet.png   frames left to right, wrapping into rows no wider than 4096 px
    <creature>_<anim>.png         frame 0
    <creature>_<anim>.json        {name, anim, frames, fps, w, h, sheet_cols, anchor, facing, loop, species,
                                   path?, note?}
    <creature>_<anim>.gif         4x preview, on the forest floor and on the mist side by side
plus <creature>/<creature>.json (all its records), fauna/index.json, and fauna/contact/<group>_floor.png and
_mist.png (4x contact sheets of every frame). anchor = [x, y] of the ground contact under the feet (wall
climbers: the wall contact; fliers: the body centre). loop = false marks one-shot transitions (takeoff, land,
look). Flying bugs come two ways: '<bug>_flap' is the wing cycle in place with a looping 'path' in its JSON
([x, y] per frame of the flight; frame i uses flap frame i % flap_frames), and '<bug>_fly' is the same
flight baked into a box sheet whose last frame meets the first.

    python3 teahouse-assets/generator/ash_fauna.py           # rebuild everything (build())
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
import physics_motion as PM                    # noqa: E402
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


# ================================================================ THE EMBER-NEWT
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
    record('ember_newt', 'ember_newt', 'climb', frames, 10, (9, 14), 'up', extra=dict(species='ember-newt'),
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
    record('ember_newt', 'ember_newt', 'pause', frames, 8, (9, 14), 'up', extra=dict(species='ember-newt'))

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
    record('ember_newt', 'ember_newt', 'crawl', frames, 10, (15, 9), 'right', extra=dict(species='ember-newt'),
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
# The tribe's talking crow, drawn to match the approved 3D model (teahouse-assets/crow3d): a puffed-up ball
# wider than tall from the front, a deep chest, a big soft collar ruff, a small head sitting forward on top, the
# wings folded along the sides and a long tail. Black-charcoal plumage with a violet-blue sheen and a few
# ash-grey feathers; small round glossy black bead eyes with one crisp white catchlight; a thick dark beak. He
# smokes a carved silver-grey ashwood pipe with a violet ember and blows smoke rings.
# Method: the model was rendered orthographically at the sprites' own pixel sizes (14 px per model unit side on,
# 56 px per unit from the front) for proportions and poses, then everything was drawn by hand on top of that
# layout: the far view as run-length part maps and tone grids, the close-up as tiers of hand-shaped feathers,
# covert scale rows and primary tips, a cleanup pass that removes single-pixel specks, selective outline.
# The tribe's talking crow: a fantasy crow with real crow anatomy fattened to a puffed-up pigeon's shape - a
# deep round chest and belly, a head about a third of the body's width sitting forward on a hugely puffed collar,
# a strong crow beak as long as the head with bristles over the nostrils, the wings folded along the sides to
# the base of a long tail, short legs with real crow feet. Charcoal plumage with a violet-blue sheen on the
# collar and wings, a few ash-grey feathers, a tiny crest; small glossy black bead eyes with a bright point of
# reflection. He smokes a carved ashwood pipe with a violet ember and blows smoke rings.
# Far view (side on, facing right): the silhouette and its parts were traced from a reference photo, then given
# crow features and painted per part with designed patterns; the close-up faces you, painted in feather clumps.
CROW_SP = dict(species='the crow (Ashwood smoking crow)')


# open wings: arm angle (0 = forward, pi/2 = up), turn of the fan toward the trailing edge (+ for a raised
# wing, - for a lowered one), length scale, and whether we see the paler underside
CROW_FAN = dict(up=(1.72, 1, 1.0, 1), upmid=(2.2, 1, 0.95, 1), mid=(3.3, -1, 0.55, 0), downmid=(3.9, -1, 0.85, 0),
                down=(4.45, -1, 1.0, 0), lift=(1.5, 1, 0.95, 1), brake=(1.2, 1, 0.95, 1), half=(2.3, 1, 0.65, 0))


def _smoke_ring(a, x, y, r):
    """A smoke ring: a small hollow loop, lighter on top."""
    H, W = a.shape[:2]
    for k in range(16):
        t = 2 * math.pi * k / 16
        xi, yi = int(round(x + r * math.cos(t))), int(round(y + r * 0.6 * math.sin(t)))
        if 1 <= xi < W - 1 and 1 <= yi < H - 1 and a[yi, xi, 3] == 0:     # keep the 1 px margin
            px(a, xi, yi, 'mist6' if math.sin(t) < 0.2 else 'mist4')


# the eye: a small glossy black bead (2 x 2) with one bright pixel of reflection, set in the side of the head;
# the brow feathers above it carry the expression
CROW_EYE = dict(
    open=G("""
....
....
.Wk.
.kk.
"""), half=G("""
....
....
.dd.
.kk.
"""), closed=G("""
....
....
....
.dd.
"""), wide=G("""
.bb.
....
.Wk.
.kk.
"""), happy=G("""
....
....
.dd.
d..d
"""), smug=G("""
...b
bbb.
.dd.
.Wk.
"""), annoyed=G("""
b...
.bbb
.Wk.
.kk.
"""), sleepy=G("""
....
bbbb
.dd.
.kd.
"""))


CROW_EYE_PAL = dict(k='ink0', W='ash8', d='char0', b='char1')


def _squash_rows(a, k, y0, y1):
    """Squash (k > 0: drop k rows between y0 and y1, the top comes down) or stretch (k < 0: repeat rows);
    the feet stay where they are."""
    if k == 0:
        return a
    rows = list(range(a.shape[0]))
    band = list(range(y0, y1))
    kk = abs(k)
    pick = band[len(band) // (kk + 1)::max(1, len(band) // (kk + 1))][:kk]
    if k > 0:
        keep = [r for r in rows if r not in set(pick)]
        out = np.zeros_like(a)
        out[a.shape[0] - len(keep):] = a[keep]
        return out
    src_rows = []
    for r in rows:
        src_rows.append(r)
        if r in pick:
            src_rows.append(r)
    return a[src_rows[kk:]]


# ---------------------------------------------------------------- the close-up, facing the viewer (176 px)
CLOSE_EXPR = dict(
    neutral=dict(lid=0.0, brow=(0, 0), fluff=0.0, pipe=0.0, ring=1.0),
    smug=dict(lid=0.45, brow=(2, -3), fluff=0.3, pipe=-0.35, ring=1.0),
    surprised=dict(lid=0.0, brow=(5, 0), fluff=1.0, pipe=0.5, ring=1.8),
    laugh=dict(lid='happy', brow=(3, 0), fluff=0.5, pipe=-0.15, ring=1.0),
    annoyed=dict(lid=0.35, brow=(-2, 5), fluff=0.6, pipe=0.1, ring=1.0),
    sleepy=dict(lid=0.65, brow=(-2, -2), fluff=0.2, pipe=0.45, ring=1.0),
)


# ---------------------------------------------------------------- the far crow: side on, facing right
CROW_FAR_ANCHOR = (26, 50)


def _pc(name):
    return PAL[name]


def _runs(spec):
    """Rows written as runs: 'y: 12. 3b 4e ...' -> {y: row string}; a number then a part letter."""
    rows = {}
    for ln in spec.strip().split('\n'):
        y, body = ln.split(':')
        s = ''
        for tok in body.split():
            n, c = int(tok[:-1]), tok[-1]
            s += c * n
        rows[int(y)] = s
    return rows


# body parts in frame coordinates (59 wide): r ruff/collar, e scapulars on the back, c covert scales,
# s secondaries, p primaries (q: wingtips past the rump), b back edge and belly, t tail
CF_BODY = _runs("""
19: 28. 8r
20: 22. 2e 14r
21: 20. 3e 15r
22: 19. 4e 1r 4c 10r
23: 18. 5e 7c 9r
24: 17. 1b 4e 9c 8r
25: 16. 2b 4e 10c 8r
26: 15. 2b 2e 2s 10c 9r
27: 14. 2b 1e 3s 11c 10r
28: 13. 3b 1e 3s 11c 10r
29: 12. 3b 1e 4s 11c 11r
30: 12. 3b 1e 4s 12c 10r
31: 11. 3b 2e 4s 12c 11r
32: 11. 3b 2e 4s 12c 11r
33: 11. 3b 2e 5s 11c 11r
34: 10. 3b 2e 5s 12c 1b 10r
35: 10. 3b 2e 5s 11c 2b 9r
36: 9. 3b 3e 5s 11c 3b 8r
37: 8. 3b 2e 2p 5s 10c 4b 8r
38: 8. 2b 2e 4p 5s 9c 6b 5r
39: 7. 2b 1e 6p 5s 8c 7b 5r
40: 7. 2b 7p 5s 7c 9b 3r
41: 7. 1b 8p 5s 5c 11b 2r
42: 6. 1b 9p 4s 3c 16b
43: 6. 9p 2s 21b
44: 5. 1q 9p 23b
45: 5. 2q 5p 1. 24b
46: 5. 4q 6. 21b
47: 15. 21b
48: 17. 18b
49: 19. 14b
""")
CF_HEAD = G("""
...hhhh.....
.hhhhhhhh...
hhhhhhhhhh..
hhhhhhhhhhh.
hhhhhhhhhhhh
hhhhhhhhhhhh
.hhhhhhhhhhh
..hhhhhhhhhh
....hhhhhhh.
""")
CF_HEAD_XY = (28, 16)
CF_EYE_XY = (35, 19)                    # the bead's top-left pixel


def _cf_body_map():
    W, H = 59, 66
    part = np.full((H, W), '.', dtype='<U1')
    for y, s in CF_BODY.items():
        for x, c in enumerate(s):
            if c != '.':
                part[y, x] = c
    return part


# the tail: five long feathers fanned in a wedge from under the rump, the top one along CF_TAIL_DIR and the rest
# fanning down from it (the frame is only 59 wide and the feet are fixed at x 26, so it hangs down and back)
CF_TAIL_ROOT = (14.0, 43.0)
CF_TAIL_DIR = math.atan2(17.5, -10.5)       # screen angle, y down: down and back
CF_TAIL_LEN = 21.0
CF_TAIL_SHAPE = (1.0, 0.96, 0.9, 0.82, 0.73)   # feather lengths, top to bottom: a graduated wedge


def _cf_tail(W, H, y0=0, ang=0.0, spread=0.0, dy=0):
    """The tail as its own layer: five feathers fanning down from the top one, each about two pixels wide at the
    tip; the upper pixel of each a step lighter, a dark seam under it, so they read as separate overlapping
    feathers, each ending in its own rounded tip with a lit last pixel. The top feather's edge carries the
    violet-blue sheen. ang raises (+, radians) or lowers it; spread (0..1) fans it wider. Each feather is
    shortened only as much as the frame's 1 px margin needs."""
    lay = new(W, H)
    th = CF_TAIL_DIR + ang
    d = np.array([math.cos(th), math.sin(th)])
    nu = np.array([d[1], -d[0]])                       # across the tail, toward the upper left (the light)
    if nu[1] > 0:
        nu = -nu
    rx, ry = CF_TAIL_ROOT[0], CF_TAIL_ROOT[1] + y0
    nf = len(CF_TAIL_SHAPE)
    sp0, dl = 0.6, 0.06 + 0.05 * spread               # spacing at the root, and its growth per pixel of length

    def spc(t):
        return sp0 + dl * t
    Ls = []
    for k in range(nf):                                # each feather as long as the frame allows
        L = CF_TAIL_LEN * CF_TAIL_SHAPE[k]
        while L > 6:
            off = -(k + 0.5) * spc(L) + 0.5 * spc(L)
            tx, ty = rx + d[0] * L + nu[0] * off, ry + d[1] * L + nu[1] * off + dy
            if tx >= 2.6 and ty <= H - 3.6 and tx <= W - 3.6:
                break
            L -= 0.5
        Ls.append(L)
    Ls = np.array(Ls)
    yy, xx = np.mgrid[0:H, 0:W]
    px_, py_ = xx + 0.5 - rx, yy + 0.5 - ry
    t = px_ * d[0] + py_ * d[1]
    v = px_ * nu[0] + py_ * nu[1]
    fpos = -v / spc(np.maximum(t, 0)) + 0.5             # 0 at the top feather's upper edge
    k = np.floor(fpos).astype(int)
    fr = fpos - k                                      # 0 = a feather's lit upper edge, 1 = its lower edge
    inside = (t > -1) & (k >= 0) & (k < nf)
    kc = np.clip(k, 0, nf - 1)
    Lk = Ls[kc]
    end = Lk - 1.3 * (2 * fr - 1) ** 2
    m = inside & (t <= end)
    col = np.where(fr < 0.5, 2, 0)                     # 0 char0, 1 char1, 2 char2, 3 gloss2, 4 ash2
    col = np.where((kc == 0) & (fr < 0.5) & (t < Lk * 0.8), 3, col)
    col = np.where((kc == 0) & (fr >= 0.5), 1, col)
    tip = t > end - 1.1
    col = np.where(tip, np.where(fr < 0.6, 4, 2), col)
    col = np.where(t < 7, np.where(fr < 0.5, 2, 1), col)   # the base, under the rump: one dark mass
    for i, nm in enumerate(('char0', 'char1', 'char2', 'gloss2', 'ash2')):
        mm = m & (col == i)
        lay[mm, :3] = _pc(nm)
        lay[mm, 3] = 255
    return lay



def _cf_shade(x, y, cx=25.0, cy=33.0, rx=17.0, ry=15.0):
    u, v = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
    return -0.55 * u - 0.68 * v + 0.48 * math.sqrt(max(0.0, 1 - u * u - v * v))


CF_UP = {'char0': 'char1', 'char1': 'char2', 'char2': 'ash2', 'ash1': 'ash2', 'ash2': 'ash3', 'ash3': 'ash4',
      'gloss1': 'mistberry1', 'mistberry1': 'mistberry2', 'mistberry2': 'mistberry3'}
CF_DN = {'char1': 'char0', 'char2': 'char1', 'ash1': 'char1', 'ash2': 'char2', 'ash3': 'ash2', 'char0': 'char0',
      'mistberry1': 'gloss1', 'mistberry2': 'mistberry1', 'gloss1': 'char0', 'mistberry3': 'mistberry2'}
# collar spikes breaking the silhouette in front, a feather tip or two on the back
CF_TIPS = [(42, 28, 'r'), (43, 31, 'r'), (43, 32, 'r'), (42, 35, 'r'), (42, 36, 'r'), (41, 39, 'r'), (40, 41, 'r'),
            (21, 19, 'e'), (18, 22, 'e')]
CF_FLUFF = [(43, 29, 'r'), (44, 32, 'r'), (43, 35, 'r'), (42, 38, 'r'), (20, 19, 'e'), (23, 18, 'r')]
CF_ASH_SCALES = ((1, 5), (3, 4))     # the few ash-grey covert feathers (row, column)


def _cf_back_tone(x, y, s, rim):
    """Back and folded wing: charcoal, a step lighter where the light falls; the violet-blue sheen only along the
    top edge."""
    if rim < 1.5 and s > 0.15:
        return 'mistberry1' if s > 0.8 else 'gloss2'
    return 'char2' if s > 0.35 else 'char1'


def _cf_wing_edge(y):
    """x of the folded wing's front edge (wrist and coverts) at row y; in front of it is the puffed flank."""
    return 31.0 - (y - 24) * 0.22


def _cf_soft_tone(s):
    return 'char2' if s > 0.45 else ('char1' if s > -0.15 else 'char0')


# soft feather tufts, hand-drawn: L the lit cap, B the body, D the dark rim under the hanging tip
CF_TUFT = [G("""
.LLL.
LLBBB
.BBBD
..BD.
..D..
"""), G("""
.LL..
LLBB.
.BBBD
..BBD
...D.
"""), G("""
LL.
LBB
.BD
.D.
"""), G("""
.LL.
LBBB
.BBD
..D.
""")]


def _cf_tufts(a, soft, seed=0, ragged=True, oy=0, lit=None):
    """Soft puffy feather tufts over a region, in loose staggered rows: each a little clump with a lit cap on its
    upper left, a dark body, and a tip hanging over the row below with a dark rim under it; four shapes (two
    leaning forward, for the ruff) chosen and jittered by hash so they never tile. Near-black under the chest, a
    step lighter where the light falls, a rare ash-grey cap. With ragged, the lowest tips hang past the belly."""
    H, W = soft.shape
    clumps = []
    for r_, y0 in enumerate(range(15 + oy, 50 + oy, 4)):
        for c_, xb in enumerate(range(r_ % 2 * 2 - 1, W - 2, 5)):
            h1, h2, h3 = _hash(r_, c_, 31 + seed), _hash(r_, c_, 32 + seed), _hash(r_, c_, 33 + seed)
            x0 = xb + int(h1 * 3) - 1
            y0_ = y0 + (1 if h2 > 0.7 else 0)
            cx, cy = x0 + 2, y0_ + 2
            if not (0 <= cy < H and 0 <= cx < W) or not soft[cy, cx]:
                continue
            clumps.append((y0_, x0, h1, h2, h3))
    clumps.sort(key=lambda t: -t[0])                   # lower rows first: the tufts above hang over them
    for (y0, x0, h1, h2, h3) in clumps:
        s = _cf_shade(x0 + 2, y0 + 2 - oy)
        if lit is not None and lit[min(H - 1, y0 + 2), min(W - 1, x0 + 2)]:
            s = max(s, 0.6)
        if s > 0.5:
            L, B, D = ('ash2' if h3 > 0.75 else 'char2'), 'char2', 'char1'
        elif s > 0.0:
            L, B, D = ('ash2' if h3 > 0.92 else 'char2'), 'char1', 'char0'
        elif s > -0.5:
            L, B, D = 'char2', 'char1', 'char0'
        else:
            L, B, D = 'char1', 'char0', 'char0'
        ruff = x0 + 2 >= 31 and y0 - oy < 41
        g = CF_TUFT[(1 if h2 > 0.5 else 0) if ruff else (2 if h2 > 0.55 else (3 if h2 > 0.25 else 0))]
        out = ragged and y0 - oy >= 40
        for j, row in enumerate(g):
            for i, ch in enumerate(row):
                if ch == '.':
                    continue
                x, y = x0 + i, y0 + j
                if not (0 <= y < H and 0 <= x < W):
                    continue
                if soft[y, x] or (out and ch == 'B' and a[y, x, 3] == 0 and j == len(g) - 2):
                    a[y, x, :3] = _pc({'L': L, 'B': B, 'D': D}[ch])
                    a[y, x, 3] = 255


def _cf_paint_body(part, fluff=0.0):
    H, W = part.shape
    a = new(W, H)
    part = part.copy()
    for (x, y, c) in CF_TIPS + (CF_FLUFF if fluff > 0.5 else []):
        if part[y, x] == '.':
            part[y, x] = c
    from scipy import ndimage as ndi
    rimd = ndi.distance_transform_edt(part != '.')
    yy, xx = np.mgrid[0:H, 0:W]
    edge = np.array([_cf_wing_edge(y) for y in range(H)])[:, None]
    wingc = (part == 'c') & (xx + 0.5 < edge)
    soft = (part == 'r') | ((part == 'c') & ~wingc) | ((part == 'b') & ~((xx <= 15) & (yy < 41)))
    # the puffed chest front catches the light on the model: a lighter band along the silhouette
    front = soft & (rimd < 3.0) & (xx > 30) & (yy < 41) & (yy > 21)
    for y in range(H):
        for x in range(W):
            p = part[y, x]
            if p == '.':
                continue
            s = _cf_shade(x, y)
            rim = rimd[y, x]
            if soft[y, x]:
                col = 'char2' if front[y, x] else _cf_soft_tone(s)
            elif p in 'be':
                col = _cf_back_tone(x, y, s, rim)
                if p == 'e' and (((x * 0.6 + y) / 3.0) % 1.0) < 0.3 and col in CF_DN:
                    col = CF_DN[col]                        # the overlapping scapulars
            elif p == 'c':
                # covert scales on the folded wing only: little arcs in offset rows, lit rims where the light
                # falls, dark rims in the shade; a few ash-grey ones
                j = (y - 22) // 3
                yy_ = (y - 22) % 3
                k = (x + 2 * (j % 2)) % 4
                col = 'char1'
                arc = (yy_ == 1 and k in (0, 3)) or (yy_ == 2 and k in (1, 2))
                if arc:
                    col = 'char2' if s > 0.2 else 'char0'
                if (j, (x + 2 * (j % 2)) // 4) in CF_ASH_SCALES and arc:
                    col = 'ash2'
                if rim < 1.5 and s > 0.15:
                    col = 'gloss2'
            elif p == 's':
                stripe = int(math.floor((x + 0.45 * y) / 1.5)) % 2
                col = 'char2' if stripe else 'char1'
                if rim < 1.5 and s > 0.15:
                    col = 'gloss2'
            else:                                           # primaries, and their tips past the rump
                stripe = int(math.floor((y + 0.6 * x) / 1.5)) % 2
                col = ('char2' if stripe else 'char1') if p == 'p' else ('char1' if stripe else 'char0')
            a[y, x, :3] = _pc(col)
            a[y, x, 3] = 255
    # the folded wing's front edge: lit at the wrist, a dark seam against the flank lower down
    for y in range(22, 44):
        x = int(math.floor(_cf_wing_edge(y)))
        if 0 <= x < W and wingc[y, x]:
            a[y, x, :3] = _pc('ash2' if y < 27 else ('char2' if y < 34 else 'char1'))
        if 0 <= x + 1 < W and soft[y, x + 1]:
            a[y, x + 1, :3] = _pc('char0')
    _cf_tufts(a, soft, lit=front)
    return a


CF_HEAD_PAL = dict(K='char0', k='char1', n='char2', a='char2', A='ash2', B='ash3', v='mistberry1', V='mistberry2')
CF_HEAD_T = G("""
...aAAa.....
.vaABBAa....
vaABBAAaan..
aaAAAaaannn.
naaaannnnnnn
nnaannnnnnnk
.knnnnnnnnkk
..kknnnnnkkk
....kkkkkkk.
""")


CF_BEAK = [G("""
.nn........
.nAAaa.....
.nnnnnaaa..
.nnnnnnnnaa
.KKKKKKKKKk
.kkkkkK....
"""), G("""
.nn........
.nAAaa.....
.nnnnnaaa..
.nnnnnnnnaa
.KKKKKKKKk.
.mmmmm.....
.kkkkK.....
"""), G("""
.nn........
.nAAaa.....
.nnnnnaaa..
.nnnnnnnaak
.KmmmKKKk..
.mmttm.....
.mmmm......
.kkkK......
"""), G("""
.nn........
.nAAaa.....
.nnnnnaaak.
.KmmmKKkk..
.mmttmm....
.mmttm.....
.mmmm......
.kkK.......
""")]
CF_BEAK_PAL = dict(n='char2', A='ash3', a='ash2', k='char1', K='char0', m='bark0', t='bark2')
CF_BEAK_XY = (38, 19)
# the pipe, in profile: a slim stem from the corner of the beak down to a silver-grey billiard bowl hanging
# under the beak, lit on the left, a carved band, the violet ember glowing in its mouth
CF_PIPE = G("""
s.........
.s...eEe..
..s.WWwwr.
...sWwwwr.
....bbbbr.
....Wwwr..
.....rr...
""")
CF_PIPE_PAL = dict(s='ash5', W='ash7', w='ash5', r='ash4', b='ash3', e='spirit3', E='spirit5')
CF_PIPE_XY = (39, 24)
CF_EMBER = (6, 1)                     # the ember's centre within the pipe grid


def _cf_smoke(a, x, y, t, length=12):
    """A thin, unbroken curl of smoke rising from (x, y): it sways as it rises and breaks into two or three
    pieces near the top. t = phase 0..1 (loops)."""
    H, W = a.shape[:2]
    for k in range(length):
        u = k / (length - 1)
        sx = x + 1.6 * math.sin(2 * math.pi * (u * 0.9 - t)) * (0.3 + u)
        sy = y - k
        if u > 0.55 and (k + int(round(t * 25))) % 5 == 0:
            continue                                    # the curl thins and breaks as it rises
        c = 'mist6' if u < 0.4 else ('mist5' if u < 0.75 else 'mist4')
        xi, yi = int(round(sx)), int(round(sy))
        if 1 <= xi < W - 1 and 1 <= yi < H - 1 and a[yi, xi, 3] == 0:
            px(a, xi, yi, c)


CF_FAN_PAL = dict(
    near=dict(vane='char2', line='char0', cov='ash1', lead='mistberry1', vlit='ash2', sheen='gloss2'),
    under=dict(vane='char2', line='char0', cov='ash1', lead='mistberry1', vlit='ash2', sheen='gloss2'),
    far=dict(vane='char1', line='char0', cov='char2', lead='gloss1', vlit='char2', sheen='gloss1'))


def _cf_fan(a, sx, sy, pose, near=True, size=1.35):
    """A spread wing (the flight geometry of CROW_FAN): the arm and secondaries as one dark shape with covert
    rows along the leading edge, and five primaries drawn one by one, fanned from the wrist so their tips stand
    apart as fingers. Dark charcoal throughout; the lit leading edge and each primary's leading edge carry the
    violet-blue sheen."""
    arm, sgn, sc, under = CROW_FAN[pose]
    sc *= size
    H, W = a.shape[:2]

    def at(x, y, ang, ln):
        return x + math.cos(ang) * ln, y - math.sin(ang) * ln
    pal = CF_FAN_PAL['far' if not near else ('under' if under else 'near')]
    S = (sx, sy)
    P = at(sx, sy, arm, 7 * sc)
    trail = arm + sgn * 1.45
    secs, snotch = [], []
    for i in range(4):
        t = 0.95 - 0.27 * i
        base = (sx + (P[0] - sx) * t, sy + (P[1] - sy) * t)
        secs.append(at(*base, trail - sgn * 0.05 * i, 8 * sc))
        snotch.append(at(*base, trail - sgn * 0.05 * i - sgn * 0.12, 5.5 * sc))
    back = at(sx, sy, trail, 3)
    # the hand: the base of the primaries, solid out to where the fingers part
    hand = [P] + [at(*P, arm + sgn * (0.1 + 0.2 * i), (8.0 - abs(i - 1) * 0.6) * sc) for i in range(5)] + \
        [at(*P, arm + sgn * 1.2, 8.5 * sc)]
    poly = [S, P] + hand[1:] + [secs[0]]
    for i in range(1, 4):
        poly += [snotch[i], secs[i]]
    poly.append(back)
    m = _poly_mask(W, H, poly)
    a[m, :3] = _pc(pal['vane'])
    a[m, 3] = 255
    for i, sn in enumerate(snotch[1:]):              # the secondaries' trailing tips
        t = 0.95 - 0.27 * (i + 1)
        base = (sx + (P[0] - sx) * t, sy + (P[1] - sy) * t)
        l = _line_mask(W, H, base, sn) & m
        a[l, :3] = _pc(pal['line'])
    # the primaries, trailing one first so each lies over the next
    for i in range(4, -1, -1):
        ang = arm + sgn * (0.1 + 0.2 * i)
        tip = at(*P, ang, (14.5 - abs(i - 1) * 1.1) * sc)
        root = at(*P, ang, 1.0)
        pm = _seg_mask(W, H, root, tip, 1.5, 0.55)
        a[pm, :3] = _pc(pal['vane'])
        a[pm, 3] = 255
        nx, ny = -math.sin(ang) * sgn, -math.cos(ang) * sgn      # toward the leading side of this feather
        lead = _line_mask(W, H, (root[0] + nx * 0.8, root[1] + ny * 0.8), (tip[0] + nx * 0.3, tip[1] + ny * 0.3)) & pm
        a[lead, :3] = _pc(pal['sheen'] if i == 0 else pal['vlit'])
        trl = _line_mask(W, H, (root[0] - nx * 1.1, root[1] - ny * 1.1), (tip[0] - nx * 0.4, tip[1] - ny * 0.4)) & pm
        a[trl, :3] = _pc(pal['line'])
        m |= pm
    # the covert row along the arm: a band a step lighter, its lower edge scalloped dark where the
    # secondaries begin
    band = _poly_mask(W, H, [S, P, at(*P, arm + sgn * 1.2, 3.0 * sc), at(sx, sy, trail, 3.2 * sc)]) & m
    a[band, :3] = _pc(pal['cov'])
    for k in range(6):
        t = 0.15 + 0.15 * k
        bx_, by_ = sx + (P[0] - sx) * t, sy + (P[1] - sy) * t
        cx_, cy_ = at(bx_, by_, trail, 3.4 * sc)
        xi, yi = int(round(cx_)), int(round(cy_))
        if 0 <= yi < H and 0 <= xi < W and m[yi, xi]:
            a[yi, xi, :3] = _pc(pal['line'])
    l = _line_mask(W, H, S, P) & m
    a[l, :3] = _pc(pal['lead'])                       # the lit leading edge
    return m


CF_BEAK_DOWN = G("""
.nn....
.nAAa..
.kknaa.
.Kknna.
..KknA.
..Kkna.
...Kna.
...Kk..
....K..
""")
CF_BEAK_TUCK = G("""
..nA
.nkk
nkK.
""")
CF_FEET = dict(far=[(21, 'ash2'), (22, 'char0'), (23, 'char1'), (24, 'char0')],
                near=[(23, 'ash3'), (24, 'char1'), (26, 'ash2'), (27, 'char1'), (28, 'ash2'), (29, 'ash3')])


def _cf_feet(a, y0, step=0, lift=0, air=False):
    if air:
        for (x, c) in ((24, 'char1'), (25, 'ash2'), (26, 'char1'), (27, 'ash2')):
            px(a, x, y0 + 48, c)
        return
    for (x, c) in CF_FEET['far']:
        px(a, x - step, y0 + 50, c)
    for (x, c) in CF_FEET['near']:
        px(a, x + step, y0 + 50 - lift, c)
    if lift:
        px(a, 25 + step, y0 + 50, 'char1')                 # the shank, the foot raised off the ground


def _cf_head_layer(H, eye='open', beak=0, beak_down=False, face=1, nobeak=False, pipe=False, ember=False):
    lay = new(59, H)
    stamp(lay, CF_HEAD_T, CF_HEAD_PAL, CF_HEAD_XY[0], CF_HEAD_XY[1])
    stamp(lay, CROW_EYE[eye], CROW_EYE_PAL, CF_EYE_XY[0] - 1, CF_EYE_XY[1] - 2)
    ember_at = None
    if nobeak:
        pass
    elif beak_down:
        stamp(lay, CF_BEAK_DOWN, CF_BEAK_PAL, *CF_BEAK_XY)
    else:
        stamp(lay, CF_BEAK[beak], CF_BEAK_PAL, *CF_BEAK_XY)
        if pipe:
            dy = 1 if beak else 0
            stamp(lay, CF_PIPE, dict(CF_PIPE_PAL, E='spirit5' if ember else 'spirit4'), CF_PIPE_XY[0], CF_PIPE_XY[1] + dy)
            ember_at = (CF_PIPE_XY[0] + CF_EMBER[0], CF_PIPE_XY[1] + CF_EMBER[1] + dy)
    if face < 0:
        c = CF_HEAD_XY[0] + 6
        mir = np.zeros_like(lay)
        for x_ in range(lay.shape[1]):
            x2 = 2 * c - x_
            if 0 <= x2 < lay.shape[1]:
                mir[:, x2] = lay[:, x_]
        lay = mir
    return lay, ember_at


def _cf_shift(lay, dx, dy):
    out = np.zeros_like(lay)
    h, w = lay.shape[:2]
    out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = lay[max(0, -dy):h - max(0, dy), max(0, -dx):w - max(0, dx)]
    return out


def _cf_open_wing_body(a, part, oy=0):
    """With the wings spread, the folded wing's place becomes back and flank: the back keeps its tone and its
    sheen on the top edge, the flank is soft tufts like the chest; the wingtips past the rump go with the wing."""
    from scipy import ndimage as ndi
    rimd = ndi.distance_transform_edt(np.isin(part, list('rcespb')))
    H, W = part.shape
    flank = np.zeros((H, W), bool)
    for y, x in zip(*np.nonzero(np.isin(part, list('cespq')))):
        if part[y, x] == 'q':
            a[y, x] = 0
            continue
        s = _cf_shade(x, y - oy)
        if x <= 16 and y - oy < 41:
            col = _cf_back_tone(x, y - oy, s, rimd[y, x])
        else:
            col = _cf_soft_tone(s)
            flank[y, x] = True
        a[y, x, :3] = _pc(col)
        a[y, x, 3] = 255
    _cf_tufts(a, flank, oy=oy, ragged=False)


def crow_far(p):
    """One far pose. Keys: eye, beak, hdx, hdy, beak_down, face (-1 = head turned back), tuck (asleep), fluff,
    breath, squash (+ squashed / - stretched, px), step, lift, air (feet drawn up), wing ('fold' or an open-wing
    key), pipe ('beak'/'none'), ember, smoke (phase or None), ring, dy, pad (extra headroom), tail (raise, rad),
    tspread (0..1, the tail fanned)."""
    q = dict(eye='open', beak=0, hdx=0, hdy=0, beak_down=False, face=1, tuck=False, fluff=0.0, breath=0,
             squash=0, step=0, lift=0, air=False, wing='fold', pipe='beak', ember=False, smoke=0.0, ring=None,
             dy=0, pad=0, tail=0.0, tspread=0.0)
    q.update(p)
    pad = q['pad']
    part = _cf_body_map()
    a = _cf_paint_body(part, fluff=q['fluff'] + 0.5 * q['breath'])
    if q['breath']:                                       # breathing: the breast swells forward a pixel
        for y_ in range(25, 41):
            xs_ = np.nonzero(a[y_, :, 3])[0]
            if len(xs_):
                x1 = xs_.max()
                if x1 + 1 < a.shape[1]:
                    a[y_, x1 + 1] = a[y_, x1]
    if pad:
        a = np.concatenate([np.zeros((pad, a.shape[1], 4), np.uint8), a], 0)
        part = np.concatenate([np.full((pad, part.shape[1]), '.', dtype='<U1'), part], 0)
    H = a.shape[0]
    tl = _cf_tail(a.shape[1], H, y0=pad, ang=q['tail'], spread=q['tspread'], dy=q['dy'])
    m = (tl[..., 3] > 0) & (a[..., 3] == 0)              # the tail lies behind the body
    a[m] = tl[m]
    fanw = q['wing'] != 'fold'
    wx = 0
    if fanw:                                              # keep the wingtips off the frame's 1 px margin
        probe = new(a.shape[1], H)
        _cf_fan(probe, 22, 23 + pad, q['wing'], near=False)
        _cf_fan(probe, 25, 24 + pad, q['wing'], near=True)
        wx = max(0, 2 - int(np.nonzero(probe[..., 3].any(0))[0].min()))
        _cf_open_wing_body(a, part, oy=pad)
        far = new(a.shape[1], H)
        _cf_fan(far, 22 + wx, 23 + pad, q['wing'], near=False)
        m = (far[..., 3] > 0) & (a[..., 3] == 0)
        a[m] = far[m]
    sub = a[pad:]
    _cf_feet(sub, 0, step=q['step'], lift=q['lift'], air=q['air'])
    if fanw:
        _cf_fan(a, 25 + wx, 24 + pad, q['wing'], near=True)
    ember = None
    if q['tuck']:
        lay, _ = _cf_head_layer(H - pad, eye='closed', nobeak=True)
        lay = np.concatenate([np.zeros((pad, 59, 4), np.uint8), lay], 0)
        lay = _cf_shift(lay, -4, 3)
        stamp(lay, CF_BEAK_TUCK, CF_BEAK_PAL, 31, 22 + pad)
    else:
        want_pipe = q['pipe'] == 'beak' and not q['beak_down'] and q['face'] > 0
        lay, ember = _cf_head_layer(H - pad, eye=q['eye'], beak=q['beak'], beak_down=q['beak_down'], face=q['face'],
                                pipe=want_pipe, ember=q['ember'])
        lay = np.concatenate([np.zeros((pad, 59, 4), np.uint8), lay], 0)
        lay = _cf_shift(lay, q['hdx'], q['hdy'])
        if ember:
            ember = (ember[0] + q['hdx'], ember[1] + pad + q['hdy'])
    m = lay[..., 3] > 0
    edge = np.roll(m, 1, 0) & ~m & (a[..., 3] > 0)        # a crisp dark line where the head meets the collar
    a[edge, :3] = _pc('char0')
    a[m] = lay[m]
    a = _squash_rows(a, q['squash'], 22 + pad, 46 + pad)
    a = np.roll(a, q['dy'], 0)
    a = outline(a)
    if ember is not None and q['smoke'] is not None:
        _cf_smoke(a, ember[0], ember[1] - 1 + q['dy'] + q['squash'], q['smoke'])
    if q['ring'] is not None:
        k = q['ring']
        _smoke_ring(a, 50 + k * 0.5 + q['hdx'], 21 - k * 2.4 + pad + q['dy'] + q['squash'], 1.4 + k * 0.45)
    return a


def crow_far_all():
    """Every far animation (side on, facing right; hop_left mirrored), drawn with crow_far()."""
    A = CROW_FAR_ANCHOR
    out = []

    def rec(name, poses, fps, loop=True, anchor=A, note=None):
        out.append((name, [crow_far(p) for p in poses], fps, loop, anchor, note))
    # Motion is simulated (physics_motion, 120 Hz, sampled at each animation's fps): the body sits on
    # springy legs - a crouch before a hop, a push, a ballistic flight, a landing that squashes him
    # (whole rows, his feet stay put) and a damped rebound; the head rides on its own spring and lags; the
    # tail is a lever dragged by the body's acceleration; breathing, fluffing and nods are springs too.
    def body(n_, fps, loop=True, launches=(), crouches=(), kicks=(), g=520.0, freq=4.0, zeta=0.34,
             head_kicks=(), head_x_kicks=(), head_target=0.0, head_x_target=0.0, head=(5.0, 0.4),
             tail_gain=0.0009, tail0=0.0, stretch_k=0.022):
        tr = PM.Track(n_, fps, loop)
        y, v = PM.hop(tr, launches, crouches, g=g, freq=freq, zeta=zeta, kicks=kicks)
        ay = tr.accel(y)
        hy = PM.spring(tr, head_target, head[0], head[1], kicks=head_kicks, force=-0.4 * ay)
        hx = PM.spring(tr, head_x_target, head[0] * 0.8, head[1], kicks=head_x_kicks)
        tl = PM.spring(tr, 0.0, 3.2, 0.3, force=-ay)
        out_ = []
        for f in range(n_):
            s_ = f * tr.spf
            yy, vv = y[s_], v[s_]
            low = PM.window_peak(tr, y, f)
            if yy < 1.0 and low < min(yy, -0.4):
                yy, vv = low, 0.0                       # the landing falls between frames: show it
            sq = int(round(-yy)) if yy < 0 else -min(2, int(abs(vv) * stretch_k))
            out_.append(dict(dy=-int(round(max(0.0, yy))), squash=max(-2, min(4, sq)),
                             hdy=-int(round(hy[s_])), hdx=int(round(hx[s_])),
                             tail=max(-0.1, min(0.25, tail0 - tail_gain * tl[s_] * 30))))
        return out_, tr

    def spring_frames(n_, fps, target=0.0, freq=3.0, zeta=0.5, kicks=(), loop=True, x0=None):
        tr = PM.Track(n_, fps, loop)
        return [float(x) for x in tr.frames(PM.spring(tr, target, freq, zeta, kicks=kicks, x0=x0))]

    n = 24
    T_ = n / 8
    br = spring_frames(n, 8, lambda t: 1.0 if (t % 1.5) < 0.6 else 0.0, 1.2, 0.8)     # breathing, twice a loop
    fl = spring_frames(n, 8, lambda t: 1.0 if 1.95 <= t < 2.3 else 0.0, 2.6, 0.32)   # a shake: the collar fluffs
    tk = spring_frames(n, 8, 0.0, 3.0, 0.28, kicks=[(2.45, 5.0)])                    # the tail flicks and swings
    M, _ = body(n, 8, head_kicks=[(2.02, -8.0)], head=(3.0, 0.5))
    rec('idle', [dict(eye={9: 'half', 10: 'closed', 11: 'half'}.get(f, 'open'), breath=1 if br[f] > 0.5 else 0,
                      smoke=f / n, ember=f in (3, 4, 5), fluff=max(0.0, min(1.2, fl[f])),
                      hdy=max(0, M[f]['hdy']) + (1 if fl[f] > 0.6 else 0),
                      tail=max(-0.06, min(0.22, tk[f])), tspread=max(0.0, min(0.45, 1.6 * tk[f])))
                 for f in range(n)], 8,
        note='breathing, a blink, a draw on the pipe, the collar fluffing up and settling')
    beak = [0, 1, 2, 1, 0, 2, 3, 2, 1, 0, 1, 2, 2, 1, 0, 0]
    # each stressed word nods his head down and back up on its spring; the loudest thrusts it forward
    accents = [(f - 0.4) / 12 for f in range(16) if beak[f] - beak[f - 1] >= 2]
    Mt, _ = body(16, 12, head_kicks=[(t, -24.0) for t in accents], head_x_kicks=[(0.42, 22.0)], head=(4.5, 0.42))
    bt = spring_frames(16, 12, lambda t: 1.0 if (t % (16 / 24)) < 0.3 else 0.0, 2.0, 0.8)
    rec('talk', [dict(beak=min(beak[f], 2), hdy=Mt[f]['hdy'], hdx=Mt[f]['hdx'], pipe='none', breath=1 if bt[f] > 0.5 else 0,
                      eye='half' if f == 14 else 'open') for f in range(16)], 12, note='pipe set aside while he talks')
    pb = [0, 1, 0, 1, 1, 0, 0, 1]
    Mp, _ = body(16, 12, head_kicks=[((f - 0.4) / 12, -16.0) for f in range(16) if pb[f % 8] and not pb[(f - 1) % 8]],
                 head=(4.5, 0.45))
    rec('talk_pipe', [dict(beak=pb[f % 8], hdy=Mp[f]['hdy'], smoke=f / 16, breath=1 if bt[f] > 0.5 else 0)
                      for f in range(16)], 12, note='mumbling round the pipe stem')
    rec('smoke_ring', [dict(), dict(ember=True, breath=1), dict(ember=True, breath=1, fluff=0.4),
                       dict(ember=True, breath=1, fluff=0.6), dict(beak=1, ring=0), dict(beak=1, ring=1), dict(ring=2),
                       dict(ring=3, eye='smug'), dict(ring=4, eye='smug'), dict(ring=5, eye='smug'), dict(ring=6),
                       dict()], 8)
    rec('smug', [dict(eye='smug', hdy=-1, breath=1, fluff=0.4, ember=f in (2, 3), smoke=f / 8) for f in range(8)], 8)
    # a start: he jumps on the spot (stretched), drops back squashed, bounces and stays stretched up tall,
    # his collar flaring out past full and settling
    Ms, _ = body(8, 8, loop=False, launches=[(0.03, 62.0)], g=700.0, freq=3.2, zeta=0.4, tail0=0.05,
                 stretch_k=0.045)
    fs = spring_frames(8, 8, lambda t: 1.2 if t > 0.03 else 0.0, 3.0, 0.35, loop=False, x0=0.0)
    rec('surprised', [dict(eye='wide', squash=Ms[f]['squash'] if f < 3 else min(Ms[f]['squash'], 0) - 1,
                           dy=Ms[f]['dy'], fluff=max(0.0, min(1.6, fs[f])), beak=2 if f < 3 else 1, pipe='none',
                           hdy=Ms[f]['hdy'] - 1, tail=Ms[f]['tail'], tspread=0.3 if Ms[f]['dy'] else 0.0)
                      for f in range(8)], 8)
    # laughing: each 'ha' is a pump of the chest that bounces him on his legs; his head bobs behind
    has = [0.14, 0.34, 0.54, 0.74]
    Ml, _ = body(8, 10, kicks=[(t, -40.0) for t in has], freq=4.2, zeta=0.3, head=(4.0, 0.35),
                 head_kicks=[(t + 0.02, -14.0) for t in has])
    rec('laugh', [dict(eye='happy', beak=[3, 2, 3, 1, 3, 2, 3, 1][f], hdy=Ml[f]['hdy'] - 1, squash=max(0, Ml[f]['squash']),
                       pipe='none', fluff=0.5, tail=Ml[f]['tail'] + 0.04) for f in range(8)], 10)
    rec('annoyed', [dict(eye='annoyed', hdy=1, squash=1, fluff=0.8, ember=f in (3, 4), smoke=f / 8) for f in range(8)], 8)
    # nodding off: the head sinks under its own weight, faster and faster, then he catches it
    def sag(t):
        return -2.4 * min(1.0, t / 0.55) ** 2 if t < 0.75 else 0.0
    Mz, _ = body(8, 6, head_target=sag, head_kicks=[(0.95, 10.0)], head=(2.2, 0.55))
    rec('sleepy', [dict(eye=['sleepy', 'sleepy', 'sleepy', 'closed', 'closed', 'closed', 'half', 'sleepy'][f],
                        hdy=1 + max(0, Mz[f]['hdy']), fluff=0.6, breath=f // 4, smoke=f / 8) for f in range(8)], 6)
    # a curious tilt: the head darts up and forward, overshoots a hair and holds, then drops back and dips
    tx = spring_frames(10, 8, lambda t: 1.0 if 0.08 <= t < 0.7 else 0.0, 3.0, 0.5)
    ty = spring_frames(10, 8, lambda t: -2.0 if 0.08 <= t < 0.7 else (1.0 if 0.8 <= t < 1.1 else 0.0), 3.2, 0.42)
    rec('head_tilt', [dict(hdy=int(round(ty[i])), hdx=int(round(tx[i])), eye='wide' if ty[i] < -1.5 else 'open',
                           smoke=i / 10) for i in range(10)], 8)
    # the hop: crouch, push, a parabola under gravity (tail fanned for balance, wings half open at the
    # top), a landing that squashes him, a small rebound
    Mh, _ = body(8, 10, launches=[(0.1, 82.0)], crouches=[(0.0, 0.08, 2.4, 0.1)], g=420.0, freq=3.4, zeta=0.36,
                 tail0=0.05, head=(5.0, 0.35))
    hop = []
    for f in range(8):
        m = Mh[f]
        air = m['dy'] <= -3
        hop.append(dict(squash=m['squash'], dy=m['dy'], air=air, wing='half' if m['dy'] <= -7 else 'fold',
                        tail=m['tail'], tspread=0.6 if air else (0.3 if m['dy'] < 0 else 0.1), hdy=m['hdy'],
                        smoke=f / 8))
    rec('hop_right', hop, 10, note='move him about 10 px right over the loop')
    W_ = out[-1][1][0].shape[1]
    out.append(('hop_left', [flip(f) for f in out[-1][1]], 10, True, (W_ - 1 - A[0], A[1]),
                'move him about 10 px left over the loop'))
    # the waddle: each foot plant jolts the body down into the leg, which springs it back up
    st = [1, 1, 0, -1, -1, -1, 0, 1]
    Mw, _ = body(8, 10, kicks=[(0.05, -32.0), (0.45, -32.0)], freq=4.5, zeta=0.45, head=(5.0, 0.5))
    rec('walk', [dict(step=st[f], lift=1 if f in (2, 6) else 0, dy=Mw[f]['dy'], squash=max(0, Mw[f]['squash']),
                      hdx=[1, 1, 0, -1, 1, 1, 0, -1][f], smoke=f / 8, tail=0.02 + Mw[f]['tail'])
                 for f in range(8)], 10,
        note='a waddle; move him about 6 px per loop')
    wings = ['fold', 'half', 'lift', 'lift', 'up', 'mid', 'downmid', 'up', 'mid', 'downmid', 'half', 'fold']
    rec('stretch', [dict(wing=w, pad=14, squash=-1 if w in ('lift', 'up') else 0, fluff=1.0 if f >= 10 else 0.2,
                         pipe='none', hdy=-1 if w == 'lift' else 0, tail=0.1 if w != 'fold' else 0.0,
                         tspread=0.9 if w not in ('fold', 'half') else (0.4 if w == 'half' else 0.0))
                     for f, w in enumerate(wings)], 10,
        anchor=(A[0], A[1] + 14), note='a big stretch and two flaps, then a fluff-up')
    ps = []
    for k_ in [0, 1, 2, 3, 2, 3, 2, 1, 0, 0]:
        if k_ == 0:
            ps.append(dict(pipe='none'))
        elif k_ == 1:
            ps.append(dict(pipe='none', hdx=2, hdy=3))
        else:
            ps.append(dict(pipe='none', hdx=4, hdy=7 + (k_ == 3), beak_down=True, squash=1 + (k_ == 3)))
    rec('peck', ps, 10)
    rec('preen', [dict(pipe='none')] + [dict(pipe='none', face=-1, hdx=-9, hdy=4 + (f % 2), beak_down=True, fluff=0.6,
                                             eye='half') for f in range(8)] + [dict(pipe='none', fluff=1.2),
                                                                                dict(pipe='none', fluff=0.4)], 8)
    # the caw: he draws himself up (stretched), then throws it out - the recoil slams him down into his
    # legs (squashed), head thrust forward, collar flared; he rebounds and settles
    Mc, _ = body(10, 10, loop=False, kicks=[(0.08, 26.0), (0.27, -95.0)], freq=3.4, zeta=0.38, stretch_k=0.05,
                 head_x_kicks=[(0.25, 75.0)], head_kicks=[(0.1, 12.0)], head=(4.0, 0.45), tail0=0.04)
    fc = spring_frames(10, 10, lambda t: 1.2 if 0.27 <= t < 0.6 else 0.3, 3.0, 0.4, loop=False, x0=0.0)
    beaks = [0, 0, 1, 3, 3, 3, 2, 1, 0, 0]
    rec('caw', [dict(pipe='none', squash=Mc[f]['squash'], dy=Mc[f]['dy'], hdx=max(0, min(3, Mc[f]['hdx'])),
                     hdy=Mc[f]['hdy'], beak=beaks[f], eye='wide' if 3 <= f <= 5 else 'open',
                     fluff=max(0.0, min(1.4, fc[f])), tail=Mc[f]['tail'] + (0.12 if 3 <= f <= 5 else 0.0),
                     tspread=0.5 if 3 <= f <= 5 else 0.0) for f in range(10)], 10,
        note='the big call: beak wide, body squashed down, collar out')
    bs = spring_frames(16, 6, lambda t: 1.0 if (t % (16 / 12)) < 0.55 else 0.0, 0.9, 0.8)
    rec('sleep', [dict(tuck=True, fluff=1.3, pipe='none', breath=1 if bs[f] > 0.5 else 0, squash=1) for f in range(16)], 6)
    P = 22
    cyc = ['up', 'upmid', 'mid', 'downmid', 'down', 'downmid', 'mid', 'upmid']
    # in flight the downstroke heaves the body up and the upstroke lets it sink: a spring driven by the
    # wing's lift (it lags the stroke), not a fixed offset per wing pose
    tr_f = PM.Track(8, 12)
    lift = tr_f.arr(lambda t: 170.0 if 0.12 <= (t % (8 / 12)) < 0.42 else -130.0)
    bob = tr_f.frames(PM.spring(tr_f, 0.0, 2.5, 0.5, force=lift))
    bob = bob - bob.mean()
    rec('fly', [dict(wing=w, air=True, pad=P, dy=-14 - int(round(bob[f])), smoke=f / 8,
                     tail=0.1 + 0.03 * float(np.clip(bob[f], -1, 1)), tspread=1.0)
                for f, w in enumerate(cyc)], 12, anchor=(A[0], A[1] + P - 14 - 18),
        note='flight loop in place; anchor = the body centre')
    # takeoff: a deep crouch, a jump (stretched), then each downstroke pumps him up against gravity -
    # he surges on the downstroke and slows on the upstroke, ending where the fly loop holds him
    wk = ['fold', 'lift', 'down', 'up', 'mid', 'down', 'up', 'mid']
    tr_t = PM.Track(8, 12, loop=False)
    yt, vt = PM.hop(tr_t, [(0.075, 105.0)], [(0.0, 0.05, 3.0, 0.075)], g=520.0, freq=4.0, zeta=0.4,
                    kicks=[(0.2, 62.0), (0.45, 60.0)])
    yt = tr_t.frames(yt)
    vt = tr_t.frames(vt)
    yt = yt + (14.0 - yt[-1]) * np.clip((np.arange(8) - 1) / 6.0, 0, 1) ** 2      # arrive exactly at fly height
    take = []
    for f in range(8):
        sq = int(round(-yt[f])) if yt[f] < 0 else -min(2, int(abs(vt[f]) * 0.02))
        if f == 0:
            sq = 3                                         # gathered deep for the jump
        take.append(dict(squash=max(-2, min(3, sq)), wing=wk[f], air=f >= 2, dy=-int(round(max(0.0, yt[f]))),
                         tail=0.15 if f == 1 else (0.12 if wk[f] == 'down' else 0.1),
                         tspread=[0.0, 0.5, 0.8, 1.0, 1.0, 1.0, 1.0, 1.0][f]))
    rec('takeoff', [dict(d, pad=P) for d in take], 12, loop=False, anchor=(A[0], A[1] + P),
        note='one-shot: rises 14 px in the frame and ends where the fly loop holds him')
    # landing: he brakes with his wings spread (drag), drops the last bit, his legs take the impact
    # (squashed, a frame held), rebound, and he fluffs and settles
    tr_l = PM.Track(9, 12, loop=False)
    yl = np.zeros(tr_l.N)
    vl = np.zeros(tr_l.N)
    y_, v_ = 14.0, -40.0
    w_ = 2 * math.pi * 3.4
    for s_ in range(tr_l.N):
        yl[s_], vl[s_] = y_, v_
        a_ = (-300.0 - 3.8 * v_) if y_ > 0 else (w_ * w_ * (0.0 - y_) - 2 * 0.36 * w_ * v_)
        v_ += a_ / 120.0
        y_ += v_ / 120.0
    lw = ['up', 'brake', 'brake', 'brake', 'lift', 'half', 'half', 'fold', 'fold']
    land = []
    for f in range(9):
        s_ = f * tr_l.spf
        yy = yl[s_]
        low = PM.window_peak(tr_l, yl, f)
        if yy < 1.0 and low < min(yy, -0.4):
            yy = low
        air = yy > 0.5
        land.append(dict(wing=lw[f], air=air and f < 2, dy=-int(round(max(0.0, yy))),
                         squash=max(0, min(4, int(round(-yy)))) if yy < 0 else 0,
                         tail=-0.06 if air else 0.12, tspread=1.0 if air else max(0.0, 0.6 - 0.15 * (f - 4)),
                         fluff=0.8 if f == 6 else (0.4 if f == 7 else 0.0)))
    rec('land', [dict(d, pad=P) for d in land], 12, loop=False, anchor=(A[0], A[1] + P),
        note='one-shot: starts at the fly loop height')
    for name, frames, fps, loop, anchor, note in out:
        record('crow', 'crow', name, frames, fps, anchor, 'left' if name == 'hop_left' else 'right', extra=CROW_SP,
               loop=loop, note=note)


# ---------------------------------------------------------------- the close-up: facing you, perched
CC_W = CC_H = 160
CC_CX = 80.0
# the body's half-width by row, traced from the 3D model seen from the front (the collar rises from the
# sides of the head to the shoulders, the ball is widest a little below the middle)
CC_BODY_HW = [(29, 22), (30, 27), (31, 31), (32, 35), (34, 40), (36, 44), (38, 48), (40, 51), (43, 54), (47, 56.5),
           (52, 58.5), (60, 61), (70, 63), (84, 65), (96, 64), (104, 61), (110, 59), (116, 56), (122, 52.5),
           (128, 47.5), (134, 45), (138, 43), (142, 37.5), (146, 31), (149, 23)]
CC_HEAD = (80.0, 34.0, 21.0, 20.0)           # centre x, y, radii
CC_EYES = ((61.5, 32.5), (98.5, 32.5))
CC_CH = ['char0', 'char1', 'char2', 'ash2', 'ash3', 'ash4']           # charcoal plumage, dark to lit


def _cc_hw_at(y, k=1.0):
    ys = [p[0] for p in CC_BODY_HW]
    if y < ys[0] or y > ys[-1]:
        return 0.0
    return float(np.interp(y, ys, [p[1] for p in CC_BODY_HW])) * k


def _cc_body_mask(k=1.0, dy=0.0):
    yy, xx = np.mgrid[0:CC_H, 0:CC_W]
    m = np.zeros((CC_H, CC_W), bool)
    for y in range(CC_H):
        hw = _cc_hw_at(y - dy, k)
        if hw > 0:
            m[y] = np.abs(xx[y] + 0.5 - CC_CX) <= hw
    return m


def _cc_shade(x, y):
    u, v = (x - CC_CX) / 68.0, (y - 86.0) / 66.0
    return -0.55 * u - 0.68 * v + 0.48 * math.sqrt(max(0.0, 1 - u * u - v * v))


def _cc_darker(rgb):
    """One step down the colour's own ramp (ash2 drops to char2, skipping ash1, which is char2's twin)."""
    key = tuple(int(v) for v in rgb[:3])
    if key == tuple(PAL['ash2']):
        return PAL['char2']
    return pixel.step(key, -1)


def _cc_feather(a, clip, x0, y0, ang, L, w, ramp, base, lit_tip=True, shadow=True, lit_edge=True, dark_edge=True,
            lit_ramp=None):
    """One pointed feather hanging from its root (x0, y0) toward `ang` (radians, screen y down): widest a third
    of the way down, tapering to a point. The edge toward the light is a step lighter, the far edge a step
    darker, the root a step darker where the feather above overlaps it; a soft shadow under the tip."""
    ca, sa = math.cos(ang), math.sin(ang)
    xa, xb = int(min(x0, x0 + ca * L) - w - 2), int(max(x0, x0 + ca * L) + w + 3)
    ya, yb = int(min(y0, y0 + sa * L) - w - 2), int(max(y0, y0 + sa * L) + w + 3)
    xa, ya, xb, yb = max(0, xa), max(0, ya), min(CC_W, xb), min(CC_H, yb)
    if xb <= xa or yb <= ya:
        return
    yy, xx = np.mgrid[ya:yb, xa:xb]
    dx, dy = xx + 0.5 - x0, yy + 0.5 - y0
    u = dx * ca + dy * sa
    v = -dx * sa + dy * ca
    t = u / L
    half = (w / 2) * np.clip(np.sin(np.pi * np.clip(t, 0, 1) ** 0.75), 0, 1) ** 0.7
    m = (t >= 0) & (t <= 1) & (np.abs(v) <= half) & clip[ya:yb, xa:xb]
    sub = a[ya:yb, xa:xb]
    if shadow:
        sm = (t > 0.55) & (t <= 1.18) & (np.abs(v) <= np.maximum(half, 1.2) + 0.3) & ~m & (sub[..., 3] > 0)
        sm &= clip[ya:yb, xa:xb]
        for yy_, xx_ in zip(*np.nonzero(sm)):          # a ramp step darker, never a blend
            sub[yy_, xx_, :3] = _cc_darker(sub[yy_, xx_, :3])
    # which edge faces the light: the edge normal is +/- the across axis
    nx_l, ny_l = -sa, ca                       # +v direction in screen space
    lit_side = 1 if (nx_l * -0.6 + ny_l * -0.8) > 0 else -1
    idx = np.full(u.shape, base)
    edge = np.abs(v) > half - 1.0
    idx = np.where(edge & (np.sign(v) == lit_side) & lit_edge, base + 1, idx)
    if dark_edge:
        idx = np.where(edge & (np.sign(v) == -lit_side), base - 1, idx)
    idx = np.where(t < 0.22, np.minimum(idx, max(0, base - 1)), idx)
    if lit_tip:
        idx = np.where((t > 0.72) & (np.sign(v) != -lit_side), np.maximum(idx, base + 1), idx)
    idx = np.clip(idx, 0, len(ramp) - 1)
    cols = np.array([_pc(c) for c in ramp], np.uint8)
    if lit_ramp is not None:                   # the lit edge and tip catch the violet-blue sheen instead
        lit = idx > base
        cols2 = np.array([_pc(c) for c in lit_ramp], np.uint8)
        out = cols[idx]
        out[lit] = cols2[np.clip(idx, 0, len(lit_ramp) - 1)[lit]]
        sub[m, :3] = out[m]
    else:
        sub[m, :3] = cols[idx[m]]
    sub[m, 3] = 255


def _cc_scallop(a, clip, cx, cy, rx, ry, ramp, base):
    """A short rounded belly feather: a lit upper-left rim, a dark lower rim where it overlaps the next row."""
    xa, xb = max(0, int(cx - rx - 2)), min(CC_W, int(cx + rx + 3))
    ya, yb = max(0, int(cy - ry - 2)), min(CC_H, int(cy + ry + 3))
    yy, xx = np.mgrid[ya:yb, xa:xb]
    u, v = (xx + 0.5 - cx) / rx, (yy + 0.5 - cy) / ry
    d = u * u + v * v
    m = (d <= 1) & clip[ya:yb, xa:xb]
    sub = a[ya:yb, xa:xb]
    idx = np.full(u.shape, base)
    idx = np.where((d > 0.5) & (v > 0.25), base - 1, idx)
    idx = np.where((d > 0.45) & (u + v < -0.5), base + 1, idx)
    idx = np.clip(idx, 0, len(ramp) - 1)
    cols = np.array([_pc(c) for c in ramp], np.uint8)
    sub[m, :3] = cols[idx[m]]
    sub[m, 3] = 255


CC_SH = ['char0', 'char1', 'gloss1', 'gloss2', 'gloss3', 'gloss4']    # the violet-blue sheen near the silhouette
CC_SHL = ['char0', 'char1', 'gloss2', 'gloss2', 'gloss3', 'gloss3']   # a lit edge catching the sheen


def _cc_tone(x, y, hw, belly=False):
    """Ramp and base index for a feather whose middle is at (x, y): charcoal, a step lighter where the light falls
    (upper left) and sinking to near-black under the chest; the violet-blue sheen takes over near the silhouette."""
    s = _cc_shade(x, y)
    base = 1 + int(s > 0.42) + int(s > 0.86)
    edge = abs(x - CC_CX) / max(hw, 1)
    if edge > 0.86 and y > 36 and not belly:
        return CC_SH, 1 + int(x < CC_CX and s > 0.3)
    return CC_CH, base


def _cc_perch(a):
    yy, xx = np.mgrid[0:CC_H, 0:CC_W]
    m = (yy >= 150) & (yy <= 157) & (xx >= 10) & (xx <= 149)
    m &= ~(((xx == 10) | (xx == 149)) & ((yy == 150) | (yy == 157)))
    a[m, :3] = _pc('ash5')
    a[m & (yy <= 151), :3] = _pc('ash6')
    a[m & (yy == 150) & (xx > 20) & (xx < 60), :3] = _pc('ash7')
    a[m & (yy >= 155), :3] = _pc('ash4')
    a[m & (yy == 157), :3] = _pc('ash3')
    for gx in range(14, 146, 11):                      # bark grain and lichen
        g = (yy == 153 + (gx // 11) % 2) & (xx >= gx) & (xx <= gx + 6)
        a[m & g, :3] = _pc('ash4')
    for (lx, ly) in ((24, 151), (25, 151), (26, 152), (118, 151), (119, 151), (131, 152), (132, 152), (72, 156)):
        if m[ly, lx]:
            a[ly, lx, :3] = _pc('ashleaf3')
    a[m, 3] = 255


def crow_close(expr='neutral', beak=0.0, blink=False, breath=0.0, ember=False, smoke=0.0, ring=None, shake=0,
               fluff=None):
    E = CLOSE_EXPR[expr]
    fl = E['fluff'] if fluff is None else fluff
    a = new(CC_W, CC_H)
    _cc_perch(a)
    k = 1.0 + 0.012 * breath + 0.025 * fl
    bm = _cc_body_mask(k)
    clip = np.zeros_like(bm)
    from scipy import ndimage as ndi
    clip = ndi.binary_dilation(bm, iterations=3)
    yy, xx = np.mgrid[0:CC_H, 0:CC_W]
    # base body: near-black, a step up only where the light falls on the upper chest
    for y, x in zip(*np.nonzero(bm)):
        sv = _cc_shade(x + 0.5, y + 0.5)
        a[y, x, :3] = _pc(CC_CH[int(sv > 0.0) + int(sv > 0.55)])
        a[y, x, 3] = 255
    # the belly: soft dark feathers in loose staggered rows, only their lit edges showing on the near-black, the
    # lowest poking out of the silhouette
    for r in range(9):
        y = 100 + r * 5.6
        hw = _cc_hw_at(y + 3, k)
        sp = 9.5
        n = int(hw * 2 / sp)
        for j in range(n + 1):
            h_, h2 = _hash(r, j, 7), _hash(r, j, 8)
            x = CC_CX - hw + 4 + j * sp + (r % 2) * sp / 2 + (h_ - 0.5) * 4
            if abs(x - CC_CX) > hw - 1:
                continue
            sv = _cc_shade(x, y + 4)
            ang = math.pi / 2 + (x - CC_CX) / hw * 0.45 + (h_ - 0.5) * 0.35
            _cc_feather(a, clip, x, y + (h2 - 0.5) * 3, ang, 9 + 3 * h2, 6.5 + 2 * h_, CC_CH, int(sv > 0.12), lit_tip=sv > 0.12)
    _cc_wings(a, clip, k)
    # the collar: tiers of pointed feathers fanning out and down from the neck; outer tiers first so each
    # inner tier lies over the roots of the one below; their tips hang in a ragged edge over the belly. The two
    # innermost tiers go on after the head so the collar swallows the chin.
    tiers = [(76, 9.0, 18), (68, 8.5, 17), (60, 8.0, 16), (52, 7.5, 15), (44, 7.0, 14), (37, 6.5, 13), (30, 6.0, 12),
             (24, 5.5, 10)]
    for ti in range(6):
        _cc_collar_tier(a, clip, bm, k, fl, ti, tiers[ti])
    _cc_edge_tufts(a, k)
    _cc_despeckle(a)
    hdx, hdy = shake, -int(breath > 1.0)
    lay = new(CC_W, CC_H)
    _cc_head(lay, E, blink=blink, expr=expr)
    _cc_comp(a, lay, hdx, hdy)
    mh = lay[..., 3] > 0
    mh = np.roll(np.roll(mh, hdx, 1), hdy, 0)
    chin = np.roll(mh, 1, 0) & ~mh & (a[..., 3] > 0) & (yy > CC_HEAD[1] + 8)
    a[chin, :3] = _pc('char0')
    before = a.copy()
    for ti in (6, 7):
        _cc_collar_tier(a, clip, bm, k, fl, ti, tiers[ti], ox=hdx * 0.5)
    keep = mh & (np.all(a == before, axis=-1))
    _cc_despeckle(a, 1)
    a[keep] = before[keep]
    _cc_feet(a)
    lay = new(CC_W, CC_H)
    _cc_beak(lay, beak)
    pipe_xy = _cc_pipe(lay, E, beak=beak, ember=ember)
    _cc_comp(a, lay, hdx, hdy)
    pipe_xy = (pipe_xy[0] + hdx, pipe_xy[1] + hdy)
    a = outline(a)
    _cc_after_outline(a, pipe_xy, ember=ember, smoke=smoke, ring=ring)
    return a


def _cc_despeckle(a, passes=2):
    """Hand-cleanup: a plumage pixel unlike all eight of its neighbours is a speck, not a feather; it takes the
    colour most of its opaque neighbours share."""
    H_, W_ = a.shape[:2]
    for _ in range(passes):
        key = (a[..., 0].astype(np.int64) << 16) | (a[..., 1].astype(np.int64) << 8) | a[..., 2]
        key = np.where(a[..., 3] > 0, key, -1)
        kp = np.pad(key, 1, constant_values=-1)
        same = np.zeros((H_, W_), int)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx or dy:
                    same += kp[1 + dy:H_ + 1 + dy, 1 + dx:W_ + 1 + dx] == key
        lone = (key >= 0) & (same == 0)
        if not lone.any():
            break
        src = a.copy()
        for y, x in zip(*np.nonzero(lone)):
            cnt = {}
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy_, xx_ = y + dy, x + dx
                    if (dx or dy) and 0 <= yy_ < H_ and 0 <= xx_ < W_ and src[yy_, xx_, 3] > 0:
                        k_ = tuple(src[yy_, xx_, :3])
                        cnt[k_] = cnt.get(k_, 0) + (2 if dx == 0 or dy == 0 else 1)
            if cnt:
                a[y, x, :3] = max(cnt.items(), key=lambda t: t[1])[0]


def _cc_comp(a, lay, dx, dy):
    lay = np.roll(np.roll(lay, dx, 1), dy, 0)
    m = lay[..., 3] > 0
    a[m] = lay[m]


def _cc_collar_tier(a, clip, bm, k, fl, ti, tier, ox=0.0):
    r, w, L = tier
    nx, ny = CC_CX + ox, 30.0
    r *= (1 + 0.04 * fl)
    L *= (1 + 0.15 * fl)
    n = int(math.pi * r / (w * 0.85))
    for j in range(n + 1):
        h1, h2, h3 = _hash(ti, j, 1), _hash(ti, j, 2), _hash(ti, j, 3)
        th = math.radians(-14) + math.radians(208) * (j + 0.5 * (ti % 2) + (h1 - 0.5) * 0.5) / n
        rr = r + (h2 - 0.5) * 4
        fx, fy = nx + math.cos(th) * rr * 1.02, ny + math.sin(th) * rr * 0.86
        if fy < 29 or fy > 110 or not bm[min(CC_H - 1, int(fy)), min(CC_W - 1, max(0, int(fx)))]:
            continue
        ang = math.atan2(math.sin(th) * 0.5 + 0.95, math.cos(th) * 0.75) + (h3 - 0.5) * 0.3
        hw = _cc_hw_at(fy, k)
        mx, my = fx + math.cos(ang) * L * 0.5, fy + math.sin(ang) * L * 0.5
        ramp, base = _cc_tone(mx, my, hw)
        lr = None
        if ramp is CC_CH and h2 > 0.9 and 40 < fy < 80 and abs(fx - CC_CX) < 40:
            base = 3                                        # a few ash-grey feathers
        elif ramp is CC_CH and base <= 2 and _hash(ti, j, 4) < 0.4:
            lr = CC_SHL                                        # the sheen on a lit edge
        _cc_feather(a, clip, fx, fy, ang, L * (0.95 + 0.35 * h3), w * (0.9 + 0.3 * h1), ramp, base,
                dark_edge=_hash(ti, j, 5) > 0.35, lit_ramp=lr)


def _cc_edge_tufts(a, k):
    """Feather tips breaking the silhouette: down the sides and along the bottom, so the ball reads as plumage."""
    from scipy import ndimage as ndi
    clip = ndi.binary_dilation(_cc_body_mask(k), iterations=4)
    for sgn in (-1, 1):
        for j in range(15):
            y = 44 + j * 7 + (_hash(j, sgn, 21) - 0.5) * 3
            hw = _cc_hw_at(y, k)
            if hw < 20:
                continue
            x = CC_CX + sgn * (hw - 4)
            ang = math.pi / 2 - sgn * (1.05 - 0.75 * (y - 44) / 100.0)
            ramp, base = _cc_tone(x, y, hw)
            _cc_feather(a, clip, x, y, ang, 9 + 3 * _hash(j, sgn, 22), 4.5, ramp, base, shadow=False)
    for j in range(9):
        x = CC_CX - 34 + j * 8.5 + (_hash(j, 5, 23) - 0.5) * 3
        hw = _cc_hw_at(140, k)
        if abs(x - CC_CX) > hw:
            continue
        yb = max(y_ for y_ in range(CC_H) if abs(x - CC_CX) <= _cc_hw_at(y_, k)) if any(abs(x - CC_CX) <= _cc_hw_at(y_, k) for y_ in range(CC_H)) else 140
        ang = math.pi / 2 + (x - CC_CX) / 60.0
        _cc_feather(a, clip, x, yb - 6, ang, 9 + 2 * _hash(j, 5, 24), 5, CC_CH, 0, shadow=False)


def _cc_wings(a, clip, k):
    """The folded wings at the sides: rows of rounded covert scales following the silhouette, the sheen catching
    their rims, and three long primary tips hanging below them."""
    for sgn in (-1, 1):
        for r in range(13):
            y = 50 + r * 5.6
            hw = _cc_hw_at(y, k)
            for c in range(2):
                x = CC_CX + sgn * (hw - 3.5 - c * 7 - (r % 2) * 1.5)
                h_ = _hash(r, c, 11 + sgn)
                base = 1 + int(sgn < 0 and r < 9)
                if c == 1:
                    base = max(1, base - 1)
                _cc_scallop(a, clip, x, y + (h_ - 0.5), 4.2, 3.6, CC_SH, base)
        for j in range(3):                                # the primary tips
            y0 = 112 + j * 3
            hw = _cc_hw_at(y0, k)
            x0 = CC_CX + sgn * (hw - 4 - j * 4)
            ang = math.pi / 2 + sgn * (0.25 - j * 0.12)
            _cc_feather(a, clip, x0, y0, ang, 20 - j * 3, 6, CC_SH, 1, lit_tip=True)


def _cc_feet(a):
    """Two feet gripping the perch: three stout grey toes splayed forward over its top edge, scaled in bands, the
    lit side to the left, outlined dark against the pale wood, dark hooked claws over its front."""
    toes = []
    for fx in (61, 96):
        for dx0, dx1 in ((-2, -4), (1, 1), (4, 6)):
            pts = []
            for kk in range(6):
                y = 147 + kk
                x = int(round(fx + dx0 + (dx1 - dx0) * kk / 5.0))
                pts.append((x, y, kk))
            toes.append(pts)
    occ = set()
    for pts in toes:
        for (x, y, kk) in pts:
            occ.add((x, y)); occ.add((x + 1, y))
    for pts in toes:                                     # the outline first, where it falls on the perch
        for (x, y, kk) in pts:
            for (ox, c) in ((-1, 'char1'), (2, 'char0')):
                if (x + ox, y) not in occ and y >= 149:
                    px(a, x + ox, y, c)
    for pts in toes:
        for (x, y, kk) in pts:
            band = kk % 3 == 1
            px(a, x, y, 'ash6' if band else 'ash5')
            px(a, x + 1, y, 'ash4' if band else 'ash3')
        x, y, _ = pts[-1]
        px(a, x, y + 1, 'char0'); px(a, x + 1, y + 1, 'char0')
        px(a, x + (1 if x > pts[0][0] else 0), y + 2, 'char0')


def _cc_head(a, E, blink=False, expr='neutral'):
    hx, hy, rx, ry = CC_HEAD
    yy, xx = np.mgrid[0:CC_H, 0:CC_W]
    u, v = (xx + 0.5 - hx) / rx, (yy + 0.5 - hy) / ry
    d = u * u + v * v
    mh = d <= 1.0
    nz = np.sqrt(np.clip(1 - d, 0, 1))
    sh = -0.55 * u - 0.68 * v + 0.48 * nz
    idx = (sh > -0.25).astype(int) + (sh > 0.5) + (sh > 0.8)
    cols = np.array([_pc(c) for c in ('char0', 'char1', 'char2', 'ash2', 'ash3')], np.uint8)
    a[mh, :3] = cols[idx[mh]]
    a[mh, 3] = 255
    rim = mh & (d > 0.78) & (u > 0.4) & (v < 0.55)                    # the violet sheen on the far side
    a[rim, :3] = _pc('gloss1')
    a[rim & (d > 0.9) & (v < 0.1) & (v > -0.6), :3] = _pc('gloss2')
    # eyes: small glossy black beads at the sides of the head with one crisp catchlight
    lid = 1.0 if blink else E['lid']
    br, bt = E['brow']
    for side, (ex, ey) in zip((-1, 1), CC_EYES):
        ex_i, ey_i = int(ex), int(ey)
        bead = [(ex_i + dx, ey_i + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
        for (x_, y_) in bead:
            px(a, x_, y_, 'ink0')
        for (x_, y_) in ((ex_i - 1, ey_i - 1), (ex_i + 1, ey_i - 1), (ex_i - 1, ey_i + 1), (ex_i + 1, ey_i + 1)):
            px(a, x_, y_, 'char0')
        if expr == 'surprised':
            for (x_, y_) in ((ex_i - 2, ey_i), (ex_i + 2, ey_i), (ex_i, ey_i - 2), (ex_i, ey_i + 2)):
                px(a, x_, y_, 'char0')
        if lid == 'happy':
            for (x_, y_) in bead:
                a[y_, x_, :3] = cols[idx[y_, x_]]
            for (x_, y_) in ((ex_i - 1, ey_i), (ex_i, ey_i - 1), (ex_i + 1, ey_i)):
                px(a, x_, y_, 'char0')
        elif lid and lid > 0.6:
            for (x_, y_) in bead:
                a[y_, x_, :3] = cols[idx[y_, x_]]
            for dx in (-1, 0, 1):
                px(a, ex_i + dx, ey_i + (1 if lid < 1 else 0), 'char0')
        else:
            px(a, ex_i - 1 if side < 0 else ex_i, ey_i - 1 if side < 0 else ey_i - 1, 'ash8')     # catchlight
            if lid and lid > 0.2:
                for dx in (-1, 0, 1):
                    px(a, ex_i + dx, ey_i - 1, 'char2')
                px(a, ex_i - 1, ey_i - 2, 'char0'); px(a, ex_i, ey_i - 2, 'char0'); px(a, ex_i + 1, ey_i - 2, 'char0')
        # the brow: a little ridge of feathers over the eye, which carries the expression
        for kk in range(7):
            uu = kk / 6.0
            x_ = ex - 3 + 6 * uu
            y_ = ey - 4 - 0.5 * br - 1.2 * math.sin(math.pi * uu) + side * bt * (uu - 0.5) * 0.9
            px(a, x_, y_, 'ash3' if side < 0 else 'char2')
            px(a, x_, y_ + 1, 'char0')


def _cc_beak(a, beak=0.0):
    """The beak, front on: a thick dark shield narrowing to a point. The facet left of the ridge takes the light
    (a glossy spot high on it), the right side stays near-black; open, the lower mandible drops below a dark
    mouth. Outlined dark on the shadow side, a step lighter on the lit side."""
    yy, xx = np.mgrid[0:CC_H, 0:CC_W]
    op = int(round(beak * 5.0))
    up = _poly_mask(CC_W, CC_H, [(74.5, 28.5), (85.5, 28.5), (86.8, 33), (86, 37.5), (84, 41.5), (82, 45), (80.5, 47.5),
                           (79.5, 47.5), (78, 45), (76, 41.5), (74, 37.5), (73.2, 33)])
    whole = up.copy()
    if op > 0:
        lo = _poly_mask(CC_W, CC_H, [(76, 43 + op), (84, 43 + op), (83, 46 + op), (80.6, 49.5 + op),
                               (79.4, 49.5 + op), (77, 46 + op)])
        mo = _poly_mask(CC_W, CC_H, [(74.6, 37.5), (85.4, 37.5), (84.5, 44 + op), (75.5, 44 + op)]) & ~up
        whole |= lo | mo
        a[mo, :3] = _pc('bark1'); a[mo, 3] = 255
        a[mo & (yy >= 44) & (np.abs(xx + 0.5 - 80) < 3), :3] = _pc('bark2')
        a[lo, :3] = _pc('char1'); a[lo, 3] = 255
        a[lo & (xx + 0.5 < 80), :3] = _pc('ash2')
        a[lo & (xx + 0.5 < 80) & (yy == 41 + op + 1), :3] = _pc('ash3')
    rx = 79.2 + (yy - 30) * 0.05                       # the ridge, leaning a touch to the right as it falls
    a[up, :3] = _pc('char1')
    a[up, 3] = 255
    a[up & (xx + 0.5 < rx - 0.5), :3] = _pc('ash2')      # the lit facet
    a[up & (xx + 0.5 < rx - 0.5) & (yy >= 30) & (yy <= 39) & (xx + 0.5 > 75.5), :3] = _pc('ash3')
    a[up & (np.abs(xx + 0.5 - rx) <= 0.5), :3] = _pc('ash4')
    a[up & (np.abs(xx + 0.5 - rx) <= 0.5) & (yy >= 32) & (yy <= 37), :3] = _pc('ash6')
    a[up & (np.abs(xx + 0.5 - rx - 1) <= 0.5), :3] = _pc('char2')
    a[up & (xx + 0.5 > 84.5), :3] = _pc('char0')
    # the outline: near-black on the shadow side and under the tip, char1 on the lit side
    from scipy import ndimage as ndi
    ring = ndi.binary_dilation(whole, structure=np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], bool)) & ~whole
    ring &= yy >= 29
    a[ring, :3] = _pc('char0')
    a[ring & (xx + 0.5 < 78) & (yy < 42), :3] = _pc('char1')
    a[ring, 3] = 255
    for kx in (-5, -3, -1, 2, 4):                      # nasal bristles combed down over the base of the beak
        for t in range(3):
            x_ = 80 + kx + kx / 5.0 * t * 0.6
            px(a, x_, 27 + t, 'char2' if (kx < 0 and t < 2) else 'char1')


def _cc_pipe(a, E, beak=0.0, ember=False):
    """The carved ashwood pipe: a slim curved stem from the left side of the beak down to a small silver-grey
    billiard bowl with two carved bands, a charred rim and the violet ember."""
    tilt = E['pipe']
    yy, xx = np.mgrid[0:CC_H, 0:CC_W]
    bx, by = 56.5, 51.0 + 4 * tilt                     # bowl centre-x, rim row
    p0, p1, p2 = (74.5, 39.5 + beak * 2), (64.5, 41.5 + 2 * tilt), (60.5, by + 5.5)
    for kk in range(30):
        t = kk / 29.0
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        m = np.hypot(xx + 0.5 - x, yy + 0.5 - y) <= 1.15
        a[m, :3] = _pc('char0' if t < 0.12 else 'ash5')
        if t >= 0.12:
            a[m & (yy + 0.5 < y - 0.3), :3] = _pc('ash6')
            a[m & (xx + 0.5 > x + 0.4) & (yy + 0.5 > y), :3] = _pc('ash4')
        a[m, 3] = 255
    prof = [3.0, 3.5, 3.8, 3.9, 4.0, 4.0, 3.9, 3.7, 3.4, 2.8, 1.8]
    bowl = np.zeros((CC_H, CC_W), bool)
    for kk, hw in enumerate(prof):
        bowl |= (yy == int(by) + kk) & (np.abs(xx + 0.5 - bx) <= hw)
    rel = xx + 0.5 - bx
    a[bowl, :3] = _pc('ash5')
    a[bowl & (rel < -1.0), :3] = _pc('ash6')
    a[bowl & (rel < -2.6), :3] = _pc('ash7')
    a[bowl & (rel > 1.6), :3] = _pc('ash4')
    a[bowl & (rel > 3.0), :3] = _pc('ash3')
    for band in (2, 4):                                # two carved bands near the top
        bm_ = bowl & (yy == int(by) + band)
        a[bm_, :3] = _pc('ash4')
        a[bm_ & (rel < -2.0), :3] = _pc('ash5')
    a[bowl & (yy == int(by)), :3] = _pc('char2')         # the charred rim
    a[bowl & (yy == int(by)) & (rel < -1.5), :3] = _pc('ash3')
    a[bowl, 3] = 255
    emb = (yy == int(by)) & (np.abs(rel) < 2.2)
    a[emb, :3] = _pc('spirit3')
    a[emb & (np.abs(rel) < 1.0), :3] = _pc('spirit5' if ember else 'spirit4')
    return bx, by


def _cc_after_outline(a, pipe_xy, ember=False, smoke=0.0, ring=None):
    bx, by = pipe_xy
    gx, gy = int(bx), int(by) - 1
    for kx in range(-2, 3):                            # the ember's glow over the rim
        if a[gy, gx + kx, 3] == 0 or kx in (-1, 0, 1):
            px(a, gx + kx, gy, 'spirit2' if abs(kx) == 2 else ('spirit4' if ember and kx == 0 else 'spirit3'))
    if ember:
        px(a, gx, gy - 1, 'spirit3')
    if smoke is not None:
        for kk in range(46):                           # a curl of smoke rising from the bowl
            u = kk / 46.0
            x_ = gx - 3 - 14 * u + 4.0 * math.sin(2 * math.pi * (u * 1.3 - smoke)) * (0.25 + u)
            y_ = gy - 2 - u * 46
            if u > 0.5 and (kk + int(round(smoke * 42))) % 7 == 0:
                continue
            xi, yi = int(round(x_)), int(round(y_))
            if 1 <= yi < CC_H - 1 and 1 <= xi < CC_W - 1:
                if a[yi, xi, 3] > 0:                   # seen against the dark plumage: a faint grey haze
                    px(a, xi, yi, 'mist1' if u < 0.3 else 'mist0')
                else:
                    px(a, xi, yi, 'mist5' if u < 0.45 else ('mist3' if u < 0.75 else 'mist2'))
    if ring is not None:
        rx_, ry_ = 92 + ring * 3, 42 - ring * 5
        rr = 3 + ring * 1.4
        for kk in range(48):
            t = 2 * math.pi * kk / 48
            xi, yi = int(round(rx_ + rr * math.cos(t))), int(round(ry_ + rr * 0.55 * math.sin(t)))
            if 1 <= yi < CC_H - 1 and 1 <= xi < CC_W - 1:
                px(a, xi, yi, 'mist6' if math.sin(t) < 0 else 'mist5')


def crow_close_all():
    """The close-up (160 x 160, facing you): idle (breathing, the collar rising and falling, a blink, a draw on the
    pipe), a talk loop for every expression, and a smoke ring."""
    out = []
    n = 16
    # breathing as a damped spring pulled by the lungs (quick in, slow out); the collar's feathers ride on
    # the chest a beat behind it
    tr = PM.Track(n, 8)
    br = PM.spring(tr, lambda t: 2.0 if t < 0.75 else 0.0, 0.9, 0.75)
    flc = PM.spring(tr, 0.0, 1.4, 0.4, force=-0.25 * tr.accel(br))
    brf, flf = tr.frames(br), tr.frames(flc)
    frames = [crow_close('neutral', breath=float(brf[f]), blink=f in (10, 11), smoke=f / n,
                            fluff=float(np.clip(0.15 + 0.08 * brf[f] + flf[f], 0.0, 0.5)), ember=f in (3, 4, 5))
              for f in range(n)]
    out.append(('idle', frames, 8, 'close-up facing the viewer, perched; anchor = the perch under the feet'))
    beaks = [0.0, 0.6, 1.0, 0.5, 0.0, 0.4, 0.0, 0.0]
    tr = PM.Track(8, 10)
    tb = tr.frames(PM.spring(tr, lambda t: 1.0 if 0.05 <= t < 0.35 else 0.0, 2.2, 0.6))   # a breath per phrase
    # laughing: each 'ha' kicks his head sideways; it swings back on its spring, overshooting
    sh = tr.frames(PM.spring(tr, 0.0, 3.6, 0.3, kicks=[(0.07, 26.0), (0.47, -22.0)]))
    for expr in CLOSE_EXPR:
        frames = [crow_close(expr, beak=b, blink=(i == 7 and expr not in ('laugh',)), smoke=i / 8,
                                shake=int(round(sh[i])) if expr == 'laugh' else 0, breath=0.5 * float(tb[i]),
                                ember=(expr == 'annoyed' and i in (4, 5))) for i, b in enumerate(beaks)]
        out.append(('talk_' + expr, frames, 10, None))
    frames = []
    for f, (em, rg, b) in enumerate([(False, None, 0), (True, None, 0), (True, None, 0), (True, None, 0),
                                     (False, 0, 0.4), (False, 1, 0.3), (False, 2, 0), (False, 3, 0), (False, 4, 0),
                                     (False, 5, 0), (False, 6, 0), (False, None, 0)]):
        frames.append(crow_close('smug' if rg is not None and rg > 1 else 'neutral', beak=b, ember=em, ring=rg,
                                    smoke=f / 12, breath=1.5 if em else 0))
    out.append(('smoke_ring', frames, 8, None))
    for name, frames, fps, note in out:
        record('crow', 'crow_close', name, frames, fps, (80, 157), 'front', extra=CROW_SP, note=note)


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


# ---------------------------------------------------------------- the deer, redrawn on real anatomy
# units: s = 1 is about 56 px to the antler tips; x forward (right), y up is negative, the ground is y = 0
DEER2_BODY = [(6, -36.5), (0, -35.2), (-6, -35.0), (-11, -35.6), (-15.5, -35.2), (-18.6, -33.2), (-19.8, -30),
              (-19.4, -26.8), (-17.6, -24.2), (-14.5, -22.4), (-11, -22.6), (-8, -24.6), (-4, -24.2), (1, -23.4),
              (5, -22.6), (8.5, -22.2), (11.2, -23.6), (13.2, -26.8), (13.6, -30.5), (11.5, -34.6)]
# legs at rest: joints from the top (inside the body) to the hoof
DEER2_CURVE = [(8.0, -37.0), (4.5, -35.6), (1.5, -35.1), (-4.0, -35.3), (-9.0, -35.7), (-13.5, -36.5), (-16.8, -35.6),
               (-19.2, -33.0), (-20.1, -30.0), (-19.4, -26.6), (-16.6, -23.6), (-12.6, -22.7), (-9.0, -24.8),
               (-5.0, -24.6), (0.0, -23.6), (4.5, -22.6), (8.6, -22.4), (11.6, -23.8), (13.6, -26.8), (14.2, -30.6),
               (13.2, -34.0), (10.8, -36.4)]


def _catmull(pts, n=6):
    out = []
    P = pts + pts[:3]
    for i in range(len(pts)):
        p0, p1, p2, p3 = P[i - 1] if i else pts[-1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 +
                                    (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in range(2)))
    return out


DEER2_BODY = _catmull(DEER2_CURVE)
DEER2_FORE = [(9.0, -30.0), (7.4, -22.6), (8.5, -12.2), (8.0, -3.2), (8.9, 0.0)]       # shoulder elbow knee fetlock hoof
DEER2_HIND = [(-14.0, -30.0), (-10.4, -23.4), (-15.8, -13.0), (-14.6, -3.2), (-13.7, 0.0)]  # hip stifle hock fetlock hoof
DEER2_FORE_R = [2.6, 1.9, 1.15, 0.8, 0.9]
DEER2_HIND_R = [3.2, 2.2, 1.2, 0.85, 0.95]
# dapples: irregular in size and spacing, in loose rows that follow the curve of the back (x, y, size)
DEER2_DAPPLES = [(-15.6, -33.3, 0.8), (-12.4, -33.0, 0.6), (-9.6, -32.6, 0.9), (-6.1, -32.4, 0.6), (-3.4, -32.5, 0.8),
                 (0.2, -32.6, 0.5), (3.1, -33.0, 0.7), (-17.0, -30.6, 0.6), (-13.6, -30.2, 0.9), (-10.8, -29.8, 0.5),
                 (-7.6, -29.6, 0.8), (-4.6, -29.4, 0.6), (-1.2, -29.5, 0.9), (2.4, -29.9, 0.5), (5.0, -30.5, 0.6),
                 (-14.6, -27.4, 0.5), (-11.6, -27.0, 0.7), (-8.4, -27.0, 0.5), (-5.2, -26.7, 0.7), (-1.8, -26.6, 0.5),
                 (1.6, -26.9, 0.6), (-18.0, -28.0, 0.5)]


def _deer2_leg_joints(base, fore, dx, lift, tuck):
    """Joints of one leg for a step: the hoof moves by (dx, lift), each joint by a share of that growing down
    the leg, and a lifted leg folds - the carpus kicks back for a foreleg, the hock comes forward for a hind."""
    out = []
    n = len(base)
    for k, (x, y) in enumerate(base):
        w = k / (n - 1)
        x2, y2 = x + dx * w, y - lift * w
        if fore:
            bend = [(0, 0), (0.3, -0.5), (1.4, -1.6), (-1.6, -2.6), (-2.2, -2.2)][k]
        else:
            bend = [(0, 0), (0.6, -0.6), (1.8, -1.4), (2.4, -2.4), (2.6, -2.0)][k]
        out.append((x2 + bend[0] * tuck, y2 + bend[1] * tuck))
    return out


def deer2(p, s=1.0, silhouette=False):
    q = dict(dx=0.0, dy=0.0, neck=58, head=-32, ear=140, ear2=None, tail=False, glow=0.0, leaf_sway=0, nlen=14.5,
             legs=((0, 0, 0), (0, 0, 0), (0, 0, 0), (0, 0, 0)))
    q.update(p)
    W, H = int(round(80 * s)) + 6, int(round(76 * s)) + 6
    a = new(W, H)
    gx, gy = W / 2 + 1 * s, H - 3

    def S(x, y):
        return (gx + (x + q['dx']) * s, gy + (y + q['dy']) * s)

    def T(pt):
        return (gx + pt[0] * s, gy + pt[1] * s)
    yy, xx = np.mgrid[0:H, 0:W]
    (nf, ff, nh, fh) = q['legs']

    def leg(fore, near, step):
        base = DEER2_FORE if fore else DEER2_HIND
        js = _deer2_leg_joints([(x + q['dx'] + (0 if near else 1.6), y + q['dy']) for x, y in base[:1]] +
                               [(x + (0 if near else 1.6), y) for x, y in base[1:]], fore, *step)
        js[0] = (base[0][0] + q['dx'] + (0 if near else 1.6), base[0][1] + q['dy'])
        js[1] = (js[1][0] + q['dx'] * 0.8, js[1][1] + q['dy'] * 0.8)
        js[2] = (js[2][0] + q['dx'] * 0.5, js[2][1] + q['dy'] * 0.5)
        rad = DEER2_FORE_R if fore else DEER2_HIND_R
        m = np.zeros((H, W), bool)
        for k in range(len(js) - 1):
            m |= _seg_mask(W, H, T(js[k]), T(js[k + 1]), rad[k] * s, rad[k + 1] * s)
        for k in (2, 3):                                   # knobbly joints: carpus / hock, fetlock
            m |= _ell(W, H, *T(js[k]), rad[k] * s * 1.15, rad[k] * s * 1.0)[0]
        hx, hy = T(js[-1])                                 # a small pointed hoof
        m |= _poly_mask(W, H, [(hx - 0.9 * s, hy - 1.2 * s), (hx + 0.9 * s, hy - 1.2 * s), (hx + 1.5 * s, hy),
                               (hx - 0.8 * s, hy)])
        return m, js
    legm = {}
    for key, fore, near, step in (('ff', True, False, ff), ('fh', False, False, fh), ('nh', False, True, nh),
                                  ('nf', True, True, nf)):
        legm[key] = leg(fore, near, step)
    body = _poly_mask(W, H, [S(x, y) for x, y in DEER2_BODY])
    sh_m = _ell(W, H, *S(8.6, -29.5), 5.4 * s, 6.8 * s)[0]           # shoulder
    th_m = _ell(W, H, *S(-14.0, -28.5), 6.0 * s, 6.6 * s)[0]         # haunch / thigh
    body |= sh_m | th_m
    na, ha = math.radians(q['neck']), math.radians(q['head'])
    nb = S(10.8, -32.0)
    ne = (nb[0] + math.cos(na) * q['nlen'] * s, nb[1] - math.sin(na) * q['nlen'] * s)
    nc = ((nb[0] + ne[0]) / 2 - math.sin(na) * 1.6 * s, (nb[1] + ne[1]) / 2 - math.cos(na) * 1.6 * s)
    top_pts, bot_pts = [], []
    for k in range(13):                                     # the crest and the throat, an S along the neck
        t = k / 12.0
        cx_ = (1 - t) ** 2 * nb[0] + 2 * (1 - t) * t * nc[0] + t * t * ne[0]
        cy_ = (1 - t) ** 2 * nb[1] + 2 * (1 - t) * t * nc[1] + t * t * ne[1]
        tx_ = 2 * (1 - t) * (nc[0] - nb[0]) + 2 * t * (ne[0] - nc[0])
        ty_ = 2 * (1 - t) * (nc[1] - nb[1]) + 2 * t * (ne[1] - nc[1])
        ln_ = math.hypot(tx_, ty_) + 1e-6
        nx_, ny_ = -ty_ / ln_, tx_ / ln_
        if ny_ > 0:
            nx_, ny_ = -nx_, -ny_
        wt = (5.0 * (1 - t) + 2.3 * t) * s
        wb = (5.2 * (1 - t) + 2.5 * t + 0.9 * math.exp(-((t - 0.8) / 0.12) ** 2)) * s
        top_pts.append((cx_ + nx_ * wt, cy_ + ny_ * wt))
        bot_pts.append((cx_ - nx_ * wb, cy_ - ny_ * wb))
    neck = _poly_mask(W, H, top_pts + bot_pts[::-1]) | _ell(W, H, ne[0], ne[1], 2.6 * s, 2.6 * s)[0]
    hd = (math.cos(ha), -math.sin(ha))
    nrm = (-hd[1], hd[0])
    if nrm[1] > 0:
        nrm = (-nrm[0], -nrm[1])
    poll = (ne[0] + hd[0] * 0.6 * s, ne[1] + hd[1] * 0.6 * s)
    muz = (poll[0] + hd[0] * 8.6 * s, poll[1] + hd[1] * 8.6 * s)
    head = _seg_mask(W, H, poll, muz, 3.1 * s, 1.45 * s)
    head |= _ell(W, H, muz[0] - hd[0] * 0.2 * s, muz[1] - hd[1] * 0.2 * s, 1.75 * s, 1.6 * s)[0]   # a soft muzzle
    jaw = _seg_mask(W, H, (poll[0] - nrm[0] * 1.2 * s, poll[1] - nrm[1] * 1.2 * s),
                    (poll[0] + hd[0] * 4 * s - nrm[0] * 1.3 * s, poll[1] + hd[1] * 4 * s - nrm[1] * 1.3 * s), 2.4 * s, 1.6 * s)
    head |= jaw
    ears = []
    for k, ang in enumerate((q['ear'] + 18, q['ear2'] if q['ear2'] is not None else q['ear'])):
        e0 = (poll[0] - hd[0] * 0.8 * s + nrm[0] * 2.2 * s, poll[1] - hd[1] * 0.8 * s + nrm[1] * 2.2 * s)
        ea = math.radians(ang) + ha
        e1 = (e0[0] + math.cos(ea) * 6.2 * s, e0[1] - math.sin(ea) * 6.2 * s)
        em = ((e0[0] * 0.45 + e1[0] * 0.55), (e0[1] * 0.45 + e1[1] * 0.55))
        ears.append((_seg_mask(W, H, e0, em, 0.7 * s, 1.75 * s) | _seg_mask(W, H, em, e1, 1.75 * s, 0.35 * s), e0, e1))
    tb = S(-19.0, -32.0)
    tt = S(-21.0, -29.0) if not q['tail'] else S(-20.6, -36.5)
    tail = _seg_mask(W, H, tb, tt, 1.5 * s + 0.3, 1.0 * s + 0.3)
    if silhouette:
        allm = body | neck | head | tail
        for v in legm.values():
            allm |= v[0]
        for e in ears:
            allm |= e[0]
        a[allm, :3] = 20
        a[allm, 3] = 255
        return a
    # ---- paint. far legs first, darker
    for key in ('ff', 'fh'):
        m, js = legm[key]
        a[m, :3] = PAL['ash2']
        a[m, 3] = 255
        a[m & ~np.roll(m, -1, 1), :3] = PAL['ash1']
        hx, hy = T(js[-1])
        hm = m & (yy + 0.5 > hy - 1.3 * s)
        a[hm, :3] = PAL['char1']
    # the tail (the white flag beneath when raised)
    a[tail, :3] = PAL['ash3']
    a[tail, 3] = 255
    if q['tail']:
        tw = _seg_mask(W, H, (tb[0] - 0.7 * s, tb[1] + 0.8 * s), (tt[0] - 0.6 * s, tt[1] + 0.8 * s), 1.2 * s, 0.8 * s)
        a[tw, :3] = PAL['silroot5']
    # the body as rounded volumes - ribcage, shoulder, haunch - each lit from the upper left in five tones; the
    # muscle edges show only as a change of tone where one volume turns away beside the next
    COAT = np.array([PAL[c] for c in ('ash1', 'ash2', 'ash3', 'ash4', 'ash5', 'ash6')], np.uint8)

    def vol(m, cx, cy, rx, ry, lift=0.0):
        u, v = (xx + 0.5 - cx) / rx, (yy + 0.5 - cy) / ry
        d2 = np.clip(u * u + v * v, 0, 1)
        shv = -0.55 * u - 0.68 * v + 0.48 * np.sqrt(1 - d2) + lift
        idx = np.digitize(shv, [-0.42, -0.12, 0.18, 0.46, 0.74])
        idx = np.where((v > 0.62) & (idx < 2), idx + 1, idx)            # reflected light under the form
        a[m, :3] = COAT[idx[m]]
        a[m, 3] = 255
        return idx
    vol(body, *S(-3.0, -30.0), 18.5 * s, 8.5 * s)
    vol(sh_m & body, *S(8.4, -30.0), 6.2 * s, 7.4 * s, 0.05)
    vol(th_m & body, *S(-14.2, -29.0), 6.8 * s, 7.4 * s, 0.05)
    belly = body & (yy + 0.5 > gy + (q['dy'] - 25.2) * s) & ~th_m & ~sh_m
    a[belly, :3] = PAL['silroot2']                       # the pale belly, with reflected light along its edge
    a[belly & (yy + 0.5 > gy + (q['dy'] - 24.0) * s), :3] = PAL['silroot3']
    top = body & ~np.roll(body, 1, 0)
    spine = (np.roll(top, 1, 0) | np.roll(top, 2, 0) | (np.roll(top, 3, 0) if s > 1.2 else False)) & body & ~top
    a[spine & (xx + 0.5 < S(9, 0)[0]) & (xx + 0.5 > S(-17, 0)[0]), :3] = PAL['ash3']   # darker along the spine
    a[top, :3] = PAL['ash5']
    rp = _ell(W, H, *S(-18.4, -29.8), 2.6 * s, 4.2 * s)[0] & body
    a[rp, :3] = PAL['silroot5']                          # the white rump patch, bordered dark
    a[rp & (xx + 0.5 > S(-17.2, 0)[0]), :3] = PAL['silroot4']
    rb = _ell(W, H, *S(-17.6, -29.8), 3.4 * s + 0.6, 4.9 * s + 0.6)[0] & body & ~rp & (xx + 0.5 > S(-18, 0)[0])
    a[rb, :3] = PAL['char2']
    if s > 1.2:                                          # short hair clusters following each volume
        _coat(a, body & ~sh_m & ~th_m & ~rp & ~belly, lambda x, y: (-0.95, 0.22 + 0.02 * (y - gy) / s), spacing=2.2 + 0.5 * s,
              length=(int(1.6 * s), int(3.2 * s)))
        _coat(a, sh_m & body, lambda x, y: (-0.35, 1.0), spacing=2.2 + 0.45 * s, length=(int(1.5 * s), int(2.8 * s)), seed0=1)
        _coat(a, th_m & body & ~rp, lambda x, y: (0.35, 1.0), spacing=2.2 + 0.45 * s, length=(int(1.5 * s), int(2.8 * s)), seed0=2)
    for (x, y, sz) in (DEER2_DAPPLES if s > 0.7 else DEER2_DAPPLES[::3]):
        cx_, cy_ = S(x, y)
        if s > 0.7:
            dm = _ell(W, H, cx_, cy_, (sz + 0.25) * s, (sz * 0.75 + 0.2) * s)[0] & body & ~rp
            a[dm, :3] = PAL['silroot3']
            a[dm & (yy + 0.5 < cy_ - 0.2 * s) & (xx + 0.5 < cx_ + 0.3 * s), :3] = PAL['silroot4']
        else:
            px(a, cx_, cy_, 'silroot4')
    # near legs: tapering, lit along the front, a dark hoof
    for key in ('nh', 'nf'):
        m, js = legm[key]
        a[m, :3] = PAL['ash4']
        a[m, 3] = 255
        e1 = m & ~np.roll(m, 1, 1)
        a[e1 | (np.roll(e1, 1, 1) & m & (s > 1.2)), :3] = PAL['ash5']
        dk = m & ~np.roll(m, -1, 1)
        a[dk | (np.roll(dk, -1, 1) & m & (s > 1.2)), :3] = PAL['ash3']
        a[dk, :3] = PAL['ash2']
        for kj in (2, 3):                                  # the bony knee / hock and the fetlock catch the light
            kx, ky = T(js[kj])
            kn = _ell(W, H, kx - 0.4 * s, ky - 0.3 * s, 0.6 * s + 0.2, 0.7 * s + 0.2)[0] & m
            a[kn, :3] = PAL['ash5']
        if s > 1.2:
            _coat(a, m & (yy + 0.5 > T(js[1])[1]), lambda x, y: (0.0, 1.0), spacing=2.6 + 0.3 * s, length=(2, int(1 + 1.5 * s)), seed0=3)
        hx, hy = T(js[-1])
        hm = m & (yy + 0.5 > hy - 1.3 * s)
        a[hm, :3] = PAL['char1']
        a[hm & ~np.roll(hm, 1, 1), :3] = PAL['ash1']
    # the neck: thick and muscular at the base, lit along the crest, a pale throat
    vol(neck, (nb[0] + ne[0]) / 2 - 1.5 * s, (nb[1] + ne[1]) / 2 - 1.0 * s, 6.5 * s, 9.5 * s, 0.05)
    under = neck & ~_poly_mask(W, H, top_pts + [(p[0] - (p[0] - q_[0]) * 0.25, p[1] - (p[1] - q_[1]) * 0.25)
                                                for p, q_ in zip(bot_pts[::-1], top_pts[::-1])])
    a[under, :3] = PAL['silroot3']                       # the pale throat
    a[under & np.roll(under, -1, 0) & ~np.roll(under, -2, 0), :3] = PAL['silroot2']
    if s > 1.2:
        ndx, ndy = nb[0] - ne[0], nb[1] - ne[1]
        nn_ = math.hypot(ndx, ndy) + 1e-6
        _coat(a, neck & ~under, lambda x, y: (ndx / nn_, ndy / nn_), spacing=2.4 + 0.4 * s, length=(2, int(2 + 1.5 * s)), seed0=4)
    # ears (the far one darker), then the head: a wedge with a long muzzle, a dark nose, a big dark eye
    for k, (m, e0, e1) in enumerate(ears):
        a[m, :3] = PAL['ash2' if k == 0 else 'ash4']
        a[m, 3] = 255
        if k == 1:
            inner = _seg_mask(W, H, e0, ((e0[0] + e1[0] * 1.3) / 2.3, (e0[1] + e1[1] * 1.3) / 2.3), 0.3, 1.0 * s) & m
            a[inner, :3] = PAL['char2']
            if s > 1.2:                                  # inner fur: pale tufts combed out of the ear
                _strokes(a, inner, lambda x, y: ((e1[0] - e0[0]) / 6.2 / s, (e1[1] - e0[1]) / 6.2 / s),
                         lambda x, y, t, sd: PAL['silroot4'] if t > 0.3 and sd > 0.4 else None, spacing=1.6, length=(2, 3))
            a[inner & ~np.roll(inner, 1, 1), :3] = PAL['silroot4']
    a[head, :3] = PAL['ash4']
    a[head, 3] = 255
    hlit = head & ~_seg_mask(W, H, (poll[0] - nrm[0] * 0.9 * s, poll[1] - nrm[1] * 0.9 * s),
                             (muz[0] - nrm[0] * 0.6 * s, muz[1] - nrm[1] * 0.6 * s), 3.1 * s, 1.45 * s)
    a[hlit, :3] = PAL['ash5']
    a[jaw & ~hlit, :3] = PAL['ash3']
    nose = _ell(W, H, muz[0] + hd[0] * 0.9 * s + nrm[0] * 0.3 * s, muz[1] + hd[1] * 0.9 * s + nrm[1] * 0.3 * s,
                1.0 * s + 0.2, 0.85 * s + 0.2)[0] & head
    a[nose, :3] = PAL['char1']
    if s > 1.2:
        nos = _ell(W, H, muz[0] + hd[0] * 0.6 * s + nrm[0] * 0.5 * s, muz[1] + hd[1] * 0.6 * s + nrm[1] * 0.5 * s,
                   0.35 * s, 0.25 * s)[0] & head
        a[nos, :3] = PAL['char0']                        # the nostril
        a[nose & ~np.roll(nose, 1, 0), :3] = PAL['ash3']  # a glint on the wet nose
        mline = _line_mask(W, H, (muz[0] - nrm[0] * 1.0 * s, muz[1] - nrm[1] * 1.0 * s),
                           (muz[0] - hd[0] * 2.6 * s - nrm[0] * 0.9 * s, muz[1] - hd[1] * 2.6 * s - nrm[1] * 0.9 * s)) & head
        a[mline, :3] = PAL['ash2']                       # the mouth line
    mzl = _seg_mask(W, H, (poll[0] + hd[0] * 5.5 * s, poll[1] + hd[1] * 5.5 * s), muz, 1.0 * s, 1.3 * s) & head & ~nose
    a[mzl & ~hlit, :3] = PAL['ash3']
    ex, ey = poll[0] + hd[0] * 2.4 * s + nrm[0] * 0.9 * s, poll[1] + hd[1] * 2.4 * s + nrm[1] * 0.9 * s
    eyem = _ell(W, H, ex, ey, 0.95 * s + 0.15, 0.8 * s + 0.15)[0]
    a[_ell(W, H, ex, ey, 0.95 * s + 1, 0.8 * s + 1)[0] & head & ~eyem, :3] = PAL['silroot3'] if s > 0.7 else a[0, 0, :3]
    a[eyem, :3] = PAL['ink0']
    a[eyem, 3] = 255
    if s > 1.2:                                          # a dark lash rim over the eye
        lash = _ell(W, H, ex, ey - 0.25 * s, 0.95 * s + 0.9, 0.8 * s + 0.7)[0] & ~eyem & (yy + 0.5 < ey) & head
        a[lash, :3] = PAL['char1']
    if s > 0.7:
        px(a, ex - 0.4 * s, ey - 0.35 * s, 'ash7')
    if s > 1.2:
        _coat(a, head & ~nose, lambda x, y: (-hd[0], -hd[1]), spacing=2.4 + 0.2 * s, length=(2, int(1 + s)), seed0=5)
    a = outline(a)
    # antlers after the outline: two branches from pedicles on the skull, thick at the base, tapering; the tips
    # glow violet; ash leaves caught in them
    for side, (dxs, col, lit) in enumerate(((-1.0, 'ash4', 'ash5'), (0.0, 'ash5', 'ash7'))):
        ped = (poll[0] + hd[0] * 0.9 * s + nrm[0] * 2.6 * s + dxs * s, poll[1] + hd[1] * 0.9 * s + nrm[1] * 2.6 * s)
        pts = []
        tips = []
        for i, (par, ang, ln) in enumerate(DEER_ANTLER):
            base = ped if par < 0 else pts[par]
            t = math.radians(ang + math.degrees(ha) * 0.6 + (8 if side == 0 else 0))
            end = (base[0] + math.cos(t) * ln * s * 1.75, base[1] - math.sin(t) * ln * s * 1.75)
            pts.append(end)
            r0 = (0.85 if par < 0 else (0.55 if par < 2 else 0.4)) * max(s, 0.6)
            mm = _seg_mask(W, H, base, end, r0, r0 * 0.6)
            a[mm, :3] = PAL[col]
            a[mm, 3] = 255
            if s > 1.2:
                a[mm & ~np.roll(mm, 1, 1), :3] = PAL[lit]
                a[mm & ~np.roll(mm, -1, 1), :3] = PAL['ash3']
            if i not in [j[0] for j in DEER_ANTLER]:
                tips.append(end)
        for i, (x, y) in enumerate(tips):
            g = (q['glow'] + i * 0.37 + side * 0.2) % 1.0
            x, y = int(round(x)), int(round(y))
            if s > 0.7:
                for dx_, dy_ in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if 0 <= y + dy_ < H and 0 <= x + dx_ < W and a[y + dy_, x + dx_, 3] == 0:
                        px(a, x + dx_, y + dy_, 'spirit2' if g < 0.6 else None)
            px(a, x, y, 'spirit5' if g < 0.6 else 'spirit3')
        if side == 1:
            for (bi, t) in DEER_LEAVES:
                par = DEER_ANTLER[bi][0]
                base = ped if par < 0 else pts[par]
                x = base[0] + (pts[bi][0] - base[0]) * t
                y = base[1] + (pts[bi][1] - base[1]) * t
                if s > 1.2:
                    lm_ = _seg_mask(W, H, (x, y + 1), (x + 0.8 * s + q['leaf_sway'], y + 3.2 * s), 0.3, 1.0 * s)
                    a[lm_, :3] = PAL['ashleaf4']
                    a[lm_, 3] = 255
                    a[lm_ & ~np.roll(lm_, 1, 1), :3] = PAL['ashleaf5']
                    a[lm_ & ~np.roll(lm_, -1, 1), :3] = PAL['ashleaf3']
                else:
                    px(a, x, y + 1 + q['leaf_sway'], 'ashleaf4')
                    if s > 0.7:
                        px(a, x + 1, y + 1 + q['leaf_sway'], 'ashleaf5')
    return a


def deer_all():
    """walk (a four-beat walk: hind, fore on one side, then the other), graze (the neck reaching down to the
    ground, nibbling), look (the head comes up and watches), ear flick, bound away - at three sizes."""
    sp = dict(species='Ashwood deer')
    for name, s in (('deer_far', 0.5), ('deer_mid', 1.6), ('deer_hero', 2.6)):
        W, H = int(round(80 * s)) + 6, int(round(76 * s)) + 6
        anchor = (int(round(W / 2 + 1 * s)), H - 3)

        def rec(anim, poses, fps, loop=True, note=None):
            record('deer', name, anim, [deer2(p, s) for p in poses], fps, anchor, 'right', extra=sp, loop=loop,
                   note=note)
        N = 12
        ps = []
        for f in range(N):
            legs = []
            for off in (0.25, 0.75, 0.0, 0.5):                    # near fore, far fore, near hind, far hind
                ph = (f / N + off) % 1.0
                if ph < 0.62:
                    dx, lift, tuck = 3.2 - 6.4 * ph / 0.62, 0, 0
                else:
                    u = (ph - 0.62) / 0.38
                    dx, lift, tuck = -3.2 + 6.4 * u, 2.6 * math.sin(math.pi * u), math.sin(math.pi * u)
                legs.append((dx, lift, tuck))
            ps.append(dict(legs=tuple(legs), neck=58 + 3 * math.sin(4 * math.pi * f / N),
                           dy=-0.4 * abs(math.sin(2 * math.pi * f / N)), glow=f / N))
        rec('walk', ps, 8, note=f'move it about {round(13 * s)} px per loop')
        N = 16
        ps = [dict(neck=-66 + (2 if f % 4 in (1, 2) else 0), head=-96 + (5 if f % 4 in (1, 2) else 0), nlen=19, dy=0.6,
                   ear=150 + (25 if f in (9, 10) else 0), tail=f in (12,), glow=f / N, leaf_sway=(f // 4) % 2,
                   legs=((1.6, 0, 0), (2.4, 0, 0), (0, 0, 0), (-1, 0, 0))) for f in range(N)]
        rec('graze', ps, 8)
        necks = [-66, -50, -25, 0, 28, 50, 62, 64, 64, 64, 64, 64]
        heads = [-96, -85, -65, -45, -30, -18, -14, -14, -12, -12, -14, -14]
        lens = [19, 18, 17, 16, 15, 14.5, 14.5, 14.5, 14.5, 14.5, 14.5, 14.5]
        ps = [dict(neck=n, head=h, nlen=l, dy=0.6 * (1 - i / 11), ear=150 - 30 * min(1, i / 5), glow=i / 12,
                   legs=((1.6 * (1 - i / 11), 0, 0), (2.4 * (1 - i / 11), 0, 0), (0, 0, 0), (-1, 0, 0)))
              for i, (n, h, l) in enumerate(zip(necks, heads, lens))]
        rec('look', ps, 8, loop=False, note='one-shot: from graze to alert; continue with ear_flick')
        N = 10
        ps = [dict(neck=64, head=-12, ear=120, ear2=120 + (40 if f in (3, 4) else (18 if f == 5 else 0)), glow=f / N)
              for f in range(N)]
        rec('ear_flick', ps, 8)
        keys = [(0, ((-3, 0, 0.3), (-2, 0, 0.3), (6, 0, 0.5), (5, 0, 0.5))),
                (-2, ((2, 6, 1), (1, 5, 1), (-2, 0, 0), (-3, 0, 0))),
                (-7, ((6, 7, 1), (5, 8, 1), (-6, 4, 0.2), (-7, 3, 0.2))),
                (-9, ((7, 9, 1), (6, 10, 1), (-6, 8, 1), (-7, 7, 1))),
                (-4, ((4, 0, 0), (5, 1, 0.2), (-4, 7, 1), (-5, 6, 1))),
                (-1, ((0, 0, 0), (1, 0, 0), (2, 5, 1), (1, 4, 1))),
                (0, ((-3, 0, 0), (-2, 1, 0.5), (5, 1, 0.4), (4, 0, 0.4)))]
        ps = [dict(dy=dy, legs=lg, neck=46, head=-6, ear=165, tail=True, glow=i / 7) for i, (dy, lg) in enumerate(keys)]
        rec('bound', ps, 12, note=f'move it about {round(22 * s)} px per loop')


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


# ================================================================ FANTASY CRITTERS
# --- barkshell snail: a spiral shell grown like ash bark (ridged, a violet glint at its heart), a pale body,
# eye-stalks; it crawls by stretching its foot and catching up, leaving a glistening trail
SNAIL_SHELL = G("""
...bbBBb....
..bBkkkBb...
.bBkbbbkBb..
.bkbBVbbkb..
.bkbbkkbkbc.
.cbkbbbbkbc.
..ccbbbbcc..
....cccc....
""")
SNAIL_PAL = dict(b='ash4', B='ash6', k='ash1', c='ash2', V='spirit3')


def barkshell_snail():
    frames = []
    N = 12
    for f in range(N):
        a = new(30, 13)
        st = [0, 1, 2, 3, 3, 3, 2, 1, 1, 0, 0, 0][f]      # the foot stretches out, then the shell catches up
        sh = [0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 3][f] - (3 if f >= 11 else 0)
        x0 = 9 + sh
        gy = 10
        # the foot: a pale tapered body along the ground, lit along its top
        for x in range(x0 - 2, x0 + 14 + st - sh):
            px(a, x, gy, 'silroot2')
            px(a, x, gy - 1, 'silroot3')
        hx = x0 + 13 + st - sh
        for (dx, dy, c) in ((0, -2, 'silroot3'), (1, -2, 'silroot3'), (0, -3, 'silroot4'), (1, -1, 'silroot2'),
                            (2, -1, 'silroot3'), (2, -2, 'silroot2')):
            px(a, hx + dx, gy + dy, c)
        bob = 1 if f % 6 in (2, 3) else 0
        for k_ in range(3):                                  # eye-stalks, dark tips
            px(a, hx + 1 + k_ // 2, gy - 4 - k_ + bob, 'silroot3')
            px(a, hx - 1 + k_ // 2, gy - 4 - k_ + bob, 'silroot2')
        px(a, hx + 2, gy - 7 + bob, 'char1')
        px(a, hx, gy - 7 + bob, 'char1')
        stamp(a, SNAIL_SHELL, SNAIL_PAL, x0 - 1, gy - 9)
        a = outline(a)
        for x in range(0, x0 - 2):                           # the trail, with glints travelling along it
            px(a, x, gy + 1, 'mist5' if x > 3 else 'mist4')
            if (x + f) % 6 == 0:
                px(a, x, gy + 1, 'ash8')
        frames.append(a)
    record('critters', 'barkshell_snail', 'crawl', frames, 6, (16, 11), 'right', extra=dict(species='barkshell snail'),
           note='crawls in place with its trail; move it 3 px right per loop')


# --- mossback hedgemouse: a round little mouse-hedgehog wearing a cushion of moss with a sprout on top
HEDGE = dict(m='sage2', M='sage3', G='sage4', g='sage5', s='silroot4', b='ashsoil3', B='ashsoil4', f='ashsoil5',
             F='ashsoil6', r='bark3', e='ink0', n='bark4', p='bark3', w='ash7')
HEDGE_BODY = G("""
.......g.......
......gG.......
...mMGMGMm.....
..mMGMmMGMm....
.mMmMMmMmMmr...
mmMmmMmmMmfFr..
bmmmmmmmmfFfew.
bbbBbbbbbfffffn
.bbbbbbbbbbff..
""")


def mossback_hedgemouse():
    frames = []
    feet = [('p..p..p.p', 0), ('.p..p.p..', 0), ('p..p..p.p', 1), ('.p..p.p..', 1)]
    for f in range(8):
        a = new(18, 13)
        bob = 1 if f % 2 else 0
        stamp(a, HEDGE_BODY, HEDGE, 1, 1 + bob)
        fp, _ = feet[f % 4]
        for i, ch in enumerate(fp):
            if ch == 'p':
                px(a, 3 + i, 10, 'bark3')
        frames.append(outline(a))
    record('critters', 'mossback_hedgemouse', 'walk', frames, 12, (8, 10), 'right',
           extra=dict(species='mossback hedgemouse'), note='a scurry; move it about 8 px per loop')
    frames = []
    for f in range(12):
        a = new(18, 13)
        stamp(a, HEDGE_BODY, HEDGE, 1, 1)
        if f % 4 in (1, 2):                                 # the nose twitches up, a whisker flicks
            px(a, 16, 7, 'bark4')
            px(a, 15, 8, 'ashsoil5')
            px(a, 16, 9, 'ash5')
        if f in (6, 7):                                     # the sprout on its back nods
            px(a, 8, 1, 'sage5')
        for i, ch in enumerate('p..p..p.p'):
            if ch == 'p':
                px(a, 3 + i, 10, 'bark3')
        frames.append(outline(a))
    record('critters', 'mossback_hedgemouse', 'sniff', frames, 10, (8, 10), 'right',
           extra=dict(species='mossback hedgemouse'))


# --- mist hare: pale as the mist, long ears, two little antler nubs tipped with violet
HARE = dict(n='silroot4', v='spirit4', e='mist3', E='mist5', h='mist4', H='mist6', k='ink0', p='bark4',
            b='mist3', B='mist5', w='mist6', f='mist2', i='bark3')
HARE_SIT = G("""
.........nv.nv....
.........eE.eE....
.........eE.eEi...
........eEi.eEi...
........eEi.eEe...
.........hhhhhh...
........hHHhhkh...
.......hHHhhhhhp..
....bbbhhhhhhhh...
...bBBBbbbbhhh....
..bBBBbbbbbbhh....
.wbBbbbbbbbbbb....
wwbbbbbbbbbbbf....
.bbbbbbbbbbbff....
..ffffffffff......
""")


def mist_hare():
    frames = []
    for f in range(12):
        a = new(20, 17)
        g = [r for r in HARE_SIT]
        if f in (5, 6):                                    # an ear twitches back
            g[1] = g[1][:12] + '.eE.'
            g[2] = g[2][:12] + '..eE'
        stamp(a, g, HARE, 1, 1)
        if f % 4 in (1, 2):
            px(a, 17, 9, 'bark3')                           # the nose wiggles
        a = outline(a)
        if f in (2, 3, 4):                                 # the nub tips glow brighter a moment
            px(a, 11, 1, 'spirit5')
            px(a, 14, 1, 'spirit5')
        frames.append(a)
    record('critters', 'mist_hare', 'sit', frames, 8, (8, 15), 'right', extra=dict(species='mist hare'))
    # hop: gather, push off stretched, sail, land
    frames = []
    for f, (dy, sq) in enumerate([(0, 1), (-2, -1), (-5, -2), (-6, -2), (-4, -1), (-1, 0), (0, 1), (0, 0)]):
        a = new(22, 22)
        g = list(HARE_SIT)
        if sq < 0:                                          # stretched: the body long, the hind feet trailing
            g = g[:8] + [r + '.' for r in g[8:12]] + ['.' + g[12], '...ffff.....ff....']
        elif sq > 0:
            g = g[:10] + g[11:]
        stamp(a, g, HARE, 2, 5 + dy)
        frames.append(outline(a))
    record('critters', 'mist_hare', 'hop', frames, 12, (9, 20), 'right', extra=dict(species='mist hare'),
           note='move it about 12 px per loop')


# --- stained-glass butterfly: wings like a leaded window - dark lead lines round panes of violet, gold,
# blue and ember glass, a clear pane catching the light
GLASS = dict(k='char0', g='gold4', P='spirit3', m='mistberry3', B='mist6', L='lamp3', V='spirit4', b='char1',
             a='char2')
GLASS_FLAP = [G("""
.a.........a.
..a.......a..
kkk..a.a..kkk
kgPk..b..kPgk
kgPPk.b.kPPgk
kPmmkkbkkmmPk
.kmmBkbkBmmk.
..kkkkbkkkk..
.kLLkkbkkLLk.
kLLVkkbkkVLLk
.kLk..b..kLk.
..k.......k..
"""), G("""
.a.........a.
..a.......a..
...kk.a.kk...
...kgkbkgk...
...kPPbPPk...
...kmmbmmk...
....kBbBk....
....kkbkk....
...kLLbLLk...
...kLVbVLk...
....kkbkk....
.............
"""), G("""
.a.........a.
..a.......a..
......a......
.....kbk.....
.....PbP.....
.....mbm.....
.....kbk.....
.....kbk.....
.....LbL.....
.....kbk.....
......b......
.............
""")]


def stained_glass_butterfly():
    flap = []
    for g in (GLASS_FLAP[0], GLASS_FLAP[1], GLASS_FLAP[2], GLASS_FLAP[1]):
        a = new(15, 14)
        stamp(a, g, GLASS, 1, 1)
        flap.append(a)                                     # the lead lines are its outline
    _flier('critters', 'stained_glass_butterfly', 'stained-glass butterfly', flap, 12, 48, (72, 52),
           [(24, 1, 0.0, 10, 2, 0.8), (6, 3, 1.2, 5, 1, 0.3), (2, 5, 0.4, 3, 4, 1.7)],
           note='seen from above; flap, then glide frames are the open wings held still')
    glide = [flap[0]] * 4 + [flap[1], flap[0]]
    record('critters', 'stained_glass_butterfly', 'glide', glide, 8, (7, 7), 'up',
           extra=dict(species='stained-glass butterfly'))


# --- dew spinner: a little spider with a violet sigil on its back, in its web strung with dew
def dew_spinner():
    W = H = 44
    cx, cy = 22, 21
    web = new(W, H)
    spokes = [i * 2 * math.pi / 9 + 0.2 for i in range(9)]
    for t in spokes:
        for r in range(2, 21):
            px(web, cx + r * math.cos(t), cy + r * math.sin(t), 'silroot4' if r < 14 else 'silroot3')
    rings = [4, 6.5, 9, 11.5, 14, 16.5, 19]
    for ri, r in enumerate(rings):
        for k in range(len(spokes)):
            t0, t1 = spokes[k], spokes[(k + 1) % len(spokes)] + (2 * math.pi if k == len(spokes) - 1 else 0)
            p0 = (cx + r * math.cos(t0), cy + r * math.sin(t0))
            p1 = (cx + r * math.cos(t1), cy + r * math.sin(t1))
            mid = ((p0[0] + p1[0]) / 2 * 0.92 + cx * 0.08, (p0[1] + p1[1]) / 2 * 0.92 + cy * 0.08)   # the threads sag
            for seg in ((p0, mid), (mid, p1)):
                m = _line_mask(W, H, *seg)
                web[m, :3] = PAL['silroot3']
                web[m, 3] = 255
    dew = [(k, ri) for k in range(9) for ri in range(7) if (k * 3 + ri * 5) % 7 == 0]
    dpos = []
    for k, ri in dew:
        t, r = spokes[k], rings[ri]
        dpos.append((int(round(cx + r * math.cos(t))), int(round(cy + r * math.sin(t)))))
    frames = []
    for f in range(12):
        a = web.copy()
        for i, (x, y) in enumerate(dpos):                  # dew drops: a bead with a glint that travels
            px(a, x, y, 'mist5')
            px(a, x + 1, y, 'mist4')
            px(a, x, y + 1, 'mist3')
            if (i + f) % 6 == 0:
                px(a, x, y, 'ash8')
                px(a, x, y - 1, 'mist6')
        sp = new(W, H)
        flex = f % 4 in (1, 2)
        for side in (-1, 1):                               # eight legs, bent at the knee, the front pair reaching
            for k, (ang, ln) in enumerate(((-60, 6), (-25, 6), (20, 6), (55, 6))):
                t = math.radians(ang + (5 if flex and k % 2 else 0))
                kx, ky = cx + side * math.cos(t) * 3.5, cy + math.sin(t) * 3.5 - 1.5
                fx, fy = cx + side * math.cos(t) * ln, cy + math.sin(t) * ln + 1
                for seg in (((cx, cy), (kx, ky)), ((kx, ky), (fx, fy))):
                    m = _line_mask(W, H, *seg)
                    sp[m, :3] = PAL['char1']
                    sp[m, 3] = 255
        stamp(sp, G("""
.kk.
kkkk
kPPk
kPpk
.kk.
"""), dict(k='char1', P='spirit2', p='spirit4'), cx - 2, cy - 1)
        px(sp, cx - 1, cy - 2, 'char2')
        px(sp, cx, cy - 2, 'char2')
        sp = outline(sp)
        m = sp[..., 3] > 0
        a[m] = sp[m]
        frames.append(a)
    record('critters', 'dew_spinner', 'web', frames, 8, (cx, cy), 'up', extra=dict(species='dew spinner'),
           note='hang it between two stems; the anchor is the spider at the hub')


# --- puffcap: a round puff of a creature, lilac-grey fluff and big dark eyes, that hides behind mushrooms
CAPS = G("""
.......ccCCcc..........
......cCwCCwCc.........
..ddd.cCCCCCCc..ddd....
.dDwDd.cccccc..dDDwd...
.ddddd...ss...ddddddd..
...s.....ss.....ss.....
...s.....ss.....ss.....
...s.....ss.....ss.....
gggsgggggssgggggssggg..
""")
CAPS_PAL = dict(c='ashsoil4', C='ashsoil5', w='silroot5', d='ashsoil3', D='ashsoil4', s='silroot4', g='sage3')


def puffcap():
    frames = []
    rise = [0, 0, 1, 2, 3, 4, 5, 5, 5, 5, 5, 5, 4, 2, 0, 0]
    for f in range(16):
        a = new(25, 16)
        r = rise[f]
        if r:
            pb = new(25, 16)
            cxp, cyp = 12, 12 - r
            m, s_, t_ = _ell(25, 16, cxp, cyp, 4.2, 3.6, tuft=0.9, k=11)
            idx = _bands(s_, t_, [-0.2, 0.3], [2, 3, 4], scallop=0.2, k=12)
            _paint(pb, m, 'lilac', idx)
            look = 1 if f in (7, 8) else (-1 if f in (9, 10) else 0)
            blink = f == 11
            for ex in (cxp - 2 + look, cxp + 1 + look):
                px(pb, ex, cyp - 1, 'lilac1' if blink else 'ink0')
                if not blink:
                    px(pb, ex, cyp - 2, 'ink0')
                    px(pb, ex, cyp - 2, 'ash8') if ex == cxp - 2 + look else None
            pb = outline(pb)
            mm = pb[..., 3] > 0
            a[mm] = pb[mm]
        caps = new(25, 16)
        stamp(caps, CAPS, CAPS_PAL, 1, 6)
        caps = outline(caps)
        mm = caps[..., 3] > 0
        a[mm] = caps[mm]
        frames.append(a)
    record('critters', 'puffcap', 'peek', frames, 8, (12, 14), 'up', extra=dict(species='puffcap'),
           note='hides, peeks up between the mushrooms, looks both ways, blinks and ducks')


# ================================================================ build
def build(out=None, gifs=True):
    """Rebuild every Ashwood creature: sheets, frame 0, JSON, GIFs, per-creature JSON and the contact sheets."""
    global OUT
    if out:
        OUT = out
    RECORDS.clear()
    crow_far_all()
    crow_close_all()
    deer_all()
    salamander()
    barkshell_snail()
    mossback_hedgemouse()
    mist_hare()
    stained_glass_butterfly()
    dew_spinner()
    puffcap()
    lantern_moth()
    glimmer_beetle()
    ash_wisp()
    glow_mites()
    export(gifs=gifs)
    index = {}
    for r in RECORDS:
        index.setdefault(r['group'], {}).setdefault(r['creature'], []).append(r['anim'])
    with open(os.path.join(OUT, 'index.json'), 'w') as fh:
        json.dump(index, fh, indent=1)
    for g in sorted(index):
        contact(g)
    return index


if __name__ == '__main__':
    t0 = __import__('time').time()
    idx = build()
    print('built', sum(len(v) for g in idx.values() for v in g.values()), 'animations in',
          round(__import__('time').time() - t0, 1), 's ->', OUT)
