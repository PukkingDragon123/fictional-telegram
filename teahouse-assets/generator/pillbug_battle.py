"""A battle on the tea shop counter: Amanita vs Ironclad, about 7.5 s at
12 fps, in the remade room art (teahouse-assets/remake, room 3, the tea
ritual room), lit the way the remake is lit.

The view is a 320x180 crop of room 3 (x 170..490, y 164..344 in the room)
around the counter: the counter top, where things stand, is y 292 in the room
(layout.COUNTER_Y) = y 128 in the crop. The room is composed as the game draws
it (room_light.Pack: the outside view moving behind the bell window, the shell,
the placed props - the corkboard, the brass call bell on the counter - the
counter, the foreground), then lit with remake/lighting: 50_shadow_multiply,
60_light_add (12 frames at 10 fps) and grade_room3 over the whole frame last.
The baked layers hold creases and prop shadows that belong to the room, so the
toys get the light of the counter around them instead (the multiply layer's
median over the counter top, column by column) before the grade.

The toys are drawn every frame straight from their 3D sculpts in the same pixel
style as their sprites (pillbug_sprites.style), each with a soft contact shadow
on the counter; dust motes drift in the window light.

  0.0 s  face-off, antennae twitching; dust motes drift in the window light
  1.0 s  taunts: Amanita wiggles, Ironclad stamps
  2.0 s  Ironclad charges and rams
  3.0 s  Amanita curls into a ball as it is hit and is knocked back rolling,
         bounces off and comes rolling back: the clash
  4.4 s  Ironclad is bowled over onto its back, legs waving
  5.0 s  Amanita uncurls and hops for joy

    build(out_dir) -> frames sheet, a 1080p mp4 (nearest, crf 22), a gif"""
import json
import math
import os
import subprocess
import numpy as np
from PIL import Image
from scipy import ndimage
import pillbug_designs as D
import pillbug_model as PM
import pillbug_sprites as SP
import room_light as RL

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REMAKE = os.path.join(ROOT, 'remake')
ROOM_X = 1280                 # room 3 starts here in the 2560-wide layers
CROP = (170, 164, 320, 180)   # x, y, w, h inside room 3: the counter, the drawer, the bell under its window
FPS = 12
N = 90
GROUND_Y = RL.LY.COUNTER_Y - CROP[1]   # the counter top line, in the crop (292 in the room)
OX = -8                       # the whole fight, shifted to keep clear of the call bell on the right
SCALE = SP.SCALE


def _png(path):
    return np.asarray(Image.open(path).convert('RGBA')).astype(np.float32)


def _over(dst, src, x=0, y=0):
    """Alpha-composite src (h,w,4 float) onto dst at (x, y)."""
    h, w = src.shape[:2]
    H, W = dst.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return dst
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    a = s[..., 3:4]
    d = dst[y0:y1, x0:x1]
    d[..., :3] = s[..., :3] * a + d[..., :3] * (1 - a)
    d[..., 3:4] = a + d[..., 3:4] * (1 - a)
    return dst


