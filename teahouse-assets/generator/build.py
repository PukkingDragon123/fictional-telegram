"""Build the whole teahouse asset pack (v3, 640x360 per room).

    python3 teahouse-assets/generator/build.py            # everything
    python3 teahouse-assets/generator/build.py --quick    # skip GIF/WebP previews

Outputs go to teahouse-assets/. Everything is deterministic (seeded)."""
import json
import math
import os
import shutil
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)

from pixel import Canvas, RAMPS, PAL, text                 # noqa: E402
import layout as LY                                        # noqa: E402
import outside                                             # noqa: E402
import room                                                # noqa: E402
import counter                                             # noqa: E402
import fx                                                  # noqa: E402
import trees                                               # noqa: E402
import grove                                               # noqa: E402
import meadow                                              # noqa: E402
import propkit                                             # noqa: E402
import shadows                                             # noqa: E402
import weather                                             # noqa: E402
import props_cook                                          # noqa: E402,F401
import props_seating                                       # noqa: E402,F401
import props_ritual                                        # noqa: E402,F401
import props_bedroom                                       # noqa: E402,F401
import props_traveler                                      # noqa: E402,F401
import cloth_props                                         # noqa: E402,F401
import npc                                                 # noqa: E402,F401
import dragon
import organic                                             # noqa: E402
import wyvern                                              # noqa: E402,F401
import season                                              # noqa: E402
import bloodmoon                                           # noqa: E402
import seasons_room                                        # noqa: E402
import life                                                # noqa: E402

SCALE_HI = 3
LAYER_ORDER = ['wall', 'ceiling', 'counter_layer', 'npc', 'floor', 'counter', 'front']
PREVIEW_FPS = 12
LAYER_FPS = 6
OUTPUT_DIRS = ['layers', 'props', 'props_3x', 'props_4x', 'nature', 'atlas', 'preview', 'palette', 'seasons']


def save(cv, *p, scale=1):
    path = os.path.join(ROOT, *p)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    cv.save(path, scale)
    return os.path.relpath(path, ROOT)


def sheet(frames, vertical=False):
    w, h = frames[0].w, frames[0].h
    cv = Canvas(w if vertical else w * len(frames), h * len(frames) if vertical else h)
    for i, fr in enumerate(frames):
        cv.blit(fr, 0 if vertical else i * w, i * h if vertical else 0)
    return cv


def blend_alpha(dst, src):
    d = dst.a.astype(np.float32)
    s = src.a.astype(np.float32)
    al = s[:, :, 3:4] / 255.0
    d[:, :, :3] = d[:, :, :3] * (1 - al) + s[:, :, :3] * al
    out = dst.copy()
    out.a = np.clip(d, 0, 255).astype(np.uint8)
    return out


def frame_at(frames, fps, t):
    return frames[int(t * fps) % len(frames)] if len(frames) > 1 else frames[0]


def layer_fps(name, frames):
    """The birds and the life on the lake run at their own frame rate; every other layer at LAYER_FPS."""
    return life.FPS if name in outside.LIFE_LAYERS else LAYER_FPS


def layer_sheet(frames):
    """(sheet, columns): frames stacked top to bottom, or in a grid when a column
    would be taller than a texture can be."""
    if frames[0].h * len(frames) <= 16000:
        return sheet(frames, vertical=True), 1
    cols = int(math.ceil(frames[0].h * len(frames) / 16000.0))
    return grid_sheet(frames, cols), cols


SURFACES = [LY.SHELF1_Y, LY.SHELF3_Y, LY.SILL_Y]
SEASONAL_PROPS = ('paper_lantern_a', 'paper_lantern_b', 'red_lantern')     # redrawn for each season


def _process_prop(p):
    """Draw a registered prop and finish it: the hand-drawn wobble, wear and moss,
    and its shadow."""
    out = p['fn']()
    if p['name'] not in ORGANIC_SKIP:
        sd = len(p['name']) * 1.7
        if isinstance(out, dict):
            out = {k: organic.organic_prop(v, p['x'], p['y'], sd) for k, v in out.items()}
        else:
            out = organic.organic_prop(out if isinstance(out, list) else [out], p['x'], p['y'], sd)
    if isinstance(out, dict):
        anims = {}
        dx = 0
        for k, v in out.items():
            anims[k], dx = shadows.apply(p, v, SURFACES)
        frames = next(iter(anims.values()))
    else:
        frames = out if isinstance(out, list) else [out]
        if p['name'] in weather.WORN and len(frames) == 1:
            frames = [weather.age(frames[0], seed=len(p['name']) * 131 + p['x'])]
        if p['name'] in weather.MOSSY and len(frames) == 1:
            frames = [weather.mossy(frames[0], seed=p['x'] + 7, n=weather.MOSSY[p['name']],
                                    flat=p['name'] in weather.FLAT)]
        frames, dx = shadows.apply(p, frames, SURFACES)
        anims = None
    return dict(p, frames=frames, anims=anims, sx=p['x'] - 1 - dx, sy=p['y'] - 1,
                fps=p['fps'] or (6 if len(frames) > 1 else 0))


