"""The Ashwood Forest: a wide, slowly scrolling scene of the dead spirit-forest and the tribe's
tree-house tea shop.

The trees were purple and alive with spirits; the tribe took their wood, the spirits left, and
the trees died to ash. Mist lies low between the silver trunks, a pale sun burns through it in
shafts, glow-mites drift, and the tribe lives on: lantern light, smoke, pets on the porch, the
shop's baskets of mistberries and bundles of silence root.

Planes (each tiles every TW px and moves at its own rate against the camera; a plane can also
drift on its own, like the mist):

  sky        0     pale misty light, the sun a bright blur behind the fog (screen-fixed)
  far3/far2  .1/.2 rows of far ash trees fading into the mist
  mist_far   .14   a bank of fog between the far rows (drifts)
  mid        .4    the middle trees on their own strip of forest floor, an owl, the deer
  mist_mid   .3    fog in front of them (drifts)
  floor      .62   the forest floor: soil, moss, leaf litter, roots and the trodden path
  house      .62   the tree-house tea shop (ash_house.py), the salamander on its wall, the pets
  under      .62   ferns, mistberry bushes, silence root, flowers, fungi, stumps, logs, grass
  critters   .62   rabbits, squirrel, fox, hens, hedgehog, frog, snail
  hero       .8    the giant ash in front
  mist_low   .7    ground fog (drifts)
  front      1.0   ferns and grass close to the eye, dark against the light
  bugs       screen glow-mites, moths, fireflies

Then the light pass (wide_shader.glsl, `ashwood` look): sun shafts through the trunks, glow round
the lanterns, a soft vignette.

    python3 ash_forest.py OUT_DIR          # planes, scene.json, previews
"""
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image

import pixel
import ash_palette as AP

W, H = 640, 360
TW = 1280
N = 96
FPS = 12
SPEED = 8.0
SUN = (176, 16)
ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'ashwood_forest')
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
FLOOR_Y = 262            # far edge of the near forest floor (floor plane)
MID_FLOOR_Y = 238        # the middle trees stand on this line (mid plane)

LOOK = dict(ray_div=40, ray_gain=1.7, ray_dist=620, ray_t=214, glow_t=188, sky_glow_t=238, light=(255, 238, 210), light_k=0.42, vig=(22, 18, 32),
            vig_k=0.5, tint=(0.9, 0.9, 1.0))


def R(name):
    return np.array(pixel.RAMPS[name], np.uint8)


def tnoise(x, y, sx, sy, seed):
    """Value noise that tiles across TW (two copies a tile apart, blended across it)."""
    from grove import noise
    x = np.asarray(x, np.float64)
    w = (x % TW) / TW
    v = np.asarray(y, np.float64) / sy
    return noise(x / sx, v, seed) * (1 - w) + noise((x - TW) / sx, v, seed) * w


def tone(v, ramp, lo, hi, dith=0.5, yy=None, xx=None):
    n = hi - lo
    f = lo + np.clip(v, 0, 1) * n
    if yy is None:
        yy, xx = np.mgrid[0:v.shape[0], 0:v.shape[1]]
    idx = np.clip(np.floor(f + (BAYER[yy % 4, xx % 4] - 0.5) * dith + 0.5), lo, hi).astype(int)
    return ramp[idx]


# ---------------------------------------------------------------- sky and mist
def sky():
    """Screen-fixed: soft violet-grey overhead, pale toward the forest floor, a bright blur where the
    sun sits behind the fog."""
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.hypot((xx - SUN[0]) / 1.4, yy - SUN[1])
    v = 0.18 + 0.62 * np.clip(yy / 250.0, 0, 1) ** 0.9 + 0.55 * np.clip(1 - d / 240, 0, 1) ** 1.6
    a = np.zeros((H, W, 4), np.uint8)
    a[..., :3] = tone(v, R('mist'), 0, 6, 0.45, yy, xx)
    core = d < 14 + (BAYER[yy % 4, xx % 4] - 0.5) * 3
    a[core, :3] = R('lamp')[5]
    a[..., 3] = 255
    return a


