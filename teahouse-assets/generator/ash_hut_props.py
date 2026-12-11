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
import ash_hut_craft as CR                                           # noqa: E402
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


def hang(name, R, layer, px, py, sets, desc, fps=12, item=None, click=None, **kw):
    """A hanging thing whose pivot (its chain's or cord's top) is at (px, py): sets = (loop, react) from
    ash_phys; the react plays when it is clicked (an action) or, for a good, when it is bought."""
    idle, react = sets
    x = px - idle[0].w // 2
    oc = [dict(prop=name, play='react', then='idle')] if click else None
    return add(name, R, layer, x, py, idle, desc, fps=fps, item=item, anims={'react': (react, fps)}, on_click=oc, **kw)


def stand(name, R, layer, x, y_bottom, spr, desc, item=None, height=3.0, **kw):
    """A standing thing on a surface at y_bottom; a good hops (anticipation, hop, land, settle) when bought."""
    if item:
        rest, react = CR.hop_set(spr, height)
        return add(name, R, layer, x - 1, on(y_bottom, rest), rest, desc, item=item, anims={'react': (react, 14)}, **kw)
    return add(name, R, layer, x, on(y_bottom, spr), spr, desc, **kw)


def room1():
    """The workshop, full and worked in: the hearth with its fire, sparks and soot; on the mantel the
    iron kettle steaming, a kuksa, a whittled bird and the felling wedges, the skillet hung on the
    chimney stones, herbs drying over the warmth; on the log wall the snowshoes, a peg rail of tools
    (froe, broad axe, auger, burl mallet), the long crosscut saw, a shelf of books and carvings under an
    antler plaque, the spokeshave and the log rule; the workbench with the bowl he is carving, the
    felling axe, his tool roll, the plane and the candle; under it his boots, a basket of kindling and
    split wood; the peavey leant in the corner; the oil lantern over it all."""
    R = 1
    import ash_hut_rooms as HR
    fire, coals, RF = HR.fire_frames()
    fire = CR.fire_lean(fire, fps=10, seed=3)
    for name, frs, desc in (('furnace_fire', fire, 'The fire in the stone hearth: two split ash logs burning on a bed of coal, '
                                                    'the flames leaning in the draught (12 frames)'),
                            ('furnace_coals', coals, 'The front coals of the hearth bed and two embers on the slab (12 frames)')):
        c = [Canvas(f.shape[1], f.shape[0]) for f in frs]
        for cc, f in zip(c, frs):
            cc.a = f
        add(name, R, 'counter', RF.FX0, RF.FY0, c, desc, fps=10, draggable=False, outline=False)
    add('hearth_sparks', R, 'counter', 80, 236, CR.spark_frames(120, 80, 22, 98, 70, seed=4),
        'Sparks thrown up off the logs, slowed by the air and falling back as they cool (24 frames)',
        fps=12, draggable=False, outline=False)
    soot, sx, sy = HR.hearth_soot()
    add('hearth_soot', R, 'wall', sx, sy, soot, 'Soot over the hearth mouth, darkest just over the arch', draggable=False,
        outline=False)
    # the chimney breast and the mantel (its top at y 210)
    for i, (x, kind) in enumerate(((78, 'silence'), (122, 'berry'), (168, 'silence'), (206, 'berry'))):
        hang(f'drying_herbs_{i}', R, 'ceiling', x, 42, CR.hang_set(CR.hanging_herbs(36 + (i % 2) * 6, kind, seed=i), seed=i + 3),
             'A bunch of ' + ('silence root' if kind == 'silence' else 'mistberry sprigs') + ' hung over the chimney to dry, '
             'swaying in the warm draught (24 frames)', item='silence_root' if kind == 'silence' else 'mistberry')
    fi = CR.fire_irons(58)
    add('fire_irons', R, 'wall', 50, 118, fi, 'The fire irons on their bar in the chimney stones: poker, shovel and tongs, '
        'brass knobs, twisted shanks, rust where the heat has been')
    sk = CR.skillet(40)
    add('skillet', R, 'wall', 186, 118, sk, 'A cast-iron skillet hung by its handle on a nail in the chimney stones')
    kt = CR.kettle2()
    kx, ky = 94, on(210, kt) + 1
    add('iron_kettle', R, 'counter', kx, ky, kt, 'A cast-iron kettle on the warm end of the mantel: the bail up with its '
        'wooden grip, the lid seated in the mouth, the spout, three short feet; soot on the belly, the fire lighting its edge')
    add('kettle_steam', R, 'counter', kx + kt.spout[0] - 5, ky + kt.spout[1] - 27, HP.steam_frames(18, 30, n=24, seed=2),
        'Steam off the kettle: puffs thrown off the spout, slowed by the air, carried up by their warmth (24 frames)',
        fps=12, draggable=False, outline=False)
    kb = CR.bark_bundle2(40, 14, 'char', 31)
    add('mantel_bark', R, 'counter', 192, on(210, kb), kb, 'A bundle of charred bark kept dry by the chimney for kindling')
    # the log wall
    ss = CR.snowshoes(70)
    add('snowshoes', R, 'wall', 244, 60, ss, 'A pair of snowshoes on one nail: bent-ash frames, rawhide lacing, the bindings')
    hang('paper_lantern_a', R, 'ceiling', 304, 40, CR.lantern_set(seed=1, chain=10),
         'An oil lantern on its chain over the workbench: it sways in the draughts, its flame leaning and guttering '
         '(24 frames); click it and it swings', click=True)
    add('tool_rail', R, 'wall', 326, 78, CR.peg_rail(146, [8, 48, 92, 130], seed=2), 'A peg rail for the hand tools',
        draggable=False)
    for (nm, spr, x, y, d) in (('froe', CR.froe(), 330, 92, 'The froe for riving shingles, its haft worn pale'),
                               ('broad_axe', CR.broad_axe(), 368, 82, 'The broad axe for hewing beams, the bit chisel-edged'),
                               ('auger', CR.auger(), 412, 80, 'A T-handled auger, the twist of its bit bright'),
                               ('burl_mallet', CR.mallet(), 452, 84, 'A mallet of knotted burl, its faces bruised')):
        add(nm, R, 'wall', x, y, spr, d)
    add('antlers', R, 'wall', 504, 42, CR.antler_mount(), 'A shed antler pair on a skull cap, mounted on a carved ash '
        'shield pegged to the logs: knobbed burrs, pearled beams, polished tips', outline=False)
    add('wall_shelf_r', R, 'wall', 478, 110, CR.wall_shelf(100, seed=3), 'A thick shelf on forged brackets', draggable=False)
    for (nm, spr, x, d) in (('shelf_books', CR.books(), 484, 'Three old books leant together, the gilt worn brown'),
                            ('shelf_bark', CR.bark_bundle2(40, 12, 'ash', 33), 524, 'Ash bark, tied and kept dry on the shelf')):
        add(nm, R, 'wall', x, on(110, spr), spr, d)
    cs = HP.crosscut_saw_solid(232)
    add('crosscut_saw', R, 'wall', 330, 146, cs, 'The long crosscut saw on two pegs, its teeth set and filed, for the felling crew')
    add('log_rule', R, 'wall', 566, 166, CR.log_rule(92), 'The log rule on its leather loop, ruled with tally cuts')
    add('tool_rail_low', R, 'wall', 352, 180, CR.peg_rail(118, [10, 62, 104], seed=7), 'A second peg rail under the saw',
        draggable=False)
    add('drawknife', R, 'wall', 358, 186, CR.drawknife(48), 'A drawknife for peeling bark off the logs, its handles worn')
    add('adze', R, 'wall', 414, 186, CR.adze2(42), 'An adze for hollowing bowls and troughs, the blade dished and bright')
    hang('bark_strips_drying', R, 'wall', 470, 186, CR.hang_set(CR.bark_strips2(56, n=4, seed=3), seed=51, strength=1.5),
         'Strips of bark hung from the rail to dry, stirring in the draught (24 frames)', item='ash_bark')
    add('rope_hank', R, 'wall', 256, 156, CR.rope_coil(44, 1), 'A coil of hemp rope on a peg, lashed at the top, its '
        'ends hanging')
    # the workbench (its top at TABLE_Y)
    ty = LY.TABLE_Y
    stand('half_carved_bowl', R, 'counter', 300, ty, HP.carved_bowl_half(62, 1), 'A bowl half carved out of a split round '
          'of ash, knife facets on its outside, bark still on its underside', item='carved_bowl', height=2.0)
    ax = HP.felling_axe_lying(76)
    add('felling_axe', R, 'counter', 366, on(ty, ax), ax, 'The felling axe laid on the bench, its haft dark where his hands go')
    tr = CR.tool_roll_closed(54)
    add('tool_roll', R, 'counter', 446, on(ty, tr), tr, 'His leather tool roll, rolled and tied with thongs, the handles '
        'of his chisels and gouges standing out of its end')
    pl = HP.bench_plane(44)
    add('smoothing_plane', R, 'counter', 506, on(ty, pl), pl, 'A wooden smoothing plane, a shaving still curled in its mouth')
    cd = CR.candle_frames(seed=5)
    add('candle', R, 'counter', 556, on(ty, cd), cd, 'A tallow candle in an iron pricket, its flame leaning in the '
        'draughts (24 frames)', fps=12)
    # under the bench (its shelf at TABLE_SHELF_Y)
    sy_ = LY.TABLE_SHELF_Y
    bt = CR.boots(44)
    add('boots', R, 'counter', 290, on(sy_, bt), bt, 'His boots, one stood, one slumped against it, laces loose')
    stand('kindling_basket', R, 'counter', 344, sy_, CR.woven_basket(30, 20, CR.fill_kindling, seed=2),
          'A woven basket of kindling', item='firewood_bundle')
    stand('split_wood', R, 'counter', 386, sy_, CR.split_pile(52, 36, seed=6), 'Ash rounds stacked under the bench, '
          'bark on, drying', item='firewood_bundle', height=1.5)
    pv = CR.peavey(160)
    add('peavey', R, 'counter', 604, on(300, pv), pv, 'The peavey leant in the corner, its hooked dog hanging from the hinge')


