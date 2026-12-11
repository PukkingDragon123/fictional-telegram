"""Fixed-step physics for the pill bugs' animations (sprites, the battle, the
3D viewer's clips): everything that moves is simulated at 120 Hz and sampled
at the frame rate, so the frames stay crisp and the motion is the motion of
real bodies - nothing floats, nothing is a sine bob or a constant-speed lerp.

  Spring      a damped spring follower (antennae, flagella, body pitch on
              the legs, the squash mode of a landing, the curl muscle)
  run/loop    step a sim and sample it per frame; loop() runs a periodic sim
              to its steady state first, so a looping animation is seamless
  Ball        a rolled-up bug on the ground: gravity, restitution, sliding
              friction that spins it up until w = v / r, rolling resistance,
              a rocking settle when it stops, a squash on every landing
  Body2D      a rigid body in the vertical plane through the line of motion,
              touching the ground (and a ball) with the points of its hull:
              how a charging bug trips over a ball and tumbles onto its back
  Gait        a metachronal leg wave (back to front, left and right half a
              cycle apart) timed by a central pattern generator; feet in
              stance are planted (they move back exactly as far as the body
              moves on), feet in swing are carried forward in an arc
  Particles   grit (ballistic, bouncing), dust puffs (drag, a little rise,
              spreading and fading) and victory sparkles (thrown up, falling)

Units: model units (the bug is ~1.5 long), seconds; gravity G is toy scale
(30 units/s^2, ~930 px/s^2 in the sprites) so a hop takes a few frames."""
import math
import numpy as np

HZ = 120
DT = 1.0 / HZ
G = 30.0
TAU = 2 * math.pi


def hz(f):
    return TAU * f


class Spring:
    """x'' = w^2 (target - x) - 2 zeta w x' + force, semi-implicit Euler."""

    def __init__(self, w, zeta, x=0.0, v=0.0):
        self.w, self.zeta, self.x, self.v = w, zeta, x, v

    def step(self, target, dt=DT, force=0.0):
        a = self.w * self.w * (target - self.x) - 2 * self.zeta * self.w * self.v + force
        self.v += a * dt
        self.x += self.v * dt
        return self.x


def run(T, fps, step, snap, t0=0.0):
    """Step at HZ from t0 for T seconds; snap(t) at the start of every frame."""
    sub = int(round(HZ / fps))
    out = []
    t = t0
    for _ in range(int(round(T * fps))):
        out.append(snap(t))
        for _ in range(sub):
            step(t, DT)
            t += DT
    return out


def loop(period, fps, step, snap, warm=4):
    """A periodic sim sampled over one period once it has settled into its
    steady state (warm periods first): the last frame runs into the first."""
    sub = int(round(HZ / fps))
    t = 0.0
    for _ in range(int(round(warm * period * fps)) * sub):
        step(t, DT)
        t += DT
    return run(period, fps, step, snap, t0=t)


def deriv(xs, dt):
    """Central differences of a sampled signal (ends one-sided)."""
    xs = np.asarray(xs, float)
    d = np.gradient(xs, dt, axis=0)
    return d


