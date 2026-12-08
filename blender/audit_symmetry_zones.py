import bpy, math, json
from mathutils import Vector, Matrix, kdtree
ROOT='/media/rhy/data/OpenAirShipsBlender/'
CX,CY=0.923723,0.925320
hull=bpy.data.objects['Airship - Complete Exterior']
world=[hull.matrix_world@v.co for v in hull.data.vertices]
kd=kdtree.KDTree(len(world))
for i,p in enumerate(world): kd.insert(p,i)
kd.balance()
piv=Vector((CX,CY,0.0))
def rad(p): return math.hypot(p.x-CX,p.y-CY)
ZONES={'whole_hull':lambda p: True,
       'outside_core_r_gt_11':lambda p: rad(p)>11.0,
       'outer_skin_r_gt_30':lambda p: rad(p)>30.0,
       'core_only_r_lt_11':lambda p: rad(p)<=11.0}
OUT={}
for zname,test in ZONES.items():
    pts=[p for p in world[::5] if test(p)]
    z={}
    for k in (1,2,4):
        rot=Matrix.Rotation(math.radians(45.0*k),4,'Z')
        devs=sorted(kd.find(rot@(p-piv)+piv)[2] for p in pts)
        if not devs: continue
        z['%ddeg'%(45*k)]={'n':len(devs),'median_mm':round(devs[len(devs)//2]*1000,3),
                           'p99_mm':round(devs[int(len(devs)*0.99)]*1000,2),
                           'max_mm':round(devs[-1]*1000,1),
                           'over_1mm_pct':round(100.0*sum(1 for d in devs if d>0.001)/len(devs),3)}
    OUT[zname]=z
with open(ROOT+'recovery_review/symmetry_zones.json','w') as f: json.dump(OUT,f,indent=1)
print('ZONES OK')
