"""The brewing room, close up: flat hand-drawn pixel art, no 3D and no roof.

The cook room's own drawings (hearth, brick wall, prep table, tools) and the seating room's window wall are
brought together in one tight 480 x 270 picture shown at 4x, so every pixel is bigger than in the wide rooms
(640 x 360 at 3x) and nothing is rescaled. The hearth and its hedgehog fill the left, the work table runs out
of the frame on the right under the window, red posts and ivy stand in front.

    python3 teahouse-assets/generator/brew_room.py            # layers, sheets, scene.json, previews
    python3 teahouse-assets/generator/brew_room.py --quick FILE.png    # one still
"""
import json
import math
import os
import shutil
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import brew_room_window as WV                       # noqa: E402

ROOT = os.path.dirname(HERE)
RM = os.path.join(ROOT, 'remake')
OUT = os.path.join(ROOT, 'brew_station')
W, H = 480, 270
OX, OY = 14, 90                 # the cook room pixel at the picture's top left corner
LOOP, FPS = 96, 10
WALL_X = 254                    # where the brick of the chimney wall ends and the window wall begins
WIN_X = 768                     # the seating room pixel that stands there
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], float) + 0.5) / 16


def load(*p):
    return np.array(Image.open(os.path.join(*p)).convert('RGBA'))


def over(dst, src, x, y):
    h, w = src.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(dst.shape[1], x + w), min(dst.shape[0], y + h)
    if x0 >= x1 or y0 >= y1:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x].astype(float)
    d = dst[y0:y1, x0:x1].astype(float)
    a, da = s[..., 3:] / 255, d[..., 3:] / 255
    oa = a + da * (1 - a)
    d[..., :3] = (s[..., :3] * a + d[..., :3] * da * (1 - a)) / np.maximum(oa, 1e-6)
    d[..., 3:] = oa * 255
    dst[y0:y1, x0:x1] = np.clip(d + 0.5, 0, 255).astype(np.uint8)


_PROPS = {p['name']: p for p in json.load(open(os.path.join(RM, 'scene.json')))['props']}


