"""The pill bugs' bodies: an articulated isopod (Armadillidium-like)
sculpted as distance fields (pillbug_sdf.py), one rigid node per plate so it
really conglobates.

The body plan
-------------
Walking, the bug is a long low dome about twice as long as it is wide: one
smooth convex loaf (round, R, about the roll axis z when rolled; drawn out
long and low when walking) standing on its belly line, sliced across into
ten overlapping tergites - the seven pereon plates T1..T7 (T1 the longest,
its front corners wrapping the head) and three short, narrower pleon
segments P1..P3, the telson and uropods on P3. To roll up every plate turns
about the roll axis, the head swinging down and under, the pleon coming round
to close against it; each plate reaches on under its neighbours so the ball
never opens a gap. The head (cephalon, with its low frontal shield,
mouthparts and jointed antennae) hangs in front of T1; seven pairs of thin
jointed legs hang under the pereon plates.

    pose = Pose(curl=0.0, ...)            # 0 walking .. 1 rolled into a ball
    nodes = body_nodes(design, pose)      # {node name: 4x4 node -> world}

Units: the bug is about 1.5 long; y up, x forward (head), z to its left.
The design itself (colours, finish) lives in pillbug_designs.py."""
import math
import numpy as np
from pillbug_sdf import Comp, affine, rot_x, rot_y, rot_z, inv_rigid, UNION, SUB, INTER

TAU = 2 * math.pi

# name, radius factor, width factor; the creases between the plates, walking, as x / R0 from the front
# (design space: the stretch then draws the loaf out long and low)
PARTS = [
    ('t1', 1.000, 0.98),         # pereonite 1: the longest, its front corners round the head
    ('t2', 1.000, 1.0),
    ('t3', 1.000, 1.0),
    ('t4', 1.000, 1.0),
    ('t5', 0.995, 0.995),
    ('t6', 0.985, 0.98),
    ('t7', 0.97, 0.95),
    ('p1', 0.935, 0.87),         # the pleon: short segments, stepped down and in
    ('p2', 0.91, 0.82),
    ('p3', 0.89, 0.77),          # ... the last carries the telson and uropods
]
CREASES = (0.58, 0.36, 0.14, -0.08, -0.29, -0.49, -0.67, -0.77, -0.87)
ROOT = 4                                     # T5 stays put; the rest swing round the centre
LEGGED = ('t1', 't2', 't3', 't4', 't5', 't6', 't7')


class Body:
    """The plate layout for one design.

    Walking, the toy is one fat loaf (a squared-off spheroid R long, R high and
    W wide about a roll axis z set `drop` above the ground) sliced across into
    upright bands at the creases: the head shield in front, the tail plate behind. Each
    band's slab reaches on under its neighbours (its margins), so when every
    band turns about the roll axis to close the ball (head and tail swinging
    under, the middle staying) no gap opens."""

    def __init__(self, R0=0.7, W0=0.52, drop=0.35, parts=PARTS, creases=CREASES, fan_d=3.0, overlap=0.3):
        self.R0, self.W0, self.drop = R0, W0, drop
        n = len(parts)
        self.names = [p[0] for p in parts]
        self.R = np.array([p[1] for p in parts]) * R0
        self.W = np.array([p[2] for p in parts]) * W0
        cr = np.array(creases) * R0
        hi = np.concatenate([[R0], cr])                  # visible x span on top, front edge
        lo = np.concatenate([cr, [-R0]])
        self.xc = (hi + lo) / 2                          # the band's middle, along the body
        self.w = hi - lo                                 # its visible width
        self.xc[0] = lo[0] + 0.45 * self.w[0]            # the caps swell a little back from the very front
        self.xc[-1] = hi[-1] - 0.45 * self.w[-1]
        # angles on the ball: where each band's visible arc lies walking (on the sphere of radius R0)
        cap = math.pi / 2 + math.asin(min(0.95, drop / R0))
        sa = np.arcsin(np.clip(np.concatenate([[1.0], cr / R0, [-1.0]]), -1, 1))
        sa[0], sa[-1] = cap, -cap
        # the ball: the joints share out what the walking arcs leave of the circle, so the shield's
        # lower edge comes round to meet the tail plate's
        dl = (TAU - 2 * cap + overlap) / (n - 1)        # (and a little more, so they lap at the bottom)
        self.alpha = dl * (ROOT - np.arange(n))           # each band's turn into the ball
        # the margins under each neighbour: wide enough to cover the joint as it opens
        opening = np.abs(np.diff(self.alpha))             # per joint, front to back
        mf = np.concatenate([[0.0], opening * R0 * 0.62 + 0.02])   # reaching forward under the band in front
        mb = np.concatenate([opening * R0 * 0.62 + 0.02, [0.0]])   # reaching back under the band behind
        x1 = np.where(np.arange(n) == 0, R0 * 1.2, hi + mf)
        x0 = np.where(np.arange(n) == n - 1, -R0 * 1.2, lo - mb)
        self.xoff = (x0 + x1) / 2
        self.hw = (x1 - x0) / 2
        self.cap = cap
        # walking, each band leans a little (about the roll axis) so the creases fan out from a point
        # fan_d below the axis, the way the bands of a dome run, not like the slats of a radiator
        self.beta = np.clip(self.xc, -R0 * 0.75, R0 * 0.75) / fan_d
        self.beta -= self.beta[ROOT]

    def ball_frame(self, j):
        """Plate j's own frame in the ball (origin at the centre)."""
        return affine(rot_z(-self.alpha[j]))


