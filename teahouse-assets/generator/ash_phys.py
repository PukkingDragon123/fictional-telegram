"""Physics for the hut's animation: everything that moves is simulated, not waved.

Fixed-timestep integration (DT = 1/240 s), sampled at the sprite's frame rate. Loops are made seamless
by simulating the steady state of a damped system under periodic forcing (several loops of warm-up,
then the last loop is kept), or - for particles - by integrating each particle of a periodic emission
schedule from its own birth, so the set alive at time t is the same in every loop.

  pendulum()      a hanging thing as a damped pendulum (length in px, 1 px ~ 1 cm), kicked by gusts
  pendulum_kick() the same thing at rest, pushed once: anticipation, swing, damped settle
  spring_noise()  a damped spring driven by random impulses (flame lean, flame height)
  particles()     emitted particles with velocity, gravity/buoyancy, drag and turbulence
  ring_angles()   a struck thing rocking: anticipation -> impact -> overshoot -> damped settle
  hop()           a set-down thing hopping when touched: squash, lift, fall, land, overshoot, settle
  swing_render()  a hanging sprite rotated round its top pivot (row shear, pixels kept whole)
"""
import math
import random

import numpy as np

from pixel import Canvas

DT = 1.0 / 240.0
G = 980.0                      # px/s^2 at 1 px ~ 1 cm


def _gust_force(t, T, gusts):
    """Periodic forcing: smooth pulses (raised cosine) at fixed times in the loop."""
    f = 0.0
    for (t0, dur, a) in gusts:
        d = (t - t0) % T
        if d < dur:
            f += a * 0.5 * (1 - math.cos(2 * math.pi * d / dur))
    return f


def pendulum(n, fps, length=30.0, seed=0, strength=1.0, zeta=0.09, gusts=None):
    """Angles (radians) of a damped pendulum of `length` px for n frames at fps, kicked by a couple of
    draughts per loop. Steady state of a periodically forced damped oscillator: seamless."""
    rng = random.Random(seed)
    T = n / fps
    w0 = math.sqrt(G / max(4.0, length))
    if gusts is None:
        gusts = [(rng.uniform(0, T), rng.uniform(0.12, 0.3), rng.choice((-1, 1)) * rng.uniform(0.6, 1.0) * strength * w0 * w0 * 0.08)
                 for _ in range(rng.randint(1, 2))]
    th, om, t = 0.0, 0.0, 0.0
    steps = int(round(T / DT))
    out = []
    for loop in range(8):
        for s in range(steps):
            if loop == 7 and s % int(round(steps / n)) == 0 and len(out) < n:
                out.append(th)
            a = -w0 * w0 * math.sin(th) - 2 * zeta * w0 * om + _gust_force(t, T, gusts)
            om += a * DT
            th += om * DT
            t += DT
    return np.array(out[:n])


def pendulum_kick(n, fps, length=30.0, push=0.5, zeta=0.12, amp=0.22):
    """At rest, pushed once (a click): a small anticipation the other way, the swing, then a damped
    settle back to rest. Angles for n frames (not a loop)."""
    w0 = math.sqrt(G / max(4.0, length))
    th, om, t = 0.0, 0.0, 0.0
    out = []
    every = int(round(1.0 / fps / DT))
    for s in range(n * every):
        if s % every == 0:
            out.append(th)
        f = 0.0
        if t < 0.06:
            f = -push * w0 * w0 * 0.6                                 # the hand meets it: it gives a little
        elif t < 0.16:
            f = push * w0 * w0 * 4.0                                  # then the shove
        a = -w0 * w0 * math.sin(th) - 2 * zeta * w0 * om + f
        om += a * DT
        th += om * DT
        t += DT
    out = np.array(out[:n])
    return out / (np.abs(out).max() or 1.0) * amp


def spring_noise(n, fps, freq=3.0, zeta=0.35, kicks=10, seed=0, amp=1.0):
    """A damped spring (natural frequency freq Hz) driven by random impulses at fixed times in the
    loop: turbulent, never a sine. Returns n samples, seamless, scaled so the peak is ~amp."""
    rng = random.Random(seed)
    T = n / fps
    w0 = 2 * math.pi * freq
    imp = [(rng.uniform(0, T), rng.gauss(0, 1)) for _ in range(kicks)]
    x, v, t = 0.0, 0.0, 0.0
    steps = int(round(T / DT))
    every = max(1, int(round(steps / n)))
    out = []
    for loop in range(8):
        for s in range(steps):
            if loop == 7 and s % every == 0 and len(out) < n:
                out.append(x)
            for (ti, j) in imp:
                if ((t - ti) % T) < DT:
                    v += j * w0
            a = -w0 * w0 * x - 2 * zeta * w0 * v
            v += a * DT
            x += v * DT
            t += DT
    out = np.array(out[:n])
    pk = np.abs(out).max() or 1.0
    return out / pk * amp


