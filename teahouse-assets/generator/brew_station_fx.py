"""What moves in the brewer's view, simulated (physics_motion), never sine-bobbed:

  steam      kettle steam: puffs leave the spout with the boil's push, rise on buoyancy against air
             drag, wander on integrated turbulence, are drawn left by the furnace flue's draught and
             shoved by the door draughts; each puff spreads and thins as it ages. The boil itself is a
             spring kicked by bursting bubbles, so the puffs come in chuffs.
  smoke      a thin smoke escaping the crown of the furnace arch: buoyant, it climbs the stone face,
             hits the overhang of the top slab and spreads sideways along it before it fades.
  brazier    the coals behind the draught door and under the kettle breathe: a spring kicked by the
             draughts drives their glow; sparks jump from the gap on the strong gusts, rise hot and
             cool from yellow to red as they slow.
  lanterns   two paper lanterns on long cords: damped pendulums kicked by the draughts from the doorway
             (the nearer one harder), their tassels lagging behind on their own springs; the paper
             glows and its flame shivers.
  herbs      bundles of drying herbs hung from the beam just over your head (dark, near, framing the
             top): pendulums on their strings, the sprigs swinging on after them (follow springs).
  motes      dust in the window light: settling under drag, wandering on slow turbulence, pushed by the
             gusts; they only shine while they are inside the light.

Everything is on one 96-frame, 10 fps loop (9.6 s), so all of it closes seamlessly.
"""
import math
import numpy as np

import physics_motion as PM
import brew_station_kit as K
from brew_station_kit import W, H, F, VPX, VPY, Yh, proj

FPS = 10
LOOP = 96
T = LOOP / FPS
B4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], float) + 0.5) / 16

# draughts from the doorway on the right: (time s, strength)
GUSTS = [(0.7, 1.0), (2.9, 0.45), (4.4, 0.8), (6.8, 0.55), (8.3, 0.9)]


def bayer(h, w, x0=0, y0=0):
    yy, xx = np.mgrid[0:h, 0:w]
    return B4[(yy + y0) % 4, (xx + x0) % 4]


def pnoise(seed, t, rate, period=T):
    """periodic smooth value noise in [-1, 1] (knots wrap round the loop)"""
    M = max(1, int(round(period * rate)))
    u = (t % period) * M / period
    i = math.floor(u)
    f = u - i
    r = np.random.default_rng
    a = r(seed * 1000 + (i % M)).uniform(-1, 1)
    b = r(seed * 1000 + ((i + 1) % M)).uniform(-1, 1)
    s = f * f * (3 - 2 * f)
    return a + (b - a) * s


def gust_force(t, width=0.45):
    """the draught pressure at time t: a quick rise and a slow fall after each gust (periodic)"""
    v = 0.0
    for (tg, s) in GUSTS:
        d = (t - tg) % T
        if d < 4.0:
            v += s * (d / width) * math.exp(1 - d / width)
    return v


def track():
    return PM.Track(LOOP, FPS, loop=True)


def _box(x0, y0, w, h):
    return dict(x=int(x0), y=int(y0), w=int(w), h=int(h))


# ================================================================ particles (steam, smoke)
def _trajectories(spawns, lives, p0s, v0s, acc_fn, drag, turb, ceiling=None, dt=1 / 60):
    """integrate each particle once from its birth over its life (explicit Euler at 60 Hz) in
    absolute loop time, so time-varying forces (draughts) act on it; returns list of arrays (n,2)."""
    out = []
    for i, (t0, life) in enumerate(zip(spawns, lives)):
        n = int(life / dt) + 2
        P = np.zeros((n, 2))
        x, y = p0s[i]
        vx, vy = v0s[i]
        for k in range(n):
            P[k] = (x, y)
            age = k * dt
            ax, ay = acc_fn(t0 + age, age, i)
            # integrated turbulence: a wandering push, its strength growing as the puff slows
            ax += turb[0] * pnoise(i * 3 + 1, age, 1.6, 64.0)
            ay += turb[1] * pnoise(i * 3 + 2, age, 1.3, 64.0)
            vx += (ax - drag * vx) * dt
            vy += (ay - drag * vy) * dt
            x += vx * dt
            y += vy * dt
            if ceiling is not None:
                cy = ceiling(x)
                if y < cy:
                    y = cy
                    if vy < 0:
                        # it meets the slab: the upward push turns into a sideways spread
                        vx += math.copysign(min(abs(vy) * 0.6, 14.0), vx if abs(vx) > 0.5 else (1 if i % 2 else -1))
                        vy = 0.0
        out.append(P)
    return out


