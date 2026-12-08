import bpy, math, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
h=bpy.data.objects['Airship - Complete Exterior']
co=[h.matrix_world@v.co for v in h.data.vertices]
bvh=BVHTree.FromPolygons(co,[list(p.vertices) for p in h.data.polygons])
def scan(z,bear):
    a=math.radians(bear); d=Vector((math.cos(a),math.sin(a),0.0))
    hits=[]; r=8.0
    while r<31.0:
        hit=bvh.ray_cast(Vector((CX,CY,z))+d*r, d, 31.0-r)
        if hit[0] is None: break
        rr=r+hit[3]; hits.append(round(rr,2)); r=rr+0.01
    return hits
OUT={}
for z in (-11.60,-10.40):
    OUT['z=%.2f'%z]={str(b):scan(z,b) for b in (247.5,255.0,262.5,270.0,277.5,285.0,225.0)}
# angular width of the pier at 270
widths={}
for z in (-11.60,):
    present=[]
    for i in range(0,120):
        b=250.0+i*0.5
        a=math.radians(b); d=Vector((math.cos(a),math.sin(a),0.0))
        hit=bvh.ray_cast(Vector((CX,CY,z))+d*12.0, d, 16.0)
        if hit[0] is not None:
            rr=12.0+hit[3]
            if rr<28.5: present.append((round(b,1),round(rr,2)))
    widths['pier_hits_250_to_310']=present[:60]
OUT.update(widths)
with open(ROOT+'recovery_review/pier.json','w') as f: json.dump(OUT,f,indent=1)
print('PIER OK')