# ---------------------------------------------------------------- scene
# hand-drawn wobble everywhere except the characters and the fx
ORGANIC_SKIP = {'dragon_peek', 'dragon_peek_front', 'fire_spirit', 'stove_heat', 'furnace_fire', 'furnace_coals', 'uncle_pong',
                'alien_lucky_cat'}

class Scene:
    def __init__(self):
        t = time.time()
        self.outs = outside.all_layers()
        print(f'  outside layers   {time.time() - t:5.1f}s')
        t = time.time()
        self.shell = organic.warp(room.build_shell(), amp=1.3)
        counter.floor_shadows(self.shell)
        self.counter = organic.warp(weather.age(counter.build_counter(), seed=5, amount=1.4), amp=1.3)
        self.fg = fx.foreground()
        self.light = fx.light()
        print(f'  room + fx        {time.time() - t:5.1f}s')
        t = time.time()
        self.props = [_process_prop(p) for p in propkit.PROPS]
        print(f'  {len(self.props)} props        {time.time() - t:5.1f}s')
        # the base scene is summer; use_season() swaps the rest in
        self.base_outs, self.base_light, self.base_props = self.outs, self.light, self.props
        self.window, self.season, self.swaps = None, None, {}
        self._seasons = {}

    def use_season(self, s):
        """Swap in a season's outside view (with its birds and fish), window glass, light
        and its lanterns (s=None: back to the plain base scene)."""
        if s is None:
            self.outs, self.light, self.window, self.season = self.base_outs, self.base_light, None, None
            self.props, self.swaps = self.base_props, {}
            return
        if s not in self._seasons:
            t = time.time()
            season.set_season(s)
            try:
                om = self._open_mask() if s in fx.MOODS else None
                if s == 'summer':
                    outs, light = self.base_outs, self.base_light
                else:
                    outs = outside.all_layers()
                    light = fx.light(s, open_mask=om)
                win = seasons_room.window_layer(s, self.shell)
                swaps = {} if s == 'summer' else {p['name']: _process_prop(p) for p in propkit.PROPS
                                                  if p['name'] in SEASONAL_PROPS}
                if s in fx.MOODS:                       # what stands just outside a window sinks into the dark too,
                    dk = dict(colour=fx.MOODS[s]['dark'], amount=fx.MOODS[s]['d0'])
                    for p in self.base_props:            # and so does what leans in across a window (the light leaves
                        if p['layer'] == 'outside':      # the openings clear)
                            swaps[p['name']] = dict(
                                p, frames=[bloodmoon.dim(f, **dk) for f in p['frames']],
                                anims=p['anims'] and {k: [bloodmoon.dim(f, **dk) for f in v] for k, v in p['anims'].items()})
                        elif p['anims'] and not p.get('drag', True):        # fixed in place, so the opening
                            fr0 = next(iter(p['anims'].values()))[0]        # it crosses is known
                            over = np.zeros((fr0.h, fr0.w), bool)
                            y0, x0 = max(0, p['sy']), max(0, p['sx'])
                            y1, x1 = min(LY.H, p['sy'] + fr0.h), min(LY.W, p['sx'] + fr0.w)
                            over[y0 - p['sy']:y1 - p['sy'], x0 - p['sx']:x1 - p['sx']] = om[y0:y1, x0:x1]
                            if any((f.a[..., 3] > 0)[over].any() for v in p['anims'].values() for f in v):
                                swaps[p['name']] = dict(
                                    p, frames=[bloodmoon.dim(f, over, **dk) for f in p['frames']],
                                    anims={k: [bloodmoon.dim(f, over, **dk) for f in v] for k, v in p['anims'].items()})
            finally:
                season.set_season('summer')
            self._seasons[s] = (outs, light, win, swaps)
            print(f'  {s:<8} season    {time.time() - t:5.1f}s')
        self.outs, self.light, self.window, self.swaps = self._seasons[s]
        self.props = [self.swaps.get(p['name'], p) for p in self.base_props]
        self.season = s

    def _open_mask(self):
        """Where the outside shows through: the pixels no part of the room covers."""
        cv = Canvas(LY.W, LY.H)
        self._interior(cv, 0)
        return cv.a[..., 3] == 0

    def outside_at(self, t, cam_x, width=LY.W):
        cv = Canvas(width, LY.H)
        for name, frames, fac, *off in self.outs:
            fr = frame_at(frames, layer_fps(name, frames), t)
            ox, oy = off[0] if off else (0, 0)
            origin = int(round(cam_x * (1 - fac)))
            x = origin % outside.OUT_W - outside.OUT_W
            while x < width:
                cv.blit(fr, x + ox, oy)
                x += outside.OUT_W
        return cv

    def _outside_props(self, cv, t):
        for p in self.props:
            if p['layer'] == 'outside' and p.get('preview', True):
                cv.blit(frame_at(p['frames'], p['fps'], t), p['sx'], p['sy'])
        if self.window is not None:                     # the season on the glass (rain on it runs)
            cv.blit(frame_at(self.window, LAYER_FPS, t) if isinstance(self.window, list) else self.window, 0, 0)

    def _interior(self, cv, t, fg=True):
        cv.blit(self.shell, 0, 0)
        for layer in LAYER_ORDER:
            if layer == 'counter_layer':
                cv.blit(self.counter, 0, 0)
                continue
            for p in self.props:
                if p['layer'] == layer and p.get('preview', True):
                    cv.blit(frame_at(p['frames'], p['fps'], t), p['sx'], p['sy'])
        if fg:
            cv.blit(frame_at(self.fg, LAYER_FPS, t), 0, 0)

    def compose(self, t=0.0, light=True, fg=True):
        """Full panorama; each window shows the outside as seen with the
        camera centred on it."""
        cams = [(0, 1500, LY.WIN_MAIN['x'] + LY.WIN_MAIN['w'] // 2 - LY.SW // 2),
                (1500, 1920, LY.WIN_BELL['cx'] - LY.SW // 2),
                (1920, LY.W, LY.WIN_ROUND['cx'] - LY.SW // 2)]
        cv = Canvas(LY.W, LY.H)
        for (x0, x1, cam) in cams:
            o = self.outside_at(t, cam)
            cv.a[:, x0:x1] = o.a[:, x0:x1]
        self._outside_props(cv, t)
        self._interior(cv, t, fg)
        return blend_alpha(cv, frame_at(self.light, LAYER_FPS, t)) if light else cv

    def view(self, t, cam_x, light=True):
        cv = Canvas(LY.W, LY.H)
        cv.a[:] = self.outside_at(t, cam_x).a
        self._outside_props(cv, t)
        self._interior(cv, t)
        if light:
            cv = blend_alpha(cv, frame_at(self.light, LAYER_FPS, t))
        return cv.crop(int(cam_x), 0, LY.SW, LY.H)


# ---------------------------------------------------------------- exports
def export_palette():
    sw = 14
    cols = list(RAMPS.items())
    cv = Canvas(sw * max(len(c) for _, c in cols) + 46, sw * len(cols), fill='ink')
    for r, (ramp, cs) in enumerate(cols):
        for i, c in enumerate(cs):
            cv.rect(46 + i * sw, r * sw, sw, sw, c)
        text(cv, 1, r * sw + 5, ramp[:10], 'white', script='latin')
    save(cv, 'palette', 'teahouse_palette.png', scale=3)
    uniq = []
    for _, cs in cols:
        for c in cs:
            if c not in uniq:
                uniq.append(c)
    d = os.path.join(ROOT, 'palette')
    with open(os.path.join(d, 'teahouse.hex'), 'w') as fh:
        fh.write('\n'.join('%02x%02x%02x' % c for c in uniq) + '\n')
    with open(os.path.join(d, 'teahouse.gpl'), 'w') as fh:
        fh.write('GIMP Palette\nName: Teahouse (bathhouse lacquer)\nColumns: 8\n#\n')
        for ramp, cs in cols:
            for i, c in enumerate(cs):
                fh.write('%3d %3d %3d\t%s%d\n' % (c[0], c[1], c[2], ramp, i))
    return len(uniq)


def export_layers(sc):
    info = []
    for name, frames, fac, *off in sc.outs:
        rec = dict(name=name, file=save(frames[0], 'layers', 'outside', name + '.png'),
                   parallax=fac, tile_width=outside.OUT_W, frames=len(frames))
        if off:                                       # a cropped layer: drawn at (x, y) inside each tile
            rec.update(x=off[0][0], y=off[0][1], w=frames[0].w, h=frames[0].h)
        if len(frames) > 1:
            sh, cols = layer_sheet(frames)
            rec['sheet'] = save(sh, 'layers', 'outside', name + '_sheet.png')
            rec['fps'] = layer_fps(name, frames)
            if cols > 1:
                rec['sheet_columns'] = cols
        info.append(rec)
    furnished = sc.shell.copy()
    for p in sc.props:
        if p['layer'] in ('wall', 'ceiling') and p.get('preview', True):
            furnished.blit(p['frames'][0], p['sx'], p['sy'])
    info += [
        dict(name='10_room_shell', file=save(sc.shell, 'layers', 'room', '10_room_shell.png'), parallax=1.0, frames=1,
             note='walls, ceiling, floor; window panes are transparent'),
        dict(name='11_room_shell_furnished', file=save(furnished, 'layers', 'room', '11_room_shell_furnished.png'),
             parallax=1.0, frames=1, note='shell with every wall/ceiling prop baked in (frame 0)'),
        dict(name='20_counter', file=save(sc.counter, 'layers', 'room', '20_counter.png'), parallax=1.0, frames=1,
             note='stone furnace + prep table + serving counter; draw NPCs (layer npc) after this'),
        dict(name='30_foreground', file=save(sc.fg[0], 'layers', 'room', '30_foreground.png'),
             sheet=save(sheet(sc.fg, vertical=True), 'layers', 'room', '30_foreground_sheet.png'),
             parallax=1.0, frames=len(sc.fg), fps=LAYER_FPS, note='posts between the rooms, ivy, corner plants'),
        dict(name='40_light_overlay', file=save(sc.light[0], 'layers', 'room', '40_light_overlay.png'),
             sheet=save(sheet(sc.light, vertical=True), 'layers', 'room', '40_light_overlay_sheet.png'),
             parallax=1.0, frames=len(sc.light), fps=LAYER_FPS, blend='normal (or screen)',
             note='only layer with partial alpha; the hearth glow flickers'),
    ]
    return info


def export_props(sc):
    recs = []
    for p in sc.props:
        fr = p['frames']
        base = p['name']
        d = f'room{p["room"]}'
        rec = dict(name=base, room=p['room'], layer=p['layer'], x=p['sx'], y=p['sy'], w=fr[0].w, h=fr[0].h,
                   draggable=p['drag'], desc=p['desc'], placed_by_default=p.get('preview', True),
                   file=save(fr[0], 'props', d, base + '.png'))
        if p.get('meta'):
            rec.update(p['meta'])
        save(fr[0], 'props_3x', d, base + '.png', scale=SCALE_HI)
        if len(fr) > 1:
            rec['frames'] = len(fr)
            rec['fps'] = p['fps']
            rec['sheet'] = save(sheet(fr), 'props', d, base + '_sheet.png')
            save(sheet(fr), 'props_3x', d, base + '_sheet.png', scale=SCALE_HI)
        if p['anims']:
            rec['anims'] = {}
            for an, afr in p['anims'].items():
                afps = next((a.get('fps') for a in (p.get('meta') or {}).get('on_click', [])
                             if a.get('play') == an and a.get('fps')), None)
                for q in sc.props:                          # an action on another prop may set its fps
                    for a in (q.get('meta') or {}).get('on_click', []):
                        if a.get('prop') == base and a.get('play') == an and a.get('fps'):
                            afps = a['fps']
                rec['anims'][an] = dict(frames=len(afr), fps=afps or p['fps'],
                                        sheet=save(sheet(afr), 'props', d, f'{base}_{an}_sheet.png'))
                save(sheet(afr), 'props_3x', d, f'{base}_{an}_sheet.png', scale=SCALE_HI)
        recs.append(rec)
    return recs


def export_atlas(sc):
    items = []
    for p in sc.props:
        anims = p['anims'] or {'default': p['frames']}
        for an, frs in anims.items():
            for i, fr in enumerate(frs):
                items.append((p['name'], an, i, fr))
    items.sort(key=lambda it: -it[3].h)
    Wd = 2048
    x = y = row_h = 0
    pos = []
    for name, an, i, fr in items:
        if x + fr.w + 1 > Wd:
            x, y, row_h = 0, y + row_h + 1, 0
        pos.append((name, an, i, fr, x, y))
        x += fr.w + 1
        row_h = max(row_h, fr.h)
    Hd = y + row_h + 1
    atlas = Canvas(Wd, Hd)
    rects = {}
    for name, an, i, fr, x, y in pos:
        atlas.blit(fr, x, y)
        rects.setdefault(name, {}).setdefault(an, []).append((i, dict(x=x, y=y, w=fr.w, h=fr.h)))
    save(atlas, 'atlas', 'props_atlas.png')
    meta = {}
    for p in sc.props:
        anims = {an: [r for _, r in sorted(v, key=lambda q: q[0])] for an, v in rects[p['name']].items()}
        meta[p['name']] = dict(anims=anims, fps=p['fps'], room=p['room'], layer=p['layer'],
                               scene=[p['sx'], p['sy']], draggable=p['drag'], desc=p['desc'])
    with open(os.path.join(ROOT, 'atlas', 'props_atlas.json'), 'w') as fh:
        json.dump(dict(image='props_atlas.png', size=[Wd, Hd], props=meta), fh, indent=1)


def export_nature():
    import random
    recs = []
    builders = [('tree_black_pine', lambda: grove.black_pine(2)),
                ('tree_zelkova', lambda: grove.zelkova(3)),
                ('tree_oak', lambda: grove.oak(4)),
                ('tree_oak_rich', lambda: grove.oak(21, ramp=grove.LEAF_RICH)),
                ('tree_weeping_willow', lambda: grove.willow(7)),
                ('tree_white_birch', lambda: grove.birch(9)),
                ('tree_hinoki_cypress', lambda: grove.cypress(11)),
                ('shrub_green', lambda: grove.shrub(13, 44, 26))]
    shutil.rmtree(os.path.join(ROOT, 'nature', 'trees'), ignore_errors=True)
    tree_frames = []
    for name, fn in builders:
        T = fn()
        fr = T.frames()
        tree_frames.append((name, fr))
        recs.append(dict(name=name, w=T.w, h=T.h, base=list(T.base), frames=len(fr), fps=LAYER_FPS,
                         file=save(fr[0], 'nature', 'trees', name + '.png'),
                         sheet=save(sheet(fr), 'nature', 'trees', name + '_sheet.png')))
    rng = random.Random(77)
    for k in meadow.KINDS:
        fr = meadow.flower_plant(rng, k, h=18)
        recs.append(dict(name='flower_' + k, w=fr[0].w, h=fr[0].h, frames=len(fr), fps=LAYER_FPS,
                         sheet=save(sheet(fr), 'nature', 'flowers', 'flower_' + k + '_sheet.png')))
    for i in range(6):
        fr = meadow.tuft(rng, 10 + i * 2, 6 + i)
        recs.append(dict(name=f'grass_tuft_{i}', w=fr[0].w, h=fr[0].h, frames=len(fr), fps=LAYER_FPS,
                         sheet=save(sheet(fr), 'nature', 'grass', f'grass_tuft_{i}_sheet.png')))
    fr = meadow.susuki(rng, 34)
    recs.append(dict(name='susuki_pampas', w=fr[0].w, h=fr[0].h, frames=len(fr), fps=LAYER_FPS,
                     sheet=save(sheet(fr), 'nature', 'grass', 'susuki_pampas_sheet.png')))
    for k, frs in fx.leaf_particles().items():
        recs.append(dict(name='particle_' + k, w=frs[0].w, h=frs[0].h, frames=len(frs), fps=8,
                         sheet=save(sheet(frs), 'nature', 'particles', 'particle_' + k + '_sheet.png')))
    total_w = sum(fr[0].w for _, fr in tree_frames) + 8 * len(tree_frames)
    cv = Canvas(total_w, 270, fill=(126, 160, 186))
    x = 4
    for name, fr in tree_frames:
        cv.blit(fr[0], x, 266 - fr[0].h)
        x += fr[0].w + 8
    save(cv, 'preview', 'trees_sheet.png', scale=2)
    return recs


def label_sheet(sc):
    cells = [(p['name'], p['frames'][0]) for p in sc.props]
    W = 1280
    x = y = row_h = 0
    pos = []
    for name, fr in cells:
        cw, ch = max(fr.w, len(name) * 4) + 10, fr.h + 12
        if x + cw > W:
            x, y, row_h = 0, y + row_h, 0
        pos.append((name, fr, x, y))
        x += cw
        row_h = max(row_h, ch)
    cv = Canvas(W, y + row_h + 4, fill='wood1')
    for name, fr, x, y in pos:
        cv.blit(fr, x + 5, y + 2)
        text(cv, x + 5, y + fr.h + 5, name.replace('_', ' ')[:44], 'paper3', script='latin')
    save(cv, 'preview', 'props_contact_sheet.png', scale=2)


def gif(frames, path, ms):
    ims = [f.image(2) for f in frames]
    ims[0].save(os.path.join(ROOT, 'preview', path), save_all=True, append_images=ims[1:], duration=ms, loop=0,
                optimize=True)


def window_life_gif(sc, path, seconds=8):
    """The view from the seating room for a while, at 12 fps, 2x."""
    wm = LY.WIN_MAIN
    ims = [sc.view(k / life.FPS, LY.SW).crop(wm['x'] - LY.SW - 8, wm['y'] - 8, wm['w'] + 16, wm['h'] + 40)
           .image(2).convert('RGB') for k in range(seconds * life.FPS)]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    ims[0].save(path, save_all=True, append_images=ims[1:], duration=1000 // life.FPS, loop=0, optimize=True)


def export_previews(sc, anims=True):
    full = sc.compose(0)
    save(full, 'preview', 'teahouse_full_1x.png')
    save(full, 'preview', 'teahouse_full_2x.png', scale=2)
    for i in range(4):
        save(full.crop(i * LY.SW, 0, LY.SW, LY.H), 'preview', f'room_{i + 1}_3x.png', scale=3)
    bed = next(p for p in sc.props if p['name'] == 'silk_bed')                  # the silk bed in its room
    save(full.crop(bed['x'] - 16, bed['y'] - 30, 300, 170), 'preview', 'silk_bed.png', scale=3)
    save(sc.compose(0, light=False, fg=False), 'preview', 'teahouse_no_fx_1x.png')
    # fire spirit talking, close up
    fs = next(p for p in sc.props if p['name'] == 'fire_spirit')
    for an, frs in fs['anims'].items():
        ims = [f.image(5) for f in frs]
        ims[0].save(os.path.join(ROOT, 'preview', f'fire_spirit_{an}.gif'), save_all=True, append_images=ims[1:],
                    duration=90, loop=0)
    pong = next(p for p in sc.props if p['name'] == 'uncle_pong')
    for an, frs in pong['anims'].items():
        ims = [f.image(4) for f in frs]
        ims[0].save(os.path.join(ROOT, 'preview', f'uncle_pong_{an}.gif'), save_all=True, append_images=ims[1:],
                    duration=125, loop=0, disposal=2)
    cells = list(pong['anims'].items())
    w, h = pong['frames'][0].w, pong['frames'][0].h
    sheet_cv = Canvas(w * 3, (h + 12) * 2, fill='hinoki2')
    for i, (an, frs) in enumerate(cells):
        x, y = (i % 3) * w, (i // 3) * (h + 12)
        sheet_cv.blit(frs[4 if an != 'idle' else 0], x, y)
        text(sheet_cv, x + w // 2 - len(an) * 2, y + h + 3, an.upper(), 'wood0', script='latin')
    save(sheet_cv, 'preview', 'uncle_pong_moods.png', scale=3)
    # ring the bell, the dragon peeks in (room 3, close up)
    bell = next(p for p in sc.props if p['name'] == 'dragon_bell')
    drg = next(p for p in sc.props if p['name'] == 'dragon_peek')
    drf = next(p for p in sc.props if p['name'] == 'dragon_peek_front')
    keep_b, keep_d, keep_f = bell['frames'], drg['frames'], drf['frames']
    ims = []
    peek = drg['anims']['peek']
    ring = bell['anims']['ring']
    cam = LY.WIN_BELL['cx'] - LY.SW // 2 - 60
    for f in range(len(peek) + 4):
        bell['frames'] = [ring[f]] if f < len(ring) else [bell['anims']['idle'][0]]
        drg['frames'] = [peek[f]] if f < len(peek) else [drg['anims']['hidden'][0]]
        drf['frames'] = [drf['anims']['peek'][f]] if f < len(peek) else [drf['anims']['hidden'][0]]
        v = sc.view(f / 10, cam)
        ims.append(v.crop(LY.WIN_BELL['cx'] - cam - 150, 40, 300, 270).image(3).convert('RGB'))
    bell['frames'], drg['frames'], drf['frames'] = keep_b, keep_d, keep_f
    ims[0].save(os.path.join(ROOT, 'preview', 'dragon_bell_peek.gif'), save_all=True, append_images=ims[1:],
                duration=100, loop=0, optimize=True)
    # the wyvern on its own, framed by its window: the peek and the resting loop
    for anim, name, ms in (('peek', 'wyvern_peek.gif', 100), ('rest', 'wyvern_rest.gif', 120)):
        ims = []
        for f, ff in zip(drg['anims'][anim], drf['anims'][anim]):
            drg['frames'], drf['frames'] = [f], [ff]
            v = sc.view(0, cam)
            x0 = LY.WIN_BELL['cx'] - cam - 76
            ims.append(v.crop(x0, LY.WIN_BELL['top'] - 18, 152, LY.WIN_BELL['bottom'] - LY.WIN_BELL['top'] + 66)
                       .image(4).convert('RGB'))
        drg['frames'], drf['frames'] = keep_d, keep_f
        ims[0].save(os.path.join(ROOT, 'preview', name), save_all=True, append_images=ims[1:], duration=ms, loop=0,
                    optimize=True)
    # how the wyvern is drawn, stage by stage
    sheet, pframes = wyvern.process_sheet()
    save(sheet, 'preview', 'wyvern_process.png', scale=3)
    ims = [f.image(3).convert('RGB') for f in pframes]
    durs = [160] * (len(ims) - 1) + [2500]
    ims[0].save(os.path.join(ROOT, 'preview', 'wyvern_process.gif'), save_all=True, append_images=ims[1:],
                duration=durs, loop=0)
    cat = next(p for p in sc.props if p['name'] == 'alien_lucky_cat')
    ims = [f.image(5) for f in cat['frames']]
    ims[0].save(os.path.join(ROOT, 'preview', 'alien_lucky_cat.gif'), save_all=True, append_images=ims[1:],
                duration=110, loop=0)
    if not anims:
        return
    # the black axolotl under the bed, close up (its whole 48-frame loop at 12 fps)
    ims = [sc.view(k / 12, 3 * LY.SW).crop(2262 - 3 * LY.SW, 250, 236, 80).image(4).convert('RGB') for k in range(48)]
    ims[0].save(os.path.join(ROOT, 'preview', 'black_axolotl.gif'), save_all=True, append_images=ims[1:],
                duration=83, loop=0, optimize=True)
    # life out of the seating-room window: birds, fish, ducks, the wind in the garden
    window_life_gif(sc, os.path.join(ROOT, 'preview', 'window_life.gif'))
    n = 24                                      # 2 s at 12 fps: every loop (8 or 12 frames) closes
    for name, cam in (('room1_cook_anim.gif', 0), ('room2_window_anim.gif', LY.SW), ('room3_ritual_anim.gif', 2 * LY.SW),
                      ('room4_bedroom_anim.gif', 3 * LY.SW)):
        gif([sc.view(k / PREVIEW_FPS, cam) for k in range(n)], name, 1000 // PREVIEW_FPS)
    ims = []
    steps = 60
    for k in range(steps + 1):
        u = k / steps
        cam = int((0.5 - 0.5 * math.cos(math.pi * u)) * (LY.W - LY.SW))
        ims.append(sc.view(k / PREVIEW_FPS, cam, light=False).image(2).convert('RGB'))
    ims[0].save(os.path.join(ROOT, 'preview', 'pan_parallax.webp'), save_all=True,
                append_images=ims[1:] + ims[::-1][1:], duration=80, loop=0, lossless=True, method=4)


def grid_sheet(frames, cols):
    """Frames in rows of `cols` (left to right, top to bottom), for long loops."""
    w, h = frames[0].w, frames[0].h
    rows = (len(frames) + cols - 1) // cols
    cv = Canvas(w * cols, h * rows)
    for i, fr in enumerate(frames):
        cv.blit(fr, (i % cols) * w, (i // cols) * h)
    return cv


def export_seasons(sc, anims=True):
    """seasons/<season>/: the outside view, the window glass and the light for each
    season, plus previews. Summer's outside and light are the base layers, so its record
    points at those."""
    shutil.rmtree(os.path.join(ROOT, 'seasons'), ignore_errors=True)
    info = {}
    wm = LY.WIN_MAIN
    views = {}
    for s in season.NAMES:
        sc.use_season(s)
        d = ('seasons', s)
        rec = dict(outside_layers=[])
        for name, frames, fac, *off in sc.outs:
            if s == 'summer':                                # the base layers
                L = dict(name=name, file=f'layers/outside/{name}.png', parallax=fac, tile_width=outside.OUT_W,
                         frames=len(frames))
                if len(frames) > 1:
                    L.update(sheet=f'layers/outside/{name}_sheet.png', fps=layer_fps(name, frames))
                    if frames[0].h * len(frames) > 16000:
                        L['sheet_columns'] = int(math.ceil(frames[0].h * len(frames) / 16000.0))
            else:
                L = dict(name=name, file=save(frames[0], *d, 'layers', 'outside', name + '.png'), parallax=fac,
                         tile_width=outside.OUT_W, frames=len(frames))
                if len(frames) > 1:
                    sh, cols = layer_sheet(frames)
                    L['sheet'] = save(sh, *d, 'layers', 'outside', name + '_sheet.png')
                    L['fps'] = layer_fps(name, frames)
                    if cols > 1:
                        L['sheet_columns'] = cols
            if off:
                L.update(x=off[0][0], y=off[0][1], w=frames[0].w, h=frames[0].h)
            rec['outside_layers'].append(L)
        if sc.window is not None:
            gl = sc.window if isinstance(sc.window, list) else [sc.window]
            rec['window_glass'] = dict(file=save(gl[0], *d, 'layers', 'room', '09_window_glass.png'), frames=len(gl),
                                       draw='after the outside layers and outside props, before 10_room_shell')
            if len(gl) > 1:
                rec['window_glass'].update(sheet=save(sheet(gl, vertical=True), *d, 'layers', 'room',
                                                      '09_window_glass_sheet.png'), fps=LAYER_FPS)
        if s == 'summer':
            rec['light_overlay'] = dict(file='layers/room/40_light_overlay.png',
                                        sheet='layers/room/40_light_overlay_sheet.png', frames=len(sc.light),
                                        fps=LAYER_FPS)
        else:
            rec['light_overlay'] = dict(file=save(sc.light[0], *d, 'layers', 'room', '40_light_overlay.png'),
                                        sheet=save(sheet(sc.light, vertical=True), *d, 'layers', 'room',
                                                   '40_light_overlay_sheet.png'),
                                        frames=len(sc.light), fps=LAYER_FPS)
        if sc.swaps:                                    # the props redrawn for the season (the lanterns)
            rec['prop_swaps'] = []
            for name, p in sc.swaps.items():
                fr = p['frames']
                rd = f'room{p["room"]}'
                r = dict(name=name, room=p['room'], x=p['sx'], y=p['sy'], w=fr[0].w, h=fr[0].h, frames=len(fr),
                         fps=p['fps'], file=save(fr[0], *d, 'props', rd, name + '.png'))
                save(fr[0], *d, 'props_3x', rd, name + '.png', scale=SCALE_HI)
                if len(fr) > 1:
                    r['sheet'] = save(sheet(fr), *d, 'props', rd, name + '_sheet.png')
                    save(sheet(fr), *d, 'props_3x', rd, name + '_sheet.png', scale=SCALE_HI)
                if p['anims']:                          # the same animations as the base prop
                    r['anims'] = {}
                    for an, afr in p['anims'].items():
                        r['anims'][an] = dict(frames=len(afr),
                                              sheet=save(sheet(afr), *d, 'props', rd, f'{name}_{an}_sheet.png'))
                        save(sheet(afr), *d, 'props_3x', rd, f'{name}_{an}_sheet.png', scale=SCALE_HI)
                rec['prop_swaps'].append(r)
        # previews: the whole teahouse, each room, and the life through the seating-room window
        full = sc.compose(0)
        save(full, *d, 'preview', 'teahouse_full_1x.png')
        for i in range(4):
            save(full.crop(i * LY.SW, 0, LY.SW, LY.H), *d, 'preview', f'room_{i + 1}_2x.png', scale=2)
        views[s] = full.crop(LY.SW, 0, LY.SW, LY.H)
        if s == 'bloodmoon':
            night_bedroom = full.crop(3 * LY.SW, 0, LY.SW, LY.H)
        if anims and s != 'summer':
            window_life_gif(sc, os.path.join(ROOT, *d, 'preview', 'window_life.gif'))
        info[s] = rec
    sc.use_season(None)
    # the seating room through the year, side by side, and the bedroom on the blood moon night
    views['bedroom at night'] = night_bedroom
    cv = Canvas(LY.SW * 4 + 12, LY.H * 2 + 4, fill='ink')
    for i, v in enumerate(views.values()):
        cv.blit(v, (i % 4) * (LY.SW + 4), (i // 4) * (LY.H + 4))
    save(cv, 'preview', 'seasons_overview.png', scale=2)
    return info


def export_scene_json(layer_info, prop_recs, nature_recs, ncolors, seasons_info=None):
    scene = dict(
        name='Old Rundown Teahouse', version=3,
        native_resolution=[LY.W, LY.H], viewport=[LY.SW, LY.SH],
        recommended_scale='integer (3x -> 1920x1080), nearest-neighbour filtering',
        eye_line_y=LY.EYE_Y,
        rooms=LY.ROOMS,
        windows=dict(main=LY.WIN_MAIN, round=LY.WIN_ROUND),
        surfaces=dict(prep_table_top_y=LY.TABLE_Y, prep_table_shelf_y=LY.TABLE_SHELF_Y, counter_top_y=LY.COUNTER_Y,
                      window_sill_y=LY.SILL_Y, apothecary_chest_top_room1_y=LY.CHEST_TOP_Y, teaware_shelf_room3_y=LY.SHELF3_Y,
                      floor_y=LY.FLOOR, hearth_firebox=counter.FIREBOX),
        draw_order=['layers/outside/* (parallax, tile horizontally)',
                    'props: outside (just outside a window, e.g. the dragon)', '10_room_shell', 'props: wall',
                    'props: ceiling', '20_counter', 'props: npc (customers sit behind the counter)', 'props: floor',
                    'props: counter', 'props: front', '30_foreground', '40_light_overlay'],
        perspective=dict(note='each room is a one-point perspective box; vanishing point at the room centre on '
                              'the eye line', back_wall_inset=LY.BX, wall_top_y=LY.WALL_TOP, ceiling_y=LY.CEIL_Y,
                         vanishing_points=[list(LY.vp(i)) for i in range(4)]),
        npc_note='NPC sprites end at the counter back edge (y=%d); slide them along x to seat them' % LY.COUNTER['back'],
        parallax_note='screen_x = -camera_x * parallax (tile outside layers every tile_width px)',
        palette_colors=ncolors, layers=layer_info, props=prop_recs, nature=nature_recs)
    if seasons_info:
        scene['seasons_note'] = ('the base scene is summer. For a season, use its outside_layers instead of the '
                                 'base ones, draw window_glass just before 10_room_shell, use its light_overlay, and '
                                 'draw each of its prop_swaps in place of the base prop of the same name')
        scene['seasons'] = seasons_info
    with open(os.path.join(ROOT, 'scene.json'), 'w') as fh:
        json.dump(scene, fh, indent=1)
    os.makedirs(os.path.join(ROOT, 'demo'), exist_ok=True)
    with open(os.path.join(ROOT, 'demo', 'scene.js'), 'w') as fh:
        fh.write('window.SCENE = ' + json.dumps(scene) + ';\n')


def main():
    quick = '--quick' in sys.argv
    t0 = time.time()
    for d in OUTPUT_DIRS:                       # stale files from older builds go
        shutil.rmtree(os.path.join(ROOT, d), ignore_errors=True)
    print('building scene...')
    sc = Scene()
    print('exporting...')
    ncol = export_palette()
    layers = export_layers(sc)
    props = export_props(sc)
    export_atlas(sc)
    nat = export_nature()
    label_sheet(sc)
    export_previews(sc, anims=not quick)
    seas = export_seasons(sc, anims=not quick)
    export_scene_json(layers, props, nat, ncol, seas)
    print(f'done in {time.time() - t0:.1f}s -> {ROOT}')


if __name__ == '__main__':
    main()
