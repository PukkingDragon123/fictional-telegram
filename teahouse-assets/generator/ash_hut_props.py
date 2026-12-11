"""The lumber hut's props: what fills the three rooms, placed like the teahouse's (scene.json records).

Each prop is a separate sprite (props/roomN/<name>.png, a sheet of frames left to right when it moves,
props_3x/ the same at 3x) with a record in the teahouse's format: name, room, layer (wall / ceiling /
counter / npc / floor / front), x, y, w, h, draggable, desc, placed_by_default, file, frames, fps,
sheet. Goods the woodcutter sells carry an `item` (the id of their icon in ashwood_forest/items).
Light sources keep the names room_light.py lights by: furnace_fire / furnace_coals (the hearth),
paper_lantern_a / paper_lantern_b / red_lantern (the three lanterns), candle (on the workbench).
"""
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from pixel import Canvas, PAL                                       # noqa: E402
import ash_kit as K                                                  # noqa: E402
import ash_props as PR                                               # noqa: E402
import ash_hut_paint as HP                                           # noqa: E402
import layout as LY                                                  # noqa: E402

PROPS = []          # (record, frames)


def add(name, room, layer, x, y, frames, desc, fps=None, item=None, draggable=True, outline=True, placed=True,
        anims=None, on_click=None, extra=None):
    """anims: {state: (frames, fps)} - the engine's named states (the teahouse's "anims"), each written as
    its own sheet; on_click: the teahouse's list of {prop, play, then}."""
    fr = frames if isinstance(frames, list) else [frames]
    fr = [K.outlined(f) if outline else f for f in fr]
    st = {k: ([K.outlined(f) if outline else f for f in v[0]], v[1]) for k, v in (anims or {}).items()}
    every = fr + [f for v in st.values() for f in v[0]]
    w = max(f.w for f in every)
    h = max(f.h for f in every)

    def pad(fs):
        out = []
        for f in fs:
            a = np.zeros((h, w, 4), np.uint8)
            a[:f.h, :f.w] = f.a
            out.append(a)
        return out
    arrs = pad(fr)
    rec = dict(name=name, room=room, layer=layer, x=int(x) - 1 if outline else int(x), y=int(y) - 1 if outline else int(y),
               w=w, h=h, draggable=draggable, desc=desc, placed_by_default=placed)
    if len(arrs) > 1:
        rec['frames'] = len(arrs)
        rec['fps'] = fps or 6
    if item:
        rec['item'] = item
    if st:
        rec['_anims'] = {k: (pad(v[0]), v[1]) for k, v in st.items()}
    if on_click:
        rec['on_click'] = on_click
    if extra:
        rec.update(extra)
    PROPS.append((rec, arrs))
    return rec


def on(y_bottom, spr):
    """Top y for a sprite that stands on a surface at y_bottom."""
    return y_bottom - (spr[0].h if isinstance(spr, list) else spr.h) + 1


