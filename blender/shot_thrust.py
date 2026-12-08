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
scn.cycles.device='GPU'; scn.cycles.samples=40; scn.cycles.use_denoising=True
scn.render.use_simplify=True; scn.cycles.texture_limit_render='1024'; scn.cycles.use_auto_tile=True
scn.render.resolution_x=1400; scn.render.resolution_y=800
col=L.zone('Lower Deck','Cameras')
OUTD=ROOT+'/recovery_review/thrust/'; os.makedirs(OUTD,exist_ok=True)
a=math.radians(90.0)
if mode in ('neutral','vectored'):
    if mode=='vectored':
        piv=bpy.data.objects['Airship - Thruster Pivot 01']
        piv.rotation_euler=(0.0, math.radians(28.0), a)
        bpy.context.view_layer.update()
    eye=Vector((CX+105.0*math.cos(a-0.16), CY+105.0*math.sin(a-0.16), 18.0))
    tgt=Vector((CX+41.0*math.cos(a), CY+41.0*math.sin(a), -0.5))
    lens=52.0
elif mode=='bore':
    eye=Vector((CX, CY, 26.0)); tgt=Vector((CX, CY, -20.0)); lens=26.0
elif mode=='bore_low':
    eye=Vector((CX+1.2, CY, -10.0)); tgt=Vector((CX, CY, -21.5)); lens=20.0
cam=L.camera('TCam', eye, tgt, col, lens=lens)
scn.camera=cam
scn.render.filepath=OUTD+mode+'.png'
bpy.ops.render.render(write_still=True)
print('>>> OK', mode); sys.stdout.flush()