def _rot_about(p, ang):
    """Rotation by ang about the z axis through point p, as a 4x4."""
    return affine(None, p) @ affine(rot_z(ang)) @ affine(None, -np.asarray(p))


class Pose:
    def __init__(self, curl=0.0, head=None, legs=None, ant=None, yaw=0.0, roll=0.0, flip=0.0, lift=0.0, x=0.0,
                 tilt=0.0, sway=0.0, rock=0.0, fan_extra=0.0, z=0.0, snap=0.0, seq=0.0, squash=0.0, roll_axis=None,
                 feet=None):
        self.curl = curl            # 0 walking .. 1 ball
        self.head = head            # extra head pitch (+ up)
        self.legs = legs            # {leg index 0..13: (swing, tuck[, knee])} or a function
        self.ant = ant              # (left raise, left spread, right raise, right spread, bend[, left bend, right bend])
        self.yaw = yaw              # turn about the vertical
        self.roll = roll            # ball rolling angle (about z, or about roll_axis)
        self.flip = flip            # 0 upright .. 1 on its back
        self.lift = lift            # up off the ground
        self.x = x                  # along the ground
        self.z = z                  # across the ground
        self.tilt = tilt            # pitch nose up (+) / down
        self.sway = sway            # bank side to side (about x)
        self.rock = rock            # rocking on its back when flipped
        self.fan_extra = fan_extra  # arch the back more (+) or flatten (-)
        self.snap = snap            # the plates closing past the ball (the snap's overshoot), 0..~0.1
        self.seq = seq              # how much the plates open one after another, front first (0..0.6)
        self.squash = squash        # volume-preserving squash on a landing (+ flatter, - taller); drawn, not posed
        self.roll_axis = roll_axis  # world axis the ball rolls about (None: its own z)
        self.feet = feet            # {leg index: foot target (x, y, z) in the ground frame under it}: planted feet


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def plate_angles(body, curl, fan_extra=0.0, snap=0.0, seq=0.0):
    """Each band's turn about the roll axis (+ forward and down) for a curl:
    the head end tucks first, then the tail. fan_extra arches the back; snap
    carries the bands on past the ball (the overshoot as they clack shut);
    seq opens them one after another, front first."""
    n = len(body.names)
    out = np.zeros(n)
    for j in range(n):
        c = curl
        if seq:
            rank = j / (n - 1)
            c = min(1.0, max(0.0, (curl - seq * (1 - rank)) / (1 - seq)))
        if j < ROOT:
            cj = smooth(c * 1.15 - 0.15 * (ROOT - 1 - j) / ROOT)
        elif j > ROOT:
            cj = smooth(c * 1.1 - 0.1 * (j - ROOT - 1) / (n - ROOT - 1))
        else:
            cj = smooth(c)
        walk = body.beta[j] + fan_extra * (j - ROOT)
        out[j] = walk + (body.alpha[j] - walk) * cj + snap * (body.alpha[j] - body.alpha[ROOT])
    return out


def plate_chain(body, curl, fan_extra=0.0, snap=0.0, seq=0.0):
    """Plate transforms (plate frame -> body frame), all about the roll axis."""
    return [affine(rot_z(-a)) for a in plate_angles(body, curl, fan_extra, snap, seq)]


def walk_plates(body, fan_extra=0.0):
    return plate_chain(body, 0.0, fan_extra)


def belly_cuts(body, depth=0.0):
    """Per plate (yc, tilt): the belly line, level in the walking pose, depth
    below the roll axis, in the plate's own frame."""
    out = []
    for M in walk_plates(body):
        n = M[:3, :3].T @ np.array((0, 1.0, 0))          # world up, in the plate's frame
        out.append((-depth, math.atan2(-n[0], n[1])))
    return out


