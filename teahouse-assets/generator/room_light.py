"""(work in progress)"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)

import layout as LY                                     # noqa: E402

W, H, SW = LY.W, LY.H, LY.SW
OUT_W = 1280
PROP_ORDER = ['wall', 'ceiling', '@counter', 'npc', 'floor', 'counter', 'front']


# ---------------------------------------------------------------- reading the pack
def _load(rel):
    return np.asarray(Image.open(os.path.join(ROOT, rel)).convert('RGBA'), dtype=np.uint8)


def _frames_of(rec, key='sheet'):
    """All frames of a layer/prop record as a list of RGBA arrays."""
    n = rec.get('frames') or 1
    if n == 1 or key not in rec:
        return [_load(rec['file'])]
    sh = _load(rec[key])
    w, h = rec.get('w'), rec.get('h')
    if w is None:                                  # full-width layer: frames stacked top to bottom (or a grid)
        cols = rec.get('sheet_columns', 1)
        fh = sh.shape[0] // int(math.ceil(n / cols))
        fw = sh.shape[1] // cols
        return [sh[(i // cols) * fh:(i // cols + 1) * fh, (i % cols) * fw:(i % cols + 1) * fw] for i in range(n)]
    if 'tile_width' in rec:                        # a cropped outside band, stacked or in a grid
        cols = rec.get('sheet_columns', 1)
        return [sh[(i // cols) * h:(i // cols + 1) * h, (i % cols) * w:(i % cols + 1) * w] for i in range(n)]
    return [sh[:, i * w:(i + 1) * w] for i in range(n)]       # props: frames left to right


def _over(dst, src, x, y):
    """Alpha-blend src (uint8 RGBA) onto dst (float RGB, HxWx3) at (x, y); returns the covered mask
    window for the opaque pixels."""
    h, w = src.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(dst.shape[1], x + w), min(dst.shape[0], y + h)
    if x0 >= x1 or y0 >= y1:
        return None
    s = src[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    al = s[..., 3:4] / 255.0
    d = dst[y0:y1, x0:x1]
    d[:] = d * (1 - al) + s[..., :3] * al
    return (slice(y0, y1), slice(x0, x1), s[..., 3])


class Pack:
    """The pack as a game sees it: scene.json, the room layers and the placed props."""

    def __init__(self):
        with open(os.path.join(ROOT, 'scene.json')) as fh:
            self.scene = json.load(fh)
        lay = {l['name']: l for l in self.scene['layers']}
        self.outs = [l for l in self.scene['layers'] if l['file'].startswith('layers/outside/')]
        self.out_frames = {l['name']: _frames_of(l) for l in self.outs}
        self.shell = _load(lay['10_room_shell']['file'])
        self.counter = _load(lay['20_counter']['file'])
        self.fg = _frames_of(lay['30_foreground'])
        self.props = [p for p in self.scene['props'] if p.get('placed_by_default', True)]
        self.prop_frames = {p['name']: _frames_of(p) for p in self.props}

    @staticmethod
    def frame_at(frames, fps, t):
        return frames[int(t * fps + 1e-6) % len(frames)] if len(frames) > 1 else frames[0]

    def outside(self, t=0.0):
        """The view through every window, each window with the camera centred on it (as build.py)."""
        cams = [(0, 1500, LY.WIN_MAIN['x'] + LY.WIN_MAIN['w'] // 2 - SW // 2),
                (1500, 1920, LY.WIN_BELL['cx'] - SW // 2),
                (1920, W, LY.WIN_ROUND['cx'] - SW // 2)]
        out = np.zeros((H, W, 3), np.float32)
        for (x0, x1, cam) in cams:
            cv = np.zeros((H, W, 3), np.float32)
            for l in self.outs:
                fr = self.frame_at(self.out_frames[l['name']], l.get('fps', 6), t)
                fac = l['parallax']
                ox, oy = l.get('x', 0), l.get('y', 0)
                x = int(round(cam * (1 - fac))) % OUT_W - OUT_W
                while x < W:
                    _over(cv, fr, x + ox, oy)
                    x += OUT_W
            out[:, x0:x1] = cv[:, x0:x1]
        return out

    def compose(self, t=0.0, owners=False):
        """The finished frame at time t (float RGB). With owners=True also return, per pixel, the index
        of the thing seen there: -1 outside, -2 shell, -3 counter layer, -4 foreground, else a prop index."""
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
                    put(self.frame_at(self.prop_frames[p['name']], p.get('fps') or 6, t), p['x'], p['y'], i)
        put(self.frame_at(self.fg, 6, t), 0, 0, -4)
        return (img, own) if owners else img
