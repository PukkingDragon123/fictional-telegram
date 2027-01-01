"""The teahouse as it stands, seen from closer: only the camera changes, no room or prop is touched.

The view is 480x270 of the rooms' own pixels (4x = 1920x1080, it was 640x360 at 3x), held below the roof beams.
    python teahouse_view.py            camera stops into remake/scene.json, stills and the walk-through video
    python teahouse_view.py --stills   stills only
"""
import copy, json, multiprocessing as mp, os, subprocess, sys
import numpy as np
from PIL import Image
import room_light as RL

R = os.path.join(RL.ROOT, 'remake')
OUT = os.path.join(R, 'preview', 'close_view')
VW, VH, Z, FPS = 480, 270, 4, 30
# name, x, y of the view's top left corner in the 2560x360 rooms, seconds it stays
STOPS = [('cook_hearth', 8, 88, 2.6), ('cook_table', 146, 88, 2.0), ('seating', 712, 64, 3.0),
         ('ritual', 1408, 64, 2.6), ('bedroom_desk', 1964, 66, 2.2), ('bedroom_bed', 2066, 72, 2.6)]
PACK = None


def load():
    global PACK
    s = json.load(open(os.path.join(R, 'scene.json')))
    for l in s['layers']:
        for k in ('file', 'sheet'):
            if l.get(k):
                l[k] = os.path.join(R, l[k])
    tmp = os.path.join(os.environ.get('TMPDIR', '/tmp'), f'view_scene_{os.getpid()}.json')
    json.dump(s, open(tmp, 'w'))
    p = RL.Pack(scene=tmp, room_dir=os.path.join(R, 'layers', 'room'), props=os.path.join(R, 'scene.json'),
                props_dir=os.path.join(R, 'props'))
    os.remove(tmp)
    L = os.path.join(R, 'lighting')
    a = lambda n: np.array(Image.open(os.path.join(L, n)).convert('RGBA'))
    sheet = a('60_light_add_sheet.png')
    p.lit = (a('50_shadow_multiply.png'), sheet.reshape(-1, RL.H, RL.W, 4),
             [np.array(Image.open(os.path.join(L, f'grade_room{r}.png')).convert('RGB')) for r in range(1, 5)])
    PACK = p


def view(x, y, t):
    """One 1920x1080 frame. x, y may fall between room pixels: the camera glides on screen pixels."""
    def outside(t):
        cam = x + VW / 2 - RL.SW / 2                     # the garden slides with the real camera
        cv = np.zeros((RL.H, RL.W, 3), np.float32)
        for l in PACK.outs:
            fr = PACK.frame_at(PACK.out_frames[l['name']], l.get('fps', 6), t)
            ox = int(round(cam * (1 - l['parallax']))) % RL.OUT_W - RL.OUT_W
            while ox < RL.W:
                if ox + RL.OUT_W > x - 2 and ox < x + VW + 2:
                    RL._over(cv, fr, ox + l.get('x', 0), l.get('y', 0))
                ox += RL.OUT_W
        return cv
    PACK.outside = outside
    sh, lg, luts = PACK.lit
    im = RL._u8(RL.apply_layers(PACK.compose(t), sh, lg[int(t * 10 + 1e-6) % len(lg)], luts))
    x0, y0 = int(x), int(y)
    im = im[y0:y0 + VH + 1, x0:x0 + VW + 1].repeat(Z, 0).repeat(Z, 1)
    sx, sy = int(round((x - x0) * Z)), int(round((y - y0) * Z))
    return im[sy:sy + VH * Z, sx:sx + VW * Z]


def path():
    """The camera on a damped spring, pulled from stop to stop."""
    p, v, out = np.array(STOPS[0][1:3], float), np.zeros(2), []
    for i, (_, x, y, hold) in enumerate(STOPS):
        far = 0 if not i else min(2.6, 1.2 + abs(x - STOPS[i - 1][1]) / 400)
        goal0 = p.copy()
        for f in range(int((far + hold) * FPS)):
            u = min(1, (f + 1) / (far * FPS)) if far else 1
            g = goal0 + (np.array([x, y]) - goal0) * (u * u * (3 - 2 * u))
            for _ in range(4):
                v += ((g - p) * 64 - v * 16) / (FPS * 4)
                p = p + v / (FPS * 4)
            out.append(tuple(p))
    return out


def job(a):
    k, x, y, d = a
    Image.fromarray(view(x, y, k / FPS)).save(f'{d}/v{k:04d}.png', compress_level=1)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    load()
    for n, x, y, _ in STOPS:
        Image.fromarray(view(x, y, 1.0)).save(os.path.join(OUT, f'{n}_4x.png'), optimize=True)
    if '--stills' in sys.argv:
        sys.exit()
    fp = os.path.join(R, 'scene.json')
    raw = open(fp).read()
    s = json.loads(raw)
    s['close_view'] = dict(viewport=[VW, VH], recommended_scale='4x -> 1920x1080, nearest-neighbour',
                           note='x, y = top left of the view in the rooms; keeps the roof out of frame',
                           stops=[dict(name=n, x=x, y=y) for n, x, y, _ in STOPS])
    json.dump(s, open(fp, 'w'), indent=1 if raw.startswith('{\n "') else None)
    d = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'view_frames')
    os.makedirs(d, exist_ok=True)
    P = path()
    with mp.Pool(min(8, os.cpu_count())) as pool:
        pool.map(job, [(k, x, y, d) for k, (x, y) in enumerate(P)], chunksize=8)
    subprocess.run(f'ffmpeg -y -v error -framerate {FPS} -i {d}/v%04d.png -frames:v {len(P)} -c:v libx264 -tune animation '
                   f'-crf 19 -preset medium -pix_fmt yuv420p -movflags +faststart {OUT}/teahouse_close_view.mp4',
                   shell=True, check=True)
    print(len(P), 'frames')