# ---------------------------------------------------------------- a ball on the ground
class Ball:
    """A rolled-up bug moving along a line on a flat counter.

    x, vx along the line; y, vy the bottom's height above the ground; phi the
    rolling angle (+ for rolling toward +x), w = dphi/dt. Landings bounce with
    restitution e and kick the squash mode; on the ground, sliding friction
    turns slip into spin until it rolls (w = v / r), rolling resistance slows
    it, and when it is nearly stopped it rocks to rest on its flat spot."""

    def __init__(self, r, x=0.0, e=0.48, mu=0.35, rr=0.12, inertia=2 / 3, mass=1.0, rock_hz=2.4, rock_zeta=0.22):
        self.r, self.x, self.e, self.mu, self.rr, self.k, self.m = r, x, e, mu, rr, inertia, mass
        self.vx = self.y = self.vy = self.phi = self.w = 0.0
        self.sq = Spring(hz(3.0), 0.42)              # the squash mode: + flatter
        self.rock = None                             # the rest angle while rocking
        self.wr, self.zr = hz(rock_hz), rock_zeta
        self.landings = []                           # (t, x, impact speed)
        self.t = 0.0
        self.dir = 1.0                               # its line's x against a body it meets (+1 / -1)

    @property
    def airborne(self):
        return self.y > 1e-7 or self.vy > 1e-7

    def push(self, jx, jy=0.0):
        """An impulse through the centre (per unit mass: a velocity change)."""
        self.vx += jx / self.m
        self.vy += jy / self.m
        if jy > 0:
            self.y = max(self.y, 1e-6)
        self.rock = None

    def spin(self, dw):
        self.w += dw
        self.rock = None

    def step(self, dt=DT):
        self.t += dt
        if self.airborne:
            self.vy -= G * dt
            self.y += self.vy * dt
            self.x += self.vx * dt
            self.phi += self.w * dt
            if self.y <= 0.0:                        # a landing
                vn = -self.vy
                self.y = 0.0
                self.sq.v += 1.15 * vn
                self.landings.append((self.t, self.x, vn))
                self.vy = self.e * vn if self.e * vn > 0.35 else 0.0
                # friction during the contact: a slipping ball gets some spin from it
                slip = self.vx - self.r * self.w
                jt = min(abs(slip) / (1 + 1 / self.k), self.mu * (1 + self.e) * vn) * np.sign(slip)
                self.vx -= jt
                self.w += jt / (self.k * self.r)
        elif self.rock is not None:                  # rocking on its flat spot, rolling as it rocks
            a = -self.wr ** 2 * (self.phi - self.rock) - 2 * self.zr * self.wr * self.w
            self.w += a * dt
            self.phi += self.w * dt
            self.vx = self.w * self.r
            self.x += self.vx * dt
        else:
            slip = self.vx - self.r * self.w
            if abs(slip) > 1e-4:                     # sliding: friction spins it up
                f = self.mu * G * dt
                dv = -np.sign(slip) * f
                dw = np.sign(slip) * f / (self.k * self.r)
                if abs(slip) <= abs(dv - self.r * dw):
                    v = (self.vx + self.k * self.r * self.w) / (1 + self.k)
                    self.vx, self.w = v, v / self.r
                else:
                    self.vx += dv
                    self.w += dw
            else:                                    # rolling: resistance, then it rocks to rest
                dv = self.rr * G * dt + 0.6 * abs(self.vx) * dt
                if abs(self.vx) < 0.5:
                    self.rock = self.phi + self.w / self.wr
                else:
                    self.vx -= np.sign(self.vx) * dv
                    self.w = self.vx / self.r
            self.x += self.vx * dt
            self.phi += self.w * dt
        self.sq.step(0.0, dt)
        self.sq.x = min(0.22, max(-0.08, self.sq.x))

    @property
    def squash(self):
        return self.sq.x


