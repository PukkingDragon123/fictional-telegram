"""The pill bug toys' bodies: an articulated isopod sculpted as distance
fields (pillbug_sdf.py), one rigid node per plate so it can really roll up.

The body plan
-------------
Every body plate (seven tergites T1..T7, two pleon rings, the telson) is a
slab of the same spheroid shell, wide W across, R round the roll axis. In
the ball pose all the plates share that spheroid's centre, fanned round the
lateral axis z, so they close into a ball. In the walking pose each joint
opens about a hinge on the back (the dorsal membrane): the shell stays shut
on top and the slabs, which overlap more and more below the surface, never
open a gap underneath. The head (with its bead eyes and antennae) hangs from
under the front of T1 and tucks into the ball; seven pairs of short legs hang
from the belly plates (sternites) and fold away.

    pose = Pose(curl=0.0, ...)            # 0 walking .. 1 rolled into a ball
    nodes = body_nodes(design, pose)      # {node name: 4x4 node -> world}
    comps = build_components(design)      # the geometry, per node

Units: the toy is about 3 long; y up, x forward (head), z to its left.
The design itself (colours, armour) lives in pillbug_designs.py."""
import math
import numpy as np
from pillbug_sdf import Comp, affine, rot_x, rot_y, rot_z, inv_rigid, UNION, SUB, INTER

TAU = 2 * math.pi

# name, width along the back (x R0), radius factor, width factor, walking gap to the next plate
PARTS = [
    ('t1', 0.95, 1.000, 1.000, 1.25),     # the hood over the face
    ('t2', 0.74, 0.996, 1.000, 1.00),
    ('t3', 0.74, 0.992, 0.996, 1.00),
    ('t4', 0.74, 0.988, 0.990, 1.00),
    ('t5', 0.74, 0.984, 0.980, 1.00),
    ('t6', 0.72, 0.978, 0.962, 0.95),
    ('t7', 0.68, 0.970, 0.935, 0.38),
    ('p1', 0.50, 0.960, 0.890, 0.22),
    ('p2', 0.46, 0.950, 0.840, 0.55),
    ('tel', 0.62, 0.940, 0.760, 0.0),
]
ROOT = 3                                     # T4 stays put; the rest swing round the centre
LEGGED = ('t1', 't2', 't3', 't4', 't5', 't6', 't7')


class Body:
    """The plate layout for one design.

    Every plate turns about the same axis (z through the centre), so the
    walking toy is a ball partly opened: a fat dome whose bands run from the
    hood at walk_front (degrees from the top, + forward) round to the telson
    at walk_back, spaced by each plate's walking gap. In the ball the plates
    close the full circle."""

    def __init__(self, R0=0.7, W0=0.52, parts=PARTS, walk_front=50.0, walk_back=-104.0):
        self.R0, self.W0 = R0, W0
        self.names = [p[0] for p in parts]
        self.w = np.array([p[1] for p in parts]) * R0
        self.R = np.array([p[2] for p in parts]) * R0
        self.W = np.array([p[3] for p in parts]) * W0
        gaps = np.array([p[4] for p in parts[:-1]])
        n = len(parts)
        half = self.w / (2 * self.R)                           # half angle each plate spans
        th = np.zeros(n)
        for j in range(ROOT - 1, -1, -1):
            th[j] = th[j + 1] + half[j + 1] + half[j]
        for j in range(ROOT + 1, n):
            th[j] = th[j - 1] - half[j - 1] - half[j]
        # the ball must close: squeeze or spread so the head end meets the tail end
        span = th[0] + half[0] - (th[-1] - half[-1])
        self.ball_scale = TAU / span
        self.half = half * self.ball_scale
        # walking: from walk_front back to walk_back, spaced by the gaps
        a0, a1 = math.radians(walk_front), math.radians(walk_back)
        cum = np.concatenate([[0.0], np.cumsum(gaps)])
        self.phi = a0 + (a1 - a0) * cum / cum[-1]
        # the ball, turned so the root plate stays where it walks
        th = th * self.ball_scale
        self.theta = th - th[ROOT] + self.phi[ROOT]

    def ball_frame(self, j):
        """Plate j's own frame (origin at the ball centre, y out through its middle) in the ball."""
        return affine(rot_z(-self.theta[j]))


