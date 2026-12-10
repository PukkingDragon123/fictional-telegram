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
        anims=None, on_click=None):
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
    PROPS.append((rec, arrs))
    return rec


def on(y_bottom, spr):
    """Top y for a sprite that stands on a surface at y_bottom."""
    return y_bottom - (spr[0].h if isinstance(spr, list) else spr.h) + 1


BOTTLES = [('tall', 'amber', 0.7, 'cork', 'paper', False), ('squat', 'dark', 0.55, 'wax', 'tag', False),
           ('flask', 'amber', 0.8, 'cloth', 'none', False), ('gourd', 'violet', 0.6, 'wax', 'paper', False),
           ('tall', 'pale', 0.45, 'cork', 'tag', True), ('squat', 'amber', 0.85, 'cork', 'paper', False),
           ('flask', 'dark', 0.5, 'wax', 'paper', False), ('tall', 'violet', 0.75, 'cloth', 'tag', False),
           ('gourd', 'amber', 0.66, 'cork', 'none', False), ('squat', 'pale', 0.7, 'wax', 'paper', False)]


def room1():
    """The workshop: the hearth, the workbench, the tools."""
    R = 1
    import ash_hut_rooms as HR
    fire, coals, RF = HR.fire_frames()
    # the hearth's fire (the remade teahouse fire, in its mouth)
    for name, frs, desc in (('furnace_fire', fire, 'The fire in the stone hearth: two split ash logs burning on a bed of coal, '
                                                    'flames licking up, sparks, smoke curling out under the mantel (12 frames)'),
                            ('furnace_coals', coals, 'The front coals of the hearth bed and two embers on the slab (12 frames)')):
        c = [Canvas(f.shape[1], f.shape[0]) for f in frs]
        for cc, f in zip(c, frs):
            cc.a = f
        add(name, R, 'counter', RF.FX0, RF.FY0, c, desc, fps=10, draggable=False, outline=False)
    # a drying pole over the hearth, bark strips hanging from it
    pole = Canvas(214, 4)
    for x in range(214):
        pole.px(x, 0, 'ash5'); pole.px(x, 1, 'ash4'); pole.px(x, 2, 'ash3'); pole.px(x, 3, 'char2')
    for x in (3, 210):
        pole.px(x, 0, 'paper3')
    add('drying_pole', R, 'ceiling', 34, 58, pole, 'A peeled ash pole slung over the hearth on two ropes, for drying bark',
        draggable=False)
    for i, (x, n) in enumerate(((52, 4), (104, 3), (154, 5), (204, 3))):
        bs = HP.bark_strips(46 + (i % 2) * 10, n=n, seed=i)
        add(f'bark_strips_drying_{"abcd"[i]}', R, 'ceiling', x, 61, HP.swing(bs, 8, 1.6, i * 0.8),
            'Strips of ash bark hung over the hearth to dry, swaying in the warm air (8 frames)', fps=6,
            item='ash_bark' if i != 2 else 'charred_bark')
    # on the mantel
    kt = PR.kettle(26)
    add('iron_kettle', R, 'counter', 60, on(210, kt), kt, 'A black iron kettle on the warm end of the mantel')
    add('kettle_steam', R, 'counter', 64, on(210, kt) - 26, HP.steam_frames(16, 28), 'Steam off the kettle (8 frames)',
        fps=8, draggable=False, outline=False)
    ck = HP.crock(20, 'copper', cloth='mistberry')
    add('crock_mantel', R, 'counter', 112, on(210, ck), ck, 'A clay crock with a mistberry-dyed cloth tied over it')
    ch = PR.spirit_charm(24, 3)
    add('spirit_figure_mantel', R, 'counter', 150, on(210, ch), ch, 'A spirit carved from the heartwood, watching the fire',
        item='spirit_charm')
    sp = [HP.spoon(22, s) for s in range(3)]
    cr = HP.crock(18, 'ashsoil')
    spcr = Canvas(26, 34)
    for i, s in enumerate(sp):
        spcr.blit(s, 2 + i * 6, i % 2 * 2)
    spcr.blit(cr, 3, 16)
    add('spoons_in_crock', R, 'counter', 188, on(210, spcr), spcr, 'Carved ash spoons stood in a crock on the mantel',
        item='carved_bowl')
    # the tool board over the workbench and the tools on it
    tb = HP.tool_board(258, 8)
    add('tool_board', R, 'wall', 312, 98, tb, 'A plank pegged to the logs for the tools', draggable=False)
    tools = [('felling_axe', PR.axe(64, 1), 312, 'The felling axe, its haft worn pale where his hands go'),
             ('hatchet', PR.axe(40, 2), 340, 'A hatchet for splitting kindling'),
             ('bow_saw', PR.saw(70, 3), 362, 'The bow saw, its blade rubbed with tallow'),
             ('drawknife', PR.drawknife(44, 4), 442, 'A drawknife for peeling bark off the logs'),
             ('adze', HP.adze(38, 5), 494, 'An adze for hollowing bowls and troughs'),
             ('mallet', HP.mallet(28, 6), 524, 'A burl mallet'),
             ('rope_coil', HP.rope_coil(24, 7), 548, 'A coil of hemp rope on a peg')]
    for (nm, spr, x, desc) in tools:
        add(nm, R, 'wall', x, 103, spr, desc)
    # a shelf above the board: crocks, a jar of pegs, spare axe heads, the oil pot
    sh_ = HP.wall_shelf(176, 6)
    add('wall_shelf_workshop', R, 'wall', 360, 74, sh_, 'A shelf over the tool board', draggable=False)
    items = [(HP.crock(18, 'ash'), 368), (HP.jar_brine(16, 'ashpuff', 1), 392), (HP.bottle(20, 'flask', 'dark', 0.9, 'cork', 'none'), 414),
             (HP.whetstone(16), 434), (HP.crock(14, 'copper', cloth='ash'), 456), (HP.carving_knife(18), 478),
             (HP.bottle(18, 'squat', 'pale', 0.5, 'wax', 'none'), 500)]
    for i, (spr, x) in enumerate(items):
        add(f'workshop_shelf_{i}', R, 'wall', x, on(79, spr), spr, 'On the workshop shelf: oil, pegs, a whetstone, a spare blade')
    # the lantern over the bench
    add('paper_lantern_a', R, 'ceiling', 300, 40,
        [HP.paper_lantern(26, 0.88 + 0.12 * math.sin(2 * math.pi * f / 8) * math.sin(4 * math.pi * f / 8 + 1)) for f in range(8)],
        'An ash-paper lantern over the workbench, the candle in it flickering (8 frames)', fps=6)
    cs = HP.crosscut_saw(190)
    add('crosscut_saw', R, 'wall', 350, 178, cs, 'A long crosscut saw hung on two pegs, for the felling crew')
    chr_ = HP.chisel_rack(46, 1)
    add('chisel_rack', R, 'wall', 470, 214, chr_, 'A rack of chisels and gouges over the bench')
    tb2 = HP.drying_tray(54, 'lantern_cap', 3)
    add('drying_tray_workshop', R, 'wall', 262, 140, tb2, 'Lantern caps laid on a twine tray to dry by the chimney warmth',
        item='lantern_cap')
    # on the workbench (TABLE_Y 284)
    ty = LY.TABLE_Y
    hb = HP.half_bowl(46, 1)
    add('half_carved_bowl', R, 'counter', 300, on(ty, hb), hb, 'A bowl half carved out of a split round of ash', item='carved_bowl')
    sv = HP.shavings(70, 16, 2)
    add('shavings_bench', R, 'counter', 342, on(ty + 2, sv), sv, 'Curls of shaving round the bowl', draggable=False)
    add('carving_knife', R, 'counter', 396, on(ty, HP.carving_knife(22)), HP.carving_knife(22), 'A hooked carving knife')
    ws = HP.whetstone(20)
    add('whetstone', R, 'counter', 424, on(ty, ws), ws, 'A whetstone, hollowed with years of honing')
    pl = HP.plane_tool(32)
    add('smoothing_plane', R, 'counter', 452, on(ty, pl), pl, 'A wooden smoothing plane, a shaving still in its mouth')
    blanks = Canvas(30, 10)
    for i in range(3):
        sb = HP.spoon(24, i + 5)
        sb.a = np.rot90(sb.a, 1).copy()
        sbc = Canvas(sb.a.shape[1], sb.a.shape[0]); sbc.a = sb.a
        blanks.blit(sbc, i * 2, i * 3)
    add('spoon_blanks', R, 'counter', 490, on(ty, blanks), blanks, 'Spoon blanks roughed out with the axe', item='carved_bowl')
    cd = [HP.candle(16, 0.85 + 0.15 * math.sin(2 * math.pi * f / 8 * 3), f) for f in range(8)]
    add('candle', R, 'counter', 540, on(ty, cd), cd, 'A tallow candle on a clay dish (8 frames)', fps=8)
    pot = HP.crock(16, 'ashsoil')
    add('oil_pot', R, 'counter', 566, on(ty, pot), pot, 'A pot of linseed oil for the finished bowls')
    mg = HP.mug(12)
    add('mug', R, 'counter', 520, on(ty, mg), mg, 'A mug of strong tea gone cold')
    sp2 = HP.spoon_pile(40, 4)
    add('finished_spoons', R, 'counter', 410, on(ty + 3, sp2), sp2, 'Finished spoons, oiled and drying', item='carved_bowl')
    # under the bench (shelf at TABLE_SHELF_Y 336)
    kb = HP.kindling_basket(40, 1)
    add('kindling_basket', R, 'counter', 296, on(LY.TABLE_SHELF_Y, kb), kb, 'A basket of kindling under the bench',
        item='firewood_bundle')
    for i, x in enumerate((352, 386, 420)):
        fb = PR.firewood_bundle(32, 24, seed=i)
        add(f'firewood_bundle_{i}', R, 'counter', x, on(LY.TABLE_SHELF_Y, fb), fb, 'A bundle of split ash firewood, tied',
            item='firewood_bundle')
    cr = PR.crate(48, 30, fill=PR.fill_bark)
    add('crate_bark_curls', R, 'counter', 470, on(LY.TABLE_SHELF_Y, cr), cr, 'A crate of ash bark curls', item='ash_bark')
    bb = PR.bark_bundle(38, 18, 'char', 3)
    add('charred_bark_bundle', R, 'counter', 528, on(LY.TABLE_SHELF_Y, bb), bb, 'Charred bark, tied in a bundle',
        item='charred_bark')
    # on the floor
    sd = HP.sawdust(70, 9)
    add('sawdust', R, 'floor', 300, 344, sd, 'Sawdust and shavings swept against the bench', draggable=False)
    rk = HP.plank_rack(40, 120, 3)
    add('plank_rack', R, 'floor', 588, 182, rk, 'Sawn ash planks stood in a rack, drying', item='ash_planks')
    st = PR.chopping_block(46, 50, 5)
    add('chopping_stump', R, 'front', 592, 306, st, 'A stump to split kindling on, the hatchet left in it')


