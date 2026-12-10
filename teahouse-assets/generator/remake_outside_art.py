"""Hand-drawn pixel templates for the remade window view (remake_outside.py).

Everything that grows or lives outside is stamped from small pixel drawings made by hand here,
not drawn by loops: leaf clusters for each kind of tree, needle sprays, cypress fans, far tree
crowns, grass tufts, sedges and reeds, wildflowers, shore stones, koi, ducks and birds.

Leaf and grass templates are drawn in TONE letters, steps from the tone the light gives the
cluster where it is stamped (so one drawing serves the sunlit top of a crown and its shade):

    K  the darkest colour of the ramp (a hard parting line)
    O  two steps darker          D  one step darker
    M  the cluster's own tone    L  one step lighter     H  two steps lighter
    .  nothing

Flowers, stones, fish and birds are drawn in colour letters with their own legends.
"""
import numpy as np
from pixel import PAL

TONE = {'K': -9, 'O': -2, 'D': -1, 'M': 0, 'L': 1, 'H': 2}


class Tpl:
    """A template: mask, tone offsets (or colour indices), size, anchor."""

    def __init__(self, rows, ax=None, ay=None, legend=None):
        rows = [r for r in rows]
        self.h = len(rows)
        self.w = max(len(r) for r in rows)
        self.mask = np.zeros((self.h, self.w), bool)
        self.off = np.zeros((self.h, self.w), np.int16)
        self.cols = None
        if legend:
            self.cols = np.zeros((self.h, self.w, 3), np.uint8)
        for y, r in enumerate(rows):
            for x, ch in enumerate(r):
                if ch in '. ':
                    continue
                self.mask[y, x] = True
                if legend:
                    self.cols[y, x] = PAL[legend[ch]]
                else:
                    self.off[y, x] = TONE[ch]
        self.ax = self.w // 2 if ax is None else ax
        self.ay = self.h // 2 if ay is None else ay
        self.rows = rows

    def flipped(self):
        t = Tpl.__new__(Tpl)
        t.h, t.w = self.h, self.w
        t.mask = self.mask[:, ::-1].copy()
        t.off = self.off[:, ::-1].copy()
        t.cols = None if self.cols is None else self.cols[:, ::-1].copy()
        t.ax, t.ay = self.w - 1 - self.ax, self.ay
        t.rows = [r[::-1] for r in self.rows]
        return t


def _t(s, **kw):
    return Tpl([r for r in s.strip('\n').split('\n')], **kw)


# ---------------------------------------------------------------- broadleaf leaf clusters
# Sprays of a few pointed leaves, lit from the upper left: each leaf's upper-left edge catches the
# light, its lower-right half is a step darker, and a dark line under the spray parts it from the
# one below. Tips stick out so the crown's silhouette is made of leaves.
BROAD = [_t('''
..H..L..
.LL.LLM.
LLMLLMMD
.LMMDMD.
.MMDMDD.
..DO.DO.
'''), _t('''
...LH...
.L.LLM.L
LLLLMMLM
.LMMMDMD
..MDDMD.
..DO.O..
'''), _t('''
.HL...
LLLM.L
.LMMLM
LMMDMD
.MDDD.
..O.O.
'''), _t('''
....HL.
.L.LLM.
LLLLMMD
LLMMMDD
.MMDDD.
.DO.DO.
'''), _t('''
..L....
.LHL.L.
LLLMLMM
.LMMMMD
.MMDMD.
..DD.O.
'''), _t('''
..HL..L..
.LLLM.LM.
LLLMMLMMD
.LMMDMMDD
..MDDMDD.
...DO.DO.
'''), _t('''
.L.H.
LLLLM
LLMMD
.MMD.
..O..
'''), _t('''
.H..L.
LLL.LM
LLMLMD
.MMMD.
..DO..
''')]

# smaller, finer leaves: birch and young growth
SMALL = [_t('''
.H.L.
LLLMM
.LMD.
.DO..
'''), _t('''
..L..
.LHM.
LLMMD
.MD.O
'''), _t('''
.L..
LHL.
LMMD
.DO.
'''), _t('''
..HL.
.LLMD
LLMD.
.MO..
''')]