# ---------------------------------------------------------------- a rigid body in the vertical plane
class Body2D:
    """A rigid body in the vertical plane of its motion: x forward, y up,
    th its pitch (+ nose up). Its points (hull, in its own frame about its
    origin) touch the ground with restitution and Coulomb friction."""

    def __init__(self, hull, y0, mass=1.0, k=0.33, x=0.0, e=0.25, mu=0.7, feet=()):
        self.hull = np.asarray(hull, float)
        self.feet = np.asarray(feet, float).reshape(-1, 2)
        self.m, self.I = mass, mass * k * k
        self.x, self.y, self.th = x, y0, 0.0
        self.vx = self.vy = self.w = 0.0
        self.e, self.mu = e, mu
        self.y0 = y0
        self.use_feet = True
        self.force = 0.0                              # a push along x (the legs), while standing
        self.drag = 0.0
        self.tq = 0.0                                 # a torque from within (legs kicking)
        self.landings = []
        self.t = 0.0

    def R(self):
        c, s = math.cos(self.th), math.sin(self.th)
        return np.array([[c, -s], [s, c]])

    def points(self):
        P = self.hull if not (self.use_feet and len(self.feet)) else np.concatenate([self.hull, self.feet])
        return P @ self.R().T + (self.x, self.y)

    def vel_at(self, p):
        r = p - (self.x, self.y)
        return np.array((self.vx - self.w * r[1], self.vy + self.w * r[0]))

    def impulse(self, p, J):
        r = np.asarray(p) - (self.x, self.y)
        self.vx += J[0] / self.m
        self.vy += J[1] / self.m
        self.w += (r[0] * J[1] - r[1] * J[0]) / self.I

    def _contact(self, p, n, e, mu):
        """One impulse at point p against a static surface of normal n."""
        r = p - (self.x, self.y)
        v = self.vel_at(p)
        vn = v @ n
        if vn >= 0:
            return 0.0
        rn = r[0] * n[1] - r[1] * n[0]
        kn = 1 / self.m + rn * rn / self.I
        jn = -(1 + e) * vn / kn
        t = np.array((-n[1], n[0]))
        vt = v @ t
        rt = r[0] * t[1] - r[1] * t[0]
        kt = 1 / self.m + rt * rt / self.I
        jt = max(-mu * jn, min(mu * jn, -vt / kt))
        self.impulse(p, jn * n + jt * t)
        return jn

    def step(self, dt=DT):
        self.t += dt
        self.vy -= G * dt
        self.vx += (self.force - self.drag * self.vx) / self.m * dt
        self.w += self.tq / self.I * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.th += self.w * dt
        n = np.array((0.0, 1.0))
        for it in range(4):                           # sequential impulses on the lowest points
            P = self.points()
            low = np.argsort(P[:, 1])[:3]
            hit = False
            for i in low:
                if P[i, 1] < 0:
                    e = self.e if it == 0 else 0.0
                    jn = self._contact(P[i], n, e, self.mu)
                    if jn > 0.3 and it == 0:
                        self.landings.append((self.t, P[i, 0], jn))
                    hit = True
            if not hit:
                break
        P = self.points()
        lo = P[:, 1].min()
        if lo < 0:
            self.y -= lo * 0.8                        # push out of the ground

    def hit_ball(self, ball, cx, e=0.4, mu=0.3):
        """Collide with a ball whose centre is at (cx, ball.r + ball.y) in this body's frame of
        motion (the same x axis); impulses on both. -> the contact point, or None."""
        c = np.array((cx, ball.r + ball.y))
        P = self.points()
        d = np.linalg.norm(P - c, axis=1)
        i = int(np.argmin(d))
        if d[i] >= ball.r:
            return None
        p = P[i]
        n = (p - c) / max(1e-9, d[i])                 # from the ball's centre to the body
        vb = np.array((ball.vx * ball.dir, ball.vy))
        vrel = self.vel_at(p) - vb
        vn = vrel @ n
        if vn >= 0:
            return None
        r = p - (self.x, self.y)
        rn = r[0] * n[1] - r[1] * n[0]
        k = 1 / self.m + rn * rn / self.I + 1 / ball.m
        jn = -(1 + e) * vn / k
        self.impulse(p, jn * n)
        ball.push(-jn * n[0] * ball.dir, -jn * n[1])
        # the rub at the contact spins the ball (it turns away from the body's motion)
        t = np.array((-n[1], n[0]))
        vt = vrel @ t
        ball.spin(-ball.dir * np.clip(vt, -3, 3) * mu / ball.r)
        return p


# ---------------------------------------------------------------- the leg wave
def min_jerk(u):
    u = min(1.0, max(0.0, u))
    return u * u * u * (10 - 15 * u + 6 * u * u)