def room1():
    """The workshop, kept calm: the hearth and its fire, the kettle on the bare mantel, the long saw on
    the log wall, the workbench with the bowl he is carving and two tools, the lantern and the candle."""
    R = 1
    import ash_hut_rooms as HR
    fire, coals, RF = HR.fire_frames()
    for name, frs, desc in (('furnace_fire', fire, 'The fire in the stone hearth: two split ash logs burning on a bed of coal, '
                                                    'flames licking up, sparks, smoke curling out under the mantel (12 frames)'),
                            ('furnace_coals', coals, 'The front coals of the hearth bed and two embers on the slab (12 frames)')):
        c = [Canvas(f.shape[1], f.shape[0]) for f in frs]
        for cc, f in zip(c, frs):
            cc.a = f
        add(name, R, 'counter', RF.FX0, RF.FY0, c, desc, fps=10, draggable=False, outline=False)
    # the mantel: one thing on it
    kt = PR.kettle(34)
    add('iron_kettle', R, 'counter', 112, on(210, kt), kt, 'A black iron kettle on the warm end of the mantel')
    add('kettle_steam', R, 'counter', 118, on(210, kt) - 28, HP.steam_frames(18, 30), 'Steam off the kettle (8 frames)',
        fps=8, draggable=False, outline=False)
    # the lantern over the bench, the saw on the wall
    add('paper_lantern_a', R, 'ceiling', 300, 40,
        [HP.paper_lantern(26, 0.88 + 0.12 * math.sin(2 * math.pi * f / 8) * math.sin(4 * math.pi * f / 8 + 1)) for f in range(8)],
        'An ash-paper lantern over the workbench, the candle in it flickering (8 frames)', fps=6)
    cs = HP.crosscut_saw_solid(232)
    add('crosscut_saw_shadow', R, 'wall', 330 - 1, 146 - 1, HP.soft_shadow(K.outlined(cs), 2, 3, 70),
        'The saw\'s shadow on the logs', draggable=False, outline=False)
    add('crosscut_saw', R, 'wall', 330, 146, cs, 'The long crosscut saw on two pegs, its teeth set and filed, for the felling crew')
    import ash_hut_rooms as HR_
    soot, sx, sy = HR_.hearth_soot()
    add('hearth_soot', R, 'wall', sx, sy, soot, 'Soot over the hearth mouth, darkest just over the arch', draggable=False,
        outline=False)
    # on the workbench: the bowl he is carving, the hooked knife, the plane - and the candle he works by
    ty = LY.TABLE_Y
    hb = HP.carved_bowl_half(62, 1)
    add('half_carved_bowl', R, 'counter', 330, on(ty, hb), hb, 'A bowl half carved out of a split round of ash, knife facets '
        'on its outside, bark still on its underside', item='carved_bowl')
    sv = HP.bench_shavings(28, 3)
    add('bench_shavings', R, 'counter', 296, on(ty + 1, sv), sv, 'Curls of shaving beside the bowl', draggable=False)
    ax = HP.felling_axe_lying(76)
    add('felling_axe', R, 'counter', 404, on(ty, ax), ax, 'The felling axe laid on the bench, its haft dark where his hands go, '
        'the edge freshly honed')
    pl = HP.bench_plane(44)
    add('smoothing_plane', R, 'counter', 488, on(ty, pl), pl, 'A wooden smoothing plane, a shaving still curled in its mouth')
    cd = [HP.candle(18, 0.85 + 0.15 * math.sin(2 * math.pi * f / 8 * 3), f) for f in range(8)]
    add('candle', R, 'counter', 548, on(ty, cd), cd, 'A tallow candle on a clay dish (8 frames)', fps=8)


SLATE = [('ash_bark', 'BARK 4'), ('charred_bark', 'CHAR 6'), ('heartbark', 'HEART 18'), ('ash_syrup_bottle', 'SYRUP 9'),
         ('ash_syrup_jar', 'JAR 14'), ('firewood_bundle', 'WOOD 3'), ('ash_planks', 'PLANK 7'), ('carved_bowl', 'BOWL 12'),
         ('spirit_charm', 'CHARM 10'), ('lantern_cap', 'CAP 5'), ('ghostgill', 'GILL 6'), ('violet_ear', 'EAR 8'),
         ('ashpuff', 'PUFF 4'), ('silence_root', 'ROOT 5'), ('mistberry', 'BERRY 3')]
SLATE_Y0, SLATE_DY = 5, 7