class Room:
    """The crop of remade room 3, frame by frame, as the game draws and lights it."""

    def __init__(self):
        self.pack = RL.Pack(scene=os.path.join(REMAKE, 'scene.json'))
        cx, cy, cw, ch = CROP
        self.gx, self.gy, self.w, self.h = ROOM_X + cx, cy, cw, ch
        win = (slice(cy, cy + ch), slice(self.gx, self.gx + cw))
        lit = os.path.join(REMAKE, 'lighting')
        meta = json.load(open(os.path.join(lit, 'lighting.json')))
        lay = {L['name']: L for L in meta['layers']}
        s = _png(os.path.join(lit, lay['50_shadow_multiply']['file']))[win] / 255
        self.mul = 1 - s[..., 3:4] + s[..., 3:4] * s[..., :3]                     # multiply: rgb = dst * mul
        L = lay['60_light_add']
        sheet = _png(os.path.join(lit, L['sheet']))
        self.add_fps = L['fps']
        self.add = [f[win][..., :3] * f[win][..., 3:4] / 255 for f in np.split(sheet, L['frames'], 0)]
        self.lut = np.asarray(Image.open(os.path.join(lit, meta['grade']['files'][2])).convert('RGB'))
        # the light the toys stand in: the counter top's multiply, column by column, without its creases
        top = slice(RL.LY.COUNTER['back'] - cy + 2, RL.LY.COUNTER['front'] - cy - 2)
        col = np.median(self.mul[top], 0)
        self.toy_light = ndimage.gaussian_filter1d(col, 6, axis=0)[None].astype(np.float32)
        # where the window light hangs in the air: the motes show there
        beam = ndimage.gaussian_filter(np.mean(np.mean(self.add, 0), -1), 5)
        self.beam = np.clip(beam / max(1e-6, np.percentile(beam, 99)), 0, 1)

    def _put(self, img, src, x, y):
        RL._over(img, src, x - self.gx, y - self.gy)

    def layers(self, t):
        """-> (the room behind the toys, RGB 0..255; what goes over them, RGBA 0..255)"""
        P = self.pack
        img = P.outside(t)[self.gy:self.gy + self.h, self.gx:self.gx + self.w].copy()
        props = [(p, P.frame_at(P.prop_frames[p['name']], p.get('fps') or 6, t)) for p in P.props]
        for p, fr in props:
            if p['layer'] == 'outside':
                self._put(img, fr, p['x'], p['y'])
        self._put(img, P.shell, 0, 0)
        front = RL.PROP_ORDER.index('front')
        for layer in RL.PROP_ORDER[:front]:                 # up to the counter props: the toys stand among them
            if layer == '@counter':
                self._put(img, P.counter, 0, 0)
                continue
            for p, fr in props:
                if p['layer'] == layer:
                    self._put(img, fr, p['x'], p['y'])
        over = np.zeros((self.h, self.w, 4), np.float32)
        rgb, a = over[..., :3], over[..., 3:]
        for src, x, y in [(fr, p['x'], p['y']) for p, fr in props if p['layer'] in RL.PROP_ORDER[front:]] + \
                         [(P.frame_at(P.fg, 6, t), 0, 0)]:
            r = RL._over(rgb, src, x - self.gx, y - self.gy)
            if r is not None:
                ys, xs, al = r
                a[ys, xs, 0] = al / 255 + a[ys, xs, 0] * (1 - al / 255)
        rgb /= np.maximum(a, 1e-6)                          # un-premultiply (RL._over blended onto black)
        return img, np.concatenate([rgb, a * 255], -1)

    def light(self, img, t):
        """The remake's light layers over a frame (RGB 0..255), before the grade."""
        k = int(t * self.add_fps + 1e-6) % len(self.add)
        return np.clip(img * self.mul + self.add[k] * 255, 0, 255)

    def grade(self, img):
        return RL._apply_lut(img, self.lut)


# ---------------------------------------------------------------- the choreography
def _ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def _seg(f, f0, f1):
    return min(1.0, max(0.0, (f - f0) / max(1, f1 - f0)))


HALF = 23                       # half a walking toy's length on screen, px
BALL = 13                       # a rolled toy's radius on screen, px
HIT_X = 92 + 2 * HALF - 3       # Ironclad's middle when its nose meets Amanita's
CLASH_X = HIT_X + 12 - HALF - BALL + 1   # the ball's middle when it meets Ironclad again
A_YAW = 0.55                    # Amanita on the left, facing right
B_YAW = math.pi - 0.55          # Ironclad on the right, facing left


