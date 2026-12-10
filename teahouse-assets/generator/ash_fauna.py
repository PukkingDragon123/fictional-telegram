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


# ================================================================ PETS: the cat
# A grey mackerel tabby with a white bib and white socks, amber eyes. Facing right.
CAT = dict(k='ash0', o='ash1', d='ash2', m='ash3', l='ash5', h='ash6', w='ash6', W='ash7', e='gold3',
           n='bark3', p='bark2', s='ash4')

CAT_HEAD = G("""
..d..h..
.dm.hlm.
.mhhhhh.
mldhhekh
mdlllwwn
.mlwwWo.
..mwww..
""")
CAT_HEAD_BLINK = G("""
..d..h..
.dm.hlm.
.mhhhhh.
mldhhooh
mdlllwwn
.mlwwWo.
..mwww..
""")
CAT_TORSO = G("""
...hhhhdhhhd..
.hhlldlllldlh.
hllldllldlllww
lhhdsssdsssdWw
mhlsssssssssWw
.mlm......mmW.
""")
# the tail held up in a question mark, swaying: four keys
CAT_TAIL = [G("""
...dd.
..ld..
.hl...
.hd...
.lm...
..dm..
...mm.
"""), G("""
..dd..
.ld...
.hl...
.hd...
.lm...
..dm..
...mm.
"""), G("""
.dd...
.ld...
.hl...
.hd...
.lm...
..dm..
...mm.
"""), G("""
..dd..
..ld..
.hl...
.hd...
.lm...
..dm..
...mm.
""")]

# walk keys per leg phase: (wrist dx, paw dx, lift) for the forelegs, (hock dx, paw dx, lift) for the hind.
# 0 = paw lands ahead, 1-4 stance (the paw slides back under the body), 5-7 swing (lifted, folded, reaching)
FORE = [(1, 2, 0), (1, 1, 0), (0, 0, 0), (0, -1, 0), (-1, -2, 0), (-1, -2, 1), (0, 0, 2), (1, 2, 1)]
HIND = [(-1, 1, 0), (-1, 0, 0), (-1, -1, 0), (-2, -2, 0), (-2, -3, 0), (-2, -3, 1), (-1, -1, 2), (-1, 0, 1)]


def _fore(a, sx, top, ground, ph, cols, keys=FORE, w=2):
    wd, pd, lift = keys[ph]
    lit, dark, paw = cols
    leg(a, [(sx, top), (sx + wd, ground - 2), (sx + pd, ground - lift)], lit, dark, paw, w=w)


def _hind(a, hx, top, ground, ph, cols, keys=HIND, w=2):
    hd, pd, lift = keys[ph]
    lit, dark, paw = cols
    leg(a, [(hx, top), (hx + hd, ground - 3), (hx + pd, ground - lift)], lit, dark, paw, w=w)