def room2():
    """The shop, kept calm: the counter with the scale, the ledger and the bell; a small display of the
    goods on it (a bottle of syrup, a bundle of bark, a basket of lantern caps) and firewood stacked in
    front; one shelf with a bowl and a charm; the window; and the price slate, every good chalked on it."""
    R = 2
    ox = 640
    # one shelf left of the window, two pieces on it
    add('shelf_left', R, 'wall', ox + 40, 150, HP.wall_shelf(104, 6, 1), 'A shelf of the woodcutter\'s carving',
        draggable=False)
    bw = PR.carved_bowl(38, 1)
    add('carved_bowl_shelf', R, 'wall', ox + 54, on(151, bw), bw, 'A carved ash bowl, oiled to a soft shine', item='carved_bowl')
    chm = PR.spirit_charm(30, 2)
    add('spirit_charm_shelf', R, 'wall', ox + 106, on(151, chm), chm, 'A spirit charm carved from the heartwood',
        item='spirit_charm')
    # the price slate: one chalked row per good, each row its own hotspot (shop.json)
    sh = SLATE_Y0 + SLATE_DY * len(SLATE) + 4
    sl = HP.price_slate(72, sh, [t for _, t in SLATE])
    add('price_slate', R, 'wall', ox + 516, 62, sl, 'The slate of prices, every good the woodcutter sells chalked in runes',
        draggable=False, extra=dict(item_rows=[dict(item=it, y=SLATE_Y0 + i * SLATE_DY - 1 + 1, h=SLATE_DY)
                                               for i, (it, _) in enumerate(SLATE)]))
    add('paper_lantern_b', R, 'ceiling', ox + 310, 46,
        [HP.paper_lantern(28, 0.88 + 0.12 * math.sin(2 * math.pi * f / 8 + 1.3)) for f in range(8)],
        'An ash-paper lantern hung in the shop window (8 frames)', fps=6)
    # on the counter (COUNTER_Y 292)
    cy = LY.COUNTER_Y
    sc = HP_scale(54)
    add('balance_scale', R, 'counter', ox + 60, on(cy, sc), sc, 'A balance scale, a pinch of mistberries in one pan',
        item='mistberry')
    lg = HP.ledger(72, 3)
    add('ledger_quill', R, 'counter', ox + 150, on(cy, lg), lg, 'The open ledger with a quill in its ink pot')
    bt = HP.bottle(36, 'tall', 'amber', 0.75, 'wax', 'paper', seed=3)
    add('syrup_bottle_display', R, 'counter', ox + 300, on(cy, bt), bt, 'A bottle of ash syrup, the amber catching the window',
        item='ash_syrup_bottle')
    bb = PR.bark_bundle(48, 24, 'ash', 20)
    add('bark_bundle_display', R, 'counter', ox + 340, on(cy, bb), bb, 'A bundle of ashwood bark, stripped and tied',
        item='ash_bark')
    bk = PR.basket(56, 26, fill=PR.fill_mushrooms('lantern_cap'))
    add('mushroom_basket_display', R, 'counter', ox + 404, on(cy, bk), bk, 'A basket of lantern caps, glowing faintly',
        item='lantern_cap')
    bl = HP.service_bell(12)
    bidle, bring = HP.service_bell_states(12)
    add('service_bell', R, 'counter', ox + 500 - 5, on(cy, bl) - 5, bidle,
        'A brass bell to ring for the woodcutter; click it and it rings (anims idle / ring)',
        anims={'idle': (bidle, 12), 'ring': (bring, 12)},
        on_click=[dict(prop='service_bell', play='ring', then='idle')])
    # firewood stacked in front of the counter
    fw = Canvas(60, 44)
    fw.blit(PR.firewood_bundle(56, 24, seed=1), 2, 20)
    fw.blit(PR.firewood_bundle(48, 22, seed=2), 6, 2)
    add('firewood_display', R, 'front', ox + 524, 312, fw, 'Firewood, split and tied in bundles', item='firewood_bundle')


def HP_scale(w):
    """The balance scale (the shop's): dark wood post, a beam, brass pans on cords."""
    import ash_hut_inside as INS
    return INS.scale(w)


