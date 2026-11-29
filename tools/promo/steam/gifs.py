#!/usr/bin/env python3
"""Store-page GIFs (616 px wide: the Steam description column, so nothing gets resampled).

  python3 tools/promo/steam/gifs.py [name,name,...|all] [out dir, default steam/art/gifs]

Two sources, both real game renders:
  - tools/promo/renders/anim/<preset>-fNN.png   the promo stage loops (40 frames, 3.2 s, seamless)
  - tools/promo/steam/shots/<rec>/fNNN.png       gameplay recorded by shoot.mjs (12 fps, paused clock)
Frames are brought to the game's pixel grid ('art', one GIF pixel per game pixel) or cropped 1:1 ('crop',
2 GIF pixels per game pixel), then packed by tools/promo/gif.py (one palette, unchanged pixels transparent).
"""
import glob
import os
import subprocess
import sys
import tempfile
import numpy as np
from PIL import Image
import pix

HERE = pix.HERE
ANIM = os.path.join(HERE, '../renders/anim')
SHOTS = os.path.join(HERE, 'shots')
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, '../../../steam/art/gifs')
GIFPY = os.path.join(HERE, '../gif.py')

# name: (source glob, mode, crop box on the result (x, y, w, h), frame ms, start frame, extra gif.py args)
#  mode 'art2' = sample the 2-px game grid (1 GIF px a game px); 'crop' = as recorded (616 x 348 window)
GIFS = {
    'cannonball': (os.path.join(ANIM, 'cineThumbAnim-f[0-9][0-9].png'), 'art2', (7, 30, 616, 400), 80, 0, ['--lossy', '24']),
    'dig': (os.path.join(ANIM, 'ddThumbDig-f[0-9][0-9].png'), 'art2', (7, 0, 616, 280), 80, 0, ['--lossy', '16']),
    'dive': (os.path.join(ANIM, 'ddThumbDive-f[0-9][0-9].png'), 'art2', (7, 0, 616, 280), 80, 0, ['--lossy', '16']),
    'factory': (os.path.join(ANIM, 'famFsLine-f[0-9][0-9].png'), 'art2', (7, 100, 616, 400), 80, 0, ['--lossy', '16']),
    'minecart': (os.path.join(ANIM, 'famFsRush-f[0-9][0-9].png'), 'art2', (7, 60, 616, 400), 80, 0, ['--lossy', '20']),
    'town': (os.path.join(ANIM, 'famTownThumb-f[0-9][0-9].png'), 'art2', (7, 60, 616, 420), 80, 0, ['--lossy', '20']),
    'feed': (os.path.join(SHOTS, 'gif_feed/f[0-9][0-9][0-9].png'), 'crop', None, 83, 0, ['--lossy', '20']),
    'leap': (os.path.join(SHOTS, 'gif_leap/f[0-9][0-9][0-9].png'), 'crop', None, 83, 0, ['--lossy', '20']),
    'breed': (os.path.join(SHOTS, 'gif_breed/f[0-9][0-9][0-9].png'), 'crop', None, 83, 0, ['--lossy', '12']),
    'build': (os.path.join(SHOTS, 'gif_build/f[0-9][0-9][0-9].png'), 'crop', None, 83, 0, ['--lossy', '20']),
    'beavers': (os.path.join(HERE, 'renders/beaverWork/f[0-9][0-9].png'), 'art2', None, 80, 0, ['--lossy', '16']),
    'scope': (os.path.join(SHOTS, 'gif_scope/f[0-9][0-9][0-9].png'), 'art2', (12, 0, 616, 360), 83, 0, ['--lossy', '12']),
    'research': (os.path.join(SHOTS, 'gif_research/f[0-9][0-9][0-9].png'), 'art2', (12, 0, 616, 360), 83, 0, ['--lossy', '12']),
    'vial': (os.path.join(SHOTS, 'gif_vial/f[0-9][0-9][0-9].png'), 'art2', (12, 20, 616, 320), 83, 0, ['--lossy', '36', '--colors', '160'], (22, 116, 1)),
    'rain': (os.path.join(SHOTS, 'gif_rain/f[0-9][0-9][0-9].png'), 'art2', (12, 0, 616, 360), 83, 0, ['--lossy', '40', '--colors', '160']),
}


def build(name):
    src, mode, box, ms, start, extra = GIFS[name][:6]
    files = sorted(glob.glob(src))
    if len(GIFS[name]) > 6:  # an optional frame slice (first, stop, step)
        files = files[slice(*GIFS[name][6])]
    if not files:
        print('skip', name, '(no frames)')
        return None
    tmp = tempfile.mkdtemp(prefix='steamgif_')
    # one grid offset for the whole loop (measured on the first frame) so the frames line up
    first = pix.load(files[0])
    off = pix.grid_offset(first, 2) if mode == 'art2' else None
    outs = []
    for i, f in enumerate(files):
        a = pix.load(f)
        if mode == 'art2':
            a = a[off[0]::2, off[1]::2]
        if box:
            x, y, w, h = box
            a = a[y:y + h, x:x + w]
        p = os.path.join(tmp, f'{i:03d}.png')
        Image.fromarray(np.ascontiguousarray(a)).save(p)
        outs.append(p)
    os.makedirs(OUT, exist_ok=True)
    gif = os.path.join(OUT, f'{name}.gif')
    subprocess.run(['python3', GIFPY, gif, str(ms), '--start', str(start), *extra, *outs], check=True)
    return gif


if __name__ == '__main__':
    names = list(GIFS) if len(sys.argv) < 2 or sys.argv[1] == 'all' else sys.argv[1].split(',')
    for n in names:
        build(n)
