import bpy, math, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
STRUCT=-15.3934
OUT={}

# --- 1. overlapping objects in the library ----------------------------------
col=bpy.data.collections.get('Library and Media')
objs=[]
def gather(c):
    for o in c.objects:
        if o.type=='MESH' and o.data.vertices: objs.append(o)
    for ch in c.children: gather(ch)
if col: gather(col)
def aabb(o):
    pts=[o.matrix_world@Vector(c) for c in o.bound_box]
    return (min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts),
            max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts))
boxes=[(o.name,aabb(o)) for o in objs]
ov=[]
for i in range(len(boxes)):
    for j in range(i+1,len(boxes)):
        a,b=boxes[i][1],boxes[j][1]
        dx=min(a[3],b[3])-max(a[0],b[0]); dy=min(a[4],b[4])-max(a[1],b[1]); dz=min(a[5],b[5])-max(a[2],b[2])
        if dx>0.05 and dy>0.05 and dz>0.05:
            ov.append({'a':boxes[i][0],'b':boxes[j][0],
                       'overlap':[round(dx,2),round(dy,2),round(dz,2)],
                       'vol':round(dx*dy*dz,2)})
ov.sort(key=lambda d:-d['vol'])
OUT['library_object_count']=len(objs)
OUT['library_overlaps']=ov[:25]
OUT['library_overlap_total']=len(ov)

# --- 2. does the room floor bury the thrust pipes? --------------------------
hull=bpy.data.objects['Airship - Complete Exterior']
co=[hull.matrix_world@v.co for v in hull.data.vertices]
bvh=BVHTree.FromPolygons(co,[list(p.vertices) for p in hull.data.polygons])
def real_floor_max_r(b):
    a=math.radians(b); last=None; r=13.7
    while r<26.4:
        o=Vector((CX+r*math.cos(a),CY+r*math.sin(a),STRUCT+0.25))
        hit=bvh.ray_cast(o,Vector((0,0,-1)),0.40)
        if hit[0] is not None and abs(hit[0].z-STRUCT)<0.12: last=r
        r+=0.10
    return last
prof={}
for i in range(0,67):
    b=157.5-16.5+i*0.5
    prof[round(b,1)]=real_floor_max_r(b)
OUT['real_floor_profile_bay_157']= {str(k):(round(v,2) if v else None) for k,v in prof.items()}
built=[]
for name in ['Lower Deck - Kitchen Floor','Lower Deck - Library Floor']:
    o=bpy.data.objects.get(name)
    if o:
        pts=[o.matrix_world@v.co for v in o.data.vertices]
        rs=[math.hypot(p.x-CX,p.y-CY) for p in pts]
        bs=[math.degrees(math.atan2(p.y-CY,p.x-CX))%360 for p in pts]
        built.append({'obj':name,'r':[round(min(rs),2),round(max(rs),2)],
                      'arc_span':round(max(bs)-min(bs),1) if max(bs)-min(bs)<180 else None})
OUT['built_floor_extent']=built
with open(ROOT+'recovery_review/library_issues.json','w') as f: json.dump(OUT,f,indent=1)
print('DIAG OK overlaps',len(ov))
