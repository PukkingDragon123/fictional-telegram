"""Pixel-art sprites of the pill bug toys, drawn from their 3D sculpts
(pillbug_designs.py) the way kit3d.py draws the traveller's kit:

  - a few colour bands per material, hue-shifted, the band edges broken into
    clusters fixed to the surface (so they turn with the toy) rather than
    noise or dither
  - the paint (bark fissures, bloom, warts, gills, polished lips...) laid on
    in each node's own frame
  - glossy bead eyes with a catchlight and a small second glint; gloss on
    lacquered shells, metal and gold; glowing bits keep their light
  - a selective outline: the darkest tone of what is inside on the lit side,
    a warm near-black on the shadow side, a dark seam wherever a nearer
    plate, leg or antenna crosses a farther one; then lone specks cleared

render(design, pose, view) -> RGBA frame. anims(design) gives every
animation as a list of poses; export() writes the sheets."""
import math
import numpy as np
import pillbug_sdf as S
import pillbug_model as PM
from kit3d import vnoise

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 - 0.47
INK = (24, 16, 22)
KEY = np.array((-0.55, 0.7, 0.6))
KEY = KEY / np.linalg.norm(KEY)

FRAME = (80, 56)            # every sprite frame
ANCHOR = (40, 46)           # where the ground under the toy's middle lands
SCALE = 27.0                # px per model unit: the walking toy fills ~48 x 34 px of the frame
YAW, PITCH = 0.78, 0.3     # the three-quarter view, facing right, looking down onto the counter
EMIT = ('glow', 'flame', 'lens')
GLOSSY_MIN = 0.45           # materials rougher than this get no specular glint
PX_EYES = 1.22              # the eyes drawn bigger than the sculpt's, so they read at this size


def view_matrix(yaw, pitch):
    return S.rot_x(pitch) @ S.rot_y(-yaw)


def _shift(a, dy, dx, fill):
    out = np.full_like(a, fill)
    h, w = a.shape[:2]
    out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = a[max(0, -dy):h - max(0, dy), max(0, -dx):w - max(0, dx)]
    return out


class Look:
    """The per-design centring (so the toy's middle sits on the anchor)."""

    def __init__(self, design):
        self.d = design
        nodes = PM.body_nodes(design, PM.Pose(curl=0.0))
        pts = []
        for nm in design.body.names + ['head']:
            pts.append(nodes[nm][:3, 3])
        pts = np.array(pts)
        lo = min(pts[:, 0].min(), nodes['t1'][0, 3]) - 0.3
        hi = nodes['head'][0, 3] + 0.35
        self.cx = (lo + hi) / 2


_LOOKS = {}


def look(design):
    if design.name not in _LOOKS:
        _LOOKS[design.name] = Look(design)
    return _LOOKS[design.name]


def render(design, pose, yaw=YAW, pitch=PITCH, size=FRAME, anchor=ANCHOR, scale=SCALE, comps=None, outline=True,
           bg_shadow=False):
    """One RGBA frame of the toy in a pose."""
    lk = look(design)
    design.px_eyes = PX_EYES
    comps = comps if comps is not None else design.build(pose.curl)
    pose.x = pose.x - lk.cx
    nodes = PM.body_nodes(design, pose)
    pose.x = pose.x + lk.cx
    T = S.compile_model(comps, nodes)
    V = view_matrix(yaw, pitch)
    w, h = size
    g = S.trace(T, w, h, scale, anchor, V, bound=3.6, steps=150, thick=0.34)
    return style(design, T, g, V, scale, outline)