def _density_frames(box, parts, n=LOOP):
    """parts: list of (spawns, lives, traj, radius_fn(age, life), amp_fn(age, life, i)); returns per-frame
    density arrays over box"""
    bw, bh = box['w'], box['h']
    yy, xx = np.mgrid[0:bh, 0:bw]
    frames = []
    for f in range(n):
        t = f / FPS
        D = np.zeros((bh, bw))
        for (spawns, lives, traj, rad, amp) in parts:
            for i, age in PM.emitted(t, spawns, max(lives), period=T):
                if age >= lives[i]:
                    continue
                k = min(len(traj[i]) - 1, int(age * 60))
                px, py = traj[i][k]
                px -= box['x']
                py -= box['y']
                r = rad(age, lives[i])
                a = amp(age, lives[i], i)
                if a <= 0.01:
                    continue
                R = int(r * 2.6) + 1
                x0, x1 = max(0, int(px) - R), min(bw, int(px) + R + 1)
                y0, y1 = max(0, int(py) - R), min(bh, int(py) + R + 1)
                if x0 >= x1 or y0 >= y1:
                    continue
                d2 = (xx[y0:y1, x0:x1] + 0.5 - px) ** 2 + (yy[y0:y1, x0:x1] + 0.5 - py) ** 2
                D[y0:y1, x0:x1] += a * np.exp(-d2 / (2 * r * r))
        frames.append(D)
    return frames


def _quant(D, box, pals, thr, warm_split=None):
    """density -> pixel-art RGBA: a few hard tones, Bayer-dithered only at the tone edges"""
    bh, bw = D.shape
    bt = bayer(bh, bw, box['x'], box['y'])
    out = np.zeros((bh, bw, 4), np.uint8)
    yy = np.mgrid[0:bh, 0:bw][0] + box['y']
    d = D + (bt - 0.5) * 0.16
    for li, th in enumerate(thr):
        sel = d > th
        if warm_split is None:
            c = np.array(pals[0][li])
            out[sel] = c
        else:
            # lower (near the lamp and the brazier) warm, higher cool, a dithered seam between
            warm = (yy + (bt - 0.5) * 10) > warm_split
            for wi, pal in ((1, pals[1]), (0, pals[0])):
                s2 = sel & (warm == bool(wi))
                out[s2] = np.array(pal[li])
    return out


STEAM_COOL = [(118, 122, 146, 56), (156, 162, 186, 96), (200, 204, 222, 140), (234, 236, 244, 184)]
STEAM_WARM = [(156, 128, 120, 64), (196, 172, 160, 108), (230, 212, 196, 150), (250, 240, 226, 196)]