def mist_band(yc, thick, seed, lo=3, hi=5, alpha=0.75, levels=4, ragged=0.5):
    """A drifting bank of fog across the tile: soft-edged, its density in ordered-dither steps so it
    stays pixel art. RGBA, alpha in `levels` steps."""
    yy, xx = np.mgrid[0:H, 0:TW]
    n = tnoise(xx, yy, 90, 22, seed) * 0.65 + tnoise(xx, yy, 30, 9, seed + 3) * 0.35
    prof = np.exp(-((yy - yc - (n - 0.5) * thick * ragged) / thick) ** 2)
    dens = np.clip(prof * (0.55 + 0.9 * n) - 0.12, 0, 1) * alpha
    q = np.floor(dens * levels + BAYER[yy % 4, xx % 4]) / levels
    a = np.zeros((H, TW, 4), np.uint8)
    a[..., :3] = tone(n * 0.8 + prof * 0.2, R('mist'), lo, hi, 0.6, yy, xx)
    a[..., 3] = np.clip(q * 255, 0, 255).astype(np.uint8)
    return a


# ---------------------------------------------------------------- the forest floor
def floor_line(x):
    t = 2 * math.pi * x / TW
    return FLOOR_Y + 4 * math.sin(t + 0.7) + 3 * math.sin(3 * t + 1.1) + 1.5 * math.sin(7 * t)


HOUSE_X = 330            # the tea house's stair foot in the floor plane's tile
HOUSE_BASE = 322


def path_y(x):
    """The trodden path: from the secret meadow (off to the right) past the tea house's stair."""
    t = 2 * math.pi * x / TW
    y = 326 + 10 * math.sin(t + 1.4) + 5 * math.sin(2 * t + 0.2) + 2 * math.sin(5 * t + 2.0)
    d = (x - HOUSE_X) / 90.0
    return y - (y - (HOUSE_BASE + 6)) * math.exp(-d * d)


def path_half(y):
    return 3 + (y - FLOOR_Y) * 0.1


def forest_floor(seed=4):
    """Ash-grey soil in soft swathes, moss creeping over it, drifts of fallen ashen leaves (a few still
    violet), twigs, root runners, and the packed earth of the path with its worn edges."""
    rng = random.Random(seed)
    yy, xx = np.mgrid[0:H, 0:TW]
    g = np.array([floor_line(x) for x in range(TW)])
    below = yy >= np.round(g)[None, :]
    sw = tnoise(xx, yy, 60, 20, seed) * 0.7 + tnoise(xx, yy, 16, 7, seed + 1) * 0.3
    depth = np.clip((yy - FLOOR_Y) / 98.0, 0, 1)
    v = 0.26 + 0.42 * sw + 0.12 * depth
    rgb = tone(v, R('ashsoil'), 1, 5, 0.7, yy, xx)
    # moss creeping in patches, thicker toward the back
    moss = (tnoise(xx, yy, 34, 12, seed + 5) + (BAYER[yy % 4, xx % 4] - 0.5) * 0.08) > 0.6
    mv = 0.3 + 0.5 * tnoise(xx, yy, 8, 4, seed + 6)
    rgb = np.where(moss[..., None], tone(mv, R('ashleaf'), 1, 3, 0.6, yy, xx), rgb)
    # the path
    py = np.array([path_y(x) for x in range(TW)])[None, :]
    half = 3 + (yy - FLOOR_Y) * 0.1
    dist = np.abs(yy - py) / half
    road = dist <= 1.0 - (tnoise(xx, yy, 4, 3, seed + 9) < 0.35) * (dist > 0.75)
    pv = 0.42 + 0.34 * tnoise(xx, yy, 9, 4, seed + 7) - 0.22 * (np.abs(np.abs((yy - py) / half) - 0.45) < 0.14)
    rgb = np.where(road[..., None], tone(pv, R('ashsoil'), 2, 5, 0.5, yy, xx), rgb)
    lip = road & ~np.roll(road, 1, 0)
    rgb[lip] = R('ashsoil')[6]
    under = road & ~np.roll(road, -1, 0)
    rgb[under] = R('ashsoil')[2]
    a = np.zeros((H, TW, 4), np.uint8)
    a[..., :3] = rgb
    a[..., 3] = np.where(below, 255, 0)
    # fallen leaves: little pointed shapes, lit on top, in drifts; a few violet
    leaf_shapes = [['.lL', 'dl.'], ['lL.', '.ld'], ['.l.', 'lLd', '.d.'], ['ll', 'dL'], ['lLl', '.d.']]
    for _ in range(0):
        x = rng.uniform(0, TW)
        y = rng.uniform(FLOOR_Y + 2, H)
        xi = int(x) % TW
        if y < g[xi] + 1:
            continue
        drift = tnoise(np.array([x]), np.array([y]), 50, 18, seed + 11)[0]
        if rng.random() > drift * 1.4 or abs(y - path_y(x)) < path_half(y) * 0.7:
            continue
        ramp = 'spirit' if rng.random() < 0.05 else ('ashleaf' if rng.random() < 0.8 else 'ashsoil')
        base = rng.randint(2, 4) if ramp != 'spirit' else 2
        sh = rng.choice(leaf_shapes)
        for r, row in enumerate(sh):
            for c, ch in enumerate(row):
                if ch == '.':
                    continue
                k = {'l': base + 1, 'L': base + 2, 'd': base - 1}[ch]
                ramp_cols = pixel.RAMPS[ramp]
                yy_, xx_ = int(y) + r, (xi + c) % TW
                if yy_ < H and a[yy_, xx_, 3]:
                    a[yy_, xx_, :3] = ramp_cols[min(len(ramp_cols) - 1, max(0, k))]
    # twigs and root runners
    for _ in range(90):
        x, y = rng.uniform(0, TW), rng.uniform(FLOOR_Y + 4, H - 2)
        if abs(y - path_y(x)) < path_half(y):
            continue
        ln, ang = rng.randint(4, 12), rng.uniform(-0.5, 0.5)
        for k in range(ln):
            xx_, yy_ = int(x + k * math.cos(ang)) % TW, int(y + k * math.sin(ang))
            if 0 <= yy_ < H and a[yy_, xx_, 3]:
                a[yy_, xx_, :3] = pixel.RAMPS['ash'][2 if k % 3 else 1]
                if 0 <= yy_ - 1 < H and a[yy_ - 1, xx_, 3] and rng.random() < 0.6:
                    a[yy_ - 1, xx_, :3] = pixel.RAMPS['ash'][4]
    # the rim where the floor meets the mist behind: a lit lip
    rim = below & ~np.roll(below, 1, 0)
    a[rim, :3] = R('ashleaf')[4]
    return a


