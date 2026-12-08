import bpy, math, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
dg=bpy.context.evaluated_depsgraph_get()
OUT={}

def collect(colname):
    col=bpy.data.collections.get(colname)
    out=[]
    if not col: return out
    def g(c):
        for o in c.objects:
            if o.type=='MESH' and o.data.vertices and len(o.data.vertices)<60000: out.append(o)
        for ch in c.children: g(ch)
    g(col)
    return out

def aabb(o):
    pts=[o.matrix_world@Vector(c) for c in o.bound_box]
    return (min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts),
            max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts))

def hits(a,b):
    try:
        t1=BVHTree.FromObject(a,dg); t2=BVHTree.FromObject(b,dg)
        return len(t1.overlap(t2))
    except Exception:
        return -1

lib=collect('Library and Media')
boxes=[(o,aabb(o)) for o in lib]
real=[]
for i in range(len(boxes)):
    for j in range(i+1,len(boxes)):
        oa,a=boxes[i]; ob,b=boxes[j]
        if oa.name.split(' | ')[0]==ob.name.split(' | ')[0]: continue   # same asset's own parts
        dx=min(a[3],b[3])-max(a[0],b[0]); dy=min(a[4],b[4])-max(a[1],b[1]); dz=min(a[5],b[5])-max(a[2],b[2])
        if dx<=0.02 or dy<=0.02 or dz<=0.02: continue
        n=hits(oa,ob)
        if n>0: real.append({'a':oa.name,'b':ob.name,'tri_pairs':n})
real.sort(key=lambda d:-d['tri_pairs'])
OUT['library_real_intersections']=real[:30]
OUT['library_real_count']=len(real)

# built lower-deck geometry vs the thrust pipes
pipes=[bpy.data.objects['Lower Deck - Pipe Partition %02d'%k] for k in range(1,9)
       if bpy.data.objects.get('Lower Deck - Pipe Partition %02d'%k)]
built=[o for o in bpy.data.objects
       if o.type=='MESH' and o.users_collection and o.name.startswith('Lower Deck - ')
       and ('Floor' in o.name or 'Wall' in o.name or 'Joinery' in o.name or 'Fittings' in o.name)]
pipe_hits=[]
for p in pipes:
    for b in built:
        n=hits(p,b)
        if n>0: pipe_hits.append({'pipe':p.name,'built':b.name,'tri_pairs':n})
OUT['pipe_intersections']=pipe_hits
OUT['pipe_count']=len(pipes); OUT['built_count']=len(built)
with open(ROOT+'recovery_review/real_overlaps.json','w') as f: json.dump(OUT,f,indent=1)
print('REAL OVERLAP OK lib',len(real),'pipes',len(pipe_hits))
