"""Render 8 fixed audit views of the AirShip. Headless, read-only on the .blend.

Usage:
    nice -n 10 flatpak run org.blender.Blender -b "<master.blend>" \
        --python render_views.py -- <out_dir> [task_id]

Writes <out_dir>/views/<name>.png at 960x540, Cycles on CPU, 32 samples + denoise,
then copies them to /media/rhy/data/oas-renders/<task_id>/.

The eight cameras are created here at stable positions (never moved between runs),
taken from the shot tables in render_gallery.py and shot_newbays.py so the views
match the ones the interior builders were authored against.
"""
import bpy
import os
import shutil
import sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER_DIR = os.path.dirname(HERE)
sys.path.insert(0, BLENDER_DIR)
import interior_lib as L  # noqa: E402  (needs bpy, so import after it)

# ---- output ------------------------------------------------------------------
OUT = os.path.join(BLENDER_DIR, 'audit', 'out')
TASK = 'oas-b00-blender-repo-and-audit'
_argv = sys.argv
if '--' in _argv:
    _tail = _argv[_argv.index('--') + 1:]
    if _tail:
        OUT = _tail[0]
    if len(_tail) > 1:
        TASK = _tail[1]
VIEWS = os.path.join(OUT, 'views')
DEST = os.path.join('/media/rhy/data/oas-renders', TASK)
os.makedirs(VIEWS, exist_ok=True)
os.makedirs(DEST, exist_ok=True)

# ---- deck heights (render_gallery.py) ----------------------------------------
LD = -15.3934 + 0.020   # lower deck finished floor
MF = -12.209            # main floor finished floor
SD = 18.05              # sun deck
Z = MF                  # shot_newbays.py uses the same main-floor height

# ---- the eight fixed views ---------------------------------------------------
SHOTS = [
    ('exterior_34',
     Vector((141.0, -150.0, 62.0)), Vector((0.92, 0.92, -2.0)), 52.0),
    ('sun_deck',
     L.P(200.0, 13.5, SD + 1.65), L.P(30.0, 12.0, SD + 1.10), 20.0),
    ('bar',
     L.P(247.5 + 9.5, 16.0, MF + 1.62), L.P(247.5 - 4.0, 27.5, MF + 1.05), 24.0),
    ('kitchen',
     L.P(150.0, 21.5, MF + 1.70), L.P(160.0, 28.0, MF + 0.70), 20.0),
    ('bedroom',
     L.P(22.5 + 9.5, 16.0, MF + 1.62), L.P(22.5 - 4.0, 27.5, MF + 1.05), 24.0),
    ('music_studio',
     L.P(337.5, 19.0, MF + 1.70), L.P(337.5, 26.0, MF + 0.60), 22.0),
    ('gym',
     L.P(67.5 - 13.0, 21.6, Z + 1.70), L.P(67.5 + 5.0, 27.2, Z + 1.05), 21.0),
    ('spiral_stair',
     L.P(100.0, 12.5, MF + 1.70), L.P(85.0, 9.0, MF + 0.20), 20.0),
]

# ---- renderer: Cycles, CPU only (GPU 0 is reserved for the local model) ------
scn = bpy.context.scene
scn.render.engine = 'CYCLES'
scn.cycles.device = 'CPU'
try:
    bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
except Exception:
    pass
scn.cycles.samples = 32
scn.cycles.use_denoising = True
scn.render.resolution_x = 960
scn.render.resolution_y = 540
scn.render.resolution_percentage = 100
scn.render.image_settings.file_format = 'PNG'

col = L.collection('Audit Views')

done = []
for name, eye, tgt, lens in SHOTS:
    cam = L.camera(f'Audit Cam - {name}', Vector(eye), Vector(tgt), col, lens=lens)
    scn.camera = cam
    path = os.path.join(VIEWS, f'{name}.png')
    scn.render.filepath = path
    print(f'render: {name} -> {path}', flush=True)
    bpy.ops.render.render(write_still=True)
    shutil.copyfile(path, os.path.join(DEST, f'{name}.png'))
    done.append(name)
    print(f'  done {name}', flush=True)

print(f'RENDERED {len(done)}/{len(SHOTS)} views: {", ".join(done)}')
print(f'COPIED to {DEST}')