def mid_floor(seed=8):
    """The strip of forest floor the middle trees stand on, already greyed by the mist."""
    yy, xx = np.mgrid[0:H, 0:TW]
    t = 2 * math.pi * xx / TW
    g = MID_FLOOR_Y + 3 * np.sin(t * 2 + 0.3) + 2 * np.sin(t * 5)
    below = yy >= g
    v = 0.3 + 0.4 * tnoise(xx, yy, 40, 10, seed)
    a = np.zeros((H, TW, 4), np.uint8)
    a[..., :3] = tone(v, R('mist'), 0, 2, 0.6, yy, xx)
    rim = below & ~np.roll(below, 1, 0)
    a[rim, :3] = R('mist')[3]
    a[..., 3] = np.where(below & (yy < FLOOR_Y + 30), 255, 0)
    return a


# ---------------------------------------------------------------- loading the parts
def load(folder, name=None):
    """A sprite written by one of the Ashwood modules: its JSON record and frames."""
    d = os.path.join(ROOT, folder)
    js = os.path.join(d, (name or os.path.basename(d)) + '.json')
    m = json.load(open(js))
    sheet = np.asarray(Image.open(os.path.join(d, m.get('sheet', (name or os.path.basename(d)) + '_sheet.png')))
                       .convert('RGBA'))
    w, h, cols = m['w'], m['h'], m.get('sheet_cols', m.get('cols', 1))
    frames = []
    for i in range(m['frames']):
        r, c = divmod(i, cols)
        frames.append(sheet[r * h:(r + 1) * h, c * w:(c + 1) * w])
    return dict(meta=m, frames=frames, w=w, h=h)


def haze(a, k, toward=None):
    """Aerial perspective: blend toward the mist colour by k (0..1), then snap to the mist/ash ramps."""
    toward = np.array(toward or pixel.RAMPS['mist'][4], np.float32)
    b = a.copy()
    b[..., :3] = np.clip(a[..., :3] * (1 - k) + toward * k + 0.5, 0, 255).astype(np.uint8)
    return b


