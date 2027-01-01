"""Put the teahouse remake together: one self-contained pack in teahouse-assets/remake/.

    python3 remake_merge.py            # merge the parts into remake/scene.json, copy the hedgehog spirit in,
                                       # light the remade rooms (remake/lighting) and render the previews

remake/scene.json is in the same format as the pack's scene.json; every path in it is relative to
remake/. It takes:
  - the rooms, windows, surfaces, hearth and room layers from parts/rooms.json,
  - the window view's layers from parts/outside.json,
  - every prop from parts/props_room1..4.json, the furnace fire and coals from parts/rooms.json, and the
    hedgehog fire spirit and its stove heat from the pack (they were made new for it),
  - the exterior from parts/exterior.json.
The alien lucky cat is left out. Summer only: the seasons stay with the pack."""
import copy
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.dirname(HERE)
R = os.path.join(A, 'remake')
LEFT_OUT = ('alien_lucky_cat',)


def _rel(p):
    """A path from any part, relative to remake/."""
    p = p.replace('\\', '/')
    return p[len('remake/'):] if p.startswith('remake/') else p


def _fix(rec):
    rec = copy.deepcopy(rec)
    for k in ('file', 'sheet'):
        if isinstance(rec.get(k), str):
            rec[k] = _rel(rec[k])
    for a in (rec.get('anims') or {}).values():
        if isinstance(a, dict) and isinstance(a.get('sheet'), str):
            a['sheet'] = _rel(a['sheet'])
    return rec


def merge():
    base = json.load(open(os.path.join(A, 'scene.json')))
    parts = {f[:-5]: json.load(open(os.path.join(R, 'parts', f))) for f in os.listdir(os.path.join(R, 'parts'))
             if f.endswith('.json')}
    rooms = parts['rooms']
    scene = copy.deepcopy(base)
    scene['name'] = base.get('name', 'Old Rundown Teahouse') + ' (remake)'
    scene['version'] = 'remake-1'
    for k in ('rooms', 'windows', 'surfaces', 'perspective', 'eye_line_y'):
        if k in rooms:
            scene[k] = rooms[k]
    scene['hearth'] = rooms.get('hearth')
    outside = [_fix(l) for l in parts['outside']['layers']]
    room_layers = [_fix(l) for l in rooms['layers']]
    scene['layers'] = outside + room_layers
    remade = {}
    for key in ('props_room1', 'props_room2', 'props_room3', 'props_room4'):
        p = parts[key]
        for rec in (p['props'] if isinstance(p, dict) else p):
            remade[rec['name']] = _fix(rec)
    for rec in rooms.get('props', []):
        remade[rec['name']] = _fix(rec)
    props, kept = [], []
    for rec in base['props']:
        if rec['name'] in LEFT_OUT:
            continue
        if rec['name'] in remade:
            props.append(remade.pop(rec['name']))
        else:                                       # made new for the pack (the hedgehog), copied in below
            props.append(copy.deepcopy(rec))
            kept.append(rec['name'])
    props += list(remade.values())
    props.sort(key=lambda p: not p.get('under'))           # cloths lie under everything else on a table
    scene['props'] = props
    scene['exterior'] = [_fix(r) for r in (parts['exterior'] if isinstance(parts['exterior'], list)
                                            else parts['exterior'].get('props', []))]
    scene.pop('seasons', None)
    scene['seasons_note'] = 'Summer only; the seasonal views and repaints stay with the pack (teahouse-assets/seasons).'
    scene['remake_note'] = ('Remade at the pack\'s own resolution: bolder, clearer, more detailed, hand made and '
                            'run down. The alien lucky cat is left out. Lighting: lighting/lighting.json.')
    # the hedgehog spirit and stove heat: copy their files in
    for name in kept:
        rec = next(r for r in props if r['name'] == name)
        files = [rec.get('file'), rec.get('sheet')] + [a.get('sheet') for a in (rec.get('anims') or {}).values()]
        for f in filter(None, files):
            for sub in ('props', 'props_3x'):
                src = os.path.join(A, f.replace('props/', sub + '/', 1))
                if os.path.exists(src):
                    dst = os.path.join(R, f.replace('props/', sub + '/', 1))
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.copy(src, dst)
    json.dump(scene, open(os.path.join(R, 'scene.json'), 'w'), indent=1)
    print(f'remake/scene.json: {len(props)} props ({len(kept)} from the pack: {", ".join(kept)}), '
          f'{len(scene["layers"])} layers')
    return scene


def light(scene, gifs=True):
    """Light the remade rooms with room_light, from a copy of the scene whose paths are absolute."""
    import room_light
    s = copy.deepcopy(scene)
    for l in s['layers']:
        l['file'] = os.path.join(R, l['file'])
        if l.get('sheet'):
            l['sheet'] = os.path.join(R, l['sheet'])
    tmp = os.path.join(R, 'lighting', '_scene_abs.json')
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    json.dump(s, open(tmp, 'w'))
    try:
        room_light.rebuild(room_dir=os.path.join(R, 'layers', 'room'), props=os.path.join(R, 'scene.json'),
                           props_dir=os.path.join(R, 'props'), out_dir=os.path.join(R, 'lighting'), scene=tmp,
                           gifs=gifs)
    finally:
        os.remove(tmp)


if __name__ == '__main__':
    sc = merge()
    if '--no-light' not in sys.argv:
        light(sc, gifs='--quick' not in sys.argv)
