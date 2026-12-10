"""Pill bug battle toys: six collectible roly-polies that people in this world
collect and battle on the tea shop counter.

  Ashbark       an Ashwood Forest bug: silver-grey bark plates, charcoal
                fissures, a faint violet spirit glowing in the seams
  Mistberry     plump and round, dusky blue-violet under a pale berry bloom,
                a leaf crest on its brow, a berry crown for a tail
  Ember         hearth red to orange, rows of blunt flame spikes, glowing
                belly lights
  Ironclad      riveted dark iron plates with polished edges, a slotted visor,
                vents, a brass headlamp: a toy from the Iron Roads
  Silence Root  bone-white and knobbly, pale root tendrils curling off its
                sides, cold blue-grey shadows
  Amanita       a red amanita cap with white warts and a pink gilled rim, a
                gold ring on one antenna, a gold chain round its middle, a white
                belly panel, dark red hair (after the mushroom-hat lady)

All six share one body, shaped after chunky vinyl isopod toys: a tall dome a
little longer than it is wide, seven broad bulging plates with a thick flared
rim, a smooth helmet shield arching over a low wide face with big glossy bead
eyes, stubby legs and short antennae. Each plate is its own rigid node on a
hinge across the back, so the toy really rolls up into a ball
(pillbug_model.py). The toys are sculpted as distance fields
(pillbug_sdf.py, pillbug_designs.py) and that one sculpt feeds everything:

  pillbugs/<toy>/model/    <toy>.glb (articulated: roll_up, walk, idle and
                           ko_wiggle clips), <toy>_ball.glb (the rolled-up
                           pose), <toy>.obj + .mtl (walking pose, vertex
                           colours)                       -> pillbug_mesh.py
  pillbugs/<toy>/sprites/  pixel-art sheets 80x56 per frame: turn 24, idle 12,
                           walk 8, roll_up 10, unroll 10, roll 8, ram 10, hit 8,
                           ko 12, victory 10; frame 0s, per-animation JSON
                           {name, anim, frames, fps, w, h, sheet_cols, anchor},
                           4x sheets, 4x gifs              -> pillbug_sprites.py
  pillbugs/viewer/index.html   one page: the six toys in 3D on a wooden
                           counter (three.js r160, the glbs inlined)
                                                           -> pillbug_viewer.py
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
                            model=f'{n}/model/{n}.glb', ball=f'{n}/model/{n}_ball.glb', obj=f'{n}/model/{n}.obj',
                            sprites=f'{n}/sprites/{n}_sprites.json') for n in names],
                 viewer='viewer/index.html', battle='battle/battle.json', units='glb/obj in metres (toy ~5 cm long)')
    with open(os.path.join(OUT, 'pillbugs.json'), 'w') as fh:
        json.dump(index, fh, indent=1)


if __name__ == '__main__':
    sys.path.insert(0, HERE)
    args = [a for a in sys.argv[1:]]
    rebuild(tuple(args) if args else ('sprites', 'models', 'viewer', 'battle'))