def cat_walk():
    N = 8
    bob = [0, 1, 1, 0, 0, 1, 1, 0]
    hbob = [0, 0, 1, 1, 0, 0, 1, 1]
    offs = dict(nh=0, ff=1, fh=4, nf=5)
    near = (PAL['ash5'], PAL['ash4'], PAL['ash7'])
    far = (PAL['ash3'], PAL['ash2'], PAL['ash5'])
    frames = []
    for f in range(N):
        a = new(24, 18)
        ox, oy = 1, 1
        b = bob[f]
        g = oy + 15
        _hind(a, ox + 6, oy + 10 + b, g, (f + offs['fh']) % N, far)
        _fore(a, ox + 15, oy + 10 + b, g, (f + offs['ff']) % N, far)
        stamp(a, CAT_TAIL[(f // 2 + 1) % 4], CAT, ox + 0, oy + 0 + b)
        stamp(a, CAT_TORSO, CAT, ox + 3, oy + 5 + b)
        stamp(a, CAT_HEAD, CAT, ox + 14, oy + 0 + hbob[f])
        _hind(a, ox + 5, oy + 10 + b, g, (f + offs['nh']) % N, near)
        _fore(a, ox + 14, oy + 10 + b, g, (f + offs['nf']) % N, near)
        frames.append(outline(a))
    record('pets', 'cat', 'walk', frames, 10, (12, 16), 'right')


# sitting, side on: the body without head (the head grid goes on at column 9). Rows 10-15: the haunch with
# its lit arc and a stripe following it, a shadow crease, the near foreleg (white sock), the far foreleg.
CAT_SIT = G("""
...................
...................
...................
...................
...................
........h..........
.......hlll........
......hdllllwW.....
.....hdldlllwW.....
....hlldldlswW.....
...hlhhhllmlsm.....
..hlhllllsmlsm.....
..hhlddllsmlsm.....
..lhdlllssmWwm.....
..lldllsssmWwm.....
...slssWWwmWWw.....
""")
# the near foreleg lifted away (grooming): the far foreleg carries the chest
CAT_SIT_NOLEG = [r[:11] + {9: 'swW', 10: 'msm', 11: 'msm', 12: 'msm', 13: 'm.m', 14: 'm.m', 15: 'm.w'}.get(i, r[11:14])
                 + r[14:] for i, r in enumerate(CAT_SIT)]
# the tail along the ground in front of the paws: resting, lifting, flicked up, curled back
CAT_SIT_TAIL = [G("""
...................
...................
.hhdhhdhhdhhdhhhdd.
..ssdssdssdssdsss..
"""), G("""
...................
................dd.
.hhdhhdhhdhhdhhh...
..ssdssdssdssdss...
"""), G("""
.................d.
................dd.
.hhdhhdhhdhhdhhh...
..ssdssdssdssdss...
"""), G("""
...............dd..
................d..
.hhdhhdhhdhhdhhh...
..ssdssdssdssdss...
""")]
CAT_HEAD_LICK = G("""
.d..h...
.dmhlm..
mhhhhhh.
mldhhhhl
mdlmmhhl
.mllllww
..mllwwn
....mWp.
""")
CAT_HEAD_WIPE = G("""
.d..h...
.dmhlm..
mhhhhhh.
mldhhhhl
mdlmmhhl
.mllllww
..mllwwn
....mwo.
""")
# the near foreleg raised: up to the mouth (lick), and over the eye (wipe); grey leg, white paw
CAT_PAW_LICK = G("""
...WW
..sWw
.ls..
ls...
""")
CAT_PAW_WIPE = G("""
..WW.
.sWw.
.ls..
ls...
ls...
""")


def cat_sit():
    N = 16
    tail = [0, 0, 0, 0, 1, 2, 3, 2, 1, 0, 0, 0, 0, 0, 0, 0]
    frames = []
    for f in range(N):
        a = new(21, 20)
        ox, oy = 1, 1
        stamp(a, CAT_SIT, CAT, ox, oy)
        stamp(a, CAT_HEAD_BLINK if f in (12, 13) else CAT_HEAD, CAT, ox + 9, oy)
        stamp(a, CAT_SIT_TAIL[tail[f]], CAT, ox, oy + 14)
        frames.append(outline(a))
    record('pets', 'cat', 'sit', frames, 8, (10, 18), 'right')


def cat_groom():
    """Lick the raised paw (head bobbing, tongue out), wipe it over the eye, lick again."""
    keys = ['lick', 'lick2', 'lick', 'lick2', 'lick', 'wipe', 'wipe2', 'wipe2', 'wipe', 'lick', 'lick2', 'lick']
    frames = []
    for k in keys:
        a = new(21, 20)
        ox, oy = 1, 1
        stamp(a, CAT_SIT_NOLEG, CAT, ox, oy)
        stamp(a, CAT_SIT_TAIL[0], CAT, ox, oy + 14)
        d = 1 if k.endswith('2') else 0
        if k.startswith('lick'):
            stamp(a, CAT_HEAD_LICK, CAT, ox + 9, oy + 1 + d)
            if d:                                              # tongue in on the down-stroke
                px(a, ox + 15, oy + 9, CAT['W'])
            over(a, CAT_PAW_LICK, CAT, ox + 11, oy + 9 + d, line='ash3')
        else:
            stamp(a, CAT_HEAD_WIPE, CAT, ox + 9, oy + 1)
            over(a, CAT_PAW_WIPE, CAT, ox + 11, oy + 4 + d, line='ash3')
        frames.append(outline(a))
    record('pets', 'cat', 'groom', frames, 8, (10, 18), 'right')


# curled up asleep, head tucked on the right, the tail round the front with its tip over the nose
CAT_SLEEP = G("""
......hhh...d..h..
...hhhllldlhdm.hm.
.hlldllldllhhhhl..
hldllllddllmldhhhl
lldlllldllmllooww.
sldsssdsssmslwwWn.
.msssmssssmswwwdd.
.lldlldlldlldlll..
..sssssssssssss...
""")


def cat_sleep():
    """Slow breathing (the back rises a pixel, the middle first), and once an ear flicks."""
    N = 24
    rise = [0, 0, 0, 0, 1, 2, 2, 2, 2, 1, 0, 0, 0, 0, 0, 0, 1, 2, 2, 2, 2, 1, 0, 0]
    frames = []
    for f in range(N):
        a = new(20, 12)
        ox, oy = 1, 2
        body = new(20, 12)
        stamp(body, CAT_SLEEP, CAT, ox, oy)
        if rise[f]:
            cols = range(ox + 3, ox + 10) if rise[f] == 2 else range(ox + 4, ox + 8)
            for x in cols:                                 # the back swells: the column lifts, its lowest body row stays
                body[0:oy + 6, x] = body[1:oy + 7, x]
        a = body
        if f in (13, 14):                                  # the near ear flicks back
            px(a, ox + 15, oy + 0, None) if False else None
            a[oy + 0, ox + 15, 3] = 0
            px(a, ox + 16, oy + 1, CAT['h'])
        frames.append(outline(a))
    record('pets', 'cat', 'sleep', frames, 8, (9, 10), 'right')


# ================================================================ PETS: the dog
# A shaggy fawn farm dog: coat in falling clumps (lit tip, body, shadow), a fringe over the eyes, a long
# hanging ear, cream beard and feet, a plume of a tail. Facing right.
DOG = dict(k='char0', o='wood1', d='wood2', m='wood3', l='wood4', h='wood5', H='wood6', c='paper2', C='paper3',
           W='paper4', t='scarlet3', g='ash6')

DOG_TORSO = G("""
.....hHHhhHhhhHh....
..hhHhlhhHlhhlhhh...
.hHlhllmhllhlmlhll..
hhlmlhlmllhlmllhlml.
hlmlllmllmlllmlllml.
lmllmllmlmllmlmllmm.
.mmlmmdmmlmmdmmlmm..
..mdmdmmdmdmmdmdmd..
...d.dd.d..d.dd.d...
""")
DOG_HEAD = G("""
....hHHh....
..hHHhHhh...
.hHhhlhhHh..
.mlhllhkhhh.
.mdlllhhCWWk
.mdmllhCWWCo
.ddmlmmCCCC.
.dmdm.mCcC..
..dmd.......
...d........
""")
DOG_HEAD_PANT = G("""
....hHHh....
..hHHhHhh...
.hHhhlhhHh..
.mlhllhkhhh.
.mdlllhhCWWk
.mdmllhCWWCo
.ddmlmmCooo.
.dmdm.mCtt..
..dmd...t...
...d........
""")
DOG_TAIL = [G("""
..hHh...
.hHhlh..
hHhlmh..
hhlmm...
.lmm....
..mlm...
...mlm..
....mll.
.....mll
"""), G("""
...hHh..
..hHhlh.
.hHhlmh.
.hhlmm..
..lmm...
..mlm...
...mlm..
....mll.
.....mll
"""), G("""
....hHh.
...hHhlh
..hHhlm.
..hlmm..
..lmm...
..mlm...
...mlm..
....mll.
.....mll
""")]

DFORE = [(1, 2, 0), (1, 1, 0), (0, 0, 0), (0, -1, 0), (-1, -2, 0), (-1, -2, 1), (0, 0, 2), (1, 2, 1)]
DHIND = [(-1, 1, 0), (-1, 0, 0), (-1, -1, 0), (-2, -2, 0), (-2, -3, 0), (-2, -3, 1), (-1, -1, 2), (-1, 0, 1)]


def _dog_legs(a, ox, oy, f, b, layer, offs, N=8):
    near = (PAL['wood4'], PAL['wood3'], PAL['paper3'])
    far = (PAL['wood2'], PAL['wood1'], PAL['paper1'])
    g = oy + 19
    if layer == 'far':
        _hind(a, ox + 7, oy + 13 + b, g, (f + offs['fh']) % N, far, keys=DHIND, w=2)
        _fore(a, ox + 21, oy + 13 + b, g, (f + offs['ff']) % N, far, keys=DFORE, w=2)
    else:
        _hind(a, ox + 5, oy + 13 + b, g, (f + offs['nh']) % N, near, keys=DHIND, w=3)
        _fore(a, ox + 19, oy + 13 + b, g, (f + offs['nf']) % N, near, keys=DFORE, w=3)


def dog_walk():
    N = 8
    bob = [0, 1, 1, 0, 0, 1, 1, 0]
    hbob = [0, 0, 1, 1, 0, 0, 1, 1]
    offs = dict(nh=0, ff=1, fh=4, nf=5)
    frames = []
    for f in range(N):
        a = new(32, 22)
        ox, oy = 1, 1
        b = bob[f]
        _dog_legs(a, ox, oy, f, b, 'far', offs)
        stamp(a, DOG_TAIL[[0, 1, 2, 1][f // 2]], DOG, ox + 0, oy + 0 + b)
        stamp(a, DOG_TORSO, DOG, ox + 3, oy + 6 + b)
        _dog_legs(a, ox, oy, f, b, 'near', offs)
        stamp(a, DOG_HEAD, DOG, ox + 18, oy + 1 + hbob[f])
        frames.append(outline(a))
    record('pets', 'dog', 'walk', frames, 10, (15, 20), 'right')
