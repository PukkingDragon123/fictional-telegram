"""Build the remade room-2 and room-4 props: python3 remake_props_room24_build.py [name ...] [--check DIR]

Writes remake/props/room2|room4 (frame 0 + sheets), remake/props_3x (nearest 3x copies) and
remake/parts/props_room2.json, props_room4.json. With --check DIR it also writes, for looking at:
  DIR/cmp_<name>.png   old (left) vs new (right) at 3x, frame 0 and a few more frames
  DIR/room2.png, room4.png   every remade prop placed over the old room art, at 2x
"""
import json
import os
import sys
import numpy as np
from PIL import Image

import remake_props_room24_kit as K
import remake_props_room2            # noqa: F401  (registers)
import remake_props_room2_cloth      # noqa: F401
import remake_props_room2_pong       # noqa: F401
import remake_props_room4            # noqa: F401
import remake_props_room4_cloth      # noqa: F401
import remake_props_room4_bed        # noqa: F401
import remake_props_room4_axolotl    # noqa: F401

ROOT = K.ROOT
SKIP = {'alien_lucky_cat'}


def build(names=None):
    out = {}
    for name, p in K.REMAKE.items():
        if names and name not in names:
            continue
        res = p['fn']()
        if isinstance(res, dict):
            fr = {k: K.place(name, v, p['shadow'], p['anchor'], p['pad']) for k, v in res.items()}
        else:
            res = res if isinstance(res, list) else [res]
            fr = K.place(name, res, p['shadow'], p['anchor'], p['pad'])
        out[name] = fr
    return out


def write_parts(built):
    for room in (2, 4):
        path = os.path.join(K.OUT, 'parts', f'props_room{room}.json')
        recs = []
        if os.path.exists(path):
            with open(path) as f:
                recs = json.load(f)
        by = {r['name']: r for r in recs}
        for name, fr in built.items():
            if K.old_record(name)['room'] != room:
                continue
            by[name] = K.export(name, fr)
        order = [p['name'] for p in K.scene_records().values() if p['room'] == room and p['name'] in by]
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w') as f:
            json.dump([by[n] for n in order], f, indent=1, ensure_ascii=False)


# ---------------------------------------------------------------- checking
def _img(a, s):
    im = Image.fromarray(a, 'RGBA')
    return im.resize((im.width * s, im.height * s), Image.NEAREST)


