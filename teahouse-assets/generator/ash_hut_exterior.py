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
    q[0].save(os.path.join(d, f'{name}.gif'), save_all=True, append_images=q[1:], duration=int(round(1000 / max(1, fps))), loop=0)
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
                 (AH.Pi(AH.HATCH[0], AH.HATCH[3], 0), AH.Pi(AH.HATCH[1], AH.HATCH[2], 0)),
                 (AH.Pi(AH.WINDOW2[0], AH.WINDOW2[3], 0), AH.Pi(AH.WINDOW2[1], AH.WINDOW2[2], 0))]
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

    def animated(name, spr, desc, anim, n=24, fps=8, pad=(2, 2, 2, 2)):
        """A painted prop and a small loop drawn over it: anim(cv, f, ox, oy) with (ox, oy) the
        painter's (0, 0) in the frame."""
        o = K.outlined(spr)
        l, t, r, b = pad
        base = np.zeros((o.h + t + b, o.w + l + r, 4), np.uint8)
        base[t:t + o.h, l:l + o.w] = o.a
        frames = []
        for f in range(n):
            cv = Canvas(base.shape[1], base.shape[0])
            cv.a = base.copy()
            anim(cv, f, l + 1, t + 1)
            frames.append(cv.a)
        recs[name] = write_sprite(d, name, frames, fps, (l + o.w // 2, t + o.h - 2),
                                  extra=dict(desc=desc + f' ({n} frames at {fps} fps)'))

    def sawdust(cv, f, ox, oy):
        """Sawdust still sifting out of the cut onto its heap (the log's underside is at y 20)."""
        cx, y0, y1 = 36, 21, 30
        for k in range(3):
            y = y0 + (f * 9 // 8 + k * 4) % (y1 - y0 + 4)
            if y <= y1:
                cv.px(ox + cx + (k == 1), oy + y, 'ashsoil6' if k != 2 else 'ashsoil5')

    def spider(cv, f, ox, oy):
        """A spider letting itself down from the lean-to's eave on a thread and climbing back."""
        x, top = 21, 10
        s = math.sin(2 * math.pi * f / 24)
        L = int(round(9 + 7 * s))
        for y in range(top, top + L):
            cv.px(ox + x, oy + y, 'ash2')
        y = top + L
        for (dx, dy, c) in ((-2, 0, 'ash1'), (0, 0, 'char1'), (2, 0, 'ash1'),
                            (-1, 1, 'ash1'), (0, 1, 'char0'), (1, 1, 'ash1'),
                            (-2, 2, 'ash1'), (-1, 2, 'char0'), (0, 2, 'char0'), (1, 2, 'char0'), (2, 2, 'ash1'),
                            (-1, 3, 'char1'), (0, 3, 'char0'), (1, 3, 'char1'), (-2, 4, 'ash1'), (2, 4, 'ash1'),
                            (-1, 2, 'spirit2')):
            cv.px(ox + x + dx, oy + y + dy, c)

    def tag(cv, f, ox, oy):
        """The buyer's tag on a string at the end of the top plank, turning in the breeze."""
        x, y = 42, 2                                                # a nail in the top plank's end
        sw = (0, 1, 1, 1, 0, -1, -1, -1)[f % 8] if f % 24 < 16 else 0
        cv.px(ox + x, oy + y, 'ash1')
        for j in range(1, 4):                                       # the string
            cv.px(ox + x + 1 + (sw * j) // 3, oy + y + j, 'paper1')
        tx, ty = ox + x - 1 + sw, oy + y + 4
        for j in range(6):
            for i in range(5):
                if (i, j) in ((0, 0), (4, 0)):
                    continue                                        # clipped corners
                c = 'paper3'
                if i == 0 or j == 0:
                    c = 'paper4'
                if i == 4 or j == 5:
                    c = 'paper1'
                cv.px(tx + i, ty + j, c)
        cv.px(tx + 2, ty + 1, 'ash3')                               # the punched hole
        cv.hline(tx + 1, tx + 3, ty + 3, 'ash3')                    # the woodcutter's mark
        cv.px(tx + 2, ty + 4, 'ash3')

    def chopping_anim(top_x, top_y):
        def anim(cv, f, ox, oy):
            """Spirit motes still lifting off the old wood's rings: the forest's last breath."""
            for k in range(2):
                ph = (f + k * 12) % 24
                if ph >= 16:
                    continue
                x = top_x + k * 5 - 3 + int(round(1.5 * math.sin(ph * 0.5 + k)))
                y = top_y - 2 - ph
                c = ('spirit5', 'spirit4', 'spirit4', 'spirit3', 'spirit3', 'spirit2')[min(5, ph // 3)]
                cv.px(x, y, c)
                if ph < 6:
                    cv.px(x, y + 1, 'spirit2')
        return anim
    import ash_scenery as SCN
    stump = SCN.flora('stump_sawn')
    a0 = stump['frames'][0]
    cb = np.zeros((a0.shape[0] + 40, a0.shape[1] + 20, 4), np.uint8)
    cb[40:, 10:10 + a0.shape[1]] = a0
    ax = PR.axe(44, 2)
    ax.a = ax.a[::-1, :].copy()                                   # head down, sunk in the block
    axo = K.outlined(ax)
    top_y = 40 + int(np.nonzero(a0[:, a0.shape[1] // 2, 3])[0][0])
    tmp = Canvas(cb.shape[1], cb.shape[0]); tmp.a = cb
    tmp.blit(axo, cb.shape[1] // 2 - axo.w // 2 + 4, top_y - axo.h + 10)
    for (x, y, a0_) in ((8, cb.shape[0] - 6, -2.2), (cb.shape[1] - 12, cb.shape[0] - 5, -0.9)):
        w_ = Canvas(14, 12)
        PR.split_end(w_, 7, 7, 5.0, a0_, 1.7)
        tmp.blit(K.outlined(w_), x - 7, y - 8)
    anc = (10 + stump['anchor'][0], 40 + stump['anchor'][1])
    motes = chopping_anim(cb.shape[1] // 2 - 4, top_y + 2)
    frames = []
    for f in range(24):
        cv = Canvas(tmp.a.shape[1], tmp.a.shape[0])
        cv.a = tmp.a.copy()
        motes(cv, f, 0, 0)
        frames.append(cv.a)
    recs['chopping_block'] = write_sprite(d, 'chopping_block', frames, 8, anc,
                                          extra=dict(desc='The chopping block: a sawn ash stump, its top a disc of rings, '
                                                          'the axe sunk in it, split wedges round its foot; violet spirit '
                                                          'motes still lift off the rings (24 frames at 8 fps)'))
    animated('sawhorse', PR.sawhorse(70, 34, 4), 'A sawhorse of crossed ash poles, a log across it sawn halfway, the saw '
             'in the cut, sawdust still sifting down onto its heap', sawdust)
    animated('woodpile', PR.woodpile(110, 52, 3), 'Cut ash rounds stacked between stakes under a little bark-shingle '
             'roof; a spider lets itself down from the eave and climbs back', spider)
    animated('plank_stack', PR.plank_stack(44, 18, 5), 'Sawn ash planks stacked to dry, a buyer\'s paper tag on a string '
             'turning in the breeze', tag, pad=(2, 2, 6, 6))
    # the sap-tapped trees (the forest's own wrungbark and lantern ashes) with a spile and a bucket each
    for i, nm in enumerate(('wrungbark_ash', 'lantern_ash')):
        tree = SCN.flora(nm)
        tw_, th_ = tree['w'], tree['h']
        axx, ayy = tree['anchor']
        ty = ayy - 58                                               # tap height: a hand's reach up the trunk
        row = tree['frames'][0][ty, :, 3] > 0
        xs_ = np.nonzero(row)[0]
        near = xs_[np.argmin(np.abs(xs_ - axx))]
        run = [near]
        while run[-1] + 1 < tw_ and row[run[-1] + 1]:
            run.append(run[-1] + 1)
        tx = run[-1]                                                # the trunk's right edge at that height
        bucket = K.outlined(PR.bucket(13, 13, 'syrup', 30 + i))
        spile = Canvas(7, 3)
        spile.hline(0, 6, 0, 'ash6'); spile.hline(0, 6, 1, 'ash4'); spile.px(6, 2, 'ash3')
        frames = []
        for f in range(48):
            cv = Canvas(tw_ + 24, th_ + 4)
            fr = tree['frames'][(f * 2 // 3) % tree['n']]
            cv.a[:th_, :tw_] = fr
            cv.blit(K.outlined(spile), tx - 1, ty - 1)
            cv.line(tx + 2, ty + 6, tx + 7, ty + 1, 'paper2')
            cv.line(tx + 7, ty + 1, tx + 13, ty + 6, 'paper1')
            cv.blit(bucket, tx + 1, ty + 4)
            cv.blit(AH.anim_drip(f, 24, i * 7), tx + 6, ty + 2)
            frames.append(cv.a)
        recs[f'sap_tree_{i}'] = write_sprite(d, f'sap_tree_{i}', frames, 12, (axx, ayy),
                                             extra=dict(desc=f'A {tree["name"].replace("_", " ")} of the forest, tapped for its sap: '
                                                             'a wooden spile, a bucket hung under it on a rope, a drop of syrup '
                                                             'gathering and falling; the tree sways (48 frames at 12 fps)'))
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