def plan(f):
    """-> (pose A, screen x A, pose B, screen x B, effects) for frame f."""
    fx = []
    t = f / FPS
    ax, bx = 92.0, 214.0
    pa = PM.Pose(ant=SP._ant(t * 0.9, 0.16, 0.12), legs=SP._legs_wave(t, 0.06, 0.04))
    pb = PM.Pose(ant=SP._ant(t * 0.8 + 0.3, 0.14, 0.1), legs=SP._legs_wave(t + 0.2, 0.06, 0.04))
    # 12-23: taunts
    if 12 <= f < 24:
        u = (f - 12) / 12
        pa.sway = 0.12 * math.sin(u * math.pi * 4)
        pa.tilt = 0.05 * math.sin(u * math.pi * 4)
        pb.lift = 0.12 * abs(math.sin(u * math.pi * 2))
        if f in (17, 23):
            fx.append(('dust', bx, 1))
    # 24-35: Ironclad charges
    if 24 <= f < 36:
        u = (f - 24) / 11
        if f < 27:                                   # anticipation: back up, nose down
            bx += 4 * _ease((f - 24) / 3)
            pb.tilt = 0.08
        else:
            uu = _seg(f, 27, 35)
            bx = 218 - (218 - HIT_X) * uu * uu
            pb.tilt = -0.1
            pb.legs = SP._legs_wave(t * 3, 0.5, 0.35)
            if f % 2 == 0:
                fx.append(('kick', bx + 20, 0))
    hit = 36
    clash = 53
    rest = HIT_X + 12                               # where Ironclad waits after its ram
    # Amanita curls up as she is hit and is knocked back
    if f >= hit:
        bx_hit = HIT_X
        pa.curl = _ease(_seg(f, hit, hit + 4))
        # her ball path: back to the left, slowing, a pause, then rolling back right
        if f < hit + 10:
            u = _seg(f, hit, hit + 10)
            ax = 92 - 46 * (1 - (1 - u) ** 2)
        elif f < hit + 12:
            ax = 46
        elif f < clash:
            u = _seg(f, hit + 12, clash)
            ax = 46 + (CLASH_X - 46) * u * u
        else:
            u = _seg(f, clash, clash + 8)
            ax = CLASH_X - 18 * (1 - (1 - u) ** 2)
        if hit <= f < clash + 8:
            pa.roll = -(ax - 92) / (SCALE * D.get('amanita').body.R0) * 0.95
        if f == hit:
            fx.append(('impact', HIT_X - HALF, 0))
            fx.append(('dust', HIT_X - HALF, 2))
        # Ironclad, after the ram: a recoil, then waiting, then bowled over
        if f < clash:
            u = _seg(f, hit, hit + 6)
            bx = bx_hit + 12 * math.sin(u * math.pi * 0.5)
            pb.tilt = 0.18 * math.sin(u * math.pi)
            if f > hit + 8:
                pb.ant = SP._ant(t * 2, 0.4, 0.3)
        else:
            u = _seg(f, clash, clash + 7)
            bx = rest + 26 * (1 - (1 - u) ** 2)
            pb.flip = _ease(u * 1.1)
            pb.lift = 0.5 * math.sin(math.pi * min(1.0, u * 1.15))
            if f >= clash + 7:
                pb.lift = 0.0
                pb.flip = 1.0
                pb.rock = 0.08 * math.sin(t * 9)
                pb.legs = SP._legs_wave(t * 3.2, 0.5, 0.35, ripple=0.21, base=-0.75)
                pb.ant = SP._ant(t * 2.2, 0.45, 0.3, bend=-0.2)
            if f == clash:
                fx.append(('impact', CLASH_X + BALL, 0))
                fx.append(('dust', CLASH_X + BALL, 2))
            if f == clash + 7:
                fx.append(('dust', bx, 3))
            if f > clash + 7:
                fx.append(('dizzy', bx, f))
    # Amanita uncurls and hops
    un0 = clash + 10
    if f >= un0:
        pa.roll = 0.0
        pa.curl = 1 - _ease(_seg(f, un0, un0 + 8))
        if f >= un0 + 9:
            k = f - (un0 + 9)
            hop = k % 9
            if k < 18:
                pa.lift = 0.55 * math.sin(math.pi * min(1.0, hop / 6)) if hop < 6 else 0.0
                pa.tilt = 0.1 * (0 < hop < 6)
                pa.ant = (0.5, 0.25, 0.5, 0.25, -0.3) if hop < 6 else pa.ant
                if hop == 6:
                    fx.append(('dust', ax, 1))
            fx.append(('sparkle', ax, k))
    return pa, ax + OX, pb, bx + OX, [(e[0], e[1] + OX, e[2]) for e in fx]


# ---------------------------------------------------------------- drawing
def _toy(design, pose, x, yaw, size):
    """The toy drawn into a full-size layer with its ground point at (x, GROUND_Y)."""
    w, h = size
    return SP.render(design, pose, yaw=yaw, size=(w, h), anchor=(x, GROUND_Y), scale=SCALE)


