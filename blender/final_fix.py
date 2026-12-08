import bpy, math, json, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
import interior_lib as L
CX,CY=0.923723,0.925320
FIN=-15.3934+0.020
R={}
def move(name, deg, r):
    o=bpy.data.objects.get(name)
    if not o: return False
    o.location=L.P(deg, r, o.location.z); return True
# arm chair was standing inside Bookcase East; footstool belongs in front of the sofa
move('Library - Arm Chair', 299.8, 22.6)
move('Library - Footstool', 292.5, 20.9)
bpy.context.view_layer.update()

# final settle for everything loose
dg=bpy.context.evaluated_depsgraph_get(); scn=bpy.context.scene
SKIP=('Photo','Frame','Art','Mirror','Screen','Television','Cam','Light','Pivot','Duct',
      'Thruster','Staircase','Window','Exterior','Wailau','Cloud','Meadow','Wedding',
      'Grape','Carpet','Floor','Wall','Joinery','Fittings','Shelving','Core Segment',
      'Deck','Cove','Partition','Interior','Chandelier')
def pts_of(o):
    pts=[]; st=[o]+list(o.children); seen=set()
    while st:
        c=st.pop()
        if c.name in seen: continue
        seen.add(c.name); st.extend(c.children)
        if c.type=='MESH' and c.data.vertices: pts.extend(c.matrix_world@v.co for v in c.data.vertices)
    return pts
n=0
for o in list(bpy.data.objects):
    if o.type not in ('MESH','EMPTY') or o.parent is not None or not o.users_collection: continue
    if any(k in o.name for k in SKIP): continue
    pts=pts_of(o)
    if len(pts)<8: continue
    if max(p.z for p in pts)-min(p.z for p in pts)>3.0: continue
    base=min(p.z for p in pts)
    bx=sum(p.x for p in pts)/len(pts); by=sum(p.y for p in pts)/len(pts)
    hit=scn.ray_cast(dg, Vector((bx,by,base+0.04)), Vector((0,0,-1)), distance=2.5)
    if hit[0]:
        gap=base-hit[1].z
        if abs(gap)>0.010:
            o.location.z -= gap-0.003; n+=1
bpy.context.view_layer.update()
R['settled']=n

# whole-ship furniture overlap count
def aabb(o):
    p=[o.matrix_world@Vector(c) for c in o.bound_box]
    return (min(q.x for q in p),min(q.y for q in p),min(q.z for q in p),
            max(q.x for q in p),max(q.y for q in p),max(q.z for q in p))
bad=0
for col in bpy.data.collections:
    objs=[o for o in col.objects if o.type=='MESH' and o.data.vertices and len(o.data.vertices)<60000]
    if len(objs)<3 or len(objs)>200: continue
    bx=[(o,aabb(o)) for o in objs]
    for i in range(len(bx)):
        for j in range(i+1,len(bx)):
            oa,a=bx[i]; ob,b=bx[j]
            if oa.name.split(' | ')[0]==ob.name.split(' | ')[0]: continue
            if min(a[3],b[3])-max(a[0],b[0])<=0.02: continue
            if min(a[4],b[4])-max(a[1],b[1])<=0.02: continue
            if min(a[5],b[5])-max(a[2],b[2])<=0.02: continue
            try:
                if len(BVHTree.FromObject(oa,dg).overlap(BVHTree.FromObject(ob,dg)))>60: bad+=1
            except Exception: pass
R['real_overlaps']=bad
with open(ROOT+'recovery_review/final_fix.json','w') as f: json.dump(R,f,indent=1)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'AirShip - Structural Complete.blend')
print('FINAL FIX OK settled',n,'overlaps',bad)
