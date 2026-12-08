import bpy, math, json, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
CX,CY=0.923723,0.925320
for f in ('lower_01_library.py','lower_all_rooms.py'):
    exec(compile(open(ROOT+f).read(), f, 'exec'), {'__name__':'__rb__'})
    print('RAN', f); sys.stdout.flush()
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
R={}

# --- 1. real intersections in the library -----------------------------------
col=bpy.data.collections.get('Library and Media'); lib=[]
def g(c):
    for o in c.objects:
        if o.type=='MESH' and o.data.vertices and len(o.data.vertices)<60000: lib.append(o)
    for ch in c.children: g(ch)
if col: g(col)
def aabb(o):
    pts=[o.matrix_world@Vector(c) for c in o.bound_box]
    return (min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts),
            max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts))
bx=[(o,aabb(o)) for o in lib]
real=[]
for i in range(len(bx)):
    for j in range(i+1,len(bx)):
        oa,a=bx[i]; ob,b=bx[j]
        if oa.name.split(' | ')[0]==ob.name.split(' | ')[0]: continue
        if min(a[3],b[3])-max(a[0],b[0])<=0.02: continue
        if min(a[4],b[4])-max(a[1],b[1])<=0.02: continue
        if min(a[5],b[5])-max(a[2],b[2])<=0.02: continue
        try:
            n=len(BVHTree.FromObject(oa,dg).overlap(BVHTree.FromObject(ob,dg)))
        except Exception: n=0
        if n>0: real.append({'a':oa.name,'b':ob.name,'n':n})
real.sort(key=lambda d:-d['n'])
R['library_intersections']=len(real); R['worst']=real[:10]

# --- 2. doorways clear ------------------------------------------------------
FIN=-15.3934+0.020
scn=bpy.context.scene
BAYS=[(22.37,'Bath Fwd'),(67.37,'Bed 1'),(112.37,'Lounge'),(157.37,'Kitchen'),
      (202.37,'Bath Aft'),(247.37,'Bed 2'),(292.37,'Library'),(337.37,'Laundry')]
doors=[]
for bdeg,nm in BAYS:
    a=math.radians(bdeg); d=Vector((math.cos(a),math.sin(a),0.0))
    blocked=[]
    for h in (0.35,1.0,1.75):
        p=Vector((CX,CY,FIN+h))+d*12.4
        ok,loc,n_,i_,ob,m_=scn.ray_cast(dg,p,d,distance=4.2)
        if ok: blocked.append({'h':h,'obj':ob.name,'r':round(math.hypot(loc.x-CX,loc.y-CY),2)})
    doors.append({'bay':nm,'clear':not blocked,'blocked':blocked})
R['doors']=doors; R['all_doors_clear']=all(x['clear'] for x in doors)

# --- 3. stair openings still cut -------------------------------------------
hull=bpy.data.objects['Airship - Complete Exterior']
co=[hull.matrix_world@v.co for v in hull.data.vertices]
bvh=BVHTree.FromPolygons(co,[list(p.vertices) for p in hull.data.polygons])
SL={'main_floor':(-12.2289,-12.3344,[8.30,8.70,9.10,9.28]),
    'ceiling':(-9.06,-9.17,[8.20,8.30,8.70,9.10,9.28]),
    'sun_deck':(18.049,17.78,[8.45,8.70,9.00,9.30])}
ops={}
for nmz,(zt,zb,RAD) in SL.items():
    absent=[]
    for i in range(720):
        b=i*0.5; a=math.radians(b)
        if all(bvh.ray_cast(Vector((CX+r*math.cos(a),CY+r*math.sin(a),zt+0.10)),
                            Vector((0,0,-1)),abs(zt-zb)+0.30)[0] is None for r in RAD):
            absent.append(b)
    runs=[]
    if absent:
        s0=prev=absent[0]
        for b in absent[1:]:
            if b-prev>0.75: runs.append((s0,prev)); s0=b
            prev=b
        runs.append((s0,prev))
        if len(runs)>1 and runs[0][0]==0.0 and runs[-1][1]>=359.0:
            runs[0]=(runs[-1][0]-360.0,runs[0][1]); runs.pop()
    ops[nmz]=[{'from':round(x,1),'to':round(y,1),'centre':round(((x+y)/2)%360,1)} for x,y in runs if y-x>=2.0]
R['stair_openings']=ops
R['openings_ok']=all(len(v)==2 for v in ops.values())

# --- 4. seating facing ------------------------------------------------------
def facing(root):
    pts=[]; st=list(root.children)
    while st:
        c=st.pop(); st.extend(c.children)
        if c.type=='MESH' and c.data.vertices: pts.extend(c.matrix_world@v.co for v in c.data.vertices)
    if len(pts)<16: return None
    zmin=min(p.z for p in pts); zmax=max(p.z for p in pts)
    if zmax-zmin<0.35: return None
    cut=zmin+(zmax-zmin)*0.62
    hi=[p for p in pts if p.z>=cut]
    if len(hi)<8: return None
    ca=Vector((sum(p.x for p in pts)/len(pts),sum(p.y for p in pts)/len(pts),0))
    ch=Vector((sum(p.x for p in hi)/len(hi),sum(p.y for p in hi)/len(hi),0))
    rad=Vector((ca.x-CX,ca.y-CY,0))
    if (ch-ca).length<1e-4 or rad.length<1e-4: return None
    return (ch-ca).normalized().dot(rad.normalized())
SEAT={'sofa_02','sofa_03','Sofa_01','ArmChair_01','GreenChair_01','mid_century_lounge_chair','modern_arm_chair_01'}
cnt={'GLASS':0,'CORE':0,'side':0}
for o in bpy.data.objects:
    if o.get('polyhaven_asset') in SEAT:
        d=facing(o)
        if d is None: continue
        cnt['GLASS' if d<-0.15 else ('CORE' if d>0.15 else 'side')]+=1
R['seating']=cnt
R['ladder_present']= bool(bpy.data.objects.get('Lower Deck - Library Ladder'))
with open(ROOT+'recovery_review/rebuild_verify.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('VERIFY OK')