def _shadow(dst, x, lift, w=24, strength=0.42):
    """A soft contact shadow on the counter, smaller and fainter when lifted."""
    s = 1 / (1 + lift * 1.6)
    rx, ry = w * s, 4.2 * s
    H, W = dst.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    d = ((xx + 0.5 - x) / rx) ** 2 + ((yy + 0.5 - (GROUND_Y + 1)) / ry) ** 2
    a = np.where(d < 1, np.where(d < 0.45, 1.0, 0.6), 0.0) * strength * s
    dst[..., :3] *= (1 - a[..., None] * 0.75)
    return dst


MOTES = np.random.RandomState(5).uniform(0, 1, (26, 4))


def _motes(dst, t, beam):
    """Dust motes drifting in the air, bright in the window light and faint in the shade."""
    H, W = dst.shape[:2]
    for i, (a, b, c, d) in enumerate(MOTES):
        x = (a * W + t * (2 + 4 * c) + 6 * math.sin(t * 0.7 + i)) % W
        y = 18 + b * 100 + 5 * math.sin(t * (0.5 + d) + i * 1.3) - t * 1.5 * d
        y = 18 + (y - 18) % 100
        tw = 0.5 + 0.5 * math.sin(t * 2.5 + i * 2.1)
        if tw < 0.25:
            continue
        xi, yi = int(x), int(y)
        if 0 <= xi < W and 0 <= yi < H:
            k = (0.35 + 0.45 * tw) * (0.3 + 0.7 * beam[yi, xi])
            dst[yi, xi, :3] = dst[yi, xi, :3] * (1 - k) + np.array((1.0, 0.94, 0.8)) * k


def _fx(dst, kind, x, k):
    def px(xx, yy, c, a=1.0):
        xx, yy = int(round(xx)), int(round(yy))
        if 0 <= xx < dst.shape[1] and 0 <= yy < dst.shape[0]:
            dst[yy, xx, :3] = dst[yy, xx, :3] * (1 - a) + np.array(c) / 255 * a
    g = GROUND_Y
    if kind == 'dust':
        for i in range(-3, 4):
            r = 2 if abs(i) < 2 else 1
            cx, cy = x + i * 5, g - 1 - (2 - abs(i) * 0.5)
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    if dx * dx + dy * dy <= r * r:
                        px(cx + dx, cy + dy, (214, 196, 168) if dy <= 0 else (170, 150, 124), 0.85)
    elif kind == 'kick':
        for i in range(3):
            px(x + i * 2, g - 1 - i, (200, 180, 150), 0.7)
    elif kind == 'impact':                          # a burst of rays
        for a in range(8):
            ang = a * math.pi / 4 + 0.2
            for r in range(4, 10):
                px(x + math.cos(ang) * r, g - 14 + math.sin(ang) * r * 0.8, (255, 244, 196) if r < 7 else (246, 190, 90))
    elif kind == 'dizzy':
        for i in range(3):
            ang = 2 * math.pi * (k / 12 + i / 3)
            px(x + 9 * math.cos(ang), g - 26 + 2.5 * math.sin(ang), (255, 240, 170))
            px(x + 9 * math.cos(ang) + 1, g - 26 + 2.5 * math.sin(ang), (230, 176, 80))
    elif kind == 'sparkle':
        pts = [(-16, -34), (18, -38), (-22, -16), (22, -20), (2, -44)]
        for i, (dx, dy) in enumerate(pts):
            life = (k - i * 2) % 8
            if life > 3:
                continue
            r = (1, 2, 1, 0)[life]
            for tt in range(-r, r + 1):
                px(x + dx + tt, g + dy, (255, 246, 200) if tt == 0 else (246, 200, 96))
                px(x + dx, g + dy + tt, (255, 246, 200) if tt == 0 else (246, 200, 96))