def compare(name, fr, d, s=3):
    old = K.old_frame0(name)
    rec = K.old_record(name)
    news = fr if isinstance(fr, list) else next(iter(fr.values()))
    olds = [old]
    if rec.get('sheet'):
        sh = np.array(Image.open(os.path.join(ROOT, rec['sheet'])).convert('RGBA'))
        n = rec['frames']
        w = sh.shape[1] // n
        olds = [sh[:, i * w:(i + 1) * w] for i in range(n)]
    picks = sorted(set([0, len(news) // 3, (2 * len(news)) // 3])) if len(news) > 1 else [0]
    h, w = news[0].shape[:2]
    gap = 6
    W = (w * 2 + gap) * s + gap
    H = (h * s + gap) * len(picks) + gap
    im = Image.new('RGBA', (W, H), (70, 64, 72, 255))
    for r, i in enumerate(picks):
        y = gap + r * (h * s + gap)
        o = olds[min(i, len(olds) - 1)]
        im.alpha_composite(_img(o, s), (gap, y))
        im.alpha_composite(_img(news[i], s), (gap + (w + gap) * s, y))
    im.save(os.path.join(d, f'cmp_{name}.png'))


def _layer(path):
    return np.array(Image.open(os.path.join(ROOT, path)).convert('RGBA'))


def room_bg(room):
    sc = json.load(open(os.path.join(ROOT, 'scene.json')))
    cam = {2: 800 + 160 - 320, 4: 2152 - 320}[room]
    x0 = (room - 1) * 640
    bg = np.zeros((360, 640, 4), np.uint8)
    bg[..., 3] = 255
    for L in sc['layers']:
        if not L['file'].startswith('layers/outside') or 'x' in L:
            continue
        a = _layer(L['file'])
        fac = L['parallax']
        origin = int(round(cam * (1 - fac)))
        tw = a.shape[1]
        x = origin % tw - tw
        full = np.zeros((360, 2560, 4), np.uint8)
        while x < 2560:
            K.paste(full, a, x, 0)
            x += tw
        K.paste(bg, full[:, x0:x0 + 640].copy(), 0, 0)
    K.paste(bg, _layer('layers/room/10_room_shell.png')[:, x0:x0 + 640].copy(), 0, 0)
    return bg, sc


ORDER = ['wall', 'ceiling', 'counter_layer', 'npc', 'floor', 'counter', 'front']


def room_view(room, built, d, s=2, with_old=False, extra=None):
    bg, sc = room_bg(room)
    x0 = (room - 1) * 640
    recs = [p for p in sc['props'] if p['room'] == room]
    for layer in ORDER:
        if layer == 'counter_layer':
            K.paste(bg, _layer('layers/room/20_counter.png')[:, x0:x0 + 640].copy(), 0, 0)
            continue
        for p in recs:
            if p['layer'] != layer:
                continue
            if p['name'] in built:
                fr = built[p['name']]
                fr = fr if isinstance(fr, list) else next(iter(fr.values()))
                if not p['placed_by_default'] and not (extra and p['name'] in extra):
                    continue
                K.paste(bg, fr[0], p['x'] - x0, p['y'])
            elif with_old and p['placed_by_default']:
                K.paste(bg, _layer(p['file']), p['x'] - x0, p['y'])
    K.paste(bg, _layer('layers/room/30_foreground.png')[:, x0:x0 + 640].copy(), 0, 0)
    _img(bg, s).save(os.path.join(d, f'room{room}.png'))


SEASONS = ['spring', 'rain', 'autumn', 'winter', 'eclipse', 'bloodmoon']
SEASONAL = {'paper_lantern_a': (2020, False, False), 'paper_lantern_b': (2021, True, True), 'red_lantern': (2022, False, False)}


def export_seasons():
    """The lanterns are repainted for each season (as in the pack's seasons/<s>/props): frame 0, sheet and
    3x copies in remake/seasons/<s>/props, and their swap records in remake/parts/props_room24_season_swaps.json."""
    from remake_props_room2 import lantern, F8
    out = {}
    for s in SEASONS:
        recs = []
        for name, (seed, torn, patch) in SEASONAL.items():
            rec0 = K.old_record(name)
            fr = [lantern(seed, torn, f, style=s, patch=patch) for f in range(F8)]
            fr = K.place(name, fr, 'drop_far', 'none')
            d = f'room{rec0["room"]}'
            r = dict(name=name, room=rec0['room'], x=rec0['x'], y=rec0['y'], w=fr[0].shape[1], h=fr[0].shape[0],
                     frames=len(fr), fps=rec0['fps'])
            r['file'] = K.save_png(fr[0], f'seasons/{s}/props/{d}/{name}.png')
            r['sheet'] = K.save_png(K.sheet(fr), f'seasons/{s}/props/{d}/{name}_sheet.png')
            r['sheet_cols'] = len(fr)
            K.save_png(fr[0], f'seasons/{s}/props_3x/{d}/{name}.png', 3)
            K.save_png(K.sheet(fr), f'seasons/{s}/props_3x/{d}/{name}_sheet.png', 3)
            recs.append(r)
        out[s] = recs
    with open(os.path.join(K.OUT, 'parts', 'props_room24_season_swaps.json'), 'w') as f:
        json.dump(out, f, indent=1)


def main():
    args = sys.argv[1:]
    if '--seasons' in args:
        export_seasons()
        args.remove('--seasons')
        if not args:
            return
    check = None
    if '--check' in args:
        i = args.index('--check')
        check = args[i + 1]
        args = args[:i] + args[i + 2:]
    extra = None
    if '--extra' in args:
        i = args.index('--extra')
        extra = set(args[i + 1].split(','))
        args = args[:i] + args[i + 2:]
    built = build(args or None)
    write_parts(built)
    if check:
        os.makedirs(check, exist_ok=True)
        for n, fr in built.items():
            compare(n, fr, check)
        if not args:
            for room in (2, 4):
                room_view(room, built, check, with_old=True, extra=extra)
        else:
            rooms = {K.old_record(n)['room'] for n in built}
            allb = build_cached_all(built)
            for room in rooms:
                room_view(room, allb, check, with_old=True, extra=extra)
    print('built', len(built))


def build_cached_all(built):
    """For a partial build: the room views use the already exported remakes for everything else."""
    out = dict(built)
    for room in (2, 4):
        path = os.path.join(K.OUT, 'parts', f'props_room{room}.json')
        if not os.path.exists(path):
            continue
        for r in json.load(open(path)):
            if r['name'] not in out:
                out[r['name']] = [np.array(Image.open(os.path.join(ROOT, r['file'])).convert('RGBA'))]
    return out


if __name__ == '__main__':
    main()
