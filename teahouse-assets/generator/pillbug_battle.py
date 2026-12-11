"""A battle on the tea shop counter: Amanita vs Ironclad, about 10.8 s at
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
on the counter; dust motes settle slowly in the window light.

Nothing is keyframed: the fight is one simulation (Fight, pillbug_physics) at a
fixed 120 Hz, sampled at 12 fps. Walkers drive off their legs (the walk clip's
gait, feet planted); a curled toy is a Ball (gravity, restitution, sliding
friction that spins it up to w = v/r, rolling resistance, a rocking settle);
a toy turned over is a Body2D (its outline's points against the counter, with
restitution and friction). Hits are momentum exchanges and hold a frame
(hit-stop); grit and dust are thrown from the contacts and fall; the victory
sparkles are thrown up and fall too.

  0.0 s  face-off, antennae on springs; Ironclad stamps, Amanita sways
  2.0 s  Ironclad backs a step, then charges off its legs
  3.2 s  the ram: momentum passes to Amanita, which curls as it is hit and is
         knocked away as a ball: it slides, spins up, rolls and rocks to rest
  4.3 s  Amanita opens (a rock to a stop, plates front first, legs scrabbling,
         then it plants and lifts), and charges back
  6.1 s  its head shield gets under Ironclad's chin and heaves: Ironclad goes
         over backwards and lands on its back, legs kicking (rocking on its dome)
  7.7 s  Amanita hops twice for joy, landing squashed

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
import pillbug_anims as PA
import pillbug_physics as PH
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
        return np.clip(img * self.mul + self.add[k], 0, 255)

    def grade(self, img):
        return RL._apply_lut(img, self.lut)


# ---------------------------------------------------------------- the fight, simulated
A_YAW = 0.55                    # Amanita on the left, facing right
B_YAW = math.pi - 0.55          # Ironclad on the right, facing left
A0, B0 = 104.0, 214.0            # where they stand at the start (anchors, px, before OX)
M_A, M_B = 1.0, 1.1             # masses: the iron one is a little heavier
HEAVE = 22.0                    # the force its legs put through the shield while it heaves (per unit mass)
CHIN_MAX = 0.8                  # how high it can lift (rearing): the chin's height when it lets go
A_THRUST = 20.0                 # how hard Amanita drives off its legs in its charge (per unit mass)
NOSE_A, NOSE_B = 21.0, 22.0     # from the anchor to the front of the head (px)
WEDGE = math.radians(50)        # the slope of Amanita's head shield where it gets under Ironclad's
G_PX = PH.G * SCALE
TAU = 2 * math.pi


def _view(yaw):
    V = SP.view_matrix(yaw, SP.PITCH)
    d = V.T @ np.array((1.0, 0, 0))
    d[1] = 0
    return V, d / np.linalg.norm(d)


class Fight:
    """Both toys and the grit and dust between them, stepped at 120 Hz.

    Amanita (A) on the left, Ironclad (B) on the right, along the counter. Positions
    are anchors in px (the ground under each toy's middle); the physics runs in model
    units (px / SCALE)."""

    def __init__(self):
        self.da, self.db = D.get('amanita'), D.get('ironclad')
        self.ca, self.cb = PA.ctx(self.da), PA.ctx(self.db)
        Va, sa = _view(A_YAW)
        Vb, sb = _view(B_YAW)
        self.axis_a = np.cross((0, 1.0, 0), sa)                         # A rolls about this, + to the right
        self.off_a = (Va @ np.array((-self.ca.cx, 0, 0)))[0] * SCALE     # anchor -> the roll axis, px
        self.off_b = (Vb @ np.array((-self.cb.cx, 0, 0)))[0] * SCALE
        self.dir_a = np.array((sa[0], sa[2]))                           # screen right, in A's ground frame
        self.dir_b = -np.array((sb[0], sb[2]))                          # screen left, in B's ground frame
        self.parts = PH.Particles(G_PX, seed=11)
        self.t = 0.0
        # A: standing, then a ball, then unrolling, then walking (charging), then hopping
        self.am = 'stand'
        self.ax = A0
        self.wa = PA.Walker(self.ca, t0=0.0, direction=self.dir_a)
        self.wa_x0 = A0
        self.ball = None
        self.curl = PH.Spring(PH.hz(3.0), 0.45)
        self.sway = PH.Spring(PH.hz(2.2), 0.3)
        self.hop = None
        # B: standing, walking (charging), then a rigid body tumbling
        self.bm = 'stand'
        self.wb = PA.Walker(self.cb, t0=0.0, direction=self.dir_b)
        self.wb_x0 = B0
        self.body = None
        self.stomp = PH.Spring(PH.hz(4.0), 0.5)
        self.dip = PH.Spring(PH.hz(4.0), 0.45)
        self.ev = {}
        self.t_end = None
        self.heave = None

    # -------------------------------------------------------------- where things are, px
    def a_anchor(self):
        if self.am in ('ball', 'unroll'):
            return self.ball.x * SCALE - self.off_a
        return self.wa_x0 + self.wa.x * SCALE

    def b_anchor(self):
        if self.bm == 'tumble':
            return self.wb_x0 - self.body.x * SCALE
        return self.wb_x0 - self.wb.x * SCALE

    # -------------------------------------------------------------- one step
    def step(self, t, dt):
        self.t = t
        ev = None
        E = self.ev
        # ---- B
        if self.bm in ('stand', 'walk'):
            F = 0.0
            if 1.05 <= t < 1.9:                                  # the taunt: it stamps its front feet, twice
                for ts in (1.1, 1.5):
                    if abs(t - ts) < dt / 2:
                        self.stomp.v += 2.2
                    if abs(t - ts - 0.2) < dt / 2:
                        self.stomp.x, self.stomp.v = 0.0, -0.3
                        self.dip.v -= 0.5
                        fx = self.b_anchor() - 14
                        self.parts.dust(fx, -14, n=2, spread=10)
                        self.parts.dust(fx + 6, 14, n=1, spread=8)
            if self.bm == 'stand' and t >= 2.0 and 'b_go' not in E:
                self.bm, E['b_go'] = 'walk', t
            if self.bm == 'walk':
                if 'hit1' not in E:
                    F = -3.0 if t < E['b_go'] + 0.2 else 9.0
                    if abs(t - E['b_go'] - 0.2) < dt / 2:
                        self.parts.dust(self.b_anchor() + 16, 25, n=2, spread=10)
                else:
                    F = -16.0 * np.sign(self.wb.v) if abs(self.wb.v) > 0.05 else -8 * self.wb.v
            self.stomp.step(0.0, dt)
            self.stomp.x = max(0.0, self.stomp.x)
            self.dip.step(0.0, dt)
            self.wb.step(F, dt)
            # the first hit: Ironclad's head meets Amanita's
            if 'hit1' not in E and self.am == 'stand' and self.b_anchor() - NOSE_B <= self.a_anchor() + NOSE_A:
                E['hit1'] = t
                vb = self.wb.v
                e = 0.5
                va = (1 + e) * M_B / (M_A + M_B) * vb
                self.wb.v = vb * (M_B - e * M_A) / (M_A + M_B)
                self.wb.tilt.v -= 1.2
                self.ball = PH.Ball(self.ca.r, x=(self.a_anchor() + self.off_a) / SCALE, mu=0.22, rr=0.07)
                self.ball.vx = -va
                self.am = 'ball'
                cx = self.a_anchor() + NOSE_A
                self.parts.grit(cx, 7, -20, 10, n=7, spread=55)
                self.parts.dust(cx, 0, n=3, spread=20)
                ev = 'hit'
        else:
            B = self.body
            if B.th > 1.0:
                B.use_feet = False
            if 'b_land' not in E and B.th > 2.6 and B.points()[:, 1].min() < 0.01:
                E['b_land'] = t
            if 'b_land' in E:                                   # its legs kick: they rock it on its dome
                B.tq = 0.3 * math.sin(TAU * 2.0 * (t - E['b_land']))
            hv = self.heave
            if hv is not None:                                  # A keeps driving its head shield under the chin
                R = B.R()
                chin = np.array((B.x, B.y)) + R @ (0.72, 0.0)
                a_line = hv['a0'] - (self.a_anchor() - hv['ax0']) / SCALE
                if t < hv['t0'] + 0.5 and chin[1] < CHIN_MAX and a_line <= chin[0] + 0.02:
                    n = np.array((-math.cos(WEDGE), math.sin(WEDGE)))
                    B.impulse(chin, HEAVE * n * dt)
                    self.wa.v -= HEAVE * math.cos(WEDGE) / M_A * dt
                    self.wa.tilt.v += (0.9 * (chin[1] - self.cb.y0) - self.wa.tilt.x) * 60 * dt   # it rears as it lifts
                    if int(t / dt) % 5 == 0:
                        self.parts.grit(self.a_anchor() + NOSE_A, 4, -10, 15, n=1, spread=30)
                elif t >= hv['t0'] + 0.5 or chin[1] >= CHIN_MAX:
                    self.heave = None
            n0 = len(B.landings)
            B.step(dt)
            for (tl, xl, jn) in B.landings[n0:]:
                if jn > 0.4:
                    px = self.wb_x0 - xl * SCALE + self.off_b
                    self.parts.dust(px, 0, n=2 if jn < 1.5 else 4, spread=18)
                    if jn > 1.0:
                        self.parts.grit(px, 2, 0, 0, n=3, spread=35)
        # ---- A
        if self.am == 'stand':
            if 1.25 <= t < 1.95:                                   # A's taunt: a sway, side to side
                for ts, k in ((1.3, 1.3), (1.62, -1.5)):
                    if abs(t - ts) < dt / 2:
                        self.sway.v += k
            self.sway.step(0.0, dt)
            self.wa.step(0.0, dt)
        elif self.am == 'ball':
            b = self.ball
            self.curl.step(1.0, dt)
            n0 = len(b.landings)
            b.step(dt)
            if b.rock is None and abs(b.vx) > 0.4 and b.y == 0 and abs(b.vx - b.r * b.w) > 0.3 and int(t / dt) % 6 == 0:
                self.parts.dust(b.x * SCALE, -b.vx * 8, n=1, spread=6)        # it skids before it rolls
            for (tl, xl, vn) in b.landings[n0:]:
                self.parts.dust(xl * SCALE, 0, n=2, spread=14)
            if b.rock is not None and abs(b.w) < 0.08 and 'a_rest' not in E:
                E['a_rest'] = t
            if 'a_rest' in E and t >= E['a_rest'] + 0.3:
                self.am, E['a_un'] = 'unroll', t
                k = round(b.phi / TAU)
                self.un = dict(phi0=b.phi, target=k * TAU, x0=b.x, ph=PH.Spring(PH.hz(2.0), 0.7, x=b.phi, v=0.0),
                               cs=PH.Spring(PH.hz(1.5), 0.8, x=1.0), h=PH.Spring(PH.hz(3.5), 0.42),
                               tilt=PH.Spring(PH.hz(3.0), 0.45), planted=False)
        elif self.am == 'unroll':
            u = self.un
            b = self.ball
            if t >= E['a_un'] + 0.35:                              # its legs bring it upright as it opens
                u['ph'].step(u['target'], dt)
            b.phi = u['ph'].x
            b.sq.step(0.0, dt)
            u['cs'].step(0.0 if t >= E['a_un'] + 0.35 else 1.0, dt)
            cu = min(1.0, max(0.0, u['cs'].x))
            clear = self.da.clearance * (1 - PM.smooth(cu)) ** 2
            if cu < 0.2 and not u['planted']:
                u['planted'] = True
                u['h'].x, u['h'].v = clear, 0.45
                u['tilt'].v -= 0.7
            if u['planted']:
                u['h'].step(clear, dt)
            u['tilt'].step(0.0, dt)
            self.wa.ant.step((0.2, 0.08, 0.2, -0.08), 0.0, dt, fold=cu)
            if u['planted'] and cu < 0.01 and t > E['a_un'] + 1.1:
                self.wa_x0 = self.a_anchor()
                self.am = 'walk'
                self.wa = PA.Walker(self.ca, t0=t, direction=self.dir_a)
                self.wa.tilt = u['tilt']
                E['a_go'] = t + 0.25
        elif self.am == 'walk':
            F = 0.0
            if t >= E['a_go']:
                if 'hit2' not in E:
                    F = -3.0 if t < E['a_go'] + 0.15 else A_THRUST
                    if abs(t - E['a_go'] - 0.15) < dt / 2:
                        self.parts.dust(self.a_anchor() - 16, -25, n=2, spread=10)
                else:
                    F = -10.0 * np.sign(self.wa.v) if abs(self.wa.v) > 0.05 else -8 * self.wa.v
            self.wa.step(F, dt)
            if 'hit2' not in E and self.a_anchor() + NOSE_A >= self.b_anchor() - NOSE_B:
                E['hit2'] = t
                ev = 'hit'
                self._wedge()
            if 'b_land' in E and t > E['b_land'] + 0.6 and abs(self.wa.v) < 0.05:
                self.am = 'hop'
                self.hop = dict(n=0, mode='crouch', t0=t, h=PH.Spring(PH.hz(4.0), 0.4), vy=0.0, w=0.0,
                                sq=PH.Spring(PH.hz(3.0), 0.42))
        elif self.am == 'hop':
            self._hop(t, dt)
        self.parts.step(dt)
        return ev

    def _wedge(self):
        """Amanita's low head shield gets under the front of Ironclad's and heaves: an impulse up
        and back at its chin, which turns it over backwards about its hind feet."""
        cb = self.cb
        hull, feet = cb.hull()
        B = PH.Body2D(hull, cb.y0, mass=M_B, k=0.3, e=0.22, mu=0.8, feet=feet)
        B.x, B.vx = self.wb.x, self.wb.v
        B.th, B.w = self.wb.tilt.x, self.wb.tilt.v
        self.body, self.bm = B, 'tumble'
        chin = np.array((B.x + 0.72, cb.y0 - 0.0))
        self.heave = dict(t0=self.t, a0=chin[0], ax0=self.a_anchor())
        n = np.array((-math.cos(WEDGE), math.sin(WEDGE)))      # on B: back and up (its x is forward)
        va = self.wa.v                                         # A's speed toward B
        r = chin - (B.x, B.y)
        rn = r[0] * n[1] - r[1] * n[0]
        vrel = va * math.cos(WEDGE) - (B.vel_at(chin) @ n)
        e = 0.3
        jn = (1 + e) * vrel / (1 / M_A + 1 / M_B + rn * rn / B.I)
        B.impulse(chin, jn * n)
        self.wa.v -= jn * math.cos(WEDGE) / M_A
        self.wa.tilt.v -= 1.5
        cx = self.a_anchor() + NOSE_A
        self.parts.grit(cx, 6, 10, 30, n=8, spread=60)
        self.parts.dust(cx, 0, n=3, spread=22)

    def _hop(self, t, dt):
        H = self.hop
        h, sq = H['h'], H['sq']
        if H['mode'] == 'crouch':
            h.step(-0.04, dt)
            if t >= H['t0'] + 0.16:
                H['mode'], H['vy'], H['w'] = 'air', 3.7, 0.6
                top = np.array((self.a_anchor(), 0.0))
                self.parts.sparkle(top[0] + 4, 20, n=5, speed=(120, 175))
                self.parts.dust(top[0] - 14, -14, n=1, spread=6)
                self.parts.dust(top[0] + 14, 14, n=1, spread=6)
        elif H['mode'] == 'air':
            H['vy'] -= PH.G * dt
            h.x += H['vy'] * dt
            self.wa.tilt.x += H['w'] * dt
            if h.x <= 0 and H['vy'] < 0:
                H['mode'] = 'land'
                sq.v += 0.6 * -H['vy']
                h.x, h.v = 0.0, 0.25 * H['vy']
                self.wa.tilt.v = H['w']
                H['tl'] = t
                self.parts.dust(self.a_anchor() - 15, -22, n=2, spread=10)
                self.parts.dust(self.a_anchor() + 15, 22, n=2, spread=10)
        else:
            h.step(0.0, dt)
            self.wa.tilt.step(0.0, dt)
            if t >= H['tl'] + 0.45:
                H['n'] += 1
                if H['n'] < 2:
                    H['mode'], H['t0'] = 'crouch', t
                elif self.t_end is None:
                    self.t_end = t + 1.1
        sq.step(0.0, dt)
        self.wa.ant.step((0.25, 0.12, 0.25, -0.12), 0.0, dt)

    # -------------------------------------------------------------- what to draw
    def snap(self, t):
        E = self.ev
        s = dict(t=t, parts=self.parts.snap())
        # A
        ca = self.ca
        if self.am == 'stand':
            s['a'] = dict(kind='walk', x=self.a_anchor(), wx=self.wa.x, tilt=self.wa.tilt.x, sway=self.sway.x,
                          ant=self.wa.ant.pose(), lift=0.0)
        elif self.am == 'ball':
            b = self.ball
            s['a'] = dict(kind='ball', x=self.a_anchor(), curl=min(1.0, max(0.0, self.curl.x)),
                          snap=max(0.0, self.curl.x - 1) * 0.4, phi=b.phi, lift=b.y, sq=b.squash)
        elif self.am == 'unroll':
            u = self.un
            cu = min(1.0, max(0.0, u['cs'].x))
            clear = self.da.clearance * (1 - PM.smooth(cu)) ** 2
            s['a'] = dict(kind='unroll', x=self.a_anchor(), curl=cu, phi=self.ball.phi - u['target'], t=t,
                          lift=(u['h'].x - clear) if u['planted'] else 0.0, planted=u['planted'] and cu < 0.2,
                          tilt=u['tilt'].x, ant=self.wa.ant.pose(), sq=self.ball.squash)
        else:
            H = self.hop
            air = H is not None and H['mode'] == 'air'
            s['a'] = dict(kind='walk', x=self.a_anchor(), wx=self.wa.x, tilt=self.wa.tilt.x, sway=0.0,
                          ant=self.wa.ant.pose(), lift=H['h'].x if H else 0.0, air=air, sq=H['sq'].x if H else 0.0,
                          walker=id(self.wa))
        s['a']['wa'] = self.wa
        # B
        if self.bm != 'tumble':
            s['b'] = dict(kind='walk', x=self.b_anchor(), tilt=self.wb.tilt.x, ant=self.wb.ant.pose(),
                          stomp=self.stomp.x, lift=self.dip.x * 0.05)
        else:
            B = self.body
            s['b'] = dict(kind='tumble', x=self.b_anchor(), tilt=B.th, lift=B.y - self.cb.y0,
                          legs=(t - E['hit2']), ant=self.wb.ant.pose(), height=max(0.0, B.points()[:, 1].min()))
        return s


def simulate():
    """-> per frame snapshots (the hit pauses hold a frame) and the fight."""
    F = Fight()
    out, hold, t = [], 0, 0.0
    sub = PH.HZ // FPS
    while F.t_end is None or t < F.t_end:
        if hold == 1:
            out.append(out[-1])
            hold = 0
        else:
            out.append(F.snap(t))
            if hold == 2:
                hold = 1
                continue
        for _ in range(sub):
            ev = F.step(t, PH.DT)
            t += PH.DT
            if ev == 'hit':
                hold = 2
                break
        if t > 14:
            break
    return out, F


def poses(snaps, F):
    """Snapshots -> (pose A, x A, pose B, x B, shadows) per frame; the feet of walking frames
    come from each walker's leg wave over the whole fight."""
    gait = PH.Gait(duty=0.6, lag=0.1, height=0.06, neutral={0: -0.03, 1: -0.012})
    times = [s['t'] for s in snaps]
    feet_of = {}
    for W in {id(s['a']['wa']): s['a']['wa'] for s in snaps}.values():
        feet_of[id(W)] = W.feet(times, gait)
    feet_b = F.wb.feet(times, gait)
    ca, cb = F.ca, F.cb
    out = []
    for k, s in enumerate(snaps):
        a, b = s['a'], s['b']
        if a['kind'] == 'walk':
            pa = PM.Pose(tilt=a['tilt'], sway=a['sway'], ant=a['ant'], lift=a['lift'], squash=a.get('sq', 0.0))
            if a.get('air'):
                pa.legs = lambda li: (0.12 * (1 if li % 2 else -1), -0.3, 0.12)
            else:
                pa.feet = ca.feet(feet_of[id(a['wa'])][k])
            sa = (a['x'] + F.off_a * 0, max(0.0, a['lift']), 25)
        elif a['kind'] == 'ball':
            pa = PM.Pose(curl=a['curl'], snap=a['snap'], roll=a['phi'] if a['curl'] > 0.5 else 0.0,
                         roll_axis=F.axis_a, lift=a['lift'], squash=a['sq'])
            sa = (a['x'] + F.off_a, a['lift'], 20 + 5 * (1 - a['curl']))
        else:
            cu = a['curl']
            env = PM.smooth((0.88 - cu) / 0.12) * PM.smooth((cu - 0.16) / 0.1)
            pa = PM.Pose(curl=cu, seq=0.45, roll=a['phi'] * PM.smooth(cu * 2 - 0.6), roll_axis=F.axis_a,
                         ant=a['ant'], tilt=a['tilt'], squash=a['sq'])
            if env > 0:
                pa.legs = (lambda li, t=a['t'], env=env: (
                    0.5 * env * math.sin(TAU * 3.2 * t - (li // 2) * 0.9 + (li % 2) * math.pi + 0.7 * math.sin(li * 2.3)),
                    0.35 * env * math.cos(TAU * 3.2 * t - (li // 2) * 0.9 + (li % 2) * math.pi + 0.7 * math.sin(li * 2.3)),
                    0.3 * env * math.sin(TAU * 3.2 * t - (li // 2) * 0.9 + (li % 2) * math.pi + 1.0)))
            if a['planted']:
                pa.lift = a['lift']
                pa.feet = ca.feet({li: (0, 0, 0) for li in range(14)})
            sa = (a['x'] + F.off_a * cu, 0.0, 20 + 5 * (1 - cu))
        if b['kind'] == 'walk':
            offs = dict(feet_b[k])
            for li in range(4):                            # the stamp: the front feet up, then down hard
                o = offs[li]
                offs[li] = (o[0], o[1] + 0.09 * b['stomp'] * (1.0 if li < 2 else 0.6), o[2])
            pb = PM.Pose(tilt=b['tilt'], ant=b['ant'], lift=b['lift'], feet=cb.feet(offs))
            sb = (b['x'], 0.0, 25)
        else:
            amp = min(1.0, b['legs'] / 0.4)
            pb = PM.Pose(tilt=b['tilt'], lift=b['lift'], ant=b['ant'], legs=PA.ko_legs(b['legs'], 2.0, amp))
            sb = (b['x'] + F.off_b, b['height'], 25)
        out.append((pa, a['x'], pb, b['x'], sa, sb))
    return out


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
        x = (a * W + t * (1 + 2 * c) + 4 * math.sin(t * 0.7 + i)) % W
        y = 18 + b * 100 + 3 * math.sin(t * (0.5 + d) + i * 1.3) + t * 1.2 * (0.3 + d)
        y = 18 + (y - 18) % 100
        tw = 0.5 + 0.5 * math.sin(t * 2.5 + i * 2.1)
        if tw < 0.25:
            continue
        xi, yi = int(x), int(y)
        if 0 <= xi < W and 0 <= yi < H:
            k = (0.35 + 0.45 * tw) * (0.3 + 0.7 * beam[yi, xi])
            dst[yi, xi, :3] = dst[yi, xi, :3] * (1 - k) + np.array((1.0, 0.94, 0.8)) * k


def render_frames():
    room = Room()
    A, B = D.get('amanita'), D.get('ironclad')
    cx, cy, cw, ch = CROP
    snaps, F = simulate()
    P = poses(snaps, F)
    frames = []
    for f, (snap, (pa, ax, pb, bx, sa, sb)) in enumerate(zip(snaps, P)):
        t = f / FPS
        behind, over = room.layers(t)
        a_over = over[..., 3:] / 255
        lit_behind = room.light(behind, t)
        lit_full = room.light(behind * (1 - a_over) + over[..., :3] * a_over, t)   # = the room's lit preview
        bg = np.concatenate([lit_behind / 255, np.ones((ch, cw, 1), np.float32)], -1)
        _shadow(bg, sa[0] + OX, sa[1], sa[2])
        _shadow(bg, sb[0] + OX, sb[1], sb[2])
        _motes(bg, t, room.beam)
        for pose, x, d, yaw in sorted(((pa, ax, A, A_YAW), (pb, bx, B, B_YAW)), key=lambda q: q[1]):
            spr = _toy(d, pose, x + OX, yaw, (cw, ch)).astype(np.float32) / 255
            spr[..., :3] *= room.toy_light
            _over(bg, spr)
        PH.draw(bg, snap['parts'], OX, GROUND_Y)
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
    Image.fromarray(frames[min(81, len(frames) - 1)]).resize((w * 3, h * 3), Image.NEAREST).save(os.path.join(out_dir, 'battle_still_3x.png'))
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
