"""Build the Ashwood lumber hut's interior in the teahouse's format.

    python3 teahouse-assets/generator/ash_hut_build.py            # everything
    python3 teahouse-assets/generator/ash_hut_build.py --quick    # skip the GIFs

Writes, under teahouse-assets/ashwood_forest/hut/:
  layers/outside/       the window view: the Ashwood Forest's planes (ash_forest.build_planes, or the lead's
                        exported ashwood_forest/window_view when it exists), 1280 px tiles with parallax rates
  layers/room/          10_room_shell, 11_room_shell_furnished, 20_counter, 30_foreground(_sheet),
                        40_light_overlay(_sheet) - 1920x360 (three rooms)
  props/roomN/          every prop (+ _sheet.png when it moves); props_3x/ the same at 3x
  lighting/             50_shadow_multiply, 60_light_add(_sheet), grade_room1..3, lighting.json (room_light.py)
  scene.json            the teahouse's scene format: rooms, windows, surfaces, draw order, layers, props
  preview/              room_N_3x.png, room_N.gif, the strip
"""
import json
import os
import shutil
import sys
import time

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'ashwood_forest', 'hut')

import layout as LY                                                 # noqa: E402
import ash_hut_rooms as HR                                          # noqa: E402
import ash_hut_props as HPROPS                                      # noqa: E402

HW = HR.HW
OUT_W = 1280
WINDOW_CAM = int(os.environ.get('ASH_WINDOW_CAM', 480))   # the window view's camera, moved left (see window_view)
WINDOW_DY = int(os.environ.get('ASH_WINDOW_DY', 30))      # and its horizon raised to the eye line
WINDOW_PLANES = ['sky', 'far3', 'mist_far', 'far2', 'mist_mid', 'mid', 'mist_near', 'floor']
PARALLAX = {'sky': 0.04, 'far3': 0.1, 'mist_far': 0.12, 'far2': 0.2, 'mist_mid': 0.26, 'mid': 0.4, 'mist_near': 0.5,
            'floor': 0.62}
NOTES = {'sky': 'pale mist, the sun a blur behind the fog', 'far3': 'the farthest ash trees, hazed into the mist',
         'mist_far': 'fog between the far rows', 'far2': 'nearer far ash trees', 'mist_mid': 'fog in front of them',
         'mid': 'the middle trees on their strip of forest floor', 'mist_near': 'a band of fog low down',
         'floor': 'the forest floor: soil, moss, leaf litter, ferns, mistberry brambles, silence root'}