def place(tile, spr, x, y, f=0):
    """Draw a sprite frame into a TW-wide tile at (x, y) top-left, wrapping across the tile's edge."""
    a = spr['frames'][f % len(spr['frames'])] if isinstance(spr, dict) else spr
    h, w = a.shape[:2]
    for k in (0, -TW, TW):
        x0 = int(x) + k
        if x0 + w <= 0 or x0 >= TW:
            continue
        xs0, xs1 = max(0, x0), min(TW, x0 + w)
        ys0, ys1 = max(0, int(y)), min(H, int(y) + h)
        if xs0 >= xs1 or ys0 >= ys1:
            continue
        blk = a[ys0 - int(y):ys1 - int(y), xs0 - x0:xs1 - x0]
        al = blk[..., 3:4].astype(np.float32) / 255.0
        dst = tile[ys0:ys1, xs0:xs1]
        dst[..., :3] = (dst[..., :3] * (1 - al) + blk[..., :3] * al + 0.5).astype(np.uint8)
        dst[..., 3] = np.maximum(dst[..., 3], blk[..., 3])


# ---------------------------------------------------------------- composing and the light pass
def compose(planes, order, f, cam, t=None):
    """planes[name] = dict(frames=[...], rate, drift=0, screen=False). Returns (rgb float, sky mask)."""
    t = f / FPS if t is None else t
    out = np.zeros((H, W, 3), np.float32)
    skym = np.zeros((H, W), bool)
    for name in order:
        p = planes[name]
        a = p['frames'][f % len(p['frames'])]
        if p.get('screen'):
            view = a
        else:
            ox = int(math.floor(cam * p['rate'] + t * p.get('drift', 0.0))) % TW
            view = a[:, (np.arange(W) + ox) % TW]
        al = view[..., 3:4].astype(np.float32) / 255.0
        out = out * (1 - al) + view[..., :3] * al
        cov = al[..., 0] > 0.5
        if name == 'sky':
            skym |= cov
        else:
            skym &= ~cov
    return out, skym


