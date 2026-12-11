"""Pill bug battle miniatures: six collectible pill bugs that people in this
world collect and battle on the tea shop counter. They are made like detailed
painted resin and metal miniatures of real pill bugs (Armadillidium), each a
real-looking colour morph or armour finish:

  Ashbark       grey bark morph from the Ashwood: mottled ash grey, charcoal
                fissure markings, a faint violet glow down in the seams
  Mistberry     deep blue going plum under a pale waxy bloom
  Ember         orange-red (like the real orange vigor), dark speckles, short
                tubercles along the posterior plate edges
  Ironclad      gunmetal painted-metal finish from the Iron Roads, rows of
                rivet-like tubercles, the paint worn bright on the edges
  Silence Root  ivory to bone white clouded with blue-grey mottling
  Amanita       red with raised white wart-like spots (a klugii-like morph), a
                thin gold ring on one antenna and a fine gold chain round its
                middle

All six share one realistic body: a long low smooth convex dome about twice
as long as it is wide; a small head with a low frontal shield, tiny
mouthparts, two jointed antennae (five stalk articles and a two-article
flagellum) and the tiny first antennae, and no eyes beyond a faint dark facet
patch; seven overlapping pereon plates, each with a fine raised posterior rim
and slightly flared, separated lateral margins, then three short narrower
pleon segments, the telson and the uropods; fourteen thin jointed legs.
The paint is mottled pigment, rows of pale spots near the plate edges, paler
margins, fine speckles and edge wear on a glossy-matte cuticle. Each plate is
its own rigid node on a hinge across the back, so the bug really conglobates
into a closed ball with the head and tail tucked in (pillbug_model.py). They
are sculpted as distance fields (pillbug_sdf.py, pillbug_designs.py) and
that one sculpt feeds everything:

  pillbugs/<toy>/model/    <toy>.glb (articulated, each leg in two nodes,
                           leg_* and its knee child legd_*: roll_up, unroll,
                           walk, idle and ko_wiggle clips at 24 fps; the
                           plates' rolled-up shapes as morph targets),
                           <toy>_ball.glb (the rolled-up pose)
                                                           -> pillbug_mesh.py
  pillbugs/<toy>/sprites/  pixel-art sheets 80x56 per frame: turn 24, idle 12,
                           walk 8, roll_up 10, unroll 14, roll 8, ram 12, hit 10,
                           ko 12, victory 12; frame 0s, per-animation JSON
                           {name, anim, frames, fps, w, h, sheet_cols, anchor;
                           walk and roll also speed_px_s, the ground speed the
                           feet and the rolling plates are drawn for},
                           4x sheets, 4x gifs              -> pillbug_sprites.py
                           The motion is simulated, not keyframed: fixed
                           120 Hz physics sampled at 12 fps (pillbug_anims.py,
                           pillbug_physics.py).
  pillbugs/viewer/index.html   one page: the six bugs in 3D on a light grey
                           studio sweep or the wooden counter, all six lined
                           up (three.js r160, the glbs inlined)
                                                           -> pillbug_viewer.py
  pillbugs/pillbugs_lineup.png  the six together, a product-photo still taken
                           from the viewer (#lineup,still)
  pillbugs/battle/         Amanita vs Ironclad on the remade room-3 counter
                           (teahouse-assets/remake, lit with remake/lighting):
                           frame sheet, 1080p mp4, gif     -> pillbug_battle.py

    python3 teahouse-assets/generator/pillbugs.py [sprites] [models] [viewer] [battle]"""
import json
import os
import sys
import time
from multiprocessing import Pool
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'pillbugs')


def _model(name):
    import pillbug_mesh as M
    return name, M.build_toy(name, os.path.join(OUT, name, 'model'))


def _overview(names):
    """All six side by side, idle frame 0 and the ball, 4x on the counter brown."""
    import pillbug_sprites as SP
    rows = []
    for an in ('idle', 'roll', 'ko'):
        fr = []
        for n in names:
            sh = np.asarray(Image.open(os.path.join(OUT, n, 'sprites', f'{an}_sheet.png')))
            fr.append(sh[:, :SP.FRAME[0]])
        rows.append(np.concatenate(fr, 1))
    a = np.concatenate(rows, 0).astype(np.float32)
    al = a[..., 3:4] / 255
    rgb = a[..., :3] * al + np.array(SP.GIF_BG, np.float32) * (1 - al)
    im = Image.fromarray(np.clip(rgb + 0.5, 0, 255).astype(np.uint8))
    im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(os.path.join(OUT, 'pillbugs_overview_4x.png'),
                                                                 optimize=True)


def rebuild(parts=('sprites', 'models', 'viewer', 'battle'), procs=3):
    """Regenerate everything under teahouse-assets/pillbugs/."""
    import pillbug_designs as D
    names = D.ORDER
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    if 'sprites' in parts:
        import pillbug_sprites as SP
        SP.export(names, OUT, procs=4)
        _overview(names)
        print(f'sprites done ({time.time() - t0:.0f}s)')
    if 'models' in parts:
        with Pool(procs) as pool:
            for name, paths in pool.imap_unordered(_model, names):
                print('  model', name, ', '.join(f'{os.path.basename(p)} {os.path.getsize(p) / 1e6:.2f} MB' for p in paths))
        print(f'models done ({time.time() - t0:.0f}s)')
    if 'viewer' in parts:
        import pillbug_viewer as V
        sz = V.write_viewer(OUT, os.path.join(OUT, 'viewer', 'index.html'), names)
        print(f'viewer: {sz / 1e6:.2f} MB')
    if 'battle' in parts:
        import pillbug_battle as B
        B.build(os.path.join(OUT, 'battle'))
        print(f'battle done ({time.time() - t0:.0f}s)')
    index = dict(toys=[dict(id=n, title=D.get(n).title, blurb=D.get(n).blurb,
                            model=f'{n}/model/{n}.glb', ball=f'{n}/model/{n}_ball.glb',
                            sprites=f'{n}/sprites/{n}_sprites.json') for n in names],
                 viewer='viewer/index.html', lineup='pillbugs_lineup.png', battle='battle/battle.json',
                 units='glb in metres (toy ~6 cm long)')
    with open(os.path.join(OUT, 'pillbugs.json'), 'w') as fh:
        json.dump(index, fh, indent=1)


if __name__ == '__main__':
    sys.path.insert(0, HERE)
    args = [a for a in sys.argv[1:]]
    rebuild(tuple(args) if args else ('sprites', 'models', 'viewer', 'battle'))
