"""Light for the brewer's view, baked into the layers the way room_light.py lights the rooms.

Every painted pixel knows where it is in the room and which way it faces (the layers carry a
world point and a normal from the ray-marcher / plane painter), so the light is worked out, not
painted on:

  * the furnace: the fire spills out of the arched mouth toward you and fills the left of the
    bench warmly (unshadowed bounce off you and the room), and glows hard on the stones round the
    mouth;
  * the brazier: its coals light the kettle's belly through the gap under it and throw a pool on
    the counter through the half-open draught door;
  * a work lamp hanging above your head (out of frame) pools on the middle of the bench;
  * the two paper lanterns over the customer's seat;
  * the window: daylight from behind, an area light sampled over its panes - cool rims on the
    stool, the far lip of the counter, the floor and tables by the back wall;
  * a cool ambient fill, darkened by occlusion.

Shadows are traced in screen space against the depth of the whole picture (a prop on the counter
shadows the counter; the furnace shadows the brazier's light), occlusion is sampled in the same
way. The light reaching a pixel, V, is cut into stepped bands on a log scale with an ordered dither
only at the band edges, then multiplies the art (rolled off above 1, so lit wood stays wood); then
the grade - warm highlights, cool violet shadows, a gentle S - is applied.

The furnace and brazier flicker: the static bake carries their dimmest level, and
`flicker_sheet` returns the extra light of each frame as an additive layer.
"""
import math
import numpy as np
from numba import njit

import brew_station_kit as K
from brew_station_kit import W, H, F, VPX, VPY, Yh, proj
from pixel import RAMPS


def _c(ramp, i):
    return np.array(RAMPS[ramp][i], np.float32) / 255.0


AMBIENT = np.array([0.50, 0.54, 0.70], np.float32)      # cool violet-blue fill
FIRE = _c('fire', 4) * np.array([1.0, 0.85, 0.7], np.float32)
EMBER = _c('ember', 3)
LAMP = _c('lamp', 4)
LANTERN = _c('copper', 4)
SKY = _c('haze', 3)

