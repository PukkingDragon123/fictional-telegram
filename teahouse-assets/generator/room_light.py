"""Realistic lighting for the four rooms, as engine-friendly overlay layers.

    python3 teahouse-assets/generator/room_light.py            # layers, grades, lighting.json, previews
    python3 teahouse-assets/generator/room_light.py --quick    # skip the GIFs

`rebuild()` reads the pack the way a game does (scene.json, layers/room/*, the placed
props, the outside view), lights it, and writes teahouse-assets/lighting/:

    50_shadow_multiply.png        2560x360 RGBA, MULTIPLY: rgb = shadow tint, a = strength
    60_light_add.png (+ _sheet)   2560x360 RGBA x 12 frames at 10 fps, ADD: rgb = light colour, a = strength
    grade_room1..4.png            256x16 colour-grade LUT per room (16 blue slices of 16x16 red x green)
    lighting.json                 blend formulas, draw order, frames, the lights and their positions
    preview/                      before/after at 3x, a GIF of each room's light, a contact sheet

How the light is worked out
---------------------------
The rooms are boxes in one-point perspective (layout.py), so every pixel gets a place in
the room and a facing: the shell from room.maps(); the furnace, the prep table and the
counter as boxes; each placed prop as a card standing at the depth of its foot, its
facing bent round at the silhouette so its edges can catch a rim.

Light comes from:
  * the windows, as area lights (the sky): sampled over every pane, cosine at the glass and
    at the surface, inverse square, so it is bright by the window and falls off across the room
    and the window wall itself stays in its own shade;
  * the sun through the glass: each surface is traced back along the sun to the window, so
    the pool on the counter or floor is the window's own shape with the mullions as bars;
    slanted shafts of it hang in the air (path length through the beam, so the bars show as
    darker streaks) with dust turning in them;
  * the furnace (a strong warm area light filling the arched mouth, facing out of it), the
    paper lanterns and the desk candle: inverse-square point/area lights. The furnace and
    candle flicker in step with their own sprites (12 frames at 10 fps = the fire's loop);
  * warm bounce off the sunlit pools, and a cool ambient fill.
Every light is shadowed by the props: for every light sample each prop's card is tested
along the ray, so shadows fall away from each light and are softer the further they reach
from the foot (area lights). Ambient occlusion darkens the creases of the box, the
counter's overhang, under tables, desk and shelves and round things against the walls.

The light reaching each pixel, V (1 = as painted), is cut into stepped bands on a log
scale with a 4x4 ordered dither only at the band edges. The multiply layer holds the part
below 1 (tinted blue-violet on the shadow side, warm near the fire); the add layer the part
above it, times the surface colour underneath (lit wood reads as lit wood, outlines stay
dark), plus the shafts, the dust and the rims. Every layer colour is a colour from
pixel.RAMPS; only alpha carries the strength.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)

import layout as LY                                     # noqa: E402
from pixel import RAMPS                                 # noqa: E402

W, H, SW = LY.W, LY.H, LY.SW
EYE = LY.EYE_Y
Z0 = float(LY.F_DEPTH)                 # depth of the back wall (the camera at 0, Y down)
Y_FLOOR = LY.FLOOR - EYE               # 115
Y_CEIL = LY.CEIL_Y - EYE               # -110
Y_WALLTOP = LY.WALL_TOP - EYE          # -98 (under the girder)
HALF = SW / 2 - LY.BX                  # 272: half-width of the room box
K_GLASS = 1 - LY.WALL_T                # the glass sits in the far face of the wall
OUT_W = 1280
FRAMES, FPS = 12, 10                   # the light loop = the furnace fire's loop (12 frames at 10 fps)
PROP_ORDER = ['wall', 'ceiling', '@counter', 'npc', 'floor', 'counter', 'front']
OUT = os.path.join(ROOT, 'lighting')

# furniture as boxes (heights in back-wall units below the eye line, depth as magnification k)
YC = 72.0                              # counter top plane (rooms 2-3)
K_COUNTER_FRONT = (LY.COUNTER['front'] - EYE) / YC
YT = 81.0                              # prep-table top (room 1)
K_TABLE_FRONT = (LY.TABLE['front'] - EYE) / YT
YF = 39.3                              # furnace top (room 1)
K_FURN_FRONT = (222 - EYE) / YF

# the light sources among the props: name -> kind; they never block their own light
EMITTERS = {'furnace_fire': 'fire', 'furnace_coals': 'fire', 'fire_spirit': 'fire',
            'paper_lantern_a': 'lantern', 'paper_lantern_b': 'lantern', 'red_lantern': 'lantern',
            'desk_candle': 'candle', 'candle': 'candle'}
FLAT = {'woven_rug', 'under_bed_dark', 'papers_scattered', 'tea_runner', 'black_axolotl'}   # lie flat / move about
NO_OCCLUDE = FLAT | {'drying_pole'}

# how strong each light is (V = 1 is the art as painted)
AMB_LEVEL = 0.56             # the cool fill everywhere, before occlusion
SKY_POWER = 11.0             # the windows as area lights
SUN_POWER = 9.0             # sun straight through the glass
BOUNCE_GAIN = 2.6           # warm light thrown back off the sunlit pools
FIRE_POWER = 40000.0        # the furnace
FIRE_FACE = 1.7            # the glow on the stones round its mouth
FIRE_K = 1.08               # how far in front of the furnace face its glow is centred (x its depth)
LANTERN_POWER = 4200.0
CANDLE_POWER = 750.0
GLOW_POWER = 12000.0        # the fire's light thrown back up by the floor in front of it
SPILL_POWER = 21000.0       # daylight reaching the cook room from the big window next door
RELIEF = 0.85               # how much the painted bricks, stones and boards stand out to a light from the side
GI_SIGMA, GI_GAIN = 34.0, 0.75   # one bounce, blurred
AMB_ROOM1 = 0.66
CAST_WINDOW, CAST_FIRE = 0.55, 1.0     # cast shadow length per unit of height, from the window / the fire
CAST_STRENGTH = 0.34
ADD_GAIN = 1.0              # the add layer: surface colour x the light above 1
BEAM_GAIN = 0.27
BEAM_ROOM = {1: 1.0, 2: 0.9, 3: 1.1}   # per window                      # the shafts in the air
TONE = 0.34                 # how hard bright light is rolled off (V tops out near 1 + 1/TONE)
MOTES, MOTE_GAIN = 420, 0.6            # dust in them

# per-room sun through the window glass: (dx, dy) per unit of travel toward the camera
SUN = {1: (0.14, 0.42), 2: (-0.34, 0.40), 3: (0.25, 0.5)}      # 1 big window, 2 bell window, 3 round window


def _c(ramp, i):
    return np.array(RAMPS[ramp][i], np.float32)


# light colours, all from the ramps
SUNLIGHT = _c('hinoki', 5)
BEAMLIGHT = _c('gold', 3)
SKY = _c('cloud', 2)
FIRELIGHT = _c('fire', 3)
LANTERN = {'paper_lantern_a': _c('copper', 4), 'paper_lantern_b': _c('copper', 4), 'red_lantern': _c('scarlet', 4)}
CANDLE = _c('gold', 3)
BOUNCE = _c('copper', 3)
AMBIENT = np.array([0.74, 0.86, 1.22], np.float32)      # the cool fill (blue-violet shadow side)

# what the layers may be painted with
SHADOW_TINTS = [('indigo', 2), ('indigo', 3), ('pong', 2), ('pong', 3), ('pong', 4), ('night', 2), ('night', 3),
                ('night', 4), ('purp', 1), ('purp', 2), ('lilac', 1), ('lilac', 2), ('haze', 1), ('cloud', 1),
                ('fgrey', 0), ('fgrey', 1), ('bark', 1), ('bark', 2), ('copper', 2), ('copper', 3), ('gold', 2),
                ('gold', 3), ('fire', 4), ('paper', 2), ('paper', 3), ('red', 1)]
LIGHT_COLS = [(r, i) for r in ('fire', 'gold', 'paper', 'hinoki', 'copper', 'scarlet', 'cloud', 'sky', 'haze',
                               'pink', 'leaf', 'jade', 'red', 'wood', 'lilac', 'stone', 'fgrey', 'teal', 'bark', 'blood')
              for i in range(len(RAMPS[r])) if max(RAMPS[r][i]) >= 120]

BAYER4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) + 0.5) / 16
BAYER = np.tile(BAYER4, (H // 4 + 1, W // 4 + 1))[:H, :W]


def _lum(a):
    return a[..., 0] * 0.2126 + a[..., 1] * 0.7152 + a[..., 2] * 0.0722


# ---------------------------------------------------------------- reading the pack
def _path(p, base=None):
    """A path as given (absolute), or relative to `base` (default: teahouse-assets/)."""
    return p if os.path.isabs(p) else os.path.join(base or ROOT, p)


def _load(path):
    return np.asarray(Image.open(path).convert('RGBA'), dtype=np.uint8)


def _frames_of(rec, resolve, key='sheet'):
    """All frames of a layer/prop record as a list of RGBA arrays (resolve: record path -> file)."""
    n = rec.get('frames') or 1
    if n == 1 or key not in rec:
        return [_load(resolve(rec['file']))]
    sh = _load(resolve(rec[key]))
    w, h = rec.get('w'), rec.get('h')
    cols = rec.get('sheet_columns', 1)
    if w is None:                                  # full-width layer: frames stacked top to bottom (or a grid)
        fh, fw = sh.shape[0] // int(math.ceil(n / cols)), sh.shape[1] // cols
        return [sh[(i // cols) * fh:(i // cols + 1) * fh, (i % cols) * fw:(i % cols + 1) * fw] for i in range(n)]
    if 'tile_width' in rec:                        # a cropped outside band, stacked or in a grid
        return [sh[(i // cols) * h:(i // cols + 1) * h, (i % cols) * w:(i % cols + 1) * w] for i in range(n)]
    return [sh[:, i * w:(i + 1) * w] for i in range(n)]       # props: frames left to right


def _layer_frames(room_dir, name):
    """A full-width room layer: its _sheet.png (frames stacked top to bottom) or its single PNG."""
    sheet = os.path.join(room_dir, name + '_sheet.png')
    if os.path.exists(sheet):
        sh = _load(sheet)
        return [sh[i * H:(i + 1) * H] for i in range(sh.shape[0] // H)]
    one = os.path.join(room_dir, name + '.png')
    return [_load(one)] if os.path.exists(one) else None


def _over(dst, src, x, y):
    """Alpha-blend src (uint8 RGBA) onto dst (float RGB) at (x, y). Returns (rows, cols, alpha)."""
    h, w = src.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(dst.shape[1], x + w), min(dst.shape[0], y + h)
    if x0 >= x1 or y0 >= y1:
        return None
    s = src[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    al = s[..., 3:4] / 255.0
    d = dst[y0:y1, x0:x1]
    d[:] = d * (1 - al) + s[..., :3] * al
    return slice(y0, y1), slice(x0, x1), s[..., 3]


class Pack:
    """The pack as a game sees it: the room layers, the placed props and the view outside.

    scene:     scene.json (its outside layers, and its props unless `props` is given)
    room_dir:  folder with 10_room_shell.png, 20_counter.png, 30_foreground[_sheet].png
               (and, for the "before" previews, 40_light_overlay[_sheet].png)
    props:     the prop records (a list, or a JSON file holding a list or {"props": [...]}),
               each with name, layer, x, y, w, h, file (+ frames, fps, sheet); scene.json's format
    props_dir: where the prop files are: a record path 'props/roomN/a.png' is read as
               props_dir/roomN/a.png (default: as written, under teahouse-assets/)"""

    def __init__(self, scene=None, room_dir=None, props=None, props_dir=None):
        scene = _path(scene or 'scene.json')
        with open(scene) as fh:
            self.scene = json.load(fh)
        base = os.path.dirname(scene)
        room_dir = _path(room_dir or 'layers/room', base)
        if props is None:
            props = self.scene['props']
        elif isinstance(props, str):
            with open(_path(props)) as fh:
                props = json.load(fh)
            props = props['props'] if isinstance(props, dict) else props

        def prop_path(p):
            if props_dir is None:
                return _path(p, base)
            rel = p[len('props/'):] if p.startswith('props/') else p
            return os.path.join(_path(props_dir), rel)

        self.outs = [l for l in self.scene['layers'] if 'layers/outside/' in l['file'].replace('\\', '/')]
        self.out_frames = {l['name']: _frames_of(l, lambda p: _path(p, base)) for l in self.outs}
        self.shell = _layer_frames(room_dir, '10_room_shell')[0]
        self.counter = _layer_frames(room_dir, '20_counter')[0]
        self.fg = _layer_frames(room_dir, '30_foreground') or [np.zeros((H, W, 4), np.uint8)]
        self.old_light = _layer_frames(room_dir, '40_light_overlay') or [np.zeros((H, W, 4), np.uint8)]
        self.all_props = props
        self.props = [p for p in props if p.get('placed_by_default', True)]
        self.prop_frames = {p['name']: _frames_of(p, prop_path) for p in self.props}

    @staticmethod
    def frame_at(frames, fps, t):
        return frames[int(t * fps + 1e-6) % len(frames)] if len(frames) > 1 else frames[0]

    def outside(self, t=0.0):
        """The view through every window, each with the camera centred on it (as build.py does)."""
        cams = [(0, 1500, LY.WIN_MAIN['x'] + LY.WIN_MAIN['w'] // 2 - SW // 2),
                (1500, 1920, LY.WIN_BELL['cx'] - SW // 2),
                (1920, W, LY.WIN_ROUND['cx'] - SW // 2)]
        out = np.zeros((H, W, 3), np.float32)
        for (x0, x1, cam) in cams:
            cv = np.zeros((H, W, 3), np.float32)
            for l in self.outs:
                fr = self.frame_at(self.out_frames[l['name']], l.get('fps', 6), t)
                x = int(round(cam * (1 - l['parallax']))) % OUT_W - OUT_W
                while x < W:
                    _over(cv, fr, x + l.get('x', 0), l.get('y', 0))
                    x += OUT_W
            out[:, x0:x1] = cv[:, x0:x1]
        return out

    def compose(self, t=0.0, owners=False):
        """The finished frame at time t (float RGB 0..255), drawn in the pack's order. With owners=True
        also return, per pixel, what is seen there: -1 outside, -2 shell, -3 counter layer,
        -4 foreground, else the index of the prop."""
        img = self.outside(t)
        own = np.full((H, W), -1, np.int32)

        def put(src, x, y, oid):
            r = _over(img, src, x, y)
            if r is not None:
                ys, xs, al = r
                own[ys, xs] = np.where(al > 127, oid, own[ys, xs])

        for i, p in enumerate(self.props):
            if p['layer'] == 'outside':
                put(self.frame_at(self.prop_frames[p['name']], p.get('fps') or 6, t), p['x'], p['y'], i)
        put(self.shell, 0, 0, -2)
        for layer in PROP_ORDER:
            if layer == '@counter':
                put(self.counter, 0, 0, -3)
                continue
            for i, p in enumerate(self.props):
                if p['layer'] == layer:
                    put(self.frame_at(self.prop_frames[p['name']], p.get('fps') or 6, t), p['x'], p['y'],
                        -3 if p.get('under') else i)           # a cloth is the table's own surface
        put(self.frame_at(self.fg, 6, t), 0, 0, -4)
        return (img, own) if owners else img


# ---------------------------------------------------------------- geometry
def _vpx(x):
    return (np.asarray(x) // SW) * SW + SW / 2


class Geo:
    """Where every pixel sits in its room (X right, Y down, Z away from the camera; the back wall
    at Z0), which way it faces, and the props as cards."""

    def __init__(self, pack, own):
        import room
        M = room.maps()
        self.own = own
        K = np.ones((H, W), np.float32)
        N = np.zeros((H, W, 3), np.float32)
        kind = np.zeros((H, W), np.int8)             # 0 open, 1 back, 2 ceiling, 3 side, 4 floor, 5 top, 6 front, 7 prop, 8 fg
        for r in range(4):
            sl = slice(r * SW, (r + 1) * SW)
            lab = M['lab']
            K[:, sl] = M['k']
            n = np.zeros((H, SW, 3), np.float32)
            n[lab == 0] = (0, 0, -1)
            n[lab == 1] = (0, 1, 0)
            n[(lab == 2) & M['left']] = (1, 0, 0)
            n[(lab == 2) & ~M['left']] = (-1, 0, 0)
            n[lab == 3] = (0, -1, 0)
            N[:, sl] = n
            kind[:, sl] = np.choose(lab, [1, 2, 3, 4]).astype(np.int8)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        xx += 0.5
        yy += 0.5
        vx = _vpx(np.arange(W))[None, :].astype(np.float32)
        # the furniture in the counter layer
        cl = own == -3
        r1 = xx < SW
        furn = cl & r1 & (xx < 262)
        table = cl & r1 & (xx >= 262)
        cnt = cl & ~r1
        for m, ytop, ybk, kf in ((furn, YF, 198, K_FURN_FRONT), (table, YT, LY.TABLE['back'], K_TABLE_FRONT),
                                 (cnt, YC, LY.COUNTER['back'], K_COUNTER_FRONT)):
            top = m & (yy < EYE + ytop * kf) & (yy >= ybk - 2)
            K[top] = np.maximum((yy[top] - EYE) / ytop, 1.0)
            N[top] = (0, -1, 0)
            kind[top] = 5
            fr = m & ~top
            K[fr] = kf
            N[fr] = (0, 0, -1)
            kind[fr] = 6
        # the props, as cards at the depth of their foot
        self.cards = []
        emit = np.zeros((H, W), bool)
        for i, p in enumerate(pack.props):
            fr0 = pack.prop_frames[p['name']][0]
            a = fr0[..., 3] > 200
            if not a.any() or p['layer'] == 'outside' or p.get('under'):
                continue
            rows = np.nonzero(a.any(1))[0]
            yb = p['y'] + rows[-1] + 1
            k = self._prop_k(p, yb)
            card = dict(i=i, name=p['name'], x=p['x'], y=p['y'], mask=a, k=k, Z=Z0 / k, yb=yb,
                        vx=float(_vpx(p['x'] + a.shape[1] // 2)), layer=p['layer'], room=p.get('room'))
            self.cards.append(card)
            m = own == i
            K[m] = k
            # a facing that bends round at the silhouette: flat inside, turned out at the edge;
            # things standing on a surface show their top, so the top band of each column faces up
            d = ndimage.distance_transform_edt(np.pad(a, 1))[1:-1, 1:-1]
            flat_wall = p['layer'] in ('wall', 'ceiling')
            reach = 2.5 if flat_wall else 5.0
            h = np.sqrt(np.clip(d / reach, 0, 1))
            gy, gx = np.gradient(ndimage.gaussian_filter(h, 0.7))
            n = np.stack([-gx * 2.2, -gy * 2.2, -np.ones_like(gx)], -1)
            if not flat_wall:
                top = np.argmax(a, axis=0)[None, :]
                depth = np.arange(a.shape[0])[:, None] - top
                band = float(np.clip(0.12 * len(rows), 3, 14))
                wu = np.clip(1 - depth / band, 0, 1)[..., None] * a[..., None]
                n = n * (1 - wu) + np.array([0, -1.0, -0.45], np.float32) * wu * np.linalg.norm(n, axis=-1, keepdims=True)
            n /= np.linalg.norm(n, axis=-1, keepdims=True)
            ys, xs = np.nonzero(m)
            N[ys, xs] = n[ys - p['y'], xs - p['x']]
            kind[m] = 7
            if p['name'] in EMITTERS:
                emit |= m
        kind[own == -1] = 0
        kind[own == -4] = 8
        K[own == -4] = 4.0
        N[own == -4] = (0, 0, -1)
        self.K = K
        self.Z = Z0 / K
        self.X = (xx - vx) / K
        self.Y = (yy - EYE) / K
        self.N = N
        self.kind = kind
        self.emit = emit                             # the lights themselves: left as painted
        self.xx, self.yy = xx, yy

    @staticmethod
    def _prop_k(p, yb):
        layer, room_, x = p['layer'], p.get('room'), p['x']
        if layer == 'wall':
            return 1.03
        if layer == 'ceiling':
            return 1.08
        if layer == 'front':
            return 2.6
        if layer == 'npc':
            return (LY.COUNTER['back'] - EYE) / YC
        if layer == 'floor':
            return float(np.clip((yb - EYE) / Y_FLOOR, 1.0, 3.0))
        if room_ == 1:                               # on the prep table, or in the furnace's mouth
            if EMITTERS.get(p['name']) == 'fire' or x < 240:
                return K_FURN_FRONT * 0.97
            return float(np.clip((yb - EYE) / YT, 1.0, 3.0))
        return float(np.clip((yb - EYE) / YC, 1.0, 3.0))


# ---------------------------------------------------------------- shadows from cards
def _blocked(geo, ys, xs, L, sun=None, skip=()):
    """For receivers (ys, xs) and one light sample L (world point) - or a sun direction - how much
    each is shadowed by the props' cards (0..1)."""
    Xr, Yr, Zr = geo.X[ys, xs], geo.Y[ys, xs], geo.Z[ys, xs]
    room_x0 = (xs.min() // SW) * SW if len(xs) else 0
    out = np.zeros(len(ys), np.float32)
    for c in geo.cards:
        if c['name'] in skip or c['name'] in NO_OCCLUDE or not (room_x0 <= c['x'] + c['mask'].shape[1] // 2 < room_x0 + SW):
            continue
        Zc, kc = c['Z'], c['k']
        if sun is not None:
            # receivers nearer the camera than the card; the ray back toward the sun is R - s*d
            s = (Zc - Zr) / (-sun[2])
            ok = s > 0.5
            Qx, Qy = Xr - s * sun[0], Yr - s * sun[1]
        else:
            den = L[2] - Zr
            with np.errstate(divide='ignore', invalid='ignore'):
                u = (Zc - Zr) / den
            ok = (u > 1e-3) & (u < 0.999)
            Qx, Qy = Xr + u * (L[0] - Xr), Yr + u * (L[1] - Yr)
        if not ok.any():
            continue
        sx = np.floor(c['vx'] + Qx * kc - c['x']).astype(np.int64)
        sy = np.floor(EYE + Qy * kc - c['y']).astype(np.int64)
        mh, mw = c['mask'].shape
        ok &= (sx >= 0) & (sx < mw) & (sy >= 0) & (sy < mh) & (geo.own[ys, xs] != c['i'])
        idx = np.nonzero(ok)[0]
        if len(idx):
            out[idx] = np.maximum(out[idx], c['mask'][sy[idx], sx[idx]])
    return out


# ---------------------------------------------------------------- the lights
def _open_masks(pack):
    """Where the shell is open (glass), per window, and the near opening of each window."""
    open_ = pack.shell[..., 3] == 0
    yy, xx = np.mgrid[0:H, 0:W]
    from room import bell_halfwidth
    wm = LY.WIN_MAIN
    near_main = (xx >= wm['x']) & (xx < wm['x'] + wm['w']) & (yy >= wm['y']) & (yy < wm['y'] + wm['h'])
    wr = LY.WIN_ROUND
    near_round = np.hypot(xx + 0.5 - wr['cx'], yy + 0.5 - wr['cy']) <= wr['r']
    near_bell = np.zeros((H, W), bool)
    for y in range(LY.WIN_BELL['top'], LY.WIN_BELL['bottom']):
        hw = bell_halfwidth(y)
        if hw > 0:
            near_bell[y, int(round(LY.WIN_BELL['cx'] - hw)):int(round(LY.WIN_BELL['cx'] + hw))] = True
    wins = []
    for ri, near in ((1, near_main), (2, near_bell), (3, near_round)):
        grown = ndimage.binary_dilation(near, iterations=3)
        wins.append(dict(room=ri, near=near, glass=open_ & grown))
    return wins


def _window_samples(win, step):
    """Points on the glass (world, in the far face of the wall), and the sample weight."""
    ys, xs = np.nonzero(win['glass'][::step, ::step])
    ys, xs = ys * step + step / 2, xs * step + step / 2
    vx = _vpx(xs)
    pts = np.stack([(xs - vx) / K_GLASS, (ys - EYE) / K_GLASS, np.full(len(xs), Z0 / K_GLASS)], -1)
    return pts.astype(np.float32), (step * step) / K_GLASS ** 2


def _sun_through(geo, win, sun, ys, xs, jitter=((0, 0),)):
    """How much sun reaches receivers (ys, xs) straight through the window's glass (0..1)."""
    Xr, Yr, Zr = geo.X[ys, xs], geo.Y[ys, xs], geo.Z[ys, xs]
    vx = (win['room']) * SW + SW / 2
    out = np.zeros(len(ys), np.float32)
    for (jx, jy) in jitter:
        d = np.array([sun[0] + jx, sun[1] + jy, -1.0], np.float32)
        hit = np.ones(len(ys), bool)
        for kk, mask in ((K_GLASS, win['glass']), (1.0, win['near'])):
            s = (Z0 / kk - Zr) / (-d[2])
            px = np.floor(vx + (Xr - s * d[0]) * kk).astype(np.int64)
            py = np.floor(EYE + (Yr - s * d[1]) * kk).astype(np.int64)
            ok = (s > 0) & (px >= 0) & (px < W) & (py >= 0) & (py < H)
            hit &= ok
            hit[ok] &= mask[py[ok], px[ok]]
        out += hit
    return out / len(jitter)


def _flicker(pack):
    """Per light frame (12 at 10 fps) how bright the fire and the candles burn, read off their sprites."""
    def warm(frames):
        v = []
        for f in frames:
            lum = f[..., :3].astype(np.float32) @ np.array([0.3, 0.59, 0.11], np.float32)
            v.append(float((((f[..., 3] > 200) & (lum > 150) & (f[..., 0].astype(int) - f[..., 2] > 40)) * lum).sum()))
        return np.array(v)
    fire = np.zeros(FRAMES)
    for p in pack.props:
        if EMITTERS.get(p['name']) == 'fire':
            fr = pack.prop_frames[p['name']]
            v = warm(fr)
            fps = p.get('fps') or 10
            fire += np.array([v[int(f / FPS * fps) % len(v)] for f in range(FRAMES)])
    fire = fire / max(fire.mean(), 1e-6)
    fire = 1 + np.clip(fire - 1, -0.5, 0.5) * 0.45            # the light breathes, it does not strobe
    out = dict(fire=fire)
    for p in pack.props:
        if EMITTERS.get(p['name']) == 'candle':
            v = warm(pack.prop_frames[p['name']])
            fps = p.get('fps') or 10
            c = np.array([v[int(f / FPS * fps) % len(v)] for f in range(FRAMES)])
            c = c / max(c.mean(), 1e-6)
            tw = 0.06 * np.sin(2 * np.pi * np.arange(FRAMES) / FRAMES * 3 + 1.3)   # and a draught
            out[p['name']] = 1 + np.clip(c - 1, -0.3, 0.3) * 0.6 + tw
    return out


def _lights(pack, geo):
    """The point/area lights from the placed props: dict(name, kind, room, samples (n,3), colour, power)."""
    out = []
    for c in geo.cards:
        kind = EMITTERS.get(c['name'])
        if kind is None:
            continue
        p = pack.props[c['i']]
        fr = pack.prop_frames[p['name']][0]
        lum = fr[..., :3].astype(np.float32) @ np.array([0.3, 0.59, 0.11], np.float32)
        hot = (fr[..., 3] > 200) & (lum > 150) & (fr[..., 0].astype(int) - fr[..., 2] > 40)
        if kind == 'fire':
            if c['name'] != 'furnace_fire':
                continue
            from counter import MOUTH
            xs = np.linspace(MOUTH['x0'] + 16, MOUTH['x1'] - 16, 5)
            ys = np.linspace(MOUTH['top'] + 22, MOUTH['bottom'] - 8, 4)
            gx, gy = np.meshgrid(xs, ys)
            k = K_FURN_FRONT * FIRE_K                # the glow spills out of the mouth into the room
            sx, sy = gx.ravel(), gy.ravel()
            power, col = FIRE_POWER, FIRELIGHT
        else:
            ys_, xs_ = np.nonzero(hot)
            if not len(xs_):
                continue
            cx, cy = p['x'] + xs_.mean(), p['y'] + ys_.mean()
            k = c['k']
            if kind == 'lantern':
                rx, ry = (xs_.max() - xs_.min()) / 3, (ys_.max() - ys_.min()) / 3
                sx = cx + np.array([-rx, rx, 0, 0, 0]) * 0.8
                sy = cy + np.array([0, 0, -ry, ry, 0]) * 0.8
                power, col = LANTERN_POWER, LANTERN.get(c['name'], LANTERN['paper_lantern_a'])
            else:
                sx, sy = np.array([cx]), np.array([p['y'] + ys_.min() + 2])
                k = (311 - EYE) / Y_FLOOR if c['room'] == 4 else c['k']        # the desk's depth
                power, col = CANDLE_POWER, CANDLE
        vx = _vpx(sx)
        pts = np.stack([(sx - vx) / k, (sy - EYE) / k, np.full(len(sx), Z0 / k)], -1).astype(np.float32)
        out.append(dict(name=c['name'], kind=kind, room=c['room'], samples=pts, colour=col, power=power,
                        screen=(float(np.mean(sx)), float(np.mean(sy))), k=float(k)))
    return out


def _irradiance(geo, ys, xs, pts, power, lobe=None, r0=10.0, wrap=0.25):
    """Inverse-square light from sample points onto receivers, with a wrapped cosine."""
    Xr, Yr, Zr = geo.X[ys, xs], geo.Y[ys, xs], geo.Z[ys, xs]
    Nr = geo.N[ys, xs]
    E = np.zeros(len(ys), np.float32)
    for P in pts:
        dx, dy, dz = P[0] - Xr, P[1] - Yr, P[2] - Zr
        d2 = dx * dx + dy * dy + dz * dz
        d = np.sqrt(d2) + 1e-6
        ndl = (Nr[:, 0] * dx + Nr[:, 1] * dy + Nr[:, 2] * dz) / d
        g = np.clip((ndl + wrap) / (1 + wrap), 0, 1)
        if lobe is not None:
            g *= lobe(-dx / d, -dy / d, -dz / d)
        E += g / (d2 + r0 * r0)
    return E * power / len(pts)


# ---------------------------------------------------------------- ambient occlusion
def _ao(geo, pack):
    X, Y, Z, kind, own = geo.X, geo.Y, geo.Z, geo.kind, geo.own
    occ = np.zeros((H, W), np.float32)

    def add(m, d, r, s):
        v = s * np.exp(-np.maximum(d, 0) / r)
        occ[m] = 1 - (1 - occ[m]) * (1 - v[m])

    ax = HALF - np.abs(X)
    shell = own == -2
    back, ceil, side, floor = shell & (kind == 1), shell & (kind == 2), shell & (kind == 3), shell & (kind == 4)
    add(back, Y_FLOOR - Y, 9, 0.42)                 # where the walls meet the floor
    add(side, Y_FLOOR - Y, 11, 0.42)
    add(floor, Z0 - Z, 14, 0.45)
    add(floor, ax, 14, 0.42)
    add(back, ax, 10, 0.38)                         # the back corners
    add(side, Z0 - Z, 10, 0.38)
    add(back, Y - Y_WALLTOP, 7, 0.36)               # under the girder and the ceiling
    add(side, Y - Y_CEIL, 10, 0.32)
    add(ceil, ax, 12, 0.3)
    add(ceil, Z0 - Z, 10, 0.3)
    yy = geo.yy
    # the counter: its far edge against the wall, the wall just above it, under the slab's lip
    cnt = (own == -3) & (geo.xx >= SW)
    add(cnt & (kind == 5), (Z0 / ((LY.COUNTER['back'] - EYE) / YC)) - Z, 6, 0.4)
    add(back & (geo.xx >= LY.COUNTER['x0']) & (geo.xx < LY.COUNTER['x1']), LY.COUNTER['back'] - yy, 4, 0.35)
    lip = LY.COUNTER['front'] + 9
    add(cnt & (yy >= lip), yy - lip, 6, 0.5)
    # the prep table and the furnace top against the wall, under the table top
    t = LY.TABLE
    add((own == -3) & (kind == 5) & (geo.xx < SW), Z0 / 1.25 - Z, 8, 0.3)
    under = (geo.xx >= t['x0'] + 4) & (geo.xx < t['x1'] - 4) & (yy > t['front'] + 6)
    add(under & (own != -3), yy - t['front'] - 6, 40, 0.35)
    # screen-space occlusion by whatever stands in front: a soft halo, and the dark under things
    solid = (own >= 0) | (own == -3)
    em = np.zeros((H, W), bool)
    for c in geo.cards:
        if c['name'] in EMITTERS or c['name'] in NO_OCCLUDE:
            em |= own == c['i']
    solid &= ~em
    # a soft halo round whatever stands nearer the camera: on the shell from anything, on the
    # furniture from the props on it (never from itself)
    props = (own >= 0) & ~em
    for src, recv in ((solid, shell), (props, own == -3)):
        Zs = np.where(src, Z, np.inf)
        for sig, s in ((2.0, 0.42), (6.0, 0.28)):
            w = ndimage.gaussian_filter(src.astype(np.float32), sig)
            zmin = ndimage.minimum_filter(Zs, size=int(sig * 3))
            m = recv & (zmin < Z - 4)                   # something nearer the camera close by
            v = np.clip((w - 0.08) * 1.6, 0, 1) * s
            occ[m] = 1 - (1 - occ[m]) * (1 - v[m])
    # under things: occluders just above in the same column (the dark under a shelf, a desk, the bed)
    up = np.zeros((H, W), np.float32)
    acc = solid.astype(np.float32)
    for j in range(1, 24):
        sh = np.zeros_like(acc)
        sh[j:] = acc[:-j]
        ownsh = np.full_like(own, -9)
        ownsh[j:] = own[:-j]
        up += sh * (ownsh != own) * math.exp(-j / 9.0)
    up = ndimage.gaussian_filter(np.clip(up / 3.2, 0, 1), (1.5, 4.0)) * 0.45
    upm = ~em & (kind != 0) & (kind != 8) & (own != -3)
    occ[upm] = 1 - (1 - occ[upm]) * (1 - up[upm])
    occ[kind == 0] = 0
    occ[kind == 8] = 0
    return 1 - occ


# ---------------------------------------------------------------- quantising
def _bands(v, step, width=0.34):
    """Stepped bands of a smooth field, with an ordered dither only near each band edge."""
    u = v / step
    i = np.floor(u)
    f = np.clip((u - i - 0.5) / width + 0.5, 0, 1)
    return (i + (f > BAYER[..., None] if v.ndim == 3 else f > BAYER)) * step


LOG_STEP = 0.07
LOG_MIN = -LOG_STEP * 60


def _quant(V):
    """Cut the light into bands on a log scale (so the rings fall off like light does), keeping hue."""
    lum = np.maximum(_lum(V), 1e-4)
    lq = _bands(np.log2(lum) - LOG_MIN, LOG_STEP) + LOG_MIN
    return V * (np.exp2(lq) / lum)[..., None]


def _tonemap(V):
    lum = np.maximum(_lum(V), 1e-4)
    ex = np.maximum(lum - 1, 0)
    t = np.where(lum > 1, 1 + ex / (1 + TONE * ex), lum)
    return V * (t / lum)[..., None]


def _fit(target, cols, mode):
    """Paint `target` with one ramp colour per pixel and an alpha: multiply wants
    1 - a(1 - T) = target (target = per-channel factor), add wants a*T = target (0..1)."""
    # the light keeps its true colour (snapping it to the ramps made patches where the hue jumped)
    out = np.zeros(target.shape[:2] + (4,), np.uint8)
    if mode == 'mul':
        out[..., :3] = np.clip(np.round(target * 85) * 3, 0, 255)
        out[..., 3] = 255
        return out
    a = target.max(-1)
    aq = np.ceil(np.clip(a, 0, 1) * 64) / 64
    col = target / np.maximum(aq, 1e-4)[..., None]
    out[..., :3] = np.where(aq[..., None] > 0, np.clip(np.round(col * 32) * 8, 0, 255), 0)
    out[..., 3] = np.round(aq * 255)
    out[a < 0.006] = 0
    return out


def _relief(geo, img0):
    """The painted relief as facings: what is painted lighter stands out, mortar and gaps lie deep.
    Bricks, stones, boards and the things on the table then catch a light on the side toward it."""
    l = _lum(img0 / 255.0)
    l = l / (ndimage.gaussian_filter(l, 9) + 0.10)              # relative to its surroundings, so dark wood counts too
    h = ndimage.gaussian_filter(l, 0.8) * 0.55 + ndimage.gaussian_filter(l, 1.9) * 1.1
    gy, gx = np.gradient(h)
    edge = np.zeros((H, W), bool)                               # no relief across the outline between two things
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        edge |= np.roll(geo.own, (dy, dx), (0, 1)) != geo.own
    k = RELIEF * np.where(edge, 0.25, 1.0) * ((geo.kind > 0) & (geo.kind != 8))
    g = np.stack([-gx * k * 2.6, -gy * k * 2.6, np.zeros_like(gx)], -1)
    top = (geo.kind == 4) | (geo.kind == 5)                     # lying surfaces: down the picture is toward the camera
    g[top] = np.stack([g[top][:, 0], np.zeros(top.sum()), g[top][:, 1] * -1], -1) * 0.7
    n = geo.N + np.clip(g, -0.9, 0.9)
    geo.N = (n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)).astype(np.float32)


def _bloom(img0, geo, wins, flick):
    """Glare: the air and the eye spread a little of every bright thing around it."""
    lum = _lum(img0 / 255.0)
    src = np.zeros((H, W, 3), np.float32)
    src[geo.emit] = (img0[geo.emit] / 255.0) * np.clip((lum[geo.emit] - 0.38) * 2.2, 0, 1)[:, None]
    g = np.zeros((H, W), bool)
    for w in wins:
        g |= w['glass'] & (geo.own == -1)
    def spread(a, sig):
        return sum(ndimage.gaussian_filter(a, (q, q, 0)) * k for q, k in sig)
    warm = spread(src, ((2.2, 0.25), (7, 0.5), (22, 0.95), (55, 1.1)))
    day = spread(g[..., None] * (img0 / 255.0 * 0.6 + 0.4 * np.array([0.80, 0.92, 1.0])), ((3, 0.07), (14, 0.10), (40, 0.13)))
    return warm.astype(np.float32), day.astype(np.float32) * (geo.kind != 0)[..., None]


# ---------------------------------------------------------------- the light field
def _field(pack, geo, img0, wins, lights):
    """Static and per-frame light: returns (V_static (H,W,3), [V_frame...], sun pool, extras)."""
    kind = geo.kind
    rec = (kind > 0) & ~geo.emit
    comp = {}
    ao = _ao(geo, pack)
    Vs = np.zeros((H, W, 3), np.float32)
    Vs[:] = AMBIENT * AMB_LEVEL
    up = np.clip(-geo.N[..., 1], -1, 1)                       # tops see the bright room, undersides the dark floor
    Vs *= (1 + 0.30 * up + 0.12 * np.clip(-geo.N[..., 2], 0, 1))[..., None]
    Vs[:, 2 * SW:3 * SW] *= np.array([1.34, 1.24, 1.08], np.float32)      # the bell room has only a small window: more comes in from next door
    Vs[:, :SW] *= AMB_ROOM1                  # the cook room has no window: the fire carries it
    Vs *= ao[..., None]
    sunpool = np.zeros((H, W), np.float32)
    rooms = [slice(r * SW, (r + 1) * SW) for r in range(4)]
    # the windows: sky (area light) and sun
    for win in wins:
        r = win['room']
        sl = rooms[r]
        m = np.zeros((H, W), bool)
        m[:, sl] = rec[:, sl] & (kind[:, sl] != 8)
        ys, xs = np.nonzero(m)
        pts, wgt = _window_samples(win, 5)
        # the glass faces the camera; the sky lies above, so more of it goes down than up, and the
        # reveals scatter a little onto the wall round the opening
        lobe = lambda ox, oy, oz: np.maximum(np.clip(-oz, 0, 1) * (0.35 + 0.65 * np.clip(oy + 0.4, 0, 1)), 0.1)
        E = _irradiance(geo, ys, xs, pts, wgt * SKY_POWER * len(pts) / math.pi, lobe=lobe, r0=30, wrap=0.35)
        vis_pts = pts[np.linspace(0, len(pts) - 1, 14).astype(int)]
        vis = np.zeros(len(ys), np.float32)
        for P in vis_pts:
            vis += _blocked(geo, ys, xs, P)
        E *= 1 - 0.85 * vis / len(vis_pts)
        Vs[ys, xs] += E[:, None] * SKY / _lum(SKY[None])[0]
        comp.setdefault('sky', np.zeros((H, W), np.float32))[ys, xs] = E
            # the sun
        sx, sy = SUN[r]
        sun = np.array([sx, sy, -1.0], np.float32)
        jit = [(0, 0), (0.012, 0.01), (-0.012, -0.01), (0.012, -0.01), (-0.012, 0.01)]
        S = _sun_through(geo, win, sun, ys, xs, jit)
        hit = S > 0
        if hit.any():
            hy, hx = ys[hit], xs[hit]
            bl = np.zeros(hit.sum(), np.float32)
            for (jx, jy) in jit[:3]:
                bl += _blocked(geo, hy, hx, None, sun=np.array([sx + jx, sy + jy, -1.0], np.float32))
            S[hit] *= 1 - bl / 3
        Nr = geo.N[ys, xs]
        L = -sun / np.linalg.norm(sun)
        ndl = np.clip(Nr @ L, 0, 1)
        sunpool[ys, xs] = S * ndl
    # cloth hanging beside the glass lets the day through: it glows from behind, strongest at the opening
    hang = np.isin(geo.own, [k for k, q in enumerate(pack.props) if 'curtain' in q['name'] and 'rod' not in q['name']])
    for win in wins:
        d = ndimage.distance_transform_edt(~(win['glass'] & (geo.own == -1)))
        thru = hang * np.exp(-d / 20.0) * 0.55 * (np.arange(W)[None] // SW == win['room'])
        Vs += thru[..., None] * (SUNLIGHT * 0.6 + SKY * 0.4) / _lum((SUNLIGHT * 0.6 + SKY * 0.4)[None])[0]
    Vs += (sunpool * SUN_POWER)[..., None] * SUNLIGHT / _lum(SUNLIGHT[None])[0]
    # warm bounce off the sunlit pools (they light what stands round them)
    pool_alb = sunpool[..., None] * img0 / 255.0
    bounce = ndimage.gaussian_filter(pool_alb, (22, 22, 0)) * BOUNCE_GAIN
    bounce = _lum(bounce)[..., None] * BOUNCE / _lum(BOUNCE[None])[0]
    Vs += bounce * rec[..., None]
    comp['bounce'] = _lum(bounce)
    # the lanterns, steady; the furnace and the candles flicker
    flick = _flicker(pack)
    steady = np.zeros((H, W, 3), np.float32)
    k0 = 2.55
    zz = Z0 / k0
    glow = np.array([[(141 - 320) / 1.84 + dx, Y_FLOOR - 12, zz + dz] for dx in (-60, -20, 20, 60) for dz in (-14, 14)], np.float32)
    spill = np.array([[HALF - 6, y, z] for y in (-70, -35, 0) for z in (Z0 / 1.25, Z0 / 1.6, Z0 / 2.1)], np.float32)
    lights = lights + [
        dict(name='fire_glow', kind='glow', room=1, samples=glow, colour=FIRELIGHT * 0.7 + _c('copper', 3) * 0.3, power=GLOW_POWER),
        dict(name='day_spill', kind='spill', room=1, samples=spill, colour=SKY * 0.6 + SUNLIGHT * 0.4, power=SPILL_POWER)]
    flickering = []
    for Lt in lights:
        sl = rooms[Lt['room'] - 1]
        m = np.zeros((H, W), bool)
        m[:, sl] = rec[:, sl] & (kind[:, sl] != 8)
        ys, xs = np.nonzero(m)
        lobe = None
        if Lt['kind'] == 'fire':                 # out of the mouth, toward the room
            lobe = lambda ox, oy, oz: 0.35 + 0.65 * np.clip(-oz * 1.2 + 0.3, 0, 1)
        elif Lt['kind'] == 'lantern':            # the caps keep the light off the beam above
            lobe = lambda ox, oy, oz: 1 - 0.65 * np.clip(-oy, 0, 1) ** 2
        E = _irradiance(geo, ys, xs, Lt['samples'], Lt['power'], lobe=lobe,
                        r0=dict(fire=60, lantern=26, candle=9, glow=34, spill=70)[Lt['kind']],
                        wrap=dict(fire=0.3, lantern=0.3, candle=0.35, glow=0.12, spill=0.15)[Lt['kind']])
        if Lt['kind'] == 'fire':
            # the furnace's own face only catches the glow round the rim of the mouth
            face = (geo.own[ys, xs] == -3) & (xs < 262) & (geo.kind[ys, xs] == 6)
            mouth = geo.emit & (geo.xx < 262)
            rimd = ndimage.distance_transform_edt(~mouth)
            E[face] = FIRE_FACE * np.exp(-rimd[ys[face], xs[face]] / 7.0)
        # shadows: a handful of the samples
        smp = Lt['samples'][np.linspace(0, len(Lt['samples']) - 1, min(8, len(Lt['samples']))).astype(int)]
        vis = np.zeros(len(ys), np.float32)
        near = E > 0.01
        for P in smp:
            vis[near] += _blocked(geo, ys[near], xs[near], P, skip={Lt['name']} | {k for k, v in EMITTERS.items()
                                                                          if v == ('fire' if Lt['kind'] == 'glow' else Lt['kind'])})
        E *= 1 - 0.9 * vis / len(smp)
        field = np.zeros((H, W, 3), np.float32)
        field[ys, xs] = E[:, None] * Lt['colour'] / _lum(Lt['colour'][None])[0]
        comp[Lt['name']] = _lum(field)
        if Lt['kind'] in ('lantern', 'spill'):
            steady += field
        else:
            flickering.append((field, flick['fire'] if Lt['kind'] in ('fire', 'glow') else flick.get(Lt['name'], np.ones(FRAMES))))
    Vs += steady
    # light thrown back off everything lit, in the colour of what it bounced off
    alb = img0 / 255.0 * rec[..., None]

    def gi(field):
        return ndimage.gaussian_filter(_lum(field)[..., None] * alb, (GI_SIGMA, GI_SIGMA, 0)) * GI_GAIN * rec[..., None]
    Vs = Vs + gi(np.maximum(Vs - AMBIENT * AMB_LEVEL, 0))
    flickering = [(field + gi(field), fl) for field, fl in flickering]
    frames = []
    for f in range(FRAMES):
        V = Vs.copy()
        for field, fl in flickering:
            V += field * fl[f]
        frames.append(V)
    Vlo = Vs.copy()
    for field, fl in flickering:
        Vlo += field * fl.min()
    cast = _cast_shadows(geo, pack, lights, wins)
    Vlo = Vlo * (1 - cast)[..., None]
    frames = [V * (1 - cast)[..., None] for V in frames]
    comp['flick'] = flick
    comp['ao'] = ao
    comp['cast'] = cast
    return Vlo, frames, sunpool, comp


# ---------------------------------------------------------------- shafts, dust, rims
def _shafts(geo, wins):
    """Sunbeams hanging in the air between each window and where it lands: per pixel the length
    of beam in front of whatever is seen there. Returns the beam field and the mote spawn points."""
    total = np.zeros((H, W), np.float32)
    spawn = []
    for win in wins:
        acc = np.zeros((H, W), np.float32)
        r = win['room']
        sx, sy = SUN[r]
        d = np.array([sx, sy, -1.0], np.float32)
        ys, xs = np.nonzero(win['glass'][::2, ::2])
        ys, xs = ys * 2 + 1.0, xs * 2 + 1.0
        vx = r * SW + SW / 2
        P = np.stack([(xs - vx) / K_GLASS, (ys - EYE) / K_GLASS, np.full(len(xs), Z0 / K_GLASS)], -1)
        # dust hangs unevenly, so the light gathers into separate shafts
        u = P[:, 0] * 0.95 - P[:, 1] * sx * 2.0
        dens = 0.15 + 0.85 * np.clip(np.sin(u * 0.11 + r) * 0.6 + np.sin(u * 0.047 + 2 * r) * 0.5 + 0.25, 0, 1) ** 1.5
        alive = np.ones(len(P), bool)
        for t in np.arange(4, 420, 3.0):
            Q = P + t * d
            k = Z0 / Q[:, 2]
            px = np.floor(vx + Q[:, 0] * k).astype(np.int64)
            py = np.floor(EYE + Q[:, 1] * k).astype(np.int64)
            ok = alive & (px >= r * SW) & (px < (r + 1) * SW) & (py >= 0) & (py < H) & (np.abs(Q[:, 0]) < HALF)
            # the beam stops where it meets a surface
            zs = np.where(ok, geo.Z[np.clip(py, 0, H - 1), np.clip(px, 0, W - 1)], np.inf)
            ys_ = np.where(ok, geo.Y[np.clip(py, 0, H - 1), np.clip(px, 0, W - 1)], 0)
            kd = geo.kind[np.clip(py, 0, H - 1), np.clip(px, 0, W - 1)]
            land = ok & (np.abs(zs - Q[:, 2]) < 6) & ((kd == 4) | (kd == 5)) & (Q[:, 1] > ys_ - 4)
            land |= Q[:, 1] > Y_FLOOR
            alive &= ~land
            ok &= alive & (Q[:, 2] < zs - 1)
            fade = math.exp(-t / 260.0)
            np.add.at(acc, (py[ok], px[ok]), fade * dens[ok])
            if t % 24 < 3:
                sel = np.nonzero(ok)[0][::7]
                spawn += [(px[i], py[i], r) for i in sel]
        acc = ndimage.gaussian_filter(acc, 1.0)
        if acc.max() > 0:                        # each window's beams on their own scale
            total += acc / np.percentile(acc[acc > 0], 98) * BEAM_ROOM.get(r, 1.0)
    return total, spawn


def _motes(spawn, beam, f, rng_seed=31):
    """Dust turning in the beams: each mote drifts and catches the light, appearing and fading
    within the loop so it closes seamlessly. Returns (H, W) additive strength."""
    rng = np.random.RandomState(rng_seed)
    out = np.zeros((H, W), np.float32)
    if not spawn:
        return out
    sp = np.array(spawn, np.float32)
    n = min(len(sp), MOTES)
    pick = sp[rng.choice(len(sp), n, replace=False)]
    ph = rng.uniform(0, 1, n)
    dx, dy = rng.uniform(-6, 6, n), rng.uniform(-2, 7, n)
    big = rng.uniform(0, 1, n) < 0.18
    for j in range(n):
        u = (f / FRAMES + ph[j]) % 1.0
        life = math.sin(math.pi * u) ** 1.5
        x = int(round(pick[j, 0] + dx[j] * u + 1.5 * math.sin(2 * math.pi * (u * 2 + ph[j]))))
        y = int(round(pick[j, 1] + dy[j] * u))
        if 0 <= x < W and 0 <= y < H and beam[y, x] > 0.25:
            v = life * min(1.0, 0.3 + beam[y, x])
            out[y, x] = max(out[y, x], v)
            if big[j] and life > 0.6:
                for (ax, ay) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if 0 <= x + ax < W and 0 <= y + ay < H:
                        out[y + ay, x + ax] = max(out[y + ay, x + ax], v * 0.45)
    return out


def _cast_shadows(geo, pack, lights, wins):
    """The shadow each standing prop lays on the surface under it, stretched away from its room's
    key light (the window, or the furnace in the cook room): its silhouette laid down slice by
    slice, each slice further out, fainter and more blurred, so the shadow is crisp at the foot
    and soft at its far end. Returns (H, W) darkness 0..1."""
    key = {}
    for w in wins:
        ys, xs = np.nonzero(w['glass'])
        key[w['room'] + 1] = (float(xs.mean()), float(ys.mean()), CAST_WINDOW)
    for Lt in lights:
        if Lt['kind'] == 'fire':
            key[Lt['room']] = (Lt['screen'][0], Lt['screen'][1], CAST_FIRE)
    out = np.zeros((H, W), np.float32)
    for c in geo.cards:
        if c['name'] in EMITTERS or c['name'] in FLAT or c['layer'] not in ('floor', 'counter'):
            continue
        if c['room'] not in key:
            continue
        p = pack.props[c['i']]
        a = c['mask']
        rows = np.nonzero(a.any(1))[0]
        if len(rows) < 3:
            continue
        lx, ly, length = key[c['room']]
        cols = np.nonzero(a[rows[-1] - min(3, len(rows) - 1):rows[-1] + 1].any(0))[0]
        bx, by = p['x'] + cols.mean(), c['yb']
        dx, dy = bx - lx, by - ly
        n = math.hypot(dx, dy) + 1e-6
        sx, sy = dx / n * length, dy / n * length * 0.42          # the ground recedes: its depth is foreshortened
        hgt = rows[-1] + 1 - rows[0]
        pad = int(hgt * (1 + length)) + 12
        acc = np.zeros((a.shape[0] + 2 * pad, a.shape[1] + 2 * pad), np.float32)
        step = 3
        for h0 in range(0, hgt, step):
            sl = np.zeros_like(a)
            r1 = rows[-1] + 1 - h0
            sl[max(0, r1 - step):r1] = a[max(0, r1 - step):r1]
            if not sl.any():
                continue
            hm = h0 + step / 2
            ox, oy = int(round(hm * sx)), int(round(hm * sy + hm))   # lay the slice down onto the ground
            t = hm / max(hgt, 1)
            layer = np.zeros_like(acc)
            layer[pad + oy:pad + oy + a.shape[0], pad + ox:pad + ox + a.shape[1]] = sl
            # widen it into a footprint (the thing has depth) and soften it with distance from the foot
            layer = ndimage.grey_dilation(layer, size=(2, 1))
            sig = 0.6 + hm * length * 0.09
            layer = ndimage.gaussian_filter(layer, sig) * (1 - 0.55 * t)
            acc = np.maximum(acc, layer)
        acc = np.clip(acc * 1.25, 0, 1)
        y0, x0 = p['y'] - pad, p['x'] - pad
        ys, xs = np.nonzero(acc > 0.02)
        Y, X = ys + y0, xs + x0
        ok = (Y >= 0) & (Y < H) & (X >= 0) & (X < W)
        ys, xs, Y, X = ys[ok], xs[ok], Y[ok], X[ok]
        own = geo.own[Y, X]
        kd = geo.kind[Y, X]
        # it falls on the surface under the prop (and, from the low fire, up the wall behind)
        recv = ((own == -2) | (own == -3)) & ((kd == 4) | (kd == 5) | ((kd == 1) & (c['room'] == 1)))
        flat = np.isin(own, [k for k, p2 in enumerate(pack.props) if p2['name'] in FLAT])
        recv |= flat | ((own >= 0) & (own != c['i']) & (geo.Z[Y, X] > c['Z'] + 2) & (geo.kind[Y, X] == 7))
        recv &= Y >= by - hgt * 0.7 * (c['room'] == 1) - 3
        v = acc[ys, xs] * recv * CAST_STRENGTH
        out[Y, X] = np.maximum(out[Y, X], v)
    return out



def _rims(geo, pack, lights, wins, sunpool, own):
    """A one-pixel rim on the edge of each prop that faces a light, or that stands against the bright
    window behind it. Returns (H, W, 3) additive colour (0..1)."""
    rim = np.zeros((H, W, 3), np.float32)
    solid = own >= 0
    glass = np.zeros((H, W), bool)
    for w in wins:
        glass |= w['glass'] & (own == -1)
    for c in geo.cards:
        if c['name'] in EMITTERS or c['name'] in FLAT:
            continue
        m = own == c['i']
        if not m.any():
            continue
        edge = m & ~ndimage.binary_erosion(m)
        ys, xs = np.nonzero(edge)
        nx, ny = geo.N[ys, xs, 0], geo.N[ys, xs, 1]
        nl = np.hypot(nx, ny) + 1e-6
        nx, ny = nx / nl, ny / nl
        for Lt in lights:
            if Lt['room'] != c['room']:
                continue
            lx, ly = Lt['screen']
            dx, dy = lx - xs, ly - ys
            d = np.hypot(dx, dy) + 1e-6
            facing = (nx * dx + ny * dy) / d
            reach = dict(fire=260, lantern=120, candle=55)[Lt['kind']]
            s = np.clip(facing - 0.35, 0, 1) * np.clip(1 - d / reach, 0, 1) ** 1.5
            s *= dict(fire=0.8, lantern=0.55, candle=0.6)[Lt['kind']]
            rim[ys, xs] += s[:, None] * Lt['colour'] / 255.0
        # backlit by the window: the outline next to the glass, and anything the sun reaches
        g = ndimage.binary_dilation(glass, iterations=2)
        back = g[ys, xs] & (ny < 0.6)
        rim[ys[back], xs[back]] += 0.22 * SUNLIGHT / 255.0
        sp = sunpool[ys, xs] > 0.2
        rim[ys[sp], xs[sp]] += 0.25 * SUNLIGHT / 255.0
    rim *= solid[..., None]
    return np.clip(rim, 0, 1)


def _glass_sheen(wins, own):
    """Two faint diagonal bands of sky reflected in each pane, brighter toward the top."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    g = np.zeros((H, W), bool)
    for w in wins:
        g |= w['glass'] & (own == -1)
    d = xx + yy * 0.9
    band = (np.abs((d % 150) - 40) < 8) * 1.0 + (np.abs((d % 150) - 62) < 3) * 0.6
    top = np.clip(1.2 - (yy - 60) / 160.0, 0.35, 1.0)
    return band * top * g * 0.11


# ---------------------------------------------------------------- the colour grade
def _grade_fn(room_id):
    """Warm highlights, cool shadows, a gentle S, per room."""
    P = {1: dict(warm=0.055, cool=0.05, sat=1.06, con=0.14),
         2: dict(warm=0.04, cool=0.045, sat=1.04, con=0.09),
         3: dict(warm=0.04, cool=0.05, sat=1.04, con=0.09),
         4: dict(warm=0.045, cool=0.065, sat=1.03, con=0.10)}[room_id]

    def fn(rgb):
        lum = _lum(rgb)[..., None]
        out = lum + (rgb - lum) * P['sat']
        out = out + P['con'] * (out - 0.5) * (1 - np.abs(2 * out - 1)) * 2
        sh = np.clip(1 - lum / 0.45, 0, 1) ** 1.5
        hi = np.clip((lum - 0.45) / 0.55, 0, 1) ** 1.2
        out = out + sh * P['cool'] * np.array([-0.55, -0.15, 1.0], np.float32) \
            + hi * P['warm'] * np.array([1.0, 0.35, -0.75], np.float32)
        return np.clip(out, 0, 1)
    return fn


def _lut(fn):
    """A 256x16 strip: 16 slices of blue, each 16x16 with red across and green down."""
    v = np.linspace(0, 1, 16, dtype=np.float32)
    b, g, r = np.meshgrid(v, v, v, indexing='ij')           # [b, g, r]
    rgb = np.stack([r, g, b], -1)
    out = fn(rgb)                                            # (16b, 16g, 16r, 3)
    strip = out.transpose(1, 0, 2, 3).reshape(16, 256, 3)    # rows = g, columns = b*16 + r
    return np.clip(strip * 255 + 0.5, 0, 255).astype(np.uint8)


def _apply_lut(img, strip):
    """Trilinear lookup, as a shader would do it (img float 0..255)."""
    lut = strip.astype(np.float32).reshape(16, 16, 16, 3).transpose(1, 0, 2, 3)   # [b, g, r]
    c = np.clip(img / 255.0, 0, 1) * 15
    i0 = np.floor(c).astype(int)
    i1 = np.minimum(i0 + 1, 15)
    f = c - i0
    out = 0
    for br in (0, 1):
        for bg in (0, 1):
            for bb in (0, 1):
                ir = i1[..., 0] if br else i0[..., 0]
                ig = i1[..., 1] if bg else i0[..., 1]
                ib = i1[..., 2] if bb else i0[..., 2]
                w = (f[..., 0] if br else 1 - f[..., 0]) * (f[..., 1] if bg else 1 - f[..., 1]) * \
                    (f[..., 2] if bb else 1 - f[..., 2])
                out = out + lut[ib, ig, ir] * w[..., None]
    return out


# ---------------------------------------------------------------- applying the layers (as an engine would)
def apply_layers(img, shadow, light, luts=None):
    """img float RGB 0..255 -> lit frame: multiply, add, then each room's grade."""
    s = shadow.astype(np.float32) / 255.0
    out = img * (1 - s[..., 3:4] + s[..., 3:4] * s[..., :3])
    lgt = light.astype(np.float32) / 255.0
    out = out + lgt[..., :3] * 255.0 * lgt[..., 3:4]
    out = np.clip(out, 0, 255)
    if luts is not None:
        for r in range(4):
            sl = slice(r * SW, (r + 1) * SW)
            out[:, sl] = _apply_lut(out[:, sl], luts[r])
    return out


def _old_light(img, frame):
    al = frame[..., 3:4].astype(np.float32) / 255.0
    return img * (1 - al) + frame[..., :3].astype(np.float32) * al


# ---------------------------------------------------------------- the build
def _layers(pack):
    img0, own = pack.compose(0, owners=True)
    geo = Geo(pack, own)
    _relief(geo, img0)
    wins = _open_masks(pack)
    lights = _lights(pack, geo)
    Vlo, Vf, sunpool, extra = _field(pack, geo, img0, wins, lights)
    rec = ((geo.kind > 0) & ~geo.emit)[..., None]
    fg = (geo.kind == 8)[..., None]
    Vlo = np.where(fg, AMBIENT * 0.34, Vlo)
    Bq_lo = _quant(_tonemap(Vlo))
    S = np.minimum(Bq_lo, 1.0)
    S = np.where(rec, S, 1.0)
    shadow = _fit(S, SHADOW_TINTS, 'mul')
    beam, spawn = _shafts(geo, wins)
    beam_n = np.clip(beam, 0, 1) * (geo.kind > 0) * ~geo.emit
    beam_b = _bands(ndimage.gaussian_filter(beam_n, 1.6), 0.05) * BEAM_GAIN
    rims = _rims(geo, pack, lights, wins, sunpool, own)
    rims = _bands(np.clip(_lum(rims), 0, 1), 0.12)[..., None] * rims / np.maximum(_lum(rims), 1e-4)[..., None]
    sheen = _glass_sheen(wins, own)
    glare, day = _bloom(img0, geo, wins, None)
    alb = img0 / 255.0
    alb_soft = ndimage.uniform_filter(alb, (5, 5, 1))      # what moves gets the light of its neighbourhood
    dyn = np.zeros((H, W), bool)
    for c in geo.cards:
        if (pack.props[c['i']].get('frames') or 1) > 1:
            dyn |= own == c['i']
    light_frames = []
    for f in range(FRAMES):
        V = np.where(fg, AMBIENT * 0.34, Vf[f])
        ex = np.maximum(_quant(_tonemap(V)) - S, 0) * rec
        tgt = np.where(dyn[..., None], alb_soft, alb) * ex * ADD_GAIN
        tgt = tgt + beam_b[..., None] * BEAMLIGHT / 255.0 * (geo.kind != 8)[..., None]
        mo = _motes(spawn, beam_n, f)
        tgt = tgt + _bands(mo, 0.25)[..., None] * MOTE_GAIN * _c('paper', 4) / 255.0
        tgt = tgt + glare * float(extra['flick']['fire'][f]) + day
        tgt = tgt + rims + sheen[..., None] * np.array([0.92, 0.96, 1.0], np.float32)
        base = alb * S                                     # a bright spot rolls off softly, it does not burn to flat yellow
        room_ = np.maximum(1 - base, 0.02)
        tgt = np.where(rec | fg, room_ * (1 - np.exp(-np.maximum(tgt, 0) / room_)), tgt)
        light_frames.append(_fit(np.clip(tgt, 0, 1), LIGHT_COLS, 'add'))
    luts = [_lut(_grade_fn(r + 1)) for r in range(4)]
    return dict(img0=img0, own=own, geo=geo, shadow=shadow, light=light_frames, luts=luts, lights=lights,
                wins=wins, sunpool=sunpool, extra=extra, beam=beam_n, Vlo=Vlo, S=S)


def _save(arr, out, name):
    path = os.path.join(out, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(arr).save(path, optimize=True)
    return name


def _u8(a):
    return np.clip(a + 0.5, 0, 255).astype(np.uint8)


def _previews(pack, L, out, gifs=True):
    names = {1: 'cook', 2: 'seating', 3: 'ritual', 4: 'bedroom'}
    before = _old_light(L['img0'], pack.old_light[0])
    after = apply_layers(L['img0'], L['shadow'], L['light'][0], L['luts'])
    flat = L['img0']
    for r in range(4):
        sl = slice(r * SW, (r + 1) * SW)
        pair = np.concatenate([before[:, sl], np.full((H, 4, 3), 20.0), after[:, sl]], 1)
        im = Image.fromarray(_u8(pair)).resize(((SW * 2 + 4) * 3, H * 3), Image.NEAREST)
        im.save(os.path.join(out, 'preview', f'room{r + 1}_{names[r + 1]}_before_after_3x.png'), optimize=True)
        Image.fromarray(_u8(after[:, sl])).resize((SW * 3, H * 3), Image.NEAREST).save(
            os.path.join(out, 'preview', f'room{r + 1}_{names[r + 1]}_lit_3x.png'), optimize=True)
    # contact sheet: per room - before, shadow layer, light layer, after
    sh = L['shadow'].astype(np.float32) / 255
    sh_vis = 255 * (1 - sh[..., 3:4] + sh[..., 3:4] * sh[..., :3]) * np.ones(3)
    lg = L['light'][0].astype(np.float32) / 255
    lg_vis = np.clip(24 + lg[..., :3] * 255 * lg[..., 3:4] * 1.6, 0, 255)
    rows = []
    for r in range(4):
        sl = slice(r * SW, (r + 1) * SW)
        tiles = [before[:, sl], sh_vis[:, sl], lg_vis[:, sl], after[:, sl]]
        row = []
        for t in tiles:
            row += [t, np.full((H, 4, 3), 12.0)]
        rows += [np.concatenate(row[:-1], 1), np.full((4, SW * 4 + 12, 3), 12.0)]
    sheet = np.concatenate(rows[:-1], 0)
    Image.fromarray(_u8(sheet)).save(os.path.join(out, 'preview', 'contact_sheet.png'), optimize=True)
    Image.fromarray(_u8(np.concatenate([flat, after], 0))).save(os.path.join(out, 'preview', 'panorama_flat_vs_lit.png'),
                                                                optimize=True)
    if not gifs:
        return
    per_room = [[] for _ in range(4)]
    for f in range(FRAMES * 2):                   # two loops of the light, the props animating under it
        lit = apply_layers(pack.compose(f / FPS), L['shadow'], L['light'][f % FRAMES], L['luts'])
        for r in range(4):
            per_room[r].append(Image.fromarray(_u8(lit[:, r * SW:(r + 1) * SW])).resize((SW * 2, H * 2),
                                                                                       Image.NEAREST))
    for r, ims in enumerate(per_room):
        big = Image.new('RGB', (SW * 2, H * 2 * len(ims)))
        for i, im in enumerate(ims):
            big.paste(im, (0, i * H * 2))
        pal = big.quantize(colors=255, method=Image.MEDIANCUT, dither=Image.NONE)
        frames = [im.quantize(palette=pal, dither=Image.NONE) for im in ims]
        frames[0].save(os.path.join(out, 'preview', f'room{r + 1}_{names[r + 1]}_light.gif'), save_all=True,
                       append_images=frames[1:], duration=int(1000 / FPS), loop=0, optimize=False)


def _json(pack, L, files, out):
    lights = []
    for Lt in L['lights']:
        lights.append(dict(name=Lt['name'], kind=Lt['kind'], room=Lt['room'], x=round(Lt['screen'][0], 1),
                           y=round(Lt['screen'][1], 1), depth_k=round(Lt['k'], 3),
                           colour='#%02x%02x%02x' % tuple(int(v) for v in Lt['colour']),
                           flickers=Lt['kind'] in ('fire', 'candle'), baked=True,
                           reach_px=dict(fire=260, lantern=120, candle=55)[Lt['kind']]))
    placed = {Lt['name'] for Lt in L['lights']}
    for p in pack.all_props:                      # lights that are not placed by default: add them yourself
        kind = EMITTERS.get(p['name'])
        if kind in ('lantern', 'candle') and p['name'] not in placed:
            col = LANTERN.get(p['name'], CANDLE) if kind == 'lantern' else CANDLE
            lights.append(dict(name=p['name'], kind=kind, room=p.get('room'), x=p['x'] + p['w'] / 2,
                               y=p['y'] + (p['h'] * 0.45 if kind == 'lantern' else 4), baked=False,
                               colour='#%02x%02x%02x' % tuple(int(v) for v in col), flickers=kind == 'candle',
                               reach_px=dict(lantern=120, candle=55)[kind],
                               note='not placed by default, so not in the layers: draw a soft additive glow '
                                    'here if you place it'))
    doc = dict(
        name='Teahouse lighting', version=1, native_resolution=[W, H], tile=[SW, H],
        note='Overlay layers that light the four rooms: draw them over the finished room (after 30_foreground), '
             'in place of layers/room/40_light_overlay. Then grade each room with its LUT. Paths are relative '
             'to this file. Rebuild with generator/room_light.py (rebuild / build_lighting).',
        draw_order=['... the room as in scene.json draw_order, up to 30_foreground',
                    '50_shadow_multiply', '60_light_add', 'grade (per room LUT, full-screen post pass)'],
        layers=[
            dict(name='50_shadow_multiply', file=files['shadow'], frames=1, parallax=1.0, blend='multiply',
                 formula='out.rgb = dst.rgb * (1 - a + a * src.rgb)',
                 gl='premultiply src.rgb by a, then glBlendFunc(GL_DST_COLOR, GL_ONE_MINUS_SRC_ALPHA)',
                 engines=dict(godot='CanvasItemMaterial blend_mode = MUL on a premultiplied texture, or a shader: '
                                    'COLOR.rgb = mix(vec3(1.0), tex.rgb, tex.a)',
                              phaser_pixi='blendMode MULTIPLY (premultiplied alpha)',
                              unity='Blend DstColor OneMinusSrcAlpha with premultiplied src'),
                 what='ambient occlusion in the creases, under the counter overhang, table, desk, shelves and '
                      'bed; soft shadows of every placed prop, cast away from each light and softer as they '
                      'reach; the far side of each room deeper and blue-violet, warm near the fire'),
            dict(name='60_light_add', file=files['light0'], sheet=files['light_sheet'], frames=FRAMES, fps=FPS,
                 sheet_layout='frames stacked top to bottom', parallax=1.0, blend='add',
                 formula='out.rgb = dst.rgb + src.rgb * a',
                 gl='glBlendFunc(GL_SRC_ALPHA, GL_ONE)',
                 engines=dict(godot='CanvasItemMaterial blend_mode = ADD', phaser_pixi='blendMode ADD',
                              unity='Blend SrcAlpha One'),
                 what='sun pools through each window (mullions as bars), sun shafts with dust, warm bounce, '
                      'the furnace, lanterns and candle (inverse-square falloff, flickering in step with the '
                      'fire sprite: 12 frames at 10 fps = its loop), rims on props facing a light or the window, '
                      'a faint sheen on the glass'),
        ],
        grade=dict(files=files['luts'], per_room=True, size=[256, 16],
                   layout='16 slices of blue left to right (slice = round(b*15)); in each 16x16 slice red runs '
                          'left to right and green top to bottom. Sample with trilinear filtering: '
                          'u = (floor(b*15)*16 + r*15 + 0.5)/256, v = (g*15 + 0.5)/16, lerp two blue slices',
                   what='warm highlights, cool shadows and a gentle S curve, a little stronger in the cook room '
                        '(firelight) and the bedroom (cool shadows); apply it to the whole frame of the room on '
                        'screen, last. When the camera spans two rooms, blend the two LUTs by screen x'),
        lights=lights,
        sun=dict((str(k + 1), dict(dx=v[0], dy=v[1], dz=-1)) for k, v in SUN.items()),
        alpha='straight (not premultiplied) PNG alpha in both layers',
        frame_sync='frame f of 60_light_add goes with frame f of the furnace_fire sprite (both 12 frames at 10 fps): '
                   'start them together and the firelight breathes with the flames',
        dynamic_props='The layers are baked for the default placements in scene.json. A prop you drag keeps '
                      'its own small contact shadow; the lights list above gives the position, colour and '
                      'reach of each light if you want a dynamic light for a moved lantern or candle.',
        palette_note='every rgb in the layers is a colour of the pack palette (pixel.RAMPS); only alpha varies',
        seasons_note='made for the base (summer) scene; the seasonal 40_light_overlay files still work for the '
                     'other seasons',
    )
    with open(os.path.join(out, 'lighting.json'), 'w') as fh:
        json.dump(doc, fh, indent=1)


def rebuild(room_dir=None, props=None, props_dir=None, out_dir=None, scene=None, gifs=True):
    """Light the four rooms and write the lighting set.

    With no arguments it lights the pack as it stands (scene.json, layers/room/, props/) into
    teahouse-assets/lighting/. For a remade set of rooms in the same layout, point it at them:
        rebuild(room_dir='remake/layers/room', props='remake/scene.json', props_dir='remake/props',
                out_dir='remake/lighting')
    room_dir: the 10_room_shell / 20_counter / 30_foreground PNGs; props: prop records (list or JSON
    file, scene.json format); props_dir: replaces the 'props/' at the start of each record's file
    paths; scene: the scene.json giving the outside view (and the props by default). Relative
    paths are taken from teahouse-assets/. Returns the layers as arrays."""
    out = _path(out_dir) if out_dir else OUT
    os.makedirs(os.path.join(out, 'preview'), exist_ok=True)
    pack = Pack(scene=scene, room_dir=room_dir, props=props, props_dir=props_dir)
    L = _layers(pack)
    files = dict(shadow=_save(L['shadow'], out, '50_shadow_multiply.png'),
                 light0=_save(L['light'][0], out, '60_light_add.png'),
                 light_sheet=_save(np.concatenate(L['light'], 0), out, '60_light_add_sheet.png'),
                 luts=[_save(L['luts'][r], out, f'grade_room{r + 1}.png') for r in range(4)])
    _json(pack, L, files, out)
    _previews(pack, L, out, gifs)
    return L


build_lighting = rebuild           # the same call, under the name the lead asked for


if __name__ == '__main__':
    import time
    t = time.time()
    rebuild(gifs='--quick' not in sys.argv)
    print(f'lighting written to {OUT} in {time.time() - t:.1f}s')
