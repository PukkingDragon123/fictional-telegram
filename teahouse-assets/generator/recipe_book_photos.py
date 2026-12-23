"""The ingredient pictures: real photographs (photos/<id>.jpg, all CC0; sources in photos/credits.json),
printed at the exact size each frame shows them, so every page pixel is one photo pixel.
The painted specimens are still written next to them (book_data.json: ingredient.painted)."""
import os
import numpy as np
from PIL import Image, ImageFilter
import recipe_book_paint as P

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'photos')
SIZES = {'plate': (150, 150, 1.0), 'card': (84, 78, 0.94), 'thumb': (30, 30, 0.74)}   # w, h, how much of the photo


def has(ing):
    return os.path.exists(os.path.join(DIR, ing + '.jpg'))


def _fit(ing, w, h, k):
    im = Image.open(os.path.join(DIR, ing + '.jpg')).convert('RGB')
    W, H = im.size
    s = min(W * k / w, H * k / h)
    cw, ch = w * s, h * s
    x, y = max(0, (W - cw) / 2), max(0, (H - ch) / 2)
    im = im.resize((w, h), Image.LANCZOS, box=(x, y, min(W, x + cw), min(H, y + ch)))
    return im.filter(ImageFilter.UnsharpMask(radius=0.8, percent=70, threshold=2))


def _print(im):
    """an old colour print: its whites are the paper's cream, its blacks a warm brown-black"""
    a = np.asarray(im).astype(float) / 255
    lo, hi = np.array((26, 18, 20)) / 255, np.array((250, 242, 220)) / 255
    return (np.clip(lo + a * (hi - lo), 0, 1) * 255).round().astype(np.uint8)


def photo(ing, mode):
    w, h, k = SIZES[mode]
    a = _print(_fit(ing, w, h, k))
    return np.dstack([a, np.full((h, w), 255, np.uint8)])


# the die-cut photographs that stand up on the section openers: what belongs to the subject
CUT = {
    'sencha_whole': lambda r, g, b: (r + g + b) / 3 < 0.47,
    'osmanthus': lambda r, g, b: (r - b > 0.24) & (r > 0.52) & (r > g),
    'lantern_cap': lambda r, g, b: (r - b > 0.24) & (r > 0.42) & (r > g + 0.03),
}


def cutout(ing, h, max_w):
    from scipy import ndimage as N
    im = Image.open(os.path.join(DIR, ing + '.jpg')).convert('RGB')
    f = np.asarray(im.filter(ImageFilter.GaussianBlur(1.6))).astype(float) / 255
    m = CUT[ing](f[..., 0], f[..., 1], f[..., 2])
    n = max(3, im.width // 60)
    disk = np.hypot(*np.mgrid[-n:n + 1, -n:n + 1]) <= n
    m = N.binary_fill_holes(N.binary_closing(np.pad(m, n), disk)[n:-n, n:-n])
    m = N.binary_opening(m, disk)
    lab, k = N.label(m)
    m = lab == 1 + np.argmax(N.sum(m, lab, range(1, k + 1)))
    ys, xs = np.nonzero(m)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    s = min(h / (y1 - y0), max_w / (x1 - x0))
    w, hh = max(1, round((x1 - x0) * s)), max(1, round((y1 - y0) * s))
    a = _print(im.crop((x0, y0, x1, y1)).resize((w, hh), Image.LANCZOS).filter(ImageFilter.UnsharpMask(0.8, 70, 2)))
    mk = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).crop((x0, y0, x1, y1)).resize((w, hh), Image.BOX)) > 127
    out = np.dstack([a, np.where(mk, 255, 0).astype(np.uint8)])
    out[~mk] = 0
    return out
