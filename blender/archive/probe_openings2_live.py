import bpy, math, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
h=bpy.data.objects['Airship - Complete Exterior']
mw=h.matrix_world
co=[mw@v.co for v in h.data.vertices]
bvh=BVHTree.FromPolygons(co,[list(p.vertices) for p in h.data.polygons])

SLABS={'lower_deck_floor':(-15.3934,-15.4989),
       'main_floor':(-12.2289,-12.3344),
       'main_floor_ceiling':(-9.06,-9.17),
       'sun_deck':(18.049,17.80)}
RADII=[8.30,8.70,9.10,9.30]
STEP=0.25
OUT={}
for name,(ztop,zbot) in SLABS.items():
    thick=abs(ztop-zbot)
    absent=[]
    for i in range(int(360/STEP)):
        b=i*STEP; a=math.radians(b)
        hits=0
        for r in RADII:
            o=Vector((CX+r*math.cos(a), CY+r*math.sin(a), ztop+0.08))
            hit=bvh.ray_cast(o, Vector((0,0,-1)), thick+0.20)
            if hit[0] is not None: hits+=1
        if hits==0: absent.append(b)
    # contiguous runs of absent bearings
    runs=[]
    if absent:
        s=absent[0]; prev=absent[0]
        for b in absent[1:]:
            if b-prev>STEP*1.5:
                runs.append((s,prev)); s=b
            prev=b
        runs.append((s,prev))
        if len(runs)>1 and runs[0][0]==0.0 and runs[-1][1]>=360-STEP*1.5:
            runs[0]=(runs[-1][0]-360.0, runs[0][1]); runs.pop()
    OUT[name]={'z':[ztop,zbot],'absent_bins':len(absent),
        'openings':[{'from':round(a,2),'to':round(b,2),'width_deg':round(b-a+STEP,2),
                     'centre':round(((a+b)/2)%360,2)} for a,b in runs if b-a>=1.0]}
with open(ROOT+'recovery_review/openings2.json','w') as f: json.dump(OUT,f,indent=1)
print('OPENINGS2 OK')