BAYER4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) + 0.5) / 16
BAYER = np.tile(BAYER4, (H // 4 + 1, W // 4 + 1))[:H, :W]


@njit(cache=True, fastmath=True)
def _shadow(px, py, pz, nx, ny, nz, lx, ly, lz, zbuf, C, V, vpx, vpy, f, steps, thick):
    """fraction of the way to the light that is clear, by marching in screen space"""
    # start a little off the surface
    sx, sy, sz = px + nx * 0.004, py + ny * 0.004, pz + nz * 0.004
    dx, dy, dz = lx - sx, ly - sy, lz - sz
    hgt, wid = zbuf.shape
    occ = 0.0
    for i in range(1, steps + 1):
        t = (i / steps) ** 1.6 * 0.97
        qx, qy, qz = sx + dx * t, sy + dy * t, sz + dz * t
        ex, ey, ez = qx - C[0], qy - C[1], qz - C[2]
        qz = V[2, 0] * ex + V[2, 1] * ey + V[2, 2] * ez            # from here on: depth into the picture
        if qz < 0.06:
            break
        u = vpx + f * (V[0, 0] * ex + V[0, 1] * ey + V[0, 2] * ez) / qz
        v = vpy + f * (V[1, 0] * ex + V[1, 1] * ey + V[1, 2] * ez) / qz
        iu, iv = int(u), int(v)
        if iu < 0 or iv < 0 or iu >= wid or iv >= hgt:
            continue
        zb = zbuf[iv, iu]
        if zb < qz - 0.006 and zb > qz - thick:
            occ = 1.0
            break
    return 1.0 - occ


@njit(cache=True, fastmath=True)
def _light_point(P, N, mask, zbuf, L, col, power, r0, lobe_d, lobe_k, wrap, shadows, C, V, vpx, vpy, f, out):
    hgt, wid = mask.shape
    for j in range(hgt):
        for i in range(wid):
            if not mask[j, i]:
                continue
            px, py, pz = P[j, i, 0], P[j, i, 1], P[j, i, 2]
            nx, ny, nz = N[j, i, 0], N[j, i, 1], N[j, i, 2]
            dx, dy, dz = L[0] - px, L[1] - py, L[2] - pz
            d2 = dx * dx + dy * dy + dz * dz
            d = math.sqrt(d2) + 1e-9
            c = (nx * dx + ny * dy + nz * dz) / d
            c = (c + wrap) / (1 + wrap)
            if c <= 0:
                continue
            lb = 1.0
            if lobe_k > 0:
                cl = -(lobe_d[0] * dx + lobe_d[1] * dy + lobe_d[2] * dz) / d
                if cl <= 0:
                    continue
                lb = cl ** lobe_k
            e = power * c * lb / (d2 + r0 * r0)
            if e < 0.004:
                continue
            if shadows > 0:
                e *= _shadow(px, py, pz, nx, ny, nz, L[0], L[1], L[2], zbuf, C, V, vpx, vpy, f, shadows, 0.22)
            out[j, i, 0] += e * col[0]
            out[j, i, 1] += e * col[1]
            out[j, i, 2] += e * col[2]


@njit(cache=True, fastmath=True)
def _ssao(P, N, mask, zbuf, C, V, vpx, vpy, f, radius, out):
    """screen-space occlusion: how much of a small hemisphere round each point lies behind the
    picture's depth (something nearer the camera stands there)"""
    hgt, wid = mask.shape
    dirs = np.array([[1.0, 0.0], [0.7, 0.7], [0.0, 1.0], [-0.7, 0.7], [-1.0, 0.0], [-0.7, -0.7], [0.0, -1.0], [0.7, -0.7]])
    for j in range(hgt):
        for i in range(wid):
            if not mask[j, i]:
                continue
            px, py, pz = P[j, i, 0], P[j, i, 1], P[j, i, 2]
            nx, ny, nz = N[j, i, 0], N[j, i, 1], N[j, i, 2]
            # tangent frame
            ax, ay, az = (1.0, 0.0, 0.0) if abs(nx) < 0.9 else (0.0, 1.0, 0.0)
            tx, ty, tz = ny * az - nz * ay, nz * ax - nx * az, nx * ay - ny * ax
            tl = math.sqrt(tx * tx + ty * ty + tz * tz) + 1e-9
            tx, ty, tz = tx / tl, ty / tl, tz / tl
            bx, by, bz = ny * tz - nz * ty, nz * tx - nx * tz, nx * ty - ny * tx
            occ = 0.0
            tot = 0.0
            for k in range(8):
                for s in (0.35, 0.7, 1.0):
                    r = radius * s
                    up = 0.35 + 0.4 * s
                    qx = px + (tx * dirs[k, 0] + bx * dirs[k, 1]) * r + nx * r * up
                    qy = py + (ty * dirs[k, 0] + by * dirs[k, 1]) * r + ny * r * up
                    qz = pz + (tz * dirs[k, 0] + bz * dirs[k, 1]) * r + nz * r * up
                    tot += 1.0
                    ex, ey, ez = qx - C[0], qy - C[1], qz - C[2]
                    qz = V[2, 0] * ex + V[2, 1] * ey + V[2, 2] * ez
                    if qz < 0.06:
                        continue
                    u = vpx + f * (V[0, 0] * ex + V[0, 1] * ey + V[0, 2] * ez) / qz
                    v = vpy + f * (V[1, 0] * ex + V[1, 1] * ey + V[1, 2] * ez) / qz
                    iu, iv = int(u), int(v)
                    if iu < 0 or iv < 0 or iu >= wid or iv >= hgt:
                        continue
                    zb = zbuf[iv, iu]
                    if zb < qz - 0.003 and zb > qz - 0.12:
                        occ += 1.0
            out[j, i] = occ / tot


class Light:
    def __init__(self, name, pos, col, power, r0=0.05, lobe=None, lobe_k=0.0, wrap=0.0, shadows=24, group='static'):
        self.name, self.pos, self.col, self.power = name, np.array(pos, np.float64), np.array(col, np.float64), power
        self.r0, self.lobe = r0, np.array(lobe if lobe is not None else (0, 0, 1), np.float64)
        self.lobe_k, self.wrap, self.shadows, self.group = lobe_k, wrap, shadows, group


def scene_lights(spots, mouth_box, win, lanterns):
    """the lights, in world coordinates"""
    Ls = []
    mx, my, mw, mh = mouth_box
    mcx, mcy = mx + mw / 2, my + mh * 0.62
    Xm, Ym = K.art_world(mcx, mcy)
    # the fire spilling out of the mouth into the room (warm fill on the left, unshadowed)
    Ls.append(Light('fire_fill', (Xm + 0.05, Ym - 0.12, 0.22), FIRE, 0.10, r0=0.25, wrap=0.4, shadows=0, group='fire'))
    # the fire's glare on the stones round the mouth
    Ls.append(Light('fire_face', (Xm, Ym, K.Z_NEAR - 0.07), FIRE, 0.020, r0=0.05, wrap=0.6, shadows=0, group='fire'))
    # brazier: the gap under the kettle, and the draught door
    kx, kh, kz = spots['kettle_base']
    Ls.append(Light('brazier_gap', (kx - 0.02, Yh(kh - 0.004), kz - 0.07), EMBER, 0.020, r0=0.03, wrap=0.2, shadows=20,
                    group='brazier'))
    door = spots['brazier_door_w']
    Ls.append(Light('brazier_door', (door[0], door[1], door[2] - 0.012), EMBER, 0.030, r0=0.03, lobe=(0, 0.15, -1),
                    lobe_k=1.2, wrap=0.0, shadows=20, group='brazier'))
    # the work lamp above your head, out of frame
    Ls.append(Light('work_lamp', (0.18, Yh(2.02), 0.98), LAMP, 0.95, r0=0.3, wrap=0.0, shadows=28))
    # paper lanterns over the customer's seat
    for (X, h, Z) in lanterns:
        Ls.append(Light('lantern', (X, Yh(h), Z), LANTERN, 0.5, r0=0.15, wrap=0.1, shadows=20))
    # the window: daylight sampled over the panes, facing into the room
    for a in (0.15, 0.5, 0.85):
        for b in (0.2, 0.7):
            X = win['x0'] + (win['x1'] - win['x0']) * a
            h = win['h0'] + (win['h1'] - win['h0']) * b
            Ls.append(Light('window', (X, Yh(h), 3.96), SKY, 2.3 / 6, r0=0.4, lobe=(0, 0, -1), lobe_k=1.0, wrap=0.15,
                            shadows=16))
    return Ls


def light_layer(layer, zbuf, Ls, groups=None, ao_radius=0.045):
    """irradiance V (H, W, 3) of a layer's pixels from the lights (optionally only some groups)"""
    mask = (layer.rgba[..., 3] > 0) & (layer.kind == 1) & np.isfinite(layer.z)
    P = layer.p.astype(np.float64)
    N = layer.n.astype(np.float64)
    nl = np.linalg.norm(N, axis=2, keepdims=True)
    N = N / np.maximum(nl, 1e-6)
    V = np.zeros((H, W, 3), np.float64)
    for L in Ls:
        if groups is not None and L.group not in groups:
            continue
        _light_point(P, N, mask, zbuf, L.pos, L.col, L.power, L.r0, L.lobe, L.lobe_k, L.wrap, L.shadows, K.CAM, K.R, VPX, VPY, F, V)
    return V, mask


def ambient_ao(layer, zbuf, radius=0.045):
    mask = (layer.rgba[..., 3] > 0) & (layer.kind == 1) & np.isfinite(layer.z)
    P = layer.p.astype(np.float64)
    N = layer.n.astype(np.float64)
    N = N / np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-6)
    occ = np.zeros((H, W))
    _ssao(P, N, mask, zbuf, K.CAM, K.R, VPX, VPY, F, radius, occ)
    ao = (1 - occ * 1.15).clip(0.2, 1) * np.where(mask, layer.ao, 1).clip(0.3, 1)
    # upward faces take more of the fill (the room's light comes from above), downward less
    up = (-N[..., 1]).clip(-1, 1)
    amb = AMBIENT[None, None, :] * (0.85 + 0.25 * up)[..., None]
    return amb * ao[..., None], mask


# ---------------------------------------------------------------- applying the light
LOG_STEP = 0.2


def _lum(a):
    return a[..., 0] * 0.3 + a[..., 1] * 0.59 + a[..., 2] * 0.11


def quantise(V, width=0.18):
    lum = np.maximum(_lum(V), 1e-4)
    u = np.log2(lum) / LOG_STEP
    i = np.floor(u)
    f = np.clip((u - i - 0.5) / width + 0.5, 0, 1)
    lq = (i + (f > BAYER)) * LOG_STEP
    return V * (np.exp2(lq) / lum)[..., None]


def tonemap(V, k=0.55):
    ex = np.maximum(V - 1, 0)
    return np.where(V > 1, 1 + ex / (1 + k * ex), V)


def grade(rgb):
    """warm highlights, cool violet shadows, a gentle S (rgb 0..1)"""
    lum = _lum(rgb)[..., None]
    out = lum + (rgb - lum) * 1.06
    out = out + 0.10 * (out - 0.5) * (1 - np.abs(2 * out - 1)) * 2
    sh = np.clip(1 - lum / 0.42, 0, 1) ** 1.5
    hi = np.clip((lum - 0.45) / 0.55, 0, 1) ** 1.2
    out = out + sh * 0.055 * np.array([-0.45, -0.2, 1.0]) + hi * 0.05 * np.array([1.0, 0.4, -0.7])
    return np.clip(out, 0, 1)


def apply(rgba, V, mask, emit=None, gain=1.0):
    """lit RGBA: the art times the (banded, rolled-off) light, then graded"""
    out = rgba.copy()
    a = rgba[..., :3].astype(np.float64) / 255.0
    Vq = tonemap(quantise(V * gain))
    lit = a * Vq
    if emit is not None:
        e = np.clip(emit, 0, 1)[..., None]
        lit = lit * (1 - e) + a * e
    lit = grade(np.clip(lit, 0, 1))
    m = mask.copy()
    if emit is not None:
        m |= (rgba[..., 3] > 0) & (emit > 0)
    out[m, :3] = np.clip(lit[m] * 255 + 0.5, 0, 255).astype(np.uint8)
    return out


def grade_only(rgba):
    out = rgba.copy()
    a = rgba[..., :3].astype(np.float64) / 255.0
    m = rgba[..., 3] > 0
    out[m, :3] = np.clip(grade(a)[m] * 255 + 0.5, 0, 255).astype(np.uint8)
    return out


def lut_strip():
    """the grade as a 256x16 LUT strip (16 blue slices of 16x16 red x green), as room_light writes it"""
    v = np.linspace(0, 1, 16)
    b, g, r = np.meshgrid(v, v, v, indexing='ij')
    rgb = np.stack([r, g, b], -1)
    out = grade(rgb)
    strip = out.transpose(1, 0, 2, 3).reshape(16, 256, 3)
    return np.clip(strip * 255 + 0.5, 0, 255).astype(np.uint8)
