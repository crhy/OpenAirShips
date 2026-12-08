import bpy, math, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
FIN=-15.3934+0.020
h=bpy.data.objects['Airship - Complete Exterior']
co=[h.matrix_world@v.co for v in h.data.vertices]
bvh=BVHTree.FromPolygons(co,[list(p.vertices) for p in h.data.polygons])
def headroom(b,r):
    a=math.radians(b)
    o=Vector((CX+r*math.cos(a),CY+r*math.sin(a),FIN+0.06))
    hit=bvh.ray_cast(o,Vector((0,0,1)),4.0)
    return None if hit[0] is None else hit[0].z-FIN
C=292.5
OUT={'profile':{}}
for i in range(0,45):
    b=C-18.0+i*0.5
    hs=[]
    for k in range(0,32):
        r=15.1+k*0.25
        v=headroom(b,r)
        hs.append(0.0 if v is None else v)
    OUT['profile'][str(round(b,1))]={'min_headroom_over_bookcase_span':round(min(hs),2),
                                     'r_where_min':round(15.1+0.25*hs.index(min(hs)),2)}
# outermost bearing either side that clears a 2.45 m bookcase over r 15.1..22.85
def limit(side):
    best=None
    for i in range(0,45):
        b=C-18.0+i*0.5
        if side<0 and b>C: continue
        if side>0 and b<C: continue
        hs=[]
        for k in range(0,32):
            r=15.1+k*0.25
            if r>22.85: break
            v=headroom(b,r); hs.append(0.0 if v is None else v)
        if min(hs)>=2.50:
            if best is None or (side<0 and b<best) or (side>0 and b>best): best=b
    return best
OUT['west_limit']=limit(-1); OUT['east_limit']=limit(+1)
with open(ROOT+'recovery_review/bookcase_limit.json','w') as f: json.dump(OUT,f,indent=1)
print('LIMIT OK', OUT['west_limit'], OUT['east_limit'])