def style(design, T, g, V, scale, outline=True):
    hit = g['hit']
    h, w = hit.shape
    names = design.mat_names
    comps = T['comps']
    cmat = np.array([names.index(c.mat) for c in comps] + [0])
    cnode = np.array([c.node for c in comps] + [''], dtype=object)
    ci = np.where(hit, g['comp'], len(comps))
    mat = cmat[ci]
    nodename = cnode[ci]
    n = g['n']
    L = g['local']
    yy, xx = np.mgrid[0:h, 0:w]
    nl = (n * KEY).sum(-1)
    v = np.clip((nl + 0.3) / 1.3, 0, 1)
    v = 0.14 + 0.86 * v
    v = v * (0.6 + 0.4 * g['ao'])
    # clusters fixed to the surface, so they turn with the toy
    nz = vnoise(L * 1.0 + 3.1, 5.0) * 0.75 + 0.25 * vnoise(L - 7.7, 11.0)
    v = v + (nz - 0.5) * 0.14 + BAYER[yy % 4, xx % 4] * 0.025
    idx = np.zeros((h, w), int)
    for mi, mn in enumerate(names):
        sel = hit & (mat == mi)
        if not sel.any():
            continue
        M = design.MATS[mn]
        k = len(M['ramp'])
        lo = 0.0 if mn == 'eye' else 0.12
        if mn in EMIT:
            i = np.where(nl > 0.2, k - 1, k - 2) - (nz < 0.45)
        else:
            i = np.floor((v - lo) / (1.0 - lo) * (k - 0.35) + M.get('lift', 0.0)).astype(int)
        idx[sel] = np.clip(i, 0, k - 1)[sel]
    Sd = dict(mat=mat, idx=idx, nodename=nodename, L=L, hit=hit, n=n, g=g, T=T)
    design.px_paint(Sd)
    mat, idx = Sd['mat'], Sd['idx']
    out = np.zeros((h, w, 4), np.uint8)
    hv = KEY + np.array((0, 0, 1.0))
    hv = hv / np.linalg.norm(hv)
    sp = np.clip((n * hv).sum(-1), 0, 1)
    keep = np.zeros((h, w), bool)
    for mi, mn in enumerate(names):
        sel = hit & (mat == mi)
        if not sel.any():
            continue
        M = design.MATS[mn]
        pal = np.array(M['ramp'], np.uint8)
        out[sel, :3] = pal[np.clip(idx, 0, len(pal) - 1)[sel]]
        out[sel, 3] = 255
        rough = M.get('rough', 0.6)
        if mn != 'eye' and rough < GLOSSY_MIN and mn not in EMIT:
            thr = 0.985 - (GLOSSY_MIN - rough) * 0.12
            gl = sel & (sp > thr)
            out[gl, :3] = pal[-1]
            keep |= gl
    if outline:
        out = _outline(design, out, g, mat, nodename)
    out = _tidy(out, keep)
    # bead eyes: catchlight up toward the light, a small cool glint below
    _eyes(design, T, g, out, V, scale, keep)
    return out


def _eyes(design, T, g, out, V, scale, keep):
    hit = g['hit']
    em = np.zeros(hit.shape, bool)
    for ci, c in enumerate(T['comps']):
        if c.mat == 'eye':
            em |= hit & (g['comp'] == ci)
    if not em.any():
        return
    # each eye: its pixels split into two blobs by which primitive owns them
    for pi in np.unique(g['prim'][em]):
        sel = em & (g['prim'] == pi)
        if sel.sum() < 2:
            continue
        ys, xs = np.nonzero(sel)
        nn = g['n'][sel]
        sc = nn @ _n3(KEY + np.array((0, 0, 0.9)))
        k = np.argmax(sc)
        cy, cx = ys[k], xs[k]
        out[cy, cx, :3] = (250, 250, 244)
        keep[cy, cx] = True
        if sel.sum() >= 9:                                     # a bigger eye gets a 2px catchlight
            for dy, dx in ((0, 1), (1, 0)):
                y2, x2 = cy + dy, cx + dx
                if 0 <= y2 < sel.shape[0] and 0 <= x2 < sel.shape[1] and sel[y2, x2]:
                    out[y2, x2, :3] = (222, 226, 236) if dy else (250, 250, 244)
                    keep[y2, x2] = True
                    break
        sc2 = nn @ _n3(np.array((0.5, -0.55, 0.65)))
        k2 = np.argmax(sc2)
        if sel.sum() >= 6 and (ys[k2], xs[k2]) != (cy, cx):
            out[ys[k2], xs[k2], :3] = (92, 98, 124)
            keep[ys[k2], xs[k2]] = True


