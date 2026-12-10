"""Remake of every cook-room (room 1) prop, at the pack's own size and spot.

    python3 teahouse-assets/generator/remake_props_room1.py            # export all
    python3 teahouse-assets/generator/remake_props_room1.py NAME ...   # only these
    python3 teahouse-assets/generator/remake_props_room1.py --check OUT_DIR

Not here: the fire spirit (drawn by its own agent) and the furnace fire / coals
(part of the rooms remake).

Each prop is drawn again from scratch in remake_props_room1_{hearth,wall,table}.py
with the kit in remake_props_room1_kit.py, then placed exactly where the old one
was: same record x, y, w, h, the art at the old offset inside it, and the same kind
of baked shadow (contact shadow on the table / floor / chest top, a drop shadow on
the wall, a far drop shadow for things hanging from the ceiling).

Writes teahouse-assets/remake/props/room1/<name>.png (+ <name>_sheet.png for the
animated ones, frames left to right), nearest 3x copies in remake/props_3x/room1/,
and remake/parts/props_room1.json."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'remake')

import numpy as np                                   # noqa: E402
from pixel import Canvas                             # noqa: E402
import layout as LY                                  # noqa: E402
import remake_props_room1_kit as K                   # noqa: E402
import remake_props_room1_hearth as HEARTH           # noqa: E402
import remake_props_room1_wall as WALL               # noqa: E402
import remake_props_room1_table as TABLE             # noqa: E402

SKIP = ('fire_spirit', 'furnace_fire', 'furnace_coals')
SURFACES = [LY.SHELF1_Y, LY.SHELF3_Y, LY.SILL_Y]

# name -> (draw function, registered top-left (x, y) of the old art inside its record)
REG = {}
for _mod in (HEARTH, WALL, TABLE):
    REG.update(_mod.PROPS)


def old_records():
    s = json.load(open(os.path.join(ROOT, 'scene.json')))
    return {p['name']: p for p in s['props'] if p['room'] == 1 and p['name'] not in SKIP and p['name'] in REG}


def shadow_kind(rec, art_h, py):
    """The kind of shadow the pack baked for this prop (shadows.apply)."""
    if rec['name'] in ('tenugui_towel',) or rec['layer'] == 'front':
        return 'none'
    if rec['layer'] in ('counter', 'floor'):
        return 'contact'
    if rec['layer'] == 'wall':
        bottom = py + art_h - 2
        return 'contact' if any(abs(bottom - s) <= 5 for s in SURFACES) else 'drop'
    if rec['layer'] == 'ceiling':
        return 'drop_far'
    return 'none'


def build(name, rec):
    fn, (px_, py_), skw = REG[name]
    out = fn()
    frames = out if isinstance(out, list) else [out]
    ax = px_ - 1 - rec['x']                # the art (with its 1 px margin) sits here inside the record
    ay = py_ - 1 - rec['y']
    kind = shadow_kind(rec, frames[0].h, py_)
    if ax < 0 or ay < 0 or ax + frames[0].w > rec['w'] or ay + frames[0].h > rec['h']:
        print(f'  ! {name}: art {frames[0].w}x{frames[0].h} at ({ax},{ay}) does not fit {rec["w"]}x{rec["h"]}')
    res = [K.compose(f, rec['w'], rec['h'], ax, ay, kind, **skw.get(kind, {})) for f in frames]
    return res, kind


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


def export(names=None):
    recs = old_records()
    parts_path = os.path.join(OUT, 'parts', 'props_room1.json')
    parts = {}
    if names and os.path.exists(parts_path):
        parts = {r['name']: r for r in json.load(open(parts_path))['props']}
    for name, rec in recs.items():
        if names and name not in names:
            continue
        if name not in REG:
            print('  (not drawn yet)', name)
            continue
        frames, kind = build(name, rec)
        r = {k: rec[k] for k in ('name', 'room', 'layer', 'x', 'y', 'w', 'h', 'draggable', 'placed_by_default')}
        r['file'] = f'props/room1/{name}.png'
        save(frames[0], r['file'])
        save(frames[0], f'props_3x/room1/{name}.png', 3)
        if len(frames) > 1:
            r['sheet'] = f'props/room1/{name}_sheet.png'
            sh = sheet(frames)
            save(sh, r['sheet'])
            save(sh, f'props_3x/room1/{name}_sheet.png', 3)
            r['frames'] = len(frames)
            r['fps'] = rec.get('fps', 6)
            r['sheet_cols'] = len(frames)
        r['shadow'] = kind
        r['desc'] = rec['desc']
        parts[name] = r
        print(f'  {name:<22} {rec["w"]}x{rec["h"]} {len(frames)}f  {kind}')
    order = [n for n in recs if n in parts]
    os.makedirs(os.path.dirname(parts_path), exist_ok=True)
    json.dump({'part': 'props_room1',
               'note': 'Room 1 (cook room) props, remade at the pack resolution. Same records as scene.json '
                       '(x, y, w, h, layer); files relative to teahouse-assets/remake/. Not included: '
                       'fire_spirit, furnace_fire, furnace_coals.',
               'props': [parts[n] for n in order]}, open(parts_path, 'w'), indent=1)


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if '--check' in sys.argv:
        import remake_props_room1_check as CHK
        CHK.main(args[0] if args else '/tmp/r1check', args[1:] or None)
    else:
        export(args or None)
