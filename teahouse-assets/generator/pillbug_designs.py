"""The six pill bug battle toys: their geometry on top of the shared body plan
(pillbug_model.py), their materials and their paint. All six are chunky
collectible vinyl toys: soft matte colour running from one hue at the head
to another at the tail, paler skirt lobes, a wide face panel in its own
colour under the head shield's rim, and bold, smooth ornaments.

  ashbark       silver ash bark going darker to the tail, a few bold charcoal
                fissures, a violet spirit glow down in the seams, a twig and
                one ash leaf on the shield
  mistberry     plump, dusky blue running to plum under a pale waxy bloom, a
                crest of two leaves, a berry calyx for a tail
  ember         hearth red into orange, rows of big blunt flame spikes along
                the bands with glowing tips, coals glowing along the skirt
  ironclad      gunmetal into dark iron, polished band edges, big rivets, a
                grille of slits in its iron face plate, a brass headlamp: from
                the Iron Roads
  silence_root  bone white going cold blue-grey, rows of big chunky knobs,
                three thick pale roots draped down its flanks
  amanita       a red amanita cap with big white warts, a pink gilled skirt,
                a dark red fringe over its face, a gold hoop on one antenna and a
                gold chain round its middle (after the mushroom-hat lady)

Each design is a Design: a Body (the plate layout), where the head and legs
hang, build(curl) which returns the components (pillbug_sdf.Comp) node by
node, MATS (per material a pixel ramp dark -> light, hue-shifted, and PBR
values for the 3D export), and the paint: px_paint() nudges the sprite's
materials and ramp indices, col3d() gives the mesh its vertex colours. Both
read the same surface coordinates, fixed to each node, so the paint turns,
rolls and curls with the toy."""
import math
import numpy as np
from pillbug_sdf import Comp, affine, rot_x, rot_y, rot_z, frame_from, UNION, SUB, INTER
from pillbug_model import Body, LEGGED, belly_cuts
from kit3d import vnoise

TAU = 2 * math.pi