def steam(spots, rng):
    tr = track()
    sx, sy = spots['kettle_spout']
    lx, ly = spots['kettle_lid']
    box = _box(150, 6, 200, 166)
    # the boil: a spring kicked by bursting bubbles; its excess drives the puffs
    kicks = []
    t = 0.05
    while t < T:
        kicks.append((t, rng.uniform(2.0, 4.5)))
        t += rng.uniform(0.28, 0.75)
    boil = PM.spring(tr, target=0.0, freq=2.2, zeta=0.35, kicks=kicks)
    boil = 0.75 + 0.9 * np.clip(boil, -0.2, 1.2)

    def boil_at(tt):
        return float(boil[int(round(tt * PM.SUB)) % tr.N])

    def acc(tt, age, i):
        # buoyancy up, the flue's draw to the left (stronger as the puff rises toward the hood), the
        # doorway draughts pushing left too
        return (-5.0 - 9.0 * gust_force(tt), -26.0)

    # spout: dense, fast puffs
    dt_s = 0.055
    sp = list(np.arange(0, T, dt_s))
    lv = [rng.uniform(2.6, 3.6) for _ in sp]
    p0 = [(sx + rng.uniform(-0.6, 0.6), sy + rng.uniform(-0.6, 0.6)) for _ in sp]
    st = [boil_at(t0) for t0 in sp]
    v0 = [(rng.normal(13, 3) * s_, rng.normal(-12, 3) * s_) for s_ in st]
    tj = _trajectories(sp, lv, p0, v0, acc, drag=1.5, turb=(16.0, 7.0))

    def rad(age, life):
        return 0.8 + 5.2 * (age / life) ** 0.8

    def amp(age, life, i):
        # right at the spout the vapour is too hot to see: it shows once it has cooled a finger's width out
        fin = min(1.0, max(0.0, (age - 0.08) / 0.22))
        # the puff spreads (radius grows) and so thins; what it carries also mixes away
        return 0.62 * st[i] * fin * (1 - age / life) ** 1.1

    # lid: wisps escaping round the lid, weaker
    sp2 = list(np.arange(0.11, T, 0.21))
    lv2 = [rng.uniform(1.0, 1.6) for _ in sp2]
    p02 = [(lx + rng.uniform(-7, 7), ly + 3 + rng.uniform(-1, 1)) for _ in sp2]
    v02 = [(rng.normal(0, 2), rng.normal(-6, 2)) for _ in sp2]
    tj2 = _trajectories(sp2, lv2, p02, v02, acc, drag=1.8, turb=(10.0, 5.0))

    def amp2(age, life, i):
        return 0.55 * min(1.0, age / 0.2) * (1 - age / life) ** 1.5

    def rad2(age, life):
        return 0.8 + 2.0 * (age / life)

    Ds = _density_frames(box, [(sp, lv, tj, rad, amp), (sp2, lv2, tj2, rad2, amp2)])
    frames = [_quant(D, box, (STEAM_COOL, STEAM_WARM), (0.16, 0.42, 0.85, 1.5), warm_split=sy - 26) for D in Ds]
    return dict(name='kettle_steam', frames=frames, **box)


SMOKE = [(92, 88, 102, 44), (118, 114, 126, 70), (146, 140, 150, 96)]
SMOKE_W = [(124, 86, 74, 50), (156, 112, 88, 76), (186, 140, 104, 100)]


def furnace_smoke(mouth_box, slab_y, rng):
    mx, my, mw, mh = mouth_box
    cx = mx + mw / 2
    box = _box(mx - 20, slab_y - 40, mw + 40, my - slab_y + 48)
    # two thin threads, from either shoulder of the arch crown
    sp = list(np.arange(0.0, T, 0.07))
    lv = [rng.uniform(1.4, 2.0) for _ in sp]
    src = [(cx - 9, my + 3), (cx + 7, my + 2)]
    p0 = [(src[k % 2][0] + rng.uniform(-1, 1), src[k % 2][1]) for k in range(len(sp))]
    v0 = [(rng.normal(0, 1.5), rng.normal(-10, 2)) for _ in sp]

    def acc(tt, age, i):
        return (-2.0 - 4.0 * gust_force(tt), -24.0)

    tj = _trajectories(sp, lv, p0, v0, acc, drag=2.0, turb=(12.0, 4.0))

    def rad(age, life):
        return 0.6 + 1.4 * (age / life)

    def amp(age, life, i):
        return 0.5 * min(1.0, age / 0.25) * (1 - age / life) ** 1.3

    Ds = _density_frames(box, [(sp, lv, tj, rad, amp)])
    frames = [_quant(D, box, (SMOKE, SMOKE_W), (0.35, 0.8, 1.4), warm_split=my - 12) for D in Ds]
    # the smoke goes up in front of the stone, never in front of the opening it comes out of
    return dict(name='furnace_smoke', frames=frames, **box)


