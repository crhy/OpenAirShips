import bpy, math, json, os, mathutils
from mathutils import Vector, Matrix, kdtree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
OUT={}

# --- duct placement check ----------------------------------------------------
ds=[]
for k in range(1,9):
    o=bpy.data.objects['Airship - Propulsion Duct %02d'%k]
    pts=[o.matrix_world@v.co for v in o.data.vertices]
    rs=[math.hypot(p.x-CX,p.y-CY) for p in pts]
    bearing=[math.degrees(math.atan2(p.y-CY,p.x-CX))%360 for p in pts]
    ref=bearing[0]
    unw=[ref+math.degrees(math.atan2(math.sin(math.radians(b-ref)),math.cos(math.radians(b-ref)))) for b in bearing]
    ds.append({'name':o.name,'centre':round(((min(unw)+max(unw))/2)%360,3),
               'rmax':round(max(rs),4),'rmin':round(min(rs),4),
               'z':[round(min(p.z for p in pts),3),round(max(p.z for p in pts),3)],
               'faces':len(o.data.polygons),'shared_mesh':o.data.name})
OUT['ducts']=ds

# --- hull 45 deg symmetry, re-measured --------------------------------------
h=bpy.data.objects['Airship - Complete Exterior']
world=[h.matrix_world@v.co for v in h.data.vertices]
kd=kdtree.KDTree(len(world))
for i,p in enumerate(world): kd.insert(p,i)
kd.balance()
piv=Vector((CX,CY,0.0))
sym={}
for k in (1,2):
    rot=Matrix.Rotation(math.radians(45.0*k),4,'Z')
    devs=[]
    for p in world[::7]:
        q=rot@(p-piv)+piv
        devs.append(kd.find(q)[2])
    devs.sort()
    sym['%ddeg'%(45*k)]={'samples':len(devs),
        'median_mm':round(devs[len(devs)//2]*1000,2),
        'p99_mm':round(devs[int(len(devs)*0.99)]*1000,2),
        'max_mm':round(devs[-1]*1000,2),
        'over_1mm_pct':round(100.0*sum(1 for d in devs if d>0.001)/len(devs),2)}
OUT['hull_symmetry']=sym

# --- renders -----------------------------------------------------------------
OUTD=ROOT+'recovery_review/ducts_fixed/'; os.makedirs(OUTD,exist_ok=True)
scn=bpy.context.scene
cam=bpy.data.objects.get('Hull Review Cam'); scn.camera=cam
scn.render.resolution_x=1600; scn.render.resolution_y=900
cam.data.lens=50
cam.location=(0.93,0.93,200.0)
cam.rotation_euler=(Vector((0.92,0.92,-1.0))-Vector(cam.location)).to_track_quat('-Z','Y').to_euler()
scn.render.filepath=OUTD+'top_down.png'
bpy.ops.render.opengl(write_still=True, view_context=False)
cam.data.lens=85
a=math.radians(90.0)
tgt=Vector((CX+42.0*math.cos(a),CY+42.0*math.sin(a),-0.6))
eye=Vector((CX+96.0*math.cos(a-0.30),CY+96.0*math.sin(a-0.30),26.0))
cam.location=eye; cam.rotation_euler=(tgt-eye).to_track_quat('-Z','Y').to_euler()
scn.render.filepath=OUTD+'duct_closeup.png'
bpy.ops.render.opengl(write_still=True, view_context=False)

with open(ROOT+'recovery_review/duct_verify.json','w') as f: json.dump(OUT,f,indent=1)
print('DUCT VERIFY OK')
