"""Checking sheets for the remade cook-room props (not part of the pack).

  pairs_<n>.png    old (left) and new (right) of each prop at 3x nearest
  room1_old.png / room1_new.png   room 1 with the default props, 2x
  room1_all_old.png / room1_all_new.png   ... with every room-1 prop at its spot"""
import json
import os
import sys
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NEW = os.path.join(ROOT, 'remake')
ORDER = ['wall', 'ceiling', 'counter_layer', 'npc', 'floor', 'counter', 'front']


def _img(p):
    return Image.open(p).convert('RGBA')


def pairs(out_dir, names=None, scale=3, width=1900):
    s = json.load(open(os.path.join(ROOT, 'scene.json')))
    parts = json.load(open(os.path.join(NEW, 'parts', 'props_room1.json')))['props']
    tiles = []
    for r in parts:
        if names and r['name'] not in names:
            continue
        old = _img(os.path.join(ROOT, r['file']))
        new = _img(os.path.join(NEW, r['file']))
        w, h = old.size
        t = Image.new('RGBA', (w * scale * 2 + 6, h * scale + 12), (58, 48, 54, 255))
        t.alpha_composite(old.resize((w * scale, h * scale), Image.NEAREST), (0, 12))
        t.alpha_composite(new.resize((w * scale, h * scale), Image.NEAREST), (w * scale + 6, 12))
        ImageDraw.Draw(t).text((2, 0), r['name'], fill=(230, 220, 200, 255))
        tiles.append(t)
    sheets = []
    x = y = rowh = 0
    cur = []
    for t in tiles:
        if x + t.size[0] > width and cur:
            y += rowh + 8
            x = rowh = 0
        if y + t.size[1] > 1900 and cur:
            sheets.append(cur)
            cur, x, y, rowh = [], 0, 0, 0
        cur.append((t, x, y))
        x += t.size[0] + 10
        rowh = max(rowh, t.size[1])
    if cur:
        sheets.append(cur)
    paths = []
    for i, sh in enumerate(sheets):
        W = max(tx + t.size[0] for t, tx, ty in sh)
        H = max(ty + t.size[1] for t, tx, ty in sh)
        im = Image.new('RGBA', (W, H), (40, 34, 40, 255))
        for t, tx, ty in sh:
            im.alpha_composite(t, (tx, ty))
        p = os.path.join(out_dir, f'pairs_{i}.png')
        im.save(p)
        paths.append(p)
    return paths


def room(out_path, use_new, all_props=False, scale=2, crop=None):
    s = json.load(open(os.path.join(ROOT, 'scene.json')))
    parts = {r['name']: r for r in json.load(open(os.path.join(NEW, 'parts', 'props_room1.json')))['props']}
    W, H = 640, 360
    cv = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    for lay in s['layers']:
        if lay['name'].startswith('0'):
            im = _img(os.path.join(ROOT, lay['file']))
            cv.alpha_composite(im.crop((0, 0, W, H)))
    shell = _img(os.path.join(ROOT, 'layers/room/10_room_shell.png')).crop((0, 0, W, H))
    cv.alpha_composite(shell)
    props = [p for p in s['props'] if p['room'] == 1 and (p['placed_by_default'] or all_props)]
    if all_props:
        props = [p for p in props if p['name'] not in ('hearth_hood', 'wall_shelf_long')]

    def draw_layer(L):
        for p in props:
            if p['layer'] != L:
                continue
            src = parts.get(p['name']) if use_new else None
            path = os.path.join(NEW, src['file']) if src else os.path.join(ROOT, p['file'])
            cv.alpha_composite(_img(path), (p['x'], p['y']))
    for L in ('wall', 'ceiling'):
        draw_layer(L)
    cv.alpha_composite(_img(os.path.join(ROOT, 'layers/room/20_counter.png')).crop((0, 0, W, H)))
    for L in ('npc', 'floor', 'counter', 'front'):
        draw_layer(L)
    cv.alpha_composite(_img(os.path.join(ROOT, 'layers/room/30_foreground.png')).crop((0, 0, W, H)))
    if crop:
        cv = cv.crop(crop)
    cv = cv.resize((cv.size[0] * scale, cv.size[1] * scale), Image.NEAREST)
    cv.save(out_path)
    return out_path


def main(out_dir, names=None):
    os.makedirs(out_dir, exist_ok=True)
    for p in pairs(out_dir, names):
        print(p)
    for new in (False, True):
        tag = 'new' if new else 'old'
        print(room(os.path.join(out_dir, f'room1_{tag}.png'), new))
        print(room(os.path.join(out_dir, f'room1_all_{tag}.png'), new, all_props=True))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '/tmp/r1check', sys.argv[2:] or None)


def anims(out_path, names, scale=3, bg=(58, 48, 54, 255)):
    """Old frames (top row) and new frames (bottom row) of each animated prop."""
    parts = {r['name']: r for r in json.load(open(os.path.join(NEW, 'parts', 'props_room1.json')))['props']}
    s = json.load(open(os.path.join(ROOT, 'scene.json')))
    olds = {p['name']: p for p in s['props']}
    rows = []
    for n in names:
        r = parts[n]
        o = olds[n]
        for src, root in ((o, ROOT), (r, NEW)):
            im = _img(os.path.join(root, src['sheet']))
            rows.append(im.resize((im.size[0] * scale, im.size[1] * scale), Image.NEAREST))
    W = max(im.size[0] for im in rows)
    H = sum(im.size[1] + 6 for im in rows)
    out = Image.new('RGBA', (W, H), bg)
    y = 0
    for im in rows:
        out.alpha_composite(im, (0, y))
        y += im.size[1] + 6
    out.save(out_path)
    return out_path