# Japanese black pine: stiff needle sprays fanning up out of a pad, a dark band under each spray
NEEDLE = [_t('''
L..H..L..L
.L.L.L..L.
.LLLLLLLM.
LMLMMLMMMD
.MMDMDMDD.
..DODDOD..
'''), _t('''
.H..L..L
..L.LL.L
L.LLLMLM
.LLMMMMD
.MMDMDMD
..DODOD.
'''), _t('''
..L.H.L.
L.LLLL.L
.LLMLMLM
LMMMMDMD
.MDDDMD.
..O.DO..
''')]

# hinoki cypress: flat fans of scale leaves, drooping at the tips
FAN = [_t('''
...HL...
.LLLLLL.
LLMLMMLM
LMMMMDMD
.D.MDD.D
..D..D..
'''), _t('''
..LH..
.LLLLM
LLMLMM
.MMMDD
D.DMD.
...D..
'''), _t('''
.LHL.
LLLMM
LMMMD
.DMD.
D..D.
''')]

# willow: long narrow leaves on hanging strands (drawn per strand, a leaf either side)
WILLOW_LEAF = [_t('''
L.
LM
.D
'''), _t('''
.L
LM
D.
''')]

# far trees on the far shore and the back row: simple round crowns, a lit cap, shaded belly
FAR = [_t('''
..LHL..
.LLLLM.
LLLMMMD
LMMMMDD
.MMDDD.
..DOD..
'''), _t('''
.LHL.
LLLMM
LMMMD
.MDD.
..O..
'''), _t('''
...LH...
.LLLLLM.
LLLMLMMD
LLMMMMDD
.MMMDDD.
..DDODD.
'''), _t('''
.LH.
LLMM
LMMD
.DD.
''')]
FAR_CONIFER = [_t('''
..L..
..LM.
.LLM.
.LMMD
LLMMD
.MMDD
LMMDD
.DDD.
'''), _t('''
.L..
.LM.
LLMD
LMMD
.MD.
LMDD
.DD.
''')]

# ---------------------------------------------------------------- grass
# Tufts for the lawn and the flower bed: hand-drawn clumps of blades. The lit blades lean left,
# into the light; blades behind are a step darker; the roots sit in shade.
TUFT_S = [_t('''
.L...
.L.L.
LM.MD
LMMMD
'''), _t('''
...L.
L..L.
.LLM.
LMMDD
'''), _t('''
.H.L..
.L.L.L
LLMMMD
.MMDD.
'''), _t('''
L....L
.L.LM.
.LMLD.
LMMMDD
'''), _t('''
..L.
L.L.
LMLD
MMDD
''')]

TUFT_M = [_t('''
...H.....
...L..L..
.L.L..L..
.L.LM.M.L
LL.LMLM.M
.LMLMMMMD
LMMMMDMDD
'''), _t('''
.....L...
.H...L.L.
.L..LM.L.
..L.LM.M.
L.LLMMLMD
.LLMMMMD.
LMMMDDMDD
'''), _t('''
..L....L..
..L..H.L..
L.LL.L.M..
.LLL.LM.M.
.LMLLMM.MD
LMMLMMMDMD
MMMDMDDDD.
'''), _t('''
....L..
.L..L.L
.L.LM.M
L.LLM.M
LLMLMMD
.LMMMDD
LMMDDDD
''')]

TUFT_L = [_t('''
.....H.......
.....L....L..
..L..L...L...
..L..LM..L...
...L.LM.LM..L
L..L.LMMLM.M.
.L.LLLMMM..M.
.LLLMLMMMMMD.
LLMMMMMDMMDD.
.MMMMDDMDDDD.
'''), _t('''
........L....
..H.....L....
..L..L..LM...
...L.L..M..L.
...LLL.LM.LM.
L..LLMLMM.M..
.L.LMMLMMMM.D
.LLLMMMMDMMD.
LLMMMMDMMDDD.
.MMMDMDDDDDD.
'''), _t('''
...L......L.
...L..H...L.
L..L..L..LM.
.L.LL.L..M..
.LLLM.LM.M.M
..LLMLMMMMM.
.LLMMMMMDMD.
LLMMMMDDMDDD
.MMMDDDDDDD.
'''), _t('''
......H..
..L...L..
..L..LL.L
...L.LM.M
L..LLMM.M
.L.LMMMMD
.LLMMMDMD
LLMMMDDDD
.MMDDDDD.
''')]

