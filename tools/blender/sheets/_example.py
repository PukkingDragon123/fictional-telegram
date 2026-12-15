"""A helper's own card sheet (copy to sheets/<tag>.py, e.g. sheets/shops.py -> tex/cards_shops.png).

    <bvenv python> tools/blender/textures.py --sheet <tag>     # this sheet only
    <bvenv python> tools/blender/textures.py                   # everything (all sheets too)

Card names are global across ALL sheets (pt.py refuses a name on two sheets), so prefix yours with
your tag: 'shops_bakery_sign'. Cards pack in the order yielded: only ever APPEND, or re-export every
model that uses this sheet (their UVs are baked from the sheet's json). Files starting with '_' are
skipped, so this example never ships.

T is tools/blender/textures.py: T.card(w, h, seed) is an empty transparent canvas; T.sign(text)
paints a board in the game's chunky sign font; T.flowers(seed), T.fern(seed), T.books(seed),
T.bottles(seed), T.puff(r, seed) are the stock painters; T.FONT the 3x5 glyphs. Canvas methods
(lib/paint.py): fill, rect, dab, stroke, line, clear, outline_alpha(col, a), quantize(n), jitter.
"""
SIZE = (256, 256)  # px; keep it small: the sheet ships as a PNG in the single HTML


def cards(T):
    # a shop sign: 8 px per font pixel = 1/12 unit at 96 texels / unit (crisp next to the world)
    yield 'example_sign', T.sign('BAKERY')
    yield 'example_sign_glow', T.sign('BAKERY', glow=True)  # the same letters, lit, for a cards_lamp twin
    # a hand-painted cut-out: draw at the card's real resolution (96 px per world unit), hard pixels,
    # an ink outline and a small palette, no gradients
    c = T.card(40, 24, seed=5)
    c.rect(2, 4, 38, 22, 0xc8423a)
    c.rect(2, 4, 38, 6, 0xe8685a)
    for x in range(6, 36, 6):
        c.rect(x, 8, x + 3, 20, 0xf6e6b4)
    c.outline_alpha(0x23160e, 1.0)
    c.quantize(8)
    yield 'example_awning', c
