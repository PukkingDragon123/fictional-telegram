"""The pill bugs' sprite animations, simulated (pillbug_physics.py) at 120 Hz
and sampled at the sprites' 12 fps.

  turn     24  the toy turned on the spot, antennae tapping the counter
  idle     12  standing planted, the antennae tapping in turn (springs, they stop on the counter)
  walk      8  in place: the body does not bob; seven leg pairs step in a back-to-front wave,
               stance feet planted (they move back as fast as the body moves on), a small
               surge each step, the antennae lagging and tapping; ground speed in the json
  roll_up  10  a brief tuck, a fast curl, the plates clacking shut past the ball and back,
               a squash and a rocking settle
  unroll   14  the ball rocks to a stop, the plates open front to back, the legs scrabble,
               it comes down onto its feet and rises on them with a little bounce
  roll      8  in place: rolling to the right along the screen, w = v / r (speed in the json)
  ram      12  back up a step, charge, the hit (held for a frame), recoil and step back
  hit      10  knocked back from the front: held a frame, skids, pitches up and settles
  ko       12  on its back, legs kicking in a wave, rocking on its dome with the kicks
  victory  12  crouch, jump (ballistic), sparkles thrown up that fall, land with a squash

anims(design) -> {name: [dict(pose=Pose, yaw=view yaw?, parts=particles?)]}"""
import math
import numpy as np
import pillbug_model as PM
import pillbug_physics as PH
import pillbug_sprites as SP

FPS = SP.FPS
SUB = PH.HZ // FPS
DT = PH.DT
TAU = 2 * math.pi
KO_LEAN = 0.42
WALK_T = 8 / FPS               # one step cycle
WALK_STRIDE = 0.16             # model units per cycle
ROLL_T = 8 / FPS               # one turn of the ball


class Ctx:
    """What the animations need to know about one design."""

    def __init__(self, design):
        self.d = design
        n0 = PM.body_nodes(design, PM.Pose())
        self.rest = {}
        for li in range(14):
            j, s = li // 2, (1 if li % 2 == 0 else -1)
            f = (n0[f'legd_{li}'] @ np.array((*design.foot_local(j, s), 1.0)))[:3]
            self.rest[li] = np.array((f[0], 0.0, f[2]))
        self.y0 = n0[design.body.names[PM.ROOT]][1, 3]           # the roll axis above the counter, walking
        nb = PM.body_nodes(design, PM.Pose(curl=1.0))
        self.r = nb[design.body.names[PM.ROOT]][1, 3]           # the ball's radius (its centre's height)
        self.cx = SP.look(design).cx
        self.V = SP.view_matrix(SP.YAW, SP.PITCH)
        sx = self.V.T @ np.array((1.0, 0, 0))                  # the screen's x, in the world
        sx[1] = 0
        self.screen_x = sx / np.linalg.norm(sx)
        self.axis = np.cross((0, 1.0, 0), self.screen_x)      # rolling to the right of the screen
        self.ag = self._ant_ground()
        self.front = max(n0['head'][0, 3] + 0.16, 0.0)

    def _ant_ground(self):
        d = self.d
        L = sum(d.ant_art1)

        def tip(a):
            n = PM.body_nodes(d, PM.Pose(ant=(a, 0, a, 0, 0)))
            return (n['antf_l'] @ np.array((L, 0, 0, 1.0)))[1]
        lo, hi = -1.5, 0.5
        for _ in range(30):
            m = (lo + hi) / 2
            if tip(m) < 0.006:
                lo = m
            else:
                hi = m
        return (lo + hi) / 2

    def hull(self):
        """The body's outline in its own vertical plane (x forward, y up, about the roll axis):
        the convex hull of the shell and head, seen from the side; and the front and hind feet."""
        if getattr(self, '_hull', None) is None:
            import pillbug_sdf as S
            from scipy.spatial import ConvexHull
            d = self.d
            comps = [cm for cm in d.build(0.0) if not cm.node.startswith(('leg', 'ant'))]
            T = S.compile_model(comps, PM.body_nodes(d, PM.Pose()))
            xs, ys, zs = np.meshgrid(np.linspace(-1.1, 1.3, 97), np.linspace(-0.05, 0.75, 33), np.linspace(-0.4, 0.4, 9))
            P = np.stack([xs.ravel(), ys.ravel(), zs.ravel()], 1)
            dd = S.eval_points(T, P)[0]
            Q = P[dd < 0][:, :2] - (0, self.y0)
            H = Q[ConvexHull(Q).vertices]
            self._hull = H
            f = [self.rest[0], self.rest[12]]
            self._feet = np.array([(f[0][0], -self.y0), (f[1][0], -self.y0)])
        return self._hull, self._feet

    def feet(self, offs):
        return {li: self.rest[li] + np.asarray(o) for li, o in offs.items()}

    def scr(self, p, yaw=None):
        """A world point (render world, before the centring) -> px from the anchor (x right, y up)."""
        V = self.V if yaw is None else SP.view_matrix(yaw, SP.PITCH)
        q = V @ (np.asarray(p, float) - (self.cx, 0, 0))
        return q[0] * SP.SCALE, q[1] * SP.SCALE