# tall grass for the front of the bed: long arching blades, the lit ones bending left into the light
TUFT_XL = [_t('''
L.............
.L.........H..
.L........L...
..L.......L...
..L..L...LM...
..LL.L...LM..L
...L.LM..M..L.
...LLLM.LM..M.
....LLMLMM.M..
.L..LMMLMMMM..
..L.LMMMMDMD.D
..LLMMMMDMMD.D
.LLMMMDMMDDDD.
LLMMMDDMDDDD..
.MMMDDDDDDDD..
'''), _t('''
.......H......
......L.......
..L...L.......
..L..LM.....L.
...L.LM....L..
...L.LM...LM..
...LLLMM..M...
L...LLMM.LM...
.L..LMMMLMM..D
.LL.LMMMMMD.D.
..LLMMMMMDMDD.
..LMMMMDDMDD..
.LLMMMDDDDDD..
LMMMMDDDDDDD..
'''), _t('''
..........L..
.H........L..
.L.......L...
..L..L...L...
..L..L..LM...
..LL.LM.LM.L.
...L.LM.M..M.
...LLLMLM.M..
L..LLMMMMMM..
.L.LMMMMMDM.D
.LLLMMMDMDDD.
LLMMMDMDDDD..
.MMMDDDDDDD..
''')]

# broad-leaved plants for the bed: plantain and hosta-like rosettes, fern sprays
ROSETTE = [_t('''
..L.....L..
.LHL...LLM.
.LLMM.LLMD.
..LMMLLMD..
LL.MMLMD.DD
LMMLMMMDMMD
.LMMMDMDDD.
'''), _t('''
....H....
...LLM...
.L.LMM.L.
LHL.LM.LM
.LMMLMLMD
..LMMMMD.
.LMMDMDDD
''')]
FERN = [_t('''
....L.....
...L.L....
..LHL.L...
.L.LMM.L..
LL.LML.LM.
.LLLMMLMD.
..LMMMMDD.
'''), _t('''
.....L....
....L.L...
.L.LHLL.L.
L.L.LMM.LM
.LL.LLMMD.
..LLMMMDD.
''')]

# sedge and reeds for the lake shore: thin upright blades, a few brown cattail heads
REED = [_t('''
..L.......
..L....L..
.LL...L...
.LM..LL...
.LM..LM.L.
LLM..LM.L.
.LM.LLM.M.
.LMLLMM.M.
.LMLMMMMD.
LLMMMDMMD.
'''), _t('''
.L......
.L...L..
.LM..L..
.LM.LM..
..M.LM.L
.LMLLM.M
.LMLMMLM
LLMMMMMD
.MMDMDD.
''')]
CATTAIL = _t('''
.h.
cbd
cbd
cbd
cbd
.s.
.s.
''', legend={'h': 'leaf2', 'c': 'wood2', 'b': 'wood1', 'd': 'wood0', 's': 'leaf2'})

# ---------------------------------------------------------------- flowers (colour letters)
# a sunlit and a shaded version of each where it matters; stems are drawn separately
DAISY = [_t('''
.w.w.
wwgww
.wyw.
wwww.
.s.w.
''', legend={'w': 'white', 'g': 'gold3', 'y': 'gold2', 's': 'cloud2'}), _t('''
..w..
wwgw.
.wyww
w.w..
''', legend={'w': 'white', 'g': 'gold3', 'y': 'gold2'}), _t('''
.w.
wgw
.s.
''', legend={'w': 'white', 'g': 'gold3', 's': 'cloud2'})]
DAISY_SHADE = {'white': 'cloud2', 'cloud2': 'cloud1', 'gold3': 'gold2', 'gold2': 'gold1'}

BELL = [_t('''
.ab.
abbc
abbc
.dc.
''', legend={'a': 'purp3', 'b': 'purp2', 'c': 'purp1', 'd': 'purp0'}), _t('''
.ab..
abbc.
.bcc.
..d..
''', legend={'a': 'purp3', 'b': 'purp2', 'c': 'purp1', 'd': 'purp0'})]

