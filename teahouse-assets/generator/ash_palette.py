"""The Ashwood Forest's colours, and the outline / cleanup passes every Ashwood sprite shares.

The forest's trees were purple, alive with spirits. The tribe took their wood, the spirits left,
and the trees died to ash: pale silver-grey bark with charcoal fissures, ashen silver-lilac
leaves still clinging. Here and there the old purple lingers - in the heartwood of a split
branch, in a few last leaves, in the glow-mites. Mist sits low between the trunks. The tribe
lives on: warm lantern light, smoke, mistberries, pale silence roots.

Ramps run dark -> light, light comes from the upper left. Import this module to register them
in pixel.RAMPS / PAL / LOOKUP (names like 'ash3', 'mistberry2').

    import ash_palette as AP
    a = AP.selout(a)          # selective outline round an RGBA sprite
    a = AP.despeckle(a)       # pull lone stray pixels into their neighbours' colour
"""
import numpy as np
import pixel

ASH_RAMPS = {
    # ash bark and worked ashwood: cool silver-greys with a faint warmth in the light
    'ash':       [(30, 28, 36), (46, 44, 54), (66, 64, 74), (90, 88, 98), (118, 116, 124), (148, 145, 150),
                  (180, 176, 178), (212, 207, 204), (236, 232, 226)],
    # charcoal: the burnt, fissured, darkest bark and char
    'char':      [(16, 14, 20), (28, 25, 32), (42, 38, 46)],
    # the ashen leaves: silver-lilac greys
    'ashleaf':   [(40, 36, 54), (60, 55, 78), (84, 78, 104), (112, 106, 132), (144, 138, 162), (178, 172, 192),
                  (210, 206, 220)],
    # what is left of the spirits: violet heartwood, the last purple leaves, the glow-mites
    'spirit':    [(40, 20, 62), (68, 32, 104), (104, 50, 148), (146, 84, 194), (190, 134, 228), (230, 196, 248)],
    # mistberries: dusky blue-violet berries with a bloom
    'mistberry': [(26, 24, 58), (44, 40, 98), (70, 66, 144), (106, 108, 192), (152, 160, 226), (204, 212, 246)],
    # silence root: pale bone-white roots with a cold tint
    'silroot':   [(62, 68, 76), (96, 104, 110), (136, 146, 148), (178, 186, 184), (218, 222, 214), (244, 244, 236)],
    # what still grows: muted sage moss, grass and ferns
    'sage':      [(24, 32, 32), (36, 50, 44), (52, 70, 56), (74, 94, 66), (104, 122, 80), (142, 156, 102),
                  (184, 190, 132)],
    # the forest floor: ash-grey soil, leaf litter
    'ashsoil':   [(30, 26, 30), (46, 40, 44), (66, 58, 60), (90, 80, 78), (118, 106, 100), (150, 138, 126),
                  (184, 172, 156)],
    # mist and the pale sky behind the trunks
    'mist':      [(96, 96, 120), (122, 122, 146), (150, 150, 172), (178, 178, 196), (206, 204, 218), (230, 228, 236),
                  (246, 244, 246)],
    # lantern and hearth light, the warm life of the tribe
    'lamp':      [(98, 40, 30), (156, 74, 38), (210, 120, 52), (242, 172, 82), (255, 218, 138), (255, 244, 204)],
}

for _r, _cols in ASH_RAMPS.items():
    pixel.RAMPS[_r] = _cols
    for _i, _c in enumerate(_cols):
        pixel.PAL[f'{_r}{_i}'] = _c
        pixel.LOOKUP.setdefault(_c, (_r, _i))


def _ramp_of(rgb):
    hit = pixel.LOOKUP.get(tuple(int(v) for v in rgb[:3]))
    return hit


def darker(rgb, n=2):
    """The colour n steps darker in its own ramp (or simply darkened if it is off-palette)."""
    hit = _ramp_of(rgb)
    if hit:
        r, i = hit
        return pixel.RAMPS[r][max(0, i - n)]
    return tuple(int(v * (0.62 ** n)) for v in rgb[:3])


def selout(a, steps=2, lit_steps=1, light=(-1, -1), corners=False):
    """Selective outline: every transparent pixel touching the sprite takes the colour of the part it
    touches, `steps` darker - so the line is dark brown round the trunk, deep violet round a berry,
    never a flat black. On the side facing the light it is only `lit_steps` darker. RGBA in, RGBA out
    (the array grows by nothing: leave a 1 px transparent margin round your art)."""
    a = np.asarray(a).copy()
    al = a[..., 3] > 0
    h, w = al.shape
    out = a.copy()
    nb = [(0, 1), (0, -1), (1, 0), (-1, 0)] + ([(1, 1), (1, -1), (-1, 1), (-1, -1)] if corners else [])
    cache = {}
    for dy, dx in nb:
        src = np.zeros_like(al)
        ys0, ys1 = max(0, dy), h + min(0, dy)
        xs0, xs1 = max(0, dx), w + min(0, dx)
        src[ys0 - dy:ys1 - dy, xs0 - dx:xs1 - dx] = al[ys0:ys1, xs0:xs1]
        todo = src & ~al & (out[..., 3] == 0)
        if not todo.any():
            continue
        # the neighbour's colour; outline on the lit side (neighbour lies down-right of us) is softer
        lit = (dy, dx) in ((1, 0), (0, 1), (1, 1)) and (light == (-1, -1))
        ys, xs = np.nonzero(todo)
        for y, x in zip(ys, xs):
            c = tuple(int(v) for v in a[y + dy, x + dx, :3])
            key = (c, lit)
            if key not in cache:
                cache[key] = darker(c, lit_steps if lit else steps)
            out[y, x, :3] = cache[key]
            out[y, x, 3] = 255
    return out


def despeckle(a, passes=1):
    """Lone pixels (no 4-neighbour shares their colour) take the colour most of their neighbours have:
    the cleanup a pixel artist does by hand so shapes read as clusters, not noise."""
    a = np.asarray(a).copy()
    for _ in range(passes):
        rgb = a[..., :3].astype(np.int32)
        key = (rgb[..., 0] << 16) | (rgb[..., 1] << 8) | rgb[..., 2]
        al = a[..., 3] > 0
        h, w = key.shape
        same = np.zeros((h, w), bool)
        nbk = []
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            k = np.full((h, w), -1)
            ys0, ys1 = max(0, dy), h + min(0, dy)
            xs0, xs1 = max(0, dx), w + min(0, dx)
            k[ys0 - dy:ys1 - dy, xs0 - dx:xs1 - dx] = np.where(al[ys0:ys1, xs0:xs1], key[ys0:ys1, xs0:xs1], -1)
            same |= (k == key)
            nbk.append(k)
        lone = al & ~same
        ys, xs = np.nonzero(lone)
        for y, x in zip(ys, xs):
            ks = [k[y, x] for k in nbk if k[y, x] >= 0]
            if len(ks) >= 3:
                best = max(set(ks), key=ks.count)
                if ks.count(best) >= 2:
                    a[y, x, :3] = (best >> 16 & 255, best >> 8 & 255, best & 255)
    return a


def ramp_rgb(name):
    return np.array(pixel.RAMPS[name], np.uint8)