def driven_pendulum(n, fps, length, force, zeta=0.1):
    """A damped pendulum pushed by force(t) (angular acceleration, periodic over the loop - e.g. the
    clearing's wind as it gusts past): steady state after warm-up loops, sampled to n frames: seamless."""
    T = n / fps
    w0 = math.sqrt(G / max(4.0, length))
    th, om, t = 0.0, 0.0, 0.0
    steps = int(round(T / DT))
    every = max(1, int(round(steps / n)))
    out = []
    for loop in range(8):
        for s_ in range(steps):
            if loop == 7 and s_ % every == 0 and len(out) < n:
                out.append(th)
            a = -w0 * w0 * math.sin(th) - 2 * zeta * w0 * om + force(t % T)
            om += a * DT
            th += om * DT
            t += DT
    return np.array(out[:n])


def particles(n, fps, rate, life, spawn, accel=(0.0, -40.0), drag=1.5, turb=20.0, seed=0, max_slots=200, field=None):
    """A periodic emission of particles, integrated from birth. spawn(rng) -> (x, y, vx, vy) at birth;
    accel (ax, ay) px/s^2 (negative y = up: buoyancy; positive = gravity); drag per second (linear,
    toward still air); turb: strength of random impulses. Returns per frame a list of (x, y, age 0..1,
    slot). Seamless: slot k is born at k / rate into the loop with the same parameters every loop, and
    each particle is integrated from its own birth, so frame f sees the same set in every loop."""
    T = n / fps
    slots = min(max_slots, max(1, int(round(rate * T))))
    every = T / slots
    step = DT * 2
    frames = [[] for _ in range(n)]
    for k in range(slots):
        r = random.Random(seed * 1000 + k)
        x, y, vx, vy = spawn(r)
        tb = k * every
        L = life * r.uniform(0.75, 1.2)
        kicks = sorted((r.uniform(0, L), r.gauss(0, 1) * turb, r.gauss(0, 1) * turb * 0.3) for _ in range(max(1, int(L * 6))))
        traj = []
        age, ki = 0.0, 0
        while age <= L + step:
            traj.append((x, y))
            while ki < len(kicks) and kicks[ki][0] <= age:
                vx += kicks[ki][1]
                vy += kicks[ki][2]
                ki += 1
            fx, fy = field((tb + age) % T, x, y) if field else (0.0, 0.0)     # e.g. the wind where it is now
            vx += (accel[0] + fx - drag * vx) * step
            vy += (accel[1] + fy - drag * vy) * step
            x += vx * step
            y += vy * step
            age += step
        for fi in range(n):
            a = (fi / fps - tb) % T
            while a < L:
                j = min(len(traj) - 1, int(a / step))
                frames[fi].append((traj[j][0], traj[j][1], a / L, k))
                a += T
    return frames


def ring_angles(n, fps, peak=0.22, freq=5.0, zeta=0.16):
    """A struck thing rocking on its foot: one frame of anticipation (it dips the other way under the
    hand), the impact throw, overshoot and a damped settle (a spring), n frames from rest to rest."""
    w0 = 2 * math.pi * freq
    th, om, t = 0.0, 0.0, 0.0
    every = int(round(1.0 / fps / DT))
    out = []
    for s in range(n * every):
        if s % every == 0:
            out.append(th)
        f = 0.0
        if t < 0.04:
            f = -peak * w0 * w0 * 0.8
        elif t < 0.09:
            f = peak * w0 * w0 * 5.0
        a = -w0 * w0 * th - 2 * zeta * w0 * om + f
        om += a * DT
        th += om * DT
        t += DT
    out = np.array(out[:n])
    out = out / (np.abs(out).max() or 1.0) * peak
    out[-1] = 0.0
    return out