SLATE = [('ash_bark', 'BARK 4'), ('charred_bark', 'CHAR 6'), ('heartbark', 'HEART 18'), ('ash_syrup_bottle', 'SYRUP 9'),
         ('ash_syrup_jar', 'KEG 14'), ('firewood_bundle', 'WOOD 3'), ('ash_planks', 'PLANK 7'), ('carved_bowl', 'BOWL 12'),
         ('spirit_charm', 'CHARM 10'), ('lantern_cap', 'CAP 5'), ('ghostgill', 'GILL 6'), ('violet_ear', 'EAR 8'),
         ('ashpuff', 'PUFF 4'), ('silence_root', 'ROOT 5'), ('mistberry', 'BERRY 3')]
SLATE_Y0, SLATE_DY = 5, 7


def room2():
    """The shop, full of the woodcutter's goods and his life: a spoon rack, shelves of blankets, books
    and carvings, a grey pelt on the left wall; the price slate, the log rule, his check coat and hat on
    pegs on the right; herbs and berries drying from the beams over the window, carvings and a basket on
    the sill; on the counter the scale, the ledger, a birch-bark sap pail, a wax-sealed keg, bark in three
    kinds, baskets of mushrooms and the bell; in front the tapped cask, a plank stack, baskets and the
    firewood."""
    R = 2
    ox = 640
    # the left wall
    add('spoon_rack', R, 'wall', ox + 62, 58, CR.spoon_rack(64, seed=2), 'A rack of carved spoons and two kuksas on pegs')
    add('shelf_upper', R, 'wall', ox + 56, 120, CR.wall_shelf(98, seed=4), 'A shelf on forged brackets', draggable=False)
    fb = CR.folded_blankets2(40, 'trade', 2, seed=1)
    add('folded_blankets', R, 'wall', ox + 60, on(120, fb), fb, 'Two folded wool blankets, a striped trade blanket on a grey one')
    bk = CR.books(30)
    add('shelf_books', R, 'wall', ox + 104, on(120, bk), bk, 'Old books, cracked spines with raised bands')
    add('shelf_lower', R, 'wall', ox + 56, 170, CR.wall_shelf(98, seed=5), 'A second shelf', draggable=False)
    hang('spirit_charm_shelf', R, 'wall', ox + 140, 122, CR.hang_set(CR.spirit_hoop(40, 2), seed=61, strength=1.5),
         'A spirit charm hung under the shelf: a bent-ash hoop bound in rawhide, a sinew web, violet feathers on beaded '
         'cords, stirring in the draught (24 frames)', item='spirit_charm')
    gb = CR.folded_blankets2(44, 'grey', 2, seed=4)
    add('grey_blankets', R, 'wall', ox + 60, on(170, gb), gb, 'Grey herringbone wool blankets folded on the lower shelf')
    stand('shelf_keg', R, 'wall', ox + 112, 170, CR.wax_keg(20, 24, seed=5), 'A small keg of ash syrup, its bung sealed '
          'with violet wax', item='ash_syrup_jar')
    add('grey_pelt', R, 'wall', ox + 80, 175, CR.hoop_pelt(52, 70, 'grey', 3), 'A grey wolf hide laced into a bent-sapling '
        'hoop with rawhide to dry, its edges curling', outline=False)
    # the right wall: the slate, the rule, the coat and hat
    sh = SLATE_Y0 + SLATE_DY * len(SLATE) + 4
    sl = HP.price_slate(72, sh, [t for _, t in SLATE])
    add('price_slate', R, 'wall', ox + 516, 62, sl, 'The slate of prices, every good the woodcutter sells chalked in runes',
        draggable=False, extra=dict(item_rows=[dict(item=it, y=SLATE_Y0 + i * SLATE_DY - 1 + 1, h=SLATE_DY)
                                               for i, (it, _) in enumerate(SLATE)]))
    add('log_rule', R, 'wall', ox + 496, 72, CR.log_rule(96), 'A log rule on its loop, for the planks')
    add('coat_rail', R, 'wall', ox + 500, 180, CR.peg_rail(80, [10, 58], seed=6), 'A peg rail by the door', draggable=False)
    add('check_coat', R, 'wall', ox + 485, 180, CR.coat2(86), 'His red and black check coat hung by its loop: collar up, '
        'sleeves hanging, horn buttons, a grey patch at the elbow')
    add('cord_coil', R, 'wall', ox + 546, 180, CR.rope_coil(36, 2), 'A coil of cord on the second peg')
    # the beams over the window
    hang('paper_lantern_b', R, 'ceiling', ox + 320, 44, CR.lantern_set(seed=2, chain=14),
         'An oil lantern hung in the shop window, swaying, its flame leaning (24 frames); click it and it swings', click=True)
    for i, (x, kind, item) in enumerate(((196, 'silence', 'silence_root'), (250, 'berry', 'mistberry'),
                                         (396, 'silence', 'silence_root'), (446, 'berry', 'mistberry'))):
        hang(f'beam_herbs_{i}', R, 'ceiling', ox + x, 42, CR.hang_set(CR.hanging_herbs(40 + (i % 2) * 4, kind, seed=10 + i),
                                                                       seed=20 + i),
             ('Silence root' if kind == 'silence' else 'Mistberry sprigs') + ' drying from the beam, swaying (24 frames)',
             item=item)
    # the sill (y 212)
    stand('sill_berries', R, 'wall', ox + 176, 212, CR.woven_basket(34, 14, CR.fill_berries, handle=False, seed=4),
          'A flat basket of mistberries on the sill', item='mistberry')
    ant = CR.sill_antlers()
    add('sill_antler', R, 'wall', ox + 420, on(212, ant), ant, 'A shed antler pair propped on the sill')
    # on the counter (COUNTER_Y 292)
    cy = LY.COUNTER_Y
    sc = HP_scale(54)
    add('balance_scale', R, 'counter', ox + 58, on(cy, sc), sc, 'A balance scale, a pinch of mistberries in one pan',
        item='mistberry')
    lg = HP.ledger(72, 3)
    add('ledger_quill', R, 'counter', ox + 116, on(cy, lg), lg, 'The open ledger and his quill')
    stand('sap_pail', R, 'counter', ox + 196, cy, CR.sap_pail2(24, 22, seed=1), 'A birch-bark pail of ash syrup: the bark '
          'laced with root, a bent-wood rim, a wire bail, the sap catching the light', item='ash_syrup_bottle')
    stand('syrup_keg', R, 'counter', ox + 226, cy, CR.wax_keg(26, 32, seed=2), 'A small keg of ash syrup, its bung sealed '
          'with violet wax', item='ash_syrup_jar')
    stand('bark_bundle_display', R, 'counter', ox + 260, cy, CR.bark_bundle2(48, 22, 'ash', 20), 'A bundle of ashwood bark, '
          'stripped and tied', item='ash_bark', height=2.0)
    stand('charred_bark_display', R, 'counter', ox + 312, cy, CR.bark_bundle2(40, 18, 'char', 21), 'Charred bark from the '
          'burnt stand, tied', item='charred_bark', height=2.0)
    stand('lantern_cap_basket', R, 'counter', ox + 356, cy, CR.woven_basket(40, 20, CR.fill_mushroom_heap('lantern_cap'), seed=5),
          'A woven basket of lantern caps, glowing faintly', item='lantern_cap')
    stand('violet_ear_basket', R, 'counter', ox + 402, cy, CR.woven_basket(36, 18, CR.fill_mushroom_heap('violet_ear'),
                                                                           handle=False, seed=6),
          'A basket of violet ears', item='violet_ear')
    stand('heartbark_display', R, 'counter', ox + 444, cy, CR.bark_bundle2(36, 16, 'heart', 22), 'Violet heartbark, '
          'tied in a small bundle: rare', item='heartbark', height=2.0)
    bl = HP.service_bell(12)
    bidle, bring = HP.service_bell_states(12)
    add('service_bell', R, 'counter', ox + 494, on(cy, bidle), bidle,
        'A brass bell to ring for the woodcutter; click it and it is struck, rocks on its foot and settles '
        '(anims idle / ring)', anims={'idle': (bidle, 12), 'ring': (bring, 12)},
        on_click=[dict(prop='service_bell', play='ring', then='idle')])
    ht = CR.felt_hat(30)
    add('felt_hat', R, 'counter', ox + 566, on(cy, ht), ht, 'His battered felt hat left on the counter, a plaited bark band '
        'and a feather in it')
    # in front of the counter
    ck = CR.cask_frames(64, 46, n=12, seed=1)
    add('syrup_cask', R, 'front', ox + 8, 352 - ck[0].h, ck, 'A tapped cask of ash syrup on its cradle, a drop swelling on '
        'the spigot and falling into the tin cup (12 frames)', fps=12, item='ash_syrup_bottle')
    stand('plank_stack', R, 'front', ox + 120, 350, CR.plank_stack2(76, 28, seed=3), 'Sawn ash planks, stickered and stacked to dry',
          item='ash_planks', height=1.5)
    stand('ghostgill_basket', R, 'front', ox + 214, 352, CR.woven_basket(42, 22, CR.fill_mushroom_heap('ghostgill'), seed=7),
          'A woven basket of ghostgills, pale as mist', item='ghostgill')
    stand('ashpuff_basket', R, 'front', ox + 392, 352, CR.woven_basket(38, 20, CR.fill_mushroom_heap('ashpuff'), seed=8),
          'A basket of ashpuffs', item='ashpuff')
    fw = Canvas(64, 36)
    fw.blit(CR.firewood_bundle2(34, seed=1), 0, 2)
    fw.blit(CR.firewood_bundle2(30, seed=3), 32, 6)
    stand('firewood_display', R, 'front', ox + 524, 356, fw, 'Firewood, split and tied in bundles', item='firewood_bundle',
          height=1.5)


