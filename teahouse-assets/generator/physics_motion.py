"""Physics for sprite motion: what moves is simulated, not hand-waved with sine waves.

Everything runs on a fixed 120 Hz step (SUB) and is sampled at the animation's fps, so the pixels stay
crisp (callers round to whole pixels) and the timing does not depend on the frame rate.

  * Track(n, fps, loop)          the time base of one animation: n frames at fps; loop=True makes every
                                  simulation on it periodic (it is run for several warm-up loops until it
                                  settles into its steady state, and the tiny remaining seam is spread out
                                  over the loop), so looping animations close exactly.
  * spring(...)                   a damped spring (critically / under-damped) chasing a target, kicked by
                                  velocity impulses and pushed by an extra force (event driven).
  * follow(...)                   secondary motion: a spring dragged along by its parent's acceleration
                                  (ears, tails, fins, ribbons, feathers lag, overshoot and settle).
  * hop(...)                      a body on a springy contact: anticipation crouch, a launch impulse,
                                  a ballistic flight under gravity, a landing that compresses the contact
                                  spring (the squash), a decaying rebound and a settle. Returns the height
                                  (up +, negative = squashed into the ground) and the velocity.
  * squash_scale(...)             volume-preserving squash and stretch factors from that state.
  * drag_motion(...)              exact ballistic motion with linear drag and a constant acceleration
                                  (gravity down, or buoyancy up for embers and smoke).
  * Bouncer                       a particle integrated at 120 Hz that falls, hits a floor y(x), bounces
                                  with restitution and friction, and comes to rest.
  * emitted(...)                  ages of periodically spawned particles at a moment (seamless in loops).
  * noise1(...)                   smooth 1D value noise for turbulence.
"""
import math
import random

import numpy as np

SUB = 120                    # simulation steps per second


class Track:
    """The time base of one animation: n frames at fps, looping or one-shot."""

    def __init__(self, n, fps, loop=True):
        assert SUB % fps == 0, fps
        self.n, self.fps, self.loop = n, fps, loop
        self.spf = SUB // fps                 # sim steps per frame
        self.N = n * self.spf
        self.T = n / fps                      # length in seconds
        self.dt = 1.0 / SUB
        self.t = np.arange(self.N) / SUB

    def frames(self, arr):
        """Sample a fine (per sim step) array at the frames."""
        return np.asarray(arr)[::self.spf][:self.n]

    def arr(self, v):
        """A scalar, an array or a function of time -> a fine array."""
        if callable(v):
            return np.array([v(t) for t in self.t], float)
        if np.isscalar(v):
            return np.full(self.N, float(v))
        a = np.asarray(v, float)
        assert len(a) == self.N
        return a

    def step_of(self, t):
        return int(round(t * SUB)) % self.N if self.loop else int(round(t * SUB))

    def deriv(self, a):
        a = np.asarray(a, float)
        if self.loop:
            return (np.roll(a, -1) - np.roll(a, 1)) * SUB / 2
        return np.gradient(a) * SUB

    def accel(self, a):
        a = np.asarray(a, float)
        if self.loop:
            return (np.roll(a, -1) - 2 * a + np.roll(a, 1)) * SUB * SUB
        d = np.gradient(np.gradient(a)) * SUB * SUB
        return d


def _kick_map(tr, kicks):
    m = {}
    for t, dv in kicks:
        s = tr.step_of(t)
        if 0 <= s < tr.N:
            m[s] = m.get(s, 0.0) + dv
    return m


def _close_seam(tr, x, x_next0):
    """Spread the (tiny, after warm-up) difference between the end of the loop and its start."""
    d = x_next0 - x[0]
    return x - d * np.arange(tr.N) / tr.N


def spring(tr, target=0.0, freq=3.0, zeta=0.5, kicks=(), force=None, x0=None, v0=0.0, warm=10):
    """A damped spring x'' = w^2 (target - x) - 2 zeta w x' + force, kicked by [(t, dv)]. freq in Hz.
    Returns the fine array of x."""
    tgt = tr.arr(target)
    frc = tr.arr(force) if force is not None else np.zeros(tr.N)
    km = _kick_map(tr, kicks)
    w = 2 * math.pi * freq
    dt = tr.dt
    x = tgt[0] if x0 is None else x0
    v = v0
    passes = warm + 1 if tr.loop else 1
    out = np.zeros(tr.N)
    for p in range(passes):
        for s in range(tr.N):
            out[s] = x
            if s in km:
                v += km[s]
            a = w * w * (tgt[s] - x) - 2 * zeta * w * v + frc[s]
            v += a * dt
            x += v * dt
    if tr.loop:
        out = _close_seam(tr, out, x)
    return out


def follow(tr, parent_acc, freq=4.0, zeta=0.3, gain=1.0, target=0.0, kicks=()):
    """Secondary motion: a spring whose root is carried by something accelerating at parent_acc; it lags
    behind (displacement opposite to the acceleration), overshoots and settles."""
    return spring(tr, target, freq, zeta, kicks=kicks, force=-gain * np.asarray(parent_acc, float))


def smoothstep(e0, e1, x):
    k = min(1.0, max(0.0, (x - e0) / (e1 - e0))) if e1 != e0 else float(x >= e1)
    return k * k * (3 - 2 * k)