# ================================================================ brazier coals + sparks
def brazier_glow(spots, bench, rng):
    tr = track()
    pts = [(x, y) for (x, y, z) in spots['brazier_inner_px']
           if 0 <= y < H and 0 <= x < W and abs(bench.z[y, x] - z) < 1e-4]
    xs = np.array([p[0] for p in pts])
    ys = np.array([p[1] for p in pts])
    top_y = spots['brazier_top'][1]
    door = ys > top_y + 8
    x0, x1 = xs.min() - 16, xs.max() + 17
    y0, y1 = ys.min() - 40, ys.max() + 2
    box = _box(x0, y0, x1 - x0, y1 - y0)
    # the breath of the coals: a spring kicked by the draughts (more air, more glow), and a small
    # periodic shimmer on top
    kicks = [(tg + 0.12, 2.6 * s) for (tg, s) in GUSTS]
    b = PM.spring(tr, target=0.0, freq=0.55, zeta=0.45, kicks=kicks)
    b = 0.45 + 0.55 * np.clip(b, -0.3, 1.0)
    bf = tr.frames(b)
    # each coal lump: a cell of a jittered (Voronoi) grid - hot in its heart, a dark crust crack
    # round it; the top rows of the door opening sit in the shadow of its lintel
    ex = np.array(K.ramp('ember'), np.uint8)
    co = np.array(K.ramp('coal'), np.uint8)
    cen = []
    for gy in range(int(ys.min()) - 4, int(ys.max()) + 5, 4):
        for gx in range(int(xs.min()) - 4, int(xs.max()) + 5, 4):
            cen.append((gx + rng.uniform(0, 4), gy + rng.uniform(0, 3.4), rng.uniform(0, 1)))
    cen = np.array(cen)
    lump = []
    for (x, y) in zip(xs, ys):
        d = np.hypot(cen[:, 0] - (x + 0.5), (cen[:, 1] - (y + 0.5)) * 1.25)
        o = np.argsort(d)
        edge = d[o[1]] - d[o[0]]
        lump.append((int(o[0]), float(cen[o[0], 2]), edge < 0.75, float(d[o[0]])))
    door_top = {}
    for (x, y) in zip(xs[door], ys[door]):
        door_top[x] = min(door_top.get(x, 9999), y)
    # sparks: on each strong gust a few leave the gap at either side of the kettle
    gap = ~door
    gx, gy = xs[gap], ys[gap]
    left = (gx.min() + 2, gy[gx < gx.min() + 5].min() if (gx < gx.min() + 5).any() else gy.min())
    right = (gx.max() - 2, gy[gx > gx.max() - 5].min() if (gx > gx.max() - 5).any() else gy.min())
    sparks = []
    for (tg, s) in GUSTS:
        for k in range(int(2 + 4 * s)):
            side = left if rng.random() < 0.5 else right
            t0 = tg + 0.15 + rng.uniform(0, 0.5)
            life = rng.uniform(0.5, 1.0)
            vx = rng.normal(0, 14) + (-10 if side is left else 10)
            vy = -rng.uniform(40, 75)
            sparks.append((t0, life, (side[0], side[1] - 1), (vx, vy), rng.integers(0, 1 << 30)))
    frames = []
    for f in range(LOOP):
        t = f / FPS
        out = np.zeros((box['h'], box['w'], 4), np.uint8)
        for (x, y), (li, heat, crust, dc) in zip(zip(xs, ys), lump):
            lx, ly = x - box['x'], y - box['y']
            sh = pnoise(li % 997 + 5, t, 2.2)
            is_door = y > top_y + 8
            v = bf[f] * (2.6 if is_door else 1.9) + heat * 2.0 + sh * 0.55 - 0.5 - dc * 0.25
            if is_door and y - door_top.get(x, y) < 2:
                v -= 1.6
            if crust:
                v -= 2.4
            if v < 0.6:
                out[ly, lx, :3] = co[int(np.clip(1 + v, 0, 3))]
            else:
                out[ly, lx, :3] = ex[int(np.clip(v - 0.6, 0, 5))]
            out[ly, lx, 3] = 255
        for (t0, life, p0, v0, seed) in sparks:
            age = (t - t0) % T
            if age >= life:
                continue
            (px, py), (vx, vy) = PM.drag_motion(age, p0, v0, (0.0, -30.0), 2.4)
            px += PM.turbulent(int(seed % 9973), age, 3.0, 3.0)
            heat = 1 - age / life
            idx = 5 if heat > 0.75 else 4 if heat > 0.5 else 3 if heat > 0.28 else 1
            ix, iy = int(px) - box['x'], int(py) - box['y']
            if 0 <= ix < box['w'] and 0 <= iy < box['h']:
                out[iy, ix] = (*ex[idx], 255)
                # a one-pixel trail while it is fast
                if math.hypot(vx, vy) > 30:
                    tx, ty = int(px - vx / 40) - box['x'], int(py - vy / 40) - box['y']
                    if 0 <= tx < box['w'] and 0 <= ty < box['h'] and out[ty, tx, 3] == 0:
                        out[ty, tx] = (*ex[max(0, idx - 2)], 200)
        frames.append(out)
    return dict(name='brazier_coals', frames=frames, **box), bf