def HP_scale(w):
    """The balance scale (the shop's): dark wood post, a beam, brass pans on cords."""
    import ash_hut_inside as INS
    return INS.scale(w)


def room3():
    """The storage, stacked and hung: the three mushroom grow logs as the hero; a brown pelt, the block
    and tackle on the beam, a hank of rope; the sawhorse with a log half sawn; the ladder; the oil
    lantern; under the round window the treadle grindstone and two sap pails, a basket of ashpuffs on
    the sill, silence root drying beside it; in front the chopping block, a basket of ghostgills, split
    wood, crates, the sack of roots and the tapped cask."""
    R = 3
    ox = 1280
    for i, (cx, lean, kinds, h, item, nm) in enumerate((
            (100, -4, ('lantern_cap', 'ashpuff'), 184, 'lantern_cap', 'Lantern Caps and Ashpuffs'),
            (168, 5, ('ghostgill', 'violet_ear'), 194, 'ghostgill', 'Ghostgills and Violet Ears'),
            (236, -3, ('violet_ear', 'ashpuff'), 176, 'violet_ear', 'Violet Ears and Ashpuffs'))):
        lg = HP.mushroom_log_frames(h, r=13.0, lean=lean, kinds=kinds, seed=i + 1)
        add(f'mushroom_log_{i}', R, 'wall', ox + cx - lg[0].w // 2, 268 - lg[0].h, lg,
            f'An inoculated ash log stood on end against the wall, wax-sealed plugs in its bark, flushing with '
            f'{nm}; spores puff off the ripe caps and fall, and the lantern caps glow (24 frames)', fps=6, item=item)
    add('brown_pelt', R, 'wall', ox + 262, 60, CR.hoop_pelt(48, 70, 'brown', 5), 'A brown hide laced into a bent-sapling '
        'hoop to dry, the rawhide zigzagging to the hoop', outline=False)
    hang('block_tackle', R, 'ceiling', ox + 330, 44, CR.hang_set(CR.block_tackle(74), seed=31, strength=2.0, amp=0.16),
         'The block and tackle hung from the beam, its rope reeved and the fall coiled (24 frames); click it and it swings',
         click=True)
    add('rope_hank', R, 'wall', ox + 300, 142, CR.rope_coil(42, 3), 'A coil of hemp rope on a peg, lashed at the top, '
        'its ends hanging')
    sh_ = CR.sawbuck_log(96, 52)
    add('sawhorse_log', R, 'counter', ox + 270, on(268, sh_), sh_, 'A sawbuck of lashed ash poles, a log lying in the '
        'crossed legs half sawn through, sawdust heaped beneath')
    hang('red_lantern', R, 'ceiling', ox + 368, 44, CR.lantern_set(seed=3, chain=12),
         'An oil lantern in the storage, swaying on its chain (24 frames); click it and it swings', click=True)
    ld = HP.ladder(212, 22, 10)
    add('loft_ladder', R, 'ceiling', ox + 392, 268 - ld.h, ld, 'A ladder of ash poles leant up into the roof beams',
        draggable=False)
    # under and on the round window
    stand('sill_ashpuffs', R, 'wall', ox + 446, 196, CR.woven_basket(34, 14, CR.fill_mushroom_heap('ashpuff'), handle=False,
                                                                       seed=9),
          'A flat basket of ashpuffs on the sill', item='ashpuff')
    hang('window_roots', R, 'ceiling', ox + 562, 42, CR.hang_set(CR.hanging_herbs(44, 'silence', seed=40), seed=41),
         'Silence root drying by the window, swaying (24 frames)', item='silence_root')
    gs = CR.grindstone2(64, 60)
    add('grindstone', R, 'counter', ox + 432, on(268, gs), gs, 'A treadle grindstone: a sandstone wheel worn hollow, its '
        'trough beneath, the treadle board')
    for i, x in enumerate((504, 532)):
        stand(f'sap_pail_{i}', R, 'counter', ox + x, 268, CR.sap_pail2(24, 22, seed=3 + i), 'A birch-bark sap pail, '
              'laced with root, its wire bail up', item='ash_syrup_bottle')
    # in front
    cb = CR.chopping_block(44, 40)
    add('chopping_block', R, 'front', ox + 14, 354 - cb.h, cb, 'A round of ash for a chopping block, the hatchet sunk in it')
    stand('ghostgill_basket', R, 'front', ox + 68, 354, CR.woven_basket(42, 22, CR.fill_mushroom_heap('ghostgill'), seed=11),
          'A woven basket of ghostgills', item='ghostgill')
    stand('split_wood_front', R, 'front', ox + 120, 356, CR.split_pile(58, 38, seed=8), 'Ash rounds stacked to dry',
          item='firewood_bundle', height=1.5)
    cs_ = CR.crate_stack2(60, 56, seed=2)
    add('crate_stack', R, 'front', ox + 380, 354 - cs_.h, cs_, 'Two crates stacked, the top one open with bark curls in it')
    s2 = CR.burlap_sack(52, 50, 'root', seed=2)
    stand('sack_silence_root', R, 'front', ox + 452, 356, s2, 'A sack of Silence Root, bone-white roots over its lip',
          item='silence_root', height=1.5)
    ck = CR.cask_frames(64, 46, n=12, seed=2)
    add('syrup_cask', R, 'front', ox + 540, 354 - ck[0].h, ck, 'A tapped cask of ash syrup on its cradle, a drop swelling '
        'and falling into the tin cup (12 frames)', fps=12, item='ash_syrup_jar')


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
