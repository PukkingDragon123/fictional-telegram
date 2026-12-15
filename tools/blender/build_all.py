"""Rebuild the whole painted set: textures, then every model (each script in its own process, so
Blender starts clean). Run with the Python that has `bpy` (Blender 5 as a module):

    <bvenv python> tools/blender/build_all.py            # everything
    <bvenv python> tools/blender/build_all.py hut kit    # just these (textures are skipped unless named)
"""
import os
import sys
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
STEPS = ['textures', 'hut', 'bar', 'hottub', 'kit']

want = sys.argv[1:] or STEPS
for name in STEPS:
    if name not in want:
        continue
    print(f'--- {name}', flush=True)
    r = subprocess.run([sys.executable, os.path.join(HERE, name + '.py')], capture_output=True, text=True)
    for line in (r.stdout + r.stderr).splitlines():
        if line.startswith('[pt]') or 'Error' in line or 'Traceback' in line or name == 'textures':
            print(line)
    if r.returncode:
        print(r.stderr[-2000:])
        sys.exit(r.returncode)