# ================================================================ paper lanterns
LANTERN_PAL = K.ramp('lamp')


def lanterns(lantern_pos, rng):
    tr = track()
    out = []
    for li, (X, hgt, Z) in enumerate(lantern_pos):
        s = F / Z
        cx, cy = proj(X, Yh(hgt), Z)
        piv = proj(X, Yh(2.45), Z)
        Lc = cy - piv[1]                           # pivot -> body centre (px)
        hh, hw = 0.13 * s, 0.096 * s              # body half height / half width (px)
        # a pendulum: f = sqrt(g/L)/2pi, light air damping; kicked by the draughts (the right-hand
        # lantern hangs nearer the doorway), a little restless air between
        Lm = (2.45 - hgt)
        fq = math.sqrt(9.81 / Lm) / (2 * math.pi)
        near = 1.0 if X > 0 else 0.55
        kicks = [(tg + 0.1 * li, 0.30 * st * near) for (tg, st) in GUSTS]
        air = lambda t, li=li: 0.10 * pnoise(40 + li, t, 0.6)
        th = PM.spring(tr, target=0.0, freq=fq, zeta=0.05, kicks=kicks, force=air)
        # the tassel hangs on from the bottom on its own little spring, dragged by the body
        acc = tr.accel(th)
        tas = PM.follow(tr, acc, freq=1.6, zeta=0.12, gain=0.8)
        # the flame inside: a fast flutter
        fl = tr.arr(lambda t, li=li: pnoise(70 + li, t, 5.0))
        thf, tasf, flf = tr.frames(th), tr.frames(tas), tr.frames(fl)
        bw = int(hw * 2 + 40)
        bh = int(cy + hh + 18)
        box = _box(int(cx - bw / 2), 0, bw, bh)
        yy, xx = np.mgrid[0:bh, 0:bw]
        px_ = xx + box['x'] + 0.5 - piv[0]
        py_ = yy + 0.5 - piv[1]
        bt = bayer(bh, bw, box['x'], 0)
        pal = np.array(LANTERN_PAL, np.uint8)
        frames = []
        for f in range(LOOP):
            a = thf[f]
            ca, sa = math.cos(a), math.sin(a)
            u = px_ * sa + py_ * ca                    # along the cord, down
            v = px_ * ca - py_ * sa                    # across
            img = np.zeros((bh, bw, 4), np.uint8)
            du = (u - Lc) / hh
            dv = v / hw
            # the body: a fat barrel (superellipse), flattened at the caps
            body = (np.abs(du) ** 2.6 + np.abs(dv) ** 2.2 <= 1) & (np.abs(du) < 0.9)
            # the glow behind the paper is brightest at the middle, the ribs a step darker
            glow = 1 - 0.75 * np.abs(dv) ** 1.6 - 0.25 * np.abs(du) ** 2
            rib = (np.abs(((u - Lc) / 2.7) % 1 - 0.5) > 0.36)
            idx = 1.2 + glow * 4.2 + flf[f] * 0.35 + (bt - 0.5) * 0.7 - rib * 1.1
            idx = np.clip(np.floor(idx), 0, 5).astype(int)
            img[body, :3] = pal[idx[body]]
            img[body, 3] = 255
            # a red tea-leaf mon painted on the paper, facing you
            rr = np.hypot(du * hh / 1.15, dv * hw)
            mon = body & ((np.abs(rr - 3.4) < 0.75) | ((np.abs(dv * hw) < 0.8) & (np.abs(du * hh) < 2.2)))
            img[mon, :3] = np.array(K.rgb_of('scarlet2'))
            mon_d = mon & (glow < 0.75)
            img[mon_d, :3] = np.array(K.rgb_of('scarlet1'))
            # black lacquer caps top and bottom, a highlight on the side toward the work lamp
            for (u0, u1) in ((Lc - hh * 0.93 - 2.2, Lc - hh * 0.86 + 0.6), (Lc + hh * 0.86 - 0.6, Lc + hh * 0.93 + 2.2)):
                cap = (u >= u0) & (u <= u1) & (np.abs(v) <= hw * 0.58)
                img[cap, :3] = np.array(K.rgb_of('lacq1'))
                img[cap & (v < -hw * 0.25) & (v > -hw * 0.45), :3] = np.array(K.rgb_of('lacq3'))
                img[cap, 3] = 255
            # the cord from the hook
            cord = (np.abs(v) < 0.55) & (u < Lc - hh * 0.93 - 2) & (u > 0)
            img[cord & (img[..., 3] == 0), :3] = (52, 34, 32)
            img[cord & (img[..., 3] == 0), 3] = 255
            # the tassel: hangs from the bottom cap on its own angle
            b_u = Lc + hh * 0.93 + 2.2
            bx, by = piv[0] + b_u * sa, piv[1] + b_u * ca
            ta = a + tasf[f] * 1.4
            for k in range(9):
                qx = bx + k * math.sin(ta) - box['x']
                qy = by + k * math.cos(ta)
                wdt = 0 if k < 2 else 1 if k < 7 else 2
                for dx in range(-wdt // 2 - (wdt > 0), wdt // 2 + 1):
                    ix, iy = int(qx + dx), int(qy)
                    if 0 <= ix < bw and 0 <= iy < bh:
                        c = 'scarlet3' if dx < 0 and k > 2 else 'scarlet1' if k == 1 else 'scarlet2'
                        img[iy, ix, :3] = K.rgb_of(c)
                        img[iy, ix, 3] = 255
            # outline: a deep warm selout round the paper
            sil = img[..., 3] > 0
            edge = body & ~(np.roll(body, 1, 0) & np.roll(body, -1, 0) & np.roll(body, 1, 1) & np.roll(body, -1, 1))
            img[edge, :3] = pal[np.clip(idx[edge] - 2, 0, 5)]
            # halo: the light in the air round it, two dithered rings
            dd = np.hypot(px_ - (Lc * sa), py_ - (Lc * ca)) / (hh * 1.0)
            halo1 = ~sil & (dd < 1.3)
            halo2 = ~sil & (dd >= 1.3) & (dd < 1.75)
            img[halo1] = (255, 196, 120, 34)
            img[halo2] = (255, 176, 104, 17)
            frames.append(img)
        out.append(dict(name=f'lantern_{"ab"[li]}', frames=frames, pivot=(round(piv[0], 1), round(piv[1], 1)),
                        centre=(round(cx, 1), round(cy, 1)), **box))
    return out


# ================================================================ herbs drying over your head
HERB_KINDS = {
    'lavender': dict(stem=(40, 46, 44), leaf=[(26, 30, 38), (44, 44, 62), (74, 64, 104)], tip=[(66, 52, 104), (112, 86, 150)],
                     rim=(196, 150, 112)),
    'mint':     dict(stem=(34, 40, 34), leaf=[(18, 30, 30), (28, 46, 40), (50, 72, 54)], tip=None, rim=(186, 148, 98)),
    'chamomile': dict(stem=(44, 48, 38), leaf=[(24, 32, 30), (38, 48, 40), (64, 76, 58)], tip=[(214, 200, 168), (238, 196, 92)],
                      rim=(206, 160, 110)),
    'rose':     dict(stem=(42, 36, 34), leaf=[(24, 26, 28), (40, 40, 38), (62, 60, 50)], tip=[(92, 30, 44), (150, 52, 66)],
                     rim=(206, 150, 108)),
}


def herbs(rng):
    tr = track()
    # pivots just above the frame (on the beam over your head), the bundles hanging into view
    spec = [(30, -40, 84, 'lavender', 0.5), (306, -30, 62, 'chamomile', 0.8), (468, -34, 80, 'mint', 1.0),
            (546, -38, 90, 'lavender', 1.1), (614, -32, 84, 'rose', 1.25)]
    box = _box(0, 0, W, 64)
    bt = bayer(box['h'], box['w'], box['x'], 0)
    sims = []
    for bi, (px, py, L, kind, gain) in enumerate(spec):
        Lm = (L + 30) / 300.0                             # metres of string + bundle (it is near)
        fq = math.sqrt(9.81 / Lm) / (2 * math.pi) * 0.7
        kicks = [(tg + 0.05 * bi, 0.22 * st * gain) for (tg, st) in GUSTS]
        air = lambda t, bi=bi: 0.07 * pnoise(90 + bi, t, 0.7)
        th = PM.spring(tr, 0.0, freq=fq, zeta=0.07, kicks=kicks, force=air)
        sec = PM.follow(tr, tr.accel(th), freq=2.3, zeta=0.16, gain=0.45)
        # the sprigs: fanning down from the tie, each a curved stem with leaves along it
        tie = L * 0.34
        sprigs = []
        for k in range(rng.integers(9, 13)):
            ang = rng.uniform(-0.55, 0.55)
            ln = rng.uniform(L * 0.3, L * 0.66)
            # stiff near the tie, the tips droop back toward the vertical under their own weight
            bend = -ang * rng.uniform(0.5, 1.1)
            leaves = []
            for j in range(int(ln / 3.2)):
                t = 0.14 + 0.86 * j / max(1, int(ln / 3.2))
                side = 1 if j % 2 else -1
                leaves.append((t, side, rng.uniform(1.6, 2.6), rng.uniform(3.0, 5.0) * (0.7 + 0.5 * t)))
            sprigs.append((ang, ln, bend, leaves))
        sims.append((px, py, L, kind, tr.frames(th), tr.frames(sec), tie, sprigs))
    frames = []
    for f in range(LOOP):
        img = np.zeros((box['h'], box['w'], 4), np.uint8)
        for (px, py, L, kind, thf, secf, tie, sprigs) in sims:
            hk = HERB_KINDS[kind]
            a = thf[f]
            ca, sa = math.cos(a), math.sin(a)

            def P(u, v):
                return px + u * sa + v * ca - box['x'], py + u * ca - v * sa

            def dot(x, y, c, al=255):
                ix, iy = int(math.floor(x)), int(math.floor(y))
                if 0 <= ix < box['w'] and 0 <= iy < box['h']:
                    img[iy, ix, :3] = c
                    img[iy, ix, 3] = al

            # the string, then the twine tie
            for u in np.arange(0, tie, 0.5):
                x, y = P(u, 0)
                dot(x, y, (70, 56, 44))
            for u in np.arange(tie - 2, tie + 2.5, 0.5):
                for v in (-1.5, -0.5, 0.5, 1.5):
                    x, y = P(u, v)
                    dot(x, y, (150, 120, 82) if (v < 0) else (104, 84, 60))
            # sprigs: rotated about the tie by the bundle's lag (follow spring), further for the
            # longer ones; stems first, then leaves, then the flower tips, then a warm rim
            for (ang, ln, bend, leaves) in sprigs:
                a2 = ang + secf[f] * (0.6 + ln / L)
                pts = []
                for k in range(int(ln * 2) + 1):
                    t = k / max(1, ln * 2)
                    s = t * ln
                    ua = tie + 1.5 + s * math.cos(a2 + bend * t)
                    va = s * math.sin(a2 + bend * t)
                    pts.append((ua, va))
                for (ua, va) in pts:
                    x, y = P(ua, va)
                    dot(x, y, hk['stem'])
                for (t, side, w, l) in leaves:
                    k = min(len(pts) - 1, int(t * (len(pts) - 1)))
                    ua, va = pts[k]
                    la = a2 + bend * t + side * (0.5 + 0.5 * (1 - t))
                    for q in np.arange(0, l, 0.5):
                        for wq in (-w / 2, 0, w / 2):
                            uu = ua + q * math.cos(la) - wq * math.sin(la) * 0.5
                            vv = va + q * math.sin(la) + wq * math.cos(la) * 0.5
                            x, y = P(uu, vv)
                            shade = 2 if (q < l * 0.5 and wq <= 0) else 1 if wq <= 0 else 0
                            dot(x, y, hk['leaf'][shade])
                if hk['tip'] is not None:
                    ua, va = pts[-1]
                    for (du, dv, ci) in ((0, 0, 1), (0.8, 0.3, 0), (-0.6, 0.5, 1), (1.4, -0.4, 0), (0.4, -0.9, 1),
                                         (1.8, 0.4, 0)):
                        x, y = P(ua + du, va + dv)
                        dot(x, y, hk['tip'][ci])
        # the work lamp sits below and behind them: a warm rim along their lower edges
        sil = img[..., 3] > 0
        below = sil & ~np.roll(sil, -1, 0)
        below[-1] = False
        rim_sel = below & (bt > 0.3)
        img[rim_sel, :3] = (np.array(img[rim_sel, :3], float) * 0.4 + np.array((196, 150, 108)) * 0.6).astype(np.uint8)
        frames.append(img)
    return dict(name='herbs_overhead', frames=frames, **box)


# ================================================================ dust in the window light
def motes(win_box, counter_far_y, clip, rng):
    """clip: (H, W) bool where motes may show (nothing nearer in front of them)"""
    wx, wy, ww, wh = win_box
    poly = [(wx + 4, wy + wh - 6), (wx + ww - 4, wy + wh - 6), (wx + ww + 22, counter_far_y), (wx - 26, counter_far_y)]
    box = _box(wx - 34, wy, ww + 68, counter_far_y - wy)
    shaft = K.poly_mask(H, W, poly)
    # and the light inside the window frame itself (they show against the dark mullions too)
    n = 60
    life = 5.2
    spawns = [i * T / n for i in range(n)]
    P0 = [(rng.uniform(wx - 20, wx + ww + 20), rng.uniform(wy + 4, counter_far_y - 6)) for _ in range(n)]
    V0 = [(rng.normal(0, 1.5), rng.normal(0.5, 0.8)) for _ in range(n)]
    big = [rng.random() < 0.2 for _ in range(n)]
    frames = []
    for f in range(LOOP):
        t = f / FPS
        img = np.zeros((box['h'], box['w'], 4), np.uint8)
        for i, age in PM.emitted(t, spawns, life, period=T):
            x0, y0 = P0[i]
            # settle under gravity against heavy drag (terminal ~1.6 px/s), wander on integrated
            # turbulence, swept left a little by the draughts
            (x, y), _ = PM.drag_motion(age, (x0, y0), V0[i], (0.0, 2.4), 1.5)
            x += PM.turbulent(i * 7 + 3, age, 7.0, 0.45)
            y += PM.turbulent(i * 7 + 4, age, 4.0, 0.4)
            sweep = 0.0
            for (tg, st) in GUSTS:
                d = ((t - tg) % T)
                if d < age:
                    sweep += st * 6.0 * (1 - math.exp(-d / 0.8))
            x -= sweep
            ix, iy = int(x), int(y)
            if not (0 <= ix < W and 0 <= iy < H) or not clip[iy, ix]:
                continue
            fade = min(1.0, age / 0.8, (life - age) / 0.8)
            tw = 0.6 + 0.4 * pnoise(200 + i, t, 1.6)          # a flake turning in the light
            lit = 1.0 if shaft[iy, ix] else 0.22
            a = fade * tw * lit
            if a < 0.18:
                continue
            c = (246, 236, 210) if a > 0.6 else (214, 196, 170)
            al = int(90 + 150 * min(1, a))
            bx, by = ix - box['x'], iy - box['y']
            if 0 <= bx < box['w'] and 0 <= by < box['h']:
                img[by, bx] = (*c, al)
                if big[i] and bx + 1 < box['w']:
                    img[by, bx + 1] = (*c, al // 2)
        frames.append(img)
    return dict(name='dust_motes', frames=frames, **box)
