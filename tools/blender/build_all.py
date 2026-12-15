"""Rebuild the whole painted set: textures (+ every helper card sheet), then every model, each script
in its own process so Blender starts clean. Run with the Python that has `bpy` (Blender 5 as a module):

    <bvenv python> tools/blender/build_all.py              # everything
    <bvenv python> tools/blender/build_all.py hut kit      # just these (textures are skipped unless named)
    <bvenv python> tools/blender/build_all.py --list       # every step it knows

Models: the four core scripts here (hut, bar, hottub, kit) plus every tools/blender/models/<id>.py
(files starting with '_' are templates and are skipped). A size budget overrun is printed by the
script itself ('OVER BUDGET'); PT_STRICT=1 makes it fail the build.
"""
import os
import sys
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
CORE = ['textures', 'hut', 'bar', 'hottub', 'kit']
MODELS = os.path.join(HERE, 'models')
STEPS = {name: os.path.join(HERE, name + '.py') for name in CORE}
if os.path.isdir(MODELS):
    for fn in sorted(os.listdir(MODELS)):
        if fn.endswith('.py') and not fn.startswith('_'):
            STEPS.setdefault(fn[:-3], os.path.join(MODELS, fn))

if '--list' in sys.argv:
    for name, path in STEPS.items():
        print(f'{name:24s} {os.path.relpath(path, HERE)}')
    sys.exit(0)

want = sys.argv[1:] or list(STEPS)
unknown = [w for w in want if w not in STEPS]
if unknown:
    sys.exit('unknown step(s): ' + ', '.join(unknown) + ' (--list shows them)')
over = []
for name, path in STEPS.items():
    if name not in want:
        continue
    print(f'--- {name}', flush=True)
    r = subprocess.run([sys.executable, path], capture_output=True, text=True)
    for line in (r.stdout + r.stderr).splitlines():
        if line.startswith('[pt]') or line.startswith('sheet ') or 'Error' in line or 'Traceback' in line:
            print(line)
        if 'OVER BUDGET' in line:
            over.append(line)
    if r.returncode:
        print(r.stderr[-2000:])
        sys.exit(r.returncode)
if over:
    print('\n'.join(['--- over budget:'] + over))
