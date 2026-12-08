import bpy, math, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
h=bpy.data.objects['Airship - Complete Exterior']
mw=h.matrix_world
co=[mw@v.co for v in h.data.vertices]
bvh=BVHTree.FromPolygons(co,[list(p.vertices) for p in h.data.polygons])
def col(b,r,ztop=-8.30,depth=1.7):
    a=math.radians(b); o=Vector((CX+r*math.cos(a),CY+r*math.sin(a),ztop))
    out=[];z=0.0
    while z<depth:
        hit=bvh.ray_cast(o+Vector((0,0,-z)),Vector((0,0,-1)),depth-z)
        if hit[0] is None: break
        zz=ztop-z-hit[3]; out.append(round(zz,3)); z=(ztop-zz)+0.002
    return out
OUT={'blocked_bearing_0':{str(r):col(0.0,r) for r in [8.20,8.30,8.40,8.50,8.70,9.00]},
     'blocked_bearing_359':{str(r):col(359.0,r) for r in [8.20,8.30,8.40]},
     'clear_bearing_352':{str(r):col(352.0,r) for r in [8.20,8.30,8.40]},
     'mirror_bearing_180':{str(r):col(180.0,r) for r in [8.20,8.30,8.40,8.50]},
     'mirror_bearing_179':{str(r):col(179.0,r) for r in [8.20,8.30,8.40]},
     'outside_opening_bearing_90':{str(r):col(90.0,r) for r in [8.20,8.30,8.40]}}
with open(ROOT+'recovery_review/remnant_diag.json','w') as f: json.dump(OUT,f,indent=1)
print('REMNANT OK')
