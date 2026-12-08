import bpy, os, sys, math, json
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
for f in ('lower_01_library.py','lower_all_rooms.py'):
    exec(compile(open(ROOT+f).read(), f, 'exec'), {'__name__':'__rb__'})
    print('RAN', f); sys.stdout.flush()

from mathutils import Vector
CX,CY=0.923723,0.925320
FIN=-15.3934+0.020
BAYS=[(22.37,'Bathroom Forward'),(67.37,'Bedroom One'),(112.37,'Lounge'),(157.37,'Kitchen'),
      (202.37,'Bathroom Aft'),(247.37,'Bedroom Two'),(292.37,'Library and Media'),
      (337.37,'Laundry and Utility')]
dg=bpy.context.evaluated_depsgraph_get()
scn=bpy.context.scene
R={'doors':[]}
for bdeg,name in BAYS:
    a=math.radians(bdeg)
    d=Vector((math.cos(a),math.sin(a),0.0))
    blocked=[]
    for h in (0.35, 1.00, 1.75):
        p=Vector((CX,CY,FIN+h))+d*12.4
        hits=[]
        for _ in range(6):
            ok,loc,nrm,idx,ob,mwx=scn.ray_cast(dg,p,d,distance=4.2)
            if not ok: break
            r=math.hypot(loc.x-CX,loc.y-CY)
            hits.append({'obj':ob.name,'r':round(r,2)})
            p=loc+d*0.01
        if hits: blocked.append({'h':h,'hits':hits})
    R['doors'].append({'bay':name,'bearing':bdeg,'clear':not blocked,'obstructions':blocked})
R['all_clear']=all(x['clear'] for x in R['doors'])
with open(ROOT+'recovery_review/door_check.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('REBUILD OK all_doors_clear', R['all_clear'])