COSMOS = [_t('''
.pp.p.
ppqpp.
.qyqqp
pqqqp.
.p.pp.
''', legend={'p': 'pink4', 'q': 'pink3', 'y': 'gold3'}), _t('''
.p.p.
ppqp.
.qyqp
pp.q.
''', legend={'p': 'pink3', 'q': 'pink2', 'y': 'gold3'})]

# bigger heads for the bed under the window, where they are seen close
DAISY_L = [_t('''
..w.w..
.wwwww.
wwwggwc
.wgyyw.
cwwyww.
.cwcwc.
..c.c..
''', legend={'w': 'white', 'g': 'gold3', 'y': 'gold2', 'c': 'cloud2'}), _t('''
.w..w.
wwwwwc
wwggw.
.wgyww
cwwwc.
..c.c.
''', legend={'w': 'white', 'g': 'gold3', 'y': 'gold2', 'c': 'cloud2'})]
COSMOS_L = [_t('''
.pp..p.
ppqqpp.
.qqyqqp
pqyyqp.
.pqqqpp
.pp.pq.
''', legend={'p': 'pink4', 'q': 'pink3', 'y': 'gold3'}), _t('''
..p.pp.
.ppqqp.
ppqyqqp
.qqyyqp
.pqqp..
pp..p..
''', legend={'p': 'pink3', 'q': 'pink2', 'y': 'gold4'})]
BELL_L = _t('''
..s....
.ab.s..
abbc.ab
abbcabbc
.dc.abbc
.....dc.
''', legend={'a': 'purp3', 'b': 'purp2', 'c': 'purp1', 'd': 'purp0', 's': 'leaf2'})
FOXTAIL = _t('''
.a.
aab
abb
.bc
.bc
..c
''', legend={'a': 'paper4', 'b': 'paper3', 'c': 'gold1'})

LAVENDER = _t('''
.a.
ab.
.bc
ab.
.bc
ab.
.bc
.c.
''', legend={'a': 'purp3', 'b': 'purp2', 'c': 'purp1'})

CLOVER = _t('''
.ww.
wpwp
.pp.
''', legend={'w': 'white', 'p': 'pink4'})

BUTTERCUP = [_t('''
.g.
gyg
.d.
''', legend={'g': 'gold4', 'y': 'gold3', 'd': 'gold1'}), _t('''
gg
yd
''', legend={'g': 'gold3', 'y': 'gold4', 'd': 'gold2'})]

HYDRANGEA = [_t('''
..ab.a..
.abbabc.
abbcbbcc
.bcbbcbc
abbcbcc.
.ccdccd.
..cd.d..
''', legend={'a': 'sky4', 'b': 'sky3', 'c': 'sky2', 'd': 'indigo3'}), _t('''
..ab.a..
.abbabc.
abbcbbcc
.bcbbcbc
abbcbcc.
.ccdccd.
..cd.d..
''', legend={'a': 'pink4', 'b': 'purp3', 'c': 'purp2', 'd': 'purp1'}), _t('''
.ab.a.
abbabc
bbcbcc
.bccbc
.ccdc.
..d...
''', legend={'a': 'sky4', 'b': 'sky3', 'c': 'sky2', 'd': 'indigo3'})]

SUSUKI = _t('''
.a.
abb
.bc
abc
.bc
abc
.c.
.c.
''', legend={'a': 'paper4', 'b': 'paper3', 'c': 'paper2'})

# ---------------------------------------------------------------- stones
STONES = [_t('''
..aab..
.abbbcc
abbbccd
.bccdd.
''', legend={'a': 'stone4', 'b': 'stone3', 'c': 'stone2', 'd': 'stone1'}), _t('''
.ab..
abbc.
bbccd
.cdd.
''', legend={'a': 'stone4', 'b': 'stone3', 'c': 'stone2', 'd': 'stone1'}), _t('''
..ab...
.abbcc.
abbbccd
bbcccdd
.cdddd.
''', legend={'a': 'stone4', 'b': 'stone3', 'c': 'stone2', 'd': 'stone1'}), _t('''
.ab.
bbcc
.cd.
''', legend={'a': 'stone4', 'b': 'stone3', 'c': 'stone2', 'd': 'stone1'})]

