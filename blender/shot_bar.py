import bpy, os, sys, math
ROOT='/media/rhy/data/OpenAirShipsBlender'
sys.path.insert(0, ROOT)
import interior_lib as L
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['front']
mode=argv[0]
Z=-12.209
scn=bpy.context.scene
scn.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'; prefs.get_devices()
for d in prefs.devices: d.use=(d.type=='OPTIX')
scn.cycles.device='GPU'; scn.cycles.samples=180; scn.cycles.use_denoising=True
scn.render.use_simplify=True; scn.cycles.texture_limit_render='512'; scn.cycles.use_auto_tile=True
scn.render.resolution_x=1600; scn.render.resolution_y=900
OUT=ROOT+'/renders/'
col=L.zone('Lower Deck','Cameras')
SHOTS={'front':  (L.P(270.0,16.4,Z+1.62), L.P(270.0,22.2,Z+1.05), 30.0),
       'angle':  (L.P(258.5,18.2,Z+1.70), L.P(272.0,22.0,Z+1.05), 26.0),
       'detail': (L.P(264.0,19.4,Z+1.35), L.P(272.0,21.6,Z+1.10), 45.0),
       'plan':   (L.P(270.0,19.0,Z+4.60), L.P(270.0,22.3,Z+0.90), 24.0),
       'wrap':   (L.P(281.5,19.6,Z+1.66), L.P(266.0,22.4,Z+1.00), 24.0)}
eye,tgt,lens=SHOTS[mode]
cam=L.camera('Bar Cam', Vector(eye), Vector(tgt), col, lens=lens)
scn.camera=cam
scn.render.filepath=OUT+'bar_issue16_'+mode+'.png'
bpy.ops.render.render(write_still=True)
print('>>> OK', mode); sys.stdout.flush()