def _shell_points(body, j, k=9):
    """Points on plate j's outside (plate frame) above its belly cut, for finding the ground."""
    R, W = body.R[j], body.W[j]
    x0, x1 = body.xoff[j] - body.hw[j], body.xoff[j] + body.hw[j]
    yc, tilt = body.cuts[j] if getattr(body, 'cuts', None) is not None else (-R, 0.0)
    out = []
    for x in np.linspace(max(-R, x0), min(R, x1), 7):
        rr = math.sqrt(max(0.0, 1 - (x / R) ** 2))
        for a in np.linspace(-math.pi, math.pi, 2 * k + 1):
            p = (x, R * rr * math.cos(a), W * rr * math.sin(a))
            if -math.sin(tilt) * p[0] + math.cos(tilt) * p[1] >= yc:     # above the (level) belly cut
                out.append(p)
    return np.array(out) if out else np.zeros((1, 3))


def body_nodes(design, pose):
    """Every node's 4x4 transform (node -> world) for a pose."""
    body = design.body
    n = len(body.names)
    P = plate_chain(body, pose.curl, pose.fan_extra, pose.snap, pose.seq)
    nodes = {body.names[j]: P[j] for j in range(n)}
    # head: hangs under the front of T1
    hp = design.head_pivot                         # in T1's frame
    t1 = P[0]
    walk_pitch = design.head_pitch
    tuck = smooth(pose.curl * 1.4)
    pitch_world = walk_pitch + (pose.head or 0.0)
    hp = np.asarray(hp, float) * (1 - getattr(design, 'head_pull', 0.0) * tuck)   # drawn in as it rolls up
    head_walk = affine(rot_z(pitch_world), (t1 @ np.array((*hp, 1.0)))[:3])
    ball_head = t1 @ affine(rot_z(design.head_tuck), hp)
    # blend the head rotation from level-in-the-world to tucked into T1
    a_walk = math.atan2(head_walk[1, 0], head_walk[0, 0])
    a_ball = math.atan2(ball_head[1, 0], ball_head[0, 0])
    da = (a_ball - a_walk + math.pi) % TAU - math.pi
    nodes['head'] = affine(rot_z(a_walk + da * tuck), head_walk[:3, 3])
    # antennae on the head
    H = nodes['head']
    ant = pose.ant or (0.0, 0.0, 0.0, 0.0, 0.0)
    fold = smooth(pose.curl * 1.5)
    for s, side in ((1, 'l'), (-1, 'r')):
        raise_, spread = (ant[0], ant[1]) if s > 0 else (ant[2], ant[3])
        base = design.ant_base * np.array((1, 1, s))
        yaw_ = -s * (design.ant_spread + spread) * (1 - fold) - s * 0.3 * fold     # outward
        pitch_ = design.ant_raise + raise_ - 2.0 * fold
        Rb = rot_y(yaw_) @ rot_z(pitch_)
        nodes[f'ant_{side}'] = H @ affine(Rb, base)
        bend = design.ant_bend + ant[4] + 0.6 * fold + (ant[5 if s > 0 else 6] if len(ant) > 6 else 0.0)
        nodes[f'antf_{side}'] = nodes[f'ant_{side}'] @ affine(rot_y(-s * 0.35 * (1 - fold)) @ rot_z(-bend),
                                                              (design.ant_len0, 0, 0))
    # place in the world: on the ground, turned, rolled, flipped
    world = _placement(design, nodes, pose)
    out = {k: world @ v for k, v in nodes.items()}
    # legs: hip and knee; planted feet are found by inverse kinematics in the world
    fold_l = smooth(pose.curl * 1.3)
    G = affine(rot_y(pose.yaw), (pose.x, 0.0, pose.z))
    for j, nm in enumerate(LEGGED):
        Pj = P[j]
        for s, side in ((1, 'l'), (-1, 'r')):
            li = j * 2 + (0 if s > 0 else 1)
            hip = (Pj @ np.array((*design.hip_local(j, s, pose.curl), 1.0)))[:3]
            q = (0.0, 0.0, 0.0)
            if pose.legs is not None:
                q = pose.legs(li) if callable(pose.legs) else pose.legs.get(li, (0.0, 0.0))
            q = tuple(q) + (0.0,) * (3 - len(q))
            tgt = pose.feet.get(li) if pose.feet else None
            if tgt is not None and fold_l < 1:
                q = _leg_ik(design, world, Pj, hip, j, s, fold_l, (G @ np.array((*tgt, 1.0)))[:3], q)
            L, K = _leg(design, Pj, hip, j, s, fold_l, q)
            out[f'leg_{li}'] = world @ L
            out[f'legd_{li}'] = world @ L @ K
    return out


