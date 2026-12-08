import bpy, os, sys, math
ROOT='/media/rhy/data/OpenAirShipsBlender'
sys.path.insert(0, ROOT)
import interior_lib as L
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['studio']
mode=argv[0]
Z=-12.209
scn=bpy.context.scene
scn.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'; prefs.get_devices()
for d in prefs.devices: d.use=(d.type=='OPTIX')
scn.cycles.device='GPU'; scn.cycles.samples=160; scn.cycles.use_denoising=True
scn.render.use_simplify=True; scn.cycles.texture_limit_render='512'; scn.cycles.use_auto_tile=True
scn.render.resolution_x=1600; scn.render.resolution_y=900
col=L.zone('Lower Deck','Cameras')
S={'studio': (L.P(337.5-13.0,22.2,Z+1.66), L.P(337.5+4.0,26.6,Z+1.10), 22.0),
   'gym':    (L.P(67.5-13.0,21.6,Z+1.70),  L.P(67.5+5.0,27.2,Z+1.05), 21.0),
   'kitchen_low': (L.P(157.5-13.0,16.6,-15.3734+1.62), L.P(157.5+4.0,24.8,-15.3734+1.05), 21.0)}
eye,tgt,lens=S[mode]
cam=L.camera('New Bay Cam', Vector(eye), Vector(tgt), col, lens=lens)
scn.camera=cam; scn.render.filepath=ROOT+'/renders/issue_'+mode+'.png'
bpy.ops.render.render(write_still=True)
print('>>> OK',mode); sys.stdout.flush()