def _n3(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def _outline(design, a, g, mat, nodename):
    m = a[..., 3] > 0
    out = a.copy()
    names = design.mat_names
    mm = np.where(m, mat, -1)
    nbm = [_shift(m, dy, dx, False) for dy, dx in ((0, -1), (-1, 0), (0, 1), (1, 0))]
    nbmat = [_shift(mm, dy, dx, -1) for dy, dx in ((0, -1), (-1, 0), (0, 1), (1, 0))]
    edge = ~m & (nbm[0] | nbm[1] | nbm[2] | nbm[3])
    lit = (nbm[0] | nbm[1]) & ~(nbm[2] | nbm[3])
    first = np.where(nbm[0], nbmat[0], np.where(nbm[1], nbmat[1], np.where(nbm[2], nbmat[2], nbmat[3])))
    darkest = np.zeros(m.shape + (3,), np.uint8)
    darkest[:] = INK
    for mi, mn in enumerate(names):
        r = design.MATS[mn]['ramp']
        darkest[first == mi] = r[0] if mn not in EMIT else r[0]
    out[edge & lit, :3] = darkest[edge & lit]
    out[edge & ~lit, :3] = INK
    out[edge, 3] = 255
    # seams: a darker line on the far side of every depth break, and where one
    # plate, leg or antenna lies over another
    z = np.where(m, g['z'], -1e9)
    nd = np.where(m, nodename, '')
    brk = np.zeros(m.shape, bool)
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        zn = _shift(z, dy, dx, -1e9)
        nn = _shift(nd.astype(object), dy, dx, '')
        brk |= m & (zn > z + 0.16)
        brk |= m & (nn != nd) & (nn != '') & (zn > z + 0.025)
    emit = np.isin(mat, [names.index(e) for e in EMIT if e in names])
    brk &= ~emit
    out[brk, :3] = (out[brk, :3].astype(np.float32) * 0.52).astype(np.uint8)
    return out


def _tidy(rgba, keep=None):
    a = rgba
    c = a.astype(np.int64)
    key = (c[..., 0] << 24) | (c[..., 1] << 16) | (c[..., 2] << 8) | c[..., 3]
    p = np.pad(key, 1, mode='edge')
    up, dn, lf, rt = p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]
    diff = (key != up) & (key != dn) & (key != lf) & (key != rt) & ((key & 255) > 0)
    if keep is not None:
        diff &= ~keep
    pa = np.pad(a, ((1, 1), (1, 1), (0, 0)), mode='edge')
    srcs = {'u': pa[:-2, 1:-1], 'd': pa[2:, 1:-1], 'l': pa[1:-1, :-2], 'r': pa[1:-1, 2:]}
    for nm, nb in (('u', up), ('d', dn), ('l', lf), ('r', rt)):
        agree = (nb == up).astype(int) + (nb == dn) + (nb == lf) + (nb == rt)
        fix = diff & (agree >= 3) & ((nb & 255) > 0)
        a[fix] = srcs[nm][fix]
        diff &= ~fix
    return a


# ====================================================================== the animations
TAU = 2 * math.pi
FPS = 12


