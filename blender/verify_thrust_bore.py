import bpy, os, sys, math, json
ROOT='/media/rhy/data/OpenAirShipsBlender'
sys.path.insert(0, ROOT)
import interior_lib as L
from mathutils import Vector
OUTD=ROOT+'/recovery_review/thrust/'; os.makedirs(OUTD,exist_ok=True)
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
def shot(name, loc, tgt, lens=50.0):
    cam=L.camera('TCam', Vector(loc), Vector(tgt), col, lens=lens)
    scn.camera=cam; scn.render.filepath=OUTD+name+'.png'
    bpy.ops.render.render(write_still=True); print('>>>',name); sys.stdout.flush()

# thruster at 90 deg, neutral
a=math.radians(90.0)
eye=(CX+70.0*math.cos(a-0.42), CY+70.0*math.sin(a-0.42), 16.0)
tgt=(CX+42.0*math.cos(a), CY+42.0*math.sin(a), -0.5)
shot('01_thruster_neutral', eye, tgt, 60.0)
# vector it: pitch down 25 degrees about the pivot's local Y
piv=bpy.data.objects['Airship - Thruster Pivot 01']
piv.rotation_euler=(0.0, math.radians(25.0), a)
bpy.context.view_layer.update()
shot('02_thruster_vectored', eye, tgt, 60.0)
pts=[bpy.data.objects['Airship - Propulsion Duct 01'].matrix_world@v.co
     for v in bpy.data.objects['Airship - Propulsion Duct 01'].data.vertices]
info={'vectored_z_range':[round(min(p.z for p in pts),2), round(max(p.z for p in pts),2)]}
piv.rotation_euler=(0.0,0.0,a); bpy.context.view_layer.update()
# down the intake bore from above
shot('03_bore_from_above', (CX, CY, 24.0), (CX, CY, -20.0), 28.0)
with open(ROOT+'/recovery_review/thrust_verify.json','w') as f: json.dump(info,f,indent=1)
print('>>> DONE', info)
