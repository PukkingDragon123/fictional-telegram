"""shared by duck_nest.py / goose_nest.py (resort helper): a woven straw-and-reed ring nest"""
from _resort_kit import *  # noqa: F401,F403


def nest(ID, seed, R, H, RI, floor=0.046):
    """R outer radius, H rim height, RI inner radius at the floor; the eggs (the game's own) sit on
    the floor at `floor` inside RI"""
    M, B, G, rnd = model(ID, seed=seed)
    oct8 = dict(sides=8, phase=22.5)
    # the woven ring: outer bulge up to the rim, down the inside to the floor
    prof = [(R * 0.92, 0.0), (R, H * 0.35), (R * 0.97, H * 0.8), (R * 0.85, H), (RI + (R - RI) * 0.45, H * 1.02),
            (RI + (R - RI) * 0.2, H * 0.8), (RI, floor + 0.01)]
    B.lathe((0, 0, 0), prof, 'straw', tint=(1.05, 0.92, 0.7), wonk=0.006, **oct8)
    # a second, offset ring of darker reeds woven through (turned 22.5 deg: a woven look)
    B.lathe((0, H * 0.3, 0), [(R * 1.01, 0.0), (R * 1.01, H * 0.22)], 'straw', sides=8, phase=0.0, tint=(0.8, 0.82, 0.5))
    B.lathe((0, H * 0.72, 0), [(R * 0.95, 0.0), (R * 0.93, H * 0.16)], 'straw', sides=8, phase=0.0, tint=(0.75, 0.6, 0.42))
    # floor lined with down
    B.lathe((0, 0, 0), [(RI + 0.01, floor - 0.004), (0.0, floor)], 'fabric_white', tint=(1.12, 1.08, 1.0), **oct8)
    for k in range(5):
        a = rnd.uniform(0, 2 * math.pi)
        r = RI * rnd.uniform(0.85, 1.05)
        B.box((math.cos(a) * r, floor + 0.012, math.sin(a) * r), (0.05, 0.025, 0.04), 'fabric_white', rot=(0, rnd.uniform(0, 90), 0),
              tint=(1.2, 1.18, 1.12))
    # twigs and reeds poking out of the weave
    for k in range(7):
        a = 2 * math.pi * k / 7 + rnd.uniform(-0.2, 0.2)
        c, s = math.cos(a), math.sin(a)
        r0, r1 = R * 0.8, R * 1.12
        y0, y1 = H * rnd.uniform(0.4, 0.9), H * rnd.uniform(0.6, 1.1)
        t = (-s, c)
        L = rnd.uniform(-0.06, 0.06)
        B.beam((c * r0 + t[0] * L, y0, s * r0 + t[1] * L), (c * r1 - t[0] * L, y1, s * r1 - t[1] * L), 0.022, 0.022,
               'logs' if k % 2 else 'straw', bev=0.005, tint=(0.62, 0.48, 0.36) if k % 2 else (0.85, 0.85, 0.5))
    # two loose feathers on the ground
    for (x, z, a) in ((R + 0.06, 0.05, 30), (-0.1, R + 0.05, -40)):
        B.box((x, 0.008, z), (0.09, 0.012, 0.035), 'fabric_white', rot=(0, a, 0), tint=(1.2, 1.18, 1.12))
    tufts(B, [(R + 0.12, -R * 0.6), (-R - 0.1, R * 0.4), (-R * 0.5, -R - 0.1)], s=0.75)
    return M