_CTX = {}


def ctx(design):
    if design.name not in _CTX:
        _CTX[design.name] = Ctx(design)
    return _CTX[design.name]


def frames(n, step, snap, t0=0.0):
    """Step at 120 Hz, snap() per frame; a step returning 'hit' ends the frame there and the
    next frame is held once more (the hit pause)."""
    out, hold, t = [], 0, t0
    for _ in range(n):
        if hold == 1:
            out.append(out[-1])
            hold = 0
        else:
            out.append(snap(t))
            if hold == 2:
                hold = 1
                continue
        for _ in range(SUB):
            ev = step(t, DT)
            t += DT
            if ev == 'hit':
                hold = 2
                break
    return out


def _tap(u, at, dur=0.14):
    """1 while an antenna is pressed down for its tap (u, at in cycles)."""
    return 1.0 if (u - at) % 1.0 < dur else 0.0


def _ant_targets(c, u, k=1.0, up=0.1):
    """Stalk targets: each antenna reaches down to tap once a cycle, the other half a cycle on."""
    down = c.ag - 0.25
    l = down if _tap(u, 0.1) else up + 0.07 * math.sin(TAU * u)
    r = down if _tap(u, 0.6) else up + 0.07 * math.sin(TAU * u + 2.4)
    return (l * k, 0.07 * math.sin(TAU * u + 1.0) * k, r * k, -0.07 * math.sin(TAU * u + 2.1) * k)


# ---------------------------------------------------------------- standing
def idle(c, period=1.0, n=12, turn=False):
    ant = PH.Antennae(ground=c.ag)
    head = PH.Spring(PH.hz(2.5), 0.6)

    def step(t, dt):
        u = t / period
        ant.step(_ant_targets(c, u), 0.0, dt)
        head.step(0.25 * (ant.st[0].x + ant.st[2].x) * 0.3, dt)

    def snap(t):
        return dict(pose=PM.Pose(ant=ant.pose(), head=head.x))
    out = PH.loop(n / FPS, FPS, step, snap, warm=4)
    if turn:
        for k, f in enumerate(out):
            f['yaw'] = SP.YAW + TAU * k / n
    return out


# ---------------------------------------------------------------- walking
def _stance_push(gait, li, p):
    u = (p + gait.offset(li)) % 1.0
    return math.sin(math.pi * u / gait.duty) ** 3 if u < gait.duty else 0.0