def _rot_about(p, ang):
    """Rotation by ang about the z axis through point p, as a 4x4."""
    return affine(None, p) @ affine(rot_z(ang)) @ affine(None, -np.asarray(p))


class Pose:
    def __init__(self, curl=0.0, head=None, legs=None, ant=None, yaw=0.0, roll=0.0, flip=0.0, lift=0.0, x=0.0,
                 tilt=0.0, sway=0.0, rock=0.0, fan_extra=0.0):
        self.curl = curl            # 0 walking .. 1 ball
        self.head = head            # extra head pitch (+ up)
        self.legs = legs            # {leg index 0..13: (swing, tuck)} or a function
        self.ant = ant              # (left raise, left spread, right raise, right spread, bend)
        self.yaw = yaw              # turn about the vertical
        self.roll = roll            # ball rolling angle (about z)
        self.flip = flip            # 0 upright .. 1 on its back
        self.lift = lift            # up off the ground
        self.x = x                  # along the ground
        self.tilt = tilt            # pitch nose up (+) / down
        self.sway = sway            # bank side to side (about x)
        self.rock = rock            # rocking on its back when flipped
        self.fan_extra = fan_extra  # arch the back more (+) or flatten (-)


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def plate_angles(body, curl, fan_extra=0.0):
    """Each plate's angle from the top (+ forward) for a curl: the head end
    tucks first, then the tail."""
    n = len(body.names)
    out = np.zeros(n)
    for j in range(n):
        if j < ROOT:
            cj = smooth(curl * 1.15 - 0.15 * (ROOT - 1 - j) / ROOT)
        elif j > ROOT:
            cj = smooth(curl * 1.1 - 0.1 * (j - ROOT - 1) / (n - ROOT - 1))
        else:
            cj = smooth(curl)
        walk = body.phi[j] + fan_extra * (j - ROOT) * (1 - smooth(curl))
        out[j] = walk + (body.theta[j] - walk) * cj
    return out


def plate_chain(body, curl, fan_extra=0.0):
    """Plate transforms (plate frame -> body frame), all about the centre."""
    return [affine(rot_z(-a)) for a in plate_angles(body, curl, fan_extra)]


def walk_plates(body, fan_extra=0.0):
    return plate_chain(body, 0.0, fan_extra)


def belly_cuts(body, depth=0.0):
    """Per plate (yc, tilt): a cut that lies level at the belly line (depth
    below the centre) in the walking pose, in the plate's own frame."""
    P = walk_plates(body)
    out = []
    for j, M in enumerate(P):
        n = M[:3, :3].T @ np.array((0, 1.0, 0))          # world up, in the plate's frame
        tilt = math.atan2(-n[0], n[1])
        yc = max(-depth - M[1, 3], -0.93 * body.R[j])
        out.append((min(yc, 0.03), tilt))
    return out


def _shell_points(body, j, k=9):
    """A few points on plate j's outside (plate frame), for finding the ground."""
    out = []
    if getattr(body, 'cuts', None) is not None:       # the skirt's bottom edge
        yc, tl = body.cuts[j]
        n = np.array((-math.sin(tl), math.cos(tl), 0))
        tg = np.array((n[1], -n[0], 0))
        for u in np.linspace(-1, 1, 5):
            for s in (-1, 1):
                p = n * yc + tg * u * body.w[j] * 0.45
                out.append((p[0], p[1], s * body.W[j] * 0.9))
    hw = body.w[j] / 2
    for u in np.linspace(-1, 1, 5):
        for v in np.linspace(-1, 1, k):
            a = v * math.pi / 2
            x = u * hw * 0.9
            rr = math.sqrt(max(0.0, 1 - (x / body.R[j]) ** 2))
            out.append((x, body.R[j] * rr * math.cos(a), body.W[j] * rr * math.sin(a)))
    return np.array(out)