def room3():
    """The storage, kept calm: the three mushroom grow logs as the hero, the ladder up into the beams, the
    lantern, and a sack and a barrel."""
    R = 3
    ox = 1280
    for i, (cx, lean, kinds, h, item, nm) in enumerate((
            (100, -4, ('lantern_cap', 'ashpuff'), 184, 'lantern_cap', 'Lantern Caps and Ashpuffs'),
            (168, 5, ('ghostgill', 'violet_ear'), 194, 'ghostgill', 'Ghostgills and Violet Ears'),
            (236, -3, ('violet_ear', 'ashpuff'), 176, 'violet_ear', 'Violet Ears and Ashpuffs'))):
        lg = HP.mushroom_log_frames(h, r=13.0, lean=lean, kinds=kinds, seed=i + 1)
        add(f'mushroom_log_{i}', R, 'wall', ox + cx - lg[0].w // 2, 268 - lg[0].h, lg,
            f'An inoculated ash log stood on end against the wall, wax-sealed plugs in its bark, flushing with '
            f'{nm}; spores drift off the ripe caps and the lantern caps glow (24 frames)', fps=6, item=item)
    ld = HP.ladder(212, 22, 10)
    add('loft_ladder', R, 'ceiling', ox + 356, 268 - ld.h, ld, 'A ladder of ash poles leant up into the roof beams',
        draggable=False)
    add('red_lantern', R, 'ceiling', ox + 318, 46,
        [HP.paper_lantern(24, 0.86 + 0.14 * math.sin(2 * math.pi * f / 8 + 2.2)) for f in range(8)],
        'An ash-paper lantern in the storage (8 frames)', fps=6)
    s2 = HP.sack_spill(48, 56, 'root', 2)
    add('sack_silence_root', R, 'front', ox + 470, 300, s2, 'A sack of Silence Root, bone-white roots over its lip',
        item='silence_root')
    b = PR.barrel(40, 52, content='syrup')
    add('syrup_barrel', R, 'front', ox + 548, 296, b, 'A barrel of ash syrup', item='ash_syrup_jar')


def build():
    PROPS.clear()
    room1()
    room2()
    room3()
    return PROPS


def export(base, props=None):
    """props/roomN/*.png (+ _sheet.png), props_3x/roomN/ at 3x; returns the records."""
    import shutil
    props = props or build()
    for sub in ('props', 'props_3x'):                               # no stale sprites from earlier builds
        shutil.rmtree(os.path.join(base, sub), ignore_errors=True)
    recs = []
    for rec, arrs in props:
        rd = f'room{rec["room"]}'
        d = os.path.join(base, 'props', rd)
        d3 = os.path.join(base, 'props_3x', rd)
        os.makedirs(d, exist_ok=True)
        os.makedirs(d3, exist_ok=True)
        Image.fromarray(arrs[0], 'RGBA').save(os.path.join(d, rec['name'] + '.png'), optimize=True)
        Image.fromarray(arrs[0], 'RGBA').resize((rec['w'] * 3, rec['h'] * 3), Image.NEAREST).save(
            os.path.join(d3, rec['name'] + '.png'), optimize=True)
        rec = dict(rec, file=f'props/{rd}/{rec["name"]}.png')
        if len(arrs) > 1:
            sh = np.concatenate(arrs, axis=1)
            Image.fromarray(sh, 'RGBA').save(os.path.join(d, rec['name'] + '_sheet.png'), optimize=True)
            Image.fromarray(sh, 'RGBA').resize((sh.shape[1] * 3, sh.shape[0] * 3), Image.NEAREST).save(
                os.path.join(d3, rec['name'] + '_sheet.png'), optimize=True)
            rec['sheet'] = f'props/{rd}/{rec["name"]}_sheet.png'
        if '_anims' in rec:
            anims = {}
            for state, (fr, fps) in rec.pop('_anims').items():
                sh = np.concatenate(fr, axis=1)
                nm = f'{rec["name"]}_{state}_sheet.png'
                Image.fromarray(sh, 'RGBA').save(os.path.join(d, nm), optimize=True)
                Image.fromarray(sh, 'RGBA').resize((sh.shape[1] * 3, sh.shape[0] * 3), Image.NEAREST).save(
                    os.path.join(d3, nm), optimize=True)
                anims[state] = dict(frames=len(fr), fps=fps, sheet=f'props/{rd}/{nm}')
            rec['anims'] = anims
        recs.append(rec)
    return recs