def room2():
    """The shop: the counter, the window, the shelves of goods."""
    R = 2
    ox = 640
    # shelves either side of the window
    for i, y in enumerate((96, 142, 188)):
        add(f'shelf_left_{i}', R, 'wall', ox + 26, y, HP.wall_shelf(128, 6, i), 'A shelf of the woodcutter\'s goods',
            draggable=False)
    for i, y in enumerate((122, 170)):
        add(f'shelf_right_{i}', R, 'wall', ox + 488, y, HP.wall_shelf(118, 6, i + 3), 'A shelf of the woodcutter\'s goods',
            draggable=False)
    # bottles of syrup on the top left shelf, every one different
    x = ox + 30
    for i, b in enumerate(BOTTLES[:6]):
        spr = HP.bottle(24 + (i % 3) * 3, *b[:5], cracked=b[5], seed=i)
        add(f'syrup_bottle_{i}', R, 'wall', x, on(101, spr), spr, 'A bottle of ash syrup', item='ash_syrup_bottle')
        x += spr.w + 3
    # jars on the middle left shelf
    x = ox + 30
    for i, (kind, args) in enumerate((('jar', 18), ('brine', ('ghostgill', 20)), ('jar', 22), ('crock', 20), ('brine', ('violet_ear', 18)),
                                      ('jar', 16))):
        if kind == 'jar':
            spr = PR.syrup_jar(args, seed=i)
            item = 'ash_syrup_jar'
        elif kind == 'brine':
            spr = HP.jar_brine(args[1], args[0], i)
            item = args[0]
        else:
            spr = HP.crock(args, 'copper', cloth='mistberry')
            item = 'ash_syrup_jar'
        add(f'jar_left_{i}', R, 'wall', x, on(147, spr), spr, 'A jar from the woodcutter\'s stores', item=item)
        x += spr.w + 3
    # bottom left shelf: more syrup, the odd ones
    x = ox + 30
    for i, b in enumerate(BOTTLES[6:]):
        spr = HP.bottle(22 + (i % 2) * 4, *b[:5], cracked=b[5], seed=i + 6)
        add(f'syrup_bottle_{i + 6}', R, 'wall', x, on(193, spr), spr, 'A bottle of ash syrup', item='ash_syrup_bottle')
        x += spr.w + 4
    lc = PR.mushroom(18, 'lantern_cap', 4)
    add('lantern_caps_shelf', R, 'wall', x + 2, on(193, lc), lc, 'Lantern caps, glowing faintly', item='lantern_cap')
    # the price slate and the right shelves: bark, carved goods
    sl = HP.price_slate(84, 40)
    add('price_slate', R, 'wall', ox + 506, 56, sl, 'A slate of prices chalked in runes', draggable=False)
    x = ox + 492
    for i, (kind, item) in enumerate((('ash', 'ash_bark'), ('char', 'charred_bark'), ('heart', 'heartbark'))):
        bb = PR.bark_bundle(34, 18, kind, seed=i + 10)
        add(f'bark_bundle_shelf_{i}', R, 'wall', x, on(127, bb), bb, 'A tied bundle of bark', item=item)
        x += bb.w + 2
    x = ox + 492
    for i, spr in enumerate((PR.carved_bowl(28, 1), PR.spirit_charm(22, 2), PR.carved_bowl(22, 3), PR.spirit_charm(18, 4))):
        add(f'carved_goods_{i}', R, 'wall', x, on(175, spr), spr, 'Carved ash goods', item='carved_bowl' if i % 2 == 0 else 'spirit_charm')
        x += spr.w + 3
    # on the window sill (SILL_Y 212)
    sy = LY.SILL_Y
    pot = Canvas(26, 34)
    pot.blit(HP.crock(16, 'ashsoil'), 5, 18)
    pot.blit(PR.silence_root(24, 12, 3), 1, 6)
    add('potted_silence_root', R, 'wall', ox + 170, on(sy, pot), pot, 'Silence root sprouting in a crock on the sill', item='silence_root')
    jb = HP.jar_brine(22, 'lantern_cap', 5)
    add('jar_lantern_caps', R, 'wall', ox + 300, on(sy, jb), jb, 'Lantern caps put up in brine', item='lantern_cap')
    mb = Canvas(22, 32)
    mb.blit(HP.bottle(20, 'flask', 'pale', 0.3, 'cork', 'none'), 4, 12)
    mb.blit(PR.mistberry_cluster(18, 16, 2), 2, 0)
    add('mistberry_sprig', R, 'wall', ox + 400, on(sy, mb), mb, 'A sprig of mistberries in a bottle on the sill', item='mistberry')
    # hanging from the beams
    for i, x in enumerate((ox + 60, ox + 84, ox + 560, ox + 582)):
        sb = HP.silence_bundle(34 + (i % 2) * 6, i)
        add(f'silence_bundle_{i}', R, 'ceiling', x, 44, HP.swing(sb, 8, 1.2, i * 0.9), 'Silence root drying from the beam (8 frames)',
            fps=6, item='silence_root')
    ga = HP.garland(200, 'ghostgill', 3)
    add('ghostgill_garland', R, 'ceiling', ox + 220, 48, ga, 'Ghostgills threaded on a string to dry', item='ghostgill')
    add('paper_lantern_b', R, 'ceiling', ox + 310, 46,
        [HP.paper_lantern(28, 0.88 + 0.12 * math.sin(2 * math.pi * f / 8 + 1.3)) for f in range(8)],
        'An ash-paper lantern hung in the shop window (8 frames)', fps=6)
    # on the counter (COUNTER_Y 292)
    cy = LY.COUNTER_Y
    sc = HP_scale(46)
    add('balance_scale', R, 'counter', ox + 62, on(cy, sc), sc, 'A balance scale, a pinch of mistberries in one pan', draggable=True)
    ct = cash_tin_big(22)
    add('cash_tin', R, 'counter', ox + 116, on(cy, ct), ct, 'The cash tin, its lid propped, a few coins')
    add('coins', R, 'counter', ox + 142, on(cy, HP.coins(6, 2)), HP.coins(6, 2), 'Coins on the counter')
    lg = HP.ledger(64, 3)
    add('ledger_quill', R, 'counter', ox + 250, on(cy, lg), lg, 'The open ledger with a quill in its ink pot')
    for i, (w, h) in enumerate(((24, 16), (18, 12), (20, 14))):
        pc = HP.parcel(w, h, i)
        add(f'parcel_{i}', R, 'counter', ox + 330 + i * 22, on(cy - (i == 2) * 10, pc), pc,
            'A parcel wrapped in bark paper and tied with twine')
    bk = PR.basket(46, 22, fill=PR.fill_berries)
    add('basket_mistberries', R, 'counter', ox + 180, on(cy, bk), bk, 'A basket of mistberries', item='mistberry')
    sr = PR.silence_root(36, 18, 6)
    add('silence_root_counter', R, 'counter', ox + 412, on(cy, sr), sr, 'A bundle of silence root, fresh dug', item='silence_root')
    sj = PR.syrup_jar(20, 7)
    add('syrup_jar_counter', R, 'counter', ox + 460, on(cy, sj), sj, 'A jar of syrup to taste from', item='ash_syrup_jar')
    bl = HP.service_bell(12)
    bidle, bring = HP.service_bell_states(12)
    add('service_bell', R, 'counter', ox + 500 - 5, on(cy, bl) - 5, bidle,
        'A brass bell to ring for the woodcutter; click it and it rings (anims idle / ring)',
        anims={'idle': (bidle, 12), 'ring': (bring, 12)},
        on_click=[dict(prop='service_bell', play='ring', then='idle')])
    bb = PR.bark_bundle(40, 20, 'ash', 20)
    add('bark_bundle_counter', R, 'counter', ox + 530, on(cy, bb), bb, 'A bundle of ashwood bark', item='ash_bark')
    spc = Canvas(30, 40)
    for i in range(4):
        spc.blit(HP.spoon(24, i + 9), 2 + i * 6, (i % 2) * 2)
    spc.blit(HP.crock(22, 'copper'), 3, 18)
    add('spoons_crock_counter', R, 'counter', ox + 582, on(cy, spc), spc, 'Carved spoons for sale in a crock', item='carved_bowl')
    # in front of the counter
    cr = PR.crate(52, 34, fill=PR.fill_mushrooms('lantern_cap'))
    add('crate_lantern_caps', R, 'front', ox + 20, 326, cr, 'A crate of lantern caps', item='lantern_cap')
    bk2 = PR.basket(46, 22, fill=PR.fill_mushrooms('ashpuff'))
    add('basket_ashpuffs', R, 'front', ox + 76, 338, bk2, 'A basket of ashpuffs', item='ashpuff')
    br = HP.drip_barrel_frames(12)
    add('syrup_barrel_tap', R, 'front', ox + 584, 314, br, 'A barrel of ash syrup on its tap, a drop gathering (12 frames)',
        fps=8, item='ash_syrup_jar')


