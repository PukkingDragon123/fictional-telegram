"""Where do a model's bytes go? Exported-vertex estimate per '# ------' section of a model script.

    <bvenv python> tools/blender/profile.py tools/blender/models/<id>.py

Runs the script without exporting and prints, per section (a comment line of 20+ dashes), the
corners it added (~ exported vertices; about 20 bytes each before gzip, the .glb.gz ends up near
8-9 bytes per exported vertex). Trim the fattest section first (STYLE.md "Size").
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'lib'))
path = os.path.abspath(sys.argv[1])
src = open(path).read().replace('M.export(', 'pass  # M.export(')
parts = re.split(r'\n(?=# -{20,})', src)
g = {'__file__': path, '__name__': '__profile__'}


def count():
    M = g.get('M')
    return sum(len(f[0]) for o in M.objs.values() for f in o.F) if M else 0


prev = 0
for p in parts:
    exec(compile(p, path, 'exec'), g)
    c = count()
    print(f'{c - prev:6d}  {p.strip().splitlines()[0][:80]}')
    prev = c
print(f'{prev:6d}  total (~{prev * 8.5 / 1024:.0f} KB .glb.gz)')
