"""Build every Pack Breaker model from scratch.

Usage (Blender 4.4+ or the `bpy` Python module):
    blender -b -P build_all.py -- [names...] [--preview DIR]
    python build_all.py [names...] [--preview DIR]

Writes .glb + .json (hit volumes) into ../godot/assets/models and .blend sources into ./sources.
"""
import os, sys, importlib
import bpy  # noqa: F401  (loads mathutils for the model modules)

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT = os.path.normpath(os.path.join(HERE, '..', 'godot', 'assets', 'models'))
SRC = os.path.join(HERE, 'sources')
ALL = ['goat', 'tiger', 'mammoth', 'hunter', 'props']

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
preview = None
if '--preview' in args:
    i = args.index('--preview')
    preview = args[i + 1]
    os.makedirs(preview, exist_ok=True)
    del args[i:i + 2]
names = args or ALL
for n in names:
    mod = importlib.import_module(n)
    print(f'== building {n}')
    mod.build(OUT, SRC, preview)
print('done:', ', '.join(names))