def render_frames():
    room = Room()
    A, B = D.get('amanita'), D.get('ironclad')
    cx, cy, cw, ch = CROP
    frames = []
    for f in range(N):
        t = f / FPS
        behind, over = room.layers(t)
        a_over = over[..., 3:] / 255
        lit_behind = room.light(behind, t)
        lit_full = room.light(behind * (1 - a_over) + over[..., :3] * a_over, t)   # = the room's lit preview
        bg = np.concatenate([lit_behind / 255, np.ones((ch, cw, 1), np.float32)], -1)
        pa, ax, pb, bx, fx = plan(f)
        _shadow(bg, ax, pa.lift + 0.4 * pa.flip, 20 if pa.curl > 0.6 else 25)
        _shadow(bg, bx, pb.lift, 25)
        _motes(bg, t, room.beam)
        for pose, x, d, yaw in sorted(((pa, ax, A, A_YAW), (pb, bx, B, B_YAW)), key=lambda q: q[1]):
            spr = _toy(d, pose, x, yaw, (cw, ch)).astype(np.float32) / 255
            spr[..., :3] *= room.toy_light
            _over(bg, spr)
        for e in fx:
            _fx(bg, e[0], e[1], e[2])
        # what stands in front of the toys goes back over them, lit as the room lights it
        out = lit_full + (bg[..., :3] * 255 - lit_behind) * (1 - a_over)
        frames.append(np.clip(room.grade(out) + 0.5, 0, 255).astype(np.uint8))
    return frames


def build(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    frames = render_frames()
    cols = 10
    rows = (len(frames) + cols - 1) // cols
    h, w = frames[0].shape[:2]
    sheet = np.zeros((rows * h, cols * w, 3), np.uint8)
    for i, fr in enumerate(frames):
        sheet[(i // cols) * h:(i // cols + 1) * h, (i % cols) * w:(i % cols + 1) * w] = fr
    Image.fromarray(sheet).save(os.path.join(out_dir, 'battle_sheet.png'), optimize=True)
    Image.fromarray(frames[44]).resize((w * 3, h * 3), Image.NEAREST).save(os.path.join(out_dir, 'battle_still_3x.png'))
    meta = dict(name='battle_amanita_vs_ironclad', frames=len(frames), fps=FPS, w=w, h=h, sheet_cols=cols,
                art='remake', room=3, crop_in_room=list(CROP),
                crop_in_panorama=[ROOM_X + CROP[0], CROP[1], CROP[2], CROP[3]],
                counter_top_y_in_room=RL.LY.COUNTER_Y, counter_top_y_in_frame=GROUND_Y,
                lighting=['remake/lighting/50_shadow_multiply.png', 'remake/lighting/60_light_add_sheet.png',
                          'remake/lighting/grade_room3.png'],
                note='Amanita vs Ironclad on the remade room-3 counter, lit with the remake lighting; '
                     'frames left to right, top to bottom.')
    with open(os.path.join(out_dir, 'battle.json'), 'w') as fh:
        json.dump(meta, fh, indent=1)
    # the gif at 3x, the mp4 at 1080p (6x, nearest), both from the same frames
    ims = [Image.fromarray(fr).resize((w * 3, h * 3), Image.NEAREST) for fr in frames]
    pal = Image.fromarray(np.concatenate([np.asarray(i) for i in ims[::9]], 0)).quantize(
        colors=255, method=Image.MEDIANCUT, dither=Image.NONE)
    q = [i.quantize(palette=pal, dither=Image.NONE) for i in ims]
    q[0].save(os.path.join(out_dir, 'battle.gif'), save_all=True, append_images=q[1:], duration=int(1000 / FPS),
              loop=0, disposal=2, optimize=False)
    tmp = os.path.join(out_dir, '_frames')
    os.makedirs(tmp, exist_ok=True)
    for i, fr in enumerate(frames):
        Image.fromarray(fr).save(os.path.join(tmp, f'{i:04d}.png'))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(tmp, '%04d.png'),
                    '-vf', 'scale=1920:1080:flags=neighbor', '-c:v', 'libx264', '-crf', '22', '-preset', 'slow',
                    '-pix_fmt', 'yuv420p', '-r', '24', '-movflags', '+faststart',
                    os.path.join(out_dir, 'battle_1080p.mp4')], check=True)
    for fn in os.listdir(tmp):
        os.remove(os.path.join(tmp, fn))
    os.rmdir(tmp)
    return frames