def walk(c, n=8):
    T = WALK_T
    v = WALK_STRIDE / T
    gait = PH.Gait(duty=0.65, lag=0.1, height=0.05, neutral={0: -0.03, 1: -0.012})
    drag = 3.0
    ps = np.linspace(0, 1, 240, endpoint=False)
    mean = np.mean([sum(_stance_push(gait, li, p) for li in range(14)) for p in ps])
    F0 = drag * v / mean
    st = dict(x=0.0, v=v, a=0.0)
    tilt = PH.Spring(PH.hz(3.5), 0.55)
    ant = PH.Antennae(ground=c.ag)
    dense = []

    def step(t, dt):
        dense.append((t, st['x']))
        p = t / T
        F = F0 * sum(_stance_push(gait, li, p) for li in range(14))
        a = F - drag * st['v']
        st['a'] = a
        st['v'] += a * dt
        st['x'] += st['v'] * dt
        tilt.step(0.0, dt, 1.0 * a)
        ant.step(_ant_targets(c, p), a, dt)

    def snap(t):
        return dict(t=t, x=st['x'], tilt=tilt.x, ant=ant.pose())
    fr = PH.loop(T, FPS, step, snap, warm=6)
    # the body's surge about its mean speed over the cycle, finely, for the feet
    D = np.array(dense[-n * SUB:])
    fine_t = D[:, 0] - D[0, 0]
    surge = D[:, 1] - D[0, 1] - v * fine_t
    surge -= surge.mean()

    def sg(t):
        return float(np.interp(t % T, fine_t, surge, period=T))

    def disp(t):
        return np.array((v * t + sg(t), 0.0))
    times = [k / FPS for k in range(n)]
    feet = gait.plan(times, lambda t: t / T, disp)
    out = []
    for k, f in enumerate(fr):
        out.append(dict(pose=PM.Pose(x=sg(times[k]), tilt=f['tilt'], ant=f['ant'], feet=c.feet(feet[k]))))
    return out


# ---------------------------------------------------------------- rolling up and out
def roll_up(c, n=10):
    cs = PH.Spring(PH.hz(2.2), 0.42)
    head = PH.Spring(PH.hz(5), 0.6)
    arch = PH.Spring(PH.hz(5), 0.6)
    rock = PH.Spring(PH.hz(2.4), 0.22)
    sq = PH.Spring(PH.hz(3.0), 0.42)
    ant = PH.Antennae(ground=c.ag - 2.5)
    st = dict(closed=False, a=0.0)

    def step(t, dt):
        v0 = cs.v
        cs.step(1.0 if t >= 0.12 else 0.0, dt)
        st['a'] = (cs.v - v0) / dt
        head.step(-0.3 if t < 0.14 else 0.0, dt)
        arch.step(0.05 if t < 0.14 else 0.0, dt)
        if cs.x >= 1.0 and not st['closed']:
            st['closed'] = True
            sq.v += 0.3 * cs.v
            rock.v += 1.9
        rock.step(0.0, dt)
        sq.step(0.0, dt)
        ant.step((0.15, 0.1, 0.15, -0.1), 0.3 * st['a'], dt, fold=min(1.0, cs.x))

    def snap(t):
        cu = min(1.0, max(0.0, cs.x))
        ph = rock.x if st['closed'] else 0.0
        p = PM.Pose(curl=cu, snap=max(0.0, cs.x - 1.0) * 0.4, head=head.x, fan_extra=arch.x * (1 - cu),
                    ant=ant.pose(), roll=ph, x=c.r * ph, squash=sq.x)
        if cu < 0.04:
            p.feet = c.feet({li: (0, 0, 0) for li in range(14)})
        return dict(pose=p)
    return frames(n, step, snap)