def HP_scale(w):
    """The balance scale (the shop's): dark wood post, a beam, brass pans on cords."""
    import ash_hut_inside as INS
    return INS.scale(w)


def cash_tin_big(w):
    import ash_hut_inside as INS
    return INS.cash_tin(w)


def room3():
    """The storage: sacks and crates of the forest's goods, barrels, racks, the mushrooms growing."""
    R = 3
    ox = 1280
    # the hero: three inoculated logs stood on end against the wall, flushing with the four species
    for i, (cx, lean, kinds, h, item, nm) in enumerate((
            (84, -4, ('lantern_cap', 'ashpuff'), 172, 'lantern_cap', 'Lantern Caps and Ashpuffs'),
            (140, 5, ('ghostgill', 'violet_ear'), 180, 'ghostgill', 'Ghostgills and Violet Ears'),
            (196, -3, ('violet_ear', 'ashpuff'), 166, 'violet_ear', 'Violet Ears and Ashpuffs'))):
        lg = HP.mushroom_log_frames(h, r=12.0, lean=lean, kinds=kinds, seed=i + 1)
        add(f'mushroom_log_{i}', R, 'wall', ox + cx - lg[0].w // 2, 268 - lg[0].h, lg,
            f'An inoculated ash log stood on end against the wall, wax-sealed plugs in its bark, flushing with '
            f'{nm}; spores drift off the ripe caps and the lantern caps glow (24 frames)', fps=6, item=item)
    # the loft under the roof and the ladder up to it
    lf = HP.loft(196, 2)
    add('storage_loft', R, 'ceiling', ox + 46, 52, lf, 'The storage loft: a log beam and a plank deck carrying the '
        'overflow - sacks of root, a crate of bark, ashpuffs in a basket, rope', draggable=False)
    ld = HP.ladder(192, 20, 9)
    add('loft_ladder', R, 'ceiling', ox + 222, 268 - ld.h, ld, 'A ladder of ash poles up to the loft', draggable=False)
    sb = HP.silence_bundle(30, 4)
    add('silence_bundle_ladder', R, 'ceiling', ox + 224, 126, HP.swing(sb, 8, 0.9, 0.7), 'Silence root hung on a '
        'rung of the ladder to dry (8 frames)', fps=6, item='silence_root')
    # the drying rail along the top of the wall: silence root and mistberries hung head-down
    rail = Canvas(182, 4)
    for x in range(182):
        rail.px(x, 0, 'ash6'); rail.px(x, 1, 'ash4'); rail.px(x, 2, 'ash2')
    for x in (2, 179):
        rail.px(x, 3, 'paper2')
    add('drying_rail', R, 'ceiling', ox + 246, 56, rail, 'A drying rail of peeled ash along the top of the wall',
        draggable=False)
    for j, x in enumerate((250, 270, 291, 352, 373, 394, 412)):
        if j % 2 == 0:
            spr = HP.silence_bundle(28 + (j * 5) % 9, 10 + j)
            it, d = 'silence_root', 'A bundle of silence root hung head-down to dry'
        else:
            spr = HP.mistberry_bundle(30 + (j * 3) % 6, 10 + j)
            it, d = 'mistberry', 'Mistberry sprigs hung head-down to dry, tied in violet twine'
        add(f'rail_bundle_{j}', R, 'ceiling', ox + x, 58, HP.swing(spr, 8, 0.9, j * 0.8), d + ' (8 frames)', fps=6,
            item=it)
    # where the rail's bundles end: a stout shelf with two short log sections flushing on it, between them
    # a jar of spawn and a crock, and a small mushroom log hung on two pegs above
    add('store_shelf_e', R, 'wall', ox + 246, 150, HP.wall_shelf(86, 6, 13), 'A stout shelf for the short grow logs',
        draggable=False)
    x = ox + 248
    for k, (hh, kinds, item, nm) in enumerate(((46, ('lantern_cap', 'ghostgill'), 'lantern_cap', 'Lantern Caps and Ghostgills'),
                                                (40, ('violet_ear', 'ashpuff'), 'violet_ear', 'Violet Ears and Ashpuffs'))):
        lg = HP.mushroom_log_frames(hh, r=8.5, lean=0, kinds=kinds, seed=20 + k)
        add(f'mushroom_log_short_{k}', R, 'wall', x, on(151, lg[0]), lg,
            f'A short section of inoculated ash log stood on the shelf, flushing with {nm}; spores drift off the '
            f'caps (24 frames)', fps=6, item=item)
        x += lg[0].w + 1
        if k == 0:
            sj = HP.jar_brine(18, 'ghostgill', 14)
            add('jar_spawn_shelf_e', R, 'wall', x, on(151, sj), sj, 'A jar of ghostgills in brine', item='ghostgill')
            x += sj.w + 1
    ck = HP.crock(14, 'ash', cloth='ash')
    if x + ck.w <= ox + 330:
        add('crock_shelf_e', R, 'wall', x, on(151, ck), ck, 'A small crock of spawn under a cloth')
    # shelves: one by the lantern, two long ones below, one under the window
    def shelf_row(name, x0, w, y, sprs, desc, items):
        add(name, R, 'wall', ox + x0, y, HP.wall_shelf(w, 6, len(name)), 'A shelf of stores', draggable=False)
        x = ox + x0 + 3
        for i, spr in enumerate(sprs):
            if x + spr.w > ox + x0 + w - 2:
                break
            add(f'{name}_{i}', R, 'wall', x, on(y + 1, spr), spr, desc[i] if isinstance(desc, list) else desc,
                item=items[i])
            x += spr.w + 2
    shelf_row('store_shelf_a', 334, 92, 146,
              [HP.jar_brine(20, 'violet_ear', 2), HP.jar_brine(16, 'ghostgill', 4), HP.crock(18, 'ash', cloth='ash'),
               HP.jar_brine(18, 'ashpuff', 6)],
              ['A jar of violet ears in brine', 'A jar of ghostgills in brine', 'A crock under a cloth',
               'A jar of ashpuffs in brine'], ['violet_ear', 'ghostgill', None, 'ashpuff'])
    shelf_row('store_shelf_b', 246, 180, 190,
              [PR.bark_bundle(26, 14, 'ash', 31), PR.bark_bundle(24, 13, 'char', 32), PR.bark_bundle(22, 15, 'heart', 33),
               PR.basket(26, 14, fill=PR.fill_berries), PR.syrup_jar(16, 5), PR.bark_bundle(26, 12, 'ash', 34),
               HP.crock(16, 'copper')],
              ['Ashwood bark, stripped and tied in a bundle', 'Charred bark, tied', 'Violet heartbark, tied',
               'A basket of mistberries', 'A jar of ash syrup', 'Ashwood bark, tied', 'A copper-glazed crock'],
              ['ash_bark', 'charred_bark', 'heartbark', 'mistberry', 'ash_syrup_jar', 'ash_bark', None])
    shelf_row('store_shelf_c', 246, 180, 234,
              [PR.basket(28, 15, fill=PR.fill_mushrooms('lantern_cap')), HP.crock(18, 'ashsoil', cloth='ash'),
               PR.sack(22, 22, seed=9, ramp=['ashsoil1', 'ashsoil2', 'ashsoil3', 'ashsoil4', 'ashsoil5'], fill=PR.fill_roots),
               HP.jar_brine(18, 'violet_ear', 8), PR.basket(26, 14, fill=PR.fill_mushrooms('ghostgill')),
               HP.bottle(20, 'squat', 'amber', 0.7, 'wax', 'paper', seed=12)],
              ['A basket of lantern caps', 'A crock under a cloth', 'A sack of silence root', 'Violet ears in brine',
               'A basket of ghostgills', 'A bottle of ash syrup'],
              ['lantern_cap', None, 'silence_root', 'violet_ear', 'ghostgill', 'ash_syrup_bottle'])
    shelf_row('store_shelf_d', 432, 104, 236,
              [PR.bark_bundle(28, 14, 'char', 41), PR.bark_bundle(26, 13, 'ash', 42), PR.bark_bundle(24, 14, 'heart', 43),
               PR.bark_bundle(18, 12, 'ash', 44)],
              ['Charred bark, tied', 'Ashwood bark, tied', 'Violet heartbark, tied', 'Ashwood bark, tied'],
              ['charred_bark', 'ash_bark', 'heartbark', 'ash_bark'])
    # right of the window: bark strips on a peg, silence root on a nail, rope
    bs = HP.bark_strips(84, n=5, seed=10)
    add('bark_strips_peg_0', R, 'wall', ox + 546, 64, HP.swing(bs, 8, 1.0, 0), 'Strips of bark hung on a peg to dry (8 frames)',
        fps=6, item='ash_bark')
    sb2 = HP.silence_bundle(36, 9)
    add('silence_bundle_wall', R, 'wall', ox + 572, 150, HP.swing(sb2, 8, 0.8, 1.5), 'Silence root drying on a nail (8 frames)',
        fps=6, item='silence_root')
    add('rope_coil_store', R, 'wall', ox + 548, 160, HP.rope_coil(24, 3), 'A coil of rope on a peg')
    hb = HP.hanging_basket(30, PR.fill_mushrooms('ghostgill'), 2)
    add('hanging_basket', R, 'wall', ox + 550, 196, hb, 'A basket of ghostgills hung on a peg', item='ghostgill')
    # over the window and in the corners
    ga = HP.garland(118, 'violet_ear', 9)
    add('violet_ear_garland', R, 'ceiling', ox + 426, 46, ga, 'Violet ears strung up to dry over the window', item='violet_ear')
    add('red_lantern', R, 'ceiling', ox + 318, 46,
        [HP.paper_lantern(24, 0.86 + 0.14 * math.sin(2 * math.pi * f / 8 + 2.2)) for f in range(8)],
        'An ash-paper lantern in the storage (8 frames)', fps=6)
    sb3 = HP.silence_bundle(30, 6)
    add('silence_bundle_store_1', R, 'ceiling', ox + 600, 44, HP.swing(sb3, 8, 1.1, 1), 'Silence root drying (8 frames)',
        fps=6, item='silence_root')
    # on the sorting bench
    cy = LY.COUNTER_Y
    cs = HP.crate_stack(60, 70, 3)
    add('crate_stack_bench', R, 'counter', ox + 560, on(cy, cs), cs, 'Crates stacked at the end of the bench, bark curls in the top one',
        item='ash_bark')
    sk = PR.sack(36, 40, ramp=['ashsoil1', 'ashsoil2', 'ashsoil3', 'ashsoil4', 'ashsoil5'], fill=PR.fill_roots)
    add('sack_bench', R, 'counter', ox + 500, on(cy, sk), sk, 'A sack of silence root waiting to be sorted', item='silence_root')
    pile = Canvas(60, 16)
    for i in range(6):
        c = PR.bark_curl(22, 7, ('ash', 'ash', 'char', 'ash', 'heart', 'ash')[i], i)
        pile.blit(c, (i * 9) % 38, 8 - (i % 3) * 3)
    add('bark_curls_sorting', R, 'counter', ox + 40, on(cy, pile), pile, 'Bark curls being sorted', item='ash_bark')
    sv = PR.basket(40, 14, fill=PR.fill_berries)
    add('sieve_mistberries', R, 'counter', ox + 120, on(cy, sv), sv, 'A sieve of mistberries, picked over', item='mistberry')
    for i, spr in enumerate((PR.syrup_jar(18, 3), HP.bottle(22, 'tall', 'violet', 0.6, 'wax', 'tag', seed=2), HP.crock(16, 'ashsoil'))):
        add(f'bench_jar_{i}', R, 'counter', ox + 180 + i * 22, on(cy, spr), spr, 'Jars and bottles waiting for labels',
            item=('ash_syrup_jar', 'ash_syrup_bottle', None)[i])
    tw = Canvas(12, 10)
    m = HP._ell(12, 10, 6, 5, 5.5, 4.5)
    PR._paint(m, ['paper0', 'paper1', 'paper2', 'paper3', 'paper4'], tw, R=4)
    for x in range(1, 11, 3):
        tw.px(x, 5, 'paper1')
    add('twine_ball', R, 'counter', ox + 252, on(cy, tw), tw, 'A ball of twine')
    tags = Canvas(26, 8)
    for i, wd in enumerate(('BARK', 'ROOT')):
        tags.blit(HP.ingredient_tag(wd[:2]), i * 13, i)
    add('labels', R, 'counter', ox + 274, on(cy, tags), tags, 'Labels lettered in runes')
    # the starting ingredients, in sacks and a crate in front of the bench
    s1 = HP.sack_spill(44, 52, 'bark', 1)
    s1.blit(HP.ingredient_tag('BARK'), 10, 30)
    add('sack_ashwood_bark', R, 'front', ox + 30, 300, s1, 'A sack of Ashwood Bark, curls spilling out', item='ash_bark')
    s2 = HP.sack_spill(40, 48, 'root', 2)
    s2.blit(HP.ingredient_tag('ROOT'), 8, 28)
    add('sack_silence_root', R, 'front', ox + 100, 306, s2, 'A sack of Silence Root, bone-white roots over its lip',
        item='silence_root')
    c3 = PR.crate(54, 32, fill=PR.fill_berries)
    c3.blit(HP.ingredient_tag('BERRY'), 13, 18)
    add('crate_mistberries', R, 'front', ox + 170, 322, c3, 'A crate of Mistberries', item='mistberry')
    gl = HP.grow_log_frames(70, 24, seed=5)
    add('grow_logs_floor', R, 'front', ox + 250, 318, gl, 'Inoculated logs on the floor, mushrooms coming up (24 frames)', fps=6,
        item='lantern_cap')
    for i, (x, y) in enumerate(((ox + 520, 296), (ox + 560, 304))):
        b = PR.barrel(34, 44, content='syrup')
        add(f'syrup_barrel_{i}', R, 'front', x, y, b, 'A barrel of ash syrup', item='ash_syrup_jar')
    br = HP.drip_barrel_frames(12)
    add('syrup_barrel_tapped', R, 'front', ox + 470, 314, br, 'A tapped barrel of syrup, dripping (12 frames)', fps=8,
        item='ash_syrup_bottle')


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