# ---------------------------------------------------------------- koi and ducks
# Koi seen from above, swimming right, three tail beats. Under water: drawn soft (alpha) by the
# caller. 'r' red/orange, 'w' white, 'k' dark (carp), 'g' gold, 'f' fin, 't' tail.
KOI_FRAMES = [
    ['..ff.....', 'twwrrwwr.', 'trrwwrrwr', 'twwrrwwr.', '..ff.....'],
    ['.........', '.twrrwwr.', 'ttrwwrrwr', '.twrrwwr.', '..ff.....'],
    ['..ff.....', '.twrrwwr.', 'ttrwwrrwr', '.twrrwwr.', '.........'],
]
KOI_KINDS = {
    'kohaku': {'r': 'fire3', 'w': 'white', 'f': 'cloud2', 't': 'fire2'},
    'sanke': {'r': 'fire3', 'w': 'cloud3', 'f': 'cloud2', 't': 'stone1'},
    'ogon': {'r': 'gold3', 'w': 'gold4', 'f': 'gold2', 't': 'gold2'},
    'carp': {'r': 'indigo0', 'w': 'indigo1', 'f': 'indigo0', 't': 'indigo0'},
}
# a mandarin drake and his plain brown duck, swimming right
DRAKE = _t('''
....hh.
...hwcb
.ooffws
oaaafo.
.dddd..
''', legend={'h': 'copper3', 'w': 'white', 'c': 'scarlet2', 'b': 'fire4', 'o': 'copper2', 'f': 'gold3',
             'a': 'indigo2', 'd': 'wood0', 's': 'scarlet3'})
DUCK = _t('''
....bb.
...bwbg
.bbbbb.
bccbb..
.dddd..
''', legend={'b': 'wood3', 'w': 'paper3', 'g': 'gold2', 'c': 'wood2', 'd': 'wood0'})

# ---------------------------------------------------------------- birds (seen from afar)
# 'w' wing, 'd' wing shade, 't' tip, 'b' body
BIRD_BIG = dict(
    up=['t.........t', '.w.......w.', '..wd...dw..', '....wbw....', '.....b.....'],
    high=['...........', 'tw.......wt', '..wwd.dww..', '....wbw....', '.....b.....'],
    level=['...........', '...........', 'ttwwdbdwwtt', '....bbb....', '...........'],
    down=['...........', '....wbw....', '..wd.b.dw..', '.w.......w.', 't.........t'])
BIRD_SMALL = dict(
    up=['.w...w.', '..w.w..', '...b...'],
    high=['t.....t', '.wd.dw.', '...b...'],
    level=['.......', 'twdbdwt', '..b.b..'],
    down=['...b...', '.wd.dw.', 't.....t'])
SWALLOW = dict(
    up=['.t...t.', '..w.w..', '...b...', '..t.t..'],
    high=['t.....t', '.ww.ww.', '...b...', '..t.t..'],
    level=['.......', 'twwbwwt', '..b.b..', '.t...t.'],
    down=['...b...', '.ww.ww.', 't.....t', '..t.t..'])


def preview(path, scale=10):
    """All templates on one sheet, toned with a leaf ramp, for checking by eye."""
    from PIL import Image
    ramp = [PAL[c] for c in ('ink', 'leaf0', 'leaf1', 'leaf2', 'leaf3', 'leaf4', 'leaf5')]
    groups = [BROAD, SMALL, NEEDLE, FAN, FAR, FAR_CONIFER, TUFT_S, TUFT_M, TUFT_L, ROSETTE, FERN, REED,
              DAISY + BELL + COSMOS + [LAVENDER, CLOVER] + BUTTERCUP + HYDRANGEA + [SUSUKI, CATTAIL] + STONES
              + [DRAKE, DUCK]]
    W = 4 + max(sum(t.w + 3 for t in g) for g in groups)
    H = 4 + sum(max(t.h for t in g) + 3 for g in groups)
    a = np.zeros((H, W, 4), np.uint8)
    a[..., :3] = (120, 160, 200)
    a[..., 3] = 255
    y = 2
    for g in groups:
        x = 2
        for t in g:
            for yy in range(t.h):
                for xx in range(t.w):
                    if t.mask[yy, xx]:
                        if t.cols is not None:
                            a[y + yy, x + xx, :3] = t.cols[yy, xx]
                        else:
                            a[y + yy, x + xx, :3] = ramp[int(np.clip(3 + t.off[yy, xx], 0, 6))]
            x += t.w + 3
        y += max(t.h for t in g) + 3
    Image.fromarray(a).resize((W * scale, H * scale), Image.NEAREST).save(path)