class Gait:
    """A metachronal leg wave. phase(t) in cycles comes from the CPG; legs of
    pair j lift off j * lag after the hindmost pair (back to front), left and
    right half a cycle apart. Feet in stance stay where they touched down
    (they move back against the body's own displacement); in swing they arc
    forward to land half a stance ahead of their neutral spot."""

    def __init__(self, duty=0.65, lag=0.13, height=0.05, neutral=None):
        self.duty, self.lag, self.height = duty, lag, height
        self.neutral = neutral or {}

    def offset(self, li):
        j, side = li // 2, li % 2
        return (j * self.lag + 0.5 * side) % 1.0

    def plan(self, times, phase, disp):
        """times: frame times; phase(t) -> cycles (non-decreasing); disp(t) -> the body's ground
        displacement (x, z) in its own ground frame. -> per frame {leg: (dx, dy, dz)}: each foot's
        offset from its rest spot under the body (dy = height off the ground)."""
        out = [dict() for _ in times]

        def spot(c, o, t):                            # where the foot stands in stance c (ground frame)
            return (disp(_invert(phase, c - o, t)) + disp(_invert(phase, c + self.duty - o, t))) / 2

        for li in range(14):
            o = self.offset(li)
            nx = self.neutral.get(li // 2, 0.0)
            for k, t in enumerate(times):
                p = phase(t) + o
                c = math.floor(p)
                u = p - c
                now = disp(t)
                if u < self.duty:
                    rel, h = spot(c, o, t) - now, 0.0
                else:
                    s = min_jerk((u - self.duty) / (1 - self.duty))
                    w0, w1 = spot(c, o, t), spot(c + 1, o, t)
                    rel = w0 + (w1 - w0) * s - now
                    h = self.height * math.sin(math.pi * s) ** 0.8
                out[k][li] = (nx + rel[0], h, rel[1])
        return out


def _invert(phase, target, t_guess):
    """The time at which phase(t) == target, near t_guess (phase is non-decreasing)."""
    lo, hi = t_guess - 4.0, t_guess + 4.0
    if phase(lo) > target or phase(hi) < target:
        # a still body: phase constant; no stance displacement anyway
        return t_guess
    for _ in range(40):
        mid = (lo + hi) / 2
        if phase(mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


# ---------------------------------------------------------------- the antennae
class Antennae:
    """Both antennae as damped springs on their stalks (raise and spread),
    each flagellum a second, faster spring whipped by the stalk's motion. They
    feel the head's acceleration (they lag, then overshoot), follow a tapping
    rhythm, and a stalk that comes down onto the counter stops there."""

    def __init__(self, ground=-0.12, w=hz(4.0), zeta=0.32, acc_k=2.0):
        self.ground, self.acc_k = ground, acc_k
        self.st = [Spring(w, zeta), Spring(w * 0.8, zeta), Spring(w, zeta), Spring(w * 0.8, zeta)]
        self.fl = [Spring(hz(6.5), 0.22), Spring(hz(6.5), 0.22)]
        self.taps = 0

    def step(self, targets, acc=0.0, dt=DT, fold=0.0):
        """targets: (l raise, l spread, r raise, r spread); acc: the head's forward acceleration."""
        for i, sp in enumerate(self.st):
            a0 = sp.v
            f = (-self.acc_k * acc) if i % 2 == 0 else 0.0
            sp.step(targets[i], dt, f)
            if i % 2 == 0 and sp.x < self.ground * (1 - fold):
                sp.x = self.ground * (1 - fold)
                if sp.v < -0.5:
                    self.taps += 1
                sp.v = -0.25 * sp.v
            fl = self.fl[i // 2] if i % 2 == 0 else None
            if fl is not None:
                fl.step(0.0, dt, -1.2 * (sp.v - a0) / dt + 1.0 * acc)

    def pose(self):
        s, f = self.st, self.fl
        return (s[0].x, s[1].x, s[2].x, s[3].x, 0.0, f[0].x, f[1].x)


# ---------------------------------------------------------------- particles
class Particles:
    """Screen-space particles (px, y up from the ground line): grit falls and
    bounces, dust puffs spread, slow and fade, sparkles fly up and fall."""

    def __init__(self, g_px, seed=1):
        self.g = g_px
        self.p = []
        self.rng = np.random.RandomState(seed)

    def grit(self, x, y, vx, vy, n=4, spread=60.0):
        R = self.rng
        for _ in range(n):
            self.p.append(dict(kind='grit', x=x, y=y, vx=vx + R.uniform(-spread, spread),
                               vy=vy + R.uniform(0.3, 1.0) * spread * 1.6, age=0.0, life=R.uniform(0.35, 0.6),
                               c=R.randint(2)))

    def dust(self, x, vx=0.0, n=3, spread=26.0, y=0.5):
        R = self.rng
        for i in range(n):
            self.p.append(dict(kind='dust', x=x + R.uniform(-2, 2), y=y, vx=vx + R.uniform(-1, 1) * spread,
                               vy=R.uniform(8, 26), age=0.0, life=R.uniform(0.4, 0.6), r0=R.uniform(1.0, 1.8)))

    def sparkle(self, x, y, n=5, speed=(150, 215)):
        R = self.rng
        for i in range(n):
            ang = math.pi / 2 + (i - (n - 1) / 2) * 0.42 + R.uniform(-0.12, 0.12)
            sp = R.uniform(*speed)
            self.p.append(dict(kind='sparkle', x=x, y=y, vx=math.cos(ang) * sp, vy=math.sin(ang) * sp, age=0.0,
                               life=R.uniform(0.5, 0.7), ph=R.randint(4)))

    def step(self, dt=DT):
        keep = []
        for q in self.p:
            q['age'] += dt
            if q['age'] > q['life']:
                continue
            if q['kind'] == 'grit':
                q['vy'] -= self.g * dt
                q['x'] += q['vx'] * dt
                q['y'] += q['vy'] * dt
                if q['y'] < 0:
                    q['y'] = 0.0
                    q['vy'] = -0.3 * q['vy']
                    q['vx'] *= 0.5
            elif q['kind'] == 'dust':                 # air drag, a little warm-air rise, then it settles
                q['vx'] *= math.exp(-7 * dt)
                q['vy'] = q['vy'] * math.exp(-6 * dt) - 12 * dt
                q['x'] += q['vx'] * dt
                q['y'] = max(0.0, q['y'] + q['vy'] * dt)
            else:
                q['vy'] -= self.g * 0.55 * dt         # light flakes of foil: gravity, some air drag
                q['vx'] *= math.exp(-1.5 * dt)
                q['vy'] *= math.exp(-0.6 * dt)
                q['x'] += q['vx'] * dt
                q['y'] += q['vy'] * dt
                if q['y'] < 0:
                    q['y'] = 0.0
                    q['vy'] = 0.0
                    q['vx'] = 0.0
                    q['life'] = min(q['life'], q['age'] + 0.12)
            keep.append(q)
        self.p = keep

    def snap(self):
        return [dict(q) for q in self.p]


def draw(a, parts, ox, oy, grit=((150, 128, 104), (112, 94, 78)), dust=((214, 198, 172), (176, 156, 130))):
    """Draw particle snapshots onto an RGBA uint8 (or float 0..1 RGB) image; (ox, oy) is the
    ground point the particles' coordinates start from."""
    h, w = a.shape[:2]
    flt = a.dtype != np.uint8

    def px(x, y, c, al=1.0):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < w and 0 <= y < h:
            col = np.array(c, np.float32) / (255.0 if flt else 1.0)
            if flt:
                a[y, x, :3] = a[y, x, :3] * (1 - al) + col * al
            else:                                     # straight alpha: over what is there, or alone
                da = a[y, x, 3] / 255.0
                oa = al + da * (1 - al)
                rgb = (col * al + a[y, x, :3] * da * (1 - al)) / max(oa, 1e-6)
                a[y, x, :3] = np.clip(rgb + 0.5, 0, 255).astype(np.uint8)
                a[y, x, 3] = int(round(255 * oa))

    for q in sorted(parts, key=lambda q: q['kind'] != 'dust'):
        x, y = ox + q['x'], oy - q['y']
        u = q['age'] / q['life']
        if q['kind'] == 'dust':
            r = q['r0'] + 1.6 * u
            al = 0.75 * (1 - u) ** 1.2
            ri = int(math.ceil(r))
            for dy in range(-ri, ri + 1):
                for dx in range(-ri, ri + 1):
                    if dx * dx + dy * dy <= r * r:
                        px(x + dx, y + dy, dust[1] if dy > r * 0.3 else dust[0], al)
        elif q['kind'] == 'grit':
            px(x, y, grit[q['c']], 0.95)
        else:
            tw = (int(q['age'] * 24) + q['ph']) % 4
            core = (255, 248, 210)
            rim = (244, 196, 88)
            px(x, y, core, 1.0)
            if tw != 3 and u < 0.8:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    px(x + dx, y + dy, rim, 0.9)
    return a
