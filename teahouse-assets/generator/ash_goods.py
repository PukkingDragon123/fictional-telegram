"""The Ashwood lumber hut's goods: their names, words, prices and icons.

Every icon is drawn twice, at 32 and at 64 px, by the same recipes in ash_props at that size (never
a resize), centred with a transparent margin and given the selective outline. Each also gets an
8-frame loop: it bobs a pixel (two at 64) and a glint runs across it.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

from pixel import Canvas, PAL, RAMPS, LOOKUP, step
import ash_palette as AP
import ash_kit as K
import ash_props as PR

GOODS = [
    # id, name, price, description (the woodcutter's words), kind
    ('ash_bark', 'Ashwood Bark', 4, 'Silver bark off the dead ash, curled as it dried. Brews pale and calming.', 'ingredient'),
    ('charred_bark', 'Charred Bark', 6, 'Bark from the burnt stand, black right through. Smoky in a pot.', 'bark'),
    ('heartbark', 'Violet Heartbark', 18, 'Cut close to the heart, where the old violet still shows. Rare.', 'bark'),
    ('ash_syrup_bottle', 'Ash Syrup', 9, 'Sap of the ashen trees, boiled down slow in a birch-bark pail. Amber, with a violet glow.', 'syrup'),
    ('ash_syrup_jar', 'Keg of Ash Syrup', 14, 'A whole wax-sealed keg of it, thick enough to stand a spoon in.', 'syrup'),
    ('firewood_bundle', 'Firewood Bundle', 3, 'Split ash rounds, dry and tied. Burns long, smells of smoke and rain.', 'wood'),
    ('ash_planks', 'Ash Planks', 7, 'Sawn and stacked a season to dry. Silver grain, straight and true.', 'wood'),
    ('carved_bowl', 'Carved Ash Bowl', 12, 'Turned on the pole lathe, the spirit marks inlaid by hand.', 'carved'),
    ('spirit_charm', 'Spirit Charm', 10, 'A little forest spirit cut from ash, for the ones who left.', 'carved'),
    ('lantern_cap', 'Lantern Cap', 5, 'Glows amber on a dark night. Grows on the old logs by the step.', 'mushroom'),
    ('ghostgill', 'Ghostgill', 6, 'Pale as mist, gills you can see through. Mild and cool.', 'mushroom'),
    ('violet_ear', 'Violet Ear', 8, 'Shelf fungus that only takes on wood the spirits touched.', 'mushroom'),
    ('ashpuff', 'Ashpuff', 4, 'Squeeze it and it sighs out grey dust. Earthy, a little sweet.', 'mushroom'),
    ('silence_root', 'Silence Root', 5, 'Bone-white root that hushes a busy head. Dried on the beam.', 'ingredient'),
    ('mistberry', 'Mistberry', 3, 'Dusky berries with a bloom like fog. Tart, then honeyed.', 'ingredient'),
]
GOOD_BY_ID = {g[0]: g for g in GOODS}


def _draw(gid, S):
    """The item at roughly S px, as a Canvas (no outline yet)."""
    big = S >= 48
    if gid in ('ash_bark', 'charred_bark', 'heartbark'):
        kind = {'ash_bark': 'ash', 'charred_bark': 'char', 'heartbark': 'heart'}[gid]
        w, h = int(S * 0.86), int(S * 0.3)
        cv = Canvas(int(S * 0.92), int(S * 0.7))
        back = PR.bark_curl(int(w * 0.84), int(h * 0.86), kind, seed=2)
        front = PR.bark_curl(w, h, kind, seed=1)
        cv.blit(K.outlined(back), int(S * 0.08), 0)
        cv.blit(K.outlined(front), 0, cv.h - front.h - 2)
        if big:
            small = PR.bark_curl(int(w * 0.5), int(h * 0.62), kind, seed=3)
            cv.blit(K.outlined(small), int(S * 0.4), int(cv.h * 0.38))
        return cv
    if gid == 'ash_syrup_bottle':                                   # no glass: a birch-bark sap pail
        import ash_hut_craft as CR
        return CR.sap_pail2(int(S * 0.62), int(S * 0.5), seed=1)
    if gid == 'ash_syrup_jar':                                      # a wax-sealed keg
        import ash_hut_craft as CR
        return CR.wax_keg(int(S * 0.6), int(S * 0.8), seed=1)
    if gid == 'firewood_bundle':
        import ash_hut_craft as CR
        return CR.firewood_bundle2(int(S * 0.8), seed=1)
    if gid == 'ash_planks':
        import ash_hut_craft as CR
        return CR.plank_stack2(int(S * 0.9), int(S * 0.5), seed=1)
    if gid == 'carved_bowl':
        return PR.carved_bowl(int(S * 0.86), seed=1)
    if gid == 'spirit_charm':                                       # a bent-ash hoop with violet feathers
        import ash_hut_craft as CR
        return CR.spirit_hoop(int(S * 0.9), seed=1)
    if gid in ('lantern_cap', 'ghostgill', 'ashpuff', 'violet_ear'):
        return PR.mushroom(int(S * 0.74), gid, seed=1)
    if gid == 'silence_root':
        return PR.silence_root(int(S * 0.9), int(S * 0.5), seed=1)
    if gid == 'mistberry':
        return PR.mistberry_cluster(int(S * 0.8), int(S * 0.8), seed=1)
    raise KeyError(gid)


def icon(gid, S):
    """The S x S icon: the item centred (a little above centre, leaving room to bob), outlined."""
    it = _draw(gid, S - 4)
    it, _, _ = it.trim()
    o = K.outlined(it)
    o = Canvas(o.w, o.h) if o.w == 0 else o
    cv = Canvas(S, S)
    x = (S - o.w) // 2
    y = (S - o.h) // 2 + (1 if S <= 32 else 2) - (1 if S <= 32 else 2) // 2
    cv.blit(o, x, max(1, y))
    a = cv.a
    if a[0].any() or a[-1].any() or a[:, 0].any() or a[:, -1].any():     # keep a 1 px margin
        it2 = _draw(gid, S - 8)
        it2, _, _ = it2.trim()
        o = K.outlined(it2)
        cv = Canvas(S, S)
        cv.blit(o, (S - o.w) // 2, max(1, (S - o.h) // 2))
    return cv


BOB = {32: [0, 0, -1, -1, -1, -1, 0, 0], 64: [0, -1, -1, -2, -2, -1, -1, 0]}


def frames8(cv, S):
    """8 frames: a slow bob, and a glint (a diagonal band two steps lighter) crossing the item."""
    out = []
    al = cv.a[..., 3] > 0
    # the outline ring stays dark: only the inside takes the glint
    inner = al & np.roll(al, 1, 0) & np.roll(al, -1, 0) & np.roll(al, 1, 1) & np.roll(al, -1, 1)
    yy, xx = np.mgrid[0:S, 0:S]
    for f in range(8):
        fr = Canvas(S, S)
        a = cv.a.copy()
        pos = -S * 0.4 + f * (S * 1.9) / 7
        band = inner & (np.abs((xx + yy * 0.6) - pos) < (1.0 if S <= 32 else 1.6)) & (f in (2, 3, 4, 5))
        for y, x in zip(*np.nonzero(band)):
            a[y, x, :3] = step(tuple(int(v) for v in a[y, x, :3]), 2)
        tmp = Canvas(S, S)
        tmp.a = a
        fr.blit(tmp, 0, BOB[S][f])
        out.append(fr)
    return out


def export_items(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    recs = {}
    sheet_all = {}
    for (gid, name, price, desc, kind) in GOODS:
        rec = {'id': gid, 'name': name, 'price': price, 'desc': desc, 'kind': kind, 'sizes': {}}
        for S in (32, 64):
            ic = icon(gid, S)
            ic.save(os.path.join(out_dir, f'{gid}_{S}.png'))
            frs = frames8(ic, S)
            sh = np.concatenate([f.a for f in frs], axis=1)
            Image.fromarray(sh, 'RGBA').save(os.path.join(out_dir, f'{gid}_{S}_sheet.png'), optimize=True)
            rec['sizes'][str(S)] = {'icon': f'{gid}_{S}.png', 'sheet': f'{gid}_{S}_sheet.png', 'frames': 8, 'fps': 8,
                                    'w': S, 'h': S, 'sheet_cols': 8}
            sheet_all[(gid, S)] = (ic, frs)
        recs[gid] = rec
    with open(os.path.join(out_dir, 'items.json'), 'w') as fh:
        json.dump({'items': list(recs.values()),
                   'note': 'Each icon is drawn at its own size (32 and 64), not scaled. *_sheet.png: 8 frames left '
                           'to right at 8 fps, a bob and a glint; the plain PNG is frame 0 without the bob.'}, fh, indent=1)
    # previews: every icon at 3x on mist and on dark
    for bg in ('mist3', 'ash1'):
        n = len(GOODS)
        cols = 8
        rows = (n + cols - 1) // cols
        cv = Canvas(cols * 100 + 4, rows * 70 + 4, fill=bg)
        for i, (gid, *_rest) in enumerate(GOODS):
            r, c = divmod(i, cols)
            cv.blit(sheet_all[(gid, 64)][0], 4 + c * 100, 4 + r * 70)
            cv.blit(sheet_all[(gid, 32)][0], 70 + c * 100, 20 + r * 70)
        cv.image(3).save(os.path.join(out_dir, f'items_preview_3x_{bg}.png'), optimize=True)
    # an animated gif of the 64s
    ims = []
    for f in range(8):
        cv = Canvas(len(GOODS) * 66 // 2 + 4, 140, fill='mist3')
        for i, (gid, *_rest) in enumerate(GOODS):
            r, c = divmod(i, 8)
            cv.blit(sheet_all[(gid, 64)][1][f], 2 + c * 66, 2 + r * 68)
        ims.append(cv.image(2).convert('RGB'))
    pal = ims[0].quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    q = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in ims]
    q[0].save(os.path.join(out_dir, 'items_shine.gif'), save_all=True, append_images=q[1:], duration=125, loop=0)
    return recs


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..',
                                                              'ashwood_forest', 'items')
    export_items(out)