def unroll(c, n=14):
    rock = PH.Spring(PH.hz(2.4), 0.25, x=0.16)
    cs = PH.Spring(PH.hz(1.5), 0.8, x=1.0)
    h = PH.Spring(PH.hz(3.5), 0.42)                   # the body's height on its legs, as it rises
    tilt = PH.Spring(PH.hz(3.0), 0.45)
    ant = PH.Antennae(ground=c.ag)
    st = dict(planted=False, t=0.0)
    clear = lambda cu: c.d.clearance * (1 - PM.smooth(cu)) ** 2

    def step(t, dt):
        rock.step(0.0, dt)
        cs.step(0.0 if t >= 0.3 else 1.0, dt)
        cu = min(1.0, max(0.0, cs.x))
        if cu < 0.2 and not st['planted']:
            st['planted'] = True
            h.x = clear(cu)
            h.v = 0.0
            tilt.v -= 0.7                              # the front legs take the weight first
            h.v += 0.45                                # and push it up
        if st['planted']:
            h.step(clear(cu), dt)
        tilt.step(0.0, dt)
        ant.step((0.2, 0.08, 0.2, -0.08), 0.0, dt, fold=cu)
        st['t'] = t

    def snap(t):
        cu = min(1.0, max(0.0, cs.x))
        env = PM.smooth((0.88 - cu) / 0.12) * PM.smooth((cu - 0.16) / 0.1)
        legs = None
        if env > 0:
            def legs(li, t=t, env=env):
                j, side = li // 2, li % 2
                ph = TAU * 3.2 * t - j * 0.9 + side * math.pi + 0.7 * math.sin(li * 2.3)
                return (0.5 * env * math.sin(ph), 0.35 * env * math.cos(ph), 0.3 * env * math.sin(ph + 1.0))
        p = PM.Pose(curl=cu, seq=0.45, roll=rock.x * PM.smooth(cu * 2 - 0.6), x=c.r * rock.x * PM.smooth(cu * 2 - 0.6),
                    legs=legs, ant=ant.pose(), tilt=tilt.x)
        if st['planted'] and cu < 0.2:
            p.lift = h.x - clear(cu)
            p.feet = c.feet({li: (0, 0, 0) for li in range(14)})
        return dict(pose=p)
    return frames(n, step, snap)


def roll(c, n=8):
    out = []
    for k in range(n):
        ph = TAU * k / n
        out.append(dict(pose=PM.Pose(curl=1.0, roll=ph, roll_axis=c.axis)))
    return out


# ---------------------------------------------------------------- the battle moves, on the spot
class Walker:
    """A standing bug pushed along its own x by its legs: x, v, the step phase (cycles, from the
    distance walked: feet stay planted at any speed), pitch on its legs from accelerations."""

    def __init__(self, c, stride=0.2, t0=0.0, direction=(1.0, 0.0)):
        self.c, self.stride = c, stride
        self.x = self.v = self.a = 0.0
        self.p = 0.0
        self.tilt = PH.Spring(PH.hz(3.0), 0.5)
        self.ant = PH.Antennae(ground=c.ag)
        self.hist = [(t0, 0.0, 0.0)]                   # (t, x, phase)
        self.t = t0
        self.dir = np.asarray(direction, float)        # its line of motion, in its own ground frame (x, z)

    def step(self, F, dt, u=0.0, impulse=0.0):
        a = F - 2.0 * self.v
        self.v += a * dt + impulse
        self.a = a + impulse / dt
        self.x += self.v * dt
        self.p += abs(self.v) * dt / self.stride
        self.t += dt
        self.hist.append((self.t, self.x, self.p))
        self.tilt.step(0.0, dt, 1.0 * self.a if not impulse else 0.0)
        if impulse:
            self.tilt.v += 0.56 * impulse
        self.tilt.x = min(0.22, max(-0.22, self.tilt.x))
        self.ant.step(_ant_targets(self.c, self.t * 0.9), self.a, dt)

    def feet(self, times, gait):
        H = np.array(self.hist)
        ts, xs, ps = H[:, 0], H[:, 1], H[:, 2]

        def phase(t):
            return float(np.interp(t, ts, ps, left=ps[0] + (t - ts[0]) * 1e-9, right=ps[-1] + (t - ts[-1]) * 1e-9))

        def disp(t):
            return float(np.interp(t, ts, xs)) * self.dir
        return gait.plan(times, phase, disp)


