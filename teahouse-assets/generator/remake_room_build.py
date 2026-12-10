"""Build the remade rooms (same 2560x360 panorama as the pack) and their scene data.

    python3 teahouse-assets/generator/remake_room_build.py            # layers, props, json, previews
    python3 teahouse-assets/generator/remake_room_build.py --quick    # skip the previews

Writes, under teahouse-assets/remake/:
  layers/room/10_room_shell.png              walls, ceiling, floor; window panes transparent
  layers/room/11_room_shell_furnished.png    the shell with the default wall/ceiling props baked in
                                             (remade ones where remake/parts has them, else the pack's)
  layers/room/20_counter.png                 furnace + prep table + serving counter
  layers/room/30_foreground(_sheet).png      posts, ivy, corner plants (8 frames, one per row)
  layers/room/40_light_overlay(_sheet).png   modest light (8 frames, one per row)
  props/room1/furnace_fire(_sheet).png       12 frames; props_3x/ the same at 3x
  props/room1/furnace_coals(_sheet).png      12 frames, drawn after the fire spirit
  parts/rooms.json                           rooms, windows, surfaces, hearth, layers, draw order, props
  preview/rooms/                             old vs new at 3x, detail crops, the fire as a GIF
"""
import json
import os
import sys
import time

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'remake')

import layout as LY                                    # noqa: E402
import remake_room_shell as SHELL                      # noqa: E402
import remake_room_counter as CNT                      # noqa: E402
import remake_room_fire as FIRE                        # noqa: E402
import remake_room_fx as FX                            # noqa: E402

LAYER_FPS = 6
FIRE_FPS = 10


def _save(img, *p, scale=1):
    path = os.path.join(OUT, *p)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im = img if isinstance(img, Image.Image) else Image.fromarray(img, 'RGBA')
    if scale != 1:
        im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    im.save(path)
    return os.path.relpath(path, OUT)


