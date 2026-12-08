import bpy, math, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
FLOOR=-15.3934; CEIL=-12.3344

# BVH of the hull only (the room envelope is hull geometry)
h=bpy.data.objects['Airship - Complete Exterior']
mw=h.matrix_world
co=[mw@v.co for v in h.data.vertices]
bvh=BVHTree.FromPolygons(co,[list(p.vertices) for p in h.data.polygons])

def has_floor(b,r):
    a=math.radians(b)
    o=Vector((CX+r*math.cos(a),CY+r*math.sin(a),FLOOR+0.25))
    hit=bvh.ray_cast(o,Vector((0,0,-1)),0.40)
    return hit[0] is not None and abs(hit[0].z-FLOOR)<0.12

def headroom(b,r):
    a=math.radians(b)
    o=Vector((CX+r*math.cos(a),CY+r*math.sin(a),FLOOR+0.06))
    hit=bvh.ray_cast(o,Vector((0,0,1)),4.0)
    return None if hit[0] is None else round(hit[0].z-FLOOR,3)

BAYC=157.5
rows={}
for i in range(0,91):
    b=BAYC-22.5+i*0.5
    row=[]
    for k in range(0,140):
        r=13.70+k*0.10
        row.append(1 if has_floor(b,r) else 0)
    # deepest contiguous floor run from the inner wall outward
    depth=0
    for k,v in enumerate(row):
        if v: depth=k
        elif k>2 and depth: break
    rows[round(b,1)]={'max_r_with_floor':round(13.70+depth*0.10,2),
                      'headroom_at_15':headroom(b,15.0),
                      'headroom_at_18':headroom(b,18.0),
                      'headroom_at_21':headroom(b,21.0),
                      'headroom_at_24':headroom(b,24.0)}
OUT={'bay_centre':BAYC,'floor_z':FLOOR,'ceiling_z':CEIL,'per_bearing':rows}

# headroom profile along the bay centre line
prof=[]
for k in range(0,140):
    r=13.70+k*0.10
    prof.append([round(r,2), headroom(BAYC,r), 1 if has_floor(BAYC,r) else 0])
OUT['centreline']=prof
with open(ROOT+'recovery_review/bay_envelope.json','w') as f: json.dump(OUT,f,indent=1)
print('BAY OK')