def ram(c, n=12):
    W = Walker(c)
    parts = PH.Particles(PH.G * SP.SCALE, seed=3)
    st = dict(hit=False, t=0.0)
    X_HIT = 0.3

    def step(t, dt):
        ev = None
        if t < 0.22:
            F = -3.0 if t < 0.15 else 0.0
        elif not st['hit']:
            F = 15.0
        elif t < st['thit'] + 0.12:
            F = -9.0 * np.sign(W.v) if abs(W.v) > 0.05 else -6 * W.v
        else:
            F = float(np.clip(-30 * W.x - 9 * W.v, -9, 9))
        imp = 0.0
        if not st['hit'] and W.x >= X_HIT and W.v > 0:
            st['hit'], st['thit'] = True, t
            imp = -1.5 * W.v
            nose = c.scr((W.x + c.front, 0.12, 0))
            parts.grit(nose[0], nose[1], -30, 10, n=6, spread=55)
            parts.dust(nose[0] - 3, -20, n=3)
            ev = 'hit'
        if 0.22 <= t < 0.22 + dt * 1.5:
            back = c.scr((W.x - 0.45, 0, 0))
            parts.dust(back[0], -25, n=2, spread=12)
        W.step(F, dt, impulse=imp)
        parts.step(dt)
        return ev

    def snap(t):
        return dict(t=W.t, x=W.x, tilt=W.tilt.x, ant=W.ant.pose(), parts=parts.snap())
    fr = frames(n, step, snap)
    gait = PH.Gait(duty=0.6, lag=0.1, height=0.06, neutral={0: -0.03, 1: -0.012})
    feet = W.feet([f['t'] for f in fr], gait)
    return [dict(pose=PM.Pose(x=f['x'], tilt=f['tilt'], ant=f['ant'], feet=c.feet(feet[k])), parts=f['parts'])
            for k, f in enumerate(fr)]


def hit(c, n=10):
    W = Walker(c)
    parts = PH.Particles(PH.G * SP.SCALE, seed=4)
    st = dict(phase=1)
    # the blow lands on its head before the first frame: that frame is the impact, held once
    W.step(0.0, DT, impulse=-2.3)
    W.tilt.v += 3.2
    head = c.scr((c.front, 0.14, 0))
    parts.grit(head[0], head[1], 30, 15, n=6, spread=50)

    def step(t, dt):
        if st['phase'] == 1:                            # skidding: the feet are dragged, not stepping
            F = -15.0 * np.sign(W.v)
            if abs(W.v) < 0.13:
                st['phase'] = 2
                W.v = 0.0
                F = 0.0
                rear = c.scr((W.x - 0.5, 0, 0))
                parts.dust(rear[0], -10, n=2, spread=10)
            elif int(round(t / dt)) % 4 == 0:
                rear = c.scr((W.x - 0.5, 0, 0))
                parts.dust(rear[0], -30, n=1, spread=8)
        else:
            F = float(np.clip(-30 * W.x - 9 * W.v, -8, 8)) if t > 0.4 else -6 * W.v
        x0 = W.x
        W.step(F, dt)
        if st['phase'] == 1:
            W.p -= abs(W.x - x0) / W.stride
            W.hist[-1] = (W.t, W.x, W.p)
        parts.step(dt)

    def snap(t):
        return dict(t=W.t, x=W.x, tilt=W.tilt.x, ant=W.ant.pose(), parts=parts.snap())
    fr = frames(n, step, snap)
    fr.insert(1, fr[0])
    fr = fr[:n]
    gait = PH.Gait(duty=0.6, lag=0.1, height=0.05, neutral={0: -0.03, 1: -0.012})
    feet = W.feet([f['t'] for f in fr], gait)
    return [dict(pose=PM.Pose(x=f['x'], tilt=f['tilt'], ant=f['ant'], feet=c.feet(feet[k])), parts=f['parts'])
            for k, f in enumerate(fr)]


def ko_legs(t, hz_=2.0, amp=1.0):
    """On its back: the legs kick in a back-to-front wave, left and right half a cycle apart."""
    def legs(li):
        j, side = li // 2, li % 2
        ph = TAU * hz_ * t + j * 0.85 + side * math.pi
        return (0.45 * amp * math.sin(ph), -0.7 + 0.35 * amp * math.cos(ph), 0.35 * amp * math.sin(ph + 0.6))
    return legs


def ko(c, n=12, period=1.0):
    rock = PH.Spring(PH.hz(1.6), 0.12)
    ant = PH.Antennae(ground=-9)

    def torque(t):                                     # the kicks' reaction on the dome
        e = 1e-3
        acc = 0.0
        for li in range(14):
            s = 1 if li % 2 == 0 else -1
            q0, q1, q2 = ko_legs(t - e)(li)[1], ko_legs(t)(li)[1], ko_legs(t + e)(li)[1]
            acc += s * (q2 - 2 * q1 + q0) / (e * e)
        return acc

    def step(t, dt):
        rock.step(0.0, dt, 0.09 * torque(t))
        u = t / period
        ant.step((0.4 * math.sin(TAU * 2 * u), 0.25, 0.4 * math.sin(TAU * 2 * u + 2), 0.25), 0.0, dt)

    def snap(t):
        return dict(pose=PM.Pose(flip=1.0, rock=KO_LEAN + rock.x, ant=ant.pose(), legs=ko_legs(t)))
    return PH.loop(n / FPS, FPS, step, snap, warm=6)


