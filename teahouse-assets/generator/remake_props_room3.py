"""The remade room-3 props (tea room / counter), at the pack's own size and spot.

    python3 teahouse-assets/generator/remake_props_room3.py            # every prop
    python3 teahouse-assets/generator/remake_props_room3.py candle ... # just these

Every prop keeps the box it has in teahouse-assets/scene.json (x, y, w, h) and its
frame counts and fps; only the drawing is new: bolder shapes, real volume, hand-
placed detail, worn and loved. The alien lucky cat is not part of this set.

Writes teahouse-assets/remake/props/room3/<name>.png (+ _sheet / _<anim>_sheet),
remake/props_3x/room3/ (nearest 3x copies) and remake/parts/props_room3.json.

Modules: remake_props_room3_kit (drawing helpers), remake_props_room3_wall (corkboard,
notes, scroll, cabinet, shelf and what stands on it), remake_props_room3_tea (the tea
set, cups, incense, candle, journal, drawer), remake_props_room3_dragon (the bell and
the goat-dragon at the window, remake_props_room3_wyvern)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'remake')

from pixel import Canvas                                     # noqa: E402
import remake_props_room3_kit as K                           # noqa: E402

REG = {}

# where each prop's art sat before its outline pad (the pack's prop() x, y)
ART_XY = {
    'corkboard': (1334, 64), 'note_receipt': (1344, 70), 'note_spirit_customer': (1384, 72),
    'note_unpaid_tab': (1434, 70), 'note_map_scrap': (1482, 72), 'note_order_slip': (1530, 74),
    'note_photo': (1360, 132), 'note_talisman': (1448, 134), 'note_recipe_scrap': (1512, 130),
    'kakejiku_scroll': (1588, 58), 'glazed_cabinet': (1656, 58), 'teaware_shelf': (1656, 184),
    'teapot_celadon': (1662, 157), 'cup_stack': (1708, 161), 'honey_pot': (1736, 157), 'daruma_doll': (1766, 159),
    'tin_gold_band': (1794, 161), 'matcha_bowls': (1820, 167), 'whisk_on_stand': (1852, 159),
    'incense_box': (1874, 171), 'tea_runner': (1298, 278), 'kyusu_teapot': (1304, 252),
    'chawan_matcha': (1366, 266), 'chasen_whisk': (1412, 260), 'natsume_caddy': (1436, 268),
    'chashaku_scoop': (1452, 285), 'yunomi_tray': (1500, 256), 'yunomi_matcha': (1507, 252),
    'yunomi_hojicha': (1533, 252), 'yunomi_sencha': (1559, 252), 'yunomi_water': (1585, 252),
    'incense_burner': (1612, 234), 'candle': (1656, 250), 'journal_closed': (1150, 279),
    'journal_open': (1150, 270), 'drawer_open': (1473, 312), 'dragon_bell': (1700, 257),
    'dragon_peek': (1698, 46), 'dragon_peek_front': (1698, 46),
}


def remake(name, shadow='none', desc=None, **kw):
    """Register a remade prop. fn() returns the core sprite (outlined, with a 1 px
    margin, the size the pack's art had before its shadow): a Canvas, a list of
    frames, or a dict of anims."""
    def deco(fn):
        REG[name] = dict(fn=fn, shadow=shadow, desc=desc, kw=kw)
        return fn
    return deco


def old_records():
    sc = json.load(open(os.path.join(ROOT, 'scene.json')))
    return {p['name']: p for p in sc['props'] if p.get('room') == 3}


def finish(name, rec):
    r = REG[name]
    out = r['fn']()
    ax, ay = ART_XY[name]
    ox, oy = ax - 1 - rec['x'], ay - 1 - rec['y']

    def fin(frames):
        return [K.place(f, rec['w'], rec['h'], ox, oy, r['shadow'], **r['kw']) for f in frames]
    if isinstance(out, dict):
        return None, {k: fin(v) for k, v in out.items()}
    frames = out if isinstance(out, list) else [out]
    return fin(frames), None


def sheet(frames):
    w, h = frames[0].w, frames[0].h
    cv = Canvas(w * len(frames), h)
    for i, f in enumerate(frames):
        cv.blit(f, i * w, 0)
    return cv


def save(cv, rel, scale=1):
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    cv.save(path, scale)
    return rel


def export(names=None):
    import remake_props_room3_wall      # noqa: F401
    import remake_props_room3_tea       # noqa: F401
    import remake_props_room3_dragon    # noqa: F401
    old = old_records()
    part_path = os.path.join(OUT, 'parts', 'props_room3.json')
    recs = {}
    if os.path.exists(part_path):
        recs = {r['name']: r for r in json.load(open(part_path))}
    todo = [n for n in old if n in REG and (not names or n in names)]
    for name in todo:
        o = old[name]
        frames, anims = finish(name, o)
        rec = {k: o[k] for k in ('name', 'room', 'layer', 'x', 'y', 'w', 'h', 'draggable', 'placed_by_default')}
        rec['desc'] = REG[name]['desc'] or o.get('desc', '')
        if 'on_click' in o:
            rec['on_click'] = o['on_click']
        d = 'props/room3/'
        f0 = frames[0] if frames else next(iter(anims.values()))[0]
        if anims and 'hidden' in anims:
            f0 = anims['hidden'][0]
        rec['file'] = save(f0, d + name + '.png')
        save(f0, 'props_3x/room3/' + name + '.png', 3)
        if frames and len(frames) > 1:
            rec['frames'] = len(frames)
            rec['fps'] = o['fps']
            rec['sheet'] = save(sheet(frames), d + name + '_sheet.png')
            rec['sheet_cols'] = len(frames)
            save(sheet(frames), 'props_3x/room3/' + name + '_sheet.png', 3)
            assert len(frames) == o['frames'], (name, len(frames), o['frames'])
        if anims:
            rec['anims'] = {}
            for an, fr in anims.items():
                oa = o['anims'][an]
                assert len(fr) == oa['frames'], (name, an, len(fr), oa['frames'])
                rec['anims'][an] = dict(frames=len(fr), fps=oa['fps'], sheet_cols=len(fr),
                                        sheet=save(sheet(fr), f'{d}{name}_{an}_sheet.png'))
                save(sheet(fr), f'props_3x/room3/{name}_{an}_sheet.png', 3)
        recs[name] = rec
        print('ok', name, rec['w'], rec['h'])
    ordered = [recs[n] for n in old if n in recs]
    os.makedirs(os.path.dirname(part_path), exist_ok=True)
    with open(part_path, 'w') as f:
        json.dump(ordered, f, indent=1)
    return ordered


if __name__ == '__main__':
    import remake_props_room3 as _M        # the prop modules register into the imported module
    _M.export(sys.argv[1:] or None)
