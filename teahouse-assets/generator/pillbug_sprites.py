"""Pixel-art sprites of the pill bug toys, drawn from their 3D sculpts
(pillbug_designs.py) the way kit3d.py draws the traveller's kit:

  - a few colour bands per material, hue-shifted, the band edges broken into
    clusters fixed to the surface (so they turn with the toy) rather than
    noise or dither
  - the paint (bark fissures, bloom, warts, gills, polished lips...) laid on
    in each node's own frame
  - no eyes (a real pill bug's are tiny facet patches, lost at this size);
    a glint on the glossy cuticle, metal and gold; glowing bits keep their light
  - a selective outline: the darkest tone of what is inside on the lit side,
    a warm near-black on the shadow side, a dark seam wherever a nearer
    plate, leg or antenna crosses a farther one; then lone specks cleared

render(design, pose, view) -> RGBA frame. anims(design) gives every
animation as a list of poses, simulated in pillbug_anims.py (fixed-step
physics, pillbug_physics.py; a landing's squash is drawn about the contact);
export() writes the sheets."""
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
ANCHOR = (40, 41)           # where the ground under the toy's middle lands
SCALE = 31.0                # px per model unit: the walking bug fills ~56 x 24 px of the frame
YAW, PITCH = 0.78, 0.3     # the three-quarter view, facing right, looking down onto the counter
EMIT = ('glow', 'flame', 'lens')
GLOSSY_MIN = 0.45           # materials rougher than this get no specular glint
PX_EYES = 1.0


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
    sq = None
    if pose.squash:                                   # volume-preserving, about the contact under it
        cen = nodes[design.body.names[PM.ROOT]][:3, 3]
        q = V @ np.array((cen[0], max(0.0, pose.lift) if pose.curl > 0.5 else 0.0, cen[2]))
        sy = 1.0 - pose.squash
        sq = (1 / math.sqrt(sy), sy, anchor[0] + q[0] * scale, anchor[1] - q[1] * scale)
    g = S.trace(T, w, h, scale, anchor, V, bound=3.6, steps=150, thick=0.34, squash=sq)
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
KO_LEAN = 0.42                  # on its back, rocked toward the viewer so the belly and legs show
ANIM_ORDER = ['turn', 'idle', 'walk', 'roll_up', 'unroll', 'roll', 'ram', 'hit', 'ko', 'victory']


def _ease(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def anims(design):
    """Every animation, simulated (pillbug_anims.py): {name: [dict(pose, yaw?, parts?)]}."""
    import pillbug_anims as PA
    return PA.anims(design)


def draw_parts(a, parts, anchor=ANCHOR):
    """The particles of a frame (grit, dust, sparkles) over it."""
    import pillbug_physics as PH
    if parts:
        PH.draw(a, parts, anchor[0], anchor[1])
    return a


def render_anim(design, name, frames):
    out = []
    for f in frames:
        a = render(design, f['pose'], yaw=f.get('yaw', YAW))
        out.append(draw_parts(a, f.get('parts')))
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
    return draw_parts(a, f.get('parts'))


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
    import pillbug_anims as PA
    for nm, A in out.items():
        d = D.get(nm)
        spd = PA.speeds(d)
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
            if an in spd:                    # the in-place loops: move the sprite this fast to the right
                meta['speed_px_s'] = spd[an]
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
