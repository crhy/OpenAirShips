import bpy, os, sys, math
ROOT='/media/rhy/data/OpenAirShipsBlender'
sys.path.insert(0, ROOT)
import interior_lib as L
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
mode=argv[0]
CX,CY=0.923723,0.925320
scn=bpy.context.scene
scn.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'; prefs.get_devices()
for d in prefs.devices: d.use=(d.type=='OPTIX')
scn.cycles.device='GPU'; scn.cycles.samples=64; scn.cycles.use_denoising=True
scn.render.use_simplify=True; scn.cycles.texture_limit_render='1024'; scn.cycles.use_auto_tile=True
scn.render.resolution_x=1600; scn.render.resolution_y=900
col=L.zone('Lower Deck','Cameras')
OUTD=ROOT+'/recovery_review/final/'; os.makedirs(OUTD,exist_ok=True)
if mode=='top':
    eye=Vector((CX,CY,230.0)); tgt=Vector((CX,CY,-1.0)); lens=55.0
elif mode=='three_quarter':
    eye=Vector((CX+140.0,CY-150.0,62.0)); tgt=Vector((CX,CY,-2.0)); lens=52.0
elif mode.startswith('spin'):
    deg=float(mode.split('_')[1])
    for k in (1,2,3,4,5,6,7,8):
        piv=bpy.data.objects['Airship - Thruster Pivot %02d'%k]
        a0=piv.rotation_euler.z
        piv.rotation_euler=(0.0, math.radians(deg), a0)
    bpy.context.view_layer.update()
    eye=Vector((CX+140.0,CY-150.0,62.0)); tgt=Vector((CX,CY,-2.0)); lens=52.0
elif mode=='beauty':
    eye=Vector((CX+96.0,CY-108.0,-4.0)); tgt=Vector((CX,CY,-6.0)); lens=44.0
cam=L.camera('FCam', eye, tgt, col, lens=lens)
scn.camera=cam; scn.render.filepath=OUTD+mode+'.png'
bpy.ops.render.render(write_still=True)
print('>>> OK', mode); sys.stdout.flush()