def _save(a, *parts, scale=1):
    p = os.path.join(OUT, *parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    im = Image.fromarray(np.ascontiguousarray(a), 'RGBA')
    if scale != 1:
        im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    im.save(p, optimize=True)
    return os.path.relpath(p, OUT)


def _sheet(frames, max_w=4096):
    h, w = frames[0].shape[:2]
    cols = max(1, min(len(frames), max_w // w))
    rows = -(-len(frames) // cols)
    sh = np.zeros((rows * h, cols * w, 4), np.uint8)
    for i, a in enumerate(frames):
        r, c = divmod(i, cols)
        sh[r * h:(r + 1) * h, c * w:(c + 1) * w] = a
    return sh, cols


# ---------------------------------------------------------------- the window view
WINDOW_MIST_ALPHA = float(os.environ.get('ASH_WINDOW_MIST', 0.5))
WINDOW_SKY_STEP = int(os.environ.get('ASH_WINDOW_SKY_STEP', -1))


def _window_grade(name):
    """Seen from inside the dim hut the forest's open-air haze reads as white snow in the panes, so the
    copies the hut uses get a window grade: the sky and the far forest one step down their own ramps,
    the drifting mist layers at half their opacity. Applied to whatever ashwood_forest/window_view holds at build time;
    the forest's own files are never changed."""
    from pixel import step
    n = name.lower()
    if ('sky' in n or ('far' in n and 'mist' not in n)) and WINDOW_SKY_STEP:
        def sky(a):
            """sky / far forest: every colour WINDOW_SKY_STEP steps along its own ramp (darker), so the far
            fog band reads grey-violet in the panes, not white"""
            out = a.copy()
            cols = {}
            flat = out[..., :3].reshape(-1, 3)
            keys = [tuple(int(v) for v in c) for c in flat]
            for k in set(keys):
                cols[k] = step(k, WINDOW_SKY_STEP)
            flat[:] = np.array([cols[k] for k in keys], np.uint8)
            return out
        return sky
    if 'mist' in n and WINDOW_MIST_ALPHA != 1.0:
        def mist(a):
            """mist: opacity scaled by WINDOW_MIST_ALPHA"""
            out = a.copy()
            out[..., 3] = np.round(out[..., 3] * WINDOW_MIST_ALPHA).astype(np.uint8)
            return out
        return mist
    return None


def window_view():
    """layers/outside/*: the forest seen through the windows, in the teahouse's outside-layer format."""
    lead = os.path.join(ROOT, 'ashwood_forest', 'window_view.json')
    recs = []
    shutil.rmtree(os.path.join(OUT, 'layers', 'outside'), ignore_errors=True)
    if os.path.exists(lead):                       # the lead's window view (generator/ash_window.py)
        base = os.path.dirname(lead)
        sc = json.load(open(lead))
        for l in sc['layers']:
            r = dict(l)
            # framed for the hut's windows: the forest floor's horizon (y ~178 in the layers) brought up to
            # the rooms' eye line, and every layer moved as a camera WINDOW_CAM px to the left would see it,
            # so the shop window looks between the dark near ashes and their violet crowns, not into the
            # far fog alone. Kept in range (-1280, 0] so the tiles cover from the left.
            r['x'] = int(l.get('x', 0) + round(-WINDOW_CAM * (1 - l.get('parallax', 1.0)))) % OUT_W - OUT_W
            r['y'] = int(l.get('y', 0) - WINDOW_DY)
            r['window_offset'] = dict(x=r['x'] - l.get('x', 0), y=r['y'] - l.get('y', 0),
                                      note='offset from ashwood_forest/window_view.json for the hut\'s windows')
            grade = _window_grade(l['name'])
            for key in ('file', 'sheet'):
                if key in l:
                    src = os.path.join(base, l[key])
                    dst = os.path.join(OUT, 'layers', 'outside', os.path.basename(l[key]))
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    if grade:
                        a = np.array(Image.open(src).convert('RGBA'))
                        Image.fromarray(grade(a), 'RGBA').save(dst, optimize=True)
                    else:
                        shutil.copy(src, dst)
                    r[key] = 'layers/outside/' + os.path.basename(l[key])
            if grade:
                r['window_grade'] = grade.__doc__
            recs.append(r)
        return recs
    import ash_forest as AF
    planes, order = AF.build_planes()
    for i, name in enumerate(WINDOW_PLANES):
        p = planes[name]
        frames = p['frames']
        if p.get('screen'):                                           # the sky is screen-fixed: tile it
            frames = [np.concatenate([a, a], axis=1) for a in frames]
        nm = f'{i:02d}_{name}'
        rec = dict(name=nm, file=f'layers/outside/{nm}.png', parallax=PARALLAX[name], tile_width=OUT_W,
                   frames=len(frames), note=NOTES[name])
        _save(frames[0], 'layers', 'outside', nm + '.png')
        if len(frames) > 1:
            sh, cols = _sheet(frames)
            _save(sh, 'layers', 'outside', nm + '_sheet.png')
            rec.update(sheet=f'layers/outside/{nm}_sheet.png', fps=8, sheet_columns=cols)
        recs.append(rec)
    return recs


# ---------------------------------------------------------------- the rooms
def room_layers():
    t = time.time()
    shell = HR.build_shell()
    print(f'  shell    {time.time() - t:5.1f}s'); t = time.time()
    counter = HR.build_counter()
    print(f'  counter  {time.time() - t:5.1f}s'); t = time.time()
    fg = HR.foreground_frames()
    open_mask = shell.a[..., 3] == 0
    light = HR.light_frames(open_mask)
    print(f'  fg+light {time.time() - t:5.1f}s')
    return dict(shell=shell.a, counter=counter.a, fg=fg, light=light)


def furnish(shell, props):
    """The shell with every wall and ceiling prop baked in (frame 0)."""
    a = Image.fromarray(np.ascontiguousarray(shell[:, :HW]), 'RGBA')
    for p in props:
        if p['layer'] in ('wall', 'ceiling'):
            im = Image.open(os.path.join(OUT, p['file'])).convert('RGBA')
            a.alpha_composite(im, (int(p['x']), int(p['y'])))
    return np.array(a)


def export_rooms(L, props):
    layers = [dict(name='10_room_shell', file=_save(HR.crop(L['shell']), 'layers', 'room', '10_room_shell.png'),
                   parallax=1.0, frames=1, note='log walls, ceiling, floor; window panes are transparent')]
    layers.append(dict(name='11_room_shell_furnished',
                       file=_save(furnish(L['shell'], props), 'layers', 'room', '11_room_shell_furnished.png'),
                       parallax=1.0, frames=1, note='shell with every wall/ceiling prop baked in (frame 0)'))
    layers.append(dict(name='20_counter', file=_save(HR.crop(L['counter']), 'layers', 'room', '20_counter.png'),
                       parallax=1.0, frames=1,
                       note='the stone hearth and the workbench (room 1), the counter and sorting bench (rooms 2-3); '
                            'the hearth mouth is left empty for the fire; draw NPCs (layer npc) after this'))
    for name, frames, note, extra in (('30_foreground', L['fg'], 'posts between the rooms, the creepers on them', {}),
                                      ('40_light_overlay', L['light'],
                                       'modest light: the window shafts and dust, the hearth glow flickering',
                                       dict(blend='normal (or screen)'))):
        frames = [HR.crop(f) for f in frames]
        sh = np.concatenate(frames, axis=0)
        layers.append(dict(name=name, file=_save(frames[0], 'layers', 'room', name + '.png'),
                           sheet=_save(sh, 'layers', 'room', name + '_sheet.png'), parallax=1.0, frames=len(frames),
                           fps=6, note=note, sheet_layout='frames stacked top to bottom', **extra))
    return layers


# ---------------------------------------------------------------- scene.json
def scene_json(out_layers, room_layers_, props, lighting=None):
    sc = dict(
        name='Ashwood Lumber Hut', version=1, native_resolution=[HW, LY.H], viewport=[LY.SW, LY.H],
        recommended_scale='integer (3x -> 1920x1080), nearest-neighbour filtering', eye_line_y=LY.EYE_Y,
        rooms=[dict(id=1, name='workshop', x0=0, x1=640), dict(id=2, name='shop', x0=640, x1=1280),
               dict(id=3, name='storage', x0=1280, x1=1920)],
        windows=dict(main=LY.WIN_MAIN, small=dict(cx=LY.WIN_BELL['cx'], top=LY.WIN_BELL['top'],
                                                   bottom=LY.WIN_BELL['bottom'], hw=LY.WIN_BELL['hw'])),
        surfaces=dict(workbench_top_y=LY.TABLE_Y, workbench_shelf_y=LY.TABLE_SHELF_Y, counter_top_y=LY.COUNTER_Y,
                      window_sill_y=LY.SILL_Y, hearth_mantel_y=210, floor_y=LY.FLOOR,
                      hearth_firebox=dict(cx=141, top=258, w=112, bottom=350)),
        draw_order=['layers/outside/* (parallax, tile horizontally)', 'props: outside (just outside a window)',
                    '10_room_shell', 'props: wall', 'props: ceiling', '20_counter',
                    'props: npc (the woodcutter behind the counter)', 'props: floor', 'props: counter', 'props: front',
                    '30_foreground', '40_light_overlay (or lighting/: 50_shadow_multiply, 60_light_add, grade)'],
        perspective=dict(note='each room is a one-point perspective box; vanishing point at the room centre on the eye line',
                         back_wall_inset=LY.BX, wall_top_y=LY.WALL_TOP, ceiling_y=LY.CEIL_Y,
                         vanishing_points=[[320, 150], [960, 150], [1600, 150]]),
        npc_note='The woodcutter (NPC) stands behind the counter: his sprite ends at the counter back edge (y=266)',
        parallax_note='screen_x = -camera_x * parallax (tile outside layers every tile_width px)',
        layers=out_layers + room_layers_, props=props,
        shop=dict(note='props with an "item" are goods for sale; their icon and price are in ashwood_forest/items/items.json',
                  goods_file='../items/items.json'),
    )
    if lighting:
        sc['lighting'] = lighting
    with open(os.path.join(OUT, 'scene.json'), 'w') as fh:
        json.dump(sc, fh, indent=1)
    return sc


# ---------------------------------------------------------------- composing (previews), as a game would draw it
def _load(rel):
    return np.asarray(Image.open(os.path.join(OUT, rel)).convert('RGBA'))


def _frames(rec):
    if rec.get('frames', 1) > 1 and 'sheet' in rec:
        sh = _load(rec['sheet'])
        n = rec['frames']
        if rec.get('sheet_layout', '').startswith('frames stacked'):
            h = sh.shape[0] // n
            return [sh[i * h:(i + 1) * h] for i in range(n)]
        if 'sheet_columns' in rec:
            cols = rec['sheet_columns']
            w = OUT_W
            h = sh.shape[0] // (-(-n // cols))
            return [sh[(i // cols) * h:(i // cols + 1) * h, (i % cols) * w:(i % cols + 1) * w] for i in range(n)]
        w = sh.shape[1] // n
        return [sh[:, i * w:(i + 1) * w] for i in range(n)]
    return [_load(rec['file'])]


def _over(dst, src, x, y):
    h, w = src.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(dst.shape[1], x + w), min(dst.shape[0], y + h)
    if x0 >= x1 or y0 >= y1:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    al = s[..., 3:4] / 255.0
    d = dst[y0:y1, x0:x1]
    d[:] = d * (1 - al) + s[..., :3] * al


CAMS = [(0, 640, 0), (640, 1280, LY.WIN_MAIN['x'] + LY.WIN_MAIN['w'] // 2 - 320), (1280, 1920, LY.WIN_BELL['cx'] - 320)]


def compose(sc, t=0.0, lighting=True, cache={}):
    """The finished strip at time t (uint8 RGB), drawn in the scene's order."""
    key = 'frames'
    if key not in cache:
        cache[key] = {}
    F = cache[key]

    def fr(rec):
        k = rec['file']
        if k not in F:
            F[k] = _frames(rec)
        fs = F[k]
        return fs[int(t * rec.get('fps', 6) + 1e-6) % len(fs)] if len(fs) > 1 else fs[0]
    img = np.zeros((LY.H, HW, 3), np.float32)
    outs = [l for l in sc['layers'] if l['file'].startswith('layers/outside/')]
    for (x0, x1, cam) in CAMS:
        cv = np.zeros((LY.H, HW, 3), np.float32)
        for l in outs:
            a = fr(l)
            x = int(round(cam * (1 - l['parallax']))) % OUT_W - OUT_W
            while x < HW:
                _over(cv, a, x + l.get('x', 0), l.get('y', 0))
                x += OUT_W
        img[:, x0:x1] = cv[:, x0:x1]
    byname = {l['name']: l for l in sc['layers']}
    _over(img, fr(byname['10_room_shell']), 0, 0)
    order = ['wall', 'ceiling', '@counter', 'npc', 'floor', 'counter', 'front']
    for layer in order:
        if layer == '@counter':
            _over(img, fr(byname['20_counter']), 0, 0)
            continue
        for p in sc['props']:
            if p['layer'] == layer and p.get('placed_by_default', True):
                _over(img, fr(p), p['x'], p['y'])
    _over(img, fr(byname['30_foreground']), 0, 0)
    if lighting and 'lighting' in sc:
        lt = sc['lighting']
        shd = _load(lt['shadow']).astype(np.float32) / 255.0
        a = shd[..., 3:4]
        img = img * (1 - a + a * shd[..., :3])
        if 'light_frames' not in F:
            sh = _load(lt['light_sheet'])
            n = lt['light_frames']
            h = sh.shape[0] // n
            F['light_frames'] = [sh[i * h:(i + 1) * h] for i in range(n)]
        lf = F['light_frames'][int(t * lt['light_fps'] + 1e-6) % lt['light_frames']].astype(np.float32)
        img = img + lf[..., :3] * (lf[..., 3:4] / 255.0)
        if 'luts' in lt:
            if 'luts' not in F:
                F['luts'] = [np.asarray(Image.open(os.path.join(OUT, p)).convert('RGB')) for p in lt['luts']]
            img = np.clip(img, 0, 255)
            for r in range(3):
                img[:, r * 640:(r + 1) * 640] = _apply_lut(img[:, r * 640:(r + 1) * 640], F['luts'][r])
    else:
        _over(img, fr(byname['40_light_overlay']), 0, 0)
    return np.clip(img + 0.5, 0, 255).astype(np.uint8)


def _apply_lut(img, strip):
    import room_light as RL
    return RL._apply_lut(img.astype(np.uint8), strip).astype(np.float32) if hasattr(RL, '_apply_lut') else img


# ---------------------------------------------------------------- lighting: room_light.py on the hut
def lighting(sc):
    """Run room_light.rebuild on the hut: it lights the teahouse's 2560 panorama, so the three rooms are
    laid into one (the fourth room is the storage again, its window closed) and the result is cut back
    to 1920."""
    import room_light as RL
    tmp = os.path.join(OUT, '_light_tmp')
    os.makedirs(os.path.join(tmp, 'room'), exist_ok=True)
    for name in ('10_room_shell', '20_counter', '30_foreground', '40_light_overlay'):
        rec = next(l for l in sc['layers'] if l['name'] == name)
        frames = _frames(rec)
        big = []
        for a in frames:
            b = np.zeros((LY.H, LY.W, 4), np.uint8)
            b[:, :HW] = a
            if name == '10_room_shell':
                b[:, HW:] = a[:, 1280:1920]
                b[:, HW:, 3] = 255                             # room 4 (cut away later): the storage again,
                wr = LY.WIN_ROUND                              # its round window open so the lighting finds glass
                yy, xx = np.mgrid[0:LY.H, 0:LY.W]
                b[np.hypot(xx + 0.5 - wr['cx'], yy + 0.5 - wr['cy']) < wr['r'] - 6, 3] = 0
            big.append(b)
        Image.fromarray(big[0]).save(os.path.join(tmp, 'room', name + '.png'))
        if len(big) > 1:
            Image.fromarray(np.concatenate(big, 0)).save(os.path.join(tmp, 'room', name + '_sheet.png'))
    scene_tmp = dict(layers=[l for l in sc['layers'] if l['file'].startswith('layers/outside/')], props=sc['props'])
    scene_path = os.path.join(OUT, '_light_scene.json')
    with open(scene_path, 'w') as fh:
        json.dump(scene_tmp, fh)
    L = RL.rebuild(room_dir=os.path.join(tmp, 'room'), scene=scene_path, out_dir=os.path.join(tmp, 'out'), gifs=False)
    os.remove(scene_path)
    shadow = L['shadow'][:, :HW]
    light = [f[:, :HW] for f in L['light']]
    rec = dict(shadow=_save(shadow, 'lighting', '50_shadow_multiply.png'),
               light=_save(light[0], 'lighting', '60_light_add.png'),
               light_sheet=_save(np.concatenate(light, 0), 'lighting', '60_light_add_sheet.png'),
               light_frames=len(light), light_fps=RL.FPS,
               luts=[_save(np.dstack([L['luts'][r], np.full(L['luts'][r].shape[:2], 255, np.uint8)]) if L['luts'][r].shape[-1] == 3
                           else L['luts'][r], 'lighting', f'grade_room{r + 1}.png') for r in range(3)],
               shadow_blend='multiply: out.rgb = dst.rgb * (1 - a + a * src.rgb)',
               light_blend='add: out.rgb = dst.rgb + src.rgb * a', sheet_layout='frames stacked top to bottom',
               note='room_light.py (rebuild / build_lighting) run on the hut: draw after 30_foreground in place of '
                    '40_light_overlay, then grade each room with its LUT')
    tj = os.path.join(tmp, 'out', 'lighting.json')
    if os.path.exists(tj):
        lj = json.load(open(tj))
        lj['name'] = 'Ashwood Lumber Hut lighting'
        lj['native_resolution'] = [HW, LY.H]
        lj['note'] = rec['note']
        lj['lights'] = [li for li in lj.get('lights', []) if li.get('room', 1) <= 3]       # not the stand-in room
        lj.get('sun', {}).pop('4', None)
        lj.pop('seasons_note', None)
        what = {'50_shadow_multiply': 'ambient occlusion in the log-wall creases, under the workbench, the counter '
                                      'and the shelves; soft shadows of every placed prop, cast away from each '
                                      'light and softer as they reach; the far side of each room deeper and '
                                      'blue-violet, warm near the hearth',
                '60_light_add': 'grey daylight pools through the shop window and the storage window (mullions as '
                                'bars), shafts with dust, warm bounce, the hearth fire, the lanterns and the '
                                'candle (inverse-square falloff, flickering in step with the fire sprite), rims '
                                'on props facing a light or the window, a faint sheen on the glass'}
        for ly in lj.get('layers', []):
            if ly.get('name') in what:
                ly['what'] = what[ly['name']]
        lj['grade']['files'] = [os.path.basename(p) for p in rec['luts']]
        with open(os.path.join(OUT, 'lighting', 'lighting.json'), 'w') as fh:
            json.dump(lj, fh, indent=1)
    shutil.rmtree(tmp, ignore_errors=True)
    return rec


def previews(sc, gifs=True):
    os.makedirs(os.path.join(OUT, 'preview'), exist_ok=True)
    img = compose(sc, 0.0)
    Image.fromarray(img).save(os.path.join(OUT, 'preview', 'hut_strip_1x.png'))
    for r in range(3):
        Image.fromarray(img[:, r * 640:(r + 1) * 640]).resize((1920, 1080), Image.NEAREST).save(
            os.path.join(OUT, 'preview', f'room_{r + 1}_3x.png'))
    if gifs:
        frames = [compose(sc, f / 12.0) for f in range(48)]
        for r in range(3):
            ims = [Image.fromarray(a[:, r * 640:(r + 1) * 640]) for a in frames]
            pal = ims[0].quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
            q = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in ims]
            q[0].save(os.path.join(OUT, 'preview', f'room_{r + 1}.gif'), save_all=True, append_images=q[1:],
                      duration=83, loop=0)


def main(quick=False):
    t0 = time.time()
    outs = window_view()
    print(f'window view  {time.time() - t0:5.1f}s')
    L = room_layers()
    recs = HPROPS.export(OUT)
    print(f'props        {len(recs)}')
    rl = export_rooms(L, recs)
    sc = scene_json(outs, rl, recs)
    t = time.time()
    lt = lighting(sc)
    print(f'lighting     {time.time() - t:5.1f}s')
    sc = scene_json(outs, rl, recs, lighting=lt)
    previews(sc, gifs=not quick)
    print(f'done         {time.time() - t0:5.1f}s')
    return sc


if __name__ == '__main__':
    main(quick='--quick' in sys.argv)
