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

def down(b,r,ztop,depth):
    a=math.radians(b)
    hit=bvh.ray_cast(Vector((CX+r*math.cos(a),CY+r*math.sin(a),ztop)),Vector((0,0,-1)),depth)
    return None if hit[0] is None else round(hit[0].z,3)

# what survives across the ceiling slab, bearing 340..30, radius 8.15..9.50
grid={}
for bi in range(0,72):
    b=(340.0+bi*0.5)%360
    row=[]
    for k in range(0,28):
        r=8.15+k*0.05
        row.append(down(b,r,-8.96,0.32))
    grid[str(round((340.0+bi*0.5),1))]=[('.' if z is None else 'X') for z in row]
OUT['ceiling_grid_r8.15_to_9.50']=grid

# same for the mirror-original opening, as the reference pattern
grid2={}
for bi in range(0,72):
    b=(160.0+bi*0.5)%360
    row=[]
    for k in range(0,28):
        r=8.15+k*0.05
        row.append(down(b,r,-8.96,0.32))
    grid2[str(round((160.0+bi*0.5),1))]=[('.' if z is None else 'X') for z in row]
OUT['ceiling_grid_original']=grid2

# radial scan at the blocked bearings
def scan(z,bear):
    a=math.radians(bear); d=Vector((math.cos(a),math.sin(a),0.0))
    hits=[]; r=7.0
    while r<11.0:
        hit=bvh.ray_cast(Vector((CX,CY,z))+d*r,d,11.0-r)
        if hit[0] is None: break
        rr=r+hit[3]; hits.append(round(rr,3)); r=rr+0.002
    return hits
OUT['radial']={str(b):scan(-9.115,b) for b in [0.0,358.0,2.0,352.0,8.0,182.0,178.0]}

# sun deck re-probe with lip-safe radii
sd={}
for label,RAD in [('r8.7_9.45',[8.70,9.00,9.30,9.45]),('r8.4_8.6',[8.40,8.50,8.60])]:
    absent=[]
    for i in range(1440):
        b=i*0.25; a=math.radians(b)
        if all(bvh.ray_cast(Vector((CX+r*math.cos(a),CY+r*math.sin(a),18.149)),
                            Vector((0,0,-1)),0.52)[0] is None for r in RAD):
            absent.append(b)
    runs=[]
    if absent:
        s=prev=absent[0]
        for b in absent[1:]:
            if b-prev>0.375: runs.append((s,prev)); s=b
            prev=b
        runs.append((s,prev))
    sd[label]=[{'from':round(a,2),'to':round(b,2),'centre':round(((a+b)/2)%360,2)} for a,b in runs if b-a>=1.0]
OUT['sun_deck']=sd
with open(ROOT+'recovery_review/ceiling_diag.json','w') as f: json.dump(OUT,f,indent=1)
print('DIAG OK')