if __name__ == '__main__':
    import sys
    preview(sys.argv[1] if len(sys.argv) > 1 else 'templates.png')


# ---------------------------------------------------------------- tall grass from hand-placed blade strokes
# Each blade is a stroke list: control points from the root (y 0) up to the tip, placed by hand.
# A '*' as the first item marks a blade standing behind the others (drawn a step darker).
TALL_BLADES = [
    [[(8, 0), (7, -8), (5, -16), (2, -22)], [(9, 0), (9, -10), (10, -18), (11, -25)],
     [(10, 0), (12, -7), (15, -13), (18, -16)], ['*', (7, 0), (5, -5), (2, -9), (0, -11)],
     ['*', (9, 0), (8, -12), (8, -20)], [(11, 0), (11, -6), (13, -12), (13, -19)], ['*', (12, 0), (14, -4), (17, -7)]],
    [[(6, 0), (6, -9), (4, -17), (3, -23)], [(7, 0), (9, -9), (12, -15), (16, -18)], ['*', (5, 0), (3, -6), (0, -9)],
     [(8, 0), (8, -11), (9, -21), (8, -27)], ['*', (7, 0), (10, -6), (11, -13)], [(5, 0), (4, -4), (1, -6)]],
    [[(9, 0), (8, -6), (6, -13), (6, -20)], ['*', (10, 0), (11, -9), (14, -16), (15, -22)], [(8, 0), (5, -6), (2, -10)],
     [(10, 0), (13, -5), (17, -8), (19, -9)], ['*', (9, 0), (9, -8), (10, -15)], [(11, 0), (12, -10), (11, -17)],
     [(7, 0), (6, -10), (3, -15), (1, -16)]],
    [[(5, 0), (5, -10), (6, -18), (8, -24)], [(6, 0), (3, -8), (1, -13)], ['*', (7, 0), (9, -10), (12, -16)],
     [(6, 0), (7, -6), (10, -10), (13, -12)], ['*', (5, 0), (4, -9), (4, -17)]],
]


def _blade_cells(pts):
    """Points along a blade stroke at unit steps (linear between the hand-placed points)."""
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for i in range(n):
            t = i / n
            out.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
    out.append(pts[-1])
    return out


def blades_tpl(blades):
    """Render a stroke-list tuft to a tone template: blades 2 px wide at the root and 1 px at the tip,
    the left (lit) edge a step up, the tip catching the light; back blades a step down."""
    cells = {}
    order = sorted(blades, key=lambda b: 0 if b[0] == '*' else 1)
    for b in order:
        back = b[0] == '*'
        pts = b[1:] if back else b
        line = _blade_cells(pts)
        n = len(line)
        for i, (x, y) in enumerate(line):
            t = i / max(1, n - 1)
            X, Y = int(round(x)), int(round(y))
            if t < 0.55:
                cells[(X, Y)] = 'D' if back else 'L'
                cells[(X + 1, Y)] = 'O' if back else 'M'
            else:
                cells[(X, Y)] = ('M' if back else ('H' if t > 0.88 else 'L'))
    xs = [c[0] for c in cells]
    ys = [c[1] for c in cells]
    x0, y0 = min(xs), min(ys)
    w, h = max(xs) - x0 + 1, max(ys) - y0 + 1
    rows = [['.'] * w for _ in range(h)]
    for (x, y), ch in cells.items():
        rows[y - y0][x - x0] = ch
    for x in range(w):                                     # the roots sit in shade
        if rows[h - 1][x] != '.':
            rows[h - 1][x] = 'D'
    return Tpl([''.join(r) for r in rows])


TUFT_TALL = [blades_tpl(b) for b in TALL_BLADES]
