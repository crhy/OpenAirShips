import bpy,sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ex=bpy.data.objects['Airship - Complete Exterior']; ew=ex.matrix_world
desks=[o for o in bpy.data.objects if o.name.endswith('Standing Desk')]
allv=[o.matrix_world@v.co for o in desks for v in o.data.vertices]
lo=Vector([min(p[i] for p in allv)-1 for i in range(3)]); hi=Vector([max(p[i] for p in allv)+1 for i in range(3)])
HV=[ew@v.co for v in ex.data.vertices]
V=[];F=[];idx={}
for p in ex.data.polygons:
    c=ew@p.center
    if not all(lo[i]<c[i]<hi[i] for i in range(3)) and not any(all(lo[i]<HV[v][i]<hi[i] for i in range(3)) for v in p.vertices): continue
    f=[]
    for v in p.vertices:
        if v not in idx: idx[v]=len(V); V.append(HV[v])
        f.append(idx[v])
    F.append(f)
bvh=BVHTree.FromPolygons(V,F)
for o in desks:
    mw=o.matrix_world; vs=[mw@v.co for v in o.data.vertices]
    zt=max(v.z for v in vs); blade=[v for v in vs if v.z>zt-0.6-0.05 and v.z<zt-0.5] or vs
    ds=sorted(bvh.find_nearest(v)[3] for v in vs)
    print('DESK3',o.name,'min %.3f  p5 %.3f  median %.3f'%(ds[0],ds[len(ds)//20],ds[len(ds)//2]),'| label',o.get('built_by',''))
