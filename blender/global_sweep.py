import bpy, math, json, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
sys.path.insert(0, ROOT)
CX,CY=0.923723,0.925320
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
R={'rooms':[]}

def aabb(o):
    pts=[o.matrix_world@Vector(c) for c in o.bound_box]
    return (min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts),
            max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts))

def room_objs(col):
    out=[]
    def g(c):
        for o in c.objects:
            if o.type=='MESH' and o.data.vertices and len(o.data.vertices)<60000: out.append(o)
        for ch in c.children: g(ch)
    g(col); return out

SKIP={'Cameras'}
for col in bpy.data.collections:
    if col.name in SKIP: continue
    objs=room_objs(col)
    if len(objs)<3 or len(objs)>260: continue
    bx=[(o,aabb(o)) for o in objs]
    xs=[b[1] for b in bx]
    if max(x[3] for x in xs)-min(x[0] for x in xs) > 46: continue      # not a room
    bad=[]
    for i in range(len(bx)):
        for j in range(i+1,len(bx)):
            oa,a=bx[i]; ob,b=bx[j]
            if oa.name.split(' | ')[0]==ob.name.split(' | ')[0]: continue
            if min(a[3],b[3])-max(a[0],b[0])<=0.02: continue
            if min(a[4],b[4])-max(a[1],b[1])<=0.02: continue
            if min(a[5],b[5])-max(a[2],b[2])<=0.02: continue
            try: n=len(BVHTree.FromObject(oa,dg).overlap(BVHTree.FromObject(ob,dg)))
            except Exception: n=0
            if n>40: bad.append({'a':oa.name,'b':ob.name,'n':n})
    if bad:
        bad.sort(key=lambda d:-d['n'])
        R['rooms'].append({'room':col.name,'objects':len(objs),'bad':len(bad),'worst':bad[:6]})
R['rooms'].sort(key=lambda d:-d['bad'])
R['total_bad']=sum(x['bad'] for x in R['rooms'])

# case goods facing: a cabinet/console/shelf should open into the room
CASE={'vintage_cabinet_01','GothicCommode_01','ClassicConsole_01','ClassicNightstand_01',
      'wooden_display_shelves_01','vintage_grandfather_clock_01'}
def facing(root):
    pts=[]; st=list(root.children)
    while st:
        c=st.pop(); st.extend(c.children)
        if c.type=='MESH' and c.data.vertices: pts.extend(c.matrix_world@v.co for v in c.data.vertices)
    if len(pts)<16: return None
    ca=Vector((sum(p.x for p in pts)/len(pts),sum(p.y for p in pts)/len(pts),0))
    rad=Vector((ca.x-CX,ca.y-CY,0))
    if rad.length<1e-4: return None
    # widest horizontal spread perpendicular to radius = the front face direction
    n=rad.normalized()
    depth=[ (Vector((p.x,p.y,0))-ca).dot(n) for p in pts ]
    return (max(depth)+min(depth))/2.0
cg=[]
for o in bpy.data.objects:
    if o.get('polyhaven_asset') in CASE:
        d=facing(o)
        if d is not None: cg.append({'obj':o.name,'asset':o['polyhaven_asset'],'bias':round(d,3)})
R['case_goods']=cg
with open(ROOT+'recovery_review/global_sweep.json','w') as f: json.dump(R,f,indent=1)
print('SWEEP OK total_bad',R['total_bad'])