def frames_of(name):
    """a prop's frames as the remake drew them"""
    p = _PROPS[name]
    f = os.path.join(RM, p['file'])
    sh = f[:-4] + '_sheet.png'
    if (p.get('frames') or 1) > 1 and os.path.exists(sh):
        s = load(sh)
        w = Image.open(f).width
        h = Image.open(f).height
        return [s[r * h:(r + 1) * h, c * w:(c + 1) * w] for r in range(s.shape[0] // h) for c in range(s.shape[1] // w)][:p['frames']]
    return [load(f)]


# what stands where: (prop, x, y) in this picture
BACK = [('bonsai_pine', 300, 54)]
HANG = [('drying_pole', 22, 0), ('herbs_drying_a', 34, 17), ('herbs_drying_b', 62, 17), ('herbs_drying_c', 152, 17),
        ('herbs_drying_d', 180, 17)]
LANTERN = ('paper_lantern_a', 394, -9)
UNDER = [('sack_big', 276, 201), ('firewood', 333, 212), ('basket_dried_flowers', 437, 213)]
TABLE = [('basket_fresh_leaves', 262, 139), ('balance_scale', 410, 140), ('mortar_pestle', 323, 160),
         ('cutting_board_leaves', 266, 176)]
BOOK = ('journal_open', 366, 174)
STOVE = [('kama_pot', 40, 79), ('kettle_tetsubin', 140, 69)]
STEAM = [('steam_kama', 61, 49), ('steam_kettle', 201, 43)]


def walls():
    """the brick chimney wall, then the window wall; its panes left clear"""
    cook = load(RM, 'layers/room/10_room_shell.png')
    seat = load(RM, 'layers/room/10_room_shell.png')
    img = np.zeros((H, W, 4), np.uint8)
    img[:] = cook[OY:OY + H, OX:OX + W]
    w = W - WALL_X
    img[:, WALL_X:] = seat[OY:OY + H, WIN_X:WIN_X + w]
    return img


def build():
    A = {}
    wall = walls()
    clear = wall[..., 3] == 0
    clear[:, :WALL_X] = False
    ys, xs = np.nonzero(clear)
    A['win'] = (int(xs.min()), int(ys.min()), int(np.ptp(xs)) + 1, int(np.ptp(ys)) + 1)
    wx, wy, ww, wh = A['win']
    A['clear'] = clear
    A['view'] = WV.window_view(ROOT, A['win'], clear[wy:wy + wh, wx:wx + ww])
    A['wall'] = wall
    counter = load(RM, 'layers/room/20_counter.png')[OY:OY + H, OX:OX + W].copy()
    A['counter'] = counter
    fore = load(RM, 'layers/room/30_foreground.png')
    f = np.zeros((H, W, 4), np.uint8)
    post = fore[OY:OY + H, 620:640]
    over(f, post, W - 14, 0)
    A['fore'] = f
    return A




def finish_walls(wall):
    """the left edge: the room's receding side wall becomes one more stretch of the flat brick wall"""
    wall[:118, 0:16] = wall[:118, 102:118]
    wall[118:, 0:16] = wall[118:, 46:62]


def hearth_mouth(counter):
    """the opening under the arch (the firebox dark), so fire and smoke stay inside it"""
    dark = (counter[..., 3] > 0) & (counter[..., :3].astype(int).sum(-1) < 75)
    dark[:, :60] = dark[:, 200:] = False
    from scipy.ndimage import label
    lab, _ = label(dark)
    return lab == lab[215, 127]


def _steps(v, n, x0=0, y0=0):
    """cut a 0..1 field into n flat steps, a narrow checker at each edge"""
    yy, xx = np.mgrid[0:v.shape[0], 0:v.shape[1]]
    b = BAYER[(yy + y0) % 4, (xx + x0) % 4]
    u = np.clip(v, 0, 1) * n
    i = np.floor(u)
    f = np.clip((u - i - 0.5) / 0.22 + 0.5, 0, 1)
    return (i + (f > b)) / n


def light(A):
    """the picture's light, laid over the flat drawings in clean steps: `shade` multiplies (dusk in the corners,
    under the table, above the hearth), `glow` adds the fire's warmth and flickers with it"""
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    fire = np.exp(-((xx - 127) / 125) ** 2 - ((yy - 226) / 78) ** 2)
    fire = fire * np.where(yy < 134, 0.55, 1.0)
    wx, wy, ww, wh = A['win']
    dx = np.maximum(np.maximum(wx + 40 - xx, xx - W), 0)
    dy = np.maximum(yy - (wy + wh), 0)
    day = np.exp(-(dx / 75) ** 2 - (dy / 125) ** 2)
    lx, ly = LANTERN[1] + 23, LANTERN[2] + 46
    lamp = np.exp(-(np.hypot(xx - lx, yy - ly) / 62) ** 2)
    kx = np.exp(-((xx - 120) / 120) ** 2 - ((yy - 92) / 60) ** 2)          # the glow standing over the hearth top
    under = (xx > WALL_X + 6) & (yy > 212)
    day = np.where(under, day * 0.35, day)
    F, D, L, Kx = _steps(fire, 7), _steps(day, 7, 1, 2), _steps(lamp, 5, 2, 1), _steps(kx, 6, 3, 3)
    base = np.array([0.58, 0.51, 0.62])
    M = base + F[..., None] * np.array([0.52, 0.42, 0.20]) + D[..., None] * np.array([0.46, 0.53, 0.44]) + \
        L[..., None] * np.array([0.34, 0.20, 0.06]) + Kx[..., None] * np.array([0.46, 0.42, 0.30])
    M = np.clip(M, 0, 1)
    M[A['clear'] | A['mouth']] = 1
    shade = np.dstack([(M * 255).astype(np.uint8), np.full((H, W), 255, np.uint8)])
    glow = []
    lv = [0.55, 0.8, 1.0, 0.75, 0.6, 0.9, 0.7, 0.5, 0.85, 0.65, 0.95, 0.7]
    near = np.exp(-((xx - 127) / 88) ** 2 - ((yy - 236) / 60) ** 2) * (yy > 134)
    for v in lv:
        g = _steps(near * (0.72 + 0.28 * v), 7)
        a = np.zeros((H, W, 4), np.uint8)
        a[..., :3] = (g[..., None] * np.array([86, 38, 8])).astype(np.uint8)
        a[A['mouth']] = 0
        a[..., 3] = np.where(a[..., 0] > 0, 255, 0)
        glow.append(a)
    return shade, glow


def sheet(frames, cols=12):
    h, w = frames[0].shape[:2]
    cols = min(cols, len(frames))
    o = np.zeros((((len(frames) + cols - 1) // cols) * h, cols * w, 4), np.uint8)
    for k, f in enumerate(frames):
        o[k // cols * h:(k // cols + 1) * h, k % cols * w:(k % cols + 1) * w] = f
    return o


def items():
    """every drawing in the scene, back to front: dict(name, x, y, frames, fps, blend)"""
    A = build()
    finish_walls(A['wall'])
    A['mouth'] = hearth_mouth(A['counter'])
    it = []

    def put(name, x, y, frames, fps=10, blend=None):
        it.append(dict(name=name, x=int(x), y=int(y), frames=frames, fps=fps, blend=blend))

    def props(L, fps=7.5):
        for (n, x, y) in L:
            fr = frames_of(n)
            put(n, x, y, fr, {'herbs_dry': 5, 'paper_lan': 5}.get(n[:9], fps))
    put('window_view', A['win'][0], A['win'][1], A['view'])
    put('wall', 0, 0, [A['wall']])
    props([('curtain_left', WALL_X + 2, -29)])
    props(BACK + HANG + [LANTERN])
    put('counter', 0, 0, [A['counter']])
    for n in ('furnace_fire', 'stove_heat', 'fire_spirit', 'furnace_coals'):
        p = _PROPS[n]
        x, y = p['x'] - OX, p['y'] - OY
        fr = [f.copy() for f in frames_of(n)]
        if n in ('furnace_fire', 'stove_heat'):
            m = A['mouth'][y:y + 125, x:x + 180]
            for f in fr:
                c = f[..., :3].astype(int)           # the cold grey smoke slab at the back of the arch: leave it dark
                f[(np.arange(125)[:, None] < 68) & (np.ptp(c, axis=-1) < 32) & (c[..., 2] >= c[..., 0])] = 0
                f[:m.shape[0]][~m, 3] = 0
                f[m.shape[0]:] = 0
        put(n, x, y, fr)
    props(UNDER)
    edge = A['counter'].copy()                       # the table top again, in front of what is stored under it
    edge[215:] = 0
    edge[:, :WALL_X + 2] = 0
    put('table_top', 0, 0, [edge])
    props(STOVE + TABLE)
    props([BOOK])
    props(STEAM)
    put('foreground', 0, 0, [A['fore']])
    shade, glow = light(A)
    put('shade', 0, 0, [shade], blend='multiply')
    put('fire_glow', 0, 0, glow, blend='add')
    return A, it


def draw(it, k, skip=()):
    """frame k of the loop"""
    img = np.zeros((H, W, 4), np.uint8)
    img[..., 3] = 255
    for e in it:
        if e['name'] in skip:
            continue
        f = e['frames'][int(k / FPS * e['fps'] + 1e-6) % len(e['frames'])]
        if e['blend'] == 'multiply':
            img[..., :3] = (img[..., :3].astype(int) * f[..., :3] + 127) // 255
        elif e['blend'] == 'add':
            img[..., :3] = np.minimum(img[..., :3].astype(int) + f[..., :3], 255)
        else:
            over(img, f, e['x'], e['y'])
    return img


DESC = {
    'window_view': 'the view out of the window: mountains, lake, flowering bank, swinging branches, a bird or two',
    'wall': 'the brick chimney wall and the window wall, panes clear', 'counter': 'the stone hearth and the work table',
    'table_top': 'the table top again, in front of what is stored under it',
    'foreground': 'the red post and ivy nearest you',
    'shade': 'the light and shadow of the room: lay it over everything with multiply',
    'fire_glow': 'the warmth of the fire on the stones, flickering: add it on top',
    'journal_open': 'the recipe book lying open on the table (click it to open the recipe book)'}


def export(A, it):
    for d in ('layers', 'lighting', 'preview', 'props'):
        shutil.rmtree(os.path.join(OUT, d), ignore_errors=True)
        os.makedirs(os.path.join(OUT, d))
    out = []
    for e in it:
        d = 'lighting' if e['blend'] else 'layers' if e['name'] in ('window_view', 'wall', 'counter', 'table_top', 'foreground') else 'props'
        h, w = e['frames'][0].shape[:2]
        n = len(e['frames'])
        o = dict(name=e['name'], file=f"{d}/{e['name']}.png", x=e['x'], y=e['y'], w=w, h=h, frames=n)
        Image.fromarray(e['frames'][0]).save(os.path.join(OUT, o['file']), optimize=True)
        if n > 1:
            o.update(fps=e['fps'], sheet=f"{d}/{e['name']}_sheet.png", sheet_cols=min(12, n))
            Image.fromarray(sheet(e['frames'])).save(os.path.join(OUT, o['sheet']), optimize=True)
        if e['blend']:
            o['blend'] = e['blend']
        o['desc'] = DESC.get(e['name'], e['name'].replace('_', ' '))
        out.append(o)
    bx, by = BOOK[1], BOOK[2]
    bh, bw = frames_of(BOOK[0])[0].shape[:2]
    scene = dict(name='The brewing room, close up', version='brew-2', native_resolution=[W, H],
                 recommended_scale='integer (4x -> 1920x1080), nearest-neighbour', style='flat 2D pixel art, no 3D',
                 loop=dict(frames=LOOP, fps=FPS, seconds=LOOP / FPS, note='frame of an item = floor(time * its fps) % its frames'),
                 draw_order=[o['name'] for o in out], layers=out,
                 anchors=dict(
                     hedgehog=dict(x=_PROPS['fire_spirit']['x'] - OX, y=_PROPS['fire_spirit']['y'] - OY, w=112, h=112,
                                   note='top left of any fire_spirit_* sheet; draw furnace_coals after it'),
                     recipe_book_hotspot=dict(x=bx, y=by, w=bw, h=bh, item=BOOK[0],
                                              polygon=[[bx, by + bh], [bx + bw, by + bh], [bx + bw, by], [bx, by]],
                                              note='the open book on the table')))
    json.dump(scene, open(os.path.join(OUT, 'scene.json'), 'w'), indent=1)
    page = open(os.path.join(HERE, 'brew_room_page.html')).read()
    open(os.path.join(OUT, 'brew_station.html'), 'w').write(page.replace('/*@@SCENE@@*/null', json.dumps(scene)))
    # previews
    pv = os.path.join(OUT, 'preview')
    tmp = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'brew_room_frames')
    os.makedirs(tmp, exist_ok=True)
    for k in range(LOOP):
        Image.fromarray(draw(it, k)).convert('RGB').save(f'{tmp}/f{k:03d}.png')
    Image.open(f'{tmp}/f000.png').resize((W * 4, H * 4), 0).save(os.path.join(pv, 'brew_room_4x.png'), optimize=True)
    src = f'-framerate {FPS} -i {tmp}/f%03d.png'
    os.system(f'ffmpeg -y -loglevel error -stream_loop 1 {src} -vf scale=1920:1080:flags=neighbor -r 30 -c:v libx264 '
              f'-preset slow -crf 16 -pix_fmt yuv420p -movflags +faststart {pv}/brew_room_1080p.mp4')
    pal = 'split[a][b];[a]palettegen=max_colors=256:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle'
    os.system(f'ffmpeg -y -loglevel error {src} -vf "{pal}" -loop 0 {pv}/brew_room.gif')


if __name__ == '__main__':
    A, it = items()
    if sys.argv[1:2] == ['--quick']:
        Image.fromarray(draw(it, int(sys.argv[3]) if len(sys.argv) > 3 else 0)).convert('RGB').resize((W * 4, H * 4), 0).save(sys.argv[2])
    else:
        export(A, it)