def hop(tr, launches=(), crouches=(), g=320.0, freq=6.0, zeta=0.32, kicks=(), warm=6):
    """A body standing on a springy contact.
    launches: [(t, v)] - at time t the legs push off with upward speed v (px/s);
    crouches: [(t0, t1, depth, t2)] - the rest height eases down by depth px between t0 and t1 (the
              anticipation crouch) and is held until t2 (usually the launch), then back to 0;
    kicks:    [(t, dv)] extra velocity impulses (e.g. a jolt, a recoil).
    Contact (y <= 0): the contact spring pushes toward the rest height (gravity is balanced by its
    preload). Airborne (y > 0): gravity only. Landing hard compresses the spring below 0 (the squash)
    and it rebounds, maybe into a smaller hop. Returns (y, v) fine arrays (y up +, px)."""
    rest = np.zeros(tr.N)
    for (t0, t1, d, t2) in crouches:
        for s in range(tr.N):
            t = tr.t[s]
            if tr.loop:                      # crouches may wrap round the loop
                t = t if t >= t0 - 1e-9 else t + tr.T
            if t0 <= t < t2:                  # released at the launch: the legs have pushed off
                rest[s] = min(rest[s], -d * smoothstep(t0, t1, t))
    lm = _kick_map(tr, [(t, v) for t, v in launches])
    km = _kick_map(tr, kicks)
    w = 2 * math.pi * freq
    dt = tr.dt
    y, v = 0.0, 0.0
    Y, V = np.zeros(tr.N), np.zeros(tr.N)
    for p in range(warm + 1 if tr.loop else 1):
        for s in range(tr.N):
            Y[s], V[s] = y, v
            if s in lm and y <= 0.5:
                v = lm[s]
                y = max(y, 1e-3)
            if s in km:
                v += km[s]
            if y > 0.0:
                a = -g
            else:
                a = w * w * (rest[s] - y) - 2 * zeta * w * v
            v += a * dt
            y += v * dt
    if tr.loop:
        Y = _close_seam(tr, Y, y)
    return Y, V


def squash_scale(y, v, height, stretch_k=0.0012, max_stretch=0.10, max_squash=0.16):
    """Volume-preserving squash and stretch: compression below the contact (y < 0) squashes the body
    (sy < 1), speed in the air stretches it along the motion (sy > 1). Returns (sx, sy)."""
    if y < 0:
        sy = 1.0 - min(max_squash, -y / height)
    else:
        sy = 1.0 + min(max_stretch, abs(v) * stretch_k)
    return 1.0 / sy, sy


def drag_motion(t, p0, v0, acc, c):
    """Exact position and velocity after t seconds under a constant acceleration with linear drag c (1/s).
    p0, v0, acc are (x, y) tuples."""
    out_p, out_v = [], []
    for p, vv, a in zip(p0, v0, acc):
        if c < 1e-6:
            out_p.append(p + vv * t + 0.5 * a * t * t)
            out_v.append(vv + a * t)
        else:
            vt = a / c
            e = math.exp(-c * t)
            out_p.append(p + vt * t + (vv - vt) * (1 - e) / c)
            out_v.append(vt + (vv - vt) * e)
    return tuple(out_p), tuple(out_v)


class Bouncer:
    """A particle falling under gravity with drag, bouncing off a floor (screen y grows downward) with
    restitution and friction, then lying still. Integrated once at 120 Hz; at(age) samples it."""

    def __init__(self, p0, v0, g=260.0, drag=0.4, floor=None, rest=0.35, fric=0.55, life=1.5):
        self.life = life
        n = int(life * SUB) + 2
        x, y = p0
        vx, vy = v0
        dt = 1.0 / SUB
        self.P = np.zeros((n, 2))
        self.landed = np.zeros(n, bool)
        down = False
        for i in range(n):
            self.P[i] = (x, y)
            self.landed[i] = down
            if down:
                continue
            vx -= vx * drag * dt
            vy += (g - vy * drag) * dt
            x += vx * dt
            y += vy * dt
            if floor is not None:
                fy = floor(x)
                if y >= fy and vy > 0:
                    y = fy
                    vy = -vy * rest
                    vx *= fric
                    if abs(vy) < 18.0:
                        down = True

    def at(self, age):
        i = min(len(self.P) - 1, max(0, int(round(age * SUB))))
        return self.P[i], self.landed[i]


def window_peak(tr, arr, f, low=True):
    """The extreme of arr inside frame f's time window (half a frame either side): a hit that happens
    between two frames still shows on one of them."""
    s = f * tr.spf
    h = tr.spf // 2
    idx = [(s + k) % tr.N for k in range(-h, h + 1)] if tr.loop else \
        [min(tr.N - 1, max(0, s + k)) for k in range(-h, h + 1)]
    w = np.asarray(arr)[idx]
    return float(w.min() if low else w.max())


def emitted(sec, spawns, life, period=None):
    """Ages of spawned particles at time sec: spawns = [t0, ...]; in a loop of `period` seconds every spawn
    repeats each period (so a particle born near the end carries over the seam). Yields (index, age)."""
    for i, t0 in enumerate(spawns):
        if period:
            age = (sec - t0) % period
            while age < life:
                yield i, age
                age += period
        else:
            age = sec - t0
            if 0 <= age < life:
                yield i, age


def noise1(seed, t):
    """Smooth value noise in [-1, 1] along t (one knot per unit), cubic-interpolated."""
    i = math.floor(t)
    f = t - i
    a = random.Random(seed * 7919 + i).uniform(-1, 1)
    b = random.Random(seed * 7919 + i + 1).uniform(-1, 1)
    u = f * f * (3 - 2 * f)
    return a + (b - a) * u


def turbulent(seed, age, amp, freq=2.0):
    """A turbulent sideways drift (px) that builds up with age: integrated smooth noise, not a sine."""
    return amp * (noise1(seed, age * freq) - noise1(seed, 0.0)) * min(1.0, age / 0.25)