def victory(c, n=12):
    h = PH.Spring(PH.hz(4.0), 0.4)
    tilt = PH.Spring(PH.hz(3.0), 0.5)
    sq = PH.Spring(PH.hz(3.0), 0.42)
    ant = PH.Antennae(ground=c.ag)
    dl = PH.Spring(PH.hz(5), 0.3)                     # the legs, hanging and swinging in the air
    parts = PH.Particles(PH.G * SP.SCALE, seed=7)
    st = dict(mode='crouch', vy=0.0, w=0.0, a=0.0)

    def step(t, dt):
        a = 0.0
        if st['mode'] == 'crouch':
            v0 = h.v
            h.step(-0.04, dt)
            a = (h.v - v0) / dt
            if t >= 0.18:
                st['mode'], st['vy'] = 'air', 4.0
                a = (4.0 - h.v) / dt
                st['w'] = 0.7
                top = c.scr((0.1, c.y0 + 0.33 + h.x, 0))
                parts.sparkle(top[0], top[1], n=5, speed=(85, 115))
                foot = c.scr((0.0, 0, 0))
                parts.dust(foot[0] - 14, -14, n=1, spread=6)
                parts.dust(foot[0] + 14, 14, n=1, spread=6)
        elif st['mode'] == 'air':
            st['vy'] -= PH.G * dt
            h.x += st['vy'] * dt
            a = -PH.G
            tilt.x += st['w'] * dt
            dl.step(0.35, dt, -0.02 * a)
            if h.x <= 0 and st['vy'] < 0:
                st['mode'] = 'land'
                sq.v += 0.6 * -st['vy']
                h.x, h.v = 0.0, 0.25 * st['vy']
                tilt.v = st['w']
                a = -st['vy'] / dt * 0.25
                foot = c.scr((0.0, 0, 0))
                parts.dust(foot[0] - 15, -22, n=2, spread=10)
                parts.dust(foot[0] + 15, 22, n=2, spread=10)
        else:
            v0 = h.v
            h.step(0.0, dt)
            a = (h.v - v0) / dt
            tilt.step(0.0, dt)
            dl.step(0.0, dt)
        sq.step(0.0, dt)
        ant.step((0.25, 0.12, 0.25, -0.12), a * 0.3, dt)
        parts.step(dt)
        st['a'] = a

    def snap(t):
        p = PM.Pose(lift=h.x, tilt=tilt.x, ant=ant.pose(), squash=sq.x)
        if st['mode'] == 'air':
            k = dl.x
            p.legs = lambda li, k=k: (0.12 * (1 if li % 2 else -1), -k, 0.4 * k)
        else:
            p.feet = c.feet({li: (0, 0, 0) for li in range(14)})
        return dict(pose=p, parts=parts.snap())
    return frames(n, step, snap)


def anims(design):
    """Every animation as a list of frames: dict(pose=Pose, yaw=view yaw (turn only),
    parts=particle snapshots (px from the ground point, y up))."""
    c = ctx(design)
    return dict(turn=idle(c, 1.0, 24, turn=True), idle=idle(c), walk=walk(c), roll_up=roll_up(c), unroll=unroll(c),
                roll=roll(c), ram=ram(c), hit=hit(c), ko=ko(c), victory=victory(c))


def speeds(design):
    """Ground speeds (px/s along the screen) to move the in-place loops by."""
    c = ctx(design)
    fwd = c.V @ np.array((1.0, 0, 0))
    return dict(walk=round(float(WALK_STRIDE / WALK_T * fwd[0] * SP.SCALE), 2),
                roll=round(float(TAU * c.r / ROLL_T * SP.SCALE), 2))