def _leg(design, Pj, hip, j, s, fold_l, q):
    """A leg's hip transform and its knee (relative to the hip) for (swing, tuck, knee)."""
    sw, tk, kn = q
    # walking: upright in the world, splayed by its place along the body; curled: flat to the belly
    splay = (j - 3) * 0.16
    Rw = rot_y(-splay * s + sw * s) @ rot_x(-s * tk)
    Rp = Pj[:3, :3] @ rot_x(-s * 1.2) @ rot_y(-splay * s)
    Rl = _slerp(Rw, Rp, fold_l)
    knee = design.knee_local(j, s)
    return affine(Rl, hip), affine(rot_x(s * kn * (1 - fold_l)), knee)


def _foot(design, world, Pj, hip, j, s, fold_l, q):
    L, K = _leg(design, Pj, hip, j, s, fold_l, q)
    return (world @ L @ K @ np.array((*design.foot_local(j, s), 1.0)))[:3]


LEG_LO = np.array((-0.95, -0.9, -1.6))
LEG_HI = np.array((0.95, 1.3, 1.1))


def _leg_ik(design, world, Pj, hip, j, s, fold_l, target, q0):
    """(swing, tuck, knee) putting the foot on a world target: damped least squares."""
    q = np.clip(np.array(q0, float), LEG_LO, LEG_HI)
    lam = 1e-3
    for _ in range(8):
        f = _foot(design, world, Pj, hip, j, s, fold_l, q)
        err = target - f
        if err @ err < 1e-9:
            break
        J = np.zeros((3, 3))
        for k in range(3):
            dq = q.copy()
            dq[k] += 1e-4
            J[:, k] = (_foot(design, world, Pj, hip, j, s, fold_l, dq) - f) / 1e-4
        step = np.linalg.solve(J.T @ J + lam * np.eye(3) + np.diag((0.0, 0.02, 0.0)) * 0, J.T @ err)
        q = np.clip(q + step, LEG_LO, LEG_HI)
    return tuple(q)


def _slerp(A, B, t):
    """Blend two rotations (via their relative axis-angle)."""
    if t <= 0:
        return A
    if t >= 1:
        return B
    D = A.T @ B
    ang = math.acos(max(-1.0, min(1.0, (np.trace(D) - 1) / 2)))
    if ang < 1e-6:
        return A
    ax = np.array((D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1])) / (2 * math.sin(ang))
    a = ang * t
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    Rt = np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
    return A @ Rt


def _placement(design, nodes, pose):
    body = design.body
    # the lowest point of the shell (and the feet when walking)
    lo = 1e9
    for j, nm in enumerate(body.names):
        pts = _shell_points(body, j)
        M = nodes[nm]
        y = (pts @ M[:3, :3].T + M[:3, 3])[:, 1]
        lo = min(lo, y.min())
    c = smooth(pose.curl)
    clear = design.clearance * (1 - c) ** 2
    if pose.flip > 0:
        clear = 0.0
    W = affine(None, (0, -lo + clear, 0))
    # balls roll about their own centre, and rest on whatever part of them is lowest
    if pose.roll:
        cen = W @ np.array((0, 0, 0, 1.0))
        if pose.roll_axis is None:
            W = _rot_about(cen[:3], -pose.roll) @ W
        else:
            Rr = _axis_angle(pose.roll_axis, pose.roll)
            W = affine(None, cen[:3]) @ affine(Rr) @ affine(None, -cen[:3]) @ W
        if c > 0.5:
            W = affine(None, (0, -_lowest(body, nodes, W) + clear, 0)) @ W
    if pose.flip > 0:                               # over onto its back, about the long axis
        ang = math.pi * smooth(pose.flip) + pose.rock
        top = design.body.R0 + design.clearance
        piv = np.array((0, top * 0.5, 0))
        F = affine(None, piv) @ affine(rot_x(ang)) @ affine(None, -piv)
        W = F @ W                                   # then it rests on its dome (below)
        W = affine(None, (0, -_lowest(body, nodes, W), 0)) @ W
    if pose.tilt or pose.sway:
        cen = W @ np.array((0, 0, 0, 1.0))
        W = affine(None, cen[:3]) @ affine(rot_x(pose.sway) @ rot_z(pose.tilt)) @ affine(None, -cen[:3]) @ W
    W = affine(rot_y(pose.yaw), (pose.x, pose.lift, pose.z)) @ W
    return W


def _lowest(body, nodes, W):
    lo = 1e9
    for j, nm in enumerate(body.names):
        pts = _shell_points(body, j)
        M = W @ nodes[nm]
        lo = min(lo, (pts @ M[1, :3] + M[1, 3]).min())
    return lo


def _axis_angle(axis, ang):
    """Rotation by ang about a unit axis (right-handed)."""
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K