def hop(n, fps, height=5.0, k=9.0, zeta=0.25):
    """A set-down thing touched: it squashes (anticipation), springs up under gravity, lands, squashes
    on the impact and overshoots back, settling. Returns per frame (lift px, squash -1..1)."""
    out = []
    every = int(round(1.0 / fps / DT))
    v0 = math.sqrt(2 * G * 0.25 * height)                         # a light hop: gravity scaled for the size
    g = G * 0.25
    y, vy, sq, vs, t, phase = 0.0, 0.0, 0.0, 0.0, 0.0, 'anti'
    w0 = 2 * math.pi * k
    for s in range(n * every):
        if s % every == 0:
            out.append((y, sq))
        if phase == 'anti':
            sq = -min(1.0, t / 0.06) * 0.6
            if t >= 0.08:
                phase, vy, vs = 'air', v0, 0.0
        elif phase == 'air':
            vy -= g * DT
            y += vy * DT
            a = -w0 * w0 * sq - 2 * zeta * w0 * vs
            vs += a * DT
            sq += vs * DT
            if y <= 0 and vy < 0:
                y = 0.0
                phase = 'land'
                vs = -abs(vy) / v0 * w0 * 0.6                     # the impact drives the squash
        else:
            a = -w0 * w0 * sq - 2 * zeta * w0 * vs
            vs += a * DT
            sq += vs * DT
        t += DT
    out[-1] = (0.0, 0.0)
    return out[:n]


def swing_render(spr, theta, pad=6, pivot_x=None):
    """Rotate a hanging sprite round its top pivot by theta (radians): each row slides sideways by
    r*sin(theta) and rises by r*(1-cos(theta)); pixels stay whole."""
    W, H = spr.w + 2 * pad, spr.h + 1
    cv = Canvas(W, H)
    px = spr.w / 2 if pivot_x is None else pivot_x
    s, c = math.sin(theta), math.cos(theta)
    for y in range(spr.h):
        dx = int(round(y * s))
        dy = int(round(y * (1 - c)))
        row = spr.a[y]
        m = row[:, 3] > 0
        if not m.any():
            continue
        xs = np.nonzero(m)[0]
        xd = xs + pad + dx
        ok = (xd >= 0) & (xd < W)
        cv.a[y - dy, xd[ok]] = row[xs[ok]]
    return cv


def swing_pad(h, amp):
    """Side room a sprite h px tall needs to swing amp radians."""
    return int(math.ceil(h * math.sin(min(1.2, amp)))) + 2


def swing_frames(spr, n=24, fps=12, length=None, seed=0, strength=1.0, pad=6, cap=None):
    L = length or max(12.0, spr.h * 1.2)
    th = pendulum(n, fps, L, seed, strength)
    if cap is not None and np.abs(th).max() > cap:                 # a linear system: scaling stays physical
        th = th / np.abs(th).max() * cap
    return [swing_render(spr, t, pad) for t in th]


def swing_react(spr, n=24, fps=12, length=None, amp=0.2, pad=6):
    L = length or max(12.0, spr.h * 1.2)
    th = pendulum_kick(n, fps, L, amp=amp)
    return [swing_render(spr, t, pad) for t in th]


def hop_set(spr, n=14, fps=14, height=4.0):
    """(idle frame, react frames) on one canvas, so the prop does not jump when the state changes."""
    fr = hop_frames(spr, n, fps, height)
    return fr[-1], fr


def hop_frames(spr, n=14, fps=14, height=4.0):
    """The hop() motion applied to a standing sprite: lifted by whole pixels, squashed by dropping a
    middle row (or stretched by doubling one) - shapes stay crisp."""
    H = spr.h + int(math.ceil(height)) + 3
    out = []
    for (y, sq) in hop(n, fps, height):
        a = spr.a
        rows = list(range(spr.h))
        mid = spr.h // 2
        if sq < -0.15 and spr.h > 6:
            rows = rows[:mid] + rows[mid + 1:]                          # squash: one row out
        elif sq > 0.15:
            rows = rows[:mid] + [mid] + rows[mid:]                      # stretch: one row twice
        cv = Canvas(spr.w + 2, H)
        top = H - len(rows) - int(round(y))
        for i, r in enumerate(rows):
            m = a[r][:, 3] > 0
            xs = np.nonzero(m)[0]
            if len(xs) and 0 <= top + i < H:
                cv.a[top + i, xs + 1] = a[r][xs]
        out.append(cv)
    return out