def _n(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 + 1 / 32


def vramp(rgb, k=7, cool=(48, 36, 84), warm=(255, 246, 226), mid=0.6):
    """A hue-shifted pixel ramp round a mid colour: the darks lean cool and
    violet, the lights warm, like the shading on soft vinyl."""
    c = np.array(rgb, float)
    dark = c * 0.3 + np.array(cool) * 0.24
    light = np.minimum(255, c * 0.7 + np.array(warm) * 0.38)
    out = []
    for i in range(k):
        t = i / (k - 1)
        if t <= mid:
            col = dark + (c - dark) * (t / mid)
        else:
            col = c + (light - c) * ((t - mid) / (1 - mid))
        out.append(tuple(int(round(v)) for v in np.clip(col, 0, 255)))
    return out


def vinyl(rgb, rough=0.55, k=7, **kw):
    """A material: soft matte vinyl in this colour (pixel ramp, PBR values)."""
    return dict(ramp=vramp(rgb, k), base=tuple(np.array(rgb, float) / 255), rough=rough, metal=0.0, **kw)


def ramp_at(ramp, t):
    """Smoothly sample a ramp (for the 3D colours), t in 0..1 (array)."""
    r = np.asarray(ramp, float) / 255.0
    t = np.clip(np.asarray(t, float), 0, 1) * (len(r) - 1)
    i = np.clip(np.floor(t).astype(int), 0, len(r) - 2)
    f = (t - i)[..., None]
    return r[i] * (1 - f) + r[i + 1] * f


def smoothstep(e0, e1, x):
    t = np.clip((np.asarray(x, float) - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


EYE = dict(ramp=[(6, 6, 12), (16, 16, 26), (34, 34, 50), (70, 72, 96), (120, 124, 150)], base=(0.012, 0.012, 0.02),
           rough=0.06, metal=0.0, clear=1.0)


class Design:
    name = 'base'
    title = 'Pill bug'
    blurb = ''
    R0, W0 = 0.7, 0.56          # roll radius, half width (before the skirt flares)
    drop = 0.15                 # the belly line, just below the roll axis: a low dome
    stretch = 1.06              # walking, the loaf is this much longer than it is round
    skew = 0.32                 # ... its front drawn out long and low into the shield, its back short and round
    square = 2.3                # how square the loaf is (2: a ball, more: a loaf with upright sides)
    clearance = 0.004
    head_pitch = 0.0
    bulge = 0.05                # how deep the soft creases between the bands are
    bulge_ball = 0.3            # ... and how much of that is left in the ball
    rim_w = 0.14
    head_tuck = 0.0
    head_pull = 0.42            # rolled up, the face draws this much of the way in toward the middle
    # the face panel: a wide flat plate filling a cave cut in the shield's front under its rim. It is
    # placed from the shield itself: from face_h[0] to face_h[1] above the ground, its middle face_in
    # behind the shield's front, its top leaning back by tilt; t its thickness, hw its half width,
    # its front curved in plan to follow the shield's; the rim laps rim_lap over its top edge
    face_h = (0.07, 0.4)
    face_in = 0.055
    visor = dict(t=0.06, hw=0.44, tilt=0.32, rnd=0.05)
    rim_lap = 0.04
    ant_spread, ant_raise, ant_bend = 0.95, -0.28, 0.3
    ant_len0 = 0.06
    ant_len1 = 0.07
    ant_r = 0.03
    eye_r = 0.095               # the eyes: big glossy ovals in the face panel's lower corners, lidded by it
    eye_at = (0.3, 0.12)        # ... how far out (z) and how far above the panel's lower edge (y)
    eye_lid = 0.4               # ... how much of the eye the panel's edge hides
    px_eyes = 1.0               # eye scale (the sprites set more, so they read at 80 x 56)
    plate_round = 0.03
    lip_h = 0.0                # how proud the back lip stands (0: none, the plates just bulge)
    lip_w = 0.075
    flare = 0.17               # the skirt: each band's ends flare out into a rounded lobe at the ground
    lobe = 0.075               # ... and the lobes are cut apart, a notch this high at each crease
    ball_reach = 0.22          # rolled up, the bands reach this much further round (their belly cut drops)
    curl = 0.0
    MATS = {}

    def __init__(self):
        self.body = Body(self.R0, self.W0, self.drop)
        b = self.body
        self.cuts = belly_cuts(b, self.drop)
        b.cuts = self.cuts
        from pillbug_model import walk_plates
        T1 = walk_plates(b)[0]
        self.T1w = T1
        self.place_face()
        self.head_pivot = (np.linalg.inv(T1) @ np.array((self.head_at[0], self.head_at[1], 0.0, 1.0)))[:3]
        hw = self.visor['r'][2]
        self.ant_base = self.panel_point(hw - 0.02, -0.02, -0.035)   # from under the rim at the panel's ends
        self.mat_names = list(self.MATS)

    def shield_front(self, y, z):
        """How far forward the shield's loaf reaches (walking, x as built) at y about the roll axis, z across."""
        b = self.body
        p_ = self.square
        R, W = b.R[0], b.W[0]
        v = max(0.0, 1 - abs(y / R) ** p_ - abs(z / W) ** p_)
        return R * self.stretch * v ** (1 / p_) * (1 + self.skew)

    def place_face(self):
        """Fit the face panel into the shield's front: its height, where it stands, the curve of its
        front in plan; and the cave cut for it under the rim."""
        v = dict(self.visor)
        t, hw, tl = v['t'], v['hw'], v['tilt']
        y0, y1 = self.face_h[0] - self.drop, self.face_h[1] - self.drop
        ym = (y0 + y1) / 2
        hh = (y1 - y0) / 2 / math.cos(tl)
        fx = self.shield_front(ym, 0.0) - self.face_in
        self.head_at = (fx - t * math.cos(tl), ym - t * math.sin(tl))
        bz = hw + 0.06                               # the plan curve: an ellipse through the shield's front
        back = self.shield_front(ym, 0.0) - self.shield_front(ym, hw)
        a = back / max(0.2, 1 - math.sqrt(max(0.0, 1 - (hw / bz) ** 2)))
        v.update(c=(0.0, 0.0), r=(t, hh, hw), curve=(a, bz))
        self.visor = v

    # ------------------------------------------------------------ geometry
    def build(self, curl=0.0):
        """The components for a pose: the plates' ends narrow as it curls, so
        the sides of the ball close like the spokes of a wheel."""
        self.curl = curl
        comps = []
        b = self.body
        for j, nm in enumerate(b.names):
            comps += self.plate(j, nm)
        comps += self.head()
        comps += self.antennae()
        comps += self.legs()
        comps += self.extras()
        return [c for c in comps if c.prims]

    def shell_mat(self, j):
        return 'shell'

    def plate(self, j, nm):
        """One body band: a thick slab of the shell whose arch is nearly square
        (a loaf), its ends flaring into a rounded lobe at the ground, swelling
        between soft creases; the belly plate under it."""
        b = self.body
        R, W = b.R[j], b.W[j]
        hw = b.w[j] / 2
        yc, tilt = self.cuts[j]
        c = Comp(f'{nm}_shell', nm, self.shell_mat(j), step=0.007)
        rnd = self.plate_round
        cu = min(1.0, max(0.0, (self.curl - 0.45) / 0.45))
        W = self.band_W(j)                           # rolled up, the wide shield comes in to the ball's width
        sq = self.sq()
        sx = self.sx()
        bul = self.bulge * (1 + (self.bulge_ball - 1) * cu)
        lc, lw = self.lobe_span(j)
        ycb = yc - self.ball_reach * cu               # rolled up, each band reaches on round under the ball
        c.plate(np.eye(4), R, W, b.hw[j] * sx, ycb, rnd, xoff=b.xoff[j] * sx, tilt=tilt,
                flare=self.flare * (1 - 0.7 * cu), bulge=bul, rim=self.rim_w, tuck=0.1 * cu, square=sq,
                bulge_c=self.bulge_at(j) * sx, bulge_w=self.bulge_width(j) * sx, stretch=sx, skew=self.skew * (1 - cu),
                lobe=self.lobe * (1 - cu), lobe_c=lc * sx, lobe_w=lw * sx,
                narrow=max(0.0, 1 - b.W[min(j + 1, len(b.names) - 1)] / W + 0.08) if j == 0 else 0.0)
        fc = min(1.0, max(0.0, (self.curl - 0.2) / 0.4))
        fc = 1 - fc * fc * (3 - 2 * fc)               # the cave closes as the face tucks away under the rim
        if j == 0 and fc > 0.02:                     # the cave under the shield's rim, where the face sits:
            v = self.visor                           # a box leaning with the panel, its back wall just behind
            t, hh, hw = v['r']                       # the panel's front, its top just under the panel's top;
            Rv = rot_z(v['tilt'])                    # it goes where the face goes (its frame in T1's), and
            from pillbug_model import body_nodes, Pose   # rolling up it closes over the face
            nd = body_nodes(self, Pose(curl=self.curl))
            H = np.linalg.inv(nd['t1']) @ nd['head']
            top, bot = hh - self.rim_lap, -hh - 0.4  # (deep enough for the panel's swept-back ends: the
            rx = 0.4                                 # panel itself fills it from its front back)
            back = v['curve'][0] * (1 - math.sqrt(max(0.0, 1 - ((hw - 0.02) / v['curve'][1]) ** 2))) + 0.03
            cb = Rv @ np.array((t - back + rx, (top + bot) / 2, 0.0))
            f = fc
            c.box(H[:3, :3] @ cb + H[:3, 3], (rx, (top - bot) / 2 * f + 0.001, (hw - 0.02) * f + 0.001),
                  R=H[:3, :3] @ Rv, rnd=0.05 * f, k=0.03, op=SUB)
            # and under the panel's lower edge a shadowy slot back into the face, the mouthparts in it
            pb = Rv @ np.array((t, -hh, 0.0))        # the panel's lower front edge
            cb = pb + np.array((-0.12 + rx, 0.01 - 0.2, 0.0))
            c.box(H[:3, :3] @ cb + H[:3, 3], (rx, 0.2 * f + 0.001, (hw - 0.03) * f + 0.001), R=H[:3, :3],
                  rnd=0.03 * f, k=0.02, op=SUB)
        lw = self.lip_w
        if self.lip_h > 0:
            c.plate(np.eye(4), R + self.lip_h, W * 0.9, lw / 2, yc + 0.02, rnd * 0.8, xoff=b.xc[j] - hw + lw / 2,
                    tilt=tilt, k=0.03, square=sq)
        out = [c]
        if nm == 't4':                              # a recessed hub that closes the ball's sides; rolled
            hub = Comp('hub', nm, self.shell_mat(j), step=0.009)   # up it swells into a core under the bands
            hub.ell((0, 0, 0), (0.44 + 0.16 * cu, 0.44 + 0.16 * cu, W * (0.9 - 0.04 * cu)))
            hub.box((0, yc + 0.04 - 0.5 - 1.2 * cu, 0), (0.7, 0.5, W * 1.2), op=SUB)
            out.append(hub)
        if j > 0 and (nm.startswith('t') or nm in ('p1', 'p2')):
            s = Comp(f'{nm}_belly', nm, 'belly', step=0.008)
            Rb = rot_z(tilt)                          # level with the belly line
            nrm = Rb @ np.array((0, 1.0, 0))
            kx = self.kx(b.xc[j])
            ctr = Rb @ np.array((b.xc[j] * sx * kx, yc, 0)) + nrm * 0.035
            wz = self.half_width(j, b.xc[j] * sx, yc + 0.06) * 0.62
            s.box(ctr, (hw * 0.9 * sx * kx, 0.05, wz), R=Rb, rnd=0.04)
            out.append(s)
        return out

    def lobe_span(self, j):
        """Band j's skirt lobe: its middle and half length along the body (design units, before
        the stretch). The shield's runs on to its front, the tail plate's round its back."""
        from pillbug_model import CREASES
        b = self.body
        cr = [b.R0] + [c * b.R0 for c in CREASES] + [-b.R0]
        hi, lo = cr[j], cr[j + 1]
        if j == 0:
            hi = b.R0 * 1.25
        if j == len(b.names) - 1:
            lo = -b.R0 * 1.25
        return (hi + lo) / 2, (hi - lo) / 2

    def lobe_weight(self, j, X):
        """1 across the lobe's middle, 0 at its creases (X design x times the stretch)."""
        lc, lw = self.lobe_span(j)
        sx = self.sx()
        u = (np.asarray(X, float) - lc * sx) / (lw * sx)
        return np.sqrt(np.clip(1 - u * u, 0, 1))

    def band_W(self, j):
        """Band j's loaf half-width for the current curl: rolling up, the wide
        shield comes in to the ball's width."""
        b = self.body
        W = b.W[j]
        if j == 0:
            cu = min(1.0, max(0.0, (self.curl - 0.45) / 0.45))
            W = W + (b.W[1] * 1.02 - W) * cu
        return W

    def half_width(self, j, x, y):
        """How wide band j's loaf is (half, in z) at x, y in its own frame (design x), for the current curl."""
        b = self.body
        sx, p_ = self.sx(), self.sq()
        Rx = b.R[j] * sx
        lx, ly = self.to_loaf(j, x, y)
        v = 1 - abs(lx / Rx) ** p_ - abs(ly / b.R[j]) ** p_
        return self.band_W(j) * max(0.0, v) ** (1 / p_)

    def to_loaf(self, j, x, y):
        """A band's own frame -> its loaf's (level walking: the body's frame)."""
        t = self.cuts[j][1]
        return math.cos(t) * x + math.sin(t) * y, -math.sin(t) * x + math.cos(t) * y

    def hip_local(self, j, s):
        yc, tilt = self.cuts[j]
        b = self.body
        x = b.xc[j] * self.stretch - (0.12 if j == 0 else 0.0) + (0.1 if j == len(b.names) - 1 else 0.0)
        c0 = self.curl
        self.curl = 0.0
        z = min(0.36 * b.W[j], 0.55 * self.half_width(j, x, yc + 0.075))
        x = x * self.kx(x)
        self.curl = c0
        return rot_z(tilt) @ np.array((x, yc + 0.075, 0)) + np.array((0, 0, s * (0.3 * b.W[j] if j == 0 else z)))

    def visor_frame(self):
        v = self.visor
        return affine(rot_z(v['tilt']), (v['c'][0], v['c'][1], 0.0))

    def panel_front(self, z):
        """How far forward the face panel's front is at z (its own frame, before the tilt)."""
        v = self.visor
        t = v['r'][0]
        a, bz = v['curve']
        return t + a * (math.sqrt(max(0.0, 1 - (z / bz) ** 2)) - 1)

    def panel_point(self, z, y, back=0.0):
        """A point on the face panel's front (head frame): z across, y up from its middle."""
        v = self.visor
        q = np.array((self.panel_front(z) - back, y, z))
        return np.array((v['c'][0], v['c'][1], 0.0)) + rot_z(v['tilt']) @ q

    def head(self):
        """The face, under the shield's front rim: a wide, flat, slightly
        recessed panel spanning almost the shield's width, curved in plan to
        follow its rim; the two big glossy eyes set into its lower outer
        corners, their tops tucked under its edge; behind and under it the
        dark face, and small mouthparts at the bottom middle."""
        v = self.visor
        t, hh, hw = v['r']
        a, bz = v['curve']
        Rv = rot_z(v['tilt'])
        c0 = np.array((v['c'][0], v['c'][1], 0.0))
        P = lambda q: c0 + Rv @ np.asarray(q, float)
        vis = Comp('visor', 'head', self.visor_mat(), step=0.005)
        vis.ell(P((t - a, 0, 0)), (a, hh * 3, bz), R=Rv)                  # the front, curved in plan
        vis.box(P((t - 0.2, 0, 0)), (0.22, hh, hw), R=Rv, rnd=v['rnd'], k=0.03, op=INTER)
        ez, ey = self.eye_at
        r = self.eye_r
        k = self.px_eyes                                  # the sprites draw them bigger
        eyes = []
        for s_ in (-1, 1):
            z = ez * s_
            yaw = -s_ * 0.6 * math.atan(a * z / bz ** 2 / max(0.2, math.sqrt(max(0.0, 1 - (z / bz) ** 2))))
            q = np.array((self.panel_front(z) - r * 0.45, -hh + ey, z))     # a little behind the panel's front
            eyes.append((P(q), rot_z(0.4 * v['tilt']) @ rot_y(yaw), q, yaw))
        for (p, Re, q, yaw) in eyes:                     # the sockets: open below, the panel's edge a lid above
            ry = r * 1.08                                # (the top eye_lid of the eye stays hidden)
            lid = q[1] + ry * (1 - 2 * self.eye_lid)
            sock = P((q[0] + 0.03, lid - ry * 1.2, q[2]))
            vis.ell(sock, (r * 1.25, ry * 1.2, r * 1.2), R=Re, k=0.02, op=SUB)
        f = Comp('face', 'head', 'head', step=0.005)
        f.ell(P((t - 0.22, 0.0, 0)), (0.18, hh, hw - 0.04), R=Rv)             # the dark face, filling the cave
        pb = P((t, -hh, 0))                               # the panel's lower front edge
        f.box(pb + np.array((-0.2, -0.04, 0)), (0.09, 0.06, hw - 0.06), rnd=0.04, k=0.03)   # ... and under it
        m = Comp('mouth', 'head', 'mouth', step=0.003)   # small mouthparts at the bottom middle
        for s_ in (-1, 1):
            m.ell(pb + np.array((-0.06, -0.03, 0.045 * s_)), (0.034, 0.024, 0.03))
        m.ell(pb + np.array((-0.05, -0.018, 0.0)), (0.026, 0.02, 0.026), k=0.01)
        e = Comp('eyes', 'head', 'eye', step=0.004)
        for (p, Re, q, yaw) in eyes:
            p = p + Rv @ np.array((0.01, 0.0, 0.0)) * (k - 1)
            e.ell(p, (r * 0.92 * k, r * 1.02 * k, r * 0.96 * k), R=Re)
        return [vis, f, m, e]

    def visor_mat(self):
        return 'visor' if 'visor' in self.MATS else 'shell'

    def antennae(self):
        """Short stubby antennae from under the shield's rim at the panel's ends, rounded tips."""
        out = []
        r = self.ant_r
        for s, side in ((1, 'l'), (-1, 'r')):
            a = Comp(f'ant_{side}', f'ant_{side}', 'ant', step=0.004)
            L0 = self.ant_len0
            a.ell((0.0, 0, 0), (r * 1.3, r * 1.25, r * 1.25))
            a.cap((0, 0, 0), (L0, 0, 0), r * 1.15, r)
            f = Comp(f'antf_{side}', f'antf_{side}', 'ant', step=0.004)
            L = self.ant_len1
            f.ell((0.0, 0, 0), (r * 1.05, r, r))
            f.cap((0, 0, 0), (L, 0, 0), r, r * 0.95)
            f.ell((L, 0, 0), (r * 1.3, r * 1.2, r * 1.2), k=0.015)          # a soft round tip
            out += [a, f]
            out += self.ant_tip(side, (L + 0.02, 0, 0))
        return out

    def ant_tip(self, side, p):
        return []

    def legs(self):
        """Seven pairs of stubby legs; only the front feet peek out under the skirt."""
        out = []
        for j in range(7):
            for s in (1, -1):
                li = j * 2 + (0 if s > 0 else 1)
                c = Comp(f'leg_{li}', f'leg_{li}', 'leg', step=0.005)
                c.cap((0, 0, 0), (0.01, -0.03, 0.05 * s), 0.034, 0.03, k=0.02)
                c.ell((0.02, -0.045, 0.06 * s), (0.04, 0.024, 0.034), k=0.02)
                out.append(c)
        return out

    def extras(self):
        return []

    # ------------------------------------------------------------ helpers for the armour
    def bulge_at(self, j):
        """The crown of band j's swell: towards its back edge, so each band rolls over onto the
        next like a shingle and its front dips under the band before it."""
        b = self.body
        if j == 0:                                   # the shield: smooth and full to its front, only its
            return b.xc[0] - 0.45 * b.w[0] + 0.75 * b.w[0]       # back edge rolls down into the crease
        return b.xc[j] - (0.3 * b.w[j] / 2 if 0 < j < len(b.names) - 1 else 0.0)

    def bulge_width(self, j):
        b = self.body
        if j == 0:
            return b.w[0] * 0.8
        return max(0.075, b.w[j] / 2 * (1.3 if 0 < j < len(b.names) - 1 else 1.0))

    def sx(self):
        cu = min(1.0, max(0.0, (self.curl - 0.45) / 0.45))
        return 1.0 + (self.stretch - 1.0) * (1 - cu)

    def sq(self):
        cu = min(1.0, max(0.0, (self.curl - 0.45) / 0.45))
        return self.square + (2.0 - self.square) * cu

    def surf(self, j, x, ang, lift=0.0):
        """A point on band j's outside (plate frame) and its normal: x along
        the body from the band's middle, ang round the arch from the top (+ to
        its left), lift outward. Beyond +-pi/2 it runs on down the flank."""
        b = self.body
        R, W = b.R[j], self.band_W(j)
        sx = self.sx()
        X = b.xc[j] * sx + x                         # along the band (its slab), design units
        Rx = R * sx
        p_ = self.sq()
        t_ = self.cuts[j][1]
        ct, st = math.cos(t_), math.sin(t_)
        ca, sa = math.cos(ang), math.sin(ang)
        den = abs(ca / R) ** p_ + abs(sa / W) ** p_
        want = X * self.kx(X)                        # where it must land along the band, as built
        lx = X
        for _ in range(6):                           # find the point of the level loaf over it
            tt = (max(0.0, 1 - abs(lx / Rx) ** p_) / den) ** (1 / p_)
            q = np.array((lx * self.kx(lx), tt * ca, tt * sa))
            got = ct * q[0] - st * q[1]
            lx = lx + (want - got) / max(0.3, self.kx(lx) * ct)
        tt = (max(0.0, 1 - abs(lx / Rx) ** p_) / den) ** (1 / p_)
        ql = np.array((lx, tt * ca, tt * sa))
        g = np.array((np.sign(ql[0]) * abs(ql[0] / Rx) ** (p_ - 1) / Rx, np.sign(ql[1]) * abs(ql[1] / R) ** (p_ - 1) / R,
                      np.sign(ql[2]) * abs(ql[2] / W) ** (p_ - 1) / W))
        k_ = self.kx(lx)                             # into the skewed loaf
        ql = ql * np.array((k_, 1.0, 1.0))
        g = g / np.array((k_, 1.0, 1.0))
        Rt = np.array(((ct, -st, 0.0), (st, ct, 0.0), (0.0, 0.0, 1.0)))   # loaf -> band frame
        p = Rt @ ql
        n = _n(Rt @ g)
        cu = min(1.0, max(0.0, (self.curl - 0.45) / 0.45))
        u2 = ((X - self.bulge_at(j) * sx) / (self.bulge_width(j) * sx)) ** 2
        sink = self.bulge * (1 + (self.bulge_ball - 1) * cu) * min(0.2 * u2 + 0.8 * u2 * u2 * u2, 3.0)
        return p + n * (lift - sink), n

    def kx(self, x):
        """The skew's stretch along the body at design-space x (the current curl)."""
        cu = min(1.0, max(0.0, (self.curl - 0.45) / 0.45))
        sk = self.skew * (1 - cu)
        return np.where(np.asarray(x) > 0, 1 + sk, 1 - sk) if np.ndim(x) else (1 + sk if x > 0 else 1 - sk)

    def on_shell(self, j, x, ang, margin=0.06):
        """Is this surface point really there (above the belly cut)?"""
        p, n = self.surf(j, x, ang)
        yc, tilt = self.cuts[j]
        return -math.sin(tilt) * p[0] + math.cos(tilt) * p[1] - yc > margin

    def surf_frame(self, j, x, ang, lift=0.0, roll=0.0):
        """A 4x4 frame on the surface: y out of the surface, x along the body."""
        p, n = self.surf(j, x, ang, lift)
        Rm = frame_from(np.array((1.0, 0, 0)) - n * n[0], n) if abs(n[0]) < 0.95 else frame_from((0, 0, 1.0), n)
        Rm = frame_from(Rm[:, 0], Rm[:, 1])
        return affine(Rm @ rot_y(roll), p)

    # ------------------------------------------------------------ paint coordinates
    def plate_coords(self, j, L):
        """u: -1 back edge .. +1 front edge, ang: round the arch from the top,
        h: height above the belly cut, rho: distance from the roll axis."""
        b = self.body
        hw = b.w[j] / 2
        yc, tilt = self.cuts[j]
        X = L[..., 0] / self.kx(L[..., 0])
        u = (X - b.xc[j] * self.stretch) / (hw * self.stretch)
        ly = -math.sin(tilt) * L[..., 0] + math.cos(tilt) * L[..., 1]
        ang = np.arctan2(L[..., 2] / self.band_W(j), ly / b.R[j])
        h = ly - yc
        rho = np.hypot(L[..., 0], L[..., 1])
        return u, ang, h, rho

    def body_t(self, node, L):
        """0 at the front of the body .. 1 at the back, for points on a band (node frame)."""
        b = self.body
        if node not in b.names:
            return np.zeros(L.shape[:-1])
        ext = b.R0 * self.stretch
        return np.clip((ext * 0.8 - L[..., 0]) / (ext * 1.6), 0, 1)

    def px_paint(self, S):
        """Sprite paint hook. S: dict with 'mat' (material index per pixel, may
        be changed), 'idx' (ramp index, may be nudged), 'nodename' (node per
        pixel), 'L' local coords, 'hit', 'n'. The base paints the body's
        colour running from 'shell' at the head to 'shell2' at the tail, the
        change dithered across the middle bands."""
        if 'shell2' not in self.MATS:
            return
        mi = self.mat_names.index
        mat = S['mat']
        sel = S['hit'] & (mat == mi('shell'))
        if not sel.any():
            return
        h, w = mat.shape
        yy, xx = np.mgrid[0:h, 0:w]
        t = np.zeros((h, w))
        for nm in self.body.names:
            m = sel & (S['nodename'] == nm)
            if m.any():
                t[m] = self.body_t(nm, S['L'][m])
        a, b_ = self.grad_at
        back = sel & (t > a + (b_ - a) * BAYER4[yy % 4, xx % 4])
        mat[back] = mi('shell2')

    grad_at = (0.44, 0.56)           # where the colour change is dithered, front .. back

    def col3d(self, comp, L, N):
        """Vertex colours (n,3) in 0..1 for a component's vertices (node frame):
        the shell runs softly from 'shell' to 'shell2', a little mottled."""
        m = self.MATS[comp.mat]
        base = np.tile(np.asarray(m['base'], float)[None], (len(L), 1))
        if comp.mat == 'shell' and 'shell2' in self.MATS and comp.node in self.body.names:
            a, b_ = self.grad_at
            t = self.body_t(comp.node, L) + (_noise(L, 2.4, 4.0) - 0.5) * 0.3
            t = smoothstep(a - 0.16, b_ + 0.16, t)[:, None]
            base = base * (1 - t) + np.asarray(self.MATS['shell2']['base'], float) * t
        return base


DESIGNS = {}


def design(cls):
    DESIGNS[cls.name] = cls
    return cls


def plate_index(node):
    from pillbug_model import PARTS
    names = [p[0] for p in PARTS]
    return names.index(node) if node in names else -1


def _noise(P, f, seed=0.0):
    return vnoise(np.asarray(P, float) + seed, f)


# ====================================================================== shared ornament helpers
def _cone(c, F, r0, r1, h, lean=(0.0, 0.0), sink=0.02, k=0.02, tip=1.0):
    """A smooth rounded cone standing out of the surface frame F (its y axis
    the surface normal): base radius r0, rounded tip radius r1, height h,
    leaning back (lean[0], along -x) and sideways (lean[1], along z)."""
    p = F[:3, 3]
    nrm, ax, az = F[:3, 1], F[:3, 0], F[:3, 2]
    base = p - nrm * sink
    top = p + nrm * h - ax * lean[0] * h + az * lean[1] * h
    c.cap(base, top, r0, r1, k=k)
    if tip:
        c.ell(top, (r1 * 1.08 * tip,) * 3, k=0.01)
    return top


def _dome(c, F, r, h, k=0.02, sink=0.01, R=None):
    p = F[:3, 3] - F[:3, 1] * sink
    c.ell(p, (r, h, r * 0.94), R=F[:3, :3] if R is None else R, k=k)


class Vinyl(Design):
    """The shared look of the six: soft matte vinyl, the body running from one
    hue at the head to another at the tail, the skirt lobes paler, a face
    plate in its own colour."""
    skirt_h = 0.13                  # how high the paler skirt colour reaches up each band's end

    def skirt_mask(self, node, L):
        b = self.body
        if node not in b.names:
            return np.zeros(L.shape[:-1])
        j = b.names.index(node)
        u, ang, h, rho = self.plate_coords(j, L)
        X = L[..., 0] / self.kx(L[..., 0])          # the lobes' edges rise toward the creases
        m = h - self.lobe * (1 - self.lobe_weight(j, X))
        return np.where(h < -0.02, 9.0, m)          # (below the walking cut: only rolled up, not skirt)

    def px_paint(self, S):
        super().px_paint(S)
        if 'skirt' not in self.MATS:
            return
        mi = self.mat_names.index
        mat = S['mat']
        sh = [mi(m) for m in ('shell', 'shell2') if m in self.MATS]
        sel = S['hit'] & np.isin(mat, sh)
        if not sel.any():
            return
        h_, w_ = mat.shape
        yy, xx = np.mgrid[0:h_, 0:w_]
        hh = np.full((h_, w_), 9.0)
        for nm in self.body.names:
            m = sel & (S['nodename'] == nm)
            if m.any():
                hh[m] = self.skirt_mask(nm, S['L'][m])
        lo = self.skirt_h
        mat[sel & (hh < lo * (0.55 + 0.6 * BAYER4[yy % 4, xx % 4]))] = mi('skirt')

    def col3d(self, comp, L, N):
        base = super().col3d(comp, L, N)
        if 'skirt' in self.MATS and comp.mat == 'shell' and comp.node in self.body.names:
            h = self.skirt_mask(comp.node, L)
            t = (1 - smoothstep(self.skirt_h * 0.35, self.skirt_h * 1.25, h))[:, None]
            base = base * (1 - t) + np.asarray(self.MATS['skirt']['base'], float) * t
        return base


def _std(shell, shell2, visor, face, limb, belly=None, skirt=None, rough=0.55):
    """The usual materials of a toy, from its colours."""
    M = {'shell': vinyl(shell, rough), 'shell2': vinyl(shell2, rough), 'visor': vinyl(visor, rough * 0.9),
         'head': vinyl(face, 0.6), 'mouth': vinyl(tuple(int(v * 0.7) for v in face), 0.6),
         'ant': vinyl(limb, 0.55), 'leg': vinyl(limb, 0.6), 'belly': vinyl(belly or limb, 0.65), 'eye': EYE}
    if skirt:
        M['skirt'] = vinyl(skirt, rough)
    return M


# ====================================================================== 1. Ashbark
@design
class Ashbark(Vinyl):
    name = 'ashbark'
    title = 'Ashbark'
    blurb = 'Silver ash-bark bands split by a few deep charcoal fissures, a violet spirit glow in its seams, a twig and one ash leaf on its shield.'
    MATS = _std((140, 142, 150), (82, 78, 92), (112, 106, 124), (66, 60, 76), (80, 74, 88), skirt=(170, 170, 176))
    MATS['fissure'] = vinyl((52, 48, 58), 0.7)
    MATS['glow'] = dict(ramp=[(92, 52, 150), (140, 92, 210), (186, 144, 246), (226, 204, 255)], base=(0.62, 0.42, 0.95),
                        rough=0.5, metal=0.0, emit=(0.55, 0.3, 0.95), emit_k=1.6)
    MATS['twig'] = vinyl((104, 86, 76), 0.6)
    MATS['leaf'] = vinyl((132, 160, 112), 0.5)
    FISS = ((0, 0.42, 0.0), (0, -0.55, 0.4), (1, 0.95, 0.2), (2, -0.2, 0.0), (3, 0.6, 0.0), (3, -1.05, 0.3),
            (4, 0.1, 0.0), (5, -0.6, 0.0), (5, 1.1, 0.0), (6, 0.35, 0.0))

    def fissure(self, j, L):
        """Distance (in arch angle) to the nearest of the band's few bold fissures."""
        u, ang, h, rho = self.plate_coords(j, L)
        d = np.full(ang.shape, 9.0)
        for (jj, a, ph) in self.FISS:
            if jj != j:
                continue
            wob = 0.07 * np.sin(u * 3.0 + ph * 5)
            d = np.minimum(d, np.abs(ang - a - wob) / (0.6 + 0.4 * (1 - np.abs(u))))
        return d

    def extras(self):
        out = []
        b = self.body
        # the spirit glow: a core under each crease, seen only down in the seams
        for j in range(len(b.names) - 1):
            nm = b.names[j]
            yc, tilt = self.cuts[j]
            sx = self.sx()
            cu = min(1.0, max(0.0, (self.curl - 0.45) / 0.45))
            x0 = (b.xc[j] - b.w[j] / 2) * sx
            g = Comp(f'{nm}_glow', nm, 'glow', step=0.008)
            Rg, Wg = min(b.R[j], b.R[j + 1]) * 0.935, min(b.W[j], b.W[j + 1]) * 0.92
            g.plate(np.eye(4), Rg, Wg, 0.07 * sx, yc + 0.03 + self.lobe * (1 - cu), 0.02, xoff=x0, tilt=tilt,
                    flare=self.flare * 0.5 * (1 - 0.7 * cu), rim=self.rim_w, square=self.sq(), stretch=sx,
                    skew=self.skew * (1 - cu))
            out.append(g)
        # a forked twig springing from the back of the shield, one ash leaf on it
        F = self.surf_frame(0, -0.1, 0.32, -0.02)
        tw = Comp('twig', 't1', 'twig', step=0.004)
        p0 = F[:3, 3]
        up, back, side = F[:3, 1], -F[:3, 0], F[:3, 2]
        p1 = p0 + up * 0.17 + back * 0.05
        p2 = p1 + up * 0.1 + back * 0.08 + side * 0.04
        p3 = p1 + up * 0.06 - back * 0.07 + side * 0.03
        tw.cap(p0 - up * 0.03, p1, 0.04, 0.03, k=0.02)
        tw.cap(p1, p2, 0.03, 0.022, k=0.015)
        tw.ell(p2, (0.026,) * 3, k=0.01)
        tw.cap(p1, p3, 0.025, 0.02, k=0.015)
        tw.ell(p3, (0.022,) * 3, k=0.01)
        lf = Comp('leaf', 't1', 'leaf', step=0.004)
        ld = _n(back * 0.7 + up * 0.25 - side * 0.65)
        Rl = frame_from(ld, _n(up - ld * (up @ ld)))
        lf.ell(p1 + ld * 0.13 + up * 0.01, (0.15, 0.022, 0.075), R=Rl, k=0.0)
        lf.box(p1 + ld * 0.13 + up * 0.035, (0.14, 0.012, 0.006), R=Rl, rnd=0.006, op=SUB, k=0.008)
        out += [tw, lf]
        return out

    def px_paint(self, S):
        super().px_paint(S)
        mi = self.mat_names.index
        mat = S['mat']
        for j, nm in enumerate(self.body.names):
            sel = S['hit'] & (S['nodename'] == nm) & np.isin(mat, [mi('shell'), mi('shell2'), mi('skirt')])
            if sel.any():
                d = self.fissure(j, S['L'][sel])
                m = np.zeros_like(sel)
                m[sel] = d < 0.1
                mat[m] = mi('fissure')

    def col3d(self, comp, L, N):
        base = super().col3d(comp, L, N)
        if comp.mat == 'shell' and comp.node in self.body.names:
            j = self.body.names.index(comp.node)
            d = self.fissure(j, L)
            t = (1 - smoothstep(0.045, 0.075, d))[:, None]
            base = base * (1 - t) + np.asarray(self.MATS['fissure']['base']) * t
        return base



# ====================================================================== 2. Mistberry
@design
class Mistberry(Vinyl):
    name = 'mistberry'
    title = 'Mistberry'
    blurb = 'Plump and dusky blue to plum, a pale waxy bloom over its back like a berry, a leaf crest and a berry calyx tail.'
    W0 = 0.6
    bulge = 0.04
    MATS = _std((104, 112, 182), (124, 70, 136), (96, 84, 158), (56, 48, 98), (70, 60, 110), skirt=(146, 150, 204))
    MATS['bloom'] = vinyl((196, 196, 228), 0.65)
    MATS['leaf'] = vinyl((112, 152, 98), 0.5)
    MATS['calyx'] = vinyl((96, 128, 88), 0.55)

    def bloom(self, node, L):
        """The waxy bloom: high on the back, in soft patches."""
        b = self.body
        j = b.names.index(node)
        u, ang, h, rho = self.plate_coords(j, L)
        return smoothstep(0.85, 0.25, np.abs(ang)) * (0.55 + 0.6 * _noise(L, 3.0, 2.0 + j))

    def extras(self):
        out = []
        # a crest of two chunky leaves on the shield
        lf = Comp('crest', 't1', 'leaf', step=0.004)
        for (x, a, yaw, s) in ((-0.06, 0.0, 0.5, 1.0), (-0.1, 0.0, -0.6, 0.85)):
            F = self.surf_frame(0, x, a, -0.01)
            up, back, side = F[:3, 1], -F[:3, 0], F[:3, 2]
            d = _n(up * 0.55 + back * 0.6 + side * math.sin(yaw) * 0.6)
            Rl = frame_from(d, _n(side * math.copysign(1, yaw) - d * (side @ d)))
            lf.ell(F[:3, 3] + d * 0.17 * s, (0.2 * s, 0.095 * s, 0.032), R=Rl, k=0.03)
        lf.cap(self.surf_frame(0, -0.08, 0.0, -0.02)[:3, 3], self.surf_frame(0, -0.08, 0.0, 0.07)[:3, 3], 0.03, 0.022)
        out.append(lf)
        # the berry calyx at the tail: five rounded sepals in a star
        b = self.body
        j = len(b.names) - 1
        cx = Comp('calyx', b.names[j], 'calyx', step=0.004)
        F = self.surf_frame(j, -0.06, 0.0, 0.0)
        c0 = F[:3, 3]
        up, back, side = F[:3, 1], -F[:3, 0], F[:3, 2]
        cx.ell(c0, (0.065, 0.05, 0.065), k=0.02)
        for k in range(5):
            a = TAU * k / 5 + 0.3
            d = _n(back * math.cos(a) + side * math.sin(a) + up * 0.15)
            cx.cap(c0, c0 + d * 0.15, 0.055, 0.024, k=0.03)
        cx.cap(c0, c0 + up * 0.08 + back * 0.02, 0.018, 0.014, k=0.01)
        out.append(cx)
        return out

    def px_paint(self, S):
        super().px_paint(S)
        mi = self.mat_names.index
        mat = S['mat']
        h_, w_ = mat.shape
        yy, xx = np.mgrid[0:h_, 0:w_]
        for nm in self.body.names:
            sel = S['hit'] & (S['nodename'] == nm) & np.isin(mat, [mi('shell'), mi('shell2')])
            if sel.any():
                bl = np.zeros(mat.shape)
                bl[sel] = self.bloom(nm, S['L'][sel])
                mat[sel & (bl > 0.62 + 0.3 * BAYER4[yy % 4, xx % 4])] = mi('bloom')

    def col3d(self, comp, L, N):
        base = super().col3d(comp, L, N)
        if comp.mat == 'shell' and comp.node in self.body.names:
            t = np.clip(self.bloom(comp.node, L) - 0.25, 0, 0.75)[:, None] * 0.8
            base = base * (1 - t) + np.asarray(self.MATS['bloom']['base']) * t
        return base


# ====================================================================== 3. Ember
@design
class Ember(Vinyl):
    name = 'ember'
    title = 'Ember'
    blurb = 'Hearth red into orange, rows of big blunt flame spikes with warm tips along its bands, coals glowing along its skirt.'
    MATS = _std((196, 56, 42), (238, 126, 46), (150, 50, 38), (96, 30, 30), (120, 38, 32), skirt=(246, 172, 96))
    MATS['spike'] = vinyl((226, 94, 44), 0.5)
    MATS['flame'] = dict(ramp=[(200, 96, 30), (240, 150, 50), (255, 204, 96), (255, 238, 170)], base=(1.0, 0.72, 0.3),
                         rough=0.45, metal=0.0, emit=(1.0, 0.55, 0.16), emit_k=1.5)
    MATS['glow'] = dict(ramp=[(196, 90, 24), (240, 150, 44), (255, 206, 100), (255, 240, 180)], base=(1.0, 0.7, 0.3),
                        rough=0.4, metal=0.0, emit=(1.0, 0.5, 0.12), emit_k=2.0)

    def extras(self):
        out = []
        b = self.body
        comps = {}
        tips = {}
        n = len(b.names)
        for j, nm in enumerate(b.names):
            c = comps.setdefault(nm, Comp(f'{nm}_spikes', nm, 'spike', step=0.0045))
            t = tips.setdefault(nm, Comp(f'{nm}_tips', nm, 'flame', step=0.0035))
            x = (self.bulge_at(j) - b.xc[j]) * self.stretch          # along the band's ridge
            if j == 0:                                                 # the shield: a pair on its brow, horns
                rows = [(0.42, 0.85, -0.12), (-0.42, 0.85, -0.12), (1.2, 1.0, -0.2), (-1.2, 1.0, -0.2)]
            elif j == n - 1:
                rows = [(0.0, 0.8, 0.0), (0.75, 0.75, 0.0), (-0.75, 0.75, 0.0)]
            else:
                rows = [(0.0, 1.0, 0.0), (0.6, 0.9, 0.0), (-0.6, 0.9, 0.0), (1.2, 1.1, 0.0), (-1.2, 1.1, 0.0)]
            for (a, s_, dx) in rows:
                if not self.on_shell(j, x + dx, a, 0.08):
                    continue
                F = self.surf_frame(j, x + dx, a, 0.0)
                hgt = 0.19 * s_ * (1.0 if j in (2, 3, 4) else 0.9)
                top = _cone(c, F, 0.105 * s_, 0.038 * s_, hgt, lean=(0.45, 0.35 * np.sign(a)), tip=0, k=0.035)
                t.ell(top, (0.044 * s_,) * 3, k=0.0)
                if abs(a) < 0.1:                                       # a little flick off the back of the flame
                    Fb = F.copy()
                    Fb[:3, 3] = F[:3, 3] - F[:3, 0] * 0.075 * s_
                    _cone(c, Fb, 0.06, 0.026, hgt * 0.5, lean=(0.6, 0.0), tip=0, k=0.03)
        out += [c for c in comps.values() if c.prims] + [t for t in tips.values() if t.prims]
        # coals glowing low on the skirt, a pair to a band
        gl = {}
        for j, nm in enumerate(b.names[1:], start=1):
            g = gl.setdefault(nm, Comp(f'{nm}_coals', nm, 'glow', step=0.004))
            for s in (-1, 1):
                for a in (1.62,):
                    F = self.surf_frame(j, -0.02, s * a, 0.0)
                    if self.on_shell(j, -0.02, s * a, 0.02):
                        _dome(g, F, 0.04, 0.024, sink=0.006)
        out += [g for g in gl.values() if g.prims]
        return out

    def ant_tip(self, side, p):
        c = Comp(f'antt_{side}', f'antf_{side}', 'flame', step=0.003)
        c.ell(p, (0.034, 0.03, 0.03))
        return [c]


# ====================================================================== 4. Ironclad
@design
class Ironclad(Vinyl):
    name = 'ironclad'
    title = 'Ironclad'
    blurb = 'From the Iron Roads: riveted dark iron bands with polished rims, a grille of slits in its iron face plate and a brass headlamp.'
    MATS = _std((118, 124, 138), (58, 58, 68), (104, 108, 120), (40, 40, 48), (66, 66, 74), rough=0.38)
    for _k in ('shell', 'shell2', 'visor'):
        MATS[_k]['metal'] = 0.75
    MATS['shell']['rough'], MATS['shell2']['rough'], MATS['visor']['rough'] = 0.34, 0.38, 0.3
    MATS['rim'] = dict(vinyl((178, 184, 192), 0.22), metal=0.9)
    MATS['rivet'] = dict(vinyl((150, 156, 166), 0.25), metal=0.9)
    MATS['brass'] = dict(vinyl((206, 160, 72), 0.25), metal=1.0)
    MATS['lens'] = dict(ramp=[(200, 170, 90), (240, 214, 130), (255, 240, 180), (255, 252, 230)], base=(1.0, 0.9, 0.6),
                        rough=0.1, metal=0.0, emit=(1.0, 0.86, 0.5), emit_k=2.0)

    def polish(self, node, L):
        """1 on the polished back edge of each band, 0 elsewhere."""
        j = self.body.names.index(node)
        u, ang, h, rho = self.plate_coords(j, L)
        return smoothstep(-0.55, -0.85, u) * (j < len(self.body.names) - 1)

    def px_paint(self, S):
        super().px_paint(S)
        mi = self.mat_names.index
        mat = S['mat']
        for nm in self.body.names:
            sel = S['hit'] & (S['nodename'] == nm) & np.isin(mat, [mi('shell'), mi('shell2')])
            if sel.any():
                pm = np.zeros(mat.shape)
                pm[sel] = self.polish(nm, S['L'][sel])
                mat[sel & (pm > 0.5)] = mi('rim')

    def col3d(self, comp, L, N):
        base = super().col3d(comp, L, N)
        if comp.mat == 'shell' and comp.node in self.body.names:
            t = self.polish(comp.node, L)[:, None] * 0.7
            base = base * (1 - t) + np.asarray(self.MATS['rim']['base']) * t
        return base

    def head(self):
        out = super().head()
        vis = out[0]
        Rv = rot_z(self.visor['tilt'])
        for z in (-0.18, -0.09, 0.0, 0.09, 0.18):                 # a grille of slits across the face plate
            p = self.panel_point(z, 0.03, 0.0)
            vis.box(p, (0.03, 0.075, 0.017), R=Rv, rnd=0.014, op=SUB, k=0.01)
        return out

    def extras(self):
        out = []
        b = self.body
        rv = {}
        for j, nm in enumerate(b.names):
            c = rv.setdefault(nm, Comp(f'{nm}_rivets', nm, 'rivet', step=0.0035))
            hw = b.w[j] / 2
            for a in ((-1.25, 1.25) if j == 0 else (-1.3, -0.55, 0.55, 1.3)):
                x = hw * 0.35 if j else -0.12
                if self.on_shell(j, x, a, 0.05):
                    _dome(c, self.surf_frame(j, x, a, 0.0), 0.032, 0.026, sink=0.004)
        out += [c for c in rv.values() if c.prims]
        # the brass headlamp on the brow of the shield
        F = self.surf_frame(0, 0.12, 0.0, 0.0)
        p, up, fw = F[:3, 3], F[:3, 1], F[:3, 0]
        d = _n(up * 0.45 + fw)
        Rl = frame_from(_n(np.cross(d, F[:3, 2])), d)
        br = Comp('lamp', 't1', 'brass', step=0.0035)
        br.ell(p - up * 0.01, (0.11, 0.06, 0.11), R=F[:3, :3], k=0.02)
        br.cap(p, p + d * 0.08, 0.09, 0.088, k=0.02)
        br.tor(p + d * 0.085, 0.075, 0.02, R=Rl)
        ln = Comp('lens', 't1', 'lens', step=0.003)
        ln.ell(p + d * 0.08, (0.072, 0.036, 0.072), R=Rl)
        out += [br, ln]
        return out

    def ant_tip(self, side, p):
        c = Comp(f'antt_{side}', f'antf_{side}', 'brass', step=0.003)
        c.ell(p, (0.034, 0.03, 0.03))
        return [c]


# ====================================================================== 5. Silence Root
@design
class SilenceRoot(Vinyl):
    name = 'silence_root'
    title = 'Silence Root'
    blurb = 'Bone-white with rows of big chunky knobs, going cold blue-grey toward its tail, pale roots curling off its sides; it sat so still the roots grew.'
    MATS = _std((228, 220, 200), (150, 162, 184), (184, 178, 166), (118, 124, 142), (176, 170, 160), skirt=(206, 210, 216))
    MATS['knob'] = vinyl((236, 230, 214), 0.6)
    MATS['root'] = vinyl((214, 204, 184), 0.62)
    # rows of big chunky domes along each band's ridge (band, along, angle, radius); the shield's in two rows
    KNOBS = tuple([(0, -0.06, a, r) for a, r in ((0.0, 0.085), (0.6, 0.08), (-0.6, 0.08), (1.15, 0.07), (-1.15, 0.07))]
                  + [(0, 0.12, a, r) for a, r in ((0.32, 0.065), (-0.32, 0.065), (0.9, 0.06), (-0.9, 0.06))]
                  + [(j, 0.0, a, r * (1.0 if j < 5 else 0.85))
                     for j in range(1, 7)
                     for a, r in ((0.0, 0.088), (0.58, 0.084), (-0.58, 0.084), (1.15, 0.074), (-1.15, 0.074))])

    def extras(self):
        out = []
        b = self.body
        kc = {}
        for (j, x, a, r) in self.KNOBS:
            nm = b.names[j]
            x = x + (self.bulge_at(j) - b.xc[j]) * self.stretch * (j > 0)   # on the band's ridge
            if not self.on_shell(j, x, a, 0.08):
                continue
            c = kc.setdefault(nm, Comp(f'{nm}_knobs', nm, 'knob', step=0.004))
            _dome(c, self.surf_frame(j, x, a, 0.0), r, r * 0.85, k=0.03, sink=0.012)
        out += list(kc.values())
        # three thick roots draped down its flanks, curling out on the ground
        for (j, s, x0, a0, seed) in ((2, 1, 0.02, 0.55, 0), (5, 1, 0.0, 0.7, 1), (4, -1, 0.02, 0.6, 2)):
            nm = b.names[j]
            c = Comp(f'root{seed}', nm, 'root', step=0.004)
            pts = []
            n = 16
            for k in range(n + 1):
                t = k / n
                ang = a0 + (1.9 - a0) * t
                x = x0 + 0.05 * math.sin(t * 3.0 + seed) - 0.04 * t
                pts.append(self.surf(j, x, s * ang, 0.035 + 0.07 * t ** 3)[0])
            p, q = pts[-1], pts[-2]
            d = _n(p - q)
            out_ = _n(np.array((0.0, 0.0, float(s))) + np.array((-0.25, 0, 0)))
            for k in range(3):                              # the tip curls out and up off the ground
                d = _n(d * 0.4 + out_ * 0.3 + np.array((0, 0.5 + 0.4 * k, 0)))
                pts.append(pts[-1] + d * 0.04)
            r0 = 0.06
            m = len(pts) - 1
            for k in range(m):
                c.cap(pts[k], pts[k + 1], r0 * (1 - 0.6 * k / m), r0 * (1 - 0.6 * (k + 1) / m), k=0.035)
            c.ell(pts[-1], (r0 * 0.45,) * 3, k=0.01)
            c.ell(pts[0], (r0 * 1.15, r0 * 0.8, r0 * 1.15), k=0.02)      # where it grows out of the shell
            out.append(c)
        return out


# ====================================================================== 6. Amanita
@design
class Amanita(Vinyl):
    name = 'amanita'
    title = 'Amanita'
    blurb = 'A red amanita cap of a shell with big white warts and a pink gilled skirt, a dark red fringe over its face, gold on its antenna and round its middle.'
    flare = 0.13
    skirt_h = 0.15
    MATS = _std((214, 44, 38), (168, 26, 40), (132, 34, 46), (80, 24, 34), (238, 214, 200), belly=(240, 228, 214),
                skirt=(238, 158, 160))
    MATS['wart'] = vinyl((246, 242, 232), 0.7)
    MATS['gill'] = vinyl((206, 116, 126), 0.7)
    MATS['gold'] = dict(vinyl((232, 182, 70), 0.22), metal=1.0)
    WARTS = ((0, -0.05, 0.3, 0.09), (0, 0.12, -0.55, 0.07), (0, -0.1, -1.1, 0.065), (0, 0.15, 1.0, 0.06),
             (1, 0.0, 0.85, 0.07), (1, 0.0, -0.2, 0.08), (2, 0.0, 0.25, 0.085), (2, 0.0, -1.2, 0.065),
             (3, 0.0, 1.25, 0.06), (4, 0.0, 0.6, 0.08), (4, 0.0, -0.55, 0.075), (5, 0.0, 1.2, 0.065),
             (5, 0.0, -0.1, 0.07), (6, 0.0, 0.55, 0.06), (6, 0.0, -0.7, 0.055))

    def visor_mat(self):
        return 'visor'                                   # her dark red hair, a fringe under the cap

    def gills(self, node, L):
        """The gill lines on the skirt: thin radial stripes round each band's end."""
        j = self.body.names.index(node)
        u, ang, h, rho = self.plate_coords(j, L)
        return np.abs(np.sin(u * 5.5 + j * 1.3))

    def extras(self):
        out = []
        b = self.body
        wc = {}
        for (j, x, a, r) in self.WARTS:
            nm = b.names[j]
            c = wc.setdefault(nm, Comp(f'{nm}_warts', nm, 'wart', step=0.004))
            _dome(c, self.surf_frame(j, x, a, 0.0), r, r * 0.55, k=0.02, sink=0.008)
        out += list(wc.values())
        # the gold chain round T4, flank to flank over its back
        j = 3
        nm = b.names[j]
        ch = Comp('chain', nm, 'gold', step=0.003)
        angs = np.linspace(-1.7, 1.7, 19)
        for k, a in enumerate(angs):
            F = self.surf_frame(j, 0.0, a, 0.016)
            p, nrm = F[:3, 3], F[:3, 1]
            tg = _n(self.surf_frame(j, 0.0, a + 0.01, 0.016)[:3, 3] - p)
            if k % 2 == 0:
                Rl = frame_from(tg, nrm)
                Rl = np.column_stack([Rl[:, 0], Rl[:, 2], Rl[:, 1]])
            else:
                Rl = frame_from(tg, np.cross(tg, nrm))
                Rl = np.column_stack([Rl[:, 0], Rl[:, 2], -Rl[:, 1]])
            ch.tor(p, 0.042, 0.015, R=Rl)
        out.append(ch)
        return out

    def head(self):
        out = super().head()
        # the fringe: soft locks hanging from under the cap over the face plate's top
        Rv = rot_z(self.visor['tilt'])
        hh = self.visor['r'][1]
        for z, s in ((-0.27, 0.85), (-0.09, 1.0), (0.09, 1.0), (0.27, 0.85)):
            out[0].ell(self.panel_point(z, hh * 0.45, 0.01), (0.05 * s, 0.11 * s, 0.1 * s), R=Rv, k=0.03)
        return out

    def antennae(self):
        out = super().antennae()
        g = Comp('ring', 'ant_l', 'gold', step=0.003)
        g.tor((self.ant_len0 * 0.6, 0, 0), 0.05, 0.014, R=rot_z(math.pi / 2) @ rot_x(0.25))
        out.append(g)
        return out

    def px_paint(self, S):
        super().px_paint(S)
        mi = self.mat_names.index
        mat = S['mat']
        for nm in self.body.names:
            sel = S['hit'] & (S['nodename'] == nm) & (mat == mi('skirt'))
            if sel.any():
                gl = np.zeros(mat.shape)
                gl[sel] = self.gills(nm, S['L'][sel])
                mat[sel & (gl < 0.28)] = mi('gill')

    def col3d(self, comp, L, N):
        base = super().col3d(comp, L, N)
        if comp.mat == 'shell' and comp.node in self.body.names:
            h = self.skirt_mask(comp.node, L)
            t = ((1 - smoothstep(self.skirt_h * 0.35, self.skirt_h * 1.1, h)) * (self.gills(comp.node, L) < 0.3))[:, None]
            base = base * (1 - t * 0.6) + np.asarray(self.MATS['gill']['base']) * t * 0.6
        return base


ORDER = ['ashbark', 'mistberry', 'ember', 'ironclad', 'silence_root', 'amanita']


def get(name):
    return DESIGNS[name]()
