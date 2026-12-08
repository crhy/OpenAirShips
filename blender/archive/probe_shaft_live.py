import bpy, math, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
h=bpy.data.objects['Airship - Complete Exterior']
mw=h.matrix_world
co=[mw@v.co for v in h.data.vertices]
bvh=BVHTree.FromPolygons(co,[list(p.vertices) for p in h.data.polygons])

def scan(z,bear):
    """all radial surface crossings between r=7.0 and r=10.5 at this height"""
    a=math.radians(bear); d=Vector((math.cos(a),math.sin(a),0.0))
    hits=[]; r=7.0
    while r<10.5:
        o=Vector((CX,CY,z))+d*r
        hit=bvh.ray_cast(o,d,10.5-r)
        if hit[0] is None: break
        rr=r+hit[3]
        if hits and abs(rr-hits[-1][0])<1e-4: rr+=1e-3
        hits.append((round(rr,3), round(abs(hit[1].z),2)))
        r=rr+0.002
    return hits

OUT={}
cases=[('main_floor_slab_mid',-12.282,[105.0,285.0,60.0,200.0]),
       ('ceiling_slab_mid',-9.115,[182.0,2.0,60.0,285.0]),
       ('sun_deck_slab_mid',17.92,[297.0,117.0,60.0,200.0]),
       ('mid_storey_main',-11.00,[105.0,285.0,60.0]),
       ('mid_storey_lower',-13.80,[105.0,285.0,60.0])]
for label,z,bears in cases:
    OUT[label]={'z':z,'scans':{str(b):scan(z,b) for b in bears}}
with open(ROOT+'recovery_review/shaft_probe.json','w') as f: json.dump(OUT,f,indent=1)
print('SHAFT OK')