def shade(rgb, skym, t):
    """The light: sun shafts through the trunks and the fog, glow round warm lights, a vignette -
    stepped and dithered on the pixel grid (wide_shader.glsl does the same)."""
    h, w = rgb.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    out = rgb.copy()
    lum = rgb @ np.array([0.3, 0.59, 0.11])
    bright = np.where(skym, np.clip((lum - LOOK['ray_t']) / LOOK['ray_div'], 0, 1), 0)
    acc = np.zeros((h, w), np.float32)
    dx, dy = (SUN[0] - xx), (SUN[1] - yy)
    for i in range(28):
        s_ = i / 28.0
        px = np.clip((xx + dx * s_).astype(int), 0, w - 1)
        py = np.clip((yy + dy * s_).astype(int), 0, h - 1)
        acc += bright[py, px] * (1 - s_ * 0.6)
    acc /= 28.0
    rays = acc * np.clip(1 - np.hypot(dx, dy) / LOOK['ray_dist'], 0, 1) * LOOK['ray_gain']
    hot = np.clip((lum - LOOK['glow_t']) / 55, 0, 1) * (rgb[..., 0] > rgb[..., 2] + 20) \
        + np.clip((lum - LOOK['sky_glow_t']) / 20, 0, 1) * skym

    def box(m, r):
        c = np.cumsum(np.pad(m, ((r + 1, r), (0, 0))), 0)
        m = (c[2 * r + 1:] - c[:-2 * r - 1]) / (2 * r + 1)
        c = np.cumsum(np.pad(m, ((0, 0), (r + 1, r))), 1)
        return (c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) / (2 * r + 1)
    glow = (box(hot, 2) + box(hot, 4) + box(hot, 8)) / 3
    light = np.clip(rays + glow, 0, 1)
    light = np.floor(light * 6 + BAYER[yy % 4, xx % 4]) / 6
    out = out + (np.array(LOOK['light'], np.float32) - out * 0.5) * light[..., None] * LOOK['light_k']
    v = np.hypot((xx - w / 2) / (w * 0.62), (yy - h * 0.45) / (h * 0.75))
    vig = np.clip(v - 0.55, 0, 1) ** 1.5 * LOOK['vig_k']
    out = out * (1 - vig[..., None]) + np.array(LOOK['vig'], np.float32) * vig[..., None]
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- export and previews
def _crop(frames):
    al = np.zeros(frames[0].shape[:2], bool)
    for a in frames:
        al |= a[..., 3] > 0
    ys, xs = np.where(al)
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def export(planes, order, out_dir):
    """layers/<name>/<name>_sheet.png + <name>.json for every plane (cropped to what it holds), scene.json."""
    recs = {}
    for name in order:
        p = planes[name]
        fr = p['frames']
        x0, y0, x1, y1 = _crop(fr)
        if not p.get('screen'):
            x0, x1 = 0, fr[0].shape[1]
        w, h = x1 - x0, y1 - y0
        cols = max(1, min(len(fr), 4096 // w))
        rows = -(-len(fr) // cols)
        sheet = np.zeros((rows * h, cols * w, 4), np.uint8)
        for i, a in enumerate(fr):
            r, c = divmod(i, cols)
            sheet[r * h:(r + 1) * h, c * w:(c + 1) * w] = a[y0:y1, x0:x1]
        d = os.path.join(out_dir, 'layers', name)
        os.makedirs(d, exist_ok=True)
        Image.fromarray(sheet).save(os.path.join(d, f'{name}_sheet.png'), optimize=True)
        meta = dict(name=name, sheet=f'{name}_sheet.png', frames=len(fr), fps=FPS, w=w, h=h, sheet_cols=cols,
                    x=x0, y=y0, parallax=0.0 if p.get('screen') else p['rate'], drift=p.get('drift', 0.0),
                    tile_w=0 if p.get('screen') else TW)
        json.dump(meta, open(os.path.join(d, f'{name}.json'), 'w'), indent=1)
        recs[name] = meta
        print(f'{name:12s} {len(fr):3d}f {w}x{h} {os.path.getsize(os.path.join(d, name + "_sheet.png")) / 2 ** 20:.2f} MiB')
    scene = dict(name='The Ashwood Forest', screen=[W, H], scale='integer, nearest-neighbour', fps=FPS, frames=N,
                 tile_w=TW, scroll_px_per_s=SPEED, sun=list(SUN), look=LOOK, draw_order=order,
                 layers={k: f'layers/{k}/{k}.json' for k in order},
                 how=("Each layer's screen x = x - floor(cam * parallax + t * drift) mod tile_w (also drawn one "
                      "tile_w to the right); a layer with tile_w 0 is fixed to the screen. Then the light pass "
                      "(wide_shader.glsl) with the open-sky mask."))
    json.dump(scene, open(os.path.join(out_dir, 'scene.json'), 'w'), indent=1)
    return recs


def render(planes, order, t, cam):
    f = int(t * FPS)
    rgb, sk = compose(planes, order, f, cam, t)
    return shade(rgb, sk, t)


def previews(planes, order, out_dir, seconds=30, fps=30, pan=34.0, cams=(0, 420, 860)):
    import subprocess
    P = os.path.join(out_dir, 'preview')
    os.makedirs(P, exist_ok=True)
    for i, cam in enumerate(cams):
        im = render(planes, order, 1.5, cam)
        Image.fromarray(im).resize((W * 3, H * 3), Image.NEAREST).save(os.path.join(P, f'still_{i + 1}_3x.png'))
    mp4 = os.path.join(P, 'ashwood_scroll_1080p.mp4')
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                          '-r', str(fps), '-i', '-', '-vf', 'scale=1920:1080:flags=neighbor', '-c:v', 'libx264',
                          '-preset', 'slow', '-crf', '28', '-tune', 'animation', '-pix_fmt', 'yuv420p',
                          '-movflags', '+faststart', mp4], stdin=subprocess.PIPE)
    gif = []
    for k in range(seconds * fps):
        t = k / fps
        im = render(planes, order, t, 120 + t * pan)
        p.stdin.write(im.tobytes())
        if k % (fps // 10) == 0 and t < 8:
            gif.append(Image.fromarray(im))
    p.stdin.close()
    p.wait()
    pal = gif[0].quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    q = [g.quantize(palette=pal, dither=Image.Dither.NONE) for g in gif]
    q[0].save(os.path.join(P, 'ashwood_scroll.gif'), save_all=True, append_images=q[1:], duration=100, loop=0,
              optimize=True)


# ---------------------------------------------------------------- grounding: cast shadows and occlusion
SHADOW = (24, 20, 30)


def cast_shadow(frame, anchor, length=0.32, shear=0.55, strength=0.55, blur=2):
    """The shadow a sprite throws on the floor, the sun being up and to the left: its silhouette squashed
    onto the ground (length = how tall the shadow is against the sprite) and sheared away to the right,
    softer and fainter further from the foot, plus a dark contact patch under the foot. Returns
    (rgba, ox, oy): draw it at the sprite's anchor + (ox, oy). Stepped alpha, ordered dither."""
    al = frame[..., 3] > 0
    h, w = al.shape
    ax, ay = anchor
    ys, xs = np.nonzero(al)
    if not len(ys):
        return np.zeros((1, 1, 4), np.uint8), 0, 0
    top = ys.min()
    hgt = max(1, ay - top)
    sh_h = int(hgt * length) + 4
    sh_w = int(w + hgt * shear * length * 2) + 8
    out = np.zeros((sh_h + 4, sh_w + 8), np.float32)
    for y, x in zip(ys, xs):
        up = ay - y                                    # height above the foot
        if up < 0:
            continue
        gy = int(up * length)                          # squashed onto the ground, going back (down the screen)
        gx = int(x - ax + up * shear * length * 2)
        fade = 1 - up / (hgt + 1) * 0.55
        yy, xx = gy + 2, gx + 4 + (w // 2)
        if 0 <= yy < out.shape[0] and 0 <= xx < out.shape[1]:
            out[yy, xx] = max(out[yy, xx], fade)
    # soften
    from scipy.ndimage import uniform_filter, binary_dilation
    out = uniform_filter(out, size=1 + 2 * blur)
    # the contact patch: an ellipse under the foot
    foot = al[max(0, ay - 3):ay + 1].any(0)
    fx = np.nonzero(foot)[0]
    if len(fx):
        cx = (fx.min() + fx.max()) / 2 - ax + 4 + w // 2
        rx = (fx.max() - fx.min()) / 2 + 3
        yy, xx = np.mgrid[0:out.shape[0], 0:out.shape[1]]
        e = ((xx - cx) / rx) ** 2 + ((yy - 2) / 2.2) ** 2
        out = np.maximum(out, np.clip(1.2 - e, 0, 1))
    yy, xx = np.mgrid[0:out.shape[0], 0:out.shape[1]]
    q = np.floor(np.clip(out, 0, 1) * 3 + BAYER[yy % 4, xx % 4] * 0.999) / 3
    a = np.zeros(out.shape + (4,), np.uint8)
    a[..., :3] = SHADOW
    a[..., 3] = np.clip(q * strength * 255, 0, 255).astype(np.uint8)
    return a, -(4 + w // 2), -2


def place_with_shadow(tile, shadow_tile, spr, foot_x, foot_y, f=0, **kw):
    """Place a sprite by its anchor (its foot) at (foot_x, foot_y); its cast shadow goes into shadow_tile
    (the plane it stands on), which may be the same tile."""
    a = spr['frames'][f % len(spr['frames'])]
    ax, ay = spr['meta'].get('anchor', spr['meta'].get('ground_centre', [a.shape[1] // 2, a.shape[0] - 1]))
    if shadow_tile is not None:
        key = id(spr)
        sh = spr.setdefault('_shadow', {})
        if key not in sh:
            sh[key] = cast_shadow(spr['frames'][0], (int(ax), int(ay)), **kw)
        s, ox, oy = sh[key]
        place(shadow_tile, s, foot_x + ox, foot_y + oy)
    place(tile, a, foot_x - ax, foot_y - ay)



# ---------------------------------------------------------------- the forest, assembled
NF = 16                   # frames of the animated planes (trees 16, plants 8)


def flora(kind, name):
    return load(f'flora/{kind}', name)


def _names(kind):
    idx = json.load(open(os.path.join(ROOT, 'flora', 'index.json')))
    return [r['name'] for r in idx if r['kind'] == kind]


def tree_row(names, n, base_y, seed, k_haze, gap=(70, 140), jitter=6):
    """A row of trees across the tile, each hazed toward the mist by k_haze. NF frames."""
    rng = random.Random(seed)
    sprites = {nm: flora('far_trees' if nm.startswith('far_') else 'trees', nm) for nm in names}
    for spr in sprites.values():
        spr['frames'] = [haze(a, k_haze) for a in spr['frames']]
    items, x = [], rng.uniform(0, 60)
    while x < TW and len(items) < n:
        nm = rng.choice(names)
        items.append((base_y + rng.uniform(-jitter, jitter), x, sprites[nm], rng.randrange(16)))
        x += rng.uniform(*gap)
    items.sort(key=lambda it: it[0])
    frames = []
    for f in range(NF):
        tile = np.zeros((H, TW, 4), np.uint8)
        for (by, x, spr, ph) in items:
            ax, ay = spr['meta']['anchor']
            place(tile, spr['frames'][(f + ph) % len(spr['frames'])], x - ax, by - ay)
        frames.append(tile)
    return frames


def undergrowth(base, seed=12, clusters=46, y0=None, y1=None, avoid=None, shadows=True):
    """Clusters of the forest floor's plants on a floor tile: a stump, log, rock, bramble, silence root or
    fern at the heart of each, grass, flowers and fungi round it, litter scattered between. NF frames."""
    rng = random.Random(seed)
    y0 = y0 or FLOOR_Y + 8
    y1 = y1 or H - 4
    big = [('deadwood', n) for n in ('stump_sawn', 'stump_axe', 'stump_hollow', 'log_shelf', 'log_hollow',
                                     'ashroot_arch')] + \
          [('rocks', n) for n in _names('rocks')] + [('mistberry', n) for n in _names('mistberry')] + \
          [('silence_root', n) for n in _names('silence_root')] + [('ferns', n) for n in _names('ferns')]
    small = [('grass', n) for n in _names('grass')] * 2 + [('flowers', n) for n in _names('flowers')] + \
            [('moss', n) for n in _names('moss')]
    fungi = [('fungi', n) for n in _names('fungi')]
    litter = [('ground', n) for n in _names('ground')]
    cache = {}

    def get(kind, nm):
        if (kind, nm) not in cache:
            cache[(kind, nm)] = flora(kind, nm)
        return cache[(kind, nm)]
    items, decals = [], []
    for _ in range(clusters):
        cx = rng.uniform(0, TW)
        cy = rng.uniform(y0, y1)
        if avoid and avoid(cx, cy):
            continue
        k, nm = rng.choice(big)
        items.append((cy, cx, get(k, nm), rng.randrange(8)))
        for _ in range(rng.randint(3, 7)):
            x, y = cx + rng.gauss(0, 26), cy + rng.gauss(0, 7)
            if avoid and avoid(x, y) or not (y0 <= y <= H + 2):
                continue
            k2, nm2 = rng.choice(small)
            items.append((y, x, get(k2, nm2), rng.randrange(8)))
        if k == 'deadwood' and rng.random() < 0.8:
            for _ in range(rng.randint(1, 3)):
                items.append((cy + rng.uniform(0, 4), cx + rng.uniform(-30, 30), get(*rng.choice(fungi)), 0))
    for _ in range(int(clusters * 2.2)):
        x, y = rng.uniform(0, TW), rng.uniform(y0, y1)
        if avoid and avoid(x, y):
            continue
        decals.append((y, x, get(*rng.choice(litter))))
    x = rng.uniform(0, 12)                                # a fringe along the floor's back edge
    while x < TW:
        items.append((floor_line(x) + rng.uniform(1, 4), x, get(*rng.choice(small)), rng.randrange(8)))
        x += rng.uniform(7, 18)
    for _ in range(int(clusters * 1.4)):                 # lone tufts between the clusters
        x, y = rng.uniform(0, TW), rng.uniform(y0, y1)
        if avoid and avoid(x, y):
            continue
        items.append((y, x, get(*rng.choice(small[:len(small) // 2])), rng.randrange(8)))
    items.sort(key=lambda it: it[0])
    ground = base.copy()
    for (y, x, spr) in decals:
        ax, ay = spr['meta']['anchor']
        place(ground, spr['frames'][0], x - ax, y - ay)
    if shadows:
        for (y, x, spr, ph) in items:
            if spr['h'] < 16:
                continue
            ax, ay = spr['meta']['anchor']
            key = '_cast'
            if key not in spr:
                spr[key] = cast_shadow(spr['frames'][0], (int(ax), int(ay)), length=0.28, strength=0.45)
            sh, ox, oy = spr[key]
            place(ground, sh, x + ox, y + oy)
    frames = []
    for f in range(NF):
        tile = ground.copy()
        for (y, x, spr, ph) in items:
            ax, ay = spr['meta']['anchor']
            place(tile, spr['frames'][(f + ph) % len(spr['frames'])], x - ax, y - ay)
        frames.append(tile)
    return frames


def front_plane(seed=21):
    """Ferns and grass right in front, dark against the light, along the bottom edge (with gaps)."""
    rng = random.Random(seed)
    names = [('ferns', n) for n in _names('ferns')] + [('grass', n) for n in _names('grass') if n.endswith('_l')]
    sprs = {}
    for k, nm in names:
        spr = flora(k, nm)
        dark = []
        for a in spr['frames']:
            b = a.copy()
            m = b[..., 3] > 0
            lum = b[..., :3].astype(np.float32) @ [0.3, 0.59, 0.11]
            ramp = np.concatenate([R('char')[1:], R('ashleaf')[:2]])
            idx = np.clip((lum / 255.0 * 4.5).astype(int), 0, 3)
            b[m, :3] = ramp[idx[m]]
            dark.append(b)
        spr['frames'] = dark
        sprs[nm] = spr
    items, x = [], 0.0
    while x < TW:
        nm = rng.choice(list(sprs))
        items.append((H + rng.randint(2, 8), x, sprs[nm], rng.randrange(8)))
        x += rng.uniform(26, 60) * (3 if (int(x) // 260) % 2 else 1)
    frames = []
    for f in range(NF):
        tile = np.zeros((H, TW, 4), np.uint8)
        for (y, x, spr, ph) in items:
            ax, ay = spr['meta']['anchor']
            place(tile, spr['frames'][(f + ph) % 8], x - ax, y - ay)
        frames.append(tile)
    return frames


def hero_plane(x=980):
    spr = flora('trees', 'heartscar_ash')
    ax, ay = spr['meta']['anchor']
    sh, ox, oy = cast_shadow(spr['frames'][0], (ax, ay), length=0.22, strength=0.5)
    frames = []
    for f in range(NF):
        tile = np.zeros((H, TW, 4), np.uint8)
        place(tile, sh, x + ox, H - 2 + oy)
        place(tile, spr['frames'][f % 16], x - ax, H - 2 - ay)
        frames.append(tile)
    return frames


def build_planes():
    D = 8.0 / 3.0          # drift steps that loop exactly over the page's 480 s cycle
    far_names = _names('far_trees')
    mid_names = ['wrungbark_ash', 'lantern_ash', 'bell_ash', 'veil_ash', 'fistcrown_ash', 'stiltroot_ash']
    on_path = lambda x, y: abs(y - path_y(x)) < path_half(y) + 3
    mid = tree_row(mid_names, 9, MID_FLOOR_Y + 5, 5, 0.12, gap=(120, 180))
    mf = mid_floor()
    mid = [np.where(t[..., 3:4] > 0, t, mf) for t in mid]
    planes = {
        'sky': dict(frames=[sky()], screen=True),
        'far3': dict(frames=tree_row(far_names, 14, 214, 1, 0.55, gap=(70, 110)), rate=0.1),
        'mist_far': dict(frames=[mist_band(196, 30, 3, 3, 5, 0.7)], rate=0.12, drift=D),
        'far2': dict(frames=tree_row(far_names, 12, 230, 2, 0.32, gap=(90, 130)), rate=0.2),
        'mist_mid': dict(frames=[mist_band(226, 20, 5, 3, 5, 0.55)], rate=0.26, drift=2 * D),
        'mid': dict(frames=mid, rate=0.4),
        'mist_near': dict(frames=[mist_band(250, 12, 7, 4, 6, 0.45)], rate=0.5, drift=2 * D),
        'floor': dict(frames=undergrowth(forest_floor(), avoid=on_path), rate=0.62),
        'hero': dict(frames=hero_plane(), rate=0.8),
        'mist_low': dict(frames=[mist_band(318, 14, 9, 4, 6, 0.35)], rate=0.7, drift=3 * D),
        'front': dict(frames=front_plane(), rate=1.0),
    }
    order = ['sky', 'far3', 'mist_far', 'far2', 'mist_mid', 'mid', 'mist_near', 'floor', 'hero', 'mist_low',
             'front']
    return planes, order
