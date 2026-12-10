"""The Ashwood Forest as one playable page: the exported planes scroll in parallax (the mist drifting
on its own), wide_shader.glsl lights the frame. Built on wide_page.PAGE, without the menu.

    python3 ash_page.py SCENE_DIR OUT.html
"""
import base64
import io
import json
import os
import sys

import wide_page as WP


def uri(path):
    return 'data:image/png;base64,' + base64.b64encode(open(path, 'rb').read()).decode()


BLANK = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=='


def page(scene_dir, out_html, start=300.0, title='The Ashwood Forest'):
    sc = json.load(open(os.path.join(scene_dir, 'scene.json')))
    layers = []
    for k in sc['draw_order']:
        m = json.load(open(os.path.join(scene_dir, 'layers', k, k + '.json')))
        layers.append(dict(name=k, src=uri(os.path.join(scene_dir, 'layers', k, m['sheet'])), x=m['x'], y=m['y'],
                           w=m['w'], h=m['h'], cols=m['sheet_cols'], frames=m['frames'], rate=m['parallax'],
                           drift=m.get('drift', 0.0), tile=bool(m['tile_w'])))
    one = dict(src=BLANK, x=0, y=0, w=1, h=1, cols=1, frames=1)
    data = dict(fps=sc['fps'], frames=sc['frames'], tile_w=sc['tile_w'], speed=sc['scroll_px_per_s'], horizon=999,
                sun=sc['sun'], start=start, look=dict(sc['look'], glint=[255, 255, 255]), layers=layers,
                title=one, post=dict(src=BLANK, x=0, y=0), buttons=[], cursor=dict(one, hx=0, hy=0), motes=[],
                mote_near='#ffffff', mote_far='#ffffff')
    shader = open(os.path.join(os.path.dirname(WP.ROOT), 'main_menu_wide', 'wide_shader.glsl')).read()
    html = WP.PAGE
    for a, b in (
            ('<title>Summer Teahouse Menu</title>', f'<title>{title}</title>'),
            ('aria-label="Main menu"', f'aria-label="{title}"'),
            ('<p>The view drifts on its own. Drag the scenery to look around; click a board on the signpost.</p>',
             '<p>The forest drifts past on its own. Drag to look around.</p>'),
            ('#ui { cursor: none;', '#ui { cursor: grab;'),
            ('function scene(f, cam) {', 'function scene(f, cam) { const T = f / D.fps;'),
            ('Math.floor(cam * l.rate) % TW', 'Math.floor(cam * l.rate + T * (l.drift || 0)) % TW')):
        assert a in html, a
        html = html.replace(a, b)
    html = html.replace('__DATA__', json.dumps(data)).replace('__SHADER__', shader)
    os.makedirs(os.path.dirname(os.path.abspath(out_html)), exist_ok=True)
    open(out_html, 'w').write(html)
    print(f'{out_html}: {os.path.getsize(out_html) / 2 ** 20:.1f} MiB')


if __name__ == '__main__':
    page(sys.argv[1], sys.argv[2])