def body_nodes(design, pose):
    """Every node's 4x4 transform (node -> world) for a pose."""
    body = design.body
    n = len(body.names)
    P = plate_chain(body, pose.curl, pose.fan_extra)
    nodes = {body.names[j]: P[j] for j in range(n)}
    # head: hangs under the front of T1
    hp = design.head_pivot                         # in T1's frame
    t1 = P[0]
    walk_pitch = design.head_pitch
    tuck = smooth(pose.curl * 1.4)
    pitch_world = walk_pitch + (pose.head or 0.0)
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
        yaw_ = s * (design.ant_spread + spread) * (1 - fold) + s * 0.3 * fold
        pitch_ = design.ant_raise + raise_ - 2.0 * fold
        Rb = rot_y(yaw_) @ rot_z(pitch_)
        nodes[f'ant_{side}'] = H @ affine(Rb, base)
        bend = design.ant_bend + ant[4] + 0.6 * fold
        nodes[f'antf_{side}'] = nodes[f'ant_{side}'] @ affine(rot_y(s * 0.35 * (1 - fold)) @ rot_z(-bend),
                                                              (design.ant_len0, 0, 0))
    # legs
    for j, nm in enumerate(LEGGED):
        Pj = P[j]
        for s, side in ((1, 'l'), (-1, 'r')):
            li = j * 2 + (0 if s > 0 else 1)
            sw, tk = 0.0, 0.0
            if pose.legs is not None:
                sw, tk = pose.legs(li) if callable(pose.legs) else pose.legs.get(li, (0.0, 0.0))
            hip = (Pj @ np.array((*design.hip_local(j, s), 1.0)))[:3]
            fold_l = smooth(pose.curl * 1.3)
            # walking: upright in the world, splayed by its place along the body; curled: flat to the belly
            splay = (j - 3) * 0.16
            Rw = rot_y(s * 0.0 + splay * s * -1 + sw * s) @ rot_x(-s * tk)
            Rp = Pj[:3, :3] @ rot_x(-s * 1.2) @ rot_y(-splay * s)
            Rl = _slerp(Rw, Rp, fold_l)
            nodes[f'leg_{li}'] = affine(Rl, hip)              # the right legs are built mirrored
    # place in the world: on the ground, turned, rolled, flipped
    world = _placement(design, nodes, pose)
    return {k: world @ v for k, v in nodes.items()}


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
    # balls roll about their own centre
    if pose.roll:
        cen = W @ np.array((0, 0, 0, 1.0))
        W = _rot_about(cen[:3], -pose.roll) @ W
    if pose.flip > 0:                               # over onto its back, about the long axis
        ang = math.pi * smooth(pose.flip) + pose.rock
        top = design.body.R0 + design.clearance
        piv = np.array((0, top * 0.5, 0))
        F = affine(None, piv) @ affine(rot_x(ang)) @ affine(None, -piv)
        W = F @ W                                   # then it rests on its dome (below)
        lo2 = 1e9
        for j, nm in enumerate(body.names):
            pts = _shell_points(body, j)
            M = W @ nodes[nm]
            y = (pts @ M[:3, :3].T + M[:3, 3])[:, 1]
            lo2 = min(lo2, y.min())
        W = affine(None, (0, -lo2, 0)) @ W
    if pose.tilt or pose.sway:
        cen = W @ np.array((0, 0, 0, 1.0))
        W = affine(None, cen[:3]) @ affine(rot_x(pose.sway) @ rot_z(pose.tilt)) @ affine(None, -cen[:3]) @ W
    W = affine(rot_y(pose.yaw), (pose.x, pose.lift, 0)) @ W
    return W