def _ease(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


class _legs_wave:
    """A walking wave: each pair a little behind the one in front, left and
    right half a step apart. legs(li) -> (swing, lift); base shifts the lift
    (negative pushes the legs out straight, as when it waves them on its back)."""

    def __init__(self, t, amp=0.35, lift=0.3, speed=1.0, ripple=0.14, base=0.0):
        self.t, self.amp, self.lift, self.speed, self.ripple, self.base = t, amp, lift, speed, ripple, base

    def __call__(self, li):
        j, side = li // 2, li % 2
        ph = TAU * (self.t * self.speed) - j * self.ripple * TAU + side * math.pi
        if self.base:
            return self.amp * math.sin(ph), self.base + self.lift * math.cos(ph * 1.3 + j)
        return self.amp * math.sin(ph), self.lift * max(0.0, math.cos(ph))


def _ant(t, a=0.12, b=0.1, bend=0.0, speed=1.0):
    return (a * math.sin(TAU * t * speed), b * math.sin(TAU * t * speed + 1.1),
            a * math.sin(TAU * t * speed + 2.0), b * math.sin(TAU * t * speed + 0.4), bend)


def anims(design):
    """Every animation as a list of poses (pillbug_model.Pose), plus per-frame
    extras ('fx') for the effects drawn over them."""
    R = design.body.R0
    A = {}
    A['turn'] = [dict(pose=PM.Pose(ant=_ant(k / 24, 0.05, 0.05)), yaw=YAW + TAU * k / 24) for k in range(24)]
    A['idle'] = [dict(pose=PM.Pose(ant=_ant(k / 12, 0.16, 0.14), legs=_legs_wave(k / 12, 0.08, 0.06),
                                   fan_extra=0.012 * math.sin(TAU * k / 12), head=0.04 * math.sin(TAU * k / 12 + 0.6)))
                 for k in range(12)]
    A['walk'] = [dict(pose=PM.Pose(ant=_ant(k / 8, 0.1, 0.12, speed=1.0), legs=_legs_wave(k / 8, 0.55, 0.4),
                                   lift=0.085 + 0.05 * abs(math.sin(TAU * k / 4)), sway=0.05 * math.sin(TAU * k / 8),
                                   tilt=0.035 * math.sin(TAU * k / 4 + 0.8),
                                   head=0.03 * math.sin(TAU * k / 4))) for k in range(8)]
    ru = []
    for k in range(10):
        u = _ease(k / 9 * 1.05)
        ru.append(dict(pose=PM.Pose(curl=u, ant=_ant(k / 10, 0.25 * (1 - u), 0.2 * (1 - u)),
                                    legs=_legs_wave(k / 5, 0.3 * (1 - u), 0.3 * (1 - u)))))
    A['roll_up'] = ru
    un = []
    for k in range(10):
        u = 1 - _ease(k / 9 * 1.1)
        pop = 0.35 * math.sin(math.pi * min(1.0, max(0.0, (k - 5) / 4.0)))        # antennae pop out, wobble
        un.append(dict(pose=PM.Pose(curl=u, ant=(pop, 0.15 * pop, pop, 0.15 * pop, -0.2 * pop),
                                    legs=_legs_wave(k / 4, 0.25 * (1 - u), 0.25 * (1 - u)))))
    A['unroll'] = un
    A['roll'] = [dict(pose=PM.Pose(curl=1.0, roll=TAU * k / 8, lift=0.015 * abs(math.sin(TAU * k / 4)))) for k in range(8)]
    # battle: a ram (anticipation, lunge, the hit, recover)
    ram = []
    xs = [0.0, -0.1, -0.2, -0.24, 0.08, 0.34, 0.33, 0.27, 0.14, 0.04]
    tl = [0.0, 0.05, 0.1, 0.12, -0.05, -0.09, -0.07, 0.02, 0.02, 0.0]
    for k in range(10):
        ram.append(dict(pose=PM.Pose(x=xs[k], tilt=tl[k], ant=(-0.3 if 3 < k < 8 else 0.1, -0.2, -0.3 if 3 < k < 8 else 0.1,
                                                                -0.2, 0.0),
                                     legs=_legs_wave(k / 3.0, 0.5 if 3 < k < 7 else 0.15, 0.3),
                                     lift=0.04 if k in (4, 5) else 0.0), fx=('dust', k) if k in (4, 5, 6) else None))
    A['ram'] = ram
    hit = []
    xs = [0.0, -0.28, -0.4, -0.43, -0.38, -0.26, -0.12, -0.03]
    tl = [0.0, 0.3, 0.24, 0.1, 0.02, -0.04, 0.0, 0.0]
    lf = [0.0, 0.12, 0.08, 0.02, 0.0, 0.0, 0.0, 0.0]
    for k in range(8):
        flail = 0.5 * math.exp(-k / 3.0)
        hit.append(dict(pose=PM.Pose(x=xs[k], tilt=tl[k], lift=lf[k], sway=0.08 * math.sin(k * 2.1) * math.exp(-k / 3),
                                     ant=(0.5 * flail * math.sin(k * 2.5), 0.3 * flail, 0.5 * flail * math.cos(k * 2.3),
                                          0.3 * flail, -0.2 * flail),
                                     legs=_legs_wave(k / 2.0, 0.6 * flail + 0.05, 0.5 * flail)),
                        fx=('stars', k) if k < 6 else None))
    A['hit'] = hit
    ko = []
    for k in range(12):
        t = k / 12
        ko.append(dict(pose=PM.Pose(flip=1.0, rock=KO_LEAN + 0.07 * math.sin(TAU * t), ant=_ant(t * 2, 0.45, 0.3, bend=-0.2),
                                    legs=_legs_wave(t * 3, 0.5, 0.35, ripple=0.21, base=-0.75)), fx=('dizzy', k)))
    A['ko'] = ko
    vic = []
    lifts = [0.0, -0.0, 0.0, 0.1, 0.19, 0.22, 0.19, 0.1, 0.0, 0.0]
    for k in range(10):
        crouch = 0.06 if k in (1, 2, 8) else 0.0
        up = lifts[k]
        vic.append(dict(pose=PM.Pose(lift=up, fan_extra=crouch - 0.02 * (up > 0), tilt=0.12 * (up > 0.05) - 0.04 * (k in (1, 2)),
                                     ant=(0.5 if up > 0 else 0.2, 0.25, 0.5 if up > 0 else 0.2, 0.25, -0.3 if up > 0 else 0.0),
                                     legs=(lambda li, up=up: (0.25 * (1 if li % 2 else -1) * (up > 0), 0.5 * (up > 0)))),
                        fx=('sparkle', k) if 3 <= k <= 9 else ('dust', 8) if k == 8 else None))
    A['victory'] = vic
    return A


KO_LEAN = 0.42                  # on its back, rocked toward the viewer so the belly and legs show

ANIM_ORDER = ['turn', 'idle', 'walk', 'roll_up', 'unroll', 'roll', 'ram', 'hit', 'ko', 'victory']


# ---------------------------------------------------------------- effects drawn over frames
def _px(a, x, y, c, al=255):
    h, w = a.shape[:2]
    x, y = int(round(x)), int(round(y))
    if 0 <= x < w and 0 <= y < h:
        a[y, x, :3] = c
        a[y, x, 3] = max(a[y, x, 3], al)


DUST = ((206, 188, 160), (160, 140, 116))


def fx(a, kind, k, design):
    if kind is None:
        return a
    ax, ay = ANCHOR
    if kind == 'dust':                              # puffs kicked up from under it
        u = (k - 3) / 4
        for s in (-1, 1):
            for i in range(2):
                x = ax + s * (14 + 6 * u + 4 * i) + 8 * (kind == 'dust')
                y = ay - 1 - i - 2 * u
                r = 2 - i if u < 0.7 else 1
                for dy in range(-r, r + 1):
                    for dx in range(-r, r + 1):
                        if dx * dx + dy * dy <= r * r:
                            _px(a, x + dx, y + dy, DUST[1] if dy > 0 and r > 1 else DUST[0])
    elif kind == 'stars':                           # a ring of little stars, the hit landing
        for i in range(3):
            ang = TAU * i / 3 + k * 0.9
            x = ax - 4 + 9 * math.cos(ang)
            y = ay - 30 + 3 * math.sin(ang) - k * 0.5
            c = (255, 232, 140) if (k + i) % 2 else (255, 250, 220)
            for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                _px(a, x + dx, y + dy, c if (dx, dy) == (0, 0) else (236, 186, 80))
    elif kind == 'dizzy':                           # little birds... no: spinning sparks over its belly
        for i in range(3):
            ang = TAU * (k / 12 + i / 3)
            x = ax + 2 + 10 * math.cos(ang)
            y = ay - 28 + 3 * math.sin(ang)
            _px(a, x, y, (255, 240, 170))
            _px(a, x + 1, y, (230, 180, 80))
    elif kind == 'sparkle':                         # victory: sparkles round it
        pts = [(-16, -30), (18, -34), (-22, -14), (22, -18), (2, -40)]
        for i, (dx, dy) in enumerate(pts):
            life = (k - 3 - i) % 6
            if life > 3:
                continue
            r = (1, 2, 1, 0)[life]
            x, y = ax + dx, ay + dy
            for t in range(-r, r + 1):
                _px(a, x + t, y, (255, 246, 200) if t == 0 else (246, 200, 96))
                _px(a, x, y + t, (255, 246, 200) if t == 0 else (246, 200, 96))
    return a


def render_anim(design, name, frames):
    out = []
    for f in frames:
        a = render(design, f['pose'], yaw=f.get('yaw', YAW))
        k = f.get('fx')
        if k:
            a = fx(a, k[0], k[1], design)
        out.append(a)
    return out


# ---------------------------------------------------------------- export
GIF_BG = (52, 34, 28)          # the gifs sit on a dark counter-brown card


def _gif(frames, path, fps, scale=4, bg=GIF_BG):
    from PIL import Image
    ims = []
    for f in frames:
        a = f.astype(np.float32)
        al = a[..., 3:4] / 255.0
        rgb = a[..., :3] * al + np.array(bg, np.float32) * (1 - al)
        im = Image.fromarray(np.clip(rgb + 0.5, 0, 255).astype(np.uint8))
        ims.append(im.resize((im.width * scale, im.height * scale), Image.NEAREST))
    pal = Image.fromarray(np.concatenate([np.asarray(i) for i in ims[::max(1, len(ims) // 8)]], 0)).quantize(
        colors=255, method=Image.MEDIANCUT, dither=Image.NONE)
    q = [i.quantize(palette=pal, dither=Image.NONE) for i in ims]
    q[0].save(path, save_all=True, append_images=q[1:], duration=int(round(1000 / fps)), loop=0, disposal=2)


_ACACHE = {}


def _job(args):
    name, an, i = args
    import pillbug_designs as D
    if name not in _ACACHE:
        _ACACHE[name] = (D.get(name), None)
        _ACACHE[name] = (_ACACHE[name][0], anims(_ACACHE[name][0]))
    d, A = _ACACHE[name]
    f = A[an][i]
    a = render(d, f['pose'], yaw=f.get('yaw', YAW))
    k = f.get('fx')
    if k:
        a = fx(a, k[0], k[1], d)
    return a


def export(names, root, procs=4):
    """Render every animation of every toy into root/<toy>/sprites/."""
    import json
    import os
    from multiprocessing import Pool
    from PIL import Image
    import pillbug_designs as D
    jobs, plan = [], []
    for nm in names:
        A = anims(D.get(nm))
        for an in ANIM_ORDER:
            plan.append((nm, an, len(A[an])))
            jobs += [(nm, an, i) for i in range(len(A[an]))]
    with Pool(procs) as pool:
        frames = pool.map(_job, jobs, chunksize=3)
    k = 0
    out = {}
    for nm, an, n in plan:
        out.setdefault(nm, {})[an] = frames[k:k + n]
        k += n
    for nm, A in out.items():
        d = D.get(nm)
        od = os.path.join(root, nm, 'sprites')
        os.makedirs(od, exist_ok=True)
        index = dict(name=nm, title=d.title, fps=FPS, frame_w=FRAME[0], frame_h=FRAME[1], anchor=list(ANCHOR),
                     animations={})
        for an, frs in A.items():
            w, h = FRAME
            sheet = np.concatenate(frs, 1)
            Image.fromarray(sheet, 'RGBA').save(os.path.join(od, f'{an}_sheet.png'), optimize=True)
            Image.fromarray(frs[0], 'RGBA').save(os.path.join(od, f'{an}_f0.png'), optimize=True)
            Image.fromarray(sheet, 'RGBA').resize((sheet.shape[1] * 4, h * 4), Image.NEAREST).save(
                os.path.join(od, f'{an}_sheet_4x.png'), optimize=True)
            _gif(frs, os.path.join(od, f'{an}.gif'), FPS)
            meta = dict(name=nm, anim=an, frames=len(frs), fps=FPS, w=w, h=h, sheet_cols=len(frs),
                        anchor=list(ANCHOR), sheet=f'{an}_sheet.png', loop=an not in ('roll_up', 'unroll', 'ram',
                                                                                     'hit', 'victory'))
            with open(os.path.join(od, f'{an}.json'), 'w') as fh:
                json.dump(meta, fh, indent=1)
            index['animations'][an] = meta
        with open(os.path.join(od, f'{nm}_sprites.json'), 'w') as fh:
            json.dump(index, fh, indent=1)
        still = A['idle'][0]
        Image.fromarray(still, 'RGBA').save(os.path.join(od, f'{nm}.png'), optimize=True)
        Image.fromarray(still, 'RGBA').resize((FRAME[0] * 4, FRAME[1] * 4), Image.NEAREST).save(
            os.path.join(od, f'{nm}_4x.png'), optimize=True)
        # a contact sheet: every animation, every frame, on the card, 3x
        rows = [np.concatenate(A[an] + [np.zeros_like(A[an][0])] * (24 - len(A[an])), 1) for an in ANIM_ORDER]
        sh = np.concatenate(rows, 0).astype(np.float32)
        al = sh[..., 3:4] / 255
        rgb = sh[..., :3] * al + np.array(GIF_BG) * (1 - al)
        im = Image.fromarray(rgb.astype(np.uint8))
        im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(os.path.join(od, f'{nm}_all_anims_2x.png'),
                                                                       optimize=True)
        print('  sprites', nm, ', '.join(f'{an} {len(f)}' for an, f in A.items()))
    return out
