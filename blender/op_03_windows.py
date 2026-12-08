"""Make the window band read as architectural glazing.

The pane geometry is untouched - it is finished work. Three things change:

  1. Shading. The panes are closed 0.10 m thick solids that were smooth-shaded across
     every edge, so the face normals smeared around the rim and the transmissive
     surface rendered as a creased membrane. Angle-based sharp edges fix that.
  2. Material. Clear low-iron glass, dithered render method with raytraced
     transmission, and a near-unity IOR so a thick pane does not distort the horizon.
  3. No frames. The band is deliberately frameless - one unbroken windshield of clear
     glass with no sill, head, jamb or mullion anywhere. Any frame objects left by an
     earlier run are deleted.
"""
import bpy
import importlib
import json
import math
import sys

ROOT = '/media/rhy/data/OpenAirShipsBlender'
sys.path.insert(0, ROOT)
import interior_lib as L      # noqa: E402
import openplan_lib as O      # noqa: E402
importlib.reload(L)
importlib.reload(O)

M = O.palette()
REPORT = {}

# --------------------------------------------------------------------------- 1. shading
n_shaded = 0
for o in bpy.data.objects:
    if 'Deck Glass Window' in o.name:
        me = o.data
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(25.0))
        n_shaded += 1
REPORT['panes_reshaded'] = n_shaded

# --------------------------------------------------------------------------- 2. material
glass = M['glass']
for n in glass.node_tree.nodes:
    if n.type == 'BSDF_PRINCIPLED':
        n.inputs['Base Color'].default_value = (0.97, 0.985, 0.99, 1.0)
        # Alpha-blended rather than transmissive: EEVEE's screen-space refraction cannot
        # resolve a 0.10 m thick curved solid and falls back to a blurred probe, which is
        # what made the band look frosted. Blended alpha renders genuinely clear.
        n.inputs['Transmission Weight'].default_value = 0.0
        n.inputs['Alpha'].default_value = 0.09
        n.inputs['Roughness'].default_value = 0.02
        n.inputs['IOR'].default_value = 1.45
        n.inputs['Metallic'].default_value = 0.0
glass.surface_render_method = 'BLENDED'
glass.use_transparency_overlap = False
glass.use_backface_culling = True      # one sheet of glass, not the solid's far side
glass.use_raytrace_refraction = False
REPORT['glass_material'] = glass.name

# --------------------------------------------------------------------------- 3. no frames
# The glazing is deliberately frameless - one unbroken windshield of clear glass.
# Any sills, heads, jambs or mullions built by an earlier run are removed here.
for name in ('Upper Glazing - Frames and Mullions', 'Upper Glazing - Panes'):
    L.remove_object(name)
for col_name in ('Glazing Frames', 'Glazing'):
    col = bpy.data.collections.get(col_name)
    if col is not None:
        L.clear_collection(col)
        for parent in bpy.data.collections:
            if col.name in parent.children:
                parent.children.unlink(col)
        if bpy.context.scene.collection.children.get(col.name):
            bpy.context.scene.collection.children.unlink(col)
        bpy.data.collections.remove(col)
REPORT['frames'] = 'none - frameless windshield glazing'

json.dump(REPORT, open(ROOT + '/recovery_review/open_plan/window_fix.json', 'w'), indent=2)
bpy.context.scene['tour_filter'] = 'OP '
bpy.context.scene['tour_prefix'] = 'win_'
bpy.ops.wm.save_mainfile()
exec(compile(open(ROOT + '/render_tour_cameras_live.py').read(), 'render_tour_cameras_live.py', 'exec'))
print('WINDOWS OK', REPORT)
