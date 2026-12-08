import bpy, math, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
h=bpy.data.objects['Airship - Complete Exterior']
mw=h.matrix_world
co=[mw@v.co for v in h.data.vertices]
bvh=BVHTree.FromPolygons(co,[list(p.vertices) for p in h.data.polygons])
OUT={}
STEP=0.25
for rset_name, RADII, ztop, zbot in [
        ('sun_deck_narrow',[8.36,8.44,8.52,8.60],18.049,17.78),
        ('sun_deck_wide',[8.70,9.00,9.30,9.45],18.049,17.78)]:
    absent=[]
    for i in range(int(360/STEP)):
        b=i*STEP; a=math.radians(b)
        hits=0
        for r in RADII:
            o=Vector((CX+r*math.cos(a),CY+r*math.sin(a),ztop+0.10))
            if bvh.ray_cast(o,Vector((0,0,-1)),abs(ztop-zbot)+0.25)[0] is not None: hits+=1
        if hits==0: absent.append(b)
    runs=[]
    if absent:
        s=prev=absent[0]
        for b in absent[1:]:
            if b-prev>STEP*1.5: runs.append((s,prev)); s=b
            prev=b
        runs.append((s,prev))
        if len(runs)>1 and runs[0][0]==0.0 and runs[-1][1]>=360-STEP*1.5:
            runs[0]=(runs[-1][0]-360.0,runs[0][1]); runs.pop()
    OUT[rset_name]={'radii':RADII,'absent_bins':len(absent),
        'openings':[{'from':round(a,2),'to':round(b,2),'width_deg':round(b-a+STEP,2),
                     'centre':round(((a+b)/2)%360,2)} for a,b in runs if b-a>=1.0]}

# radial profile of the sun deck slab at the known opening bearing vs elsewhere
prof={}
for label,b in [('at_105deg',105.0),('at_285deg',285.0),('at_182deg',182.0)]:
    a=math.radians(b); row=[]
    for k in range(0,60):
        r=8.10+k*0.05
        o=Vector((CX+r*math.cos(a),CY+r*math.sin(a),18.15))
        hit=bvh.ray_cast(o,Vector((0,0,-1)),0.6)
        row.append([round(r,2), None if hit[0] is None else round(hit[0].z,3)])
    prof[label]=row
OUT['sun_deck_radial_profile']=prof
with open(ROOT+'recovery_review/sundeck_openings.json','w') as f: json.dump(OUT,f,indent=1)
print('SUNDECK OK')
