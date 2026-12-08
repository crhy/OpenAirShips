import bpy, math, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
h=bpy.data.objects['Airship - Complete Exterior']
mw=h.matrix_world
co=[mw@v.co for v in h.data.vertices]
bvh=BVHTree.FromPolygons(co,[list(p.vertices) for p in h.data.polygons])
SLABS={'main_floor':(-12.2289,-12.3344),'main_floor_ceiling':(-9.06,-9.17),
       'sun_deck':(18.049,17.78)}
RADII=[8.30,8.70,9.10,9.28]
STEP=0.25
OUT={'openings':{}}
for name,(ztop,zbot) in SLABS.items():
    absent=[]
    for i in range(int(360/STEP)):
        b=i*STEP; a=math.radians(b)
        if all(bvh.ray_cast(Vector((CX+r*math.cos(a),CY+r*math.sin(a),ztop+0.10)),
                            Vector((0,0,-1)),abs(ztop-zbot)+0.25)[0] is None for r in RADII):
            absent.append(b)
    runs=[]
    if absent:
        s=prev=absent[0]
        for b in absent[1:]:
            if b-prev>STEP*1.5: runs.append((s,prev)); s=b
            prev=b
        runs.append((s,prev))
        if len(runs)>1 and runs[0][0]==0.0 and runs[-1][1]>=360-STEP*1.5:
            runs[0]=(runs[-1][0]-360.0,runs[0][1]); runs.pop()
    OUT['openings'][name]=[{'from':round(a,2),'to':round(b,2),
                            'width':round(b-a+STEP,2),'centre':round(((a+b)/2)%360,2)}
                           for a,b in runs if b-a>=1.0]

# which other objects still cover the NEW openings?
NEW=[('main_floor',269.75,300.5,-12.35,-12.15),
     ('main_floor_ceiling',346.0,378.75,-9.22,-9.0),
     ('sun_deck',102.0,132.5,17.75,18.15)]
cov=[]
for o in bpy.data.objects:
    if o.type!='MESH' or not o.data.vertices or o is h: continue
    if o.name.startswith('Central Staircase'): continue
    m=o.matrix_world
    pts=[m@v.co for v in o.data.vertices]
    for name,b0,b1,zl,zh in NEW:
        n=0
        for p in pts:
            r=math.hypot(p.x-CX,p.y-CY)
            if not (8.1<r<9.5) or not (zl<p.z<zh): continue
            b=math.degrees(math.atan2(p.y-CY,p.x-CX))%360
            bb=b+360 if b1>360 and b<b1-360 else b
            if b0<=bb<=b1: n+=1
        if n: cov.append({'object':o.name,'slab':name,'verts_in_opening':n,
                          'faces':len(o.data.polygons)})
OUT['objects_covering_new_openings']=cov
with open(ROOT+'recovery_review/egress_verify.json','w') as f: json.dump(OUT,f,indent=1)
print('EGRESS VERIFY OK')