def _sheet(frames, max_w=4096):
    """Frames left to right, wrapping into rows no wider than max_w. Returns (image, cols)."""
    w, h = frames[0].shape[1], frames[0].shape[0]
    cols = max(1, min(len(frames), max_w // w))
    rows = (len(frames) + cols - 1) // cols
    sh = np.zeros((rows * h, cols * w, 4), np.uint8)
    for i, fr in enumerate(frames):
        r, c = divmod(i, cols)
        sh[r * h:(r + 1) * h, c * w:(c + 1) * w] = fr
    return sh, cols


# ---------------------------------------------------------------- the props that go on the wall
def _load_json(p):
    try:
        with open(p) as fh:
            return json.load(fh)
    except Exception:
        return None


def _prop_file(rec, base):
    """Resolve a record's file against the remake folder or the pack root."""
    for cand in (os.path.join(base, rec['file']), os.path.join(OUT, rec['file']), os.path.join(ROOT, rec['file'])):
        if os.path.exists(cand):
            return cand
    return None


def wall_props():
    """The wall and ceiling props placed by default: the pack's set, each replaced by its remade
    version where another remake part has one, plus remade ones newly placed by default."""
    scene = _load_json(os.path.join(ROOT, 'scene.json'))
    old = {p['name']: dict(p, _base=ROOT) for p in scene['props']
           if p['layer'] in ('wall', 'ceiling') and p.get('placed_by_default', True)}
    new = {}
    pdir = os.path.join(OUT, 'parts')
    for fn in sorted(os.listdir(pdir)) if os.path.isdir(pdir) else ():
        if not fn.startswith('props') or not fn.endswith('.json'):
            continue
        d = _load_json(os.path.join(pdir, fn))
        recs = d.get('props', []) if isinstance(d, dict) else (d or [])
        for r in recs:
            if isinstance(r, dict) and r.get('layer') in ('wall', 'ceiling') and 'file' in r:
                new[r['name']] = dict(r, _base=OUT)
    out = []
    for name, p in old.items():
        q = new.get(name)
        out.append(q if q is not None and _prop_file(q, OUT) else p)
    for name, q in new.items():
        if name not in old and q.get('placed_by_default') and _prop_file(q, OUT):
            out.append(q)
    order = [p['name'] for p in scene['props']]
    out.sort(key=lambda p: (order.index(p['name']) if p['name'] in order else 999))
    return out


def furnish(shell):
    a = Image.fromarray(shell, 'RGBA')
    used = []
    for p in wall_props():
        f = _prop_file(p, p['_base'])
        if not f:
            continue
        im = Image.open(f).convert('RGBA')
        a.alpha_composite(im, (int(p['x']), int(p['y'])))
        used.append(dict(name=p['name'], source='remake' if p['_base'] == OUT else 'pack'))
    return np.array(a), used


# ---------------------------------------------------------------- build
def build():
    t = time.time()
    shell = SHELL.build_shell()
    print(f'  shell       {time.time() - t:5.1f}s'); t = time.time()
    counter = CNT.build_counter()
    print(f'  counter     {time.time() - t:5.1f}s'); t = time.time()
    fire = [f.a for f in FIRE.fire_frames()]
    coals = [f.a for f in FIRE.coals_frames()]
    print(f'  fire        {time.time() - t:5.1f}s'); t = time.time()
    fg = [f.a for f in FX.foreground()]
    open_mask = shell.a[..., 3] == 0
    light = [f.a for f in FX.light(open_mask)]
    print(f'  fg + light  {time.time() - t:5.1f}s')
    return dict(shell=shell.a, counter=counter.a, fire=fire, coals=coals, fg=fg, light=light)


def export(L):
    furnished, used = furnish(L['shell'])
    layers = [
        dict(name='10_room_shell', file='remake/' + _save(L['shell'], 'layers', 'room', '10_room_shell.png'),
             parallax=1.0, frames=1, w=LY.W, h=LY.H, note='walls, ceiling, floor; window panes are transparent'),
        dict(name='11_room_shell_furnished',
             file='remake/' + _save(furnished, 'layers', 'room', '11_room_shell_furnished.png'), parallax=1.0, frames=1,
             w=LY.W, h=LY.H, note='shell with every default wall/ceiling prop baked in (frame 0)',
             baked=[u['name'] for u in used]),
        dict(name='20_counter', file='remake/' + _save(L['counter'], 'layers', 'room', '20_counter.png'), parallax=1.0,
             frames=1, w=LY.W, h=LY.H,
             note='stone furnace + prep table + serving counter; the furnace mouth is left empty for the fire, '
                  'spirit and coals; draw NPCs (layer npc) after this'),
    ]
    for name, frames, note, extra in (('30_foreground', L['fg'], 'posts between the rooms, ivy, corner plants', {}),
                                      ('40_light_overlay', L['light'],
                                       'only room layer with partial alpha; modest: window shafts and dust, the '
                                       'hearth glow flickering, the lantern glow, glass reflections',
                                       dict(blend='normal (or screen)'))):
        sh, cols = _sheet(frames)
        layers.append(dict(name=name, file='remake/' + _save(frames[0], 'layers', 'room', name + '.png'),
                           sheet='remake/' + _save(sh, 'layers', 'room', name + '_sheet.png'), sheet_cols=cols,
                           parallax=1.0, frames=len(frames), fps=LAYER_FPS, w=LY.W, h=LY.H, note=note, **extra))
    props = []
    for name, frames, desc in (
            ('furnace_fire', L['fire'], 'Inside the stone furnace: firebrick lit by the bed, two charred logs with '
             'glowing cracks, a bed of coal, flames licking up at the sides (the middle is left clear for the '
             'spirit), sparks, smoke curling out under the wooden top (12 frames)'),
            ('furnace_coals', L['coals'], 'Front coals of the furnace bed and two embers on the hearth slab, '
             'glowing (12 frames) - drawn over the spirit so it sits in the fire')):
        sh, cols = _sheet(frames)
        rec = dict(name=name, room=1, layer='counter', x=FIRE.FX0, y=FIRE.FY0, w=FIRE.FW, h=FIRE.FH,
                   draggable=False, desc=desc, placed_by_default=True,
                   file='remake/' + _save(frames[0], 'props', 'room1', name + '.png'),
                   frames=len(frames), fps=FIRE_FPS,
                   sheet='remake/' + _save(sh, 'props', 'room1', name + '_sheet.png'), sheet_cols=cols)
        _save(frames[0], 'props_3x', 'room1', name + '.png', scale=3)
        _save(sh, 'props_3x', 'room1', name + '_sheet.png', scale=3)
        props.append(rec)
    return layers, props, used


def rooms_json(layers, props, used):
    from remake_room_shell import TIE, GIRDER_SAG, ROOF_Y
    hs = FIRE.HEARTH_SLOT
    hearth = dict(x=hs['x'], y=hs['y'], w=hs['w'], h=hs['h'], cx=hs['cx'], spring_y=hs['spring'],
                  bed_top_y=hs['bed_y'], bed_bottom_y=hs['bed_bottom'],
                  note='the furnace mouth (segmental arch over straight jambs): the fire spirit sits here, '
                       'its feet in the coal bed (bed_top_y..bed_bottom_y). Draw furnace_fire, then the spirit, '
                       'then furnace_coals. The arch interior and the bed are left clear in 20_counter.')
    bell = dict(LY.WIN_BELL)
    bell.update(x=bell['cx'] - bell['hw'] - 2, y=bell['top'], w=2 * bell['hw'] + 4, h=bell['bottom'] - bell['top'],
                shape='katomado: pointed flame top, shoulders, straight jambs below spring')
    rnd = dict(LY.WIN_ROUND)
    rnd.update(x=rnd['cx'] - rnd['r'], y=rnd['cy'] - rnd['r'], w=2 * rnd['r'], h=2 * rnd['r'], shape='circle')
    main = dict(LY.WIN_MAIN, shape='rect')
    surfaces = dict(prep_table_top_y=LY.TABLE_Y, prep_table_shelf_y=LY.TABLE_SHELF_Y, counter_top_y=LY.COUNTER_Y,
                    counter_back_edge_y=LY.COUNTER['back'], counter_front_edge_y=LY.COUNTER['front'],
                    window_sill_y=LY.SILL_Y, bell_window_sill_y=LY.WIN_BELL['bottom'],
                    apothecary_chest_top_room1_y=LY.CHEST_TOP_Y, teaware_shelf_room3_y=LY.SHELF3_Y,
                    furnace_top_back_y=CNT.HEARTH_TOP[0], furnace_top_front_y=CNT.HEARTH_TOP[1],
                    floor_y=LY.FLOOR, rail_y=LY.RAIL[0], bedroom_wainscot_rail_y=196, bedroom_tie_rail_y=60,
                    hearth_firebox=dict(cx=hs['cx'], top=hs['y'], w=hs['w'], bottom=hs['y'] + hs['h']))
    rooms = []
    for r in LY.ROOMS:
        ri = r['id'] - 1
        vx, vy = LY.vp(ri)
        rec = dict(r, vanishing_point=[vx, vy], back_wall=dict(x0=r['x0'] + LY.BX, x1=r['x1'] - LY.BX,
                                                                 top=LY.WALL_TOP, bottom=LY.FLOOR))
        if ri == 0:
            rec.update(surfaces=dict(floor_y=LY.FLOOR, prep_table_top_y=LY.TABLE_Y, prep_table_shelf_y=LY.TABLE_SHELF_Y,
                                     furnace_top_back_y=CNT.HEARTH_TOP[0], furnace_top_front_y=CNT.HEARTH_TOP[1],
                                     apothecary_chest_top_y=LY.CHEST_TOP_Y, rail_y=LY.RAIL[0]),
                       furniture=dict(furnace=dict(x0=LY.HEARTH['x0'] - 4, x1=LY.HEARTH['x1'] + 4, top_back_y=198,
                                                   top_front_y=222, bottom=LY.H),
                                      prep_table=dict(LY.TABLE)),
                       hearth=hearth, windows=[])
        elif ri == 1:
            rec.update(surfaces=dict(floor_y=LY.FLOOR, counter_top_y=LY.COUNTER_Y, window_sill_y=LY.SILL_Y,
                                     rail_y=LY.RAIL[0]),
                       furniture=dict(counter=dict(LY.COUNTER)), windows=[dict(name='main', **main)])
        elif ri == 2:
            rec.update(surfaces=dict(floor_y=LY.FLOOR, counter_top_y=LY.COUNTER_Y,
                                     bell_window_sill_y=LY.WIN_BELL['bottom'], rail_y=LY.RAIL[0]),
                       furniture=dict(counter=dict(LY.COUNTER), journal_drawer=dict(zip('xywh', CNT.DRAWERS[0]))),
                       windows=[dict(name='bell', **bell)], girder_sag_px=GIRDER_SAG.get(2, 0))
        else:
            rec.update(surfaces=dict(floor_y=LY.FLOOR, wainscot_rail_y=196, tie_rail_y=60),
                       windows=[dict(name='round', **rnd)],
                       roof_gaps='two boards gone from the roof, sky showing, moss round them',
                       floor_holes='broken boards near the bed and the desk', girder_sag_px=GIRDER_SAG.get(3, 0))
        rooms.append(rec)
    draw_order = ['layers/outside/* (parallax, tile horizontally)',
                  'props: outside (just outside a window, e.g. the dragon)',
                  '10_room_shell (or 11_room_shell_furnished, then skip the wall/ceiling props baked into it)',
                  'props: wall', 'props: ceiling', '20_counter', 'props: npc (customers sit behind the counter)',
                  'props: floor', 'props: counter (furnace_fire, then fire_spirit, then furnace_coals)', 'props: front',
                  '30_foreground', '40_light_overlay']
    data = dict(part='rooms', version=1,
                note='the four rooms remade at the pack resolution: more detail, 3D timber, run down. Same '
                     'coordinates as scene.json; merge rooms/windows/surfaces/layers/draw_order/props into '
                     'remake/scene.json. Files are relative to teahouse-assets/.',
                native_resolution=[LY.W, LY.H], viewport=[LY.SW, LY.SH], eye_line_y=LY.EYE_Y,
                rooms=rooms, windows=dict(main=main, round=rnd, bell=bell), surfaces=surfaces, hearth=hearth,
                draw_order=draw_order,
                perspective=dict(note='each room is a one-point perspective box; vanishing point at the room centre '
                                      'on the eye line. Rafters hang below the roof boards (roof at y=%d at the back '
                                      'wall) and rest on the girder (y 40-52).' % ROOF_Y,
                                 back_wall_inset=LY.BX, wall_top_y=LY.WALL_TOP, ceiling_y=LY.CEIL_Y,
                                 roof_boards_y=ROOF_Y, vanishing_points=[list(LY.vp(i)) for i in range(4)]),
                layers=layers, props=props, furnished_with=used)
    os.makedirs(os.path.join(OUT, 'parts'), exist_ok=True)
    with open(os.path.join(OUT, 'parts', 'rooms.json'), 'w') as fh:
        json.dump(data, fh, indent=1)
    return data


# ---------------------------------------------------------------- previews
def _rgba(path):
    return Image.open(path).convert('RGBA')


def _outside(scene):
    """The pack's outside view, each window seeing it with the camera centred on it (as build.py)."""
    recs = [l for l in scene['layers'] if l['file'].startswith('layers/outside')]
    cams = [(0, 1500, LY.WIN_MAIN['x'] + LY.WIN_MAIN['w'] // 2 - LY.SW // 2),
            (1500, 1920, LY.WIN_BELL['cx'] - LY.SW // 2),
            (1920, LY.W, LY.WIN_ROUND['cx'] - LY.SW // 2)]
    out = Image.new('RGBA', (LY.W, LY.H), (0, 0, 0, 255))
    for (x0, x1, cam) in cams:
        cv = Image.new('RGBA', (LY.W, LY.H), (0, 0, 0, 255))
        for l in recs:
            im = _rgba(os.path.join(ROOT, l['file']))
            ox, oy = l.get('x', 0), l.get('y', 0)
            origin = int(round(cam * (1 - l['parallax'])))
            x = origin % 1280 - 1280
            while x < LY.W:
                cv.alpha_composite(im, (x + ox, oy))
                x += 1280
        out.paste(cv.crop((x0, 0, x1, LY.H)), (x0, 0))
    return out


def compose(scene, shell, counter, fg, light, fire=None, coals=None, outside=None, frame=0):
    out = outside.copy()
    props = [p for p in scene['props'] if p.get('placed_by_default')]
    for p in props:
        if p['layer'] == 'outside':
            out.alpha_composite(_rgba(os.path.join(ROOT, p['file'])), (p['x'], p['y']))
    out.alpha_composite(shell)
    for layer in ('wall', 'ceiling', '_counter', 'npc', 'floor', 'counter', 'front'):
        if layer == '_counter':
            out.alpha_composite(counter)
            continue
        for p in props:
            if p['layer'] != layer:
                continue
            if p['name'] == 'furnace_fire' and fire is not None:
                out.alpha_composite(fire, (FIRE.FX0, FIRE.FY0))
                continue
            if p['name'] == 'furnace_coals' and coals is not None:
                out.alpha_composite(coals, (FIRE.FX0, FIRE.FY0))
                continue
            im = _rgba(os.path.join(ROOT, p['file']))
            if p.get('frames', 1) > 1 and p['name'] in ('furnace_fire', 'furnace_coals', 'fire_spirit') and frame:
                sh = _rgba(os.path.join(ROOT, p['sheet']))
                f = frame % p['frames']
                im = sh.crop((f * p['w'], 0, (f + 1) * p['w'], p['h']))
            out.alpha_composite(im, (p['x'], p['y']))
    out.alpha_composite(fg)
    out.alpha_composite(light)
    return out


def previews(L):
    scene = _load_json(os.path.join(ROOT, 'scene.json'))
    pv = os.path.join(OUT, 'preview', 'rooms')
    os.makedirs(pv, exist_ok=True)
    outside = _outside(scene)
    old = compose(scene, _rgba(os.path.join(ROOT, 'layers/room/10_room_shell.png')),
                  _rgba(os.path.join(ROOT, 'layers/room/20_counter.png')),
                  _rgba(os.path.join(ROOT, 'layers/room/30_foreground.png')),
                  _rgba(os.path.join(ROOT, 'layers/room/40_light_overlay.png')), outside=outside)
    I = lambda a: Image.fromarray(a, 'RGBA')
    new = compose(scene, I(L['shell']), I(L['counter']), I(L['fg'][0]), I(L['light'][0]),
                  fire=I(L['fire'][0]), coals=I(L['coals'][0]), outside=outside)
    new.save(os.path.join(pv, 'teahouse_new_1x.png'))
    old.save(os.path.join(pv, 'teahouse_old_1x.png'))
    names = ['room1_cook', 'room2_seating', 'room3_tea', 'room4_bedroom']
    for ri in range(4):
        box = (ri * 640, 0, ri * 640 + 640, 360)
        o = old.crop(box).resize((1920, 1080), Image.NEAREST)
        n = new.crop(box).resize((1920, 1080), Image.NEAREST)
        n.save(os.path.join(pv, f'{names[ri]}_new_3x.png'))
        both = Image.new('RGBA', (3840 + 12, 1080), (0, 0, 0, 255))
        both.paste(o, (0, 0))
        both.paste(n, (1932, 0))
        both.save(os.path.join(pv, f'{names[ri]}_old_vs_new_3x.png'))
    # the bare layers, old above new
    for ri in range(4):
        box = (ri * 640, 0, ri * 640 + 640, 360)
        bg = Image.new('RGBA', (640, 360), (60, 120, 160, 255))
        o = bg.copy(); o.alpha_composite(_rgba(os.path.join(ROOT, 'layers/room/10_room_shell.png')).crop(box))
        o.alpha_composite(_rgba(os.path.join(ROOT, 'layers/room/20_counter.png')).crop(box))
        n = bg.copy(); n.alpha_composite(I(L['shell']).crop(box)); n.alpha_composite(I(L['counter']).crop(box))
        both = Image.new('RGBA', (3840 + 12, 1080), (0, 0, 0, 255))
        both.paste(o.resize((1920, 1080), Image.NEAREST), (0, 0))
        both.paste(n.resize((1920, 1080), Image.NEAREST), (1932, 0))
        both.save(os.path.join(pv, f'{names[ri]}_layers_only_old_vs_new_3x.png'))
    # detail crops at 3x, old (left) and new (right)
    crops = [('furnace', (18, 190, 272, 360)), ('ceiling_cook', (40, 0, 330, 70)),
             ('window_seating', (760, 40, 1160, 240)), ('counter_front', (1400, 250, 1660, 360)),
             ('bell_window', (1690, 50, 1850, 210)), ('bedroom_wall', (1960, 50, 2300, 270)),
             ('bedroom_floor', (2000, 262, 2560, 360)), ('post', (1260, 0, 1300, 360))]
    for name, (x0, y0, x1, y1) in crops:
        o = old.crop((x0, y0, x1, y1)).resize(((x1 - x0) * 3, (y1 - y0) * 3), Image.NEAREST)
        n = new.crop((x0, y0, x1, y1)).resize(((x1 - x0) * 3, (y1 - y0) * 3), Image.NEAREST)
        both = Image.new('RGBA', (o.width * 2 + 9, o.height), (0, 0, 0, 255))
        both.paste(o, (0, 0))
        both.paste(n, (o.width + 9, 0))
        both.save(os.path.join(pv, f'detail_{name}_old_vs_new_3x.png'))
    # the hearth animated (12 frames) at 3x, with the pack's spirit sitting in it
    sp = _rgba(os.path.join(ROOT, 'props/room1/fire_spirit_sheet.png'))
    gif = []
    base = Image.new('RGBA', (LY.W, LY.H), (0, 0, 0, 255))
    base.alpha_composite(I(L['shell'])); base.alpha_composite(I(L['counter']))
    for f in range(FIRE.NF):
        im = base.copy()
        im.alpha_composite(I(L['fire'][f]), (FIRE.FX0, FIRE.FY0))
        im.alpha_composite(sp.crop((f * 72, 0, f * 72 + 72, 72)), (104, 271))
        im.alpha_composite(I(L['coals'][f]), (FIRE.FX0, FIRE.FY0))
        im.alpha_composite(I(L['light'][f % len(L['light'])]))
        gif.append(im.crop((18, 190, 272, 360)).resize((254 * 3, 170 * 3), Image.NEAREST).convert('RGB'))
    gif[0].save(os.path.join(pv, 'hearth_fire_3x.gif'), save_all=True, append_images=gif[1:], duration=100, loop=0)


def main():
    t0 = time.time()
    print('building the remade rooms...')
    L = build()
    layers, props, used = export(L)
    rooms_json(layers, props, used)
    if '--quick' not in sys.argv:
        previews(L)
    print(f'done in {time.time() - t0:.1f}s -> {OUT}')


if __name__ == '__main__':
    main()
