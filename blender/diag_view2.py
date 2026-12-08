import bpy, math, json, sys, os
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
from mathutils import Vector
C=292.5; FIN=-15.3734
scn=bpy.context.scene
dg=bpy.context.evaluated_depsgraph_get()
origin=Vector(L.P(C,23.2,FIN+1.60))
a=math.radians(C); d=Vector((math.cos(a),math.sin(a),0.0))
hits=[]; p=origin.copy()
for i in range(14):
    ok,loc,nrm,idx,obj,mat = scn.ray_cast(dg,p,d,distance=20000.0)
    if not ok: hits.append('none'); break
    hits.append({'obj':obj.name,'dist':round((loc-origin).length,1),'z':round(loc.z,1)})
    p = loc + d*0.01
OUT={'level_ray':hits}
# render: level view out, plus an exterior reference at the same height
scn.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'; prefs.get_devices()
for dv in prefs.devices: dv.use=(dv.type=='OPTIX')
scn.cycles.device='GPU'; scn.cycles.samples=48; scn.cycles.use_denoising=True
scn.render.resolution_x=1280; scn.render.resolution_y=720
OUTD=ROOT+'recovery_review/lower_library/'
os.makedirs(OUTD,exist_ok=True)
col=L.zone('Lower Deck','Library and Media')
for name,loc,tgt,lens in [
    ('05_level_out', L.P(C,22.0,FIN+1.60), L.P(C,60.0,FIN+1.60), 24.0),
    ('06_exterior_ref', L.P(C,120.0,FIN+1.60), L.P(C,600.0,FIN+6.0), 24.0)]:
    cam=L.camera('LD View Cam',loc,tgt,col,lens=lens)
    scn.camera=cam
    scn.render.filepath=OUTD+name+'.png'
    bpy.ops.render.render(write_still=True)
    print('RENDERED',name); sys.stdout.flush()
with open(ROOT+'recovery_review/view_diag2.json','w') as f: json.dump(OUT,f,indent=1)
print('VIEW2 OK')
