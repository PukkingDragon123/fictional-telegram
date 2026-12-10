"""The lumber hut from outside, and its yard: sprites to stand in the Ashwood Forest panorama.

  exterior/      the cabin as an animated building sprite, made the way menu_teahouse.py makes the
                 teahouse (ash_house.py: the same oblique 3/4 view, log and plank textures laid on with an
                 exact affine map, a ray-marched bark-shingle roof with moss, shade traced toward the sun):
                 smoke from the stone chimney, the porch lanterns swinging, the carved sign, the windows'
                 light breathing. 96 frames at 12 fps.
  yard_props/    the chopping block with the axe in it, the sawhorse with a half-sawn log, the woodpile,
                 two sap-tapped ashen trees with buckets (the syrup dripping), the syrup kettle on its
                 tripod over a fire (the flames and the steam move). Each with its anchor (its foot).

Each sprite: <name>_sheet.png (frames left to right, wrapping to rows of at most 4096 px), <name>.png
(frame 0), <name>.json, <name>_preview_3x.png (on the mist and on the dark) and <name>.gif.

    python3 ash_hut_exterior.py
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT = os.path.join(HERE, '..', 'ashwood_forest', 'hut')

from pixel import Canvas, PAL                                  # noqa: E402
import ash_palette as AP                                       # noqa: E402
import ash_kit as K                                            # noqa: E402
import ash_props as PR                                         # noqa: E402

N, FPS = 96, 12


def _bbox(frames):
    al = np.zeros(frames[0].shape[:2], bool)
    for a in frames:
        al |= a[..., 3] > 0
    ys, xs = np.nonzero(al)
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def write_sprite(d, name, frames, fps, anchor, extra=None, pad=1):
    """frames: full-size RGBA arrays (all the same size); anchor in those coordinates."""
    os.makedirs(d, exist_ok=True)
    x0, y0, x1, y1 = _bbox(frames)
    x0, y0 = max(0, x0 - pad), max(0, y0 - pad)
    x1, y1 = min(frames[0].shape[1], x1 + pad), min(frames[0].shape[0], y1 + pad)
    w, h = x1 - x0, y1 - y0
    cols = max(1, min(len(frames), 4096 // w))
    rows = -(-len(frames) // cols)
    sheet = np.zeros((rows * h, cols * w, 4), np.uint8)
    for i, a in enumerate(frames):
        r, c = divmod(i, cols)
        sheet[r * h:(r + 1) * h, c * w:(c + 1) * w] = a[y0:y1, x0:x1]
    Image.fromarray(sheet, 'RGBA').save(os.path.join(d, f'{name}_sheet.png'), optimize=True)
    Image.fromarray(frames[0][y0:y1, x0:x1], 'RGBA').save(os.path.join(d, f'{name}.png'), optimize=True)
    rec = dict(name=name, frames=len(frames), fps=fps, w=w, h=h, sheet_cols=cols, sheet_rows=rows,
               sheet=f'{name}_sheet.png', frame0=f'{name}.png', anchor=[int(anchor[0] - x0), int(anchor[1] - y0)],
               loops=True)
    if extra:
        for k, v in extra.items():
            if isinstance(v, (list, tuple)) and len(v) and isinstance(v[0], (list, tuple)):
                rec[k] = [[int(p[0] - x0), int(p[1] - y0)] for p in v]
            elif isinstance(v, (list, tuple)) and len(v) == 4 and k.endswith('wall'):
                rec[k] = [int(v[0] - x0), int(v[1] - y0), int(v[2] - x0), int(v[3] - y0)]
            elif isinstance(v, (list, tuple)) and len(v) == 2 and all(isinstance(q, (int, float)) for q in v):
                rec[k] = [int(v[0] - x0), int(v[1] - y0)]
            else:
                rec[k] = v
    with open(os.path.join(d, f'{name}.json'), 'w') as fh:
        json.dump(rec, fh, indent=1)
    for bgname in ('mist3', 'ash1'):
        bg = Image.new('RGBA', (w + 24, h + 24), PAL[bgname] + (255,))
        bg.alpha_composite(Image.fromarray(frames[0][y0:y1, x0:x1], 'RGBA'), (12, 12))
        bg.resize((bg.width * 3, bg.height * 3), Image.NEAREST).save(os.path.join(d, f'{name}_preview_3x_{bgname}.png'))
    ims = []
    for a in frames:
        bg = Image.new('RGBA', (w + 8, h + 8), PAL['mist3'] + (255,))
        bg.alpha_composite(Image.fromarray(a[y0:y1, x0:x1], 'RGBA'), (4, 4))
        ims.append(bg.resize((bg.width * 2, bg.height * 2), Image.NEAREST).convert('RGB'))
    pal = ims[0].quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    q = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in ims]
    q[0].save(os.path.join(d, f'{name}.gif'), save_all=True, append_images=q[1:], duration=int(round(1000 / fps)), loop=0)
    return rec


# ---------------------------------------------------------------- the cabin
def exterior():
    import ash_house as AH
    sc, core = AH.build_hut()
    # the cabin alone: the Wrung Ash and its limbs belong to the clearing scene, not the sprite
    keep = ~np.isin(sc.part, (AH.PT_TRUNK, AH.PT_LIMB))
    hut = K.to_canvas(sc)
    hut.a[~keep] = 0
    hut.a = AP.selout(hut.a)
    hut.a = AP.despeckle(hut.a)
    # moss along the eave and leaves on the roof (the stamps), not the tree's leaves
    for (x, nm) in AH.ROOF_MOSS:
        z = AH.EZ0 + 2.0
        sx, sy = AH.P(x, AH.EAVE + AH.PITCH * 2.0, z)
        hut.blit(K.outlined(K.stamp_canvas(nm, 'ashleaf', 0), steps=1), int(sx) - 1, int(sy) - len(K.STAMPS[nm]) + 1)
    for (x, nm) in AH.ROOF_HANG:
        sx, sy = AH.P(x, AH.EAVE - AH.EAVE_T, AH.EZ0)
        hut.blit(K.outlined(K.stamp_canvas(nm, 'ashleaf', 0), steps=1), int(sx) - 1, int(sy))
    for ((x, z), nm) in AH.ROOF_LITTER:
        y = AH.EAVE + AH.PITCH * (z - AH.EZ0)
        sx, sy = AH.P(x, y, z)
        hut.blit(K.outlined(K.group_canvas(nm), steps=1), int(sx), int(sy))
    # the sign on its bracket (static part), the foot plants
    import random
    props, _ = AH.props_layer(random.Random(7))
    bx, by = AH.Pi(AH.POSTS[0][0], AH.FLOOR + 62, AH.POSTS[0][1])
    hut.a[by - 2:by + 14, bx - 30:bx + 4] = np.where(props.a[by - 2:by + 14, bx - 30:bx + 4, 3:4] > 0,
                                                     props.a[by - 2:by + 14, bx - 30:bx + 4], hut.a[by - 2:by + 14, bx - 30:bx + 4])
    win_rects = [(AH.Pi(AH.WINDOW[0], AH.WINDOW[3], 0), AH.Pi(AH.WINDOW[1], AH.WINDOW[2], 0)),
                 (AH.Pi(AH.HATCH[0], AH.HATCH[3], 0), AH.Pi(AH.HATCH[1], AH.HATCH[2], 0))]
    frames = []
    for f in range(N):
        cv = hut.copy()
        k = 0.5 + 0.5 * math.sin(2 * math.pi * f * 3 / N) * math.sin(2 * math.pi * f * 5 / N + 1.0)
        if k < 0.3:
            for (x0, y0), (x1, y1) in win_rects:
                reg = cv.a[y0:y1, x0:x1]
                for hi, lo in (('lamp3', 'lamp2'), ('lamp2', 'lamp1')):
                    mm = np.all(reg[..., :3] == PAL[hi], -1)
                    reg[mm, :3] = PAL[lo]
        cv.blit(AH.sign_frame(f), AH.SIGN_AT[0] - 2, AH.SIGN_AT[1] - 8)
        lt = AH.lantern_frames(f, 0)
        cv.blit(lt, 0, 0)
        sm, ox, oy = AH.anim_smoke(f)
        cv.blit(sm, ox, oy)
        frames.append(cv.a)
    door = AH.Pi((AH.DOOR[0] + AH.DOOR[1]) / 2, AH.FLOOR, 0)
    gx, gy = AH.Pi((AH.STEPS[1][0] + AH.STEPS[1][1]) / 2, 0, AH.STEPS[1][4] - 1)
    porch = [AH.Pi(x, AH.FLOOR, -12) for x in (14.0, 40.0, 110.0, 150.0)]
    steps = [AH.Pi((s[0] + s[1]) / 2 + dx, s[2], (s[3] + s[4]) / 2) for s in AH.STEPS for dx in (-8.0, 10.0)]
    cw0 = AH.Pi(AH.PANEL[0] + 1, AH.WALL_TOP - 8, 0)
    cw1 = AH.Pi(AH.PANEL[1] - 1, AH.FLOOR + 3, 0)
    return write_sprite(os.path.join(OUT, 'exterior'), 'lumber_hut', frames, FPS, (gx, gy),
                        extra=dict(ground_centre=[gx, gy], door=list(door), porch=[list(p) for p in porch],
                                   steps=[list(p) for p in steps], climb_wall=[cw0[0], cw0[1], cw1[0], cw1[1]],
                                   note='The woodcutter\'s cabin seen from the clearing (oblique 3/4 like the teahouse): '
                                        'smoke, swinging lanterns, the sign and the windows\' light move. anchor = '
                                        'ground_centre: the foot of the steps. climb_wall: the planked stretch '
                                        '[x0, y0, x1, y1] where a salamander can climb.'))


# ---------------------------------------------------------------- the yard
def yard():
    import ash_house as AH
    import ash_hut_paint as HP
    d = os.path.join(OUT, 'yard_props')
    recs = {}

    def still(name, spr, desc, anchor=None):
        o = K.outlined(spr)
        a = np.zeros((o.h + 4, o.w + 4, 4), np.uint8)
        a[2:2 + o.h, 2:2 + o.w] = o.a
        anc = anchor or (a.shape[1] // 2, 2 + o.h - 2)
        recs[name] = write_sprite(d, name, [a], 0, anc, extra=dict(desc=desc))
    still('chopping_block', PR.chopping_block(52, 56, 6), 'The chopping block, a big ash stump, the axe sunk in it, '
          'split wedges and chips round its foot')
    still('sawhorse', PR.sawhorse(70, 34, 4), 'A sawhorse of crossed ash poles, a log across it sawn halfway, the saw in the cut')
    still('woodpile', PR.woodpile(110, 52, 3), 'Cut ash rounds stacked between stakes under a little bark-shingle roof')
    still('plank_stack', PR.plank_stack(44, 18, 5), 'Sawn ash planks stacked to dry')
    # the sap-tapped trees with their buckets, the syrup dripping
    sc = K.Scene(160, 220)
    for i in range(2):
        sc = K.Scene(170, 230)
        K.set_origin(0, 0)
        tops = AH.sap_tree(sc, 85, 220, (6.5, 6.0)[i], seed=1.3 + i * 2.1, height=(150.0, 136.0)[i])
        K.depth_lines(sc, dz=2.0)
        base = K.to_canvas(sc)
        base.a = AP.selout(base.a)
        for j, (tx, ty, tz) in enumerate(tops):
            if j % 2 == 1:
                s = K.outlined(K.spray_canvas('spray_mid' if j != 3 else 'spray_big', 'ashleaf', 1), steps=1)
                base.blit(s, int(tx) - s.w // 2, int(-ty) + 220 - 220 - s.h // 2 + 0)
        sp_x, sp_y = 90, 150
        frames = []
        bucket = K.outlined(PR.bucket(13, 13, 'syrup', 30 + i))
        spile = Canvas(7, 3)
        spile.hline(0, 6, 0, 'ash6'); spile.hline(0, 6, 1, 'ash4'); spile.px(6, 2, 'ash3')
        for f in range(24):
            cv = base.copy()
            cv.blit(K.outlined(spile), sp_x - 1, sp_y - 1)
            cv.line(sp_x + 1, sp_y + 6, sp_x + 6, sp_y + 1, 'paper2')
            cv.line(sp_x + 6, sp_y + 1, sp_x + 12, sp_y + 6, 'paper1')
            cv.blit(bucket, sp_x, sp_y + 4)
            cv.blit(AH.anim_drip(f, 24, i * 7), sp_x + 5, sp_y + 2)
            frames.append(cv.a)
        recs[f'sap_tree_{i}'] = write_sprite(d, f'sap_tree_{i}', frames, 12, (85, 221),
                                             extra=dict(desc='A smaller wrung ash tapped for its sap: a wooden spile, a bucket '
                                                             'hung under it, a drop of syrup gathering and falling (24 frames)'))
    K.set_origin(AH.SX0, AH.SY0)
    # the syrup kettle on its tripod over the fire
    tp = K.outlined(PR.tripod_fire(44, 48, 7))
    kt = K.outlined(PR.kettle(20, 8))
    frames = []
    for f in range(48):
        cv = Canvas(70, 110)
        cv.blit(tp, 13, 110 - tp.h - 2)
        cv.blit(kt, 35 - kt.w // 2, 110 - 36)
        fire = AH.anim_fire(f * 2)
        cv.blit(fire, 35 - fire.w // 2, 110 - fire.h - 4)
        st = AH.anim_steam(f * 2, 0, 0)
        cv.blit(st, 25, 110 - 38 - st.h + 6)
        frames.append(cv.a)
    recs['syrup_kettle'] = write_sprite(d, 'syrup_kettle', frames, 12, (35, 107),
                                        extra=dict(desc='The syrup kettle hung from a tripod of poles over a fire in a ring '
                                                        'of stones: flames licking, coals breathing, sparks, steam (48 frames)'))
    with open(os.path.join(d, 'yard_props.json'), 'w') as fh:
        json.dump(list(recs.values()), fh, indent=1)
    return recs


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if what in ('all', 'exterior'):
        r = exterior()
        print('exterior', r['w'], r['h'], r['frames'])
    if what in ('all', 'yard'):
        r = yard()
        print('yard', {k: (v['w'], v['h'], v['frames']) for k, v in r.items()})
