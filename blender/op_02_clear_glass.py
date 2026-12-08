"""Give every glazed pane, upper and lower deck, low-iron clear glass.

The pane geometry is finished work and is not touched - this is a material change
only. The original 'Airship Glass - Structural Blue' material is left in the file
unchanged, so reverting is a single reassignment.
"""
import bpy
import importlib
import sys

ROOT = '/media/rhy/data/OpenAirShipsBlender'
sys.path.insert(0, ROOT)
import interior_lib as L      # noqa: E402
import openplan_lib as O      # noqa: E402
importlib.reload(L)
importlib.reload(O)

M = O.palette()
clear = M['glass']
clear.surface_render_method = 'BLENDED'
clear.use_transparency_overlap = False

n = 0
for o in bpy.data.objects:
    if 'Deck Glass Window' in o.name:
        o.data.materials.clear()
        o.data.materials.append(clear)
        n += 1
print('panes reglazed clear:', n)
bpy.context.scene['tour_filter'] = 'OP '
bpy.context.scene['tour_prefix'] = 'op2_'
bpy.ops.wm.save_mainfile()
exec(compile(open(ROOT + '/render_tour_cameras_live.py').read(), 'render_tour_cameras_live.py', 'exec'))
